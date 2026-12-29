import re
from dataclasses import replace
from pathlib import Path

from gates import GateResult, LabelledScript, excerpt, run_scripts, tamper_findings, verification_script
from gitops import Git, GitError
from queue_store import DEFERRED, DONE, INPUT_REQUIRED, TODO, Queue, Slice
from report import append_attention
from settings import Settings
from steps import CapsExceeded, Parked, StepRunner, StepValues, Subject
from verdict import FAIL, FLAG, PASS, read_verdict

ALWAYS_PROTECTED = ("docs/autopilot/queue.json", "docs/autopilot/POLICY.md", "docs/autopilot/config.toml")
RULINGS_FILE = "RULINGS.md"
SPEC_GATE_LABEL = "spec Verification block"
CAPS_STOP_NOTE = "run stopped by a cap before this slice finished"
SPEC_STATUS_LINE = re.compile(r"^\*\*Status:\*\*.*$", re.MULTILINE)
SPEC_STATUS_DONE = "**Status:** done"


class MissingVerificationBlock(ValueError):
    pass


class SlicePipeline:
    def __init__(self, settings: Settings, queue: Queue, git: Git, runner: StepRunner):
        self.settings = settings
        self.queue = queue
        self.git = git
        self.runner = runner

    def run(self, item: Slice) -> None:
        start = self.git.head()
        item.attempts = 0
        item.review_rounds = 0
        subject = Subject(item.id, item.title, item.spec, item.notes)
        try:
            self._build(item, subject)
        except Parked as parked:
            self._park(item, start, parked)
            return
        except GitError as error:
            self._park(item, start, Parked(DEFERRED, f"git failed during the slice: {error}"))
            return
        except CapsExceeded:
            self._park(item, start, Parked(TODO, CAPS_STOP_NOTE))
            raise
        self._mark_spec_done(subject)
        self._finish(item, DONE, "")

    def _mark_spec_done(self, subject: Subject) -> None:
        spec = self._spec_path(subject)
        if spec.is_file():
            spec.write_text(SPEC_STATUS_LINE.sub(SPEC_STATUS_DONE, spec.read_text(encoding="utf-8"), count=1),
                            encoding="utf-8")

    def _build(self, item: Slice, subject: Subject) -> None:
        self._ensure_spec(subject)
        self._review_spec(subject)
        base = self.git.head()
        self.runner.attempt("implementer", "implement", subject, {"base": base})
        gate_log = self._gate_until_green(item, subject, base)
        self._review_code(item, subject, base, gate_log)

    def _ensure_spec(self, subject: Subject) -> None:
        if self._spec_path(subject).is_file():
            return
        self.runner.attempt("writer", "spec", subject)
        self.git.commit_all(f"docs(spec): {subject.id}")
        if not self._spec_path(subject).is_file():
            raise Parked(DEFERRED, f"spec step produced no file at {subject.spec}")

    def _review_spec(self, subject: Subject) -> None:
        rounds = self.settings.caps.max_review_rounds
        previous = "none"
        for round_number in range(1, rounds + 1):
            verdict_file = self.runner.new_file(subject, "spec-review")
            verdict = self._review("spec_reviewer", "spec-review", subject, verdict_file, {"previous_verdict": previous})
            if verdict == PASS:
                return
            if verdict == FLAG:
                raise Parked(INPUT_REQUIRED, f"spec review flagged ({self.runner.display(verdict_file)})",
                             verdict_file.read_text(encoding="utf-8"))
            if round_number == rounds:
                raise Parked(DEFERRED, f"spec review not passing after {rounds} rounds ({self.runner.display(verdict_file)})")
            if verdict == FAIL:
                self.runner.attempt("writer", "spec-fix", subject, {"findings_file": str(verdict_file)})
                self.git.commit_all(f"docs(spec): address review of {subject.id}")
                previous = str(verdict_file)

    def _review_code(self, item: Slice, subject: Subject, base: str, gate_log: Path) -> None:
        rounds = self.settings.caps.max_review_rounds
        previous = "none"
        for round_number in range(1, rounds + 1):
            item.review_rounds = round_number
            verdict_file = self.runner.new_file(subject, "code-review")
            values = {"base": base, "gate_log": str(gate_log), "previous_verdict": previous}
            verdict = self._review("code_reviewer", "code-review", subject, verdict_file, values)
            if verdict == PASS:
                return
            if verdict == FLAG:
                raise Parked(INPUT_REQUIRED, f"code review flagged ({self.runner.display(verdict_file)})",
                             verdict_file.read_text(encoding="utf-8"))
            if round_number == rounds:
                raise Parked(DEFERRED, f"code review not passing after {rounds} rounds ({self.runner.display(verdict_file)})")
            if verdict == FAIL:
                self._fix(item, subject, base, verdict_file)
                gate_log = self._gate_until_green(item, subject, base)
                previous = str(verdict_file)

    def _review(self, role: str, step: str, subject: Subject, verdict_file: Path, values: StepValues) -> str | None:
        before = self.git.head()
        self.runner.attempt(role, step, subject, values | {"verdict_file": str(verdict_file)})
        if self.git.head() != before:
            self.git.reset_to(before)
            return None
        self.git.discard_changes()
        return read_verdict(verdict_file, subject.id)

    def _gate_until_green(self, item: Slice, subject: Subject, base: str) -> Path:
        while True:
            self.git.commit_all(f"chore(autopilot): commit pending work for {subject.id}")
            gate = self._gate(subject, base)
            if gate.ok:
                return gate.log_path
            if item.attempts >= self.settings.caps.max_fix_attempts:
                raise Parked(DEFERRED, "gate still failing: " + "; ".join(gate.findings))
            self._fix(item, subject, base, self._write_findings(subject, gate))

    def _fix(self, item: Slice, subject: Subject, base: str, findings_file: Path) -> None:
        item.attempts += 1
        self.runner.attempt("implementer", "fix", subject, {"base": base, "findings_file": str(findings_file)})

    def _gate(self, subject: Subject, base: str) -> GateResult:
        self.runner.check_caps()
        changed = self.git.changed_files(base)
        if self.git.commits_since(base) == 0 or not changed:
            return GateResult(["no changes since the slice started: empty implementation"])
        gates = replace(self.settings.gates, protected=self.settings.gates.protected + ALWAYS_PROTECTED)
        tampered = tamper_findings(changed, self.git.deleted_files(base), gates)
        if tampered:
            return GateResult(tampered)
        try:
            scripts = self._gate_scripts(subject, base)
        except MissingVerificationBlock as missing:
            return GateResult([str(missing)])
        log_path = self.runner.new_file(subject, "gate", ".log")
        result = run_scripts(scripts, self.settings.root, log_path, self.settings.gates.command_timeout_minutes)
        self.git.discard_changes()
        return result

    def _gate_scripts(self, subject: Subject, base: str) -> list[LabelledScript]:
        scripts = [(f"slice gate: {command}", command) for command in self.settings.gates.slice]
        if not self.settings.gates.verify_spec_block:
            return scripts
        spec_at_base = self.git.show(base, subject.spec)
        block = verification_script(spec_at_base) if spec_at_base else None
        if block is None:
            raise MissingVerificationBlock(f"{subject.spec} has no runnable Verification commands block at {base[:8]}")
        return [(SPEC_GATE_LABEL, block), *scripts]

    def _write_findings(self, subject: Subject, gate: GateResult) -> Path:
        findings_file = self.runner.new_file(subject, "gate-findings")
        details = excerpt(gate.log_path) if gate.log_path else ""
        lines = ["# Driver gate failed", "", *[f"- {finding}" for finding in gate.findings], "", "```", details, "```"]
        findings_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return findings_file

    def _park(self, item: Slice, start: str, parked: Parked) -> None:
        ref = f"{self.settings.branch_prefix}parked/{item.id}-{self.runner.state.run_id}"
        rulings = self.settings.autopilot_dir / RULINGS_FILE
        kept_rulings = rulings.read_text(encoding="utf-8") if rulings.is_file() else None
        kept = self.git.park(start, ref)
        if kept_rulings is not None:
            rulings.write_text(kept_rulings, encoding="utf-8")
        note = f"{parked.reason} (work kept on branch {ref})" if kept else parked.reason
        append_attention(self.settings.autopilot_dir / "ATTENTION.md", item.id, note, parked.details)
        self._finish(item, parked.status, note)

    def _finish(self, item: Slice, status: str, note: str) -> None:
        item.status = status
        item.notes = note
        self.queue.save()
        self.git.commit_all(f"chore(autopilot): {item.id} {status}")

    def _spec_path(self, subject: Subject) -> Path:
        return self.settings.root / subject.spec

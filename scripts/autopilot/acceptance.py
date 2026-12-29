import json
from dataclasses import dataclass, field
from pathlib import Path

from gates import GateResult, run_scripts
from gitops import Git
from queue_store import DONE, INPUT_REQUIRED, Queue, QueueError, Slice, parse_slice, validate_slices
from settings import Settings
from steps import Parked, StepRunner, Subject

ACCEPTANCE_ID = "ACCEPTANCE"
NONE_UNFINISHED = "none"
FULL_GATE_SLICE_PREFIX = "ACCEPT-"
FULL_GATE_SLICE_TITLE = "Make the full gate pass"
Gap = dict[str, object]


class InvalidGaps(ValueError):
    pass


@dataclass
class AcceptanceResult:
    clean: bool
    flagged: str = ""
    error: str = ""
    added: list[Slice] = field(default_factory=list)


class Acceptance:
    def __init__(self, settings: Settings, queue: Queue, git: Git, runner: StepRunner):
        self.settings = settings
        self.queue = queue
        self.git = git
        self.runner = runner

    def run(self) -> AcceptanceResult:
        subject = Subject(ACCEPTANCE_ID, "project acceptance", "")
        gate = self._full_gate(subject)
        gaps_file = self.runner.new_file(subject, "gaps", ".json")
        try:
            self.runner.attempt("acceptance", "acceptance", subject, {
                "gate_log": str(gate.log_path), "gaps_file": str(gaps_file), "parked": self._unfinished(),
            })
        except Parked as parked:
            if parked.status == INPUT_REQUIRED:
                return AcceptanceResult(clean=False, flagged=parked.reason)
            return AcceptanceResult(clean=False, error=parked.reason)
        self.git.commit_all("docs(backlog): record acceptance gaps")
        try:
            added = self._new_slices(_read_gaps(gaps_file))
        except (InvalidGaps, QueueError) as invalid:
            return AcceptanceResult(clean=False, error=f"{invalid} ({gaps_file})")
        if not gate.ok and not added:
            added = [self._full_gate_slice(gate)]
        return AcceptanceResult(clean=gate.ok and not added, added=added)

    def _unfinished(self) -> str:
        unfinished = [f"{item.id} ({item.status})" for item in self.queue.slices if item.status != DONE]
        return ", ".join(unfinished) or NONE_UNFINISHED

    def _full_gate(self, subject: Subject) -> GateResult:
        self.runner.check_caps()
        scripts = [(f"full gate: {command}", command) for command in self.settings.gates.full]
        log_path = self.runner.new_file(subject, "full-gate", ".log")
        result = run_scripts(scripts, self.settings.root, log_path, self.settings.gates.command_timeout_minutes)
        self.git.discard_changes()
        return result

    def _new_slices(self, gaps: list[Gap]) -> list[Slice]:
        reused = sorted(str(gap["id"]) for gap in gaps if gap["id"] in self.queue.ids())
        if reused:
            raise InvalidGaps(f"gap ids must be new, these already exist: {', '.join(reused)}")
        added = [parse_slice({**gap, "spec": self._spec_for(str(gap["id"]))}) for gap in gaps]
        validate_slices(self.queue.slices + added)
        return added

    def _full_gate_slice(self, gate: GateResult) -> Slice:
        slice_id = self._next_full_gate_id()
        notes = "; ".join(gate.findings) + f" (log: {self.runner.display(gate.log_path)})"
        return Slice(id=slice_id, title=FULL_GATE_SLICE_TITLE, spec=self._spec_for(slice_id), notes=notes)

    def _next_full_gate_id(self) -> str:
        number = 1
        while f"{FULL_GATE_SLICE_PREFIX}{number}" in self.queue.ids():
            number += 1
        return f"{FULL_GATE_SLICE_PREFIX}{number}"

    def _spec_for(self, slice_id: str) -> str:
        return f"{self.settings.spec_dir}/{slice_id}.md"


def _read_gaps(gaps_file: Path) -> list[Gap]:
    if not gaps_file.is_file():
        raise InvalidGaps("acceptance wrote no gaps file")
    try:
        raw = json.loads(gaps_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as invalid:
        raise InvalidGaps(f"gaps file is not valid JSON: {invalid}") from invalid
    if not isinstance(raw, list) or not all(_is_gap(gap) for gap in raw):
        raise InvalidGaps("gaps file must be a list of {id, title, deps}")
    return [{"id": gap["id"], "title": gap["title"], "deps": gap.get("deps", [])} for gap in raw]


def _is_gap(gap: object) -> bool:
    return isinstance(gap, dict) and bool(gap.get("id")) and bool(gap.get("title"))

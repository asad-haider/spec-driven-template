import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone

from acceptance import Acceptance
from bash_locator import find_bash
from gates import BASH_MISSING
from gitops import Git, GitError
from pipeline import SlicePipeline
from queue_store import Queue, load_queue
from report import write_report
from settings import Settings
from steps import CapsExceeded, RunState, StepRunner

RUN_ARTIFACTS_PROBE = ".autopilot/probe"
PLACEHOLDER = re.compile(r"<[a-z][^<>\n]*>")
STOP_COMPLETE = "complete: every slice done, acceptance clean"
STOP_PARKED = "stopped: slices parked (see ATTENTION.md); acceptance clean for the finished work"
STOP_ACCEPTANCE_FLAGGED = "stopped: acceptance flagged for a human"
STOP_ACCEPTANCE_UNRESOLVED = "stopped: acceptance rounds exhausted with gaps open"
STOP_CAPS = "stopped: run cap reached"


@dataclass
class Preflight:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def preflight(settings: Settings, git: Git) -> Preflight:
    result = Preflight()
    if not git.is_clean():
        result.errors.append("working tree is not clean; commit or stash first")
    policy = settings.autopilot_dir / "POLICY.md"
    if not policy.is_file():
        result.errors.append("docs/autopilot/POLICY.md is missing; run the plan-autopilot skill first")
    for path in (settings.config_path, policy):
        if path.is_file():
            result.errors += [f"{path.name} still has the placeholder {hit}" for hit in PLACEHOLDER.findall(path.read_text(encoding="utf-8"))]
    if not git.is_ignored(RUN_ARTIFACTS_PROBE):
        result.errors.append("`.autopilot/` is not gitignored; add `/.autopilot/` to .gitignore")
    try:
        load_queue(settings.queue_path)
    except ValueError as invalid:
        result.errors.append(str(invalid))
    gates = settings.gates
    if (gates.verify_spec_block or gates.slice or gates.full) and find_bash() is None:
        result.errors.append(BASH_MISSING)
    for role, profile in settings.role_profiles.items():
        if shutil.which(profile.command[0]) is None:
            result.errors.append(f"role {role}: command '{profile.command[0]}' is not on PATH")
        if not profile.verified:
            result.warnings.append(f"role {role}: profile '{profile.name}' flags are unverified; check them first")
    return result


def run(settings: Settings) -> str:
    git = Git(settings.root)
    queue = load_queue(settings.queue_path)
    state = RunState(run_id=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    _ensure_run_branch(git, settings.branch_prefix, state.run_id)
    state.branch = git.branch()
    stop_reason = STOP_CAPS
    try:
        stop_reason = _loop(settings, queue, git, StepRunner(settings, state, git))
    except CapsExceeded as capped:
        stop_reason = f"{STOP_CAPS}: {capped}"
    finally:
        write_report(settings.autopilot_dir / "REPORT.md", queue, stop_reason, state.run_id, state.steps,
                     state.elapsed_hours())
        _commit_report(git, state.run_id)
    return stop_reason


def _loop(settings: Settings, queue: Queue, git: Git, runner: StepRunner) -> str:
    pipeline = SlicePipeline(settings, queue, git, runner)
    acceptance = Acceptance(settings, queue, git, runner)
    last_problem = ""
    for _ in range(settings.caps.max_acceptance_rounds):
        _build_ready_slices(queue, pipeline)
        result = acceptance.run()
        if result.flagged:
            return f"{STOP_ACCEPTANCE_FLAGGED}: {result.flagged}"
        if result.clean:
            return STOP_COMPLETE if queue.all_done() else STOP_PARKED
        last_problem = result.error or f"{len(result.added)} gap(s) queued"
        if result.added:
            queue.add(result.added)
            queue.save()
            git.commit_all(f"chore(autopilot): queue {len(result.added)} acceptance gap(s)")
    _build_ready_slices(queue, pipeline)
    return f"{STOP_ACCEPTANCE_UNRESOLVED}: {last_problem}"


def _build_ready_slices(queue: Queue, pipeline: SlicePipeline) -> None:
    item = queue.next_ready()
    while item is not None:
        pipeline.run(item)
        item = queue.next_ready()


def _ensure_run_branch(git: Git, prefix: str, run_id: str) -> None:
    if not git.branch().startswith(prefix):
        git.create_branch(f"{prefix}{run_id}")


def _commit_report(git: Git, run_id: str) -> None:
    try:
        git.commit_all(f"chore(autopilot): report for run {run_id}")
    except GitError as error:
        print(f"could not commit the report: {error}", file=sys.stderr)

import time
from dataclasses import dataclass, field
from pathlib import Path

from agent import AgentRun, run_agent
from gitops import Git
from prompts import render
from queue_store import DEFERRED, INPUT_REQUIRED
from settings import Settings

SECONDS_PER_HOUR = 3600


class CapsExceeded(RuntimeError):
    pass


class Parked(Exception):
    def __init__(self, status: str, reason: str, details: str = ""):
        super().__init__(reason)
        self.status = status
        self.reason = reason
        self.details = details


@dataclass
class RunState:
    run_id: str
    branch: str = ""
    started: float = field(default_factory=time.monotonic)
    steps: int = 0

    def elapsed_hours(self) -> float:
        return (time.monotonic() - self.started) / SECONDS_PER_HOUR


@dataclass(frozen=True)
class Subject:
    id: str
    title: str
    spec: str
    notes: str = ""


StepValues = dict[str, str]


class StepRunner:
    def __init__(self, settings: Settings, state: RunState, git: Git):
        self.settings = settings
        self.state = state
        self.git = git
        self.counters: dict[tuple[str, str], int] = {}

    def run_dir(self) -> Path:
        return self.settings.runs_dir / self.state.run_id

    def new_file(self, subject: Subject, name: str, suffix: str = ".md") -> Path:
        key = (subject.id, name)
        self.counters[key] = self.counters.get(key, 0) + 1
        path = self.run_dir() / subject.id / f"{name}-{self.counters[key]}{suffix}"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def flag_file(self, subject: Subject) -> Path:
        return self.run_dir() / subject.id / "flag.md"

    def attempt(self, role: str, step: str, subject: Subject, extra: StepValues | None = None) -> None:
        tries = 1 + self.settings.caps.max_step_retries
        for try_number in range(1, tries + 1):
            run = self._run_once(role, step, subject, extra or {})
            self._restore_run_branch(step)
            flag = self.flag_file(subject)
            if flag.is_file():
                details = flag.read_text(encoding="utf-8", errors="replace")
                raise Parked(INPUT_REQUIRED, f"{step} flagged for a human ({self.display(flag)})", details)
            if run.ok:
                return
            if try_number < tries:
                self.git.discard_changes()
        raise Parked(DEFERRED, f"agent step '{step}' failed {tries} times ({self.display(run.log_path)})")

    def display(self, path: Path) -> str:
        shown = path.relative_to(self.settings.root) if path.is_relative_to(self.settings.root) else path
        return shown.as_posix()

    def check_caps(self) -> None:
        caps = self.settings.caps
        if self.state.steps >= caps.max_steps:
            raise CapsExceeded(f"step cap reached ({caps.max_steps})")
        if self.state.elapsed_hours() >= caps.max_hours:
            raise CapsExceeded(f"time cap reached ({caps.max_hours} h)")

    def _run_once(self, role: str, step: str, subject: Subject, extra: StepValues) -> AgentRun:
        self.check_caps()
        self.state.steps += 1
        return run_agent(
            profile=self.settings.role_profiles[role],
            prompt=render(step, self._values(subject) | extra),
            model=self.settings.role_models.get(role),
            cwd=self.settings.root,
            timeout_minutes=self.settings.caps.step_timeout_minutes,
            log_path=self.new_file(subject, f"{step}-agent", ".log"),
        )

    def _restore_run_branch(self, step: str) -> None:
        if self.git.branch() == self.state.branch:
            return
        self.git.force_switch(self.state.branch)
        raise Parked(DEFERRED, f"agent step '{step}' switched away from the run branch {self.state.branch}")

    def _values(self, subject: Subject) -> StepValues:
        return {
            "slice_id": subject.id,
            "title": subject.title,
            "spec": subject.spec,
            "notes": subject.notes or "none",
            "flag_file": str(self.flag_file(subject)),
        }

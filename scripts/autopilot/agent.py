import time
from dataclasses import dataclass
from pathlib import Path

from processes import run_in_group
from settings import PROMPT_ON_STDIN, Profile

SECONDS_PER_MINUTE = 60


@dataclass(frozen=True)
class AgentRun:
    ok: bool
    timed_out: bool
    seconds: float
    log_path: Path


def build_command(profile: Profile, prompt: str, model: str | None) -> list[str]:
    command = list(profile.command)
    if model:
        command += [arg.replace("{model}", model) for arg in profile.model_args]
    if profile.prompt != PROMPT_ON_STDIN:
        command += [profile.prompt_flag, prompt] if profile.prompt_flag else [prompt]
    return command


def run_agent(profile: Profile, prompt: str, model: str | None, cwd: Path,
              timeout_minutes: float, log_path: Path) -> AgentRun:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    stdin_text = prompt if profile.prompt == PROMPT_ON_STDIN else None
    started = time.monotonic()
    with log_path.open("w", encoding="utf-8") as log:
        result = run_in_group(build_command(profile, prompt, model), cwd, log,
                              timeout_minutes * SECONDS_PER_MINUTE, stdin_text)
    return AgentRun(result.ok, result.timed_out, time.monotonic() - started, log_path)

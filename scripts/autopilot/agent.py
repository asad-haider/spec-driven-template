import time
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from processes import resolve_executable, run_in_group
from settings import PROMPT_ON_STDIN, Profile

SECONDS_PER_MINUTE = 60
BATCH_SHIM_SUFFIXES = (".cmd", ".bat")
PROMPT_FILE_POINTER = "Read the file {path} and follow its instructions exactly. It is the whole task for this session."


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


def is_batch_shim(executable: str) -> bool:
    return PureWindowsPath(executable).suffix.lower() in BATCH_SHIM_SUFFIXES


def prompt_argument(prompt: str, prompt_file: Path, executable: str | None) -> str:
    if executable is not None and is_batch_shim(executable):
        return PROMPT_FILE_POINTER.format(path=prompt_file.as_posix())
    return prompt


def run_agent(profile: Profile, prompt: str, model: str | None, cwd: Path,
              timeout_minutes: float, log_path: Path) -> AgentRun:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    prompt_file = log_path.with_suffix(".prompt.md")
    prompt_file.write_text(prompt, encoding="utf-8", newline="\n")
    stdin_text = prompt if profile.prompt == PROMPT_ON_STDIN else None
    argument = prompt_argument(prompt, prompt_file, resolve_executable(profile.command[0]))
    started = time.monotonic()
    with log_path.open("w", encoding="utf-8", newline="\n") as log:
        result = run_in_group(build_command(profile, argument, model), cwd, log,
                              timeout_minutes * SECONDS_PER_MINUTE, stdin_text)
    return AgentRun(result.ok, result.timed_out, time.monotonic() - started, log_path)

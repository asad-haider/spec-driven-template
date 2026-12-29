import os
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

KILL_GRACE_SECONDS = 10


@dataclass(frozen=True)
class ProcessResult:
    exit_code: int | None
    timed_out: bool
    missing_command: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


def run_in_group(command: list[str], cwd: Path, log: TextIO, timeout_seconds: float,
                 stdin_text: str | None = None) -> ProcessResult:
    try:
        process = subprocess.Popen(
            command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, text=True,
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
            start_new_session=True,
        )
    except FileNotFoundError:
        log.write(f"command not found: {command[0]}\n")
        return ProcessResult(exit_code=None, timed_out=False, missing_command=True)
    try:
        process.communicate(input=stdin_text, timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        _kill_group(process)
        return ProcessResult(exit_code=None, timed_out=True)
    _kill_group(process)
    return ProcessResult(exit_code=process.returncode, timed_out=False)


def _kill_group(process: subprocess.Popen) -> None:
    _signal_group(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=KILL_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        pass
    _signal_group(process.pid, signal.SIGKILL)
    process.wait()


def _signal_group(pid: int, kill_signal: signal.Signals) -> None:
    try:
        os.killpg(pid, kill_signal)
    except (ProcessLookupError, PermissionError):
        return

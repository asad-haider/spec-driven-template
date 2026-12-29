import os
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

IS_WINDOWS = sys.platform == "win32"
KILL_GRACE_SECONDS = 10
TEXT_ENCODING = "utf-8"


@dataclass(frozen=True)
class ProcessResult:
    exit_code: int | None
    timed_out: bool
    missing_command: bool = False

    @property
    def ok(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


def resolve_executable(name: str) -> str | None:
    return shutil.which(name)


def run_in_group(command: list[str], cwd: Path, log: TextIO, timeout_seconds: float,
                 stdin_text: str | None = None) -> ProcessResult:
    executable = resolve_executable(command[0])
    if executable is None:
        log.write(f"command not found: {command[0]}\n")
        return ProcessResult(exit_code=None, timed_out=False, missing_command=True)
    process = subprocess.Popen(
        [executable, *command[1:]], cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
        text=True, encoding=TEXT_ENCODING, errors="replace",
        stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
        start_new_session=not IS_WINDOWS,
    )
    tree = _ProcessTree(process)
    try:
        process.communicate(input=stdin_text, timeout=timeout_seconds)
    except subprocess.TimeoutExpired:
        tree.kill()
        return ProcessResult(exit_code=None, timed_out=True)
    tree.kill()
    return ProcessResult(exit_code=process.returncode, timed_out=False)


class _ProcessTree:
    def __init__(self, process: subprocess.Popen):
        self.process = process
        self.job = _WindowsJob.attach(process.pid) if IS_WINDOWS else None

    def kill(self) -> None:
        if IS_WINDOWS:
            self._kill_windows()
        else:
            self._kill_posix()
        self.process.wait()

    def _kill_posix(self) -> None:
        _signal_group(self.process.pid, signal.SIGTERM)
        try:
            self.process.wait(timeout=KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            pass
        _signal_group(self.process.pid, signal.SIGKILL)

    def _kill_windows(self) -> None:
        if self.job is not None and self.job.terminate():
            return
        if self.process.poll() is None:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)],
                           capture_output=True, check=False)


def _signal_group(pid: int, kill_signal: int) -> None:
    try:
        os.killpg(pid, kill_signal)
    except (ProcessLookupError, PermissionError):
        return


class _WindowsJob:
    PROCESS_SET_QUOTA = 0x0100
    PROCESS_TERMINATE = 0x0001

    def __init__(self, kernel32, handle):
        self.kernel32 = kernel32
        self.handle = handle

    @classmethod
    def attach(cls, pid: int) -> "_WindowsJob | None":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.CreateJobObjectW.argtypes = (wintypes.LPVOID, wintypes.LPCWSTR)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        kernel32.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return None
        process = kernel32.OpenProcess(cls.PROCESS_SET_QUOTA | cls.PROCESS_TERMINATE, False, pid)
        assigned = bool(process) and bool(kernel32.AssignProcessToJobObject(job, process))
        if process:
            kernel32.CloseHandle(process)
        if not assigned:
            kernel32.CloseHandle(job)
            return None
        return cls(kernel32, job)

    def terminate(self) -> bool:
        terminated = bool(self.kernel32.TerminateJobObject(self.handle, 1))
        self.kernel32.CloseHandle(self.handle)
        return terminated

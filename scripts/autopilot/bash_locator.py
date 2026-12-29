import os
import shutil
from pathlib import Path, PureWindowsPath

from processes import IS_WINDOWS

BASH_OVERRIDE_ENV = "AUTOPILOT_BASH"
WINDOWS_BASH = "bash.exe"
WSL_LAUNCHER_DIRS = ("system32", "windowsapps")
GIT_BASH_SUBPATHS = (Path("bin") / WINDOWS_BASH, Path("usr") / "bin" / WINDOWS_BASH)
GIT_ROOT_SEARCH_DEPTH = 3
NOT_FOUND_HINT = f"install Git for Windows (Git Bash) or set {BASH_OVERRIDE_ENV} to a bash executable"


def find_bash() -> str | None:
    override = os.environ.get(BASH_OVERRIDE_ENV)
    if override:
        return override if Path(override).is_file() else None
    if not IS_WINDOWS:
        return shutil.which("bash")
    return first_git_bash(_path_candidates() + _git_install_candidates())


def first_git_bash(candidates: list[Path]) -> str | None:
    for candidate in candidates:
        if not is_wsl_launcher(str(candidate)) and candidate.is_file():
            return str(candidate)
    return None


def is_wsl_launcher(path: str) -> bool:
    return any(part.lower() in WSL_LAUNCHER_DIRS for part in PureWindowsPath(path).parts)


def _path_candidates() -> list[Path]:
    return [Path(folder) / WINDOWS_BASH for folder in os.environ.get("PATH", "").split(os.pathsep) if folder]


def _git_install_candidates() -> list[Path]:
    git = shutil.which("git")
    if git is None:
        return []
    roots = list(Path(git).resolve().parents)[:GIT_ROOT_SEARCH_DEPTH]
    return [root / subpath for root in roots for subpath in GIT_BASH_SUBPATHS]

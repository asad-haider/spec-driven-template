import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


class Git:
    def __init__(self, root: Path):
        self.root = root

    def head(self) -> str:
        return self._run("rev-parse", "HEAD")

    def branch(self) -> str:
        return self._run("rev-parse", "--abbrev-ref", "HEAD")

    def is_clean(self) -> bool:
        return self._run("status", "--porcelain") == ""

    def create_branch(self, name: str) -> None:
        self._run("switch", "-c", name)

    def force_switch(self, name: str) -> None:
        self._run("switch", "-f", name)

    def show(self, ref: str, path: str) -> str | None:
        result = self._raw("show", f"{ref}:{path}")
        return result.stdout if result.returncode == 0 else None

    def commit_all(self, message: str) -> bool:
        if self.is_clean():
            return False
        self._run("add", "-A")
        self._run("commit", "-q", "-m", message)
        return True

    def commits_since(self, base: str) -> int:
        return int(self._run("rev-list", "--count", f"{base}..HEAD"))

    def changed_files(self, base: str) -> list[str]:
        return self._lines("diff", "--no-renames", "--name-only", f"{base}..HEAD")

    def deleted_files(self, base: str) -> list[str]:
        return self._lines("diff", "--no-renames", "--name-only", "--diff-filter=D", f"{base}..HEAD")

    def reset_to(self, ref: str) -> None:
        self._run("reset", "-q", "--hard", ref)
        self._run("clean", "-q", "-fd")

    def discard_changes(self) -> None:
        self.reset_to("HEAD")

    def park(self, base: str, ref: str) -> bool:
        has_work = self.head() != base
        if has_work:
            self._run("branch", "-f", ref, "HEAD")
        self.reset_to(base)
        return has_work

    def is_ignored(self, path: str) -> bool:
        return self._raw("check-ignore", "-q", path).returncode == 0

    def _lines(self, *args: str) -> list[str]:
        output = self._run(*args)
        return [line for line in output.splitlines() if line]

    def _run(self, *args: str) -> str:
        result = self._raw(*args)
        if result.returncode != 0:
            raise GitError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
        return result.stdout.strip()

    def _raw(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=self.root, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", check=False)

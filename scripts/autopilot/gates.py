import re
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path

from bash_locator import NOT_FOUND_HINT, find_bash
from processes import run_in_group
from settings import Gates

SECONDS_PER_MINUTE = 60
EXCERPT_LINES = 80
VERIFICATION_HEADING = re.compile(r"^#{2,4}\s+Verification commands\s*$")
HEADING = re.compile(r"^#{1,4}\s+\S")
FENCE = "```"
BASH_MISSING = f"bash not found: {NOT_FOUND_HINT}"

LabelledScript = tuple[str, str]


@dataclass
class GateResult:
    findings: list[str] = field(default_factory=list)
    log_path: Path | None = None

    @property
    def ok(self) -> bool:
        return not self.findings


def verification_script(spec_text: str) -> str | None:
    lines = _fenced_lines_in_verification_section(spec_text.splitlines())
    return "\n".join(lines) if any(map(_is_command, lines)) else None


def _fenced_lines_in_verification_section(lines: list[str]) -> list[str]:
    collected, in_section, in_fence = [], False, False
    for line in lines:
        if line.strip().startswith(FENCE):
            in_fence = not in_fence
            continue
        if in_fence:
            if in_section:
                collected.append(line)
            continue
        if VERIFICATION_HEADING.match(line):
            in_section = True
        elif HEADING.match(line) and in_section:
            break
    return collected


def tamper_findings(changed: list[str], deleted: list[str], gates: Gates) -> list[str]:
    findings = [f"protected path changed: {path}" for path in changed if _matches(path, gates.protected)]
    findings += [f"test file deleted: {path}" for path in deleted if _matches(path, gates.test_globs)]
    return findings


def run_scripts(scripts: list[LabelledScript], cwd: Path, log_path: Path, timeout_minutes: int) -> GateResult:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    bash = find_bash()
    with log_path.open("w", encoding="utf-8", newline="\n") as log:
        if bash is None:
            log.write(f"{BASH_MISSING}\n")
            return GateResult([BASH_MISSING], log_path)
        for number, (label, script) in enumerate(scripts, start=1):
            log.write(f"### {label}\n")
            log.flush()
            script_file = _write_script(log_path, number, script)
            failure = _run_one(bash, label, script_file, cwd, log, timeout_minutes * SECONDS_PER_MINUTE)
            if failure:
                return GateResult([failure], log_path)
    return GateResult([], log_path)


def excerpt(log_path: Path) -> str:
    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[-EXCERPT_LINES:])


def _write_script(log_path: Path, number: int, script: str) -> Path:
    script_file = log_path.with_name(f"{log_path.stem}-{number}.sh")
    with script_file.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(script.replace("\r\n", "\n") + "\n")
    return script_file


def _run_one(bash: str, label: str, script_file: Path, cwd: Path, log, timeout: float) -> str | None:
    result = run_in_group([bash, "-x", "-e", "-o", "pipefail", script_file.as_posix()], cwd, log, timeout)
    if result.timed_out:
        return f"{label} timed out"
    if not result.ok:
        return f"{label} failed (exit {result.exit_code})"
    return None


def _is_command(line: str) -> bool:
    stripped = line.strip()
    return bool(stripped) and not stripped.startswith("#")


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    return any(fnmatchcase(path, pattern) or fnmatchcase(f"/{path}", pattern) for pattern in patterns)

import json
import os
import subprocess
import sys
import time
from pathlib import Path

HANG_SECONDS = 30

DEFAULT_ACTIONS = {"spec-review": "PASS", "code-review": "PASS", "acceptance": "[]"}
HEADER_KEYS = ("STEP", "SLICE_ID", "SPEC", "VERDICT_FILE", "FLAG_FILE", "FINDINGS_FILE", "GAPS_FILE", "PARKED", "PREVIOUS_VERDICT")


def main() -> int:
    prompt = sys.stdin.buffer.read().decode("utf-8") if len(sys.argv) < 2 else sys.argv[-1]
    header = _header(prompt)
    scenario_path = Path(os.environ["FAKE_SCENARIO"])
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    step = header["STEP"]
    call = _next_call(scenario_path, step)
    action = _action(scenario, step, header.get("SLICE_ID", ""), call)
    if action == "flag":
        _write(Path(header["FLAG_FILE"]), "Decide between A and B.\n")
        return 0
    if action == "crash":
        return 3
    if action == "hang":
        time.sleep(HANG_SECONDS)
    HANDLERS[step](header, action)
    return 0


def _header(prompt: str) -> dict[str, str]:
    values = {}
    for line in prompt.splitlines():
        key, _, value = line.partition(": ")
        if key in HEADER_KEYS and key not in values:
            values[key] = value.strip()
    return values


def _next_call(scenario_path: Path, step: str) -> int:
    counter_path = scenario_path.with_suffix(".calls.json")
    calls = json.loads(counter_path.read_text(encoding="utf-8")) if counter_path.exists() else {}
    calls[step] = calls.get(step, 0) + 1
    _write(counter_path, json.dumps(calls))
    return calls[step]


def _action(scenario: dict, step: str, slice_id: str, call: int) -> str:
    entry = scenario.get(slice_id, {}).get(step, DEFAULT_ACTIONS.get(step, "ok"))
    if isinstance(entry, list):
        return entry[min(call, len(entry)) - 1]
    return entry


def _write_spec(header: dict[str, str], action: str) -> None:
    slice_id = header["SLICE_ID"]
    spec = Path(header["SPEC"])
    spec.parent.mkdir(parents=True, exist_ok=True)
    _write(spec, (
        f"# {slice_id}\n\n**Status:** approved\n\n### Verification commands\n\n```bash\n# slice gate\n"
        f'head -1 src/{slice_id}.txt | grep -qx ok\n```\n\n### Files to touch\n\n- `src/{slice_id}.txt`\n'
    ))
    _commit(f"docs(spec): {slice_id}")


def _revise_spec(header: dict[str, str], action: str) -> None:
    with Path(header["SPEC"]).open("a", encoding="utf-8", newline="\n") as spec:
        spec.write("\nRevised after review.\n")
    _commit(f"docs(spec): revise {header['SLICE_ID']}")


def _write_verdict(header: dict[str, str], action: str) -> None:
    mode = "spec" if header["STEP"] == "spec-review" else "implementation"
    verdict = action.removeprefix("commit_")
    _write(Path(header["VERDICT_FILE"]),
           f"review-slice {mode} {header['SLICE_ID']}: {verdict}\nprevious: {header.get('PREVIOUS_VERDICT', '')}\n")
    if action.startswith("commit_"):
        _write(Path("reviewer-edit.txt"), "a reviewer must not commit\n")
        _commit("chore: reviewer edit")


def _implement(header: dict[str, str], action: str) -> None:
    slice_id = header["SLICE_ID"]
    if action == "empty":
        return
    if action == "delete_test":
        Path("tests/existing_test.py").unlink()
    if action == "touch_protected":
        _write(Path("protected.cfg"), "loosened\n")
    if action == "weaken_spec":
        spec = Path(header["SPEC"])
        _write(spec, spec.read_text(encoding="utf-8").replace(f"head -1 src/{slice_id}.txt | grep -qx ok", "true"))
    if action == "switch_branch":
        subprocess.run(["git", "switch", "-q", "-c", "rogue"], check=True)
    Path("src").mkdir(exist_ok=True)
    _write(Path(f"src/{slice_id}.txt"), "bad\n" if action in ("broken", "weaken_spec") else "ok\n")
    _commit(f"feat: {slice_id}")


def _fix(header: dict[str, str], action: str) -> None:
    if action == "noop":
        return
    target = Path(f"src/{header['SLICE_ID']}.txt")
    previous_fixes = target.read_text(encoding="utf-8").count("fixed") if target.exists() else 0
    _write(target, "ok\n" + "fixed\n" * (previous_fixes + 1))
    _commit(f"fix: {header['SLICE_ID']}")


def _acceptance(header: dict[str, str], action: str) -> None:
    gaps_file = Path(header["GAPS_FILE"])
    _write(gaps_file.with_suffix(".parked"), header.get("PARKED", ""))
    _write(gaps_file, action)


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def _commit(message: str) -> None:
    subprocess.run(["git", "add", "-A"], check=True)
    subprocess.run(["git", "commit", "-q", "-m", message], check=True)


HANDLERS = {
    "spec": _write_spec,
    "spec-fix": _revise_spec,
    "spec-review": _write_verdict,
    "code-review": _write_verdict,
    "implement": _implement,
    "fix": _fix,
    "acceptance": _acceptance,
}

if __name__ == "__main__":
    sys.exit(main())

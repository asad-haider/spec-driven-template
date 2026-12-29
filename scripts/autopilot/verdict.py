import re
from pathlib import Path

PASS = "PASS"
FAIL = "FAIL"
FLAG = "FLAG"
VERDICT_LINE = r"^\s*review-slice\s+\S+\s+{slice_id}\s*:\s*(PASS|FAIL|FLAG)\s*$"
BLOCKING_COUNT = re.compile(r"\b(?:Critical|Important):\s*[1-9]")
OPEN_BLOCKING_FINDING = re.compile(r"^\s*-\s*\[(?:Critical|Important)\](?!.*(?<!NOT )ADDRESSED)", re.MULTILINE)


def read_verdict(path: Path, slice_id: str) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    pattern = re.compile(VERDICT_LINE.format(slice_id=re.escape(slice_id)), re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return None
    verdict = match.group(1)
    return FAIL if verdict == PASS and _lists_open_blocking_finding(text[match.end():]) else verdict


def _lists_open_blocking_finding(verdict_block: str) -> bool:
    return bool(BLOCKING_COUNT.search(verdict_block) or OPEN_BLOCKING_FINDING.search(verdict_block))

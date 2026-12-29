import re
from pathlib import Path

PASS = "PASS"
FAIL = "FAIL"
FLAG = "FLAG"
VERDICT_LINE = r"^\s*review-slice\s+\S+\s+{slice_id}\s*:\s*(PASS|FAIL|FLAG)\s*$"


def read_verdict(path: Path, slice_id: str) -> str | None:
    if not path.is_file():
        return None
    pattern = re.compile(VERDICT_LINE.format(slice_id=re.escape(slice_id)), re.MULTILINE)
    match = pattern.search(path.read_text(encoding="utf-8", errors="replace"))
    return match.group(1) if match else None

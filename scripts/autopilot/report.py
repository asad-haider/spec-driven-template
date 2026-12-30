from datetime import datetime, timezone
from pathlib import Path

from queue_store import Queue

ATTENTION_HEADER = "# Needs a human\n\nItems the autopilot parked: a flag needs a decision, a deferred slice ran out of attempts. Resolve each, then set the slice back to `todo`.\n"
REPORT_COLUMNS = ("Slice", "Status", "Fix attempts", "Review rounds", "Notes")


def append_attention(path: Path, slice_id: str, note: str, details: str) -> None:
    if not path.is_file():
        path.write_text(ATTENTION_HEADER, encoding="utf-8", newline="\n")
    quoted = "".join(f"  > {line}\n" for line in details.strip().splitlines())
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(f"\n- {_timestamp()} **{slice_id}**: {note}\n{quoted}")


def write_report(path: Path, queue: Queue, stop_reason: str, run_id: str, steps: int, hours: float) -> None:
    rows = [_row(item.id, item.status, item.attempts, item.review_rounds, item.notes) for item in queue.slices]
    lines = [
        "# Autopilot report",
        "",
        f"- Run: `{run_id}`, finished {_timestamp()}",
        f"- Stop reason: **{stop_reason}**",
        f"- Agent steps: {steps}; wall clock: {hours:.2f} h",
        "- Decisions taken without a human: `docs/autopilot/RULINGS.md`. Items for a human: `docs/autopilot/ATTENTION.md`.",
        "- Run logs (not committed): `.autopilot/runs/`.",
        "",
        _row(*REPORT_COLUMNS),
        _row(*("---",) * len(REPORT_COLUMNS)),
        *rows,
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def _row(*cells) -> str:
    return "| " + " | ".join(str(cell).replace("|", "/") for cell in cells) + " |"


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

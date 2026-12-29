import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath

TODO = "todo"
DONE = "done"
DEFERRED = "deferred"
INPUT_REQUIRED = "input-required"
STATUSES = (TODO, DONE, DEFERRED, INPUT_REQUIRED)
QUEUE_VERSION = 1
SLICE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class QueueError(ValueError):
    pass


@dataclass
class Slice:
    id: str
    title: str
    spec: str
    deps: list[str] = field(default_factory=list)
    status: str = TODO
    attempts: int = 0
    review_rounds: int = 0
    notes: str = ""


@dataclass
class Queue:
    path: Path
    slices: list[Slice]

    def ids(self) -> set[str]:
        return {item.id for item in self.slices}

    def next_ready(self) -> Slice | None:
        done = {item.id for item in self.slices if item.status == DONE}
        for item in self.slices:
            if item.status == TODO and all(dep in done for dep in item.deps):
                return item
        return None

    def all_done(self) -> bool:
        return all(item.status == DONE for item in self.slices)

    def add(self, new_slices: list[Slice]) -> None:
        validate_slices(self.slices + new_slices)
        self.slices.extend(new_slices)

    def save(self) -> None:
        payload = {"version": QUEUE_VERSION, "slices": [asdict(item) for item in self.slices]}
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


def load_queue(path: Path) -> Queue:
    if not path.is_file():
        raise QueueError(f"missing queue file: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as invalid:
        raise QueueError(f"queue file is not valid JSON: {invalid}") from invalid
    if raw.get("version") != QUEUE_VERSION:
        raise QueueError(f"unsupported queue version: {raw.get('version')}")
    slices = [parse_slice(entry) for entry in raw.get("slices", [])]
    validate_slices(slices)
    return Queue(path=path, slices=slices)


def parse_slice(entry: dict) -> Slice:
    missing = [key for key in ("id", "title", "spec") if not entry.get(key)]
    if missing:
        raise QueueError(f"slice {entry.get('id', '?')} is missing {', '.join(missing)}")
    deps = entry.get("deps", [])
    if not isinstance(deps, list) or not all(isinstance(dep, str) for dep in deps):
        raise QueueError(f"slice {entry['id']} deps must be a list of ids")
    known = Slice.__dataclass_fields__
    return Slice(**{key: value for key, value in entry.items() if key in known})


def validate_slices(slices: list[Slice]) -> None:
    ids = [item.id for item in slices]
    duplicates = {slice_id for slice_id in ids if ids.count(slice_id) > 1}
    if duplicates:
        raise QueueError(f"duplicate slice ids: {', '.join(sorted(duplicates))}")
    for item in slices:
        _validate_one(item, set(ids))
    _reject_cycles(slices)


def _validate_one(item: Slice, ids: set[str]) -> None:
    if not SLICE_ID.match(item.id):
        raise QueueError(f"slice id '{item.id}' must match {SLICE_ID.pattern}")
    if item.status not in STATUSES:
        raise QueueError(f"slice {item.id} has invalid status '{item.status}'")
    if not _is_inside_repo(item.spec):
        raise QueueError(f"slice {item.id} spec must be a path inside the repo: {item.spec}")
    unknown = [dep for dep in item.deps if dep not in ids]
    if unknown:
        raise QueueError(f"slice {item.id} depends on unknown {', '.join(unknown)}")


def _is_inside_repo(spec: str) -> bool:
    posix, windows = PurePosixPath(spec), PureWindowsPath(spec)
    escapes = ".." in posix.parts or ".." in windows.parts
    return not (posix.is_absolute() or windows.is_absolute() or windows.drive or escapes)


def _reject_cycles(slices: list[Slice]) -> None:
    deps = {item.id: item.deps for item in slices}
    finished: set[str] = set()

    def visit(slice_id: str, path: tuple[str, ...]) -> None:
        if slice_id in path:
            raise QueueError(f"dependency cycle: {' -> '.join(path + (slice_id,))}")
        if slice_id in finished:
            return
        for dep in deps[slice_id]:
            visit(dep, path + (slice_id,))
        finished.add(slice_id)

    for slice_id in deps:
        visit(slice_id, ())

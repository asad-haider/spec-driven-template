import json
import subprocess
import sys
import tempfile
from pathlib import Path

from queue_store import QUEUE_VERSION
from settings import load_settings

FAKE_AGENT = Path(__file__).resolve().parent / "fake_agent.py"
PROFILES = Path(__file__).resolve().parents[1] / "profiles.toml"
FAKE_PROFILE = f"[profiles.fake]\ncommand = [{json.dumps(sys.executable)}, {json.dumps(str(FAKE_AGENT))}]\n"
ROLES_ON_FAKE = "[roles]\n" + "".join(
    f'{role} = "fake"\n' for role in ("writer", "spec_reviewer", "implementer", "code_reviewer", "acceptance")
)

SliceRow = dict[str, object]


def slice_row(slice_id: str, deps: list[str] | None = None) -> SliceRow:
    return {"id": slice_id, "title": f"slice {slice_id}", "spec": f"docs/specs/{slice_id}.md", "deps": deps or []}


class FakeProject:
    def __init__(self, rows: list[SliceRow], run_options: str = "", gates: str = ""):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        base = Path(self._tmp.name)
        self.root = base / "project"
        self.scenario_path = base / "scenario.json"
        self.scenario_path.write_text("{}", encoding="utf-8")
        self._seed(rows, run_options, gates)

    def close(self) -> None:
        self._tmp.cleanup()

    def scenario(self, scenario: dict) -> None:
        self.scenario_path.write_text(json.dumps(scenario), encoding="utf-8")

    def settings(self):
        return load_settings(self.root, self.root / "docs/autopilot/config.toml", PROFILES)

    def queue_rows(self) -> dict[str, SliceRow]:
        raw = json.loads((self.root / "docs/autopilot/queue.json").read_text(encoding="utf-8"))
        return {row["id"]: row for row in raw["slices"]}

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8", check=True)
        return result.stdout.strip()

    def _seed(self, rows: list[SliceRow], run_options: str, gates: str) -> None:
        autopilot = self.root / "docs" / "autopilot"
        autopilot.mkdir(parents=True)
        (self.root / "tests").mkdir()
        _write(self.root / "tests" / "existing_test.py", "def test_existing():\n    assert True\n")
        _write(self.root / ".gitignore", "/.autopilot/\n")
        _write(autopilot / "POLICY.md", "# Policy\n")
        _write(autopilot / "queue.json", json.dumps({"version": QUEUE_VERSION, "slices": rows}))
        timeout = "" if "step_timeout_minutes" in run_options else "step_timeout_minutes = 1"
        config = f"[run]\n{timeout}\n{run_options}\n{ROLES_ON_FAKE}\n[gates]\n{gates}\n{FAKE_PROFILE}"
        _write(autopilot / "config.toml", config)
        self.git("init", "-q", "-b", "main")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.email", "autopilot@example.com")
        self.git("config", "user.name", "autopilot test")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "seed")


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")

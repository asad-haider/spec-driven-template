import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

from agent import PROMPT_FILE_POINTER, build_command, prompt_argument
from bash_locator import first_git_bash
from gates import run_scripts, tamper_findings, verification_script
from processes import run_in_group
from queue_store import Queue, QueueError, Slice, load_queue
from settings import ConfigError, Gates, Profile, load_settings
from verdict import read_verdict

SPEC_WITH_BLOCK = """### Acceptance criteria

- something

### Verification commands

```bash
# slice gate
cd backend && npm test -- users.test.ts
npm run lint
```

### Files to touch
"""


class VerificationScriptTest(unittest.TestCase):
    def test_extracts_the_fenced_block_under_the_heading(self):
        self.assertIn("cd backend && npm test -- users.test.ts\nnpm run lint", verification_script(SPEC_WITH_BLOCK))

    def test_returns_none_for_a_missing_or_comment_only_block(self):
        comment_only = "### Verification commands\n\n```bash\n# nothing yet\n```\n"
        for spec in ("### Objective\n\ntext\n", comment_only):
            with self.subTest(spec=spec):
                self.assertIsNone(verification_script(spec))


class TamperTest(unittest.TestCase):
    def test_flags_protected_config_and_deleted_tests_only(self):
        gates = Gates(protected=(".github/*", "jest.config.*"))
        findings = tamper_findings(
            changed=["src/a.ts", "jest.config.js", ".github/ci.yml"],
            deleted=["src/a.test.ts", "src/old.ts"],
            gates=gates,
        )
        self.assertEqual(findings, [
            "protected path changed: jest.config.js",
            "protected path changed: .github/ci.yml",
            "test file deleted: src/a.test.ts",
        ])


class VerdictTest(unittest.TestCase):
    def test_reads_the_verdict_line_for_this_slice_only(self):
        cases = {
            "review-slice implementation USR-1: PASS": "PASS",
            "review-slice spec USR-1: FAIL": "FAIL",
            "review-slice implementation USR-1: FLAG": "FLAG",
            "review-slice implementation USR-1: maybe": None,
            "review-slice implementation USR-2: PASS": None,
            "> quoted: review-slice implementation USR-1: PASS": None,
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "verdict.md"
            for text, expected in cases.items():
                path.write_text(f"{text}\nCritical: 0\n", encoding="utf-8")
                with self.subTest(text=text):
                    self.assertEqual(read_verdict(path, "USR-1"), expected)
            self.assertIsNone(read_verdict(Path(tmp) / "absent.md", "USR-1"))

    def test_downgrades_a_pass_that_lists_a_blocking_finding(self):
        cases = {
            "Critical: 0 · Important: 1 · Minor: 0 · Not verified: 0\n": "FAIL",
            "Critical: 0 · Important: 0 · Minor: 2 · Not verified: 0\n\n- [Critical] src/a.ts: x\n": "FAIL",
            "Critical: 0 · Important: 0 · Minor: 1 · Not verified: 0\n\n- [Minor] src/a.ts: x\n": "PASS",
            "Critical: 0 · Important: 0 · Minor: 0 · Not verified: 0\n\n- [Important] src/a.ts: x → ADDRESSED\n": "PASS",
            "Critical: 0 · Important: 0 · Minor: 0 · Not verified: 0\n\n- [Important] src/a.ts: x → NOT ADDRESSED\n": "FAIL",
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "verdict.md"
            for findings, expected in cases.items():
                path.write_text(f"- [Critical] earlier round → ADDRESSED\nreview-slice implementation USR-1: PASS\n{findings}",
                                encoding="utf-8")
                with self.subTest(findings=findings):
                    self.assertEqual(read_verdict(path, "USR-1"), expected)


class BuildCommandTest(unittest.TestCase):
    def test_places_model_args_then_the_prompt(self):
        profile = Profile("x", ("tool", "run"), ("--model", "{model}"))
        self.assertEqual(build_command(profile, "do it", "p/m"), ["tool", "run", "--model", "p/m", "do it"])

    def test_passes_the_prompt_after_its_flag_and_omits_model_args_without_a_model(self):
        profile = Profile("x", ("tool",), ("--model", "{model}"), prompt_flag="-p")
        self.assertEqual(build_command(profile, "do it", None), ["tool", "-p", "do it"])


class PromptArgumentTest(unittest.TestCase):
    def test_points_a_windows_batch_shim_at_the_prompt_file(self):
        prompt_file = Path("runs/A/implement-agent-1.prompt.md")
        cases = {"C:/npm/pi.CMD": PROMPT_FILE_POINTER.format(path=prompt_file.as_posix()),
                 "C:/tools/claude.exe": "do it", "/usr/local/bin/pi": "do it", None: "do it"}
        for executable, expected in cases.items():
            with self.subTest(executable=executable):
                self.assertEqual(prompt_argument("do it", prompt_file, executable), expected)


class BashLocatorTest(unittest.TestCase):
    def test_skips_wsl_launchers_and_picks_the_first_real_bash(self):
        with tempfile.TemporaryDirectory() as tmp:
            launchers = [Path(tmp) / "Windows" / "System32" / "bash.exe", Path(tmp) / "WindowsApps" / "bash.exe"]
            git_bash = Path(tmp) / "Git" / "bin" / "bash.exe"
            for path in (*launchers, git_bash):
                path.parent.mkdir(parents=True)
                path.write_text("", encoding="utf-8")
            missing = Path(tmp) / "absent" / "bash.exe"
            self.assertEqual(first_git_bash([*launchers, missing, git_bash]), str(git_bash))
            self.assertIsNone(first_git_bash(launchers))


class GateScriptTest(unittest.TestCase):
    def test_runs_a_verification_block_checked_out_with_crlf_line_endings(self):
        spec = "### Verification commands\r\n\r\n```bash\r\ntest -d .\r\ntrue\r\n```\r\n"
        with tempfile.TemporaryDirectory() as tmp:
            result = run_scripts([("spec", verification_script(spec))], Path(tmp), Path(tmp) / "gate.log", 1)
            self.assertTrue(result.ok, (Path(tmp) / "gate.log").read_text(encoding="utf-8"))


GRANDCHILD_SURVIVAL_SECONDS = 2
SPAWNER = """
import subprocess, sys, time
subprocess.Popen([sys.executable, "-c", "import time, pathlib; time.sleep({delay}); pathlib.Path({marker!r}).write_text('alive')"])
time.sleep(30)
"""


class ProcessTreeTest(unittest.TestCase):
    def test_a_timed_out_step_takes_its_grandchildren_down_with_it(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            marker = Path(tmp) / "survived"
            script = SPAWNER.format(delay=GRANDCHILD_SURVIVAL_SECONDS, marker=str(marker))
            with (Path(tmp) / "run.log").open("w", encoding="utf-8") as log:
                result = run_in_group([sys.executable, "-c", script], Path(tmp), log, timeout_seconds=1)
            time.sleep(GRANDCHILD_SURVIVAL_SECONDS + 1)
            self.assertTrue(result.timed_out)
            self.assertFalse(marker.exists())


class QueueTest(unittest.TestCase):
    def test_next_ready_skips_slices_whose_deps_are_not_done(self):
        queue = Queue(Path("unused"), [
            Slice("A", "a", "a.md", status="deferred"),
            Slice("B", "b", "b.md", deps=["A"]),
            Slice("C", "c", "c.md"),
        ])
        self.assertEqual(queue.next_ready().id, "C")

    def test_rejects_invalid_queues(self):
        cases = {
            "duplicate ids": [{"id": "A", "title": "a", "spec": "a"}, {"id": "A", "title": "a", "spec": "a"}],
            "unknown dependency": [{"id": "A", "title": "a", "spec": "a", "deps": ["Z"]}],
            "invalid status": [{"id": "A", "title": "a", "spec": "a", "status": "maybe"}],
            "missing spec": [{"id": "A", "title": "a"}],
            "cycle": [{"id": "A", "title": "a", "spec": "a", "deps": ["B"]},
                      {"id": "B", "title": "b", "spec": "b", "deps": ["A"]}],
            "self dependency": [{"id": "A", "title": "a", "spec": "a", "deps": ["A"]}],
            "unsafe id": [{"id": "../A", "title": "a", "spec": "a"}],
            "spec outside the repo": [{"id": "A", "title": "a", "spec": "../a.md"}],
            "windows spec outside the repo": [{"id": "A", "title": "a", "spec": "..\\a.md"}],
            "windows absolute spec": [{"id": "A", "title": "a", "spec": "C:/specs/a.md"}],
            "deps not a list": [{"id": "A", "title": "a", "spec": "a", "deps": "B"}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "queue.json"
            for name, slices in cases.items():
                path.write_text(json.dumps({"version": 1, "slices": slices}), encoding="utf-8")
                with self.subTest(case=name), self.assertRaises(QueueError):
                    load_queue(path)


class SettingsTest(unittest.TestCase):
    def test_rejects_unknown_keys_and_non_positive_caps(self):
        roles = "[roles]\n" + "".join(f'{role} = "pi"\n' for role in
                                      ("writer", "spec_reviewer", "implementer", "code_reviewer", "acceptance"))
        profiles = Path(__file__).resolve().parents[1] / "profiles.toml"
        cases = {"typo": "[run]\nmax_step = 5\n", "zero cap": "[run]\nmax_fix_attempts = 0\n",
                 "unknown role profile": '[roles]\nwriter = "nope"\n', "gate typo": "[gates]\nful = []\n"}
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.toml"
            for name, text in cases.items():
                config.write_text(text if "roles" in text else text + roles, encoding="utf-8")
                with self.subTest(case=name), self.assertRaises(ConfigError):
                    load_settings(Path(tmp), config, profiles)


if __name__ == "__main__":
    unittest.main()

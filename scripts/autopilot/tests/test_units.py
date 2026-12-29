import json
import tempfile
import unittest
from pathlib import Path

from agent import build_command
from gates import tamper_findings, verification_script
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
                path.write_text(f"{text}\nCritical: 0\n")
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
                path.write_text(f"- [Critical] earlier round → ADDRESSED\nreview-slice implementation USR-1: PASS\n{findings}")
                with self.subTest(findings=findings):
                    self.assertEqual(read_verdict(path, "USR-1"), expected)


class BuildCommandTest(unittest.TestCase):
    def test_places_model_args_then_the_prompt(self):
        profile = Profile("x", ("tool", "run"), ("--model", "{model}"))
        self.assertEqual(build_command(profile, "do it", "p/m"), ["tool", "run", "--model", "p/m", "do it"])

    def test_passes_the_prompt_after_its_flag_and_omits_model_args_without_a_model(self):
        profile = Profile("x", ("tool",), ("--model", "{model}"), prompt_flag="-p")
        self.assertEqual(build_command(profile, "do it", None), ["tool", "-p", "do it"])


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
            "deps not a list": [{"id": "A", "title": "a", "spec": "a", "deps": "B"}],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "queue.json"
            for name, slices in cases.items():
                path.write_text(json.dumps({"version": 1, "slices": slices}))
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
                config.write_text(text if "roles" in text else text + roles)
                with self.subTest(case=name), self.assertRaises(ConfigError):
                    load_settings(Path(tmp), config, profiles)


if __name__ == "__main__":
    unittest.main()

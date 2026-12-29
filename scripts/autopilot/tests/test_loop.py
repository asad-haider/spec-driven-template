import os
import unittest
from unittest import mock

from gitops import Git
from loop import STOP_ACCEPTANCE_UNRESOLVED, STOP_CAPS, STOP_COMPLETE, STOP_PARKED, preflight, run
from tests.support import FakeProject, slice_row


class LoopTestCase(unittest.TestCase):
    rows = [slice_row("A"), slice_row("B", ["A"])]
    run_options = ""
    gates = ""

    def setUp(self):
        self.project = FakeProject(self.rows, self.run_options, self.gates)
        self.addCleanup(self.project.close)
        patcher = mock.patch.dict(os.environ, {"FAKE_SCENARIO": str(self.project.scenario_path)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_loop(self, scenario: dict) -> str:
        self.project.scenario(scenario)
        return run(self.project.settings())

    def row(self, slice_id: str) -> dict:
        return self.project.queue_rows()[slice_id]

    def status(self, slice_id: str) -> str:
        return self.row(slice_id)["status"]

    def tracked(self, path: str) -> bool:
        return path in self.project.git("ls-files").splitlines()


class HappyPathTest(LoopTestCase):
    def test_builds_every_slice_in_dependency_order_then_stops_complete(self):
        stop = self.run_loop({})
        self.assertEqual(stop, STOP_COMPLETE)
        self.assertEqual([self.status("A"), self.status("B")], ["done", "done"])
        self.assertTrue(self.tracked("src/A.txt"))
        self.assertIn("Stop reason: **" + STOP_COMPLETE, (self.project.root / "docs/autopilot/REPORT.md").read_text(encoding="utf-8"))

    def test_marks_the_spec_done_when_the_slice_is_done(self):
        self.run_loop({})
        self.assertIn("**Status:** done\n", self.project.git("show", "HEAD:docs/specs/A.md"))

    def test_runs_on_its_own_branch_unless_resuming_an_autopilot_branch(self):
        cases = {"main": "autopilot/2", "feature/work": "autopilot/2", "autopilot/earlier": "autopilot/earlier"}
        for start, expected_prefix in cases.items():
            with self.subTest(start=start):
                self.setUp()
                if start != "main":
                    self.project.git("switch", "-q", "-c", start)
                self.run_loop({})
                self.assertTrue(self.project.git("rev-parse", "--abbrev-ref", "HEAD").startswith(expected_prefix))
                if not start.startswith(expected_prefix):
                    self.assertNotIn("feat: A", self.project.git("log", "--format=%s", start))


class GateTest(LoopTestCase):
    rows = [slice_row("A")]
    gates = 'protected = ["protected.cfg"]'

    def test_fix_session_repairs_a_failing_gate(self):
        self.run_loop({"A": {"implement": "broken"}})
        self.assertEqual(self.status("A"), "done")
        self.assertEqual(self.row("A")["attempts"], 1)

    def test_parks_a_slice_whose_gate_never_passes_and_keeps_its_work(self):
        stop = self.run_loop({"A": {"implement": "broken", "fix": "noop"}})
        self.assertEqual(stop, STOP_PARKED)
        self.assertEqual(self.status("A"), "deferred")
        self.assertFalse(self.tracked("src/A.txt"))
        parked = self.project.git("branch", "--list", "autopilot/parked/A-*", "--format=%(refname:short)")
        self.assertIn("bad", self.project.git("show", f"{parked}:src/A.txt"))

    def test_rejects_an_empty_implementation(self):
        self.run_loop({"A": {"implement": "empty", "fix": "noop"}})
        self.assertIn("empty implementation", self.row("A")["notes"])

    def test_rejects_tampering_even_when_verification_passes(self):
        cases = {"delete_test": "test file deleted: tests/existing_test.py",
                 "touch_protected": "protected path changed: protected.cfg"}
        for action, finding in cases.items():
            with self.subTest(action=action):
                self.setUp()
                self.run_loop({"A": {"implement": action, "fix": "noop"}})
                self.assertIn(finding, self.row("A")["notes"])

    def test_gates_on_the_verification_block_as_it_was_before_implementation(self):
        self.run_loop({"A": {"implement": "weaken_spec", "fix": "noop"}})
        self.assertEqual(self.status("A"), "deferred")

    def test_retries_a_crashed_agent_step_before_giving_up(self):
        self.run_loop({"A": {"implement": ["crash", "ok"]}})
        self.assertEqual(self.status("A"), "done")

    def test_parks_a_slice_whose_agent_switches_branch(self):
        self.run_loop({"A": {"implement": "switch_branch"}})
        self.assertIn("switched away from the run branch", self.row("A")["notes"])
        self.assertTrue(self.project.git("rev-parse", "--abbrev-ref", "HEAD").startswith("autopilot/"))

    def test_flag_parks_the_slice_and_copies_the_reason_into_attention(self):
        self.run_loop({"A": {"implement": "flag"}})
        self.assertEqual(self.status("A"), "input-required")
        attention = (self.project.root / "docs/autopilot/ATTENTION.md").read_text(encoding="utf-8")
        self.assertIn("> Decide between A and B.", attention)
        self.assertIn("(.autopilot/runs/", attention)


class TimeoutTest(LoopTestCase):
    rows = [slice_row("A")]
    run_options = "step_timeout_minutes = 0.02\nmax_step_retries = 1"

    def test_kills_a_hung_agent_and_parks_after_retries(self):
        self.run_loop({"A": {"implement": "hang"}})
        self.assertIn("agent step 'implement' failed 2 times", self.row("A")["notes"])


class ReviewTest(LoopTestCase):
    def test_review_failure_loops_back_through_a_fix_until_pass(self):
        self.run_loop({"A": {"code-review": ["FAIL", "PASS"]}})
        self.assertEqual(self.status("A"), "done")
        self.assertEqual(self.row("A")["review_rounds"], 2)

    def test_spec_review_failure_is_fixed_by_the_writer_before_implementation(self):
        self.run_loop({"A": {"spec-review": ["FAIL", "PASS"]}})
        self.assertEqual(self.status("A"), "done")
        self.assertIn("Revised after review.", (self.project.root / "docs/specs/A.md").read_text(encoding="utf-8"))
        second_review = sorted((self.project.root / ".autopilot/runs").glob("*/A/spec-review-2.md"))[0]
        self.assertIn("spec-review-1.md", second_review.read_text(encoding="utf-8"))

    def test_discards_reviewer_commits_and_ignores_that_verdict(self):
        self.run_loop({"A": {"code-review": ["commit_PASS", "PASS"]}})
        self.assertEqual(self.row("A")["review_rounds"], 2)
        self.assertFalse(self.tracked("reviewer-edit.txt"))

    def test_spec_review_flag_parks_for_a_human_and_blocks_dependents(self):
        stop = self.run_loop({"A": {"spec-review": "FLAG"}})
        self.assertEqual(stop, STOP_PARKED)
        self.assertEqual([self.status("A"), self.status("B")], ["input-required", "todo"])
        self.assertIn("**A**", (self.project.root / "docs/autopilot/ATTENTION.md").read_text(encoding="utf-8"))

    def test_parks_after_the_review_round_cap(self):
        self.run_loop({"A": {"code-review": "FAIL"}})
        self.assertEqual(self.status("A"), "deferred")
        self.assertEqual(self.row("A")["review_rounds"], 3)
        self.assertIn("**A**: code review not passing", (self.project.root / "docs/autopilot/ATTENTION.md").read_text(encoding="utf-8"))


class AcceptanceTest(LoopTestCase):
    rows = [slice_row("A")]

    def test_acceptance_gaps_become_new_slices_until_clean(self):
        gaps = '[{"id": "C", "title": "missing journey", "deps": ["A"]}]'
        stop = self.run_loop({"ACCEPTANCE": {"acceptance": [gaps, "[]"]}})
        self.assertEqual(stop, STOP_COMPLETE)
        self.assertEqual(self.status("C"), "done")

    def test_invalid_or_reused_gaps_never_count_as_complete(self):
        cases = {"not json": "not valid JSON", '[{"id": "A", "title": "again"}]': "gap ids must be new"}
        for gaps, reason in cases.items():
            with self.subTest(gaps=gaps):
                self.setUp()
                stop = self.run_loop({"ACCEPTANCE": {"acceptance": gaps}})
                self.assertTrue(stop.startswith(STOP_ACCEPTANCE_UNRESOLVED))
                self.assertIn(reason, stop)


class AcceptanceWithParkedSlicesTest(LoopTestCase):
    rows = [slice_row("A"), slice_row("C")]

    def test_acceptance_still_audits_the_done_work_and_is_told_what_is_parked(self):
        gaps = '[{"id": "D", "title": "missing journey", "deps": ["C"]}]'
        stop = self.run_loop({"A": {"code-review": "FAIL"}, "ACCEPTANCE": {"acceptance": [gaps, "[]"]}})
        self.assertEqual(stop, STOP_PARKED)
        self.assertEqual([self.status("A"), self.status("C"), self.status("D")], ["deferred", "done", "done"])
        parked_seen = sorted((self.project.root / ".autopilot/runs").glob("*/ACCEPTANCE/*.parked"))
        self.assertIn("A", parked_seen[0].read_text(encoding="utf-8"))


class FailingFullGateTest(LoopTestCase):
    rows = [slice_row("A")]
    gates = 'full = ["false"]'

    def test_a_failing_full_gate_with_no_gaps_queues_a_repair_slice(self):
        stop = self.run_loop({})
        self.assertTrue(stop.startswith(STOP_ACCEPTANCE_UNRESOLVED))
        self.assertEqual(self.row("ACCEPT-1")["title"], "Make the full gate pass")


class CapsTest(LoopTestCase):
    rows = [slice_row("A")]
    run_options = "max_steps = 2"

    def test_stops_at_the_step_cap_and_leaves_the_slice_todo(self):
        stop = self.run_loop({})
        self.assertTrue(stop.startswith(STOP_CAPS))
        self.assertEqual(self.status("A"), "todo")


class PreflightTest(LoopTestCase):
    gates = 'full = ["<full-gate command>"]'

    def errors(self) -> list[str]:
        return preflight(self.project.settings(), Git(self.project.root)).errors

    def test_blocks_on_a_dirty_tree_and_on_template_placeholders(self):
        (self.project.root / "stray.txt").write_text("x")
        self.assertEqual(self.errors(), [
            "working tree is not clean; commit or stash first",
            "config.toml still has the placeholder <full-gate command>",
        ])

    def test_blocks_when_run_artifacts_are_not_ignored(self):
        (self.project.root / ".gitignore").write_text("")
        self.project.git("commit", "-qam", "unignore")
        self.assertIn("`.autopilot/` is not gitignored; add `/.autopilot/` to .gitignore", self.errors())


if __name__ == "__main__":
    unittest.main()

---
name: verify-slice
description: Use before claiming any slice is done, fixed, or passing, and before committing. Runs the slice's verification and the definition-of-done checklist, enforces the test-traceability and anti-sprawl gate, and requires real command output as evidence.
---

# Verify a Slice

Evidence before assertions. This skill produces the proof that a slice is actually done. Never claim
completion without running it. Create a todo per step.

## 1. Re-read the target

Open the slice's spec — its Acceptance criteria and Verification commands blocks — and
[definition-of-done.md](../../../.claude/rules/definition-of-done.md).

## 1b. Sync status and docs first

Do this before the gate, so the gate runs on the final tree. Stale status is the mistake that recurs most.
Update everything that tracks progress: the slice's Status in its spec and its `docs/backlog/BACKLOG.md` row;
the workstream index (multi-workstream: `docs/specs/<workstream>/README.md`); roadmap status if a phase
advanced. Then run `sync-living-docs` so the durable facts are homed present-tense.

## 2. Run the slice gate once, capture, report

This skill owns the slice gate (testing-standards TST-082). Run the formatter and lint fixers first, so nothing
changes after the gate (TST-085). Then run it once:
1. The spec's Verification commands block (every command). It already carries lint + type + unit suite + the
   slice's new tests; add only a stack check the block is missing. An older spec whose block holds full-gate
   commands with no named trigger: run its slice-gate commands and report the rest as left to the full gate.
2. The full gate, only when the slice touches a full-gate trigger (TST-083); otherwise report "full gate: not
   triggered".
3. Contract re-validation: any emitted inter-component record validates against `packages/` schemas.

A check that FAILS now and that you believe failed before this slice (lint debt, a broken suite): run it once at
the slice's starting commit and report `pre-existing: <n> at base, <n> now` in the tool's own unit, instead of
PASS/FAIL. A passing check needs no baseline.

Report each as PASS/FAIL with the output (failure excerpt + summary for long logs). A check you could not run is
reported with the reason, never silently skipped, never assumed. A check that already passed on the current
tree is cited, not re-run (TST-085). After a fix, re-run the tests covering the changed files, then this gate once.

Record the evidence in the slice's commit message body so a reviewer in another session can read it:

```
Verified:
- red: <test> failed: <failing line>      (one per new behaviour)
- slice gate: <command> -> PASS (<n> tests)
- full gate: not triggered | <trigger> -> PASS
```

Every line is required: one `red:` per new behaviour, the slice gate, and the full-gate line.

## 2b. Prove the slice is not empty

- `git diff` against the slice's starting commit is non-empty and touches the spec's Files to touch.
- Every new test named in the Verification block exists and ran (it appears in the output). An older spec whose
  block names no tests (spec-standards VER-003): run the slice's new test files explicitly and report the gap.
- Each new behaviour has red evidence from implementation (TST-081). Missing evidence → run that test against
  the starting commit (for example in a temporary `git worktree`) and confirm it fails; a test that passes there
  does not prove its behaviour.

## 3. The test gate (AC-traceability + anti-sprawl)

Enumerate the slice's named behaviours (happy + named edges + failures + idempotency). Then:
- **Traceability:** every test maps to exactly one named behaviour, and every named behaviour has a test.
  A test with no named behaviour → flag for deletion. An uncovered behaviour → a gap.
- **Over-granularity:** classify the behaviours — are any two the SAME code path with different input values
  (null/empty/whitespace; id=1 vs id=999; 0 vs 100 items)? If so, they are one behaviour: merge their tests
  into one parameterised test (testing-standards TST-023/024, spec-standards AC-007). Only a different branch,
  state transition, error type, or access rule earns a separate test.
- **Anti-sprawl:** a new test whose purpose duplicates an existing test's → should have extended it; flag for
  merge. An integration/e2e test re-exercising a journey already covered → should have folded in; flag.
- Confirm no banned shallow patterns (testing-standards TST-010/011/013).

## 4. Walk the checklist

Go through every numbered item in the definition of done. For each, state whether it holds and how you know.
Pay special attention to: scope (nothing beyond the slice changed), no fabricated values, failures visible,
background work idempotent (run twice → no duplicates), no secrets staged, code-size + comment discipline.

## 5. Verdict

- All pass → state it plainly with the evidence; ready for `review-slice` (if used) and commit.
- Anything fails → say so, show the failing output, fix it (if in scope) or surface it as a blocker. Do NOT
  report success.

## Red flags

- "Tests should pass" / "that looks right" → run it, paste the output.
- "I edited the files so it's done" → editing ≠ verified.
- Skipping a check and not mentioning it → forbidden; report every skip.
- "Run everything again to be sure" on an unchanged tree → cite the passing output instead.
- "One more refactor now the gate is green" → refactor before the gate; after it, change code only to fix a
  failure.

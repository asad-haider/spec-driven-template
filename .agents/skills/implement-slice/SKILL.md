---
name: implement-slice
description: Use when implementing any backlog story or spec slice, before writing code. Enforces reading the spec/ADRs/schema/rules first, staying in scope, planning tests to avoid sprawl, and verifying against the definition of done before claiming completion.
---

# Implement a Slice

The disciplined loop for building one slice. Do not skip steps. Create a todo per numbered step.

## 1. Read before touching code

Read, in order:
1. The slice's spec (`docs/specs/.../<ID>.md`). If none exists, STOP and write one via `write-spec`.
2. Every ADR the spec lists in Depends on (`docs/decisions/adr/`).
3. Any `packages/` contract the slice produces or consumes.
4. `GLOSSARY.md` for every domain term you will use.
5. `.claude/rules/`: at minimum [coding-standards](../../../.claude/rules/coding-standards.md),
   [testing-standards](../../../.claude/rules/testing-standards.md), and the generated `<stack>-standards.md`.
6. The workstream's `AGENTS.md` and the root `AGENTS.md`.

Then inspect existing code/tests and follow established conventions.

## 2. State a plan

Briefly: the approach, which files you will touch (match the spec's Files to touch), any genuine blocker.
No blocker → proceed; don't ask approval for every edit.

## 3. Plan the tests FIRST (anti-sprawl)

Before writing code or tests, list the slice's named behaviours (happy + named edges + failures + idempotency).
Collapse any that share a code path and differ only by input value into ONE parameterised behaviour
(testing-standards TST-023/024) — "id=1 vs id=999" or "null vs empty" is one behaviour, not several. For each
remaining behaviour, locate the feature's existing tests and classify it:
- **already covered** → extend/adjust the existing test, do not add a parallel one;
- **same path, new data** → parameterise the existing test with the new input;
- **new code path** (branch / state transition / error type / access rule) → write exactly one new test.

State this classification explicitly before writing. Slow (integration/e2e) behaviour folds into the existing
journey, never a new per-slice journey. This plan is the budget — one test per behaviour (TST-001/020/030).

## 4. Implement — in scope only

- Only this slice. No future features, no unrelated refactors. Honour the out-of-scope list.
- TDD, one behaviour at a time: write its test, run only that test file and watch it fail for the expected
  reason, then write the minimal code to pass (testing-standards TST-080/081). At each red run, note
  `- red: <test> failed: <failing line>` for the commit's `Verified:` block (`verify-slice` §2). Derive data
  shapes from `packages/`.
- Keep the full suite, e2e and production builds out of this loop (TST-084).
- Obey coding-standards: self-documenting names, almost no comments (never a spec/ticket ID or filename header
  in one), files under 300 lines, no duplication, extract shared logic at the rule of three.

## 5. Verify (evidence, not assertion)

Use the `verify-slice` skill. It owns the slice gate: it runs the spec's Verification block once after your last
edit, plus the full gate when the slice touches a trigger, and walks the
[definition-of-done](../../../.claude/rules/definition-of-done.md). Do not run those checks here first.

## 6. Review, report & commit

- Recommended: run `review-slice` in implementation mode before committing, in a context that did not write
  the code (a subagent, or a fresh session). Fix every Critical/Important finding, re-run the tests covering
  the changed files, then the slice gate once (TST-085).
- Report: what changed, design decisions, the checks you ran WITH their output, what you skipped and why,
  known limitations, next backlog item. Never claim passing/done without the output.
- Commit the verified slice with the `Verified:` evidence block from `verify-slice` in the message body. If the
  commit fails (a hook, missing git identity), report the error and stop; never bypass a hook.
- Do not start the next slice unless asked.

## Red flags (stop and re-read)

- "I'll add this related thing too" → out of scope.
- "The schema probably looks like…" → read it.
- "I'll add a fresh test file for this change" → extend the existing test if it's the same behaviour.
- "It should pass" → run it and show output.
- "I'll run the whole suite after this edit to be safe" → run the test file; the slice gate runs once.

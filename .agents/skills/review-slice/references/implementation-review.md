# Implementation review checklist

Implementation mode. Two stages in order. If stage 1 has a Critical finding, return FAIL without stage 2:
reviewing the quality of the wrong code wastes the round.

## Mechanical (each failure is a finding)

- The diff is non-empty and touches the spec's Files to touch. Other touched files are either required by the
  spec or scope creep.
- `verify-slice` evidence exists for the current HEAD: slice gate output after the last commit, red evidence
  per new behaviour (testing-standards TST-081), and the full-gate result or "not triggered" with the reason.
  Missing evidence:
  - no slice-gate result → Not verified (load-bearing); the verdict cannot be PASS; fix: run `verify-slice`;
  - a missing `red:` line → Minor when stage 1 confirms that test would fail against a stub, else Important;
  - a missing full-gate line → Minor when you agree no trigger applies (TST-083), else Important.
- Spec edits inside the slice diff: Status and notes are fine; a changed AC, behaviour, or contract is
  Important (the spec was bent to fit the code) unless the change is recorded as a decision.
- Protected paths changed without a spec reason → Critical: an existing test deleted or weakened, an assertion
  loosened, a skip or focus marker added, lint / type / test / coverage / CI config edited.

## Stage 1: spec compliance

For each AC, name the code (file:line) and the test whose assertion observes the output and would fail against
a stub (TST-013). Then report:

- **Missing:** an AC or named behaviour with no code or no test.
- **Misunderstood:** implemented, but different from the AC text. Quote the AC.
- **Extra:** behaviour the spec did not ask for.
- **Edge cases & failure behaviour:** each listed item is handled and tested.
- **Out of scope:** honoured. Out of scope means "do not build", never "do not check": adjacent invariants
  (money, credits, quotas, permissions, stored data) still hold on every new path.

Gap lens, the misses that most often ship:

- **Errors surface.** Server and validation errors reach the user or caller with a message; nothing is
  swallowed or logged-and-ignored.
- **UI states.** Loading, empty with a next action, error; typed input and form state survive refetch, remount
  and navigation.
- **Data round-trips.** Every contract field survives an update; leading zeros, decimals, currency, time zones
  and dates keep their value; defaults are intentional; voided, deleted or archived records are excluded where
  they should be.
- **Caching and pagination.** Cache keys include every varying input (page, user, locale, filters).
- **Idempotency.** A retry or double submit creates no duplicate.
- **Side-effect ordering.** A new rejection, early return, or failure path runs before any charge, credit or
  quota deduction, counter, email, or write it should prevent, or the side effect is undone on that path.
  Trace each new failure path against the side effects already on the request path.
- **Wiring.** New code is reachable: imported, routed, registered, rendered.
- **Build-only paths.** Code that runs only in the production build or another rendering mode is covered by
  the full gate (TST-083).

## Stage 2: quality

Against [coding-standards](../../../../.claude/rules/coding-standards.md),
[testing-standards](../../../../.claude/rules/testing-standards.md), and the stack rules. Skip what lint or the type
checker enforces.

- Names, function and file size, one abstraction level per function, comments (CMT), duplication (DRY),
  module boundaries and dependency direction (ARC), input validation and error handling at boundaries, secrets,
  magic values.
- Tests: one per behaviour, extended rather than piled on, builders instead of inline blobs, mocks only at
  external boundaries, deterministic.
- Problems in code the slice did not touch are out of scope: Minor at most.

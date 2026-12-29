# Testing Standards (always on)

Imperative directives for all tests. Tests are specifications, not setup scripts. Few, meaningful tests beat
many shallow ones. Enforced in `implement-slice` (plan), `verify-slice` (gate) and `review-slice`
(independent check).

---

## The behaviour budget (TST-BUDGET)

- [TST-001] MUST write exactly one test per named behaviour of the slice. The budget IS: one per happy path +
  one per named edge case in the spec + one per failure behaviour + one per idempotency point (where
  background work exists). Nothing else.
- [TST-002] MUST tag every test with the behaviour/AC it covers in its name or a one-line `covers:` note.
  A test that cannot name a spec behaviour does not belong — add the behaviour to the spec or delete the test.
- [TST-003] MUST count a behaviour needing two assertions as one test, not two.

## Banned shallow patterns (TST-SHALLOW)

- [TST-010] MUST NOT write a test whose only assertion is "no exception", "not null", "length > 0", trivial
  equality on a fixture just built, or re-asserting a type the type checker already guarantees — unless tied to
  a specific documented contract or invariant.
- [TST-011] MUST NOT duplicate an assertion path already covered by another test.
- [TST-013] MUST assert the behaviour's observable output (returned value, persisted state, rendered text,
  emitted record, exit code) so the test fails against a stub. A snapshot-only check, or one that only proves a
  mock was called, does not cover a behaviour on its own.

## Extend, don't pile on (TST-SPRAWL)

- [TST-020] When a slice modifies or extends a feature that already has tests, MUST extend/adjust the existing
  test for that behaviour. Decision rule: same purpose/user-journey → edit the existing test; a genuinely new
  behaviour or branch → add one test for it.
- [TST-021] MUST NOT add a parallel test file/suite that re-covers a behaviour an existing suite already owns.
- [TST-022] MUST share code, not coverage: reuse fixtures/builders across tests; never copy a scenario to get
  a variant — parameterise or extend.
- [TST-023] MUST decide same-vs-new by whether the CODE PATH differs, not the input value. Same path, different
  data → one parameterised test (e.g. list with 0/1/100 items; id=1 vs id=999). Different path — a new branch,
  state transition, error type, or access rule → one new test. "Different id" alone is NOT a new behaviour.
- [TST-024] MUST group a family of input variations (null, empty, whitespace, too-long, bad-encoding) into ONE
  edge-case test with parameterised inputs — never one test per variation.

## Slow tests: consolidate by journey (TST-SLOW)

- [TST-030] MUST keep integration and end-to-end tests the smallest, most selective layer (test pyramid):
  a handful of critical "money/trust" journeys only.
- [TST-031] MUST group related assertions into ONE journey flow — one slow test per journey, never one per
  small change. Fold a new assertion into the existing journey that already exercises that behaviour.
- [TST-032] MUST push edge cases and branching logic DOWN to fast unit tests, not up into slow tests.

## Construction & isolation (TST-FORM)

- [TST-040] MUST extract test-data construction into helper/fixture builders — no inline blobs duplicated across tests.
- [TST-041] MUST name tests by behaviour, not implementation (`rejects_empty_input`, not `test_validate_2`).
- [TST-042] MUST mock only at external boundaries (network, clock, filesystem, third-party) — never internal logic.
- [TST-043] MUST keep unit tests deterministic — no live network; use fixtures/recorded responses. Live checks
  are marked integration and run separately.

## Contract tests (TST-CONTRACT)

- [TST-050] Any code producing an inter-component record MUST have a test re-validating it against `packages/`
  schemas. Any code consuming one MUST test rejection of a non-conformant record. These contract tests count
  as named behaviours: list them in the spec's ACs.

## When tests run (TST-RUN)

Three tiers, each at its own moment. Each check runs once per tree state; later steps cite its output.

- [TST-080] Inner loop (while implementing): MUST run only the test file or case for the behaviour being
  driven, plus a typecheck of touched files when it is cheap.
- [TST-081] MUST see each new behaviour's test fail for the expected reason before writing its code (red
  before green), and keep the command plus the failing line as evidence.
- [TST-082] Slice gate (once per slice, owned by `verify-slice`, after the last code edit): the spec's
  Verification block, which runs lint + type + the unit suite + the slice's new tests by name. The unit suite
  defines green; a project MAY swap it for its affected-tests command when the unit suite is slow.
- [TST-083] Full gate (e2e, production build, slow integration, full suite): MUST run at epic or phase end,
  before merge or release, in project acceptance, and in any slice that touches a full-gate trigger: build,
  test, lint or CI config; dependencies or the lockfile; schemas, migrations or contracts; code that runs only
  in the production build or another rendering mode (SSR, AOT, workers); shared code whose other consumers are
  tested only by e2e or integration tests. Importing or editing a shared module is not a trigger by itself.
- [TST-084] MUST keep e2e, production builds and the full suite out of the inner loop and out of slices that
  touch no full-gate trigger.
- [TST-085] MUST finish every edit (formatter and lint fixes, spec Status, living docs) before the slice gate,
  and cite a check that already passed on the current tree instead of re-running it. An edit after the gate
  re-runs only what it can affect: none for docs or status lines; the format/lint check for formatting; the
  covering tests, then the slice gate once, for code.
- [TST-086] MUST run agent-facing checks with quiet, fail-fast reporters and read the failure excerpt and
  summary; write full logs to a file when they are long.
- [TST-087] MUST expose four named commands in the root `AGENTS.md` Build/test/lint section: one test file,
  affected tests (or the unit suite where the stack has no affected selection), slice gate, full gate.

Optional adequacy check: a project MAY enable mutation testing (e.g. mutmut/Stryker) in its
`<stack>-standards.md`; it is not a mandatory per-slice cost.

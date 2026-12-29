# Spec review checklist

Spec mode. The aim: an implementer could build this slice without asking a single question, and the
Verification block proves it was built.

## Mechanical (each failure is a finding)

- Every `SPEC_TEMPLATE.md` section is present; no `<placeholder>`, TODO, or TBD remains.
- An Out of scope list exists.
- No vague words in ACs or behaviour: correctly, properly, as expected, appropriate, handle, support, fast,
  user-friendly, etc. (spec-standards AC-004).
- Verification block (spec-standards VER-001..005):
  - exact commands, no placeholders;
  - names the slice's new or changed tests by file or filter;
  - scoped to the slice gate; full-gate commands only beside a named trigger;
  - no manual, visual, live-service or production step inside it.
  - Would it pass if nothing were built? Yes → Critical.
- Every outcome in the backlog row maps to at least one AC; every AC maps to one named behaviour.
- One reviewable slice: roughly a handful of files and up to ~10 ACs. Larger → Important: split it.

## Judgement

1. **Assumptions.** An unstated default, actor, role or permission, ordering, time zone or locale, unit or
   precision, environment, or existing-data state the behaviour depends on.
2. **Two implementations.** A place where two competent engineers would build observably different things.
   Name both readings.
3. **Terms.** A word missing from `GLOSSARY.md`, or used differently from it or from a done spec.
4. **Edge-case families** for every input and state the slice touches: empty / null / whitespace; boundary and
   limit; duplicate or re-submit; concurrent edit; partial failure and retry; timeout or unavailable dependency;
   permission denied; large volume and pagination; format (leading zeros, decimals, currency, dates).
5. **Error states.** For each failure: what the caller or user sees (status, message, UI state) and what is
   persisted or logged.
6. **UI states** (when there is UI): loading, empty with a next action, error, success, disabled; what survives
   refetch, remount, and navigation.
7. **Side effects and data integrity.** Each new failure or rejection path states what happens to side
   effects already on the path (charges, credits, quotas, counters, messages, writes). Defaults for new
   fields; existing rows after a migration; every contract field round-trips (nothing dropped on update);
   idempotency for background work.
8. **Consistency.** Matches `packages/` schemas, ADRs, `DATA_MODEL.md` invariants, and the done specs it
   depends on. A change to existing behaviour carries a regression AC (write-spec §5b).
9. **Testability.** Each AC maps to one test the behaviour budget allows (testing-standards TST-001) at the
   lowest level where the failure is observable; e2e only for a named journey (TST-030).
10. **Full-gate trigger.** If the slice touches one (TST-083), the Verification block names it.
11. **Blast radius.** Open the code the spec leans on: the existing tests and fixtures a regression AC says
    "pass unchanged" still hold under the new behaviour; consumers outside Files to touch (exhaustive enum maps,
    type unions, callers, serializers) are listed or carved out of scope.
12. **Dependencies.** Every spec or ADR in Depends on is delivered, or the spec says "blocked until <ID>".

Typical severity: verification that passes empty, an ADR or schema contradiction, or an AC that cannot pass as
written (untestable or self-contradictory) is Critical. An undelivered dependency the ACs rely on is Important. A missing edge or error family, a two-implementation fork, or a hidden assumption is Important.
Wording is Minor.

---
name: review-slice
description: Use for an independent review of one slice, in a context that did not write it. Spec mode, before implementation, finds hidden assumptions, ambiguity, missing edge cases, and untestable or empty-passing verification. Implementation mode, after verify-slice, checks every acceptance criterion against code and tests, then code quality. Read-only; returns PASS, FAIL or FLAG with evidence-cited findings.
---

# Review a Slice

A second reader that did not write the work. Read-only: never edit, stage, or commit. The author fixes; you
judge. Create a todo per step.

## 0. Pick the mode

- **spec**: the slice has a spec and no implementation yet → [references/spec-review.md](references/spec-review.md)
- **implementation**: `verify-slice` has passed → [references/implementation-review.md](references/implementation-review.md)

If this context wrote the artifact, hand the review to a subagent or a fresh session: self-review is lenient.

## 1. Gather only the inputs

- **spec mode:** the spec, its backlog row, `docs/specs/SPEC_TEMPLATE.md`, the ADRs / `packages/` schemas /
  `GLOSSARY.md` / `DATA_MODEL.md` it touches, the specs in its Depends on, and
  [spec-standards](../../../.claude/rules/spec-standards.md) + [testing-standards](../../../.claude/rules/testing-standards.md).
  Not the writer's transcript.
- **implementation mode:** the spec; `git diff <base>...HEAD`, where base is the parent of the slice's first
  commit (`<first>^`; ask if unclear); the `verify-slice` evidence (the `Verified:` block in the slice's
  commit messages, `git log <base>..HEAD`, or a gate log you are given); the rules in `.claude/rules/` (coding,
  testing, stack). Read the diff once; open another file only to confirm a named risk, as deep as that risk
  needs and no wider. Read the implementer's report last, after
  forming your own view: claims are testimony, not evidence.

## 2. Mechanical checks, then the checklist

Run the mode's mechanical checks first (cheap, binary), then walk every judgement item in its reference.
Done when every item has a finding or "clear", and every acceptance criterion has been addressed.

## 3. Severity

- **Critical:** cannot ship. An AC unmet or wrong; data loss or corruption; a security hole; verification that
  passes on an empty implementation; a contradiction with an ADR or schema; a weakened or deleted test.
- **Important:** fix before commit. A missing edge case or error state the spec or a reasonable user expects; a
  swallowed error; a hollow test; duplicated logic; scope creep; a vague or untestable AC; a hidden assumption.
- **Minor:** polish. Never blocks; logged for a later cleanup slice.

Severity is impact. A defect the spec itself mandated is still reported, pointing at the spec. A spec's silence
is not permission. Skip anything lint or the type checker already enforces.

## 4. Verdict

```
review-slice <spec|implementation> <slice ID>: PASS | FAIL | FLAG
Critical: n · Important: n · Minor: n · Not verified: n
- [Critical] <file:line | spec §> <finding> → <concrete fix>
- [Important] ...
Not verified: <check> (<reason>)
```

- **PASS:** no Critical or Important finding, and nothing load-bearing is Not verified.
- **FAIL:** any Critical or Important finding, or a load-bearing check Not verified that the author can close
  (for example missing `verify-slice` evidence).
- **FLAG:** the fix needs a human decision outside the spec: scope, a product choice, a security trade-off, an
  ADR conflict.

Every finding cites evidence (file:line, spec section, or command output). A check you could not do is Not
verified, never a pass. List at most ~15 findings, worst first; calibrate depth to the slice's size. When asked
for a verdict file, write this same block to it.

## 5. Fix loop (author-driven)

The author fixes every Critical and Important finding, re-runs the tests covering the changed files, then the
slice gate once (testing-standards TST-085). You then re-review only the fix diff: mark each prior finding
ADDRESSED or NOT ADDRESSED ("attempted" is not addressed) and note new breakage the fix introduced. After three
rounds with findings still open, return FLAG with them listed. Minor findings never extend the loop.

## Red flags

- Re-running the whole suite to check the author → read the `verify-slice` output; run one focused test only
  for a specific doubt.
- "Looks good overall" → walk the checklist item by item.
- Softening a finding because the report explains it → severity is impact.

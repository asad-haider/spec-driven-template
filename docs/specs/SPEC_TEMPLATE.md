# Spec Template

Every spec follows this shape. It is agent-first but human-readable: the top is context, the tail is a literal
prompt + verification you can hand an agent. Keep each spec to one reviewable slice. Follow
[spec-standards.md](../../.claude/rules/spec-standards.md).

---

## `<ID>` — <short title>

**Workstream:** <single-app: omit, or the one workstream name>
**Status:** draft | approved | done
**Depends on:** <other spec IDs / ADRs / schemas>

### Objective

One paragraph: the user-visible or system outcome. Why this slice exists.

### Scope

In scope:
- <bullet>

Out of scope (agents: do NOT do these):
- <bullet>

### Behaviour / requirements

Numbered, observable requirements. Reference ADRs/schemas instead of restating them. Implementation details go
here (which function to call, which field to read) — not in the acceptance criteria.

### Contracts

Inputs/outputs by reference to `packages/` schemas or API payloads. No prose redefinition.

### Edge cases & failure behaviour

- <condition> → <exact required behaviour: what renders / what status / what is logged>

### Acceptance criteria

Each item is an observable outcome naming the specific file/component/URL/field/invariant checked. No vague
adjectives; one behaviour per item; cover the unhappy paths. ACs map 1:1 to the tests the behaviour budget
allows (testing-standards TST-001).

- Given <state>, when <action>, then <exact observable result>.
- `<exact command>` returns `<exact expected value>`.

### Verification commands

The slice gate (testing-standards TST-082): lint + type + unit suite + this slice's new tests by name, so the
block fails when the behaviour is missing. Add full-gate commands only for a full-gate trigger (TST-083).

```bash
# Exact commands, runnable from the repo root or workstream dir. No placeholders.
# All must pass for the slice to be done.
# Full gate: not triggered | <trigger> → <full-gate command>
```

### Manual checks (optional)

Visual, live-service or post-deploy checks a human runs. They inform review; they are not verification.

- <check> → <what to look for>

### Files to touch

- `path/one` — what changes and why (one line)

# Project Skills

Repo-scoped skills that enforce the spec-driven workflow. They make agents read and cross-check the docs
before acting. Edit skills only under `.agents/skills/` (the canonical store); `.claude/skills/` holds links
recreated by `scripts/sync-agent-skills.(sh|ps1)` after a fresh clone.

| Skill | Use when | Enforces |
|---|---|---|
| [bootstrap-project](../../.agents/skills/bootstrap-project/SKILL.md) | an empty clone, new idea | gated interview → research → stack+ADR-0001 → scaffold → seed docs |
| [adopt-existing-project](../../.agents/skills/adopt-existing-project/SKILL.md) | a repo with code but no spec-driven setup | gated read-only survey → confirm profile → baseline docs + ADR-0001 from evidence → thin backlog (no retro-specs) |
| [setup-best-practices](../../.agents/skills/setup-best-practices/SKILL.md) | after the stack is locked | researched, gated per-stack rule files + tooling |
| [discover-feature](../../.agents/skills/discover-feature/SKILL.md) | a new feature/epic idea needs understanding before a spec | gated interview → research (web + codebase) → approach → backlog/ADR; hands off to write-spec |
| [start-workstream](../../.agents/skills/start-workstream/SKILL.md) | entering/resuming a workstream | read the right docs + rules; state the boundary |
| [write-spec](../../.agents/skills/write-spec/SKILL.md) | a backlog story needs a spec | template compliance; descriptive ACs; runnable verification |
| [implement-slice](../../.agents/skills/implement-slice/SKILL.md) | before writing code for a slice | read spec/ADRs/schema/rules; plan tests to avoid sprawl; in scope |
| [verify-slice](../../.agents/skills/verify-slice/SKILL.md) | before claiming done/committing | slice gate run once; real output as evidence; AC-traceability + anti-sprawl gate |
| [review-slice](../../.agents/skills/review-slice/SKILL.md) | a spec is written, or a slice passed verify-slice | independent read-only review: spec mode (assumptions, edge cases, empty-passing verification), implementation mode (AC compliance, then quality); PASS/FAIL/FLAG |
| [plan-autopilot](../../.agents/skills/plan-autopilot/SKILL.md) | before an unattended run of the whole backlog | gated: discovery per epic, assumption red-team, acceptance profile, then POLICY + config + queue for the driver |
| [write-adr](../../.agents/skills/write-adr/SKILL.md) | a consequential decision arises | MADR-lite, auto-numbered, immutable, superseding |
| [sync-living-docs](../../.agents/skills/sync-living-docs/SKILL.md) | a slice landed / a convention changed | route the fact to its one home; docs stay present-tense |

Rules they reference: [`.claude/rules/`](../rules/README.md).

Typical flow, once set up: `start-workstream` (once) → `discover-feature` (if a new idea has no backlog row
yet) → `write-spec` (if no spec) → `review-slice` (spec) → `implement-slice` → `verify-slice` → `review-slice`
(implementation) → `sync-living-docs` → commit. One slice
per fresh session keeps context small and cheap.

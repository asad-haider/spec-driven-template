# Project Skills

Repo-scoped skills that enforce the spec-driven workflow. They make agents read and cross-check the docs
before acting. Edit skills only under `.agents/skills/` (the canonical store); `.claude/skills/` holds links
recreated by `scripts/sync-agent-skills.(sh|ps1)` after a fresh clone.

| Skill | Use when | Enforces |
|---|---|---|
| [bootstrap-project](./bootstrap-project/SKILL.md) | an empty clone, new idea | gated interview → research → stack+ADR-0001 → scaffold → seed docs |
| [setup-best-practices](./setup-best-practices/SKILL.md) | after the stack is locked | researched, gated per-stack rule files + tooling |
| [start-workstream](./start-workstream/SKILL.md) | entering/resuming a workstream | read the right docs + rules; state the boundary |
| [write-spec](./write-spec/SKILL.md) | a backlog story needs a spec | template compliance; descriptive ACs; runnable verification |
| [implement-slice](./implement-slice/SKILL.md) | before writing code for a slice | read spec/ADRs/schema/rules; plan tests to avoid sprawl; in scope |
| [verify-slice](./verify-slice/SKILL.md) | before claiming done/committing | real output as evidence; AC-traceability + anti-sprawl gate |
| [write-adr](./write-adr/SKILL.md) | a consequential decision arises | MADR-lite, auto-numbered, immutable, superseding |
| [sync-living-docs](./sync-living-docs/SKILL.md) | a slice landed / a convention changed | route the fact to its one home; docs stay present-tense |

Rules they reference: [`.claude/rules/`](../rules/README.md).

Typical flow, once set up: `start-workstream` (once) → `write-spec` (if no spec) → `implement-slice` →
`verify-slice` → `sync-living-docs` → commit. One slice per fresh session keeps context small and cheap.

# Spec-Driven Development Template

A plug-and-play template for building a new project the spec-driven way: you describe the idea, the template
interviews you, researches a stack to industry standard, lays down enforced best-practice guardrails, scaffolds
to fit, and then runs a disciplined per-slice build loop. Works across Claude Code, Codex, and OpenCode.

## Quick start

```bash
# 1. Clone this template into your new project's directory, then:
bash scripts/sync-agent-skills.sh        # recreate the .claude/skills links (one time, after clone)

# 2. In your agent, run the skills in order:
#    /bootstrap-project        → interview, research, decide stack (ADR-0001), scaffold, seed docs + backlog
#    /setup-best-practices      → research the stack, generate enforced rules + lint/type/test config
#
# 3. Then, per slice, loop:
#    start-workstream → write-spec (if none) → implement-slice → verify-slice → sync-living-docs → commit
```

## What you get

- **Eight skills** (`.agents/skills/`) that force agents to read, cross-check, and verify against your docs.
- **Enforced standards** (`.claude/rules/`): an anti-slop code standard (minimal comments, small files, no
  duplication, extract-to-shared), a test-discipline clamp (one test per behaviour; extend tests, don't pile
  on), and a definition of done. Per-stack standards are generated for your chosen stack, kept current.
- **A doc stack** (`docs/`): product vision → requirements → roadmap → architecture → data model → ADRs →
  backlog → specs, each with a template.
- **Living memory**: a routing skill keeps your AGENTS.md / architecture docs present-tense and correct, so a
  fresh-context agent always knows what already exists — without re-reading everything.

See [`docs/TEMPLATE_GUIDE.md`](./docs/TEMPLATE_GUIDE.md) for how it works, and [`docs/README.md`](./docs/README.md) for the doc map.

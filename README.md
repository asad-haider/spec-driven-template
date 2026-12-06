# Spec-Driven Development Template

A plug-and-play template for building a new project the spec-driven way: you describe the idea, the template
interviews you, researches a stack to industry standard, lays down enforced best-practice guardrails, scaffolds
to fit, and then runs a disciplined per-slice build loop. Works across Claude Code, Codex, and OpenCode.

## Quick start

```bash
# 1. Get the template into your new project's directory, with a FRESH git history
#    (you don't want this template's commit history in your project):
git clone https://your-host/spec-driven-template my-project   # or: cp -R spec-driven-template my-project
cd my-project
rm -rf .git && git init          # start your project's own history
bash scripts/sync-agent-skills.sh   # recreate the .claude/skills links (one time, after clone)
```

Then open the project in your agent (Claude Code, Codex, or OpenCode) and run the skills **by typing the
slash command** (or asking the agent to use the skill by name):

```
/bootstrap-project       # New idea, empty repo. Phase-gated: interviews you, researches + decides the stack
                         # (writes ADR-0001), scaffolds to fit, seeds vision + backlog. Approve each phase.

/adopt-existing-project  # Existing codebase, no spec-driven setup yet. Phase-gated: read-only surveys the code,
                         # confirms the profile, derives baseline docs + ADR-0001 from evidence, seeds a thin
                         # backlog for NEW work only (no retro-specs). Approve each phase.

/setup-best-practices    # Researches your locked stack, generates enforced <stack>-standards.md rules
                         # + runnable lint/type/test config. Approve each rule file.
```

After that, build one slice at a time — each in a fresh session keeps context small and cheap:

```
discover-feature  →  start-workstream  →  write-spec (if the slice has none)  →  implement-slice
(new feature idea)                      →  verify-slice  →  sync-living-docs  →  commit
```

New here? Read [`docs/TEMPLATE_GUIDE.md`](./docs/TEMPLATE_GUIDE.md) first — it explains each step and why.

## What you get

- **Ten skills** (`.agents/skills/`) that force agents to read, cross-check, and verify against your docs.
- **Enforced standards** (`.claude/rules/`): an anti-slop code standard (minimal comments, small files, no
  duplication, extract-to-shared), a test-discipline clamp (one test per behaviour; extend tests, don't pile
  on), and a definition of done. Per-stack standards are generated for your chosen stack, kept current.
- **A doc stack** (`docs/`): product vision → requirements → roadmap → architecture → data model → ADRs →
  backlog → specs, each with a template.
- **Living memory**: a routing skill keeps your AGENTS.md / architecture docs present-tense and correct, so a
  fresh-context agent always knows what already exists — without re-reading everything.

See [`docs/TEMPLATE_GUIDE.md`](./docs/TEMPLATE_GUIDE.md) for how it works, and [`docs/README.md`](./docs/README.md) for the doc map.

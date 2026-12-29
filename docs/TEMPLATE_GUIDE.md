# Template Guide

How this template works, and why it is shaped the way it is. Read once before your first project.

## The idea

Spec-driven development means the **spec is the source of truth** and code is produced from it — not the
reverse. This template packages that discipline so a fresh project idea can be "plugged in" and built to a
consistent bar, with instructions short enough to keep each session cheap.

## The lifecycle

```
clone → sync-agent-skills → /bootstrap-project (or /adopt-existing-project) → /setup-best-practices → per-slice loop
```

1. **bootstrap-project** (gated, once): interviews you one question at a time, researches the domain and
   candidate stacks with whatever research tool is available, recommends and records the stack as ADR-0001,
   fills the glossary and guardrails, scaffolds to fit the project's size (a small idea does NOT get a heavy
   monorepo), and seeds the vision/requirements/roadmap/architecture docs + a first backlog. Each phase shows
   you its artifact and waits for approval before the next.
   - **Already have a codebase?** Run **adopt-existing-project** instead (gated, once): it read-only surveys the
     existing code, confirms the detected profile with you, derives the baseline docs + ADR-0001 from evidence,
     and seeds a thin backlog for NEW work — it does NOT retro-spec what is already built. Then continue at
     step 2.
2. **setup-best-practices** (gated): for each element of the chosen stack, researches current best practice
   and generates an enforced `.claude/rules/<stack>-standards.md` (imperative `MUST`/`MUST NOT` directives,
   same shape as the built-in standards) plus runnable lint/type/test config. You approve each draft.
3. **Per-slice loop**: `start-workstream` → `discover-feature` (if a new feature idea has no backlog row yet) →
   `write-spec` (if the slice has none) → `review-slice` (spec) → `implement-slice` → `verify-slice` →
   `review-slice` (implementation) → `sync-living-docs` → commit. One slice per session keeps context small and
   cheap. `review-slice` is recommended and runs in a context that did not write the work (a subagent or a
   fresh session). Tests run in three tiers (testing-standards TST-RUN): the test file while implementing, the
   slice gate once in `verify-slice`, and the full gate at epic, merge or acceptance boundaries.

4. **Autopilot (optional)**: `plan-autopilot` front-loads every question (discovery per epic, an assumption
   red-team, the acceptance profile) and writes `docs/autopilot/`. `scripts/autopilot/autopilot.py run` then
   drives the per-slice loop unattended: the driver, not a model, picks slices, runs each step in a fresh CLI
   session, re-runs the spec's Verification block itself, rejects empty or test-deleting changes, requires a
   `review-slice` PASS, retries a bounded number of times, and parks what it cannot finish. An acceptance pass
   audits the finished work after every build round, parked slices or not; the run is complete only when every
   slice is done and acceptance finds no gaps (or a cap is hit).

## The two disciplines this template is strict about

- **Professional code, not AI-slop.** `coding-standards.md` enforces self-documenting names, almost no
  comments (never spec/ticket names or filename headers in comments), small files, no duplication, and
  extracting shared logic once three features need it.
- **Few, meaningful tests.** `testing-standards.md` clamps test volume: one test per named behaviour; when a
  slice extends an existing feature you extend its tests rather than adding a parallel pile; slow
  integration/e2e tests are consolidated by user journey, not written per change.

## Why it ports across models and stays cheap

Every skill and rule is written imperative, goal-first, with critical constraints early and a fixed output
contract — the form that ports best across models. Skills use progressive disclosure: the `SKILL.md` is short;
deep material lives in `references/`, loaded only when needed. Short, stable instruction files keep token cost
low and let prompt caching work.

## Harness portability

Skills live once in `.agents/skills/` (committed), which Codex, OpenCode and most other skill-aware tools read
directly. Claude Code reads `.claude/skills/` (links recreated by `scripts/sync-agent-skills.sh|.ps1` after a
clone — Windows junctions cannot be committed) and loads `.claude/rules/` natively. OpenCode loads the rules via
`opencode.jsonc`; other tools reach them through the root `AGENTS.md` pointers. Gemini CLI reads `AGENTS.md`
via `.gemini/settings.json`. Tested vs untested tools: README "Tool support".

## Keeping it clean

Run `scripts/check-template.sh` any time to confirm the invariants hold: skills within size limits, rules
within size limits, no domain leakage, all skill links resolving.

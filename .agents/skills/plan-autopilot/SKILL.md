---
name: plan-autopilot
description: Use once, with the human present, before an unattended autopilot run that builds the whole backlog. Front-loads every open question (discovery for each epic, an assumption red-team), fixes the acceptance profile, and writes the autonomy contract (POLICY.md, config.toml, queue.json) that scripts/autopilot reads. Not for normal per-slice work.
---

# Plan an Autopilot Run

The unattended loop (`scripts/autopilot/autopilot.py`) can only be as good as the plan it is given: an
unanswered question becomes a guess in every later slice. This skill does all the asking now, so the run never
needs to. Five gated phases; each ends by showing the human its artifact and WAITING for approval. Create a todo
per phase.

## 0. Preconditions

- `docs/decisions/adr/0001-*.md` exists (from `bootstrap-project` or `adopt-existing-project`).
- `setup-best-practices` has run: stack rules exist and the root `AGENTS.md` lists the four test-tier commands
  (testing-standards TST-087), and they work.
- The working tree is clean.
Missing any → run that skill first, then come back.

## Phase 1 — Discovery for every epic

For each epic in `docs/backlog/BACKLOG.md` (and each v1 requirement in `docs/product/` with no row yet), run
`discover-feature`. Batch the interview per epic: ask the whole frontier of open questions in one round, each
with your recommended answer, worded so "yes" accepts it. Look up facts yourself; ask only for decisions.
Outcome: backlog rows sized to one slice each (one fresh session, a handful of files, up to ~10 ACs), with
dependencies named. → Show the backlog, get approval.

## Phase 2 — Assumption red-team

Read every row as a stranger would and list, per row: hidden assumptions, places where two engineers would
build different things, undefined terms, and edge-case families with no stated behaviour (the judgement items
in [review-slice's spec checklist](../review-slice/references/spec-review.md)). Give each a recommended answer.
The human resolves each one; route every answer to its home (backlog AC, `GLOSSARY.md`, requirements, or an ADR
via `write-adr`). Done when the list is empty, or every remaining item is a default the human delegated to the
policy. → Show the resolved list, get approval.

## Phase 3 — Acceptance profile

Agree what "the project is done" means, per profile, and the full-gate commands that prove it:
- **HTTP API:** contract or fuzz tests against the API schema, plus every documented success and error response.
- **UI:** browser e2e for every critical journey: happy path, validation errors, empty states, recovery.
- **CLI or script:** black-box tests of commands, exit codes, output, and bad input.
- **Library:** public-API tests plus an install smoke test.
If the tooling does not exist yet, add early backlog rows that set it up. → Show the profile and commands, get
approval.

## Phase 4 — Write the contract

From the templates in [references/](references/), write:
- `docs/autopilot/POLICY.md` from [policy-template.md](references/policy-template.md): decisions the agent
  may take alone, the four stop reasons, the acceptance profile.
- `docs/autopilot/config.toml` from [config-template.toml](references/config-template.toml): which profile each
  role uses, and under `[models]` an optional `<role> = "<model id>"` to pin a model (a different model family
  for the reviewer roles is stronger; the same one is allowed); caps; the full-gate commands; protected paths
  (lint/type/test/CI config). Replace every `<placeholder>`.
- `docs/autopilot/queue.json`: one entry per backlog row, in build order, shaped as in
  [queue-format.md](references/queue-format.md).
- `docs/autopilot/RULINGS.md`: the heading `# Rulings` and nothing else.
- `/.autopilot/` added to `.gitignore`.

## Phase 5 — Preflight and the final gate

Run `python3 scripts/autopilot/autopilot.py preflight` and fix every error. Show the human the policy, config
and queue together: this is the last time a human sees the plan before the run. On approval, commit them as
`docs(autopilot): plan the run`.

## Close

Tell the human how to start and where results land:
- `python3 scripts/autopilot/autopilot.py run` (`py` on Windows), inside a container, VM, or throwaway clone:
  the agents run with permission prompts disabled.
- The run works on its own `autopilot/<timestamp>` branch; a human merges.
- Results: `docs/autopilot/REPORT.md`, `RULINGS.md` (decisions to audit), `ATTENTION.md` (items parked for a
  human). `python3 scripts/autopilot/autopilot.py status` shows the queue at any time.

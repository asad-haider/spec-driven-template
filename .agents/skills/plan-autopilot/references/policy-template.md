# Autopilot policy

The contract an unattended run works under. Agents read it in every step; the human approved it before the run.

## Decisions the agent takes alone

Inside these bounds the agent decides, logs one line in `RULINGS.md`, and continues:
- Reversible implementation choices consistent with an ADR, the stack rules, or an existing convention.
- Names, file placement, internal structure, test layout.
- Copy and error-message wording, unless the backlog or a spec fixes it.
- <project-specific delegated defaults from the assumption red-team>

## Stop reasons

The agent writes the flag file and ends the step for:
1. An irreversible or destructive action: data deletion, history rewrite, a migration on shared data.
2. A security-sensitive decision: authentication, authorisation, secrets, exposing data.
3. An external side effect: deploy, publish, push, a paid API call, email, anything outside this repo.
4. A spec or ADR so contradictory that every path forward is a guess.
<project-specific additions, e.g. a pricing or legal choice>

## Acceptance profile

<API / UI / CLI / library: what "the project is done" means, and the journeys or endpoints that must be covered.>
The full-gate commands live in `config.toml` `[gates] full`.

## Out of bounds

- Changing a frozen acceptance criterion to fit the code (raise a flag instead).
- Weakening, skipping, or deleting a test to reach green.
- Editing `docs/autopilot/queue.json`, `POLICY.md`, or `config.toml`.

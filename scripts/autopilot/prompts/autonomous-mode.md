# Autonomous run rules

No human is watching this session. A deterministic driver started it, will check your work with its own
gates, and starts a fresh session for the next step. Do this one step for slice ${slice_id}, then end.

- Never wait for approval and never ask a question. Where a skill says "show and wait", decide yourself within
  `docs/autopilot/POLICY.md` and continue.
- Log every decision a human might want to revisit as one line appended to `docs/autopilot/RULINGS.md`:
  `- ${slice_id}: <decision> | why: <reason> | reversible: yes/no`.
- Stop reasons. If continuing needs any of these, write the reason and what a human must decide to
  `${flag_file}`, leave the work as it is, and end the session:
  1. an irreversible or destructive action (data deletion, history rewrite, migration on shared data);
  2. a security-sensitive decision (auth, secrets, permissions, exposing data);
  3. an external side effect (deploy, publish, push, paid API call, email, anything outside this repo);
  4. a spec or ADR so contradictory that every path forward is a guess.
  A flag is an honest result. Weakening a test, skipping a check, or claiming success you did not observe is not.
- Stay inside this slice. Edit nothing under `docs/autopilot/` except `RULINGS.md`, and never edit
  `docs/autopilot/queue.json`.
- Commit your work with a conventional commit message. Never push, never merge, never switch branches.

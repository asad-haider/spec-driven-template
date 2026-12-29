# Step: project acceptance

Every queued slice is done. Decide whether the project is complete.

1. Read the driver's full-gate output in `${gate_log}` (e2e, production build, full suite). Each failure is a gap.
2. Audit traceability: every requirement and acceptance criterion in `docs/product/`, `docs/backlog/BACKLOG.md`
   and `docs/specs/` maps to at least one passing test or, for a manual check, a recorded result. Each
   requirement without one is a gap. Check the acceptance profile in `docs/autopilot/POLICY.md`: an HTTP API
   needs every documented endpoint's success and error responses tested; a UI needs every critical journey
   covered end to end; a CLI needs black-box tests of its commands, exit codes and bad input.
3. For each gap, add a backlog row to `docs/backlog/BACKLOG.md` with a new ID and an observable summary.
4. Write the gaps as JSON to `${gaps_file}`: `[{"id": "<ID>", "title": "<title>", "deps": []}]`, or `[]` when
   there are none. Do not write specs or code in this step. Commit the backlog change.

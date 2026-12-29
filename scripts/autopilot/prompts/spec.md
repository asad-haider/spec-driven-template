# Step: write the spec

Use the `write-spec` skill to write the spec for backlog item ${slice_id} ("${title}") at `${spec}`. Read the
backlog row and the docs the skill names; follow `docs/specs/SPEC_TEMPLATE.md` and
`.claude/rules/spec-standards.md`, including a Verification block that names this slice's new tests. State in
the spec every decision in `docs/autopilot/POLICY.md` that applies to this slice. Set its
Status to approved. Do not implement anything. Commit the spec.

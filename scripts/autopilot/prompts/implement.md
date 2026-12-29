# Step: implement the slice

Use the `implement-slice` skill for slice ${slice_id}, spec `${spec}`, end to end including `verify-slice`.
The slice starts at commit `${base}`. Run each check once at its tier (`.claude/rules/testing-standards.md`
TST-RUN); the driver re-runs the spec's Verification block after you finish. Skip the optional review step:
the driver runs `review-slice` in a fresh session. Commit the verified slice.

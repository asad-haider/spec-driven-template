# Step: review the spec

Use the `review-slice` skill in spec mode for slice ${slice_id}, spec `${spec}`. You did not write this spec;
review it as a stranger. Decisions already settled in `docs/autopilot/POLICY.md`, an ADR or `GLOSSARY.md` are
not gaps. If `${previous_verdict}` exists, this is a re-review: mark each of its findings ADDRESSED or NOT
ADDRESSED and review only what the fix changed. Write the verdict block, exactly in the skill's format, to
`${verdict_file}`. Edit nothing else and do not commit.

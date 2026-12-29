# Step: review the implementation

Use the `review-slice` skill in implementation mode for slice ${slice_id}, spec `${spec}`, base commit
`${base}`. You did not write this code; review it as a stranger. The driver's gate output is in
`${gate_log}`: treat it as the verify evidence and do not re-run the suite. If `${previous_verdict}` exists,
this is a re-review: mark each of its findings ADDRESSED or NOT ADDRESSED and review only what changed since.
Write the verdict block, exactly in the skill's format, to `${verdict_file}`. Edit nothing else and do not
commit.

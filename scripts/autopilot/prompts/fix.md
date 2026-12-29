# Step: fix the slice

Slice ${slice_id} (spec `${spec}`, started at `${base}`) did not pass. Read `${findings_file}`: it holds either
the driver's failing gate output or a review verdict. Fix every failure and every Critical and Important
finding, in scope only. Re-run the tests covering the files you change, then the spec's Verification block
once (`.claude/rules/testing-standards.md` TST-085). Never weaken, skip, or delete a test to get green; if the
finding is wrong or needs a decision outside the policy, write the flag file instead. Commit the fix.

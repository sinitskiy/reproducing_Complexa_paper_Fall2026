# Errors found in AI results

*Kinshuk Singh. Week 8, HW8B. Sources: runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md,
findings/ERROR_REGISTER.md, runs/2026-10-25-opus5-complexa-v4/pair_summary.csv*

---

## Error 1: Search methods generated far more candidates than requested

Beam search and steered resampling each produced 44 candidates when only 11 were requested,
because both methods emit beam_width finals per sample rather than one per sample. Tree search
ran about 5 times the naive estimate for the same reason.

If cost is estimated from the requested sample count the budget is off by 4 times, and pairs
run out of budget mid-run with no warning. Success rates computed on the wrong denominator
are also misleading.

Found manually after the first jobs finished, by comparing the requested count in the config
against what actually appeared in the results folder. The gap was 4 times on beam and steered
and about 5 times on tree search.

Fixed by updating the cost model to use actual candidate counts from the results folder rather
than the config value. The harness itself was not changed — this is a planning and documentation
gap, not a code bug.

Always verify actual output counts before trusting any budget estimate. Never read the requested
sample count from the config as a stand-in for what was actually generated.

---

## Error 2: Jobs marked as CPU-only silently allocated a GPU

Eight helper jobs had CPU-only headers but each allocated a GPU anyway. The connector passes
partition, GPU resource and time flags on the command line, which override the job directives
written inside the script.

The job headers were false and wall clock was silently capped at 10 minutes instead of the 60
the script requested. Any job needing more than 10 minutes would have failed without explanation,
and the ledger was misleading because those jobs appeared to cost nothing.

Caught by comparing the audit log against the scheduler output and finding GPU allocations on
jobs the headers said cost nothing. Total cost was 0.0147 GPU-hours — small but the false
headers made the ledger untrustworthy.

Fixed by passing the partition and GPU resource flags explicitly in every connector call rather
than relying on the script headers alone.

Never rely on script headers alone when submitting through the connector. Pass the partition
and resource flags explicitly on every connector call.

---

## Error 3: The GPU-hour ledger silently dropped early charges

The harvest script used a hardcoded start time that sat four hours inside the actual run start.
Any job that started and finished before that window was silently excluded from the ledger.

The total GPU-hours reported was quietly too low. Any budget comparison built from a ledger
like this is wrong without knowing whether the window was set correctly.

Found by checking the jobs log against the scheduler output and noticing that early job IDs
were missing from the ledger entirely.

Fixed by switching to a dynamic start time derived from today and verifying the window covered
the full run. The ledger was corrected by hand after the fact.

Always derive the sacct window from the actual first job timestamp rather than a hardcoded
value. Verify the window covers the full run before reporting any totals.

---

## Error 4: Rerunning a job with the same run name mixed old and new output

When beam search and steered resampling were rerun after a contamination fix, the new output
landed in the same directory as the previous attempt because the run name was reused. The
harvest counted both together and 2631 candidates appeared where the real number was 748.

Anyone reading that number would conclude the method generated far more than it did, throwing
off success rates, efficiency comparisons and any cost-per-success figure built from them.

Caught when a fix that should have reduced the candidate count instead appeared to triple it.
Checking file timestamps against run timestamps revealed the stale files from the earlier
attempt sitting alongside the new ones.

Fixed by archiving prior output with a timestamp label before rerunning. The contaminated
counts were marked as such and dropped from results. The agent now checks for existing output
under a run name before generating.

Always check for existing output before resubmitting a job. Archive old results explicitly
with a clear label rather than writing into the same directory.

---

## Error 5: The run summary file reported no results for pairs that had real data

Five of 15 pairs showed no results in the run summary file while the curve files contained real
measured numbers for those exact same pairs.

Anyone using the summary file as the source of truth would think those five pairs failed to
produce output and might rerun them, wasting GPU budget and misreporting the run's completeness.

Caught automatically by a cross-reference check that compared the summary file against the
curve files and independently flagged 4 of the 5 bad rows. Confirmed by hand for all 5.

Not yet fixed in the pipeline. The summary file was written before evaluation completed for
those pairs and was never updated. A post-run validation step is needed.

Never treat the run summary file as the final word on completeness. Always cross-reference
against the curve files directly, or run the automated check before reporting any results.

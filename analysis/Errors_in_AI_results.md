*Anukool. Week 8, HW8B. Sources: `runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md`, `findings/ERROR_REGISTER.md`, `runs/2026-10-25-opus5-complexa-v4/pair_summary.csv`*

# Errors Found in AI Results 

## Error 1: Search methods produced more candidates than requested

Beam search and steered resampling each returned 44 candidates against a request of 11. Both methods output `beam_width` final candidates per sample, not one. Tree search used roughly 5 times the naive estimate for the same reason.

Budgets based on the requested count were off by 4x, so pairs could run out of budget mid-run with no warning. Success rates were also computed on the wrong denominator and were misleading.

**How it was found:** After the first jobs finished, someone compared the config's requested count with what was in the results folder. The gap was 4x for beam and steered, and about 5x for tree search.

**Fix:** The cost model now uses actual candidate counts from the results folder. The harness was not changed, since this was a planning and documentation gap rather than a code bug.

**Lesson:** Check real output counts before trusting any budget estimate, and never use the config's sample count as a proxy for what was generated.

## Error 2: CPU-only jobs quietly got a GPU

Eight helper jobs had CPU-only headers but each was allocated a GPU. The connector sends partition, GPU, and time flags on the command line, and these override the directives inside the script.

The headers were therefore wrong, and wall time was capped at 10 minutes instead of the 60 requested. Any job needing more than 10 minutes would have failed with no explanation. The ledger also made these jobs look free.

**How it was found:** Comparing the audit log with scheduler output showed GPU allocations on jobs whose headers said they cost nothing. The total was only 0.0147 GPU-hours, but the false headers made the ledger untrustworthy.

**Fix:** Every connector call now passes the partition and GPU resource flags explicitly.

**Lesson:** Don't depend on script headers when submitting through the connector. Set the partition and resource flags on every call.

## Error 3: The GPU-hour ledger dropped early jobs

The harvest script used a hardcoded start time that fell four hours after the real start of the run. Jobs that started and finished before that point were left out of the ledger.

The reported GPU-hour total was too low, so any budget comparison built on it was wrong.

**How it was found:** Comparing the jobs log with scheduler output showed early job IDs missing from the ledger.

**Fix:** The start time is now derived dynamically from the current date, and the window is checked to cover the whole run. The ledger was corrected by hand.

**Lesson:** Set the `sacct` window from the first actual job timestamp, not a fixed value, and confirm it covers the full run before reporting totals.

## Error 4: Reusing a run name mixed old and new output

After beam search and steered resampling were rerun following a contamination fix, the new output went into the same directory as the earlier attempt because the run name was the same. The harvest counted both, giving 2,631 candidates when the true number was 748.

That inflated figure would distort success rates, efficiency comparisons, and any cost-per-success calculation.

**How it was found:** A fix that should have lowered the candidate count appeared to triple it. Comparing file timestamps with run timestamps revealed stale files from the first attempt sitting next to the new ones.

**Fix:** Earlier output is now archived under a timestamped label before a rerun. The contaminated counts were flagged and removed from the results, and the agent now checks for existing output under a run name before generating.

**Lesson:** Look for existing output before resubmitting, and archive old results under a clear label instead of writing into the same directory.

## Error 5: The run summary showed no results for pairs that had data

Five of 15 pairs showed no results in the run summary file, even though the curve files held real measurements for those same pairs.

Anyone treating the summary as the source of truth would assume those pairs failed and might rerun them, wasting GPU budget and misreporting how complete the run was.

**How it was found:** An automated cross-check of the summary against the curve files flagged 4 of the 5 bad rows on its own. All 5 were then confirmed by hand.

**Status:** Not yet fixed in the pipeline. The summary was written before evaluation finished for those pairs and never updated. A post-run validation step is needed.

**Lesson:** Don't treat the summary file as proof of completeness. Cross-check against the curve files directly, or run the automated check, before reporting results.

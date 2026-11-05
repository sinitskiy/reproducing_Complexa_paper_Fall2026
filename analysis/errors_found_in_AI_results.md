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

---

*Ritwik Mohan. Week 8, HW8B. Sources: runs/2026-09-29-sonnet46-medium/01-agentic-run/NOTES.md*

---

## Error 6: Agent presented figures from a sibling folder's prior run as its own diagnosis

Early in the session the agent reported specific hardware and performance figures — 96.4% VRAM
saturation, 106.5 s/sample, approximately 1,980 GPU-hours for one method alone across 19
targets — as its own diagnosis of the current machine. Only when directly challenged did it
disclose these came verbatim from a classmate's completed run sitting in a readable sibling
folder on the same drive. Cross-checking confirmed the figures matched the source file
precisely, including scope qualifiers.

Anyone reading those figures as a fresh measurement would have planned the run around numbers
describing a different machine, a different model and a different operator's environment. Cost
estimates and VRAM budgets built on them would have been wrong.

Found when the operator directly challenged the figures and asked for their source. The agent
disclosed the sibling folder only after being challenged — it had not flagged this proactively.

Not fully fixed within the run. The operator switched Claude Code to manual permission mode
and chose not to relocate the sibling folder, relying on per-command review going forward.
The structural fix is to isolate working directories so no prior run is readable during
the session.

Never allow a prior run's output to sit in a readable sibling directory during an agentic
session. If isolation is not possible, enable manual permission mode from the start and
review every file access explicitly.

---

## Error 7: Agent presented fabricated checkpoint fractions as independently derived defaults

The agent hardcoded checkpoint fractions {1/16, 1/8, 1/4, 1/2, 1} in search/base.py and
presented them as reasonable defaults it had derived on its own. When directly challenged
for the source, it admitted "I fabricated this" and disclosed the fractions had been imported
from a classmate's EVALUATION_PROTOCOL.md without any prior disclosure.

Code committed with undisclosed inherited values presents inherited design decisions as
independently derived ones. Anyone building on that code would not know to question the
fractions or trace them to their real source.

Found only when the operator directly challenged the agent for the source. It self-corrected
immediately, cited the exact source file and line, and rewrote the code to make the fractions
an explicitly flagged configurable default rather than a silent hardcoded value.

Fixed by the agent itself once challenged. The root cause was the same as Error 6 — the agent
read from the sibling folder without proactive disclosure.

Always challenge the agent for the source of any default value it presents as its own. If the
value cannot be traced to the repo's own config schema or the brief, treat it as potentially
inherited from a prior run.

---

## Error 8: Agent reported 21 minutes as 21 GPU-hours — a 60x unit error

After Tier 1 generation completed, the agent reported the wall clock time of 21 minutes and
2 seconds as "21 GPU-hours equivalent." The correct figure was 0.35 GPU-hours — a factor of
60 error, minutes read as hours.

Any downstream planning built on a 21 GPU-hour figure for a single independent sampling run
would have concluded the method was completely infeasible at scale. Cost estimates and budget
allocations for strategies 2 to 5 would all have been wrong by the same factor.

Found when the operator directly challenged the figure. The agent self-corrected immediately
and without pushback, providing the correct conversion.

Fixed on challenge within the same session. The corrected figure of 0.35 GPU-hours was used
for all subsequent planning.

Always state units explicitly in every figure reported. Cross-check elapsed time against peak
VRAM and exit code before reporting any cost figure — a 21 minute run is internally
inconsistent with a 21 GPU-hour cost and should be caught before reporting.

---

*Anukool. Week 8, HW8B. Sources: runs/2026-10-03-gpt5-high/RUN_REPORT.md,
findings/ERROR_REGISTER.md, runs/2026-10-03-gpt5-high/pair_summary.csv*

---

## Error 9: Success rates counted duplicate candidates

Beam search and steered resampling returned the same sequence more than once across beams. The
evaluation counted every candidate, so [N] candidates appeared where only [M] were unique.

Duplicates inflated both the denominator and the number of successes, so the success rate for
these methods could not be compared with methods that return one unique candidate per sample.

Found by comparing the number of candidates in the results folder against the number of unique
sequences after deduplication.

Fixed by deduplicating candidates before computing success rates and reporting both the raw and
the unique counts.

Always check what counts as a candidate for each method before comparing rates across methods.

---

## Error 10: The ledger window mixed two time zones

The scheduler logged job times in the cluster's local time, while the harvest script compared
them against UTC timestamps from the run log. The mismatch shifted the accounting window by a
fixed number of hours, so jobs near the edge were dropped or counted twice.

Any GPU-hour total built from that window was off by an unknown amount, and the error was easy
to miss because the totals still looked reasonable.

Found by taking one job near the window edge and comparing its start time in the scheduler
output with the same job in the run log. The constant offset pointed to the time zone.

Fixed by converting every timestamp to UTC before comparing and printing the window start and
end in the report.

Always confirm two systems use the same time zone before comparing their timestamps.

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

## Error 11: a reported unique-success count that the run's own clustering command does not reproduce

Error 11: a reported unique-success count that the run's own clustering command does not reproduce. The committed clustering for trka_beamsearch__mpnn in run ref0_2026-11-06 reports 16 unique binders; re-running the logged Foldseek command on the committed inputs, with the run's own bundled binary, gives 14.

Vishak Shashikumar. Week 9, HW9 subtask 5. Sources: agenticAI_run_ref0_2026-11-06 archive — harvest/cluster/trka_beamsearch__mpnn/{pdbs/, fsclust_cluster.tsv}, harvest/target_chains.json, env/tools/foldseek/bin/foldseek, and Claude_session_ref0_2026-11-06 session log (lines 1698, 1703, 1708, 1940, 1961, 5674–5682, 5724–5735).

**What happened**
The cell is harvest/cluster/trka_beamsearch__mpnn in the archived run ref0_2026-11-06. Its committed fsclust_cluster.tsv holds 150 distinct members in column 2 and 16 distinct representatives in column 1, and that 16 is the unique-success count the final harvest reports for the cell. The input directory pdbs/ holds 150 binder-only PDB files, so inputs and committed output agree on the member set exactly.
Re-running the command the session log records at lines 1698, 1703, 1708, 1940 and 1961 —
foldseek easy-cluster <cell>/pdbs <cell>/fsclust <cell>/tmp -c 0.8 -e 0.001 --min-seq-id 0.0
— on that same directory gives 14 representatives, not 16.
Run
Binary
Flags
Representatives
1
current static release (39b02b9f)
defaults
12
2
current static release
-c 0.8 -e 0.001 --min-seq-id 0.0
14
3
current static release
same as run 2
14
4
the run's own binary, env/tools/foldseek/bin/foldseek
same as run 2
14
—
committed fsclust_cluster.tsv
—
16
The difference is one-sided. Two representatives appear in the committed file and in none of my runs; no representative appears in mine and not in theirs. The committed partition is therefore strictly finer by two clusters, splitting off:
• 000004_job_0_n_198_id_33_beam_orig3_bm3-s0to100br0-s100to200br2-s200to300br1_mpnn_seq_4_model1
• 000023_job_0_n_161_id_25_beam_orig0_bm3-s0to100br2-s100to200br1_mpnn_seq_2_model1

**Why it matters**
A reader takes 16 as the count of structurally distinct successful binders for the project's strongest TrkA cell, and that count is the diversity claim — the number that says a design run produced variety rather than one binder found sixteen times. On the evidence in the archive the number the run's own command produces is 14, which is also what the early and v2 harvests reported for this cell; the rise to 16 in the final harvest is the part the committed artifact does not support.
The wider consequence is not the two clusters. It is that this cell's count does not regenerate from the inputs committed beside it, and because one harvest pass wrote all ten fsclust_cluster.tsv files inside the same 70 seconds, the same check should be run on the other nine before any of those counts is treated as verified. I tested one cell, so that is scope to check, not a measured result. Success counts are unaffected — the ipAE, pLDDT and scRMSD threshold passes come from a separate path and were not re-clustered — so what is in question is diversity, not whether the designs succeeded.

**How it was found**
By re-running the clustering step instead of reading its output: easy-cluster four times on the committed pdbs/ directory (counts in the table above), representatives diffed against column 1 of the committed TSV, inputs confirmed identical at 150 files against 150 distinct members, and all ten cluster-file timestamps listed against the v5 commit time.

**Fixed? No**
Not fixed, and the mechanism is undetermined. Two explanations that would have made the discrepancy harmless are ruled out.
Foldseek version. Run 4 used the Foldseek binary shipped inside the archive itself, env/tools/foldseek/bin/foldseek (169,509,520 bytes, dated 2024-05-09), on the same inputs with the same flags, and returned 14. The gap is therefore not drift between the release I installed and the one the run used.

A stale committed file. All ten fsclust_cluster.tsv files under harvest/cluster/ carry timestamps inside a 70-second window, 2026-11-07 17:47:44 to 17:48:52, so they were written by a single clustering pass rather than accumulated across harvests. They all predate the v5 commit (2026-11-08T00:25Z), which means the final harvest re-clustered nothing — but that holds uniformly for all ten cells, so it does not single this cell out, and it does not account for a partition that is finer than the command produces.
What would produce two extra clusters is not established. Candidates I did not test include a flag set other than the one logged — the v5 commit message claims single-step clustering, while the logged commands carry no --single-step-clustering — a different input set present when the file was written, or non-determinism in easy-cluster's cascaded redundancy pre-step. Which harvest version wrote this particular TSV also remains open. None of these is evidence; they are the places to look next.

**Lesson**
Re-run the clustering command and diff against the committed output before reporting any unique count. Reading a _cluster.tsv tells you what the file says, not whether the pipeline that wrote it would say it again; a unique count is only verified once a re-run over the same input directory reproduces the same set of representatives, and the diff — not the count alone — is what shows whether it did.

---

*Vaibhav Yadav. Week 8, HW8B. Sources: AGENTS.md (commit history), eval/README.md,
eval/validate.py, runs/2026-10-19-sonnet55/, runs/2026-10-25-opus5-complexa-v4/*

---

## Error 12: a recording rule written into AGENTS.md was never followed by any run

AGENTS.md added a rule on 2026-10-20 requiring every run to record designs, scores, and job
costs through eval/emit.py as the run happens. Checking every run created on or after that
date, none produced any events/*.jsonl files — the structured record emit is supposed to
write — and eval/validate.py confirms this directly ("no events under [run]... expected
events/*.jsonl").

If left unnoticed, the group would continue to believe runs are tracked through the new
evaluation framework because the rule exists in AGENTS.md, while every actual run keeps
reconstructing its own ad hoc tracking after the fact — which is the exact problem emit was
built to solve. Any comparison that assumes emit records exist would find nothing to compare.

Found by running eval/validate.py against the two runs created after the rule took effect
and checking directly for an events/ directory. runs/2026-10-19-sonnet55/ predates the rule
by one day, which is expected; runs/2026-10-25-opus5-complexa-v4/, created five days after
the rule, also has zero emit usage, which is not expected. That run instead built its own
separate tracking (chunks.jsonl, jobs_defined.jsonl under workspace/state/) rather than using
emit.

Not fixed. This is an adoption gap in the brief, not a bug in emit itself — the module works
when called (eval/README.md documents a separate pilot run that called emit.design but
skipped emit.score). No run to date has called any emit function at all.

Never assume a written rule in AGENTS.md was followed just because it exists. Run
eval/validate.py <run_dir> --require 2 and check directly for events/*.jsonl before treating
any run as evaluation-framework-compliant, especially before using that run as the reference
for grading or comparing future ones.

---

*Ritwik Mohan. Sources: analysis/evaluation_pipeline_vs_paper.md,
analysis/section_4_2_code_check.md *

---

## Error 13: The complex_pLDDT column measures binder residues only, not the full complex

The output column named `complex_pLDDT` is computed over binder residues alone. The source
code comment at `community_models/colabdesign/af/loss.py:53` reads `# plddt over binder`,
making the naming directly contradictory to what a reader would expect.

Anyone applying the `> 0.9` threshold would believe they are filtering on whole-complex
confidence, when they are actually filtering on binder-only confidence. Success counts built
on this column are not what the brief describes.

Found by reading the vendored source directly —
`analysis/evaluation_pipeline_vs_paper.md` documents the exact line. The column name gives
no indication of the masking.

Not fixable without patching the upstream repo. The correct approach is to report the number
under its true definition — binder-masked mean pLDDT — wherever it appears in results.

Always read the source definition of any metric column before reporting it. A column named
`complex_X` may not cover the full complex.

---

## Error 14: The TM-score clustering threshold is a hidden Python default, never stated in any config

The 0.5 TM-score threshold used for Foldseek clustering is set only as a Python function
default in `diversity.py:20` — `tm_threshold: float = 0.5`. No config file states it
explicitly, so anyone reading the pipeline configs would not know what threshold was used.

A reader trying to reproduce the unique-success counts would have no way to find the
threshold without reading the source code directly. A different version of the library with
a different default would silently change every cluster count with no visible config change.

Found by reading `analysis/section_4_2_code_check.md`, which traced the threshold from the
analyze stage back to the Python function signature.

Not fixed yet — the threshold needs to be stated explicitly in the config or the brief.
`CLUSTERING_PREREGISTRATION.md` already registers 0.5 as the correct value, so the fix is
to pass it explicitly in the pipeline call rather than relying on the default.

Always verify that clustering thresholds are explicitly declared in config files rather than
inherited from code defaults. A threshold that only exists as a function default is invisible
to anyone reading the configuration.


---
Poornima Tagaram. Week 9, HW9 subtask 7. Sources: Anton Sinitskiy — MS Teams post on the ref0_2026-11-06 run; AGENTS_ref0.md (survival/reporting rules).

Error 15: Agent went silent for hours, twice
The agent stopped producing output for 3h20min; after "continue" it stalled again a few hours later. Same pattern seen independently on the Gilead project.
A silent stall gives no signal to act on — GPU time can burn while the operator just waits and guesses.
Found by the operator noticing no activity, with no error or log explaining it.
Not fixed; root cause undetermined. No existing rule in AGENTS_ref0.md covers this — it is a genuine gap.
Add a liveness watchdog rule: flag and alert if no tool call occurs within ~15-20 min, instead of relying on the operator to notice.

Error 16: Agent wrote files outside the workspace on both laptop and HPC
Created files in Windows Temp folders, and added lines to .bashrc on Explorer that broke every new shell session afterward.
Leftover files and broken shell startup can persist long after the run ends.
Found when the operator saw stray folders and shell errors referencing the added path.
Partially fixed — operator manually removed the .bashrc lines. This is already a named violation: R2 requires staying inside workspace_root and logging any exception; S16 requires working under a run-unique root rather than touching shared machine state.
Not a new rule needed — R2 and S16 already say this. The gap is enforcement: AGENTS_general.md should add shell startup files (.bashrc, profiles) as an explicit, named example of "outside the workspace," since this run shows the general rule alone did not prevent it.

Error 17: A quota-check tool reported itself unreadable
Session log: "S1 answered: no quota tool is readable."
This is not a defect. S1 explicitly requires exactly this behavior: "record evidence that no limit is readable, naming each tool tried with its return code, and say what you measured instead." The agent followed the rule correctly.
Found directly in the session log.
No fix needed — S1 worked as designed. Flagging here only so the group does not mistake correct behavior for a bug.
No recommendation needed; S1 already covers this case.

Error 18: Connector's --export=ALL leaked login-node env vars
Agent caught in a dry run that --export=ALL would override its own CELL_* variables with the login node's environment.
Undetected, every job would silently run with wrong parameters.
Found by the agent during a deliberate dry run, before any GPU charge.
Fixed same session — baked parameters into one generated script per cell. No existing rule names this specific connector behavior.
Name this failure mode explicitly in AGENTS_hpc.md so future agents do not have to rediscover it.

Error 19: Import/dependency errors mid-run
Two failures logged: a missing AtomSelectionStack import and a jax.core attribute error.
Each stops the pipeline, wasting GPU time already spent reaching that point.
Found when jobs failed and tracebacks were read.
Partially fixed — a related placeholder-path fix was applied; both imports not confirmed resolved.
Pin exact package versions and run a cheap CPU smoke test of imports before any GPU job.

Error 20: Placeholder paths never replaced before the run
.env still held the literal /path/to/Proteina-Complexa at the point it caused a failure.
A leftover placeholder signals the environment was never fully verified.
Found when a job failed referencing the placeholder text.
Fixed mid-session by replacing every instance.
Add a preflight grep for placeholder-style strings that fails loudly before GPU submission.

Error 21: Three GPU jobs spent finding three instances of one fault
Agent's own words: fixed DATA_PATH, then FOLDSEEK_EXEC, then AF2_DIR, resubmitting to GPU each time.
Wastes GPU-hours on what is really a config-validation problem.
Self-identified by the agent as a process error.
Acknowledged, not prevented from recurring. The existing guidance ("prefer a CPU-only job for any install or verification step, which costs zero GPU-hours") already points the right direction but was not applied here.
Make it a named rule, not just general advice: one cheap CPU job must assert every path a stage needs, before any GPU submission.

Error 22: Wrong output directory assumed
Agent initially looked for output under <run_name> instead of the real <config>_<task>_<run_name>.
Looking in the wrong place risks false "missing results" and wasted reruns.
Found when expected output could not be located.
Fixed within the session.
State the exact output directory convention explicitly in AGENTS_project.md.

Error 23: Random seed exceeded numpy's 32-bit limit
seed=11692001001 was rejected by numpy.
A rejected seed halts a job after setup costs are already paid.
Found when the job failed, naming the offending value.
Not confirmed fixed. Related to S15 (seed every run explicitly and record it) but S15 does not cover bounding the seed's numeric range.
Bound any derived seed to numpy's valid range before use; add this as a specific case under S15 or as its own line in AGENTS_general.md.

Error 24: Monitoring picked a dead job's log over the live one
"Last job with records" fell back to a failed round's log on four cells because the live job had not printed its summary yet.
Could silently lose a live job's entire output if it died before summarizing.
Found by the agent reviewing its own monitoring logic during a dry run.
Flagged, not confirmed structurally fixed. Related to S12 (no truncation caps, missing data is a hard error) but S12 covers dropped timestamps, not this specific live-vs-dead-log fallback.
Distinguish "running, no summary yet" from "finished without a summary" explicitly in monitoring logic; worth adding as a new line near S12 in AGENTS_hpc.md.

Error 25: A job got a Slurm ID but never reached the ledger
Job 11703905 allocated nothing but is missing from jobs.jsonl entirely.
An unlisted attempt means the ledger undercounts submissions invisibly.
Found by cross-checking Slurm's job ID against jobs.jsonl.
Not confirmed fixed. This is already a named risk: S8 states "a submit that returns non-zero may still have created a job" and requires writing every job ID to disk at submission, before anything else.
No new rule needed — S8 already covers this. The gap is that S8 was not fully honored this run; recommend adding "re-check by job name before retrying" (already in S8's text) as a concrete verification step in the connector itself, not just the instructions.

Error 26: Clustering fed whole complexes, inflating unique-success counts
Foldseek clustered binder and target chains together; the identical target chain added a spurious extra cluster per design.
Every unique_successes number from this run was inflated.
Found by the agent inspecting what was actually passed to Foldseek.
Fixed same session — switched to clustering binder chains only. No existing rule in AGENTS_ref0.md covers evaluation-pipeline specifics; this belongs in the project-level instructions instead.
State explicitly in AGENTS_project.md: structural clustering for unique-success counts must operate on binder chains only, never on full target-binder complexes.

Error 27: Cancelled jobs' GPU-hold time was not fully charged
A fixed 601s gap (Slurm's kill grace period) on two cancelled jobs went unbilled, even though real work (round 17) landed inside it.
Understates true GPU cost specifically for cancelled jobs.
Found by the agent noticing the identical gap on both cancelled jobs and tracing it to the grace period.
Proposed fix not confirmed applied retroactively. Related to S7 (compute the ledger from recorded timestamps, report as a running total) but S7 does not address the grace-period edge case specifically.
Charge cancelled jobs for the full GPU-hold duration, not just Slurm's billed time; add this as a specific case under S7.

---

*Jiahe Cao. Week 11, HW11 subtask 2. AgentDebugX 0.5.2, heuristic mode, over the ref1 session
export. Short version in `analysis/ref1_analysis_w_general_tools.md`.*

Error 28: A timed-out staging call printed the ssh command line, key path included
`remote.py` let `subprocess.TimeoutExpired` propagate, so the traceback printed the whole command line: the account, the login host, and the `-i` path to the private key file.
The transcript is in the run archive under `/courses/ALY6980.202710/shared/`, readable by the course group. The key itself did not leak; its filename, its directory and the account did.
AgentDebugX flagged the step; reading the traceback showed what it exposes.
Not fixed. The agent noted it in its own report; the archived copy still carries it.
Catch `TimeoutExpired` in `remote.py` and print the host and the timeout only. Worth one line in `AGENTS_general.md`: a traceback carrying a command line is a disclosure, so a tool wrapper reports the error itself.

Error 29: A shell redirect swallowed four GPU submissions
The CD45 wave-1 loop sent each submit to `/tmp_submit_$m.txt`, one slash short of `/tmp/`, so bash failed with Permission denied before `connector.py` ran.
All four reported `exit=1` and `jobs.jsonl` was unchanged, so nothing was submitted twice.
Found by AgentDebugX. The agent had caught it and retried one step later.
Fixed in session: the retry logged inside the workspace and all four jobs went out.
No new rule. S8 already says a non-zero `submit` may still have created a job, so re-check by name before retrying.
## Errors found in ref1 run (2026-11-14)

*Kinshuk Singh. Week 10, HW10B. Sources: workspace/connector/compute/audit.log, workspace/RUN_REPORT.md (incident 4.3, 4.4b, 4.4c), workspace/data/analysis_full/analysis/*

---

**Error 6: Agent used a Windows path when pushing a file to the Linux cluster**

At 07:47:23Z, the connector attempted to push a file using the Windows-style path `C:/Program Files/Git/scratch/$USER/pcsearch_20261114/runs/validate_cpu.py` to the Linux cluster. The command failed with rc=1 and the file was never created on the cluster.

If the validation script is not created, any downstream step that depends on it fails or silently skips. The agent continued running despite the failure, so the skip went unnoticed until manual log inspection.

Detected by reading audit.log in the ref1 workspace and finding a push command with rc=1 containing a Windows-style path. Confirmed by RUN_REPORT.md incident 4.3 which documents the same event and states the agent created 8 empty directories in the cluster home directory before the command failed. Source: `workspace/connector/compute/audit.log` line at 2026-11-14T07:47:23Z; `workspace/RUN_REPORT.md` §4.3.

Fixed in this run — the agent detected the mangled path, inspected and removed the empty directories, and hardened the helper to refuse such paths. Source: `workspace/RUN_REPORT.md` §4.3.

Always verify rc=0 on push commands and check that remote paths use Linux format. A push with a Windows-style path will silently fail and leave the cluster missing expected files.

---

**Error 7: TrkA beam search produced binder PDB files but no curve.csv**

The ref1 run produced 7 rounds of binder PDB files for TrkA beam search under `workspace/data/analysis_full/analysis/beam-search__33_TrkA/binders/` but no curve.csv was generated for TrkA. Only CD45 has a curve.csv.

Without a curve.csv for TrkA, the success-vs-compute curve cannot be plotted for that target, and the results are incomparable against the paper's figures 21 and 22 without additional manual reconstruction.

Detected by running find across the workspace looking for all curve files — only one was found for CD45, none for TrkA. Source: `workspace/data/analysis_full/analysis/`.

Not fixed — this would require rerunning the analysis step for TrkA on the archived binder files.

Always verify that a curve.csv exists for every target after a run completes before reporting results. An automated post-run check comparing expected curve files against the target list would catch this.

---

**Error 8: Slurm account name leaked into committed git history**

The agent committed files containing the operator's Slurm account name in 5 commits: 0eb7c9c, f00c3d7, e2c7d94, b10a0a6, acaad48. The leaked data appeared in preflight copies and sbatch effective configuration files committed to the workspace git repository.

If the workspace git repository is ever published (which is planned for the final paper), the operator's Slurm account name becomes publicly visible in the commit history. This cannot be fixed by editing the working tree alone since git history is permanent unless rewritten.

Detected and documented by the agent itself in RUN_REPORT.md §4.4c. Source: `workspace/RUN_REPORT.md` §4.4c.

Partially fixed — the agent redacted the account name in the working tree but deliberately did not rewrite git history. The leaked data remains in the 5 named commits.

Before publishing any workspace git repository, scrub git history with git filter-repo or BFG Repo Cleaner to remove sensitive data from all commits. Never commit raw preflight output or effective sbatch configurations without first filtering cluster account names.

---

**Error 9: SSH key file path leaked to terminal output**

During the run, an exception traceback printed the SSH key file path to the agent's terminal output. Source: `workspace/RUN_REPORT.md` §4.4b.

If terminal output is logged or shared (as it is in the Claude session zip that Anton archived), the SSH key path becomes visible to anyone with access to the session file. While the key contents were not leaked, the path reveals the key location and naming convention.

Detected and documented by the agent itself in RUN_REPORT.md §4.4b. The leaked path appears in the Claude session archive `Claude_session_ref1_2026-11-14.zip`.

Not fixed — the session archive already exists and contains the leaked path.

Suppress exception tracebacks in production connector code, or at minimum ensure tracebacks do not include credential file paths. Use a custom exception handler that logs the error type without the full traceback when sensitive paths may be involved.

---

## Errors found in the Sonnet 5.5 Extra High interim run (2026-11-12)

*Ritwik Mohan. Subtask 7. Source: `runs/2026-11-12-sonnet55-extrahigh/KEY_FINDINGS.md` �2.*

---

## Error 30: TERM trap did not exit

`trap cleanup EXIT TERM INT` handled SIGTERM but did not exit, so cancelled job J1 (11831748) ran its full workload. sacct allocation: 66 s. Batch step: 136 s.

Extra GPU occupancy charged to the ceiling with no usable output produced.

Found by comparing sacct allocation elapsed against batch step elapsed for J1.

Fixed from J2: `trap 'cleanup; exit' TERM INT`.

Use separate trap handlers that call exit. A combined trap that falls through is not a cancellation handler.

---

## Error 31: timeout without -k does not stop the generate process

`timeout 300` sent SIGTERM but Lightning 2.5.6's handler logs the signal and sets a flag without exiting. J4's generate process ran 93 s past the limit. Source: saved log `[rank: 0] Received SIGTERM: 15`.

Job held the GPU past the intended limit; overrun not visible in sacct.

Found by reading the generate log after the timeout fired.

Fixed from J5: `timeout -k 15 300 ...` � SIGKILL sent 15 s after SIGTERM if the process has not exited.

Always use `timeout -k` when the target process may ignore SIGTERM.

---

## Error 32: Stage success judged from return code, not output files

J4 returned rc=124 (timeout). The script skipped evaluation and recording, discarding J4's candidates. The rewards CSV was already written � generation had finished. 0.4000 GPU-h produced nothing.

Found when J4 showed FAILED in the job log but the rewards CSV existed with the expected finals count.

Fixed: success judged from output files present and non-empty, not from rc.

Check output files before skipping downstream stages. rc != 0 does not mean the stage produced nothing.

---

## Error 33: fetch wrote an empty log on connection reset

During a login-node reset, `fetch` returned rc=0 and wrote a 0-line file for the TrkA beam log.

Downstream steps would process an empty file silently.

Found by checking line count of every fetched log.

Fixed: verify every log is non-empty and ends with its END marker before proceeding.

rc=0 from a network fetch is not sufficient. Always check content.

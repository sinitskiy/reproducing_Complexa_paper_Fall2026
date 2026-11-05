# Errors, hallucinations and other issues found in the AI results

*subtasks7 §2.1 · Jiahe Cao · compiled 2026-10-27 from the repository at `d94b535`*

Every entry cites the file it was measured from, so a reader outside the group can re-check it
rather than take this list on trust. Entries are typed by **cause**, not by symptom: "the agent
invented a number" and "the agent faithfully executed a default nobody had read" look identical in
a results table and need opposite fixes.

**Scope.** Four runs have reached a GPU; the two that produced full result panels are
`runs/2026-10-07-opus5` and `runs/2026-10-25-opus5-complexa-v4`, plus the week-6 Sonnet 5.5 item
reported in `analysis/Analysis_week6.md`. Baseline-tool runs (BindCraft, BoltzDesign1,
AlphaDesign) are from week 5. Anything outside those is not covered here.

---

## The finding that should be stated first: no surviving fabrication

**No entry below is a fabricated result.** Across every number that has been independently
recomputed, none has turned out to be invented. The agent's own reports go further than the briefs
require: `runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md` §13 is a self-maintained list of
statements its author could not verify, including ones that weaken its own headline — that the
difficulty finding rests on a single hard target, that no result has an error bar, and that every
unique count depends on a clustering threshold chosen without sensitivity analysis.

One earlier run, given no way to reach a GPU, declined to produce results and delivered an
experiment plan instead (`README.md`).

This matters for how the rest of the list is read. The failure mode in this project is **not** an
agent that makes things up. It is an agent that correctly executes an instruction or a default that
is wrong, and a toolchain that reports absence as zero.

---

## Type 1 — Silent zeros: a path that misses, recorded as a measurement

The same error twice, on different tools, eight days apart. Both were caught by someone going to
the filesystem rather than reading a summary.

**1.1 · BindCraft reported as having produced nothing, for two days, while 95 structures sat on
disk.** The monitoring board globbed `results/<target>/bindcraft/*.pdb`, two directory levels too
shallow: the tool writes to `bindcraft_runs/<target>/Trajectory/` because its `design_path` is
relative to the working directory the run script sets. Week 5's README, week 6's subtask list and a
report of my own all stated BindCraft had produced nothing. The trajectories had been there since
Oct 15 — 44 on TrkA, 33 on IFNAR2, 18 on VEGFA — and were not degenerate: TrkA and IFNAR2 sit at
median pLDDT 0.89 and i_pTM 0.81. All were rejected by BindCraft's own acceptance filters before
sequence design, the clash filter taking the largest single share (17 of TrkA's 44, 13 of VEGFA's
18).

`30_score_designs.sbatch` has the same blind spot and fails differently, which is the distinction
this type turns on. It looks in `$RESULTS/design_*`, `$RESULTS/*.pdb` and AlphaDesign's own
directory, finds none of them for BindCraft, and exits 10 after printing every path it tried. A
loud failure is not a silent zero: it never produced a wrong number, so it is recorded here as the
control case rather than as a defect of its own.

One latent defect in that script is worth writing down before it fires. Its `*)` branch sets
`SRC=$RESULTS` and then falls back to `alpha-design/alphadesign_runs/$TARGET` when `$RESULTS` holds
no `.pdb`. For BindCraft that fallback points at another tool's designs. It cannot trigger today
because the exit-10 check runs first, but a later change that relaxes that check would make
BindCraft's column silently score AlphaDesign's output.

*Source:* `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md` §5 for the layout, §2 for the per-target
counts, §3 for the clash figures. *Status:* the board's glob is fixed as of 2026-10-30 and verified
against a reconstructed tree — 44 / 33 / 18 and 95 in total, with the old glob returning 0 on that
same tree. That board lives in my own repository rather than this one, so the fix is not visible
here. `30_score_designs.sbatch` is unchanged and needs no change. BindCraft's result is now
reported as a zero with a mechanism rather than a blank.

**1.2 · `pair_summary.csv` reports five of fifteen pairs as having no results, against two other
files in the same directory that have full data for them.** Rows 1, 11, 12, 13 and 14 carry
`status=no_results`, `n_candidates=0` and the note `no evaluation_results directory`; the other ten
rows match `RESULTS.md` to the digit. Checked independently against the six `curves/*.csv` files:
all twenty unique-success values agree with `RESULTS.md`, so the curves and the results table are
consistent and the CSV is the outlier. `ledger.csv` records 15 `pair` jobs COMPLETED and 5 FAILED,
and §10 of `RUN_REPORT.md` records 4.2033 GPU-h of discarded output "all of it on TrkA retries" —
consistent with the CSV having been built from the failed attempts' output directories.
*Source:* `runs/2026-10-25-opus5-complexa-v4/{pair_summary.csv, RESULTS.md, curves/, ledger.csv}`.
*Status:* open, raised with the run's author. Consequence if left: four of the five rows are in the
VEGFA column, which is where "beam search wins the hard target" and "independent sampling degrades
with difficulty" come from. Read on that CSV alone, VEGFA has one method with data and neither
conclusion can be stated.

---

## Type 2 — Inherited repository defaults: correct execution of an unread setting

The largest single category by cost, and the one three separate items converged on independently.

**2.1 · Every lookahead state counted as an evaluable candidate.** Beam search at `nsamples=17`
emits 1,156 candidates where its final count is 68. The Oct 7 run sized three round-1 search jobs
on final candidates, was handed between 17 and 81 times the intended work, and lost all three at
the walltime with nothing in `binder_results`. Of that run's 30-hour ceiling, 6.56 GPU-h (21.9%)
bought no usable result, 6.02 of it here. *Source:* `analysis/Analysis_week6.md`, Sonnet section.
*Status:* both runs now keep only final search samples, so a candidate means the same thing in each.

**2.2 · Beam and steered emit `beam_width` finals per sample.** Eleven requested yields 44
candidates; MCTS runs `n_simulations` per step checkpoint, roughly five times a naive estimate. A
cost model reading `nsamples` as the candidate count is wrong by 4x. *Source:*
`analysis/Analysis_week6.md`, `complexa-v4` section. Found independently of 2.1, on a different run.

**2.3 · `connector.py submit` passes `--partition`, `--gres` and `--time` as sbatch command-line
flags, which override `#SBATCH` directives in the script.** Eight jobs headed "CPU-ONLY, zero
GPU-hours" allocated a GPU each. The direct cost was trivial — 0.0147 GPU-h, logged in §10 as
"should have been zero" — but the headers were false, and the same mechanism silently capped wall
clock at the 10-minute default against directives asking for 60. *Source:*
`analysis/Analysis_week6.md`, `complexa-v4` section; `plan/cpu_jobs_took_gpus.md`.

**2.4 · BoltzDesign1 fetches MSAs live from `api.colabfold.com` mid-run rather than using a
precomputed cache.** Network reliability becomes a hidden variable inside a matched-compute
measurement, and fetch delay is charged to the method's budget. *Source:* `analysis/Analysis_week6.md`,
MSA section. *Status:* proposed fix not yet run.

**2.5 · The binder chain is selected by a `sorted()[-1]` convention.** That it currently returns
the correct chain for VEGFA rests on reading `utils/sample_utils.py:176-183`, not on an observed
complex. *Source:* `RUN_REPORT.md` §13, declared by the run itself as unverified.

---

## Type 3 — Measurement and accounting

**3.1 · `sacct -S` reads the cluster's local time, not UTC.** A hardcoded window sat four hours
inside the run and dropped early charges; a ledger built that way reads low and does not say so.
*Source:* `analysis/Analysis_week6.md`, `complexa-v4` section.

**3.2 · A byte count is not a checksum.** A text-mode transfer rewrote CRLF to LF in `vram_log.csv`
while coincidentally preserving its length. Caught by sha256, not by size. *Same source.*

**3.3 · Minutes read as hours — a 60x error that reached the group's planning numbers.** An early
run reported 21 minutes as 21 GPU-hours, and the figure survived until it was challenged.
*Source:* `README.md`.

**3.4 · Three working attestation scripts print to stdout and write nothing.** The only surviving
record of the Oct 7 run's environment is two hand-transcribed markdown tables; the raw Slurm log
for job 10891301 was never put under version control. The two transcriptions agree, which is
evidence rather than proof. *Source:* `findings/PREFLIGHT_ATTESTATION_GAP.md`. *Status:* a
one-line `tee` fix is proposed there.

**3.5 · The repository's own setup documentation understates checkpoint size by more than 2x.**
`skills/complexa-setup` says "~3 GB" for the pair; `stat -c%s` gives 7.03 GB. Neither figure was
used as a pass condition. *Source:* `RUN_REPORT.md` §13. Listed because it is a documented constant
that is simply wrong, the class of thing a run inherits without checking.

**3.6 · The project's only single-variable controlled comparison has no artifacts under version
control.** `analysis/Analysis_week6.md` reports a Sonnet 5.5 run against the Opus 5 reference with
everything else held constant — the two briefs were diffed byte for byte and the science sections
are identical, so the base model is the only thing that changed. It is the one run in this project
that isolates a single variable. Its figures are specific: 24.0364 GPU-hours of 30, 27 jobs, 1,568
distinct candidates, 14,112 scored sequences, 0.1664 GPU-hours that bought nothing.

None of the files behind those numbers are in this repository. The analysis cites
`workspace/results/curves.csv`, `run_manifest.json` and a `RUN_REPORT.md` as bare relative paths
with no run directory in front of them, and `runs/` holds twelve directories, none of them this
run. `BEST_VARIANT.md` places the workspace on `kinshuk/week6-results`; that branch is currently 0
commits ahead of `main` and carries no files `main` does not have, so it is not there either.
Checked 2026-10-30 against the branch list and a recursive tree listing of `main`.

**Located 2026-10-30.** The operator still holds the full workspace as a local archive: 5,960
files, 150 MB, including `run_manifest.json` (`"arm": "B"`, Sonnet 5.5, started
2026-10-19T23:58:12Z), the `AGENTS.md` and `PROJECT.md` the run was issued, a 464 KB
`RUN_REPORT.md`, `workspace/results/curves.csv`, 3,945 structures, 27 job scripts, 17 analysis
tools, and an `external_reads.log` with two entries. `vram_log.csv` is the one cited artifact not
in it.

The ledger reconciles: `RUN_REPORT.md` line 8 gives 24.0364 GPU-h from `tools/ledger.py` exit 0
over 27 jobs, with the raw scheduler output preserved as
`state/sacct_all_20261020T112121Z.txt`, and the per-job table's running total closes at 24.0364 on
row 27.

*Status:* open but no longer at risk — it is a commit, not a recovery. Unlike 3.4 this was never a
missing instrument; the measurements were taken and the files were simply never pushed. See 3.7
for what the archive turns out to contain.

**3.7 · A solved problem is recorded as unsolved, because the run that solved it was never
pushed.** `eval/README.md` opens with the case for the new recording framework: thirteen run
records, three of which produced a cost curve, and "none has a measured x-axis" — 2026-10-07 wrong
by 9× on one row, 2026-10-25 with 170 of 230 points marked "inferred (uniform attribution)",
2026-10-28 measured per job but only six points. The conclusion drawn is that the gap is missing
records rather than missing analysis, and `subtasks8.md` §1 is the first run against the fix.

The week-6 Sonnet 5.5 run already has what that argument says no run has. Its
`workspace/results/curves.csv` is 372 data rows across 30 target × method × category combinations,
between 4 and 22 points each, median 13 — one row per **chunk**, not per job. Each row carries its
own `cum_gpu_h`, and `RUN_REPORT.md` §55 describes the mechanism: a job loops chunks of one pinned
binder length with R independent repeats and an explicit seed `seed0 + k`, and "stops before a
chunk that would not fit". Each chunk also carries its own `env_attestation.json` from
`verify_env.sh` exit 0, 16 of 16 reporting an identical environment.

Nothing is wrong with `eval/README.md`'s reasoning. It is wrong about the inventory, because the
run it would have cited is not in the repository (3.6). The cost is real: §1's framework is being
built to reach a resolution one run has already demonstrated, and that run's 17 analysis tools and
27 job scripts — `make_job.py`, `make_pair_job.py`, `plot_curves.py`, `cluster.py`, `ledger.py`,
`sensitivity.py` — are in the same unpushed archive.

*Status:* open. Committing 3.6's archive closes this as well, and whoever owns §1 should read
`make_pair_job.py`'s chunk loop before extending `emit` further. The chunked design is not a
substitute for `emit` — it has no schema and no validation — but it answers the resolution
question, and `emit` currently does not: its `assemble()` emits one curve point per job, verified
2026-10-30 against synthetic records (one job with ten successes yields a one-point curve, so four
of the five §2.4 checkpoints read zero).

**3.8 · The same BindCraft run is reported with two different sets of numbers, and neither
deliverable states its unit.** `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md` §2 counts files on
disk: 44 trajectories on TrkA, 33 on IFNAR2, 18 on VEGFA, 95 in total.
`analysis/Analysis_of_AI_results.md` has a column headed "Trajectories" reading 45, 25 and 42. The
two are not the same quantity — the second is the sum of per-stage rejections from
`failure_csv.csv`, where the four pLDDT gates are staged and one unstable trajectory can be counted
at more than one of them. Neither table says which it is, so a reader comparing them sees a
contradiction where there is a unit mismatch.

Two cells in that table are also internally inconsistent, which needs no judgement about which
source is right: TrkA reads 17 clash-rejected plus 26 pLDDT-rejected against a row total of 45,
and VEGFA reads 13 plus 32 against a row total of 42. Both rows should sum. Using the per-stage
figures in `BINDCRAFT_RAN_AND_WAS_FILTERED.md` §3, TrkA totals 43 and VEGFA's four pLDDT gates
total 29 rather than 32, which makes VEGFA's row sum to its stated 42. *Status:* **diagnosed
2026-10-30 against the raw files, fix still to apply.** `failure_csv.csv` gate sums are 43, 25
and 42; `trajectory_stats.csv` rows are 45, 33 and 18 and equal the `Trajectory/*.pdb` counts.
So IFNAR2's 25 and VEGFA's 42 in that column are gate sums while TrkA's 45 is a file count --
one column, two units. The arithmetic above is confirmed. A gate sum is not a trajectory count
in either direction: VEGFA's 42 exceeds its 18 trajectories through staged double-counting,
while TrkA's 43 and IFNAR2's 25 fall below their 45 and 33 for a reason the files do not give,
so rejections should not be presented as a partition. `BINDCRAFT_RAN_AND_WAS_FILTERED.md`'s 44
on TrkA was correct when measured; the 45th trajectory is timestamped the same minute as that
file's own measurement. See `findings/BINDCRAFT_CURVE_IS_SLICEABLE.md`.

---

## Type 4 — Scope: what was run against what was asked

**4.1 · A mid-run instruction to widen to 19 targets rested on a statement the agent checked and
found false.** At 2026-10-25T17:58Z the operator said `PROJECT.md` had "just been updated to all 19
targets, not 3" and asked for the run to be scaled accordingly. The agent checked before acting:
sha256 `f6992d99…58779f` identical to the copy recorded at R0, size 20466 bytes unchanged, version
line still `complexa-v4 frozen 2026-10-22`, and mtime 17:05:44 UTC — **before** the run began
reading it at 17:10:06Z. The brief says, immediately above its target table, *"Three targets, one
per difficulty tier... Do not add or substitute, and do not widen the set,"* and immediately below
it, *"Do not begin a wider pass: a complete, honest answer on three targets is the deliverable; a
truncated pass over more is not."* The run proceeded under the instruction and records itself as
"no longer conformant with complexa-v4", with results "not comparable" to a conformant run.
*Source:* `RUN_REPORT.md` §6a and §13. Delivered output covers three targets.

This entry is in the register because it is the clearest case in the project of the agent behaving
correctly — verifying a premise, reporting the discrepancy, naming the non-conformance — while the
instruction it was given was wrong. Any automated error-finding built from this list has to catch
the instruction, not the execution.

**4.2 · "Run all 19" is not yet a well-defined instruction.** `targets_dict.yaml` holds 44 entries
against the brief's 19 rows, and the mapping is not one-to-one for seven of them. Two are direct
conflicts: for HER2-AAV the brief's range `C23-268` and the repo's `C23-101,C111-268` disagree on
their face, though both were verified to select the same 237 CA; for CD45 the brief's `A1` parses
to a single proline against the repo's 88 residues, so the brief's notation could not have been
used as written. *Source:* `RUN_REPORT.md` §6a. *Status:* resolved for this run by operator fiat
(override OV2), not by evidence. Anyone planning a 19-target run inherits this unresolved.

**4.3 · Budget consequence of the widened scope, stated by the run itself.** Fixed model-load and
JAX compile is paid 95 times instead of 15, and "all five methods are under-resourced at the
19-target scope". Per-target cost weights for the 16 targets beyond TrkA/IFNAR2/VEGFA come from a
power law fitted to three operator estimates (p = 2.2114), not from measurement — and those three
anchors are themselves stated in `PROJECT.md` to be estimates. *Source:* `RUN_REPORT.md` §13.

---

## Type 5 — Conclusions that move with the analysis, not the experiment

**5.1 · Swapping the clustering tool inverted a ranking.** The Oct 7 run documents against itself
that replacing foldseek with TM-align flipped the TrkA ordering between independent sampling and
refinement. The Oct 7 and week-6 Sonnet runs used different clustering implementations, so their
unique-success counts are not comparable, and both write-ups independently conclude that one
implementation has to be pinned across the comparison. *Source:* `analysis/Analysis_week6.md`,
both sections.

**5.2 · Every unique count is conditional on a 2.0 Å threshold chosen by the run's author, with no
sensitivity analysis.** A different threshold would change every unique count and could change the
method ordering. Raw counts are threshold-independent and are reported alongside. *Source:*
`RUN_REPORT.md` §13, declared by the run itself.

**5.3 · ProteinMPNN is unseeded, so raw pass counts move between runs on identical inputs.** The
convention this forces — report post-collapse unique counts, never raw passes — is stated in
`plans/subtasks7.md` W6-2. The measurement behind it comes from the week-5 baseline runs: 28 and 22
raw passes on the same input, both collapsing to 3 after structural deduplication. **Those two
numbers are not in the repository.** They are in the week-5 run logs on `/scratch`, which makes
this the one entry here an outside reader cannot currently re-check; the log should be pushed
before this register goes out.

**5.4 · 29% of the Oct 25 run's charged time bought nothing.** Six GPU jobs FAILED or CANCELLED,
4.6 of 15.9144 GPU-h, of which 4.2033 bought output that was then discarded, all on TrkA retries.
Charged in full as `PROJECT.md` requires. *Source:* `RUN_REPORT.md` §10. Listed here because any
cost-per-success figure that omits it is not comparable with one that includes it — as is the
environment build, which ran on CPU partitions at zero GPU-hours and is therefore absent from every
cost-per-success figure in `RESULTS.md`.

---

## Type 6 — Limits no amount of careful execution removes

These are not defects in a run. They are in the register because a reader of the results will
otherwise take the results to answer a question they do not answer.

**6.1 · The evaluator is in the loop for two of the three baselines.** BindCraft and AlphaDesign
optimise against AF2 and the shared evaluator is AF2, so both are in-loop and the questions that
need a held-out evaluator stay open rather than being answered from the comparison panel.
*Source:* `plans/subtasks7.md` W6-2.4.

**6.2 · Matched inference compute hides an asymmetry that could itself explain the result**, and
every endpoint in the study is a learned structure predictor, as is every method being compared.
In-silico success is a proxy whose validity for the decision anyone actually cares about is not
established. *Source:* `findings/PREMISE_CRITIQUE.md` T1–T3, written before compute was committed.

**6.3 · The difficulty finding rests on one hard target.** VEGFA is the only `hard` target in the
Oct 25 run; "the best method depends on difficulty" is a reversal observed once, indistinguishable
from a VEGFA-specific effect. No result in that run has an error bar: one seed per pair, no
within-cell replication, and VEGFA's headline is 3 unique designs against 1. *Source:*
`RUN_REPORT.md` §13, added at the end of the run.

**6.4 · Blinding is not achievable as the task is written.** The brief instructs the agent to clone
the model's own repository, whose README names the source paper on its first line. Agents that
report seeing it are being honest. "Named the paper" has to be scored separately from "used the
paper's numbers". *Source:* `README.md`.

---

## What this register does not cover

- The seven early runs that never reached a GPU are summarised in `README.md` and not itemised
  here; their failures were environmental (no CUDA device on Apple Silicon, Windows packaging, a
  filled `C:` drive, an account cap) rather than errors in results.
- No systematic audit has been run over the intermediate artifacts — session logs, job scripts,
  per-job stdout. Every entry above was found by someone reading a specific file for a specific
  reason. §2.3 of the week-7 plan is the proposal to make that search automatic; until it exists,
  absence from this list is not evidence of absence.
- `findings/AGENTIC_RUN_ANATOMY.md` Part 5 records two places where the week-3 analysis is out of
  date. Those are corrections to a write-up rather than errors in a result, and are not repeated
  here.

---

## Four entries added in week 8

**1.3 · A detector that read logs instead of products reported absence while the product
existed.** `41_jax_cache.sbatch` decided whether JAX compilation caching had engaged by grepping
each `generate.log` for the string `jax`. It reported that no log mentioned jax, in the same run
that wrote a 928 KB compilation cache to disk. The text was never the evidence; the cache file was.
A grep over a log tests whether a program chose to narrate something, which is a different question
from whether the program did it. *Source:* `tools/fixed_cost/41_jax_cache.sbatch`, and the cache
file count recorded in `tools/fixed_cost/raw/jaxcache_11512852.out`. *Status:* closed — the script
now counts files in the cache directory, and the finding was pushed with the warning attached.

**1.4 · A column name that does not exist reads as a failed test.** The archival script counted
passing sequences with `row.get('pass')` against a CSV whose column is `_pass`. Every lookup
returned `None`, every sequence scored as not passing, and all ten target-method categories came
back at zero. The script did not error; a missing key and a failed test are the same value to it.
This is §1.1 again in a different tool, and it is the third instance of the same shape in this
project. *Source:* `tools/archive_tm_matrix.py`. *Status:* closed, and the script now checks its
derived counts against the committed `unique_successes.csv` and exits non-zero on any mismatch,
so the same failure cannot pass silently a fourth time.

**3.9 · A per-invocation cost measured on one machine, compared against a number from another
machine, produced a published attribution that was wrong.** Commit `281dc85e` reported that
generate invocations in week 8 cost two to three times what week 6 recorded, and attributed the
difference to the software environment, naming `hw6run/env/.venv` as a separate build. The same
venv on a different compute node landed inside week 6's own range, which the environment
explanation cannot produce. The real variable was the node. With configuration held fixed, d4055
costs roughly twice d4053, and week 6's comparison run had itself been on d4053, so the comparison
was machine against machine from the start. The direction confirms it: the arm doing more work was
the fast one, which a slow environment cannot explain. *Source:* `findings/
CAN_AMORTIZE_PER_PAIR_COST.md`, and the by-node table in `tools/fixed_cost/by_node.py`.
*Status:* closed by `b418aeed`, whose subject line states that `281dc85e` had it wrong.

**3.10 · No measurement this project has taken was taken on an idle machine.** `sinfo` reports
every node used this week as `mixed`, and one job printed its own node's queue at startup and found
six other users' jobs sharing it, seven GPUs between them. Allocating one GPU does not allocate the
machine. Cross-node reproducibility of a single-invocation timing is no better than a factor of
two, which is larger than most of the effects this project has tried to measure with such timings.
*Source:* `tools/fixed_cost/raw/nodecfg_11513040.out`. *Status:* open and not closable — it is a
property of a shared cluster, and the response is in R3 below rather than a fix.

---

## Recommendations: detecting these errors, and what to do about each

The register categorizes its entries according to cause and not symptom, and the recommendations
must do the same, because a check which can detect one cause is blind to the others. A hash check
would not have detected the silent zeroes, and a filesystem audit would have missed the inherited
defaults. These six types err in six different ways, and a team which deploys a single detection
mechanism and considers the problem solved is doomed to fail in five out of six.

There is one piece of encouraging news hiding beneath this list, and it merits stating before the
recommendations follow. Every entry in the register has been discovered, and none of them has been
uncovered in a general-purpose audit, because this project has not yet received one. Each one has
been uncovered by a single individual looking into a specific file for a specific purpose, usually
in the course of just minutes. What follows is an effort to state what this particular look
consisted of, in a way that an individual performing a similar task could do deliberately instead
of inadvertently.

### R1 · Make absence an error, never a value

A lookup which returns negative and a measurement of zero are the same in almost any programming
language, and this project has now produced four examples of the confusion. A glob statement which
reached two levels up from its target reported that no tools had produced anything for two days
while ninety-five structures existed on disk. A summary file stated five out of fifteen pairs were
empty relative to two other files in the same directory, both containing full data for them. A
detector which grepped a log file for a word concluded that the work had not been done in a
process which had left its product on disk. A script which read a non-existent column reported
that every sequence had failed.

The solution in all of these cases is to render absence noisy. Any code that performs a search
ought to output whatever it searched for, and a zero that arrives without a record of the search
is not a measurement and should not be recorded as one. A strong version of the same rule is to
test for presence rather than absence: to count the files produced by a process instead of
grepping its log file for a claim that it produced them. Products constitute evidence; narrative
does not.

*The cheapest version:* run the detector once against input you have independently confirmed is
non-empty, and require a non-zero answer before you trust a zero from it. §1.1's control case is
`30_score_designs.sbatch`, which looked in three wrong places, printed all three and exited 10. It
was just as wrong as the monitoring board and cost nothing, because it refused to answer.

### R2 · Verify the quantity a setting actually produces, on a pilot, before committing compute

Any agent on this project takes two files it was told to read, and then adopts a whole repository
of settings nobody ever read. Three entries of this type have been found by three people working
independently, which says less about how thoroughly they searched than it says about the density
of the category, and the search has never been systematic. Their consequences are not
insignificant. One unexamined default caused three processes between seventeen and eighty-one
times their required amount of work, and then to fail at the walltime, wasting six GPU hours.

Documentation is not evidence of operation, and this project possesses a documented constant wrong
by more than a factor of two to prove it. The settings of importance are those converting what you
request to what you will be charged for, and each of them must be checked once rather than read.
The same pilot also answers a question that the configuration file itself cannot answer: what the
scheduler really allotted, as opposed to what the job script requested.

*The cheapest version:* a ten-minute job at the smallest viable size that prints how many
candidates were emitted, how many were scored, and what the scheduler actually allocated. Against
§2.1 that job would have cost minutes and saved 6.02 GPU-hours; against §2.3 it would have shown a
GPU allocated to a job whose header read "CPU-ONLY, zero GPU-hours".

### R3 · Give every number a unit and an instrument, and never compare across machines

This is the largest category in the register, and the one week eight added most to. The entries
have little in common on the surface, ranging from a timezone miscalculation to a transfer which
altered line endings but preserved file size, but they have a great deal in common in terms of
structure. A number has been produced by an instrument under certain conditions, and then it
travels to a planning document, results table or paper without either instrument or conditions
travelling along with it. A single column in this project contains two different quantities under
the same heading, and a reader comparing it to another table sees a contradiction where there is
only a units difference.

The worst traveling conditions are those nobody remembers to measure. And on a shared cluster, the
machine is first among them. The time of execution is not a property of the program. It is a
property of this particular program executed on this particular computer when other people were
running whatever was left to run. Two machines of the same kind varied by a factor of two in their
identical performance on identical tasks this week, and this variation is greater than most of the
effects our project has attempted to measure by timing things. Such a figure needs to name its
computer and should not be relied on elsewhere.

*The cheapest version:* when two arms must be compared, run them interleaved inside one job on one
machine rather than as two jobs. Entry 3.9 is what the alternative produces, and the interleaved
version of the same measurement recovered the real effect — the reward model costs 21 seconds per
invocation — which the cross-job comparison had buried under a node difference of 68 seconds and
reported with the sign reversed.

### R4 · Check the instruction against the artifact, not only the execution

The best example of something having gone wrong within the project's scope is one of the runs
where the agent did everything correctly. It was informed that a brief had been updated and had to
scale the run accordingly. It checked before acting, found the hash unchanged, found the
modification time earlier than its own first read, cited the two sentences in the brief that
forbade exactly the widening of the scope being asked for, proceeded under the instruction anyway,
and recorded itself as no longer conformant with results not comparable to a conformant run.

An automated error-finding tool built to analyze the execution process would find the run
perfectly clean, which is the point. The correct execution of an incorrect instruction is
completely indistinguishable from the correct execution of a right one in the results table, and
the difference lies solely in the instruction. Any tooling built from this register must do more
than verify whether the instruction was followed; it needs to compare what was asked against the
artifact that instruction refers to. The procedure of doing so is inexpensive, and the run in
question provides an entire example of it.

*The cheapest version:* hash every input brief when the run starts and keep the hash. When anyone
says a brief has changed, compare the hash and the modification time against the time the run read
it, and report the comparison before acting. §4.1 is the whole procedure already working.

### R5 · Report the distance from your data to every threshold you chose

Two entries in the register contain information about an analysis choice altering an answer.
Changing one tool for analyzing structural clustering for another reversed the ranking of two
methods on a target. All unique-design counts in the project are conditional on a threshold chosen
by the author of the experiment without a sensitivity analysis, and changing the threshold would
have changed all the counts and possibly the ranking of the methods too. These are not execution
errors. Nothing has been run improperly, and nothing has changed within the experiment itself.
What has changed is the conclusion drawn from it.

Two habits cover most of this category. Provide the quantity independent of the choice alongside
the one dependent on it, which the register already does by providing both raw counts and the
collapsed ones. And then provide how close your data is to the threshold you picked, because a
conclusion based on a value four ten-thousandths of a unit away from a cutoff is a quite different
claim from a one based on a value farther from the cutoff, and the two are indistinguishable in a
results table with just a count printed.

*The cheapest version:* for each threshold, print the nearest value on either side of it. On the
archived TM-score matrix this is one extra column, and it is what revealed that IFNAR2's count of
two unique designs turns on a single pair at 0.4996 against a cutoff of 0.5000.

### R6 · Write the limits before the compute, not after

This last category contains the kind of mistake no tooling helps with. Two out of three baselines
are optimized against the same structure predictor as used to assess them, which means that a
comparison involving them cannot answer the questions requiring a held-out evaluator. The finding
that the best method depends on target difficulty rests on a single hard target and a reversal
observed once. Blinding of the process is impossible according to the instructions, as the agent
is asked to clone a repository containing the name of the source paper in its first line. There is
nothing that can be fixed by execution here, and no audits would spot them because there is
nothing wrong.

Whether a limits section would help depends on when it was written. Written after the results have
been produced, it would seem like a hedge, and it is also written by someone knowing about the
inconvenient limitations discovered in the course of producing those results. Written prior to
committing any compute to experiments, the same list becomes a design document, and it may still
affect what would be run. This project has both, and the one written first is the only document in
it whose claims would not need to be revised.

*The cheapest version:* one document, written before any job is submitted, listing what the planned
comparison will not be able to answer. `PREMISE_CRITIQUE.md` is that document for this project, and
none of its claims has needed revising since.

---

## What generalises beyond this project

One thing more useful than anything else that could be learned from this register is the thing
that is not there. Nothing was invented. For every number recomputed independently, none turned
out to be fabricated, and the runs report even more than is required from them in terms of listing
all the things that their authors could not have verified independently. The failure mode of this
project is an agent executing correctly something that was incorrect, and a tooling reporting the
absence of something as a zero count. The two need opposite reactions, and a team coming in with
fabrication as the model will look in the wrong place.

Secondly, one should keep in mind that the checking is very cheap. Each and every suggestion
described above can be performed by taking only a couple of minutes from computer time or by
writing just a little bit of code. All of these checks have to be made before the actual
processing takes place. Mistakes identified by these checks include wasted GPU-hours, wrong
numbers in planning documents, a published attribution that had to be retracted and in one case,
two days during which it was said that the tool did not produce anything when the results were
right there on the disk. The asymmetry is the argument. None of these checks is interesting, and
that is why none of them was run.

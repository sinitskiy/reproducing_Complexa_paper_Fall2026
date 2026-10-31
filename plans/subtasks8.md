# Subtasks, Week 8 (Reproducing Complexa, Didi et al. ICLR 2026)

This week: fix the two briefs, then run all 19 targets against them with the evaluation framework
in place, and start drafting the paper.

## 1. Run all 19 targets with the evaluation framework

The first run against the corrected briefs, and the first where every design, score, cluster and
job cost is recorded through `emit` as the run happens rather than reconstructed afterwards. Both
subtasks below land before the run starts, since the run reads both briefs.

**Claimed by:** Venkat Neelraj Nitta

### 1.1 Add the evaluation tool to `AGENTS.md`

Add one rule: record every design, score and cluster through `emit`, record each job's cost, and
write the curve. `eval/emit.py` is the only module the agent needs. See
[`eval/README.md`](../eval/README.md).

**Claimed by:** Venkat Neelraj Nitta

### 1.2 Fix the difficulty tiers in `PROJECT.md`

The target table assigns 14 targets to `easy` and 5 to `hard`, with no third tier, while the line
above it reads "All 19 targets across difficulty tiers". Re-derive the assignments against the
reference paper and correct the table.

**Claimed by:** Venkat Neelraj Nitta

## 2. The bioRxiv paper, top down

Carried from week 7's §4. The central message and title are settled in 7-4.1, so that item closes
before the writing below starts.

### 2.1 The three to five main results

Only what is in the repository and attributable to a run.

**Claimed by:** Venkat Neelraj Nitta

### 2.2 Multi-panel figure titles and draft figures

**Claimed by:** Venkat Neelraj Nitta

### 2.3 Literature review, with the CI group

They run their CI agent over the field; we convert the report into a literature review. Open the
channel early in the week, since we cannot convert a report we do not have.

**Claimed by:**

### 2.4 Compare our curves against the paper's appendix figure

Didi et al. report successes against GPU-hours in the appendix, which is the same axis our runs now
produce. It is published as a figure rather than a table, so the first step is reading coordinates
off the plot and committing them as a CSV with the figure and panel they came from. Then plot their
curve and ours on the same axes, one panel per target, starting with the three we have (TrkA,
IFNAR2 and VEGFA, in both the native and ProteinMPNN categories). This is the first direct
comparison between the paper and an agentic run.

**Claimed by:** Venkat Neelraj Nitta

## 3. Implement the AWS runner in the connector

`agenticAI_with_GPUs/compute/runners/aws.py` is a 49-line stub marked NOT IMPLEMENTED, and the
config already carries an `aws` block. Fill in the six `Runner` methods so the connector can submit
to AWS as well as to Explorer, which gives us somewhere to run when the cluster queue is long. The
stub's own notes settle most of the design (EC2 against Batch, wall-clock billing, GPU quota, and
credentials through the AWS chain rather than the config). Work lands in the connector submodule,
not this repository.

**Claimed by:** Srushti B Patil

## 4. Validate the all-19-target run's `emit` records

Added by Vaibhav Yadav, Week 8. The all-19-target run in §1 is the first where
the agent records live through `emit` rather than reconstructing output
afterwards (per `eval/README.md`, even the pilot run skipped `emit.score`).
Validate the resulting records for real, using `eval/validate.py`'s four
conformance levels, and check specifically whether `emit.score()` was actually
called this time. If gaps are found, extend automated error-detection
(subtasks7 §2.3) to the `emit` schema — the natural next step identified when
`check_silent_zeros.py` (built for the old CSV format) turned out not to be
portable into `validate.py` as-is.

Claimed by: Vaibhav Yadav

## 5. Validate and document the Oct 25 run's pair_summary contradiction

The Oct 25 run's pair_summary.csv shows 5 of 15 pairs as no_results while the
curve files show real numbers for the same pairs. Confirmed as Type 1 silent zero
by Vaibhav's check_silent_zeros.py. Document the root cause, cross-reference with
ERROR_REGISTER.md, and add a check or flag to prevent this in future runs.

Deliverable: a section in analysis/Analysis_week8.md and a fix or flag in the
run pipeline.

**Claimed by:** Kinshuk Singh

## 6. Separate fixed cost from sampling cost, and close the baselines' cost column

Added by Jiahe Cao, Week 8. Two measurements the repository already asks for in writing, both
small, neither competing with §1 for the GPU ceiling.

### 6.1 Measure the per-invocation fixed cost

`findings/CAN_AMORTIZE_PER_PAIR_COST.md` closes with one open question: what fraction of the
67–94 GPU-hour estimate is checkpoint load plus JAX compile, and what fraction is sampling.
Its recommendation is to instrument one job. That number decides whether batching pairs into
one job (its option 1) or enabling JAX's persistent compilation cache (its option 2) is worth
building at all, and `COST_OF_19_TARGETS.md` puts §1 at 67–94 GPU-hours against a standing
ceiling of 30 — so the answer also shapes the budget conversation §1 needs.

The existing runs cannot answer it. In `runs/2026-10-19-sonnet55/workspace/results/stage_stats.csv`
every job holds a single distinct value of `candidates` (16 for independent sampling, 8 or 12
for beam and FK, 3 or 4 for MCTS, 6 for refinement), so fixed cost and per-candidate cost are
exactly confounded within every job and no regression on that data can separate them. Two
further checks on the same data confirm the cost is not visible anywhere else: time outside the
staged work is a median of 22 s per job (0.4% of wall), and the first chunk of a job carries no
systematic penalty over later chunks (median excess 2 s, 7 of 15 jobs negative) — which is what
you would expect when every chunk pays the same load, since `complexa generate` is a fresh CLI
subprocess per chunk.

Deliverable: one GPU job under 1.0 GPU-hour that holds target, method, binder length, seed and
precision fixed and varies only the candidate count, fitting `wall_s = F + m·candidates`; plus a
control arm with `JAX_COMPILATION_CACHE_DIR` set against one without, so a small F can be read
as "nothing to cache" rather than "the cache is already working". Result lands in
`CAN_AMORTIZE_PER_PAIR_COST.md` under its own "What we could not yet measure" heading.

**Claimed by:** Jiahe Cao

### 6.2 Recover the baselines' missing GPU-hours

`analysis/IFNAR2_arms.csv` and `analysis/VEGFA_arms.csv` carry BoltzDesign1's success counts but
an empty GPU-hours column, because only the TrkA run wrote a `spend.txt`. The designs exist and
were scored; only the cost is missing, which is what makes those two rows unusable as curve
points and leaves `findings/BOLTZDESIGN1_MATCHED_COMPUTE.md` resting on one target instead of
three.

First step costs nothing: look for `sacct_*.txt` beside the existing results, and failing that
query Slurm's own accounting for the October job ids. Only if both come back empty is a rerun
worth proposing, and that proposal would come with a measured cost rather than an estimate.

**Claimed by:** Jiahe Cao

### 6.3 Arm A, queued behind §1.1 and §1.2

Not claimed as a week-8 run. Recording why, so it is not read as an oversight.

`protocol/AB_ARM_SWITCH.md` and `briefs/AGENTS_armA.md` are in place, so the arm is ready to run.
It stays queued for two independent reasons. First, §1.1 and §1.2 change `AGENTS.md` and
`PROJECT.md` before §1 starts, taking both to v6; `AGENTS.md`'s own operator checklist states
that runs are only comparable if they saw the same pair of files, so an arm A run against
agents-v5 today would not pair with an arm B run against v6. Second, at roughly 24 GPU-hours it
would take four fifths of a 30-hour ceiling that §1 already exceeds by two to three times.

It should run once `AGENTS.md` reaches v6, with armA and armB regenerated from v6 through the
marker comments rather than from the v5 copies now in `briefs/`.

### A note for §1, not a claim on it

`eval/emit.py`'s `assemble()` places one curve point per job. Verified by running it: one job
reporting ten successes yields a one-point curve; the same ten successes split across five jobs
yield five points. If §1 submits one job per (target, method), each curve carries one point, and
four of the five checkpoints in `EVALUATION_PROTOCOL.md` §2.4 — {1/16, 1/8, 1/4, 1/2, 1} of
B_max — read zero. §2.4 of this plan compares our curves against the paper's appendix figure on
exactly that axis.

The shape that produces a usable curve is already in the repository:
`runs/2026-10-19-sonnet55/workspace/tools/make_pair_job.py` ran each (target, method) as a
sequence of chunks inside one job, each chunk recording its own `cum_gpu_h`, which gave 4–22
points per combination (median 13) across 30 combinations. `eval/proposed_curve_resolution.py`
sketches the interpolating alternative if changing the job shape is not wanted.

Worth settling before §1 runs rather than after, since re-running 19 targets costs the week's
whole budget.

## 7. Close what the cluster already answered

Added by Jiahe Cao, Week 8. Items that were open in writing and that no rerun was needed to
settle, only reading files the project had produced and never committed. All four are done;
listed so the status of the documents they touch is traceable.

### 7.1 BindCraft can be sliced into a curve — done

`docs/COMPUTE_ACCOUNTING.md` §8 carried this as unverified and said it had to be settled
before the first scored run, because a file without usable timings means one endpoint and no
curve. `trajectory_stats.csv` column 40 is `TrajectoryTime`, populated on 45 of 45, 33 of 33
and 18 of 18 rows. All five §2.4 checkpoints are populated on all three targets.
`findings/BINDCRAFT_CURVE_IS_SLICEABLE.md`; the three statistics files are now committed.

**Claimed by:** Jiahe Cao

### 7.2 AlphaDesign cannot — done, and it is the one that would need a rerun

One invocation per target, each killed at `B_max` with `rc=124`, no per-design progress
record anywhere in the job log or the result directory. AlphaDesign is a point, not a curve,
on all three targets. Recovering one needs instrumentation and a rerun, which is the only
baseline question here that does. `findings/BASELINE_ENDPOINTS_AND_CURVES.md`.

**Claimed by:** Jiahe Cao

### 7.3 Q1 and Q4's matched-compute blocker — removed, grades left alone

Both questions cite "BoltzDesign1 comparison not readable at matched compute point". It is
readable, on all three targets, from measured timestamps. The sentence is corrected in
`analysis/Analysis_of_AI_results.md` and the grades are not: each has a second blocker that
this does not touch, and re-scoring belongs to that file's owner.

**Claimed by:** Jiahe Cao

### 7.4 Two documents give different reasons for the same six questions — flagged, not resolved

`BEST_VARIANT.md` Gap 4 attributes Q1, Q4, Q7, Q8, Q11 and Q12 being open to the baselines
not running in the same session at the same budgets. `analysis/Analysis_of_AI_results.md`'s
own open-items list attributes the same six to there being no held-out evaluator. Those clear
at different times and by different work. Not reconciled here, because deciding which is the
real blocker is a call for whoever owns the scoring, but it should not stay as it is: one
document says a re-run clears them and the other says only
`protocol/ENDPOINT_SCOPE_RULING.md` option 2 does.

On the budgets themselves, since that part is checkable: all nine baseline production runs
spent 10200–10201 s against the same 10800 s `B_max` on the same H200. The baselines did not
use different budgets from each other.

**Needs:** a decision from whoever owns `BEST_VARIANT.md` and the scoring table.

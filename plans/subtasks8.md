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

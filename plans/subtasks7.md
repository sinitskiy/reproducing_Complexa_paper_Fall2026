# Subtasks, Week 7 (Reproducing Complexa, Didi et al. ICLR 2026)

This week: identify the best variant found so far for all 19 targets, then find its errors, look
for a better one, and start the bioRxiv paper. The manual and an error list go to the Takeda
collaborator within the week.

## 1. The current best variant

Four runs have reached a GPU and all four covered 3 targets, not 19: Opus 5 on Oct 7 (26.74
GPU-h), Sonnet 5.5 in week 6 (24.04), Opus 5 on Oct 25 (15.91), plus one smoke. Pin which briefs,
model and budget we call current, and write each open question as what would have to be run to
close it. The base model is unsettled because the three full runs used three different briefs, and
the two K-Dense skill repos were claimed in week 6 with no writeup. The 19-target widening was
ruled out on cost weights the Oct 25 run then showed too high, and was never re-derived.

Deliverable: `BEST_VARIANT.md`.

**Claimed by:** Ritwik Mohan

## 2. Errors and hallucinations in the AI results

### 2.1 The error and issue register

One register of every error, hallucination and silent failure found so far, each entry citing the
file it was measured from and typed by cause rather than symptom. The material is already in
`findings/` and in both sections of `analysis/Analysis_week6.md`; this collects, types and
re-checks it. Half of what goes to Takeda.

**Claimed by:** Jiahe Cao — `findings/ERROR_REGISTER.md`: six types, twenty-six entries, every one
cited to the file it was measured from. Entries still open rather than historical carry a
`*Status:* open` line in place, so the count does not have to be taken on trust.

### 2.2 Which aspects of the reference paper have been reproduced

The other half: a claim-by-claim table against Didi et al., each row marked reproduced, partially
reproduced, not attempted, or not reproducible as the task is written, with the run it is read
from. Coverage limits on the table rather than buried — 3 targets of 19, one seed per pair, no
cross-family baseline run end to end.

**Claimed by:** Jiahe Cao — `findings/REPRODUCTION_STATUS.md`: 23 specification rows, 14 reproduced,
3 partial, 3 not reproducible as written. Compared against `PROJECT.md` rather than the paper
itself, since the paper is not in the repository and week 6 asked for local copies to be deleted;
the rows that would move if the brief departs from the paper are marked.

### 2.3 Finding these errors automatically

Turn the recurring entries from 2.1 into checks that run themselves. They belong in the week-6
evaluation framework rather than a separate script, since MLflow and the OTel adapter already hold
what such checks need to read.

**Claimed by:** Vaibhav Yadav — coordinates with §6

## 3. A better variant, and the manual updated to match

### 3.1 Re-derive the 19-target widening

Cheap now: the Oct 25 run's ledger has measured per-target cost, which the estimate it was ruled
out on did not.

**Claimed by:** Jiahe Cao — done, `findings/COST_OF_19_TARGETS.md`. 67 GPU-h clean and 94 at this
project's realised retry rate, against the 30 ceiling, so the ask is 70-100 rather than the "ten
times more" week 6 floated. Difficulty tier and cost turn out to be unrelated on this evidence
(easy 3.523, hard 3.538), which is what the power law the widening was ruled out on assumed
otherwise. Next thing worth doing is 3.1b below, not another estimate.

### 3.1b Can the per-pair fixed cost be amortised?

95 pairs pays model load and JAX compile 95 times, and nothing in the current scripts shares a
model load between pairs. If it can be shared, the 67 above comes down and the allocation ask with
it. Worth checking before anyone asks the professor for more hours.

**Claimed by:** Vishak Shashikumar

### 3.2 The two K-Dense skill repositories

What `scientific-agent-skills` and `drug-discovery-agent-skills` contain, whether they are relevant
here, how to load them, then a run with them against one without.

**Claimed by:** — 

### 3.3 Update the manual

It still says the output is three images, which is not true against `complexa-v5`. Whatever §1
settles, and whatever 2.1 shows to be worth warning about, lands here. The other half of what goes
to Takeda, so it closes this week either way.

**Claimed by:** Kinshuk Singh — §9 is stress-testing the manual; this is the update itself


## 4. The bioRxiv paper, top down

### 4.1 Central message and title

One sentence, then a title. First, because the honest central message may not be the one the
project started from: the README says the subject under study is the agent, while
`findings/PREMISE_CRITIQUE.md` argues the binder-design comparison as stated is unidentifiable.

**Claimed by:** Kinshuk Singh

### 4.2 The three to five main results

Only what is in the repository and attributable to a run.

1. The apparent differences between search methods (and between the
   two AI models tested) were partly caused by a hidden technical
   setting miscounting intermediate drafts as final candidates — not
   by genuine differences in how good the methods or models actually
   are. (Analysis_week6.md, both sections)

2. Raw success counts can be misleading. One search method appeared to
   find 36 successful designs on a target, but after removing
   near-duplicates only 9 were actually unique — while a simpler
   method's 17 successes were all genuinely different designs.
   (Analysis_week6.md, Kinshuk's section)

3. Scaling to all 19 targets costs 67-94 GPU-hours, roughly 2-3x what
   a single run is allowed to spend. The estimate that ruled the
   widening out was a formula assuming cost climbs steeply with how
   hard a target is, and measurement does not support that
   assumption: two easy targets average 3.523 GPU-hours of kept
   output while the one hard target costs 3.538, a 0.4% difference.
   The "~300 hours (10x)" figure floated in week 6 was an unclaimed
   suggestion rather than an estimate the team had adopted. Caveat
   the number carries: only one of the three targets is hard, so
   "difficulty does not drive cost" currently rests on n = 1.
   (findings/COST_OF_19_TARGETS.md)

4. No fabricated results have been found anywhere in the project.
   Every number independently checked has held up. The real failure
   mode found repeatedly is tooling silently miscounting or hiding
   real results — not the AI inventing anything.
   (findings/ERROR_REGISTER.md)

**Claimed by:** Poornima Tagaram

### 4.3 Multi-panel figure titles and draft figures

**Claimed by:**

### 4.4 Literature review, with the CI group

They run their CI agent over the field; we convert the report into a literature review. Open the
channel early in the week — we cannot convert a report we do not have.

**Claimed by:**

## 5. What goes to Takeda

The manual (3.3) and the register plus table (2.1, 2.2), within a week of the task post. Both are
outward-facing and need a read-through by someone who did not write them.

**Claimed by:** Srushti Patil

## 6. Evaluation framework

The architecture is in `docs/eval_framework_overview.png`. This section is implementation: wire up
the two tools the design names.

### 6.1 Implement and integrate MLflow

MLflow holds what the model produced — params, metrics, artifacts and spend, one MLflow run per
project run.

**Status: done.** It is in [`eval/`](../eval/) — [`eval/README.md`](../eval/README.md) covers what
it does and how to run it.

**Claimed by:** Venkat Neelraj Nitta

### 6.2 Implement and integrate OpenTelemetry

OpenTelemetry holds what the agent did. Nothing reads Claude Code session files today, so this
item is the adapter: session JSONL → OTel spans, plus a viewer to read them in.

**Status: in progress.**

**Claimed by:** Venkat Neelraj Nitta

**1.3 Validate the MLflow + OpenTelemetry integration — Thu/Fri**
Once 1.1/1.2 land, spot-check 2-3 of the ten existing runs: confirm MLflow
captured their params/metrics/artifacts correctly, and that OTel's session
JSONL -> span conversion matches what the run logs actually show.

1.3 status - 29-Oct-26: emit.py + MLflow loading exist in eval/, but no OTel/spans
component anywhere in the folder — asked Venkat whether 1.2 got folded
into this or lives elsewhere, waiting on his answer. Starting validation
on the MLflow/emit side now regardless (picking a known-problem run,
e.g. 2026-10-07's 9x cost error, to confirm validate.py actually catches
it) — will fold in the OTel piece once I hear back.
**Claimed by:** Poornima Tagaram

## 7. Runs — §1 end to end, and submitted as one piece

§1 asked for every arm on every target. Week 5 ended with one arm of three: BoltzDesign1 ran and
was scored on all three targets, AlphaDesign produced designs on two of them that never reached
the evaluator, and BindCraft was still mid-install when the week closed. A single arm is not a
comparison, so none of it was submitted. This section finishes the panel and submits the whole
of it this week, which is why work already done in week 5 is listed here rather than left behind.

All four items report unique successes after the registered structural collapse, never raw pass
counts: ProteinMPNN is unseeded and the raw number moves between runs on the same inputs.

### 7.1 BoltzDesign1 on TrkA, IFNAR2 and VEGFA — complete, held for this week's submission

Ran and scored in week 5 through both sequence paths, the tool's own and ProteinMPNN's. TrkA 3
unique successes, IFNAR2 2, VEGFA 0. The VEGFA result is a real zero rather than a failed run
and is reported as such. Listed here because it is one quarter of the panel this week submits,
not because it is new work.

**Claimed by:** Jiahe Cao

### 7.2 Score AlphaDesign's TrkA and IFNAR2 designs — Sun

48 TrkA and 4 IFNAR2 `result_*.pdb` files have been on disk since week 5 without ever reaching
the AF2 evaluator, which is why neither target has anything to compare BoltzDesign1 against.
The designs, `30_score_designs.sbatch` and the evaluator environment all already exist, so this
is the run, the cluster-and-count step, and the push — not new code. AlphaDesign produced
nothing on VEGFA, and the reason is recorded: it concatenates that target's two chains into one
188-residue chain with no separator, which is not what a disulfide-linked antiparallel homodimer
is. Fixing that is out of scope here; the measurement and its consequence for the VEGFA column
are reported.

**Claimed by:** Jiahe Cao

### 7.3 BindCraft: record the real result, not the absence of one — Tue

BindCraft did run, on all three targets, on Oct 15. Ninety-five trajectory structures have been
on disk since then. Every check that reported zero used a glob two levels too shallow — the tool
writes under `bindcraft_runs/<target>/Trajectory/`, because its `design_path` is relative to the
working directory the run script sets — so `explorer_board.sh` and `30_score_designs.sbatch`
disagreed about whether it had ever run, and the board is the one people read.

The trajectories are not degenerate: TrkA and IFNAR2 sit at median pLDDT 0.89 and i_pTM 0.81.
All of them were rejected by BindCraft's own acceptance filters before sequence design, the
clash filter accounting for the largest single share (17 of TrkA's 45, 13 of VEGFA's 18), with
the four staged pLDDT gates taking most of the rest. `mpnn_design_stats.csv` and
`final_design_stats.csv` are header-only on all three targets, which confirms nothing reached
ProteinMPNN and is why `Accepted/` is empty.

So BindCraft's column is a zero with a mechanism rather than a blank. This item is writing that
down with the per-stage rejection counts and fixing the board's glob — not buying more walltime
under the same thresholds. A 50-minute continuation run on TrkA was cancelled after adding one
further trajectory, also rejected; whether the filter configuration we run is the one the
comparison should use is a scope question, not a script's to decide.

**Claimed by:** Jiahe Cao

### 7.4 One comparable panel across the arms — Wed

Three tools scored by the same evaluator on the same targets under the same cap, in the shape of
Figure 7 in the source paper, with the per-arm spend from 1.4 beside each column. BindCraft and
AlphaDesign optimise against AF2 and our evaluator is AF2, so both are labelled in-loop and the
six questions that depend on a held-out evaluator stay marked open rather than being answered
from this panel. Any arm that produced nothing keeps its column with a zero and the reason.

**Claimed by:** Jiahe Cao

## 8. Run for all 19 targets

Run the agent following the step-by-step manual on all 19 targets instead of the current 3, using the same protocol as the reference run. Report in analysis/Analysis_week6.md whether extending scope changes the success rate or surfaces new failures.

**Claimed by:** Kinshuk Singh

## 9. Run Agentic AI run manual

Utilize and evaluate Agentic AI run manual for accuracy and validity. Stress test Agentic AI manual to offer feedback and updates for customers.

**Claimed by:** Kevar Griffin/Jeziel Auguste

# Subtasks, Week 6 (Reproducing Complexa, Didi et al. ICLR 2026)

## 1. Evaluation framework

Follows on from $5 in week 5, which closed 5.1 (design) and 5.2 (prototype). The architecture is in `docs/eval_framework_overview.png`, and the
ingest prototype in `eval/` runs over all ten runs on disk. Week 6 is implementation: wire up the
two tools the design names.

### 1.1 Implement and integrate MLflow — Mon

MLflow holds what the model produced — params, metrics, artifacts and spend, one MLflow run per
project run.

**Claimed by:** Venkat Neelraj Nitta

### 1.2 Implement and integrate OpenTelemetry — Wed

OpenTelemetry holds what the agent did. Nothing reads Claude Code session files today, so this
item is the adapter: session JSONL → OTel spans, plus a viewer to read them in.

**Claimed by:** Venkat Neelraj Nitta

**1.3 Validate the MLflow + OpenTelemetry integration — Thu/Fri**
Once 1.1/1.2 land, spot-check 2-3 of the ten existing runs: confirm MLflow
captured their params/metrics/artifacts correctly, and that OTel's session
JSONL -> span conversion matches what the run logs actually show.
**Claimed by:** Poornima Tagaram

## 2. Runs — §1 end to end, and submitted as one piece

§1 asked for every arm on every target. Week 5 ended with one arm of three: BoltzDesign1 ran and
was scored on all three targets, AlphaDesign produced designs on two of them that never reached
the evaluator, and BindCraft was still mid-install when the week closed. A single arm is not a
comparison, so none of it was submitted. This section finishes the panel and submits the whole
of it this week, which is why work already done in week 5 is listed here rather than left behind.

All four items report unique successes after the registered structural collapse, never raw pass
counts: ProteinMPNN is unseeded and the raw number moves between runs on the same inputs.

### 2.1 BoltzDesign1 on TrkA, IFNAR2 and VEGFA — complete, held for this week's submission

Ran and scored in week 5 through both sequence paths, the tool's own and ProteinMPNN's. TrkA 3
unique successes, IFNAR2 2, VEGFA 0. The VEGFA result is a real zero rather than a failed run
and is reported as such. Listed here because it is one quarter of the panel this week submits,
not because it is new work.

**Claimed by:** Jiahe Cao

### 2.2 Score AlphaDesign's TrkA and IFNAR2 designs — Sun

48 TrkA and 4 IFNAR2 `result_*.pdb` files have been on disk since week 5 without ever reaching
the AF2 evaluator, which is why neither target has anything to compare BoltzDesign1 against.
The designs, `30_score_designs.sbatch` and the evaluator environment all already exist, so this
is the run, the cluster-and-count step, and the push — not new code. AlphaDesign produced
nothing on VEGFA, and the reason is recorded: it concatenates that target's two chains into one
188-residue chain with no separator, which is not what a disulfide-linked antiparallel homodimer
is. Fixing that is out of scope here; the measurement and its consequence for the VEGFA column
are reported.

**Claimed by:** Jiahe Cao

### 2.3 First BindCraft output on TrkA — Tue

BindCraft has produced nothing on any target in any week of this project, and it is named in six
of the twelve key questions, so all six stay open until it runs once. Its environment builds as
of Oct 15, after the dependency solve was worked around in installers 22–25, but no run has ever
been attempted against it, so whether it yields designs inside the 3 GPU-h cap is unknown. TrkA
first because it has the most existing arms to compare against; IFNAR2 and VEGFA follow only if
TrkA produces something. If it produces nothing, then "BindCraft was installed and produced no
designs under the cap, for this reason" is the result and is reported that way, as week 4's
report did with its own gaps.

**Claimed by:** Jiahe Cao

### 2.4 One comparable panel across the arms — Wed

Three tools scored by the same evaluator on the same targets under the same cap, in the shape of
Figure 7 in the source paper, with the per-arm spend from 1.4 beside each column. BindCraft and
AlphaDesign optimise against AF2 and our evaluator is AF2, so both are labelled in-loop and the
six questions that depend on a held-out evaluator stay marked open rather than being answered
from this panel. Any arm that produced nothing keeps its column with a zero and the reason.

**Claimed by:** Jiahe Cao

---

*Initially drafted by Venkat Neelraj Nitta, Oct 16.*

*§2 added by Jiahe Cao, Oct 17.*

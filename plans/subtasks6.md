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

## 2. Runs — closing out §1

Week 5 left §1 with one arm of the three it asks for. BoltzDesign1 ran and was scored on all
three targets. AlphaDesign produced designs on TrkA and IFNAR2 that were never put through the
evaluator. BindCraft's environment was finally built on Oct 15 and has never been run at all.
Both items below are about closing that gap rather than opening new ground, and neither needs
code that does not already exist.

### 2.1 Score AlphaDesign's existing TrkA and IFNAR2 designs — Sun

48 TrkA and 4 IFNAR2 `result_*.pdb` files have been sitting in `alphadesign_runs/` since week 5
without ever reaching the AF2 evaluator, which is why both targets still have a single arm and
nothing to compare it against. The designs, `30_score_designs.sbatch` and the evaluator
environment all already exist, so this item is the run, the cluster-and-count step through
`score_and_cluster.py`, and the push — not new code. Reported as unique successes after the
registered structural collapse, never as raw pass counts, since ProteinMPNN is unseeded and the
raw number moves between runs.

**Claimed by:** Jiahe Cao

### 2.2 First BindCraft output on TrkA — Tue

BindCraft has produced nothing on any target in any week of this project, and it is named in six
of the twelve key questions, so every one of them stays open until it runs once. Its environment
builds as of Oct 15 after the dependency solve was worked around in installers 22–25, but no run
has ever been attempted against it, so whether it yields designs inside the 3 GPU-h cap is
genuinely unknown. TrkA first because it is the target with the most existing arms to compare
against; the other two follow only if TrkA produces something. If it does not, then
"BindCraft was installed and produced no designs under the cap, for this reason" is the result
and is reported that way, as week 4's report did with its own gaps.

**Claimed by:** Jiahe Cao


---

*Initially drafted by Venkat Neelraj Nitta, Oct 16.*

*§2 added by Jiahe Cao, Oct 17.*

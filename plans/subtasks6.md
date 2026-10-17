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

---

*Initially drafted by Venkat Neelraj Nitta, Oct 16.*

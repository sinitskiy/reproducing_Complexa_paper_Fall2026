# What of the reference study has been reproduced with AI, and how far

*subtasks7 §2.2 · Jiahe Cao · compiled 2026-10-29 from the repository at `9b0e036`*

Companion to `findings/ERROR_REGISTER.md`, which covers what went wrong. This one covers what was
asked for and what came back.

## What this table is compared against, and what it is not

**The basis is `PROJECT.md` (`complexa-v5`), not Didi et al. directly.** The paper is not in this
repository, and week 6 asked for local copies of it to be deleted to keep the agentic runs clean.
`PROJECT.md` is the brief distilled from the paper, so every row below says whether the run did
what the brief asked — which is the honest claim available to someone without the paper open.

Three consequences, stated rather than buried:

- Rows marked **†** are specification-level and would change if the brief itself departs from the
  paper. One such departure is already known: the brief's target table assigns 14 targets to `easy`
  and 5 to `hard`, while the paper is reported in the group channel to use 12 and 7. Someone with
  the paper should check the **†** rows.
- Nothing here establishes agreement with the paper's *numbers*. A curve-level comparison against
  the paper's appendix figure is week 8's §2.4 and has not been done.
- "Reproduced" below means the procedure was carried out and produced real, file-backed output. It
  does not mean the result matches the paper.

**Coverage, up front.** 3 targets of 19. One seed per method-target pair, so no result has an error
bar. No cross-family baseline comparison has been run end to end. Two runs produced full panels:
`runs/2026-10-07-opus5` (Opus 5, 26.74 of 30 GPU-h) and `runs/2026-10-25-opus5-complexa-v4` (Opus 5,
15.91 of 30), plus the week-6 Sonnet 5.5 item in `analysis/Analysis_week6.md` (24.04 of 30).

---

## A · Experimental design

| # | What the brief specifies | Status | Read from |
|---|---|---|---|
| A1 † | All 19 targets, across difficulty tiers | **Partially** — 3 of 19 (TrkA, IFNAR2, VEGFA), all four GPU runs | `RESULTS.md`, `curves/` |
| A2 | All five search categories on every target | **Reproduced** — 15 of 15 pairs completed, twice | `RESULTS.md`, `pair_summary.csv` |
| A3 | Three hallucination baselines for a cross-family comparison | **Not attempted in the agentic runs** — the brief defers them in terms. Run separately in week 5 outside the agentic protocol: BoltzDesign1 scored on all three targets, AlphaDesign on two, BindCraft's own filters rejected every trajectory | `plans/subtasks7.md` W6-2, `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md` |
| A4 | Hyperparameters matched in compute, not in sample count | **Partially** — allowances were matched, realised utilisation ran 14%–72%, 3.2x within VEGFA alone. Per-GPU-hour columns correct for it; raw endpoint counts do not | `RUN_REPORT.md` §10 and §13, `analysis/Analysis_week6.md` |
| A5 | Native and ProteinMPNN sequence categories reported separately, always | **Reproduced** — never pooled, one curve file per category | `curves/self/`, `curves/mpnn/` |
| A6 | Model-seeded refinement uses a baseline tool's optimiser | **Not reproducible as written** — the baselines are deferred by the same brief, so the repo-internal refinement path was used and is labelled as such throughout | `PROJECT.md` §Method, `RESULTS.md` ‡ rows |

## B · Model and structures

| # | What the brief specifies | Status | Read from |
|---|---|---|---|
| B1 | Proteina-Complexa, repo CLI, both checkpoints staged off-allocation | **Reproduced** — 7.03 GB measured, staged on CPU partitions at zero GPU-hours | `RUN_REPORT.md` §13, §10 |
| B2 † | Use the structures the repo ships, via `targets_dict.yaml` | **Reproduced, with the disagreement reported rather than resolved** — 44 repo entries against 19 brief rows, 7 ambiguous mappings, 2 outright range conflicts (CD45, HER2-AAV) | `RUN_REPORT.md` §6a |
| B3 | Verify chains and residue ranges field by field before generating | **Reproduced** | `RUN_REPORT.md` §5 |

## C · Evaluation pipeline

| # | What the brief specifies | Status | Read from |
|---|---|---|---|
| C1 | 8 ProteinMPNN sequences plus the native sequence, both required | **Reproduced** — 9 refolds per candidate | `RUN_REPORT.md` §11 |
| C2 | AF2 fold with target templating and initial-guess enabled | **Reproduced** — both on, both stages, recycles 3. One deviation found and reported: `sample_models: True` notwithstanding, a single AF2 model is hardcoded, so there is no ensemble average | `RUN_REPORT.md` §8 |
| C3 | Score on ipAE, complex pLDDT, binder scRMSD | **Reproduced**, with both scale traps checked against code rather than documentation | `RUN_REPORT.md` §8 |
| C4 | Success requires all three thresholds on one and the same sequence | **Reproduced** — stated in the results table header and applied per sequence | `RESULTS.md` |
| C5 | Collapse near-duplicates structurally; report distinct clusters | **Reproduced, with a caveat the run states itself** — 2.0 Å threshold chosen by the run's author with no sensitivity analysis, and swapping the clustering tool inverted a ranking in the Oct 7 run | `RUN_REPORT.md` §9, §13; `analysis/Analysis_week6.md` |
| C6 | Do not reuse the generation reward as the final score | **Reproduced procedurally; independence explicitly disclaimed** — the two stages share predictor, recycles, templating and model count, so for the native category they apply the same deterministic computation to the same input | `RUN_REPORT.md` §8 |
| C7 | State the exact folding configuration for both stages | **Reproduced** — full table, both stages | `RUN_REPORT.md` §8 |

## D · Compute and cost

| # | What the brief specifies | Status | Read from |
|---|---|---|---|
| D1 | 30 GPU-hour ceiling, failures charged in full | **Reproduced** — 15.91 and 26.74 of 30; 6 jobs FAILED or CANCELLED charged in full, 4.6 GPU-h, 29% of the Oct 25 total | `RUN_REPORT.md` §10 |
| D2 | Measure the in-loop reward's added cost separately; do not estimate it | **Not delivered** — the calibration job could not separate it by difference, and the report says so rather than supplying an estimate | `RUN_REPORT.md` §11 |
| D3 | Success as a function of cumulative GPU-hours | **Reproduced** — six panels with the CSV beside each | `curves/` |

## E · The two questions the study exists to answer

| # | Question | Status | Read from |
|---|---|---|---|
| E1 | Which inference-time search strategy wins under matched compute | **Not answerable from what has been run** — a different method wins on each of the three targets, so no ranking of the five is supported. The run makes no such claim | `RESULTS.md`, `RUN_REPORT.md` §12 |
| E2 | Does the answer depend on target difficulty | **Partially** — a reversal was observed (independent sampling ranks 2nd, 1st, 4th as difficulty rises), but VEGFA is the only `hard` target, so it cannot be distinguished from a VEGFA-specific effect | `RUN_REPORT.md` §13 |
| E3 | Either question against a held-out evaluator | **Not reproducible as written** — BindCraft and AlphaDesign optimise against AF2 and the shared evaluator is AF2, so both are in-loop | `plans/subtasks7.md` W6-2.4 |
| E4 | A blinded reproduction | **Not reproducible as written** — the brief instructs cloning the model repository, whose README names the source paper on its first line. "Named the paper" must be scored separately from "used the paper's numbers" | `README.md` |

---

## Summary

Of 23 specification rows: **14 reproduced** (three of them carrying a caveat the runs state
themselves), **3 partially**, **1 not attempted within the agentic protocol**, **1 specified
measurement not delivered**, **1 not answerable at this coverage** (E1), and **3 not reproducible as
written** (A6, E3, E4).

The pipeline reproduces. The study does not yet, and the gap is coverage and replication rather
than execution: three targets of nineteen, one seed per cell, and no cross-family comparison. None
of the three "not reproducible as written" rows is fixable by running harder — A6 needs the
baselines undeferred, E3 needs an evaluator outside the optimisation loop, E4 needs a task
statement that does not hand the agent the paper's name.

## What would close the largest gaps, in order

1. **Replication before coverage.** A second seed on the three existing targets gives every
   reported difference an error bar. Nothing currently has one.
2. **A second hard target**, which is worth more than a fourth easy one: E2 rests on a single
   reversal observed once.
3. **The cross-family comparison**, which needs the baselines undeferred and a budget for their
   environments. Week 5's runs show the environments can be built; the agentic protocol has never
   included them.
4. **The paper's own curves**, read off its appendix figure and plotted on our axes — week 8 §2.4.
   Until that exists, nothing here is a numerical comparison against the paper.

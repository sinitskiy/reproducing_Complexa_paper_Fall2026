# The matched-compute point Q1 was missing, read off files already in the repository

*Jiahe Cao, 2026-10-30. Reconstruction script: `reconstruct_bd1_curve.py`, in this folder.*

## What was blocking Q1

`analysis/Analysis_of_AI_results.md` scores Q1 — *do Complexa search methods beat the baselines
under matched compute* — as **partial**, and gives three reasons. The second is:

> BoltzDesign1 comparison is clean (Boltz in-loop, independent of AF2 evaluator). TrkA: Complexa
> independent sampling 8 unique MPNN at 0.76 GPU-hours vs. BoltzDesign1 3 unique at 2.83
> GPU-hours. [...] Direction favors Complexa on two of three targets; **matched-compute point not
> precisely readable (no BoltzDesign1 curve at ≤ 1.17 GPU-h)**.

Comparing 8-at-0.76 against 3-at-2.83 is comparing two different budgets. The missing piece was
BoltzDesign1's position at the budget the search arm actually spent.

**It turns out that position is recoverable from files already committed, without a rerun.**

## How

Three facts, each from a file in the repository:

1. **A design's number is its invocation number.** `tools/baselines/runs/20_run_baseline.sbatch`
   line 221 parks each invocation's output as `design_$(printf '%02d' "$ATTEMPT")`, where
   `$ATTEMPT` is the loop counter. Invocation order is time order, and the numbering cannot skip
   or reuse, because `ATTEMPT` increments whether or not a design lands.

2. **The tool produces exactly one design per invocation.** The same script's measurement note:
   "BoltzDesign1 produces ONE stochastic design per invocation and exits, taking 543-662 s. [...]
   Its `--num_designs` flag is accepted but does not change how many designs land in
   results_final."

3. **The run's total is on record.** `results/TrkA/boltzdesign1/spend.txt`: `elapsed_seconds
   10201`, `designs_parked 16`, `invocations 17`, `gpu_hours 2.8336`, single-tenant H200. The
   directory listing confirms `design_01` through `design_16`, consecutive, matching
   `designs_parked`; the 17th invocation was cut by `B_max` before producing.

So 10201 s ÷ 16 designs = **637.6 s per invocation**, and design *n* sits at *n* × 637.6 s on the
GPU-hour axis. Which designs survived the registered collapse comes from the cluster membership in
`analysis/Analysis_of_AI_results.md`, which was read from `unique_successes.csv` files in the repo:

| Category | Clusters | First appears at invocation |
|---|---|---|
| mpnn | `{02}`, `{12}`, `{01,03,04,14,15}` | 1, 2, 12 |
| self | `{01,03,04,05}` | 1 |

## The result

Both arms read at the search arm's own measured spend, per method:

| Method | GPU-h (mpnn) | Complexa | BoltzDesign1 | GPU-h (self) | Complexa | BoltzDesign1 |
|---|---|---|---|---|---|---|
| 1 independent sampling | 0.7634 | **8** | 2 | 0.7636 | **3** | 1 |
| 2 beam search | 0.7105 | **5** | 2 | 0.7106 | **6** | 1 |
| 3 steered resampling (FK) | 0.9443 | **8** | 2 | 0.9445 | **7** | 1 |
| 4 tree search (MCTS) | 0.9041 | **6** | 2 | 0.9042 | **6** | 1 |
| 5 model-seeded refinement | 0.9610 | **8** | 2 | 0.9611 | **5** | 1 |

The §2.4 checkpoint grid at `B_max` = 3.0 GPU-h:

| Fraction | GPU-h | mpnn | self |
|---|---|---|---|
| 1/16 | 0.1875 | 1 | 1 |
| 1/8 | 0.3750 | 2 | 1 |
| 1/4 | 0.7500 | 2 | 1 |
| 1/2 | 1.5000 | 2 | 1 |
| 1 | 3.0000 | 3 | 1 |

The last row is past the 2.8336 GPU-h the run actually reached and is an extrapolation of the
ceiling, not a measurement.

## Sensitivity

The weak link is the uniform-rate assumption. Reading the curve at both ends of the observed
543–662 s interval:

| Per invocation | BoltzDesign1 mpnn at the five methods' spend | `design_12` lands at |
|---|---|---|
| 543 s (fastest observed) | 2, 2, 2, 2, 2 | 1.810 GPU-h |
| 637.6 s (this run's mean) | 2, 2, 2, 2, 2 | 2.125 GPU-h |
| 662 s (slowest observed) | 2, 2, 2, 2, 2 | 2.207 GPU-h |

The comparison does not move. `design_02` is reached before the cheapest search method's spend
under every rate (2 × 662 s = 0.368 GPU-h < 0.7105), and `design_12` is reached after the most
expensive one's under every rate (12 × 543 s = 1.810 GPU-h > 0.9610). The third unique success is
outside the compared range however the invocations are distributed.

## The bias this result carries, stated plainly

**Complexa's arm is in-loop against the evaluator and BoltzDesign1's is not. That asymmetry favours
Complexa, and it is not corrected for anywhere above.**

`protocol/ENDPOINT_SCOPE_RULING.md` §3 records the configuration: the shared evaluator is AF2, and
the search arm also used AF2 as its in-loop reward — `Complete_run_AGENTS.md` prices it at
+15.32 s/sample and requires both AF2 passes in the ledger. BoltzDesign1 optimises against Boltz.

This is usually discussed as a threat to the *baselines* — scoring BindCraft with AF2 measures how
hard it pushed on AF2. Here it runs the other way. Scoring both arms with AF2 gives the arm that
optimised AF2 an advantage of unknown size, and the arm under test is ours. `EVALUATION_PROTOCOL.md`
§3.2 is explicit that the held-out evaluator must not sit in *any* arm's loop "including the
inference-time-search arm", and that results produced under such a configuration should be
discarded.

So the honest reading of the table above is: **under a scoring rule that favours Complexa, Complexa
leads BoltzDesign1 on TrkA across the compared budget range.** How much of the gap survives a
held-out evaluator is exactly what `ENDPOINT_SCOPE_RULING.md` option 2 exists to find out, and it
has not been done.

What the result does establish, independent of that bias, is that the matched-compute comparison is
*readable*. The reason Q1 stayed partial was that nobody could place both arms on one axis. They
can now.

## Other limits

- **TrkA only.** `runs/2026-10-14-baselines/results/` holds TrkA's 16 design directories and
  nothing for IFNAR2 or VEGFA, and only TrkA has a `spend.txt`. The scored output for all three is
  in `scored/`, so the *counts* exist for the other two — the elapsed time and the design ordering
  do not.
- **Reconstructed, not measured.** `20_run_baseline.sbatch` writes
  `STAGE_TS CALL_start n=<n> remaining=<s> <utc>` on every iteration, so real per-invocation
  timestamps were produced. The `.out` logs were never committed. If they still exist on the
  cluster, rerunning `reconstruct_bd1_curve.py` against them replaces the uniform-rate assumption
  with measured positions and this section can be deleted.
- **The 543–662 s interval is itself two observations**, recorded in the script's note on
  2026-10-14. A wider true spread would widen the sensitivity table, though `design_12` would have
  to be more than 1.6× faster than the fastest observed invocation to enter the compared range.
- **Cross-session.** The search arm's figures are from the week-4 run (2026-10-07) and
  BoltzDesign1's from week 5 (2026-10-14). Same H200, same driver 570.86.15, and
  `runs/2026-10-14-baselines/README.md` records the §2.5 comparability check as passing — but they
  are not the same session, which §2.5 asks for.
- **Screen-level successes, not validated hits.** Per `ENDPOINT_SCOPE_RULING.md` §2, every number
  here passes the three `AGENTS.md` criteria. No validated hit under `EVALUATION_PROTOCOL.md`
  C1–C7 exists in any week of this project.

## What this changes

- Q1's third blocker — "matched-compute point not precisely readable" — is removed for TrkA. The
  other two blockers stand: BindCraft and AlphaDesign remain in-loop, and no held-out evaluator
  exists. Q1 stays **partial**, with one fewer reason.
- `runs/2026-10-14-baselines/analysis/TrkA_arms.csv` still carries `PENDING subtask 1.1-1.3` in all
  three baseline rows, although the scored results have been in the repo since 2026-10-21. It
  should be backfilled; the values are in this document and in
  `analysis/Analysis_of_AI_results.md`.
- The cheapest way to extend this to IFNAR2 and VEGFA is to commit those two targets' `spend.txt`
  and design directories, not to rerun anything.

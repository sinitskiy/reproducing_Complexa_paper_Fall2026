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

## Measured, not reconstructed

The uniform-rate assumption above has been replaced by the real per-invocation timestamps.
The previous version of this section said that would be "strictly better" if the logs
survived. They did, at `/scratch/$USER/complexa_week5/logs/<job>.out`, carrying
`STAGE_TS CALL_start n=<n> remaining=<s> <utc>` on every iteration. Pulled 2026-10-30;
`bd1_measured_curve.py` in this folder parses them and reads the curve at measured positions.

| Target | Job | Invocations | Parked | Measured interval | Mean | Uniform assumption |
|---|---|---|---|---|---|---|
| TrkA | 11074806 | 17 | 16 | 510-721 s | 616 s | 637.6 s |
| IFNAR2 | 11098998 | 17 | 16 | 451-781 s | 613 s | 637.5 s |
| VEGFA | 11098211 | 9 | 8 | 847-1296 s | 1130 s | 1275.1 s |

The CALL_start count matches `invocations` in each run's `spend.txt` exactly, on all three.

The real spread is wider than the 543-662 s the script's note recorded, on every target, and
on VEGFA it does not overlap that interval at all. **It changes no cell.** Across all thirty
comparisons below, reading the curve at measured positions gives the same count as reading it
at the uniform rate. The reconstruction was right; now it is also checked rather than assumed.

## All three targets

`spend.txt` and the `.out` log exist for every baseline run, on the cluster rather than in
the repository, so the comparison extends from TrkA to all three targets without a rerun.
Cluster membership from `scored/<target>/boltzdesign1/summary/<category>/unique_successes.csv`,
read 2026-10-30.

**IFNAR2** - 10200 s, 17 invocations, 16 parked, 2.8333 GPU-h (job 11098998). Two unique
clusters in each category, first members `design_03` and `design_07`.

| Method | GPU-h (mpnn) | Complexa | BoltzDesign1 | GPU-h (self) | Complexa | BoltzDesign1 |
|---|---|---|---|---|---|---|
| 1 independent sampling | 1.0079 | **21** | 1 | 1.0083 | **11** | 1 |
| 2 beam search | 0.7044 | **9** | 1 | 0.7045 | **9** | 1 |
| 3 steered resampling (FK) | 0.8677 | **16** | 1 | 0.8679 | **11** | 1 |
| 4 tree search (MCTS) | 0.8984 | **12** | 1 | 0.8985 | **11** | 1 |
| 5 model-seeded refinement | 1.0635 | **17** | 1 | 1.0637 | **15** | 1 |

**VEGFA** - 10201 s, 9 invocations, 8 parked, 2.8336 GPU-h (job 11098211). No unique
successes in either category, so the row reads zero at every budget.

| Method | GPU-h (mpnn) | Complexa | BoltzDesign1 | GPU-h (self) | Complexa | BoltzDesign1 |
|---|---|---|---|---|---|---|
| 1 independent sampling | 0.7724 | **1** | 0 | 0.7727 | **1** | 0 |
| 2 beam search | 0.9632 | **3** | 0 | 0.9635 | **2** | 0 |
| 3 steered resampling (FK) | 1.0860 | **4** | 0 | 1.0863 | **3** | 0 |
| 4 tree search (MCTS) | 0.3917 | 0 | 0 | 0.3920 | **1** | 0 |
| 5 model-seeded refinement | 1.1714 | **1** | 0 | 1.1717 | 0 | 0 |

Across the thirty comparisons - three targets, two categories, five methods - **Complexa
leads in 28, ties in 2, and never trails.** Both ties are VEGFA cells where neither arm
found anything: tree search under mpnn and refinement under self.

Two things worth separating out. BoltzDesign1's per-design cost on VEGFA is roughly double
its cost on the other two (1130 s against 613-616 s), so at a fixed budget it gets about half
as many attempts there. And IFNAR2 is where the gap is widest - 21 against 1 for independent
sampling under mpnn - on a target where BoltzDesign1 did park its full sixteen designs. The
bias disclosure below applies to all of it.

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

- **One run per target.** All three targets are covered, but each by a single
  BoltzDesign1 run at one `B_max`. Nothing here speaks to run-to-run variance in
  the baseline, which is unmeasured.
- **The 543-662 s interval was two observations**, recorded in the script's note on
  2026-10-14. The measured logs put the real spread at 510-781 s on the two 16-design
  targets and 847-1296 s on VEGFA, so that note understated it. The comparison does not
  move either way; see the measured table above.
- **Cross-session.** The search arm's figures are from the week-4 run (2026-10-07) and
  BoltzDesign1's from week 5 (2026-10-14). Same H200, same driver 570.86.15, and
  `runs/2026-10-14-baselines/README.md` records the §2.5 comparability check as passing — but they
  are not the same session, which §2.5 asks for.
- **Screen-level successes, not validated hits.** Per `ENDPOINT_SCOPE_RULING.md` §2, every number
  here passes the three `AGENTS.md` criteria. No validated hit under `EVALUATION_PROTOCOL.md`
  C1–C7 exists in any week of this project.

## What this changes

- Q1's third blocker — "matched-compute point not precisely readable" — is removed for all three targets. The
  other two blockers stand: BindCraft and AlphaDesign remain in-loop, and no held-out evaluator
  exists. Q1 stays **partial**, with one fewer reason.
- The three `*_arms.csv` tables now carry a GPU-hours figure in every baseline row, recovered
  from the `spend.txt` files on the cluster. Ten of them previously read "GPU-hours not
  recoverable - no spend.txt committed for this target"; not committed was true, not
  recoverable was not.
- Extending this took no GPU time. Everything it needed was already on the cluster: twelve
  `spend.txt` records, three job logs with per-invocation timestamps, and the scored cluster
  files. The gap was between what the project had measured and what it had committed.

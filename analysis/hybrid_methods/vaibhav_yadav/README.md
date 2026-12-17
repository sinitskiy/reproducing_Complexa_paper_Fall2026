# A cheaper probe for the best-of-N / beam switch

Vaibhav Yadav, HW14 subtask 1. Co-claimed with Ritwik Mohan.

## What Neel's rule does

Run best-of-N for 4 GPU-h, count unique successes after clustering. 16 or
more, stay on best-of-N; fewer, switch to beam search. The probe's results
stay on the curve.

## What I changed

The probe length, not the logic. 4 GPU-h is longer than the decision needs.

## How I tested it

Offline replay against `analysis/ref2_curve_points.csv` (924 rows, 13 targets,
both arms time-resolved). No new GPU time. `best_of_n_first_attempt` excluded
as a superseded rerun; each target compared at the horizon both arms reached
(~5.4 GPU-h).

Betv1 returns zero from every method, so there is no right answer there.
12 decided targets, not 13.

## Result

The 12 targets separate cleanly well before 4 hours:

| probe | hard-target max | easy-target min | LOO threshold | LOO accuracy |
|---|---|---|---|---|
| 1.0 h | 4 | 10 | 7-9 | 12/12 |
| 1.5 h | 6 | 18 | 11-14 | 12/12 |
| 2.0 h | 6 | 23 | 14-18 | 12/12 |
| 4.0 h | 9 | 46 | 27-31 | 12/12 |

Thresholds are fit leave-one-out: calibrated on 11 targets, evaluated on the
held-out one, rotated. 1.0 h also holds but with a margin of ~3 designs, so I
recommend 1.5 h (margin ~5) as the operating point.

Note the 4 h row: LOO puts the threshold at 27-31, not 16. Neel's 16 classifies
correctly anyway because the gap there is wide, but it was not calibrated.

## Does it beat best-of-N and beam search?

Identical to Neel on all 7 easy targets. The difference is entirely on the
5 hard ones, where the earlier switch hands beam 2.5 more hours:

| target | pure best-of-N | pure beam | Neel (4 h, 16) | mine (1.5 h, 12) |
|---|---|---|---|---|
| CD45 | 5 | 9 | 4-8 | 6-9 |
| CbAgo (PAZ) | 0 | 1 | 0 | 1 |
| Claudin1 | 15 | 19 | 9-13 | 12-18 |
| HER2-AAV | 0 | 2 | 1 | 1 |
| SpCas9 | 12 | 18 | 7-14 | 15-17 |

Beats or matches Neel on all 5, loses nowhere.

Against the pure baselines: it beats pure beam on the easy targets by a wide
margin and beats pure best-of-N on the hard ones. But on hard targets both
hybrids still trail pure beam (Claudin1 19 vs 12-18, SpCas9 18 vs 15-17). The
probe is not free. A shorter probe shrinks that gap but cannot remove it, and
pure beam is only the right choice if you already know the target is hard,
which is what the probe exists to find out.

## Why the ranges

On a switch, the hybrid's total is bracketed, not exact. Cluster IDs are
namespaced per cell (`bbf_14.beam_search.d0.c0004`), so best-of-N and beam
clusters are not in a shared space and the union cannot be computed from the
data in this repo. Source structures are under `/scratch/a.sinitskiy/` and
unreadable. Low = `max(branch)`, high = sum; the true value is between.
Non-switch rows are exact.

Totals across targets are deliberately omitted: IFNAR2 alone contributes 257
and would swamp a sum.

## Reproduce

    python3 replay.py        # per-target curve table
    python3 decide_early.py  # probe-length sweep
    python3 loo.py           # leave-one-out validation
    python3 policies.py      # per-target comparison + results_per_target.csv

## Still open

- An abstain branch: Betv1 and CbAgo return ~nothing from any method. Neel's
  rule cannot stop; it only picks between two methods.
- Extending the switch to FK-steering and MCTS, both present in the curve data.
- Confirming 1.5 h on a live run rather than replay.

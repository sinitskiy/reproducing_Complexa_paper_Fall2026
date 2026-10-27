# Results — 15 of 15 pairs complete

All figures here are **measured** unless tagged otherwise. Candidate counts and
success counts come from the pipeline's own evaluation tables; GPU-hours come
from `sacct` via `scripts/ledger.py`; unique counts come from
`scripts/cluster_successes.py` superimposing on shared target chains.

## 1. The table PROJECT.md asks for

Successes are reported **separately for the native sequence (`self`) and the 8
ProteinMPNN sequences (`mpnn`)**, never pooled. A success requires ipAE < 7 AND
complex pLDDT > 0.9 AND binder scRMSD < 1.5 Å **on the same sequence**.
"unique" is after collapsing near-duplicates structurally at 2.0 Å.

| target | tier | method | candidates | succ (self) | succ (mpnn) | unique (self) | unique (mpnn) | GPU-h plotted | GPU-h charged |
|---|---|---|---|---|---|---|---|---|---|
| TrkA | easy | independent sampling | 35 | 1 | 8 | 1 † | 7 | 0.575 | 0.575 |
| TrkA | easy | beam search | 28 | 20 | 18 | 6 | 5 | 0.580 | 2.981 |
| TrkA | easy | steered resampling | 44 | 26 | 24 | 12 | 13 | 0.601 | 1.774 |
| TrkA | easy | tree search | 8 | 4 | 3 | 4 | 3 | 0.524 | 1.153 |
| TrkA | easy | model-seeded refinement ‡ | 11 | 4 | 5 | 4 | 5 | 0.618 | 0.618 |
| IFNAR2 | easy | independent sampling | 35 | 8 | 17 | 8 | 17 | 0.910 | 0.910 |
| IFNAR2 | easy | beam search | 44 | 36 | 36 | 9 | 9 | 1.057 | 1.057 |
| IFNAR2 | easy | steered resampling | 44 | 20 | 28 | 9 | 15 | 1.051 | 1.051 |
| IFNAR2 | easy | tree search | 8 | 8 | 7 | 8 | 7 | 0.392 | 0.392 |
| IFNAR2 | easy | model-seeded refinement ‡ | 11 | 7 | 7 | 7 | 7 | 0.739 | 0.739 |
| VEGFA | hard | independent sampling | 35 | 2 | 1 | 2 | 1 † | 0.650 | 0.650 |
| VEGFA | hard | beam search | 44 | 16 | 8 | 4 | 3 | 1.015 | 1.015 |
| VEGFA | hard | steered resampling | 44 | 1 | 5 | 1 † | 2 | 1.047 | 1.047 |
| VEGFA | hard | tree search | 8 | **0** | **0** | — | — | 0.369 | 0.369 |
| VEGFA | hard | model-seeded refinement ‡ | 11 | 0 | 1 | — | 1 † | 0.457 | 0.457 |

† clustering **not exercised**: with a single success there is no pair to
compare, so this is a raw count, not a cluster count.
‡ the repo-internal refinement variant (`sequence_hallucination`), not an
external method.

"candidates" is complexes **actually emitted and S10-verified**, not `nsamples`
requested: beam and steered emit `beam_width` finals per sample, so 11 requested
yields 44.

**Figures:** `results/curves/mpnn/` and `results/curves/self/`, one panel per
target with the CSV beside each PNG.

## 2. What the numbers say

### Search finds more, and finds the same thing more often

On both easy targets the ordering flips between raw and unique successes.

IFNAR2, ProteinMPNN category:

| method | raw successes | unique | collapse |
|---|---|---|---|
| beam search | 36 | 9 | **4.0x** *(inferred, R5: 36 / 9)* |
| steered resampling | 28 | 15 | 1.9x *(28 / 15)* |
| independent sampling | 17 | 17 | **1.0x** — nothing collapsed |

Beam search produced **more than twice** independent sampling's raw successes
and ended with **half** its distinct designs. Independent sampling's 17
successes collapsed to 17 clusters: not one near-duplicate among them.

This is the expected failure mode of a reward-guided search made concrete. Beam
search keeps the highest-scoring partial states and resamples around them, so it
re-finds the same basin. Independent sampling has no such pull.

### Efficiency: unique successes per GPU-hour, every target

This is the matched-compute comparison, corrected for the fact that realised
compute differed (§3). All figures *(inferred, R5: unique ÷ GPU-h)*.

| rank | TrkA (easy) | IFNAR2 (easy) | VEGFA (hard) |
|---|---|---|---|
| 1 | steered **21.6** | independent **18.7** | beam **3.0** |
| 2 | independent 12.2 | tree 17.9 | refinement 2.2 |
| 3 | beam 8.6 | steered 14.3 | steered 1.9 |
| 4 | refinement 8.1 | refinement 9.5 | independent 1.5 |
| 5 | tree 5.7 | beam 8.5 | tree **0.0** |

**A different method wins on each of the three targets.** Any claim of the form
"method X is best under matched compute" is not supported by this run, and I am
not making one.

### What *is* consistent across all three targets

One thing, and it is the answer to PROJECT.md's difficulty question:

**Independent sampling's advantage collapses as the target gets harder.** It
ranks 2nd, 1st, then 4th of 5. It is the only method whose position changes
monotonically with difficulty, and the direction is down.

The complement — that guided search is what works on the hard target — is
supported more weakly. Beam search is 1st on VEGFA, but 3rd and *last* on the
two easy targets, so its ranking is not monotonic and the hard-target result is
a single observation. What can be said is that the three guided methods (beam,
steered, refinement) occupy the top three places on VEGFA, and the two
undirected or weakly-directed ones (independent, tree) occupy the bottom two.
On IFNAR2 that pattern is exactly inverted.

So: **yes, the answer depends on target difficulty.** Undirected sampling is
competitive-to-best while successes are plentiful and falls away once they are
rare. Which *particular* guided method to prefer on a hard target is not
determined by this run.

### Evidence strength

Weaker than the tables make it look:

* **n = 3 targets, one of them hard.** The difficulty finding rests on a single
  hard target. It is a reversal observed once, not a trend.
* **One seed per pair** (S15: explicit, recorded, never pooled). No
  within-cell replication, so none of these gaps has an error bar. VEGFA's
  entire result is 3 unique designs against 1 — a different seed could reorder
  that column.
* **The top of the VEGFA table is four designs in total.** Ratios computed on
  counts this small are fragile: beam's 3.0 versus refinement's 2.2 is the
  difference between 3 designs and 1.
* **Realised compute differed between the methods compared** (§3). The
  per-GPU-hour tables correct for this; the raw counts in §1 do not.
* **No cross-family baseline.** BindCraft, BoltzDesign1 and AlphaDesign were
  not run, so none of this is positioned against the field.

**What I would claim:** reward-guided search buys successes that are
substantially less diverse than their raw count suggests, and undirected
sampling loses its edge as targets get harder. **What I would not claim:** a
ranking of the five methods, or that beam search is the right choice for hard
targets in general.

## 3. The matched-budget accounting

The design matched each method's GPU-hour **allowance** per target. It did not
achieve matched realised compute: utilisation ran from 14% to 72%
(`results/matched_budget_reality.md`). Comparisons must be read off the curves
at equal x, or from the per-GPU-hour columns above — not by comparing endpoints.

The two GPU-hour columns in §1 differ for the four TrkA pairs that needed
retries:

| | GPU-h |
|---|---|
| producing attempts only (what bought the plotted results) | 10.5853 |
| every attempt, incl. failed and cancelled (PROJECT.md's charge) | 14.7886 |
| **compute spent on output that was discarded** | **4.2033** |

*(inferred, R5: 14.7886 − 10.5853 = 4.2033)*

That 4.2 GPU-h is 28% of the experiment's charge, and all of it sits on TrkA —
the smallest target, whose allowance was too tight for beam search three times
over. Plotting the charged figure would say beam search needed 2.98 GPU-h to
find 5 designs on TrkA; it needed 0.58. Both numbers are true and they answer
different questions.

## 4. Totals

```
TOTAL CHARGED  = 15.9144 GPU-h   (measured, sacct, scripts/ledger.py)
CEILING        = 30.0    GPU-h   (inherited, PROJECT.md §Compute)
REMAINING      = 30.0 - 15.9144 = 14.0856 GPU-h   (inferred, R5)
```

Of the 15.9144 charged: 1.1078 on calibration and hardware attestation
(including two failed calibration jobs charged in full), 14.7886 on the
experiment, and **0.0147 on analysis and transfer jobs that should have cost
nothing** — see `plan/cpu_jobs_took_gpus.md`.

Setup is included in the curve costs only to the extent each pair paid its own
start-up. The environment build (4726 s) and all weight downloads ran on CPU
partitions and cost **zero GPU-hours**, as S6 requires; they are therefore
**not** in any cost-per-success figure above. A reader comparing these costs
against a run that paid for its environment inside a GPU job is not comparing
like with like.

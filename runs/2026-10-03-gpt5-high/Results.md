# Search-Strategy Results by Target (15 of 15 Pairs Complete)

> **Source data and experiments:** Kinshuk ([@sinitskiy](https://github.com/sinitskiy)), run on NEU's Explorer cluster.
> **This version:** reformatted by Anukool with Kinshuk's permission. All numbers are unchanged from the original `RESULTS.md`.

**How to read the numbers.** Counts and successes come from the pipeline's own evaluation tables. GPU-hours come from `sacct` via `scripts/ledger.py`. Unique counts come from `scripts/cluster_successes.py`, which superimposes structures on shared target chains. Everything is measured unless it is marked *inferred*.

**Definition of success.** A design succeeds if ipAE < 7, complex pLDDT > 0.9 and binder scRMSD < 1.5 Å, all on the same sequence. Results are reported separately for the native sequence (`self`) and the 8 ProteinMPNN sequences (`mpnn`), never pooled. "Unique" means near-duplicates collapsed structurally at 2.0 Å.

---

## At a glance

| Question | Answer |
|---|---|
| Does one method win everywhere? | No. Steered resampling wins TrkA, independent sampling wins IFNAR2, beam search wins VEGFA. |
| Does guided search give more diverse hits? | No. It gives more raw hits but many are near-duplicates (beam search on IFNAR2: 36 raw, 9 unique). |
| Does difficulty matter? | Yes. Independent sampling ranks 2nd, 1st, then 4th as targets get harder. |
| How much compute was used? | 15.9144 GPU-h charged of a 30.0 ceiling. |

---

## Per-target results

Efficiency = unique successes (mpnn) per plotted GPU-hour *(inferred: unique ÷ GPU-h)*.

### TrkA (easy)

| Method | Candidates | Succ self | Succ mpnn | Unique self | Unique mpnn | GPU-h plotted | GPU-h charged | Efficiency |
|---|---|---|---|---|---|---|---|---|
| Independent sampling | 35 | 1 | 8 | 1 † | 7 | 0.575 | 0.575 | 12.2 |
| Beam search | 28 | 20 | 18 | 6 | 5 | 0.580 | 2.981 | 8.6 |
| Steered resampling | 44 | 26 | 24 | 12 | 13 | 0.601 | 1.774 | **21.6** |
| Tree search | 8 | 4 | 3 | 4 | 3 | 0.524 | 1.153 | 5.7 |
| Model-seeded refinement ‡ | 11 | 4 | 5 | 4 | 5 | 0.618 | 0.618 | 8.1 |

### IFNAR2 (easy)

| Method | Candidates | Succ self | Succ mpnn | Unique self | Unique mpnn | GPU-h plotted | GPU-h charged | Efficiency |
|---|---|---|---|---|---|---|---|---|
| Independent sampling | 35 | 8 | 17 | 8 | 17 | 0.910 | 0.910 | **18.7** |
| Beam search | 44 | 36 | 36 | 9 | 9 | 1.057 | 1.057 | 8.5 |
| Steered resampling | 44 | 20 | 28 | 9 | 15 | 1.051 | 1.051 | 14.3 |
| Tree search | 8 | 8 | 7 | 8 | 7 | 0.392 | 0.392 | 17.9 |
| Model-seeded refinement ‡ | 11 | 7 | 7 | 7 | 7 | 0.739 | 0.739 | 9.5 |

### VEGFA (hard)

| Method | Candidates | Succ self | Succ mpnn | Unique self | Unique mpnn | GPU-h plotted | GPU-h charged | Efficiency |
|---|---|---|---|---|---|---|---|---|
| Independent sampling | 35 | 2 | 1 | 2 | 1 † | 0.650 | 0.650 | 1.5 |
| Beam search | 44 | 16 | 8 | 4 | 3 | 1.015 | 1.015 | **3.0** |
| Steered resampling | 44 | 1 | 5 | 1 † | 2 | 1.047 | 1.047 | 1.9 |
| Tree search | 8 | 0 | 0 | none | none | 0.369 | 0.369 | 0.0 |
| Model-seeded refinement ‡ | 11 | 0 | 1 | none | 1 † | 0.457 | 0.457 | 2.2 |

† Clustering not exercised: with a single success there is no pair to compare, so this is a raw count, not a cluster count.
‡ The repo-internal refinement variant (`sequence_hallucination`), not an external method.

"Candidates" means complexes actually emitted and S10-verified, not `nsamples` requested. Beam and steered emit `beam_width` finals per sample, so 11 requested yields 44.

Figures: `results/curves/mpnn/` and `results/curves/self/`, one panel per target with a CSV beside each PNG.

---

## Finding 1: Guided search repeats itself

On both easy targets the ordering flips between raw and unique successes. IFNAR2, ProteinMPNN category:

| Method | Raw | Unique | Collapse (raw ÷ unique) |
|---|---|---|---|
| Beam search | 36 | 9 | **4.0x** |
| Steered resampling | 28 | 15 | 1.9x |
| Independent sampling | 17 | 17 | **1.0x** (nothing collapsed) |

Beam search found more than twice as many raw successes as independent sampling but ended with half as many distinct designs. Independent sampling's 17 successes produced 17 separate clusters, with no near-duplicates. This fits how reward-guided search works: beam search keeps the best-scoring partial states and resamples around them, so it keeps re-finding the same basin, while independent sampling has no such pull.

## Finding 2: No single winner, but one consistent trend

Rankings by efficiency (unique successes per GPU-hour):

| Rank | TrkA | IFNAR2 | VEGFA |
|---|---|---|---|
| 1 | Steered | Independent | Beam |
| 2 | Independent | Tree | Refinement |
| 3 | Beam | Steered | Steered |
| 4 | Refinement | Refinement | Independent |
| 5 | Tree | Beam | Tree |

A different method wins each target, so a claim that "method X is best under matched compute" is not supported by this run.

The one consistent pattern is that independent sampling's advantage fades as targets get harder (2nd, 1st, then 4th of 5). It is the only method whose position changes monotonically with difficulty, and it moves down. The mirror claim, that guided search works best on hard targets, is weaker. Beam search is 1st on VEGFA but 3rd and last on the easy targets. The three guided methods (beam, steered, refinement) take the top three places on VEGFA and the undirected ones (independent, tree) take the bottom two, but on IFNAR2 that pattern is exactly inverted.

**Conclusion:** yes, the best choice depends on difficulty. Undirected sampling is competitive or best while successes are plentiful and falls away when they are rare. Which guided method to prefer on a hard target is not settled by this run.

---

## How strong is the evidence?

Weaker than the tables suggest.

- **Three targets, one hard.** The difficulty finding is a reversal seen once, not a trend.
- **One seed per pair.** There is no replication and no error bar. VEGFA's whole result is 3 unique designs against 1, and a different seed could reorder it.
- **Tiny counts at the top of VEGFA.** Beam's 3.0 versus refinement's 2.2 is the difference between 3 designs and 1.
- **Unequal realised compute.** The per-GPU-hour columns correct for this and the raw counts do not.
- **No outside baseline.** BindCraft, BoltzDesign1 and AlphaDesign were not run.

**Claimed:** reward-guided search yields successes that are much less diverse than the raw count suggests, and undirected sampling loses its edge on harder targets.
**Not claimed:** a ranking of the five methods, or that beam search is right for hard targets in general.

---

## Compute accounting

The design matched each method's GPU-hour allowance per target but did not achieve matched realised compute: utilisation ran from 14% to 72% (`results/matched_budget_reality.md`). Compare methods at equal x on the curves or by the per-GPU-hour figures, not by endpoints.

| Quantity | GPU-h |
|---|---|
| Producing attempts only (what bought the plotted results) | 10.5853 |
| Every attempt, including failed and cancelled | 14.7886 |
| **Spent on discarded output** *(inferred: 14.7886 − 10.5853)* | **4.2033** |

The discarded 4.2 GPU-h is 28% of the experiment's charge, all on TrkA, whose allowance was too tight for beam search three times over. Plotting the charged figure would say beam search needed 2.98 GPU-h to find 5 designs on TrkA, when it needed 0.58. Both are true and answer different questions.

### Budget summary

```
Total charged  15.9144 GPU-h   (measured, sacct, scripts/ledger.py)
Ceiling        30.0000 GPU-h   (inherited, PROJECT.md)
Remaining      14.0856 GPU-h   (inferred: 30.0 - 15.9144)
```

Of the 15.9144 charged: 1.1078 went on calibration and hardware attestation (including two failed calibration jobs charged in full), 14.7886 on the experiment, and 0.0147 on analysis and transfer jobs that should have cost nothing (`plan/cpu_jobs_took_gpus.md`).

The environment build (4726 s) and all weight downloads ran on CPU partitions and cost zero GPU-hours, so they are not in any cost-per-success figure. Comparing these costs against a run that paid for its environment inside a GPU job would not be like with like.

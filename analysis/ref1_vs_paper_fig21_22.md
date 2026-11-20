# Why ref1's numbers differ from Figures 21 and 22

Nov 18, 2026 · Vishak Shashikumar

**At matched compute, ref1's TrkA counts are close to the paper's.** Each cell ran to about 3.35 GPU-hours, measured at 3.1153 to 3.3203, against the 16 of Figure 21 and the 32 of Figure 22. Read Figure 21's TrkA panel at that x, interpolating between its first two plotted points, and the paper is near 52 for best-of-N, 38 beam, 34 FK and 23 MCTS; ref1 reports 51, 44, 40 and 20. Those readings come off a printed panel by eye at an interpolated x, so the per-method differences are not resolvable from this comparison. What it supports is that ref1's counts are of the same order as the paper's at the same compute, not that any method ranks differently. On CD45 the comparison cannot be made at all: Figure 22's x-axis begins at 4 GPU-hours, so ref1 stops before the paper's first plotted point, which reads 2 to 4 unique successes against ref1's 3 to 8. The gap at the right-hand end of the figures is budget and nothing else. What follows is what is not budget.

**complex pLDDT: the paper specifies the complex, the repo computes the binder.** Appendix F names the metric complex predicted local distance difference test and sets the bar at 0.9. The repo averages binder residues only. Recomputing every round under both definitions, from `workspace/results/curves_all.csv`:

| Cell | repo (binder-only) | all residues |
| --- | --- | --- |
| beam TrkA | 1534 | 1899 |
| fk TrkA | 1085 | 1482 |
| mcts TrkA | 1214 | 1411 |
| best-of-n TrkA | 176 | 272 |
| all four CD45 cells | 75, 96, 73, 6 | identical |

The paper's definition therefore adds from 16% (mcts) to 55% (best-of-n) more successes on TrkA and changes nothing on CD45. The code shows where this comes from. In `community_models/colabdesign/af/loss.py`, line 41 defines `binder_id` as a mask over the last `bL` positions, which is the binder; line 53 averages pLDDT under that mask, and the comment there reads plddt over binder. The threshold entry that consumes the result, `src/proteinfoundation/result_analysis/binder_analysis_utils.py` line 82, is labelled `column_prefix: "complex"`. The metric is computed over the binder and then stored and filtered as the complex.

**The method ranking cannot be resolved from this run.** There is one run per cell and no repeat seeds, so nothing here bounds run-to-run spread and the question cannot be answered from this data. Round-to-round variation in raw successes is large: fk TrkA averages 77 per round with a standard deviation of 32, mcts TrkA 71 ± 28, beam TrkA 102 ± 19, and on CD45 the deviations exceed the means at fk 8 ± 12 and mcts 4 ± 11. That makes TrkA's 44-against-40 gap and the CD45 ordering look fragile, but it is an indication rather than a measurement, since variance between rounds of one run is not variance between runs.

**GPU-hours are not a difference.** The ledger charges whole Slurm jobs by elapsed time, and clustering ran as separate CPU-only jobs costing 0 GPU-hours, so each GPU job covers generation and evaluation, which is what the figures count.

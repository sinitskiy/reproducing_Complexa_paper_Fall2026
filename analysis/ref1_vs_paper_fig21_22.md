# Why ref1's numbers differ from Figures 21 and 22

Nov 18, 2026 · Vishak Shashikumar

ref1 ran each of its eight cells to about 3.35 GPU-hours, measured at 3.1153 to 3.3203. Figures 21 and 22 run to 16 GPU-hours on easy targets and 32 on hard ones (Sec. I.6), so every ref1 point falls inside the first fifth of Figure 21's x-axis and the first tenth of Figure 22's. That accounts for the difference in level. The axis itself is comparable: the ledger charges whole Slurm jobs by elapsed time, and clustering ran separately as CPU-only jobs costing 0 GPU-hours, so each GPU job covers generation and evaluation, which is what the figures count. The spread between cells is accounted for too, by a watchdog that refuses to start a round which could overshoot the allowance and so leaves up to one round unspent. Neither of those is a real difference. The three below are.

**complex pLDDT: the paper specifies the complex, the repo computes the binder.** Appendix F names the metric complex predicted local distance difference test and sets the bar at 0.9. The repo averages binder residues only. Recomputing every round under both definitions, from `workspace/results/curves_all.csv`:

| Cell | repo (binder-only) | all residues |
| --- | --- | --- |
| beam TrkA | 1534 | 1899 |
| fk TrkA | 1085 | 1482 |
| mcts TrkA | 1214 | 1411 |
| best-of-n TrkA | 176 | 272 |
| all four CD45 cells | unchanged | unchanged |

Under the paper's definition TrkA gains from 16% (mcts) to 55% (best-of-n) more successes, while CD45 is untouched: its totals hold at 75, 96, 73 and 6 either way. Those four are raw successes under the strict filter rather than unique clusters, which on CD45 run from 3 to 8. The discrepancy therefore inflates the easy target by hundreds of successes and leaves the hard one alone.

**ref1's unique counts are not monotone.** Clusters are recomputed over all successes each round, so a new structure can merge two existing clusters and bring the count down. That happens seven times across five of the eight cells: best-of-n TrkA 44→43 at r14 and 52→50 at r18, beam TrkA 45→44 at r14, fk TrkA 39→37 at r12, mcts TrkA 6→5 at r5 and 10→9 at r9, and best-of-n CD45 5→4 at r17. The paper's curves rise throughout, so a ref1 endpoint and a point on one of those curves are not quite the same kind of quantity.

**The method ranking cannot be resolved from this run.** There is one run per cell and no repeat seeds, so nothing here bounds run-to-run spread and the question cannot be answered from this data. Round-to-round variation in raw successes is large: fk TrkA averages 77 per round with a standard deviation of 32, mcts TrkA 71 ± 28, beam TrkA 102 ± 19, and on CD45 the deviations exceed the means at fk 8 ± 12 and mcts 4 ± 11. That makes TrkA's 44-against-40 gap and the CD45 ordering look fragile, but it is an indication rather than a measurement, since variance between rounds of one run is not variance between runs.

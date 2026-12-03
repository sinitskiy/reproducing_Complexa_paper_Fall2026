# Preparing to superimpose Figures 21 and 22 with ref1's curves

Dec 3, 2026 · Vishak Shashikumar

## What was digitised

Eight curves: the four search methods on the TrkA panel of Figure 21 and on the CD45 panel of Figure 22, read off page 42 of the ICLR proceedings PDF, where Sec. I.6 begins on 41. Each curve gives one value per plotted tick, eight ticks per panel, at 2 to 16 GPU-hours on TrkA and 4 to 32 on CD45. The result is 64 rows in `paper_fig21_22_digitized.csv`, with columns `source, figure, target, method, gpu_h, unique_success`, committed beside this note so the numbers below can be rechecked.

## TrkA at ref1's endpoint

ref1's cells stop at 3.32 GPU-hours, which falls between the paper's first two ticks, so the paper's value at that x is interpolated linearly between its 2-hour and 4-hour points. Nothing here is read off the printed panel by eye.

| Method | paper @ 3.32 | ref1 | ref1 as % of paper |
| --- | --- | --- | --- |
| best-of-N | 53.2 | 51 | 96% |
| beam | 40.9 | 44 | 108% |
| FK | 38.2 | 40 | 105% |
| MCTS | 32.5 | 20 | 62% |

Three of the four land within 8% of the paper at matched compute.

## MCTS is the outlier, and it is the configured-differently cell

MCTS reaches 62% of the paper's interpolated value, against 96 to 108% for the other three. It is also the one cell where ref1 departed from the others' configuration: 2 root samples per round against 4, sized for equal round cost, so it sees fewer distinct binder lengths per GPU-hour. The agreement on three methods and the gap on the fourth therefore point at the same place.

One caution on the arithmetic. The paper's MCTS curve climbs from 16 to 41 between its 2-hour and 4-hour ticks, the steepest leg of any of the four, so its interpolated value moves more with the choice of x than the others do. At 3.0 hours the same interpolation gives 28.5 and ref1 would read 70%. MCTS stays the outlier either way, but the exact percentage should not be quoted as if it were measured.

## CD45 has no overlap

Figure 22's x-axis starts at 4 GPU-hours and ref1's CD45 cells end at 3.32, so the two never share an x and there is nothing to superimpose on that panel. The adjacent comparison is still worth stating: at the paper's first plotted point all four methods sit between 2 and 4 unique successes, while ref1 reaches 3 to 8 slightly before it. That is consistent with the paper and arguably ahead of it, but it rests on reading across a gap in x rather than at a shared one, so it is an observation and not a measurement.

## What a valid overlay still needs

The two y-axes are not counting the same successes. The paper's pLDDT criterion is the complex, while the repo averages binder residues only (`community_models/colabdesign/af/loss.py` lines 41 and 53, filtered through `src/proteinfoundation/result_analysis/binder_analysis_utils.py` line 82). On TrkA that difference is worth 16% to 55% more raw successes before any clustering, so the paper's curve is drawn over a looser success set than ref1's.

Until one side is recomputed under the other's definition, a superimposed plot would show two quantities with the same name and different meanings. Ours is still the cheaper side to move, because ref1 already logs the all-residue count per round in `sens_allres`, but that column is raw successes and not clusters. Redrawing the curve under the paper's definition means re-clustering the larger success set round by round, so it is a Foldseek pass over more structures rather than a column swap.

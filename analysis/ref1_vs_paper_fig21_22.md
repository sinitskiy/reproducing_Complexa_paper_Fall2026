# ref1 vs paper Figures 21 and 22 — why the numbers differ

Nov 18, 2026 · Vishak Shashikumar

## 1. What Figures 21 and 22 measure

Both plot **unique successes against inference-time GPU hours**, one panel per target: Figure 21 covers the paper's 12 easy targets, Figure 22 its 7 hard ones. Source: [Scaling Atomistic Protein Binder Design with Generative Pretraining and Test-Time Compute](https://arxiv.org/html/2603.27950v1) (ICLR 2026), Sec. I.6, Extended Results: Inference-time Search for all Protein Targets, p. 41.

Three things in those captions decide whether any ref1 number may sit beside them:

- successes are measured with **self-generated sequences** — not ProteinMPNN re-design
- the x-axis GPU hours include **both generation and evaluation** time
- the budget runs to **16 GPU-hours for easy targets and 32 for hard ones**

The success criteria are in §3.3 — pLDDT > 90, ipAE < 7.0, binder RMSD < 1.5 Å — and again in Appendix F (p. 24), which sets out the evaluation pipeline and states them as ipAE < 7 Å, complex pLDDT > 0.9 and binder scRMSD < 1.5 Å. A unique success is a cluster count: Appendix F says successes are clustered by Foldseek over the binder structures and the number of clusters reported. The TM-score 0.5 threshold itself is given in §4.1 and Appendix I.10, not in Appendix F.

TrkA and CD45 are in different figures. The paper lists TrkA among its 12 easy targets and CD45 among its 7 hard ones, so TrkA's panel is in Figure 21 and CD45's in Figure 22.

## 2. What ref1 reports

Final unique successes per cell, at the end of each cell's allowance of about 3.35 GPU-hours:

| Target | best-of-n | beam | FK | MCTS |
| --- | --- | --- | --- | --- |
| TrkA | 51 | 44 | 40 | 20 |
| CD45 | 4 | 8 | 6 | 3 |

These are the post-fix counts. The per-round `unique_clusters=` lines in the session log come from an earlier clustering pass in which filename collisions between rounds made Foldseek return one fewer member than inputs; a member-count guard caught it and all eight cells were re-clustered. Any figure taken from those prints is superseded, not merely partial.

ref1's own definitions, from the log: a strict success is ipAE < 7 Å, pLDDT > 0.9, scRMSD < 1.5 Å; unique successes are Foldseek clusters at TM-score 0.5 over the strict successes, clustered on the binder chain alone.

Compute: 26.2936 GPU-hours across 24 runs against a 30-hour ceiling, one run per cell at repo-default search settings with no uncertainty estimate. Cells ended between 3.115 and 3.320 GPU-hours against an allowance of about 3.35 each.

## 3. Where the two measure different things

**Compute, and it dominates everything else.** Each ref1 cell stopped at roughly 3.35 GPU-hours. The paper runs every algorithm to a fixed inference-time budget of 16 GPU-hours on easy targets and 32 on hard ones (Sec. I.6). ref1's endpoint is therefore about a fifth of the easy budget and about a tenth of the hard one — a point near the left edge of a paper curve rather than its right-hand end, and the curves are still rising there. Most of any gap in the counts is this, before anything else is considered.

**The x-axis itself.** ref1 gives one point per cell at the end of its allowance; the paper gives a curve across the whole budget. Even within ref1 the cells did not stop at the same x — 3.115 to 3.320 GPU-hours — so the log's matched-GPU-hour tables, not the end-of-run counts, are the form that supports a comparison.

**What `complex_pLDDT` actually averages.** The repo computes this metric over binder residues only. The paper never says which residues are averaged: §3.3 gives the criterion as pLDDT > 90, and Appendix F names it complex pLDDT — expanded as the complex predicted local distance difference test, calculated for each folded structure, with the bar at 0.9 — and stops there. The natural reading of that text is complex-wide, so anyone re-deriving the filter from it builds a looser one than the code applies. The effect is large: on TrkA, averaging complex-wide would pass 1899 beam-search successes rather than 1522, and 272 best-of-n rather than 175. If the paper's own numbers came from this code path, both sides are binder-only and this is not a ref1-versus-paper difference at all — it is a difference between the paper as written and the paper as implemented. This also closes the question the ref0 manual left open about what that column measures.

**What the GPU-hours count.** The paper's x includes generation and evaluation. ref1's ledger is built from scheduler records, so it includes evaluation only if scoring ran inside the same jobs. Worth confirming; if ref1's hours are generation-only, its points sit even further left than the arithmetic above suggests.

**One run, no spread.** ref1 ran one cell per method-target at repo defaults with no uncertainty estimate. A single draw against a published curve can differ by more than the effect being discussed, and nothing in ref1 bounds that.

**Two caveats from ref1's own log.** The CD45 counts span 3 to 8, and the log calls that cell's ranking fragile — at that size, method order is not a finding. And the curves can dip: clusters are recomputed over all successes each round, so a new structure can merge two existing clusters and lower the count. A cumulative unique count in ref1 is therefore not monotone, which matters when it is set beside a paper curve that rises.

**mcts is not like-for-like.** ref1 gave mcts 2 root samples per round against 4 for the other methods, sized for equal round cost. That asymmetry is inside the mcts numbers and is not a property of the algorithm as the paper ran it.

**What matches, and is therefore not the explanation.** Three things that could have accounted for a gap do not. The thresholds are identical: Appendix F's ipAE < 7 Å, complex pLDDT > 0.9 and binder scRMSD < 1.5 Å is ref1's filter exactly, on the same 0–1 pLDDT scale. The clustering is the same operation — Foldseek over binder structures at TM-score 0.5 — in both. And the sequence category matches: ref1 ran `sequence_types: [self]` with no MPNN re-design, and Figures 21 and 22 are measured on self-generated sequences.

## 4. What survives the comparison

**Shape, not level.** On TrkA, beam-search produced 1,522 raw successes against best-of-n's 175 — nearly nine times as many — and clustering collapses that to 44 unique against 51. The method with far fewer successes ends up with more distinct binders. Diversity does not track success count, and the guided search re-finds the same basin; that is the paper's own reason for plotting unique successes rather than successes, and ref1 reproduces it. This is the one claim here that does not depend on matching the paper's compute.

**CD45 is hard, and ref1 shows it.** All four methods land between 3 and 8 unique successes on CD45, against 20 to 51 on TrkA. CD45 is one of the paper's seven hard targets — a split the paper makes on the performance of all generative methods in its fixed-sample-budget benchmark — and its ablation table (Tab. 7) reports 0 unique successes for CD45 under the full model without search, in all three sequence categories. Search lifting the cell into single digits is the behaviour Figure 22 exists to show. Beam leads there at 8, subject to the fragility caveat above.

**What cannot be set beside the figures.** Any ref1 endpoint count against a figure endpoint: different x, different budget, and on ref1's side a single run. The comparison that can be made is at matched GPU-hours over the stretch both cover, which is roughly the first 3.3 hours of the paper's x-axis. One trap when reading across: Tab. 7's columns run MPNN, MPNN-FI, Self, and its TrkA row reads 25, 20, 16 — so the paper's self-sequence comparator is 16, not the 25 that leads the row.

## 5. Before this is final

One correction to record, and two things still open:

- **The per-round `unique_clusters=` prints are superseded.** They predate the filename-collision fix, and the post-fix re-clustering of all eight cells is the authoritative source. Anything built from those prints — round numbers, interim counts, the apparent absence of beam-search CD45 — should be discarded rather than reconciled against the table in §2.
- **Whether ref1's GPU-hour ledger includes evaluation time**, since the paper's x-axis does.
- **The exact matched-compute point per cell.** Cells ended between 3.115 and 3.320 GPU-hours, so "about 3.35" is the allowance, not a measured common x. Any ratio against the paper's budget inherits that slack.

# ref1 clustering, checked

*subtasks10 · Jiahe Cao · 2026-11-18. Recomputed from the archived ref1 tables with ref1's own
Foldseek binary, CPU-only, no GPU-hours. Scripts and job logs are not in this PR; say the word
and I will add them.*

**All three checks pass.** The Foldseek inputs held the binder chain alone: all 4,208 extracted
structures were re-read from the archive rather than from the run's own audit file, and each
holds one chain matching its sequence in `successes.csv`. The threshold was TM-score 0.5. Every
reported `cum_unique_successes` equals the number of distinct representatives in its
`clusters_final.tsv`, and no cell collapsed to one cluster per structure, which also answers
Finding 1 of `ref1_results_inflation_risk.md`.

**The counts move when the input files are renamed, and that limits what ref1 and ref2 can
claim.** With the structures byte-identical and only their names replaced, TrkA moves by 4 to 6
clusters over four draws: beam-search spans 42–46, fk-steering 40–46. Those two methods are not
separated by this data. best-of-n never falls below 50 and mcts never rises above 20, so the ends
of the ranking hold and the middle does not. Unique successes is the y-axis of the figures we are
reproducing and the number ref2 will be judged on, so the same limit carries into ref2.

**The cause is order dependence, which this project had already ruled out.** `easy-cluster`
defaults to greedy set-cover, which picks representatives in input order, and input order is
file-name order. `protocol/CLUSTERING_PREREGISTRATION.md` §1 throws out leader clustering for
exactly this reason — "a rule that is order-dependent cannot satisfy a protocol whose point is
that a second party can recompute the number" — and §2 registers order-independent connected
components instead. ref1 used the order-dependent default. It also explains why ref1's
`RUN_REPORT.md` §4.2 is wrong that the counts were unchanged after the filename fix: that fix
renamed the inputs (commit 13), and beam-search ended 45 before and 44 after, fk-steering 39 and
40. Only mcts was unchanged.

**The paper pins the threshold and nothing else.** TM-score 0.5 is stated in Appendix I.10 and
ref1 matches it. Coverage and cluster mode are never given for this metric, although Appendix C
prints a full Foldseek command with non-default values for the training-data clustering. Both
unspecified settings move the count further than the 0.4–0.5 threshold ablation the paper itself
ran: on best-of-n TrkA, coverage 0.0/0.5/0.8/0.9 gives 38/36/51/59, and cluster mode 0/1/2 gives
51/43/71. The paper's unique-success numbers cannot be reproduced from the paper.

**For ref2, report a range until the count can be made reproducible.** Switching to
`--cluster-mode 1`, the rule the protocol registers, is necessary but not sufficient: on
best-of-n TrkA it returns 43 under all five namings, but on beam-search TrkA, with 1,522
structures, it still moves between 34 and 38. Widening the prefilter does not settle it either —
`--max-seqs 100000` leaves those five draws unchanged, and adding `-e inf` gives 36 to 39. What
stays order-dependent at that size I have not pinned down. Four namings cost nothing and bracket
the figure.

Smaller: `clusters_final.tsv` is written member-first, the reverse of Foldseek's own output, and
has no header. No ref1 number is affected, but counting column 1 gives successes, not clusters.

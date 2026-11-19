# ref1 clustering, checked

*subtasks10 · Jiahe Cao · 2026-11-19. Recomputed from the archived ref1 tables with ref1's own
Foldseek binary. CPU only, no GPU-hours.*

All three checks pass: Foldseek saw the binder chain alone, the threshold was TM-score 0.5, and
every reported unique-success count matches its cluster file.

The flags are the paper's own. Complexa clusters binders with [`easy-cluster`][1], passing
`--alignment-type 1 --cov-mode 0 --min-seq-id 0.0 --tmscore-threshold 0.5` and nothing else.
ref1 passes the same four, so nothing in ref1 is undocumented.

That command depends on the order the files arrive in, and so does Complexa's own pipeline, not
just ref1. `--cluster-mode` is left at Foldseek's greedy default, which picks representatives in
input order, and Complexa [names each input `1.pdb` through `N.pdb`][2] by its position in
[a list it never sorts][3]. Renaming ref1's structures without touching a coordinate moves TrkA
by 4 to 6 clusters: beam-search 42–46, fk-steering 40–46. Those two methods are not separated by
this data. best-of-n stays at 50 or above and mcts at 20 or below, so the ends of the ranking
hold.

`--cluster-mode 1`, the order-independent alternative, does not fix it: fk-steering then spans 31
to 41, wider still. The spread is as large as the gap between two of the four methods, so report
a range over four namings. It costs nothing.

Smaller: the cluster file is written member-first, the reverse of Foldseek's output, and has no
header, so counting column 1 gives successes rather than clusters.

[1]: https://github.com/NVIDIA-BioNeMo/Proteina-Complexa/blob/618a5a0b34a5b038e8c124315f395273d71537ff/src/proteinfoundation/metrics/diversity.py#L112-L127
[2]: https://github.com/NVIDIA-BioNeMo/Proteina-Complexa/blob/618a5a0b34a5b038e8c124315f395273d71537ff/src/proteinfoundation/metrics/diversity.py#L74
[3]: https://github.com/NVIDIA-BioNeMo/Proteina-Complexa/blob/618a5a0b34a5b038e8c124315f395273d71537ff/src/proteinfoundation/result_analysis/compute_diversity.py#L255

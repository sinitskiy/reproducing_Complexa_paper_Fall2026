# Representative refolded complexes for visualisation, Takeda ref2

Jiahe Cao, 2026-12-06. For Kevar Griffin, subtask 6. The 100 structures are in
`ref2_representative_structures_100.tsv`.

How they were chosen. `cluster_cell.py` hands Foldseek the binder chains and reads
`<out>_cluster.tsv`, whose first column is the cluster representative; `cluster_and_record.py`
stores `members` with that representative first, so the representative of a draw-0 `cluster`
record is `members[0]`. The file listed for it is the `afpdb=` path in that design's `score`
record: the AF2 refold the score was computed on, target chain and binder chain in one file.
The same record carries `ipae_angstrom`, an inter-chain quantity, which exists only for a complex.

Sampling: two clusters per cell drawn with `random.Random(20261206)`, then 11 more from the rest.
That gives 100 over 46 cells, 13 targets and all four methods (best-of-N 27, FKS 26, MCTS 24,
beam search 23). Out of scope: the 5 cells with no success, the superseded first attempt
`bbf_14.best_of_n`, and `drivertest.trka.best_of_n`.

Checks. The draw-0 cluster count recounted from the event records equals `unique_draw0` in
`reports/final/per_cell.csv` for all 51 cells, 2,071 clusters in all. `scratch_list_of_all_files.txt`
stopped growing at 03:25 EST with 843,316 lines, and all 100 of these paths are in it. It also
lists 118,576 files ending `_self_seq_0_model1.pdb`, one per scored design, and a
`work/cluster_wd_<job>/<cell>/draw0_out/res_cluster.tsv` for 47 cells, which are the 46 cells here
plus the superseded `bbf_14.best_of_n`. Column 1 of each of those files is the same representative,
for anyone who can read `/scratch/a.sinitskiy/`. I cannot.

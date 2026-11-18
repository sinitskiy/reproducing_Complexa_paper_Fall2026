# ref1 clustering, checked

*subtasks10 · Jiahe Cao · 2026-11-17. Checked against the shared ref1 archive on Explorer, using
ref1's own Foldseek binary. Every number below was recomputed from the archived tables and from
five CPU-only Slurm jobs, which cost no GPU-hours. The scripts and job output are not copied in
here; say the word and I will add them to the repo.*

**All three things asked for hold.** The inputs held the binder chain alone, TM-score 0.5 was the
threshold used, and every reported count follows from its cluster file.

**Two things are worth fixing before ref2.** The cluster file is written with its two columns
swapped, so the obvious way to count it gives the wrong answer. And the count changes when the
input files are renamed — by up to 6 clusters on TrkA, which is as large as the gaps between the
methods.

## 1. Binder chain alone — yes

I re-read all 4,208 extracted structures myself rather than trusting the run's own
`binder_only_audit.csv`, because the code that extracted the chain also wrote that audit.

Every file holds one chain, no ligands, no second model. Every residue count and sequence matches
the evaluated sequence in `successes.csv`. No two files are byte-identical. The file count per cell
equals `cum_successes_clustered` exactly.

`cluster_cell.py` finds the binder by matching the evaluated sequence against each chain in the
complex, and stops with an error if the match is not unique. It does not assume a chain letter.

## 2. TM-score 0.5 — yes

`cluster_cell.py` runs:

```
foldseek easy-cluster <in> <out> <tmp> --alignment-type 1 --cov-mode 0 \
         --min-seq-id 0.0 --tmscore-threshold 0.5
```

That is TM-align mode at 0.5, as `PROJECT.md` asks. ref0 had no TM-score threshold at all.

Re-running it reproduces the reported count every time: eight cells, three runs at the default
thread count and two at `--threads 1`, same count and same representatives in each.

## 3. The counts follow from the cluster files — yes

For all eight cells the reported `cum_unique_successes` equals the number of distinct values in
column 2 of `clusters_final.tsv`, and the row count equals the number of structures clustered.

No cell reports a unique-success count equal to its number of designs or its number of successes,
so the clustering did not silently collapse into one-cluster-per-file anywhere. (This answers the
check in `ref1_results_inflation_risk.md` Finding 1.)

## Problem 1 — the cluster file has its columns swapped

Column 1 is the member and column 2 is the representative. Foldseek's own `*_cluster.tsv` and
ref0's `fsclust_cluster.tsv` are the other way round, and there is no header line.

Last week's ref0 how-to counts clusters with `cut -f1 | sort -u | wc -l`. Run on ref1 that returns
the number of successes, not the number of clusters — 1,522 instead of 44 on TrkA beam-search — and
it does so in all eight cells, because distinct members equal the row count by construction.

A header line fixes it.

## Problem 2 — the count moves when the files are renamed

`cluster_cell.py` copies the successes into a working directory, names them `r{round}__{name}`, and
clusters that directory. I kept the files byte-identical and replaced the names with random labels,
four times per cell:

| cell | structures | reported | four random namings |
|---|---|---|---|
| best-of-n TrkA | 175 | 51 | 50, 55, 55, 55 |
| fk-steering TrkA | 1,067 | 40 | 43, 46, 45, 45 |
| beam-search TrkA | 1,522 | 44 | 46, 45, 42, 44 |
| fk-steering CD45 | 96 | 6 | 5, 5, 6, 6 |
| beam-search CD45 | 75 | 8 | 8, 7, 8, 8 |
| mcts CD45 | 73 | 3 | 3, 3, 3, 3 |
| best-of-n CD45 | 6 | 4 | 4, 4, 4, 4 |

A hash of the staged contents is printed per cell and is the same across all five namings, so the
structures really are identical. The count is stable given the same names, which is why the repeats
in section 2 agree. It is not stable across names that carry no information.

**What this costs.** `RUN_REPORT.md` §1 says "TrkA differences of a few clusters (e.g. beam 44 vs
fk 40) are within what I would expect from run-to-run variation, but I did not measure variation."
Measured: beam-search spans 42–46 and fk-steering 40–46. Those two are not separated. best-of-n
stays above both in every draw, 50 at its lowest against 46 at their highest, and mcts stays far
below. So the ranking holds at the ends and not in the middle.

## Two settings `PROJECT.md` does not name, and both change the answer

**Coverage.** `easy-cluster` applies `-c 0.8` unless told otherwise. Passing `-c` explicitly
reproduces the reported count only at 0.8. `PROJECT.md` says nothing about coverage.

| cell | c = 0.0 | 0.5 | 0.8 (what ran) | 0.9 |
|---|---|---|---|---|
| best-of-n TrkA | 38 | 36 | **51** | 59 |
| beam-search TrkA | 31 | 34 | **44** | 58 |
| fk-steering TrkA | 29 | 28 | **40** | 55 |
| mcts TrkA | 13 | 14 | **20** | 24 |

The four-way TrkA ordering survives at all four values. The magnitudes do not: each TrkA cell loses
a quarter to a third of its count at zero coverage.

**How the groups are formed.** A threshold is not a rule for turning pairwise similarity into
groups, and Foldseek offers three. Same structures, same `--tmscore-threshold 0.5`, best-of-n TrkA:
greedy set-cover (the default, and what ran) 51, connected components 43, CDHIT-style 71.
`CLUSTERING_PREREGISTRATION.md` §2 registers connected components; the run used greedy. On TrkA
those are not close.

## Three smaller things

`RUN_REPORT.md` §4.2 says the cells were re-clustered after the filename fix and that
"beam/fk/mcts counts were unchanged". Only mcts was. With identical inputs at every round, jobs
11867790 and 11868161 differ in 6 of beam-search's 15 rounds, ending 45 against 44, and in 5 of
fk-steering's 14, ending 39 against 40. The committed numbers are the later ones; the sentence is
what is wrong. The cause is problem 2: the run's own commit 13 reads "round-prefixed foldseek input
names (bare names collided across rounds for best-of-n)", so that fix renamed the inputs.

`clusters_final.tsv` is written only for the last round and `_fs_work` is deleted, so no
intermediate point of any curve can be checked from the archive.

The "raw strict successes" column counts exact duplicates and the clustering input does not —
1,081 against 1,067 for fk-steering TrkA, 1,222 against 1,194 for mcts TrkA. The two columns have
different denominators.

Separately, `--min-seq-id 0.0` switches off the sequence-identity link that
`CLUSTERING_PREREGISTRATION.md` also registers. That one costs little: identical sequences sit in
different clusters in exactly one place, TrkA beam-search, 44 → 43.

## For ref2

Write the cluster file as `representative<TAB>member`, with a header, and keep it for every round.

Put the two unnamed settings into `PROJECT.md`: the coverage, and which rule turns the threshold
into groups — Foldseek's greedy clustering, or the connected components that
`CLUSTERING_PREREGISTRATION.md` registers.

Whichever is chosen, report a range rather than a single number. Four namings cost nothing and
bracket the figure. At this resolution TrkA beam-search and fk-steering cannot be told apart, and
saying so is cheaper than defending 44 against 40.

# The pairwise TM-score matrix behind every unique-success count

*Jiahe Cao, 2026-10-31. Job 11512807, partition `short`, one second of CPU and zero GPU
time. Script `tools/archive_tm_matrix.py`, data
`runs/2026-10-14-baselines/analysis/tm_matrix/`.*

## The gap this closes

`analysis/Analysis_of_AI_results.md`, open item 2:

> Pairwise TM-score matrix not archived. Required for independent recomputation of
> unique-success counts by a second party.

`analysis/score_and_cluster.py` computes every pair, uses each one once to decide a union,
and discards it. Only the cluster list survives. A reader who wants to check a published
unique count has to re-run TM-align themselves, which is the thing an independent check is
supposed not to depend on.

Every pair is now written out, below the threshold as well as above it. The ones that did
not link are the ones that show how close the rule came to a different answer, and a list of
links cannot show them.

## It reproduces every published count

The script reproduces `score_and_cluster.py`'s own selection and union-find rather than
re-implementing the rule, then checks the clusters it derives against the
`unique_successes.csv` already in this repository. A matrix that disagrees with the number
it supports would be worse than none, so disagreement is an error in the script, not a note.

| category | rows | passing | structures | pairs | linked | derived | published |
|---|---|---|---|---|---|---|---|
| TrkA/boltzdesign1/mpnn | 128 | 22 | 7 | 21 | 5 | 3 | 3 |
| TrkA/boltzdesign1/self | 16 | 4 | 4 | 6 | 4 | 1 | 1 |
| IFNAR2/boltzdesign1/mpnn | 120 | 29 | 6 | 15 | 4 | 2 | 2 |
| IFNAR2/boltzdesign1/self | 16 | 5 | 5 | 10 | 3 | 2 | 2 |
| the other six | — | 0 | 0 | 0 | 0 | 0 | 0 |

All ten agree. 52 pairs in total.

**Passing sequences are not passing structures, and the gap is large.** TrkA's 22 passing
sequences sit on 7 distinct structures, IFNAR2's 29 on 6, because ProteinMPNN redesigns each
structure eight times and several redesigns of one backbone can pass together. The collapse
rule operates on the 7 and the 6. Anyone reading 22 as the input to a 3 is off by a factor
of three before clustering is even reached.

## IFNAR2's count of 2 turns on 0.0004

The value of archiving the full matrix rather than the links is visible immediately.

In `IFNAR2/boltzdesign1/mpnn`, design_07 is the lone singleton that makes the count 2 rather
than 1. Its closest neighbour is design_05, at **TM-score 0.4996** against a threshold of
0.5000. Four ten-thousandths.

    IFNAR2/boltzdesign1/mpnn  design_05  design_10  0.5025  linked
    IFNAR2/boltzdesign1/mpnn  design_05  design_07  0.4996  NOT linked

The same pair decides `IFNAR2/boltzdesign1/self`. So IFNAR2's unique-success count of 2 is
one rounding of a structural alignment away from being 1, and nothing in
`unique_successes.csv` says so.

TrkA is less tight but not comfortable: its nearest non-link is design_01–design_12 at
0.4640, so its count of 3 has 0.036 of margin.

**This is not an error in the count.** The threshold is pre-registered in
`CLUSTERING_PREREGISTRATION.md` and 0.4996 is below it; applying the rule as written is
correct. It is a statement about how much weight a count of 2 can carry, and it belongs
beside the count rather than being discoverable only by rerunning the clustering.

## What is not covered

The three week-6 search arms. Their scored outputs are no longer on `/scratch` — no
`af2_mpnn` or `af2_self` directory survives outside `complexa_week5/scored` — so their
matrices cannot be archived without rescoring, and rescoring needs GPU time. Open item 2 is
therefore closed for the baselines and still open for the search arms, which is a narrower
statement than the item makes and should replace it rather than tick it.

Two further limits, both inherited from `score_and_cluster.py` and already stated there:
the sequence-identity arm of the registered OR is not applied, since it needs the designed
sequences and not coordinates, so these counts remain upper bounds; and TM-align compares
first chains only, which is the binder by the chain-order invariant that
`score_and_cluster.py` documents and measured.

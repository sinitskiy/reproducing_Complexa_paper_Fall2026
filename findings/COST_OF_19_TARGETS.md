# What 19 targets actually costs, from measurement rather than estimate

*subtasks7 §3.1 · Jiahe Cao · 2026-10-27*

**19 targets at five methods costs 67 GPU-hours clean, 94 at the retry rate this project has
actually run at. The standing ceiling is 30.** So the widening needs roughly 70–100 GPU-hours, not
the 300 that "ten times more" in the week-6 list would buy, and not the three-to-five-fold figure a
naive per-run division suggests.

## Why this supersedes the estimate it was ruled out on

`runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md` §13 states that the per-target cost weights for
the 16 targets beyond TrkA, IFNAR2 and VEGFA "come from a power law fitted to the operator's own
three estimates (p = 2.2114)... not from measurement", and that those three anchors are themselves
stated in `PROJECT.md` to be estimates. The same report's §13 adds that the widening "was ruled out
on cost weights that the run later showed overestimate large-target cost" and "I did not re-derive
it after the measurements came in."

This is that re-derivation. It uses the per-pair charged and plotted GPU-hours in `RESULTS.md`,
which are measured from `sacct`.

## The measurement

| target | tier | kept output | charged in full |
|---|---|---|---|
| TrkA | easy | 2.898 | 7.101 |
| IFNAR2 | easy | 4.149 | 4.149 |
| VEGFA | hard | 3.538 | 3.538 |
| **total** | | **10.585** | **14.788** |

Both columns reconcile with `RUN_REPORT.md` §10 to three decimal places: it reports 10.5853 bought
output that was kept, 14.7886 for the experiment including every attempt, and 4.2033 discarded —
all of the discard on TrkA retries. Summing the per-pair rows independently gives 10.585, 14.788
and 4.203.

## The finding that changes the answer

**Difficulty tier and GPU cost are, on this evidence, unrelated.** The two easy targets average
3.523 GPU-hours of kept output; the one hard target costs 3.538. A 0.4% difference.

The power law the widening was ruled out on assumes the opposite — that cost climbs steeply with
target size and difficulty, enough that sixteen more targets become unaffordable. The measurement
does not support it. The hard target was the second cheapest of the three, and the most expensive
one was easy, almost entirely because of retries rather than the target.

Caveat the arithmetic rests on: n = 1 for `hard`. VEGFA is the only hard target in the run, so
"difficulty does not drive cost" is a single observation, the same limitation `RUN_REPORT.md` §13
flags for the scientific conclusion drawn from the same target.

## The extrapolation

The brief's target table holds 19 rows, 14 `easy` and 5 `hard`, with no `medium` tier
(`RUN_REPORT.md` §6a, which also notes the missing tier as an inconsistency).

```
clean   : 14 x 3.523 + 5 x 3.538  =  67.0 GPU-h
at this project's realised retry rate (14.788 / 10.585 = 1.397):
          67.0 x 1.397            =  93.6 GPU-h
ceiling                           =  30.0 GPU-h
                                     -> short by 2.2x to 3.1x
```

Fixed model-load and JAX compile is paid once per pair, so it is already inside these per-pair
figures and scales with them: 95 pairs instead of 15, as `RUN_REPORT.md` §13 notes. Batching pairs
behind one model load would cut it, and is the obvious place to look before asking for more
allocation. The environment build ran on CPU partitions at zero GPU-hours (§10) and is not in any
of these numbers.

## What to do with this

1. The ask is 70–100 GPU-hours, which is a different conversation from 300. Worth putting that
   number to the professor rather than the ratio.
2. Before asking, check whether per-pair fixed cost can be amortised. At 95 pairs it is paid 95
   times, and nothing in the current scripts shares a model load between pairs.
3. The 19-target instruction is still not well defined — `targets_dict.yaml` holds 44 entries
   against the brief's 19 rows, with seven ambiguous mappings and two outright range conflicts
   (`RUN_REPORT.md` §6a). That has to be settled before a run, not during one, and it was resolved
   for the Oct 25 run by operator fiat rather than by evidence.

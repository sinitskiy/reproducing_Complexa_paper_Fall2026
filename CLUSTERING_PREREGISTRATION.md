# Duplicate-collapse rule, registered

Subtask 2.1, Jiahe Cao, 2026-10-11. Satisfies the cutoff `EVALUATION_PROTOCOL.md` §3.6 requires.

**Status note, stated first because it changes what this document can claim.** §3.6 asks for a
*pre*-registered cutoff. This one is being written after the week-4 numbers exist, so for weeks 3
and 4 it is a **retroactive registration**: a rule that is now fixed, cited and checkable, but not
one that was committed before the outcomes were seen. For week 5 onward it is a genuine
pre-registration. The distinction matters and should not be smoothed over in any report that
cites this file.

---

## 1. What is being replaced

Three incompatible rules are in this repository:

| rule | where it appears | kept? |
|---|---|---|
| leader clustering at 1 Å Kabsch-aligned RMSD | week-3 scripts | no |
| single linkage at TM-score 0.6 | week-3/4 scripts | no |
| single linkage at TM-score 0.5 | the 2026-10-07 run's clustering script | yes, with a source |

**Leader clustering is excluded on reproducibility grounds, before any question of threshold.**
It assigns each structure to the first cluster centre within tolerance, so its output depends on
the order the structures are fed in. Two people running it on the same files in a different order
get different cluster counts. Whatever its merits, a rule that is order-dependent cannot satisfy
a protocol whose point is that a second party can recompute the number.

Single linkage is order-independent: the partition is a property of the distance matrix alone.
That narrows the choice to the threshold.

## 2. The registered rule

A set of screen-level successes is collapsed as follows, on the **binder chain only**:

1. **Structural similarity.** TM-score, binder-vs-binder, normalised by the shorter chain.
   Two designs are linked if **TM-score ≥ 0.5**.
2. **Sequence identity.** Global pairwise identity over the binder sequence. Two designs are
   linked if **identity ≥ 0.90**.
3. **Combination.** Designs are linked if **either** condition holds, and clusters are the
   connected components under single linkage over that combined graph.
4. **Reported quantity.** Number of clusters = unique screen-level successes. Alongside it,
   report the **cluster-size distribution**, as §3.6 also requires.

Step 3 is an OR rather than an AND because each condition catches a different way the same design
reappears. ProteinMPNN emits eight sequences per backbone, which are near-identical structurally
and need not be similar in sequence; a search that revisits a sequence region produces the mirror
case. An AND would count both families of duplicate as distinct and reward exactly the mode
collapse §3.6 exists to penalise.

### Why 0.5

Xu and Zhang (2010) compared 6,684 non-homologous single-domain PDB structures all-against-all and
characterised the TM-score distribution of unrelated pairs. A TM-score of 0.5 corresponds to a
P-value of 5.5 × 10⁻⁷, so about 1.8 million random pairs would be needed to reach it by chance,
and the probability that two structures share a fold rises sharply across that value. Pairs above
0.5 are mostly same-fold; pairs below are mostly not.

That is the external source the previous threshold comment said it did not have. The script's own
note read:

```python
TM_THRESHOLD = 0.5  # source: chosen by me; conventional TM-score cut for "same fold". No external source.
```

The value was right and the justification was missing. This file supplies it.

**On not choosing 0.6.** The week-4 sensitivity check found that moving from 0.5 to 0.6 could
plausibly put beam search first on all three targets, reversing Q6. Choosing a threshold that
changes a conclusion, after seeing which way it changes it, is the failure mode pre-registration
exists to prevent. 0.5 is kept because it is the value with a published basis, and that basis is
independent of anything in this project. If someone wants 0.6, the case has to be made on the
structural-biology merits and registered before the next run, not after.

### Sequence identity at 0.90

This one has no comparable literature anchor and is registered as a judgement call, in the form R1
asks for: **source: chosen by me, no external source.** 0.90 is set high deliberately. The
structural condition is doing the main work; the sequence condition exists to catch designs on
distinct backbones that are nonetheless the same molecule by sequence. A low identity cutoff
would start merging genuinely different designs that happen to share composition.

## 3. What this can and cannot do to the week-4 numbers

It cannot recompute them. The clustering script writes `unique_successes_tmalign.csv`, and that
file is not in the repository; neither is any structure, the full-run folder containing zero PDB
files. The cluster membership table and the coordinates the clustering consumed are both absent,
so the unique-success figures can only be read from the precomputed column in
`curve_points_corrected.csv`. Nobody reading this repository can derive them independently,
including the operator who produced them. Subtask 2.2 exists so that this stops being true from
week 5 on.

What can still be said is a bound, since the 2026-10-07 run already used TM-score 0.5. Under the
registered rule the structural condition is unchanged, and adding the sequence condition as an OR
can only **merge** more designs. So:

> Every week-4 unique-success count is an **upper bound** on the count under the registered rule.

That direction is enough to settle the three `+` scores from the week-4 table:

- **Q2 survives.** The claim is that cumulative unique successes keep rising with cumulative
  GPU-hours. A cumulative count cannot fall, and merging more designs cannot turn a rising curve
  into a flat one in the region where new clusters were still appearing.
- **Q3 survives.** The claim is an order-of-magnitude yield gap between VEGFA and IFNAR2. Pooled
  over the self category, VEGFA has 23 raw successes against IFNAR2's 132. Since unique ≤ raw,
  VEGFA caps at 23 whatever the rule, and the gap is a property of how many designs passed the
  thresholds at all.
- **Q10 survives.** It asks only whether the model's own sequences can succeed without ProteinMPNN
  redesign. That is an existence claim about scored sequences; clustering plays no part in it.

Q6 was already downgraded to partial in week 4 and stays there. Nothing in this registration
rescues it, because the redundancy spread that made it fragile is unchanged: beam search is 31.5×
redundant in the ProteinMPNN category against 7.4× for refinement, and a rule that merges more
designs cuts hardest where redundancy is highest.

## 4. What the next run has to produce for this to be checkable

Listed here, required by 2.2, enforced as R8:

- `unique_successes.csv` — one row per cluster, with its member design IDs
- the folded structures the clustering consumed, as PDB or mmCIF, under the run folder
- the pairwise TM-score matrix, or the command and version that regenerates it
- the TM-align (or equivalent) binary version string

With those four, a second party can rerun step 1–4 above and get the same number or find the
discrepancy. Without them, "unique successes" is a figure that has to be taken on trust, which is
the condition this project has been in for three weeks.

---

## Reference

Xu, J., & Zhang, Y. (2010). How significant is a protein structure similarity with TM-score = 0.5?
*Bioinformatics, 26*(7), 889–895. https://doi.org/10.1093/bioinformatics/btq066

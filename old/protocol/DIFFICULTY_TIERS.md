# Difficulty tiers: the three taxonomies side by side, and where they disagree

*Jiahe Cao, 2026-10-30. Input for `subtasks8.md` §1.2, which claims re-deriving the table against
the paper. This file does not do that — it has no access to the paper — it establishes what the
repository itself already contradicts, so whoever opens the paper knows which rows to check first.*

## Why this is upstream of §1.2

`EVALUATION_PROTOCOL.md` §2.4 sets `B_max` per stratum and §5 requires the stratum assignment to
ship with the protocol. Neither exists: there is no numeric `B_max` and no assignment table
anywhere in the repository, confirmed by `docs/COMPUTE_ACCOUNTING.md` §5 and again by
`runs/2026-10-14-baselines/README.md` §Budget. §2.4 also requires `B_max` to be identical across
arms *within a stratum*, which cannot be checked while three taxonomies are in circulation with
nothing mapping between them.

So fixing the table is not cosmetic. Every tiered conclusion in the project reads off it, and so
does any future budget split.

## The three taxonomies

| | Where it is defined | Granularity | Assigned to targets? |
|---|---|---|---|
| **Stratum A / B / C** | `EVALUATION_PROTOCOL.md` §5 | 3 levels, defined by target properties | **No.** Defined, never applied |
| **easy / medium / hard** | the briefs themselves — `briefs/Complete_run_AGENTS.md` lines 153–155 and the week-6 `PROJECT.md` §Targets | 3 levels | The 3 targets those briefs scope |
| **easy / hard** | `PROJECT.md` §Targets (`complexa-v4` onward) | 2 levels | All 19 |
| **12 easy / 7 hard** | Didi et al. Figure 7, as reported in the group channel | 2 levels | 19, but the per-target assignment is not in this repository |

## Disagreement 1 — `PROJECT.md` is 14/5, the paper is reported as 12/7

Counted from the table in `PROJECT.md` §Targets:

- **easy, 14:** BBF-14, Betv1, CbAgo (PAZ), Claudin1, CrSAS6, Derf21, Derf7, IFNAR2, PD-1, BHRF1,
  IL7RA, Insulin, PD-L1, TrkA
- **hard, 5:** CD45, HER2-AAV, SpCas9, SARS-CoV-2 RBD, VEGFA

If the paper is 12/7, then **at least two targets `PROJECT.md` calls easy are hard in the paper.**
That is the minimum; it could be more if any of the five also move the other way.

## Disagreement 2 — IFNAR2 was `medium`, and is now `easy`

This is the row behind the question asked in the group channel: where the medium targets came from.

**They came from the briefs, and the brief that used them said in terms that they were not a
published classification.** Week-6 `PROJECT.md` §Targets, from the archived run workspace:

> ### Three targets, one per difficulty tier
>
> Run all five search categories on each. **The tiering is the operator's, chosen to span
> difficulty and to exercise the multi-chain path; it is not a published classification.**
>
> | easy | TrkA | medium | IFNAR2 | hard | VEGFA |

`briefs/Complete_run_AGENTS.md` lines 153–155, which the week-4 run used, carries the same three
rows with the same labels. `runs/2026-10-07-opus5/.../run_manifest.json` then records
`"targets": ["TrkA (easy)", "IFNAR2 (medium)", "VEGFA (hard)"]` — the run copied the brief, it did
not invent a tier.

From `complexa-v4` onward the table is the 19-target one with two tiers, and **IFNAR2 moved from
`medium` to `easy`**. The Oct 25 run reads it that way: "two `easy` (TrkA, IFNAR2) and one `hard`"
(`RUN_REPORT.md` §near allocation). So `medium` is not a stray label anyone needs to chase — it
belonged to a three-target scoping that the brief itself flagged as the operator's own, and the
current table replaced it.

**What this costs: one conclusion changes sign depending on which version is used.**
`findings/COST_OF_19_TARGETS.md` reports two `easy` targets averaging 3.523 GPU-h of kept output
against one `hard` at 3.538, a 0.4% difference, and concludes difficulty does not drive cost. Under
the earlier labels the same three measurements read easy 2.898, **medium 4.149**, hard 3.538 —
not flat, and not monotonic either, with the middle tier the most expensive.

Both readings refute the power law the 19-target widening was ruled out on, which assumes cost
climbs steeply with difficulty. But the specific sentence "two easy average 3.523 against one hard
at 3.538" only holds under `complexa-v4`'s labels, and it should carry that version.

## Disagreement 3 — two targets the protocol's own definition names as hard are `easy` in the brief

`EVALUATION_PROTOCOL.md` §5 defines the hardest stratum by naming categories:

> **Stratum C (hard by construction):** minimal exposed surface (e.g. a tight-junction membrane
> protein's short extracellular loops), heavy glycosylation, very large multi-domain targets,
> small flexible disulfide-rich hormones.

Two of the four named categories match targets `PROJECT.md` lists as `easy`:

| Target | `PROJECT.md` tier | The §5 category it matches | Basis |
|---|---|---|---|
| **Claudin1** | easy | "a tight-junction membrane protein's short extracellular loops" | Claudins are the defining tight-junction family; §5's example is this protein class by name |
| **Insulin** | easy | "small flexible disulfide-rich hormones" | Insulin is the textbook instance of that category |

These two are the strongest candidates for the two rows that have to move if the paper is 12/7.
Stated as a prediction before anyone opens the paper, so it is checkable rather than fitted
afterwards: **if exactly two targets move from easy to hard, Claudin1 and Insulin are the two.**

Noted as a weaker signal, not a prediction: SpCas9 is already `hard` and matches "very large
multi-domain targets", which is consistent with the §5 definition being the one the paper used.

## A Stratum A/B/C proposal, limited to what is derivable here

Only the rows §5 names a category for are assigned. Everything else is left blank on purpose —
assigning it needs a structural-biology judgement about epitope shape and precedent, which is not
available from the brief's table and is not mine to invent.

| Target | `PROJECT.md` | Proposed stratum | Why, or why blank |
|---|---|---|---|
| Claudin1 | easy | **C** | §5 names this protein class |
| Insulin | easy | **C** | §5 names this category |
| SpCas9 | hard | **C** | "very large multi-domain"; two segments, A96-174 + A306-446 |
| VEGFA | hard | **C** | Two chains, V14-107 and W14-107, a disulfide-linked antiparallel homodimer — the feature that also broke AlphaDesign's single-chain assumption |
| SARS-CoV-2 RBD | hard | **C**, provisionally | Heavily glycosylated in context; whether the construct carries glycans here is not stated in the brief |
| CD45 | hard | — | Cannot assign: the brief's residue field reads `A1 (d1 domain)` with no range, and the upstream repository declares `A1-88`. The row is not well enough specified to tier |
| HER2-AAV | hard | — | Cannot assign until the construct is settled: the brief says `C23-268`, the real two-segment construct is `C23-101,C111-268`, and residues 102–110 are genuinely absent from 1N8Z |
| the other 12 | easy | — | Needs epitope-shape and precedent judgement; not derivable from the brief's table |

## What has to happen, in order

1. **Pick one taxonomy.** Two tiers or three, and whether `medium` exists. Everything else waits on
   this, including whether the week-4 labels can be carried forward at all.
2. **Assign all 19 against the paper** (`subtasks8.md` §1.2). The three rows above with a stated
   basis are the cheapest to check first.
3. **Settle the two under-specified rows**, CD45's domain range and HER2-AAV's construct. Both are
   documented in `findings/AGENTIC_RUN_ANATOMY.md` Part 4, items 4 and 6, and both are brief-level
   defects rather than run-level ones.
4. **Then set `B_max` per stratum**, which is what §2.4 has been waiting on since week 4. A proposal
   that does not depend on the taxonomy being settled is in `b-max-proposal.md`.
5. **Re-check every tiered conclusion.** `findings/REPRODUCTION_STATUS.md` marks the affected rows
   with †, and `findings/COST_OF_19_TARGETS.md`'s "difficulty does not drive cost" is the one most
   exposed: it rests on a single hard target, and if the tiers move, it may rest on a target that is
   no longer in that tier.

## Sources

`PROJECT.md` §Targets (the 19-row table, read 2026-10-30);
`EVALUATION_PROTOCOL.md` §2.4, §5;
`runs/2026-10-07-opus5/01-agentic-full-run/run_manifest.json` (`scope_this_cycle.targets`);
`docs/COMPUTE_ACCOUNTING.md` §5;
`runs/2026-10-14-baselines/README.md` §Budget;
`findings/AGENTIC_RUN_ANATOMY.md` Part 4 items 4 and 6.

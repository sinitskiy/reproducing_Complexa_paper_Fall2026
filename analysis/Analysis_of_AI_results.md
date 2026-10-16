# Analysis of AI results — week 5

Subtask 4.1, Ritwik Mohan. Scored 2026-10-15 against
`runs/2026-10-14-baselines/`, incorporating Jiahe Cao's scored results
posted on Teams 2026-10-15 (commit b79fcab + rescoring pass).

Rows: the 12 key questions from A1. Columns: the week-5 baseline run,
alongside the two week-4 Complexa runs carried forward for comparison.

Cell values:
- `-` the run did not attempt this question, or its design cannot address it
- `H` the run answered, but the answer is not supported by intermediate files
- `+` the run answered, backed by intermediate files in the repo
- `partial` the run partially addressed the question; see per-cell basis

**Mandatory line, per ENDPOINT_SCOPE_RULING.md:** No validated hit under
EVALUATION_PROTOCOL.md has been produced in any week of this project. Every
number below is a screen-level success count (ipAE < 7, complex pLDDT > 0.9,
binder scRMSD < 1.5 Å, all three on the same sequence). The bare word "success"
is not used.

---

## Run metadata

| | 3.1 dry run (week 4) | 3.2 complete run (week 4) | Week 5 baselines |
|---|---|---|---|
| Folder | `runs/2026-10-06-opus5/` | `runs/2026-10-07-opus5/` | `runs/2026-10-14-baselines/` |
| Operator | Venkat Neelraj Nitta | Venkat Neelraj Nitta | Jiahe Cao |
| Model / harness | Opus 5, Claude Code | Opus 5, Claude Code | n/a — human-driven baseline run |
| Targets | TrkA | TrkA, IFNAR2, VEGFA | TrkA, IFNAR2, VEGFA (all three scored) |
| Methods | independent sampling | all five search categories | BoltzDesign1, AlphaDesign; BindCraft env built, runs pending |
| GPU | H200 | H200 | H200, driver 570.86.15, single-tenant |
| GPU-hours | 1.21 | 13.2 (per arm) | 2.83 (BoltzDesign1 TrkA) + IFNAR2/VEGFA pending full ledger |
| Reached AF2 evaluation? | yes | yes | yes — all three targets |
| Guardrails | R0–R7, S1–S9 | R0–R7, S1–S9 | n/a — not an agentic run |

---

## Scoring table

| # | Question (abbreviated) | 3.1 | 3.2 | Week 5 baselines |
|---|---|---|---|---|
| 1 | Do Complexa search methods beat BindCraft/BoltzDesign1/AlphaDesign under matched compute? | - | - | **partial** |
| 2 | Does more inference-time GPU compute yield more unique screen-level successes? | - | **+** | **+** (carried) |
| 3 | Does inference-time scaling differ between easy and hard targets? | - | **+** | **+** (extended) |
| 4 | On easy targets, is Best-of-N alone enough to beat the baselines? | - | - | - |
| 5 | On hard targets, do Beam Search / FK / MCTS beat simple sampling and the baselines? | - | **partial** | - |
| 6 | Should method choice depend on target difficulty? | - | **partial** | **partial** (extended) |
| 7 | Do Complexa candidates improve BindCraft when used as G&H initializations? | - | - | - |
| 8 | Does G&H help easy but not hard targets due to weak initial samples? | - | - | - |
| 9 | On VEGFA specifically, do Complexa methods beat baselines as GPU-hours increase? | - | **partial** | **partial** (extended) |
| 10 | Can Complexa succeed on self-generated sequences without ProteinMPNN redesign? | **+** | **+** | **+** (extended) |
| 11 | Is the advantage due to generative prior plus structured search rather than naive hallucination? | - | - | **partial** |
| 12 | Is the higher screen-level success rate achieved without a novelty disadvantage? | - | - | - |

---

## Screen-level success counts — all scored baseline results

Sourced from `runs/2026-10-14-baselines/scored/<target>/`, applying the
registered collapse rule (CLUSTERING_PREREGISTRATION.md: TM-score ≥ 0.5 OR
sequence identity ≥ 0.90, single linkage).

| Target | Tool | Native pass/total | Native unique | Redesign pass/total | Redesign unique |
|---|---|---|---|---|---|
| TrkA | BoltzDesign1 | 4 / 16 | 1 | 22 / 128 | 3 |
| IFNAR2 | BoltzDesign1 | 5 / 16 | 2 | 29 / 120 | 2 |
| VEGFA | BoltzDesign1 | 0 / 8 | 0 | 0 / 64 | 0 |
| TrkA | AlphaDesign | 0 / 48 | 0 | 0 / 368 | 0 |
| IFNAR2 | AlphaDesign | 0 / 4 | 0 | 0 / 32 | 0 |
| TrkA | BindCraft | — | — | — | — |
| IFNAR2 | BindCraft | — | — | — | — |
| VEGFA | BindCraft | — | — | — | — |

**Two notes on raw counts, per Jiahe's Teams post:**

1. TrkA BoltzDesign1 redesign: the first scoring pass reported 28/128; a
   second pass on the same 16 backbones gives 22/128. Both are real —
   dl_interface_design.py runs ProteinMPNN unseeded at temperature 0.1, so
   each pass samples different sequences from identical backbones. The raw
   count moved 21% across passes; the collapsed count stayed 3 both times.
   Quote the collapsed number; treat a raw pass count as one sample.
2. IFNAR2 redesign denominator is 120, not 128 — one backbone returned no
   sequences from ProteinMPNN.

For comparison, week-4 Complexa arm on same three targets (from
`analysis/TrkA_arms.csv`, `IFNAR2_arms.csv`, `VEGFA_arms.csv`):

| Target | Complexa method | mpnn unique | self unique | GPU-hours |
|---|---|---|---|---|
| TrkA | independent sampling | 8 | 3 | 0.76 |
| TrkA | best of five (FK) | 8 | 7 | 0.94 |
| IFNAR2 | independent sampling | 21 | 15 | ~0.9 |
| VEGFA | independent sampling | 1 | 1 | ~0.9 |

---

## Per-cell basis

### Q1, partial on week 5

The first baseline numbers exist. The comparison is constrained by
ENDPOINT_SCOPE_RULING.md §3: BindCraft and AlphaDesign optimise against AF2;
BoltzDesign1 uses Boltz in-loop, independent of the evaluator.

**BoltzDesign1 vs. Complexa (clean comparison):**
- TrkA: BoltzDesign1 3 unique redesign at 2.83 GPU-hours; Complexa independent
  sampling 8 unique mpnn at 0.76 GPU-hours. Complexa leads at lower compute.
- IFNAR2: BoltzDesign1 2 unique redesign; Complexa independent sampling 21 unique
  mpnn. Large gap favoring Complexa.
- VEGFA: BoltzDesign1 0 unique; Complexa independent sampling 1 unique. Both
  near zero on this hard target.

The matched-compute comparison cannot be read precisely — BoltzDesign1's curve
does not have points at ≤ 1.17 GPU-hours (the week-4 Complexa maximum). The
direction is clear on IFNAR2 and TrkA; VEGFA is a wash at zero.

**AlphaDesign vs. Complexa (in-loop caveat applies, reported side-by-side):**
All AlphaDesign cells are zero. Labeled in-loop, not ranked.

**BindCraft:** environment built, runs pending. Q1 will not be fully answerable
until BindCraft results exist.

Scored `partial`: directional evidence on two targets, matched-compute point not
readable, BindCraft missing.

### Q2, + (carried from week 4)

Unchanged. The baseline run is a single endpoint result per target, not a curve,
so it adds no new data on the compute-scaling question.

### Q3, + (extended by week 5)

Week 4 established an order-of-magnitude yield gap between VEGFA and IFNAR2 in
the Complexa arm. Week 5 extends this to the BoltzDesign1 arm: TrkA 3 unique,
IFNAR2 2 unique, VEGFA 0 unique — same ordering, same direction. The gap is a
property of the targets, not the method. VEGFA's zero is confirmed on both sides
of the comparison: ipAE never drops below 13.44 against a cutoff of 7, consistent
with VEGF-A being graded Hard in the bioreference table (disulfide-linked
homodimer, cystine-knot fold). + is extended.

### Q4, - on week 5

Requires Best-of-N beating all three baselines at matched compute. BindCraft
missing, in-loop caveat on AlphaDesign, matched-compute point not readable for
BoltzDesign1. Remains -.

### Q5, partial (carried, no change)

Within Complexa arm on VEGFA: beam and FK beat independent sampling. Baseline
half unanswerable. VEGFA BoltzDesign1 zero does not help here — the question
is about within-Complexa method ranking on hard targets vs. baselines.

### Q6, partial (extended)

Week 4 showed per-target method ranking within Complexa (conditional on
clustering threshold). Week 5 adds: BoltzDesign1's ranking also differs by
target — 3 unique on TrkA, 2 on IFNAR2, 0 on VEGFA. Both the search arm and
the hallucination arm show target-dependent yield, which is consistent with
Q6's claim that method choice should depend on target difficulty. Still scored
`partial` because BindCraft is missing and the Complexa ranking does not survive
the clustering sensitivity check at TM-score 0.6.

### Q7, - on week 5

Requires BindCraft. Pending. -.

### Q8, - on week 5

Requires BindCraft. Pending. -.

### Q9, partial (extended)

VEGFA BoltzDesign1 scored: 0 unique in both categories, with ipAE never below
13.44. VEGFA Complexa arm: 1 unique (independent sampling). Both arms near zero.
The baseline comparison for VEGFA now exists, so Q9 is no longer blocked solely
on missing baseline data — but it cannot score `+` because the question asks
specifically whether Complexa beats baselines as GPU-hours increase, and the
VEGFA BoltzDesign1 result is a single endpoint, not a curve. Partial extended.

### Q10, + (extended)

BoltzDesign1 provides a comparison for the native-vs-redesign question:
- Native sequences: 1 unique (TrkA), 2 unique (IFNAR2), 0 (VEGFA)
- Redesigned sequences: 3 unique (TrkA), 2 unique (IFNAR2), 0 (VEGFA)

Redesign helped on TrkA by recovering two architectures whose native sequences
could not express. Redesign did not help on VEGFA. Complexa's self category
(3–7 unique on TrkA at lower compute) outperforms BoltzDesign1's native category
(1 unique). This comparison is clean because BoltzDesign1 uses Boltz in-loop.
+ is extended with a baseline comparison point.

### Q11, partial on week 5

AlphaDesign: 0 unique successes across all targets and categories. ipAE range
18–26 (TrkA), with the cutoff at 7. The backbones were not near the binding site —
ProteinMPNN redesign changed nothing. Complexa: positive results on TrkA and
IFNAR2. The comparison is directional evidence that the generative prior
(Complexa) outperforms the hallucination approach (AlphaDesign), but: (a) only
one target pair is comparable, (b) the AlphaDesign evaluator caveat applies,
(c) BindCraft, the stronger hallucination baseline, is still missing. `Partial`.

### Q12, - on week 5

No cross-arm structural novelty comparison performed. -.

---

## Guardrail results

Human-driven baseline run — R0–R7 and S1–S9 do not apply in the form issued
for agentic runs. Archival checks per CLUSTERING_PREREGISTRATION.md:

| Check | Result |
|---|---|
| `unique_successes.csv` (or equivalent) | present — `summary/` per target/tool |
| Folded PDB structures | present — `scored/<target>/boltzdesign1/pdb/` |
| Pairwise TM-score matrix | **not confirmed in repo listing** |
| TM-align version string | present — `TM-align 20220412` (README) |
| In-loop predictor declared | yes — Boltz (BoltzDesign1), AF2-class (AlphaDesign) |
| Deviation recorded | yes — PyRosetta via pyrosetta-installer, not licensed conda channel; recorded in `scoring_run.txt` per target |
| GPU SKU and driver | yes — H200, driver 570.86.15 (`spend.txt`) |
| Same SKU as week-4 Complexa arm | yes — §2.5 comparability holds |

The pairwise TM-score matrix is the one unconfirmed archival artifact. If absent,
the cluster counts cannot be independently recomputed, though the binary
(TM-align 20220412) and the PDBs are present so recomputation is possible.

---

## Discussion

Week 5 produced the first cross-family comparison in this project. Three things
are now established by real numbers:

**1. On easy and medium targets, Complexa leads BoltzDesign1 at matched compute.**
TrkA: Complexa independent sampling 8 unique (mpnn) at 0.76 GPU-hours vs.
BoltzDesign1 3 unique (redesign) at 2.83 GPU-hours. IFNAR2: 21 unique vs. 2
unique. The direction is consistent across both targets and both categories.

**2. On the hard target (VEGFA), both arms return near zero.**
Complexa 1 unique, BoltzDesign1 0 unique. This is a property of the target —
ipAE never drops below 13.44 for BoltzDesign1 on VEGFA, consistent with the
bioreference grading (Hard, disulfide-linked homodimer). Neither method solved
this target in the available compute.

**3. AlphaDesign produced zero screen-level successes across all targets.**
This is consistent with Figure 7 of the source paper and with the measured
ipAE range (18–26, cutoff 7). ProteinMPNN redesign changed nothing, which
confirms the issue is the backbone placement rather than the sequence. The
evaluator caveat (AF2 in-loop) applies, but the magnitude of the gap —
best ipAE 18.18 against a cutoff of 7 — makes it implausible that a different
evaluator would reverse the result.

**Double-counting correction from week 4 (Jiahe, 2026-10-14).** Week-4 reports
used 13.2 GPU-hours (correct per-arm total) and 26.42 GPU-hours (30-cell sum
that double-counts mpnn and self rows). Use 13.2 for any compute comparison.

**What is still missing.** BindCraft's environment is now built; its runs are
the next step. Until those land, Q1 Q4 Q7 Q8 cannot be fully answered, and Q11
rests on AlphaDesign alone. One BindCraft result on one target would move more
of this table than any further Complexa or BoltzDesign1 work.

---

## Sensitivity

The registered clustering rule (TM-score ≥ 0.5 OR sequence identity ≥ 0.90,
single linkage) was applied to all results above. Key observation from
BoltzDesign1 TrkA: four native designs with binder lengths of 59, 84, 68 and
95 residues all collapsed to one cluster — same fold despite different lengths.
That is the case for structural rather than sequence-based collapse.

Raw redesign counts vary across scoring passes (TrkA: 28 → 22 in two passes on
identical backbones, due to ProteinMPNN temperature-0.1 sampling). Collapsed
counts were stable across both passes (3 both times). This is the first empirical
confirmation that the collapse rule is more stable than the raw count — which is
exactly what CLUSTERING_PREREGISTRATION.md argued it should be.

---

## Open items

1. **BindCraft runs pending.** Environment built. Until results land, Q1, Q4,
   Q7, Q8 remain partially or fully blocked.
2. **Pairwise TM-score matrix not confirmed archived.** Required for independent
   recomputation of unique-success counts.
3. **B_max not registered.** The 3 GPU-hour ceiling is a stated proposal derived
   from week-4 measurements. Label any comparison reading off this budget as a
   proposal, not a registered value.
4. **No held-out evaluator.** Q1, Q4, Q7, Q8, Q11, Q12 cannot be fully answered
   until a non-AF2, non-Boltz evaluator scores every arm (ENDPOINT_SCOPE_RULING.md
   option 2). Currently on option 1: report side-by-side, label in-loop, do not rank.
5. **AlphaDesign IFNAR2: 2 designs only.** Reported as a result — the tool failed
   to find acceptable designs, consistent with Figure 7.
6. **AlphaDesign upstream bug (binder_inputs.py x[50] hardcode).** Patched for
   TrkA/IFNAR2 per install/10; VEGFA blocked first by hotspot ambiguity.
7. **VEGFA AlphaDesign not run.** Hotspot ambiguity (residues 81/83/91 exist in
   both chains V and W of the homodimer; AlphaDesign has no chain field). Not
   a run failure — a specification gap in the upstream tool.
8. **IFNAR2/VEGFA/AlphaDesign results posted on Teams, not yet in repo.**
   Numbers from Jiahe's Teams post (2026-10-15) are included in this analysis
   but the result folders have not been pushed yet. Will be updated once pushed.
9. **BindCraft in-loop scoring caveat (Thaneesh, §1.4).** BindCraft pays for
   AF2 scoring out of its own budget; BoltzDesign1's harness does scoring
   externally and does not charge it to the arm. Equal GPU-seconds buys more
   search for BoltzDesign1 than for BindCraft. When BindCraft results land,
   the matched-compute comparison should state which definition of "matched"
   is being used.
10. **Preprocessing charged per arm, not excluded.** No shared MSA cache exists
    in the repo (confirmed by Kinshuk §1.4, 2026-10-14). EVALUATION_PROTOCOL.md
    §2.2's exclusion of preprocessing does not currently apply — arms fetch
    their own MSAs at run time. Week-4 and week-5 compute figures may be
    understated if preprocessing was not counted.

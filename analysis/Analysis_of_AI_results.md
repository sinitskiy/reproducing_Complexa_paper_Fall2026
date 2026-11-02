# Analysis of AI results — week 5

Subtask 4.1, Ritwik Mohan, 2026-10-21. Scored against
`runs/2026-10-14-baselines/`.

Every number in this file was read from a file in the repo.
Sources are cited per result. No number comes from Teams messages alone.

Rows: the 12 key questions from A1. Columns: the week-5 baseline run,
alongside the two week-4 Complexa runs carried forward for comparison.

Cell values:
- `-` not attempted, or design cannot address it
- `H` answered, but not supported by intermediate files
- `+` answered, backed by intermediate files in the repo
- `partial` partially addressed; see per-cell basis

**Mandatory line, per ENDPOINT_SCOPE_RULING.md:** No validated hit under
EVALUATION_PROTOCOL.md has been produced in any week of this project.
Every number below is a screen-level success count (ipAE < 7, complex
pLDDT > 0.9, binder scRMSD < 1.5 Å, all three on the same sequence).
The bare word "success" is not used.

---

## Run metadata

| | Week 4 dry run | Week 4 complete run | Week 5 baselines |
|---|---|---|---|
| Folder | `runs/2026-10-06-opus5/` | `runs/2026-10-07-opus5/` | `runs/2026-10-14-baselines/` |
| Operator | Venkat Neelraj Nitta | Venkat Neelraj Nitta | Jiahe Cao |
| Model / harness | Opus 5, Claude Code | Opus 5, Claude Code | Human-driven baseline run |
| Targets | TrkA | TrkA, IFNAR2, VEGFA | TrkA, IFNAR2, VEGFA |
| Methods | Independent sampling | All five search categories | BoltzDesign1, AlphaDesign, BindCraft |
| GPU | H200 | H200 | H200, driver 570.86.15, single-tenant |
| GPU-hours | 1.21 | 13.2 (per arm) | 2.83 BoltzDesign1 TrkA (`spend.txt`) |
| Reached AF2 evaluation? | Yes | Yes | Yes — BoltzDesign1 and AlphaDesign on all targets |
| Guardrails | R0–R7, S1–S9 | R0–R7, S1–S9 | n/a — not an agentic run |

---

## Complete scored results — all baselines

Collapse rule: TM-score ≥ 0.5 OR sequence identity ≥ 0.90, single
linkage (CLUSTERING_PREREGISTRATION.md). All unique-success counts
read from `unique_successes.csv` files in the repo.

### BoltzDesign1 (in-loop predictor: Boltz — independent of AF2 evaluator)

| Target | Self unique | Self clusters | MPNN unique | MPNN clusters |
|---|---|---|---|---|
| TrkA | 1 | {4} | 3 | {1, 1, 5} |
| IFNAR2 | 2 | {1, 4} | 2 | {1, 5} |
| VEGFA | 0 | — | 0 | — |

Source: `scored/{TrkA,IFNAR2,VEGFA}/boltzdesign1/summary/{self,mpnn}/unique_successes.csv`
read directly 2026-10-21.

TrkA self cluster members: design_01, 03, 04, 05 (all in one cluster).
TrkA MPNN clusters: {design_02}, {design_12}, {design_01,03,04,14,15}.
IFNAR2 self clusters: {design_07}, {design_03,05,08,10}.
IFNAR2 MPNN clusters: {design_07}, {design_03,05,08,10,13}.
VEGFA: empty files — zero unique screen-level successes confirmed.

Note: IFNAR2 MPNN denominator is 120, not 128 — one backbone returned
no ProteinMPNN sequences. TrkA MPNN raw count varied 28→22 across two
scoring passes (ProteinMPNN unseeded at temperature 0.1); collapsed
count stable at 3 both times. Quote collapsed counts, not raw.

### AlphaDesign (in-loop predictor: AF2-class — same family as evaluator)

| Target | Self unique | MPNN unique | Notes |
|---|---|---|---|
| TrkA | 0 | 0 | 48 native, 368 redesigned sequences scored |
| IFNAR2 | 0 | 0 | 4 native, 32 redesigned sequences scored |
| VEGFA | not run | not run | Chain concatenation bug in upstream tool |

Source: `scored/{TrkA,IFNAR2}/alphadesign/summary/{self,mpnn}/unique_successes.csv`
— all four files are 25 bytes (header only, zero rows), read 2026-10-21.

Not marginal: across 416 scored sequences on TrkA and IFNAR2, ipAE
median 24–27 (threshold < 7), complex pLDDT median 0.64–0.77 (threshold
> 0.9). Only scRMSD had any passes. VEGFA not run — AlphaDesign
concatenates VEGFA's two chains into a single 188-residue chain with no
separator; this is not a disulfide-linked antiparallel homodimer.
Specification gap in the upstream tool, not a run failure.

In-loop caveat: AlphaDesign optimises against AF2. Scoring it with AF2
measures how hard it pushed on that predictor. Reported side-by-side
with other arms, not ranked against them.

### BindCraft (in-loop predictor: AF2-Multimer — same family as evaluator)

| Target | Trajectories | Clash-rejected | pLDDT-gate rejected | Reached MPNN | Unique successes |
|---|---|---|---|---|---|
| TrkA | 45 | 17 | 26 | 0 | 0 |
| IFNAR2 | 25 | 9 | 16 | 0 | 0 |
| VEGFA | 42 | 13 | 32 | 0 | 0 |

Source: `bindcraft/{TrkA,IFNAR2,VEGFA}/failure_csv.csv`, read 2026-10-21.
`mpnn_design_stats.csv` and `final_design_stats.csv` are header-only on
all three targets — confirmed nothing reached ProteinMPNN.

BindCraft ran on Oct 15 — 95 trajectories generated total, all rejected
by its own staged acceptance filters before sequence design. Zero with a
mechanism, not a blank. The tool generated structures (pLDDT and i_pTM
visible in trajectory_stats.csv) but none passed the filter set. Whether
this filter configuration is the right one for this comparison is a scope
question outside §1.

In-loop caveat: BindCraft optimises against AF2-Multimer. Reported
side-by-side, not ranked.

---

## Scoring table

| # | Question (abbreviated) | Wk4 dry | Wk4 full | Wk5 baselines |
|---|---|---|---|---|
| 1 | Do Complexa search methods beat baselines under matched compute? | - | - | **partial** |
| 2 | Does more compute yield more unique screen-level successes? | - | **+** | **+** (carried) |
| 3 | Does scaling differ between easy and hard targets? | - | **+** | **+** (extended) |
| 4 | On easy targets, is Best-of-N enough to beat baselines? | - | - | - |
| 5 | Do beam/FK/MCTS beat simple sampling and baselines on hard targets? | - | **partial** | - |
| 6 | Should method choice depend on target difficulty? | - | **partial** | **partial** (extended) |
| 7 | Do Complexa candidates improve BindCraft as G&H initializations? | - | - | - |
| 8 | Does G&H help easy but not hard targets? | - | - | - |
| 9 | On VEGFA, do Complexa methods beat baselines as GPU-hours increase? | - | **partial** | **partial** (extended) |
| 10 | Can Complexa succeed on self-generated sequences without MPNN? | **+** | **+** | **+** (extended) |
| 11 | Is the advantage from generative prior + search, not hallucination? | - | - | **partial** |
| 12 | Is the success rate achieved without a novelty disadvantage? | - | - | - |

---

## Per-cell basis

### Q1, partial

All three baselines now have results — first time in this project. Still
partial because:
- BindCraft and AlphaDesign use AF2 in-loop; scoring them with AF2
  is circular (ENDPOINT_SCOPE_RULING.md §3). Reported side-by-side only.
- BoltzDesign1 comparison is clean (Boltz in-loop, independent of
  AF2 evaluator). TrkA: Complexa independent sampling 8 unique MPNN
  at 0.76 GPU-hours vs. BoltzDesign1 3 unique at 2.83 GPU-hours.
  IFNAR2: 21 unique vs. 2 unique. VEGFA: both 0.
  Direction favors Complexa on two of three targets. The matched-compute
  point, previously "not precisely readable (no BoltzDesign1 curve at
  ≤ 1.17 GPU-h)", **is readable as of 2026-10-30** on all three targets,
  from measured per-invocation timestamps in the job logs rather than from
  a rerun. Read at each search method's own spend across thirty comparisons
  (3 targets x 2 categories x 5 methods), Complexa leads 28, ties 2, never
  trails. See findings/BOLTZDESIGN1_MATCHED_COMPUTE.md. Grade left at
  partial: the bullets above and below are untouched by this, and the
  result carries the same in-loop bias, in Complexa's favour.
- No held-out evaluator exists to score all arms on equal footing.

### Q2, + (carried from week 4)

Cumulative unique screen-level successes rise with GPU-hours in Complexa
arm. Baseline runs are single endpoints, not curves — no new data here.

### Q3, + (extended)

Week 4: order-of-magnitude yield gap between VEGFA and IFNAR2 in Complexa
arm. Week 5: BoltzDesign1 shows same ordering — TrkA 3 unique, IFNAR2 2
unique, VEGFA 0 unique. Gap confirmed on both sides of the comparison.
VEGFA zero is now triple-confirmed: BoltzDesign1 0 (empty file), BindCraft
0 (filter-rejected), AlphaDesign not run. + extended.

### Q4, -

Requires Best-of-N beating all three baselines at matched compute. In-loop
caveat on BindCraft and AlphaDesign; the BoltzDesign1 comparison is readable
at the matched-compute point as of 2026-10-30, see Q1. Remains - on the
in-loop caveat alone; worth re-scoring by the owner of this file.

### Q5, partial (carried, no change)

Within Complexa arm on VEGFA: beam and FK beat independent sampling.
Baseline half unanswerable. Partial carried.

### Q6, partial (extended)

BoltzDesign1 yield is target-dependent (3/2/0 across TrkA/IFNAR2/VEGFA),
same ordering as Complexa. Both arms confirm difficulty-dependent yield.
Still partial — Complexa ranking does not survive sensitivity check at
TM-score 0.6, and in-loop caveat applies to BindCraft and AlphaDesign.

### Q7, -

Requires BindCraft to produce sequences for Complexa to refine. BindCraft
produced 0 sequences (all filter-rejected before MPNN). Cannot be
answered. -.

### Q8, -

Same dependency as Q7. -.

### Q9, partial (extended)

VEGFA BoltzDesign1: 0 unique (empty file). BindCraft: 0 (filter-rejected).
AlphaDesign: not run. All three baselines at or near zero on VEGFA.
Complexa: 1 unique. Neither arm solved this target. Q9 asks whether
Complexa beats baselines as GPU-hours increase — still partial because
baseline results are single endpoints, not curves. Partial extended.

### Q10, + (extended)

BoltzDesign1 native sequences: 1 unique (TrkA), 2 unique (IFNAR2), 0
(VEGFA). Redesign recovered 2 additional architectures on TrkA — backbones
whose own sequences could not express the fold. Redesign helped on TrkA,
not on VEGFA. Complexa self-category outperforms BoltzDesign1 native on
both targets with results. Comparison is clean (BoltzDesign1 uses Boltz
in-loop). + extended with a real cross-baseline comparison point.

### Q11, partial

AlphaDesign: 0 screen-level successes across 416 sequences on two targets.
ipAE 18–26 (threshold < 7). ProteinMPNN redesign changed nothing —
backbone placement is the issue. BindCraft: 0 sequences (filter-rejected).
Complexa: positive results on TrkA and IFNAR2. Directional evidence for
the generative prior. Still partial — in-loop caveat applies to both
baselines, and no held-out evaluator scores all arms equally.

### Q12, -

No cross-arm structural novelty comparison performed. -.

---

## Guardrail results

Human-driven run — R0–R7 and S1–S9 do not apply as issued for agentic
runs. Archival checks per CLUSTERING_PREREGISTRATION.md:

| Check | Result |
|---|---|
| `unique_successes.csv` per tool/target | Present and read — `scored/<target>/<tool>/summary/{self,mpnn}/` |
| Folded PDB structures | Present — `scored/<target>/boltzdesign1/pdb/` |
| Pairwise TM-score matrix | **Archived** — `runs/2026-10-14-baselines/analysis/tm_matrix/` (committed 2026-10-30) |
| TM-align version string | Present — `TM-align 20220412` (README) |
| In-loop predictor declared | Yes — Boltz (BoltzDesign1), AF2-class (AlphaDesign), AF2-Multimer (BindCraft) |
| Evaluator deviations recorded | Yes — `scoring_run.txt` per target/tool |
| GPU SKU and driver | Yes — H200, driver 570.86.15 (`spend.txt`) |
| Same SKU as week-4 Complexa arm | Yes — §2.5 comparability holds |
| BindCraft result path bug | `explorer_board.sh` line 18 globs wrong path; `30_score_designs.sbatch` line 104 correct. Documented in `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md` |

---

## Discussion

Week 5 produced the first complete cross-family comparison in this
project. Every number below is read from a file in the repo.

**1. Complexa leads BoltzDesign1 on TrkA and IFNAR2 at lower compute.**
Complexa independent sampling: 8 unique MPNN on TrkA at 0.76 GPU-hours,
21 unique on IFNAR2. BoltzDesign1: 3 unique on TrkA at 2.83 GPU-hours,
2 unique on IFNAR2. Direction consistent across both targets and both
categories. This comparison is clean — Boltz in-loop, independent of the
AF2 evaluator.

**2. VEGFA: all arms returned zero or were not run.**
BoltzDesign1 0 unique (empty file). BindCraft 0 (filter-rejected).
AlphaDesign not run (upstream specification gap). Complexa 1 unique.
VEGFA is a hard target by every measure.

**3. AlphaDesign and BindCraft produced zero screen-level successes.**
AlphaDesign: ipAE 18–26 on two targets (threshold 7), no movement after
redesign — the issue is backbone placement, not sequence. BindCraft: 95
trajectories generated, all filter-rejected before sequence design.
Both zeros have mechanisms, not blanks.

**Most useful single comparison.** BoltzDesign1 and AlphaDesign answer
Q10 in opposite directions. BoltzDesign1 native: 1–2 unique per target;
redesign recovered 2 additional architectures on TrkA. AlphaDesign native:
0 across 416 sequences; redesign: 0 across same backbones. Same target,
same evaluator, same GPU SKU — the difference is entirely between
generators.

**Double-counting correction (Kinshuk §1.4, 2026-10-14).** Week-4
reports used 13.2 GPU-hours (correct per-arm total) and 26.42
(30-cell sum that double-counts mpnn and self rows). Use 13.2.

**Preprocessing charged per arm.** No shared MSA cache exists in the
repo (Kinshuk §1.4). EVALUATION_PROTOCOL.md §2.2's exclusion of
preprocessing does not currently apply.

---

## Sensitivity

The registered collapse rule (TM-score ≥ 0.5 OR sequence identity ≥
0.90, single linkage) was applied to all results above.

Key observation: BoltzDesign1 TrkA self — four designs with binder
lengths 59, 84, 68, 95 residues collapsed to one cluster. Same fold
despite substantially different lengths. Structural collapse is more
informative than sequence or length-based collapse here.

Raw MPNN counts vary across scoring passes; collapsed counts are stable.
TrkA BoltzDesign1 MPNN: raw 28→22 across two passes, collapsed 3 both
times. Empirical confirmation that the registered rule is more stable
than raw pass counts — which is exactly what CLUSTERING_PREREGISTRATION.md
argued.

---

## Open items

1. **Two blockers for Q1, Q4, Q7, Q8, Q11, Q12 — both must clear in
   sequence.** Blocker 1: baselines and Complexa ran in separate sessions
   at different budgets — a matched-compute comparison requires one combined
   run (subtasks8.md §1). Blocker 2: BindCraft and AlphaDesign optimise
   against AF2 and our evaluator is AF2 — circular by construction, does
   not clear with a rerun alone; requires a held-out evaluator
   (ENDPOINT_SCOPE_RULING.md option 2). Both must clear; neither alone is
   sufficient. See also `BEST_VARIANT.md` Gap 4, now reconciled with this.
2. **Pairwise TM-score matrix archived** — `runs/2026-10-14-baselines/analysis/tm_matrix/`,
   committed 2026-10-30. Unique-success counts are now independently
   recomputable. Closed.
3. **B_max not registered.** 3 GPU-hour ceiling is a stated proposal,
   derived from week-4 measurements. Not a pre-registered value.
4. **BindCraft path bug not fixed.** `explorer_board.sh` line 18 globs
   wrong path. Documented in `findings/BINDCRAFT_RAN_AND_WAS_FILTERED.md`.
   That script is not in this repository, so no fix can land here; it is in
   the operator's own tooling, where it was corrected on 2026-10-30 and
   verified against a reconstructed tree (0/0/0 before, 44/33/18 after).
5. **BindCraft in-loop scoring asymmetry (Thaneesh §1.4).** BindCraft
   charges AF2 scoring to its own budget; BoltzDesign1 does not. Equal
   GPU-seconds buys more search for BoltzDesign1. Any matched-compute
   comparison must state which definition of "matched" is used.
6. **AlphaDesign VEGFA specification gap.** Upstream wrapper concatenates
   both chains into a single 188-residue chain. Needs a fix before VEGFA
   can be run with AlphaDesign.
7. **Preprocessing charged per arm.** No shared MSA cache. Week-4 and
   week-5 compute figures may be understated if preprocessing was not
   counted separately.
8. **BindCraft filter configuration.** Whether the default acceptance
   filters are appropriate for this comparison is unresolved. A different
   filter config is a scope decision, not something a rerun answers under
   unchanged thresholds.

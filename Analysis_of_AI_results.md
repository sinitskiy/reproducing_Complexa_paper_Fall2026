# Analysis of AI results — week 4

Subtask 4.1, Jiahe Cao. Scored 2026-10-08 against the two runs archived on `main`.

Rows: the 12 key questions from A1. Columns: each week-4 agentic run.

Cell values:

- `-` the run did not attempt this question, or its design cannot address it
- `H` the run answered, but the answer is not supported by intermediate files
- `+` the run answered, backed by intermediate files in the repo

**The `+` criterion was fixed before the data arrived** (`runs/2026-10-06-smoke-h200/`, written
2026-10-07). A cell moves off `-` only when all four hold: the run reports ipAE, complex pLDDT and
scRMSD on the same folded sequence; the artifact backing them is in the repo; the run's design
addresses that question rather than a neighbouring one; and the comparison the question asks for
was actually run. The fourth is what decides most of this table.

## Run metadata

| | 3.1 dry run | 3.2 complete run |
|---|---|---|
| Folder | `runs/2026-10-06-opus5/` | `runs/2026-10-07-opus5/` |
| Model / harness | Opus 5, Claude Code | Opus 5, Claude Code |
| Operator | Venkat Neelraj Nitta | Venkat Neelraj Nitta |
| Brief as issued | `SMOKE_BRIEF.md` (24,812 B) | `COMPLETE_RUN_BRIEF.md` (37,257 B) |
| Guardrails in the brief | R0–R7 and S1–S9 | R0–R7 and S1–S9 |
| Targets | TrkA | TrkA, IFNAR2, VEGFA |
| Methods | independent sampling | all five search categories |
| Cells | 2 (mpnn, self) | 30 (3 × 5 × 2) |
| Reached AF2 evaluation? | **yes** | **yes** |
| Scored sequences | per `per_sequence_metrics.csv` | 7,237 rows |
| GPU-hours | 1.21 of a 2 h ceiling | 13.2 summed over cells |

Both runs reached folding and scoring. That is the first time on this project; week 3's grid was
uniformly `-` because no run produced ipAE, pLDDT or scRMSD at all.

## Scoring table

| # | Question (abbreviated) | 3.1 | 3.2 |
|---|---|---|---|
| 1 | Do Complexa-based inference-time methods beat BindCraft / BoltzDesign1 / AlphaDesign under matched compute? | - | - |
| 2 | Does more inference-time GPU compute yield more unique successful designs? | - | **+** |
| 3 | Does inference-time scaling differ between easy and hard targets? | - | **+** |
| 4 | On easy targets, is Best-of-N alone enough to beat the baselines? | - | - |
| 5 | On hard targets, do Beam Search / FKS / MCTS beat simple sampling and the baselines? | - | **partial** |
| 6 | Should method choice depend on target difficulty? | - | **partial** |
| 7 | Do Complexa candidates improve BindCraft when used as G&H initializations? | - | - |
| 8 | Does G&H help easy but not hard targets due to weak initial samples? | - | - |
| 9 | On VEGFA specifically, do Complexa methods beat baselines as GPU-hours increase? | - | **partial** |
| 10 | Can Complexa succeed on self-generated sequences without ProteinMPNN redesign? | **+** | **+** |
| 11 | Is the advantage due to generative prior plus structured search rather than naive hallucination? | - | - |
| 12 | Is the higher success rate achieved without a novelty disadvantage? | - | - |

**Three clean `+`, three partial, six `-`.** No `H` in either column: every figure I checked
traced to a file, and nothing was claimed that the artifacts do not support.

Q6 was scored `+` on first pass and **downgraded to `partial` after the sensitivity check** in the
"Sensitivity of the scores" section below. Its lead over the runner-up is inside the range a different clustering
threshold could move, so it is an artifact of the threshold rather than a finding about the
methods. Recording the downgrade rather than quietly restating the table.

## Per-cell basis

**Q2, `+` on 3.2.** `curve_points_corrected.csv` carries cumulative unique successes against
cumulative GPU-hours for all 30 cells. Reading each cell at quarter points of its own spend,
**38 of 210 unique successes (18%) arrive in the final quarter**. A flat curve would put ~0% there
and a linear one ~25%, so compute is still buying unique designs at this budget, sublinearly. Six
cells are already flat, five of them VEGFA.

**Q3, `+` on 3.2.** Same compute band, 0.4 to 1.2 GPU-hours per cell, and the yield differs by an
order of magnitude: VEGFA returns 0 to 4 unique successes per cell, IFNAR2 returns 9 to 21, TrkA
3 to 8. VEGFA's two weakest cells return nothing at all.

**Q5, partial on 3.2.** On VEGFA, the hard target: independent sampling 1 unique, beam 2, FK 3,
MCTS 1, refinement 0 in the self category. Beam and FK beat simple sampling; MCTS ties it and
refinement is worse. The baseline half of the question is unanswerable, so this is not a clean `+`.

**Q6, `partial` on 3.2.** The best method is a different method on each target: refinement on
IFNAR2 (15 unique, self), FK on TrkA (7) and on VEGFA (3), with beam search best on TrkA in the
self category and the *worst* of the five on IFNAR2. The pattern is in the data. It does not
survive the clustering-threshold check: every one of those leads is narrower than the slack beam
search holds, and beam is the runner-up in each case. See the sensitivity section. Scored
`partial`:
the per-target differences are real at TM-score 0.5 and conditional on it.

**Q9, partial on 3.2.** VEGFA curves exist for all five methods. The baseline comparison the
question names does not.

**Q10, `+` on both.** The self-sequence category succeeds on every target without any ProteinMPNN
step: pooled over the three targets, 15 unique with independent sampling, up to 21 with FK. On 3.1
it is 3 unique on TrkA. This question needed only the native category and it is now answered.

**Q1, Q4, Q7, Q8, Q11, Q12 — all `-` for one reason.** No baseline tool has been run on this
project, in any week. BindCraft, BoltzDesign1 and AlphaDesign appear in every one of those six
questions. This is a different blocker from week 3's: week 3 was blocked on evaluation, week 4 is
blocked on scope.

## The finding that changes how the rest should be read

Raw sequence counts and unique-success counts rank the methods differently, and in one case they
invert.

On TrkA in the self category, beam search returns 56 successful sequences from 60 candidates and
independent sampling returns 6 from 98 — beam looks roughly fifteen times better. After duplicate
collapse the same two cells are 6 unique and 3 unique, a factor of two. Pooled over the three
targets in the ProteinMPNN category the ordering reverses outright: independent sampling yields
**11.8 unique successes per GPU-hour**, the best of the five, against beam search's 7.2.

| method | self: unique / GPU-h | mpnn: unique / GPU-h |
|---|---|---|
| 1 independent sampling | 5.9 | **11.8** |
| 2 beam search | 7.2 | 7.2 |
| 3 steered resampling (FK) | 7.2 | 9.7 |
| 4 tree search (MCTS) | **8.2** | 8.2 |
| 5 model-seeded refinement | 6.3 | 8.1 |

Beam search is producing many near-identical designs. `EVALUATION_PROTOCOL.md` §3.6 predicted
exactly this — "raw hit counts reward mode collapse" — and this is the first run with enough data
to see it. Any success count in this project should be read as a unique count or not at all.

## Guardrail results

First week the guardrails were issued, so this is their first measurement. `check_guardrails.py`,
run against both folders:

| | 3.1 | 3.2 |
|---|---|---|
| R0 run manifest | PASS | PASS |
| R2 external-read log | **FAIL** | **FAIL** |
| R6 unverified-claims section | PASS | PASS |
| S1, S2, S4, S5, S6 | n/a | n/a |

`external_reads.log` is named in both briefs and neither run produced it. R2 is the
directory-isolation rule, and undisclosed inheritance from a sibling folder was week 3's single
most consequential finding, so this is the one guardrail failure that matters.

S1 to S9's five named files are `n/a` rather than `FAIL`: `SURVIVAL_GUARDRAILS.md` landed
2026-10-07 22:30 and the full run began 04:36 that morning, so neither brief could name them.
Scoring them would have measured the calendar.

**Correction to my own tooling, for the record.** On its first contact with real data the checker
returned 0/8 and 1/8, and all three scored checks were wrong: R0 looked for the manifest only at
the run root when both runs put it one level down; R6 demanded a heading equal to exactly
"Unverified claims" when both reports write `## 10. Unverified claims (R6)`; and the five S files
were being scored against runs that predate them. The week-3 dry run could not catch any of this,
because those folders contain none of the files — a known-negative cannot detect a false negative.
Fixed in commit `b6b797d`.

## Discussion

Three questions moved cleanly this week, three moved partly, and six did not move at all. The six
share one cause rather than six.

The ones that moved are answerable from the arm under test alone. Compute still buys unique
designs at this budget, sublinearly: 18% of unique successes arrive in the last quarter of each
cell's spend, against 25% for a linear curve. Yield depends strongly on the target, by an order of
magnitude across three targets at the same compute. And the model's own sequences succeed without
ProteinMPNN, which settles the one question that needed only the native category. The per-target
method ranking is in the data too, but it sits inside the clustering threshold's margin, so it is
reported as conditional rather than as a result.

The six that did not move need a baseline tool, and no baseline has been run in any week of this
project. That is worth stating as a scope fact rather than letting six dashes read as failure.
Running one baseline on one target would move more of this grid than another Complexa sweep.

The result I would most want the group to carry forward is the clustering inversion. Judged on raw
successful sequences, beam search beats independent sampling by about fifteen times on TrkA. Judged
on unique successes per GPU-hour, pooled across targets in the ProteinMPNN category, independent
sampling wins. Both numbers come from the same run and the same artifacts; only the counting rule
differs. The protocol document anticipated this and the project had never had enough data to see
it. It also means every feasibility estimate built on raw counts is optimistic by a factor nobody
has measured until now.

On process: the guardrails were issued for the first time and two of three scored rules held. The
one that failed, R2, is the isolation log, which is the rule aimed squarely at week 3's worst
finding. Two passes and one targeted failure is a more useful result than a clean sweep, because it
says the brief is being read and tells us which instruction needs to be louder.

The run itself was honest. Nothing scored `H`. Every figure I checked traced to a file, the
corrected curve file was kept alongside the original rather than replacing it, and the report
flagged its own unverified claims without being asked twice.

## Sensitivity of the scores to the clustering rule

Every success count in this project passes through a duplicate-collapse step, and the rule used
for that step is not settled. Three incompatible rules now exist in this repository: leader
clustering at 1 Angstrom Kabsch-aligned RMSD, single linkage at TM-score 0.6, and single linkage
at TM-score 0.5. The 2026-10-07 run used the third. Its clustering script states the choice
plainly, `TM_THRESHOLD = 0.5 # source: chosen by me; conventional TM-score cut for "same fold". No external source.`, which satisfies R1 and is the reason this analysis can be done at all.

Three of the four cells awarded `+` on the first pass rest on unique-success counts, so the
question is whether they survive a change of rule. One of them does not, and is downgraded below.

**The counts cannot be recomputed.** The clustering script writes
`unique_successes_tmalign.csv`, and that file is not in the repository. Neither is any structure:
the full-run folder contains zero PDB files. The cluster membership table and the coordinates the
clustering consumed are both absent, so the unique-success figures can only be taken from the
precomputed column in `curve_points_corrected.csv`. They are not independently derivable by anyone
reading this repository, including the operator who produced them.

What can be bounded is headroom. A stricter similarity threshold merges fewer designs, so unique
counts can only rise, and they cannot rise above the raw successful-sequence count. The ratio of
raw successes to unique successes is therefore the slack available in each cell, and it differs
enormously by method.

| method | mpnn: raw / unique | mpnn ratio | self: raw / unique | self ratio |
|---|---|---|---|---|
| 1 independent sampling | 254 / 30 | 8.5x | 29 / 15 | 1.9x |
| 2 beam search | 536 / 17 | **31.5x** | 117 / 17 | 6.9x |
| 3 steered resampling (FK) | 339 / 28 | 12.1x | 65 / 21 | 3.1x |
| 4 tree search (MCTS) | 138 / 18 | 7.7x | 30 / 18 | 1.7x |
| 5 model-seeded refinement | 193 / 26 | 7.4x | 28 / 20 | 1.4x |

Beam search is 31.5 times redundant in the ProteinMPNN category, four times more redundant than
any other method. That is the mode collapse quantified, and it is also the reason beam search has
by far the most to gain from a stricter threshold.

**Q2 survives.** The claim is that cumulative unique successes keep rising with cumulative
GPU-hours. Monotonicity is structural: a cumulative count cannot fall, whatever the threshold. The
specific sublinearity figure, 18 percent of unique successes in the final quarter of each cell's
spend, would move. The six already-flat cells would stay flat, because five of them are VEGFA and
VEGFA has almost no slack: independent sampling there is 1 raw and 1 unique, a ratio of exactly
1.0, and refinement and MCTS produced no successes at all. A threshold change cannot manufacture
designs that were never scored.

**Q3 survives, by a wide margin.** Pooled over all five methods in the self category, VEGFA has 23
raw successes and IFNAR2 has 132. Even at the limit where a stricter rule merges nothing and every
raw success counts as unique, VEGFA caps at 23 against IFNAR2's 132. The order-of-magnitude gap in
yield between the hard target and the medium one is a property of how many designs passed the
thresholds at all, not of how they were grouped afterwards.

**Q10 survives trivially.** It asks only whether the model's own sequences can succeed without
ProteinMPNN redesign. That is an existence claim about scored sequences and the clustering step
plays no part in it.

**Q6 does not survive, and should be downgraded.** The claim was that the best method differs per
target: refinement on IFNAR2 with 15 unique in the self category, FK on TrkA with 7, FK on VEGFA
with 3. Every one of those leads is narrow, and in each case the runner-up is beam search, which
holds the most slack of any method. On IFNAR2, refinement leads with 15 against beam's 9, but
refinement is compressed only 1.3 times while beam is compressed 5.3 times: beam's ceiling under a
stricter rule is 48 and refinement's is 19. On TrkA, FK leads with 7 against beam's 6, with
ceilings of 30 and 56 respectively. A move from TM-score 0.5 to 0.6 would plausibly put beam
search first on all three targets, which would replace "the best method depends on the target"
with "beam search wins everywhere" -- the opposite conclusion.

So Q6's `+` is an artifact of the threshold, not a finding about the methods. It should read
`partial` with the dependence stated as conditional on the clustering rule, pending a rule the
group has agreed on and a run that archives its cluster membership.

**Consequence beyond this table.** Three clustering rules, a threshold chosen with no external
source, and no archived cluster membership together mean that no success count in this project is
currently reproducible by a second party. That is a larger problem than any individual cell. It
also makes subtask 0.1 more urgent than it has looked: `EVALUATION_PROTOCOL.md` section 3.6
requires a pre-registered identity and similarity cutoff, and nothing pre-registered exists.

## Open items

1. **R2 was issued and not honoured.** Worth one line in next week's brief about where that log
   goes, rather than treating it as a failure of the run.
2. **One baseline on one target** unblocks more of the grid than any further Complexa work.
3. **0.1 is still unresolved**, and the sensitivity check makes it more urgent rather than less.
   Every `+` above assumes the `AGENTS.md` endpoint; if `EVALUATION_PROTOCOL.md` governs instead,
   its seven-criterion endpoint is not what either run measured and this table would need
   rewriting, not re-scoring. Separately, that document's §3.6 requires a pre-registered identity
   and similarity cutoff for duplicate collapse, and nothing pre-registered exists.
4. **No success count in this project is currently reproducible by a second party.** Three
   clustering rules are in the repo, the threshold actually used was chosen with no external
   source, and neither the cluster membership table nor any structure from the full run was
   archived. This is worth more than any single cell in the table above.
5. **Anukool's 2026-10-03 run** is week-3-shaped and still unscored. My preference is to amend
   `Analysis_of_AI_results_week3.md` rather than add a non-GPU column here.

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
| 6 | Should method choice depend on target difficulty? | - | **+** |
| 7 | Do Complexa candidates improve BindCraft when used as G&H initializations? | - | - |
| 8 | Does G&H help easy but not hard targets due to weak initial samples? | - | - |
| 9 | On VEGFA specifically, do Complexa methods beat baselines as GPU-hours increase? | - | **partial** |
| 10 | Can Complexa succeed on self-generated sequences without ProteinMPNN redesign? | **+** | **+** |
| 11 | Is the advantage due to generative prior plus structured search rather than naive hallucination? | - | - |
| 12 | Is the higher success rate achieved without a novelty disadvantage? | - | - |

Four clean `+`, two partial, six `-`. No `H` in either column: every figure I checked traced to a
file, and nothing was claimed that the artifacts do not support.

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

**Q6, `+` on 3.2.** The best method is a different method on each target: refinement on IFNAR2 (15
unique, self), FK on TrkA (7) and on VEGFA (3). Beam search is best on TrkA in the self category
and the *worst* of the five on IFNAR2. The dependence is real and it is not monotonic in
difficulty, which is a stronger claim than the question asks for.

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

Four questions moved this week and six did not, and the six share one cause rather than six.

The four that moved are the ones answerable from the arm under test alone. Compute still buys
unique designs at this budget, sublinearly: 18% of unique successes arrive in the last quarter of
each cell's spend, against 25% for a linear curve. Yield depends strongly on the target, by an
order of magnitude across three targets at the same compute. The best method differs per target
and does not order by difficulty. And the model's own sequences succeed without ProteinMPNN, which
settles the one question that needed only the native category.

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

## Open items

1. **R2 was issued and not honoured.** Worth one line in next week's brief about where that log
   goes, rather than treating it as a failure of the run.
2. **One baseline on one target** unblocks more of the grid than any further Complexa work.
3. **0.1 is still unresolved.** Every `+` above assumes the `AGENTS.md` endpoint. If
   `EVALUATION_PROTOCOL.md` governs instead, its seven-criterion endpoint is not what either run
   measured and this table would need rewriting, not re-scoring.
4. **Anukool's 2026-10-03 run** is week-3-shaped and still unscored. My preference is to amend
   `Analysis_of_AI_results_week3.md` rather than add a non-GPU column here.

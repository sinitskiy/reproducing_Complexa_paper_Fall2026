# Best variant — current state of the project

Ritwik Mohan, 2026-10-27. Deliverable for `subtasks7.md` §1.

This document pins which run, model, brief and budget combination the
project currently calls its best, and writes each open question as what
would need to be run to close it. Sources cited per claim — no number
comes from memory.

---

## The four GPU runs

| Run | Model | Brief | GPU-h used | Targets | Methods |
|---|---|---|---|---|---|
| `runs/2026-10-07-opus5/` | Opus 5 | `COMPLETE_RUN_BRIEF.md` (body sha256 d94b171b…0696) | 26.74 of 30 | TrkA, IFNAR2, VEGFA | All 5 |
| `runs/2026-10-06-opus5/01-agentic-smoke-run/` | Opus 5 | `SMOKE_BRIEF.md` | 1.2125 of 2 | TrkA only | Independent sampling only |
| `runs/2026-10-25-opus5-complexa-v4/` | Opus 5 | `agents-v5` + `complexa-v4` (frozen 2026-10-20/22) | 15.91 of 30 | TrkA, IFNAR2, VEGFA | All 5 |
| Week 6 Sonnet 5.5 | Sonnet 5.5 | `AGENTS.md` + `PROJECT.md` pair issued in `f4e58f4` on 2026-10-17 | 24.04 | TrkA, IFNAR2, VEGFA | All 5 |

Sources: `runs/2026-10-07-opus5/README.md`, `runs/2026-10-25-opus5-complexa-v4/README.md`,
`subtasks7.md` §1.

---

## Which run is the current best, and why

**`runs/2026-10-25-opus5-complexa-v4/` is the current best.**

Three reasons:

**1. The most honest brief.** It used `agents-v5` + `complexa-v4`, both
frozen before the run started. The Oct 7 run's brief leaked difficulty
labels from the source paper's figure caption (the Oct 7 README says so
explicitly: "The difficulty tiers were leaked by the operator, not derived").
The Oct 25 run's difficulty finding is independently derived from measured
per-target yields, not handed to the agent.

**2. Better accounting.** The Oct 25 run separates producing attempts from
failed attempts in its ledger (10.59 vs. 14.79 GPU-h on the experiment),
reports per-GPU-hour efficiency rather than raw endpoints, and distinguishes
GPU-h plotted from GPU-h charged. The Oct 7 run's curve bug (x-axis was
wall-clock hours, not GPU-hours) required a post-hoc correction file. The
Oct 25 run catches the same class of error in its own accounting before
the report is written.

**3. A cleaner finding on the central question.** The Oct 25 run's headline
— "a different method wins on each target; independent sampling's advantage
collapses monotonically with difficulty" — is stated with appropriate
limits ("n = 3, one seed per pair, no cross-family baseline"). The Oct 7
run made the same finding but with leaked difficulty labels making the
framing less trustworthy.

**The smoke test is not a candidate** — one target, one method, designed
to test plumbing not measure science.

**The week-6 Sonnet 5.5 run is now archived at `runs/2026-10-19-sonnet55/`**
(committed 2026-10-30). 107 files, 7.31 MB. The GPU total (24.0364 GPU-h),
scored sequences (14,112), and curve (372 rows, 4–22 points per combination)
are all independently verifiable from files in the repo. The full workspace
(3,945 structures, 540 MB) is held by the operator and available on request.
It is not pinned as the best variant because one input difference is on
record rather than controlled — the Opus run was handed its model name,
harness string, arm and an operator checksum as facts to copy; this run was
handed none of them. See `runs/2026-10-19-sonnet55/README.md`.

---

## What the current best actually established

From `runs/2026-10-25-opus5-complexa-v4/RESULTS.md`:

- 15 of 15 method × target pairs scored, 15.91 of 30 GPU-hours used
- A different method wins on each target: steered resampling on TrkA,
  independent sampling on IFNAR2, beam search on VEGFA
- Independent sampling ranks 2nd / 1st / 4th as targets get harder —
  the only method whose ranking changes monotonically with difficulty
- Reward-guided search finds substantially less diverse results than raw
  counts suggest: beam search's 36 IFNAR2 successes collapse to 9 unique
  designs; independent sampling's 17 stay 17

**What it does not establish:** a ranking of the five methods overall; that
beam search is the right choice for hard targets in general (one hard target,
one seed); any comparison against the three baseline tools (BindCraft,
BoltzDesign1, AlphaDesign were not run in either Complexa arm).

---

## What is unsettled, and what would close each gap

### Gap 1 — The base model comparison exists but is not yet checkable

Corrected 2026-10-30. An earlier version of this section said no run had
compared two models on the same brief at the same budget. One has.
`analysis/Analysis_week6.md` reports the week-6 Sonnet 5.5 run against the
Oct 7 Opus 5 run, having diffed the two briefs byte for byte: the science
sections are identical, so the base model is the only thing that changed.

The week-6 workspace is now archived at `runs/2026-10-19-sonnet55/`
(committed 2026-10-30), so the comparison is checkable. One input difference
remains on record rather than controlled — the Opus run was handed its model
name, harness string, arm and an operator checksum as facts to copy; the
Sonnet run was handed none of them.

**To close fully:** account for the one uncontrolled input difference above,
or run both models again with identical operator inputs.

### Gap 2 — The two K-Dense skill repositories

`scientific-agent-skills` and `drug-discovery-agent-skills` were claimed in
week 6 with no writeup. It is unknown whether they were used, what they
contain, or whether they change agent behaviour on this task.

**To close:** read both repos (subtask 3.2), document what they contain,
run one pair with and one pair without, compare results.

### Gap 3 — The 19-target widening was ruled out, then the cost estimate
changed

The widening was ruled out on estimated cost; the Oct 25 run's ledger then
showed the per-target cost was lower than the estimate assumed. Jiahe's
`findings/COST_OF_19_TARGETS.md` now gives 67 GPU-h clean and 94 at this
project's realised retry rate, against a 30 GPU-h ceiling — meaning the ask
is 70–100 GPU-h, not "ten times more." The estimate has been re-derived
but the run has not been done.

**To close:** request a 70–100 GPU-h allocation, run the agent on all 19
targets with the current best brief, and check subtask 3.1b first (whether
amortising the per-pair model load brings the estimate down further).

### Gap 4 — Two blockers for Q1, Q4, Q7, Q8, Q11, Q12 — both must clear in sequence

Six scoring questions remain open. Two separate blockers explain this, and
they are not alternatives — both must clear, in order.

**Blocker 1 — Baselines and Complexa ran in separate sessions at different
budgets.** The week-5 baselines (BoltzDesign1, AlphaDesign, BindCraft) ran
separately from the Complexa arm, on different dates, under different GPU
budgets. A direct matched-compute comparison cannot be read from runs that
were never controlled against each other.

**To close Blocker 1:** run all three baselines and all five Complexa methods
on the same target at the same GPU-hour ceiling in one session. This is what
`subtasks8.md` §1 is working toward.

**Blocker 2 — The evaluator is in-loop for two of the three baselines.**
BindCraft and AlphaDesign optimise against AF2. Our evaluator is also AF2.
Scoring them with AF2 measures how hard they pushed on that predictor —
circular by construction. This blocker does not clear with a rerun alone.

**To close Blocker 2:** add a held-out evaluator that is neither AF2-class
nor Boltz (`ENDPOINT_SCOPE_RULING.md` option 2). This is independent of
Blocker 1 and requires a separate design decision.

Note: `analysis/Analysis_of_AI_results.md` open item 5 previously cited only
Blocker 2 as the reason these six questions are open. Both blockers are real;
the documents now agree.

### Gap 5 — One seed per pair

No within-cell replication exists. VEGFA's entire result is 4 unique designs
across all methods combined. No gap between methods has an error bar.

**To close:** run each pair with at least 3 seeds and report mean ± SD.
Cost is roughly 3× the current per-pair charge.

---

## Summary — what to quote when referring to the current best

| Attribute | Value | Source |
|---|---|---|
| Run | `runs/2026-10-25-opus5-complexa-v4/` | `README.md` |
| Model | Opus 5 | `README.md` |
| Brief | `agents-v5` (frozen 2026-10-20) + `complexa-v4` (frozen 2026-10-22) | `README.md` |
| Hardware | NVIDIA H200, CUDA 12.4, fp32 storage TF32 matmul | `README.md` |
| Budget used | 15.9144 of 30 GPU-hours | `RESULTS.md §4` |
| Scope | 3 targets × 5 methods = 15 pairs, all complete | `README.md` |
| Central finding | No single best method; independent sampling collapses with difficulty | `RESULTS.md §2` |
| Coverage limits | n = 3 targets, 1 hard, 1 seed per pair, no baseline comparison | `RESULTS.md §2` |

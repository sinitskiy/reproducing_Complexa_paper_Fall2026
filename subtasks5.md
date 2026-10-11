# Subtasks, Week 5 (Reproducing Complexa, Didi et al. ICLR 2026)

**Week 4 outcome this is built on:** two runs reached AF2 scoring, the first time on this project.
Of the twelve key questions, three moved to `+`, three to partial, and six did not move at all.
The six share one cause rather than six: no baseline tool has been run in any week of this project,
and BindCraft, BoltzDesign1 or AlphaDesign appear in every one of them. The guardrails were issued
for the first time and two of the three scored rules held. Week 3 was blocked on evaluation; week 4
was blocked on scope.

**How to use this file.** Numbering follows weeks 3 and 4. Put your name under the item you take.
An empty **Claimed by:** means the item is open. HW5A asks each of us for our own 2-3 sentence
subtask, so if what you want to work on is not listed, add it as a new item rather than bending one
of these to fit — this is a draft of where the project needs hands, not a closed list.

Deadlines below are proposals, pending AVS's review on Saturday night.

---

## 0. Blocking, before anything else

### 0.1 Resolve the AGENTS.md vs EVALUATION_PROTOCOL.md conflict — Sun

Carried over from week 4, where it was item 0.1 and did not get resolved. It has become more
urgent rather than less. Every `+` in the week-4 table assumes the `AGENTS.md` endpoint; if
`EVALUATION_PROTOCOL.md` governs instead, its seven-criterion endpoint is not what either run
measured, and that table needs rewriting rather than re-scoring. Gates §2 and §4.

**Claimed by:** Jiahe Cao

---

## 1. Baselines — the largest single unlock this week

Six of the twelve questions (1, 4, 7, 8, 11, 12) are blocked on exactly one thing: no baseline has
ever been run here. One baseline on one target moves more of the grid than another Complexa sweep
would. Scope is deliberately small — getting any baseline to produce a scored design beats getting
all three half-installed.

### 1.1 BindCraft on one target, end to end — Tue

Install, run on a single target from the 19, score it through the same AF2 pipeline the Complexa
runs use. Document what broke.

**Claimed by:**

### 1.2 BoltzDesign1 on one target, end to end — Tue

Same shape as 1.1. `AGENTS.md` specifies `use_msa=true` for protein targets and disabling its
built-in filter.

**Claimed by:**

### 1.3 AlphaDesign on one target, end to end — Tue

Same shape as 1.1, with one correction already on record: `AGENTS.md` says the source is a public
Zenodo release, and it is not. Both Zenodo records under that name are MD/Rosetta trajectory data.
The code is `github.com/mjendrusch/alpha-design` at `bd6dddc8`, where `design_max_iter=200` is
already the script's default. See `AGENTIC_RUN_ANATOMY.md`.

**Claimed by:**

### 1.4 Hold the baseline runs to the matched-compute definition we already have — Mon

`EVALUATION_PROTOCOL.md` section 2 defines this precisely: GPU-seconds on one pinned SKU,
single-tenant, charged end to end, with failed trajectories, retries and every in-loop verifier
call counted, and only held-out evaluation, one-time setup and shared target preprocessing
excluded. The work is making the §1 baselines report their spend in those terms from the start.
Week 4 reported 13.2 GPU-hours summed over cells without that breakdown, and a comparison
reconstructed from wall clock afterwards is the exact failure section 2.3 is about.

**Claimed by:**

---

## 2. Reproducibility of the numbers we already have

Week 4's analysis found that no success count in this project is currently reproducible by a second
party. That sits above any individual cell in the scoring table, because it applies to all of them.

### 2.1 Pre-register the duplicate-collapse rule — Mon

Three incompatible clustering rules sit in this repo (leader clustering at 1 Angstrom
Kabsch-aligned RMSD, single linkage at TM-score 0.6, single linkage at TM-score 0.5), the threshold
the 2026-10-07 run actually used was chosen with no external source, and neither the cluster
membership table nor any structure from that run was archived. I will pre-register one
identity-and-similarity cutoff with a cited basis, as `EVALUATION_PROTOCOL.md` section 3.6
requires, and re-derive the week-4 unique counts under the registered rule to report which of the
three `+` scores survive it.

**Claimed by:** Jiahe Cao

### 2.2 Add cluster membership and folded structures to the brief's archival list — Mon

The companion to 2.1 on the brief side. The 2026-10-07 run archived neither
`unique_successes_tmalign.csv` nor a single PDB, so its counts cannot be recomputed by anyone,
including the operator who produced them. Small item, pairs naturally with 2.1 or 2.3.

**Claimed by:** Jiahe Cao

### 2.3 Why R2 was issued and not honoured — Mon

`external_reads.log` is named in both week-4 briefs and neither run produced it. R2 is the
directory-isolation rule, and undisclosed inheritance from a sibling folder was week 3's single
most consequential finding, so this is the guardrail failure that matters most. Worth one diagnosis
and one line in next week's brief about where that log goes, rather than being recorded as a run
failure.

**Claimed by:** Vishak Shashikumar

---

## 3. Runs — Mon 10pm → Wed 4pm

### 3.1 Week-5 agentic run

Shape depends on 0.1 and on whether §1 lands. Hold until the subtask list is approved.

**Claimed by:**

### 3.2 Score the 2026-10-03 gpt5-high run

That run is week-3-shaped and still unscored. Preference is to amend
`Analysis_of_AI_results_week3.md` rather than add a non-GPU column to the week-4 table, since it
reached no GPU and the week-4 columns are about runs that did.

**Claimed by:**

---

## 4. Analysis — Wed 4pm → Thu 11am

### 4.1 Week-5 agentic runs analysis

Same table shape as weeks 3 and 4. If §1 produces a baseline, this is the first week the six
blocked questions can be scored at all.

**Claimed by:**

### 4.2 Scientific evaluation of week-5 runs

**Claimed by:**

---

## Parallel and unblocked

Nothing below waits on anything above.

### 5. Project-specific questions for Takeda

**Claimed by:** Everyone

### 6. Run manual for bio students

Continue updating the run documentation against the week-4 runs, which are the first that actually
reached a GPU and therefore the first worth documenting.

**Claimed by:**

---

## Dependency summary

```
0.1 ──> 2.x (what counts as success)
    └─> 4.x (what the table measures)

1.1 / 1.2 / 1.3 ──> 4.1 (unblocks Q1, Q4, Q7, Q8, Q11, Q12)
1.4 ────────────┘

2.1 ──> 2.2
    └─> 4.1 (which week-4 "+" scores survive)

3.1 ──> 4.1 ──> 4.2
3.2 ──> week-3 analysis (separate file)

5, 6  [independent]
```

---

### 7. Create basic guide on structural and chemical feasibility markers in protein binder design as reference for results of Agentic AI runs.

Develop quick guide describing characteristics for viable proteins based on known physical and chemical properties for target list. Explain features
using language suitable for AI cohort.

**Claimed by:** Kevar Griffin/Jeziel Auguste

---

*Drafted by Jiahe Cao, Oct 10, from the week-4 open items. Deadlines and scope are proposals for
AVS to adjust.*

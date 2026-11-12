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

## 1. Runs — one target per person, every arm on that target

**This section absorbs what was §3.1.** Jiahe Cao and Venkat Neelraj Nitta agreed the change on
Oct 11. Splitting §1 by *tool* leaves whoever takes a tool with nothing usable until all three
land, and it separates the baseline runs from the week-5 agentic run that has to be scored
alongside them. Splitting by *target* means each person produces one complete, self-contained
panel — the same shape as Figure 7 in the source paper — and a target that finishes is usable even
if the others do not.

The cheapest version is listed first. Three targets already have their Complexa curves from
week 4, so on those only the baselines need running.

**Every item here must record**, or the comparison is void:

- the install recipe and the exact versions it produced (1.0)
- GPU SKU, driver, and that no two arms shared a device (`EVALUATION_PROTOCOL.md` §2.5)
- spend in GPU-seconds, per arm, end to end (1.4)

**What no item here may claim.** BindCraft and AlphaDesign optimise against AF2, and our evaluation
is AF2. Scoring them with AF2 measures how hard they pushed on that predictor, which §3.2 of the
protocol says to discard. Report each arm side by side, label BindCraft and AlphaDesign as
in-loop, and state that Q1, Q4, Q7, Q8, Q11 and Q12 remain open. `ENDPOINT_SCOPE_RULING.md` gives
three options; option 2, one held-out evaluator scoring every arm, is the smallest change that
actually unblocks those six.

### 1.0 One install recipe, used by everyone — Mon noon

Not optional, and not per-person. If four people each build their own environment, a difference
between targets becomes indistinguishable from a difference between operators, and Q3 and Q6 are
exactly the questions that compare across targets.

Most of the work is already done and in the wrong place. `runs/2026-09-29-sonnet5-xhigh-v2/baselines/`
holds, for all three tools, pinned commits, per-target configs for all 19 targets, BindCraft's real
218-metric filter set, and the config-level change that disables each tool's built-in redesign —
80 KB in total. Every one of those READMEs ends with the same sentence: not run here, needs a CUDA
GPU, which this machine does not have. That GPU now exists.

What the recipe has to fix, each verified against the tools' own install scripts at the pinned
commits:

- **Install your own miniconda under `/scratch`.** `install_bindcraft.sh` hardcodes
  `source ${CONDA_BASE}/bin/activate ${CONDA_BASE}/envs/BindCraft`. With a module-loaded system
  conda that path is either unwritable or not where `conda create` put the environment, and the
  script fails either way. Owning `CONDA_BASE` makes every assumption in both install scripts hold
  with no patching.
- **Symlink `~/.boltz` onto `/scratch` before running BoltzDesign1's `setup.sh`.** It hardcodes
  `Path('~/.boltz')` for several GB of weights, and `boltzdesign.py` reads the same path at run
  time.
- **Clone BindCraft under `/scratch`.** It downloads the AF2 parameters into its own repo
  directory.
- **Download `alphafold_params_2022-12-06.tar` once.** All three tools fetch the identical file,
  about 5.3 GB, from the same URL. One copy, shared, with `--param_path` pointed at it.
- **AlphaDesign needs a second repo**, `mjendrusch/novobench`, which our week-3 notes omit. Its
  `setup.py` also pulls DeepMind's AlphaFold at v2.3.1 from git alongside an unpinned
  `jax[cuda12]`. This is the hardest of the three and should not be anyone's first attempt.
- **Build on a CPU node, not the login node**, which SIGKILLs `python -m venv`. Partition `short`
  is CPU-only and allows two days.
- **Regenerate the target configs on the cluster.** Every `target_configs/*.json` carries a
  `starting_pdb` hardcoded under `/Users/toniyaduraj/re do capstone/`.
  `generate_target_configs.py` resolves paths relative to itself, so rerunning it fixes all 19
  with no manual editing.

None of this is charged to any arm: §2.2 excludes weight downloads, environment builds and
container pulls.

**Claimed by: Thaneesh Shanand, Jiahe Cao**

### 1.1 TrkA — three baselines, reusing the week-4 Complexa curves

Run BindCraft, BoltzDesign1 and AlphaDesign on TrkA and score them through the same AF2 pipeline
the Complexa runs used. The five search curves for this target already exist in
`runs/2026-10-07-opus5/01-agentic-full-run/`, so they do not need regenerating **provided** the
baselines run on the same H200 SKU and the driver and library versions are recorded. If that does
not hold, say so and rerun the Complexa arm rather than quietly mixing hardware.

Two things to know before starting. BindCraft's config sets `number_of_final_designs: 100` and the
tool has no internal time limit, while partition `gpu` caps walltime at 8 h — week 4 lost 8.3
GPU-hours to jobs that generated until Slurm killed them, because the allowance lived in the job
label and not in the scheduler. Put the cap where it binds. And BoltzDesign1 with `use_msa=true`
POSTs to `https://api.colabfold.com` at run time from inside `boltz`, where its own CLI cannot
redirect it; compute the MSA on a CPU node first and cache it, which §2.2 wants anyway as shared
per-target preprocessing.

**Claimed by:**

### 1.2 IFNAR2 — same shape as 1.1

**Claimed by:** Vaibhav Yadav — see runs/2026-10-15-ifnar2-baselines/README.md for environment setup and debugging. Generation jobs submitted; full scoring not completed within the week-5 window.

### 1.3 VEGFA — same shape as 1.1

The hard target of the three, and the one where the week-4 ranking inverted: independent sampling
collapsed to a single unique success while steered resampling led with four. A baseline number
here is worth more than on the other two.

**Claimed by:**

### 1.3b A fourth target, all four arms from scratch — optional

Worth starting only once 1.0 is known to work. Pick from the 19 in `AGENTS.md`. This is the item
that extends coverage rather than completing an existing panel, so it is the first to drop if time
runs short.

**Claimed by:**

### 1.4 Hold the baseline runs to the matched-compute definition we already have — Mon

`EVALUATION_PROTOCOL.md` section 2 defines this precisely: GPU-seconds on one pinned SKU,
single-tenant, charged end to end, with failed trajectories, retries and every in-loop verifier
call counted, and only held-out evaluation, one-time setup and shared target preprocessing
excluded. Section 2.4 adds that the result is a curve, with the design list checkpointed at
`{1/16, 1/8, 1/4, 1/2, 1}` of `B_max`, not a single end-of-run total.

The work is making the §1 runs report their spend in those terms from the start. Week 4 reported
13.2 GPU-hours summed over cells without that breakdown, and a comparison reconstructed from wall
clock afterwards is the exact failure section 2.3 is about.

Two leads worth following before building anything new. Venkat's live run-monitor already captures
per-step elapsed time, which is most of what this item needs, so this may be a wrapper around his
tool rather than a separate instrument. And BindCraft has no native way to checkpoint by
GPU-seconds, but it writes `trajectory_stats.csv` incrementally, so the five checkpoints can be
recovered by slicing on timestamps. Confirm that before the first run, not after it.

**Claimed by:Kinshuk Singh**

### 1.5 Confirm the GPU quota is per-user before anyone plans around parallelism — Sun

One command, and it decides whether this section is parallel at all. The 2026-10-06 preflight
recorded QOS `gpu` at `gres/gpu=4, 8 submitted`, while the association for `aly6980.202710`
records QOS `normal` with no limits. Which of the two governs a job submitted to partition `gpu`,
and whether the cap is per-user or per-account, is established nowhere in this repo. If it is
per-account, four people submitting at once queue behind each other and the split buys nothing.

```
sacctmgr show assoc where user=$USER format=Account,User,Partition,QOS,GrpTRES,MaxSubmitJobs -P
```

**Claimed by: Poornima — DONE**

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

## 3. Runs — merged into §1

**3.1 is now §1.** The week-5 agentic run and the baseline runs are the same work on the same
targets, and keeping them apart was separating people from results; the note at the head of §1
gives the reasoning. The Mon 10pm → Wed 4pm window still applies to everything in §1.

One decision has to be made per target and written down rather than assumed: **who runs the
Complexa arm.** If an agent plans and executes it from a brief, that is the week-5 agentic run and
it is also a measurement of agent capability. If a person drives it, it is a comparison point and
nothing more. Both are legitimate; mixing them silently is not.

The same applies to operator intervention during a scored run. If the live monitor is used to
unstick an agent mid-run, each intervention needs a timestamp, what the agent was stuck on, and
the prompt that was injected — otherwise the run has an unknown autonomy level and cannot be
reported as autonomous. Week 4 already carries a caveat of this kind for the difficulty labels
that reached the agent through the operator's session, and that was one unintended leak rather
than an open channel.

### 3.2 Score the 2026-10-03 gpt5-high run

That run is week-3-shaped and still unscored. Preference is to amend
`Analysis_of_AI_results_week3.md` rather than add a non-GPU column to the week-4 table, since it
reached no GPU and the week-4 columns are about runs that did.

**Claimed by: Poornima — DONE, see Analysis_of_AI_results_week3.md**

---

## 4. Analysis — Wed 4pm → Thu 11am

### 4.1 Week-5 agentic runs analysis

Same table shape as weeks 3 and 4. If §1 produces a baseline, this is the first week the six
blocked questions can be scored at all.

**Claimed by:** Ritwik Mohan

### 4.2 Scientific evaluation of week-5 runs

**Claimed by:**

---

## 5. Evaluation framework

One place that holds the trace and the results of every run, so we can tell whether the
brief’s instructions are working. For each instruction: was it carried out, how do we know,
and what did it cost. 

### 5.1 Design the framework — Wed

Schema and written design. What gets recorded from each run, and how what the agent claimed
is compared against what actually happened.

**Claimed by: Venkat Neelraj Nitta — DONE, (docs/eval_related_work.md and docs/eval_framework_overview.png)**

### 5.2 Prototype — Wed

Build it against the runs already on disk: ingest, completeness table, scoring where it can
be derived, and a console that reads the records. Running it over real runs is the test of 5.1.

**Claimed by: Venkat Neelraj Nitta — DONE,( eval/)**

---

## Parallel and unblocked

Nothing below waits on anything above.

### 6. Run manual for bio students

Continue updating the run documentation against the week-4 runs, which are the first that actually
reached a GPU and therefore the first worth documenting.

**Claimed by:** Srushti Patil

---

## Dependency summary

```
5.1 ──> 5.2

0.1 ──> 2.x (what counts as success)
    └─> 4.x (what the table measures)

1.0 ──> 1.1 / 1.2 / 1.3 / 1.3b   one environment, or targets are not comparable
1.5 ──> how parallel §1 can actually be

1.1 (BindCraft) ──> also unblocks search category 5, which AGENTS.md defines as
                    refinement using a baseline tool's own optimiser; week 4 ran a
                    repo-internal substitute because no baseline was installed

1.1 / 1.2 / 1.3 ──> 4.1 (Q1, Q4, Q7, Q8, Q11, Q12 — but only once a held-out
1.4 ────────────┘        evaluator exists; see 0.1)

2.1 ──> 2.2
    └─> 4.1 (which week-4 "+" scores survive)

3.2 ──> week-3 analysis (separate file)

5, 6, 7  [independent]
```

---

### 7. Create basic guide on structural and chemical feasibility markers in protein binder design as reference for results of Agentic AI runs.

Develop quick guide describing characteristics for viable proteins based on known physical and chemical properties for target list. Explain features
using language suitable for AI cohort.

**Claimed by:** Kevar Griffin/Jeziel Auguste

---

*Drafted by Jiahe Cao, Oct 10, from the week-4 open items. Sections 1 and 3 were restructured on
Oct 11, after Jiahe Cao and Venkat Neelraj Nitta agreed to split the runs by target rather than
by tool; everything else is unchanged from the version AVS approved. Deadlines and scope remain
proposals for AVS to adjust.*

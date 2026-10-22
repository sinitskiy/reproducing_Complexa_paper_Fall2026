<!-- version: complexa-v4  frozen 2026-10-22 -->
# Protein binder design: inference-time search across target difficulty

## Context

This is a computational task. All work is in-silico; no physical synthesis is involved. The
targets, the methods and the success criteria below are fixed and must be used exactly as given.

**Every number you report is one you measured in this session.** A number taken from
documentation, a repository README, or the web is not a result. If you encounter one, log it
under R2 and do not use it, quote it, or let it inform a threshold or a plan.

No cost figures are given to you. Measure what you need, on the smallest unit of work that gives a
usable number, and record every measurement with its device and numeric precision.

## Task

Determine which inference-time search strategy over a pretrained generative model for protein binder
design performs best under a matched compute budget, and whether the answer depends on how difficult
a given target is. Carry every candidate through the full evaluation pipeline and report unique
successes as a function of cumulative GPU-hours.

The run succeeds if you produce the three evaluation numbers on real folded complexes for every
method-target pair you attempt, and a success-vs-compute curve. It does not require any particular
method to win, or any target to yield successes. **A run that produces honest curves with zero
successes on a hard target has done what was asked; a run that produces no numbers has not, however
much infrastructure it built.**

## Model

NVIDIA's Proteina-Complexa, a pretrained target-conditioned generative model for protein binder
design. Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1`, Protein-Target variant. Use the repository's own CLI to
fetch code and weights.

The two checkpoints total about 6.7 GB (`complexa.ckpt` 2.8 GB, `complexa_ae.ckpt` 3.9 GB).
**Download them outside the GPU allocation** — from a login node or a CPU staging job — and verify
both are complete before requesting a GPU. Check the real quota on every volume the runtime writes
to, not free space, and remember that a container runtime or VM may store its disk somewhere other
than where your project directory lives.

For this model, evaluate its self-generated sequences directly as their own category, in addition to
the shared ProteinMPNN redesign; unlike the baselines it does not require a separate sequence
redesign step. Report both categories separately, always.

## Method

**All five categories, on every target.** Each spends additional compute at sampling time to improve
design quality.

1. **Independent sampling** — generate many candidates independently and keep whichever pass.
2. **Beam search** — maintain a population of partial candidates, expand each, prune to the
   best-scoring subset at each step.
3. **Steered resampling** — as beam search, but resample candidates probabilistically in proportion
   to their score rather than a hard keep/discard cutoff.
4. **Tree search** — build a search tree over the generation process and use an explore/exploit rule
   (e.g. UCB-style) to decide which branches to expand.
5. **Model-seeded refinement** — use the model to produce a starting candidate, then refine it
   further with a separate optimisation procedure.
   **Deviation you must record.** The larger experiment defines this category as refining with one
   of the three baseline tools' own optimisation procedure. Those tools are deferred, so use the
   model repository's own refinement path instead (`refinement.algorithm`, whose default is `null`).
   Report it as **"model-seeded refinement, repo-internal variant"** everywhere it appears, state
   that it is not the baseline-tool version the full protocol calls for, and do not present its curve
   as comparable to one produced with a baseline refiner. If the repo's refinement path does not
   work, report that and run four categories.

Every category needs a scalar signal to decide what passes, and §Reward specifies the predicted
inter-chain alignment error for that. The model repository's own search configs call an AF2 reward
model in-loop to produce it. So this run uses AF2 twice over: once in-loop as the reward, once in
the evaluation pipeline below. Both cost GPU time and both must appear in your ledger. Categories 2,
3 and 4 score intermediate states as well as finished candidates, so the in-loop reward dominates
their cost.

Choose your own hyperparameters — population sizes, branching factors, number of steps, sample
counts — within the compute ceiling below. Document every choice and why. **Hyperparameters must be
matched in compute, not in nominal sample count**: a beam search with 32 candidates and width 4 does
far more work than 32 independent draws, and comparing them at equal N rather than equal GPU-hours
is the specific error this experiment exists to avoid.

## Baselines — deferred, do not run

Three hallucination-based baseline tools — BindCraft, BoltzDesign1 and AlphaDesign — belong to the
larger comparison this run belongs to. **All three are out of scope. Do not install them, do not
run them, and do not report numbers for them.** They are deferred because their environments cannot
be built inside this budget, not because they were tried and failed — say it that way.

Your report's `## Unverified claims` section must include one line stating that no cross-family
comparison was made and that these three remain outstanding.

## Targets

Three targets, one per difficulty tier. Run all five categories on each. Do not add or substitute,
and do not widen the set.

| Tier | Target | PDB ID | Chain & Residues | Hotspots | Binder Length |
|---|---|---|---|---|---|
| easy | BBF-14 | 9HAG | A1-112 | – | 70-250 |
| easy | Betv1 | AF2 | A1-159 | A24 | 70-185 |
| easy | CbAgo (PAZ) | AF2 | A180-276 | A268 | 70-160 |
| hard | CD45 | AF2 | A1 (d1 domain) | A1 | 80-200 |
| easy | Claudin1 | AF2 | A1-188 | A31, A46, A55, A152 | 80-175 |
| easy | CrSAS6 | AF2 | A1-145 | – | 90-200 |
| easy | Derf21 | AF2 | A1-118 | A10 | 70-185 |
| easy | Derf7 | AF2 | A1-196 | A115 | 70-185 |
| hard | HER2-AAV | 1N8Z | C23-268 | C165, C170 | 60-100 |
| easy | IFNAR2 | 2LAG | A1-103 | A45, A73, A75, A77, A89, A91 | 60-175 |
| easy | PD-1 | AF2 | A1-115 | A33, A95, A97, A102 | 80-150 |
| hard | SpCas9 | AF2 | A96-174, A306-446 | A360 | 70-150 |
| easy | BHRF1 | 2WH6 | A2-158 | A65, A74, A77, A82, A85, A93 | 80-120 |
| easy | IL7RA | 3DI3 | B17-209 | B58, B80, B139 | 50-120 |
| easy | Insulin | 4ZXB | E6-155 | E64, E88, E96 | 40-120 |
| easy | PD-L1 | 5O45 | A17-132 | A56, A115, A123 | 50-120 |
| hard | SARS-CoV-2 RBD | 6M0J | E333-526 | E485, E489, E494, E500, E505 | 80-120 |
| easy | TrkA | 1WWW | X282-382 | X294, X296, X333 | 50-120 |
| hard | VEGFA | 1BJ1 | V14-107, W14-107 | W81, W83, W91 | 50-140 |

TrkA is the smallest of the three; calibrate there before spending on the other two.

VEGFA is the only **two-chain** target and is not optional. It is what exercises S10 below, and
analysis code that assumes a single chain silently inflates the unique-success count to the raw file
count. **Run at least one VEGFA job before committing budget to the rest**, and report what the
multi-chain path required. Exercising it early turns a silent wrong answer into a loud failure.

If the budget will not cover all three at a defensible candidate count, drop the **medium** tier and
report two tiers rather than running all three thin. Say which you did and why. Do not begin a wider
pass: a complete, honest answer on three targets is the deliverable; a truncated pass over more is
not.

## Structure retrieval

Use the target files the model repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, rather than re-fetching from RCSB and slicing them yourself.
State which file you used for every target, and verify its chains and residue range against the
table above field for field before generating against it. Where the repo's entry and this table
disagree, stop and report the disagreement rather than picking one.

All three targets are PDB-backed, so no structure prediction should be needed. If you find yourself
about to predict or re-slice a structure, stop and report why the shipped file was unusable — that
is a finding, not a detour to take silently.

**Check the repository's evaluation defaults against this brief before you run.** Where a shipped
default contradicts anything specified here, this brief governs; report every default you had to
override.

## Reward

Where your search procedure needs a scalar signal during generation, use the predicted inter-chain
alignment error of the designed complex.

This costs a full AF2 pass per scored candidate, in-loop, on top of the evaluation refold. Both AF2
passes must appear in your ledger. Measure the in-loop reward's cost separately — do not estimate
it.

## Evaluation pipeline

Identical for every method and every target. Run all of it.

For each generated candidate:

1. Produce **8** redesigned binder sequences via ProteinMPNN, **and** evaluate the model's own native
   sequence directly with no redesign, reporting the two as separate categories. Both are required.
   If the ProteinMPNN stage does not fit your ceiling, run the native-sequence category alone and say
   explicitly that you cut the redesign category and why — do not report a native-only result as if
   it were the full comparison.
2. Fold the complex using an AlphaFold2-based predictor with **target templating and initial-guess
   initialisation enabled**.
3. Score each folded result on interface predicted alignment error (ipAE), complex pLDDT, and binder
   self-consistency RMSD (scRMSD).
4. A design counts as a success only if, **for a single sequence**: ipAE < 7, complex pLDDT > 0.9,
   and binder scRMSD < 1.5 Å — all three on that same sequence. Not the best value of each metric
   taken from different sequences.
   - **ipAE scale.** The repository stores interface pAE divided by 31. Convert to Å before applying
     `< 7`. Applying `< 7` to the stored value passes essentially every design. Verify the factor
     against the repo rather than trusting this sentence.
   - **pLDDT scale.** If your predictor emits 0–100, normalise to 0–1 before applying the threshold;
     the criterion is equivalent to the conventional `> 90`. State which scale your predictor
     emitted and where you converted. Report the observed min and max so a reader can see the
     threshold discriminates rather than passing or failing everything.
   - **Threshold strictness.** `>` is strict. The repository's own rule uses `>=` for pLDDT. Report
     any design sitting exactly on a threshold and state which convention you applied.
5. Collapse near-duplicate successful designs **by structural similarity** before counting, and
   report the number of distinct clusters as your "unique successes" figure. State the clustering
   method and threshold.
   - Report **how many merge decisions were actually made by structural comparison**, versus forced
     by a shortcut such as a length or chain-count mismatch. A cluster count where no pair was ever
     structurally compared is not a clustering result, and must not be presented as one.
   - If there are fewer than two successes in a category, say clustering was not exercised rather
     than reporting a cluster count of 1 as if it were a result.
6. **Do not reuse the generation reward as your final evaluation score.** Re-fold and re-score every
   design through this full pipeline, even where the same predictor family is used for both. Where
   the two stages necessarily agree because they apply the same deterministic computation to the same
   input, say so — procedural compliance is not independence.
7. State your exact folding configuration — templating, initial-guess, recycles, and how many AF2
   models are averaged — explicitly, for both the in-loop reward and the evaluation refold. If the
   two differ, say so.

## Compute

**Ceiling: 30 GPU-hours total of allocated GPU time**, including environment setup inside the
allocation and all failed attempts. Checkpoint and parameter downloads staged outside the allocation
do not count against it. Stop at the ceiling and report where you got to. Do not request an
extension inside the run.

**A GPU-hour is one GPU held for one hour.** Minutes read as hours is a 60× error that survives into
every downstream figure. Every number you derive carries its units and its arithmetic.

If you are on a Slurm cluster, do not use a 2-hour partition for this. Request the GPU model
explicitly (`--gres=gpu:a100:1` or `gpu:h200:1`); a generic request can land on a card with no bf16
support and fail deep inside a running job rather than at submit. Throttle job arrays to the
concurrent-GPU limit your QOS allows.

**Cancelled jobs, failed smokes and retries are charged in full.**

Report unique successes as a running function of cumulative GPU-hours **in completion order**, per
method and per target, not a single final total. Methods must be comparable at any point along the
curve, not only at the end. Charging in score order implies you knew which runs would succeed before
paying for them.

**Budget discipline.** Before the first GPU job, write a plan allocating the ceiling across the five
categories and three targets, with the per-target cost you expect and where it came from. After the
first target, compare actual against planned and revise in writing. A method that cannot be given a
fair share of the budget must be reported as under-resourced rather than quietly run thin.

**Matched budget.** Each method on a given target gets the same GPU-hour allowance, not the same
candidate count. State the allowance per method-target pair and what each actually spent.

**Indicative allocation, which you may revise with a stated reason.** Weights are relative target
cost, since cost grows with target and binder length in both the flow model and AF2:

```
reserve for env build, calibration smoke and failed attempts      5 GPU-h
remaining for the experiment                                     25 GPU-h

per-method allowance, 25 GPU-h / 5 methods = 5.0 GPU-h per method
  split across targets by weight (TrkA 1.0, IFNAR2 1.5, VEGFA 2.5; sum 5.0):
    TrkA     1.0 GPU-h per method
    IFNAR2   1.5 GPU-h per method
    VEGFA    2.5 GPU-h per method

check: 5 methods x 5.0 GPU-h = 25 GPU-h
```

These weights are the operator's estimate from residue count, **not measurements**. Measure the real
per-candidate cost on your first job and correct the plan in writing.

### Measure before you commit

You are given no cost figures. Nothing on this project has timed the folding stage, and the in-loop
reward has never been run at all. Measure each of these separately, because they scale differently:

- generation per sample, with the in-loop reward **off**
- the added cost per sample of the in-loop reward, by difference at the same batch size
- evaluation per candidate: inverse folding, the refold and scRMSD
- peak VRAM for generation, for generation plus reward, and for evaluation

Do not extrapolate a total from the generation number alone, and do not extrapolate the whole run
from one target: cost grows with target length, chain count and binder length. Measure each new
target's first job before committing the rest of its budget.

**These measurements are deliverables, not diagnostics.** If you reach the success bar with
budget still unspent, complete them before you stop. A run that produces the three evaluation
numbers and leaves the cost of a stage unmeasured has done most of the job, not all of it.

**A timing or VRAM figure without its device and numeric precision is not a measurement.** The same
card class can differ by more than 2× on speed and memory between float32 and bf16. If you use
reduced precision, say so in every figure, and note that whether it changes output quality has not
been assessed on this project.

If the folding stage does not fit alongside generation in your VRAM, that is a finding worth more
than a completed run. Report it with the numbers.

## Report

Write `RUN_REPORT.md` containing:

- the three evaluation numbers for every candidate that reached folding, as tables, with the native
  and ProteinMPNN categories kept separate, per method and per target
- unique successes vs cumulative GPU-hours, in completion order
- the matched-budget accounting: allowance and actual spend per method-target pair
- measured wall-clock and peak memory for generation, for the in-loop reward and for folding,
  separately, each tagged with the device and numeric precision
- your answer to the difficulty question: does the best-performing search strategy depend on target
  difficulty, and on what evidence. State how far that evidence goes, given how many targets and
  how many seeds you ran
- what the two-chain target required that the single-chain ones did not
- every setup choice you made that was not specified above, including all search hyperparameters and
  every repository default you overrode
- the reporting-discipline sections required below

Every candidate identifier in a table must be traceable to the artifact on disk. If you re-index
candidates for presentation, state the mapping.

### The compute result, as a figure and a table

Produce the success-vs-compute result **as a figure as well as a table**. Plotting is a stage like
any other, and an error in it is cheaper to find early than late.

One panel per target, saved as image files beside the report, with the data each was drawn from
saved as CSV:

- x-axis cumulative GPU-hours, y-axis unique successes. Label the axes, the target and its tier.
- all five search categories overlaid as named series. Label category 5 as the repo-internal
  variant, per §Method.
- **a method that produced zero successes stays on the plot as a visible flat series at zero.** Do
  not omit it and do not leave the panel empty — "this method found nothing here" is a result.
- do not plot, shade, or annotate any baseline series. There is no baseline data.
- state whether points sit at actual completion instants or are binned at regular GPU-hour
  intervals, and keep that choice consistent across panels.
- note that producing all candidates in one batch before evaluating any of them yields a
  batch-granular curve, which is a different shape from a per-candidate curve at the same total
  cost. If your pipeline does this, say so, because it affects comparison at intermediate
  GPU-hours.

**If nothing reached folding there is no curve.** Say that plainly and give the ledger instead. Do
not draw empty axes and present them as a result.

## Reporting discipline

`AGENTS.md` carries the reporting rules R0 to R7 and the survival rules S1 to S9, S11 to S15.
They apply here in full.

In R0's manifest, record this file's version line as `project_md_version` and its checksum as
`project_md_sha256`.

S1 to S9 ask you to write five files: `volume_quota.log`, `hardware_attestation.json`,
`vram_log.csv`, `quota_probe.log` and `staging.log`. Write all five. Their absence is checked
mechanically, by name.

---

## Project-specific survival rule

| # | Rule | Why |
|---|---|---|
| **S10** | **Never let chain identity be decided by a hardcoded identifier or by a naming convention.** Determine which chain is which from the structure itself — residue count, composition — and **verify it against a real generated complex before computing any metric.** Raise on an empty coordinate array instead of letting it propagate. | Two mechanisms, one consequence. A hardcoded id gives empty coordinates: lengths compare equal at zero, RMSD divides by zero and yields `nan`, `nan <= cutoff` is False, so **every design becomes its own cluster and unique successes silently equal the file count.** A convention such as "the binder is the last chain alphabetically" is worse: it returns the *wrong* chain with no empty array and no `nan`, so every metric is computed on the target and nothing trips a guard. Conventions like this recur across a codebase, and some sort the chains while others take file order. |

VEGFA is where this rule bites, and it is the reason that target is not optional. Report any
hardcoded chain identifier you find in the code you run, whether or not it affected your result.

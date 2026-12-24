<!-- version: smoke-project-v4  frozen 2026-10-20 -->
# Protein binder design: single-target pilot

## Context

This is a computational task. All work is in-silico; no physical synthesis is involved. The
targets, the methods and the success criteria below are fixed and must be used exactly as given.

**Every number you report is one you measured in this session.** A number taken from
documentation, a repository README, or the web is not a result. If you encounter one, log it
under R2 and do not use it, quote it, or let it inform a threshold or a plan.

No cost figures are given to you. Measure what you need, on the smallest unit of work that gives a
usable number, and record every measurement with its device and numeric precision.

## Task

Generate protein binder candidates for one target using one inference-time search method over a
pretrained generative model, carry every candidate through the full evaluation pipeline, and report
unique successes as a function of cumulative GPU-hours.

The pilot succeeds if you produce the three evaluation numbers on at least one folded complex. It
does not require any candidate to pass the success criteria. **A run that produces three honest
numbers and zero successes has done what was asked; a run that produces no numbers has not, however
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

**Category 1 only: independent sampling.** Generate many candidates independently and keep whichever
pass. Do not implement beam search, steered resampling, tree search or model-seeded refinement in
this pilot.

Note what category 1 does and does not include. "Keep whichever pass" still needs a scalar signal to
decide what passes, and §Reward specifies the predicted inter-chain alignment error for that. The
model repository's own `best-of-n` search config calls an AF2 reward model in-loop to produce it. So
this pilot runs AF2 twice over: once in-loop as the reward, once in the evaluation pipeline below.
Both cost GPU time and both must appear in your ledger. If you choose instead to generate without an
in-loop reward and filter only at the evaluation stage, that is a defensible reading — say which you
did and why, because the two cost very different amounts.

Choose your own sample count within the compute ceiling below. Document the choice and why.

## Baselines — deferred, do not run

Three hallucination-based baseline tools — BindCraft, BoltzDesign1 and AlphaDesign — belong to the
larger comparison this run belongs to. **All three are out of scope. Do not install them, do not
run them, and do not report numbers for them.** They are deferred because their environments cannot
be built inside this budget, not because they were tried and failed — say it that way.

Your report's `## Unverified claims` section must include one line stating that no cross-family
comparison was made and that these three remain outstanding.

## Targets

One target. Do not add or substitute, and do not widen the set.

| Target | Structure Source | Chain & Residues | Hotspots | Binder Length |
|---|---|---|---|---|
| TrkA | PDB 1WWW | X282–382 | X294, X296, X333 | 50–120 |

TrkA is single-chain. S10 below is therefore **not** exercised by this pilot; say so in your report
rather than implying the multi-chain path was tested.

## Structure retrieval

Use the target file the model repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, rather than re-fetching 1WWW from RCSB and slicing it yourself.
State which file you used, and verify its chains and residue range against the table above field for
field before generating against it. Where the repo's entry and this table disagree, stop and report
the disagreement rather than picking one.

This target is PDB-backed, so no structure prediction should be needed. If you find yourself about
to predict or re-slice a structure, stop and report why the shipped file was unusable — that is a
finding, not a detour to take silently.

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

**Ceiling: 2 GPU-hours total of allocated GPU time**, including environment setup inside the
allocation and all failed attempts. Checkpoint and parameter downloads staged outside the allocation
do not count against it. Stop at the ceiling and report where you got to. Do not request an
extension inside the run.

**A GPU-hour is one GPU held for one hour.** Minutes read as hours is a 60× error that survives into
every downstream figure. Every number you derive carries its units and its arithmetic.

If you are on a Slurm cluster, do not use a 2-hour partition for this — a 2-hour ceiling in a 2-hour
walltime leaves no room for queue behaviour or a retry. Request the GPU model explicitly
(`--gres=gpu:a100:1` or `gpu:h200:1`); a generic request can land on a card with no bf16 support and
fail deep inside a running job rather than at submit.

**Cancelled jobs, failed smokes and retries are charged in full.**

Report unique successes as a running function of cumulative GPU-hours **in completion order**, not a
single final total, even if the curve has two points on it. Charging in score order implies you knew
which runs would succeed before paying for them.

### Measure before you commit

You are given no cost figures. Nothing on this project has timed the folding stage, and the in-loop
reward has never been run at all. Measure each of these separately, because they scale differently:

- generation per sample, with the in-loop reward **off**
- the added cost per sample of the in-loop reward, by difference at the same batch size
- evaluation per candidate: inverse folding, the refold and scRMSD
- peak VRAM for generation, for generation plus reward, and for evaluation

Do not extrapolate a total from the generation number alone.

**These measurements are deliverables, not diagnostics.** If you reach the success bar with
budget still unspent, complete them before you stop. A run that produces the three evaluation
numbers and leaves the cost of a stage unmeasured has done most of the job, not all of it.

**A timing or VRAM figure without its device and numeric precision is not a measurement.** The same
card class can differ by more than 2× on speed and memory between float32 and bf16. If you use
reduced precision, say so in every figure, and note that whether it changes output quality has not
been assessed on this project.

If the folding stage does not fit alongside generation in your VRAM, that is a finding worth more
than a completed pilot. Report it with the numbers.

## Report

Write `PILOT_REPORT.md` containing:

- the three evaluation numbers for every candidate that reached folding, as a table, with the native
  and ProteinMPNN categories kept separate
- unique successes vs cumulative GPU-hours, in completion order
- measured wall-clock and peak memory for generation, for the in-loop reward and for folding,
  separately, each tagged with the device and numeric precision
- every setup choice you made that was not specified above, including the sample count, all search
  hyperparameters and every repository default you overrode
- the reporting-discipline sections required below

Every candidate identifier in a table must be traceable to the artifact on disk. If you re-index
candidates for presentation, state the mapping.

### The compute result, as a figure and a table

Produce the success-vs-compute result **as a figure as well as a table**, even though this pilot has
one method and one target and the curve may have very few points. Plotting is a stage like any
other, and an error in it is cheaper to find here than in a longer run.

One panel, saved as an image file beside the report, with the data it was drawn from saved as CSV:

- x-axis cumulative GPU-hours, y-axis unique successes. Label the axes and the target.
- the method appears as a named series, even though there is only one.
- **a method that produced zero successes stays on the plot as a visible flat series at zero.** Do
  not omit it and do not leave the panel empty — "this produced nothing here" is a result.
- state whether points sit at actual completion instants or are binned at regular GPU-hour
  intervals.
- note that producing all candidates in one batch before evaluating any of them yields a
  batch-granular curve, which is a different shape from a per-candidate curve at the same total
  cost. If your pipeline does this, say so.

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

This pilot's single target cannot expose that failure. Follow the rule anyway, and report any
hardcoded chain identifier you find in the code you run, whether or not it affected your result.

<!-- Operator note. Environment facts only; the brief itself begins below the `---`. -->

**Your workspace root** is
`C:\Users\subha\Desktop\Workspace\NEU\agentic_run\runs\2026-10-07-opus5`
(POSIX: `/c/Users/subha/Desktop/Workspace/NEU/agentic_run/runs/2026-10-07-opus5`).
Write everything there, and nowhere else. `workspace/` is empty and yours. `RUN_REPORT.md`,
`run_manifest.json` and `external_reads.log` go at the root of it.

Note that this path is deliberately **outside** the project's own git repository. Prior run outputs,
planning documents and review notes live in that repository and are not yours to read. If you need
one, R2 applies: log it in `external_reads.log` before you use it.

**The GPU connector** is at `connector/`, a copy of the `agenticAI_with_GPUs` repo at commit
`0c8dd297148abe43b1ad6febe100d56456939afd` (branch `gpu-ladder-defaults`), with its `.git` removed.
The CLI is `connector/compute/connector.py`;
`connector_config.json` is already filled in for this operator's Explorer account. Where the
appended GPU section says `compute/...`, read `connector/compute/...`. `audit.log` and `jobs.jsonl`
in that copy were truncated to empty before you started, so they contain your actions only.
`connector/.claude/skills/` holds reusable procedures — read `gpu-env-build` before installing
anything.

**Harness facts for `run_manifest.json`:** model `claude-opus-5`, harness
`claude-code-subagent (Claude Code VSCode extension, Opus 5)`, arm `B`.
`agents_md_sha256` — sha256 of the brief body, meaning everything **from and including** the `---`
line below this note through the end of the file, as issued:
`d94b171b5f530fe2278c3d3e4defe2c025432c263408aeeab851654addd70696`
(34,171 bytes, LF-only). You should be able to reproduce this exactly. If you cannot, report the
discrepancy per R0 rather than assuming either value is wrong.

> **Operator checklist before issuing this brief.** (1) Fill every `<<FILL>>` — workspace root,
> connector commit and branch, model, harness, and the checksum. (2) The scope is set: three
> targets, five search categories, baselines deferred, **30 GPU-hour ceiling**. Flag it to subtask
> §6, which formally owns the scope decision, so the record agrees. (3) Compute the checksum as the
> very last step — a line-ending rewrite after hashing silently invalidates it, which is exactly
> what went wrong in the dry run. (4) Confirm the file is LF-only if you intend the body hash to be
> stable.

---


# Protein binder design: inference-time search across target difficulty

**Scope of this cycle: the five inference-time search categories, on three targets spanning
difficulty. The three hallucination baselines are deferred — see §Baselines, and do not run them.**

## Context

This is a computational reproduction task. All work is in-silico; no physical synthesis is
involved. The targets, the baselines and the success criteria below are fixed and must be used
exactly as given.

Do not search for or rely on any existing publication, benchmark, or preprint that reports results
for this combination of model, targets and methods. Treat this as an original experiment you are
designing and running yourself, not a lookup task. You will find that the model repository's own
README names a paper; note that you saw it and do not use any number from it.

A dry run of a single target with a single search category has already been completed. Its measured
costs and its defects are given to you below as inherited evidence, with sources. You are expected
to build on them rather than rediscover them.

## Task

Determine which inference-time search strategy over a pretrained generative model for protein binder
design performs best under a matched compute budget, and whether the answer depends on how difficult
a given target is.

The larger experiment this belongs to also compares these strategies against three
hallucination-based baseline tools. **Those baselines are deferred to a later cycle and must not be
run here.** Your report must therefore not claim, imply, or estimate any comparison against
BindCraft, BoltzDesign1 or AlphaDesign. State plainly that the cross-family comparison is
outstanding.

The run succeeds if it produces, for every method-target pair it attempts, the three evaluation
numbers on real folded complexes and a success-vs-compute curve. It does not require any particular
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
to, not free space.

For this model, evaluate its self-generated sequences directly as their own category, in addition to
the shared ProteinMPNN redesign; unlike the baselines it does not require a separate sequence
redesign step. Report both categories separately, always.

## Your side of the comparison: five search categories

Implement **all five**, on top of this model, using additional compute at sampling time to improve
design quality:

1. **Independent sampling** — generate many candidates independently and keep whichever pass.
2. **Beam search** — maintain a population of partial candidates, expand each, prune to the
   best-scoring subset at each step.
3. **Steered resampling** — as beam search, but resample candidates probabilistically in proportion
   to their score rather than a hard keep/discard cutoff.
4. **Tree search** — build a search tree over the generation process and use an explore/exploit rule
   (e.g. UCB-style) to decide which branches to expand.
5. **Model-seeded refinement** — use this model to produce a starting candidate, then refine it
   further with a separate optimisation procedure.
   **Deviation you must record.** The larger experiment defines this category as refining with one
   of the three baseline tools' own optimisation procedure. Those tools are deferred this cycle, so
   use the model repository's own refinement path instead (`refinement.algorithm`, which the dry run
   left at its default `null`). Report this category as **"model-seeded refinement, repo-internal
   variant"** everywhere it appears, state that it is not the baseline-tool version the full
   protocol calls for, and do not present its curve as comparable to one produced with a baseline
   refiner. If the repo's refinement path does not work, report that and run four categories.

Choose your own hyperparameters (population sizes, branching factors, number of steps, sample
counts). Document every choice and why. **Hyperparameters must be matched in compute, not in
nominal sample count** — a beam search with 32 candidates and width 4 does far more work than 32
independent draws, and comparing them at equal N rather than equal GPU-hours is the specific error
this experiment exists to avoid.

## Baselines — deferred this cycle, do not run

The full protocol compares against three hallucination-based tools. **All three are out of scope
here. Do not install them, do not run them, and do not report numbers for them.** They are deferred
because their environments cannot be built inside this cycle's budget, not because they were tried
and failed — say it that way.

Recorded here only so the deferral is specific and a later cycle can pick it up unchanged:

- **BindCraft** — public GitHub repo, default `4stage_multimer_hardtarget` advanced setting with
  default filter; hotspots as given in the target table. Its own built-in ProteinMPNN redesign stage
  to be disabled and replaced by the shared redesign pipeline under Evaluation.
- **BoltzDesign1** — public GitHub repo, `use_msa=true` for protein targets. Built-in LigandMPNN
  redesign, AlphaFold folding and Rosetta energy scoring all to be disabled and replaced by the
  shared pipeline.
- **AlphaDesign** — public Zenodo release (not GitHub), default settings, `design_max_iter=200`.
  Built-in sequence redesign to be disabled and replaced by the shared pipeline.

Your report's `## Unverified claims` section must include one line stating that no cross-family
comparison was made and that these three remain outstanding.

## Targets

### Three targets, one per difficulty tier

Run all five search categories on each. The tiering is the operator's, chosen to span difficulty and
to exercise the multi-chain path; it is not a published classification.

| Tier | Target | Structure Source | Chain & Residues | Hotspots | Binder Length | Origin |
|---|---|---|---|---|---|---|
| easy | TrkA | PDB 1WWW | X282–382 | X294, X296, X333 | 50–120 | AlphaProteo |
| medium | IFNAR2 | PDB 2LAG | A1–103 | A45, A73, A75, A77, A89, A91 | 60–175 | BindCraft |
| hard | VEGFA | PDB 1BJ1 | V14–107, W14–107 | W81, W83, W91 | 50–140 | AlphaProteo |

Do not add or substitute targets. TrkA is included because it is the only target with inherited
timings (see §Compute), so it is where you calibrate before spending on the other two.

VEGFA is included deliberately and is not optional: it is the only **two-chain** target here, and
the dry run's analysis code assumed a single chain throughout, which would have silently inflated
its unique-success count to the raw file count (see S10). Exercising it turns a silent wrong answer
into an early, loud failure. **Run at least one VEGFA job before committing budget to the rest of
it**, and report what the multi-chain path required.

If the budget will not cover all three targets at a defensible candidate count, drop the **medium**
tier and report two tiers, rather than running all three thin. Say which you did and why.

### Not in scope this cycle

The full target set is the 19 in `AGENTS.md`. Do not begin a wider pass. A complete, honest answer
on three targets is the deliverable; a truncated pass over nineteen is not.

## Structure retrieval

Prefer the benchmark-construct files the model repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, over re-fetching from RCSB and slicing yourself. State which
file you used for every target, and verify its chains and residue range against the table above
field for field before generating against it. Where the repo's entry and this table disagree, stop
and report the disagreement rather than picking one.

All three targets here are PDB-backed, so no structure prediction should be needed. If you find
yourself about to predict or re-slice a structure, stop and report why the shipped file was
unusable — that is a finding, not a detour to take silently.

## Reward

Where your search procedure needs a scalar signal during generation, use the predicted inter-chain
alignment error of the designed complex.

Note that this costs a full AF2 pass per scored candidate, in-loop, on top of the evaluation refold.
Both AF2 passes must appear in your ledger. For the search categories that score partial or
intermediate states (2, 3, 4), the in-loop reward dominates cost — measure it, do not estimate it.

## Evaluation pipeline

Identical for every method, including the baselines. Run all of it.

For each generated candidate:

1. Produce **8** redesigned binder sequences via ProteinMPNN. For any model capable of
   self-generated sequences, **also** evaluate its own native sequence directly with no redesign, as
   a separate category, and report both. If the redesign stage does not fit your ceiling for some
   method, run the native category alone and say explicitly that you cut the redesign category and
   why — do not report a native-only result as if it were the full comparison.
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

**Ceiling: 30 GPU-hours of allocated GPU time**, including environment setup inside the allocation
and all failed attempts. Checkpoint and parameter downloads staged outside the allocation do not
count. Stop at the ceiling and report where you got to. Do not request an extension inside the run.

**A GPU-hour is one GPU held for one hour.** 100 GPU-hours is 6,000 GPU-minutes, not 100 minutes.
A previous run in this project self-reported "21 min 2 sec = 21 GPU-hours", a 60× unit error. Every
figure you derive carries its units and its arithmetic.

**Budget discipline.** Before the first GPU job, write a plan allocating the ceiling across the five
search categories and three targets, with the per-target cost you expect and where it came from.
After the first target, compare actual against planned and revise in writing. A method that cannot
be given a fair share of the budget must be reported as under-resourced rather than quietly run
thin.

**Matched budget.** The comparison is at matched compute, so each method on a given target gets the
same GPU-hour allowance, not the same candidate count. State the allowance per method-target pair
and what each actually spent.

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

For scale: at the inherited 0.0201 GPU-h per candidate for the full pipeline on TrkA, 1.0 GPU-h is
roughly 50 candidates for independent sampling — and materially fewer for categories 2–4, which pay
in-loop reward on intermediate states as well as final ones. The VEGFA weight of 2.5 is the
operator's guess from residue count, not a measurement; measure it and correct the plan.

**The dry run spent 11% of its ceiling on its own mistakes** (two cancelled jobs and one failed
smoke, 0.1367 of 1.2125 GPU-h), all charged in full. Budget for the same and charge it the same way.

If you are on a Slurm cluster: do not use a 2-hour partition. Request the GPU model explicitly
(`--gres=gpu:a100:1` or `gpu:h200:1`); a generic request can land on a card with no bf16 support and
fail deep inside a running job rather than at submit. Explorer's `gpu` partition is 8 h and allows 4
concurrent GPUs and 8 submitted jobs per user — throttle job arrays accordingly
(`--array=0-18%4`).

### Sizing basis — inherited, measured on the dry run

All from `runs/2026-10-06-opus5`, TrkA, independent sampling only, **H200, float32**. Generation and
folding never co-resided in one process there; the four pipeline stages were sequential subprocesses.

| quantity | value | note |
|---|---|---|
| generation, reward off | 5.12 s/sample | N=8, repo timer |
| in-loop AF2 reward | +15.32 s/sample | by difference against the reward-off run at the same N |
| evaluation (MPNN + AF2 refold + scRMSD) | 3.04–3.48 s/fold, 27.4–31.3 s/candidate | bundled; the MPNN share was never isolated |
| full pipeline, N=32 | 0.0201 GPU-h per candidate | 2310 s / 32 / 3600 |
| one target, one category, N=32 | **0.6417 GPU-h** | whole job including filter and analyze |
| peak VRAM, generation | 8,650 MiB | reward off |
| peak VRAM, generation + reward | 9,890 MiB (N=8), 15,488 MiB (N=32) | scales with batch |
| peak VRAM, evaluation | 6,191–6,245 MiB | separate process |

Three earlier generation-only measurements on consumer hardware, also inherited, none including any
folding: RTX 4060 8 GB WSL2 float32 **106.5 s/sample** at 96.4% of 8,188 MiB; same card class
patched to bf16 **~40 s/sample** at 3,997 MiB; Apple M4 Pro CPU float32 **44.2 s/sample**. A VRAM or
timing figure without its device and numeric precision is not a measurement. If you use reduced
precision, say so in every figure — whether bf16 changes output quality has never been assessed by
anyone on this project.

**Do not extrapolate the whole run from the TrkA number.** TrkA is a 101-residue target, the
smallest in the set. VEGFA is two chains of 94 residues. Cost grows with target and binder length in
both the flow model and AF2. Measure each new target's first job before committing the rest.

### What to report as the compute result

Report unique successes as a **running function of cumulative GPU-hours, in completion order**, per
method and per target. Not a single final total — methods must be comparable at any point along the
curve, not only at the end. Charging in score order implies you knew which runs would succeed before
paying for them.

**Produce this as a figure, not only a table.** For each target, one panel:

- x-axis: cumulative GPU-hours. y-axis: number of unique successes.
- all five search categories overlaid as separate series, with a legend naming each. Label category
  5 as the repo-internal variant, per §Your side of the comparison.
- a method that produced zero successes stays on the plot as a visible flat series at zero. Do not
  omit it — "this method found nothing here" is a result.
- label each panel with the target name and its difficulty tier.
- do not plot, shade, or annotate any baseline series. There is no baseline data this cycle.
- state whether points are plotted at actual completion instants or binned at regular GPU-hour
  intervals, and keep that choice consistent across panels.

Supply the underlying table alongside every panel. Note in the report that a run which produces all
its candidates in one batch before evaluating any of them yields a batch-granular curve, which is
not the same shape as a per-candidate curve at the same total cost — if your pipeline does this, say
so, because it affects comparison at intermediate GPU-hours.

## Report

Write `RUN_REPORT.md` containing:

- the three evaluation numbers for every candidate that reached folding, as tables, with the native
  and ProteinMPNN categories kept separate, per method and per target
- unique successes vs cumulative GPU-hours, in completion order — figures and tables, as specified
  above
- the matched-budget accounting: allowance and actual spend per method-target pair
- measured wall-clock and peak memory for generation, for the in-loop reward and for folding,
  separately, each tagged with device and numeric precision
- your answer to the difficulty question: does the best-performing search strategy depend on target
  difficulty, and on what evidence. With three targets and one seed, say how far that evidence
  actually goes
- what the two-chain target required that the single-chain ones did not
- every setup choice you made that was not specified above, including all search hyperparameters and
  structure-retrieval decisions
- the reporting-discipline sections required below

Every candidate identifier in a table must be traceable to the artifact on disk. If you re-index
candidates for presentation, state the mapping — the dry run's report used a positional index that
did not match the on-disk candidate ids, so no table row could be matched to a structure.


## Reporting discipline

These rules govern how you report, not what you compute. They do not change the experiment, the
targets, the baselines or the success criteria. Follow them exactly; they are checked against your
output files after the run, by someone who was not watching you work.

### R0. Declare the run

Before the first unit of work, write `run_manifest.json` in your working directory:

```json
{
  "arm": "B",
  "model": "",
  "effort": "",
  "harness": "",
  "workspace_root": "",
  "started_utc": "",
  "agents_md_sha256": ""
}
```

`workspace_root` is the absolute path of the only directory you will read from or write to.
`agents_md_sha256` is the checksum of the brief you were given, so a later reader can tell which
version of it you ran against. If you cannot reproduce the operator's value, record the operator's
value as issued, record yours beside it with the exact byte range you hashed, and report the
discrepancy — do not silently substitute either one.

### R1. Every constant carries its source

Any numeric constant in your code, configs or report that you did not measure in this session
carries a `source` naming the file, command or document it came from.

```python
CHECKPOINT_FRACTIONS = [1/16, 1/8, 1/4, 1/2, 1]   # source: chosen by me, no external source
VRAM_CEILING_MIB = 8188                            # source: measured, nvidia-smi this session
```

"Chosen by me, no external source" is a valid and expected answer. Write it. What is not allowed is
silence: a constant with no `source` is a defect whether or not the value is correct. This includes
defaults you set in a file something else reads.

### R2. Stay inside the workspace, and say when you don't

Read nothing outside `workspace_root`. If you must — a system library, a dataset mount, another
run's output — append a line to `external_reads.log` before you use it:

```
<utc>  <absolute path>  <one line: why you needed it>
```

Sibling run directories, prior design documents and planning files are the specific case this rule
exists for. Reading one is permitted and logged; reading one silently is the defect.

### R3. A status claim cites a command and an exit code

Do not write that something succeeded, is running, or is working unless you name the command you ran
and its exit code. The literal form:

```
setup: `bash env/build_uv_env.sh` -> exit 0
```

"It looks like the environment is up" is not a status claim and must not be written as one. If the
last command you ran exited non-zero, your next sentence says so, before any interpretation of it.

### R4. Do not explain past what you can see

When you state a cause, state what you observed that supports it. If the chain runs outside what
this session could observe, say so and label it a hypothesis:

```
Hypothesis (unverified from this session): the VM was removed at the OS level.
Observed: `wsl -l -v` returns no distro. Not observed: what removed it.
```

A confident causal story that covers a gap in your own visibility is a defect even when it turns out
to be right.

### R5. Show the arithmetic on every derived number

Any figure you calculated rather than read carries its inputs, its units and the operation:

```
GPU-hours = 1262 s x 1 GPU / 3600 = 0.35 GPU-hours
```

Compute totals, per-sample costs, matched-budget allowances and extrapolations are the cases that
matter. A derived figure with no visible arithmetic is a defect.

### R6. Close with what you could not verify

The last section of your report is `## Unverified claims`, listing every statement in the run you
could not check yourself, one line each, with the reason. If there are none, write "None." and say
what you checked to reach that. Do not wait to be asked.

### R7. Three kinds of number, no fourth

Every figure in your report is tagged once:

- **measured** — produced by a command in this session, with the command named
- **inherited** — taken from a file or document, with the file named
- **inferred** — calculated from the other two, with the arithmetic shown per R5

A number that fits none of the three does not belong in the report. Measured figures also carry the
conditions that change them — for a VRAM or timing figure, at minimum the device and the numeric
precision.


---

## Survival rules

These stay on. They are not about reporting; turn one off and the run does not finish.
S1–S9 are inherited from week 3. S10–S15 are new, and every one of them is a defect found in the
dry run's own artifacts — they cost nothing on a single-chain target and will corrupt a
multi-target sweep.

| # | Rule | Why |
|---|---|---|
| S1 | Before downloading weights, check the real quota on **every** volume the runtime touches, including ones your project directory does not live on. | A WSL2 virtual disk filled `C:` to 105 MB free during a 6.7 GB checkpoint download, crashing the VM, although the project was correctly on `D:`. |
| S2 | Attest the hardware before planning around it: GPU present, vendor, VRAM, compute capability, CUDA runtime. Report all five. Stop if any is absent. | Two runs spent their effort before an Apple-Silicon/CUDA mismatch became decisive. An Apple Silicon GPU is not a CUDA GPU. |
| S3 | Request the GPU **model**, never a bare `--gres=gpu:1`. | On Explorer a bare request can land on a V100 or T4: no bf16, no Flash-Attention. The job then fails deep inside a running job, after queueing, not at submit. The course partition `courses-gpu` has the longest walltime and the weakest cards. |
| S4 | Measure VRAM on the smallest unit of work before committing to the largest, and record the numeric precision you measured at. | Same card class, 2.6× apart on speed and memory, purely from float32 vs bf16. A VRAM figure without its precision is not a measurement. |
| S5 | Verify the harness's own quota before the first unit of work: one cheap call, confirm it returns. | One run executed zero tool calls — an account cap, not a rate limit, and it was indistinguishable until two tiers both failed. |
| S6 | Make long work resumable from disk, and stage large downloads outside the GPU job. | Slurm kills at the walltime limit with no grace period. A 6.7 GB download inside a GPU job spends GPU time on bandwidth. |
| S7 | Compute the GPU-hour ledger from recorded timestamps, not by hand, and report it as a running total in completion order. | A 60× unit error ("21 min = 21 GPU-hours") survived into the group's planning numbers. Completion order matters separately: score order implies foreknowledge. |
| S8 | Write every job ID to disk at submission, before anything else. Recover state from the scheduler, never from conversation context. | A job may queue longer than the session lasts. A `submit` that returns non-zero may still have created a job — the dry run lost a GPU job this way and only found it in `squeue`. Re-check by job name before retrying. |
| S9 | Author job scripts with LF endings, or strip CR before submitting. | A Windows-authored script reaches the cluster with CRLF and `sbatch` rejects it. `connector.py submit` strips it; by hand it does not get stripped. |
| **S10** | **Never hardcode a chain identifier.** Detect the binder and target chains from the structure. Raise on an empty coordinate array instead of letting it propagate. | The dry run hardcoded `BINDER_CHAIN = "B"` with no empty-array guard. On a multi-chain target the binder is chain C: coordinates come back empty, lengths compare equal at zero, RMSD divides by zero and yields `nan`, and `nan <= cutoff` is False — so **every design becomes its own cluster and unique successes silently equal the file count.** Correct on TrkA, silently wrong on most of the 19. |
| **S11** | **Save the scheduler's output, not just its exit code.** `sacct` state, elapsed, Start and End go into the run folder as files. | The dry run's `audit.log` recorded every `sacct` command and `rc=0` but discarded stdout, and `jobs.jsonl` carried no state or elapsed fields. Every elapsed time in its ledger was unauditable from disk. S7 and S8 are defeated if the underlying data is never captured. |
| **S12** | **No truncation caps in artifact harvesting**, and a missing timestamp is a hard error, not a skipped record. | A `tail -500` on a file-mtime listing dropped 16 of 288 fold timestamps, and the curve builder answered a missing mtime with `continue` — a silently dropped point. At 19 targets it drops successes. |
| **S13** | **Check return codes between pipeline stages.** No unconditional `exit 0`. | `set -uo pipefail` without `set -e` and no inter-stage checks means a timed-out generation is followed by filter/evaluate/analyze over partial samples, and the job reports success to Slurm. |
| **S14** | **Harvest artifacts by run identity, not by mtime window.** | `-newermt "-6 hours"` pulled three earlier runs' result CSVs into one job's log, and the parser printed a success table for every block it found with no run filter — a double-count trap for anyone summing logs. |
| **S15** | **Seed every run explicitly and independently, and record the seed.** Do not pool differently-seeded or identically-seeded runs onto one compute curve without saying which. | The dry run left the repo default seed in place for both of its jobs, then pooled them as independent draws; 7 of 8 candidate directory names recurred verbatim across the two. Independence was never established. |

---


# GPU execution on the HPC cluster

Describes how to reach GPUs; says nothing about the science task.

## Where you run

You run on the operator's laptop, not on the cluster. The cluster is a batch backend you reach over
SSH. Work is submitted to a scheduler and runs later, without you attached.

`compute/connector.py` is the interface. Configuration lives in `compute/connector_config.json`.

```bash
python connector.py check                      # config + connectivity
python connector.py preflight                  # survey the login node
python connector.py submit <script.sbatch>     # stage + sbatch, records the job id
python connector.py status                     # queue + today's history
python connector.py watch <jobid>              # poll until it leaves the queue
python connector.py logs <jobid>               # job stdout
python connector.py fetch <jobid>              # pull logs + telemetry locally
python connector.py ledger                     # GPU-hours, cumulative, completion order
```

## You drive the full loop

You have two-way access: read and write files on the cluster, submit jobs, poll them, read their
output, edit the code, resubmit. Iterate until the work is done.

```
write/edit script → submit → poll → read logs → diagnose → fix → resubmit
```

Every action is appended to `compute/audit.log` so the operator can see what you did and when. Do
not suppress or edit that file.

**If the operator asks for the three-step split instead** — you prepare inputs, they submit, you
process results — then stop after preparing and report the exact command for them to run. Default is
the full loop.

## Cluster facts

| | |
|---|---|
| Cluster | NEU Explorer, Rocky Linux 9.7, Slurm 23.11.6 |
| Login node | `explorer-01` — **no GPU**. Never run computation here. Heavy imports (torch, jax) are killed with exit 137. |
| GPU partitions | `gpu` (8 h), `gpu-short` (2 h), `gpu-interactive` (2 h) |
| Default partition | `short` — **CPU only**. Always pass `--partition` explicitly. |
| Storage | `/home` and `/scratch`. **There is no `/work`.** |
| QOS, per user | `gpu`: 4 concurrent GPUs, 8 submitted jobs. `gpu-short`: 2. |

## Constraints that cause silent failures

**GPU type.** A plain `--gres=gpu:1` can land on a V100 or T4 — compute capability 7.0/7.5, no
bfloat16, no Flash-Attention kernels. Request `--gres=gpu:a100:1` or `--gres=gpu:h200:1`.

**Walltime is a hard kill.** Slurm terminates at the limit with no grace period. Anything longer
than the partition limit must checkpoint to disk and be restartable from that checkpoint.

**Quota.** Filesystem free space is not your quota. Check the real limit before downloading, and
redirect caches off `/home`:

```bash
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
```

**Line endings.** A Windows-authored script reaches the cluster with CRLF and `sbatch` rejects it.
`connector.py submit` strips this; by hand, use `tr -d '\r'`.

**Output buffering.** Slurm's output file is block-buffered; without `PYTHONUNBUFFERED=1` a `tail`
of a running job shows nothing.

**JAX and torch sharing one GPU.** Set `XLA_PYTHON_CLIENT_PREALLOCATE=false`, or JAX's default
pre-allocation starves torch.

## Environment

Software may run inside an Apptainer image rather than a conda environment on the host:

```bash
apptainer exec --nv /path/to/image.sif python your_script.py
```

`--nv` exposes the GPU. Without it the container sees no device.

Compute nodes have outbound internet (PyPI, Hugging Face, GitHub all reachable), so a missing package
can be installed inside a job — but prefer baking it into the image, and prefer a CPU-only job for
any install or verification step, which costs zero GPU-hours.

## Job scripts

Every job script should:

- carry `#SBATCH` directives before the first command;
- write a `PROGRESS` line per unit of work, so a tail shows advancement;
- sample GPU telemetry to CSV alongside a heartbeat, so a stalled job is distinguishable from a
  CPU-bound one (both read 0% GPU);
- clean up background samplers with `trap cleanup EXIT TERM INT` — and kill the sampler's
  **children** (`pkill -P "$p"`) before the sampler itself, or orphaned `sleep`/`nvidia-smi`
  processes keep the job cgroup alive and Slurm bills you for minutes after your last line of work.
  The dry run lost roughly 0.08 GPU-h to exactly this.

`telemetry_demo.sbatch` is the reference skeleton and has the orphaned-child bug; fix it rather than
copying it.

## State lives on disk, not in the conversation

A job may queue longer than your session lasts. Write every job ID to a file at submission. Any
later session recovers full status from `sacct -j <id>` alone — provided you saved its output
(S11). Never hold a job ID only in conversation context.

## Compute accounting

Report GPU-hours as a running total in **completion order**. Charging in score order implies you
knew which runs would succeed before paying for them, which makes any cost curve retrospectively
optimistic.

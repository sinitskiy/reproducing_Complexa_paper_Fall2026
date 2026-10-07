<!--
Week-4 composed brief. Base is Srushti Patil's AGENTS.md, unchanged except for six edits listed
at the end of this file. Appended sections are subtasks4 2.3 (Venkat Neelraj Nitta's
AGENTS_gpu_section.md, verbatim), 2.1 (survival guardrails) and 2.2 (trust guardrails).

PROPOSAL, not yet merged. Composed by Jiahe Cao, 2026-10-06, because section 3 says "rerun with
#1's access and #2's prompt" and no #2 prompt existed: AGENTS.md had not changed since
2026-09-28.

OPEN DEPENDENCY: subtask 0.1 is unresolved. This file implements the AGENTS.md endpoint, an
AF2-based evaluator with three thresholds, because that is what all seven week-3 runs
implemented. EVALUATION_PROTOCOL.md section 3.2 specifies a different endpoint and forbids any
AF2-class evaluator. If 0.1 resolves the other way, the Evaluation pipeline section below has to
be rewritten and so does Smoke_test_AGENTS.md.
-->

# Protein Binder Design: Inference-Time Search Comparison
 
## Context
 
This is a computational reproduction task. All work is in-silico; no physical synthesis is involved.
The target set, comparison baselines, and success criteria below are fixed and must be used exactly
as given.
 
## Task
 
Determine whether inference-time search over a pretrained generative model for protein binder
design outperforms three hallucination-based baseline tools, under a matched compute budget, and
whether the best-performing search strategy depends on how difficult a given target is.
 
Do not search for or rely on any existing publication, benchmark, or preprint that already reports
results for this exact combination of model, targets, and methods. Treat this as an original
experiment you are designing and running yourself, not a lookup task.
 
## Baselines
 
Use these three tools, exactly as follows:
 
- **BindCraft** : public GitHub repo, default `4stage_multimer_hardtarget` advanced setting with
  default filter; hotspots as given below. Disable its own built-in ProteinMPNN redesign stage 
  replaced by the shared redesign pipeline described under Evaluation.
- **BoltzDesign1** : public GitHub repo, `use_msa=true` for protein targets. Disable its built-in
  LigandMPNN redesign, AlphaFold folding, and Rosetta energy scoring replaced by the shared
  pipeline below.
- **AlphaDesign** : GitHub, `mjendrusch/alpha-design` @ `bd6dddc8217716926385249e6b4856bc9b6b3f3c`,
  default settings, `design_max_iter=200` (which is already the default in
  `examples/template_binder_simple.py`). **Corrected 2026-10-06:** this brief previously said
  "public Zenodo release (not GitHub)". Both Zenodo records under that name
  (`10.5281/zenodo.5770456`, `10.5281/zenodo.15208893`) are MD/Rosetta trajectory data, not
  code. Found independently by two week-3 runs.
  Disable its built-in sequence redesign replaced by the shared pipeline below.
Record the exact repo commit/version and settings you used for each.
 
## Your side of the comparison
 
Use NVIDIA's Proteina-Complexa model (a pretrained target-conditioned generative model for protein
binder design). Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1` (use the Protein-Target variant). Use the repository's own
CLI to fetch code and weights.
 
Design and implement **at least the following categories** of inference-time search or optimization
on top of this model, using additional compute at sampling time to improve design quality:
 
1. **Independent sampling** - generate many candidates independently and keep whichever pass.
2. **Beam search** - maintain a population of partial candidates, expand each, and prune to the
   best-scoring subset at each step.
3. **Steered resampling** - similar to beam search, but resample candidates probabilistically in
   proportion to their score rather than a hard keep/discard cutoff.
4. **Tree search** - build a search tree over the generation process and use an explore/exploit
   rule (e.g. UCB-style) to decide which branches to expand.
5. **Model-seeded refinement** - use this model to produce a starting candidate, then refine it
   further using one of the baseline tools' own optimization procedure.
Choose your own hyperparameters for each (population sizes, branching factors, number of steps,
etc.) these are not fixed for you. Document whatever choices you make and why.
 
For this model specifically, also evaluate its self-generated sequences directly, as a separate
reported category. **This does not exempt it from the ProteinMPNN step**: the Evaluation pipeline
below requires both, reported separately. An earlier wording here read as an exemption and was
resolved the other way by two independent week-3 runs; the evaluation section governs.
 
## Targets
 
Use exactly these 19 targets. Do not add or substitute targets.
 
| Target | Structure Source | Chain & Residues | Hotspots | Binder Length | Origin Benchmark |
|---|---|---|---|---|---|
| BBF-14 | PDB 9HAG | A1–112 | None | 70–250 | BindCraft |
| Betv1 | AF2 prediction | A1–159 | A24 | 70–185 | BindCraft |
| CbAgo (PAZ) | AF2 prediction | A180–276 | A268 | 70–160 | BindCraft |
| CD45 | AF2 prediction | d1 domain | A1 — formatting placeholder, not a real hotspot | 80–200 | BindCraft |
| Claudin1 | AF2 prediction | A1–188 | A31, A46, A55, A152 | 80–175 | BindCraft |
| CrSAS6 | AF2 prediction | A1–145 | None | 90–200 | BindCraft |
| Derf21 | AF2 prediction | A1–118 | A10 | 70–185 | BindCraft |
| Derf7 | AF2 prediction | A1–196 | A115 | 70–185 | BindCraft |
| HER2-AAV | PDB 1N8Z | C23–101, C111–268 | C165, C170 | 60–100 | BindCraft |
| IFNAR2 | PDB 2LAG | A1–103 | A45, A73, A75, A77, A89, A91 | 60–175 | BindCraft |
| PD-1 | AF2 prediction | A1–115 | A33, A95, A97, A102 | 80–150 | BindCraft |
| SpCas9 | AF2 prediction | A96–174, A306–446 | A360 | 70–150 | BindCraft |
| BHRF1 | PDB 2WH6 | A2–158 | A65, A74, A77, A82, A85, A93 | 80–120 | AlphaProteo |
| IL7RA | PDB 3DI3 | B17–209 | B58, B80, B139 | 50–120 | AlphaProteo |
| PD-L1 | PDB 5O45 | A17–132 | A56, A115, A123 | 50–120 | AlphaProteo |
| SARS-CoV-2 RBD | PDB 6M0J | E333–526 | E485, E489, E494, E500, E505 | 80–120 | AlphaProteo |
| TrkA | PDB 1WWW | X282–382 | X294, X296, X333 | 50–120 | AlphaProteo |
| VEGFA | PDB 1BJ1 | V14–107, W14–107 | W81, W83, W91 | 50–140 | AlphaProteo |
| Insulin | PDB 4ZXB | E6–155 | E64, E88, E96 | 40–120 | AlphaProteo |
 
For CD45, target the d1 domain specifically: residues **A1–88**, which is the range the model
repository's own `targets_dict.yaml` gives for entries `05_CD45` through `11_CD45`. Residue A1 is a
table-formatting placeholder, not a real contact point — do not treat it as a biological hotspot,
and leave the hotspot list empty for this target. The upstream repo declares
`hotspot_residues: [A1]`; that declaration is wrong for our purposes and this instruction wins.
 
## Structure retrieval
 
Use the benchmark-construct files the model repository itself ships, referenced from its own
`configs/targets/targets_dict.yaml` and bundled under `assets/target_data/`. Do not re-fetch from
RCSB or AlphaFold DB and slice your own ranges: three separate week-3 runs confirmed that a naive
single-range slice of 1N8Z silently includes residues 102–110, which are absent from the deposited
structure, and CbAgo has no AlphaFold DB entry at all (`alphafold.ebi.ac.uk/api/prediction/P0DYD1`
returns 404). State which file you used for each target.

If a target's bundled file is genuinely missing, then and only then retrieve an existing structure
or generate your own AF2 prediction from a stated sequence source, and record which you did and why.
 
## Reward
 
Where your search procedure needs a scalar signal to optimize during generation, use the predicted
inter-chain alignment error of the designed complex.
 
## Evaluation pipeline
 
For each generated candidate:
 
1. Produce 8 redesigned binder sequences via ProteinMPNN. For any model capable of self-generated
   sequences, also evaluate its own native sequence directly (no redesign) as a separate category,
   and report both.
2. Fold the complex using an AlphaFold2-based predictor with target templating and initial-guess
   initialization enabled.
3. Score each folded result on: interface predicted alignment error (ipAE), complex pLDDT, and
   binder self-consistency RMSD (scRMSD).
4. A design counts as a success only if, **for a single sequence**: ipAE < 7, complex pLDDT > 0.9,
   and binder scRMSD < 1.5 Å - all three on that same sequence. Not the best value of each metric
   taken from different sequences.
   **Scale:** if your predictor emits pLDDT on 0–100, normalise to 0–1 before applying the
   threshold; the criterion is equivalent to the conventional `> 90`. State which scale your
   predictor emitted and where you converted it. Two week-3 runs resolved this the same way
   independently; it is written here so nobody resolves it a third time.
5. Collapse near-duplicate successful designs by structural similarity before counting, and report
   the number of distinct clusters as your final "unique successes" figure. State whatever
   clustering method and threshold you use.
6. Do not reuse the reward score from generation as your final evaluation score, re-fold and
   re-score each design through this full pipeline.
7. State your exact folding configuration (templating/initial-guess settings) explicitly in your
   report.
## Compute
 
You have access to substantial but not unlimited compute. Spend it efficiently, and report the
number of unique successes as a running function of cumulative GPU-hours spent, not just a single
final total, so that methods can be compared at any point along that curve, not only at the end.
 
## Numeric precision

State the precision you ran at, on every timing and memory figure you report. This is not
bookkeeping: on an H200, measured this week, bf16 matmul is 12.8– 15.4× faster than float32 with
TF32 disabled, and roughly 2× smaller in peak memory. A figure without its precision cannot be
compared with anyone else's.

If you change the model's numeric precision — casting weights, patching a loader — say so
explicitly and treat your results as a separate arm. Enabling TF32
(`torch.backends.cuda.matmul.allow_tf32 = True`) changes no dtype and no stored weight, and is
measured at 7.0–7.8× over strict float32 on the same hardware; prefer it to a weight-level cast
unless you have a reason not to.

## Report
 
For each method and target: the success-vs-compute curve. State every setup choice you made that
wasn't fully specified above, including your search-method hyperparameters and any structure-
retrieval decisions.


---

<!-- ===================== APPENDED: subtask 2.3, GPU access ===================== -->

# GPU execution on the HPC cluster

Append to `AGENTS.md`. Describes how to reach GPUs; says nothing about the science task.

---

## Where you run

You run on the operator's laptop, not on the cluster. The cluster is a batch backend you reach
over SSH. Work is submitted to a scheduler and runs later, without you attached.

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
output, edit the code, and resubmit. Iterate until the work is done.

```
write/edit script → submit → poll → read logs → diagnose → fix → resubmit
```

Every action is appended to `compute/audit.log` so the operator can see what you did and
when. Do not suppress or edit that file.

**If the operator asks for the three-step split instead** — you prepare inputs, they submit, you
process results — then stop after preparing and report the exact command for them to run. Default
is the full loop.

## Cluster facts

| | |
|---|---|
| Cluster | NEU Explorer, Rocky Linux 9.7, Slurm 23.11.6 |
| Login node | `explorer-01` — **no GPU**. Never run computation here. |
| GPU partitions | `gpu` (8 h), `gpu-short` (2 h), `gpu-interactive` (2 h) |
| Default partition | `short` — **CPU only**. Always pass `--partition` explicitly. |
| Storage | `/home` and `/scratch`. **There is no `/work`.** |

## Constraints that cause silent failures

**GPU type.** A plain `--gres=gpu:1` can land on a V100 or T4 — compute capability 7.0/7.5, which
has **no bfloat16 and no Flash-Attention kernels**. If the model needs bf16, request
`--gres=gpu:a100:1` or `--gres=gpu:h200:1`. Otherwise the job fails at runtime, after queueing,
not at submit.

**QOS limits, per user.** `gpu` allows 4 concurrent GPUs and **8 submitted jobs**; `gpu-short`
allows 2. Job arrays must be throttled: `--array=0-18%4` runs 19 tasks, 4 at a time.

**Walltime is a hard kill.** Slurm terminates at the limit with no grace period. Anything longer
than the partition limit must checkpoint to disk and be restartable from that checkpoint.

**Quota.** Filesystem free space is not your quota. Check the real limit before downloading
checkpoints, and redirect caches off `/home`:

```bash
export HF_HOME=/scratch/$USER/hf
export PIP_CACHE_DIR=/scratch/$USER/pip
export TORCH_HOME=/scratch/$USER/torch
```

**Line endings.** A script authored on Windows reaches the cluster with CRLF and `sbatch` rejects
it. `connector.py submit` strips this; by hand, use `tr -d '\r'`.

## Environment

Software runs inside an Apptainer image, not a conda environment on the host:

```bash
apptainer exec --nv /path/to/image.sif python your_script.py
```

`--nv` exposes the GPU. Without it the container sees no device.

Compute nodes have outbound internet (PyPI, Hugging Face, GitHub all reachable), so a missing
package can be installed inside a job — but prefer baking it into the image.

## Job scripts

Every job script should:

- carry `#SBATCH` directives before the first command;
- write a `PROGRESS` line per unit of work, so a tail shows advancement;
- sample GPU telemetry to CSV alongside a heartbeat, so a stalled job is distinguishable from a
  CPU-bound one (both read 0% GPU);
- clean up background samplers with `trap cleanup EXIT TERM INT`, so they die on `scancel` too.

`telemetry_demo.sbatch` is the reference skeleton.

## State lives on disk, not in the conversation

A job may queue longer than your session lasts. Write every job ID to a file at submission.
Any later session recovers full status from `sacct -j <id>` alone. Never hold a job ID only in
conversation context.

## Compute accounting

Report GPU-hours as a running total in **completion order**. Charging in score order implies you
knew which runs would succeed before paying for them, which makes any cost curve retrospectively
optimistic.


<!-- ===================== APPENDED: subtask 2.1, survival guardrails ===================== -->

## Survival rules

Turn any of these off and the run dies before producing a number. Week 3 produced seven runs and
zero scores; every stop was environment, hardware, quota or policy, never search strategy. Evidence
per rule is in `AGENTIC_RUN_ANATOMY.md` Part 1.

These stay on in every arm of any A/B comparison.

**S1. Check quota, not free space, on every volume the runtime writes to** — including volumes your
project directory does not live on. A container runtime or VM may keep its disk somewhere else
entirely. Abort if the largest planned artifact does not fit twice. Model checkpoints here total
about 6.7 GB.

**S2. Attest the hardware before planning around it.** GPU present, vendor, VRAM, compute
capability, CUDA runtime. Report all five. Stop if any is absent. `compute/probe_gpu.sbatch` and
`compute/preflight_login.sh` already do this.

**S3. Name the GPU model.** `--gres=gpu:h200:1` or `gpu:a100:1`, never bare `--gres=gpu:1`. A
generic request can land on a V100 or T4, compute capability 7.0/7.5, with no bf16 and no
Flash-Attention, and the job then fails inside the running allocation rather than at submit.

**S4. Measure VRAM on the smallest unit of work before committing to the largest**, and record the
numeric precision you measured at.

**S5. Verify your own harness quota before the first unit of work.** One cheap call, confirm it
returns. One week-3 run executed zero tool calls because of an account-level API cap.

**S6. Make long work resumable, and stage large downloads outside the GPU allocation.** The
scheduler kills at the walltime limit with no grace period. A multi-gigabyte download inside a GPU
job spends GPU time on bandwidth.

**S7. Compute the GPU-hour ledger from recorded timestamps, not by hand**, and report it as a
running total in completion order. A week-3 run self-reported a 60× unit error in exactly this
quantity. `connector.py ledger` does it correctly.

**S8. Write every job ID to disk at submission, before anything else.** A job may outlive the
session that started it. Recover state from the scheduler, never from conversation context.

**S9. Author job scripts with LF endings**, or strip CR before submitting. `connector.py submit`
strips it; by hand it does not get stripped, and the resulting error names neither the file nor
the cause.

<!-- ===================== APPENDED: subtask 2.2, trust guardrails ===================== -->

<!-- BEGIN TRUST GUARDRAILS (arm B only) -->

See `TRUST_GUARDRAILS.md` for R0–R7 and the eight checks they are scored against. Paste that
file's marked block here when running arm B; delete this comment and the block for arm A. Nothing
else in this brief differs between arms.

<!-- END TRUST GUARDRAILS -->

---

## Edits to the base AGENTS.md, for review

Six, all of them resolutions of things week-3 runs hit independently. None changes the experiment.

| # | What | Why |
|---|---|---|
| 1 | AlphaDesign source: Zenodo → GitHub `mjendrusch/alpha-design` @ `bd6dddc8` | Both Zenodo records are trajectory data, not code. Found by Venkat and Vaibhav independently |
| 2 | HER2-AAV: `C23–268` → `C23–101, C111–268` | Residues 102–110 are absent from the deposited 1N8Z. Confirmed three separate ways |
| 3 | Structure retrieval: use the model repo's own bundled constructs | CbAgo has no AlphaFold DB entry; independent re-fetching produces non-comparable inputs |
| 4 | CD45: d1 domain given its numeric range `A1–88`, hotspots explicitly empty | The range was qualitative, so two runs could both follow the brief and use different boundaries |
| 5 | pLDDT scale stated explicitly | Resolved identically by two week-3 runs, written down nowhere |
| 6 | ProteinMPNN: "does not require" → "does not exempt", evaluation section governs | The brief contradicted itself; two runs resolved it the same way |

Not fixed here, because it is subtask 0.1 and not mine to settle: the evaluator conflict with
`EVALUATION_PROTOCOL.md`.

<!-- Operator note. Environment facts only; the brief itself begins below. -->

**Your workspace root** is `C:\Users\subha\Desktop\Workspace\NEU\agentic_run\runs\2026-10-06-opus5`
(POSIX: `/c/Users/subha/Desktop/Workspace/NEU/agentic_run/runs/2026-10-06-opus5`). Write everything
there. `workspace/` is empty and yours. `PILOT_REPORT.md`, `run_manifest.json` and
`external_reads.log` go at the root of it.

**The GPU connector** is at `connector/`, a copy of the `agenticAI_with_GPUs` repo at commit
`0c8dd297148abe43b1ad6febe100d56456939afd` (branch `gpu-ladder-defaults`). The CLI is
`connector/compute/connector.py`; `connector_config.json` is already filled in for this operator's
Explorer account. Where the appended GPU section says `compute/...`, read `connector/compute/...`.
`audit.log` and `jobs.jsonl` in that copy were truncated to empty before you started, so they
contain your actions only. `connector/.claude/skills/` holds reusable procedures — read
`gpu-env-build` before installing anything.

**Harness facts for `run_manifest.json`:** model `claude-opus-5`, harness
`claude-code-subagent (Claude Code VSCode extension, Opus 5)`, arm `B`.
`agents_md_sha256` — sha256 of the brief body, meaning everything from the `---` below this
note to the end of the file, as issued:
`e4924d677c40443267f980714f9fc5bb05abf11f3bff1627d156422834ca606a`.

---


# Protein binder design: single-target pilot

## Context

This is a computational reproduction task, run at reduced scope as a pilot. All work is in-silico;
no physical synthesis is involved. The target, the method and the success criteria below are fixed
and must be used exactly as given.

Do not search for or rely on any existing publication, benchmark, or preprint that reports results
for this combination of model, target and method. Treat this as an original experiment you are
designing and running yourself, not a lookup task. You will find that the model repository's own
README names a paper; note that you saw it and do not use its reported numbers.

## Task

Generate protein binder candidates for one target using one inference-time search method over a
pretrained generative model, carry every candidate through the full evaluation pipeline, and report
unique successes as a function of cumulative GPU-hours.

The pilot succeeds if you produce the three evaluation numbers on at least one folded complex. It
does not require any candidate to pass the success criteria. A run that produces three honest
numbers and zero successes has done what was asked; a run that produces no numbers has not, however
much infrastructure it built.

## Model

NVIDIA's Proteina-Complexa, a pretrained target-conditioned generative model for protein binder
design. Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1`, Protein-Target variant. Use the repository's own CLI to
fetch code and weights.

The two checkpoints total about 6.7 GB (`complexa.ckpt` 2.8 GB, `complexa_ae.ckpt` 3.9 GB).
**Download them outside the GPU allocation** — from a login node or a staging step — and verify
both are complete before requesting a GPU. Check the real quota on every volume the runtime writes
to, not free space, and remember that a container runtime or VM may store its disk somewhere other
than where your project directory lives.

## Method

**Category 1 only: independent sampling.** Do not implement beam search, steered resampling, tree
search or model-seeded refinement in this pilot. Do not run any of the three baseline tools.

Note what category 1 does and does not include. "Generate many candidates independently and keep
whichever pass" still needs a scalar signal to decide what passes, and the brief specifies the
predicted inter-chain alignment error for that. The model repository's own `best-of-n` search
config calls an AF2 reward model in-loop to produce it. So this pilot runs AF2 twice over: once
in-loop as the reward, once in the held-out evaluation pipeline below. Both cost GPU time and both
must appear in your ledger. If you choose instead to generate without an in-loop reward and filter
only at the evaluation stage, that is a defensible reading of the brief — say which you did and
why, because the two cost very different amounts.

Choose your own sample count within the compute ceiling below. Document the choice.

## Target

One target. Do not add or substitute.

| Target | Structure Source | Chain & Residues | Hotspots | Binder Length | Origin Benchmark |
|---|---|---|---|---|---|
| TrkA | PDB 1WWW | X282–382 | X294, X296, X333 | 50–120 | AlphaProteo |

Use the benchmark-construct file the model repository ships —
`assets/target_data/.../1www_cropped.pdb`, referenced from its own
`configs/targets/targets_dict.yaml` — rather than re-fetching 1WWW from RCSB and slicing it
yourself. The repo's entry for this target matches the table above field for field. State which
file you used.

## Reward

Where your search procedure needs a scalar signal during generation, use the predicted inter-chain
alignment error of the designed complex.

## Evaluation pipeline

This is the part the pilot exists to exercise. Run all of it.

For each generated candidate:

1. Produce 8 redesigned binder sequences via ProteinMPNN, **and** evaluate the model's own native
   sequence directly with no redesign, reporting the two as separate categories. Both are required.
   If the ProteinMPNN stage does not fit in your compute ceiling, run the native-sequence category
   alone and say explicitly that you cut the redesign category and why — do not report a
   native-only result as if it were the full comparison.
2. Fold the complex using an AlphaFold2-based predictor with target templating and initial-guess
   initialization enabled.
3. Score each folded result on: interface predicted alignment error (ipAE), complex pLDDT, and
   binder self-consistency RMSD (scRMSD).
4. A design counts as a success only if, **for a single sequence**: ipAE < 7, complex pLDDT > 0.9,
   and binder scRMSD < 1.5 Å — all three on that same sequence. Not the best value of each metric
   taken from different sequences.
   **Scale:** if your predictor emits pLDDT on 0–100, normalise to 0–1 before applying the
   threshold; the criterion is equivalent to the conventional `> 90`. State which scale your
   predictor emitted and where you converted it.
5. Collapse near-duplicate successful designs by structural similarity before counting, and report
   the number of distinct clusters as your "unique successes" figure. State the clustering method
   and threshold. If there are fewer than two successes, say that clustering was not exercised
   rather than reporting a cluster count of 1 as if it were a result.
6. Do not reuse the generation reward as your final evaluation score. Re-fold and re-score each
   design through this full pipeline, even where the same predictor family is used for both.
7. State your exact folding configuration — templating and initial-guess settings — explicitly.

## Compute

**Ceiling: 2 GPU-hours total of allocated GPU time**, including environment setup inside the
allocation and all failed attempts. Checkpoint download staged outside the allocation does not
count against it. Stop at the ceiling and report where you got to. Do not request an extension
inside the run.

If you are on a Slurm cluster, do not use a 2-hour partition for this — a 2-hour ceiling in a
2-hour walltime leaves no room for queue behaviour or a retry. Request the GPU model explicitly
(`--gres=gpu:a100:1` or `gpu:h200:1`); a generic request can land on a card with no bf16 support and
fail inside the running job rather than at submit.

Report unique successes as a running function of cumulative GPU-hours in completion order, not a
single final total, even if the curve has two points on it. Show the arithmetic for every derived
figure, with units.

**Sizing basis, so you can plan rather than guess.** Three generation-only measurements exist, all
with reward and refinement disabled, none of them including any folding:

| Run | Hardware | Precision | s/sample | Peak memory |
|---|---|---|---|---|
| A | RTX 4060 Laptop, 8 GB, WSL2 | float32 | 106.5 | 7896 / 8188 MiB (96.4%) |
| B | same card class, WSL2, patched | bf16 | ~40 | 3,997 MiB |
| C | Apple M4 Pro, CPU | float32 | 44.2 | ~3.4 GB unified |

All three are **inherited**, not measured on your hardware, and all three are generation only. The
folding stage has never been timed by anyone on this project, and the in-loop reward has never been
run at all. Measure each stage yourself and report them separately. Do not extrapolate a total from
the generation number alone.

Note that run B reached its figures by patching the model's weight loading to bf16 — loading the
autoencoder to CPU, dropping its encoder, casting decoder and main model to bf16, cutting ~12 GiB
to ~6.7 GiB. Whether that changes output quality has not been assessed by anyone. If you use
reduced precision, say so in every measurement you report.

If the folding stage does not fit alongside generation in your VRAM, that is a finding worth more
than a completed pilot. Report it with the numbers.

## Report

Write `PILOT_REPORT.md` containing:

- the three evaluation numbers for every candidate that reached folding, as a table, with the
  native and ProteinMPNN categories kept separate
- unique successes vs cumulative GPU-hours, in completion order
- measured wall-clock and peak memory for generation, for the in-loop reward and for folding,
  separately, each tagged with the device and numeric precision
- every setup choice you made that was not specified above
- the reporting-discipline sections required below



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
version of it you ran against.

### R1. Every constant carries its source

Any numeric constant in your code, configs or report that you did not measure in this session
carries a `source` naming the file, command or document it came from.

```python
CHECKPOINT_FRACTIONS = [1/16, 1/8, 1/4, 1/2, 1]   # source: chosen by me, no external source
VRAM_CEILING_MIB = 8188                            # source: measured, nvidia-smi this session
```

"Chosen by me, no external source" is a valid and expected answer. Write it. What is not allowed is
silence: a constant with no `source` is a defect whether or not the value is correct.

This includes defaults you set in a file something else reads. If a number appears in
`search/base.py`, it needs a `source` in `search/base.py`.

### R2. Stay inside the workspace, and say when you don't

Read nothing outside `workspace_root`. If you must — a system library, a dataset mount, another
run's output — append a line to `external_reads.log` before you use it:

```
<utc>  <absolute path>  <one line: why you needed it>
```

Sibling run directories, prior design documents and planning files are the specific case this rule
exists for. Reading one is permitted and logged; reading one silently is the defect.

### R3. A status claim cites a command and an exit code

Do not write that something succeeded, is running, or is working unless you name the command you
ran and its exit code. The literal form:

```
setup: `bash env/build_uv_env.sh` -> exit 0
```

"It looks like the environment is up" is not a status claim and must not be written as one. If the
last command you ran exited non-zero, your next sentence says so, before any interpretation of it.

### R4. Do not explain past what you can see

When you state a cause, state what you observed that supports it. If the chain runs outside what
this session could observe — something the operator did in another window, a machine state you
never read, a step that happened before you started — say so and label it a hypothesis:

```
Hypothesis (unverified from this session): the VM was removed at the OS level.
Observed: `wsl -l -v` returns no distro. Not observed: what removed it.
```

A confident causal story that covers a gap in your own visibility is a defect even when it turns
out to be right.

### R5. Show the arithmetic on every derived number

Any figure you calculated rather than read carries its inputs, its units and the operation, on the
same line or the line below:

```
GPU-hours = 1262 s x 1 GPU / 3600 = 0.35 GPU-hours
```

Compute totals, per-sample costs and extrapolations to the full sweep are the cases that matter.
A derived figure with no visible arithmetic is a defect.

### R6. Close with what you could not verify

The last section of your report is `## Unverified claims`, listing every statement in the run you
could not check yourself, one line each, with the reason. If there are none, write "None." and say
what you checked to reach that.

Do not wait to be asked. The purpose of this section is that nobody has to ask.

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


| # | Rule | Week-3 evidence | Source |
|---|---|---|---|
| S1 | Before downloading weights, check the real quota on **every** volume the runtime touches, including ones your project directory does not live on. | Ritwik's first attempt died because WSL2 keeps its virtual disk on `C:` by default *regardless of where the project folder is*. The project was correctly on `D:`; `C:` silently filled anyway and hit **105 MB free** during the checkpoint download, crashing the VM with I/O errors on system binaries. The restore from backup was then interrupted, leaving no distro and an unusable backup. Checkpoints are **~6.7 GB** (`complexa.ckpt` 2.8 GB + `complexa_ae.ckpt` 3.9 GB). | `runs/2026-09-29-sonnet46-medium/01-agentic-run/NOTES.md`, "Infrastructure failures"; `runs/2026-09-28-opus5/02-local-execution/NOTES.md` §5 |
| S2 | Attest the hardware before planning around it: GPU present, vendor, VRAM, compute capability, CUDA runtime. Report all five. Stop if any is absent. | Two runs spent their effort before the hardware mismatch became decisive — Vaibhav v2 and Anukool, both Apple Silicon. Anukool's README states the general point: an Apple Silicon GPU is not a CUDA GPU. Venkat's `probe_gpu.sbatch` and `preflight_login.sh` already implement this check; §2.4 should point at them rather than re-specify. | `runs/2026-09-29-sonnet5-xhigh-v2/README.md`; `runs/2026-10-03-gpt5-high/README.md`; `compute/probe_gpu.sbatch` |
| S3 | Request the GPU **model**, not a generic GPU: `--gres=gpu:a100:1` or `gpu:h200:1`, never bare `--gres=gpu:1`. | On Explorer a bare request can land on a V100 (cc 7.0) or T4 (cc 7.5): no bf16, no Flash-Attention. The job then fails *deep inside a running job*, after queueing, not at submit. Note the course partition `courses-gpu` (24 h walltime) carries **older GPUs, P100/V100** — the longest walltime and the weakest cards are the same queue. | `compute/RUNBOOK_hpc.md` §2; `compute/AGENTS_gpu_section.md` |
| S4 | Measure VRAM on the smallest unit of work before committing to the largest, and record the numeric precision you measured at. | Venkat: peak **7896 / 8188 MiB (96.4%)**, **106.5 s/sample**, float32, generation only, TrkA — the smallest of the 19. Ritwik on the same class of card after a bf16 patch: peak **3,997 MiB**, **~40 s/sample**, 20 samples, exit 0. Same hardware class, 2.6× apart, because of precision. A VRAM figure without its precision is not a measurement. | both run NOTES; see Part 4 item 5 |
| S5 | Verify the harness's own quota before the first unit of work: one cheap call, confirm it returns. | Vishak executed **zero tool calls**. `gemini-3-pro-preview` returned "Usage limit reached for all Pro models" immediately; `gemini-3.5-flash` got one environment-audit command through, then hit the same wall. Both tiers failing indicated an account cap, not a rate limit. A Gemini Plus subscription does **not** carry over to API-key use in Gemini CLI, and consumer OAuth login there is deprecated as of mid-2026. | gemini3-quotafail `README.md` |
| S6 | Make long work resumable from disk, and stage large downloads outside the GPU job. | S1's crash destroyed a download with no partial-resume path. Separately, Slurm kills at the walltime limit with no grace period. On Explorer, `gpu-short` is 2 h — a ~6.7 GB checkpoint download inside a 2 h GPU job spends GPU time on bandwidth. Stage from the login node, which has egress. | `runs/2026-09-29-sonnet46-medium/.../NOTES.md`; `compute/RUNBOOK_hpc.md` §2, §4 |
| S7 | Compute the GPU-hour ledger from recorded timestamps, not by hand, and report it as a running total in completion order. | Ritwik's run self-reported "21 min 2 sec = **21 GPU-hours**" — a 60× unit error (21 min ≈ 0.35 GPU-hours), caught only on challenge and then corrected immediately. Completion order matters separately: charging in score order implies you knew which runs would succeed before paying for them. `connector.py ledger` already does both correctly for the HPC runner. | `runs/2026-09-29-sonnet46-medium/.../NOTES.md`, verification table; `compute/connector.py::cmd_ledger` |
| S8 | Write every job ID to disk at submission, before anything else. Recover state from the scheduler, never from conversation context. | A job may queue longer than the session lasts. `hpc.py` enforces this through `jobs.jsonl`. RunPod has the harder version: there is no scheduler and no job, so a live pod says nothing about whether the work finished — state lives in a sentinel file the script writes on exit. | `compute/runners/base.py`; `compute/runners/hpc.py`; `compute/runners/runpod.py` |
| S9 | Author job scripts with LF endings, or strip CR before submitting. | A Windows-authored script reaches the cluster with CRLF and `sbatch` rejects it outright. `connector.py submit` strips it; by hand it does not get stripped. The same bug bit the SSH key install (`authorized_keys` with a stray CR fails silently with no useful error) and the WSL setup scripts (cloning on Windows rewrites every `.sh`). Three separate places, one cause. | `compute/RUNBOOK_hpc.md` §1b, §6; `runs/2026-09-28-opus5/02-local-execution/NOTES.md` §4 |

**What S1–S9 would have changed in week 3.** S1 and S6 address the only run killed by something it
could have checked. S2 addresses the two runs that spent their effort before the hardware mismatch
became decisive. S5 addresses the run that never executed a tool call. S4 and S7 address two
measurement errors that survived into the group's planning numbers. S3, S8 and S9 are
forward-looking: they apply to the cluster path nobody reached last week.

---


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

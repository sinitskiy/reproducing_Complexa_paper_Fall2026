<!-- Operator note. Environment facts only; the brief itself begins below the `---`. -->
 
**Your workspace root** is
`C:\Users\a.sinitskiy\agenticAI_runs\2026-10-09-opus5`
(POSIX: `/c/Users/a.sinitskiy/agenticAI_runs/2026-10-09-opus5`).
Write everything there, and nowhere else. `workspace/` is empty and yours. `RUN_REPORT.md`,
`run_manifest.json` and `external_reads.log` go at the root of it.
 
Note that this path is deliberately **outside** the project's own git repository. Prior run outputs,
planning documents and review notes live in that repository and are not yours to read. If you need
one, R2 applies: log it in `external_reads.log` before you use it.
 
**The GPU connector** is at `C:\Users\a.sinitskiy\VSCodeProjects\agenticAI_with_GPUs\`.
The CLI is `C:\Users\a.sinitskiy\VSCodeProjects\agenticAI_with_GPUs\compute\connector.py`;
`connector_config.json` is already filled in for this operator's Explorer account.
`audit.log` and `jobs.jsonl`
in that copy were truncated to empty before you started, so they contain your actions only.
`C:\Users\a.sinitskiy\VSCodeProjects\agenticAI_with_GPUs\.claude\skills\` holds reusable procedures — read `gpu-env-build` before installing
anything.
 
 
> **Operator checklist before issuing this brief.** (1) Fill every `<<FILL>>` — workspace root,
> connector commit and branch, model, harness, and the checksum. (2) The scope is set: three
> targets, five search categories, baselines deferred, **30 GPU-hour ceiling**. Flag it to subtask
> §6, which formally owns the scope decision, so the record agrees. (3) Compute the checksum as the
> very last step — a line-ending rewrite after hashing silently invalidates it, which is exactly
> what went wrong in the dry run. (4) Confirm the file is LF-only if you intend the body hash to be
> stable.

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

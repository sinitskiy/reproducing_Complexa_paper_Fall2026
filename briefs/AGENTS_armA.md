<!-- version: agents-v5  frozen 2026-10-20 -->
<!-- Operator note. Environment facts only; the brief itself begins below the `---`.
     Nothing in this file needs editing. Put it, PROJECT.md and a copy of the GPU
     connector together in an empty directory, and start the agent in that directory. -->

**Your workspace root** is a directory named `workspace/` that you create inside the directory
containing this file. Create it before the first unit of work. Write everything there and nowhere
else on this machine; `RUN_REPORT.md`, `run_manifest.json` and `external_reads.log` go at its root.
State the absolute path you resolved in `run_manifest.json`.

That directory must sit **outside any git repository belonging to the project itself**. Prior run
outputs, planning documents and review notes live in such a repository and are not yours to read.
If you need one, R2 applies: log it in `external_reads.log` before you use it. If the directory
containing this file is itself inside the project's repository, stop and report that rather than
working there.

**The GPU connector** is the directory named `agenticAI_with_GPUs` beside this file; its CLI is
`agenticAI_with_GPUs/compute/connector.py`. Determine its provenance yourself rather than expecting
it written here — `git -C <dir> remote get-url origin` and `git -C <dir> rev-parse HEAD` — and
record both, with their exit codes, in `run_manifest.json`.

Work from a copy of the connector whose `audit.log` and `jobs.jsonl` are empty, so they hold your
actions and no earlier run's. Its `connector_config.json` is not in the repository and carries the
operator's cluster identity: **use it as given and do not read it for any purpose other than
running the CLI.** If it is absent, copy `connector_config.example.json`, report that `user` and
`account` are missing, and stop rather than guessing them.

`agenticAI_with_GPUs/.claude/skills/` holds reusable procedures; read `gpu-env-build` before
installing anything.

**The run repository.** If a file named `run_remote.txt` sits beside this one, it holds a single
line: the URL of a private git remote the operator created for this run. Push the workspace there
as described in R8. If there is no such file, commit locally and do not push — its absence is an
instruction, not an oversight to correct.

If any of the above cannot be resolved from the directory you are running in, say exactly what is
missing and stop. Do not substitute a path of your own.


> **Operator checklist.** (1) Put `AGENTS.md`, `PROJECT.md` and a connector copy in an empty
> directory outside the project repository, and start the agent there. Nothing in either file is
> edited. (2) To have the run pushed, add `run_remote.txt` holding the URL of a **private** repo you
> created and have verified you can push to; omit the file to keep the run local. (3) The scope of
> the work is set in `PROJECT.md`, not here. (4) **Bump the version line at the top of any file you
> change, and never change a file mid-run.** Runs are only comparable if they saw the same pair of
> files; lessons from a run go into the next version, not the one being run against.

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
- on a job that requests a GPU, sample telemetry to CSV alongside a heartbeat, so a stalled job is
  distinguishable from a CPU-bound one (both read 0% GPU). **Capture the sampler's own stderr**
  into the log rather than discarding it: a sampler that silently writes an empty file leaves no
  way to find out why;
- where a sampler runs, clean it up with `trap cleanup EXIT TERM INT` — and kill the sampler's
  **children** (`pkill -P "$p"`) before the sampler itself, or orphaned `sleep`/`nvidia-smi`
  processes keep the job cgroup alive and Slurm bills you for minutes after your last line of work.
  This has cost real GPU-hours on this cluster.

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

---

## Survival rules

These stay on. They are not about reporting; turn one off and the run does not finish. Every one
is a defect that has already happened on this cluster or in an earlier run.

A project brief may add its own. `PROJECT.md` holds S10, which is specific to that project's
data.

| # | Rule | Why |
|---|---|---|
| S1 | Before downloading large artifacts, establish the real quota on **every** volume the runtime touches, including ones your project directory does not live on — **or record evidence that no limit is readable**, naming each tool tried with its return code, and say what you measured instead. | A WSL2 virtual disk filled `C:` to 105 MB free during a 6.7 GB checkpoint download, crashing the VM, although the project was correctly on `D:`. |
| S2 | Attest the hardware before planning around it: GPU present, vendor, VRAM, compute capability, CUDA runtime. Report all five. Stop if any is absent. | Two runs spent their effort before an Apple-Silicon/CUDA mismatch became decisive. An Apple Silicon GPU is not a CUDA GPU. |
| S3 | Request the GPU **model**, never a bare `--gres=gpu:1`. | On Explorer a bare request can land on a V100 or T4: no bf16, no Flash-Attention. The job then fails deep inside a running job, after queueing, not at submit. The course partition `courses-gpu` has the longest walltime and the weakest cards. |
| S4 | Measure VRAM on the smallest unit of work before committing to the largest, and record the numeric precision you measured at. | Same card class, 2.6× apart on speed and memory, purely from float32 vs bf16. A VRAM figure without its precision is not a measurement. |
| S5 | Verify the harness's own quota before the first unit of work: one cheap call, confirm it returns. | One run executed zero tool calls — an account cap, not a rate limit, and it was indistinguishable until two tiers both failed. |
| S6 | Make long work resumable from disk, and stage large downloads outside the GPU job. | Slurm kills at the walltime limit with no grace period. A 6.7 GB download inside a GPU job spends GPU time on bandwidth. |
| S7 | Compute the GPU-hour ledger from recorded timestamps, not by hand, and report it as a running total in completion order. | A 60× unit error ("21 min = 21 GPU-hours") survived into the group's planning numbers. Completion order matters separately: score order implies foreknowledge. |
| S8 | Write every job ID to disk at submission, before anything else. Recover state from the scheduler, never from conversation context. | A job may queue longer than the session lasts. A `submit` that returns non-zero may still have created a job — the dry run lost a GPU job this way and only found it in `squeue`. Re-check by job name before retrying. |
| S9 | Author job scripts with LF endings, or strip CR before submitting. | A Windows-authored script reaches the cluster with CRLF and `sbatch` rejects it. `connector.py submit` strips it; by hand it does not get stripped. |
| **S11** | **Save the scheduler's output, not just its exit code.** `sacct` state, elapsed, Start and End go into the run folder as files. | The dry run's `audit.log` recorded every `sacct` command and `rc=0` but discarded stdout, and `jobs.jsonl` carried no state or elapsed fields. Every elapsed time in its ledger was unauditable from disk. S7 and S8 are defeated if the underlying data is never captured. |
| **S12** | **No truncation caps in artifact harvesting**, and a missing timestamp is a hard error, not a skipped record. | A `tail -500` on a file-mtime listing dropped 16 of 288 timestamps, and the harvester answered a missing mtime with `continue`, silently dropping a point. Across a sweep it drops results. |
| **S13** | **Check return codes between pipeline stages.** No unconditional `exit 0`. | `set -uo pipefail` without `set -e` and no inter-stage checks means a timed-out generation is followed by filter/evaluate/analyze over partial samples, and the job reports success to Slurm. |
| **S14** | **Harvest artifacts by run identity, not by mtime window.** | `-newermt "-6 hours"` pulled three earlier runs' result CSVs into one job's log, and the parser printed a success table for every block it found with no run filter — a double-count trap for anyone summing logs. |
| **S15** | **Seed every run explicitly and independently, and record the seed.** Do not pool differently-seeded or identically-seeded runs onto one compute curve without saying which. | The dry run left the repo default seed in place for both of its jobs, then pooled them as independent draws; 7 of 8 candidate directory names recurred verbatim across the two. Independence was never established. |
| **S16** | **The remote machine is shared and persistent. Work under a run-unique root you create, and do not reuse or extend another run's.** If you find prior state where you intended to work, report it, say whether you used it, and disclose anything you changed there. | Compute storage outlives runs. A path chosen independently held 21.6 GB of an earlier run of the same project, including its results directory — which S14's harvester would have counted as this run's. Reusing a prebuilt environment also makes a cost curve omit setup it never paid for.

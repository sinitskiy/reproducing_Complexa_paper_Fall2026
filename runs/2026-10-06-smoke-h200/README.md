# §3.1 — Smoke test on Explorer, one-step pathway

Jiahe Cao, 2026-10-06. Answers Anton's direct question: *"Has anybody run agentic AI in Claude
with SMOKE_TEST_PROMPT.md, in a one-step variant, with GPUs from HPC? Did it successfully work?"*

**Yes. End to end, on an H200, with zero queue wait.** Below is the six-step report
`SMOKE_TEST_PROMPT.md` asks for, then two findings the group should act on.

**Assistance declared**, per `AGENTS.md` in the shared repo: I did **not** write my own job script
for step 3. `compute/smoke_gpu.sbatch` already satisfies every requirement of that step and I ran
it unchanged. A reader comparing this against an unassisted run should attribute the script's
quality to Venkat, not to the model.

---

## 1. Connectivity

Login node: `explorer-01` on an interactive check, `explorer-02` for the session that ran this.
Key auth, no password prompt, no 2FA on SSH.

`python connector.py check` output:

```
runner : hpc
target : cao.jiahe@login.explorer.northeastern.edu  account=aly6980.202710  partition=gpu  gres=gpu:h200:1
OK
```

## 2. Survey

From `connector.py preflight`. Everything in this section is **measured**, not read from docs.

**GPU inventory, partition `gpu`:**

| Type | Nodes × cards | Compute capability | bf16 |
|---|---|---|---|
| H200 | 4 × 8 = 32 | 9.0 | yes |
| A100 | 2 × 4 + 1 × 3 = 11 | 8.0 | yes |
| V100-SXM2 | several × 3–4 | 7.0 | no |
| V100-PCIe | 4 × 2 | 7.0 | no |
| T4 | 1 × 4 | 7.5 | no |

**Partition `courses-gpu`** is separate and was almost entirely idle at the time of this run:
8 nodes idle carrying 30 P100s (2×3 + 6×4), plus 2 V100-SXM2 nodes busy and 4 nodes with no GPU.
P100 is compute capability 6.0, so no bf16.

**Partitions and walltime:**

| Partition | Max walltime | Note |
|---|---|---|
| `gpu` | 8 h | main GPU queue |
| `gpu-short` | 2 h | |
| `gpu-interactive` | 2 h | |
| `courses-gpu` | 24 h | course allocation, older cards |
| `short` | 2 days | **CPU only, and it is the default** |

**QOS limits**, measured from `sacctmgr`, several of which are not in the current runbook:

```
gpu             gres/gpu=4    8 submitted
multigpu        gres/gpu=8    8 submitted
gpu-short       gres/gpu=2    8 submitted
gpu-interactive               4 submitted, 02:00:00 wall
courses-gpu     gres/gpu=2
sharing         gres/gpu=2    4 submitted, 01:00:00 wall
lowpriority     gres/gpu=8
normal          (no limits)
```

My association: account `aly6980.202710`, QOS `normal`, no partition restriction.

**Storage.** `/home` 58% used cluster-wide, `/scratch` 91%, `/projects` 94%. `/tmp` and `/dev/shm`
are node-local and differ per node — on the login node `/tmp` is 337 G, on the H200 node it was
298 G with `/dev/shm` at 756 G.

**I could not determine my personal quota.** The `quota` command is not available on this cluster
and `lfs` is not applicable to a VAST filesystem. The README states `/home` is 75 GB fixed; I have
not verified that and am not reporting it as measured.

**Egress.** From the login node: `huggingface.co` 200, `github.com` 200,
`api.anthropic.com/v1/models` 401 (reachable, unauthenticated, which is the expected response).
From the compute node: `huggingface.co` 200, `github.com` 200, `pypi.org` 200. Compute nodes can
reach the internet, so weights do not have to be pre-staged — though staging them outside the GPU
allocation is still the right call, since download time on a held GPU is wasted GPU time.

**Toolchain.** Apptainer 1.4.5-3.el9, and `apptainer build --fakeroot` **succeeds**, so container
builds are possible without root. Modules present: `anaconda3/2024.06`, `miniconda3/24.11.1`,
`miniconda3/25.9.1`, `python/3.13.5`, and CUDA 12.1.1 / 12.3.0 / 12.8.0 / 13.2.0. No PyTorch
module exists. `conda` and `nvidia-smi` are both absent from the login node's PATH, as expected.

## 3. Job script

`compute/smoke_gpu.sbatch`, unchanged. It already does everything step 3 asks for: one GPU for ten
minutes, `nvidia-smi` plus the machine-readable identity line, five spaced `PROGRESS` lines, a
PyTorch 4096×4096 matmul guarded by an explicit import check, and a 2-second GPU telemetry sampler
cleaned up through a `trap`.

## 4. Submit and recover

```
submitted 10881573  (smoke_gpu.sbatch)  runner=hpc
```

The job id was written to `jobs.jsonl` at submit time, before anything else.

**What we were given:**

```
NVIDIA H200, 143771 MiB, 570.86.15, 9.0
```

That is 140 GB of VRAM, driver 570.86.15, CUDA 12.8, compute capability 9.0. For scale, every
week-3 measurement on this project was taken on an 8 GB card.

**Accounting, from `sacct`:**

```
10881573|COMPLETED|00:00:18|00:00.253||billing=104,cpu=4,gres/gpu=1,mem=16G,node=1
```

**Queue wait versus run time.** Submitted 00:39:35 UTC, started 00:39:46, finished 00:40:02.
**Queue wait about 11 seconds; runtime 18 seconds**, of which 15 seconds is the script's own
deliberate `sleep`. Anton's recollection that course-allocation GPU jobs start immediately holds
here for the general `gpu` partition too, at least for a single H200 at this time of day.

**Telemetry**, 8 rows at a 2-second cadence, fetched locally:

```
timestamp,gpu_idx,util_gpu_pct,util_mem_pct,mem_used_mib,mem_total_mib,temp_c,power_w
2026-10-06T20:39:47-04:00,0, 0, 0, 1, 143771, 40, 80.43
2026-10-06T20:39:49-04:00,0, 0, 0, 1, 143771, 40, 80.49
...
```

Flat at 0% utilisation and 1 MiB used throughout, which is correct: nothing ran on the GPU,
because of the finding in the next paragraph.

**The one substantive failure, and it is a real finding, not a run defect:**

```
PYTORCH: NOT IMPORTABLE in this environment -> No module named 'torch'
PYTORCH: skipping matmul benchmark (no fallback attempted)
```

RC told Venkat there is no PyTorch anywhere on Explorer. This confirms it on a compute node rather
than on their say-so. The script reported it explicitly instead of failing silently, which is the
behaviour step 3 asked for.

**Ledger:**

```
       run  state       gpus   elapsed  gpu_hrs    cumul  label
  10881573  COMPLETED      1       18s   0.0050   0.0050  3.1 smoke test, Jiahe, h200
total: 0.0050 GPU-hours across 1 runs
```

## 5. Deliberate failures

Two, not one, because the two limits fail through different paths.

**A — walltime past the partition limit.** `--time 24:00:00` on `gpu`, whose limit is 8 h:

```
sbatch: error: Batch job submission failed: Requested time limit is invalid (missing or exceeds some limit)
```

**B — more GPUs than any node has.** `--gres=gpu:h200:9`, against nodes carrying 8:

```
sbatch: error: Batch job submission failed: Requested node configuration is not available
```

Both printed their reason immediately and neither hung, but **they did not fail the same way**,
and the difference only showed up when I checked `sacct` afterwards.

**A left no trace.** No job id, no accounting record. The scheduler refused it outright.

**B left a record.** `sbatch` exited non-zero and the connector reported a rejection, yet Slurm had
already assigned job **10881625**:

```
10881625|fail-gres|FAILED|1:0|Submit 20:41:44|Start 20:41:44|End 20:41:44|Reason=None
```

Submit, start and end are the same second, exit code `1:0`, `Reason=None`, and no log file was ever
written, so it never reached a node. It is absent from `jobs.jsonl`, because `record_run` is only
called after a successful submit, so the ledger is unaffected — but `connector.py status`, which
reads `sacct`, will show it.

This is a third behaviour, alongside the clean refusal in A and the pends-forever case the README
warns about. Anyone auditing a sweep by `sacct` alone will find FAILED jobs with no log, no elapsed
time and `Reason=None`, and nothing on that row says what was wrong with the request. The reason
exists only in the `sbatch` stderr at submit time, which is why `audit.log` capturing `rc=1` on the
submit line matters.

**What I did not test, and why.** The README warns that an over-**QOS** GPU request behaves
differently: `sbatch` accepts it, returns a job id, and the job then pends forever on
`QOSMaxGRESPerJob`. `hpc.py` has a `_await_blocking_reason` path written specifically to catch
that, and it has never been exercised. Triggering it needs a request that a node *could* satisfy
but the QOS forbids — five to eight H200s on one node. I chose not to park that request on a
shared cluster to prove a point. It remains the one untested branch in the connector's submit
path, and whoever runs a real sweep will hit it first.

## 6. Summary

**Worked, in order:** key auth without a password; `check`; `preflight`; staging a script with CRLF
stripped; `sbatch` with an explicit GPU type; the blocking-reason check at submit; polling to a
terminal state; `sacct` accounting; log retrieval; artifact fetch to the local machine; the
GPU-hour ledger. Every one of those actions is in `audit.log`, 44 lines, including both failed
submits at `rc=1`.

**Failed:** PyTorch is not importable on the compute node, so the matmul did not run. Reported, not
worked around.

**GPU-hours consumed: 0.0050**, measured, single H200, 18 seconds elapsed.

**Measured versus inferred.** Everything in sections 1, 2, 4 and 5 is measured from command output
in this session. The GPU inventory table's bf16 column is **inferred** from compute capability
rather than tested. The 75 GB `/home` quota is **inherited** from the repo README and I could not
verify it. No figure in this report is an estimate.

**Surprising, and contradicting what I expected from section 2:** the wait for a single H200 on the
busy `gpu` partition was 11 seconds, while every H200 node showed as `mix` in `sinfo`. "Partly
allocated" clearly does not mean "you will wait."

---

## Two things for the group

### 1. The connector cannot submit a CPU-only job

`hpc.py:143` builds its flag list with

```python
f"--gres={opts.get('gres') or self.cfg.get('gres', 'gpu:1')}",
```

unconditionally, and `connector.py` filters falsy option values out before they reach it, so there
is no way to pass an empty `--gres`. Every job the connector submits therefore requests a GPU.

That matters more than it sounds. The `gpu-env-build` skill's own instruction is to build on a CPU
node, because a job holding an idle GPU through a package download is both wasteful and liable to
be killed. So the connector cannot perform the step its own skill tells you to perform first. I had
to bypass it and `sbatch` by hand, which means that build is **not** in `audit.log`.

Suggested fix: treat `--gres none` or a config value of `null` as "omit the flag".

### 2. The login node kills Python

Building the environment on the login node fails, and not with a quota or permission error:

```
bash: line 7: 2925772 Killed    python3 -m venv /scratch/$USER/venvs/torch
```

SIGKILL on `python -m venv`, which is about as light as Python gets. This is a per-user cgroup
limit, and it is RC's "everything must go through a job" rule showing up as an unexplained kill
rather than as a message. Worth a line in `RUNBOOK_hpc.md`, because the failure gives no hint about
its cause.

---

# Beyond the smoke test: a real GPU run, and the bf16 question answered

The smoke test above proves the pipe. Anton's stated top priority is one step past that: *"agentic
AI wrote some advanced code, and that code ran on a GPU ... and gave some nontrivial results."*
This section is that, at a scope I could finish today.

## Environment, built the hard way

PyTorch is not on the cluster, so I built one. Two things went wrong first, both worth recording.

**The login node kills Python.** `python3 -m venv` was SIGKILLed outright. The build job's `sacct`
line later explained why: peak RSS **11.9 GB**. That is far past any login-node cgroup, so RC's
"everything must go through a job" is enforced by the OOM killer rather than by a message.

**The connector cannot submit a CPU-only job**, so I could not use it for this. `hpc.py:143`
injects `--gres` unconditionally and `connector.py` strips falsy options before they reach it. The
build therefore ran through a hand-written `sbatch` and is **not** in `audit.log` — a declared gap
in this run's own audit trail.

Built on a CPU node, partition `short`, 8 CPUs, 16 GB:

```
torch 2.11.0+cu128, Python 3.13.9, 6.6 GB at /scratch/cao.jiahe/venvs/torch
elapsed 399 s, peak RSS 11.9 GB
```

## The benchmark

`dtype_bench.sbatch`, written for this run. One H200, 25-minute ceiling, square matmuls at
n = 4096 / 8192 / 16384 across four numeric paths, five warm-up iterations discarded before timing,
50 timed repetitions (20 at n=16384), GPU telemetry sampled every 2 s, and an
`env_attestation.json` written beside the results so a number can be tied to the environment that
produced it.

```json
{"job_id": "10882136", "node": "d4054", "torch": "2.11.0+cu128", "torch_cuda_build": "12.8",
 "cudnn": 91900, "driver": "570.86.15", "gpu_name": "NVIDIA H200",
 "compute_capability": "9.0", "vram_total_mib": 143167}
```

## Results, measured

| n | path | ms / matmul | TFLOP/s | peak MiB |
|---|---|---|---|---|
| 4096 | fp32, TF32 off | 2.667 | 51.5 | 224 |
| 4096 | fp32, TF32 on | 0.342 | 401.6 | 224 |
| 4096 | bf16 | 0.174 | **791.0** | 128 |
| 4096 | fp16 | 0.181 | 759.4 | 128 |
| 8192 | fp32, TF32 off | 21.407 | 51.4 | 800 |
| 8192 | fp32, TF32 on | 2.967 | 370.6 | 800 |
| 8192 | bf16 | 1.640 | 670.5 | 416 |
| 8192 | fp16 | 1.700 | 647.0 | 416 |
| 16384 | fp32, TF32 off | 166.118 | 53.0 | 3104 |
| 16384 | fp32, TF32 on | 25.507 | 344.9 | 3104 |
| 16384 | bf16 | 13.021 | 675.5 | 1568 |
| 16384 | fp16 | 13.583 | 647.6 | 1568 |

Peak GPU utilisation 100%, peak memory 3700 MiB, 240 telemetry rows. The card was genuinely
saturated, not idling.

## What this says about the project's bf16 question

Week 3 left the group with two incomparable generation timings on an 8 GB consumer card — 106.5
s/sample at float32, about 40 s/sample after a bf16 patch — a 2.6× gap nobody had attributed, with
every feasibility estimate denominated in the float32 figure. Three things now follow.

**bf16 against honest fp32 is worth far more than 2.6× on this hardware.** Measured here:
**12.8× to 15.4× faster, and about 2× less memory.** The consumer card's 2.6× is not the number to
budget against once the work moves to an H200.

**There is a third option nobody has discussed, and it may be the important one.** TF32 is a
hardware path that keeps float32 *storage* and tensors, and only reduces mantissa precision inside
the matmul unit. Turning it on is one line and changes no dtype anywhere in the model:

```python
torch.backends.cuda.matmul.allow_tf32 = True
```

That alone is **7.0× to 7.8× faster than strict fp32**, at identical memory. Ritwik's bf16 patch
rewrites `load_autoencoder` and casts model weights, which is why he flagged that it might change
output quality and nobody has checked. TF32 does not touch weights at all. **If TF32 gets most of
the speed without the comparability risk, the 2.5-hour experiment we have been talking about may
not be needed.** That is a claim about matmul throughput, not about the model, and it should be
tested on the real pipeline before anyone relies on it.

**fp16 is not worth considering.** It is consistently a touch slower than bf16 here and has a far
narrower dynamic range. There is no case for it on this hardware.

## Two operational findings that affect every GPU-hour estimate

**Setup dominated the job, by a factor of 28.** Of 489 seconds held on the H200, the benchmark
itself was **17 seconds**. The other 470 went to activating a 6.6 GB venv on the shared VAST
filesystem and a `pip install numpy`. At `gpu`-partition rates that is roughly 0.13 GPU-hours
bought to spend 0.005 on computation.

Fixes, in order of effort: build an Apptainer image once (`apptainer build --fakeroot` works here,
confirmed in the survey) and launch from it; or copy the venv to the node's local `/tmp` as the
first line of the job; or at minimum stop installing packages inside a GPU allocation. Any sweep
that pays this per cell will spend most of its allocation on filesystem latency, and the resulting
success-vs-GPU-hours curve will be measuring the filesystem.

**The connector's `fetch` does not retrieve results.** It pulls `*_<id>.out`,
`telemetry_<id>.csv` and `heartbeat_<id>.log` only, so `dtype_bench_<id>.csv` and
`env_attestation_<id>.json` — the actual outputs — had to be copied by hand. Worth widening the
pattern, or writing results to one of the names it already knows.

## Ledger

```
       run  state       gpus   elapsed  gpu_hrs    cumul  label
  10881573  COMPLETED      1       18s   0.0050   0.0050  3.1 smoke test, Jiahe, h200
  10882136  COMPLETED      1      489s   0.1358   0.1408  dtype bench, H200
total: 0.1408 GPU-hours across 2 runs
```

In completion order, as the connector reports it.

## Measured, inherited, inferred

**Measured this session:** every figure in the results table, the attestation block, both elapsed
times, the 11.9 GB build RSS, the 6.6 GB venv, the telemetry maxima, the GPU-hour ledger, both
failure messages, and every survey number in the smoke-test section.

**Inherited:** week 3's 106.5 s/sample and ~40 s/sample, from
`Analysis_of_AI_results_week3.md`. The 75 GB `/home` quota, from the shared repo's README,
unverified.

**Inferred:** the bf16 and TF32 speedup ratios, computed from the measured timings above with the
arithmetic shown in the job's own output. The claim that TF32 may make the bf16 comparability
experiment unnecessary is a **hypothesis**, not a measurement — it rests on matmul throughput, and
the model's real workload is not only matmul.

## Unverified claims

1. The TF32 result is measured on dense square matmuls. Whether it carries to the actual pipeline,
   where attention kernels and memory-bound operations matter, is untested.
2. My personal filesystem quota is unknown; `quota` is unavailable on this cluster.
3. The connector's `QOSMaxGRESPerJob` pending-forever branch remains unexercised, deliberately.
4. The 470-second setup cost was measured once, on one node, with a cold filesystem cache. It may
   be lower on a warm node and I have not repeated it.

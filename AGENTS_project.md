<!-- version: agents-project-v1  draft 2026-11-08 -->
<!-- Operator note. Computational instructions specific to this project.
     The bio/chem scope of the work is in PROJECT.md, not here.
     Split out of this repository's AGENTS.md (agents-v6, 2026-11-04).
     Text carried from that file is unchanged except the brief_sha256 row,
     which named a file the split removes. -->

# Takeda project: computational instructions

This is the project-specific half of the brief. The other half is four shared files that apply to
more than one project, and they are in the connector copy sitting beside this file:

| File | Covers |
|---|---|
| `agenticAI_with_GPUs/AGENTS_general.md` | Workspace, reporting rules R0 to R8, survival rules that apply to any run |
| `agenticAI_with_GPUs/AGENTS_gpu.md` | The connector, and survival rules for work sent to an external GPU |
| `agenticAI_with_GPUs/AGENTS_hpc.md` | The Explorer cluster and Slurm |
| `agenticAI_with_GPUs/AGENTS_aws.md` | AWS, currently a placeholder |

**Read all four that apply to the backend you were given, before the first unit of work.** Where
this file and one of them disagree, this file governs; say in your report that it did.

`PROJECT.md` holds the science: targets, methods, success criteria, compute ceiling, and S10,
which is this project's own survival rule.

---

## What the operator set up for you

**The GPU connector** is the directory named `agenticAI_with_GPUs` beside this file; its CLI is
`agenticAI_with_GPUs/compute/connector.py`, and its skills are in
`agenticAI_with_GPUs/.claude/skills/`. How to use it, what to record about it and how to handle
`audit.log`, `jobs.jsonl` and `connector_config.json` are in `agenticAI_with_GPUs/AGENTS_gpu.md`,
whose own paths are relative to that directory.

What is specific to this project is the **recording module**, below. The operator stages it to the
cluster before the run; you cannot stage it yourself.

---

## Recording what the run produces

Record every design, every score, every clustering decision and every job's cost through `emit`,
as the work happens, and write the curve with it. Do not write your own ledger, results CSV or
curve plotter in its place: a curve assembled any other way cannot be put on the same axis as
another run's.

### Reaching `emit`: Explorer and Slurm only

**Everything in this subsection is backend-specific.** The contract below it is not. On a backend
with no Slurm scheduler, `emit` as staged has no equivalent yet: report that and stop rather than
inventing one.

`emit` is one Python module, standard library only, which the operator stages to the cluster before
the run at `$HPC_PROJECT_DIR/lib/emit.py` (default `$HOME/hpcjobs/lib/`). Its docstring is the
reference; read it there. If it is not there, report that and stop rather than writing a substitute.

Every job script that records declares, before the first Python call:

```bash
export PYTHONPATH="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/lib:${PYTHONPATH:-}"
export RUN_ID="<one id for the whole run>"
export RUN_DIR="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/runs/$RUN_ID"
```

**One `RUN_ID` for the whole run**, not one per job, chosen once and recorded in your report — it
is what groups your jobs into one run, and what the operator uses to collect them. `connector.py
submit` exports only `HPC_PROJECT_DIR`, so a script that omits these fails at the first record.

The actual output directory a stage writes to may not match the run folder name alone — it can be a composite like `<config>_<task>_<run_name>`, depending on how the job script names its working path. Confirm the real output path by checking what a stage actually wrote, rather than assuming it matches `$RUN_DIR` or `$RUN_ID` directly; a run lost time looking for output under the wrong assumed name before finding it under the composite one.

### What to record

Four places below name Slurm directly, because `emit` reads `SLURM_JOB_ID` itself and takes a
job's cost from `sacct`: the `design` and `job_cost` rows of the table, and the two sentences
after it about when to record a cost. Everything else here is true of any backend.

```python
import emit

emit.write("run_started", model=..., arm=..., harness=..., brief_sha256=..., workspace_root=...)

with emit.stage("inference"):
    emit.design(path, target="TrkA", method="independent", seed=seed)

with emit.stage("evaluation"):
    emit.score(design_id, seq_idx=3, ipae_angstrom=5.8, plddt_0to1=0.934, scrmsd_angstrom=1.12)
    emit.cluster(cluster_id, members, method="tmalign", threshold=2.0, compared_structurally=True)

with emit.stage("admin"):
    emit.job_cost(job_id, state="COMPLETED", elapsed_s=415, gpus=1, start_utc=..., end_utc=...)
    emit.curve()
```

What each call is for, and what it does for you:

| Call | Records | Note |
|---|---|---|
| `write("run_started", ...)` | the run's identity | Once per run, in the first job. `brief_sha256` is the SHA-256 of `AGENTS_project.md`, the same value you put in `agents_md_sha256` under R0. The shared brief files are recorded in R0's `shared_briefs`, not here |
| `design(path, ...)` | one structure | Hashes the file and attributes it to the job from `SLURM_JOB_ID`. Never pass a job id |
| `score(design_id, seq_idx, ...)` | one scored sequence | **Computes** `success` from the rule; you never pass it. Metric names carry units: `ipae_angstrom`, `plddt_0to1`, `scrmsd_angstrom`. `rule_id` defaults to `strict-v1`; `repo-v1` is the `>=` pLDDT variant |
| `cluster(...)` | one clustering decision | `compared_structurally=True` only if structures were actually compared |
| `job_cost(job_id, ...)` | what one job cost | Charged to `job_id`, the job being costed, not the job making the call. Computes GPU-hours itself. Take every field from `sacct -j <id> -X -P -n -o JobID,State,ElapsedRaw,Start,End,Partition,NodeList`, after the job has left the queue |
| `curve()` | `$RUN_DIR/curve.csv` and `curve.png` | The same function the operator's tools use, so your figure and theirs cannot disagree |
| `run_ended(outcome, reason)` | how the run finished | Once, at the end, **including** a run that produced nothing |

**`job_cost` for every job, including failed ones and ones cancelled while pending.** A failed
allocation is charged in full, and a curve that omits it is retrospectively optimistic. A job's own
`sacct` figures are not final while it runs, so record a job's cost after it ends — from a later
job's `admin` stage, or from a short CPU-only job on `--partition=short`, which costs no GPU-hours.

**The curve has one point per job.** `curve()` places a job's successes at the cumulative GPU-hours
when that job ended. A (target, method) pair run as one job gives a one-point curve; run as a
sequence of shorter jobs, each with its own `job_cost`, it gives a curve with shape.

A call with a wrong field name, an unknown metric or a missing required field **raises inside the
job**. That is intended: fix the call, do not catch the error. A missing record is read later as
absence, which is worse than a failed job.

---

## Operator checklist, additions for this project

The general items are in `agenticAI_with_GPUs/AGENTS_general.md`. For this project, also:

> Before the run, stage the recording module to the cluster: `python eval/stage_to_cluster.py`
> from the project repository. The agent cannot do this step, because it cannot read that
> repository.

> Put `AGENTS_project.md`, `PROJECT.md` and a connector copy in an empty directory outside the
> project repository, and start the agent there. The connector copy is what makes the four shared
> brief files reachable, so it is required even on a run that will not reach a GPU.

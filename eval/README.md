# eval/ — recording what a run produced, so two runs can be compared

Eight Python files. **The agent is meant to use exactly one of them.**

The problem this exists for: across thirteen run records spanning five models and two months, not
one carries a cost curve built from evidence. Every run recorded what it produced — afterwards, in
a format it invented, with no link back to the allocation that paid for it. Three of those runs
produced a curve; all three files are incompatible, one is wrong by a factor of 9, and one has 74%
of its points filled in by assumption rather than measurement.

That is not a quality problem. Those were good runs. It is that nothing recorded **when** a success
happened and **what had been spent at that moment**, so the curve had to be reconstructed, and every
run reconstructed it differently.

---

## Who runs what

![Agent side, operator side](../docs/who_runs_what.png)

Left of the wall is everything the agent calls. Right of it is everything that reads the result and
grades it. Evidence is produced by the job and read by something the agent does not control, which
is what makes a number in MLflow one the agent could not have typed.

Two files carry a red edge because running them would let the agent mark its own work:

- **`record.py`** is the grader. It computes the gap list — which jobs lack a scheduler row, whether
  scores resolve to designs, whether hashes were ever taken. An agent that reads it learns exactly
  which gaps are checked and can fill those fields instead of doing the work behind them.
- **`mlflow_load.py`** writes the scorecard. If the agent could write there, the number on the
  screen is a number the agent typed.

`fetch_events.py`, `validate.py` and `watch.py` are not dangerous for the agent to run, just not its
job — they are the operator's reading path.

**The one door is `emit.assemble()`.** The brief asks the agent for a figure; ship none and it
writes its own plotter, which is how three incompatible curve files happened. So it gets a plotter —
but the same one the operator uses:

```
emit.curve()   on the compute node  ->  calls emit.assemble()  ->  curve.csv + curve.png
record.py      on the laptop        ->  calls emit.assemble()  ->  the record MLflow reads
```

A difference between the agent's figure and the operator's chart is now a bug in one place rather
than a discrepancy between two independent plotters. The door is safe because `assemble()` only
reads records and arranges them: it cannot invent a success, because `score()` computes `success`
from the declared rule, and it cannot change a cost, because `job_cost()` computes GPU-hours from
the scheduler's elapsed seconds.

---

## How evidence leaves a run

![How evidence leaves an agent run](../docs/tool_call_timeline.png)

Read it top to bottom. There is no arrow between the agent and MLflow anywhere on the diagram.

The agent submits through the connector, which writes `jobs.jsonl` and `audit.log` as a side effect
of submitting. The job starts on a compute node, imports `emit`, and records what it produces as it
produces it. At the end it records what the job cost and writes its own curve. Then a separate
collector pulls the records back over the connector's own SSH, rebuilds the record, and updates
MLflow in place.

Nothing is pushed from the cluster — compute nodes have outbound internet but no route to your
laptop, so every path is this side going and looking. Thirty seconds between polls is not a
compromise: `sacct` lags job completion by seconds to a minute, so polling faster adds SSH traffic
to a shared login node without showing anything sooner.

---

## The seven verbs

This is the whole surface the agent touches. A verb earns its own name only when it does work the
caller would otherwise get wrong; anything that is merely a set of fields goes through
`emit.write()` and adds no name.

| Verb | What it does that the caller would get wrong |
|---|---|
| `emit.design()` | hashes the file — without it an artifact cannot be verified later |
| `emit.score()` | **computes** `success` from the declared rule, so a score and the rule it cites cannot disagree |
| `emit.cluster()` | carries `compared_structurally` — what separates a clustering result from a shortcut on chain count |
| `emit.job_cost()` | computes `gpu_hours` from `elapsed_s × gpus / 3600`, in one place |
| `emit.stage()` | a context manager, so `stage_ended` is written even when the body raises |
| `emit.curve()` | assembles the curve from the run's own records, with the function `record.py` also uses |
| `emit.write()` | the escape hatch, validated against the schema so it is not a back door |

```python
import emit

with emit.stage("inference"):
    emit.design(f"{run}/designs/trka_040.pdb", target="TrkA", method="independent")

with emit.stage("evaluation"):
    emit.score("trka_040", seq_idx=3, ipae_angstrom=5.8,
               plddt_0to1=0.934, scrmsd_angstrom=1.12)

with emit.stage("admin"):
    emit.job_cost("11451240", state="COMPLETED", elapsed_s=415, gpus=1,
                  start_utc="...", end_utc="...")
    emit.curve()
```

Note what is **not** in those calls: no job id, no run id, no stage, and no `success`. `emit` reads
`SLURM_JOB_ID` from Slurm and `RUN_ID` / `RUN_DIR` from the job environment, `stage()` sets
`RUN_STAGE` for the duration, and `success` is computed. Each is a thing nobody was ever asked to
type, so none of them can be forgotten.

`job_cost` is recorded for **every** job, including the ones that failed and the ones cancelled
while pending. A failed allocation is charged in full, and a curve that quietly omits it is
retrospectively optimistic.

### Where the ids come from

`RUN_ID`, `RUN_DIR` and `RUN_STAGE` are set by the **job script**, not by the connector —
`connector.py submit` exports only `HPC_PROJECT_DIR` and the cache paths (`runners/hpc.py:107`):

```bash
export PYTHONPATH="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/lib:${PYTHONPATH:-}"
export RUN_ID="${RUN_ID:-<one id for the whole run>}"
export RUN_DIR="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/runs/$RUN_ID"
```

One `RUN_ID` for the whole run, not one per job: it is what groups several jobs into one run, and
what the operator passes to `fetch_events.py` afterwards.

### One file per writer

Records go to `$RUN_DIR/events/<job>-<pid>.jsonl`, not to one shared file. Several jobs write at
once, and an append from two processes to one file on a cluster filesystem is not atomic. Readers
merge the directory by `(utc, seq)`. Each file is independently valid and every line is `fsync`'d,
so a walltime kill costs only the lines never flushed.

---

## Running it

```bash
pip install -r eval/requirements.txt

# before a run: push the one module the agent needs
python eval/stage_to_cluster.py

# during or after: pull the records and rebuild
python eval/fetch_events.py --list                        # find the agent's RUN_ID
python eval/fetch_events.py --run-id <id> --dest eval/out/<name>
python eval/record.py eval/out/<name> -o eval/out/records/<name>.json
python eval/mlflow_load.py eval/out/records

python -m mlflow ui --backend-store-uri sqlite:///eval/out/mlflow.db
```

`watch.py` is those three on a 30-second timer, for watching a run as it happens.

Everything under `eval/out/` is derived and gitignored. On Windows use `python -m mlflow`, not
`mlflow.exe`, which fails with "Access is denied" under Store Python. MLflow 3 refuses the file
store, so the backend URI must be SQLite.

### Checking a run before trusting it

```bash
python eval/validate.py <run_dir> --require 2
```

```
0  the log parses and every record carries the envelope
1  the run declares itself: run_started, rule_declared, run_ended
2  every score resolves to a design, every design to a job   <- the cost curve
3  every design hash matches the file on disk                <- reproducibility
```

Level 2 is the one that matters: it is the condition under which a success can be placed on a
compute axis, which is the brief's headline deliverable.

**What it rejects, and why that is the feature.** Verified by test: an old column name
(`pLDDT_0to1`), a scale-free one (`plddt`), a metric the rule needs but the score omits, an
undeclared rule, an invented outcome, an unknown stage, an unknown record kind, a design file that
is not on disk, and a `success` value that contradicts its own rule. Each of those would otherwise
be written happily and read back as absence — a run that looks like it measured nothing, three weeks
later, with no way to tell it from one that genuinely did.

---

## What has been proven, and what has not

Tested end to end on real cluster hardware, run `trka-pilot-20261028T162307Z`.

| | state | evidence |
|---|---|---|
| design → job, hashed | **closed** | 12 structures, job id from Slurm, real sha256. First time in this project. |
| records survive a walltime kill | **closed** | `fsync` per line |
| curve assembled from records | **closed** | see below |
| one schema, one staged file | **closed** | `runspec.py` merged into `emit.py` |
| score → design, **by an agent** | open | no agent has yet called `emit.score` |
| `job_cost` called by an agent | open | never run inside a real job |
| two runs on one axis | open | needs the two rows above, from two runs |

**The curve check.** 216 scored sequences from that run's own metrics table, its 12 design records
with their real hashes, and `sacct` output queried live were pushed through the API and the result
compared against the curve that run built by hand:

```
replayed: 8 job_cost, 216 scores, 3 clusters
disagreements with the CSV's own success column: 0

job_id,ended_utc,gpu_hours,cum_gpu_hours,cum_raw,cum_unique,note
11447051,2026-10-28T14:59:25,0.0,0.0,0,0,CANCELLED
11449306,2026-10-28T15:33:52,0.1878,0.1878,0,0,FAILED
11449478,2026-10-28T15:35:20,0.0242,0.2119,0,0,CANCELLED
11450289,2026-10-28T15:48:15,0.0525,0.2644,0,0,COMPLETED
11451240,2026-10-28T16:46:47,0.1153,0.3797,0,0,COMPLETED
11451922,2026-10-28T17:14:09,0.2167,0.5964,3,3,COMPLETED
11452731,2026-10-28T18:13:46,0.2706,0.8669,3,3,COMPLETED
11453985,2026-10-28T18:53:50,0.4175,1.2844,3,3,COMPLETED
```

Every cumulative GPU-hour figure agrees with the run's hand-built `successes_vs_compute.csv` on all
six shared rows, and all 216 recomputed `success` values agree with its own column. It also adds
two rows the hand-built file omitted: a job cancelled while pending at 0.0000 GPU-hours, and the
final 0.4175 that brings the total to 1.2844.

---

## What this does not fix

The wall decides who may run what. **It does not make the agent record.**

In the one run where this was tested, the brief told the agent to record every design and every
score. It called `emit.design` — two lines inside a loop it was already writing — and skipped
`emit.score`, which would have meant editing its own analysis script. Same brief, same rule, same
run, same agent.

The contrast case is instructive: the connector's job ledger caught 68 of 68 jobs in an earlier run,
not because the brief asked nicely, but because writing that line is a side effect of submitting,
which the agent had to do anyway to get a job to run.

> Recording happens when it is a side effect of something the agent wants, and does not when it is
> an extra chore.

So the remaining work is not on either side of the wall. It is making the recording a by-product:
a shipped function that returns the success counts the agent needs for its own report, and records
the scores while computing them. `emit.curve()` helps from the other side — a curve that comes out
empty is loud, where a missing `emit.score` is silent.

---

## A parsing defect worth remembering

The first version of the ledger reader matched the Slurm state field with `\S+`. Slurm writes
`CANCELLED by 104766`, with spaces, so six rows of the Oct 7 ledger never parsed — 0.2092 GPU-h, and
more importantly *every cancelled job*. Cancelled work is self-inflicted spend, which
`PROJECT.md:240` specifically asks to be accounted for, so the parser was hiding the one category
the brief cares most about.

`record.py` now reconciles its parse against the ledger's own stated total and sets
`sacct_reconciles`. A run where our arithmetic disagrees with its source says so in the UI instead
of looking authoritative.

---

## Files

| | |
|---|---|
| `emit.py` | the one module staged to the cluster — schema, seven verbs, the curve assembler. Standard library only, so it imports on a login node and inside a job. |
| `stage_to_cluster.py` | pushes `emit.py` to `$HPC_PROJECT_DIR/lib` |
| `fetch_events.py` | pulls `$RUN_DIR/events/` back using the connector's own SSH, so no new transport and the pull still lands in `audit.log` |
| `record.py` | one run directory → one run record JSON. Every field nullable: a missing source produces `null`, never zero and never a guess. |
| `validate.py` | conformance levels 0–3 |
| `mlflow_load.py` | records → MLflow. Idempotent: a record carries a fingerprint over its evidence, and a changed record replaces its prior run rather than creating a second one. |
| `watch.py` | fetch → record → load, on a timer |
| `runspec.py` | a shim. The schema lives in `emit.py`; this only keeps `validate.py` importing and is **not** staged. |
| `jobs/emit_smoke.sbatch` | CPU, six seconds, zero GPU-hours — proves `emit` imports and runs on a compute node |
| `jobs/emit_drip.sbatch` | the same spread over several minutes, so a poll loop has something to show |

Both smoke jobs write placeholder designs with invented metrics and say so in their `run_ended`
record, so no reader can mistake them for results.

## Design docs

- [`docs/RUN_SCHEMA.md`](../docs/RUN_SCHEMA.md) — the record specification
- [`docs/EVAL_FRAMEWORK.md`](../docs/EVAL_FRAMEWORK.md) — the framework design
- [`findings/PRIOR_ART.md`](../findings/PRIOR_ART.md) — open-source alternatives considered

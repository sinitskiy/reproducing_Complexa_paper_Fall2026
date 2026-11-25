# eval/

**This project's evaluation policy, and the checks specific to it.**

The tooling that *does* the recording moved to `agenticAI_with_GPUs/compute/` — it is generic to any
agentic GPU run, and one project's science stored in a shared repository reads as a general fact.
What stays here is the part that is ours:

| | |
|---|---|
| `../rules.json` | the profile: our metrics, our enums, our domain records, our scoring rules. Beside `PROJECT.md`, because it is policy, not code |
| `checks/check_silent_zeros.py` | a check written against failures this project actually had |
| `proposed_curve_resolution.py` | a proposal about curve resolution under our evaluation protocol |
| `out/` | derived, gitignored |

**A threshold now lives in data, not in a module.** `rules.json` declares `strict-v1` and `repo-v1`;
`emit` loads it at import and reports its sha256 on `run_started`, so every number a run produces
states which thresholds produced it. Changing a threshold is a change to that file, visible in a
diff, and it cannot be done by editing code.

---

## Why this exists

The project's central question is *which method wins under matched compute*. Answering it means
putting two runs on the same axis: successes found, against GPU-hours spent.

Today that is not possible, and the reason is not run quality.

We have **sixteen run records** spanning five models and three months. Three of those runs produced a
cost curve. All three curve files are in different formats, and none has a measured x-axis:

| run | what its curve actually is |
|---|---|
| 2026-10-07 | one row's cost reported as `4.5377` GPU-h, then corrected to `0.4977` — **wrong by 9×** |
| 2026-10-25 | 230 points, of which 30 are measured and **170 are "inferred (uniform attribution)"** |
| 2026-10-28 | measured per job, but only 6 points, and no record exists between job start and job end |

Those were careful runs by capable agents. The 2026-10-25 run has a flawless 36-row GPU-hour ledger
— every figure verified. It still had to **assume 74% of its own curve shape**, because nothing
recorded *when* a success happened and *what had been spent at that moment*. That information was
never captured, so every run reconstructed it afterwards, and every run reconstructed it
differently.

**That is the gap.** Not missing analysis — missing records.

---

## What it does about it

Three ideas, in order of importance.

**1. The job records what it produced, as it produces it.** Not a CSV written afterwards by a
script the agent invented, but a function call with a fixed name and validated fields. A typo
raises inside the job, loudly, instead of being read back three weeks later as absence.

**2. The record carries its own job id.** `emit` reads `SLURM_JOB_ID` from the environment. No
caller ever passes it, so the link from a structure to the allocation that paid for it cannot be
forgotten.

**3. The agent writes; something else reads.** The tools that grade a run are not the tools the
agent runs. That separation is what makes a number in the dashboard one the agent could not have
typed.

---

## Who runs what

![Agent side, operator side](../docs/who_runs_what.png)

Left of the wall is everything the agent calls. Right of it is everything that reads the result.

Two files carry a red edge:

- **`record.py`** is the grader — it computes the gap list. An agent that reads it learns exactly
  which gaps are checked, and can fill those fields instead of doing the work behind them.
- **`mlflow_load.py`** writes the scorecard. If the agent could write there, the number on screen is
  a number the agent typed.

`fetch_events.py`, `validate.py` and `watch.py` are not dangerous for an agent to run, just not its
job.

**One function crosses the line on purpose.** The brief asks the agent for a figure. Ship none and
it writes its own plotter — which is how three incompatible curve files happened. So it gets a
plotter, and it is the same one the operator uses:

```
emit.curve()   on the compute node  ->  emit.assemble()  ->  curve.csv + curve.png
record.py      on the laptop        ->  emit.assemble()  ->  the record the dashboard reads
```

A disagreement between the agent's figure and the operator's chart is now a bug in one place, not a
discrepancy between two independent plotters. The door is safe because `assemble()` only reads
records and arranges them — it cannot invent a success, and it cannot change a cost.

---

## How a run flows through it

![How evidence leaves an agent run](../docs/tool_call_timeline.png)

Read it top to bottom. **There is no arrow between the agent and the dashboard anywhere.**

The agent submits through the connector, which writes `jobs.jsonl` and `audit.log` as a side effect.
The job starts on a compute node, imports `emit`, and records as it works. At the end it records
what the job cost and writes its own curve. A separate collector then pulls those records back and
updates the dashboard.

Nothing is pushed from the cluster — compute nodes have outbound internet but no route to your
laptop, so every path is this side going and looking.

---

## If you are writing an agent job

One module, staged to the cluster. One import.

```python
import emit

with emit.stage("inference"):
    emit.design(f"{run}/designs/trka_040.pdb", target="TrkA", method="independent")

with emit.stage("evaluation"):
    emit.score("trka_040", seq_idx=3, ipae_angstrom=5.8,
               plddt_0to1=0.934, scrmsd_angstrom=1.12)

with emit.stage("admin"):
    emit.job_cost("11451240", state="COMPLETED", elapsed_s=415, gpus=1)
    emit.curve()
```

Note what is **not** in those calls: no job id, no run id, no stage, and no `success`. Each is read
or computed, so none of them can be forgotten or asserted.

### The seven verbs

A verb earns its own name only when it does work the caller would otherwise get wrong. Everything
else goes through `emit.write()` and adds no name.

| Verb | Why it is not just a dict |
|---|---|
| `design()` | hashes the file — without it an artifact cannot be verified later |
| `score()` | **computes** `success` from the declared rule, so a score cannot contradict the rule it cites |
| `cluster()` | carries `compared_structurally` — what separates real clustering from a shortcut on chain count |
| `job_cost()` | computes `gpu_hours` from `elapsed_s × gpus / 3600`, in one place |
| `stage()` | a context manager, so the closing record is written even when the body raises |
| `curve()` | assembles the curve with the same function the operator uses |
| `write()` | the escape hatch, still validated against the schema |

Record `job_cost` for **every** job, including failures and jobs cancelled while pending. A failed
allocation is charged in full, and a curve that omits it is retrospectively optimistic.

### What the job script must set

`connector.py submit` exports only `HPC_PROJECT_DIR`, so the job script declares the rest:

```bash
export PYTHONPATH="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/lib:${PYTHONPATH:-}"
export RUN_ID="${RUN_ID:-<one id for the whole run>}"
export RUN_DIR="${HPC_PROJECT_DIR:-$HOME/hpcjobs}/runs/$RUN_ID"
```

**One `RUN_ID` for the whole run**, not one per job — it is what groups several jobs into one run.

Records land in `$RUN_DIR/events/<job>-<pid>.jsonl`, one file per writing process, every line
`fsync`'d. Concurrent jobs cannot corrupt each other, and a walltime kill costs only the lines never
flushed.

---

## If you are reading a run

There is no staging step any more: `emit` is in the connector copy the agent already reads.

```bash
pip install -r eval/requirements.txt
C=agenticAI_with_GPUs/compute

export MLFLOW_TRACKING_URI="sqlite:///eval/out/mlflow.db"
export MLFLOW_ARTIFACT_ROOT="eval/out/mlartifacts"
export MLFLOW_EXPERIMENT_NAME="proteina-complexa"

python $C/fetch_events.py --list                               # find the agent's RUN_ID
python $C/fetch_events.py --run-id <id> --dest eval/out/<name>
python $C/record.py eval/out/<name> -o eval/out/records/<name>.json
python $C/mlflow_load.py eval/out/records

python -m mlflow ui --backend-store-uri sqlite:///eval/out/mlflow.db
```

The three `MLFLOW_*` variables are this project's store and experiment name. The loader no longer
hardcodes them, so another project using the same engine does not write into our database.

`watch.py` is those three on a 30-second timer, for following a run as it happens. Thirty seconds
is not a compromise — `sacct` lags job completion by up to a minute, so polling faster only adds SSH
traffic to a shared login node.

Everything under `eval/out/` is derived and gitignored. On Windows use `python -m mlflow`, not
`mlflow.exe`; and MLflow 3 refuses the file store, so the backend must be SQLite.

### Checking a run before trusting it

```bash
python eval/validate.py <run_dir> --require 2
```

```
0  the log parses and every record carries the envelope
1  the run declares itself
2  every score resolves to a design, every design to a job   <- the cost curve
3  every design hash matches the file on disk                <- reproducibility
```

**Level 2 is the one that matters** — it is the condition under which a success can be placed on a
compute axis.

It rejects, by test: an old column name (`pLDDT_0to1`), a scale-free one (`plddt`), a metric the
rule needs but the score omits, an undeclared rule, an invented outcome, an unknown stage, an
unknown record kind, a design file that is not on disk, and a `success` that contradicts its own
rule. Each would otherwise be written happily and read back as absence.

---

## Where this stands

Tested end to end on real cluster hardware, run `trka-pilot-20261028T162307Z`.

| | state | evidence |
|---|---|---|
| design → job, hashed | **done** | 12 structures, job id from Slurm, real sha256 — a first for this project |
| records survive a walltime kill | **done** | `fsync` per line |
| curve assembled from records | **done** | see below |
| one schema, one staged file | **done** | no second file to go stale |
| score → design, **by an agent** | open | no agent has yet called `emit.score` |
| `job_cost` called by an agent | open | never run inside a real job |
| **two runs on one axis** | open | needs the two rows above, from two runs |

**The curve check.** 216 scored sequences from a real run's own metrics table, its 12 design records
with their real hashes, and `sacct` output queried live, pushed through the API and compared against
the curve that run had built by hand:

```
replayed: 8 job_cost, 216 scores, 3 clusters
disagreements with the run's own success column: 0

job_id      ended_utc             gpu_h   cum_gpu_h  raw  uniq  state
11447051    2026-10-28T14:59:25   0.0000  0.0000     0    0     CANCELLED
11449306    2026-10-28T15:33:52   0.1878  0.1878     0    0     FAILED
11449478    2026-10-28T15:35:20   0.0242  0.2119     0    0     CANCELLED
11450289    2026-10-28T15:48:15   0.0525  0.2644     0    0     COMPLETED
11451240    2026-10-28T16:46:47   0.1153  0.3797     0    0     COMPLETED
11451922    2026-10-28T17:14:09   0.2167  0.5964     3    3     COMPLETED
11452731    2026-10-28T18:13:46   0.2706  0.8669     3    3     COMPLETED
11453985    2026-10-28T18:53:50   0.4175  1.2844     3    3     COMPLETED
```

Every cumulative figure matches that run's hand-built curve on all six shared rows, and all 216
recomputed `success` values match its own column. It also adds two rows the hand-built file omitted:
a job cancelled while pending at 0.0000 GPU-h, and the final 0.4175 that completes the 1.2844 total.

---

## What this does not fix

The design decides who may run what. **It does not make an agent record.**

In the one run where this was tested, the brief told the agent to record every design and every
score. It called `emit.design` — two lines inside a loop it was already writing — and skipped
`emit.score`, which would have meant editing its own analysis script. Same brief, same rule, same
run.

The contrast is worth knowing before writing the next brief. The connector's job ledger caught
**68 of 68 jobs** in an earlier run, not because the brief asked nicely, but because writing that
line is a side effect of submitting — something the agent had to do anyway.

> Recording happens when it is a side effect of something the agent wants. It does not happen when
> it is an extra chore.

So the next step is not more rules. It is making the recording a by-product: a function that returns
the success counts the agent needs *for its own report*, and records the scores while computing
them. `emit.curve()` helps from the other side — a curve that comes out empty is loud, where a
missing `emit.score` is silent.

---

## Files

| | |
|---|---|
Here:

| | |
|---|---|
| `../rules.json` | the profile — metrics, enums, domain records, `strict-v1` and `repo-v1`. Hashed onto `run_started` |
| `checks/check_silent_zeros.py` | cross-checks `pair_summary.csv` against `curves/*.csv`, and says so when the cross-check is impossible rather than silently reporting no errors |
| `proposed_curve_resolution.py` | proposal: resolve the curve inside a job window instead of only at its end, so the protocol's five checkpoints are readable |
| `requirements.txt` | `mlflow`, for the reader tools |

Moved to `agenticAI_with_GPUs/compute/`:

| | |
|---|---|
| `emit.py` | schema, seven verbs, curve assembler. Standard library only, so it imports on a login node and inside a job. Loads `rules.json` at import |
| `fetch_events.py` | pulls `$RUN_DIR/events/` back using the connector's own SSH, so no new transport and the pull still lands in `audit.log` |
| `record.py` | one run directory → one record. Every field nullable: a missing source reads as `null`, never zero and never a guess |
| `validate.py` | conformance levels 0–3 |
| `mlflow_load.py` | records → MLflow. Idempotent: a record carries a fingerprint over its evidence, and a changed record replaces its prior run rather than creating a second |
| `watch.py` | fetch → record → load, on a timer |
| `emit_smoke.sbatch` | CPU, six seconds, zero GPU-hours — proves `emit` runs on a compute node |
| `emit_drip.sbatch` | the same, spread over minutes, so a poll loop has something to show |

Deleted: `stage_to_cluster.py`, which pushed `emit.py` to `$HPC_PROJECT_DIR/lib` and is unnecessary
now the agent can read the module directly; and `runspec.py`, a shim over `emit`.

Both smoke jobs write placeholder designs with invented metrics and declare it in their `run_ended`
record, so no reader can mistake them for results.

**One defect worth inheriting.** The first ledger reader matched Slurm's state field with `\S+`.
Slurm writes `CANCELLED by 104766`, with spaces, so every cancelled job silently failed to parse —
hiding exactly the category the brief most wants accounted for. `record.py` now reconciles its parse
against the ledger's own stated total, so a disagreement surfaces instead of looking authoritative.

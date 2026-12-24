# Compute accounting for §1 runs

**Subtask 1.4.** What every arm records about its own spend, and in what form.

**Status: v2.** The three values §5 left open were answered on 2026-10-14 from a measured §1 run
on Explorer. Two came back as gaps rather than numbers, and one of them changes §2. Everything
else is fixed by `EVALUATION_PROTOCOL.md` §2 and is restated here only so a run can be written
against it.

**Why this exists.** §2.3 of the protocol is about why a spend reconstructed from wall clock
afterwards cannot support a comparison. The fix is to emit the breakdown during the run, which
costs nothing if it is designed in and is impossible to recover if it is not.

Week 4 is the worked example. Two totals exist for the same work and they are not two measurements
of the same quantity: the 30-cell grid sums to 26.42 GPU-hours, the 15 target×method units sum to
13.21, and the ratio is 1.9998. The `mpnn` and `self` rows for a given unit differ by at most 1.23 s
of cumulative spend, so that is one generation run scored twice, not two runs. 13.21 is the per-arm
total; the 30-cell sum double-counts generation.

The trap is that 26.42 sits within 1.2% of `sacct`'s independently measured 26.74, so the
double-counted figure looks corroborated by hardware and is not. A ledger that records spend per
arm as it happens cannot produce this ambiguity, which is the whole argument for this file.

---

## 1. The unit

**GPU-seconds on one pinned SKU, single-tenant, one arm at a time.**

Not wall-clock. Not GPU-hours summed over cells. A number in these records is seconds during which
that arm held that device for its own work.

Multi-GPU: charge `elapsed × devices`. An arm holding 2 GPUs for 100 s is charged 200 GPU-seconds.

---

## 2. What is charged, and what is not

Verbatim from §2.1 and §2.2, because these are the lines a run will get wrong.

### Charged

| | |
|---|---|
| Backbone / complex generation | the obvious one |
| Inverse folding, sequence design | ProteinMPNN, LigandMPNN, or the arm's own |
| **Every in-loop verifier or predictor call** | see §2.3 below — this is the one that breaks comparisons |
| Internal filtering, ranking, reranking | including the arm's own built-in filters |
| Restarts, retries, failed trajectories | a failure costs what it cost |
| Per-target adaptation | anything the arm does to tune itself to this target |
| **Target preprocessing** | **moved here from Not charged — see below** |

### Not charged

| | Why |
|---|---|
| Held-out evaluation | charged to the benchmark, identical for every arm |
| One-time setup | weight downloads, environment build, container pull |

### Preprocessing is charged, not excluded

§2.2 excludes target preprocessing *because* it is "computed once per target and reused by every
arm from a shared read-only cache". That premise does not currently hold, so the exclusion does
not either.

Verified 2026-10-14: there is no MSA artifact anywhere in the repo, no `.a3m`, no mmseqs output,
and no cache. The only template-related file in the week-4 run is `cpu15_templates.sbatch`, a
diagnostic whose output was never archived. Meanwhile GPU nodes *can* reach `api.colabfold.com`,
and a TrkA run fetched `uniref.a3m` and `pdb70.m8` at run time — so arms are computing their own
MSAs live, which is exactly the case §2.2 says must be charged.

**Rule until a cache exists:** `target_preprocessing` is a charged category. It moves back to
`not_charged_s` on the day a shared read-only cache is in the repo and arms are verified to read
from it, and that date gets recorded as an amendment.

A complication for whoever builds the cache: BoltzDesign1's MSA server URL is in vendored `boltz`
at `main.py:530`, not in `boltzdesign.py`, so its CLI cannot redirect it. Pointing that arm at a
local cache means patching the vendored file, and the patch has to be recorded under §2.5.

### §2.3 restated, because it is the failure mode

Inference-time search spends most of its budget calling a verifier. Hallucination methods spend
most of theirs on passes through a structure predictor. Charge generation but not verification and
the search arm's primary cost becomes invisible, and the comparison measures the accounting rule
rather than the methods.

**A model forward pass costs the same whoever makes it and whatever it is called.**

Practically: a run that reports one total with no `verifier_calls` line has not met this spec,
because nobody downstream can tell whether verification was counted.

---

## 3. The output: `compute_ledger.json`

One file per (arm, target, seed), written **incrementally** — a record that only exists at the end
is lost when a job is killed at walltime, which happened in week 4.

```json
{
  "schema": "compute_ledger/v1",
  "arm": "bindcraft",
  "target": "TrkA",
  "seed": 1,
  "run_id": "10891301",

  "hardware": {
    "sku": "NVIDIA H200",
    "driver": "570.86.15",
    "compute_capability": "9.0",
    "devices": 1,
    "single_tenant": true,
    "source": "gpu_attestation.json"
  },

  "declared_in_loop_predictors": ["AF2-Multimer"],

  "charged_s": {
    "generation": 0,
    "sequence_design": 0,
    "verifier_calls": 0,
    "filtering_ranking": 0,
    "failed_retried": 0,
    "adaptation": 0,
    "target_preprocessing": 0
  },
  "total_charged_s": 0,

  "not_charged_s": {
    "setup": 0,
    "held_out_evaluation": 0
  },
  "preprocessing_shared": false,

  "b_max_s": 0,
  "b_max_basis": "interim-3h-proposal",
  "checkpoints": [
    {"fraction": 0.0625, "charged_s": 0, "designs": 0, "reached_utc": null},
    {"fraction": 0.125,  "charged_s": 0, "designs": 0, "reached_utc": null},
    {"fraction": 0.25,   "charged_s": 0, "designs": 0, "reached_utc": null},
    {"fraction": 0.5,    "charged_s": 0, "designs": 0, "reached_utc": null},
    {"fraction": 1.0,    "charged_s": 0, "designs": 0, "reached_utc": null}
  ],

  "terminated_by": null,
  "notes": ""
}
```

### Field notes

**`charged_s`** must sum to `total_charged_s`. A category an arm genuinely does not have is `0`;
a category that was not measured is `null`, which is different and must not be silently zeroed.

**`verifier_calls`** is mandatory and may not be `null`. See §2.3.

**`checkpoints[].designs`** is the design list size at that point — not successes. Success counts
come from evaluation, which is scored separately and charged to the benchmark.

**`terminated_by`** is one of `completed`, `b_max`, `walltime`, `oom`, `error`. Week 4 lost 8.3
GPU-hours to jobs that generated until Slurm killed them, and that was invisible in the totals.
A run ending in `walltime` did not reach `B_max` and its final checkpoint is not comparable.

**`b_max_basis`** records whether the budget was pre-registered or interim, so an interim value is
never later read as a derived one.

**`hardware.source`** points at the file the values came from, so nothing here is hand-transcribed.
`compute_attestation_extract.py` produces it from a preserved `.out` log.

---

## 4. Checkpoints

§2.4: the primary result is a curve, not a point. Each arm checkpoints its design list at
`{1/16, 1/8, 1/4, 1/2, 1}` of `B_max`, and an arm wins only if it leads across the range.

**Native checkpointing** — the arm stops at the fraction, snapshots its design list, continues.
Preferred, because the boundary is exact.

**Reconstructed** — the arm writes progress incrementally with timestamps, and checkpoints are
recovered by slicing afterwards. Acceptable where native is not possible. Set
`"checkpoint_method": "reconstructed"` and say what was sliced.

BindCraft has no native way to checkpoint on GPU-seconds, but writes `trajectory_stats.csv`
incrementally, so slicing on timestamps should work. **Unverified.** To be confirmed against a
real `trajectory_stats.csv` before the first scored run, not after — if the file lacks usable
timestamps, BindCraft produces one endpoint and no curve, and that changes what §1.1 can report.

---

## 5. The three values, answered

Answered 2026-10-14 from a measured §1 run on Explorer. Two came back as gaps rather than numbers.

### B_max — does not exist

No numeric `B_max` and no stratum table anywhere in the repo. §2.4 says it is set per stratum and
§5 says stratum assignment ships with the protocol; §5's Stratum A/B/C are defined but were never
applied to the 19 targets. This is an open gap upstream of 1.4 and nobody owns it.

**Interim:** 3 GPU-hours per target×method, as a stated proposal, not a derivation. The basis is
that week 4's search arm spent 0.39–1.17 GPU-h per target×method, and capping the baselines at
that range would leave BindCraft with nothing finished. A ledger written against an interim
`B_max` must record it as `"b_max_basis": "interim-3h-proposal"` so it is not later mistaken for
a pre-registered value.

**Also unresolved:** three difficulty taxonomies exist with nothing mapping between them — the
protocol's Stratum A/B/C, week 4's easy/medium/hard (whose own caveat traces it to a figure
caption rather than a derivation), and the paper's 12-easy/7-hard split. §2.4 requires `B_max` to
be identical across arms *within a stratum*, which cannot be checked until one taxonomy is chosen.

### Walltime vs B_max — B_max binds, if you set it under 8 h

Partition `gpu` caps at 8 h. A BoltzDesign1 TrkA run used 2.83 of 3 GPU-h and stopped on the
budget, so the budget binds first when it is set below the partition cap.

The week-4 failure was not the cap's value but its location: the allowance lived in the job label
while the scheduler held a 2 h limit, and 8.3 GPU-hours went to jobs that generated until Slurm
killed them. **Put the cap where it binds**, and record both the requested walltime and the
`B_max` in the ledger so a disagreement between them is visible before the run, not after.

### Shared preprocessing — no, and it changes §2

Answered in §2. No cache exists, arms fetch their own MSAs at run time, so preprocessing is
charged per arm until that changes.

---

## 6. Checking a run against this

A run meets the spec when all of the following hold. Mechanical, so it can be a script.

1. `compute_ledger.json` exists for every (arm, target, seed)
2. `charged_s` values sum to `total_charged_s`
3. `verifier_calls` is present and not `null`
4. `hardware` is populated and `source` names a file in the run folder
5. `declared_in_loop_predictors` is non-empty and matches §1 of the protocol
6. Five checkpoints present, in order, non-decreasing in `charged_s`
7. `terminated_by` is set
8. If `terminated_by` is `walltime` or `oom`, the final checkpoint is marked not comparable
9. `b_max_basis` is set, so an interim budget is never read as a pre-registered one
10. `target_preprocessing` appears under `charged_s`, not `not_charged_s`, while
    `preprocessing_shared` is `false`
11. The unit of the total is one arm on one target, not the cell grid — a run whose arm total is
    exactly half its cell-sum has double-counted generation (see the week-4 example above)

Failing 1–5 means the run cannot enter the comparison. Failing 6–11 means it enters with a stated
limitation. The difference matters: an incomplete run is still evidence, an unaccounted one is not.

---

## 7. What this does not cover

Success counting, clustering, and the endpoint. Those are §2.1 and §0.1. This file is about the
x-axis only.

The y-axis is currently not reproducible by a second party — three clustering rules in the repo,
the one used chosen without an external source, and neither the membership table nor the structures
archived. A correct x-axis does not fix that.

---

## 8. Still open

~~**BindCraft checkpoint slicing**, §4. Unverified. Confirm against a real `trajectory_stats.csv`
before the first scored run.~~ **Closed 2026-10-30** (Jiahe Cao). `TrajectoryTime` is column 40
and is populated on every row of all three targets, so the axis is a cumulative sum of that
duration in file order. All five §2.4 checkpoints are populated on all three targets; none
reads zero. See `findings/BINDCRAFT_CURVE_IS_SLICEABLE.md`. Set `"checkpoint_method":
"reconstructed"` for BindCraft.

**No existing instrument to wrap.** The subtask suggested this might be a wrapper around the live
run-monitor, which captures per-step elapsed time. That tool is not in the repo as of 2026-10-14;
§5.1 and §5.2 were claimed on the 13th and no code has been pushed. Until it lands, the ledger has
to be written by each run directly rather than derived from a monitor.

**`B_max` and the stratum taxonomy**, §5. Upstream of this file and unowned.

---

*v2, 2026-10-14. Supersedes the draft of 2026-10-13, which treated preprocessing as excluded and
left the three §5 values open.*

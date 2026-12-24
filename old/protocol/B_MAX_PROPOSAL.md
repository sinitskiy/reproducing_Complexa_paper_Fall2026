# `B_max`: a registrable proposal

*Jiahe Cao, 2026-10-30. Closes the gap `docs/COMPUTE_ACCOUNTING.md` §5 and
`runs/2026-10-14-baselines/README.md` §Budget both record as unowned.*

**What is missing.** `EVALUATION_PROTOCOL.md` §2.4 sets `B_max` per difficulty stratum and §5 says
the stratum assignment ships with the protocol. Neither exists. The value in use,
`B_MAX_SECONDS` defaulting to 3 GPU-hours in `tools/baselines/runs/20_run_baseline.sbatch`, is
labelled in its own file as a proposal and not a pre-registered value. Every curve in the project
has therefore been produced without a registered budget ceiling.

**What this document is.** A value, its basis, the checkpoints it implies, and the evidence that
would overturn it — in a form that can be committed before the next run rather than justified
after it. It does **not** depend on the tier taxonomy being settled first; §4 explains why.

---

## 1. The measured basis

Per (target, method), search arm:

| Source | Range | Median / mean |
|---|---|---|
| week 4, 15 pairs | 0.39 – 1.17 GPU-h | median 0.90 |
| `runs/2026-10-25-opus5-complexa-v4`, 15 pairs | — | mean ≈ 0.71 (10.5853 GPU-h of kept output ÷ 15) |

Per target, all five methods, from `findings/COST_OF_19_TARGETS.md`:

| Target | Tier | Kept output |
|---|---|---|
| TrkA | easy | 2.898 |
| IFNAR2 | easy | 4.149 |
| VEGFA | hard | 3.538 |

Baselines, from `runs/2026-10-14-baselines/`: BoltzDesign1 on TrkA used **2.83 of its 3.0**
allowance and stopped on the budget rather than on walltime. BindCraft's shipped configuration runs
to `number_of_final_designs: 100` with no internal time limit, so it will consume whatever it is
given.

## 2. The proposal

> **`B_max` = 3.0 GPU-hours per (target, method, seed), identical across all arms and all strata.**
>
> Checkpoints at the §2.4 fractions, in GPU-hours: **0.1875, 0.375, 0.75, 1.5, 3.0**.
>
> Primary comparison checkpoint: **0.75 GPU-h**, the highest fraction at which every arm measured
> so far has data.

### Why 3.0

- It is 2.6× the search arm's measured maximum (1.17) and 4.3× its mean (0.71), so the search arm
  reaches its own plateau well inside the ceiling and the comparison is not reading a truncated
  curve.
- It is the only value with a run behind it: BoltzDesign1 terminated on it, which demonstrates the
  budget binds before the partition's 8-hour walltime does. `docs/COMPUTE_ACCOUNTING.md` §5 records
  that week 4's failure was not the cap's value but its location — the allowance lived in the job
  label while the scheduler held a 2-hour limit, and 8.3 GPU-hours went to jobs Slurm killed.
- Capping at the search arm's own range instead would leave BindCraft with nothing finished, which
  makes the baseline column an artifact of the cap rather than a measurement.

### Why 0.75 as the primary checkpoint

§2.4 requires comparisons at every checkpoint and an arm "wins" only if it leads across the range.
A single checkpoint is still needed for §7's multiplicity correction, which fixes one
pre-registered primary comparison. 0.75 is the largest fraction below the search arm's measured
maximum of 1.17, so every arm has real data there and nothing is extrapolated.

## 3. `B_max` is a ceiling, not a quota

Stated explicitly because the arithmetic invites a misreading. 19 targets × 5 methods × 3.0 GPU-h
is 285 GPU-hours, and that is **not** what the proposal costs. An arm is charged what it spends.
The search arm spends about 0.71 per pair, so 19 targets cost roughly 67 GPU-hours of kept output
whether the ceiling is 3.0 or 30.

What the ceiling buys is the guarantee that no arm was cut off while still improving, which is the
only way a curve comparison means anything.

## 4. Why this does not wait on the tier taxonomy

§2.4 requires `B_max` to be identical across arms *within* a stratum. A single value across all
strata satisfies that requirement for any taxonomy, including ones that do not exist yet. So the
tiering work in `subtasks8.md` §1.2 and `difficulty-tiers.md` is not a blocker here — a per-stratum
`B_max` can replace this one later, as a logged amendment, if evidence for differentiating appears.

**The current evidence argues against differentiating.** `findings/COST_OF_19_TARGETS.md` measured
two easy targets at 3.523 GPU-h of kept output per target and the one hard target at 3.538 — a 0.4%
difference. Setting a larger ceiling for hard targets would be assuming an effect the measurement
does not show.

**The caveat that belongs with it:** VEGFA is the only `hard` target, so that comparison is n = 1.
This is the weakest part of the proposal and it is stated here rather than discovered later.

## 5. What would overturn this, written before the next run

Pre-registered so the revision is a decision rather than a rationalisation:

1. **A second hard target costing materially more than the easy mean.** If hard-target per-target
   cost exceeds the easy mean by more than 25% on at least two hard targets, a per-stratum `B_max`
   is justified and this value is replaced for stratum C.
2. **An arm still improving at 3.0.** If any arm's unique-success count is still rising between the
   1.5 and 3.0 checkpoints on at least two targets, 3.0 is truncating a curve and must be raised.
3. **An arm finishing far below 3.0 on every target.** If an arm terminates on its own criteria
   below 1.0 GPU-h everywhere, the ceiling is not binding for it and the comparison needs a
   different instrument than a shared ceiling — that is a protocol question, not a number.

## 6. What a run must record for this to be checkable

From `docs/COMPUTE_ACCOUNTING.md` §3, the fields that make this value auditable rather than
asserted:

- `b_max_s`: 10800
- `b_max_basis`: `"registered-2026-10-30"` — replacing `"interim-3h-proposal"`, so a later reader
  can tell which runs predate the registration
- five `checkpoints[]` entries at the fractions above, each with `charged_s`, `designs` and
  `reached_utc`
- `terminated_by` ∈ {`completed`, `b_max`, `walltime`, `oom`, `error`}; anything other than the
  first two means the final checkpoint is not comparable

The requested walltime and `b_max_s` both go in the ledger, so a disagreement between them is
visible before the run rather than after.

## 7. Status

**Proposed, not registered.** Registration needs the group to adopt it; until then runs should keep
writing `"b_max_basis": "interim-3h-proposal"`. The value itself does not change on adoption — only
whether a later reader may treat it as pre-registered.

## Sources

`EVALUATION_PROTOCOL.md` §2.4, §2.5, §5, §7;
`docs/COMPUTE_ACCOUNTING.md` §3, §4, §5;
`runs/2026-10-14-baselines/README.md` §Budget and §"Status on 2026-10-15";
`tools/baselines/runs/20_run_baseline.sbatch` (`B_MAX_SECONDS`);
`runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md` §10;
`findings/COST_OF_19_TARGETS.md`.

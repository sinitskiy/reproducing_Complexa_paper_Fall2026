# BindCraft can produce a curve, not just an endpoint

*Jiahe Cao, 2026-10-30. Read off the three `trajectory_stats.csv` files on Explorer, not
inferred. Script: `tools/verify_checkpoint_slicing.py`.*

## The question this closes

`docs/COMPUTE_ACCOUNTING.md` §4 left one thing unverified, and said when it had to be
settled:

> BindCraft has no native way to checkpoint on GPU-seconds, but writes `trajectory_stats.csv`
> incrementally, so slicing on timestamps should work. **Unverified.** To be confirmed against
> a real `trajectory_stats.csv` before the first scored run, not after — if the file lacks
> usable timestamps, BindCraft produces one endpoint and no curve, and that changes what §1.1
> can report.

subtasks8 §1 is that run. The files have been at
`results/<target>/bindcraft/bindcraft_runs/<target>/trajectory_stats.csv` on the cluster since
2026-10-15 and were never committed, which is why this stayed open.

## Answer: slicing works

Column 40 of all three files is `TrajectoryTime`, populated on every row, formatted
`"H hours, M minutes, S seconds"`.

| Target | Trajectories | Parsed | Per trajectory | Summed | Of the 10201 s charged |
|---|---|---|---|---|---|
| TrkA | 45 | 45/45 | 153-218 s (median 173) | 7850 s | 77.0% |
| IFNAR2 | 33 | 33/33 | 159-249 s (median 192) | 6558 s | 64.3% |
| VEGFA | 18 | 18/18 | 206-278 s (median 255) | 4448 s | 43.6% |

It is a duration per trajectory, not a wall-clock stamp, so the axis is a cumulative sum in
file order rather than a subtraction of timestamps. That is enough for §2.4, which asks for a
design list at fractions of `B_max`: the cumulative sum places every trajectory on that axis.

Trajectories inside each §2.4 checkpoint, against `B_max` = 10201 s:

| Target | 1/16 | 1/8 | 1/4 | 1/2 | 1 |
|---|---|---|---|---|---|
| TrkA | 3 | 7 | 15 | 29 | 45 |
| IFNAR2 | 3 | 6 | 13 | 25 | 33 |
| VEGFA | 2 | 5 | 10 | 18 | 18 |

Every checkpoint is populated on every target. None reads zero, which is the failure mode §4
was worried about.

**These are trajectories, not successes.** BindCraft's own filters rejected all of them before
sequence design (`BINDCRAFT_RAN_AND_WAS_FILTERED.md`), so its success curve is flat at zero.
What this establishes is that the *axis* exists: when BindCraft does produce accepted designs,
they can be placed on it without a rerun and without native checkpointing.

## A second thing the same file shows

Summed trajectory time accounts for 77%, 64% and 44% of each job's charged 10201 s. Between a
quarter and a half of each BindCraft job went somewhere other than generating trajectories.

This is not yet attributed. Candidates are model load, the filter passes themselves, and —
for TrkA specifically — the restart recorded in `BINDCRAFT_RAN_AND_WAS_FILTERED.md` §2, whose
trajectory files span 2026-10-15 14:54 to 2026-10-17 00:54 across two days. The gap is stated
here rather than explained, because the files read so far do not say.

It is worth connecting to `CAN_AMORTIZE_PER_PAIR_COST.md`: that document asks what fraction of
a job is fixed cost, on a different tool. Here is a tool where a large unattributed fraction is
already visible in committed-able data.

## Two number sets, resolved

`ERROR_REGISTER.md` 3.8 records that the same BindCraft run is reported with two different sets
of numbers and that neither deliverable states its unit. The raw files settle which is which.

| Source | TrkA | IFNAR2 | VEGFA |
|---|---|---|---|
| `failure_csv.csv`, all gate counts summed | 43 | 25 | 42 |
| `trajectory_stats.csv` rows, = `Trajectory/*.pdb` | 45 | 33 | 18 |
| `analysis/Analysis_of_AI_results.md`, column "Trajectories" | 45 | 25 | 42 |

IFNAR2's 25 and VEGFA's 42 are gate sums. TrkA's 45 is the file count. **One column, two
units, and the entry's arithmetic confirmed**: TrkA's gates are 17 clashes plus 8+3+8+7 = 26
pLDDT rejections, totalling 43 against a stated 45; VEGFA's four pLDDT gates total 29, not 32,
which is what makes its row sum to 42.

A gate sum is not a trajectory count in either direction. VEGFA's 42 exceeds its 18
trajectories because the four pLDDT gates are staged and one unstable trajectory is counted at
more than one. TrkA's 43 and IFNAR2's 25 fall *below* their 45 and 33 for a reason the files do
not give. So the column should be renamed to what it holds, and rejections should not be
presented as a partition of the trajectories.

`BINDCRAFT_RAN_AND_WAS_FILTERED.md` §2 counts 44 trajectory PDBs on TrkA, measured 2026-10-17.
There are 45 now, and the 45th is timestamped 2026-10-17 00:54 — the same minute as that file's
own measurement. The 44 was correct when written. It is a snapshot of a directory that was
still being written to, not an error.

## What this changes

- §4's "Unverified" can be closed: set `"checkpoint_method": "reconstructed"` for BindCraft and
  say the slice is a cumulative sum of `TrajectoryTime` in file order.
- §1.1's panel can carry a BindCraft curve rather than a single endpoint, on all three targets,
  at no GPU cost.
- The unattributed 23-56% is a new open item, not a closed one. It is stated above and nothing
  here resolves it.

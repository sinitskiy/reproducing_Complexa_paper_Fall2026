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

| Target | Trajectories | Parsed | Per trajectory |
|---|---|---|---|
| TrkA | 45 | 45/45 | 153-218 s (median 173) |
| IFNAR2 | 33 | 33/33 | 159-249 s (median 192) |
| VEGFA | 18 | 18/18 | 206-278 s (median 255) |

It is a duration per trajectory, not a wall-clock stamp, so the axis is a cumulative sum in
file order rather than a subtraction of timestamps. That is enough for §2.4, which asks for a
design list at fractions of `B_max`: the cumulative sum places every trajectory on that axis.

Trajectories inside each §2.4 checkpoint, against `B_max` = 10201 s:

| Target | Job | `B_max` | 1/16 | 1/8 | 1/4 | 1/2 | 1 |
|---|---|---|---|---|---|---|---|
| TrkA | 11108575 | 10201 s | 3 | 7 | 15 | 29 | 35 |
| TrkA | 11154875 | 3016 s | 1 | 2 | 4 | 8 | 10 |
| IFNAR2 | 11108584 | 10201 s | 3 | 6 | 13 | 25 | 33 |
| VEGFA | 11108590 | 10201 s | 2 | 5 | 10 | 18 | 18 |

TrkA has two rows because it has two jobs. Its `Trajectory/` directory holds the output of
both, and slicing the directory as one run against one job's `B_max` mixes two denominators
— the double-count docs/COMPUTE_ACCOUNTING.md opens with. Each trajectory is assigned to a
job by comparing its file mtime against that job's sacct window; all 96 across the three
targets fall inside a known window and none is left unassigned.

A note on how that assignment is made, because getting it wrong looks like a finding. sacct
prints cluster local time and the `STAGE_TS` lines in the job logs are UTC, four hours apart.
Read naively, IFNAR2's and VEGFA's trajectories appear to fall outside their own jobs and
every run looks like a restart. `tools/attribute_trajectories.py` states the convention it
uses and checks for unassigned files rather than assuming.

Every checkpoint is populated on every target. None reads zero, which is the failure mode §4
was worried about.

**These are trajectories, not successes.** BindCraft's own filters rejected all of them before
sequence design (`BINDCRAFT_RAN_AND_WAS_FILTERED.md`), so its success curve is flat at zero.
What this establishes is that the *axis* exists: when BindCraft does produce accepted designs,
they can be placed on it without a rerun and without native checkpointing.

## A second thing the same files show

Once each trajectory is attributed to its own job, generation accounts for well under
two-thirds of every job:

| Target | Job | State | Charged | Trajectories | Generating | Share |
|---|---|---|---|---|---|---|
| TrkA | 11108575 | COMPLETED | 10201 s | 35 | 6083 s | 59.6% |
| TrkA | 11154875 | CANCELLED | 3016 s | 10 | 1767 s | 58.6% |
| IFNAR2 | 11108584 | COMPLETED | 10201 s | 33 | 6558 s | 64.3% |
| VEGFA | 11108590 | COMPLETED | 10201 s | 18 | 4448 s | 43.6% |

So 36% to 56% of every BindCraft job went somewhere other than generating trajectories.
TrkA's two jobs agree closely with each other, 59.6% against 58.6%, which is what you would
expect if the missing share is a per-job overhead rather than noise.

It is not attributed here. Candidates are model load, the filter passes themselves, and
start-up. Stated rather than explained, because the files read so far do not say.

It belongs beside `CAN_AMORTIZE_PER_PAIR_COST.md`'s open question about fixed cost, on a
different tool: here is a case where a large unattributed per-job share is already visible in
data the project had.

**TrkA's `spend.txt` undercounts.** It records job 11108575 alone at 10201 s, and job 11154875
spent another 3016 s producing ten of the forty-five trajectories. TrkA's real BindCraft spend
is 13217 s, 3.6714 GPU-h, not 2.8336. The arms tables carry the spend.txt figure and that cell
is therefore low by 29%; left as recorded rather than silently adjusted, since the second job
was CANCELLED and whether a cancelled job's time counts toward `B_max` is a protocol question,
not an arithmetic one.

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
- The unattributed 36-56% is a new open item, not a closed one. It is stated above and nothing
  here resolves it.
- TrkA's BindCraft spend is 13217 s across two jobs, not the 10201 s its `spend.txt` records.
  Whether the CANCELLED second job's time counts toward `B_max` needs a ruling before the arms
  table cell is changed.

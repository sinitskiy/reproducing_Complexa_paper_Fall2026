# 2026-10-19 · Sonnet 5.5 against the Opus 5 reference

Jiahe Cao. Run 2026-10-19 23:58 UTC to 2026-10-20 11:25 UTC, NEU Explorer, H200.
Arm **B**. 24.0364 of 30 GPU-hours. 15 of 15 method × target pairs completed.

Analysis of this run is `analysis/Analysis_week6.md`, which has been on `main` since
2026-10-21. **This directory is the evidence behind it**, committed 2026-10-30 after
`findings/ERROR_REGISTER.md` 3.6 recorded that the analysis was in the repository and its
inputs were not.

## Why this run exists

It is the project's only single-variable comparison. The reference is
`runs/2026-10-07-opus5/`, and the only thing that differs is the base model.

The two briefs were diffed byte for byte before the claim was made: lines 41–500 of
`briefs/Complete_run_AGENTS.md` and this run's `PROJECT.md` are identical apart from one
trailing blank line, and lines 501–617 match this run's `AGENTS.md` lines 30–147 apart
from the `---` separator. Same five categories, same thresholds, same three targets, same
30 GPU-hour ceiling. The week-6 pair is the Opus brief split into two files.

One input difference is on record rather than controlled: the Opus run was handed its
model name, harness string, arm and an operator checksum as facts to copy. This run was
handed none of them, and `run_manifest.json` records that absence rather than filling the
field.

## What is here

107 files, 7.31 MB.

| Path | What it is |
|---|---|
| `run_manifest.json` | R0. Arm B, `claude-sonnet-5-5`, self-computed `agents_md_sha256` with a note on why no operator value was available to compare against |
| `AGENTS.md`, `PROJECT.md` | The brief exactly as issued, 6,783 and 29,095 bytes |
| `RUN_REPORT.md` | 464 KB. Per-job ledger, metric definitions read from code, and the run's own `Unverified claims` section |
| `external_reads.log` | R2. Two entries, the second disclosing an incidental read of another user's process table and what was done about it |
| `workspace/jobs/` | 27 sbatch scripts, every job this run submitted |
| `workspace/tools/` | 17 analysis scripts, including the chunked job builder and the curve plotter |
| `workspace/state/` | 23 files including `sacct_all_20261020T112121Z.txt`, the raw scheduler output the ledger was built from |
| `workspace/results/` | 14 summary files: `curves.csv`, `seq_rows.csv`, `ledger.csv`, clustering and sensitivity output |
| `workspace/results/**/env_attestation.json` | S2. 18 attestations — 15 experiment pairs and 3 calibration jobs — all reporting one identical environment |

## What is not here, and where it is

The operator holds the full workspace, 5,960 files and 655 MB uncompressed. Left out:

| | Count | Size | Why |
|---|---|---|---|
| Structures (`.pdb`) | 3,945 | 540 MB | R8 wants these. They are too large for this repository; request them if a count needs recomputing from coordinates |
| Generation logs | 796 | 95 MB | Per-chunk stdout. The figures derived from them are in `results/` |
| Per-pair intermediate CSVs | 1,075 | 16 MB | Rolled up into `seq_rows.csv` and `curves.csv` |
| Model outputs (`.npz`) | 30 | 9.9 MB | Intermediate |

`vram_log.csv`, cited in `Analysis_week6.md`, is not in the archive either.

## Checking the numbers without trusting the report

**The GPU total.** `workspace/results/ledger.csv` has 27 rows with `elapsed_s` and `ngpu`
as raw columns. Summing `elapsed_s × ngpu / 3600` over all rows gives **24.0364**, which
matches both the file's own `cumulative_gpu_hours` on its last row and the figure in
`RUN_REPORT.md` line 8. Verified 2026-10-30. The scheduler output those columns came from
is in `workspace/state/`, so the chain runs from `sacct` to the headline with nothing
hand-transcribed.

**The scored sequences.** `seq_rows.csv` is 14,112 rows, one per scored sequence, with 21
columns including the three metrics and the success boolean. 2,356 rows are successes.
`RUN_REPORT.md` reports 14,112 scored sequences.

**The curve.** `curves.csv` is 372 rows over 30 target × method × category combinations.

**One count in the report does not match the files, found while staging this.**
`RUN_REPORT.md` §22 reads "All 16 jobs that attested
(`results/*/chunks/*/env_attestation.json`…)". The archive holds **18** attestation files:
15 experiment pairs and 3 calibration jobs. Seventeen of them match that glob — the
eighteenth, `cal_indep_trka_n2_r3/env_attestation.json`, sits one level higher and the
glob misses it. So the report undercounts by one against its own pattern and by two
against the directory. Nothing downstream depends on the count: every one of the 18
reports the same environment, which is what §22 was establishing. Recorded because it is
the same class of defect as `findings/ERROR_REGISTER.md` 1.1 — a glob that is one level
off — and because it could only be found once the files were here.

## The thing worth knowing about this run

**Its curve is per chunk, not per job.** Between 4 and 22 points per combination, median
13, each with its own `cum_gpu_h`, its own explicit seed (`seed0 + k`), and its own
environment attestation. `RUN_REPORT.md` §55 describes the mechanism: a job loops chunks
of one pinned binder length with R independent repeats, and stops before a chunk that
would not fit the allowance.

This matters beyond this run. `eval/README.md` argues for the new recording framework on
the grounds that of thirteen run records, three produced a cost curve and none has a
measured x-axis. That is true of every run it could see, and this is the run it could not
— it was not in the repository. `EVALUATION_PROTOCOL.md` §2.4 asks for checkpoints at
{1/16, 1/8, 1/4, 1/2, 1} of `B_max`, and a median of 13 measured points per combination
answers that without interpolation.

The chunked design is not a replacement for `emit`: it has no schema, no validation, and
no job-id binding. But whoever extends `emit` should read `workspace/tools/make_pair_job.py`
first, because the resolution question is already solved here. See
`findings/ERROR_REGISTER.md` 3.7.

## Budget

Allowances were per method-target pair: TrkA 1.0, IFNAR2 1.5, VEGFA 2.5 GPU-hours,
inherited from the earlier run and unchanged. Experiment jobs took 23.2430 GPU-h; setup,
calibration and failed attempts took about 0.7934 (both from `RUN_REPORT.md` line 8).

Of the ceiling, 0.1664 GPU-h bought no usable result. The comparison against the Opus
reference run's 6.5600 is `analysis/Analysis_week6.md`, not this report — that table is
where the two runs are put side by side.

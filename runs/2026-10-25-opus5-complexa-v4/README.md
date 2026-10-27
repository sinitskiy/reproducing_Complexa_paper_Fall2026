# 2026-10-25 — Opus 5, complexa-v4

Inference-time search over Proteina-Complexa: which strategy wins under matched compute, and
whether the answer depends on target difficulty.

*Kinshuk Singh. Run 2026-10-25 17:10 UTC to 2026-10-26 20:07 UTC.*

| | |
|---|---|
| briefs | `agents-v5` (frozen 2026-10-20), `complexa-v4` (frozen 2026-10-22) |
| model | Opus 5, Claude Code |
| hardware | NVIDIA H200, cc 9.0, 143771 MiB, CUDA 12.4 — fp32 storage, TF32 matmul |
| scope | 3 targets x 5 methods = 15 pairs, all completed |
| budget | **15.9144 of 30 GPU-hours** charged |
| full workspace | branch `kinshuk/week6-run-results` |

## What is here

| file | what it is |
|---|---|
| `RESULTS.md` | the results table, per-GPU-hour ranking, difficulty answer, evidence limits |
| `RUN_REPORT.md` | the full run report, incl. §13 Unverified claims |
| `curves/mpnn/`, `curves/self/` | success-vs-compute curves, one panel per target, CSV beside each PNG |
| `ledger.csv` | per-job GPU-hours from `sacct` |
| `pair_summary.csv` | per-pair status and success counts |

The two sequence categories are **never pooled**: `mpnn` is the 8 ProteinMPNN sequences, `self` is
the native sequence. A success needs ipAE < 7, complex pLDDT > 0.9 and binder scRMSD < 1.5 A on the
**same** sequence.

This directory holds deliverables only. Scripts, job records, scheduler output and the mirrored
upstream source live on `kinshuk/week6-run-results`.

## Headline

A **different method wins on each target** — steered resampling on TrkA, independent sampling on
IFNAR2, beam search on VEGFA. No "method X is best" claim is made or supported.

What survives: reward-guided search buys successes that are much less diverse than their raw count
suggests (beam search's 36 IFNAR2 successes collapse to **9** designs; independent sampling's 17
collapse to **17**), and independent sampling's advantage falls away as targets get harder
(2nd, 1st, 4th of 5).

Both rest on **n = 3 targets, one hard, one seed per pair**. See `RESULTS.md` §"Evidence strength".

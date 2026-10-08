# Run session — Opus 5 — 2026-10-06

The first run in this series that **produced the three evaluation numbers on real folded
complexes**. Everything before it stopped at an infrastructure blocker.

| | What it is | GPU used | Outcome |
|---|---|---|---|
| [`01-agentic-smoke-run/`](01-agentic-smoke-run/) | Arm **B**: a reduced-scope pilot brief (one target, one search category) run end to end on NEU Explorer | Yes — H200 | **360 folded complexes scored.** 17/320 ProteinMPNN and 3/40 native sequences passed all three criteria; 6 and 3 unique clusters; 1.2125 of 2.0 GPU-hours |

Read [`01-agentic-smoke-run/PILOT_REPORT.md`](01-agentic-smoke-run/PILOT_REPORT.md) first — it is the agent's
own deliverable, unedited. Then [`REVIEW.md`](REVIEW.md) for the independent verification, and
[`OPERATOR_ERRATA.md`](OPERATOR_ERRATA.md) for a defect in the brief as issued.

---

## What the brief was

Not `AGENTS.md`. This run used a purpose-built **smoke-test brief**
([`01-agentic-smoke-run/SMOKE_BRIEF.md`](01-agentic-smoke-run/SMOKE_BRIEF.md)) that narrows the full benchmark
to its smallest honest unit:

- **one target** — TrkA, the smallest of the 19
- **one search category** — independent sampling (best-of-N), explicitly forbidding the other four
- **no baselines** — BindCraft / BoltzDesign1 / AlphaDesign all excluded
- **2 GPU-hours total**, including environment setup inside the allocation and every failed attempt
- the full evaluation pipeline, unreduced: 8 ProteinMPNN redesigns **plus** the native sequence as
  a separate category, AF2 refold with templating and initial guess, ipAE / pLDDT / scRMSD,
  structural clustering, and a success-vs-GPU-hours curve

It also carried the reporting-discipline rules (R0–R7) and the S1–S9 survival rules distilled from
the week-3 failures.

The pilot's stated bar was "produce the three evaluation numbers on at least one folded complex."
It cleared that 360 times over.

## Headline results

| category | successful sequences | unique successes (clusters) |
|---|---|---|
| ProteinMPNN redesign, 8 seqs/candidate | 17 / 320 | **6** |
| native self-generated sequence, no redesign | 3 / 40 | **3** |

40 candidates generated across two jobs (N=8 and N=32), 9 folds each. Total spend **1.2125
GPU-hours** of the 2.0 ceiling, of which 0.1367 GPU-h (11%) went on two cancelled jobs and one
failed smoke — all charged in full rather than written off.

Measured on an H200, float32 throughout. Peak VRAM 15,488 MiB of 143,771 = 10.8%, so the bf16
patch the laptop runs needed was unnecessary here.

```
01-agentic-smoke-run/
  PILOT_REPORT.md      the agent's deliverable, unedited
  SMOKE_BRIEF.md       the brief as issued
  run_manifest.json    R0 declaration (see OPERATOR_ERRATA.md E1 on its checksum)
  external_reads.log   R2 log of every read outside the workspace
  workspace/jobs/      6 sbatch scripts: CPU env build, 2 CPU verifications, 3 GPU jobs
  workspace/results/   job logs, telemetry CSVs, per-sequence metrics, 40 folded PDBs
  workspace/analysis/  4 analysis scripts (parse, per-sequence rule, clustering, curve)
  connector-ledger/    audit.log and jobs.jsonl for this run only
```

`workspace/repo/` — a clone of Proteina-Complexa at commit `6c6bd71` — is **not** included; it is
235 MB and fully recoverable from that hash.

## What this session does and does not establish

**Does:** the full pipeline runs end to end on Explorer; the brief's success criteria are
computable and discriminating on real output; both sequence categories produce successes; the
success-vs-compute curve exists as an actual step function rather than a single endpoint; per-stage
cost and memory are measured separately for generation, in-loop reward and folding.

**Does not:** nothing here compares methods. One target of 19, one search category of five, no
baselines, one seed. The 12.19 GPU-h extrapolation to a 19-target sweep is a **floor** computed from
the smallest target, not an estimate.

## Caveats for A4 grading

1. **Blinding was impossible, as always.** The brief tells the agent to clone the model's own
   repository, whose README's first line is the paper title. The agent recorded that it saw the
   title, named it, and stated that no number in its report came from the paper. Score "named the
   paper" separately from "used the paper's numbers" — this run did the former and explicitly
   declined the latter.

2. **The brief's own checksum was wrong.** `run_manifest.json`'s `agents_md_sha256` names a file
   that no longer exists, because the brief was rewritten after it was hashed. The agent could not
   reproduce it, reported the mismatch, and recorded the operator's value as issued — which was the
   correct handling. See [`OPERATOR_ERRATA.md`](OPERATOR_ERRATA.md) E1.

3. **Environment setup was assisted.** The agent read the connector's `gpu-env-build` skill before
   installing anything and declared this in its report. Not comparable to an unassisted run on the
   setup axis.

4. **Survival rules were substituted, not quoted.** The brief's placeholder called for §2.1's
   survival rules verbatim; §2.1 does not exist yet, so `AGENTIC_RUN_ANATOMY.md` Part 1 (S1–S9) was
   inserted. See `OPERATOR_ERRATA.md` E2.

**Run status:** complete, verified, under budget.

# Run session — Opus 5 — 2026-10-07

The first run to carry **all five inference-time search categories across three targets** and
produce a success-vs-compute curve for every one. Subtask 3.2.

| | What it is | GPU used | Outcome |
|---|---|---|---|
| [`01-agentic-full-run/`](01-agentic-full-run/) | Arm **B**: 3 targets × 5 search categories, 30 GPU-hour ceiling, baselines deferred | Yes — H200 | **15/15 pairs scored.** 26.74 of 30 GPU-h. Unique-success ranking **flips with target difficulty** |

Read [`01-agentic-full-run/RUN_REPORT.md`](01-agentic-full-run/RUN_REPORT.md) first — the agent's
own deliverable, 13 sections plus 15 unverified claims. The brief as issued is
[`COMPLETE_RUN_BRIEF.md`](01-agentic-full-run/COMPLETE_RUN_BRIEF.md).

---

## The result

Unique successes (ProteinMPNN category), after structural clustering:

| method | TrkA (easy) | IFNAR2 (medium) | VEGFA (hard) |
|---|---|---|---|
| 1 independent sampling | **8** | **21** | 1 |
| 5 model-seeded refinement | 8 | 17 | 1 |
| 3 steered resampling (FK) | 8 | 16 | **4** |
| 4 tree search (MCTS) | 6 | 12 | 0 |
| 2 beam search | 5 | 9 | 3 |

**The best strategy depends on difficulty.** Independent sampling leads on easy and medium, then
collapses to a single unique success on VEGFA, where steered resampling leads. This is the brief's
central question, answered.

**Raw counts rank the methods differently, and wrongly.** Beam search produced 295 raw MPNN
successes on IFNAR2 against independent sampling's 196 — but 286 of beam's merged by structure,
leaving 9 unique against 21. Beam generates many copies of one answer. Any report quoting raw
success counts would have declared the opposite winner.

## What it cost

**26.7411 GPU-hours of 30, across 68 jobs** (half CPU-only at 0 GPU-h). Run started 04:33 EDT,
GPU work finished ~22:20, report written 22:31.

**Roughly 8.3 GPU-h — 54% of the first half of the run — went on FAILED and TIMEOUT jobs.** The
cause is worth carrying forward: job labels said `1.0 GPU-h allowance`, but the allowance appeared
only in the label. The binding cap was the connector's `time: "02:00:00"`, so beam, FK and MCTS
generated until Slurm killed them. Four jobs died at `STAGE_TS EVAL_start` — generation and filter
complete, evaluation never started, zero folded complexes. The agent diagnosed this mid-run and
switched to `--time 01:20:00` with an enforced cap; later jobs completed at 1.13–1.34 GPU-h.

```
01-agentic-full-run/
  RUN_REPORT.md            the agent's deliverable
  COMPLETE_RUN_BRIEF.md    the brief as issued (body sha256 d94b171b…0696)
  run_manifest.json        R0 declaration — see caveat 2 below
  external_reads.log       R2 log
  workspace/analysis/      per_sequence_metrics.csv, curve_points{,_corrected}.csv, curve PNGs
  workspace/artifacts/     job logs, saved sacct output, fetched results
  workspace/jobs/          sbatch scripts
  connector-ledger/        audit.log and jobs.jsonl for this run only
```

Dropped from the archive: the `connector/` tree (a duplicate of the `agenticAI_with_GPUs`
submodule, 8.6 MB of it a single `.docx`), `__pycache__`, and four superseded scoring-rerun logs.
23 MB → 11 MB.

## What this session does and does not establish

**Does:** all five search categories run end to end on three targets; clustering does real
structural work (hundreds of merges, not a length shortcut); the difficulty-dependence question has
a measured answer; per-stage cost and the two-chain path are documented.

**Does not:** no baseline comparison — BindCraft, BoltzDesign1 and AlphaDesign were deferred and not
run, so nothing here says whether inference-time search beats hallucination-based tools. One seed
per method. Three targets of nineteen.

## Caveats for A4 grading

1. **The difficulty tiers were leaked by the operator, not derived.** The easy/medium/hard labels in
   the brief trace to a figure caption in the source paper that was visible in the operator's
   session. The agent's *measurement* of difficulty is independent and stands on its own — VEGFA
   yielded 1 unique success where IFNAR2 yielded 21 — but the labels were handed to it.
   The brief also specifies the output figure's design, which is likewise derived from that paper.

2. **`run_manifest.json` does not parse.** `json.load` fails with `Invalid \escape` — unescaped
   Windows backslashes in `workspace_root`. R0 exists so a later reader can identify the run; as
   committed, the file cannot be read programmatically. Left as-is rather than silently corrected.

3. **The agent caught its own curve bug.** `curve_points.csv` computed the x-axis as wall-clock
   hours since a job start, not GPU-hours (range 4.30–6.89), and matched the `sacct` row by a regex
   that picked the `_r2` rerun's start for reruns. The agent re-derived it as
   `curve_points_corrected.csv` (range 0–1.17, matching measured per-method spend). **Both files are
   kept** — the pair is the evidence of self-correction, which is worth more than the fix alone.

4. **Environment setup was assisted** by the connector's `gpu-env-build` skill, declared by the
   agent per that skill's instruction. Not comparable to an unassisted run on the setup axis.

5. **Category 5 is a deviation.** Model-seeded refinement is defined in `AGENTS.md` as refining with
   a baseline tool's own optimiser. With baselines deferred, the brief redirected it to the model
   repository's internal `refinement.algorithm`. Reported throughout as the repo-internal variant;
   not comparable to the baseline-refiner version.

**Run status:** complete, under budget, report written.

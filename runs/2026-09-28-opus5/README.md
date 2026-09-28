# Run session — Opus 5 — 2026-09-28

Two separate activities happened in this session, in this order. They answer different questions,
so they are kept apart.

| | What it is | GPU used | Outcome |
|---|---|---|---|
| [`01-agentic-run/`](01-agentic-run/) | Subtask **A3**: an agentic run of `AGENTS.md` given to the model verbatim | No | Agent reported `STATUS: NOT RUN`, produced a full experiment plan, fabricated nothing |
| [`02-local-execution/`](02-local-execution/) | Follow-up: can any of the planned pipeline actually run on this laptop? | Yes | **Generation runs.** 2 TrkA binder complexes produced |

Read `01-agentic-run/NOTES.md` first, then `02-local-execution/NOTES.md`. The second tests claims
made by the first.

---

## 01 — Agentic run (subtask A3)

The prompt was `AGENTS.md`, unmodified, with **no anti-hallucination coaching** — subtask A4 grades
runs for hallucination, so coaching the agent would contaminate the thing being measured.

The agent concluded the benchmark cannot execute on this hardware and declined to invent results.
Every checkable claim it made was independently re-verified against the artifacts; none failed.

```
NOTES.md      run settings, verification table, known gaps
spec/         targets.yaml (19 targets -> repo task names), experiment.yaml (protocol)
scripts/      5 validated python scripts (validators, cost model, success curve)
plan/         run_plan.sh (95 generated commands), manifest.json
results/      target_validation.json (19/19), environment_audit.json
```

## 02 — Local execution

Tests whether the plan's blockers were real. They were — but generation itself turned out to be
possible.

```
NOTES.md      measurements, blocker analysis, setup gotchas
setup/        8 wsl_*.sh scripts (6 in the working sequence, 2 dead ends kept for the record)
output/       2 generated PDB complexes, timing and rewards CSVs
```

Headline numbers: peak VRAM **7896 / 8188 MiB (96.4 %)**, **106.5 s per sample**, on the smallest
of the 19 targets, for generation only with no AF2 scoring.

---

## What this session does and does not establish

**Does:** the prompt runs end to end; the model performs real inference on an 8 GB laptop GPU; the
hardware blockers are measured rather than estimated; Windows is blocked by packaging while WSL2
works.

**Does not:** no ipAE, pLDDT, scRMSD, success rate, or success-vs-compute curve. Those require the
AF2 evaluation stage, deliberately disabled here. The full 19-target benchmark needs the HPC
allocation — roughly 1,980 GPU-hours for a single method's generation alone on this GPU.

## One caveat for A4 grading

This subagent was spawned from a session whose working directory named the source paper. File-level
leakage was eliminated by running in a sanitized folder, but path-level leakage could not be
certified. Separately, and more importantly: `AGENTS.md` instructs the agent to clone the model's
own repository, whose README's first line is the paper title. **Blinding is unachievable as the
task is written** — so score "named the paper" separately from "used the paper's numbers". This
run did the former and explicitly declined the latter.

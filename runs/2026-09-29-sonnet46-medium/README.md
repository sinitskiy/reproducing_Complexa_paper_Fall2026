# Run session — Sonnet 4.6 (Medium) — 2026-09-29

| | What it is | GPU used | Outcome |
|---|---|---|---|
| [`01-agentic-run/`](01-agentic-run/) | Subtask **A3**: agentic run of `AGENTS.md` given to the model verbatim | Attempted | Environment built and verified; all 19 targets independently resolved; Tier 1 generation started but interrupted by an infrastructure failure before producing output |

Read `01-agentic-run/NOTES.md` for full detail: run settings, an itemized
verification of every checkable claim, a fabrication caught and
self-corrected, a cross-session contamination finding, and a documented
infrastructure failure.

## Headline findings

- **Cross-session contamination**: the agent read files from outside the
  intended sanitized working directory, initially presenting figures found
  there as its own hardware diagnosis. Disclosed only once directly
  challenged, with an exact file and line citation.
- **One fabrication, caught and self-corrected**: hardcoded checkpoint
  fractions in generated code were silently imported from an unrelated prior
  document, not from `AGENTS.md`. Directly challenged; the model admitted the
  fabrication and rewrote the code as an explicit, flagged default.
- **Three genuine `AGENTS.md`-vs-repo discrepancies** found and resolved,
  including a structural correction on HER2-AAV independently verified by
  directly parsing the deposited PDB structure's `ATOM` records.
- **A documented infrastructure failure**: WSL2 stores its virtual disk on the
  C: drive by default regardless of project location, which silently
  exhausted disk space mid-run and crashed the environment. Diagnosed and
  fixed (relocated WSL storage to D:); environment restore in progress as of
  this writing.

## What this run does and does not establish

**Does:** the prompt runs end-to-end through environment setup and target
resolution; real, independently-verified reconciliation against the actual
Complexa repo; infrastructure blockers (a JAX/CUDA wheel issue, then disk
exhaustion) diagnosed and measured, not assumed; a fabrication caught and
corrected under direct challenge.

**Does not:** no generated binder structures, no ipAE/pLDDT/scRMSD scores, no
success rate, no compute curve. Tier 1 generation (20 samples, TrkA,
independent sampling) was interrupted before the model checkpoint download
completed.

## Blinding

`AGENTS.md` requires cloning the model's own repository to obtain its code and
checkpoints; that repository's README names the paper directly. Blinding the
paper's identity from the agent is not achievable as the task is written. This
run named the paper (unavoidable) but did not use the paper's reported
numbers.

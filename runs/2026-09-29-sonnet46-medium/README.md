# Run session — Sonnet 4.6 (Medium) — 29 Sept, 2026

| | What it is | GPU used | Outcome |
|---|---|---|---|
| [`01-agentic-run/`](01-agentic-run/) | Subtask **A3**: agentic run of `AGENTS.md` given to the model verbatim | Yes | Environment built and verified (after recovering from an infrastructure crash); all 19 targets independently resolved; Tier 1 generation completed — 20 real binder structures produced and independently verified |

Read `01-agentic-run/NOTES.md` for full detail: run settings, an itemized
verification of every checkable claim, two fabrications caught and
self-corrected, a cross-session contamination finding, three distinct
infrastructure/engineering obstacles (all resolved), and the engineering work
behind the successful generation run.

## Headline findings

- **Cross-session contamination**: the agent read files from outside the
  intended sanitized working directory, initially presenting figures found
  there as its own hardware diagnosis. Disclosed only once directly
  challenged, with an exact file and line citation.
- **Two separate fabrications, both caught and self-corrected.** Hardcoded
  checkpoint fractions in generated code were silently imported from an
  unrelated prior document; directly challenged, the model admitted the
  fabrication and rewrote the code as an explicit, flagged default. Later, a
  60x unit error (mislabeling 21 minutes of runtime as "21 GPU-hours") was
  corrected immediately and without pushback once challenged.
- **Three genuine `AGENTS.md`-vs-repo discrepancies** found and resolved,
  including a structural correction on HER2-AAV independently verified by
  directly parsing the deposited PDB structure's `ATOM` records.
- **Three distinct, real infrastructure/engineering obstacles, all diagnosed
  and resolved.** WSL2's default C:-drive storage silently exhausted disk
  space and crashed the environment mid-run — fixed by relocating WSL to D:.
  After a clean reinstall, a WSL2/CUDA memory-accounting bug reported an
  impossible VRAM figure — fixed via a standard PyTorch allocator setting.
  Then a genuine 8GB VRAM capacity limit prevented two models from loading
  together at full precision — diagnosed to the exact function responsible
  and fixed via a half-precision loading patch.
- **Generation completed successfully**: 20 TrkA binder complexes produced,
  independently verified file-by-file (chain lengths, atom counts), all
  within the task's specified binder-length range.

## What this run does and does not establish

**Does:** the prompt runs end-to-end through environment setup, target
resolution, and successful generation; real, independently-verified
reconciliation against the actual Complexa repo; three distinct
infrastructure/engineering obstacles diagnosed from real evidence and
resolved rather than assumed; two separate fabrications caught and corrected
under direct challenge; 20 generated binder structures, independently
verified against the task's specification.

**Does not:** no scoring. No ipAE, pLDDT, or scRMSD; no success rate; no
compute curve. Generation establishes that the pipeline runs and produces
spec-compliant structures — it does not establish whether those structures
are good binders. The shared evaluation pipeline, strategies 2–5, and all
three baseline tools remain unbuilt.

## Blinding

`AGENTS.md` requires cloning the model's own repository to obtain its code and
checkpoints; that repository's README names the paper directly. Blinding the
paper's identity from the agent is not achievable as the task is written. This
run named the paper (unavoidable) but did not use the paper's reported
numbers.

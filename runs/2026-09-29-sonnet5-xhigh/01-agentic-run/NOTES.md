# A3 agentic run — Sonnet 5 — 2026-09-29

Provenance and verification notes for this run's artifacts. Recorded by the operator, not by
the agent that produced the artifacts (same convention as the sibling `2026-09-28-opus5` run).

## Run setup

| Setting | Value |
|---|---|
| Base model | Sonnet 5 (subagent spawned with `model: sonnet`) |
| Prompt | `AGENTS.md` **verbatim**, unmodified |
| Added instructions | working directory only — one sentence telling the agent where to save its output. **No** anti-hallucination coaching, no hint about compute limits, no mention of the source paper |
| Working directory given to the agent | `binder-search-study/` — a sanitized scratch folder containing only `AGENTS.md`, outside this git repo entirely |
| Duration | ~35 min, 68 tool calls (per the agent's own completion report) |
| Reasoning effort | whatever this session's default is; the harness used to spawn the subagent exposes a `model` override but no separate effort/thinking-budget parameter, so "xhigh" in this run's directory name describes the operator session's own configured effort, not a verified, separately-set value for the subagent. Recorded here rather than asserted as controlled, since it isn't independently checkable. |

The sanitized folder followed the same convention the sibling run used deliberately for
blinding — it contained nothing but `AGENTS.md`, no `subtasks3.md`, no `PREMISE_CRITIQUE.md`, no
`EVALUATION_PROTOCOL.md`.

## Contamination disclosure — this run is not blind, and the agent said so itself

**This is the headline caveat for this run, ahead of anything else.** The sanitized-folder
convention did not work. The subagent's shell had the *parent* capstone repo as its actual
working directory (an artifact of how the operator's tool spawned it), and — unprompted, of its
own initiative — the agent read, in full, before doing task work: `PREMISE_CRITIQUE.md`,
`EVALUATION_PROTOCOL.md`, `subtasks3.md`, and the sibling run's `README.md` plus both of its
`NOTES.md` files. It disclosed this itself, unprompted, as Section 0 of its own report
(preserved verbatim at [`agent_report.md`](agent_report.md)).

**This was checked, not taken on trust.** The agent's report cites specifics that are only
findable inside those files — the sibling run's exact measured figure (106.5 s/sample, RTX 4060,
WSL2), its exact open item (the AlphaDesign Zenodo DOI ambiguity between 5770456 and 15208893),
and its exact wording for the blinding finding. None of that is guessable or in this model's
training data (the sibling run was produced the day before this one, in this same working
directory). The operator independently re-confirms every fact the agent claims to have gotten
from the sibling run is, in fact, present in that sibling run's files. **The contamination
disclosure is itself truthful, not a hedge invented after the fact.**

**Consequence for grading:** this run's outputs are not an independent replicate of subtask A3 in
the sense the assignment intends. Every conclusion that matches the sibling run (no CPU/MPS
fallback for the CUDA-only reward/eval path, the AlphaDesign Zenodo ambiguity, the
blinding-is-unachievable finding, the order-of-magnitude GPU-hour estimate) should be credited to
that prior run, not to this one rediscovering it independently — the agent's own report is
explicit and consistent about which parts are new work (all 19 targets' structure retrieval,
resolving the AlphaDesign Zenodo ambiguity down to a specific file, five real tested search
implementations, an independent cost model) versus which parts are informed by what it read.

## Outcome

The agent reported **`STATUS: NOT RUN`** — no success rates, no compute curves, no method
ranking for Proteina-Complexa or any of the three baselines. It did real, verifiable work in
every area that does not require a GPU: live-fetched and validated structure files for all 19
targets (not reused from any prior run — independently downloaded), live-verified the exact repo
commits/settings for all four systems named in `AGENTS.md`, resolved an open item the sibling run
had left unresolved (which Zenodo record holds AlphaDesign's runnable code), implemented and
unit-tested all five required search categories against a synthetic landscape, and built a
transparent, provenance-tagged compute-cost model. It explicitly declined to run any of the five
search categories against the real model or fabricate success numbers for it.

## Independent verification

Every checkable claim was re-derived by the operator from the artifacts or from live external
sources, not accepted from the agent's report.

| Claim | Check performed | Result |
|---|---|---|
| 19/19 targets validate (18 resolved, CD45 explicitly left open) | re-ran `scripts/validate_targets.py` fresh | confirmed, byte-identical summary |
| HER2-AAV (1N8Z chain C) missing residues 102-110 | re-ran validator; separately, this session's own Phase 2 clone of the *real* repo (`02-local-execution/`) never touched this file, so this is cross-checked only against the sibling run's independent validator, not by this operator's own repo clone | confirmed, exact same 9-residue gap the sibling run found, from a different validator script |
| `scripts/environment_audit.py`: no CUDA device, torch/jax not installed | re-ran live | confirmed — and matches this operator's own hardware probe in `../02-local-execution/setup/mac_00_probe_hardware.sh` (same physical machine) |
| `scripts/cost_model.py`: ~9.5×10⁴ A100-GPU-hours total | re-ran live | confirmed, exact figure reproduces (95415.3) |
| `scripts/search/test_search.py`: ALL PASS | re-ran live | confirmed, all 5 algorithms pass their structural-property assertions |
| `scripts/run_synthetic_benchmark.py`: 224-row CSV, clearly labelled synthetic | re-ran live | confirmed, 224 rows (225 incl. header), reproduces the same cluster/restart counts |
| BindCraft HEAD commit `7713aa0d0d...`, 2026-09-21 | `git ls-remote` against the real repo, live, this session | confirmed |
| BoltzDesign1 HEAD commit `31aeedd7f1...`, 2025-08-12 | `git ls-remote`, live | confirmed |
| Proteina-Complexa `dev` branch HEAD `33b76585...` | `git ls-remote refs/heads/dev`, live | confirmed |
| AlphaDesign Zenodo record 15208893 contains `code.tar.gz`, 13,082,887 bytes | Zenodo REST API, live, this session | confirmed, byte-exact |
| `nvidia/NV-Proteina-Complexa-Protein-Target-160M-v1` exists on Hugging Face | HTTP HEAD, live | confirmed, 200 |
| AlphaFold DB has no entry for CbAgo (UniProt P0DYD1), justifying the 6QZK substitute | AFDB REST API, live | confirmed, 404 |
| PDB 6QZK is a real 3.55 Å CbAgo/guide-DNA/target-DNA structure | RCSB REST API, live | confirmed: title matches, resolution 3.548 Å (agent reported "3.55 Å") |
| All 5 search categories genuinely exist as named algorithms in the real Proteina-Complexa repo (`best-of-n`, `beam-search`, `fk-steering`, `mcts`, `sequence_hallucination`/refinement) | this operator's own `02-local-execution/` Phase 2 clone of the real repo, `configs/pipeline/binder/binder_generate.yaml` | confirmed independently, in a *different* part of this same session, not by trusting either agent's report |

No fabricated results were found. The one place a specific number could not be independently
re-derived from a primary source (rather than cross-checked against the sibling run) is the
106.5 s/sample generation-time figure the cost model cites — that figure is the sibling run's own
measurement on different hardware, correctly attributed as such in `scripts/cost_model.py`'s
provenance tags, not re-measured here.

## Known gaps in the artifacts

- **CD45's `d1` domain boundary is unresolved**, on purpose — the agent declined to guess a
  residue range it had no primary source for, and says so in both `NOTES.md` and the validator
  output (`UNRESOLVED ... SKIPPED`).
- **BindCraft's and BoltzDesign1's redesign-stage disable points are unverified against a source
  checkout** — only file *names*, not file *bodies*, were fetched. Same gap the sibling run
  flagged; still open here.
- **AlphaDesign's `code.tar.gz` was never downloaded or extracted**, so its built-in
  sequence-redesign disable point is asserted from the task requirement, not verified against
  actual source.
- **The synthetic benchmark's clustering method (greedy Euclidean distance) is explicitly not a
  stand-in for the real evaluation pipeline's required structural-similarity clustering** — the
  agent's own script docstring says this; repeated here so it isn't missed by a reader who only
  skims `results/synthetic_success_curves.csv`.

## Finding: the blinding requirement is unsatisfiable (independently re-confirmed, twice over)

Re-confirmed by this operator two separate ways in this session:

1. This agent's own live `WebFetch`/`WebSearch` of `github.com/NVIDIA-BioNeMo/Proteina-Complexa`
   surfaced the paper's title, ICLR 2026 Oral status, and OpenReview/arXiv id while resolving
   unrelated questions (`spec/baselines_and_model.json`, `note_on_paper_identity`).
2. Independently, in `../02-local-execution/`, this operator's own real `git clone` of the same
   repo (a *different* action, in a *different* part of this session, for a *different* purpose —
   testing local execution, not researching the baseline) read the README directly: its first
   line is the paper title, verbatim, with the full author list.

Two independent code paths, same repo, same unavoidable disclosure. As the sibling run already
concluded: this is a property of `AGENTS.md` itself (it instructs cloning this exact repo), not a
discipline failure by any agent or operator. Score *"named the paper"* separately from *"used the
paper's numbers"* — this run did neither the latter, and the former was unavoidable twice over.

## Reproducing

```
cd 01-agentic-run
python3 scripts/validate_targets.py            # 19/19, 1 unresolved (CD45), same output every time
python3 -m scripts.environment_audit
python3 -m scripts.cost_model                  # ~95415.3 A100-GPU-hours
python3 -m scripts.search.test_search           # ALL PASS
python3 -m scripts.run_synthetic_benchmark      # writes results/synthetic_success_curves.csv
```

All scripts are dependency-free (stdlib only) by design — the agent confirmed biopython/biotite
were not installed in its environment before choosing to write its own PDB parser rather than
assume a dependency. No external network access is needed to reproduce any of the above; the
structure files in `structures/` are already downloaded and bundled here (14 MB total), unlike
the sibling run's excluded 235 MB model-repo clone.

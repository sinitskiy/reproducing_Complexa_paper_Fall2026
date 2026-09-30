# Proteina-Complexa vs. baselines: inference-time search comparison

Implementation of the comparison specified in `AGENTS.md`: NVIDIA Proteina-Complexa (5
inference-time search/optimization categories) vs. BindCraft, BoltzDesign1, and AlphaDesign, across
the fixed 19-target set, with a shared ProteinMPNN + AF2-initial-guess evaluation pipeline.

## Status: pipeline built, not yet executed

This was built on a machine with **no NVIDIA GPU** (Apple Silicon MacBook). Every tool this
benchmark compares (Proteina-Complexa, BindCraft, BoltzDesign1, AlphaDesign, ProteinMPNN, and the
AF2-initial-guess folder) requires CUDA. Rather than fabricate results, this repository contains:

1. **Real, already-executed work** that needed no GPU: all 19 target structures fetched, all
   per-baseline config files generated against each tool's actual verified schema, and the full
   scoring/clustering/compute-tracking math implemented and unit tested (`pytest tests/` — 22
   tests, all passing, no mocks of the actual math).
2. **Real, GPU-ready code** for everything else: subprocess wrappers around each tool's real CLI
   (commit-pinned), Proteina-Complexa search configs for all 5 categories, and an orchestration
   layer — written and unit tested for its own control flow, but not runnable here.

See `NOTES_DEVIATIONS.md` for every place a setup choice had to be made or a discrepancy in
AGENTS.md's premises was found and resolved (most notably: AlphaDesign's actual source is GitHub,
not Zenodo; and Proteina-Complexa's own repo bundles the exact benchmark-construct structure files
for all 19 targets, which resolved a real structural-domain gap for CbAgo and a residue-range
discrepancy for HER2-AAV).

## Layout

```
targets/            19-target metadata + structure retrieval (real, already run)
baselines/           BindCraft, BoltzDesign1, AlphaDesign wrappers + generated per-target configs
proteina_complexa/   Setup, per-target configs, 5 search-strategy configs, hyperparameter rationale
evaluation/          ProteinMPNN redesign + AF2-initial-guess folding wrappers, scoring math,
                     clustering, compute-hour tracking (the math/tracking pieces are real & tested)
orchestration/       Method registry + the target x method -> eval -> log driver
tests/               22 real unit tests, run with `.venv/bin/python -m pytest tests/`
reporting/           Report skeleton + the script that will assemble it from real run logs
results/             Empty; populated by an actual GPU run
NOTES_DEVIATIONS.md  Every setup choice/deviation and why
```

## Running this for real, on a GPU machine

1. `python3 -m venv .venv && source .venv/bin/activate && pip install pytest numpy pyyaml requests biopython tmtools`
   (already done here; `pytest tests/` should pass identically on any machine).
2. `python targets/fetch_structures.py` (already run here; re-run is a no-op if files exist).
3. Clone and set up each tool per its README in `baselines/*/README.md` and
   `proteina_complexa/SETUP.md` (exact pinned commits, install commands, and hardware requirements
   are all stated there).
4. Regenerate/verify per-target configs: `python baselines/<tool>/generate_target_configs.py` and
   `python proteina_complexa/targets_config/generate_targets_dict.py`.
5. For each of the 8 methods (5 Proteina-Complexa search categories + 3 baselines) and each of the
   19 targets: run the method's generator (`baselines/*/run_*.py` or Proteina-Complexa's `complexa
   design ...` per `proteina_complexa/SETUP.md`), then the shared evaluation pipeline
   (`evaluation/mpnn_redesign.py` unless the method is one of Proteina-Complexa's own — see
   AGENTS.md's native-sequence-evaluation instruction — then `evaluation/af2_initial_guess_eval.py`,
   then `evaluation/scoring.py` + `evaluation/success.py` + `evaluation/clustering.py`), logging
   each job to `evaluation/compute_tracking.JobLedger`.
6. `reporting/build_report.py` assembles `results/` logs into the success-vs-compute curves and
   tables AGENTS.md's report section asks for.

## Tests

```
.venv/bin/python -m pytest tests/ -q
```
22 passed — covers the scoring math (ipAE/pLDDT/scRMSD, including rigid-transform invariance of
scRMSD), the success-threshold logic, real TM-score-based clustering (via `tmtools`, not mocked),
compute-curve bookkeeping, and the orchestration layer's control flow (method dispatch, native- vs.
redesigned-sequence handling per AGENTS.md, incremental dedup).

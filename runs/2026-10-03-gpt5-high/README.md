# A3 Agentic Run — GPT-5 High, Local Apple Silicon macOS

**Run by:** Anukool

**Date:** 2026-10-01

**Tool:** ChatGPT / GPT-5 High

**Model configuration:** GPT-5 High

**Platform:** macOS on Apple Silicon

**Task:** Proteina-Complexa inference-time search benchmark from `AGENTS.md`

**Outcome:** Infrastructure limitation — full benchmark could not be executed locally

---

## Summary

This run was intended to independently reproduce the Proteina-Complexa inference-time
search benchmark described in `AGENTS.md`. The task was to evaluate NVIDIA
Proteina-Complexa across its five inference-time search/optimization categories against
BindCraft, BoltzDesign1, and AlphaDesign, using the fixed 19-target set and the shared
ProteinMPNN + AF2-initial-guess evaluation pipeline.

GPT-5 High was used for the agentic run, working from the existing benchmark
implementation produced in the previous task. The first part of the run focused on
understanding the repository, identifying the expected execution flow, and determining
whether the benchmark could be reproduced on the available local hardware.

The main limitation was the execution environment. The work was performed on an Apple
Silicon Mac, while the benchmark's actual design-generation and evaluation tools require
an NVIDIA/CUDA-capable environment. Because there was no suitable NVIDIA GPU available
locally, the run could not progress to genuine neural-network inference.

This is therefore recorded as an infrastructure-limited run rather than a completed
benchmark. No artificial benchmark results were generated.

## Setup process (including friction points worth flagging for other students)

1. Provided GPT-5 High with the benchmark task and the repository produced from the
   previous implementation.
2. The agent inspected the repository structure and identified the existing target,
   baseline, Proteina-Complexa, evaluation, orchestration, testing, and reporting
   components. The repository was already organized around the following workflow:

   ```
   19 target structures
          ↓
   Method-specific generation
          ↓
   ProteinMPNN / native-sequence evaluation
          ↓
   AF2 initial-guess evaluation
          ↓
   Scoring
          ↓
   Success classification
          ↓
   Structural clustering
          ↓
   Compute tracking
          ↓
   Final report
   ```

   The inspection showed that this was not simply a configuration-only project — the
   final benchmark requires actual execution of several neural-network models.

3. **Local environment assessment.** The machine used for this run is an Apple Silicon
   Mac running macOS. The benchmark, however, was written around NVIDIA GPU
   infrastructure. Proteina-Complexa, BindCraft, BoltzDesign1, AlphaDesign,
   ProteinMPNN, and the AF2 evaluation stage all contain GPU-dependent components,
   creating a hardware mismatch between the environment available for the run and the
   environment the benchmark expects. **Important for other students:** having a GPU
   on an Apple Silicon Mac does not mean the benchmark's CUDA-dependent execution path
   is available — the Apple Silicon GPU is not an NVIDIA CUDA GPU. The agent
   identified early on that the full experiment would require access to an
   NVIDIA/CUDA machine, most likely via an HPC resource.

4. **Python and repository setup.** The repository uses a Python virtual environment
   and a relatively small set of CPU-side dependencies for its configuration, testing,
   scoring, clustering, and orchestration components:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install pytest numpy pyyaml requests biopython tmtools
   ```
   The agent separated these ordinary Python dependencies from the GPU-specific model
   dependencies — installing Python packages alone does not make the benchmark
   executable, since the external model implementations still require the appropriate
   CUDA runtime, GPU drivers, and compatible GPU hardware.

## What happened when the task was actually started

**Existing tests:**
Before considering the benchmark complete or incomplete, the existing test suite was
examined:
```bash
.venv/bin/python -m pytest tests/ -q
```
The tests cover the repository's scoring and evaluation logic, including ipAE, pLDDT,
scRMSD, rigid-transform invariance, success-threshold logic, TM-score clustering,
compute tracking, and orchestration behavior. The repository documentation reports 22
passing tests. These validate the evaluation/bookkeeping implementation without
requiring the full neural-network benchmark to run — but passing unit tests does not
mean the 19-target scientific experiment has been executed.

**Target structures:**
The benchmark uses a fixed set of 19 target structures, retrieved via:
```bash
python targets/fetch_structures.py
```
Target preparation is independent of design-model inference, so this portion could be
prepared without an NVIDIA GPU. The target files and metadata form part of the
intermediate work that can be carried forward to an HPC environment.

**Baseline configuration (BindCraft, BoltzDesign1, AlphaDesign):**
Each baseline has its own setup instructions and target-specific configuration
generation. The repository contains wrappers intended to invoke the actual tools rather
than replacing them with simulated implementations — important, since the goal was to
run the real benchmark methods, not produce placeholder outputs. Configuration can be
prepared separately from model inference, but generation itself still requires the
appropriate computational environment.

**Proteina-Complexa configuration:**
The Proteina-Complexa portion of the repository contains configurations for five
inference-time search/optimization categories. The agent inspected the setup
instructions, target configuration generation, search configuration, and execution
procedure. State at the end of the run:
- Repository/configuration available
- 19-target configuration available
- Five search strategies specified
- Execution procedure documented
- NVIDIA/CUDA execution environment unavailable

No Proteina-Complexa design results were generated during this run.

**BindCraft, BoltzDesign1, and AlphaDesign:**
The same assessment was performed for the three comparison methods. BindCraft and
BoltzDesign1 have method-specific wrappers and target configurations in the repository;
AlphaDesign was inspected as a separate baseline. One setup detail already documented by
the previous implementation: AlphaDesign's actual source is GitHub rather than the
originally assumed Zenodo source — recorded in `NOTES_DEVIATIONS.md` rather than
silently ignored. The baseline tools could be prepared and inspected at the repository
level, but the actual neural-network generation stage could not be completed on the
local Apple Silicon machine.

**Shared evaluation pipeline:**
The benchmark does not end after a design is generated — resulting designs must pass
through a common evaluation procedure:
```
Generated design
      ↓
ProteinMPNN redesign
      ↓
AF2 initial-guess evaluation
      ↓
Scoring
      ↓
Success evaluation
      ↓
Structural clustering
      ↓
Compute tracking
```
Proteina-Complexa has the additional native-sequence handling specified in
`AGENTS.md`. The evaluation scripts themselves were available in the repository, and the
scoring, success, clustering, and compute-tracking components are separate from the
model-generation tools — but without actual generated structures and model predictions,
these components cannot produce real benchmark measurements.

**GPU infrastructure limitation (decisive blocker):**
```
Target
  ↓
Design model
  ↓
Generated sequence/structure
  ↓
ProteinMPNN
  ↓
AF2
  ↓
Scoring and evaluation
```
The local environment could support repository-level development and inspection, but it
could not provide the NVIDIA/CUDA environment required for actual model execution. For
that reason, the run stopped at the infrastructure assessment stage rather than
producing incomplete or artificial benchmark results.

## Analysis

- This run did not produce a scientific comparison between Proteina-Complexa and the
  three baselines. The agent reached the point where the remaining work required
  actual GPU inference, but the available machine could not provide the required
  NVIDIA/CUDA environment.
- This is an **infrastructure limitation**, not a result about the quality of any of
  the methods. In particular, this run should not be interpreted as evidence that
  Proteina-Complexa, BindCraft, BoltzDesign1, or AlphaDesign succeeded or failed on the
  19 targets — no genuine model-generated benchmark dataset was produced.
- The existing scoring and clustering implementation can be tested independently, but
  those tests cannot substitute for actual model outputs.
- **Classification (per this week's framework):** AI run failed due to **insufficient
  infrastructure available to it** (compatible NVIDIA/CUDA GPU environment, not an
  exhausted GPU-hour allocation) — one of the explicitly anticipated outcome categories
  for this week's exercise.
- Both the local operating system and hardware were known before attempting the
  complete experiment, and repository inspection showed the benchmark was designed for
  NVIDIA/CUDA execution. Continuing to repeatedly attempt the same model execution
  locally would not address the underlying limitation.
- No benchmark results were fabricated: this run does not claim success rates, pLDDT,
  ipAE, scRMSD, TM-scores, GPU-hours, or success-versus-compute curves.

## What would be needed to actually complete this run

A complete execution would require an environment with compatible NVIDIA GPUs, CUDA
drivers/runtime, CUDA-enabled Python dependencies, sufficient GPU memory and storage,
and enough GPU allocation for the full benchmark. The complete experiment consists of 8
methods across 19 targets: five Proteina-Complexa search categories plus BindCraft,
BoltzDesign1, and AlphaDesign. After generation, the shared evaluation pipeline would
perform the required ProteinMPNN and AF2 evaluation, followed by scoring, success
classification, structural clustering, and compute-hour tracking. The project
documentation estimates that a complete execution may require hundreds of GPU-hours, so
HPC resources are the appropriate environment for continuing the benchmark. The
prepared repository is ready to be transferred to an NVIDIA/HPC environment for the
actual 19-target benchmark.

## Files in this folder

- `targets/`
- `baselines/`
- `proteina_complexa/`
- `evaluation/`
- `orchestration/`
- `tests/`
- `reporting/`
- `NOTES_DEVIATIONS.md`

**Run status:** GPU/HPC execution required

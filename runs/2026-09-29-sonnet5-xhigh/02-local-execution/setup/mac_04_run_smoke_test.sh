#!/bin/bash
# Step 4: the actual generation smoke test, run twice against the same config so the
# MPS-vs-CPU comparison is apples-to-apples (same target, same seed, same nsamples).
#
# Both runs require mac_03_cuda_to_mps.patch (or its CPU variant, accelerator="cpu")
# applied to src/proteinfoundation/generate.py first — upstream hardcodes
# `accelerator="gpu"` (CUDA-only) and an `assert torch.cuda.is_available()` that this
# host can never satisfy (Apple Silicon has no NVIDIA GPU; this is not a driver/
# packaging gap like the reference run's Windows blockers, it is a different
# hardware family).
set -e

REPO_DIR="$1"
cd "$REPO_DIR"
source .venv/bin/activate
source env.sh

COMMON_ARGS=(
  ++generation.task_name=33_TrkA
  ++generation.search.algorithm=single-pass
  ++generation.reward_model=null
  ++generation.refinement.algorithm=null
  ++generation.dataloader.batch_size=1
  ++generation.dataloader.dataset.nres.nsamples=2
)

# --- Attempt 1: accelerator="mps" (patched from "gpu") -----------------------------
# Result: FAILS during the forward pass, not at the accelerator/device layer.
# TypeError: Cannot convert a MPS Tensor to float64 dtype as the MPS framework
# doesn't support float64 (seq_feats.py:393, batch["coords"].double() for side-chain
# angle features). This is a real MPS limitation (Apple's Metal backend has no
# float64 support at all), not fixable by dependency/version changes.
complexa generate configs/search_binder_local_pipeline.yaml \
  ++run_name=mac_smoke_trka "${COMMON_ARGS[@]}" --verbose

# --- Attempt 2: accelerator="cpu" (patched from "gpu") ------------------------------
# Result: SUCCEEDS. 2 PDB complexes generated in 88.43s (44.2s/sample), see
# ../output/timing_0_cpu.csv and ../output/cpu_run_log.txt.
complexa generate configs/search_binder_local_pipeline.yaml \
  ++run_name=mac_smoke_trka_cpu "${COMMON_ARGS[@]}" --verbose

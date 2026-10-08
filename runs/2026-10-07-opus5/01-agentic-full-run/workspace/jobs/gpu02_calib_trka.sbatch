#!/bin/bash
#SBATCH --job-name=gpu02_calib
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# Calibration smoke on TrkA. Two runs at the same N so the in-loop reward cost can be isolated
# BY DIFFERENCE, the same method the inherited dry-run figures used:
#   A: single-pass (no search -> no in-loop reward)  -> generation cost alone
#   B: best-of-n   (search -> in-loop AF2 reward)    -> generation + reward
# Evaluation (MPNN + AF2 refold + scRMSD) is timed separately as its own stage.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
mkdir -p "$L"
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false    # JAX(AF2) and torch share one GPU
[ -f env.sh ] && { set +u; source env.sh; set -u; echo "sourced env.sh"; } || echo "WARN no env.sh"
export AF2_DIR="${AF2_DIR:-$R/community_models/ckpts/AF2}"
echo "AF2_DIR=$AF2_DIR  (params present: $(ls "$AF2_DIR"/params_model_1_multimer_v3.npz 2>/dev/null | wc -l))"

N=8                      # source: chosen by me, calibration size, small unit of work before the large (S4)
TASK=33_TrkA             # source: configs/targets/targets_dict.yaml
CKPT="$R/ckpts"

SAMPLE="$L/gpu02_telemetry_${SLURM_JOB_ID}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do
    echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total \
          --format=csv,noheader,nounits | head -1 | tr -d ' ')"
    sleep 5
  done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup(){ pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }
trap cleanup EXIT TERM INT

echo "PROGRESS 0/4 import gate ON THE GPU NODE (cpu09's chain test failed only because it"
echo "            called jax.devices() on a CPU-only node; re-run it where a GPU exists)"
python - <<'PY'
import sys
try:
    from proteinfoundation.utils.pdb_utils import get_chain_ids_from_pdb
    from proteinfoundation.search.search_factory import instantiate_search, instantiate_refinement
    from proteinfoundation.search import (BeamSearch, BestOfNSearch, FKSteering, MCTSSearch,
                                          SequenceHallucination, SinglePassGeneration)
    from proteinfoundation.rewards.alphafold2_reward import AF2RewardModel
    from colabdesign import mk_afdesign_model
    import torch, jax, importlib.metadata as m
    print("torch", torch.__version__, "| jax", jax.__version__, "| devices", jax.devices())
    print("cuda_available", torch.cuda.is_available(), "| bf16", torch.cuda.is_bf16_supported())
    for q in ("atomworks","dm-haiku","torchaudio","colabdesign"):
        print(f"  {q:12s}", m.version(q))
    print("IMPORT_CHAIN_OK")
except Exception:
    import traceback; traceback.print_exc(); print("IMPORT_CHAIN_FAIL"); sys.exit(1)
PY
GATE_RC=$?
echo "import gate rc=$GATE_RC"
[ "$GATE_RC" -ne 0 ] && { echo "FATAL env not usable on GPU node; stopping before spending more (S13)"; exit 30; }

ts(){ date -u +%s; }
mark(){ echo "STAGE_TS $1 $(date -u +%FT%TZ) epoch=$(ts)"; }

common_gen(){   # $1=run_name  $2=algorithm  $3=seed
  complexa generate configs/search_binder_local_pipeline.yaml \
    ++run_name="$1" \
    ++generation.task_name=$TASK \
    ++generation.search.algorithm="$2" \
    ++seed="$3" \
    ++generation.dataloader.dataset.nres.nsamples=$N \
    ++ckpt_path="$CKPT" ++ckpt_name=complexa.ckpt \
    ++autoencoder_ckpt_path="$CKPT/complexa_ae.ckpt" --verbose
}

echo "PROGRESS A/4 generation, single-pass (reward OFF) seed=2001"
mark A_start
common_gen calib_singlepass single-pass 2001 2>&1 | tail -30
A_RC=${PIPESTATUS[0]}; mark A_end
echo "calib singlepass generate rc=$A_RC"
nvidia-smi --query-gpu=memory.used --format=csv,noheader

echo "PROGRESS B/4 generation, best-of-n (reward ON) seed=2002"
mark B_start
common_gen calib_bestofn best-of-n 2002 2>&1 | tail -30
B_RC=${PIPESTATUS[0]}; mark B_end
echo "calib bestofn generate rc=$B_RC"
nvidia-smi --query-gpu=memory.used --format=csv,noheader

if [ "$B_RC" -ne 0 ]; then echo "FATAL generation failed; not proceeding to evaluate (S13)"; exit "$B_RC"; fi

echo "PROGRESS C/4 filter (best-of-n run)"
mark C_start
complexa filter configs/search_binder_local_pipeline.yaml \
  ++run_name=calib_bestofn ++generation.task_name=$TASK ++seed=2002 2>&1 | tail -15
C_RC=${PIPESTATUS[0]}; mark C_end
echo "filter rc=$C_RC"
[ "$C_RC" -ne 0 ] && { echo "FATAL filter failed (S13)"; exit "$C_RC"; }

echo "PROGRESS D/4 evaluate: 8 ProteinMPNN seqs + native, AF2 refold w/ templating+initial guess"
mark D_start
complexa evaluate configs/search_binder_local_pipeline.yaml \
  ++run_name=calib_bestofn ++generation.task_name=$TASK ++seed=2002 \
  ++metric.sequence_types="[self,mpnn]" \
  ++metric.num_redesign_seqs=8 \
  ++metric.inverse_folding_model=protein_mpnn \
  ++metric.compute_esm_metrics=false \
  ++metric.compute_monomer_metrics=false \
  ++metric.compute_designability=false \
  ++metric.compute_codesignability=false 2>&1 | tail -40
D_RC=${PIPESTATUS[0]}; mark D_end
echo "evaluate rc=$D_RC"

echo "===== artifacts produced (no truncation caps, S12) ====="
find inference -maxdepth 3 -newermt "@$(cat /tmp/_t0 2>/dev/null || echo 0)" -type d 2>/dev/null | head -5
echo "--- all result CSVs for these two runs, by run identity not mtime (S14) ---"
find inference evaluation_results -path "*calib_bestofn*" -name "*.csv" -printf "%T@\t%s\t%p\n" 2>/dev/null | sort -n
find inference evaluation_results -path "*calib_singlepass*" -name "*.csv" -printf "%T@\t%s\t%p\n" 2>/dev/null | sort -n
echo "--- sample dirs ---"
find inference -path "*calib_*" -maxdepth 4 -type d -printf "%T@\t%p\n" 2>/dev/null | sort -n | tail -30
echo "===== peak VRAM from telemetry (device H200, precision float32 unless stated) ====="
awk -F, 'NR>1 && $3+0>m{m=$3+0} END{print "peak_mem_used_mib="m}' "$SAMPLE"
tail -3 "$SAMPLE"
echo "RC_SUMMARY A=$A_RC B=$B_RC C=$C_RC D=$D_RC"
[ "$D_RC" -ne 0 ] && { echo "FATAL evaluate failed"; exit "$D_RC"; }
echo "DONE $(date -u +%FT%TZ)"

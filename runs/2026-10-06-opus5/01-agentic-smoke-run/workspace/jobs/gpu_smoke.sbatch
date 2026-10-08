#!/bin/bash
#SBATCH --job-name=cx-gpu-smoke
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# partition / gres / time come from connector.py submit (gpu + gpu:h200:1 requested EXPLICITLY, per S3)
#   source for cpus/mem: chosen by me, no external source

set -uo pipefail

PILOT=/scratch/$USER/pilot
REPO=$PILOT/Proteina-Complexa
LOGDIR=${HPC_PROJECT_DIR:-$HOME/hpcjobs}/logs
JID=${SLURM_JOB_ID:-nojob}
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export PYTHONUNBUFFERED=1                    # source: chosen by me — stdout to a Slurm file is block-buffered otherwise and a tail shows nothing
export XLA_PYTHON_CLIENT_PREALLOCATE=false   # source: chosen by me — JAX/AF2 and torch share one GPU here; preallocation would starve torch
export TF_FORCE_UNIFIED_MEMORY=0             # source: chosen by me, no external source

# ---------------------------------------------------------------- telemetry
# Killing only the subshell pid leaves its `sleep`/`nvidia-smi` children alive; they stay in the
# job cgroup and Slurm keeps billing the GPU until walltime even after the script prints its last
# line. Observed on job 10874797: useful work ended at 70 s, the job was still RUNNING at 6 min.
cleanup() {
  for p in ${SMP:-} ${HB:-}; do
    pkill -P "$p" 2>/dev/null
    kill "$p" 2>/dev/null
  done
  wait 2>/dev/null
}
trap cleanup EXIT TERM INT
( echo "ts,gpu_util_pct,mem_used_mib,mem_total_mib,temp_c,power_w"
  while true; do
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
      --format=csv,noheader,nounits | sed "s/^/$(date +%s),/"
    sleep 5
  done ) > "$LOGDIR/telemetry_$JID.csv" 2>/dev/null &
SMP=$!
( while true; do echo "HEARTBEAT $(date -Is)"; sleep 60; done ) > "$LOGDIR/heartbeat_$JID.log" 2>&1 &
HB=$!

# ------------------------------------------------- S2 hardware attestation
echo "=== HARDWARE ATTESTATION (S2) ==="
if ! command -v nvidia-smi >/dev/null 2>&1; then echo "FATAL: no nvidia-smi — no GPU on this node"; exit 1; fi
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
echo "node=$(hostname) job=$JID slurm_gres=${SLURM_JOB_GRES:-unset}"

cd "$REPO" || { echo "FATAL: repo missing"; exit 10; }
source "$REPO/.venv/bin/activate" || { echo "FATAL: venv missing"; exit 11; }

python - <<'PY'
import torch, json
ok = torch.cuda.is_available()
rec = {"torch": torch.__version__, "torch_cuda_runtime": torch.version.cuda, "cuda_available": ok}
if ok:
    rec["gpu"] = torch.cuda.get_device_name(0)
    cc = torch.cuda.get_device_capability(0)
    rec["compute_capability"] = f"{cc[0]}.{cc[1]}"
    rec["bf16_supported"] = torch.cuda.is_bf16_supported()
    rec["vram_total_mib"] = round(torch.cuda.get_device_properties(0).total_memory/2**20)
print("ATTEST " + json.dumps(rec))
assert ok, "CUDA not available inside the allocation"
PY
[ $? -ne 0 ] && { echo "FATAL: attestation failed"; exit 12; }

nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | sed 's/^/BASELINE_MEM_USED_MIB /'

# The CLI refuses every pipeline command unless COMPLEXA_INIT is set, which only
# `complexa init <runtime>` + `source env.sh` does (cli_runner.py::_check_complexa_init).
if [ ! -f env.sh ]; then complexa init uv 2>&1 | tail -5; echo "complexa_init_uv_exit=$?"; fi
set -a; source ./env.sh; set +a     # set -a so .env values reach the hydra ${oc.env:...} lookups in child processes
echo "COMPLEXA_INIT=${COMPLEXA_INIT:-UNSET} AF2_DIR=${AF2_DIR:-UNSET} DATA_PATH=${DATA_PATH:-UNSET}"
[ -z "${COMPLEXA_INIT:-}" ] && { echo "FATAL: COMPLEXA_INIT still unset"; exit 13; }
[ -d "${AF2_DIR:-/nonexistent}" ] || { echo "FATAL: AF2_DIR does not resolve to a directory"; exit 14; }

CK="++ckpt_path=$REPO/ckpts ++ckpt_name=complexa.ckpt ++autoencoder_ckpt_path=$REPO/ckpts/complexa_ae.ckpt"
CFG=configs/search_binder_local_pipeline.yaml
# nsamples=2, replicas=1 -> 2 independent candidates. source: chosen by me, no external source (smallest unit of work that still exercises batching, per S4)
GEN_COMMON="++generation.task_name=33_TrkA ++generation.dataloader.dataset.nres.nsamples=2 \
++generation.search.algorithm=best-of-n ++generation.search.best_of_n.replicas=1 \
++generation.args.nsteps=400"

maxmem () { nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1; }

# ------------------------------------------------- STAGE 1: generation, reward OFF
echo "PROGRESS stage1 generation_noreward start $(date -Is)"
t0=$(date +%s)
timeout 900 complexa generate $CFG --verbose $CK $GEN_COMMON \
    ++generation.reward_model=null ++run_name=smoke_noreward 2>&1 | tail -60
rc1=$?; t1=$(date +%s)
echo "STAGE1_RESULT exit=$rc1 elapsed_s=$((t1-t0)) peak_mem_sample_mib=$(maxmem)"
echo "PROGRESS stage1 done"

# ------------------------------------------------- STAGE 2: generation, AF2 reward ON
echo "PROGRESS stage2 generation_with_af2_reward start $(date -Is)"
t2=$(date +%s)
timeout 1500 complexa generate $CFG --verbose $CK $GEN_COMMON \
    ++run_name=smoke_reward 2>&1 | tail -80
rc2=$?; t3=$(date +%s)
echo "STAGE2_RESULT exit=$rc2 elapsed_s=$((t3-t2)) peak_mem_sample_mib=$(maxmem)"
echo "PROGRESS stage2 done"

# ------------------------------------------------- STAGE 3: filter (CPU-ish) then evaluate (AF2 refold)
echo "PROGRESS stage3 filter start $(date -Is)"
t4=$(date +%s)
timeout 600 complexa filter $CFG --verbose $CK ++generation.task_name=33_TrkA ++run_name=smoke_reward 2>&1 | tail -25
rc3=$?; t5=$(date +%s)
echo "STAGE3_RESULT exit=$rc3 elapsed_s=$((t5-t4))"

echo "PROGRESS stage4 evaluate_self_only start $(date -Is)"
t6=$(date +%s)
timeout 1500 complexa evaluate $CFG --verbose $CK ++generation.task_name=33_TrkA ++run_name=smoke_reward \
    '++metric.sequence_types=[self]' \
    ++metric.compute_esm_metrics=false ++metric.compute_monomer_metrics=false \
    ++metric.compute_designability=false ++metric.compute_codesignability=false \
    ++metric.compute_ss=false 2>&1 | tail -80
rc4=$?; t7=$(date +%s)
echo "STAGE4_RESULT exit=$rc4 elapsed_s=$((t7-t6)) peak_mem_sample_mib=$(maxmem)"

# ------------------------------------------------- artefact survey
echo "=== OUTPUT TREE ==="
find "$REPO/inference" -maxdepth 3 -type d 2>/dev/null | head -40
echo "=== PDB COUNTS ==="
find "$REPO/inference" -name "*.pdb" 2>/dev/null | wc -l
echo "=== CSVs ==="
CSVS=$(find "$REPO/inference" "$REPO/evaluation_results" -name "*.csv" -newermt "-3 hours" 2>/dev/null | head -40)
echo "$CSVS"
for c in $CSVS; do
  echo "<<<CSV_BEGIN $c"
  cat "$c"
  echo "<<<CSV_END $c"
done
echo "=== FILE MTIMES (for per-candidate cost attribution) ==="
find "$REPO/inference" "$REPO/evaluation_results" -newermt "-4 hours" -printf '%T@ %s %p
' 2>/dev/null | sort -n | tail -200
echo "=== peak mem from telemetry ==="
awk -F, 'NR>1 && $3>m {m=$3} END {print "TELEMETRY_PEAK_MEM_USED_MIB", m}' "$LOGDIR/telemetry_$JID.csv"
echo "ALL_STAGE_EXITS rc1=$rc1 rc2=$rc2 rc3=$rc3 rc4=$rc4"
echo "PROGRESS complete $(date -Is)"
cleanup
exit 0

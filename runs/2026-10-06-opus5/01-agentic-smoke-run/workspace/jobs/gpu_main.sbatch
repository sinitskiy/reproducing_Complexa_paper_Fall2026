#!/bin/bash
#SBATCH --job-name=cx-gpu-main
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# partition / gres / time come from connector.py submit: partition `gpu` (8 h) with
# --gres=gpu:h200:1 requested EXPLICITLY per survival rule S3.
#   source for cpus/mem: chosen by me, no external source

set -uo pipefail

# ---------------------------- run parameters ----------------------------
NSAMPLES=8        # source: chosen by me; sized from the smoke job's measured rates (job 10875086):
                  #   40.5 s/sample generation, <=24 s/sample reward, <=24 s/fold eval.
                  #   8 candidates x 9 sequences = 72 folds, fits the remaining 1.61 GPU-h ceiling.
REPLICAS=1        # source: chosen by me; independent sampling = NSAMPLES binder lengths, 1 draw each
NREDESIGN=8       # source: SMOKE_BRIEF.md evaluation pipeline step 1 ("8 redesigned binder sequences")
NSTEPS=400        # source: configs/pipeline/model_sampling.yaml args.nsteps (repo default, unchanged)
RUNNAME=main_bon
RUNNAME0=main_bon_norewardtiming
GEN_TIMEOUT=1500      # source: inferred = 8 samples x 65 s/sample + ~600 s startup and headroom
GEN0_TIMEOUT=1200     # source: inferred = 8 samples x 41 s/sample + ~600 s startup and headroom
EVAL_TIMEOUT=2700     # source: inferred = 72 folds x 24 s/fold (smoke upper bound) + ~600 s headroom

PILOT=/scratch/$USER/pilot
REPO=$PILOT/Proteina-Complexa
LOGDIR=${HPC_PROJECT_DIR:-$HOME/hpcjobs}/logs
JID=${SLURM_JOB_ID:-nojob}
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false   # source: chosen by me - JAX/AF2 and torch share this GPU
export TF_FORCE_UNIFIED_MEMORY=0             # source: chosen by me, no external source

# Killing only the subshell pid leaves its sleep/nvidia-smi children in the job cgroup and Slurm
# keeps billing the GPU after the script's last line (observed on job 10874797: work ended at 70 s,
# job still RUNNING at 6 min). pkill -P reaps the children too.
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

echo "=== HARDWARE ATTESTATION (S2) ==="
if ! command -v nvidia-smi >/dev/null 2>&1; then echo "FATAL: no nvidia-smi"; exit 1; fi
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
echo "node=$(hostname) job=$JID"

cd "$REPO" || { echo "FATAL: repo missing"; exit 10; }
source "$REPO/.venv/bin/activate" || { echo "FATAL: venv missing"; exit 11; }
python -c "
import torch,json
assert torch.cuda.is_available()
cc=torch.cuda.get_device_capability(0)
print('ATTEST '+json.dumps({'torch':torch.__version__,'cuda_runtime':torch.version.cuda,
 'gpu':torch.cuda.get_device_name(0),'compute_capability':f'{cc[0]}.{cc[1]}',
 'bf16_supported':torch.cuda.is_bf16_supported(),
 'vram_total_mib':round(torch.cuda.get_device_properties(0).total_memory/2**20)}))"
if [ $? -ne 0 ]; then echo "FATAL: attestation failed"; exit 12; fi

# The CLI refuses every pipeline command unless COMPLEXA_INIT is set, which only
# `complexa init <runtime>` + `source env.sh` does (cli_runner.py::_check_complexa_init).
if [ ! -f env.sh ]; then complexa init uv 2>&1 | tail -5; fi
set -a
source ./env.sh
set +a
echo "COMPLEXA_INIT=${COMPLEXA_INIT:-UNSET} AF2_DIR=${AF2_DIR:-UNSET} DATA_PATH=${DATA_PATH:-UNSET}"
if [ -z "${COMPLEXA_INIT:-}" ]; then echo "FATAL: COMPLEXA_INIT still unset"; exit 13; fi
if [ ! -d "${AF2_DIR:-/nonexistent}" ]; then echo "FATAL: AF2_DIR does not resolve"; exit 14; fi

CK="++ckpt_path=$REPO/ckpts ++ckpt_name=complexa.ckpt ++autoencoder_ckpt_path=$REPO/ckpts/complexa_ae.ckpt"
CFG=configs/search_binder_local_pipeline.yaml
GEN_COMMON="++generation.task_name=33_TrkA ++generation.dataloader.dataset.nres.nsamples=$NSAMPLES ++generation.search.algorithm=best-of-n ++generation.search.best_of_n.replicas=$REPLICAS ++generation.args.nsteps=$NSTEPS"
SEQTYPES="++metric.sequence_types=[self,mpnn]"

pk () { awk -F, 'NR>1 && $3>m {m=$3} END {print m+0}' "$LOGDIR/telemetry_$JID.csv"; }

echo "RUN_PARAMS nsamples=$NSAMPLES replicas=$REPLICAS nsteps=$NSTEPS nredesign=$NREDESIGN run_name=$RUNNAME"

# -------- STAGE A0: generation with the reward DISABLED, same N, for timing only --------
# Its samples are discarded; it exists so the in-loop AF2 reward cost can be reported
# separately from generation, as the brief requires. At n=2 in the smoke the two runs were
# within run-to-run noise of each other, so this repeats the comparison at n=8.
echo "PROGRESS stageA0 generate_noreward start $(date -Is)"
m0=$(pk)
t0=$(date +%s)
timeout $GEN0_TIMEOUT complexa generate $CFG --verbose $CK $GEN_COMMON ++generation.reward_model=null ++run_name=$RUNNAME0 2>&1 | tail -40
rc0=$?
t1=$(date +%s)
echo "STAGEA0_RESULT exit=$rc0 elapsed_s=$((t1-t0)) peak_mem_mib_cumulative=$(pk) peak_before=$m0"

# -------- STAGE A: independent sampling with the in-loop AF2 reward (i_pAE) --------
echo "PROGRESS stageA generate_with_reward start $(date -Is)"
mA=$(pk)
timeout $GEN_TIMEOUT complexa generate $CFG --verbose $CK $GEN_COMMON ++run_name=$RUNNAME 2>&1 | tail -60
rcA=$?
t2=$(date +%s)
echo "STAGEA_RESULT exit=$rcA elapsed_s=$((t2-t1)) peak_mem_mib_cumulative=$(pk) peak_before=$mA"

# -------- STAGE B: filter - rank the candidates by the generation reward --------
echo "PROGRESS stageB filter start $(date -Is)"
timeout 900 complexa filter $CFG --verbose $CK ++generation.task_name=33_TrkA ++run_name=$RUNNAME 2>&1 | tail -30
rcB=$?
t3=$(date +%s)
echo "STAGEB_RESULT exit=$rcB elapsed_s=$((t3-t2))"

# -------- STAGE C: held-out evaluation - AF2 refold of native seq + 8 ProteinMPNN seqs --------
echo "PROGRESS stageC evaluate start $(date -Is)"
mC=$(pk)
timeout $EVAL_TIMEOUT complexa evaluate $CFG --verbose $CK ++generation.task_name=33_TrkA ++run_name=$RUNNAME "$SEQTYPES" ++metric.num_redesign_seqs=$NREDESIGN ++metric.inverse_folding_model=protein_mpnn ++metric.binder_folding_method=colabdesign ++metric.compute_esm_metrics=false ++metric.compute_monomer_metrics=false ++metric.compute_designability=false ++metric.compute_codesignability=false ++metric.compute_ss=false 2>&1 | tail -200
rcC=$?
t4=$(date +%s)
echo "STAGEC_RESULT exit=$rcC elapsed_s=$((t4-t3)) peak_mem_mib_cumulative=$(pk) peak_before=$mC"

# -------- STAGE D: analyze (diversity off - foldseek/mmseqs are not in the public build) --------
echo "PROGRESS stageD analyze start $(date -Is)"
timeout 900 complexa analyze $CFG --verbose $CK ++generation.task_name=33_TrkA ++run_name=$RUNNAME ++aggregation.compute_diversity=false ++aggregation.compute_mmseqs_diversity=false 2>&1 | tail -80
rcD=$?
t5=$(date +%s)
echo "STAGED_RESULT exit=$rcD elapsed_s=$((t5-t4))"

# ------------------------------- artefacts -------------------------------
echo "=== PDB COUNT ==="
find "$REPO/inference" -name "*.pdb" 2>/dev/null | wc -l
echo "=== CSVs ==="
CSVS=$(find "$REPO/inference" "$REPO/evaluation_results" -name "*.csv" -newermt "-6 hours" 2>/dev/null | head -60)
echo "$CSVS"
for c in $CSVS; do
  echo "<<<CSV_BEGIN $c"
  cat "$c"
  echo "<<<CSV_END $c"
done
echo "=== FILE MTIMES (per-candidate cost attribution) ==="
find "$REPO/inference" "$REPO/evaluation_results" -newermt "-6 hours" -printf '%T@ %s %p\n' 2>/dev/null | sort -n | tail -500
echo "TELEMETRY_PEAK_MEM_USED_MIB $(pk)"
echo "ALL_STAGE_EXITS rc0=$rc0 rcA=$rcA rcB=$rcB rcC=$rcC rcD=$rcD"
echo "PROGRESS complete $(date -Is)"
cleanup
exit 0

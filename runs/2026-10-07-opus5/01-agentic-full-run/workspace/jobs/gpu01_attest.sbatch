#!/bin/bash
#SBATCH --job-name=gpu01_attest
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
# S2 hardware attestation. Equivalent of the gpu-env-build skill's verify_env.sh, inlined because
# connector.py submit stages exactly one file and the skill script lives only on the laptop.
# Smallest unit of work before committing to the largest (S4). Reads only; no installs.
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
OUT=/scratch/$USER/complexa_2026-10-07/logs
mkdir -p "$OUT"
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false   # JAX would otherwise starve torch on the shared GPU
cd "$R" || { echo "FATAL no repo"; exit 10; }

# --- telemetry sampler, with the orphaned-child bug fixed (kill children before the sampler) ---
SAMPLE="$OUT/gpu01_telemetry_${SLURM_JOB_ID}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do
    echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total \
          --format=csv,noheader,nounits | head -1 | tr -d ' ')"
    sleep 5
  done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup() { pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }
trap cleanup EXIT TERM INT

echo "PROGRESS start $(date -u +%FT%TZ) host=$(hostname) job=$SLURM_JOB_ID"
echo "===== 1. GPU present / vendor / VRAM / driver (S2: report all five) ====="
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv
echo "nvidia-smi rc=$?"
nvidia-smi | head -12

echo "===== 2. torch view: CUDA runtime, compute capability, bf16 ====="
python - <<'PY'
import json, time, torch
d = {}
d["torch_version"] = torch.__version__
d["torch_cuda_build"] = torch.version.cuda
d["cuda_available"] = torch.cuda.is_available()
if not torch.cuda.is_available():
    print(json.dumps(d, indent=2)); raise SystemExit(2)
i = torch.cuda.current_device()
p = torch.cuda.get_device_properties(i)
cc = (p.major, p.minor)
d.update({
    "gpu_name": p.name,
    "vram_total_mib": round(p.total_memory / 1048576),
    "compute_capability": f"{p.major}.{p.minor}",
    "bf16_supported": torch.cuda.is_bf16_supported(),
    "bf16_expected_from_cc": cc >= (8, 0),
})
# timed matmul, fp32 and bf16, to tie any later timing to a precision
for name, dt in (("float32", torch.float32), ("bfloat16", torch.bfloat16)):
    try:
        a = torch.randn(4096, 4096, device="cuda", dtype=dt)
        b = torch.randn(4096, 4096, device="cuda", dtype=dt)
        for _ in range(3): a @ b
        torch.cuda.synchronize(); t0 = time.time()
        for _ in range(10): a @ b
        torch.cuda.synchronize()
        d[f"matmul_4096_{name}_s_per_op"] = round((time.time() - t0) / 10, 5)
        del a, b; torch.cuda.empty_cache()
    except Exception as e:
        d[f"matmul_4096_{name}_error"] = str(e)[:200]
print(json.dumps(d, indent=2))
PY
TORCH_RC=$?; echo "torch attestation rc=$TORCH_RC"
[ "$TORCH_RC" -ne 0 ] && { echo "FATAL torch/CUDA attestation failed"; exit "$TORCH_RC"; }

echo "===== 3. repo entry point imports? (the common false pass) ====="
python -c "import proteinfoundation; print('proteinfoundation OK', getattr(proteinfoundation,'__file__',''))"
IMP_RC=$?; echo "import proteinfoundation rc=$IMP_RC"
python -c "from proteinfoundation.search.search_factory import instantiate_search, instantiate_refinement; print('search_factory OK')"
echo "import search_factory rc=$?"
python -c "import jax; print('jax', jax.__version__, jax.devices())" 2>&1 | tail -3
echo "jax rc=$?"

echo "===== 4. peak VRAM of this attestation, and precision tag ====="
nvidia-smi --query-gpu=memory.used --format=csv,noheader
echo "===== telemetry tail ====="
tail -5 "$SAMPLE" 2>/dev/null
[ "$IMP_RC" -ne 0 ] && { echo "FATAL repo does not import on the GPU node"; exit 3; }
echo "DONE $(date -u +%FT%TZ)"

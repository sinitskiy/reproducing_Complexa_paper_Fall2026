#!/bin/bash
# Measure fp32 / tf32 / bf16 / fp16 throughput and memory on whatever GPU we are
# given, so the project's bf16-vs-float32 question stops resting on one
# consumer-card measurement.
#
# Partition / gres / account / time are injected at submit time.
#SBATCH --job-name=dtype-bench
#SBATCH --time=00:25:00
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -o pipefail
START=$(date +%s)
PROJECT_DIR="${HPC_PROJECT_DIR:-$HOME/hpcjobs}"
LOGDIR="$PROJECT_DIR/logs"; mkdir -p "$LOGDIR"
RESULTS="$LOGDIR/dtype_bench_${SLURM_JOB_ID}.csv"
ATTEST="$LOGDIR/env_attestation_${SLURM_JOB_ID}.json"
TELEMETRY="$LOGDIR/telemetry_${SLURM_JOB_ID}.csv"

echo "PROGRESS step=1/6 allocation node=$(hostname -f) job=$SLURM_JOB_ID"
echo "partition: $SLURM_JOB_PARTITION  CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-unset}"
command -v nvidia-smi >/dev/null || { echo "FATAL: no nvidia-smi, this is a CPU node"; exit 2; }
nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv

echo "timestamp,gpu_idx,util_gpu_pct,mem_used_mib,mem_total_mib,temp_c,power_w" > "$TELEMETRY"
( while true; do
    nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
               --format=csv,noheader,nounits | sed "s/^/$(date -Is),/" >> "$TELEMETRY" 2>/dev/null
    sleep 2
  done ) &
SAMPLER=$!
trap 'kill $SAMPLER 2>/dev/null' EXIT

echo "PROGRESS step=2/6 activating venv t=$(( $(date +%s) - START ))s"
VENV=/scratch/$USER/venvs/torch
export PIP_CACHE_DIR=/scratch/$USER/pip TMPDIR=/scratch/$USER/tmp
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --quiet numpy 2>&1 | tail -2

echo "PROGRESS step=3/6 attestation t=$(( $(date +%s) - START ))s"
python - "$ATTEST" <<'PY'
import json, platform, subprocess, sys, torch
out = {
    "source": "measured, this session",
    "job_id": __import__("os").environ.get("SLURM_JOB_ID"),
    "node": platform.node(),
    "python": sys.version.split()[0],
    "torch": torch.__version__,
    "torch_cuda_build": torch.version.cuda,
    "cudnn": torch.backends.cudnn.version(),
    "driver": subprocess.run(["nvidia-smi","--query-gpu=driver_version","--format=csv,noheader"],
                             capture_output=True, text=True).stdout.strip(),
    "gpu_name": torch.cuda.get_device_name(0),
    "compute_capability": "%d.%d" % torch.cuda.get_device_capability(0),
    "vram_total_mib": round(torch.cuda.get_device_properties(0).total_memory / 2**20),
}
json.dump(out, open(sys.argv[1], "w"), indent=2)
print(json.dumps(out, indent=2))
PY

echo "PROGRESS step=4/6 benchmark t=$(( $(date +%s) - START ))s"
python - "$RESULTS" <<'PY'
import csv, sys, time, torch

dev = torch.device("cuda")
cc = torch.cuda.get_device_capability(0)
bf16_ok = cc[0] >= 8

rows = []
def bench(label, dtype, n, allow_tf32):
    torch.backends.cuda.matmul.allow_tf32 = allow_tf32
    torch.backends.cudnn.allow_tf32 = allow_tf32
    torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats()
    try:
        a = torch.randn(n, n, device=dev, dtype=dtype)
        b = torch.randn(n, n, device=dev, dtype=dtype)
    except RuntimeError as e:
        print("  %-18s n=%-5d SKIPPED: %s" % (label, n, str(e).split("\n")[0]))
        return
    for _ in range(5):            # warm up: first call pays cuBLAS init and autotune
        a @ b
    torch.cuda.synchronize()
    reps = 50 if n <= 8192 else 20
    t0 = time.time()
    for _ in range(reps):
        a @ b
    torch.cuda.synchronize()
    dt = (time.time() - t0) / reps
    tflops = 2 * n**3 / dt / 1e12
    peak = torch.cuda.max_memory_allocated() / 2**20
    print("  %-18s n=%-5d %8.3f ms  %8.1f TFLOP/s  peak %7.0f MiB" % (label, n, dt*1e3, tflops, peak))
    rows.append(dict(dtype=label, n=n, ms_per_matmul=round(dt*1e3, 4),
                     tflops=round(tflops, 2), peak_mib=round(peak), reps=reps))
    del a, b

print("compute capability %d.%d  bf16 supported: %s" % (cc[0], cc[1], bf16_ok))
for n in (4096, 8192, 16384):
    print("--- n=%d ---" % n)
    bench("fp32 (tf32 off)", torch.float32, n, False)
    bench("fp32 (tf32 on)",  torch.float32, n, True)
    if bf16_ok:
        bench("bf16",        torch.bfloat16, n, True)
    bench("fp16",            torch.float16, n, True)

with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["dtype","n","ms_per_matmul","tflops","peak_mib","reps"])
    w.writeheader(); w.writerows(rows)

# The number the project actually needs: how much does bf16 buy over honest fp32?
base = {r["n"]: r for r in rows if r["dtype"] == "fp32 (tf32 off)"}
print("\n=== bf16 speedup over fp32 (tf32 off), measured ===")
for r in rows:
    if r["dtype"] == "bf16" and r["n"] in base:
        b = base[r["n"]]
        print("  n=%-6d %.2fx faster, %.2fx less peak memory"
              % (r["n"], b["ms_per_matmul"] / r["ms_per_matmul"], b["peak_mib"] / r["peak_mib"]))
PY

echo "PROGRESS step=5/6 results t=$(( $(date +%s) - START ))s"
echo "--- $RESULTS ---"; cat "$RESULTS"

echo "PROGRESS step=6/6 telemetry t=$(( $(date +%s) - START ))s"
echo "telemetry rows: $(wc -l < "$TELEMETRY")"
echo "peak GPU util seen: $(awk -F, 'NR>1{if($3>m)m=$3}END{print m"%"}' "$TELEMETRY")"
echo "peak GPU mem seen:  $(awk -F, 'NR>1{if($4>m)m=$4}END{print m" MiB"}' "$TELEMETRY")"
echo "elapsed=$(( $(date +%s) - START ))s"
echo "===== BENCH COMPLETE ====="

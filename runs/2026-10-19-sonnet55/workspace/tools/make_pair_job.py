#!/usr/bin/env python3
"""Generate a multi-chunk GPU job (one allocation, cold start paid once).

Two modes:
  calib : fixed list of steps  --steps "chunk:method:target:N:seed:full|genonly,..."
  pair  : budget-guarded loop for ONE (method, target): runs chunks of N candidates with seeds SEED0, SEED0+1, ...
          until the next chunk (estimated by the max chunk duration seen so far) would not fit the allowance.
usage:
  make_pair_job.py calib JOBNAME --steps "..."
  make_pair_job.py pair  JOBNAME METHOD TARGET N SEED0 ALLOWANCE_GPUH EST_CHUNK_S
Every constant carries its source (R1) in comments here or in make_job.py.
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import make_job as mj  # METHODS, EVAL_OVERRIDES, TARGETS

WS = mj.WS

# calibration-only pseudo method: single-pass WITH the AF2 reward on, to measure in-loop reward cost by difference
mj.METHODS["independent_reward"] = {
    "label": "calibration: single-pass with in-loop AF2 reward ON (cost probe)",
    "overrides": ["++generation.search.algorithm=single-pass"],   # reward model left at repo default (AF2 i_pae, weight -1.0)
}

HEAD = r'''#!/bin/bash
#SBATCH --job-name=@JOB@
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# @DESC@
# GPU, partition, time and account come from connector.py submit flags (gres gpu:h200:1 requested explicitly).
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
JOB=@JOB@
JOBDIR=$BASE/chunks/$JOB
mkdir -p "$JOBDIR"
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled
source "$BASE/env/.venv/bin/activate"
cd "$R"
source ./env.sh      # written by `complexa init uv`; the CLI refuses to run without it (seen: smoke job 11246658)

TEL=$JOBDIR/telemetry.csv; HBF=$JOBDIR/heartbeat.log; STG=$JOBDIR/stages.tsv
: > "$STG"
SMI_PID=""; HB_PID=""
cleanup() {
  # kill each sampler's CHILDREN first (orphaned sleep/nvidia-smi keep the cgroup alive and keep billing), then the sampler
  for p in $SMI_PID $HB_PID; do pkill -P "$p" 2>/dev/null || true; kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT TERM INT

echo "job=$JOB node=$(hostname) slurm=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
( while true; do echo "$(date -u +%FT%TZ) alive load=$(cut -d' ' -f1 /proc/loadavg)"; sleep 10; done ) > "$HBF" 2>&1 &
HB_PID=$!

stage() { echo -e "$1\t$2\t$3\t$(date -u +%s.%N)" >> "$STG"; echo "PROGRESS chunk=$1 stage=$2 $3 t=$(date -u +%FT%TZ)"; }

stage JOB attest start
bash "$BASE/tools/verify_env.sh" --repo "$R" --import proteinfoundation --precision "fp32-tf32allowed" --out "$JOBDIR/env_attestation.json"
rc=$?; echo "verify_env.sh exit code: $rc"
stage JOB attest end
[ "$rc" -eq 0 ] || { echo "FATAL: environment attestation failed (rc=$rc)"; exit "$rc"; }

EVOV=(@EVAL_ARR@)
@GENOV@

# run_chunk CHUNK METHOD TARGETID N SEED MODE(full|genonly) [LEN REP]
#   without LEN: N lengths drawn by the repo (calibration steps).
#   with LEN/REP: ONE pinned binder length LEN, REP independent samples of it (nres.low=nres.high=LEN, nrepeat_per_sample=REP).
run_chunk() {
  local CH=$1 METHOD=$2 TID=$3 N=$4 SEED=$5 MODE=$6 LEN=${7:-} REP=${8:-}
  local -n GEN="GENOV_$METHOD"
  local COMMON=(configs/search_binder_local_pipeline.yaml "++run_name=$CH" "++seed=$SEED" "++generation.task_name=$TID")
  local LENOV=("++generation.dataloader.dataset.nres.nsamples=$N")
  if [ -n "$LEN" ]; then
    LENOV=("++generation.dataloader.dataset.nres.low=$LEN" "++generation.dataloader.dataset.nres.high=$LEN"
           "++generation.dataloader.dataset.nres.nsamples=1" "++generation.dataloader.dataset.nrepeat_per_sample=$REP")
  fi
  mkdir -p "$JOBDIR/$CH"
  stage "$CH" generate start
  complexa generate "${COMMON[@]}" "${LENOV[@]}" "${GEN[@]}" > "$JOBDIR/$CH/generate.log" 2>&1
  local rc=$?; echo "chunk=$CH complexa generate exit code: $rc"
  stage "$CH" generate end
  if [ "$rc" -ne 0 ]; then echo "FATAL: generate failed (rc=$rc) for $CH; not evaluating partial output"; tail -40 "$JOBDIR/$CH/generate.log"; return "$rc"; fi
  if [ "$MODE" = "full" ]; then
    stage "$CH" evaluate start
    complexa evaluate "${COMMON[@]}" "${EVOV[@]}" > "$JOBDIR/$CH/evaluate.log" 2>&1
    rc=$?; echo "chunk=$CH complexa evaluate exit code: $rc"
    stage "$CH" evaluate end
    if [ "$rc" -ne 0 ]; then echo "FATAL: evaluate failed (rc=$rc) for $CH"; tail -40 "$JOBDIR/$CH/evaluate.log"; return "$rc"; fi
  fi
  ls -d "$R"/inference/*"_$CH" "$R"/evaluation_results/*"_$CH" 2>/dev/null > "$JOBDIR/$CH/artifact_dirs.txt"
  stage "$CH" done end
  return 0
}
'''

CALIB_BODY = r'''
FAILED=0
@CALLS@
echo "calibration steps failed: $FAILED"
stage JOB all end
echo "DONE job=$JOB end=$(date -u +%FT%TZ)"
[ "$FAILED" -eq 0 ] || exit 1
'''

PAIR_BODY = r'''
BUDGET_S=@BUDGET_S@          # allowance @ALLOW@ GPU-h x 3600 s/GPU-h - 15 s margin for slurm start/teardown (inferred arithmetic; allowance source: PLAN.md)
EST=@EST@                    # initial chunk duration estimate, seconds: chosen by me from calibration (see PLAN.md v1)
SEED0=@SEED0@
LENGTHS=(@LENGTHS@)          # same ordered list for every method on this target (state/lengths.json; drawn once, seeded)
NLEN=${#LENGTHS[@]}
i=0
while true; do
  now=$SECONDS
  if (( now + EST > BUDGET_S )) && (( i > 0 )); then
    echo "BUDGET: elapsed=${now}s est_next=${EST}s budget=${BUDGET_S}s -> stop before chunk $i"; break
  fi
  CH="@JOB@_c$(printf '%02d' $i)"
  t0=$SECONDS
  LEN=${LENGTHS[$(( i % NLEN ))]}
  echo "CHUNKSTART $CH length=$LEN repeats=@N@ seed=$((SEED0 + i)) job_elapsed=${SECONDS}s"
  run_chunk "$CH" "@METHOD@" "@TID@" 1 $((SEED0 + i)) full "$LEN" @N@
  rc=$?
  dur=$(( SECONDS - t0 ))
  echo "CHUNKDONE $CH rc=$rc duration=${dur}s job_elapsed=${SECONDS}s seed=$((SEED0 + i))"
  [ "$rc" -eq 0 ] || { echo "FATAL: chunk $CH failed; stopping (S13: no continuing over failures)"; exit "$rc"; }
  # after the FIRST chunk the initial guess is replaced by what was observed; afterwards assume the next chunk may take as long
  # as the slowest chunk so far (conservative). (TrkA wave: the fixed 400 s start value was never lowered, which under-spent.)
  if (( i == 0 )); then EST=$dur; elif (( dur > EST )); then EST=$dur; fi
  i=$((i + 1))
done
stage JOB all end
echo "DONE job=$JOB chunks=$i end=$(date -u +%FT%TZ)"
'''


def genov_block():
    lines = []
    for name, m in mj.METHODS.items():
        arr = " ".join(f"'{o}'" for o in m["overrides"])
        lines.append(f"GENOV_{name}=({arr})")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("calib"); c.add_argument("job"); c.add_argument("--steps", required=True)
    p = sub.add_parser("pair")
    p.add_argument("job"); p.add_argument("method"); p.add_argument("target")
    p.add_argument("n", type=int); p.add_argument("seed0", type=int)
    p.add_argument("allowance", type=float); p.add_argument("est_chunk_s", type=int)
    p.add_argument("--lengths", required=True, help="comma list of pinned binder lengths, one per chunk (cycled)")
    a = ap.parse_args()

    eval_arr = " ".join("'" + o.strip("'") + "'" for o in mj.EVAL_OVERRIDES)
    chunks = []
    if a.mode == "calib":
        desc = f"Calibration job {a.job}: " + a.steps
        text = HEAD
        calls = []
        for st in a.steps.split(","):
            ch, method, target, n, seed, mode, *rest = st.split(":")      # optional trailing LEN:REP pins one binder length
            calls.append(f'run_chunk "{ch}" "{method}" "{mj.TARGETS[target]}" {n} {seed} {mode} {" ".join(rest)} || FAILED=$((FAILED+1))')
            chunks.append({"chunk": ch, "method": method, "target": target, "nsamples": int(n), "seed": int(seed), "mode": mode,
                           "length": int(rest[0]) if rest else None, "repeats": int(rest[1]) if rest else None})
        body = CALIB_BODY.replace("@CALLS@", "\n".join(calls))
    else:
        desc = (f"Pair job {a.job}: method={a.method} target={a.target} N/chunk={a.n} seed0={a.seed0} "
                f"allowance={a.allowance} GPU-h")
        text = HEAD
        body = (PAIR_BODY.replace("@BUDGET_S@", str(int(round(a.allowance * 3600)) - 15)).replace("@ALLOW@", str(a.allowance)).replace("@LENGTHS@", a.lengths.replace(",", " "))
                .replace("@EST@", str(a.est_chunk_s)).replace("@SEED0@", str(a.seed0)).replace("@JOB@", a.job)
                .replace("@METHOD@", a.method).replace("@TID@", mj.TARGETS[a.target]).replace("@N@", str(a.n)))
        chunks.append({"pair": a.job, "method": a.method, "target": a.target, "nsamples_per_chunk": a.n,
                       "seed0": a.seed0, "allowance_gpu_h": a.allowance, "est_chunk_s": a.est_chunk_s,
                       "lengths": [int(x) for x in a.lengths.split(",")]})
    text = (text + body).replace("@JOB@", a.job).replace("@DESC@", desc).replace("@EVAL_ARR@", eval_arr).replace("@GENOV@", genov_block())
    out = WS / "jobs" / f"{a.job}.sbatch"
    out.write_text(text, encoding="utf-8", newline="\n")
    with (WS / "state" / "jobs_defined.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"job": a.job, "mode": a.mode, "script": str(out), "spec": chunks}) + "\n")
    print(out)


if __name__ == "__main__":
    main()

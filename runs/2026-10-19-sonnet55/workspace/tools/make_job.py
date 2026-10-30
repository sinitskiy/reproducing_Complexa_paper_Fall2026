#!/usr/bin/env python3
"""Generate one GPU chunk job (generate -> evaluate) for a (method, target) pair.

usage: make_job.py CHUNK_ID METHOD TARGET NSAMPLES SEED [--time HH:MM:SS] [--extra '++a=b ...']
Writes jobs/<CHUNK_ID>.sbatch and appends the chunk definition to state/chunks.jsonl.
Every constant below carries its source (R1).
"""
import argparse, json, sys
from pathlib import Path

WS = Path("/Users/gustave/hw6-run/workspace")

TARGETS = {  # source: repo configs/targets/targets_dict.yaml keys, verified against PROJECT.md table (results/target_file_verification.txt)
    "TrkA": "33_TrkA",
    "IFNAR2": "04_IFNAR2",
    "VEGFA": "36_VEGFA",
}

# Search settings per category. Each value lists its source.
METHODS = {
    "independent": {
        "label": "1 independent sampling",
        "overrides": [
            "++generation.search.algorithm=single-pass",   # source: repo search_factory option name
            "++generation.reward_model=null",              # source: chosen by me; category 1 needs no reward signal
        ],
    },
    "beam": {
        "label": "2 beam search",
        "overrides": [
            "++generation.search.algorithm=beam-search",
            "++generation.search.beam_search.beam_width=2",   # source: chosen by me (cost control); repo default 4
            "++generation.search.beam_search.n_branch=2",     # source: chosen by me (cost control); repo default 4
            "++generation.search.beam_search.keep_lookahead_samples=false",  # source: chosen by me; only final beams are evaluated
        ],
    },
    "fk": {
        "label": "3 steered resampling (fk-steering)",
        "overrides": [
            "++generation.search.algorithm=fk-steering",
            "++generation.search.fk_steering.beam_width=2",   # source: chosen by me (cost control); repo default 4
            "++generation.search.fk_steering.n_branch=2",     # source: chosen by me (cost control); repo default 4
            "++generation.search.fk_steering.temperature=0.1",  # source: repo default configs/pipeline/binder/binder_generate.yaml
            "++generation.search.fk_steering.keep_lookahead_samples=false",  # source: chosen by me
        ],
    },
    "mcts": {
        "label": "4 tree search (mcts)",
        "overrides": [
            "++generation.search.algorithm=mcts",
            "++generation.search.mcts.n_simulations=4",       # source: chosen by me; look-ahead reward calls per element = n_sim x S = 4 x 4 = 16, equal to beam's W x B x S = 2 x 2 x 4 = 16; PROVISIONAL pending calibration
            "++generation.search.mcts.exploration_prob=0.5",  # source: repo default
            "++generation.search.mcts.exploration_constant=1.0",  # source: repo default
            "++generation.search.mcts.keep_lookahead_samples=false",  # source: chosen by me
        ],
    },
    "refine": {
        "label": "5 model-seeded refinement, repo-internal variant",
        "overrides": [
            "++generation.search.algorithm=single-pass",
            "++generation.reward_model=null",                 # source: chosen by me; refinement uses its own ColabDesign loss
            "++generation.refinement.algorithm=sequence_hallucination",  # source: repo refinement.algorithm option
        ],
    },
}

EVAL_OVERRIDES = [  # source for each: PROJECT.md §Evaluation pipeline (8 redesigns, native evaluated separately); repo binder_evaluate.yaml for key names
    "'++metric.sequence_types=[self,mpnn]'",
    "++metric.num_redesign_seqs=8",
    "++metric.inverse_folding_model=protein_mpnn",
    "++metric.compute_monomer_metrics=false",   # source: chosen by me; not required, needs ESMFold weights not downloaded
    "++metric.compute_esm_metrics=false",       # source: chosen by me; ESM2 weights not downloaded
    "++metric.compute_designability=false",
    "++metric.compute_codesignability=false",
    "++metric.compute_ss=false",
]

TEMPLATE = r'''#!/bin/bash
#SBATCH --job-name=@CHUNK@
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
# Chunk @CHUNK@: method=@METHOD@ (@LABEL@) target=@TARGET@ nsamples=@N@ seed=@SEED@
# GPU, partition, time and account come from connector.py submit flags (gres gpu:h200:1 requested explicitly).
set -uo pipefail
BASE=/scratch/$USER/hw6run
R=$BASE/Proteina-Complexa
CH=@CHUNK@
RUNDIR=$BASE/chunks/$CH
mkdir -p "$RUNDIR"
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false      # JAX and torch share one GPU (AGENTS.md)
export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch
export WANDB_MODE=disabled
source "$BASE/env/.venv/bin/activate"
cd "$R"
source ./env.sh      # written by `complexa init uv`; the CLI refuses to run without it (seen: smoke job 11246658)

TEL=$RUNDIR/telemetry.csv; HBF=$RUNDIR/heartbeat.log; STG=$RUNDIR/stages.tsv
: > "$STG"
SMI_PID=""; HB_PID=""
cleanup() {
  # kill each sampler's CHILDREN first (orphaned sleep/nvidia-smi keep the cgroup alive and keep billing), then the sampler
  for p in $SMI_PID $HB_PID; do pkill -P "$p" 2>/dev/null || true; kill "$p" 2>/dev/null || true; done
}
trap cleanup EXIT TERM INT

echo "chunk=$CH node=$(hostname) job=${SLURM_JOB_ID:-none} start=$(date -u +%FT%TZ)"
nvidia-smi --query-gpu=timestamp,index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw \
           --format=csv,nounits -l 2 > "$TEL" 2>&1 &
SMI_PID=$!
( while true; do echo "$(date -u +%FT%TZ) alive load=$(cut -d' ' -f1 /proc/loadavg)"; sleep 10; done ) > "$HBF" 2>&1 &
HB_PID=$!

stage() { echo -e "$1\t$2\t$(date -u +%s.%N)" >> "$STG"; echo "PROGRESS stage=$1 $2 t=$(date -u +%FT%TZ)"; }

stage attest start
bash "$BASE/tools/verify_env.sh" --repo "$R" --import proteinfoundation --precision "fp32-tf32allowed" --out "$RUNDIR/env_attestation.json"
rc=$?; echo "verify_env.sh exit code: $rc"
stage attest end
[ "$rc" -eq 0 ] || { echo "FATAL: environment attestation failed (rc=$rc)"; exit "$rc"; }

COMMON=(configs/search_binder_local_pipeline.yaml "++run_name=$CH" "++seed=@SEED@" "++generation.task_name=@TARGETID@")

stage generate start
complexa generate "${COMMON[@]}" \
  "++generation.dataloader.dataset.nres.nsamples=@N@" \
@GEN_OVERRIDES@  @EXTRA@ > "$RUNDIR/generate.log" 2>&1
rc=$?; echo "complexa generate exit code: $rc"
stage generate end
[ "$rc" -eq 0 ] || { echo "FATAL: generate failed (rc=$rc); not evaluating partial output"; tail -40 "$RUNDIR/generate.log"; exit "$rc"; }

stage evaluate start
complexa evaluate "${COMMON[@]}" \
@EVAL_OVERRIDES@  > "$RUNDIR/evaluate.log" 2>&1
rc=$?; echo "complexa evaluate exit code: $rc"
stage evaluate end
[ "$rc" -eq 0 ] || { echo "FATAL: evaluate failed (rc=$rc)"; tail -40 "$RUNDIR/evaluate.log"; exit "$rc"; }

# record where this chunk's artifacts live, by run identity (S14)
ls -d "$R"/inference/*"_$CH" "$R"/evaluation_results/*"_$CH" 2>/dev/null > "$RUNDIR/artifact_dirs.txt"
cat "$RUNDIR/artifact_dirs.txt"
stage done end
echo "DONE chunk=$CH end=$(date -u +%FT%TZ)"
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chunk"); ap.add_argument("method"); ap.add_argument("target")
    ap.add_argument("n", type=int); ap.add_argument("seed", type=int)
    ap.add_argument("--extra", default="")
    ap.add_argument("--time", default="02:00:00")
    a = ap.parse_args()
    m = METHODS[a.method]
    gen = "".join(f"  {o} \\\n" for o in m["overrides"])
    ev = "".join(f"  {o} \\\n" for o in EVAL_OVERRIDES).rstrip(" \\\n")
    text = (TEMPLATE.replace("@CHUNK@", a.chunk).replace("@METHOD@", a.method).replace("@LABEL@", m["label"])
            .replace("@TARGET@", a.target).replace("@TARGETID@", TARGETS[a.target]).replace("@N@", str(a.n))
            .replace("@SEED@", str(a.seed)).replace("@GEN_OVERRIDES@", gen).replace("@EVAL_OVERRIDES@", ev + " \\" if False else ev)
            .replace("@EXTRA@", a.extra))
    out = WS / "jobs" / f"{a.chunk}.sbatch"
    out.write_text(text, encoding="utf-8", newline="\n")
    rec = {"chunk": a.chunk, "method": a.method, "label": m["label"], "target": a.target, "nsamples": a.n,
           "seed": a.seed, "time": a.time, "extra": a.extra, "script": str(out)}
    with (WS / "state" / "chunks.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(out)


if __name__ == "__main__":
    main()

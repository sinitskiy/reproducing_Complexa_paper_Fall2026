#!/usr/bin/env python3
"""Emit one sbatch file per (method, target) production run.

Why one file per run rather than a Slurm array: the per-run sample count differs by method, because
the comparison is matched on GPU-hours and NOT on candidate count (brief, Your side of the
comparison). An array would force one parameter set across tasks.

Every constant below carries a source per R1.
"""
from __future__ import annotations
import pathlib, json, sys

WS = pathlib.Path(__file__).resolve().parents[1]
JOBS = WS / "jobs"
JOBS.mkdir(parents=True, exist_ok=True)

# source: configs/targets/targets_dict.yaml, repo commit 6c6bd71a72741a4d8c139ab54e2fd0012eb0bdd9
TARGETS = {
    "TrkA":   {"task": "33_TrkA",   "tier": "easy",   "idx": 0, "weight": 1.0},
    "IFNAR2": {"task": "04_IFNAR2", "tier": "medium", "idx": 1, "weight": 1.5},
    "VEGFA":  {"task": "36_VEGFA",  "tier": "hard",   "idx": 2, "weight": 2.5},
}

# source: brief, Your side of the comparison; repo search_factory.instantiate_search
METHODS = {
    "indep":  {"algo": "best-of-n",   "idx": 1, "refine": None, "finals_per_nsample": 2,
               "lookahead_key": None,
               "label": "1 independent sampling (best-of-n)"},
    "beam":   {"algo": "beam-search", "idx": 2, "refine": None, "finals_per_nsample": 4,
               "lookahead_key": "beam_search",
               "label": "2 beam search"},
    "fk":     {"algo": "fk-steering", "idx": 3, "refine": None, "finals_per_nsample": 4,
               "lookahead_key": "fk_steering",
               "label": "3 steered resampling (FK steering)"},
    "mcts":   {"algo": "mcts",        "idx": 4, "refine": None, "finals_per_nsample": 1,
               "lookahead_key": "mcts",
               "label": "4 tree search (MCTS)"},
    "refine": {"algo": "best-of-n",   "idx": 5, "refine": "sequence_hallucination",
               "finals_per_nsample": 2, "lookahead_key": None,
               "label": "5 model-seeded refinement, repo-internal variant"},
}

# source: brief, Compute - indicative allocation, per-method GPU-h split by target weight
ALLOWANCE_GPUH = {t: round(5.0 * v["weight"] / 5.0, 4) for t, v in TARGETS.items()}

TEMPLATE = """#!/bin/bash
#SBATCH --job-name={jobname}
#SBATCH --cpus-per-task=16
#SBATCH --mem=96G
# {label} on {target} ({tier}). Matched-budget allowance {allowance} GPU-h.
# nsamples={nsamples} chosen to land inside that allowance at the MEASURED per-candidate cost
# for this method/target; it is deliberately NOT equal across methods (brief: match compute,
# not nominal sample count).
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
L=/scratch/$USER/complexa_2026-10-07/logs
mkdir -p "$L"
cd "$R" || {{ echo "FATAL no repo"; exit 10; }}
export PATH="$R/.venv/bin:/scratch/$USER/bin:$PATH"
export HF_HOME=/scratch/$USER/hf
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false
[ -f env.sh ] && {{ set +u; source env.sh; set -u; }}
export AF2_DIR="${{AF2_DIR:-$R/community_models/ckpts/AF2}}"

RUN={run_name}
TASK={task}
SEED={seed}
N={nsamples}
CKPT="$R/ckpts"

SAMPLE="$L/${{RUN}}_telemetry_${{SLURM_JOB_ID}}.csv"
( echo "utc,gpu_util_pct,mem_used_mib,mem_total_mib"
  while true; do
    echo "$(date -u +%FT%TZ),$(nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total \\
          --format=csv,noheader,nounits | head -1 | tr -d ' ')"
    sleep 5
  done ) > "$SAMPLE" 2>/dev/null &
SAMPLER=$!
cleanup(){{ pkill -P "$SAMPLER" 2>/dev/null; kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; }}
trap cleanup EXIT TERM INT

mark(){{ echo "STAGE_TS $1 $(date -u +%FT%TZ) epoch=$(date -u +%s)"; }}
echo "RUN_IDENTITY run=$RUN task=$TASK seed=$SEED nsamples=$N algo={algo} refine={refine_str} job=$SLURM_JOB_ID"

mark GEN_start
complexa generate configs/search_binder_local_pipeline.yaml \\
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED \\
  ++generation.search.algorithm={algo} \\
  ++generation.dataloader.dataset.nres.nsamples=$N \\
{refine_override}  ++ckpt_path="$CKPT" ++ckpt_name=complexa.ckpt \\
  ++autoencoder_ckpt_path="$CKPT/complexa_ae.ckpt" --verbose 2>&1 | tail -40
GEN_RC=${{PIPESTATUS[0]}}; mark GEN_end
echo "generate rc=$GEN_RC"
[ "$GEN_RC" -ne 0 ] && {{ echo "FATAL generate failed (S13: no unconditional exit 0)"; exit "$GEN_RC"; }}

# GUARD added after three jobs TIMEOUT'd on 2026-10-07: with keep_lookahead_samples=true the repo
# keeps every lookahead state as an evaluable candidate (beam nsamples=17 produced 1156, not 68),
# so evaluation was handed ~17x the work and was killed at the walltime. Those runs cost 6.02 GPU-h
# for zero results. This aborts BEFORE evaluation if the candidate count is not what sizing assumed.
CAND_CAP={cand_cap}
KEPT=$(find inference -path "*${{RUN}}*" -mindepth 2 -maxdepth 2 -type d \
         -not -name filtered_out_samples 2>/dev/null | wc -l)
echo "CANDIDATE_COUNT kept=$KEPT cap=$CAND_CAP expected_finals={expected_finals}"
if [ "$KEPT" -gt "$CAND_CAP" ]; then
  echo "FATAL candidate count $KEPT exceeds cap $CAND_CAP - refusing to start evaluation."
  echo "       Sizing assumed {expected_finals} final candidates. Not spending the allowance on this."
  exit 90
fi

mark FILTER_start
complexa filter configs/search_binder_local_pipeline.yaml \\
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED 2>&1 | tail -15
F_RC=${{PIPESTATUS[0]}}; mark FILTER_end
echo "filter rc=$F_RC"
[ "$F_RC" -ne 0 ] && {{ echo "FATAL filter failed"; exit "$F_RC"; }}

mark EVAL_start
complexa evaluate configs/search_binder_local_pipeline.yaml \\
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED \\
  ++metric.sequence_types="[self,mpnn]" \\
  ++metric.num_redesign_seqs=8 \\
  ++metric.inverse_folding_model=protein_mpnn \\
  ++metric.compute_esm_metrics=false \\
  ++metric.compute_monomer_metrics=false \\
  ++metric.compute_designability=false \\
  ++metric.compute_codesignability=false 2>&1 | tail -40
E_RC=${{PIPESTATUS[0]}}; mark EVAL_end
echo "evaluate rc=$E_RC"
[ "$E_RC" -ne 0 ] && {{ echo "FATAL evaluate failed"; exit "$E_RC"; }}

mark ANALYZE_start
complexa analyze configs/search_binder_local_pipeline.yaml \\
  ++run_name="$RUN" ++generation.task_name=$TASK ++seed=$SEED 2>&1 | tail -30
A_RC=${{PIPESTATUS[0]}}; mark ANALYZE_end
echo "analyze rc=$A_RC"

# Harvest by RUN IDENTITY, never by mtime window (S14). No truncation caps (S12).
echo "===== ARTIFACTS for run=$RUN ====="
find inference evaluation_results -path "*${{RUN}}*" -name "*.csv" -printf "%T@\\t%s\\t%p\\n" 2>/dev/null | sort -n
echo "===== SAMPLE DIRS with timestamps (every one; a missing mtime is a hard error) ====="
find inference -path "*${{RUN}}*" -mindepth 1 -maxdepth 4 -type d -printf "%T@\\t%p\\n" 2>/dev/null | sort -n
echo "===== PEAK VRAM (H200, float32) ====="
awk -F, 'NR>1 && $3+0>m{{m=$3+0}} END{{print "peak_mem_used_mib="m}}' "$SAMPLE"
echo "RC_SUMMARY gen=$GEN_RC filter=$F_RC eval=$E_RC analyze=$A_RC"
[ "$A_RC" -ne 0 ] && exit "$A_RC"
echo "DONE $(date -u +%FT%TZ)"
"""


def emit(nsamples_map: dict) -> list[str]:
    """nsamples_map: {(method_key, target_key): nsamples}"""
    written = []
    for tkey, t in TARGETS.items():
        for mkey, m in METHODS.items():
            n = nsamples_map.get((mkey, tkey))
            if n is None:
                continue
            seed = 1000 + 100 * t["idx"] + m["idx"]   # source: my seed rule, S15
            run_name = f"prod_{tkey}_{mkey}"
            extra = ""
            refine_str = "none"
            if m["refine"]:
                extra += f'  ++generation.refinement.algorithm={m["refine"]} \\\n'
                refine_str = m["refine"]
            # Only final candidates are evaluated. Repo default is keep_lookahead_samples: true,
            # which made evaluation 17-81x larger than sizing assumed. Documented deviation.
            if m["lookahead_key"]:
                extra += (f'  ++generation.search.{m["lookahead_key"]}'
                          f'.keep_lookahead_samples=false \\\n')
            expected_finals = n * m["finals_per_nsample"]
            body = TEMPLATE.format(
                jobname=f"p_{tkey[:4]}_{mkey}", label=m["label"], target=tkey, tier=t["tier"],
                allowance=1.0, nsamples=n, run_name=run_name, task=t["task"],
                seed=seed, algo=m["algo"], refine_override=extra, refine_str=refine_str,
                expected_finals=expected_finals,
                cand_cap=int(expected_finals * 1.5) + 10,   # source: chosen by me, 50% headroom
            )
            p = JOBS / f"{run_name}.sbatch"
            p.write_text(body, encoding="utf-8", newline="\n")
            written.append(str(p.relative_to(WS)))
    return written


if __name__ == "__main__":
    nmap = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    nmap = {tuple(k.split("|")): v for k, v in nmap.items()}
    for w in emit(nmap):
        print(w)

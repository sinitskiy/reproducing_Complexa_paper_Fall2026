#!/bin/bash
#SBATCH --job-name=tmmatrix
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/scratch/%u/complexa_week5/tmmatrix_%j.out
#
# Archives the pairwise TM-score matrix behind every published unique-success count.
# Closes open item 2 of analysis/Analysis_of_AI_results.md.
#
# No GPU. TM-align is a CPU structural alignment and the inputs are already on disk, so
# this costs nothing against the 30 GPU-hour ceiling. That is the whole reason it is worth
# doing now rather than queueing it behind section 1.
#
# Scale, counted before submitting rather than guessed: 22 + 4 + 29 + 5 passing sequences
# across the four categories that have any, so at most C(22,2)+C(4,2)+C(29,2)+C(5,2) = 653
# pairs. The other six categories have zero passing sequences and contribute no pairs.
#
# usage:  sbatch 50_tm_matrix.sbatch

set -uo pipefail
ROOT=/scratch/$USER/complexa_week5
OUT=$ROOT/analysis/tm_matrix
TMALIGN=$ROOT/shared/bin/TMalign

echo "=== ALY6980 / week8 / pairwise TM-score matrix archive ==="
echo "job=${SLURM_JOB_ID:-none} node=$(hostname) start=$(date -u +%FT%TZ)"
echo "tmalign=$TMALIGN"
[ -x "$TMALIGN" ] || { echo "FATAL: TM-align not executable at $TMALIGN"; exit 4; }

mkdir -p "$OUT"
python3 "$ROOT/analysis/archive_tm_matrix.py" \
    --scored  "$ROOT/scored" \
    --tmalign "$TMALIGN" \
    --out     "$OUT"
rc=$?

echo
echo "rc=$rc  end=$(date -u +%FT%TZ)"
ls -la "$OUT"
exit $rc

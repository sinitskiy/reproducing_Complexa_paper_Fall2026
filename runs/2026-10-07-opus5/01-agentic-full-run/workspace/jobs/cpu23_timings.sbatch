#!/bin/bash
#SBATCH --job-name=cpu23_timings
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
echo "run_dir|gen_csv|eval_csv"
for d in inference/*prod_*; do
  rd=$(basename "$d")
  g=$(tr '\n' ' ' < "$d/timing_0.csv" 2>/dev/null || echo "NONE")
  e=$(tr '\n' ' ' < "evaluation_results/$rd/timing_0.csv" 2>/dev/null || echo "NONE")
  echo "$rd|$g|$e"
done
echo "DONE"

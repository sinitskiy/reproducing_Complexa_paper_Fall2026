#!/bin/bash
#SBATCH --job-name=cpu10_evalcfg
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }

echo "===== 1. binder_evaluate.yaml (8 MPNN seqs? native seq? AF2 templating/initial guess?) ====="
cat configs/pipeline/binder/binder_evaluate.yaml

echo "===== 2. binder_analyze.yaml (success criteria + clustering) ====="
cat configs/pipeline/binder/binder_analyze.yaml

echo "===== 3. where do native vs MPNN categories come from? ('self' vs 'mpnn' in result names) ====="
grep -rn "res_self\|res_mpnn\|self_seq\|native_seq\|use_native\|_self_" --include=*.py src/proteinfoundation/evaluation/ src/proteinfoundation/result_analysis/ 2>/dev/null | head -25

echo "===== 4. ProteinMPNN num sequences knob ====="
grep -rniE "num_seq|n_seq|num_sequences|batch_copies|mpnn_sample|8" --include=*.yaml configs/pipeline/binder/ | head -25

echo "===== 5. clustering: method + threshold used for 'unique successes' ====="
grep -rniE "cluster|foldseek|tmscore|tm_score|dbscan|linkage" --include=*.py --include=*.yaml src/proteinfoundation/result_analysis/ configs/ 2>/dev/null | head -30

echo "===== 6. output artifacts: what CSV/JSON does evaluate/analyze write? ====="
grep -rniE "to_csv|\.csv|results_df|summary.*json" --include=*.py src/proteinfoundation/evaluation/ src/proteinfoundation/result_analysis/ 2>/dev/null | head -25

echo "===== 7. nsamples / how many candidates per run ====="
grep -rn "nsamples\|nrepeat_per_sample\|batch_size" --include=*.yaml configs/pipeline/ | head -20

echo "===== 8. model_sampling config (steps -> relates to step_checkpoints 0..400) ====="
cat configs/pipeline/model_sampling.yaml 2>/dev/null || find configs -name "model_sampling*" -exec cat {} \;
echo "DONE"

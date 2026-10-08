#!/bin/bash
#SBATCH --job-name=cpu14_foldcfg
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -uo pipefail
R=/scratch/$USER/complexa_2026-10-07/repo/Proteina-Complexa
cd "$R" || { echo "FATAL no repo"; exit 10; }
export PATH="$R/.venv/bin:$PATH"

echo "===== A. EVALUATION refold: templating / initial guess / recycles / models averaged ====="
grep -rnE "use_initial_guess|initial_guess|use_template|template|num_recycles|recycle|num_models|model_names|num_seeds" \
  --include=*.py src/proteinfoundation/evaluation/binder_eval*.py src/proteinfoundation/evaluation/utils.py 2>/dev/null | head -40

echo "===== B. the colabdesign folding wrapper used by evaluation ====="
grep -rln "mk_afdesign_model\|mk_af_model\|AfDesign\|clear_best" --include=*.py src/proteinfoundation/ | head -10
for f in $(grep -rln "mk_af_model\|mk_afdesign_model" --include=*.py src/proteinfoundation/utils/ src/proteinfoundation/evaluation/ 2>/dev/null | head -4); do
  echo "--- $f ---"
  grep -nE "mk_af|use_initial_guess|use_templates|num_recycles|num_models|protocol|use_multimer|model_names" "$f" | head -25
done

echo "===== C. the AF2 reward model config (in-loop), from source not just yaml ====="
grep -nE "use_initial_guess|use_templates|template|num_recycles|num_models|use_multimer|protocol|model_names|num_seeds" \
  src/proteinfoundation/rewards/alphafold2_reward.py | head -40

echo "===== D. how many AF2 models are averaged? (models_log was 0.0 in the rewards CSV) ====="
grep -rnE "models_log|num_models|model_num|recycles_log" --include=*.py src/proteinfoundation/rewards/ community_models/colabdesign/af/ 2>/dev/null | head -20

echo "===== E. ProteinMPNN invocation: is it really ProteinMPNN and does interface_cutoff apply? ====="
grep -rnE "protein_mpnn|soluble_mpnn|ProteinMPNN|inverse_folding_model|num_redesign_seqs|interface_cutoff" \
  --include=*.py src/proteinfoundation/evaluation/ | head -25
echo "DONE"

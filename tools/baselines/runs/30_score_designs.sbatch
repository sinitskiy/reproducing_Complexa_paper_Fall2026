#!/bin/bash
# Score a baseline's designs through the AF2 pipeline AGENTS.md step 2 specifies.
#
#   sbatch 30_score_designs.sbatch <target> <tool> [self|mpnn|both]
#   sbatch 30_score_designs.sbatch TrkA boltzdesign1 self
#
# What AGENTS.md asks for, in order:
#   1. 8 ProteinMPNN-redesigned binder sequences per candidate, and - for a model
#      that generates its own sequences - the native sequence as a SEPARATE category,
#      with both reported.
#   2. Fold with "an AlphaFold2-based predictor with target templating and
#      initial-guess initialization enabled" = dl_binder_design's af2_initial_guess.
#   3. Score ipAE, complex pLDDT, binder scRMSD.
#   4. Success only if all three pass ON THE SAME SEQUENCE.
#   5. Collapse near-duplicates structurally before counting.
#
# This script does 1-3 and writes a per-sequence table. Steps 4 and 5 are deliberately
# left to analysis/score_and_cluster.py, because the success rule and the clustering
# rule are both registered decisions (success.py, CLUSTERING_PREREGISTRATION.md) and
# should not be re-implemented inside a run script where they would quietly drift.
#
# THE ENVIRONMENT CARRIES A DEVIATION. pyrosetta comes from pyrosetta-installer rather
# than the licensed conda.graylab.jhu.edu channel the upstream yml names, and
# tensorflow from pip rather than conda-forge, whose tensorflow-base and
# libtensorflow_cc clobber each other at 2.21.0. See 09_install_af2_evaluator.sbatch.
# Any number produced here carries that sentence.
#
#SBATCH --job-name=score
#SBATCH --partition=gpu
#SBATCH --gres=gpu:h200:1
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
TARGET=${1:?usage: sbatch 30_score_designs.sbatch <target> <tool> [self|mpnn|both]}
TOOL=${2:?usage: sbatch 30_score_designs.sbatch <target> <tool> [self|mpnn|both]}
MODE=${3:-both}

ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
# Where the designs live. flatten_results.py stages short-pathed copies under
# push_staging for the repo push; the run itself writes the deep boltz tree under
# results. Prefer the staged copy when it is there, because its paths are short enough
# to survive any later round trip, and fall back to the real tree otherwise. The
# converter reads both, so this only picks which one.
RESULTS=$ROOT/results/$TARGET/$TOOL
if [ -n "$(ls -d "$ROOT/push_staging/$TARGET/$TOOL"/design_* 2>/dev/null)" ]; then
  RESULTS=$ROOT/push_staging/$TARGET/$TOOL
fi
SCORED=$RESULTS/scored
export PATH="$CONDA_ROOT/bin:$ROOT/shared/bin:$PATH"
mkdir -p "$SCORED"
echo "designs root: $RESULTS"

echo "=== scoring $TOOL / $TARGET  mode=$MODE ==="
echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} started=$(date -Is)"
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | sed 's/^/  /'
[ -d "$RESULTS/designs" ] || [ -n "$(ls -d "$RESULTS"/design_* 2>/dev/null)" ] \
  || { echo "FATAL: no designs under $RESULTS"; exit 10; }
[ -d "$CONDA_ROOT/envs/af2_binder_design" ] || { echo "FATAL: run 09_install_af2_evaluator.sbatch first"; exit 11; }

# TWO interpreters, deliberately. The evaluator env is a JAX env - upstream's
# af2_binder_design.yml lists jax, jaxlib, dm-haiku and tensorflow and no torch at all
# (verified: `import torch` fails in it). ProteinMPNN is a PyTorch model. Running the
# MPNN step with the evaluator's python is a ModuleNotFoundError waiting for a GPU
# allocation to happen on.
#
# boltz_design already has torch 2.11.0+cu128, which is the build 06_fix_torch_cu128
# pinned to match this cluster's 12.8 driver, so it is used for the MPNN stage.
# protein_mpnn_run.py from dauparas/ProteinMPNN needs only torch and numpy - it is not
# dl_binder_design's pyrosetta-dependent wrapper - so nothing else has to be built.
#
# The alternative is upstream's own include/proteinmpnn_fastrelax.yml, which declares
# pytorch=2.0 AND pyrosetta, and would mean a second licensed-channel install for a
# step that does not need it.
MPNN_PY=$CONDA_ROOT/envs/boltz_design/bin/python
AF2_PY=$CONDA_ROOT/envs/af2_binder_design/bin/python
[ -x "$MPNN_PY" ] || { echo "FATAL: $MPNN_PY missing - BoltzDesign1 env not built"; exit 12; }
"$MPNN_PY" -c "import torch" 2>/dev/null \
  || { echo "FATAL: no torch in $MPNN_PY; ProteinMPNN cannot run"; exit 13; }
echo "  mpnn python: $MPNN_PY (torch $("$MPNN_PY" -c 'import torch;print(torch.__version__)'))"
echo "  af2  python: $AF2_PY"

T0=$(date +%s)

# ---------------------------------------------- 1. normalise to binder-first PDB
#
# Step 2 passes --chain_list "B" to ProteinMPNN, meaning "hold B fixed, redesign the
# rest". That is only the intended experiment if B is the target. The generators do
# not agree on which chain is which:
#
#   BoltzDesign1  binder first   cif_to_pdb.py relabels while converting mmCIF
#   AlphaDesign   TARGET first   measured on result_0.pdb 2026-10-15:
#                                chain A = 101 res (TrkA), chain B = 85 res (binder)
#   BindCraft     unmeasured     normalize_pdb_chains.py decides from the sequence
#
# Getting this backwards does not raise. It redesigns the target, holds the binder
# fixed, and returns a complete set of sequences and metrics for the inverse question.
# So the binder is identified by matching the known target sequence, never by position.
echo "PROGRESS step=1/4 normalise to binder-first PDB"
case "$TOOL" in
  boltzdesign1)
    "$AF2_PY" \
      "$ROOT/scripts/analysis/cif_to_pdb.py" --batch "$RESULTS" 2>&1 | tail -20
    ;;
  *)
    # AlphaDesign writes to its own repo directory, not into results/ - its config
    # carries a relative out_path and the wrapper runs with cwd set to the repo.
    SRC=$RESULTS
    [ -n "$(ls "$SRC"/*.pdb 2>/dev/null)" ] \
      || SRC=$ROOT/alpha-design/alphadesign_runs/$TARGET
    TARGET_PDB=$("$AF2_PY" -c "
import json,sys
cfg='$ROOT/baselines/$TOOL/target_configs/$TARGET.json'
try: print(json.load(open(cfg))['pdb'])
except Exception: sys.exit(1)
" 2>/dev/null)
    [ -n "$TARGET_PDB" ] && [ -f "$TARGET_PDB" ] \
      || { echo "FATAL: cannot resolve the target pdb for $TOOL/$TARGET"; exit 22; }
    echo "  source: $SRC"
    "$AF2_PY" "$ROOT/scripts/analysis/normalize_pdb_chains.py" \
      --target "$TARGET_PDB" --batch "$SRC" --out "$RESULTS/pdb" 2>&1 | tail -20
    ;;
esac
[ -d "$RESULTS/pdb" ] || { echo "FATAL: conversion produced no pdb/"; exit 20; }
NPDB=$(ls "$RESULTS/pdb"/*.pdb 2>/dev/null | wc -l)
echo "  $NPDB complexes ready"
[ "$NPDB" -gt 0 ] || { echo "FATAL: no pdb files"; exit 21; }

# ------------------------------------------------- 2. ProteinMPNN, mpnn category
if [ "$MODE" = "mpnn" ] || [ "$MODE" = "both" ]; then
  echo "PROGRESS step=2/4 ProteinMPNN, 8 sequences per candidate"
  MPNN_OUT=$SCORED/mpnn
  mkdir -p "$MPNN_OUT"
  # Chain A is the binder and chain B the target - cif_to_pdb.py relabels them that
  # way on purpose. assign_fixed_chains fixes B so only the binder is redesigned,
  # which is what "redesigned binder sequences" means.
  "$MPNN_PY" \
    "$ROOT/ProteinMPNN/helper_scripts/parse_multiple_chains.py" \
    --input_path "$RESULTS/pdb" --output_path "$MPNN_OUT/parsed.jsonl" 2>&1 | tail -5
  "$MPNN_PY" \
    "$ROOT/ProteinMPNN/helper_scripts/assign_fixed_chains.py" \
    --input_path "$MPNN_OUT/parsed.jsonl" --output_path "$MPNN_OUT/fixed.jsonl" \
    --chain_list "B" 2>&1 | tail -5
  "$MPNN_PY" \
    "$ROOT/ProteinMPNN/protein_mpnn_run.py" \
    --jsonl_path "$MPNN_OUT/parsed.jsonl" --chain_id_jsonl "$MPNN_OUT/fixed.jsonl" \
    --out_folder "$MPNN_OUT" --num_seq_per_target 8 --sampling_temp "0.1" --seed 37 \
    --batch_size 1 2>&1 | tail -20
  echo "  mpnn rc=$? ; fasta files: $(find "$MPNN_OUT" -name '*.fa' -o -name '*.fasta' | wc -l)"
fi

# ------------------------------------------------ 3. AF2 with initial guess
echo "PROGRESS step=3/4 AF2 initial-guess fold  t=$(( $(date +%s) - T0 ))s"
AF2_OUT=$SCORED/af2
mkdir -p "$AF2_OUT"
# Flags verified against evaluation/af2_initial_guess_eval.py, which was written
# against the real predict.py: -recycle 3, and deliberately NOT -no_initial_guess,
# because AGENTS.md requires initial-guess enabled.
cd "$ROOT/dl_binder_design/af2_initial_guess" || exit 30
"$AF2_PY" predict.py \
  -pdbdir "$RESULTS/pdb" -outpdbdir "$AF2_OUT" -recycle 3 2>&1 | tail -40
AF2_RC=$?
echo "  predict.py rc=$AF2_RC  t=$(( $(date +%s) - T0 ))s"

# ------------------------------------------------------------- 4. collect
echo "PROGRESS step=4/4 collect"
echo "  files under $AF2_OUT: $(find "$AF2_OUT" -type f 2>/dev/null | wc -l)"
find "$AF2_OUT" -maxdepth 1 -type f \( -name "*.sc" -o -name "*.csv" -o -name "*.txt" \) \
  -exec sh -c 'echo "  --- $1"; head -3 "$1"' _ {} \; 2>/dev/null

{
  echo "target            $TARGET"
  echo "tool              $TOOL"
  echo "mode              $MODE"
  echo "complexes_scored  $NPDB"
  echo "af2_rc            $AF2_RC"
  echo "gpu               $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
  echo "driver            $(nvidia-smi --query-gpu=driver_version --format=csv,noheader | head -1)"
  echo "slurm_job_id      ${SLURM_JOB_ID:-none}"
  echo "elapsed_seconds   $(( $(date +%s) - T0 ))"
  echo "evaluator         dl_binder_design af2_initial_guess, -recycle 3, initial guess ON"
  echo "evaluator_commit  $(git -C "$ROOT/dl_binder_design" rev-parse HEAD 2>/dev/null)"
  echo "deviation         pyrosetta via pyrosetta-installer, not conda.graylab.jhu.edu;"
  echo "                  tensorflow via pip, not conda-forge (clobber at 2.21.0)"
} | tee "$SCORED/scoring_run.txt"

[ "$AF2_RC" -eq 0 ] || { echo "EXIT: AF2 failed"; exit 1; }
echo
echo "===== scored in $(( $(date +%s) - T0 ))s ====="
echo "Next: analysis/score_and_cluster.py applies the success rule and the registered"
echo "      TM-score 0.5 OR seq-identity 0.90 collapse. Do NOT report a raw count."

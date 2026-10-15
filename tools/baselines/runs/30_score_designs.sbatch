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
# 32G, not 64G. Measured 2026-10-15: all four h200 nodes had a free GPU but
#   d4052 AllocMem=458752/512000   53 GB free
#   d4053 AllocMem=446368/512000   65 GB free
#   d4054 AllocMem=511904/512000    0 GB free
# so a 64G request sat in PENDING behind memory, not behind GPUs, reported as
# "Nodes required for job are DOWN, DRAINED or reserved for jobs in higher priority
# partitions" - which reads like a cluster problem and is not one.
#
# 64G was padding, not a requirement. predict.py runs model_1_ptm with
# max_extra_msa=5 and max_msa_clusters=5 (predict.py:111-112) over one ~200-residue
# complex at a time, and ProteinMPNN is a small model. Host memory goes to the 373 MB
# parameter file plus JAX's allocator overhead.
#SBATCH --mem=32G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
TARGET=${1:?usage: sbatch 30_score_designs.sbatch <target> <tool> [self|mpnn|both]}
TOOL=${2:?usage: sbatch 30_score_designs.sbatch <target> <tool> [self|mpnn|both]}
MODE=${3:-both}

ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
# Score the REAL tree, always. Never push_staging.
#
# This used to prefer push_staging/$TARGET/$TOOL when it held design_* entries, on the
# grounds that its paths are short enough to survive a trip through Windows. Two things
# were wrong with that.
#
#   1. The staged copy is a SNAPSHOT, refreshed only when flatten_results.py is run by
#      hand. Measured 2026-10-15 while both generation jobs were still producing:
#        results/IFNAR2/boltzdesign1   11 designs     push_staging   6
#        results/VEGFA/boltzdesign1     8 designs     push_staging   5
#      Preferring the snapshot would have scored 6 of 11 and 5 of 8 and reported a
#      success count over the wrong denominator - with nothing erroring.
#   2. Path length is a Windows limit. Nothing here runs on Windows. The staging exists
#      for the repo push, which is a different job from scoring.
#
# Reading only results/ also means this script and flatten_results.py no longer touch a
# common directory in either direction.
RESULTS=$ROOT/results/$TARGET/$TOOL
# Scoring output goes in its OWN tree, never inside $RESULTS.
#
# $RESULTS used to be able to resolve to push_staging/$TARGET/$TOOL, which
# flatten_results.py owns and prunes, and scoring wrote into it. On 2026-10-15 an
# unconditional rmtree there destroyed TrkA's entire scoring output - 144 scorefile
# rows, 128 threaded structures, the clustering summary - and cost 45 minutes of GPU.
#
# Three separate things now have to fail before that can recur: flatten_results.py
# deletes only what it creates, $RESULTS no longer points at push_staging at all, and
# the output lives in a tree nothing else writes to. Any one of them would do; the
# first one alone depended on one script correctly predicting another's filenames.
SCORED=$ROOT/scored/$TARGET/$TOOL
PDBDIR=$SCORED/pdb
export PATH="$CONDA_ROOT/bin:$ROOT/shared/bin:$PATH"
mkdir -p "$SCORED"
echo "designs root: $RESULTS"

echo "=== scoring $TOOL / $TARGET  mode=$MODE ==="
echo "PROGRESS host=$(hostname -f) job=${SLURM_JOB_ID:-none} started=$(date -Is)"
nvidia-smi --query-gpu=name,driver_version --format=csv,noheader | sed 's/^/  /'
# The guard has to know every layout step 1 knows, or it rejects work step 1 could
# have done. It did exactly that on 2026-10-15: score_TrkA_ad exited 10 because
# results/TrkA/alphadesign holds no design_* entries - AlphaDesign writes into its
# own repo directory, which step 1 resolves and this check did not.
HAVE_DESIGNS=0
[ -d "$RESULTS/designs" ] && HAVE_DESIGNS=1
[ -n "$(ls -d "$RESULTS"/design_* 2>/dev/null)" ] && HAVE_DESIGNS=1
[ -n "$(ls "$RESULTS"/*.pdb 2>/dev/null)" ] && HAVE_DESIGNS=1
AD_DIR=$ROOT/alpha-design/alphadesign_runs/$TARGET
[ -n "$(ls "$AD_DIR"/result_*.pdb 2>/dev/null)" ] && HAVE_DESIGNS=1
[ "$HAVE_DESIGNS" -eq 1 ] || {
  echo "FATAL: no designs found for $TOOL/$TARGET. Looked in:"
  echo "  $RESULTS/designs/"
  echo "  $RESULTS/design_*"
  echo "  $RESULTS/*.pdb"
  echo "  $AD_DIR/result_*.pdb"
  exit 10; }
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

# Checked here rather than discovered in step 3. predict.py hardcodes model_1_ptm and
# alphafold/model/data.py:36 opens <model_weights>/params/params_<name>.npz, so a
# missing file costs a GPU allocation plus the whole ProteinMPNN stage before anything
# complains. See the note in 05_install_scoring_stack.sbatch.
AF2_W=$ROOT/dl_binder_design/af2_initial_guess/model_weights/params/params_model_1_ptm.npz
[ -r "$AF2_W" ] \
  || { echo "FATAL: $AF2_W missing or unreadable."
       echo "       mkdir -p \$(dirname \$AF2_W) && ln -s $ROOT/shared/af2_params/params_*.npz \$(dirname \$AF2_W)/"
       exit 14; }
echo "  af2 weights: $(stat -Lc %s "$AF2_W") bytes"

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
      "$ROOT/scripts/analysis/cif_to_pdb.py" --batch "$RESULTS" --out-dir "$PDBDIR" 2>&1 | tail -20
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
      --target "$TARGET_PDB" --batch "$SRC" --out "$PDBDIR" 2>&1 | tail -20
    ;;
esac
[ -d "$PDBDIR" ] || { echo "FATAL: conversion produced no pdb/"; exit 20; }
NPDB=$(ls "$PDBDIR"/*.pdb 2>/dev/null | wc -l)
echo "  $NPDB complexes ready"
[ "$NPDB" -gt 0 ] || { echo "FATAL: no pdb files"; exit 21; }

# ------------------------------------------------- 2. ProteinMPNN, mpnn category
#
# REWRITTEN 2026-10-15. The first version called ProteinMPNN directly and produced
# FASTA files, which is a dead end: predict.py takes -pdbdir or -silent and reads each
# sequence OUT OF the structure it folds (predict.py:44-45). A FASTA on disk is never
# seen by it, so that version scored the native sequences and silently reported
# mode=both. AGENTS.md step 1 asks for the eight redesigned sequences AND the native
# one as a separate category, with both reported - one of the two was missing.
#
# dl_binder_design already solves this. mpnn_fr/dl_interface_design.py runs ProteinMPNN
# and THREADS each sequence back onto the backbone, writing structures that predict.py
# can then fold. Using it also means the MPNN stage is upstream's, not a reimplementation
# of upstream's.
#
# It runs in boltz_design's env rather than the evaluator's: it needs torch AND
# pyrosetta together, and only that env has both (torch 2.11.0+cu128, numpy 1.26.3,
# pyrosetta 2026.39+release.49e05e797c). PYTHONPATH carries $ROOT because
# util_protein_mpnn.py does `from ProteinMPNN.protein_mpnn_utils import ...`, expecting
# ProteinMPNN nested inside dl_binder_design; ours is a separate clone pinned at
# 8907e667, so the package is resolved from $ROOT as a namespace package instead.
# Verified: ProteinMPNN.protein_mpnn_utils, util_protein_mpnn and silent_tools all import.
#
# -relax_cycles 0 on purpose. The script is "mpnn_fr" - MPNN plus FastRelax - and one
# relax cycle is its default. AGENTS.md asks for redesigned SEQUENCES and says nothing
# about relaxing the backbone afterwards, and a relaxed backbone is a different
# structure from the one the generator produced, which is the thing being measured.
#
# -temperature 0.1 rather than upstream's 1e-6 default. At 1e-6 ProteinMPNN is
# effectively argmax and eight samples collapse to near-identical sequences, which
# makes "eight sequences per candidate" eight copies of one. 0.1 is the value the
# first version used and what ProteinMPNN's own README suggests for diversity.
if [ "$MODE" = "mpnn" ] || [ "$MODE" = "both" ]; then
  echo "PROGRESS step=2/4 ProteinMPNN + thread onto the backbone, 8 seqs per candidate"
  MPNN_OUT=$SCORED/mpnn_threaded
  mkdir -p "$MPNN_OUT"
  MPNN_WEIGHTS=$ROOT/ProteinMPNN/vanilla_model_weights/v_48_020.pt
  [ -r "$MPNN_WEIGHTS" ] \
    || { echo "FATAL: $MPNN_WEIGHTS missing"; exit 15; }

  # Chain A is the binder; cif_to_pdb.py and normalize_pdb_chains.py both guarantee
  # that, and everything after A is target - one chain for TrkA and IFNAR2, two for
  # VEGFA's homodimer. dl_interface_design.py keys the binder off chain order the same
  # way predict.py does, so no fixed-chain file is needed here.
  #
  # That is only true because install/18 is applied. Upstream designs chains[:-1] and
  # holds chains[-1], which is "the binder" on a two-chain complex and "the binder plus
  # one copy of the target" on a three-chain one - without erroring. See Findings 5 and
  # 9 for what gets this wrong in each direction.
  # Run it from a PRIVATE working directory, not from mpnn_fr.
  #
  # dl_interface_design.py's sequence_optimize does this, at line 193:
  #
  #     pdbfile = 'temp.pdb'
  #     sample_feats.pose.dump_pdb(pdbfile)
  #     feature_dict = mpnn_util.generate_seqopt_features(pdbfile, ...)
  #     os.remove(pdbfile)
  #
  # A hardcoded relative filename, written and deleted once per structure. Fine for
  # one process; two scoring jobs started from the same directory would overwrite and
  # delete each other's temp.pdb mid-read, and ProteinMPNN would be fed the wrong
  # backbone with nothing in any log to say so. The TrkA boltzdesign1 and alphadesign
  # runs happened not to overlap (step 2 ran 04:10-04:13 and 04:26-04:31), but that
  # was luck, and more scoring jobs are coming.
  #
  # The script is invoked by absolute path and mpnn_fr is on PYTHONPATH instead of
  # being the cwd, which is what made `.` sufficient before.
  MPNN_WORK=$(mktemp -d "${TMPDIR:-/tmp}/mpnn_${TARGET}_${TOOL}_XXXXXX")
  echo "  private workdir: $MPNN_WORK"
  ( cd "$MPNN_WORK" \
    && PYTHONPATH="$ROOT:$ROOT/dl_binder_design/include:$ROOT/dl_binder_design/mpnn_fr" \
       "$MPNN_PY" "$ROOT/dl_binder_design/mpnn_fr/dl_interface_design.py" \
         -pdbdir "$PDBDIR" -outpdbdir "$MPNN_OUT" \
         -seqs_per_struct 8 -relax_cycles 0 -temperature 0.1 \
         -checkpoint_path "$MPNN_WEIGHTS" \
         -checkpoint_name "$SCORED/mpnn.check.point" ) > "$SCORED/mpnn.log" 2>&1
  MPNN_RC=$?
  rmdir "$MPNN_WORK" 2>/dev/null
  # The full log is kept on disk rather than tailed into the job output. Truncating it
  # to 25 lines is how the result_17 / result_42 anomaly below became undiagnosable:
  # the "ProteinMPNN generated N sequences" line for those two was cut off.
  echo "  dl_interface_design rc=$MPNN_RC, full log: $SCORED/mpnn.log"
  grep -cE "generated 8 sequences" "$SCORED/mpnn.log" 2>/dev/null \
    | sed 's/^/    structures that got all 8: /'
  grep -E "generated [0-7] sequences" "$SCORED/mpnn.log" 2>/dev/null \
    | sed 's/^/    SHORT: /' | head -10
  grep -iE "traceback|error|exception" "$SCORED/mpnn.log" 2>/dev/null \
    | sed 's/^/    /' | head -5
  tail -4 "$SCORED/mpnn.log" 2>/dev/null | sed 's/^/    /' 
  NTHREAD=$(ls "$MPNN_OUT"/*.pdb 2>/dev/null | wc -l)
  echo "  threaded structures: $NTHREAD  (expect ${NPDB} x 8 = $(( NPDB * 8 )))"
  # Name the short ones rather than only reporting a total that is off. On the
  # alphadesign TrkA run this was 370 of 384, with result_17 and result_42 producing
  # one sequence each and nothing in the truncated log to say why. A total alone
  # invites rounding it off as "close enough"; a list of which ones does not.
  if [ "$NTHREAD" -ne "$(( NPDB * 8 ))" ]; then
    echo "  SHORT BY $(( NPDB * 8 - NTHREAD )). Structures without 8 threaded sequences:"
    for f in "$PDBDIR"/*.pdb; do
      b=$(basename "$f" .pdb)
      c=$(ls "$MPNN_OUT/${b}_dldesign_"*.pdb 2>/dev/null | wc -l)
      [ "$c" -ne 8 ] && echo "    $b: $c"
    done
    echo "  This under-samples those candidates. It is not fatal and it is not hidden:"
    echo "  the per-sequence table will simply carry fewer rows for them."
  fi
  [ "$NTHREAD" -gt 0 ] \
    || { echo "FATAL: dl_interface_design.py produced no structures"; exit 24; }
fi

# ------------------------------------------------ 3. AF2 with initial guess
#
# Two folds, two scorefiles, because AGENTS.md step 1 wants the native sequence kept
# as a SEPARATE category from the eight redesigned ones, with both reported. Merging
# them into one table would make the two indistinguishable at analysis time.
#
# Flags verified against evaluation/af2_initial_guess_eval.py, which was written
# against the real predict.py: -recycle 3, and deliberately NOT -no_initial_guess,
# because AGENTS.md requires initial-guess initialization enabled.
echo "PROGRESS step=3/4 AF2 initial-guess fold  t=$(( $(date +%s) - T0 ))s"
cd "$ROOT/dl_binder_design/af2_initial_guess" || exit 30
AF2_RC=0

fold_dir () {
  local label=$1 indir=$2
  local outdir=$SCORED/af2_$label
  local n
  n=$(ls "$indir"/*.pdb 2>/dev/null | wc -l)
  if [ "$n" -eq 0 ]; then
    echo "  [$label] no structures in $indir, skipping"
    return 0
  fi
  mkdir -p "$outdir"
  echo "  [$label] folding $n structures -> $outdir"
  "$AF2_PY" predict.py \
    -pdbdir "$indir" -outpdbdir "$outdir" -recycle 3 \
    -scorefilename "$outdir/out.sc" \
    -checkpoint_name "$outdir/check.point" 2>&1 | tail -25
  local rc=${PIPESTATUS[0]}
  echo "  [$label] predict.py rc=$rc  t=$(( $(date +%s) - T0 ))s"
  [ "$rc" -eq 0 ] || AF2_RC=$rc
  if [ -f "$outdir/out.sc" ]; then
    echo "  [$label] scorefile rows: $(( $(wc -l < "$outdir/out.sc") - 1 ))"
  else
    echo "  [$label] NO SCOREFILE WRITTEN"
    AF2_RC=1
  fi
}

# The native category: fold the generator's own structures as they came out.
if [ "$MODE" = "self" ] || [ "$MODE" = "both" ]; then
  fold_dir self "$PDBDIR"
fi
# The redesigned category: fold the backbones carrying ProteinMPNN's sequences.
if [ "$MODE" = "mpnn" ] || [ "$MODE" = "both" ]; then
  fold_dir mpnn "$SCORED/mpnn_threaded"
fi

# ------------------------------------------------------------- 4. collect
echo "PROGRESS step=4/4 collect"
for L in self mpnn; do
  SC=$SCORED/af2_$L/out.sc
  if [ -f "$SC" ]; then
    echo "  --- af2_$L/out.sc  ($(( $(wc -l < "$SC") - 1 )) rows)"
    head -2 "$SC" | cut -c1-160 | sed 's/^/      /'
  else
    echo "  --- af2_$L/out.sc  absent"
  fi
done

{
  echo "target            $TARGET"
  echo "tool              $TOOL"
  echo "mode              $MODE"
  echo "complexes_scored  $NPDB"
  echo "rows_self         $([ -f "$SCORED/af2_self/out.sc" ] && echo $(( $(wc -l < "$SCORED/af2_self/out.sc") - 1 )) || echo 0)"
  echo "rows_mpnn         $([ -f "$SCORED/af2_mpnn/out.sc" ] && echo $(( $(wc -l < "$SCORED/af2_mpnn/out.sc") - 1 )) || echo 0)"
  echo "mpnn_seqs_per     8"
  echo "mpnn_temperature  0.1"
  echo "mpnn_relax_cycles 0"
  echo "mpnn_weights      ProteinMPNN v_48_020.pt @ 8907e667"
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
echo "Two scorefiles, deliberately separate - AGENTS.md step 1 keeps the native sequence"
echo "as its own category alongside the eight redesigned ones, and both get reported:"
echo "  $SCORED/af2_self/out.sc   the generator's own sequences"
echo "  $SCORED/af2_mpnn/out.sc   ProteinMPNN's, threaded onto the same backbones"
echo
echo "Next: analysis/score_and_cluster.py applies the success rule and the registered"
echo "      TM-score 0.5 OR seq-identity 0.90 collapse, PER CATEGORY. Do NOT report a"
echo "      raw count, and do not pool the two categories into one number."

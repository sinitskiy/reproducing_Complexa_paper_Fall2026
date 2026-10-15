#!/bin/bash
# Step 5: the scoring stack. Without this, §1 produces designs that cannot be turned
# into comparable numbers.
#
# Found missing on 2026-10-14 by reading what the week-3 evaluation wrappers actually
# call. Neither repository appears in subtasks5.md, in the baseline READMEs, or in any
# install step anyone has written:
#
#   evaluation/af2_initial_guess_eval.py  ->  nrbennet/dl_binder_design
#       af2_initial_guess/predict.py, which IS the "AlphaFold2-based predictor with
#       target templating and initial-guess initialization" AGENTS.md step 2 requires.
#
#   evaluation/mpnn_redesign.py           ->  dauparas/ProteinMPNN  @ 8907e667
#       for step 1's eight redesigned binder sequences per candidate.
#
# The AF2 parameters are already in place: 00_bootstrap's shared download includes all
# five params_model_*_multimer_v3.npz, which is what AF2-multimer needs.
#
# This step is still environment build, so §2.2 excludes it from the compute budget.
#
#SBATCH --job-name=bl05_scoring
#SBATCH --partition=short
#SBATCH --time=06:00:00
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.out

set -uo pipefail
START=$(date +%s)
ROOT=/scratch/$USER/complexa_week5
CONDA_ROOT=$ROOT/miniconda3
export PATH="$CONDA_ROOT/bin:$PATH"
export TMPDIR=$ROOT/tmp PIP_CACHE_DIR=$ROOT/pip
mkdir -p "$TMPDIR" "$PIP_CACHE_DIR"

echo "PROGRESS step=1/5 host=$(hostname -f) started=$(date -Is)"
[ -x "$CONDA_ROOT/bin/conda" ] || { echo "FATAL: run 00_bootstrap.sbatch first"; exit 10; }
[ -s "$ROOT/shared/af2_params/params_model_1_multimer_v3.npz" ] \
  || { echo "FATAL: AF2 multimer parameters missing from shared/af2_params"; exit 11; }

clone_at() {
  local url=$1 dir=$2 commit=$3
  if [ ! -d "$ROOT/$dir/.git" ]; then
    git clone --quiet "$url" "$ROOT/$dir" || { echo "FATAL: clone $dir failed"; return 1; }
  fi
  git -C "$ROOT/$dir" fetch --quiet --all
  if [ "$commit" != "HEAD" ]; then
    git -C "$ROOT/$dir" checkout --quiet "$commit" \
      || { echo "FATAL: $dir has no commit $commit"; return 1; }
  fi
  echo "  $dir at $(git -C "$ROOT/$dir" rev-parse HEAD)"
}

echo "PROGRESS step=2/5 clone ProteinMPNN  t=$(( $(date +%s) - START ))s"
# Pin from mpnn_redesign.py's own docstring: "verified: latest release v1.0.1,
# commit 8907e667". Weights ship in the repo, so no separate download.
clone_at https://github.com/dauparas/ProteinMPNN.git ProteinMPNN 8907e667 || exit 20
for w in vanilla_model_weights ca_model_weights soluble_model_weights; do
  n=$(ls "$ROOT/ProteinMPNN/$w" 2>/dev/null | wc -l)
  printf "    %-24s %s files\n" "$w" "$n"
done

echo "PROGRESS step=3/5 clone dl_binder_design  t=$(( $(date +%s) - START ))s"
# PINNED 2026-10-15. The first run of this script took the default branch tip and
# recorded cafa3853 (authored 2024-01-10), which is still that tip - upstream has not
# committed since. Pinning it therefore changes nothing about what gets installed and
# everything about whether the next person gets the same evaluator.
#
# This is the one component every arm is compared through, so section 1 of
# EVALUATION_PROTOCOL.md - each arm declares its predictors in writing before runs
# begin - binds hardest here. A baseline scored against a different evaluator commit
# is not comparable to one scored against this commit, and nothing in the numbers
# would show it.
DL_BINDER_DESIGN_COMMIT=cafa3853
clone_at https://github.com/nrbennet/dl_binder_design.git dl_binder_design \
    "$DL_BINDER_DESIGN_COMMIT" || exit 21
ACTUAL=$(git -C "$ROOT/dl_binder_design" rev-parse --short=8 HEAD)
[ "$ACTUAL" = "$DL_BINDER_DESIGN_COMMIT" ] \
  || { echo "FATAL: evaluator is at $ACTUAL, expected $DL_BINDER_DESIGN_COMMIT"; exit 22; }
echo "  evaluator pinned at $ACTUAL ($(git -C "$ROOT/dl_binder_design" log -1 --format=%cI))"

echo "PROGRESS step=4/5 AF2 environment for the evaluator  t=$(( $(date +%s) - START ))s"
ENV_YML=$ROOT/dl_binder_design/include/af2_binder_design.yml
[ -f "$ENV_YML" ] || { echo "FATAL: $ENV_YML missing - upstream layout changed"; exit 30; }
grep -nE "^name:|^ *- python|cuda|jax" "$ENV_YML" | head -8 | sed 's/^/    /'
if conda env list | grep -qE "^af2_binder_design\s"; then
  echo "  env already exists, reusing"
else
  conda env create -f "$ENV_YML" 2>&1 | tail -20
  RC=${PIPESTATUS[0]}
  echo "  conda env create rc=$RC"
  [ "$RC" -eq 0 ] || { echo "FATAL: AF2 evaluator environment build failed"; exit 31; }
fi

# dl_binder_design expects the AF2 weights under af2_initial_guess/model_weights, and
# it is fussier than that sounds. Read off the source rather than guessed:
#
#   predict.py:101   self.model_name = "model_1_ptm"
#   predict.py:114   params_dir = <af2_initial_guess>/model_weights
#   alphafold/model/data.py:36
#                    path = os.path.join(data_dir, 'params', f'params_{model_name}.npz')
#
# So the file it opens is
#   af2_initial_guess/model_weights/params/params_model_1_ptm.npz
# - note the EXTRA 'params' directory inside model_weights, and note that it is the
# monomer ptm model, not a multimer one. The initial-guess trick runs the monomer
# model over a concatenated complex.
#
# This step never ran on 2026-10-14 because the environment build above failed first,
# and the omission would not have surfaced until step 3 of 30_score_designs.sbatch, on
# a GPU node, after ProteinMPNN had already done its work. 30 now checks for the file
# up front for that reason.
# Symlink rather than copy: one 5.3 GB set, shared with the generators.
WEIGHTS_DIR=$ROOT/dl_binder_design/af2_initial_guess/model_weights
if [ -e "$WEIGHTS_DIR" ] && [ ! -L "$WEIGHTS_DIR" ]; then
  echo "  $WEIGHTS_DIR exists and is not a symlink; leaving it alone"
else
  ln -sfn "$ROOT/shared" "$WEIGHTS_DIR"
  echo "  $WEIGHTS_DIR -> $ROOT/shared  (expects params/ inside; check upstream layout)"
fi

echo "PROGRESS step=5/5 verify  t=$(( $(date +%s) - START ))s"
python3 - <<PY
import pathlib, sys
root = pathlib.Path("$ROOT")
checks = {
    "ProteinMPNN/protein_mpnn_run.py": root / "ProteinMPNN/protein_mpnn_run.py",
    "ProteinMPNN helper_scripts":      root / "ProteinMPNN/helper_scripts",
    "dl_binder_design predict.py":     root / "dl_binder_design/af2_initial_guess/predict.py",
    "AF2 multimer params":             root / "shared/af2_params/params_model_1_multimer_v3.npz",
    "week-3 evaluation wrappers":      root / "evaluation/af2_initial_guess_eval.py",
}
ok = True
for label, path in checks.items():
    present = path.exists()
    ok &= present
    print(f"  {label:<34} {'present' if present else 'MISSING'}")
sys.exit(0 if ok else 1)
PY
[ $? -eq 0 ] || { echo "FATAL: scoring stack incomplete"; exit 40; }

echo
echo "===== scoring stack installed in $(( $(date +%s) - START ))s ====="
echo
echo "Evaluator provenance, to be carried into the brief:"
echo "  nrbennet/dl_binder_design  $DL_BINDER_DESIGN_COMMIT"
echo "  dauparas/ProteinMPNN       8907e667"
echo "  Both pinned. Any baseline scored through a different commit of either is not"
echo "  comparable to these numbers, and the numbers themselves would not show it."

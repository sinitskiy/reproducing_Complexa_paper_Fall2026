#!/bin/bash
# Phase 2: BoltzDesign1 and AlphaDesign runs, submitted once the BindCraft runs clear.
#
# Held back rather than chained onto phase 1 because QOS gpu allows 8 queued jobs per
# user (MaxSubmitJobsPU=8, measured on Explorer 2026-10-14) and phase 1 already holds
# four GPU slots.
#
# BoltzDesign1 needs its MSA cached first - 10_precompute_msa.sbatch explains why a
# GPU node is the wrong place to discover the cache is missing.
set -uo pipefail
R=/scratch/$USER/complexa_week5
cd "$R/logs" || exit 1

echo "queued GPU jobs right now: $(squeue -u "$USER" -h -p gpu | wc -l) (ceiling 8)"
echo

for T in TrkA IFNAR2 VEGFA; do
  M=$(sbatch --parsable --job-name="msa_$T" "$R/scripts/runs/10_precompute_msa.sbatch" "$T")
  echo "msa $T              $M  (short, CPU)"
  B=$(sbatch --parsable --dependency=afterok:"$M" --job-name="bd_$T" \
      "$R/scripts/runs/20_run_baseline.sbatch" boltzdesign1 "$T")
  echo "  boltzdesign1 $T   $B  (afterok $M)"
done
echo

# AlphaDesign: TrkA and IFNAR2 only.
#
# VEGFA is deliberately NOT submitted. Verified against the coordinates of
# 1bj1_cropped.pdb on 2026-10-14: residues 81, 83 and 91 each exist in BOTH chain V
# and chain W. BindCraft carries the chain inside the hotspot string itself
# (W81,W83,W91) and BoltzDesign1 carries it in a separate constraint_target field
# (W), so both are unambiguous. AlphaDesign's target_index is a bare "81:83:91" with
# no chain field anywhere in its config or its wrapper, so the run would target an
# unknown epitope - possibly the wrong monomer of the VEGFA homodimer.
#
# Running it anyway would produce a number nobody can interpret, which is worse than
# not having one. "AlphaDesign cannot be run on VEGFA as specified" is an honest
# result; a design count against an unknown epitope is not.
for T in TrkA IFNAR2; do
  A=$(sbatch --parsable --job-name="ad_$T" \
      "$R/scripts/runs/20_run_baseline.sbatch" alphadesign "$T")
  echo "alphadesign $T      $A"
done
echo "alphadesign VEGFA    SKIPPED - hotspots ambiguous across chains V/W, see above"
echo

squeue -u "$USER" -o "%.10i %.16j %.9P %.2t %.10M %E"

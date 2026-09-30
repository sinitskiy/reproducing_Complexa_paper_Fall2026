#!/usr/bin/env python3
"""
Compute-budget model for the REAL 19-target x 5-search-category x
3-baseline experiment AGENTS.md specifies. This is arithmetic over
explicitly-labelled inputs (measured / cited / estimated - each tagged),
not a result. Every number below is printed with its provenance tag so a
reader can tell which numbers are load-bearing measurements and which are
estimates that should be replaced before real compute is spent.

Provenance tags used:
  MEASURED   - measured by a named source, on named hardware, this session
               did not re-measure it (no CUDA device available here - see
               results/environment_audit.json).
  ESTIMATED  - order-of-magnitude estimate from published typical figures
               for this class of computation; not measured by anyone in
               this repo.
  ASSUMED    - a modelling choice this script makes explicit (e.g. a
               hardware-scaling factor) so it is visible and overridable,
               not baked in silently.
"""
from __future__ import annotations

from dataclasses import dataclass

N_TARGETS = 19
N_SEARCH_CATEGORIES = 5          # independent sampling, beam, steered resampling, tree search, model-seeded refinement
N_BASELINES = 3                  # BindCraft, BoltzDesign1, AlphaDesign
N_ARMS = N_SEARCH_CATEGORIES + N_BASELINES
N_SEEDS = 3                      # replicates per (arm, target) - a modelling choice (ASSUMED), matching
                                  # EVALUATION_PROTOCOL.md's point that a single run per cell supports no claim;
                                  # 3 is a minimum, not a recommendation of adequacy.
BUDGET_CHECKPOINT_FRACTIONS = [1/16, 1/8, 1/4, 1/2, 1.0]  # ASSUMED - standard geometric checkpointing,
                                                            # so the compute-vs-success curve has 5 points per cell.

# ---------------------------------------------------------------------------
# Per-operation wall-clock costs
# ---------------------------------------------------------------------------

# MEASURED: 106.5 s/sample, generation-only (no search, no reward model), for
# Proteina-Complexa "search.algorithm=single-pass", on a 154-206-residue
# TrkA complex, on an NVIDIA RTX 4060 Laptop GPU (8 GB) under WSL2. This
# figure was measured by a *different* session on a *different* physical
# machine than this one (this Mac has no CUDA device at all - verified) and
# is reproduced here from that session's committed artifacts
# (runs/2026-09-28-opus5/02-local-execution/NOTES.md and
# output/timing_0.csv in the same directory of the parent repo this
# scratchpad was spawned from), not re-measured by this session.
T_GENERATE_SAMPLE_RTX4060_S = 106.5

# ASSUMED hardware-scaling factor, RTX 4060 Laptop (mobile, ~8 GB, shared
# thermal/power envelope) -> A100 80GB (the class of GPU a real multi-arm,
# multi-target run would actually be pinned to, per
# EVALUATION_PROTOCOL.md's hardware-discipline section). A100 vs a mobile
# 4060 is commonly quoted in the 4-8x range for transformer inference
# throughput; 5x is a middle-of-range, round assumption, not a benchmark
# this session ran. Flagged ASSUMED, not MEASURED or ESTIMATED-from-a-cited-
# benchmark, precisely so nobody downstream mistakes it for either.
A100_VS_RTX4060_SPEEDUP_ASSUMED = 5.0
T_GENERATE_SAMPLE_A100_S = T_GENERATE_SAMPLE_RTX4060_S / A100_VS_RTX4060_SPEEDUP_ASSUMED

# ESTIMATED: AF2-Multimer-class fold with target templating + initial-guess
# initialization enabled, on complexes in the ~100-450 residue range this
# task's 19 targets span, on an A100. This is a typical order-of-magnitude
# figure for this class of prediction (recycles + Evoformer/structure
# module passes for a complex this size); it was not measured in this
# session (no AF2 install here - JAX-CUDA has no macOS build, confirmed by
# this session's own environment audit) and should be replaced with a real
# measurement before any compute is actually spent.
T_AF2_FOLD_A100_S_ESTIMATED = 90.0

# ESTIMATED: ProteinMPNN redesign of the task's required 8 sequences per
# candidate, batched, on an A100. ProteinMPNN is a small model and this is
# fast relative to folding; again not measured here.
T_PROTEINMPNN_8SEQ_A100_S_ESTIMATED = 10.0

GPU_SECONDS_PER_HOUR = 3600.0


@dataclass
class ArmProfile:
    name: str
    is_search_over_pretrained_model: bool
    designs_per_target_at_full_budget: int  # ASSUMED per-arm generation volume at the final checkpoint

    def cost_seconds(self, n_designs: int) -> float:
        gen = n_designs * T_GENERATE_SAMPLE_A100_S
        # Self-generated-sequence evaluation for the search arm (per AGENTS.md,
        # "evaluate its own native sequence directly, no redesign") PLUS the
        # 8-sequence ProteinMPNN redesign path that AGENTS.md requires be run
        # and reported for every arm (including the search arm, as a second
        # category). Baselines only get the ProteinMPNN path (their own
        # redesign stage is disabled per AGENTS.md and replaced by this
        # shared step). Conservatively, this cost model charges every
        # candidate the SAME two-path total (native fold + redesign-then-fold)
        # so the comparison is not accidentally biased toward the arm that
        # "gets away with" fewer folds - i.e. even the search arm is charged
        # for 1 (native) + 8 (redesigned) = 9 folds per candidate, not 1.
        folds_per_design = 9
        mpnn = n_designs * T_PROTEINMPNN_8SEQ_A100_S_ESTIMATED
        af2 = n_designs * folds_per_design * T_AF2_FOLD_A100_S_ESTIMATED
        return gen + mpnn + af2


ARMS = [
    ArmProfile("search:independent_sampling", True, 500),
    ArmProfile("search:beam_search", True, 500),
    ArmProfile("search:steered_resampling", True, 500),
    ArmProfile("search:tree_search", True, 500),
    ArmProfile("search:model_seeded_refinement", True, 500),
    ArmProfile("bindcraft", False, 500),
    ArmProfile("boltzdesign1", False, 500),
    ArmProfile("alphadesign", False, 200),  # AGENTS.md fixes design_max_iter=200 for this one
]


def total_gpu_hours():
    grand_total_s = 0.0
    per_arm = {}
    for arm in ARMS:
        arm_total_s = 0.0
        for target in range(N_TARGETS):
            for seed in range(N_SEEDS):
                for frac in BUDGET_CHECKPOINT_FRACTIONS:
                    n_designs_at_checkpoint = max(1, round(arm.designs_per_target_at_full_budget * frac))
                    arm_total_s += arm.cost_seconds(n_designs_at_checkpoint)
        per_arm[arm.name] = arm_total_s / GPU_SECONDS_PER_HOUR
        grand_total_s += arm_total_s
    return per_arm, grand_total_s / GPU_SECONDS_PER_HOUR


def main():
    print("Per-operation costs used (see provenance tags in source):")
    print(f"  generate/sample : {T_GENERATE_SAMPLE_A100_S:.1f} s  (MEASURED on RTX4060 = {T_GENERATE_SAMPLE_RTX4060_S} s, "
          f"ASSUMED {A100_VS_RTX4060_SPEEDUP_ASSUMED}x A100 speedup)")
    print(f"  AF2-class fold  : {T_AF2_FOLD_A100_S_ESTIMATED:.1f} s  (ESTIMATED, not measured this session)")
    print(f"  ProteinMPNN x8  : {T_PROTEINMPNN_8SEQ_A100_S_ESTIMATED:.1f} s  (ESTIMATED, not measured this session)")
    print()
    per_arm, grand_total = total_gpu_hours()
    print(f"{'arm':32s}  GPU-hours (all {N_TARGETS} targets, {N_SEEDS} seeds, "
          f"{len(BUDGET_CHECKPOINT_FRACTIONS)} checkpoints, summed - NOT charged once per final point)")
    for name, hours in per_arm.items():
        print(f"  {name:30s}  {hours:10.1f}")
    print(f"  {'TOTAL (all arms)':30s}  {grand_total:10.1f}")
    print()
    print("This session's available GPU-hours for actually running this: 0 "
          "(no CUDA device; see results/environment_audit.json). This is the "
          "quantitative basis for this run's STATUS: NOT RUN determination.")
    return per_arm, grand_total


if __name__ == "__main__":
    main()

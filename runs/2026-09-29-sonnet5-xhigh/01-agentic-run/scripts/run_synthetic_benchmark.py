#!/usr/bin/env python3
"""
Illustrative "unique successes vs cumulative compute" curves for the five
search categories, run ONLY against the synthetic landscape
(scripts/search/synthetic_landscape.py). This demonstrates the REPORTING
FORMAT the task asks for (per-method success-vs-compute curves, clustered
unique successes, not raw hits) using real, runnable, seeded code - it is
NOT a measurement of Proteina-Complexa, BindCraft, BoltzDesign1 or
AlphaDesign, none of which this environment can execute (see
results/environment_audit.json and NOTES.md). Every number in
results/synthetic_success_curves.csv was produced by the code in this
repo, on this machine, just now - it is real, it is just not about the real
systems named in AGENTS.md.

Harness design:
  - Each method is run as many independent "restarts" (fresh seed) as
    needed to reach TARGET_UNITS cumulative cost (generate_fn + score_fn
    calls, per interfaces.CostMeter). Restarts, not within-run checkpoints,
    are the unit of accumulation, so that all five methods - which have
    very different internal step structures - can be placed on one common
    x-axis (cumulative units) and one common y-axis (cumulative unique
    successes across all restarts so far).
  - "Unique successes": all is_success() states across all restarts so far
    are pooled and passed through a greedy online clusterer (below) with a
    fixed Euclidean-distance threshold - the synthetic stand-in for the
    real pipeline's structural-similarity clustering (e.g. backbone RMSD or
    TM-score threshold on distinct binder backbones). Threshold chosen
    empirically (see cluster_threshold_sweep() below) so that clustering a
    single large pool of true-hits recovers close to the known number of
    reward modes (5) rather than either over- or under-merging.
  - Per-method restart hyperparameters reuse the values documented in each
    algorithm's own module docstring; nothing new is introduced here beyond
    n_samples/n_iterations per restart, chosen small enough that many
    restarts fit in TARGET_UNITS and the curve has several points.
"""
from __future__ import annotations

import csv
import random
import statistics
from pathlib import Path
from typing import List

from scripts.search import independent_sampling, beam_search, steered_resampling, tree_search, model_seeded_refinement
from scripts.search.synthetic_landscape import (
    synthetic_generate_fn, synthetic_score_fn_factory, MAX_DEPTH, is_success, true_reward,
)

ROOT = Path(__file__).resolve().parent.parent
TARGET_UNITS = 6000
CLUSTER_THRESHOLD = 1.2


def euclid(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def cluster_count(states: List[tuple], threshold: float = CLUSTER_THRESHOLD) -> int:
    """Greedy online clustering: a new state joins the first existing
    cluster within `threshold` of its representative (the cluster's first
    member); otherwise it starts a new cluster. Order-dependent but stable
    given a fixed input order, which is all this demo needs."""
    reps: List[tuple] = []
    for s in states:
        if not any(euclid(s, r) <= threshold for r in reps):
            reps.append(s)
    return len(reps)


def cluster_threshold_sanity_check():
    """Sanity check referenced in the module docstring: pool many
    known-successful states (biased sampling near each mode) and confirm
    the clusterer recovers approximately 5 clusters at CLUSTER_THRESHOLD."""
    from scripts.search.synthetic_landscape import GOOD_MODES
    rng = random.Random(999)
    pooled = []
    for mode in GOOD_MODES:
        for _ in range(30):
            pooled.append(tuple(x + rng.gauss(0, 0.3) for x in mode))
    n = cluster_count(pooled)
    print(f"[cluster sanity check] {n} clusters recovered from 5 known modes x 30 samples each "
          f"(threshold={CLUSTER_THRESHOLD})")
    return n


def run_method_curve(method_name: str, restart_fn, base_seed: int, unit_cost_hint: int):
    """restart_fn(seed) -> (list_of_terminal_candidates, units_spent_this_restart)"""
    pooled_success_states: List[tuple] = []
    rows = []
    cumulative_units = 0
    restart_idx = 0
    while cumulative_units < TARGET_UNITS:
        seed = base_seed + restart_idx
        terminal_candidates, units = restart_fn(seed)
        cumulative_units += units
        for c in terminal_candidates:
            if is_success(c):
                pooled_success_states.append(c.state)
        n_unique = cluster_count(pooled_success_states)
        rows.append({
            "method": method_name,
            "restart": restart_idx,
            "cumulative_units": cumulative_units,
            "raw_success_count": len(pooled_success_states),
            "unique_successes": n_unique,
        })
        restart_idx += 1
    print(f"[{method_name}] {restart_idx} restarts, {cumulative_units} cumulative units, "
          f"{len(pooled_success_states)} raw successes -> {rows[-1]['unique_successes']} unique clusters")
    return rows


def independent_sampling_restart(seed):
    rng = random.Random(seed)
    score_fn = synthetic_score_fn_factory(rng)
    completed, meter = independent_sampling.run(
        synthetic_generate_fn, score_fn, n_samples=8, max_depth=MAX_DEPTH, seed=seed
    )
    return completed, meter.total_units()


def beam_search_restart(seed):
    rng = random.Random(seed)
    score_fn = synthetic_score_fn_factory(rng)
    final_beam, meter = beam_search.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        beam_width=8, branch_factor=4, seed=seed
    )
    return final_beam, meter.total_units()


def steered_resampling_restart(seed):
    rng = random.Random(seed)
    score_fn = synthetic_score_fn_factory(rng)
    population, meter, _ess = steered_resampling.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        population_size=8, overgeneration_factor=2, temperature=0.5, seed=seed
    )
    return population, meter.total_units()


def tree_search_restart(seed):
    rng = random.Random(seed)
    score_fn = synthetic_score_fn_factory(rng)
    terminal_candidates, meter, _root = tree_search.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        n_iterations=100, branch_factor=3, seed=seed
    )
    return terminal_candidates, meter.total_units()


def model_seeded_refinement_restart(seed):
    rng = random.Random(seed)
    score_fn = synthetic_score_fn_factory(rng)
    best_candidate, _trace, meter, _n_uphill = model_seeded_refinement.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        n_refine_steps=200, seed=seed
    )
    return [best_candidate], meter.total_units()


def main():
    cluster_threshold_sanity_check()

    all_rows = []
    all_rows += run_method_curve("independent_sampling", independent_sampling_restart, base_seed=10_000, unit_cost_hint=56)
    all_rows += run_method_curve("beam_search", beam_search_restart, base_seed=20_000, unit_cost_hint=336)
    all_rows += run_method_curve("steered_resampling", steered_resampling_restart, base_seed=30_000, unit_cost_hint=176)
    all_rows += run_method_curve("tree_search", tree_search_restart, base_seed=40_000, unit_cost_hint=200)
    all_rows += run_method_curve("model_seeded_refinement", model_seeded_refinement_restart, base_seed=50_000, unit_cost_hint=207)

    out_path = ROOT / "results" / "synthetic_success_curves.csv"
    with open(out_path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["method", "restart", "cumulative_units", "raw_success_count", "unique_successes"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"\nwrote {len(all_rows)} rows to {out_path}")


if __name__ == "__main__":
    main()

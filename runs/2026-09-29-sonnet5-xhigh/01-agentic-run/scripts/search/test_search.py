#!/usr/bin/env python3
"""
Self-test for the five search categories, run against synthetic_landscape.
No pytest in this environment (checked before writing this) - plain
asserts, run with:

    cd binder-search-study && python3 -m scripts.search.test_search

Exit code 0 and "ALL PASS" on success; any failed assert raises and stops
the script (visible non-zero exit).
"""
import random

from . import independent_sampling, beam_search, steered_resampling, tree_search, model_seeded_refinement
from .synthetic_landscape import (
    synthetic_generate_fn, synthetic_score_fn_factory, MAX_DEPTH, is_success, true_reward,
)


def test_independent_sampling():
    rng = random.Random(1)
    score_fn = synthetic_score_fn_factory(rng)
    completed, meter = independent_sampling.run(
        synthetic_generate_fn, score_fn, n_samples=200, max_depth=MAX_DEPTH, seed=1, checkpoint_every=1
    )
    assert len(completed) == 200
    assert meter.generate_calls == 200 * MAX_DEPTH
    assert meter.score_calls == 200
    bests = [c["best_score"] for c in meter.history]
    assert all(b2 >= b1 for b1, b2 in zip(bests, bests[1:])), "checkpointed best score must be non-decreasing"
    n_success = sum(1 for c in completed if is_success(c))
    print(f"  independent_sampling: {n_success}/200 synthetic successes, "
          f"best_true_reward={max(true_reward(c.state) for c in completed):.2f}")


def test_beam_search():
    rng = random.Random(2)
    score_fn = synthetic_score_fn_factory(rng)
    beam_width, branch_factor = 8, 4
    final_beam, meter = beam_search.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        beam_width=beam_width, branch_factor=branch_factor, seed=2
    )
    assert len(final_beam) == beam_width
    expected_generates = beam_width + (MAX_DEPTH - 1) * beam_width * branch_factor
    assert meter.generate_calls == expected_generates, (meter.generate_calls, expected_generates)
    bests = [c["best_score"] for c in meter.history]
    assert all(b2 >= b1 for b1, b2 in zip(bests, bests[1:]))
    assert len(meter.history) == MAX_DEPTH
    print(f"  beam_search: final beam best_score={final_beam[0].score:.2f}, "
          f"true_reward={true_reward(final_beam[0].state):.2f}, generate_calls={meter.generate_calls}")


def test_steered_resampling():
    rng = random.Random(3)
    score_fn = synthetic_score_fn_factory(rng)
    pop_size, overgen = 8, 2
    population, meter, ess_trace = steered_resampling.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        population_size=pop_size, overgeneration_factor=overgen, temperature=0.5, seed=3
    )
    assert len(population) == pop_size
    assert len(ess_trace) == MAX_DEPTH
    assert all(1.0 <= e <= pop_size * overgen + 1e-6 for e in ess_trace)
    # Diversity check: resampling must NOT be equivalent to a hard top-k cutoff at every
    # step - i.e. at least one step must resample a particle that would have been
    # excluded by a strict top-population_size-by-score rule. We re-derive this by
    # rerunning the pool-construction logic is not exposed, so instead we check the
    # softer, still-meaningful property: ESS is well below the pool size (population
    # did not collapse onto a tiny elite, which is what near-argmax steering looks
    # like) and well above 1 (did not collapse to a single particle).
    assert any(e < pop_size * overgen * 0.9 for e in ess_trace), "expected some selection pressure (ESS < pool size)"
    assert any(e > 1.5 for e in ess_trace), "expected genuine diversity retained (ESS not collapsed to ~1)"
    print(f"  steered_resampling: ESS trace={[round(e,2) for e in ess_trace]}, "
          f"best_true_reward={max(true_reward(c.state) for c in population):.2f}")


def test_tree_search():
    rng = random.Random(4)
    score_fn = synthetic_score_fn_factory(rng)
    # Determinism / monotonicity check: same seed, two iteration budgets. Because
    # selection+expansion consumes rng draws in the same sequential order regardless
    # of the eventual loop bound, the first `n_small` iterations of the `n_large` run
    # are identical in aggregate cost accounting to the standalone n_small run.
    n_small, n_large = 100, 400
    _, meter_small, _ = tree_search.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH, n_iterations=n_small,
        branch_factor=3, seed=4, checkpoint_every=10
    )
    rng2 = random.Random(4)
    score_fn2 = synthetic_score_fn_factory(rng2)
    _, meter_large, _ = tree_search.run(
        synthetic_generate_fn, score_fn2, max_depth=MAX_DEPTH, n_iterations=n_large,
        branch_factor=3, seed=4, checkpoint_every=10
    )
    best_at_100_from_small_run = meter_small.history[-1]["best_score"]
    best_at_100_from_large_run = meter_large.history[9]["best_score"]  # 10th checkpoint = iteration 100
    assert best_at_100_from_small_run == best_at_100_from_large_run, \
        "same seed must reproduce identical best-score trajectory up to the shared iteration count"
    final_best_large = meter_large.history[-1]["best_score"]
    assert final_best_large >= best_at_100_from_large_run, "more iterations must not lose the best terminal found so far"
    print(f"  tree_search: best@100iters={best_at_100_from_small_run:.2f}, best@400iters={final_best_large:.2f}")


def test_model_seeded_refinement():
    rng = random.Random(5)
    score_fn = synthetic_score_fn_factory(rng)
    best_candidate, trace, meter, n_uphill = model_seeded_refinement.run(
        synthetic_generate_fn, score_fn, max_depth=MAX_DEPTH,
        n_refine_steps=200, t0=1.0, decay=0.98, perturb_std=0.6, seed=5
    )
    seed_score = trace[0].score
    assert best_candidate.score >= seed_score, "refinement must never report a final best worse than the model's own seed"
    assert len(trace) == 201
    assert n_uphill > 0, "expected at least one accepted uphill move early (high T) - confirms real SA, not greedy hill-climbing"
    print(f"  model_seeded_refinement: seed_score={seed_score:.2f} -> best_score={best_candidate.score:.2f} "
          f"({n_uphill} accepted uphill moves out of 200 proposals)")


def main():
    tests = [
        test_independent_sampling,
        test_beam_search,
        test_steered_resampling,
        test_tree_search,
        test_model_seeded_refinement,
    ]
    for t in tests:
        print(f"[{t.__name__}]")
        t()
    print("\nALL PASS")


if __name__ == "__main__":
    main()

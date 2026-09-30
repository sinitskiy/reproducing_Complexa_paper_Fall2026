"""Category 1: Independent sampling ("best-of-N").

Generate N full trajectories independently (no information sharing between
them), score each once complete, keep whichever pass. This is the
zero-search baseline every other method must beat to justify its extra
machinery, and it is also the "budget-zero-ish" control referenced in the
task's compute-curve requirement (it is not literally budget zero, but it
is the cheapest strategy that still uses the model at all).

Hyperparameter chosen: none beyond N itself (swept by the caller to build
the compute curve) and MAX_DEPTH steps per trajectory (from
synthetic_landscape / the real model's own fixed generation length in the
non-synthetic case).
"""
from __future__ import annotations

import random
from typing import List

from .interfaces import Candidate, CostMeter, GenerateFn, ScoreFn, metered_generate, metered_score


def run(generate_fn: GenerateFn, score_fn: ScoreFn, n_samples: int,
        max_depth: int, seed: int = 0, checkpoint_every: int = 1) -> (List[Candidate], CostMeter):
    rng = random.Random(seed)
    meter = CostMeter()
    gen = metered_generate(generate_fn, meter)
    score = metered_score(score_fn, meter)

    completed: List[Candidate] = []
    best_so_far = float("-inf")
    for i in range(n_samples):
        cand = None
        for _ in range(max_depth):
            cand = gen(cand, rng)
        score(cand)
        completed.append(cand)
        best_so_far = max(best_so_far, cand.score)
        if (i + 1) % checkpoint_every == 0:
            meter.checkpoint(best_score=best_so_far)
    return completed, meter

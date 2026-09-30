"""Category 2: Beam search.

Maintain a population ("beam") of `beam_width` partial candidates. At each
of `max_depth` steps: expand every beam member into `branch_factor`
children via generate_fn, score every child, keep only the top
`beam_width` by score (hard cutoff - ties broken by insertion order).

Hyperparameters chosen and why:
  - beam_width=8: matches the task's own "8 redesigned sequences" unit used
    elsewhere in the protocol, so beam-search's per-step population is
    directly comparable in scale to one ProteinMPNN redesign batch.
  - branch_factor=4: gives a 32-wide candidate pool per step before pruning
    back to 8 (4x overgeneration), a common ratio in beam-search NLP/protein
    literature (enough diversity to matter, not so much that cost explodes -
    cost per step is beam_width*branch_factor generate calls +
    beam_width*branch_factor score calls).
  - No length normalisation/penalty term: the toy landscape's reward is not
    length-dependent; a real deployment against sequence log-likelihood
    would need one, noted here rather than silently omitted.
"""
from __future__ import annotations

import random
from typing import List

from .interfaces import Candidate, CostMeter, GenerateFn, ScoreFn, metered_generate, metered_score


def run(generate_fn: GenerateFn, score_fn: ScoreFn, max_depth: int,
        beam_width: int = 8, branch_factor: int = 4, seed: int = 0) -> (List[Candidate], CostMeter):
    rng = random.Random(seed)
    meter = CostMeter()
    gen = metered_generate(generate_fn, meter)
    score = metered_score(score_fn, meter)

    beam: List[Candidate] = [gen(None, rng) for _ in range(beam_width)]
    for c in beam:
        score(c)
    best_so_far = max(c.score for c in beam)
    meter.checkpoint(best_score=best_so_far)

    for step in range(1, max_depth):
        pool: List[Candidate] = []
        for parent in beam:
            for _ in range(branch_factor):
                child = gen(parent, rng)
                score(child)
                pool.append(child)
        pool.sort(key=lambda c: c.score, reverse=True)
        beam = pool[:beam_width]
        best_so_far = max(best_so_far, beam[0].score)
        meter.checkpoint(best_score=best_so_far)

    return beam, meter

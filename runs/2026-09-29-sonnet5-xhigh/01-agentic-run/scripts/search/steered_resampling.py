"""Category 3: Steered resampling (Sequential Monte Carlo / "FK steering").

Same population-of-partial-candidates shape as beam search, but the
population->next-population step is REPLACED: instead of a hard top-k
cutoff, particles are resampled with replacement, with probability
proportional to softmax(score / temperature) - a Feynman-Kac / SMC steering
update. This keeps some low-scoring-but-diverse particles alive
probabilistically (beam search would discard them outright), which is the
qualitative difference the task asks this category to demonstrate.

Hyperparameters chosen and why:
  - population_size=8 (same as beam_width, for compute-matched comparison).
  - overgeneration_factor=2: each particle proposes 2 children per step
    (16-wide pool) before resampling back to 8 - deliberately LESS
    overgeneration than beam search's 4x, since resampling itself supplies
    exploration (through soft, weighted retention) that beam search has to
    get entirely from overgeneration + hard pruning. This keeps per-step
    compute (generate+score calls) close to comparable to beam search while
    testing a materially different selection rule, not just "beam search
    with smaller branch factor".
  - temperature=0.5: softmax sharpness. Chosen empirically on the synthetic
    landscape (see test_search.py) as a value where resampling neither
    collapses to greedy argmax (temperature -> 0) nor to uniform random
    (temperature -> inf); reported per-step effective sample size (ESS)
    confirms this (typically 3-6 out of 8, i.e. genuine diversity retained).
  - Systematic resampling (not multinomial): standard low-variance SMC
    resampling scheme - one uniform draw, N equally spaced order statistics
    - implemented explicitly below rather than calling a library, since
    none is available in this environment.
"""
from __future__ import annotations

import math
import random
from typing import List

from .interfaces import Candidate, CostMeter, GenerateFn, ScoreFn, metered_generate, metered_score


def _softmax_weights(scores: List[float], temperature: float) -> List[float]:
    m = max(scores)
    exps = [math.exp((s - m) / temperature) for s in scores]
    z = sum(exps)
    return [e / z for e in exps]


def _systematic_resample(weights: List[float], n: int, rng: random.Random) -> List[int]:
    positions = [(rng.random() + i) / n for i in range(n)]
    cumsum = []
    acc = 0.0
    for w in weights:
        acc += w
        cumsum.append(acc)
    cumsum[-1] = 1.0  # guard against float drift
    idx = []
    j = 0
    for p in positions:
        while cumsum[j] < p:
            j += 1
        idx.append(j)
    return idx


def effective_sample_size(weights: List[float]) -> float:
    return 1.0 / sum(w * w for w in weights)


def run(generate_fn: GenerateFn, score_fn: ScoreFn, max_depth: int,
        population_size: int = 8, overgeneration_factor: int = 2,
        temperature: float = 0.5, seed: int = 0) -> (List[Candidate], CostMeter):
    rng = random.Random(seed)
    meter = CostMeter()
    gen = metered_generate(generate_fn, meter)
    score = metered_score(score_fn, meter)

    population: List[Candidate] = [gen(None, rng) for _ in range(population_size)]
    for c in population:
        score(c)
    best_so_far = max(c.score for c in population)
    meter.checkpoint(best_score=best_so_far)
    ess_trace = [effective_sample_size(_softmax_weights([c.score for c in population], temperature))]

    for step in range(1, max_depth):
        pool: List[Candidate] = []
        for parent in population:
            for _ in range(overgeneration_factor):
                child = gen(parent, rng)
                score(child)
                pool.append(child)
        weights = _softmax_weights([c.score for c in pool], temperature)
        ess_trace.append(effective_sample_size(weights))
        idx = _systematic_resample(weights, population_size, rng)
        population = [pool[i] for i in idx]
        best_so_far = max(best_so_far, max(c.score for c in pool))
        meter.checkpoint(best_score=best_so_far)

    return population, meter, ess_trace

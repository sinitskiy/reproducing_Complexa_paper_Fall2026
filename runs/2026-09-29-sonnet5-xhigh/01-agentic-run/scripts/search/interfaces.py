"""
Shared interfaces for the five inference-time search/optimisation categories
required by AGENTS.md, plus a cost-accounting object.

IMPORTANT SCOPE NOTE (read before trusting any number this module produces):
This module implements the *search algorithms themselves* as real, tested,
model-agnostic code. It does NOT implement, wrap, or call the actual
Proteina-Complexa model, BindCraft, BoltzDesign1, or AlphaDesign - this
session's environment has no CUDA device (verified: Apple M4 Pro / Metal
only, no nvidia-smi, `torch.cuda.is_available()` would be False) and none of
those four codebases can run without one. Wherever these algorithms need a
`generate_fn` (candidate proposer) or `score_fn` (reward/verifier), callers
in this repo pass in a SYNTHETIC stand-in (see synthetic_landscape.py) so
that the algorithms can be exercised and unit-tested end to end. Swapping in
the real model/verifier is a one-function change (see `generate_fn` /
`score_fn` signatures below) but was not done, and no output of this module
should be read as a claim about Proteina-Complexa's real performance.

Cost accounting: every call to `generate_fn` or `score_fn` costs one "unit"
by convention; a caller wanting GPU-hours multiplies unit counts by a
per-unit wall-clock estimate (scripts/cost_model.py) rather than this module
inventing a time.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence


@dataclass
class Candidate:
    """A partial or complete design. `state` is opaque to the search code -
    it is whatever the underlying generator/scorer agree on (e.g. a
    partially-denoised structure, a sequence, a latent code). `depth` counts
    generation steps taken so far, for algorithms that expand incrementally
    (beam search, tree search)."""
    state: object
    score: Optional[float] = None
    depth: int = 0
    parent: Optional["Candidate"] = None
    trajectory: List[float] = field(default_factory=list)

    def lineage_scores(self) -> List[float]:
        return list(self.trajectory)


GenerateFn = Callable[[Optional[Candidate], random.Random], Candidate]
# generate_fn(parent, rng) -> child Candidate. parent=None means "start a
# fresh trajectory from the model's prior / target conditioning". Called
# once per unit of generation compute.

ScoreFn = Callable[[Candidate], float]
# score_fn(candidate) -> scalar reward. Per AGENTS.md, in the real system
# this is the negative predicted inter-chain alignment error (higher =
# better) of the designed complex; sign convention here is
# "higher is better" throughout this module. Called once per unit of
# verifier compute.


class CostMeter:
    """Counts calls, does not assign wall-clock time (see cost_model.py)."""

    def __init__(self):
        self.generate_calls = 0
        self.score_calls = 0
        self.history: List[dict] = []  # checkpoints of (calls_so_far, best_score_so_far)

    def total_units(self) -> int:
        return self.generate_calls + self.score_calls

    def tick_generate(self):
        self.generate_calls += 1

    def tick_score(self):
        self.score_calls += 1

    def checkpoint(self, best_score: float, n_successes: Optional[int] = None):
        self.history.append({
            "generate_calls": self.generate_calls,
            "score_calls": self.score_calls,
            "total_units": self.total_units(),
            "best_score": best_score,
            "n_successes": n_successes,
        })


def metered_generate(generate_fn: GenerateFn, meter: CostMeter) -> GenerateFn:
    def _wrapped(parent, rng):
        meter.tick_generate()
        return generate_fn(parent, rng)
    return _wrapped


def metered_score(score_fn: ScoreFn, meter: CostMeter) -> ScoreFn:
    def _wrapped(cand):
        meter.tick_score()
        s = score_fn(cand)
        cand.score = s
        cand.trajectory.append(s)
        return s
    return _wrapped

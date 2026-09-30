"""
Base class and shared types for all inference-time search strategies.

The search loop works over the Complexa generation process.
A "candidate" is a partial or complete generated binder complex.
The reward signal is predicted inter-chain alignment error (ipAE proxy),
obtained from the model's own verifier rather than the held-out AF2 evaluator.

CHECKPOINT FRACTIONS: AGENTS.md requires success-vs-GPU-hours curves but does
not fix specific fraction values — that is a free hyperparameter choice. The
default below (5 evenly-log-spaced points) is a reasonable starting point; pass
a different list to SearchStrategy.run() to override it.
"""

from __future__ import annotations
import abc
import dataclasses
import time
from pathlib import Path
from typing import List, Optional

# Default checkpoint fractions — not mandated by AGENTS.md; chosen to give
# evenly spaced coverage on a log scale so early behaviour is visible.
DEFAULT_CHECKPOINT_FRACS = [1/16, 1/8, 1/4, 1/2, 1.0]


@dataclasses.dataclass
class Candidate:
    """A single generated binder candidate."""
    pdb_path: Path
    sequence: str          # binder sequence from model's own output
    reward: float          # lower is better (ipAE proxy; negative = good)
    gpu_seconds: float     # wall-clock GPU time charged to produce this candidate
    metadata: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class SearchResult:
    """Output of one search run for one target."""
    target_name: str
    method: str
    candidates: List[Candidate]
    total_gpu_seconds: float
    # Checkpoint snapshots: candidates available at each fraction of total budget.
    # Keys are the fraction values from DEFAULT_CHECKPOINT_FRACS (or caller-supplied list).
    checkpoints: dict = dataclasses.field(default_factory=dict)

    def to_csv_rows(self) -> List[dict]:
        rows = []
        for c in self.candidates:
            rows.append({
                "target": self.target_name,
                "method": self.method,
                "pdb_path": str(c.pdb_path),
                "sequence": c.sequence,
                "reward": c.reward,
                "gpu_seconds": c.gpu_seconds,
            })
        return rows


class SearchStrategy(abc.ABC):
    """Abstract base for all five search strategies."""

    @property
    @abc.abstractmethod
    def name(self) -> str:
        ...

    @abc.abstractmethod
    def run(
        self,
        target_name: str,
        target_pdb: Path,
        hotspots: Optional[List[str]],
        binder_length_range: tuple[int, int],
        max_gpu_seconds: float,
        out_dir: Path,
        complexa_dir: Path,
    ) -> SearchResult:
        """Run the search and return all generated candidates."""
        ...

    def _elapsed_gpu_seconds(self, t0: float) -> float:
        return time.perf_counter() - t0

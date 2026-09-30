"""
Strategy 1: Independent sampling.

Generate N candidates independently from the Complexa model and keep all that
the model produces (no inter-sample interaction). Budget is spent proportionally:
samples are checkpointed at 1/16, 1/8, 1/4, 1/2, 1 × N.

Hyperparameters (chosen to balance VRAM and diversity):
  n_total = 200 per target  (at 106.5 s/sample ≈ 5.9 GPU-hours per target)
  batch_size = 1            (VRAM limit on 8 GB; previous run measured 96.4%)

The reward column from the model's rewards CSV is used as the scalar signal,
but is NOT used for filtering here — all samples are retained for evaluation.
"""

from __future__ import annotations
import csv
import subprocess
import time
from pathlib import Path
from typing import List, Optional

from .base import Candidate, SearchResult, SearchStrategy

CHECKPOINT_FRACS = [1/16, 1/8, 1/4, 1/2, 1.0]
N_TOTAL = 200  # total samples per target


class IndependentSampling(SearchStrategy):

    @property
    def name(self) -> str:
        return "independent_sampling"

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
        out_dir.mkdir(parents=True, exist_ok=True)
        candidates: List[Candidate] = []
        t0 = time.perf_counter()
        n_done = 0
        checkpoints: dict = {}
        checkpoint_idx = 0

        for batch_idx in range(N_TOTAL):
            elapsed = time.perf_counter() - t0
            if elapsed >= max_gpu_seconds:
                break

            candidate = self._generate_one(
                target_name=target_name,
                sample_idx=batch_idx,
                out_dir=out_dir,
                complexa_dir=complexa_dir,
            )
            if candidate is not None:
                candidate.gpu_seconds = time.perf_counter() - t0
                candidates.append(candidate)

            n_done += 1
            frac = n_done / N_TOTAL
            if checkpoint_idx < len(CHECKPOINT_FRACS) and frac >= CHECKPOINT_FRACS[checkpoint_idx]:
                checkpoints[CHECKPOINT_FRACS[checkpoint_idx]] = list(candidates)
                checkpoint_idx += 1

        # Fill any remaining checkpoints
        while checkpoint_idx < len(CHECKPOINT_FRACS):
            checkpoints[CHECKPOINT_FRACS[checkpoint_idx]] = list(candidates)
            checkpoint_idx += 1

        return SearchResult(
            target_name=target_name,
            method=self.name,
            candidates=candidates,
            total_gpu_seconds=time.perf_counter() - t0,
            checkpoints=checkpoints,
        )

    def _generate_one(
        self,
        target_name: str,
        sample_idx: int,
        out_dir: Path,
        complexa_dir: Path,
    ) -> Optional[Candidate]:
        """Call the complexa CLI for a single sample."""
        run_name = f"indep_{target_name}_{sample_idx:04d}"
        cmd = [
            str(complexa_dir / ".venv/bin/complexa"),
            "generate",
            "configs/search_binder_local_pipeline.yaml",
            "--verbose",
            f"++run_name={run_name}",
            f"++generation.task_name={target_name}",
            "++generation.search.algorithm=single-pass",
            "++generation.reward_model=null",
            "++generation.refinement.algorithm=null",
            "++generation.dataloader.batch_size=1",
            "++generation.dataloader.dataset.nres.nsamples=1",
        ]
        try:
            proc = subprocess.run(
                cmd, cwd=complexa_dir, capture_output=True, text=True, timeout=300
            )
        except subprocess.TimeoutExpired:
            return None

        if proc.returncode != 0:
            return None

        # Find generated PDB and rewards CSV
        pdb_files = sorted(out_dir.glob(f"**/{run_name}*_orig0.pdb"))
        reward_files = sorted(out_dir.glob(f"**/{run_name}*/rewards_*.csv"))
        if not pdb_files:
            # Also search in complexa outputs dir
            pdb_files = sorted(complexa_dir.glob(f"**/{run_name}*_orig0.pdb"))
            reward_files = sorted(complexa_dir.glob(f"**/{run_name}*/rewards_*.csv"))

        if not pdb_files:
            return None

        pdb_path = pdb_files[0]
        reward, sequence = _parse_rewards_csv(reward_files[0] if reward_files else None)

        return Candidate(
            pdb_path=pdb_path,
            sequence=sequence,
            reward=reward,
            gpu_seconds=0.0,  # filled by caller
        )


def _parse_rewards_csv(csv_path: Optional[Path]) -> tuple[float, str]:
    if csv_path is None or not csv_path.exists():
        return float("nan"), ""
    with open(csv_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            reward = float(row.get("reward", row.get("ipae", "nan")))
            seq = row.get("aatype", row.get("sequence", ""))
            return reward, seq
    return float("nan"), ""

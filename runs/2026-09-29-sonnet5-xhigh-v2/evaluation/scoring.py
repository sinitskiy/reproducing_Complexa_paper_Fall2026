"""Scoring math for folded binder-target complexes.

These functions consume the arrays that AlphaFold2 (via dl_binder_design's af2_initial_guess
pipeline, see evaluation/af2_initial_guess_eval.py) already produces per prediction: a per-residue
pLDDT array and a residue x residue predicted-aligned-error (PAE) matrix, plus coordinates for
computing scRMSD. The math itself needs no GPU and is unit tested in tests/test_scoring.py.

Conventions (see NOTES_DEVIATIONS.md for why):
  - pLDDT is reported by AF2 on a 0-100 scale; we normalize to 0-1 here so it can be compared
    directly against AGENTS.md's "complex pLDDT > 0.9" threshold.
  - ipAE follows dl_binder_design's convention: mean of the two off-diagonal (binder<->target)
    PAE blocks, in Angstrom (AF2's native PAE units), lower is better.
  - scRMSD follows the RFdiffusion convention: Calpha RMSD, over binder residues only, between
    the originally designed binder backbone and the AF2 structure predicted from the
    ProteinMPNN-redesigned (or self-generated) sequence, after a binder-only Kabsch alignment.
"""
from __future__ import annotations

import numpy as np


def normalize_plddt_0_1(plddt_0_100) -> np.ndarray:
    arr = np.asarray(plddt_0_100, dtype=float)
    if arr.size and arr.max() > 1.5:
        arr = arr / 100.0
    return arr


def complex_plddt(plddt_0_100) -> float:
    """Mean pLDDT over the whole complex, normalized to 0-1."""
    return float(np.mean(normalize_plddt_0_1(plddt_0_100)))


def interface_pae(pae_matrix, binder_len: int) -> float:
    """Mean predicted aligned error across the binder<->target interface (both directions).

    pae_matrix: (L, L) array, residues [0:binder_len) are the binder, [binder_len:L) the target.
    """
    pae = np.asarray(pae_matrix, dtype=float)
    L = pae.shape[0]
    if binder_len <= 0 or binder_len >= L:
        raise ValueError(f"binder_len={binder_len} must be within (0, {L})")
    block_binder_to_target = pae[:binder_len, binder_len:]
    block_target_to_binder = pae[binder_len:, :binder_len]
    return float(np.mean(np.concatenate([block_binder_to_target.ravel(),
                                          block_target_to_binder.ravel()])))


def _kabsch_rmsd(mobile: np.ndarray, ref: np.ndarray) -> float:
    """Standard Kabsch-aligned RMSD between two (N, 3) coordinate sets."""
    mobile = np.asarray(mobile, dtype=float)
    ref = np.asarray(ref, dtype=float)
    if mobile.shape != ref.shape:
        raise ValueError(f"shape mismatch: {mobile.shape} vs {ref.shape}")
    mobile_c = mobile - mobile.mean(axis=0)
    ref_c = ref - ref.mean(axis=0)
    cov = mobile_c.T @ ref_c
    U, S, Vt = np.linalg.svd(cov)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    correction = np.diag([1, 1, d])
    rotation = Vt.T @ correction @ U.T
    aligned = (rotation @ mobile_c.T).T
    diff = aligned - ref_c
    return float(np.sqrt(np.mean(np.sum(diff * diff, axis=1))))


def self_consistency_rmsd(designed_binder_ca: np.ndarray, refolded_binder_ca: np.ndarray) -> float:
    """scRMSD: Calpha RMSD between the designed binder backbone and its AF2 refold, binder-only."""
    return _kabsch_rmsd(refolded_binder_ca, designed_binder_ca)


def score_candidate(plddt_0_100, pae_matrix, binder_len: int,
                     designed_binder_ca: np.ndarray, refolded_binder_ca: np.ndarray) -> dict:
    """Compute all three AGENTS.md metrics for one folded (candidate, sequence) pair."""
    return {
        "ipae": interface_pae(pae_matrix, binder_len),
        "complex_plddt": complex_plddt(plddt_0_100),
        "sc_rmsd": self_consistency_rmsd(designed_binder_ca, refolded_binder_ca),
    }

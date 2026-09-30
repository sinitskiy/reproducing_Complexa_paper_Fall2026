"""Per-AGENTS.md success criterion, applied to a single scored sequence.

"A design counts as a success only if, for a single sequence: ipAE < 7, complex pLDDT > 0.9,
and binder scRMSD < 1.5 A -- all three on that same sequence."
"""
from __future__ import annotations

IPAE_THRESHOLD = 7.0
PLDDT_THRESHOLD = 0.9  # normalized 0-1 scale; see scoring.normalize_plddt_0_1
SC_RMSD_THRESHOLD_A = 1.5


def is_success(ipae: float, complex_plddt: float, sc_rmsd: float) -> bool:
    return ipae < IPAE_THRESHOLD and complex_plddt > PLDDT_THRESHOLD and sc_rmsd < SC_RMSD_THRESHOLD_A


def best_sequence_success(per_sequence_scores: list[dict]) -> dict | None:
    """Given scores for the 8 MPNN sequences (+ native sequence for self-generating models),
    return the first sequence dict that independently satisfies all three thresholds, or None.

    AGENTS.md requires success on a *single* sequence, not an average across sequences, so this
    does not aggregate -- it evaluates each sequence's (ipae, complex_plddt, sc_rmsd) triple
    independently and returns the first passing one (candidates are still "one success" no matter
    how many of their sequences pass; downstream clustering.py collapses duplicates at the
    candidate/structure level, not the sequence level).
    """
    for entry in per_sequence_scores:
        if is_success(entry["ipae"], entry["complex_plddt"], entry["sc_rmsd"]):
            return entry
    return None

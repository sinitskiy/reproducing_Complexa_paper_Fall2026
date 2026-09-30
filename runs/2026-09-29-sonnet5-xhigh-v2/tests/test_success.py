from evaluation.success import best_sequence_success, is_success


def test_is_success_requires_all_three_thresholds():
    assert is_success(ipae=6.9, complex_plddt=0.91, sc_rmsd=1.4)
    assert not is_success(ipae=7.0, complex_plddt=0.91, sc_rmsd=1.4)  # ipAE not strictly < 7
    assert not is_success(ipae=6.9, complex_plddt=0.90, sc_rmsd=1.4)  # pLDDT not strictly > 0.9
    assert not is_success(ipae=6.9, complex_plddt=0.91, sc_rmsd=1.5)  # scRMSD not strictly < 1.5


def test_best_sequence_success_returns_first_passing_sequence():
    scored = [
        {"seq_id": 0, "ipae": 12.0, "complex_plddt": 0.5, "sc_rmsd": 3.0},
        {"seq_id": 1, "ipae": 5.0, "complex_plddt": 0.95, "sc_rmsd": 1.0},
        {"seq_id": 2, "ipae": 1.0, "complex_plddt": 0.99, "sc_rmsd": 0.5},
    ]
    result = best_sequence_success(scored)
    assert result is not None
    assert result["seq_id"] == 1  # first passing, not necessarily the best


def test_best_sequence_success_returns_none_when_nothing_passes():
    scored = [{"ipae": 20.0, "complex_plddt": 0.3, "sc_rmsd": 5.0}]
    assert best_sequence_success(scored) is None

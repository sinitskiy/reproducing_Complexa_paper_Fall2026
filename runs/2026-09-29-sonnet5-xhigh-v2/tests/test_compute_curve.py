from evaluation.compute_tracking import JobLedger, JobRecord, success_curve


def test_success_curve_accumulates_hours_and_successes_in_time_order():
    ledger = JobLedger()
    ledger.log(JobRecord("t1", "beam_search", gpu_hours=1.0, timestamp=10.0, unique_success_found=False))
    ledger.log(JobRecord("t1", "beam_search", gpu_hours=2.0, timestamp=5.0, unique_success_found=True))
    ledger.log(JobRecord("t1", "beam_search", gpu_hours=0.5, timestamp=20.0, unique_success_found=True))

    curve = success_curve(ledger.records_for(target="t1"))
    # sorted by timestamp: 5.0 (success) -> 10.0 (no) -> 20.0 (success)
    assert curve == [(2.0, 1), (3.0, 1), (3.5, 2)]


def test_success_curve_is_monotonically_nondecreasing_in_successes():
    ledger = JobLedger()
    for i in range(10):
        ledger.log(JobRecord("t", "m", gpu_hours=0.25, timestamp=float(i), unique_success_found=(i % 3 == 0)))
    curve = success_curve(ledger.records_for())
    successes = [s for _, s in curve]
    assert successes == sorted(successes)
    assert successes[-1] == sum(1 for i in range(10) if i % 3 == 0)


def test_records_for_filters_by_target_and_method():
    ledger = JobLedger()
    ledger.log(JobRecord("t1", "beam_search", 1.0, 1.0))
    ledger.log(JobRecord("t1", "tree_search", 1.0, 2.0))
    ledger.log(JobRecord("t2", "beam_search", 1.0, 3.0))

    assert len(ledger.records_for(target="t1")) == 2
    assert len(ledger.records_for(method="beam_search")) == 2
    assert len(ledger.records_for(target="t1", method="beam_search")) == 1

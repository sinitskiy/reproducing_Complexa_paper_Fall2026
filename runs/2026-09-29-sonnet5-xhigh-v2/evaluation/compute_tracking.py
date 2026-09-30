"""GPU-hour ledger and success-vs-compute curve construction (AGENTS.md "Compute" section).

AGENTS.md: "report the number of unique successes as a running function of cumulative GPU-hours
spent, not just a single final total, so that methods can be compared at any point along that
curve." This module has two pieces:

  - JobLedger: accumulates {target, method, gpu_hours, timestamp} rows as jobs actually run.
  - success_curve: given a ledger and a stream of (timestamp, is_new_unique_success) events,
    produces the step function of cumulative unique successes vs. cumulative GPU-hours.

Both are pure bookkeeping (no GPU, no external tools) and are unit tested in
tests/test_compute_curve.py using synthetic timestamps/costs.
"""
from __future__ import annotations

import csv
import dataclasses
import pathlib


@dataclasses.dataclass
class JobRecord:
    target: str
    method: str
    gpu_hours: float
    timestamp: float  # seconds, monotonically increasing wall-clock or simulated time
    unique_success_found: bool = False  # True if this job's output survived clustering.py as a
                                          # newly distinct successful design


class JobLedger:
    def __init__(self):
        self._records: list[JobRecord] = []

    def log(self, record: JobRecord) -> None:
        self._records.append(record)

    def records_for(self, target: str | None = None, method: str | None = None) -> list[JobRecord]:
        rows = self._records
        if target is not None:
            rows = [r for r in rows if r.target == target]
        if method is not None:
            rows = [r for r in rows if r.method == method]
        return sorted(rows, key=lambda r: r.timestamp)

    def to_csv(self, path: pathlib.Path) -> None:
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["target", "method", "gpu_hours", "timestamp", "unique_success_found"])
            for r in sorted(self._records, key=lambda r: r.timestamp):
                writer.writerow([r.target, r.method, r.gpu_hours, r.timestamp, r.unique_success_found])


def success_curve(records: list[JobRecord]) -> list[tuple[float, int]]:
    """Return [(cumulative_gpu_hours, cumulative_unique_successes), ...] as a step function.

    Records must already reflect the *final* clustering decision for `unique_success_found`
    (i.e. clustering.py has already deduped within/against prior successes for that target+method
    before this is called) -- this function only accumulates, it does not itself dedup.
    """
    curve: list[tuple[float, int]] = []
    cum_hours = 0.0
    cum_successes = 0
    for r in sorted(records, key=lambda r: r.timestamp):
        cum_hours += r.gpu_hours
        if r.unique_success_found:
            cum_successes += 1
        curve.append((cum_hours, cum_successes))
    return curve

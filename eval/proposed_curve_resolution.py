#!/usr/bin/env python3
"""Proposed: resolve the success-vs-GPU-hours curve inside a job, not only at its end.

Context
-------
`eval/emit.assemble()` builds the curve by iterating over jobs: each job contributes
exactly one point, at the cumulative GPU-hours reached when that job ended. Measured,
not inferred, which is the improvement over every earlier run — but the resolution is
the job, so a pair that runs as one job produces a one-point curve.

`EVALUATION_PROTOCOL.md` §2.4 requires each arm to checkpoint its design list at
{1/16, 1/8, 1/4, 1/2, 1} of B_max and says comparisons are read at every checkpoint.
Five checkpoints cannot be read off a one-point curve. The two ways out are splitting
each pair into five consecutive jobs — which pays the per-job model load and JAX compile
five times, and `findings/CAN_AMORTIZE_PER_PAIR_COST.md` shows that cost is not currently
amortised — or placing successes inside the job window, which is free.

The data needed for the second is already recorded and simply not read:
  * `job_cost()` writes `start_utc` and `end_utc`
  * every `score` record carries `utc`
`assemble()` keeps `success_utc` (it uses it to pick a cluster representative) and keeps
only `ended_utc` for jobs.

What this assumes
-----------------
That a job's GPU-hours accrue linearly in wall time. For a single-tenant allocation held
for its whole elapsed time that is close to exact, since `gpu_hours = elapsed_s * gpus / 3600`
is itself linear in wall time. It is NOT exact for a job that holds a varying number of
GPUs, and this function does not detect that case — `gpus` is a scalar on the record.
Stated here rather than discovered later.

Status: proposed, verified against synthetic records only. Not applied to eval/emit.py.
"""
from __future__ import annotations

from datetime import datetime, timezone


def _parse(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, AttributeError):
        return None


def interpolated_points(records: list[dict]) -> list[dict]:
    """One point per success, positioned inside its job's GPU-hour window.

    Falls back to the job's end for any success whose timestamps do not parse or
    whose job reports no start, so a malformed record costs resolution rather than
    dropping the success. Jobs are consumed in completion order, as assemble() does,
    because charging in score order implies knowing which runs would succeed.
    """
    jobs: dict[str, dict] = {}
    successes: list[tuple[str, str, str]] = []   # (job_id, design_id, utc)

    for r in records:
        kind = r.get("kind")
        if kind == "job_ended":
            jobs[r.get("job_id")] = {
                "job_id": r.get("job_id"),
                "gpu_hours": float(r.get("gpu_hours") or 0.0),
                "start_utc": r.get("start_utc"),
                "end_utc": r.get("end_utc") or r.get("utc"),
            }
        elif kind == "score" and r.get("success"):
            successes.append((r.get("job_id"), r.get("design_id"), r.get("utc")))

    seen: set[str] = set()
    first: list[tuple[str, str, str]] = []
    for job_id, did, utc in successes:          # first success per design only
        if did not in seen:
            seen.add(did)
            first.append((job_id, did, utc))

    by_job: dict[str, list[tuple[str, str]]] = {}
    for job_id, did, utc in first:
        by_job.setdefault(job_id, []).append((did, utc))

    ordered = sorted(jobs.values(),
                     key=lambda j: (j["end_utc"] is None, j["end_utc"] or ""))

    points: list[dict] = []
    cum_before = 0.0
    for job in ordered:
        start, end = _parse(job["start_utc"]), _parse(job["end_utc"])
        span = (end - start).total_seconds() if (start and end) else 0.0
        entries = by_job.get(job["job_id"], [])

        placed = []
        for did, utc in entries:
            t = _parse(utc)
            if span > 0 and t is not None and start <= t <= end:
                frac = (t - start).total_seconds() / span
                basis = "interpolated"
            else:
                frac = 1.0
                basis = "job_end"           # unparseable, or outside the window
            placed.append((frac, did, basis))

        placed.sort(key=lambda x: x[0])
        for n, (frac, did, basis) in enumerate(placed, start=1):
            points.append({
                "job_id": job["job_id"],
                "design_id": did,
                "cum_gpu_hours": round(cum_before + frac * job["gpu_hours"], 6),
                "successes_in_job": n,
                "basis": basis,
            })
        cum_before += job["gpu_hours"]

    points.sort(key=lambda p: p["cum_gpu_hours"])
    running = 0
    for p in points:
        running += 1
        p["cum_successes"] = running
    return points


def checkpoints(points: list[dict], b_max_gpu_hours: float,
                fractions=(1 / 16, 1 / 8, 1 / 4, 1 / 2, 1.0)) -> list[dict]:
    """Read the §2.4 checkpoints off an interpolated curve.

    `cum_successes` at a checkpoint is the count at or before that budget, which is
    what "the design list at this fraction of B_max" means.
    """
    out = []
    for f in fractions:
        budget = f * b_max_gpu_hours
        reached = [p for p in points if p["cum_gpu_hours"] <= budget + 1e-9]
        out.append({
            "fraction": f,
            "gpu_hours": round(budget, 6),
            "cum_successes": reached[-1]["cum_successes"] if reached else 0,
        })
    return out

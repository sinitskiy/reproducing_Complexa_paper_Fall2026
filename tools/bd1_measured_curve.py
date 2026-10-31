#!/usr/bin/env python3
"""BoltzDesign1's success-vs-GPU-hours curve on all three targets, from MEASURED
per-invocation timestamps rather than a uniform rate.

findings/BOLTZDESIGN1_MATCHED_COMPUTE.md reconstructed TrkA's curve by assuming every
invocation cost the same 637.6 s, and said so: "the per-invocation timestamps exist ...
If those logs still exist on the cluster, running this against them replaces the
uniform-rate assumption with measured positions, and that is strictly better."

They do exist, at /scratch/$USER/complexa_week5/logs/<job>.out, as
`STAGE_TS CALL_start n=<n> remaining=<s> <utc>` on every iteration. This reads them.

usage: python tools/bd1_measured_curve.py runs/2026-10-14-baselines/results/bd1_stage_ts.txt
"""
import csv, re, sys
from datetime import datetime, timezone
from pathlib import Path

# spend.txt, per target: job log name -> (target, designs_parked, elapsed_s, gpu_hours)
RUNS = {
    "bdL_TrkA_11074806":   ("TrkA",   16, 10201, 2.8336),
    "bd_IFNAR2_11098998":  ("IFNAR2", 16, 10200, 2.8333),
    "bd_VEGFA_11098211":   ("VEGFA",   8, 10201, 2.8336),
}

# scored/<target>/boltzdesign1/summary/<category>/unique_successes.csv, read 2026-10-30
CLUSTERS = {
    ("TrkA", "mpnn"):   [[2], [12], [1, 3, 4, 14, 15]],
    ("TrkA", "self"):   [[1, 3, 4, 5]],
    ("IFNAR2", "mpnn"): [[7], [3, 5, 8, 10, 13]],
    ("IFNAR2", "self"): [[7], [3, 5, 8, 10]],
    ("VEGFA", "mpnn"):  [],
    ("VEGFA", "self"):  [],
}

# runs/2026-10-14-baselines/analysis/<target>_arms.csv, the five search arms' own spend
SEARCH_SPEND = {
    ("TrkA", "mpnn"):   [("1 independent sampling", 0.7634, 8), ("2 beam search", 0.7105, 5),
                         ("3 steered resampling (FK)", 0.9443, 8), ("4 tree search (MCTS)", 0.9041, 6),
                         ("5 model-seeded refinement", 0.9610, 8)],
    ("TrkA", "self"):   [("1 independent sampling", 0.7636, 3), ("2 beam search", 0.7106, 6),
                         ("3 steered resampling (FK)", 0.9445, 7), ("4 tree search (MCTS)", 0.9042, 6),
                         ("5 model-seeded refinement", 0.9611, 5)],
    ("IFNAR2", "mpnn"): [("1 independent sampling", 1.0079, 21), ("2 beam search", 0.7044, 9),
                         ("3 steered resampling (FK)", 0.8677, 16), ("4 tree search (MCTS)", 0.8984, 12),
                         ("5 model-seeded refinement", 1.0635, 17)],
    ("IFNAR2", "self"): [("1 independent sampling", 1.0083, 11), ("2 beam search", 0.7045, 9),
                         ("3 steered resampling (FK)", 0.8679, 11), ("4 tree search (MCTS)", 0.8985, 11),
                         ("5 model-seeded refinement", 1.0637, 15)],
    ("VEGFA", "mpnn"):  [("1 independent sampling", 0.7724, 1), ("2 beam search", 0.9632, 3),
                         ("3 steered resampling (FK)", 1.0860, 4), ("4 tree search (MCTS)", 0.3917, 0),
                         ("5 model-seeded refinement", 1.1714, 1)],
    ("VEGFA", "self"):  [("1 independent sampling", 0.7727, 1), ("2 beam search", 0.9635, 2),
                         ("3 steered resampling (FK)", 1.0863, 3), ("4 tree search (MCTS)", 0.3920, 1),
                         ("5 model-seeded refinement", 1.1717, 0)],
}

TS = re.compile(r"^STAGE_TS CALL_start n=(\d+) remaining=(\d+)s (\S+)$")


def parse(path):
    """-> {log_name: {n: datetime}}"""
    out, cur = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("===LOG "):
            cur = line[len("===LOG "):].strip()
            out[cur] = {}
            continue
        m = TS.match(line.strip())
        if m and cur:
            out[cur][int(m.group(1))] = datetime.strptime(
                m.group(3), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return out


def design_positions(starts, n_parked):
    """Design n is available once invocation n ends, i.e. when invocation n+1 starts.
    Returns {design_number: seconds since the first invocation began}."""
    t0 = starts[1]
    pos = {}
    for n in range(1, n_parked + 1):
        if n + 1 not in starts:
            return None, f"no CALL_start for n={n+1}; cannot bound design_{n}"
        pos[n] = (starts[n + 1] - t0).total_seconds()
    return pos, None


def main(src):
    logs = parse(src)
    rows = []
    print("Measured per-invocation intervals (s), from CALL_start to CALL_start\n")
    pos_by_target = {}
    for log, (target, parked, elapsed, gpu_h) in RUNS.items():
        starts = logs[log]
        pos, err = design_positions(starts, parked)
        if err:
            sys.exit(f"FATAL {target}: {err}")
        pos_by_target[target] = (pos, elapsed, gpu_h)
        ns = sorted(starts)
        iv = [(starts[b] - starts[a]).total_seconds() for a, b in zip(ns, ns[1:])]
        uniform = elapsed / parked
        print(f"  {target:7s} invocations={len(ns)} parked={parked}  "
              f"measured {min(iv):.0f}-{max(iv):.0f} s (mean {sum(iv)/len(iv):.0f})  "
              f"uniform assumption {uniform:.1f} s")

    print("\n\nBoltzDesign1 unique successes at each search arm's own measured spend")
    print("(uniform = what the committed reconstruction gives; measured = from the logs)\n")
    hdr = (f"{'target':7s} {'cat':5s} {'method':28s} {'GPU-h':>7s} "
           f"{'Complexa':>9s} {'BD1 meas':>9s} {'BD1 unif':>9s}")
    print(hdr); print("-" * len(hdr))
    for target in ("TrkA", "IFNAR2", "VEGFA"):
        pos, elapsed, gpu_h = pos_by_target[target]
        sec_per_gpu_h = elapsed / gpu_h
        parked = RUNS[[k for k, v in RUNS.items() if v[0] == target][0]][1]
        uni = elapsed / parked
        for cat in ("mpnn", "self"):
            clusters = CLUSTERS[(target, cat)]
            firsts = [min(c) for c in clusters]
            for name, spend, complexa in SEARCH_SPEND[(target, cat)]:
                budget_s = spend * sec_per_gpu_h
                meas = sum(1 for f in firsts if pos[f] <= budget_s)
                unif = sum(1 for f in firsts if f * uni <= budget_s)
                flag = "" if meas == unif else "   <- differs"
                print(f"{target:7s} {cat:5s} {name:28s} {spend:7.4f} "
                      f"{complexa:9d} {meas:9d} {unif:9d}{flag}")
                rows.append(dict(target=target, category=cat, method=name,
                                 gpu_hours=f"{spend:.4f}", complexa=complexa,
                                 bd1_measured=meas, bd1_uniform=unif))
    out = Path(src).parent.parent / "bd1_matched_three_targets.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print(f"\n-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))

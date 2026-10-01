"""Offline evaluation only: metrics and ordered placeholder coordinate arrays."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def passes(row):
    """Strict thresholds, all evaluated on this one sequence's metrics."""
    values = np.array([row[k] for k in ("ipae", "complex_plddt", "scrmsd")], float)
    if not np.isfinite(values).all():
        raise ValueError("Metrics must be finite")
    ipae, plddt, scrmsd = values
    if ipae < 0 or scrmsd < 0 or not 0 <= plddt <= 1:
        raise ValueError("Invalid metrics; complex_plddt must be normalized to [0, 1]")
    return bool(ipae < 7 and plddt > .9 and scrmsd < 1.5)


def coordinates(value):
    xyz = np.asarray(value, dtype=float)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or len(xyz) < 3 or not np.isfinite(xyz).all():
        raise ValueError("Coordinates must be a finite N x 3 array, N >= 3")
    return xyz


def aligned_rmsd(a, b):
    """Kabsch RMSD in Angstroms; ordered one-to-one points, no reflections."""
    a, b = coordinates(a), coordinates(b)
    if a.shape != b.shape:
        return float("inf")  # Different lengths remain separate in this implementation.
    a, b = a - a.mean(axis=0), b - b.mean(axis=0)
    u, _, vt = np.linalg.svd(a.T @ b)
    correction = np.diag([1., 1., np.linalg.det(u @ vt)])
    rotation = u @ correction @ vt
    return float(np.sqrt(np.mean(np.sum((a @ rotation - b) ** 2, axis=1))))


def evaluate(rows, threshold=1.0):
    """Online leader clustering, independently within (target, method, run).

    event_index orders completed evaluation events. gpu_hours is incremental
    accelerator-hours, including charged generation, search, redesign and folding.
    Charge shared costs once, including failed attempts. For parallel jobs, this
    is consumed accelerator-time, not elapsed wall time.
    """
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be finite and positive")
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in ("target", "method", "run")), []).append(row)
    results = []
    for key, events in sorted(groups.items()):
        representatives, total, successes = [], 0., 0
        seen_events, seen_sequences = set(), set()
        for row in sorted(events, key=lambda r: r["event_index"]):
            event = row["event_index"]
            identity = (row["design_id"], row["sequence_id"])
            if not isinstance(event, int) or event < 0 or event in seen_events or identity in seen_sequences:
                raise ValueError("Event indices and design/sequence pairs must be unique per run")
            seen_events.add(event)
            seen_sequences.add(identity)
            cost = float(row["gpu_hours"])
            if not np.isfinite(cost) or cost < 0:
                raise ValueError("gpu_hours must be finite and nonnegative")
            total += cost
            success, cluster = passes(row), ""
            if success:
                successes += 1
                xyz = coordinates(row["coordinates"])
                distances = [aligned_rmsd(xyz, rep) for rep in representatives]
                if distances and min(distances) <= threshold:
                    cluster = int(np.argmin(distances)) + 1
                else:
                    representatives.append(xyz)
                    cluster = len(representatives)
            results.append(dict(zip(("target", "method", "run"), key),
                                event_index=event, design_id=row["design_id"],
                                sequence_id=row["sequence_id"], success=success,
                                cluster=cluster, cumulative_gpu_hours=total,
                                successful_sequences=successes,
                                unique_successes=len(representatives)))
    return results


def synthetic_data():
    """Nonbiological random point clouds; these are not protein designs."""
    rng = np.random.default_rng(42)
    shapes = [rng.normal(size=(12, 3)) * 5 for _ in range(3)]
    rows = []
    # First two sequences share a design but each fails a different metric.
    # Events 3/4 duplicate shape 0; event 5 is shape 1; event 6 tests equality.
    metrics = [(6, .85, 1), (8, .95, 1), (6, .95, 1),
               (5, .96, .8), (6, .94, 1.2), (7, .95, 1), (6, .95, 1)]
    for method, cost in [("Synthetic-A", 1.), ("Synthetic-B", 1.5)]:
        for i, (ipae, plddt, scrmsd) in enumerate(metrics):
            shape = [0, 0, 0, 0, 1, 1, 2][i]
            if method == "Synthetic-B" and i == 6:
                shape = 1
            xyz = shapes[shape] + rng.normal(scale=.02, size=(12, 3))
            rows.append(dict(target="Placeholder-1", method=method, run="demo",
                             event_index=i + 1, design_id=f"d{max(1, i)}",
                             sequence_id=f"s{i}", gpu_hours=cost, ipae=ipae,
                             complex_plddt=plddt, scrmsd=scrmsd,
                             coordinates=xyz.tolist()))
    return rows


def save_outputs(results, out, synthetic=False):
    with (out / "evaluation.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    keys = sorted({tuple(r[k] for k in ("target", "method", "run")) for r in results})
    for key in keys:
        events = [r for r in results if tuple(r[k] for k in ("target", "method", "run")) == key]
        ax.step([0] + [r["cumulative_gpu_hours"] for r in events],
                [0] + [r["unique_successes"] for r in events], where="post",
                label=" / ".join(key))
        last = events[-1]
        print(f"{' / '.join(key)}: {last['successful_sequences']} successful sequences, "
              f"{last['unique_successes']} unique clusters, {last['cumulative_gpu_hours']:.1f} GPU-hours")
    ax.set(xlabel="Cumulative GPU-hours" + (" (synthetic costs)" if synthetic else ""),
           ylabel="Unique successful clusters",
           title="Offline evaluation" + (" — synthetic demonstration" if synthetic else ""))
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True))
    ax.grid(alpha=.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "success_vs_compute.png", dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="JSON list of precomputed per-sequence records")
    parser.add_argument("--out", type=Path, default=Path("sample_run"))
    parser.add_argument("--cluster-rmsd", type=float, default=1.)
    args = parser.parse_args()
    rows = json.loads(args.input.read_text(encoding="utf-8")) if args.input else synthetic_data()
    if not rows:
        parser.error("Input must contain at least one evaluation event")
    results = evaluate(rows, args.cluster_rmsd)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "input.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (args.out / "configuration.json").write_text(json.dumps({
        "cluster_rmsd_angstrom": args.cluster_rmsd,
        "clustering": "online nearest fixed leader; first successful member is representative",
        "synthetic": args.input is None,
        "numpy_version": np.__version__, "matplotlib_version": matplotlib.__version__
    }, indent=2), encoding="utf-8")
    save_outputs(results, args.out, synthetic=args.input is None)


if __name__ == "__main__":
    main()

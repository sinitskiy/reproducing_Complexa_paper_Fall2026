#!/usr/bin/env python3
"""Unique successes vs cumulative GPU-h, per target (columns) and category (rows). Reads results/curves.csv, matched_budget.csv.

Plot rules (PROJECT.md §What to report as the compute result):
  * x = cumulative GPU-h, y = unique successes (structural clusters), all five categories overlaid, legend names each;
    category 5 is labelled as the repo-internal variant;
  * a method with zero successes stays on the plot as a visible flat series at zero;
  * each panel is labelled with target name and difficulty tier;
  * NO baseline series, shading or annotation;
  * points are plotted at ACTUAL chunk completion instants (not binned); the same choice is used in every panel;
    each series starts at (0, 0) and its last value is extended flat to the job's final spend.
"""
import csv
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path("/Users/gustave/hw6-run/workspace/results")
TIER = {"TrkA": "easy", "IFNAR2": "medium", "VEGFA": "hard"}      # source: PROJECT.md target table (operator's tiering)
ORDER = ["independent", "beam", "fk", "mcts", "refine"]
LABEL = {"independent": "1 independent sampling", "beam": "2 beam search", "fk": "3 steered resampling (fk-steering)",
         "mcts": "4 tree search (mcts)", "refine": "5 model-seeded refinement, repo-internal variant"}
STYLE = {"independent": ("#1f77b4", "-", "o"), "beam": ("#d62728", "--", "s"), "fk": ("#2ca02c", "-.", "^"),
         "mcts": ("#9467bd", ":", "D"), "refine": ("#ff7f0e", (0, (5, 1)), "v")}


def main(targets):
    rows = list(csv.DictReader(open(RES / "curves.csv")))
    mb = {(r["target"], r["method"]): r for r in csv.DictReader(open(RES / "matched_budget.csv"))}
    cats = [("native", "native (self) sequence, no redesign"), ("mpnn", "ProteinMPNN redesign (8 sequences)")]
    fig, axes = plt.subplots(len(cats), len(targets), figsize=(5.2 * len(targets), 8.2), squeeze=False)
    for ci, (cat, cat_title) in enumerate(cats):
        for ti, t in enumerate(targets):
            ax = axes[ci][ti]
            for m in ORDER:
                pts = [r for r in rows if r["target"] == t and r["method"] == m and r["category"] == cat]
                if not pts:
                    continue
                pts.sort(key=lambda r: float(r["cum_gpu_h"]))
                xs = [0.0] + [float(r["cum_gpu_h"]) for r in pts]
                ys = [0] + [int(r["unique_successes"]) for r in pts]
                end = float(mb[(t, m)]["spent_gpu_h"])
                xs.append(max(end, xs[-1])); ys.append(ys[-1])
                c, ls, mk = STYLE[m]
                ax.step(xs, ys, where="post", color=c, linestyle=ls, linewidth=1.8, label=LABEL[m])
                ax.plot(xs[1:-1], ys[1:-1], mk, color=c, markersize=4)
            ax.set_title(f"{t} ({TIER[t]}) - {cat_title}", fontsize=10)
            ax.set_xlabel("cumulative GPU-hours (completion order, H200)")
            ax.set_ylabel("unique successes (structural clusters)")
            ax.set_xlim(left=0); ax.set_ylim(bottom=-0.3)
            ax.grid(alpha=0.3)
            if ci == 0 and ti == 0:
                ax.legend(fontsize=7.5, loc="upper left")
    fig.suptitle("Unique successes vs cumulative GPU-hours (actual chunk-completion instants, one seed per chunk)\n"
                 "No baseline-tool comparison made; the three baselines are deferred", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    out = RES / "curves.png"
    fig.savefig(out, dpi=140)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:] or ["TrkA"])

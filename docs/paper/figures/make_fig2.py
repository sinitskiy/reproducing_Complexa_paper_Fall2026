"""Figure 2: unique successes against cumulative GPU-hours, per target.

Data source
-----------
runs/2026-10-25-opus5-complexa-v4/curves/mpnn/successes_vs_gpuh_<target>.csv
copied verbatim into figures/data/. That run is the canonical one per
BEST_VARIANT.md; the 2026-10-19-sonnet55 run is archived and must not be
mixed with it on one axis.

The "mpnn" category is the ProteinMPNN-redesign sequence set. The "self"
(native-sequence) set is a separate panel row if we decide to show both.

What is and is not measured
---------------------------
Read the `note` column before trusting the shape of a line. Across the three
target CSVs, 125 rows break down as:

    95  inferred x (uniform attribution)
    15  origin
    15  MEASURED endpoint (sacct GPU-hours, full-set clustering)

So only each line's ENDPOINT sits at a measured GPU-hour value. The
intermediate points have their y (unique successes) from real clustering but
their x assigned by spreading the job's total GPU-hours uniformly across its
chunks. The curve therefore shows where each method finished, not the true
path it took to get there, and the caption has to say so.

Fixing this means per-chunk GPU-hour accounting at submission time, which
the run did not record.

Usage:  python make_fig2.py        # writes fig2.pdf beside this script
"""

import csv
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).parent
DATA = HERE / "data"

# Panel order: easy to hard, matching how the targets are introduced in the
# text.  source: tier column in the run's pair_summary.csv (TrkA/IFNAR2 easy,
# VEGFA hard)
TARGETS = ["TrkA", "IFNAR2", "VEGFA"]

# Fixed method order so colours mean the same thing in every panel.
# source: method_label values in the curve CSVs
METHODS = [
    ("independent sampling", "Independent sampling"),
    ("beam search", "Beam search"),
    ("steered resampling", "Steered resampling"),
    ("tree search", "Tree search"),
    ("model-seeded refinement, repo-internal variant", "Model-seeded refinement"),
]

# Okabe-Ito, colourblind-safe.  source: Okabe & Ito 2008 palette, chosen by me
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"]

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
})


def load(target):
    """Return {method_label: ([gpu_h], [unique_successes])} for one target."""
    path = DATA / f"successes_vs_gpuh_{target}.csv"
    series = {}
    with path.open(newline="") as fh:
        for row in csv.DictReader(fh):
            xs, ys = series.setdefault(row["method_label"], ([], []))
            xs.append(float(row["cumulative_gpu_hours"]))
            ys.append(int(row["unique_successes"]))
    return series


def main():
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3), constrained_layout=True)

    for ax, target in zip(axes, TARGETS):
        series = load(target)
        for (key, _), color in zip(METHODS, COLORS):
            if key not in series:
                continue
            xs, ys = series[key]
            pts = sorted(zip(xs, ys))
            ax.step([p[0] for p in pts], [p[1] for p in pts],
                    where="post", color=color, linewidth=1.2)
            ax.plot(pts[-1][0], pts[-1][1], "o", color=color,
                    markersize=3.2, zorder=3)
        ax.set_title(target, fontsize=8.5, pad=3)
        ax.set_xlabel("Cumulative GPU-hours")
        ax.margins(x=0.06, y=0.12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylim(bottom=0)

    axes[0].set_ylabel("Unique successful designs")

    handles = [plt.Line2D([], [], color=c, linewidth=1.2, label=lab)
               for (_, lab), c in zip(METHODS, COLORS)]
    fig.legend(handles=handles, loc="outside lower center", ncol=5,
               fontsize=7, handlelength=1.6, columnspacing=1.3)

    out = HERE / "fig2.pdf"
    fig.savefig(out, bbox_inches="tight")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

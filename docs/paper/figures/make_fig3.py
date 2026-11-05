"""Figure 3: our run against the reference study's reported numbers.

What this compares, and what it cannot
--------------------------------------
The reference study publishes per-method inference-time search results ONLY as
plots (its Figures 7, 21, 22). There is no numeric table for them anywhere in
the paper. A per-method curve comparison - ours vs theirs, one panel per search
method - therefore cannot be built from reported numbers and would require
digitising those figures first.

What the paper does report numerically, for the same three targets and the same
metric we use, is Table 10: unique successes for the base generative model at
200 samples per target, under MPNN and self (native) sequence redesign.

So this figure compares:
    published  = Complexa base model, 200 samples, compute not reported
    ours       = best search method per target, at measured GPU-hours

Those are NOT matched budgets and not the same experiment. The paper's own
search budget is "16 GPU hours for easy targets and 32 GPU hours for hard
targets at maximum" (Appendix I.6), against the 0.60-1.06 GPU-hours our run
spent per method. The caption has to carry this or the bars will be read as a
head-to-head.

Sources
-------
published : figures/data/published_table10.csv
            (arXiv:2603.27950v1 Appendix I.5 Table 10, retrieved 2026-11-05)
ours      : figures/data/successes_vs_gpuh_<target>.csv        (mpnn)
            figures/data/self/successes_vs_gpuh_<target>.csv   (self)
            copied verbatim from runs/2026-10-25-opus5-complexa-v4/curves/

Usage:  python make_fig3.py       # writes fig3.pdf beside this script
"""

import csv
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = pathlib.Path(__file__).parent
DATA = HERE / "data"

TARGETS = ["TrkA", "IFNAR2", "VEGFA"]

# source: Okabe & Ito 2008 palette, chosen by me
C_PUB, C_OURS = "#0072B2", "#D55E00"


def published():
    """{target: {'mpnn': n, 'self': n}} from the paper's Table 10."""
    out = {}
    with (DATA / "published_table10.csv").open(newline="") as fh:
        rows = [ln for ln in fh if not ln.startswith("#")]
    for row in csv.DictReader(rows):
        out[row["target"]] = {"mpnn": int(row["mpnn"]), "self": int(row["self"])}
    return out


def ours(category):
    """{target: (best method label, unique successes, GPU-hours)}."""
    folder = DATA if category == "mpnn" else DATA / "self"
    out = {}
    for target in TARGETS:
        last = {}
        with (folder / f"successes_vs_gpuh_{target}.csv").open(newline="") as fh:
            for row in csv.DictReader(fh):
                last[row["method_label"]] = (
                    float(row["cumulative_gpu_hours"]),
                    int(row["unique_successes"]),
                )
        label, (gpuh, n) = max(last.items(), key=lambda kv: kv[1][1])
        out[target] = (label, n, gpuh)
    return out


plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 8,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
})


def main():
    pub = published()
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5), constrained_layout=True)
    x = np.arange(len(TARGETS))
    width = 0.36

    for ax, cat, title in zip(axes, ["mpnn", "self"],
                              ["ProteinMPNN redesign", "Native sequences"]):
        mine = ours(cat)
        pv = [pub[t][cat] for t in TARGETS]
        ov = [mine[t][1] for t in TARGETS]

        ax.bar(x - width / 2, pv, width, color=C_PUB, label="Reference study")
        ax.bar(x + width / 2, ov, width, color=C_OURS, label="Our agentic run")

        for xi, v in zip(x - width / 2, pv):
            ax.text(xi, v, str(v), ha="center", va="bottom", fontsize=7, color=C_PUB)
        for xi, t in zip(x + width / 2, TARGETS):
            label, n, gpuh = mine[t]
            ax.text(xi, n, f"{n}\n{gpuh:.2f} GPU-h", ha="center", va="bottom",
                    fontsize=6.4, color=C_OURS, linespacing=1.15)

        ax.set_xticks(x, TARGETS)
        ax.set_title(title, fontsize=8.5, pad=3)
        ax.set_ylabel("Unique successful designs")
        ax.margins(y=0.22)
        ax.spines[["top", "right"]].set_visible(False)

    axes[0].legend(fontsize=7, loc="upper right", handlelength=1.4)

    out = HERE / "fig3.pdf"
    fig.savefig(out, bbox_inches="tight")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

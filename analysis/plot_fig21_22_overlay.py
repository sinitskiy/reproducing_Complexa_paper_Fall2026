#!/usr/bin/env python3
"""
Draw per-target panels overlaying our ref2 curves on the paper's
Figures 21 and 22 (digitised).

usage:
    python plot_fig21_22_overlay.py \
        --paper paper_fig21_22_digitized.csv \
        --ours  curve_points.csv \
        --out   fig21_22_overlay

Writes <out>_easy.png and <out>_hard.png (and .pdf).

Paper curves are dashed with open markers; ours are solid with filled
markers. One colour per search method. Targets with no ref2 data yet
are drawn with the paper curve alone.
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# ----------------------------------------------------------------------
# ref2 uses its own spellings; map them onto the paper's panel titles.
TARGET_ALIASES = {
    "BBF-14": "BBF14",
    "Betv1": "BetV1",
    "CbAgo (PAZ)": "CbAgo",
    "Derf21": "DerF21",
    "Derf7": "DerF7",
    "PD-1": "PD1",
    "HER2-AAV": "HER2_AAV",
    # identical in both: BHRF1, CD45, Claudin1, CrSAS6, IFNAR2, SpCas9
}

METHOD_ALIASES = {
    "best_of_n": "best-of-n",
    "beam_search": "beam-search",
    "fks": "fk-steering",
    "mcts": "mcts",
}

# best_of_n_first_attempt is a superseded BBF-14 run (cell_id
# bbf_14.best_of_n, replaced by rerun.bbf_14.best_of_n), not a method.
DROP_METHODS = {"best_of_n_first_attempt"}

METHOD_ORDER = ["best-of-n", "beam-search", "fk-steering", "mcts"]

# matched to the paper's own palette
METHOD_COLOUR = {
    "best-of-n": "#6aa84f",
    "beam-search": "#cc4125",
    "fk-steering": "#674ea7",
    "mcts": "#3c78d8",
}

METHOD_LABEL = {
    "best-of-n": "Best-of-N",
    "beam-search": "Beam Search",
    "fk-steering": "Feynman-Kac Steering",
    "mcts": "Monte Carlo Tree Search",
}


def load_paper(path):
    df = pd.read_csv(path)
    need = {"difficulty", "target", "method", "gpu_h", "unique_success"}
    missing = need - set(df.columns)
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}")
    return df


def load_ours(path):
    df = pd.read_csv(path)
    need = {"target", "search_method", "cum_gpu_hours", "cum_unique_successes_draw0"}
    missing = need - set(df.columns)
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}")

    df = df[~df.search_method.isin(DROP_METHODS)].copy()
    df["target"] = df.target.replace(TARGET_ALIASES)
    df["method"] = df.search_method.map(METHOD_ALIASES)

    unmapped = sorted(set(df.loc[df.method.isna(), "search_method"]))
    if unmapped:
        raise SystemExit(f"unmapped search_method values: {unmapped}")

    return df.rename(
        columns={"cum_gpu_hours": "gpu_h", "cum_unique_successes_draw0": "unique_success"}
    )[["target", "method", "gpu_h", "unique_success"]]


def draw_grid(paper, ours, targets, title, outstem, ncols=4):
    nrows = -(-len(targets) // ncols)
    fig, axes = plt.subplots(
        nrows, ncols, figsize=(4.2 * ncols, 3.4 * nrows), squeeze=False
    )

    for i, target in enumerate(targets):
        ax = axes[i // ncols][i % ncols]
        p = paper[paper.target == target]
        o = ours[ours.target == target]

        for method in METHOD_ORDER:
            colour = METHOD_COLOUR[method]

            pm = p[p.method == method].sort_values("gpu_h")
            if not pm.empty:
                ax.plot(
                    pm.gpu_h, pm.unique_success,
                    color=colour, linestyle="--", marker="o",
                    markersize=4, markerfacecolor="white", linewidth=1.3,
                    alpha=0.85, zorder=2,
                )

            om = o[o.method == method].sort_values("gpu_h")
            if not om.empty:
                ax.plot(
                    om.gpu_h, om.unique_success,
                    color=colour, linestyle="-", marker="o",
                    markersize=3, linewidth=2.0, zorder=3,
                )

        ax.set_title(target, fontweight="bold")
        ax.set_xlabel("GPU Hours")
        ax.set_ylabel("# Unique Successes")
        ax.grid(alpha=0.3)
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)

        if o.empty:
            ax.text(
                0.97, 0.05, "no ref2 data", transform=ax.transAxes,
                ha="right", va="bottom", fontsize=8, style="italic", color="0.4",
            )

    for j in range(len(targets), nrows * ncols):
        axes[j // ncols][j % ncols].axis("off")

    handles = [
        plt.Line2D([], [], color=METHOD_COLOUR[m], linewidth=2, label=METHOD_LABEL[m])
        for m in METHOD_ORDER
    ]
    handles += [
        plt.Line2D([], [], color="0.3", linestyle="--", marker="o",
                   markerfacecolor="white", markersize=4, label="paper (digitised)"),
        plt.Line2D([], [], color="0.3", linestyle="-", marker="o",
                   markersize=3, label="ours (ref2)"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=6, frameon=False,
               bbox_to_anchor=(0.5, 1.0))
    fig.suptitle(title, y=1.045, fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.97))

    for ext in ("png", "pdf"):
        path = f"{outstem}.{ext}"
        fig.savefig(path, dpi=200, bbox_inches="tight")
        print(f"wrote {path}")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paper", default="paper_fig21_22_digitized.csv")
    ap.add_argument("--ours", default="curve_points.csv")
    ap.add_argument("--out", default="fig21_22_overlay")
    args = ap.parse_args()

    paper = load_paper(args.paper)
    ours = load_ours(args.ours)

    unknown = sorted(set(ours.target) - set(paper.target))
    if unknown:
        raise SystemExit(
            f"ref2 targets not present in the paper file: {unknown}\n"
            "add them to TARGET_ALIASES or digitise the missing panels."
        )

    covered = sorted(set(ours.target))
    missing = sorted(set(paper.target) - set(ours.target))
    print(f"ref2 covers {len(covered)} of {paper.target.nunique()} targets")
    if missing:
        print(f"paper-only (no ref2 data yet): {missing}")

    for difficulty, figno in (("easy", 21), ("hard", 22)):
        targets = sorted(paper[paper.difficulty == difficulty].target.unique())
        draw_grid(
            paper, ours, targets,
            f"Figure {figno} ({difficulty} targets): paper vs ref2",
            f"{args.out}_{difficulty}",
        )


if __name__ == "__main__":
    main()

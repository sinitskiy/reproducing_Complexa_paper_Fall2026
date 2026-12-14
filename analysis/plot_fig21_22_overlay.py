#!/usr/bin/env python3
"""
Overlay our results on the paper's Figures 21 and 22 (digitised), as one
figure: easy and hard targets together, a panel only where we have a result
of our own, every curve anchored at (0,0).

Layers, all coloured by search method:

    NVidia paper dashed, open markers   digitised Fig 21/22
    This work    solid, thick           --ours   (ref2 per-candidate schema)
    ref3 arms    thin line + band       --runs   (sample.csv schema)

The ref3 arms are off unless --runs is given: with one or two runs per cell
the bands say little, and more runs are still being generated.

Each file passed to --runs is one independent run. Runs are grouped into
arms by their "source" column (Opus5, Sonnet5.5, ...). Within an arm, a
cumulative-success curve is a step function, so runs are compared by
evaluating each on a common grid and taking the mean. The band is the
min-max envelope for two runs and +/- 1 standard deviation for three or
more; a lone run is drawn thin with no band, because one run has no spread.

usage:
    python plot_fig21_22_overlay.py \
        --paper paper_fig21_22_digitized.csv \
        --ours  ref2_curve_points.csv \
        --out   fig21_22_overlay

Writes <out>.png.
"""

import argparse
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ----------------------------------------------------------------------
# Vocabulary.
#
# Files written by different students spell the same target and method
# differently: DerF21 vs Derf21, fks vs fk-steering. Grouping on the raw
# strings splits one curve into two and produces bands that mean nothing,
# with no error raised, so every label is canonicalised on the way in.

# Targets whose spelling does not survive the squash below.
TARGET_ALIASES = {
    "cbagopaz": "CbAgo",
    "04ifnar2": "IFNAR2",
    "33trka": "TrkA",
    "36vegfa": "VEGFA",
}

METHOD_ALIASES = {
    "bestofn": "best-of-n",
    "bon": "best-of-n",
    "beamsearch": "beam-search",
    "beam": "beam-search",
    "fks": "fk-steering",
    "fk": "fk-steering",
    "fksteering": "fk-steering",
    "feynmankacsteering": "fk-steering",
    "mcts": "mcts",
    "montecarlotreesearch": "mcts",
}

# Superseded BBF-14 run, not a method.
DROP_METHODS = {"bestofnfirstattempt"}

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

# One line style per arm, so colour stays free to mean "method".
ARM_STYLE = {
    "Opus5": dict(linestyle="-", linewidth=1.8),
    "Sonnet5.5": dict(linestyle="-.", linewidth=1.8),
}
ARM_STYLE_FALLBACK = [
    dict(linestyle=":", linewidth=1.8),
    dict(linestyle=(0, (3, 1, 1, 1, 1, 1)), linewidth=1.8),
]

GRID_STEP = 0.05


def squash(s):
    """Lowercase and drop every separator, so DerF21/Derf21/der_f21 agree."""
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def canon_method(raw):
    key = squash(raw)
    key = re.sub(r"^\d+", "", key)  # "2 beam search" -> "beamsearch"
    if key in DROP_METHODS:
        return None
    return METHOD_ALIASES.get(key)


def make_target_canon(paper_targets):
    """Map any spelling onto the paper's own panel title."""
    table = {squash(t): t for t in paper_targets}
    table.update(TARGET_ALIASES)
    return lambda raw: table.get(squash(raw))


# ----------------------------------------------------------------------
# Loading


def load_paper(path):
    df = pd.read_csv(path)
    need = {"difficulty", "target", "method", "gpu_h", "unique_success"}
    missing = need - set(df.columns)
    if missing:
        raise SystemExit(f"{path}: missing columns {sorted(missing)}")
    df["method"] = df.method.map(canon_method)
    bad = df.method.isna()
    if bad.any():
        raise SystemExit(f"{path}: unmapped methods {sorted(set(df.loc[bad,'method']))}")
    return df


def load_big_run(path, to_target):
    """The ref2 per-candidate schema: one row per evaluated candidate."""
    df = pd.read_csv(path)
    if "cum_unique_successes_draw0" in df.columns:
        ycol, xcol = "cum_unique_successes_draw0", "cum_gpu_hours"
    elif "cum_unique_successes" in df.columns:
        ycol, xcol = "cum_unique_successes", "gpu_hours_at_point"
    else:
        raise SystemExit(f"{path}: no recognised cumulative-success column")
    mcol = "search_method" if "search_method" in df.columns else "method"

    out = pd.DataFrame({
        "target": df.target.map(to_target),
        "method": df[mcol].map(canon_method),
        "gpu_h": pd.to_numeric(df[xcol], errors="coerce"),
        "unique_success": pd.to_numeric(df[ycol], errors="coerce"),
    }).dropna()
    unknown = sorted(set(df.target[out.target.isna()])) if out.target.isna().any() else []
    if unknown:
        raise SystemExit(f"{path}: targets not in the paper file: {unknown}")
    return out


def load_runs(paths, to_target):
    """sample.csv schema. One file is one independent run."""
    runs = []
    for i, p in enumerate(paths):
        df = pd.read_csv(p)
        need = {"source", "target", "method", "gpu_h", "unique_success"}
        missing = need - set(df.columns)
        if missing:
            raise SystemExit(f"{p}: missing columns {sorted(missing)}")

        tgt = df.target.map(to_target)
        if tgt.isna().any():
            raise SystemExit(
                f"{p}: targets not in the paper file: "
                f"{sorted(set(df.target[tgt.isna()]))}"
            )
        mth = df.method.map(canon_method)
        if mth.isna().any():
            raise SystemExit(
                f"{p}: unmapped methods: {sorted(set(df.method[mth.isna()]))}"
            )

        arms = sorted(set(df.source))
        if len(arms) != 1:
            raise SystemExit(f"{p}: expected one source per file, found {arms}")

        runs.append(dict(
            arm=arms[0],
            name=Path(p).stem,
            data=pd.DataFrame({
                "target": tgt, "method": mth,
                "gpu_h": pd.to_numeric(df.gpu_h),
                "unique_success": pd.to_numeric(df.unique_success),
            }),
        ))
    return runs


# ----------------------------------------------------------------------
# Pooling


def step_eval(xs, ys, grid):
    """Cumulative counts hold their value between events, so step, not lerp."""
    order = np.argsort(xs)
    xs, ys = np.asarray(xs)[order], np.asarray(ys)[order]
    idx = np.searchsorted(xs, grid, side="right") - 1
    return np.where(idx >= 0, ys[np.clip(idx, 0, None)], 0.0)


def with_origin(df):
    """Every curve starts at (0,0): no successes before any compute is spent."""
    parts = []
    for (t, m), g in df.groupby(["target", "method"], sort=False):
        g = g.sort_values("gpu_h")
        if g.gpu_h.min() > 0:
            # copy the first row so every other column keeps its value
            head = g.iloc[[0]].copy()
            head["gpu_h"] = 0.0
            head["unique_success"] = 0
            g = pd.concat([head, g], ignore_index=True)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def pool(runs_for_cell):
    """mean and band across runs, on a grid no run has to be extrapolated onto."""
    stop = min(r.gpu_h.max() for r in runs_for_cell)
    if not np.isfinite(stop) or stop <= 0:
        return None
    grid = np.arange(0.0, stop + GRID_STEP, GRID_STEP)
    curves = np.vstack([step_eval(r.gpu_h.values, r.unique_success.values, grid)
                        for r in runs_for_cell])
    mean = curves.mean(axis=0)
    n = len(curves)
    if n == 1:
        return grid, mean, None, None, n
    if n == 2:
        return grid, mean, curves.min(axis=0), curves.max(axis=0), n
    sd = curves.std(axis=0, ddof=1)
    return grid, mean, mean - sd, mean + sd, n


# ----------------------------------------------------------------------
# Drawing


def arm_style(arm, seen):
    if arm in ARM_STYLE:
        return ARM_STYLE[arm]
    if arm not in seen:
        seen[arm] = ARM_STYLE_FALLBACK[len(seen) % len(ARM_STYLE_FALLBACK)]
    return seen[arm]


def draw_panel(ax, target, paper, big, runs, xmax=None):
    fallback_styles = {}
    drew_ours = False
    ytop = 0.0

    def note(xs, ys):
        """Track the tallest point actually inside the x window."""
        nonlocal ytop
        if xmax is None:
            return
        xs, ys = np.asarray(xs, float), np.asarray(ys, float)
        inside = xs <= xmax
        if inside.any():
            ytop = max(ytop, float(ys[inside].max()))

    for method in METHOD_ORDER:
        colour = METHOD_COLOUR[method]

        pm = paper[(paper.target == target) & (paper.method == method)].sort_values("gpu_h")
        if not pm.empty:
            ax.plot(pm.gpu_h, pm.unique_success, color=colour, linestyle="--",
                    marker="o", markersize=4, markerfacecolor="white",
                    linewidth=1.3, alpha=0.85, zorder=2)
            note(pm.gpu_h, pm.unique_success)

        if big is not None:
            bm = big[(big.target == target) & (big.method == method)].sort_values("gpu_h")
            if not bm.empty:
                ax.plot(bm.gpu_h, bm.unique_success, color=colour,
                        linestyle="-", linewidth=2.6, alpha=0.95, zorder=4)
                note(bm.gpu_h, bm.unique_success)
                drew_ours = True

        by_arm = {}
        for r in runs:
            sel = r["data"][(r["data"].target == target) & (r["data"].method == method)]
            if not sel.empty:
                by_arm.setdefault(r["arm"], []).append(sel)

        for arm, cell_runs in sorted(by_arm.items()):
            st = arm_style(arm, fallback_styles)

            # Runs end at different points, so the band can only span the
            # shortest. Draw every run faintly over its own full extent, so
            # nothing is hidden, and pool only where pooling is defined.
            if len(cell_runs) > 1:
                for one in cell_runs:
                    one = one.sort_values("gpu_h")
                    ax.step(one.gpu_h, one.unique_success, where="post",
                            color=colour, linewidth=0.9, alpha=0.35, zorder=3)
                    note(one.gpu_h, one.unique_success)

            res = pool(cell_runs)
            if res is None:
                continue
            grid, mean, lo, hi, n = res
            if lo is not None:
                ax.fill_between(grid, lo, hi, color=colour, alpha=0.16,
                                linewidth=0, zorder=3)
            ax.plot(grid, mean, color=colour, zorder=5,
                    alpha=0.95 if n > 1 else 0.8, **st)
            note(grid, mean)
            drew_ours = True

    ax.set_title(target, fontweight="bold")
    ax.set_xlabel("GPU Hours")
    ax.set_ylabel("# Unique Successes")
    ax.grid(alpha=0.3)
    ax.set_xlim(0, xmax) if xmax else ax.set_xlim(left=0)
    if xmax and ytop > 0:
        ax.set_ylim(0, ytop * 1.12)
    else:
        ax.set_ylim(bottom=0)

    if not drew_ours:
        ax.text(0.97, 0.05, "no run data", transform=ax.transAxes,
                ha="right", va="bottom", fontsize=8, style="italic", color="0.4")


def legend_handles(runs, big):
    h = [plt.Line2D([], [], color=METHOD_COLOUR[m], linewidth=2.4,
                    label=METHOD_LABEL[m]) for m in METHOD_ORDER]
    h.append(plt.Line2D([], [], color="0.3", linestyle="--", marker="o",
                        markerfacecolor="white", markersize=4,
                        label="NVidia paper"))
    if big is not None:
        h.append(plt.Line2D([], [], color="0.3", linestyle="-", linewidth=2.6,
                            label="This work"))
    counts = {}
    for r in runs:
        counts[r["arm"]] = counts.get(r["arm"], 0) + 1
    fallback_styles = {}
    pooled = False
    for arm, n in sorted(counts.items()):
        st = arm_style(arm, fallback_styles)
        band = "mean, minmax band" if n == 2 else ("mean, +/-1 sd" if n > 2 else "single run")
        pooled |= n > 1
        h.append(plt.Line2D([], [], color="0.3",
                            label=f"{arm} - {n} run{'s' if n > 1 else ''} ({band})", **st))
    if pooled:
        h.append(plt.Line2D([], [], color="0.3", linewidth=0.9, alpha=0.45,
                            label="individual runs"))
    return h


def draw_grid(paper, big, runs, targets, outstem, ncols=3, xmax=None,
              legend_cols=3):
    nrows = -(-len(targets) // ncols)
    fig, axes = plt.subplots(nrows, ncols,
                             figsize=(4.2 * ncols, 3.4 * nrows), squeeze=False)
    for i, target in enumerate(targets):
        draw_panel(axes[i // ncols][i % ncols], target, paper, big, runs, xmax)
    for j in range(len(targets), nrows * ncols):
        axes[j // ncols][j % ncols].axis("off")

    h = legend_handles(runs, big)
    # matplotlib fills legend columns top-to-bottom, so with the handle order
    # above, 3 columns give: methods | methods | paper/this work.
    fig.legend(handles=h, loc="upper center", ncol=min(len(h), legend_cols),
               frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    path = f"{outstem}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight")
    print(f"wrote {path}")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--paper", default="paper_fig21_22_digitized.csv")
    ap.add_argument("--ours", default=None,
                    help="big-run per-candidate csv (optional)")
    ap.add_argument("--runs", nargs="*", default=[],
                    help="one sample.csv-format file per independent run")
    ap.add_argument("--out", default="fig21_22_overlay")
    ap.add_argument("--ncols", type=int, default=3,
                    help="panels across the figure (default 3)")
    ap.add_argument("--legend-cols", type=int, default=3,
                    help="columns in the legend (default 3)")
    ap.add_argument("--zoom-max", type=float, default=6.0)
    args = ap.parse_args()

    paper = with_origin(load_paper(args.paper))
    to_target = make_target_canon(paper.target.unique())

    big = with_origin(load_big_run(args.ours, to_target)) if args.ours else None
    runs = load_runs(args.runs, to_target)

    arms = {}
    for r in runs:
        arms.setdefault(r["arm"], []).append(r["name"])
    for arm, names in sorted(arms.items()):
        print(f"arm {arm}: {len(names)} run(s) - {', '.join(names)}")

    run_targets = sorted({t for r in runs for t in r["data"].target.unique()})
    covered = sorted(set(run_targets)
                     | (set(big.target.unique()) if big is not None else set()))
    print(f"our data covers {len(covered)} of {paper.target.nunique()} targets: "
          f"{', '.join(covered) if covered else 'none'}")
    if run_targets:
        print(f"repeated runs on {len(run_targets)}: {', '.join(run_targets)}")

    # Easy and hard targets share one figure, and a panel is only worth drawing
    # where we have a result of our own to put against the paper's curve.
    if big is not None:
        panels = sorted(set(big.target.unique()))
    else:
        panels = sorted(set(run_targets) or set(paper.target.unique()))
    print(f"drawing {len(panels)} panels: {', '.join(panels)}")
    draw_grid(paper, big, runs, panels, args.out,
              ncols=args.ncols, legend_cols=args.legend_cols)


if __name__ == "__main__":
    main()

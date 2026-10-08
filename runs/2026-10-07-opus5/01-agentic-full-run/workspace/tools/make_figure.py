#!/usr/bin/env python3
"""Build the success-vs-compute figure locally from the corrected curve points.

Run:  python make_figure.py <curve_points_corrected.csv> <outdir>

Why locally: connector.py fetch returns only a job's stdout, not arbitrary files, so a PNG written
to cluster scratch cannot be retrieved. The cluster job emits the point data to stdout and the
figure is rebuilt here, in the workspace where the report lives.

Figure contract, from the brief:
  - one panel per target; x = cumulative GPU-hours, y = unique successes
  - all five search categories overlaid, legend naming each; category 5 labelled repo-internal
  - a method with zero successes stays visible as a flat series at zero, never omitted
  - panels labelled with target name and difficulty tier
  - no baseline series plotted, shaded or annotated: there is no baseline data this cycle
  - points at ACTUAL per-sequence completion instants, not binned

Colour, per the dataviz procedure (form -> colour -> VALIDATE -> marks):
  Okabe-Ito, validated with scripts/validate_palette.js --pairs all:
    PASS lightness band, PASS chroma floor, PASS normal-vision floor (worst dE 15.6),
    WARN CVD separation (worst #CC79A7<->#009E73 dE 7.6 deutan, inside the 6-8 floor band),
    WARN contrast vs surface (#CC79A7 2.98, #E69F00 2.19).
  Three alternatives were tested and all FAILED harder (CVD dE 1.6-2.5, normal-vision dE 9.9-11.7),
  so Okabe-Ito is kept and the required relief supplied:
    - secondary encoding: a distinct dash pattern per series (makes the 6-8 band legal)
    - a direct end label on every series, so identity is never colour-alone
    - the underlying table printed beside every panel in the report (contrast relief)
"""
from __future__ import annotations
import sys, pathlib
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SURFACE = "#fcfcfb"
INK, INK2, INK3 = "#1a1a1a", "#4a4a4a", "#8a8a8a"

TIER = {"33_TrkA": ("TrkA", "easy"), "04_IFNAR2": ("IFNAR2", "medium"), "36_VEGFA": ("VEGFA", "hard")}
PANEL_ORDER = ["33_TrkA", "04_IFNAR2", "36_VEGFA"]

# Fixed order, never cycled. Colour follows the method, identically in every panel.
METHODS = [
    ("1 independent sampling",                    "#0072B2", (0, ()),            "indep"),
    ("2 beam search",                             "#D55E00", (0, (6, 2)),        "beam"),
    ("3 steered resampling (FK)",                 "#009E73", (0, (1, 1.6)),      "FK"),
    ("4 tree search (MCTS)",                      "#CC79A7", (0, (7, 2, 1, 2)),  "MCTS"),
    ("5 model-seeded refinement (repo-internal)", "#E69F00", (0, (3, 1.6)),      "refine"),
]

CAPTION = (
    "Steps at actual per-sequence refold completion instants, not binned. The flat prefix is the "
    "batch-granular generation phase, before any evaluation begins.\n"
    "A method that found nothing stays on the plot at zero. x is MEASURED productive compute "
    "(generation + evaluation, from the repo's own timers); runs that timed out in the unused "
    "analyze stage were CHARGED more - see the matched-budget table.\n"
    "No baseline series: BindCraft / BoltzDesign1 / AlphaDesign were not run this cycle."
)


def build(csv_path: str, outdir: str) -> list[str]:
    df = pd.read_csv(csv_path)
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    written = []

    for cat, catname in (("self", "native sequence (model's own, no redesign)"),
                         ("mpnn", "ProteinMPNN redesign, 8 sequences per candidate")):
        d_all = df[df.category == cat]
        tasks = [t for t in PANEL_ORDER if t in set(d_all.task)]
        if not tasks:
            continue

        ymax = max(1, int(d_all.cum_unique_successes.max()))
        fig, axes = plt.subplots(1, len(tasks), figsize=(5.5 * len(tasks), 4.6),
                                 squeeze=False, sharey=True)
        fig.patch.set_facecolor(SURFACE)

        for ax, task in zip(axes[0], tasks):
            ax.set_facecolor(SURFACE)
            name, tier = TIER[task]
            d = d_all[d_all.task == task]
            ends = []
            for label, colour, dash, short in METHODS:
                dm = d[d.method == label].sort_values("gpu_hours_at_point")
                if dm.empty:
                    continue
                x = np.concatenate([[0.0], dm.gpu_hours_at_point.values])
                y = np.concatenate([[0], dm.cum_unique_successes.values])
                ax.step(x, y, where="post", label=label, color=colour,
                        linewidth=2.0, linestyle=dash, solid_capstyle="round")
                ends.append((float(x[-1]), int(y[-1]), colour, short))

            # Direct end labels, nudged apart vertically so collisions stay readable.
            # The nudged y (ly) is what the annotation is placed at; placing it at the raw
            # value was the bug that produced overlapping labels such as "FK8efine 8".
            ends.sort(key=lambda e: e[1])
            last_y = -1e9
            step = max(ymax * 0.062, 0.5)
            for ex, ey, colour, short in ends:
                ly = ey if (ey - last_y) >= step else last_y + step
                last_y = ly
                ax.annotate(f"{short} {ey}", xy=(ex, ly), xytext=(5, 0),
                            textcoords="offset points", va="center", ha="left",
                            fontsize=7.5, color=colour, annotation_clip=False)

            ax.set_title(f"{name}  ·  {tier}", fontsize=11, color=INK, pad=8)
            ax.set_xlabel("cumulative GPU-hours (generation + evaluation, measured)",
                          fontsize=8.5, color=INK2)
            ax.grid(True, alpha=0.18, linewidth=0.6, color=INK3)
            ax.set_axisbelow(True)
            ax.tick_params(labelsize=8, colors=INK2)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            for s in ("left", "bottom"):
                ax.spines[s].set_color(INK3)
                ax.spines[s].set_linewidth(0.8)
            ax.set_xlim(0, ax.get_xlim()[1] * 1.22)

        axes[0][0].set_ylabel("unique successes (TM-align clusters, TM >= 0.5)",
                              fontsize=9, color=INK2)
        axes[0][0].set_ylim(0, ymax * 1.26 + 0.8)
        axes[0][0].legend(fontsize=7.5, loc="upper left", frameon=False,
                          labelcolor=INK2, handlelength=3.2)
        fig.suptitle(f"Unique successes vs cumulative GPU-hours — {catname}",
                     fontsize=11.5, color=INK, y=0.985)
        fig.text(0.5, 0.932, CAPTION, ha="center", va="top", fontsize=7.4, color=INK3)
        fig.tight_layout(rect=(0, 0, 1, 0.865))
        p = out / f"curve_{cat}.png"
        fig.savefig(p, dpi=170, facecolor=SURFACE)
        plt.close(fig)
        written.append(str(p))
    return written


if __name__ == "__main__":
    for w in build(sys.argv[1], sys.argv[2]):
        print("wrote", w)

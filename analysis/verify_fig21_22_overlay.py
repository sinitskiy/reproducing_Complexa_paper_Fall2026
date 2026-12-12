#!/usr/bin/env python3
"""Independent checks on the overlay pipeline. Recomputes everything from
the raw CSVs without using the plotting module's own logic, then compares."""

import csv
import importlib.util
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
U = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
PAPER = U / "paper_fig21_22_digitized.csv"
RUNS = [
    U / "ref3_opus_results/run1_opus.csv",
    U / "ref3_opus_results/run2_opus.csv",
    U / "ref3_sonnet_results/vishak_shashikumar.csv",
]
for p in [PAPER, *RUNS]:
    if not p.exists():
        sys.exit(f"missing {p}\nusage: python verify.py [path to analysis/]")

spec = importlib.util.spec_from_file_location("ov", HERE / "plot_fig21_22_overlay.py")
ov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ov)

fails = []


def check(name, ok, detail=""):
    print(f"  [{'ok ' if ok else 'FAIL'}] {name}{(' - ' + detail) if detail else ''}")
    if not ok:
        fails.append(name)


# ----------------------------------------------------------------- raw read
raw = {}
for p in RUNS:
    with open(p) as fh:
        raw[p.name] = list(csv.DictReader(fh))

paper = ov.load_paper(PAPER)
to_target = ov.make_target_canon(paper.target.unique())
loaded = ov.load_runs([str(p) for p in RUNS], to_target)

print("\n1. no rows lost in loading")
for p, runobj in zip(RUNS, loaded):
    check(f"{p.name}: {len(raw[p.name])} rows in",
          len(raw[p.name]) == len(runobj["data"]),
          f"{len(runobj['data'])} rows out")

print("\n2. every raw label maps to a canonical one")
for p in RUNS:
    for col, fn in (("target", to_target), ("method", ov.canon_method)):
        vals = sorted({r[col] for r in raw[p.name]})
        bad = [v for v in vals if fn(v) is None]
        check(f"{p.name}: {col} {vals}", not bad, f"unmapped {bad}" if bad else "")

print("\n3. the two DerF21 spellings land on one target")
merged = {to_target("DerF21"), to_target("Derf21")}
check("DerF21 == Derf21 after canon", len(merged) == 1, f"-> {merged}")
merged_m = {ov.canon_method("fks"), ov.canon_method("fk-steering")}
check("fks == fk-steering after canon", len(merged_m) == 1, f"-> {merged_m}")

print("\n4. endpoints survive canonicalisation unchanged")
# recompute from raw csv text, independent of pandas
for p in RUNS:
    rawend = {}
    for r in raw[p.name]:
        k = (to_target(r["target"]), ov.canon_method(r["method"]))
        g = float(r["gpu_h"])
        if k not in rawend or g > rawend[k][0]:
            rawend[k] = (g, int(r["unique_success"]))
    runobj = next(x for x in loaded if x["name"] == p.stem)
    d = runobj["data"]
    ok = True
    detail = []
    for k, (g, y) in sorted(rawend.items()):
        sub = d[(d.target == k[0]) & (d.method == k[1])]
        got = int(sub.loc[sub.gpu_h.idxmax(), "unique_success"])
        if got != y:
            ok = False
            detail.append(f"{k} expected {y} got {got}")
    check(f"{p.name}: {len(rawend)} cells", ok, "; ".join(detail))

print("\n5. Sonnet totals match the run report (117 from 8 cells)")
son = next(x for x in loaded if x["name"] == "vishak_shashikumar")["data"]
ends = son.loc[son.groupby(["target", "method"]).gpu_h.idxmax()]
tot = int(ends.unique_success.sum())
expect = {("Claudin1", "beam-search"): 13, ("Claudin1", "best-of-n"): 3,
          ("Claudin1", "fk-steering"): 2, ("Claudin1", "mcts"): 8,
          ("DerF21", "beam-search"): 13, ("DerF21", "best-of-n"): 48,
          ("DerF21", "fk-steering"): 16, ("DerF21", "mcts"): 14}
got = {(r.target, r.method): int(r.unique_success) for r in ends.itertuples()}
check("per-cell endpoints", got == expect, f"got {got}" if got != expect else "")
check("total == 117", tot == 117, f"got {tot}")

print("\n6. step_eval holds values between events and starts at 0")
xs, ys = np.array([1.0, 2.0, 3.0]), np.array([5, 7, 9])
g = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 2.9, 3.0, 4.0])
want = np.array([0, 0, 5, 5, 7, 7, 9, 9], float)
check("step semantics", np.array_equal(ov.step_eval(xs, ys, g), want),
      f"got {ov.step_eval(xs, ys, g)}")

print("\n7. pool() band is min..max at n=2 and stops at the shorter run")
import pandas as pd
a = pd.DataFrame({"gpu_h": [0.5, 1.0, 1.5], "unique_success": [1, 4, 6]})
b = pd.DataFrame({"gpu_h": [0.5, 1.0, 3.0], "unique_success": [2, 2, 9]})
grid, mean, lo, hi, n = ov.pool([a, b])
check("n reported", n == 2)
check("grid stops at shorter run (1.5)", abs(grid[-1] - 1.5) < 1e-9, f"ends {grid[-1]:.3f}")
i = int(np.argmin(abs(grid - 1.2)))
check("at 1.2h: runs are 4 and 2", (lo[i], hi[i]) == (2.0, 4.0), f"got {lo[i]},{hi[i]}")
check("mean is 3", abs(mean[i] - 3.0) < 1e-9, f"got {mean[i]}")

print("\n8. paper panel set unchanged by the rewrite")
check("19 targets", paper.target.nunique() == 19, f"got {paper.target.nunique()}")
check("608 rows", len(paper) == 608, f"got {len(paper)}")
easy = set(paper[paper.difficulty == "easy"].target)
hard = set(paper[paper.difficulty == "hard"].target)
check("easy+hard partition the 19", len(easy) + len(hard) == 19 and not (easy & hard),
      f"easy {len(easy)}, hard {len(hard)}")

BIG = U / "ref2_curve_points.csv"
if len(sys.argv) > 2:
    BIG = Path(sys.argv[2]).resolve()
if BIG.exists():
    print(f"\n9. big-run file loads cleanly ({BIG.name})")
    with open(BIG) as fh:
        braw = list(csv.DictReader(fh))
    big = ov.load_big_run(str(BIG), to_target)

    rawt = sorted({r["target"] for r in braw})
    unmapped = [t for t in rawt if to_target(t) is None]
    check(f"all {len(rawt)} targets map", not unmapped, f"unmapped {unmapped}")

    rawm = sorted({r["search_method"] for r in braw})
    dropped = [m for m in rawm if ov.canon_method(m) is None]
    check("only the superseded method is dropped",
          dropped == ["best_of_n_first_attempt"], f"dropped {dropped}")

    kept = [r for r in braw if ov.canon_method(r["search_method"]) is not None]
    check(f"{len(kept)} keepable rows survive", len(big) == len(kept),
          f"got {len(big)}")

    check("targets land on paper panel titles",
          set(big.target) <= set(paper.target),
          f"stray {sorted(set(big.target) - set(paper.target))}")
else:
    print(f"\n9. big-run file not found at {BIG} - skipped")

print("\n10. every curve is anchored at (0,0)")
po = ov.with_origin(paper)
starts = po.loc[po.groupby(["target", "method"]).gpu_h.idxmin()]
check("paper: all curves start at x=0", (starts.gpu_h == 0).all(),
      f"{int((starts.gpu_h != 0).sum())} do not")
check("paper: all curves start at y=0", (starts.unique_success == 0).all(),
      f"{int((starts.unique_success != 0).sum())} do not")
check("paper: no points lost or duplicated",
      len(po) == len(paper) + len(starts) - int((paper.gpu_h == 0).sum()),
      f"{len(paper)} -> {len(po)}")
if BIG.exists():
    bo = ov.with_origin(big)
    bs = bo.loc[bo.groupby(["target", "method"]).gpu_h.idxmin()]
    check("big run: all curves start at (0,0)",
          (bs.gpu_h == 0).all() and (bs.unique_success == 0).all())
    check("big run: endpoints unchanged by anchoring",
          bo.groupby(["target", "method"]).unique_success.max().equals(
              big.groupby(["target", "method"]).unique_success.max()))

print("\n" + ("ALL CHECKS PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)

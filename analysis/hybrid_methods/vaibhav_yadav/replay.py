import csv, collections

import os
CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "..", "..", "ref2_curve_points.csv")

def load(path=CSV):
    """curves[(target, method)] = sorted list of (gpu_hours, unique_successes)."""
    curves = collections.defaultdict(list)
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["search_method"] == "best_of_n_first_attempt":
                continue                      # superseded rerun, not a real arm
            if r["clustering_present"] != "True":
                continue                      # uncounted: inflated vs clustered points
            curves[(r["target"], r["search_method"])].append(
                (float(r["cum_gpu_hours"]), int(r["cum_unique_successes_draw0"]))
            )
    for k in curves:
        curves[k].sort()
    return curves

def at(curve, budget):
    """Successes achieved by `budget` GPU-hours: last MEASURED point at or before it.

    Step lookup, not interpolation. The curve is a record of observations at
    irregular intervals; a value between two points was never measured, and
    inventing one would fabricate data. Stepping is also the conservative
    choice -- it never credits a method with a success before it was seen.
    """
    best = 0
    for h, s in curve:
        if h <= budget:
            best = s
        else:
            break
    return best

def horizon(curve):
    return curve[-1][0] if curve else 0.0

if __name__ == "__main__":
    curves = load()
    targets = sorted({t for (t, m) in curves})
    print(f"{'target':<14}{'shared_h':>9}{'BoN@2':>7}{'beam@2':>8}"
          f"{'BoN@4':>7}{'beam@4':>8}{'BoN@H':>7}{'beam@H':>8}  winner@H")
    wins = collections.Counter()
    for t in targets:
        bon, beam = curves.get((t, "best_of_n")), curves.get((t, "beam_search"))
        if not bon or not beam:
            print(f"{t:<14}  -- missing an arm --")
            continue
        H = min(horizon(bon), horizon(beam))   # compare only where both ran
        b4, m4 = at(bon, 4), at(beam, 4)
        bH, mH = at(bon, H), at(beam, H)
        w = "best_of_n" if bH > mH else ("beam" if mH > bH else "tie")
        wins[w] += 1
        print(f"{t:<14}{H:>9.2f}{at(bon,2):>7}{at(beam,2):>8}"
              f"{b4:>7}{m4:>8}{bH:>7}{mH:>8}  {w}")
    print("\nwinner at shared horizon:", dict(wins))

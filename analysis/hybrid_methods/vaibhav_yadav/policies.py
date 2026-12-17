from replay import load, at, horizon

curves = load()
targets = sorted({t for (t, m) in curves})

def run(target, probe, thresh, T):
    """Probe with best-of-N to `probe`h; stay or switch for the remaining budget.

    On a switch, beam restarts from zero and gets (T - probe) hours of its own
    curve. Probe successes are kept (Neel's rule 1: the probe counts).
    Returns (lower, upper) -- see the union note.
    """
    bon, beam = curves[(target, "best_of_n")], curves[(target, "beam_search")]
    p = at(bon, probe)
    if p >= thresh:
        v = at(bon, T)                 # stayed: one method, no union issue
        return v, v
    b = at(beam, T - probe)
    # Cross-method union is not computable: clusters are namespaced per cell
    # and the source structures are unreadable. Bracket it instead.
    return max(p, b), p + b

print(f"{'target':<14}{'T':>6}{'pureBoN':>9}{'pureBeam':>10}"
      f"{'Neel(4h,16)':>22}{'ours(1.5h,12)':>22}")
tot = {k: [0, 0] for k in ["bon", "beam", "neel", "ours"]}
for t in targets:
    bon, beam = curves[(t, "best_of_n")], curves[(t, "beam_search")]
    T = min(horizon(bon), horizon(beam))
    pb, pm = at(bon, T), at(beam, T)
    nl, nu = run(t, 4.0, 16, T)
    ol, ou = run(t, 1.5, 12, T)
    tot["bon"][0] += pb; tot["bon"][1] += pb
    tot["beam"][0] += pm; tot["beam"][1] += pm
    tot["neel"][0] += nl; tot["neel"][1] += nu
    tot["ours"][0] += ol; tot["ours"][1] += ou
    print(f"{t:<14}{T:>6.2f}{pb:>9}{pm:>10}{f'{nl}-{nu}':>22}{f'{ol}-{ou}':>22}")
print(f"\n{'TOTAL':<14}{'':>6}{tot['bon'][0]:>9}{tot['beam'][0]:>10}"
      f"{f'{tot[chr(110)+chr(101)+chr(101)+chr(108)][0]}-{tot[chr(110)+chr(101)+chr(101)+chr(108)][1]}':>22}"
      f"{f'{tot[chr(111)+chr(117)+chr(114)+chr(115)][0]}-{tot[chr(111)+chr(117)+chr(114)+chr(115)][1]}':>22}")

def write_csv(path="results_per_target.csv"):
    import csv
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["target","budget_gpu_h","pure_best_of_n","pure_beam",
                    "neel_probe4_th16_low","neel_probe4_th16_high",
                    "ours_probe1.5_th12_low","ours_probe1.5_th12_high",
                    "truth_best_method","bon_at_probe_1.5h"])
        for t in sorted({t for (t, m) in curves}):
            bon, beam = curves[(t,"best_of_n")], curves[(t,"beam_search")]
            T = min(horizon(bon), horizon(beam))
            pb, pm = at(bon,T), at(beam,T)
            nl, nu = run(t, 4.0, 16, T)
            ol, ou = run(t, 1.5, 12, T)
            tr = "tie" if pb==pm else ("best_of_n" if pb>pm else "beam_search")
            w.writerow([t, f"{T:.2f}", pb, pm, nl, nu, ol, ou, tr, at(bon,1.5)])
    print("wrote", path)

write_csv()

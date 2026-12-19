from replay import load, at, horizon

curves = load()
targets = sorted({t for (t, m) in curves})

truth = {}
for t in targets:
    bon, beam = curves[(t, "best_of_n")], curves[(t, "beam_search")]
    H = min(horizon(bon), horizon(beam))
    truth[t] = ("tie" if at(bon, H) == at(beam, H)
                else "best_of_n" if at(bon, H) > at(beam, H) else "beam")

print(f"{'probe_h':>8}{'thresh':>8}{'correct':>9}{'wrong':>7}   wrong targets")
for probe in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]:
    best = None
    for thresh in range(0, 60):
        ok, bad = 0, []
        for t in targets:
            call = "best_of_n" if at(curves[(t, "best_of_n")], probe) >= thresh else "beam"
            if truth[t] == "tie" or call == truth[t]:
                ok += 1
            else:
                bad.append(t)
        if best is None or ok > best[1]:
            best = (thresh, ok, bad)
    th, ok, bad = best
    print(f"{probe:>8.1f}{th:>8}{ok:>9}{13-ok:>7}   {', '.join(bad) if bad else '-'}")

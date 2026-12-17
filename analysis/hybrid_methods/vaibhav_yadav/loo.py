from replay import load, at, horizon

curves = load()
targets = sorted({t for (t, m) in curves})
truth = {}
for t in targets:
    bon, beam = curves[(t, "best_of_n")], curves[(t, "beam_search")]
    H = min(horizon(bon), horizon(beam))
    truth[t] = ("tie" if at(bon, H) == at(beam, H)
                else "best_of_n" if at(bon, H) > at(beam, H) else "beam")
decided = [t for t in targets if truth[t] != "tie"]

def fit(train, probe):
    """Pick the threshold maximizing accuracy on `train`; tie-break to the midpoint."""
    scores = []
    for th in range(0, 60):
        ok = sum(("best_of_n" if at(curves[(t,"best_of_n")], probe) >= th else "beam") == truth[t]
                 for t in train)
        scores.append((ok, th))
    best = max(s for s, _ in scores)
    ths = [th for s, th in scores if s == best]
    return ths[len(ths)//2]

for probe in [1.0, 1.5, 2.0, 4.0]:
    ok, bad, used = 0, [], []
    for held in decided:
        th = fit([t for t in decided if t != held], probe)
        used.append(th)
        call = "best_of_n" if at(curves[(held,"best_of_n")], probe) >= th else "beam"
        if call == truth[held]: ok += 1
        else: bad.append(f"{held}(th={th})")
    print(f"probe={probe}h  LOO accuracy {ok}/{len(decided)}  "
          f"thresholds {min(used)}-{max(used)}  {'wrong: '+', '.join(bad) if bad else ''}")

#!/usr/bin/env python3
"""Archive the pairwise TM-score matrix that the unique-success counts rest on.

`analysis/Analysis_of_AI_results.md` open item 2:

    Pairwise TM-score matrix not archived. Required for independent recomputation of
    unique-success counts by a second party.

`analysis/score_and_cluster.py` computes every pair, uses each one once to decide a union,
and then drops it. Only the resulting cluster list is written. So the published unique
counts cannot be checked by anyone who does not re-run TM-align themselves, and re-running
it is exactly what an independent check is supposed to avoid depending on.

This writes the matrix out. It deliberately does NOT re-implement the collapse rule from
scratch: it reproduces score_and_cluster.py's own selection and union-find, then checks the
clusters it derives against the `unique_successes.csv` already in the repository. A matrix
that does not reproduce the published count is worse than no matrix, so a mismatch is an
error here rather than a note.

Every pair is recorded, not only the linked ones. The ones below the threshold are what let
a reader see how close the rule came to merging two clusters, which a list of links cannot
show.

Usage:
    python3 archive_tm_matrix.py --scored <root> --tmalign <path> --out <dir>
"""
from __future__ import annotations

import argparse
import csv
import itertools
import pathlib
import re
import subprocess
import sys

TM_MIN = 0.50          # CLUSTERING_PREREGISTRATION.md, same constant as score_and_cluster.py
TARGETS = ["TrkA", "IFNAR2", "VEGFA"]
TOOLS = ["alphadesign", "bindcraft", "boltzdesign1"]
CATEGORIES = ["mpnn", "self"]


def tm_pair(tmalign: str, a: pathlib.Path, b: pathlib.Path) -> tuple[float, ...] | None:
    """Both normalisations plus the one the rule uses.

    Copied from score_and_cluster.py rather than imported, because that file lives in a
    different run directory and importing it would make this script's result depend on
    which checkout is on sys.path. The rule is: TM-align reads only the FIRST chain, the
    binder is first by the chain-order invariant, and the registered score is the one
    normalised by the SHORTER chain, which is the larger of the two reported values.
    """
    r = subprocess.run([tmalign, str(a), str(b)], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    scores = [float(m.group(1)) for m in re.finditer(r"TM-score=\s*([0-9.]+)", r.stdout)]
    if len(scores) < 2:
        return None
    return scores[0], scores[1], max(scores)


def structures_for(scored: pathlib.Path, target: str, tool: str,
                   cat: str) -> tuple[list[pathlib.Path], int, int]:
    """The passing structures, selected exactly as score_and_cluster.py selects them."""
    sf = scored / target / tool / "summary" / cat / "per_sequence.csv"
    if not sf.is_file():
        return [], 0, 0
    rows = list(csv.DictReader(sf.open(encoding="utf-8")))
    passing = [r for r in rows
               if str(r.get("_pass", "")).strip().lower() in ("true", "1", "yes")]
    pdbdir = scored / target / tool / "pdb"
    pdbs = sorted(pdbdir.glob("*.pdb")) if pdbdir.is_dir() else []
    found: dict = {}
    for r in passing:
        tag = r.get("description", "")
        hit = next((p for p in pdbs if p.stem in tag or tag in p.stem), None)
        if hit:
            found.setdefault(hit, []).append(tag)
    return sorted(found), len(rows), len(passing)


def published_count(scored: pathlib.Path, target: str, tool: str, cat: str) -> int | None:
    u = scored / target / tool / "summary" / cat / "unique_successes.csv"
    if not u.is_file():
        return None
    return sum(1 for _ in csv.DictReader(u.open(encoding="utf-8")))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--scored", required=True)
    ap.add_argument("--tmalign", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    scored = pathlib.Path(args.scored)
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if not pathlib.Path(args.tmalign).is_file():
        print(f"FATAL: TM-align not at {args.tmalign}")
        return 4

    rows_out = []
    index_out = []
    mismatches = []

    for target in TARGETS:
        for tool in TOOLS:
            for cat in CATEGORIES:
                label = f"{target}/{tool}/{cat}"
                files, n_rows, n_pass = structures_for(scored, target, tool, cat)
                pub = published_count(scored, target, tool, cat)
                if n_rows == 0:
                    continue

                if not files:
                    # Nothing passed, or nothing matched a structure. Either way there are
                    # no pairs. Recorded so the archive says so instead of staying silent.
                    print(f"{label:34s} rows={n_rows:4d} pass={n_pass:3d} "
                          f"structures=0 pairs=0 derived=0 published={pub}")
                    index_out.append({"category": label, "rows": n_rows, "passing": n_pass,
                                      "structures": 0, "pairs": 0, "linked_pairs": 0,
                                      "derived_clusters": 0, "published_clusters": pub,
                                      "agrees": "yes" if pub in (0, None) else "NO"})
                    if pub not in (0, None):
                        mismatches.append(f"{label}: derived 0, published {pub}")
                    continue

                parent = {f: f for f in files}

                def find(x):
                    while parent[x] != x:
                        parent[x] = parent[parent[x]]
                        x = parent[x]
                    return x

                linked = 0
                npairs = 0
                for a, b in itertools.combinations(files, 2):
                    tm = tm_pair(args.tmalign, a, b)
                    npairs += 1
                    if tm is None:
                        rows_out.append({"category": label, "structure_a": a.stem,
                                         "structure_b": b.stem, "tm_norm_chain_a": "",
                                         "tm_norm_chain_b": "", "tm_registered": "",
                                         "linked": "ERROR"})
                        continue
                    ta, tb, used = tm
                    is_link = used >= TM_MIN
                    if is_link:
                        parent[find(a)] = find(b)
                        linked += 1
                    rows_out.append({"category": label, "structure_a": a.stem,
                                     "structure_b": b.stem,
                                     "tm_norm_chain_a": f"{ta:.4f}",
                                     "tm_norm_chain_b": f"{tb:.4f}",
                                     "tm_registered": f"{used:.4f}",
                                     "linked": "yes" if is_link else "no"})

                clusters = {}
                for f in files:
                    clusters.setdefault(find(f), []).append(f)
                derived = len(clusters)
                agrees = (pub is None) or (derived == pub)
                if not agrees:
                    mismatches.append(f"{label}: derived {derived}, published {pub}")
                print(f"{label:34s} rows={n_rows:4d} pass={n_pass:3d} "
                      f"structures={len(files):3d} pairs={npairs:4d} linked={linked:4d} "
                      f"derived={derived} published={pub} "
                      f"{'ok' if agrees else '*** MISMATCH ***'}")
                index_out.append({"category": label, "rows": n_rows, "passing": n_pass,
                                  "structures": len(files), "pairs": npairs,
                                  "linked_pairs": linked, "derived_clusters": derived,
                                  "published_clusters": pub,
                                  "agrees": "yes" if agrees else "NO"})

    with (out / "tm_score_matrix.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, lineterminator="\n",
                           fieldnames=["category", "structure_a", "structure_b",
                                       "tm_norm_chain_a", "tm_norm_chain_b",
                                       "tm_registered", "linked"])
        w.writeheader()
        w.writerows(rows_out)
    with (out / "tm_matrix_index.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, lineterminator="\n",
                           fieldnames=["category", "rows", "passing", "structures", "pairs",
                                       "linked_pairs", "derived_clusters",
                                       "published_clusters", "agrees"])
        w.writeheader()
        w.writerows(index_out)

    print(f"\n{len(rows_out)} pairs written to {out / 'tm_score_matrix.csv'}")
    if mismatches:
        print("\nFATAL: the matrix does not reproduce the published counts:")
        for m in mismatches:
            print(f"  {m}")
        print("A matrix that disagrees with the number it is meant to support is not an")
        print("archive of that number. Reporting this as a failure rather than shipping it.")
        return 5
    print("every category reproduces its published unique count")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

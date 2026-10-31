#!/usr/bin/env python3
"""Group every invocation measured this week by node and by configuration.

findings/CAN_AMORTIZE_PER_PAIR_COST.md, as pushed in 281dc85e, blamed a two-to-threefold
difference in invocation time on "two software environments". Jobs 11512852 and 11513040 ran
out of the SAME venv on two different nodes and show it is the node, so that sentence needs
replacing and this is the table that replaces it.

Only REP=1 invocations are compared, and each job's first invocation is dropped, because the
cold file cache those three jobs established makes a first call uninterpretable.

Usage:  python by_node.py raw/
"""
from __future__ import annotations

import pathlib
import re
import statistics
import sys

# (job, node, how the invocations are labelled in that job's stdout). Nodes from
# `sacct -X --format=JobID,NodeList`, and each job's own stdout prints `node=$(hostname)` on
# its header line, so the two can be checked against each other without trusting this table.
JOBS = [
    (11510388, "d4055", "fixedcost"),
    (11511143, "d4052", "fixedcost"),
    (11511144, "d4052", "fixedcost"),
    (11512852, "d4053", "jaxcache"),
    (11513040, "d4055", "nodecfg"),
]

FC = re.compile(r"FC phase=(\S+) rep=(\d+) seed=(\d+) wall=(\d+)s")
JC = re.compile(r"JC phase=(\S+) seed=(\d+) wall=(\d+)s rc=\d+ cache=(\S+) files=\S+ use=(\S+)")
NC = re.compile(r"NC phase=(\S+) seed=(\d+) reward=(\S+) wall=(\d+)s rc=\d+ use=(\S+)")


def parse(path: pathlib.Path, kind: str) -> list[dict]:
    t = path.read_text(encoding="utf-8", errors="replace")
    out = []
    if kind == "fixedcost":
        for m in FC.finditer(t):
            out.append({"rep": int(m.group(2)), "wall": int(m.group(4)),
                        "reward": "off", "cache": "none", "use": "compare"})
    elif kind == "jaxcache":
        for m in JC.finditer(t):
            out.append({"rep": 1, "wall": int(m.group(3)), "reward": "on",
                        "cache": m.group(4), "use": m.group(5)})
    else:
        for m in NC.finditer(t):
            out.append({"rep": 1, "wall": int(m.group(4)), "reward": m.group(3),
                        "cache": "none", "use": m.group(5)})
    for i, r in enumerate(out):
        r["first"] = (i == 0)
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
    rows = []
    for jid, node, kind in JOBS:
        p = next((c for c in (root / f"fixedcost_{jid}.out", root / f"jaxcache_{jid}.out",
                              root / f"nodecfg_{jid}.out") if c.is_file()), None)
        if p is None:
            print(f"WARNING: no stdout found for {jid}")
            continue
        for r in parse(p, kind):
            r.update(job=jid, node=node)
            rows.append(r)

    usable = [r for r in rows
              if not r["first"] and r["rep"] == 1 and r["use"] not in ("discard", "populate")]
    print(f"{len(rows)} invocations parsed, {len(usable)} usable "
          "(REP=1, not a job's first, not a discard or a cache-populating call)\n")

    print("BY NODE, reward model ON -- the configuration that does the most work")
    for node in sorted({r["node"] for r in usable if r["reward"] == "on"}):
        w = sorted(r["wall"] for r in usable if r["node"] == node and r["reward"] == "on")
        print(f"  {node}  n={len(w)}  {w}  median {statistics.median(w):.0f} s")

    print("\nBY NODE, reward model OFF")
    for node in sorted({r["node"] for r in usable if r["reward"] == "off"}):
        w = sorted(r["wall"] for r in usable if r["node"] == node and r["reward"] == "off")
        print(f"  {node}  n={len(w):2d}  {w}  median {statistics.median(w):.0f} s")

    print("\nWITHIN ONE JOB on one node, minutes apart -- the only clean read of the")
    print("configuration effect (job 11513040, d4055):")
    for rw in ("on", "off"):
        w = sorted(r["wall"] for r in usable if r["job"] == 11513040 and r["reward"] == rw)
        print(f"  reward {rw:3s}  {w}  median {statistics.median(w):.0f} s")
    on = statistics.median([r["wall"] for r in usable
                            if r["job"] == 11513040 and r["reward"] == "on"])
    off = statistics.median([r["wall"] for r in usable
                             if r["job"] == 11513040 and r["reward"] == "off"])
    print(f"  the AF2 reward model costs {on - off:+.0f} s per invocation, which is the")
    print("  direction physics requires and the OPPOSITE of what the cross-node comparison")
    print("  in commit 281dc85e appeared to show.")

    print("\nJAX COMPILATION CACHE (job 11512852, d4053, reward on):")
    for c in ("set", "none"):
        w = sorted(r["wall"] for r in usable if r["job"] == 11512852 and r["cache"] == c)
        print(f"  cache {c:4s}  {w}  median {statistics.median(w):.0f} s")
    cs = statistics.median([r["wall"] for r in usable
                            if r["job"] == 11512852 and r["cache"] == "set"])
    cn = statistics.median([r["wall"] for r in usable
                            if r["job"] == 11512852 and r["cache"] == "none"])
    print(f"  the cache saves {cn - cs:.0f} s per invocation, {(cn - cs) / cn * 100:.0f}%.")
    print("  The cached calls were interleaved with the uncached ones, so a warm-up drift")
    print("  over the job cannot produce this.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

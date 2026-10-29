#!/usr/bin/env python3
"""Put the emission modules on the cluster, where a job can import them.

    python eval/stage_to_cluster.py            # push emit.py
    python eval/stage_to_cluster.py --dry-run  # say what would be pushed

`connector.py submit` stages exactly one file: the job script itself
(`runners/hpc.py:138`). There is no way to send a module alongside it, so a job
cannot `import emit` unless something puts it there first.

This is that something, and it is deliberately thin. It uses the connector's
own `_put`, which is the same call `submit` uses, so nothing new is being
invented and the submodule is not modified. If this proves out, the right home
for it is a `connector.py stage` verb — at which point this file goes away.

Pushed to $HOME/hpcjobs/lib/, which the job script puts on PYTHONPATH.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONNECTOR = HERE.parent / "agenticAI_with_GPUs" / "compute"
# One file. runspec.py was merged into emit.py so a job cannot import a stale
# schema alongside a fresh writer; the repo keeps runspec.py only as a local
# shim for validate.py and is not staged.
MODULES = ("emit.py",)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--remote-dir", default=None,
                    help="default: <project_dir>/lib on the cluster")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    missing = [m for m in MODULES if not (HERE / m).is_file()]
    if missing:
        print(f"missing locally: {', '.join(missing)}", file=sys.stderr)
        return 2
    if not (CONNECTOR / "connector.py").is_file():
        print(f"no connector at {CONNECTOR}", file=sys.stderr)
        return 2

    sys.path.insert(0, str(CONNECTOR))
    from connector import load_runner           # noqa: E402

    be = load_runner(None)
    # project_dir is assigned in connect(), not __init__ (runners/hpc.py:54), so
    # reading it off the runner raises before a connection exists. The config is
    # the same source connect() uses, and reading it needs no network, which
    # keeps --dry-run offline.
    project_dir = be.cfg.get("project_dir", "$HOME/hpcjobs")
    remote_dir = args.remote_dir or f"{project_dir}/lib"

    if args.dry_run:
        for m in MODULES:
            print(f"would push {HERE / m}  ->  {remote_dir}/{m}")
        print(f"\nrunner={be.name}  project_dir={project_dir}")
        return 0

    be.connect()
    for m in MODULES:
        target = f"{remote_dir}/{m}"
        be._put(HERE / m, target)               # same call submit uses
        print(f"pushed {m}  ->  {target}")
    print(f"\nPut {remote_dir} on PYTHONPATH in the job script.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

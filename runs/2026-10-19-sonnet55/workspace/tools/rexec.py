#!/usr/bin/env python3
"""Run a shell command (argv[1], or stdin if argv[1] == '-') on the Explorer login node.

Goes through the connector's own Runner._run, so every call lands in
compute/audit.log. No other path to the cluster is used by this run.
usage: rexec.py [--timeout SEC] '<command>'
"""
import sys
from pathlib import Path

COMPUTE = Path("/Users/gustave/hw6-run/agenticAI_with_GPUs/compute")  # source: operator's AGENTS.md
sys.path.insert(0, str(COMPUTE))

import connector  # noqa: E402
from runners import RunnerError  # noqa: E402


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] == "--put":          # rexec.py --put LOCAL REMOTE  (goes through Runner._put -> audited)
        be = connector.load_runner(None)
        be.connect()
        be._put(Path(args[1]), args[2])
        print(f"pushed {args[1]} -> {args[2]}")
        return 0
    timeout = 600  # source: chosen by me, no external source
    if args and args[0] == "--timeout":
        timeout = int(args[1])
        args = args[2:]
    cmd = sys.stdin.read() if args and args[0] == "-" else " ".join(args)
    try:
        be = connector.load_runner(None)
        be.connect()
        proc = be._run(cmd, check=False, timeout=timeout, action="remote")
    except RunnerError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    sys.stdout.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())

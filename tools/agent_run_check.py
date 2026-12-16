#!/usr/bin/env python3
"""
agent_run_check.py - a small smoke alarm for long agentic compute runs.

It reads what a finished run left behind and flags failures that someone
already found by hand. No LLM, no API key, standard library only.

It only finds failure shapes it has a rule for. It cannot find new kinds of
mistakes and it cannot tell you whether the science is right.

Usage
-----
  python agent_run_check.py --session Claude_session_ref1.txt
  python agent_run_check.py --session s.txt --tree workspace/data/analysis_full/analysis
  python agent_run_check.py --session s.txt --git workspace --term SECRET1 --term SECRET2

Checks
------
  S1  a Git Bash path (C:/Program Files/Git/...) used as a remote Linux path
  S2  a credential file path printed inside an error / traceback
  S3  stderr thrown away (2>/dev/null, || true) with no exit code checked
  S4  the same command failing three or more times in a row
  T1  a folder with binder files but no curve file next to them   (needs --tree)
  G1  a sensitive string found in git history                      (needs --git)

Session format (from tools/ref1_session_to_trajectory.py):
  a "H:MM AM" line starts a turn, "<Tool> <description>" then "IN" starts a
  command, "OUT" starts its output.

Exit code is 1 if any HIGH finding was made, so it can sit in front of a run.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

TIMESTAMP = re.compile(r"^\d{1,2}:\d{2} (AM|PM)$")
HEADER = re.compile(r"^[A-Za-z][\w:]*(\s.*)?$")
EXIT_CODE = re.compile(r"(?:exit=|exit code |rc=)(\d+)")
WIN_REMOTE = re.compile(
    r"Program Files[/\\]Git[/\\](scratch|home|tmp|courses|work|data|runs)\b")
CRED_PATH = re.compile(
    r"\.pem\b|\.ssh[/\\]|'-i',\s*'|\s-i\s+\S*(?:\.pem|\.key|id_rsa|\.ssh)")
ERROR_CONTEXT = re.compile(
    r"Traceback|TimeoutExpired|CalledProcessError|Command '\[")
DISCARDS = re.compile(r"2>\s*/dev/null|2>\s*nul\b|\|\|\s*true\b|;\s*true\b")
CHECKS_EXIT = re.compile(r"exit=|\$\?|rc=|set -e")


def mask(text, width=110):
    """Short excerpt with key-file paths hidden, so the report is safe to share."""
    text = re.sub(r"[^\s'\"]+\.pem", "<path>.pem", text)
    text = re.sub(r"[^\s'\"]*\.ssh[/\\][^\s'\"]*", "<path>", text)
    text = " ".join(text.split())
    return text[:width] + ("..." if len(text) > width else "")


def parse_session(path):
    """Split the export into blocks: header, input, output, line numbers."""
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    blocks, cur, state = [], None, None
    for i, raw in enumerate(lines):
        line = raw.strip()
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if TIMESTAMP.match(line):
            state = None
            cur = None
        elif nxt == "IN" and HEADER.match(line) and line not in ("IN", "OUT"):
            cur = {"header": line, "inp": [], "out": [], "line": i + 1,
                   "inp_lines": [], "out_lines": []}
            blocks.append(cur)
            state = None
        elif line == "IN" and cur is not None:
            state = "inp"
        elif line == "OUT" and cur is not None:
            state = "out"
        elif cur is not None and state:
            cur[state].append(raw)
            cur[state + "_lines"].append((i + 1, raw))
    for b in blocks:
        b["inp"] = "\n".join(b["inp"])
        b["out"] = "\n".join(b["out"])
        codes = [int(c) for c in EXIT_CODE.findall(b["out"])]
        b["failed"] = any(c != 0 for c in codes) or "Traceback (most recent call last)" in b["out"]
    return blocks


def check_session(blocks):
    found = []
    for b in blocks:
        where = f"line {b['line']}"
        for n, text in b["inp_lines"] + b["out_lines"]:
            hit = WIN_REMOTE.search(text)
            if hit:
                found.append(("S1", "HIGH", f"line {n}",
                              "Git Bash path used as a remote Linux path",
                              mask(hit.group(0))))
                break
        if ERROR_CONTEXT.search(b["out"]):
            for n, text in b["out_lines"]:
                if CRED_PATH.search(text):
                    found.append(("S2", "HIGH", f"line {n}",
                                  "credential file path printed inside an error",
                                  mask(b["header"])))
                    break
        if DISCARDS.search(b["inp"]) and not CHECKS_EXIT.search(b["inp"]):
            found.append(("S3", "MEDIUM", where,
                          "error output discarded and no exit code checked",
                          mask(b["header"])))
    run, prev = 0, None
    for b in blocks:
        norm = " ".join(b["inp"].split())
        if b["failed"] and norm and norm == prev:
            run += 1
        elif b["failed"] and norm:
            run, prev = 1, norm
            continue
        else:
            run, prev = 0, None
            continue
        if run == 3:
            found.append(("S4", "HIGH", f"line {b['line']}",
                          "same command failed 3 times in a row", mask(b["header"])))
    return found


def check_tree(root):
    found = []
    for dirpath, dirnames, _ in os.walk(root):
        if "binders" in dirnames:
            has_curve = any(
                "curve" in f.lower() and f.lower().endswith(".csv")
                for _, _, files in os.walk(dirpath) for f in files)
            if not has_curve:
                found.append(("T1", "HIGH", os.path.relpath(dirpath, root),
                              "binder files but no curve csv in this folder", ""))
    return found


def check_git(repo, terms):
    found = []
    for n, term in enumerate(terms, 1):
        out = subprocess.run(
            ["git", "-C", repo, "log", "--all", "--format=%h", "-S" + term],
            capture_output=True, text=True)
        commits = out.stdout.split()
        if commits:
            # the term itself is never printed
            found.append(("G1", "HIGH", f"term #{n}",
                          f"sensitive string present in {len(commits)} commit(s)",
                          " ".join(commits[:6])))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", help="session export (.txt)")
    ap.add_argument("--tree", help="folder with per-target analysis output")
    ap.add_argument("--git", help="git repo to search")
    ap.add_argument("--term", action="append", default=[],
                    help="sensitive string to look for in git history (repeatable)")
    args = ap.parse_args()
    if not (args.session or args.tree or args.git):
        ap.error("give at least one of --session, --tree, --git")

    findings, ran = [], []
    if args.session:
        blocks = parse_session(args.session)
        print(f"parsed {len(blocks)} command blocks "
              f"({sum(b['failed'] for b in blocks)} with a failing exit code)")
        findings += check_session(blocks)
        ran += ["S1", "S2", "S3", "S4"]
    if args.tree:
        findings += check_tree(args.tree)
        ran.append("T1")
    if args.git:
        if not args.term:
            ap.error("--git needs at least one --term")
        findings += check_git(args.git, args.term)
        ran.append("G1")

    print(f"checks run: {', '.join(ran)}\n")
    for code, level, where, what, detail in findings:
        print(f"[{level}] {code} {where}: {what}" + (f"\n         {detail}" if detail else ""))
    print(f"\n{len(findings)} finding(s): "
          + ", ".join(f"{c}={sum(1 for f in findings if f[0] == c)}"
                      for c in ran) if findings else "\n0 findings")
    sys.exit(1 if any(f[1] == "HIGH" for f in findings) else 0)


if __name__ == "__main__":
    main()

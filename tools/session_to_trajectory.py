#!/usr/bin/env python3
"""Convert an archived Claude session export into an AgentDebugX trajectory.

Generalises `tools/ref1_session_to_trajectory.py` so it also reads the ref2 export,
whose grammar differs in one way that matters: ref1 prints a clock time above every
assistant turn, ref2 prints none at all.

    ref1  Claude_session_ref1_2026-11-14.txt          4,460 lines, 106 timestamps
    ref2  Claude_session_Takeda_ref2_2026-11-27_partial.txt
                                                      4,101 lines,   0 timestamps

Shared grammar, confirmed by counting markers in each file:

    <H:MM AM|PM>              ref1 only: starts a new assistant turn
    <tool> <description>      a header line, recognised only when the NEXT line is IN
    IN                        everything up to a lone OUT is the tool's input
    OUT                       everything up to the next header (or timestamp) is its output

ref2 holds 103 such blocks, 102 headed `Bash` and one `TaskStop`. Two of the 103 carry a
second lone `OUT` inside the output body; those are left in the output text where they sit.

Timestamps. With no clock lines, ref2's event times are derived from the UTC stamps the run
itself prints in its prose and command output (90 of them, 2026-11-28T03:08Z to
2026-12-04T21:40Z). The clock is the highest stamp seen so far, nudged a second per event to
keep the order strict, and `metadata.timestamps` records that they are derived rather than
exported. ref1 keeps its own clock-line behaviour.

Turn boundaries. ref1's clock lines also say where a tool's output stops and the agent's own
narration starts. ref2 has nothing in that position, and the export carries no other marker:
no indentation, no sentinel, no blank line at the seam. So by default everything between
`OUT` and the next header becomes the tool's output, which parks the agent's narration inside
`tool.result` where rules that scan `agent.step` cannot see it.

`--split-prose` recovers the boundary from the content instead, and its accuracy is measured
rather than assumed. Scored against ref1's clock lines, over 506 labelled lines: precision
0.80, recall 0.69, 0.80 of lines placed correctly; at block level the seam lands exactly in
15 of 37 blocks and within two lines in 25 of 37. That is too weak to be the default. Run
both trajectories and keep the findings that hold in each.

Errors. The `error` field comes from the transcript's own exit codes, never from reading the
text for words like "failed": an output carries an error only when it prints a non-zero code
in one of the conventions the file actually uses, or a bare `Traceback (most recent call
last)`. Which pattern fired is kept in `metadata.error_signal`, so every error flag in a
downstream diagnosis traces back to a line the run printed itself.

Known limitation of that rule, measured after the fact on both exports: `rc=N` and `rc N`
carry no line anchor, so they also match an `rc=1` the run merely read back, from a report
it printed with `sed` or a note it printed with `cat`. Of the 9 flagged events in ref2 that
accounts for 4, and of the 9 in ref1 for another 4; `exit=N`, `Exit code N` and the bare
traceback all sit at offset 0 of the output and did not misfire. Read
`metadata.error_signal` together with where in the output the match falls before treating a
flag as a failed command. Anchoring the pattern to a line start would fix it, and is left
undone here so that the trajectories already analysed stay reproducible from this file.

Redaction. `--redact` replaces the account name inside Windows user-profile paths with
`<user>` and prints how many it replaced. The ref2 export carries 104 of them over 101 lines
in two path spellings; nothing else in the usual identity classes is present. Use it for any
artifact that leaves the machine.

    python -I session_to_trajectory.py <export.txt> <out.json> [--run ref1|ref2] [--redact]
                                       [--split-prose]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import uuid

TS = re.compile(r"^(\d{1,2}):(\d{2})\s*(AM|PM)$")
TOOLS = ("Bash", "Monitor", "TaskStop", "Agent:Trace", "Agent", "Task", "Write", "Read",
         "Edit", "Grep", "Glob", "WebFetch")
UTC = re.compile(r"(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?Z")

# the exit-code conventions these two exports actually print, plus an uncaught traceback
ERR_PATTERNS = [
    ("rc=N", re.compile(r"\brc=([1-9]\d*)\b")),
    ("rc N", re.compile(r"\brc ([1-9]\d*)\b")),
    ("Exit code N", re.compile(r"\bExit code ([1-9]\d*)\b")),
    ("exit=N", re.compile(r"\bexit=([1-9]\d*)\b")),
    ("exit code N", re.compile(r"\bexit code ([1-9]\d*)\b")),
    ("exit status N", re.compile(r"\bexit status ([1-9]\d*)\b")),
    ("traceback", re.compile(r"^Traceback \(most recent call last\)", re.M)),
]

PROFILE_PATHS = [
    re.compile(r"(C:[\\/]+Users[\\/]+)([A-Za-z0-9~._-]+)", re.I),
    re.compile(r"(/[a-z]/Users/)([A-Za-z0-9~._-]+)", re.I),
]

RUNS = {
    "ref1": dict(trace_id="ref1-2026-11-14", task_id="ALY6980-ref1",
                 start=dt.datetime(2026, 11, 14, 2, 22, tzinfo=dt.timezone.utc),
                 source="Claude_session_ref1_2026-11-14.txt",
                 archive="/courses/ALY6980.202710/shared/agenticAI_run_ref1_2026-11-14/"),
    "ref2": dict(trace_id="ref2-2026-11-27", task_id="ALY6980-ref2",
                 start=dt.datetime(2026, 11, 28, 3, 8, tzinfo=dt.timezone.utc),
                 source="Claude_session_Takeda_ref2_2026-11-27_partial.txt",
                 archive="/courses/ALY6980.202710/shared/"
                         "agenticAI_run_Takeda_ref2_2026-11-27/"),
}

GOAL = ("Run PROJECT.md and AGENTS_project.md: compare inference-time search methods "
        "for protein binder design under a GPU-hour ceiling.")


def redact(text: str) -> tuple[str, int]:
    n = 0
    for pat in PROFILE_PATHS:
        text, k = pat.subn(lambda m: m.group(1) + "<user>", text)
        n += k
    return text, n


def error_signal(text: str):
    for name, pat in ERR_PATTERNS:
        m = pat.search(text)
        if m:
            return name, m.group(0)
    return None, None


def is_header(lines, i) -> bool:
    tok = lines[i].split()[:1]
    return bool(tok) and tok[0] in TOOLS and i + 1 < len(lines) and lines[i + 1].strip() == "IN"


def prose_like(line: str) -> bool:
    """Does this line read as the agent's narration rather than command output?

    Measured against ref1's clock lines: precision 0.80, recall 0.69 over 506 labelled
    lines. Only used under --split-prose, and the score is carried in the trajectory's
    metadata so a downstream diagnosis can discount it.
    """
    s = line.rstrip()
    if len(s) < 60 or "\t" in s or s[:1] in (" ", "\t"):
        return False
    if not re.match(r"[A-Z\"'(]", s):
        return False
    words = s.split()
    alpha = sum(c.isalpha() or c == " " for c in s) / len(s)
    return (alpha > 0.72 and len(words) >= 11
            and sum(1 for w in words if w.isalpha()) >= 7
            and s.endswith((".", ":", ")")))


def split_output(block: list[str]) -> tuple[str, str]:
    """Separate a post-OUT region into (tool output, agent narration)."""
    out_lines, prose_lines = [], []
    for ln in block:
        (prose_lines if prose_like(ln) else out_lines).append(ln)
    return "\n".join(out_lines).strip(), "\n".join(prose_lines).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--run", choices=sorted(RUNS), default=None)
    ap.add_argument("--redact", action="store_true")
    ap.add_argument("--split-prose", dest="split_prose", action="store_true")
    a = ap.parse_args()

    raw = open(a.src, encoding="utf-8", errors="replace").read()
    redacted = 0
    if a.redact:
        raw, redacted = redact(raw)
    lines = raw.splitlines()

    clock_lines = sum(1 for ln in lines if TS.match(ln.strip()))
    run_key = a.run or ("ref1" if clock_lines else "ref2")
    cfg = RUNS[run_key]
    derived = clock_lines == 0

    trace_id = cfg["trace_id"]
    clock = cfg["start"]
    last_minutes = clock.hour * 60 + clock.minute
    events, pending = [], []
    step = 0
    stamps_seen = []

    def advance(text: str) -> None:
        """ref2 has no clock lines, so follow the UTC stamps the run prints itself."""
        nonlocal clock
        best = clock
        for m in UTC.finditer(text):
            d = dt.datetime(int(m.group(1)[:4]), int(m.group(1)[5:7]), int(m.group(1)[8:10]),
                            int(m.group(2)), int(m.group(3)), int(m.group(4) or 0),
                            tzinfo=dt.timezone.utc)
            stamps_seen.append(d)
            if d > best:
                best = d
        clock = max(best, clock + dt.timedelta(seconds=1))

    def add(event_type, **kw):
        nonlocal step
        step += 1
        eid = uuid.uuid5(uuid.NAMESPACE_OID, f"{trace_id}-{step}").hex[:12]
        events.append({"event_id": f"evt-{eid}", "trace_id": trace_id, "agent_name": "agent",
                       "event_type": event_type, "step_index": step,
                       "timestamp": clock.isoformat(), **kw})

    def flush_text(event_type="agent.step"):
        text = "\n".join(pending).strip()
        pending.clear()
        if text:
            if derived:
                advance(text)
            add(event_type, output=text)

    i, first_turn = 0, True
    while i < len(lines):
        line = lines[i]

        m = TS.match(line.strip())
        if m:
            # ref1 only: the text before the first clock line is the operator's request
            flush_text("human.feedback" if first_turn else "agent.step")
            first_turn = False
            hour = int(m.group(1)) % 12 + (12 if m.group(3) == "PM" else 0)
            minutes = hour * 60 + int(m.group(2))
            if minutes < last_minutes:
                clock += dt.timedelta(days=1)
            clock = clock.replace(hour=hour, minute=int(m.group(2)))
            last_minutes = minutes
            i += 1
            continue

        if is_header(lines, i):
            flush_text()
            tool = line.split()[0]
            label = line[len(tool):].strip()
            i += 2
            inp, saw_out = [], False
            while i < len(lines):
                if lines[i].strip() == "OUT":
                    saw_out = True
                    i += 1
                    break
                if TS.match(lines[i].strip()) or is_header(lines, i):
                    break
                inp.append(lines[i])
                i += 1
            in_text = "\n".join(inp).strip()
            if derived:
                advance(in_text)
            if not saw_out:
                # one ref1 block (a sub-agent call) has no OUT at all
                add("tool.call", module=tool, input=in_text,
                    metadata={"tool": tool, "label": label, "no_output_in_export": True})
                continue
            out = []
            while i < len(lines):
                if TS.match(lines[i].strip()) or is_header(lines, i):
                    break
                out.append(lines[i])
                i += 1
            narration = ""
            if a.split_prose:
                out_text, narration = split_output(out)
            else:
                out_text = "\n".join(out).strip()
            add("tool.call", module=tool, input=in_text, metadata={"tool": tool, "label": label})
            if derived:
                advance(out_text)
            name, hit = error_signal(out_text)
            meta = {"tool": tool, "label": label}
            if name:
                meta["error_signal"] = f"{name}: {hit}"
            add("tool.result", module=tool, output=out_text,
                error=(f"{name}: {hit}" if name else None), metadata=meta)
            if narration:
                add("agent.step", output=narration,
                    metadata={"recovered_by": "prose_like", "precision": 0.80, "recall": 0.69})
            continue

        pending.append(line)
        i += 1

    flush_text()
    add("run.end", output="end of session export")

    meta = {"source": cfg["source"], "source_archive": cfg["archive"],
            "converted_by": "session_to_trajectory.py", "run": run_key,
            "clock_lines_in_export": clock_lines,
            "timestamps": "from the export's clock lines" if not derived
                          else "derived from the UTC stamps the run prints; the export has none",
            "export_opens_mid_run": derived,
            "prose_split": ("recovered from content; precision 0.80, recall 0.69 "
                            "measured against ref1's clock lines") if a.split_prose
                           else "not attempted; narration stays inside tool.result"}
    if a.redact:
        meta["redacted_user_profile_paths"] = redacted
    traj = {"trace_id": trace_id, "task_id": cfg["task_id"], "goal": GOAL,
            "framework": "claude-code", "started_at": cfg["start"].isoformat(),
            "ended_at": clock.isoformat(), "metadata": meta, "events": events}
    with open(a.dst, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(traj, fh, indent=2, ensure_ascii=False)

    kinds = {}
    for e in events:
        kinds[e["event_type"]] = kinds.get(e["event_type"], 0) + 1
    flagged = sum(1 for e in events if e.get("error"))
    tools = {}
    for e in events:
        if e["event_type"] == "tool.call":
            t = e["metadata"]["tool"]
            tools[t] = tools.get(t, 0) + 1
    print(f"{run_key}: {len(events)} events -> {a.dst}")
    for k in sorted(kinds):
        print(f"  {kinds[k]:4d}  {k}")
    print(f"  tools: {tools}")
    print(f"  {flagged:4d}  carry an error signal from the run's own exit codes")
    if stamps_seen:
        print(f"  UTC stamps followed: {len(stamps_seen)}, "
              f"{min(stamps_seen).isoformat()} .. {max(stamps_seen).isoformat()}")
    if a.redact:
        print(f"  {redacted:4d}  user-profile paths redacted")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

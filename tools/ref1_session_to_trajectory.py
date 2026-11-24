#!/usr/bin/env python3
"""Convert the archived ref1 Claude session export into an AgentDebugX trajectory.

The archive ships the session as plain text (`Claude_session_ref1_2026-11-14.txt`),
not as the JSONL that AgentDebugX's `claude_code` importer expects, so this writes
its native `AgentTrajectory` JSON instead.

Grammar of the export, confirmed by counting markers in the file:

    <H:MM AM|PM>              a timestamp line, starts a new assistant turn
    <tool> <description>      a header line, recognised only when the NEXT line is IN
    IN                        everything up to a lone OUT is the tool's input
    OUT                       everything up to the next timestamp or header is its output

105 IN lines, 104 OUT lines, 106 timestamps; the header's first word is one of
Bash (93), Monitor (10), TaskStop (1), Agent:Trace (1).

The `error` field is set from the transcript's own exit codes, never from reading the
text: an output carries an error only when it prints `exit=N` or `exit code N` with N
non-zero, or a bare `Traceback (most recent call last)`. Which pattern fired is kept in
`metadata.error_signal`, so every error flag in the diagnosis can be traced to a line
the run itself printed. No other judgement about the run is encoded here; that is the
diagnosing tool's job.

    python -I scripts/ref1_session_to_trajectory.py <export.txt> <out.json>
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
import uuid

TS = re.compile(r"^(\d{1,2}):(\d{2})\s*(AM|PM)$")
TOOLS = ("Bash", "Monitor", "TaskStop", "Agent:Trace")
# the run's own exit-code conventions, plus an uncaught Python traceback
ERR_PATTERNS = [
    ("exit=N", re.compile(r"\bexit=([1-9]\d*)\b")),
    ("exit code N", re.compile(r"\bexit code ([1-9]\d*)\b")),
    ("exit status N", re.compile(r"\bexit status ([1-9]\d*)\b")),
    ("traceback", re.compile(r"^Traceback \(most recent call last\)", re.M)),
]

# The export carries clock times with no date. The run starts here; the day rolls
# forward whenever the clock goes backwards.
RUN_START = dt.datetime(2026, 11, 14, 2, 22, tzinfo=dt.timezone.utc)


def error_signal(text: str):
    for name, pat in ERR_PATTERNS:
        m = pat.search(text)
        if m:
            return name, m.group(0)
    return None, None


def main() -> int:
    src, dst = sys.argv[1], sys.argv[2]
    lines = open(src, encoding="utf-8", errors="replace").read().splitlines()

    trace_id = "ref1-2026-11-14"
    events, pending, clock = [], [], RUN_START
    last_minutes = RUN_START.hour * 60 + RUN_START.minute
    step = 0

    def ts() -> str:
        return clock.isoformat()

    def add(event_type, **kw):
        nonlocal step
        step += 1
        events.append({"event_id": f"evt-{uuid.uuid5(uuid.NAMESPACE_OID, f'{trace_id}-{step}').hex[:12]}",
                       "trace_id": trace_id, "agent_name": "agent",
                       "event_type": event_type, "step_index": step,
                       "timestamp": ts(), **kw})

    def flush_text(event_type="agent.step"):
        text = "\n".join(pending).strip()
        pending.clear()
        if text:
            add(event_type, output=text)

    i, first_turn = 0, True
    while i < len(lines):
        line = lines[i]

        m = TS.match(line.strip())
        if m:
            # the text before the first timestamp is the operator's request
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

        is_header = (line.split()[:1] and line.split()[0] in TOOLS
                     and i + 1 < len(lines) and lines[i + 1].strip() == "IN")
        if is_header:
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
                # one block (the sub-agent call) has no OUT at all, so the turn's
                # next timestamp or the next tool header ends the input too
                if TS.match(lines[i].strip()):
                    break
                if (lines[i].split()[:1] and lines[i].split()[0] in TOOLS
                        and i + 1 < len(lines) and lines[i + 1].strip() == "IN"):
                    break
                inp.append(lines[i])
                i += 1
            out = []
            if not saw_out:
                in_text = "\n".join(inp).strip()
                add("tool.call", module=tool, input=in_text,
                    metadata={"tool": tool, "label": label, "no_output_in_export": True})
                continue
            while i < len(lines):
                nxt = lines[i]
                if TS.match(nxt.strip()):
                    break
                if (nxt.split()[:1] and nxt.split()[0] in TOOLS
                        and i + 1 < len(lines) and lines[i + 1].strip() == "IN"):
                    break
                out.append(nxt)
                i += 1
            in_text, out_text = "\n".join(inp).strip(), "\n".join(out).strip()
            add("tool.call", module=tool, input=in_text,
                metadata={"tool": tool, "label": label})
            name, hit = error_signal(out_text)
            meta = {"tool": tool, "label": label}
            if name:
                meta["error_signal"] = f"{name}: {hit}"
            add("tool.result", module=tool, output=out_text,
                error=(f"{name}: {hit}" if name else None), metadata=meta)
            continue

        pending.append(line)
        i += 1

    flush_text()
    add("run.end", output="end of session export")

    traj = {
        "trace_id": trace_id,
        "task_id": "ALY6980-ref1",
        "goal": "Run PROJECT.md and AGENTS_project.md: compare inference-time search "
                "methods for protein binder design under a GPU-hour ceiling.",
        "framework": "claude-code",
        "started_at": RUN_START.isoformat(),
        "ended_at": clock.isoformat(),
        "metadata": {
            "source": "Claude_session_ref1_2026-11-14.txt",
            "source_archive": "/courses/ALY6980.202710/shared/agenticAI_run_ref1_2026-11-14/",
            "converted_by": "scripts/ref1_session_to_trajectory.py",
        },
        "events": events,
    }
    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(traj, fh, indent=2, ensure_ascii=False)

    kinds = {}
    for e in events:
        kinds[e["event_type"]] = kinds.get(e["event_type"], 0) + 1
    flagged = sum(1 for e in events if e.get("error"))
    print(f"{len(events)} events -> {dst}")
    for k in sorted(kinds):
        print(f"  {kinds[k]:4d}  {k}")
    print(f"  {flagged:4d}  carry an error signal from the run's own exit codes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

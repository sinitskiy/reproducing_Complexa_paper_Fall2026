#!/usr/bin/env python3
"""Fetch the folded complex PDBs that a list of sequence rows refers to (binary-safe tar over the audited connector).
usage: fetch_pdbs.py CSV [--success-only]     CSV = results/seq_rows.csv (column complex_pdb is relative to the repo root)
Writes under results/pdbs/<same relative path>. Missing remote files are a hard error (S12).
"""
import base64, csv, io, sys, tarfile
from pathlib import Path
sys.path.insert(0, "/Users/gustave/hw6-run/agenticAI_with_GPUs/compute")
import connector  # noqa: E402
WS = Path("/Users/gustave/hw6-run/workspace")

def main():
    rows = list(csv.DictReader(open(sys.argv[1])))
    if "--success-only" in sys.argv:
        rows = [r for r in rows if r["success"] == "True"]
    paths = sorted({r["complex_pdb"].lstrip("./") for r in rows})
    need = [p for p in paths if not (WS / "results" / "pdbs" / p).exists()]
    print(f"{len(paths)} pdbs referenced, {len(need)} not yet local")
    if not need:
        return 0
    be = connector.load_runner(None); be.connect()
    out = WS / "results" / "pdbs"; out.mkdir(parents=True, exist_ok=True)
    BATCH = 150          # source: chosen by me; a single 1627-file stream (~180 MB) was dropped by the login node (ssh rc=255)
    for b in range(0, len(need), BATCH):
        part = need[b:b + BATCH]
        lst = "\n".join(part)
        script = f"cd /scratch/$USER/hw6run/Proteina-Complexa && cat > /tmp/$USER.pdb.list <<'EOF2'\n{lst}\nEOF2\n" \
                 f"while read f; do [ -f \"$f\" ] || echo \"MISSING $f\" >&2; done < /tmp/$USER.pdb.list; " \
                 f"tar czf - -T /tmp/$USER.pdb.list | base64 -w0; rm -f /tmp/$USER.pdb.list"
        for attempt in range(3):
            try:
                proc = be._run(script, check=True, timeout=900, action="fetch")
                break
            except Exception as exc:                     # connection drop: retry this batch only
                print(f"batch {b//BATCH} attempt {attempt+1} failed: {str(exc)[:80]}", flush=True)
        else:
            raise SystemExit(f"batch {b//BATCH} failed 3 times")
        if "MISSING" in proc.stderr:
            raise SystemExit("remote files missing:\n" + proc.stderr)
        data = base64.b64decode(proc.stdout.strip())
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            tf.extractall(out, filter="data")
        print(f"batch {b//BATCH + 1}/{(len(need)+BATCH-1)//BATCH}: extracted {len(part)} pdbs", flush=True)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

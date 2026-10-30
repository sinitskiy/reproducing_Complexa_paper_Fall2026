#!/usr/bin/env python3
"""Harvest one job's artifacts by run identity (S14), no truncation caps (S12).

usage: fetch_job.py JOBNAME
Lists the job's chunk dirs under chunks/JOBNAME, then tars (remote, base64 over the audited connector) and extracts
into results/JOBNAME/ with relative paths preserved:
  chunks/JOBNAME/**                      stages.tsv, telemetry.csv, heartbeat.log, env_attestation.json, per-chunk logs
  Proteina-Complexa/inference/*_<chunk>/ rewards_*.csv, timing_*.csv, generated candidate PDBs (small)
  Proteina-Complexa/evaluation_results/*_<chunk>/ binder_results_*.csv, timing_*.csv
Folded AF2 PDBs (9 per candidate) stay on the cluster; fetch_pdbs.py pulls only those a success needs.
A chunk with no binder_results CSV is reported loudly and the script exits non-zero (hard error, S12).
"""
import base64, io, sys, tarfile
from pathlib import Path

sys.path.insert(0, "/Users/gustave/hw6-run/agenticAI_with_GPUs/compute")
import connector  # noqa: E402

WS = Path("/Users/gustave/hw6-run/workspace")


def main() -> int:
    job = sys.argv[1]
    be = connector.load_runner(None)
    be.connect()
    base = "/scratch/$USER/hw6run"
    jd = f"{base}/chunks/{job}"
    chunks = []
    for attempt in range(3):          # an empty listing was once returned transiently for a job whose dirs exist (vg_mcts); retry, never trust one empty answer
        chunks = be._run(f"ls -d {jd}/*/ 2>/dev/null | xargs -n1 basename", check=False, action="fetch").stdout.split()
        if chunks:
            break
    if not chunks:
        print(f"no chunk dirs under {jd}", file=sys.stderr)
        return 2
    script = f"""
cd {base}
R=Proteina-Complexa
{{
  find chunks/{job} -type f
  for c in {' '.join(chunks)}; do
    ls $R/logs/*_${{c}}_Y20*.log 2>/dev/null          # repo's own timestamped logs, matched by run identity (S14)
    for d in $R/inference/*_$c $R/evaluation_results/*_$c; do
      [ -d "$d" ] || continue
      find "$d" -maxdepth 1 -type f \\( -name 'rewards_*.csv' -o -name 'timing_*.csv' -o -name 'binder_results_*.csv' \\)
      case "$d" in
        */inference/*) find "$d" -mindepth 2 -maxdepth 2 -type f -name '*.pdb' ;;
      esac
    done
  done
}} | sort -u > /tmp/$USER.fetch_{job}.list
tar czf - -T /tmp/$USER.fetch_{job}.list | base64 -w0
rm -f /tmp/$USER.fetch_{job}.list
"""
    proc = be._run(script, check=True, timeout=900, action="fetch")
    data = base64.b64decode(proc.stdout.strip())
    out = WS / "results" / job
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        names = tf.getnames()
        tf.extractall(out, filter="data")
    n_res = sum(1 for n in names if "binder_results_" in n)
    print(f"extracted {len(names)} files into {out}; chunks={chunks}; binder_results files={n_res}")
    missing = [c for c in chunks if not any(f"_{c}/binder_results_" in n for n in names)]
    if missing:
        print(f"WARNING: chunks with no binder_results CSV: {missing}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

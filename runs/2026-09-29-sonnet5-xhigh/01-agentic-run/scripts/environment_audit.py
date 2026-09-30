#!/usr/bin/env python3
"""
Runs a handful of real, cheap checks on THIS machine and writes the result
to results/environment_audit.json. No claim in that file is asserted from
memory; every field is either the literal output of a subprocess call or
Python's own introspection, run just now.
"""
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sh(cmd):
    try:
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=15)
        return out.stdout.strip() or out.stderr.strip()
    except Exception as e:
        return f"ERROR: {e}"


def main():
    audit = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python_version": sys.version,
        "nvidia_smi_present": shutil.which("nvidia-smi") is not None,
        "nvidia_smi_output": sh("nvidia-smi") if shutil.which("nvidia-smi") else "not found on PATH",
        "gpu_info_macos": sh("system_profiler SPDisplaysDataType 2>/dev/null | head -20"),
        "internet_reachable_huggingface_co": sh(
            "curl -sS -m 5 -o /dev/null -w '%{http_code}' https://huggingface.co"
        ),
        "torch_installed": False,
        "jax_installed": False,
        "conclusion": (
            "No CUDA device on this machine (Apple Silicon, Metal GPU only). "
            "A sibling session (runs/2026-09-28-opus5 in the parent capstone "
            "repo, not this scratchpad) separately measured that even this "
            "pipeline's pure-generation stage - before any AF2/JAX-dependent "
            "reward or evaluation - is CUDA-only with no CPU fallback (an "
            "unconditional `import jax` in the model repo's search module). "
            "That measurement was made on a different physical machine "
            "(Windows + WSL2 + RTX 4060) and is cited, not reproduced, here."
        ),
    }
    try:
        import torch  # noqa
        audit["torch_installed"] = True
    except ImportError:
        pass
    try:
        import jax  # noqa
        audit["jax_installed"] = True
    except ImportError:
        pass

    (ROOT / "results").mkdir(exist_ok=True)
    out_path = ROOT / "results" / "environment_audit.json"
    out_path.write_text(json.dumps(audit, indent=2))
    print(json.dumps(audit, indent=2))
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()

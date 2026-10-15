"""Prove PyRosetta is usable in this interpreter, not merely importable.

Called by 25_pyrosetta_from_sibling_env.sbatch.

`import pyrosetta` succeeds on a package directory whose compiled core is wrong for the
running interpreter, and the failure then appears much later inside whatever first calls
into Rosetta. So this initialises the library and builds a pose, which is the smallest
thing that actually executes compiled code.

`pyrosetta.__version__` does not exist - a verify block that assumed it did reported
FATAL on a 1.7 GB successful install earlier this week and an afterok chain cancelled
the scoring that depended on it. importlib.metadata is the source that exists.
"""
from __future__ import annotations

import importlib.metadata as md
import sys

try:
    import pyrosetta
except Exception as e:
    print(f"  import pyrosetta FAILED: {type(e).__name__}: {e}")
    raise SystemExit(1)

print(f"  interpreter   {sys.executable}")
print(f"  pyrosetta at  {pyrosetta.__file__}")

version = "?"
for name in ("pyrosetta", "pyrosetta-installer"):
    try:
        version = md.version(name)
        break
    except Exception:
        continue
print(f"  version       {version}")

try:
    pyrosetta.init("-mute all", silent=True)
except TypeError:
    # older signatures do not take silent=
    pyrosetta.init("-mute all")
except Exception as e:
    print(f"  pyrosetta.init FAILED: {type(e).__name__}: {e}")
    raise SystemExit(1)

try:
    pose = pyrosetta.pose_from_sequence("AAAAAAAAAA")
    n = pose.total_residue()
except Exception as e:
    print(f"  pose_from_sequence FAILED: {type(e).__name__}: {e}")
    raise SystemExit(1)

if n != 10:
    print(f"  pose has {n} residues, expected 10")
    raise SystemExit(1)

print(f"  init ok, built a {n}-residue pose - compiled core runs in this interpreter")
raise SystemExit(0)

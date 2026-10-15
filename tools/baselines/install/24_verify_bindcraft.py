"""Verify what the BindCraft install actually produced.

Called by 24_resume_bindcraft_install.sbatch. Kept as its own file rather than a
heredoc inside that script: a heredoc nested inside another heredoc closed the outer
one twice this week, and a separate file cannot do that.

Imports rather than lists. A package can be linked, or `pip show` can find it, and the
module still not import - that is how the jaxlib/numpy and dm-haiku/jax breakages
presented, both of them silent.

Exit 0 if everything imports from inside the BindCraft environment, 1 otherwise.
"""
from __future__ import annotations

import importlib
import importlib.metadata as md
import pathlib
import sys

ok = True

for mod, dist in [("colabdesign", "colabdesign"),
                  ("pyrosetta", None),
                  ("jax", "jax"),
                  ("jaxlib", "jaxlib"),
                  ("numpy", "numpy")]:
    try:
        importlib.import_module(mod)
        if dist:
            try:
                v = md.version(dist)
            except Exception:
                v = "?"
        else:
            # pyrosetta has no __version__; importlib.metadata is the only honest source,
            # and the distribution is named differently depending on where it came from.
            v = "?"
            for name in ("pyrosetta", "pyrosetta-installer"):
                try:
                    v = md.version(name)
                    break
                except Exception:
                    continue
        print(f"  {mod:12s} {v}")
    except Exception as e:
        print(f"  {mod:12s} FAILED: {type(e).__name__}: {e}")
        ok = False

# Where a module imports FROM is the whole point here. Job 11107205 installed
# colabdesign into the base environment's python3.14 site-packages while the env's
# python was 3.10, and `pip` reported success for it. A version number would not have
# caught that; a path does.
try:
    import colabdesign
    p = pathlib.Path(colabdesign.__file__).resolve()
    print(f"  colabdesign at {p}")
    if "envs/BindCraft" not in str(p):
        print("  WRONG PREFIX: colabdesign is outside the BindCraft environment")
        ok = False
except Exception:
    pass

print(f"  interpreter {sys.executable}")
raise SystemExit(0 if ok else 1)

"""
Check that every Hydra override emitted by gen_run_plan.py addresses a key that
actually exists in the composed Proteina-Complexa config tree.

This catches typos and stale key paths before any GPU time is spent. It
reproduces Hydra's composition semantics for the configs we touch:
  - entries in a `defaults:` list are deep-merged in order
  - `_self_` (the file's own body) is merged at the position it appears,
    which for these configs is LAST, so the file's own keys win
  - `@_here_`  merges into the current package
  - `@generation` merges under the `generation` key
  - `@_global_` merges at the root

Usage: python scripts/validate_overrides.py
"""

import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFGROOT = ROOT / "repos" / "Proteina-Complexa" / "configs"


def load(rel):
    p = CFGROOT / rel
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def deep_merge(base, new):
    """Hydra-style deep merge: dicts merge recursively, scalars/lists replace."""
    for k, v in new.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_merge(base[k], v)
        else:
            base[k] = v
    return base


def build_generation():
    """configs/pipeline/binder/binder_generate.yaml

    defaults: [targets_dict@_here_, base_gen_data@_here_, model_sampling@_here_, _self_]
    so _self_ is merged last and wins.
    """
    g = {}
    deep_merge(g, load("targets/targets_dict.yaml"))
    deep_merge(g, load("pipeline/base_gen_data.yaml"))
    deep_merge(g, load("pipeline/model_sampling.yaml"))
    body = load("pipeline/binder/binder_generate.yaml")
    body.pop("defaults", None)
    deep_merge(g, body)          # _self_ last
    return g


def build_root():
    """configs/search_binder_local_pipeline.yaml

    defaults: [binder_generate@generation, binder_evaluate@_global_,
               binder_analyze@_global_, _self_]
    """
    root = {"generation": build_generation()}
    for f in ("pipeline/binder/binder_evaluate.yaml",
              "pipeline/binder/binder_analyze.yaml"):
        b = load(f)
        b.pop("defaults", None)
        deep_merge(root, b)
    body = load("search_binder_local_pipeline.yaml")
    body.pop("defaults", None)
    deep_merge(root, body)       # _self_ last
    return root


def has(root, path):
    cur = root
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False
    return True


def main():
    root = build_root()
    man = json.loads((ROOT / "runs" / "manifest.json").read_text(encoding="utf-8"))

    keys = {}
    for r in man:
        for o in r["overrides"]:
            k = o.strip("'").lstrip("+").split("=")[0]
            keys.setdefault(k, set()).add(r["method"])

    bad = sorted(k for k in keys if not has(root, k))
    print(f"composed config root keys: {sorted(root.keys())}")
    print(f"checked {len(keys)} distinct override key paths across {len(man)} runs")
    if bad:
        print("\nUNRESOLVED key paths:")
        for k in bad:
            print(f"  - {k}   (used by: {sorted(keys[k])})")
        return 1
    print("\nOK: every override key path resolves in the composed config tree")

    # sanity-print the defaults we are deliberately changing
    print("\nrepo default -> study value for the task-mandated evaluation changes:")
    for path, want in [
        ("metric.inverse_folding_model", "protein_mpnn"),
        ("metric.num_redesign_seqs", 8),
        ("metric.sequence_types", "[self, mpnn]"),
        ("generation.filter.filter_samples_limit", 64),
    ]:
        cur = root
        for p in path.split("."):
            cur = cur[p]
        print(f"  {path:45s} {str(cur):16s} -> {want}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

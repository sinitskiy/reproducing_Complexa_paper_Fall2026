"""Registry of the 8 methods compared in this benchmark (5 Proteina-Complexa search categories +
3 baselines), and which real config/script each one maps to. Pure data + real file-existence
checks -- no GPU needed.
"""
from __future__ import annotations

import dataclasses
import pathlib

REPO_ROOT = pathlib.Path(__file__).parent.parent


@dataclasses.dataclass(frozen=True)
class MethodSpec:
    name: str
    category: str  # "proteina_search" | "proteina_refinement" | "baseline"
    config_path: pathlib.Path  # the real config/script this method is driven by
    evaluates_native_sequence: bool  # per AGENTS.md: True only for Proteina-Complexa methods


METHODS: dict[str, MethodSpec] = {
    "independent_sampling": MethodSpec(
        "independent_sampling", "proteina_search",
        REPO_ROOT / "proteina_complexa" / "search_configs" / "independent_sampling.yaml", True),
    "beam_search": MethodSpec(
        "beam_search", "proteina_search",
        REPO_ROOT / "proteina_complexa" / "search_configs" / "beam_search.yaml", True),
    "steered_resampling": MethodSpec(
        "steered_resampling", "proteina_search",
        REPO_ROOT / "proteina_complexa" / "search_configs" / "steered_resampling.yaml", True),
    "tree_search": MethodSpec(
        "tree_search", "proteina_search",
        REPO_ROOT / "proteina_complexa" / "search_configs" / "tree_search.yaml", True),
    "model_seeded_refinement": MethodSpec(
        "model_seeded_refinement", "proteina_refinement",
        REPO_ROOT / "proteina_complexa" / "model_seeded_refinement" / "refinement_config.yaml", True),
    "bindcraft": MethodSpec(
        "bindcraft", "baseline",
        REPO_ROOT / "baselines" / "bindcraft" / "run_bindcraft.py", False),
    "boltzdesign1": MethodSpec(
        "boltzdesign1", "baseline",
        REPO_ROOT / "baselines" / "boltzdesign1" / "run_boltzdesign1.py", False),
    "alphadesign": MethodSpec(
        "alphadesign", "baseline",
        REPO_ROOT / "baselines" / "alphadesign" / "run_alphadesign.py", False),
}


def all_methods() -> list[MethodSpec]:
    return list(METHODS.values())


def get(method_name: str) -> MethodSpec:
    if method_name not in METHODS:
        raise KeyError(f"Unknown method {method_name!r}; known methods: {sorted(METHODS)}")
    return METHODS[method_name]


def verify_all_configs_exist() -> list[str]:
    """Returns a list of problems (empty if every method's config/script file is present)."""
    problems = []
    for spec in all_methods():
        if not spec.config_path.exists():
            problems.append(f"{spec.name}: missing {spec.config_path}")
    return problems

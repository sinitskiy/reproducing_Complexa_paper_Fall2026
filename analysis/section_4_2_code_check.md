# What the code actually does in section 4.2

Both questions answered from the repo rather than the paper. Paths are relative to the
`Proteina-Complexa` checkout; line numbers are from the commit the current run cloned.

## 1. Sequence categories: `self` only

`configs/search_binder_local_pipeline.yaml` is the section 4.2 entry point, and its
`defaults:` block pulls `pipeline/binder/binder_evaluate@_global_` unchanged. That file
ships:

```yaml
# configs/pipeline/binder/binder_evaluate.yaml:27
  sequence_types: [self] #[self, mpnn, mpnn_fixed]
```

The three-category list exists only as the commented-out alternative. No config in the
repo sets all three. Every config that sets the key at all:

| config | value |
|---|---|
| `pipeline/binder/binder_evaluate.yaml:27` | `[self]` |
| `evaluate.yaml:107` | `["self"]` |
| `evaluate_from_pdb_dir.yaml:78` | `[self]` |
| `pipeline/ame/ame_evaluate.yaml:17` | `[self, mpnn_fixed]` |
| `pipeline/ligand_binder/ligand_binder_evaluate.yaml:27` | `[self, mpnn]` |
| `evaluate_ame_from_pdb_dir.yaml:73` | `["mpnn_fixed", "self"]` |

The only place all three appear together is a log-line fallback,
`src/proteinfoundation/analyze.py:452`.

This also settles the override message. `num_redesign_seqs` and `inverse_folding_model`
are read at `src/proteinfoundation/evaluation/binder_eval.py:171-178` and used only on the
inverse-folding path in `src/proteinfoundation/metrics/binder_metrics.py:158-177`, which
is entered per redesign category. Under `[self]` neither value is consulted. So all three
lines of the `ref0_2026-11-06` message trace to one cause: the brief asked for inverse
folding in a stage that performs none. `PROJECT_ref1.md` item 1 now asks for `self` alone,
which matches the shipped default, so there is nothing left to override.

## 2. TM-score 0.5: real, but a Python default

`src/proteinfoundation/metrics/diversity.py:20-25` sets the defaults:

```python
    tm_threshold: float = 0.5,
    multimer_tm_threshold: float = 0.65,
    interface_lddt_threshold: float = 0.65,
```

The function branches on chain count. Single-chain input takes the `easy-cluster` branch
(`diversity.py:115`) with `--tmscore-threshold {tm_threshold}`; multi-chain input takes
`easy-multimercluster` (`diversity.py:96`) with all three thresholds.

`src/proteinfoundation/result_analysis/compute_diversity.py:296-300` passes explicit values
only for `diversity_mode="interface"` (0.0, 0.0, 0.6); `complex` and `binder` modes fall
through to the signature defaults.

For the protein-binder result type the live calls are `diversity_mode="binder"`
(`analysis.py:2741, 2753, 2781, 2793`). The `complex` calls at 2710, 2726 and 2766 and the
`interface` call at 2806 are commented out; the live `complex` calls at 2825, 2841 and 2854
sit behind `--eval_unfiltered` and the joint-diversity flag. `binder` mode extracts the binder chain
from the complex first (`compute_diversity.py:34`), so the input is single-chain and
the `easy-cluster` branch runs at TM-score 0.5.

Checked against your `ref0_2026-11-06` output as well: every Foldseek artefact there is
binder mode, 126 `res_div_foldseek_binder_all_generated.csv` and the
`clusters_binder_*` directories, with no `joint_*` diversity file anywhere, so the 0.65
multimer thresholds never fired.

0.5 is therefore the right number for section 4.2, but it is a default in `diversity.py`
rather than anything stated in a config or in the section 4.2 text, and it applies to the
binder chain alone.

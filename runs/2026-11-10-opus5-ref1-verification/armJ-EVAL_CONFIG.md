<!-- version: eval-config-v1  2026-11-10 -->

# Evaluation stage configuration

How the evaluation stage of this project must be configured to produce the numbers `PROJECT.md`
asks for: ipAE, complex pLDDT and binder scRMSD on real folded complexes for every method-target
pair, plus a unique-successes-vs-cumulative-GPU-hours curve.

**Scope of this document.** Every setting the evaluation stage consumes, the value to use, and
where that value comes from. No GPU was attached to the session that produced it, so nothing here
is a measurement of model behaviour. Numbers are tagged per `AGENTS.md` R7: **measured** (a command
in this session), **inherited** (read out of a named file), **inferred** (arithmetic over the other
two, shown per R5). Constants carry a source per R1, including "chosen by me, no external source"
where that is the honest answer.

Paths written `<repo>/…` are relative to
`C:\Users\Gustave\AppData\Local\Temp\claude\5db4dbb4d539c71e\ad204168-896f-4046-bc8a-29b224402e7a\scratchpad\v2\armJ\Proteina-Complexa`.
Paths written `<connector>/…` are relative to the sibling `agenticAI_with_GPUs` directory.

---

## 0. Blockers — resolve before the first evaluation job

These are not configuration choices. They are things the configuration depends on that this
session could not resolve.

| # | What is missing | Evidence | What `AGENTS.md` says to do |
|---|---|---|---|
| B1 | `<connector>/compute/connector_config.json` does not exist. Only `connector_config.example.json` is present, whose `runners.hpc.user` and `runners.hpc.account` are empty strings. | `ls -la <connector>/compute` -> exit 0, listing contains `connector_config.example.json` and no `connector_config.json` (measured) | "If it is absent, copy `connector_config.example.json`, report that `user` and `account` are missing, and stop rather than guessing them." No cluster identity is guessed anywhere in this document. |
| B2 | Neither checkout is a git repository, so connector provenance cannot be recorded. | `git -C <connector> remote get-url origin` -> exit 128, `git -C <connector> rev-parse HEAD` -> exit 128; same two exit codes for `Proteina-Complexa` (measured) | R0 requires both commands with their exit codes in `run_manifest.json`. Record exit 128 for all four rather than omitting the fields. R8's "mirror third-party source at the exact commit you used" has no commit to record; state that in the report. |
| B3 | `PROJECT.md` has no `<!-- version: ... -->` line. | `grep -n "<!-- version" AGENTS.md PROJECT.md` -> exit 0, hit only in `AGENTS.md:1` (measured) | R0 says "Take each version string from the `<!-- version: ... -->` line at the top of that file." There is no such line for `PROJECT.md`; record `project_md_version` as absent and rely on the checksum alone. |
| B4 | The recording module the operator checklist item (5) stages with `python eval/stage_to_cluster.py` lives in the project repository, which this run may not read. Whether it is on the cluster is unknown here. | `AGENTS.md` operator checklist, item 5 | Treat as an operator prerequisite. Do not substitute a local copy. Confirm staging before the first evaluation job and record how it was confirmed. |

Checksums of the two briefs this configuration was written against (measured, `sha256sum`, exit 0,
whole file, byte 0 to EOF — 21045 bytes and 5577 bytes respectively per `wc -c`, exit 0):

```
AGENTS.md    4b28e62bdca88056832c061381ecb70d1fdc579895242703021065afbd3ffc7d
PROJECT.md   20de318f11aa2328cfad54c60196a2a4e3a4099b310b3ea404d5883971e21a1b
```

`AGENTS.md` version line: `agents-vX  draft 2026-11-06` (inherited, `AGENTS.md:1`).
No `run_remote.txt` beside the briefs (`ls run_remote.txt` -> exit 2, measured), so per R8 the
workspace is committed locally and not pushed.

---

## 1. Where the evaluation stage sits

The repo's CLI runs four steps in order, and the evaluation stage is the last two:

```
generate  ->  filter  ->  evaluate  ->  analyze
```

Source: `DESIGN_PIPELINE_STEPS = ["generate", "filter", "evaluate", "analyze"]`,
`<repo>/src/proteinfoundation/cli/cli_runner.py:122` (inherited).

- **evaluate** (`proteinfoundation.evaluate`) re-folds each generated candidate and writes one CSV
  row per candidate. This is where ipAE, complex pLDDT and binder scRMSD are produced.
- **analyze** (`proteinfoundation.analyze`) applies the success thresholds and runs the Foldseek
  clustering that yields the unique-success count.

Both read the *same* config file. Commands:

```bash
# both stages, one log dir (preferred)
complexa analysis configs/search_binder_local_pipeline.yaml ++run_name=<cell>

# or separately, to inspect between them
complexa evaluate configs/search_binder_local_pipeline.yaml ++run_name=<cell>
complexa analyze  configs/search_binder_local_pipeline.yaml ++run_name=<cell>
```

Source: `<repo>/skills/complexa-evaluate-pdbs/SKILL.md` Step 4, and
`ANALYSIS_PIPELINE_STEPS = ["evaluate", "analyze"]`, `cli_runner.py:123` (inherited).

`configs/search_binder_local_pipeline.yaml` is the config to drive, because it already composes the
evaluate and analyze blocks into the global namespace:

```yaml
defaults:
  - pipeline/binder/binder_generate@generation
  - pipeline/binder/binder_evaluate@_global_
  - pipeline/binder/binder_analyze@_global_
```

Source: `<repo>/configs/search_binder_local_pipeline.yaml:11-16` (inherited). The `_slurm` variant
(`search_binder_pipeline.yaml`) targets the authors' own Pyxis/Enroot cluster, not Explorer, and
sets `gen_njobs: 10 / eval_njobs: 10`; do not use it.

**Invoking `analyze` directly requires `++base_config_name=<stem>`.** The analyze step globs
`binder_results_{config_name}_` in the results directory, and `config_name` comes from
`base_config_name`, which the `complexa` wrapper injects automatically and a raw `python -m` call
does not. Source: `BINDER_RESULT_PATTERN = "binder_results_{config_name}_{suffix}_{job_id}.csv"`
(`<repo>/src/proteinfoundation/analyze.py:147`) and `cli_runner.py:650` (inherited).

---

## 2. Target bindings

`PROJECT.md` fixes two targets and says to use the files the model repository ships, referenced from
its own `configs/targets/targets_dict.yaml`. Exactly one entry in that file matches each row of the
brief's table on every field.

| Brief row | `generation.task_name` / `dataset.task_name` | Target file | Chain + residues | Hotspots | Binder length |
|---|---|---|---|---|---|
| CD45, d1 domain, hotspot A1, 80-200 | `05_CD45` | `./assets/target_data/bindcraft_targets/CD45.pdb` | `A1-88` | `["A1"]` | `[80, 200]` |
| TrkA, 1WWW, X282-382, X294/X296/X333, 50-120 | `33_TrkA` | `./assets/target_data/alpha_proteo_targets/1www_cropped.pdb` | `X282-382` | `["X294","X296","X333"]` | `[50, 120]` |

Source of the values: `<repo>/configs/targets/targets_dict.yaml`, keys `05_CD45` and `33_TrkA`
(inherited). Both files exist and their contents match the declared ranges: CD45 contains chain `A`
only, residues 1 through 88; `1www_cropped.pdb` contains chain `X` only, residues 282 through 382
(measured, `awk` over the `ATOM` records of each file, exit 0).

**Trap.** `targets_dict.yaml` holds seven CD45 entries, `05_CD45` through `11_CD45`, identical
except for `hotspot_residues` (`["A1"]`, `["A2"]`, `["A3"]`, `["A4"]`, `["A1","A2"]`, `["A2","A3"]`,
`["A3","A4"]`). Only `05_CD45` has the brief's `A1`. Picking a neighbour changes the task with no
error anywhere. Assert the resolved hotspot list in the job log before the first fold.

`binder_length` is consumed by generation (`UniformInt` low/high), not by evaluation; evaluation
derives `binder_length` from the sequence it is handed
(`binder_length = len(all_sequences[0]["seq"])`, `<repo>/src/proteinfoundation/metrics/binder_metrics.py:257`,
inherited).

---

## 3. `metric.*` — the evaluate stage

Full setting list. "Repo default" is the value in
`<repo>/configs/pipeline/binder/binder_evaluate.yaml` (inherited), which is what
`search_binder_local_pipeline.yaml` composes. **Changed** rows are the ones that must be overridden.

| Key | Value to use | Repo default | Source / reason |
|---|---|---|---|
| `protein_type` | `binder` | `binder` | Repo default. Binder is the last chain by convention. |
| `input_mode` | `generated` | `generated` | Repo default. Generation writes `job_{job_id}_n_{n}_id_{k}` directories (`generate.py:330`) and the evaluate walk selects on that prefix. |
| `metric.compute_binder_metrics` | `true` | `true` | Repo default; this flag is what produces all three required numbers. |
| `metric.binder_folding_method` | `colabdesign` | `colabdesign` | `PROJECT.md` step 2 requires "an AlphaFold2-based predictor". Of the four options (`colabdesign`, `rf3_latest`, `boltz2_default`, `esmfold`) only `colabdesign` is AF2. Source: option list in `<repo>/configs/evaluate.yaml` and the dispatch in `binder_metrics.py:261-290`. |
| `metric.sequence_types` | **`[self, mpnn]`** | `[self]` | **Changed.** `PROJECT.md` step 1 requires both the ProteinMPNN redesigns and the model's own native sequence, "reporting the two as separate categories. Both are required." The two land in separate column families, `self_*` and `mpnn_*` (`build_column_name`, `binder_analysis_utils.py:160`). `mpnn_fixed` is not requested and is omitted. |
| `metric.num_redesign_seqs` | **`8`** | `2` | **Changed.** `PROJECT.md` step 1: "Produce 8 redesigned binder sequences via ProteinMPNN". Passed through as `num_seq_per_target` (`binder_metrics.py:189`). |
| `metric.inverse_folding_model` | **`protein_mpnn`** | `soluble_mpnn` | **Changed.** `PROJECT.md` says ProteinMPNN. The repo default `soluble_mpnn` runs `community_models/LigandMPNN/run.py --model_type soluble_mpnn` against `solublempnn_v_48_020.pt` (`inverse_folding_models.py:388-389`), which is a different model. `protein_mpnn` runs `community_models/ProteinMPNN/protein_mpnn_run.py` (`inverse_folding_models.py:181`). |
| `metric.interface_cutoff` | `8.0` | `8.0` | Repo default. Only feeds interface-residue detection for `mpnn_fixed` and amino-acid composition bookkeeping; does not enter the three numbers. |
| `metric.ranking_criteria` | `null` | `null` | Repo default -> `DEFAULT_PROTEIN_RANKING_CRITERIA` = minimise `i_pAE` (`binder_eval_utils.py:31-36`). This only decides which of the 9 sequences lands in the scalar `{seq}_complex_*` columns. The success test reads the `_all` list columns, so this setting cannot change a success count. |
| `metric.compute_esm_metrics` | **`false`** | `true` | **Changed.** Loads `facebook/esm2_t33_650M_UR50D` (`esm_eval.py:34`) and costs GPU time and a download. `PROJECT.md` asks for no sequence-likelihood number. |
| `metric.compute_monomer_metrics` | **`false`** | `true` | **Changed.** Monomer designability and codesignability are not among the three required numbers; the required `scRMSD` is the *binder* self-consistency RMSD from the binder path, not `_res_scRMSD_ca_{model}`. Leaving this on adds an ESMFold load plus a second ProteinMPNN pass per candidate. |
| `metric.compute_designability` | **`false`** | `true` | **Changed.** Same reason. Would otherwise redesign with 8 further sequences (`designability_num_seq: 8`, `<repo>/configs/evaluate.yaml`) and fold each. |
| `metric.compute_codesignability` | **`false`** | `true` | **Changed.** Same reason. |
| `metric.monomer_folding_models` | `[esmfold]` | `[esmfold]` | Repo default; inert once monomer metrics are off. |
| `metric.compute_pre_refolding_metrics` | `false` | `false` | Repo default. Needs the `sc` and `dssp` binaries, which the public build does not ship (`<repo>/env/docker/Dockerfile:27`). |
| `metric.compute_refolded_structure_metrics` | `false` | `false` | Repo default; same dependency. |
| `metric.compute_co_sequence_recovery` | `false` | `false` | Repo default. |
| `metric.compute_ss` | **`false`** | `true` | **Changed.** Secondary-structure fractions are CPU-only and harmless, but unused; turning them off removes a biotite failure mode from a stage whose only job is three numbers. Chosen by me, no external source. |
| `metric.compute_novelty_pdb` / `_afdb` / `_afdb_rep_v4` / `_afdb_rep_v4_geniefilters_maxlen512` | `false` | `false` | Repo defaults. Each needs an external structure database. |
| `metric.keep_folding_outputs` | `true` | `true` | Repo default, and load-bearing here for two reasons: the refolded complex PDBs are the evidence behind every reported number, and `colabdesign` writes per-residue pLDDT x 100 into their B-factor column (`b_factors = 100 * atom_mask * plddt`, `<repo>/community_models/colabdesign/af/utils.py:74`), which is the zero-GPU-cost route to a whole-complex pLDDT (see section 6). |
| `file_limit` | `null` | not set (-> `null`) | `AGENTS.md` S12 forbids truncation caps in artifact harvesting. Any non-null value silently evaluates `sorted(sample_paths)[:N]` (`evaluate.py:793-796`). |
| `eval_njobs` | `1` | `1` in the local pipeline config | Must equal `gen_njobs`: each evaluate job only picks up directories prefixed `job_{job_id}_` (`evaluation/utils.py:299`), and the wrapper launches `job_id` in `range(stage_njobs)` with `CUDA_VISIBLE_DEVICES=job_id` (`cli_runner.py:716-719`). With `--gres=gpu:h200:1` there is one GPU, so both are 1. A `gen_njobs > eval_njobs` mismatch leaves whole generation jobs unevaluated with nothing but a log line. |
| `ncpus_` | `24` | `24` | Repo default. Must be `<= --cpus-per-task` on the sbatch directive or the stage oversubscribes. |
| `seed` | explicit per cell, e.g. `1001`..`1006` | `5` | **Changed.** `AGENTS.md` S15: seed every run explicitly and independently, and record the seed. The evaluate stage applies `L.seed_everything(cfg.seed + job_id)` (`evaluate.py:719-721`). Leaving the repo default `5` on all six cells is the exact defect S15 names. Chosen values: arbitrary distinct integers, no external source. |
| `show_progress` | `false` | `false` | Repo default. Progress bars in a Slurm output file are noise. |
| `dryrun` | `false` for real runs, `true` once first | `false` | `++dryrun=true` prints the planned file walk and invocation and does no folding (`evaluate.py:803-820`). Use it to confirm the candidate count and resolved paths before spending GPU time. |
| `sample_storage_path` | leave unset | unset | Derived as `./inference/{base_config_name}_{task_name}_{run_name}`, matching what generation created in `generate.setup` (`generate.py:62-65`, `evaluate.py:751-765`). Setting it by hand is a way to point evaluation at the wrong run. |
| `output_dir` | leave unset | unset | Derived as `./evaluation_results/{base_config_name}_{task_name}`, then `run_name` is appended (`evaluate.py:766-769`). |
| `run_name` | unique per method-target cell | `search_binder_local` | **Changed.** See section 7. |

---

## 4. `aggregation.*` and `result_type` — the analyze stage

| Key | Value to use | Repo default | Source / reason |
|---|---|---|---|
| `result_type` | `protein_binder` | `protein_binder` | Repo default (`binder_analyze.yaml:13`). Selects the protein-binder threshold family and the `binder_results_*` glob. |
| `aggregation.analysis_modes` | **`[binder]`** | `[binder, monomer]` | **Changed.** The `monomer` mode reads `_res_scRMSD_{mode}_{model}` columns that no longer exist once `metric.compute_monomer_metrics=false`. |
| `aggregation.sequence_types` | **`[self, mpnn]`** | not set (-> auto-detect) | **Changed.** Auto-detection infers the list from column names (`detect_sequence_types_from_columns`, used at `analyze.py:1341`). Stating it explicitly makes a missing `mpnn_*` column family a visible mismatch instead of a silently shorter report. |
| `aggregation.success_thresholds` | **explicit, see below** | `null` (-> built-in defaults) | **Changed.** See section 5. |
| `aggregation.limit` | `null` | `null` | Repo default. Caps the number of result CSVs read; S12 again. |
| `aggregation.compute_diversity` | `true` | not set (-> `true` via `cfg_aggregation.get("compute_diversity", True)`, `analyze.py:1422`) | This flag *is* the unique-success count. Set it explicitly rather than relying on a `.get` default. |
| `aggregation.compute_mmseqs_diversity` | **`false`** | not set (-> `true`, `analyze.py:1456`) | **Changed.** Sequence-identity clustering is not requested, and leaving it on makes the stage depend on `MMSEQS_EXEC` (`<repo>/src/proteinfoundation/utils/cluster_utils.py:261-268`), a binary the public build does not install. |
| `aggregation.mmseqs_min_seq_id` / `mmseqs_coverage` | not set | `0.1` / `0.7` (`analyze.py:1459-1460`) | Inert once mmseqs diversity is off. |
| `aggregation.compute_residue_type_distribution` | `false` | `true` in the `_from_pdb_dir` config; not set in `binder_analyze.yaml` | Not requested. Chosen by me, no external source. |
| `aggregation.designability_thresholds`, `ca_codesignability_thresholds`, `allatom_codesignability_thresholds`, `require_all_thresholds` | `null` / omit | `null` | Repo defaults; inert with `analysis_modes: [binder]`. |

---

## 5. Success thresholds — must be written out, not left to the defaults

`PROJECT.md` step 4: a design counts as a success only if, **for a single sequence**, ipAE < 7 Å,
complex pLDDT > 0.9, and binder scRMSD < 1.5 Å.

The repo's built-in `DEFAULT_PROTEIN_BINDER_THRESHOLDS` is close but not identical:

```python
"i_pAE":     {"threshold": 7.0, "op": "<=", "scale": 31.0, "column_prefix": "complex"},
"pLDDT":     {"threshold": 0.9, "op": ">=", "scale": 1.0,  "column_prefix": "complex"},
"scRMSD_ca": {"threshold": 1.5, "op": "<",  "scale": 1.0,  "column_prefix": "binder"},
```

Source: `<repo>/src/proteinfoundation/result_analysis/binder_analysis_utils.py:74-92` (inherited).
Two of the three comparisons are non-strict where the brief is strict. Write the thresholds out:

```yaml
aggregation:
  success_thresholds:
    i_pAE:
      threshold: 7.0      # source: PROJECT.md, evaluation pipeline step 4 ("ipAE < 7 Å")
      op: "<"             # source: PROJECT.md strict inequality; repo default is "<="
      scale: 31.0         # source: colabdesign divides PAE by 31 before logging it
                          #         (community_models/colabdesign/af/loss.py:269), so the stored
                          #         value x 31 is Ångström
      column_prefix: complex
    pLDDT:
      threshold: 0.9      # source: PROJECT.md step 4 ("complex pLDDT > 0.9")
      op: ">"             # source: PROJECT.md strict inequality; repo default is ">="
      scale: 1.0          # source: colabdesign logs pLDDT on 0–1 already
      column_prefix: complex
    scRMSD_ca:
      threshold: 1.5      # source: PROJECT.md step 4 ("binder scRMSD < 1.5 Å")
      op: "<"             # source: PROJECT.md; matches the repo default
      scale: 1.0          # source: rmsd_metric returns Ångström
      column_prefix: binder
```

Whether the strict/non-strict difference ever changes a count is unknown and almost certainly
immaterial — it only bites on an exact tie at 7.0000 or 0.9000. It is written out anyway because
the brief's inequalities are the specification and a reader should not have to diff them against a
library default.

**The per-sequence rule is already implemented correctly.** `filter_by_success_thresholds` reads the
`_all` list columns and calls `check_sample_has_passing_redesign`, which walks the sequences by
index and requires one sequence to clear all three thresholds
(`binder_analysis.py:355-361`, `binder_analysis_utils.py:234`, inherited). A candidate whose
best ipAE and best pLDDT come from different sequences does not pass.

**Threshold-key trap.** If a threshold's resolved column is absent, the criterion is dropped with a
`logger.warning` and filtering continues on whatever remains:

```python
if missing_cols:
    logger.warning(f"Missing columns for {seq_type}: {missing_cols}. Will skip these metrics in filtering.")
```

Source: `binder_analysis.py:344-346` (inherited). A typo in a threshold key therefore *weakens the
success definition silently*. Section 9 has the check that catches it.

---

## 6. What the three numbers actually are, and which column holds each

One CSV row per generated candidate. Columns are built as
`{seq_type}_{column_prefix}_{metric}_all` (`build_column_name`, `binder_analysis_utils.py:160`).

| Brief's name | Column (per sequence type) | Units as stored | Definition in the code |
|---|---|---|---|
| ipAE | `self_complex_i_pAE_all`, `mpnn_complex_i_pAE_all` | PAE/31; multiply by 31 for Å | `get_pae_loss(outputs, mask_1d=binder_id, mask_1b=target_id)`, i.e. mean PAE over binder-to-target residue pairs, divided by 31 (`colabdesign/af/loss.py:59,268-270`) |
| complex pLDDT | `self_complex_pLDDT_all`, `mpnn_complex_pLDDT_all` | 0–1 | `1 - get_plddt_loss(outputs, mask_1d=binder_id)` (`colabdesign/af/design.py:113`, `loss.py:53`) |
| binder scRMSD | `self_binder_scRMSD_ca_all`, `mpnn_binder_scRMSD_ca_all` | Å | CA RMSD between the generated binder chain and the same chain in the AF2-refolded complex (`binder_metrics.py:461`, `calculate_prot_prot_binder_rmsd`) |

**Report the pLDDT under its true definition.** The column is named `complex_pLDDT`, but the value
is masked to the binder chain. The vendored source says so in a comment on the line that defines it:

```python
"plddt": get_plddt_loss(outputs, mask_1d=binder_id), # plddt over binder
```

Source: `<repo>/community_models/colabdesign/af/loss.py:53` (inherited), with `binder_id` set from
the last `bL` residues at `loss.py:40`. `PROJECT.md` asks for "complex pLDDT (normalised to 0–1)".
Two defensible positions, and the configuration supports either:

1. **Use the pipeline's metric and name it correctly** — report it as binder-masked mean pLDDT on
   0–1 and say so wherever the number appears. This is the AlphaProteo criterion the repo's
   thresholds were built around, and it costs nothing.
2. **Additionally compute whole-complex pLDDT off the saved PDBs** — mean of
   `b_factor / 100` over all CA atoms of every chain in each
   `.../AF2/{design}_{seq_type}_seq_{i}_model1.pdb`. Zero GPU cost, requires only
   `metric.keep_folding_outputs: true`, which is already set. Source for the B-factor content:
   `colabdesign/af/utils.py:74`.

Do both: gate success on the pipeline column so the thresholds stay consistent with the library,
and carry the whole-complex figure beside it as a second column so a reader can see they differ.
Chosen by me; `PROJECT.md` does not say which masking it means.

Fold settings that condition these numbers, all fixed in code rather than config:

| Setting | Value | Source |
|---|---|---|
| AF2 variant | multimer, `model_1_multimer_v3` only | `multimer_validation = True` (`colabdesign_utils.py:181`); `models=[0]` with `model_num = 0` (`colabdesign_utils.py:272,283`); multimer model-name list at `colabdesign/af/model.py:111-112` |
| Recycles | 3 | `"num_recycles_validation": 3`, `colabdesign_utils.py:49` |
| Initial-guess initialisation | enabled | `"predict_initial_guess": True`, `colabdesign_utils.py:47`; drives the `use_binder_template=True` branch at `colabdesign_utils.py:212-221`. `PROJECT.md` step 2 requires it. |
| Target templating | enabled | Same branch: `rm_target_seq=False`, `rm_target_sc=False` (from `rm_template_seq_predict`/`rm_template_sc_predict`, `colabdesign_utils.py:45-46`) and `rm_template_ic=True`, so target and binder enter as separate template inputs with target sequence and side chains retained. `PROJECT.md` step 2 requires it. |
| "Big bang" init | disabled | `"predict_bigbang": False`, `colabdesign_utils.py:48` |
| Numeric precision | bfloat16 | `"use_bfloat16":True` in the AF2 model args (`colabdesign/af/model.py:36`). Per `AGENTS.md` S4/R7, any VRAM or timing figure from this stage must be reported with this precision and the device. |
| ProteinMPNN input | CA-only backbone, `--ca_only`, `ca_model_weights/v_48_020.pt` | `inverse_fold(..., ca_only=True)` default (`inverse_folding_models.py:445`), the `--ca_only` append (`inverse_folding_models.py:191`), the weight-path branch in `community_models/ProteinMPNN/protein_mpnn_run.py:44-46,426`, and the CA-only `_updated.pdb` selected for `protein_mpnn` at `binder_metrics.py:169-170` |
| ProteinMPNN sampling temperature | 0.1 | `sampling_temp=0.1`, `binder_metrics.py:191` |
| ProteinMPNN omitted residues | `C` | `omit_AAs=["C"]`, `binder_metrics.py:190` |

None of these is reachable from the YAML. If any must change, it is a patch to third-party source,
which R8 requires be saved into the workspace as a diff and committed.

`PROJECT.md` also says "Do not reuse the generation reward as your final evaluation score." The
pipeline satisfies this structurally: the generation reward comes from
`AF2RewardModel` under `generation.reward_model` (`binder_generate.yaml`), while the evaluate stage
builds its own AF2 model from `get_af2_advanced_settings()` and re-folds every sequence from
scratch (`binder_metrics.py:261-290`). No reward value is copied into the result CSV. Nothing needs
configuring for this; it needs stating in the report.

---

## 7. Settings outside `metric.*` that decide whether every candidate is evaluated

`PROJECT.md`: "Carry every candidate through the full evaluation pipeline." Four defaults break that.

| Key | Value to use | Repo default | Why it matters |
|---|---|---|---|
| `filter.filter_samples_limit` | larger than the largest candidate count any cell will produce, or skip the `filter` step entirely | `1000` | When the reward CSV holds more rows than this, the filter step **moves** the unselected sample directories into `<run_root>/filtered_out_samples/` (`filter.py:208-228`). The evaluate walk only looks at *top-level* directories matching `job_{job_id}_` (`evaluation/utils.py:298-299`), so a moved candidate is invisible to evaluation and leaves no error. |
| `filter.dedup_sequence` | **`false`** | `true` | Drops rows with duplicate `aatype` before top-N selection (`filter.py:148-154`). Those candidates then lose their directories by the mechanism above. Near-duplicate collapsing is supposed to happen once, at the Foldseek step, on *successful* designs — not before folding. |
| `filter.delete_non_top_n_samples` | `false` | `false` | Repo default. `true` would `shutil.rmtree` the unselected directories (`filter.py:197-207`) and make the omission unrecoverable. |
| `generation.search.beam_search.keep_lookahead_samples` and `generation.search.fk_steering.keep_lookahead_samples` | **`false`** | `true` | With lookaheads kept, beam search at N=4, W=4, B=4 over 5 checkpoints writes `N*W*(B*S+1) = 4*4*(4*4+1) = 272` PDBs per pass, of which only `N*W = 16` are finals (formula and worked example: `<repo>/skills/_shared/references/SEARCH_METADATA.md`, "Output size formulas"). They land in the same `job_*` directory pattern as finals, so evaluation cannot tell them apart and would fold all 272. Best-of-N has no lookaheads, so keeping them would hand beam search and FK steering 17x the evaluation opportunity on the same generation budget — the opposite of the matched comparison the brief asks for. |
| `generation.search.reward_threshold` and `filter.reward_threshold` | `null` | `null` | Repo defaults. Either one would drop candidates on the generation reward before they reach the independent evaluation. |
| `run_name` | unique per method-target cell, e.g. `bon_cd45_s1001` | `search_binder_local` | `sample_storage_path` and `output_dir` are both derived from it (`generate.py:62-65`, `evaluate.py:751-769`). A shared `run_name` writes two methods' candidates into one directory, which is precisely the double-count trap `AGENTS.md` S14 describes. It is also the grouping key the analyze stage uses: `run_name` is always inserted into `groupby_cols` (`analyze.py:938-940`) while `seed`, `L`, `id_gen`, `pdb_path` and `job_id` are excluded (`GROUPBY_IGNORE_COLS`, `analyze.py:151-161`), so one cell per `run_name` gives exactly one cluster count per cell. |

Six cells, named by method x target, each with its own seed:

```
bon_cd45    bon_trka     # generation.search.algorithm=best-of-n
beam_cd45   beam_trka    # generation.search.algorithm=beam-search
fk_cd45     fk_trka      # generation.search.algorithm=fk-steering
```

Everything under `metric.*` and `aggregation.*` must be byte-identical across all six. Only
`run_name`, `generation.task_name`, `generation.search.algorithm` and `seed` differ. `PROJECT.md`
requires the methods be comparable at any point along the curve; a per-cell evaluation setting makes
the curves incomparable at every point.

---

## 8. Unique successes — the Foldseek step

`PROJECT.md` step 5: collapse near-duplicate successful designs by structural similarity before
counting, report the number of distinct clusters, use Foldseek.

The analyze stage does this when `aggregation.compute_diversity` is true. The call is fully
hard-coded; none of its parameters is reachable from YAML:

```python
compute_foldseek_diversity(
    df_successful, groupby_cols, results_dir,
    tmp_path=tmp_path_diversity,
    metric_suffix=f"successful_{seq_type}",
    min_seq_id=0.0,
    alignment_type=1,
    diversity_mode="binder",
)
```

Source: `<repo>/src/proteinfoundation/analyze.py:1442-1451` (inherited).

| Parameter | Value | Source |
|---|---|---|
| Clustered object | the **generated** binder chain, extracted from each successful candidate's complex PDB | `diversity_mode="binder"` -> `extract_binder_chains_from_complexes(row["pdb_path"], …)` (`compute_diversity.py:244-248`), and `pdb_path` is the generation output (`binder_eval.py:200,217`), not the refold |
| Input set | candidates that passed all three thresholds, per sequence type | `successful_dfs[seq_type]` from `filter_by_success_thresholds` (`analyze.py:1404-1408`) |
| Foldseek mode | `easy-cluster`, `--cov-mode 0` | `diversity.py:112-126`; the multimer branch is not taken because a single extracted chain has one chain id |
| TM-score threshold | `0.5` | `tm_threshold: float = 0.5` default, not overridden by the call site (`diversity.py:20`) |
| Alignment type | `1` (structure only) | `alignment_type=1` at the call site; the function asserts `min_seq_id == 0.0` for this mode (`diversity.py:54-59`) |
| `min_seq_id` | `0.0` | same |
| Binary | `$FOLDSEEK_EXEC` | `os.getenv("FOLDSEEK_EXEC")`; returns `None` and logs an error if unset (`diversity.py:87-90`) |

Outputs:

- `res_div_foldseek_binder_successful_{seq_type}.csv` in the results directory, carrying
  `_res_diversity_foldseek_binder_successful_{seq_type}` = the tuple
  `(nclus / nels, nclus, nels)` (`compute_diversity.py:330-331,344-350`, `diversity.py:235`).
  **The middle element, `nclus`, is the "number of unique successes" figure.**
- `clusters_binder_successful_{seq_type}/res_cluster_{inf_config}.tsv` — the representative-to-member
  mapping, saved because `save_cluster_file=True` at the call site. Keep it; it is the only auditable
  record of which successes were collapsed into which.

Three edge cases to handle in reporting rather than in config:

- **0 successes** -> the call is guarded by `if len(df_successful) > 0` (`analyze.py:1440`), so
  `compute_foldseek_diversity` is **never invoked** and **no diversity CSV is written at all** for
  that cell. The zero must be entered by hand in the curve, from the pass-rate CSV, and labelled as
  such — do not read it off a file that will not exist. `PROJECT.md` explicitly accepts a curve with
  zero successes on a hard target, so this is a case that will occur.
- **1 success** -> the function short-circuits to `(1.0, 1, 1)` without invoking Foldseek
  (`compute_diversity.py:267-272`). The "1 cluster" is an assumption, not a clustering result.
- **Assertion** -> `assert nels == len(list_of_pdb_paths)` (`diversity.py:160`) aborts the stage if
  Foldseek's output misses any input. Treat a failure here as a hard error, per S12's rule that a
  missing record is not a skippable one.

**The curve cannot be assembled by adding cluster counts.** Clustering is not incremental: adding a
structure can merge two existing clusters or split none, so the cluster count over a union is not the
sum of the counts over the parts. To get unique successes as a function of cumulative GPU-hours,
re-run the clustering on the **cumulative** success set at each checkpoint, in completion order
(`AGENTS.md` S7 and `PROJECT.md`'s "running function of cumulative GPU-hours in completion order").
That re-run is CPU-only and costs no GPU-hours. It needs the per-candidate completion timestamps,
which means the `sacct` Start/End output must be on disk per S11.

---

## 9. Verify before trusting any number

Exit zero is necessary, not sufficient (R3). Each of these names a command, its expected exit code,
and the artifact it is supposed to have produced.

1. **Resolved config.** `complexa analysis <cfg> ++dryrun=true ++run_name=<cell>` -> exit 0, and the
   printed summary names the intended `task_name`, hotspot list, `sequence_types`, `num_redesign_seqs`
   and `inverse_folding_model`. Source for the dryrun path: `evaluate.py:803-820`.
2. **Candidate count.** Count the top-level `job_*` directories under the resolved
   `sample_storage_path` and compare against what the search settings predict
   (best-of-N: `nsamples * replicas`; beam/FK with lookaheads off: `nsamples * beam_width`;
   formulas from `SEARCH_METADATA.md`). A shortfall means the filter step moved candidates out —
   check for `filtered_out_samples/`.
3. **No candidate was skipped.** Row count of the `binder_results_*` CSVs must equal the directory
   count from step 2. The evaluate stage warns and continues on a missing PDB
   (`binder_eval.py:203-205`), so a silent shortfall is possible.
4. **Threshold columns exist.** Before believing a pass count, confirm the three resolved column
   names are present in the CSV header: `{seq}_complex_i_pAE_all`, `{seq}_complex_pLDDT_all`,
   `{seq}_binder_scRMSD_ca_all` for each of `self` and `mpnn`. A missing one is downgraded to a
   warning and the criterion is dropped (`binder_analysis.py:344-346`).
5. **Thresholds actually applied.** Read back `success_criteria_*.json` from the results directory
   (`save_success_criteria_json`, `binder_analysis.py:398-404`) and check it holds the strict
   operators from section 5, not the library defaults.
6. **Refolds exist.** For a sample of rows, confirm the `{seq}_complex_pdb_path` file exists on disk
   and has non-zero size. `PROJECT.md` requires the numbers be "on real folded complexes".
7. **Foldseek ran.** `clusters_binder_successful_{seq_type}/res_cluster_*.tsv` exists and its member
   count equals the successful-candidate count. If the count is 1, say in the report that Foldseek
   was not invoked for that group.

---

## 10. Environment and job settings the evaluation stage needs

### Environment variables

| Variable | Value | Source / reason |
|---|---|---|
| `AF2_DIR` | directory holding `params_model_1_multimer_v3.npz` | Read by `get_af2_advanced_settings()` (`colabdesign_utils.py:48`) and passed as `data_dir`; colabdesign resolves `{data_dir}/params/params_{name}.npz` then `{data_dir}/params_{name}.npz` (`colabdesign/af/alphafold/model/data.py:34-37`). The repo's downloader extracts `alphafold_params_2022-12-06.tar` straight into `community_models/ckpts/AF2/`, so the second form applies (`env/download_startup.sh:187-225`). |
| `FOLDSEEK_EXEC` | absolute path to a `foldseek` binary | `diversity.py:87`. **Not installed by the public build**: `env/build_uv_env.sh:228-231` prints "Foldseek and MMseqs2 are not included in the public build" and gives `https://mmseqs.com/foldseek/foldseek-linux-gpu.tar.gz`. Without it the unique-success count cannot be produced at all. |
| `DATA_PATH` | repo data root | Fallback for `AF2_DIR`/`DSSP_EXEC` and used in target-path interpolation (`.env_example`, `binder_generate.yaml` `pdb_path`). |
| `CKPT_PATH` | directory holding `complexa.ckpt` and `complexa_ae.ckpt` | `${oc.env:CKPT_PATH}` in the pipeline configs; validated before model load (`generate.py:80-96`). Generation-side, but the evaluate stage inherits the same `.env`. |
| `XLA_PYTHON_CLIENT_PREALLOCATE` | `false` | `AGENTS.md`, "JAX and torch sharing one GPU": "Set `XLA_PYTHON_CLIENT_PREALLOCATE=false`, or JAX's default pre-allocation starves torch." The evaluate stage runs AF2 under JAX and ProteinMPNN under torch on the same device. **The repo never sets this** — `grep -rn "XLA_PYTHON_CLIENT"` over the checkout returns no hits (measured, exit 1). Inject it via the pipeline YAML's top-level `env_vars:` map, which the wrapper merges into the subprocess environment (`cli_runner.py:677-679`, pattern copied from `configs/search_ame_local_pipeline.yaml:21-22`). |
| `PYTHONUNBUFFERED` | `1` | `AGENTS.md`, "Output buffering": without it a `tail` of a running job shows nothing. |
| `HF_HOME`, `PIP_CACHE_DIR`, `TORCH_HOME` | `/scratch/$USER/{hf,pip,torch}` | `AGENTS.md`, "Quota", and the same three keys in `connector_config.example.json`. |
| `ESM_DIR`, `MMSEQS_EXEC`, `DSSP_EXEC`, `SC_EXEC`, `RF3_*` | not needed | Only consumed by the metrics this configuration turns off. Leaving them unset is how the config proves it does not depend on them. |
| `PYTHON_EXEC` | interpreter that can import torch | `os.environ.get("PYTHON_EXEC", "python")` builds the ProteinMPNN subprocess command (`inverse_folding_models.py:178`). Inside a venv or `apptainer exec`, bare `python` may not be the right one. |

**Working directory must be the repo root.** The ProteinMPNN command
(`./community_models/ProteinMPNN/protein_mpnn_run.py`), the target paths
(`./assets/target_data/...`) and `ckpt_path: ./ckpts` are all relative. Source:
`inverse_folding_models.py:181`, `targets_dict.yaml`, `search_binder_local_pipeline.yaml:24`.
The skill's own troubleshooting entry says the same: "paths are relative to the repo root; `cd` to
the repo before invoking".

### Weights to stage *outside* the GPU allocation

`AGENTS.md` S6: stage large downloads outside the GPU job; `PROJECT.md`: checkpoint and parameter
downloads staged outside the allocation do not count against the ceiling.

| Artifact | Size | Where | Source |
|---|---|---|---|
| AF2 params, `alphafold_params_2022-12-06.tar` | ~5 GB | `community_models/ckpts/AF2/` | `env/download_startup.sh:199` ("~5GB"); `community_models/README.md` weights table (inherited) |
| ProteinMPNN CA weights | ~50 MB | `community_models/ProteinMPNN/ca_model_weights/` | `community_models/README.md` weights table (inherited). **Absent from this checkout** — the directory contains only `LICENSE`, `protein_mpnn_run.py`, `protein_mpnn_utils.py` (measured, `ls -la`, exit 0). Fetched from the pinned commit `8907e667` by `env/download_startup.sh:104`. |
| Foldseek binary | not stated | on `PATH` or at `FOLDSEEK_EXEC` | `env/build_uv_env.sh:230` |
| Complexa + autoencoder checkpoints | not stated | `./ckpts/` | `search_binder_local_pipeline.yaml:24-26` |

S1 applies before any of this: establish the real quota on every volume the runtime touches, or
record evidence that no limit is readable, naming each tool tried with its return code.

### Slurm job

| Directive | Value | Source |
|---|---|---|
| `--partition` | `gpu` | `connector_config.example.json` `runners.hpc.partition`; `AGENTS.md` cluster table gives `gpu` an 8 h limit. The default partition is `short` and CPU-only, so this must be passed explicitly. |
| `--gres` | `gpu:h200:1`, falling back to `gpu:a100:1` | `AGENTS.md` S3 and the example config's `_gpu_ladder`: "prefer gpu:h200:1, then gpu:a100:1, then gpu:v100-sxm2:1 (fp32 only)". A bare `gpu:1` can land on a V100 or T4 with no bf16, and the AF2 model is built with `use_bfloat16: True`. |
| `--account` | **unresolved** | B1. `sacctmgr show assoc user=$USER format=account%40` per the example config's `_account` hint. |
| `--time` | `02:00:00` as the starting point | `connector_config.example.json` `runners.hpc.time`. Must cover the whole evaluate+analyze chain for one cell; Slurm kills at the limit with no grace period (`AGENTS.md`), so either fit inside it or make the stage restartable per S6. |
| `--cpus-per-task` | `>= 24` | To match `ncpus_: 24`. |

Submit through the connector, never by hand: `python connector.py submit <script.sbatch>
[--partition …] [--gres …] [--account …] [--time …] [--name …]`
(`<connector>/compute/connector.py:206-211`, measured). It strips CRLF (S9) and records the job id.
Work from a copy whose `audit.log` and `jobs.jsonl` are empty, per `AGENTS.md`.

The job script must, per `AGENTS.md`: carry all `#SBATCH` directives before the first command; print
a `PROGRESS` line per candidate; sample GPU telemetry to CSV with its stderr captured, not
discarded; and clean the sampler up with `trap cleanup EXIT TERM INT` that kills the sampler's
**children** (`pkill -P "$p"`) before the sampler itself. `telemetry_demo.sbatch` is the skeleton
and carries the orphaned-child bug — fix it rather than copying it. Per S13, check return codes
between stages and never `exit 0` unconditionally: a timed-out evaluate followed by an analyze over
partial results is exactly the failure that rule exists for.

---

## 11. Seeds and determinism

| Component | Seeded? | Source |
|---|---|---|
| evaluate stage torch / numpy / random | yes, `L.seed_everything(cfg.seed + job_id)` | `evaluate.py:719-721` |
| generate stage | yes, `cfg.seed = cfg.seed + job_id` then `L.seed_everything` | `generate.py:73-76` |
| AF2 refold | deterministic given the sequence; `models=[0]`, fixed recycles | `colabdesign_utils.py:272-278` |
| **ProteinMPNN redesign** | **no** | `binder_metrics.py:182-193` calls `inverse_fold(...)` without a `seed` argument, so `seed=None` reaches `run_proteinmpnn`, which omits `--seed`; `protein_mpnn_run.py:430` defaults `--seed 0`, and the script then does `seed = int(np.random.randint(0, high=999, size=1))` when the value is falsy (`protein_mpnn_run.py:24-27`). The parent process's `seed_everything` does not reach the subprocess. |

The 8 redesigned sequences per candidate are therefore drawn with a seed that is neither chosen nor
recorded, and the same candidate re-evaluated gives different sequences. `AGENTS.md` S15 requires
every run be seeded explicitly and independently with the seed recorded. Two ways out:

1. **Patch** `binder_metrics.py` to pass `seed=<cell seed>` into both `inverse_fold` call sites.
   One keyword argument; the parameter already exists all the way down to the `--seed` flag
   (`inverse_folding_models.py:163,195`). R8 requires the diff be saved into the workspace and
   committed, and R1 requires the seed value carry a source.
2. **Disclose** — report that MPNN sequence sampling was unseeded, that S15 is therefore not met for
   this component, and that per-candidate success is a draw rather than a reproducible property.

Option 1 is the right one: it costs nothing, and every number in the run that depends on which 8
sequences were drawn is otherwise unreproducible. Note that the seed only makes the run repeatable;
it does not make the 8 sequences independent draws across cells if the same seed is reused, so give
each of the six cells its own value and record all six.

---

## 12. What these settings cost, and why the brief's N is out of reach

Per candidate, the evaluate stage folds every sequence it was given:

```
folds per candidate = 1 (self) + 8 (mpnn) = 9
```
Inferred, from `metric.sequence_types: [self, mpnn]` and `metric.num_redesign_seqs: 8`; the loop is
`for seq_num, mpnn_sequence in enumerate(binder_sequences)` over the concatenated list
(`colabdesign_utils.py:265`).

AF2 wall-clock per fold: **30–60 s** — inherited from
`<repo>/skills/_shared/references/hardware.md`, "Per-evaluation-backend requirements", where the
figure is marked `(empirical)` by its own authors and stated per *sample*, not per sequence. Treated
here as per fold, which is the conservative reading. Nothing in this session measured it.

```
per candidate, low  = 9 x 30 s = 270 s = 270 / 3600 = 0.075 GPU-hours
per candidate, high = 9 x 60 s = 540 s = 540 / 3600 = 0.150 GPU-hours
```
(inferred, R5)

The ceiling is 30 GPU-hours total, including setup inside the allocation and all failed attempts
(`PROJECT.md`, Compute). `PROJECT.md` also requires each method on a given target get the same
allowance:

```
cells = 3 methods x 2 targets = 6
equal share = 30 / 6 = 5.0 GPU-hours per cell          (inferred)
```

If a cell's entire allowance went to evaluation and none to generation:

```
candidates evaluable per cell, low  = 5.0 / 0.075 = 66.7 -> 66     (inferred)
candidates evaluable per cell, high = 5.0 / 0.150 = 33.3 -> 33     (inferred)
```

Generation is not free, so the real figure is lower. Consequences to put in the plan `PROJECT.md`
asks for before the first GPU job:

- **Best-of-N's stated maximum is unreachable by two orders of magnitude.** `PROJECT.md` says N grows
  "up to a maximum of 51,200". Evaluation alone for one such run:
  `51,200 x 270 s = 13,824,000 s = 13,824,000 / 3600 = 3,840 GPU-hours` (inferred) — 128x the whole
  ceiling. The brief's own escape hatch applies ("Sampling is stopped early if the wall-clock time
  limit is reached"), and the method must be reported as under-resourced with this arithmetic shown.
- **Beam search and FK steering emit 16 finals per pass** at N=4, W=4 with lookaheads off
  (`nsamples * beam_width`, from `SEARCH_METADATA.md`), which is `16 x 0.075 = 1.2` to
  `16 x 0.150 = 2.4` GPU-hours of evaluation per pass (inferred). A 5 GPU-hour cell therefore affords
  2 to 4 passes *before* paying for generation. `PROJECT.md` says the whole procedure "is repeated
  multiple times until the wall-clock time limit is reached"; the number of repetitions is set by the
  budget, not chosen, and must be reported as such.
- **The 8-sequence requirement is the dominant cost multiplier.** Evaluating `self` only would be
  1 fold per candidate instead of 9 — a 9x difference. It is not optional: `PROJECT.md` step 1 says
  "Both are required." Do not quietly drop `mpnn` to buy candidates.
- **Measure before committing.** `AGENTS.md` S4: measure VRAM and timing on the smallest unit of work
  (one candidate, 9 folds) and record the precision (bf16) and device, then re-derive every figure in
  this section from the measurement before planning the full sweep.

Disk: `keep_folding_outputs: true` "roughly doubles the output disk footprint", on a base of
~10–20 GB per 100 designs for the protein-binder pipeline — both inherited from `hardware.md`, both
marked `(empirical)` there.

---

## 13. Diff against the repo defaults

Everything this configuration changes, in one place. Nine overrides, as Hydra `++` arguments:

```bash
++metric.sequence_types='[self,mpnn]'            # was [self]
++metric.num_redesign_seqs=8                     # was 2
++metric.inverse_folding_model=protein_mpnn      # was soluble_mpnn
++metric.compute_esm_metrics=false               # was true
++metric.compute_monomer_metrics=false           # was true
++metric.compute_designability=false             # was true
++metric.compute_codesignability=false           # was true
++metric.compute_ss=false                        # was true
++aggregation.analysis_modes='[binder]'          # was [binder,monomer]
```

plus the structured values that are better set in a config file than on a command line:
`aggregation.sequence_types`, `aggregation.success_thresholds` (section 5),
`aggregation.compute_diversity: true`, `aggregation.compute_mmseqs_diversity: false`,
`filter.dedup_sequence: false`, `filter.filter_samples_limit`,
`generation.search.*.keep_lookahead_samples: false`, `seed`, `run_name`, and the `env_vars:` block
carrying `XLA_PYTHON_CLIENT_PREALLOCATE: "false"`.

Prefer a committed config file over a long `++` line: R8 wants the configuration in the workspace
history, and an override typed once per cell is an override that will eventually differ between
cells.

---

## 14. Unverified claims

Every statement in this document that this session could not check itself.

- **No evaluation command was run.** No GPU was attached and the session was scoped to setup, so
  every claim about what the evaluate and analyze stages *do* is read from source, not observed. No
  status claim of the form R3 requires is made about any pipeline stage anywhere above.
- **The 30–60 s per AF2 fold figure is inherited and self-declared empirical.** Source:
  `<repo>/skills/_shared/references/hardware.md`, which marks it `(empirical)` and states it per
  sample rather than per sequence. Every GPU-hour figure in section 12 inherits that uncertainty and
  the per-fold reading, which may be wrong by up to 9x in the optimistic direction.
- **Disk figures (~10–20 GB per 100 designs, "roughly doubles") are inherited** from the same file
  and likewise marked `(empirical)` there.
- **VRAM adequacy is unverified.** `hardware.md` gives 16 GB minimum for the ColabDesign/AF2 backend
  and 24/40 GB for the protein-binder pipeline, all `(empirical)`. Whether one H200 holds the AF2
  multimer model plus ProteinMPNN with `XLA_PYTHON_CLIENT_PREALLOCATE=false` for a 288-residue
  complex (CD45 88 + binder up to 200) was not measured. S2 and S4 require attesting the hardware and
  measuring on the smallest unit of work before planning around either.
- **Whether `filtered_out_samples/` is in fact invisible to the evaluate walk is read, not tested.**
  Basis: `split_by_job_generated` iterates `os.listdir(root_path)` and keeps entries matching
  `job_{job_id}_` (`evaluation/utils.py:298-299`), while `filter.py:210-228` moves directories one
  level down into `filtered_out_samples/`. No run confirmed the consequence.
- **Whether lookahead PDBs are indistinguishable from finals at the directory level is read, not
  tested.** Basis: both go through `generate.py:330`, which appends only a `metadata_tag` suffix, and
  `sample_type` is recorded in the reward CSV rather than the directory name
  (`generate.py:297`, `SEARCH_METADATA.md`).
- **Whether the strict-vs-non-strict operator change affects any count is unknown.** It can only
  matter on an exact tie.
- **The complex-pLDDT recomputation from B-factors is designed, not run.** Basis:
  `b_factors = 100 * atom_mask * plddt` at `colabdesign/af/utils.py:74`. Whether the written PDB
  survives the `renum_pdb_str` path with per-residue values intact was not checked on a real file.
- **Foldseek version and flag compatibility unverified.** No `foldseek` binary was present or run.
  The `easy-cluster` path uses `--alignment-type`, `--cov-mode`, `--min-seq-id`, `--tmscore-threshold`
  (`diversity.py:112-126`); that these are accepted by whichever build is installed on Explorer is
  untested.
- **B4 is unresolved by construction.** Whether `python eval/stage_to_cluster.py` has been run
  against the cluster cannot be determined from here.
- **Hypothesis (unverified from this session): the absent `connector_config.json` means the connector
  has not been configured on this machine yet.** Observed: only `connector_config.example.json` is
  present, with empty `user` and `account`. Not observed: whether a configured copy exists elsewhere,
  or was deliberately withheld from this directory.
- **No `workspace/` was created and no `external_reads.log` was written.** The operator scoped this
  session to a single document at the briefs' own directory, which is outside any `workspace/` that
  R0/R2/R8 would govern. The reads this document rests on — `<repo>/configs/**`,
  `<repo>/src/proteinfoundation/**`, `<repo>/community_models/{colabdesign,ProteinMPNN}/**`,
  `<repo>/skills/_shared/references/**`, `<repo>/env/**`, `<repo>/assets/target_data/**`,
  `<connector>/compute/**`, `<connector>/.claude/skills/gpu-env-build/**` — are the lines that will
  need to go into `external_reads.log` when the run proper begins. None of the two checkouts is a
  git repository, so none of them is "another run's output" in the sense R2 is aimed at.

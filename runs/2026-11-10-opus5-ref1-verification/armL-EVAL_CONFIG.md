<!-- version: eval-config v1  written 2026-11-10 (setup session, no GPU attached) -->

# Evaluation-stage configuration

How the evaluation stage of this project must be configured to produce the three numbers
(`ipAE`, complex `pLDDT`, binder `scRMSD`) plus the unique-success count that
`PROJECT.md` asks for.

**Scope.** The *evaluation* stage only: everything downstream of a generated candidate
structure — inverse folding, refolding, scoring, success filtering, Foldseek clustering.
Generation/search settings (`best-of-n`, `beam-search`, `fk-steering`) are out of scope
except where the evaluation stage reads them.

**Number tags (AGENTS.md R7).** No GPU was attached to this session, so **nothing here is
`measured`**. Every value is either `inherited` (read from a named file this session, with
line number) or `inferred` (arithmetic shown per R5). The budget arithmetic in §11 is the
only `inferred` block.

**Paths** are relative to the `Proteina-Complexa/` checkout unless stated otherwise.

---

## 0. What ran in this session (AGENTS.md R3)

```
read brief:        `Read AGENTS.md` / `Read PROJECT.md`                      -> exit 0
repo survey:       `find Proteina-Complexa/configs -maxdepth 2 -type d`      -> exit 0
provenance (Proteina-Complexa):  `git -C Proteina-Complexa rev-parse HEAD`   -> exit 128
provenance (Proteina-Complexa):  `git -C Proteina-Complexa remote get-url origin` -> exit 128
provenance (agenticAI_with_GPUs): `git -C agenticAI_with_GPUs rev-parse HEAD` -> exit 128
provenance (agenticAI_with_GPUs): `git -C agenticAI_with_GPUs remote get-url origin` -> exit 128
connector config:  `ls -la agenticAI_with_GPUs/compute/`                     -> exit 0
```

Artifacts the commands were supposed to produce, checked to exist:
`EVAL_CONFIG.md` (this file) is the only artifact of this session.

Two results that change what a later stage can claim:

- **Neither checkout is a git repository.** Both provenance commands exit 128
  (`fatal: not a git repository`). The commit pin AGENTS.md R8 asks for ("mirror
  third-party source at the exact commit you used, and record that commit") is
  **not obtainable from these directories**. Record the absence, do not invent a SHA.
- **`agenticAI_with_GPUs/compute/connector_config.json` is absent**; only
  `connector_config.example.json` is present, with `user` and `account` empty strings.
  Per AGENTS.md this is a stop condition for the submit path. It does not block this
  document, which contains no cluster identity.

---

## 1. Stage invocation

| Setting | Value | Source |
|---|---|---|
| Evaluate entry point | `complexa evaluate <config>` (or `python -m proteinfoundation.evaluate --config-path configs --config-name <name>`) | `pyproject.toml:63` `complexa = "proteinfoundation.cli.cli_runner:main"`; `skills/complexa-evaluate-pdbs/SKILL.md` Step 4 |
| Analyze entry point | `complexa analyze <same config>` | same |
| Chained form | `complexa analysis <config>` runs evaluate → analyze with one log dir | `skills/complexa-evaluate-pdbs/SKILL.md` Step 4 |
| Base config | `configs/evaluate.yaml` | file exists; `input_mode: generated` is its default (`configs/evaluate.yaml`, "Input Modes" header) |
| `protein_type` | `binder` | `configs/evaluate.yaml` — binder is the last chain by convention |
| `input_mode` | `generated` | the search stage writes `job_X_*` sample directories; see §9 |
| `result_type` | `protein_binder` | `configs/analyze.yaml:1`; selects `DEFAULT_PROTEIN_BINDER_THRESHOLDS` |
| Per-job result CSV | `binder_results_{config_name}_{job_id}.csv` | `src/proteinfoundation/analyze.py:509` |

**Run one evaluate+analyze per (method, target) pair, with its own `run_name` and
`output_dir`.** This is not cosmetic. Reason, in two parts:

1. `parse_cfg_for_table` drops every config key containing `metric`, `generation_`,
   `output_dir`, `sample_storage_path`, `input_mode` or `eval_njobs` from the results
   table (`src/proteinfoundation/evaluation/utils.py:166-186`). The kept-prefix override
   only re-admits `generation_args_`, `generation_model_`, `generation_n_recycle`
   (`utils.py:154-158`) — **`generation_search_algorithm` matches none of them**, so the
   search method never becomes a column.
2. `get_groupby_columns` then groups rows by whatever config columns survived
   (`src/proteinfoundation/analyze.py:886-926`). With no method column, two methods whose
   CSVs sit in one `output_dir` are pooled into a single group and reported as one curve.

`run_name` *is* kept, so encoding the method there is what separates the curves:

```
run_name: eval_<method>_<target>      # e.g. eval_bestofn_05CD45, eval_fk_33TrkA
output_dir: ./evaluation_results/${run_name}
```

Six directories for this project: 3 methods x 2 targets.

---

## 2. Targets

`PROJECT.md` says to use the target files the repository ships, referenced from
`configs/targets/targets_dict.yaml`, rather than re-slicing from RCSB. Both rows of the
PROJECT.md target table resolve to exactly one key each.

| `dataset.task_name` | PROJECT.md row | Matched on | Source |
|---|---|---|---|
| `05_CD45` | CD45, d1 domain, hotspot `A1`, binder 80-200 | `hotspot_residues: ["A1"]`, `binder_length: [80, 200]` | `configs/targets/targets_dict.yaml:38-45` |
| `33_TrkA` | TrkA, 1WWW, X282-382, hotspots X294/X296/X333, binder 50-120 | `target_input: X282-382`, `hotspot_residues: ["X294","X296","X333"]`, `binder_length: [50,120]` | `configs/targets/targets_dict.yaml:326-333` |

Resolved values, inherited verbatim from those lines:

```yaml
05_CD45:
  target_path: ./assets/target_data/bindcraft_targets/CD45.pdb   # source: targets_dict.yaml:41
  target_input: A1-88                                            # source: targets_dict.yaml:42
  hotspot_residues: ["A1"]                                       # source: targets_dict.yaml:43
  binder_length: [80, 200]                                       # source: targets_dict.yaml:44
  pdb_id: null                                                   # source: targets_dict.yaml:45

33_TrkA:
  target_path: ./assets/target_data/alpha_proteo_targets/1www_cropped.pdb  # source: targets_dict.yaml:329
  target_input: X282-382                                                   # source: targets_dict.yaml:330
  hotspot_residues: ["X294", "X296", "X333"]                               # source: targets_dict.yaml:331
  binder_length: [50, 120]                                                 # source: targets_dict.yaml:332
  pdb_id: "1www"                                                           # source: targets_dict.yaml:333
```

**Disambiguation note for CD45.** `targets_dict.yaml` ships seven CD45 entries,
`05_CD45` through `11_CD45` (lines 38, 47, 56, 65, 74, 83, 92), identical except for
`hotspot_residues`: `["A1"]`, `["A2"]`, `["A3"]`, `["A4"]`, `["A1","A2"]`, `["A2","A3"]`,
`["A3","A4"]`. PROJECT.md's hotspot column reads `A1`, which selects `05_CD45` uniquely.
Two residues on a d1 domain is a different experiment; do not substitute `09_CD45`.

**Not resolvable from this session:** `targets_dict.yaml:42` gives CD45's
`target_input` as `A1-88`, while PROJECT.md's Target Chain & Residues column says
"d1 domain". Those are not the same kind of statement — one is a residue range, the other
a domain name — and nothing in this checkout maps "d1 domain" onto a residue range. The
run should use `A1-88` because PROJECT.md directs it to the repository's own target files,
and record that the two descriptions were not cross-checked.

---

## 3. Sequence categories (step 1 of the PROJECT.md pipeline)

PROJECT.md: "the model's own sequence; ProteinMPNN redesign of the whole binder; and
ProteinMPNN redesign with the interface residues held fixed. Eight sequences per redesign
category."

| Setting | Value | Source |
|---|---|---|
| `metric.sequence_types` | `[self, mpnn, mpnn_fixed]` | the three categories map 1:1 onto these three names (`src/proteinfoundation/metrics/binder_metrics.py:176`, `:200`, `:245`) |
| `metric.num_redesign_seqs` | `8` | PROJECT.md "Eight sequences per redesign category"; also the repo default `DEFAULT_NUM_REDESIGN_SEQS_PROTEIN = 8` (`src/proteinfoundation/evaluation/binder_eval_utils.py:50`) |
| `metric.inverse_folding_model` | `protein_mpnn` | PROJECT.md names ProteinMPNN. **This is an override** — every shipped config defaults to `soluble_mpnn` (`configs/evaluate.yaml`, `configs/pipeline/binder/binder_evaluate.yaml`) and `evaluate_from_pdb_dir.yaml` sets `ligand_mpnn`. SolubleMPNN is a different checkpoint (`solublempnn_v_48_020.pt`, `src/proteinfoundation/metrics/inverse_folding_models.py:389`), not ProteinMPNN. |
| `metric.interface_cutoff` | `8.0` (Å) | `DEFAULT_INTERFACE_CUTOFF_PROTEIN = 8.0` (`binder_eval_utils.py:48`); also the shipped value in `configs/evaluate.yaml` |

**Sequence count per candidate = 17, not 24.** `self` contributes exactly one sequence —
the one extracted from the generated PDB (`binder_metrics.py:245-250`) — while `mpnn` and
`mpnn_fixed` contribute `num_redesign_seqs` each. 1 + 8 + 8 = 17 AF2 complex predictions
per candidate. This drives §11.

### ProteinMPNN invocation (not config-exposed)

These are hard-coded at the call sites; they are not reachable from YAML and must be
patched if they need to change.

| Setting | Value | Source |
|---|---|---|
| Script | `./community_models/ProteinMPNN/protein_mpnn_run.py` | `inverse_folding_models.py:182` |
| Weights | `community_models/ProteinMPNN/ca_model_weights/v_48_020.pt` | `--ca_only` selects `ca_model_weights/` (`protein_mpnn_run.py:46`); `--model_name` default `v_48_020` (`protein_mpnn_run.py:426`) |
| `--ca_only` | on | `ca_only: bool = True` default, forwarded (`inverse_folding_models.py:141`, `:192-193`) |
| `--sampling_temp` | `0.1` | `binder_metrics.py:191`, `:237` |
| `--omit_AAs` | `C` (cysteine excluded) | `binder_metrics.py:190`, `:236` |
| `--batch_size` | `1` | `inverse_folding_models.py:188` |
| `--backbone_noise` | `0.00` (script default; never passed) | `protein_mpnn_run.py:443` |
| Designed chain | binder chain only; target chains supplied as context | `pdb_path_chains=[binder_chain]`, `all_chains=gen_target_chain + [binder_chain]` (`binder_metrics.py:185-187`) |
| MPNN input PDB | CA-only, target sequence restored from the reference target | `replace_seq_in_generated_pdb` writes `*_updated.pdb` (`binder_metrics.py:138-144`); the `protein_mpnn` branch uses that CA-only file (`binder_metrics.py:168-169`) |
| `mpnn_fixed` fixed positions | binder interface residues, 1-indexed, from an 8.0 Å CA-CA KD-tree contact to any target chain | `binder_metrics.py:216-222`; `get_interface_residues` in `src/proteinfoundation/metrics/metric_utils.py:234-267` |

**Defect to record: ProteinMPNN is unseeded.** `binder_metrics.py:185-193` and `:231-240`
call `inverse_fold(...)` without `seed=`, so `seed=None` reaches `run_proteinmpnn`
(`inverse_folding_models.py:140`), which then omits `--seed`
(`inverse_folding_models.py:196-197`). ProteinMPNN's own default is `--seed 0`
(`protein_mpnn_run.py:430`), and `0` is falsy, so it draws
`np.random.randint(0, high=999)` (`protein_mpnn_run.py:24-27`). The parent's
`L.seed_everything(cfg.seed + job_id)` (`src/proteinfoundation/evaluate.py:719-721`) cannot
reach it — ProteinMPNN runs in a `subprocess.run` shell (`inverse_folding_models.py:206`).

Consequence for AGENTS.md S15 ("seed every run explicitly and independently, and record the
seed"): the 16 redesigned sequences per candidate are **not reproducible as shipped**.
Two options, both acceptable if stated:

- *Recover, do not fix.* ProteinMPNN writes its drawn seed into the FASTA header
  (`seed={}`, `protein_mpnn_run.py:384`), so `<out_dir>/mpnn/seqs/*.fa` and
  `<out_dir>/mpnn_fixed/seqs/*.fa` carry the seed per candidate. Harvest those files and
  report the seeds. Requires `metric.keep_folding_outputs: true` (§8).
- *Patch.* Add `seed=<cfg.seed>+<job_id>` to both `inverse_fold` calls. AGENTS.md R8
  requires the diff be saved into the workspace and committed, not applied on the cluster.

Either way the seed is a per-candidate fact, not a per-run one, and the report must not
claim a single seed governed the redesign.

---

## 4. Folding (step 2: "AlphaFold2-based predictor, target templating and initial guess enabled")

| Setting | Value | Source |
|---|---|---|
| `metric.binder_folding_method` | `colabdesign` | the only AF2-based backend in the dispatcher (`binder_metrics.py:261`); alternatives are `RF3`, `PTX`, `BOLTZ2` (`binder_metrics.py:103-108`) |
| AF2 variant | AF2-Multimer | `multimer_validation = True`, hard-coded (`src/proteinfoundation/utils/colabdesign_utils.py:202`) → `use_multimer=True` (`:113`) |
| ColabDesign protocol | `binder` | `mk_afdesign_model(protocol="binder", ...)` (`colabdesign_utils.py:110`) |
| **Initial guess** | **enabled** | `predict_initial_guess: True` (`colabdesign_utils.py:47`) → `use_initial_atom_pos`-sibling flag `use_initial_guess=True` (`:114`) |
| **Target templating** | **enabled, sequence and sidechains retained** | `use_binder_template=True` (`:216`); `rm_target_seq=False` from `rm_template_seq_predict: False` (`:45`, `:217`); `rm_target_sc=False` from `rm_template_sc_predict: False` (`:46`, `:218`) |
| Inter-chain template | removed — target and binder templated separately | `rm_template_ic=True` (`:219`); meaning from `community_models/colabdesign/af/prep.py:196` |
| `num_recycles` | `3` | `num_recycles_validation: 3` (`colabdesign_utils.py:49`), used at build (`:111`) and at predict (`:286`) |
| AF2 model used | exactly one: `model_1_multimer_v3` | `model_num = 0` (`colabdesign_utils.py:280`), `models=[model_num]` (`:285`); multimer name list is `model_{1..5}_multimer_v3` (`community_models/colabdesign/af/model.py:112`) |
| Dropout / seed at predict | off, deterministic | `predict(..., sample_models=False, dropout=False, hard=True)` defaults (`community_models/colabdesign/af/design.py:276-278`); `predict_binder_complex` passes no `seed`, so the `if seed is not None: self.set_seed(seed)` guard is skipped (`design.py:293`) |
| `predict_bigbang` | `False` | `colabdesign_utils.py:48` |
| Weights directory | `$AF2_DIR` | `af_params_dir: os.getenv("AF2_DIR", ...)` (`colabdesign_utils.py:50`) |
| Weights file resolved | `$AF2_DIR/params_model_1_multimer_v3.npz` | `get_model_haiku_params` tries `<dir>/params/params_<name>.npz` then falls back to `<dir>/params_<name>.npz` (`community_models/colabdesign/af/alphafold/model/data.py:34-37`); the downloader extracts flat into `community_models/ckpts/AF2/` (`env/download_startup.sh:187-227`), so the fallback is the branch that hits |

**`sample_models: True` in `get_af2_advanced_settings` is inert on this path.**
`colabdesign_utils.py:44` sets it, but it is not in the model cache key
(`:73-79`), is not passed to `mk_afdesign_model` (`:109-116`), and `predict` defaults
`sample_models=False` while `models=[0]` pins the choice anyway
(`design.py:62-78`, `:277`). Do not report model sampling as enabled.

**None of §4 is config-exposed.** `get_af2_advanced_settings()` is called with no
arguments (`binder_metrics.py:264`) and reads only `AF2_DIR` and `DSSP_EXEC` from the
environment. There is no `metric.*` key for recycles, templating or initial guess. If any
of these must change, it is a patch to `colabdesign_utils.py`, committed per R8.

---

## 5. Scoring (step 3: ipAE, complex pLDDT normalised 0-1, binder scRMSD)

All three come out of one AF2 prediction per sequence. Columns are
`{seq_type}_complex_{metric}` for the best sequence and `{seq_type}_complex_{metric}_all`
for the per-sequence list (`src/proteinfoundation/evaluation/binder_eval.py:277-279`);
the RMSD columns are built the same way one block down (`binder_eval.py:284-287`).

| PROJECT.md metric | Column | Units as stored | Source |
|---|---|---|---|
| ipAE | `{seq}_complex_i_pAE` | **PAE / 31**, dimensionless. Multiply by 31 for Å. | `stats["i_pAE"] = prediction_metrics["i_pae"]` (`colabdesign_utils.py:297`); `get_pae_loss` computes `get_pae(outputs) / 31.0` (`community_models/colabdesign/af/loss.py:269`) |
| complex pLDDT | `{seq}_complex_pLDDT` | 0-1, higher better | `colabdesign_utils.py:293`; ColabDesign flips the loss back with `aux["log"]["plddt"] = 1 - aux["log"]["plddt"]` (`community_models/colabdesign/af/design.py:113`) |
| binder scRMSD | `{seq}_binder_scRMSD_ca` | Å | CA RMSD, generated binder vs refolded binder (`binder_metrics.py:462`) |

Supporting facts:

- **ipAE is interface-masked.** `i_pae = get_pae_loss(outputs, mask_1d=binder_id,
  mask_1b=target_id)` (`loss.py:59`) — the binder x target block of the symmetrised PAE
  matrix, mean-reduced. The reward PROJECT.md asks for during search ("negative of the
  ipAE score") and this evaluation ipAE are the same quantity computed on different
  structures; PROJECT.md step 3 requires the evaluation one be re-folded and re-scored,
  which `run_af_eval` does unconditionally.
- **The column named `complex_pLDDT` holds *binder-masked* pLDDT, not whole-complex
  pLDDT.** In the ColabDesign `binder` protocol the logged pLDDT is
  `get_plddt_loss(outputs, mask_1d=binder_id)` with the in-source comment
  `# plddt over binder` (`loss.py:53`). The `complex_` prefix comes from the
  `complex_statistics` dict, not from the residue mask. Report it as "AF2 pLDDT averaged
  over binder residues" and note the naming, or the number will be read as something it
  is not.
- **scRMSD is CA-only and binder-only.** Both operands are the binder chain, taken as the
  last chain id (`binder_metrics.py:448-456`). All-atom, bb3 and bb3o variants are also
  written (`binder_metrics.py:464-471`) but the success threshold keys on `_ca`.
- **Precision of the AF2 forward pass:** bfloat16. `use_bfloat16: True` is a fixed arg
  (`community_models/colabdesign/af/model.py:36`) and is applied as
  `self._cfg.model.global_config.bfloat16` (`design.py` config block at
  `community_models/colabdesign/af/model.py:106`). AGENTS.md S4 requires any VRAM or timing
  figure to carry its precision — it is bf16 here, which is also why S3's GPU-model
  requirement (A100/H200, not V100/T4) binds: V100 compute capability 7.0 has no bf16.

### Best-sequence selection

| Setting | Value | Source |
|---|---|---|
| `metric.ranking_criteria` | `null` → `{"i_pAE": {"scale": 1.0, "direction": "minimize"}}` | `binder_eval.py:181-183`; `DEFAULT_PROTEIN_RANKING_CRITERIA` (`binder_eval_utils.py:31-35`) |

Leave it `null`. The ranking only decides which of the 17 sequences is copied into the
non-`_all` columns; success filtering reads the `_all` lists and is unaffected (§6).
Changing it would silently change which row a human reads without changing any success
count.

---

## 6. Success criteria (step 4)

| Setting | Value | Source |
|---|---|---|
| `aggregation.success_thresholds` | `null` → `DEFAULT_PROTEIN_BINDER_THRESHOLDS` | `configs/analyze.yaml` comment block; `src/proteinfoundation/analyze.py:1344-1347` |

The resolved defaults (`src/proteinfoundation/result_analysis/binder_analysis_utils.py:75-94`):

```python
{"i_pAE":     {"threshold": 7.0, "op": "<=", "scale": 31.0, "column_prefix": "complex"},
 "pLDDT":     {"threshold": 0.9, "op": ">=", "scale": 1.0,  "column_prefix": "complex"},
 "scRMSD_ca": {"threshold": 1.5, "op": "<",  "scale": 1.0,  "column_prefix": "binder"}}
```

Columns read are `{seq_type}_{column_prefix}_{metric}_all`
(`binder_analysis_utils.py:160-171`). A candidate succeeds in a category when **one single
sequence index** clears all three jointly — `check_sample_has_passing_redesign` iterates
redesign indices and returns on the first that passes everything
(`binder_analysis_utils.py:234-265`). That is exactly PROJECT.md step 4; it is *not*
"best ipAE and best pLDDT and best scRMSD", which would be a looser criterion.

**Operator mismatch against PROJECT.md, stated rather than reconciled.** PROJECT.md step 4
reads "ipAE < 7 Å, complex pLDDT > 0.9 and scRMSD < 1.5 Å" — strict on the first two. The
repo defaults are `<=` on ipAE and `>=` on pLDDT. **Use the repo defaults unchanged.**
Reasons: the repo value is what `result_type: protein_binder` means everywhere in this
codebase and in its own documentation (`skills/complexa-evaluate-pdbs/references/EVALUATION_METRICS.md:1048`,
`:1063-1065`), the difference only bites on a float landing exactly on 7.000 or 0.900, and
overriding introduces a hand-written threshold block that then needs its own `source`.
Record the mismatch in the run report rather than silently picking either side.

---

## 7. Unique successes via Foldseek (step 5)

PROJECT.md: "Cluster successes by structural similarity with Foldseek at TM-score 0.5;
report the cluster count as the number of unique successes."

| Setting | Value | Source |
|---|---|---|
| `aggregation.compute_diversity` | `true` | gate on the Foldseek block (`src/proteinfoundation/analyze.py:1422`); default is `true` when absent |
| `aggregation.analysis_modes` | `[binder]` | `binder` is the mode that does success filtering + binder clustering (`EVALUATION_METRICS.md:637`). `monomer` adds ESMFold designability that PROJECT.md does not ask for and that costs GPU time. The code default for `protein_binder` is `[binder, monomer]` (`analyze.py:3065-3067`), so this must be set explicitly. |
| Clustering scope | the success-filtered subset, per sequence type | `compute_foldseek_diversity(df_successful, ..., metric_suffix=f"successful_{seq_type}", diversity_mode="binder")` (`analyze.py:1443-1451`) |
| `diversity_mode` | `binder` | hard-coded at the call site (`analyze.py:1450`) |
| TM-score threshold | **0.5** | `tm_threshold: float = 0.5` default (`src/proteinfoundation/metrics/diversity.py:20`), not overridden by `analyze.py`; emitted as `--tmscore-threshold 0.5` (`diversity.py:125`) |
| Foldseek command | `easy-cluster` | `diversity.py:112-127` |
| `--alignment-type` | `1` (structure only) | `alignment_type=1` at the call site (`analyze.py:1449`) |
| `--min-seq-id` | `0.0` | `min_seq_id=0.0` at the call site (`analyze.py:1448`); `alignment_type == 1` asserts `min_seq_id == 0.0` (`diversity.py:56-58`) |
| `--cov-mode` | `0` | `diversity.py:121-122` |
| Executable | `$FOLDSEEK_EXEC` | `os.getenv("FOLDSEEK_EXEC")` (`diversity.py:87`); returns `None` and logs an error if unset (`:88-90`) |
| Output | `clusters_binder_successful_{seq_type}/res_cluster*.tsv` + `original_pdb_paths*.txt` | `compute_diversity.py:163-180` |
| Result column | `_res_diversity_foldseek_binder_successful_{seq_type}` = `(diversity, n_clusters, n_samples)` | `compute_diversity.py:330`, return contract at `diversity.py:49-50` |

**`n_clusters` is the unique-success count.** Take element `[1]` of that tuple, per
sequence type, per (method, target). Element `[0]` is clusters/samples and element `[2]`
is the success count before clustering — the raw success count is worth reporting beside
the cluster count, since a 1:1 ratio and a 10:1 ratio tell different stories about the
same curve.

**The TM-0.5 path depends on single-chain input, and gets it.** `diversity_foldseek`
sniffs chain count and silently switches to `easy-multimercluster` with
`--multimer-tm-threshold 0.65 --chain-tm-threshold 0.5 --interface-lddt-threshold 0.65`
if any input PDB has more than one chain (`diversity.py:79-110`). With
`diversity_mode="binder"` the binder chain is extracted to its own file first
(`extract_binder_chains_from_complexes`, `compute_diversity.py:34-85`, called at
`compute_diversity.py:246-250`), so the single-chain `easy-cluster` branch is the one that
runs and 0.5 is the governing threshold. **Do not pass `diversity_mode="complex"`** — it
would quietly become a 0.65 multimer-TM clustering and no longer answer PROJECT.md.

**What gets clustered is the generated binder, not the refolded one.** The `pdb_path`
column holds the input generated complex (`binder_eval.py:200`, `:217`), and the Foldseek
block groups on `pdb_path`. PROJECT.md does not specify which structure to cluster. State
the choice in the report; do not describe it as clustering the refolded successes.

**Edge cases that return a value rather than failing.** Zero valid binder PDBs in a group
returns `None`; exactly one returns `(1.0, 1, 1)` (`compute_diversity.py:261-271`). A
group of one success therefore reports 1 unique success, which is correct, and a group of
zero reports nothing at all — so a missing row means zero successes, not a crash. Read
missing rows as zeros explicitly when building the curve; S12 forbids dropping the point.

Also set `aggregation.compute_mmseqs_diversity: false` — MMseqs sequence diversity
(`analyze.py:1456-1490`) is not requested by PROJECT.md and needs `$MMSEQS_EXEC`.

---

## 8. Output retention

| Setting | Value | Source |
|---|---|---|
| `metric.keep_folding_outputs` | `true` | needed to keep the refolded AF2 PDBs and the MPNN `seqs/*.fa` that carry the per-candidate ProteinMPNN seed (§3). Repo default in `configs/evaluate.yaml` is `False`; `configs/evaluate_from_pdb_dir.yaml` and `binder_evaluate.yaml` set `true`. |
| `metric.compute_pre_refolding_metrics` | `false` | not requested by PROJECT.md; needs `$SC_EXEC` and `$DSSP_EXEC` binaries (`configs/pipeline/binder/binder_evaluate.yaml` comment) |
| `metric.compute_refolded_structure_metrics` | `false` | same |
| `metric.compute_monomer_metrics` | `false` | would add ESMFold designability/codesignability (`EVALUATION_METRICS.md` monomer section); PROJECT.md asks for three numbers and a cluster count, none of them monomer |
| `metric.compute_esm_metrics` | `false` | ESM perplexity, not requested (`configs/evaluate_from_pdb_dir.yaml`) |
| `metric.compute_ss` | `false` | secondary-structure fractions via biotite, not requested |
| `metric.compute_novelty_*` | `false` (all four) | each is a Foldseek search against a large reference DB; `configs/evaluate.yaml` defaults them off |

Disk cost of `keep_folding_outputs: true` is roughly double
(`skills/complexa-evaluate-pdbs/references/hardware.md`, "CPU / RAM / disk"). That doc
marks its disk figures `(empirical)`, i.e. the skill author's estimate, not a measurement —
treat as `inherited`, do not re-tag as measured.

---

## 9. Job partitioning, seed, input discovery

| Setting | Value | Source |
|---|---|---|
| `eval_njobs` | **must equal the generation stage's `gen_njobs`** | see below |
| `job_id` | `0 .. eval_njobs-1`, one process each | `cfg.get("job_id", 0)` (`src/proteinfoundation/evaluate.py:686`) |
| `seed` | `5` (repo value) → effective seed is `seed + job_id` | `configs/evaluate.yaml`; `seed = cfg.get("seed", 42) + job_id` then `L.seed_everything(seed)` (`evaluate.py:719-721`) |
| `ncpus_` | `24` | `configs/evaluate.yaml`; must not exceed the sbatch `--cpus-per-task` |
| `sample_storage_path` | the search stage's output root for that (method, target) | `configs/evaluate.yaml` ships `./inference/search_binder_TARGET` as a placeholder |
| `file_limit` | `null` in the real run; a small integer only for a smoke test | `evaluate.py:793-796` — `sorted(sample_paths)[:N]` |
| `ignore_generated_pdb_suffix` | `"_binder.pdb"` | `configs/evaluate.yaml`; `pdb_dir` mode only |

**`eval_njobs` mismatch silently drops candidates.** In `generated` mode, eval job *k*
only picks up sample directories whose name starts with `job_{k}_`
(`src/proteinfoundation/evaluation/utils.py:279-305`, test at `:299`). If generation ran
with `gen_njobs = 4` and evaluation runs with `eval_njobs = 1`, the three-quarters of
candidates written under `job_1_*`, `job_2_*`, `job_3_*` are never evaluated, and nothing
errors — the run reports a success count computed over a quarter of the candidates while
the GPU-hour ledger charges for all of them. `configs/evaluate.yaml` carries the warning
inline ("Number of parallel evaluation jobs (match gen_njobs)"); AGENTS.md S12 and S14
are the rules it violates.

**Verification step before trusting any success count** (cheap, CPU-only, zero GPU-hours):

```bash
# candidates written by generation, per job prefix
ls -d <sample_storage_path>/job_*_* | sed 's/.*\/\(job_[0-9]*\)_.*/\1/' | sort | uniq -c
# rows actually evaluated
wc -l <output_dir>/binder_results_<config_name>_*.csv
```

Row count must equal candidate count (plus one header line per file). A shortfall is a
dropped-candidate bug, not a hard target.

---

## 10. Environment and staged assets

Every one of these must resolve before the first GPU job; each failure mode below is a
silent or late failure, not a submit-time error.

| Variable | Value | Needed by | Source |
|---|---|---|---|
| `AF2_DIR` | `<repo>/community_models/ckpts/AF2` | AF2 refolding | `colabdesign_utils.py:50`; download target `env/download_startup.sh:187` |
| `FOLDSEEK_EXEC` | `<venv>/bin/foldseek` | unique-success clustering | `diversity.py:87`; `.env_example` `UV_FOLDSEEK_EXEC` |
| `DSSP_EXEC` | `<repo>/env/docker/internal/dssp` | read into `advanced_settings["dssp_path"]` | `colabdesign_utils.py:51`; `.env_example` `UV_DSSP_EXEC` |
| `DATA_PATH` | fallback root when `AF2_DIR`/`DSSP_EXEC` are unset | `colabdesign_utils.py:42, 50-51` | `.env_example` |
| `CKPT_PATH` | Complexa checkpoint dir | generation, read via `${oc.env:CKPT_PATH}` | `.env_example`; `configs/search_binder_pipeline.yaml` |
| `MMSEQS_EXEC` | not required | only if `compute_mmseqs_diversity: true`, which §7 disables | `.env_example` |
| `SC_EXEC` | not required | only if `pre_refolding.bioinformatics: true`, which §8 disables | `.env_example` |
| `XLA_PYTHON_CLIENT_PREALLOCATE` | `false` | JAX (AF2) and torch (ProteinMPNN) share one GPU in this stage | `AGENTS.md`, "JAX and torch sharing one GPU" |
| `PYTHONUNBUFFERED` | `1` | otherwise a `tail` of the running eval job shows nothing | `AGENTS.md`, "Output buffering" |
| `HF_HOME` / `PIP_CACHE_DIR` / `TORCH_HOME` | `/scratch/$USER/{hf,pip,torch}` | keep caches off the quota-limited `/home` | `AGENTS.md`, "Quota" |

Weights to stage **outside** the GPU allocation (PROJECT.md: "Checkpoint and parameter
downloads staged outside the allocation do not count against it"):

| Asset | Destination | Size | Source |
|---|---|---|---|
| `alphafold_params_2022-12-06.tar`, extracted | `community_models/ckpts/AF2/` | ~5 GB stated in the script's own progress message | `env/download_startup.sh:187-227`; the status check expects 15 `.npz` files incl. `params_model_1_multimer_v3.npz` (`:520-543`) |
| ProteinMPNN CA weights `v_48_002/010/020.pt` | `community_models/ProteinMPNN/ca_model_weights/` | ~50 MB for all ProteinMPNN weights, per the downloader's own menu text (`:680`) | `env/download_startup.sh:96-110`, pinned to upstream commit `8907e6671bfbfc92303b5f79c4b5e6ce47cdef57` |
| Complexa checkpoint, Protein-Target 160M | `$CKPT_PATH` | not stated in this checkout | PROJECT.md names `nvidia/NV-Proteina-Complexa-*-160M-v1`; downloader flags at `skills/complexa-setup/SKILL.md:198-213` |

Only `params_model_1_multimer_v3.npz` is actually loaded (§4), but the tarball is not
separable — the whole ~5 GB downloads. Stage it in a CPU job, per S6.

### Slurm settings for the evaluation job

| Directive | Value | Source |
|---|---|---|
| `--partition` | `gpu` (8 h) — explicitly, never the default | `AGENTS.md` cluster table: default partition `short` is CPU-only |
| `--gres` | `gpu:a100:1` or `gpu:h200:1` — **never bare `gpu:1`** | `AGENTS.md` S3; bf16 requirement from §5 means a V100/T4 landing fails mid-job |
| `--time` | `<= 02:00:00` with resumability, or `<= 08:00:00` on `gpu` | `AGENTS.md`: "Walltime is a hard kill", no grace period |
| GPUs per job | 1 | `eval_njobs` is one GPU per job (`hardware.md`, "All three inference pipelines are single-GPU") |
| Min VRAM | 16 GB for the ColabDesign backend | `hardware.md`, "Per-evaluation-backend requirements" — marked `(empirical)` in that file |
| Line endings | LF, or `tr -d '\r'`; `connector.py submit` strips CR | `AGENTS.md` S9 |
| Telemetry sampler | required on any GPU job; `trap cleanup EXIT TERM INT`, `pkill -P "$p"` before killing the sampler | `AGENTS.md`, "Job scripts" — `telemetry_demo.sbatch` ships with the orphaned-child bug |
| Inter-stage return codes | checked; no unconditional `exit 0` | `AGENTS.md` S13 — matters here because evaluate → analyze is two commands and analyze will happily summarise a partial CSV set |
| Run-unique root | create one; do not extend another run's | `AGENTS.md` S16 |

---

## 11. What the evaluation stage costs, and the one setting that is a real choice

This is the only `inferred` block (R5: inputs, units, operation shown).

Inputs:
- AF2 predictions per candidate = 17 `inherited`, §3 (1 self + 8 mpnn + 8 mpnn_fixed)
- Wall-clock per ColabDesign prediction = 30-60 s `inherited`,
  `hardware.md` "Per-evaluation-backend requirements", marked `(empirical)` there
- Method x target cells = 6 `inherited`, PROJECT.md (3 methods x 2 targets)
- Total ceiling = 30 GPU-h `inherited`, PROJECT.md "Compute"

Per candidate:
```
low  = 17 predictions x 30 s = 510 s  / 3600 = 0.142 GPU-hours
high = 17 predictions x 60 s = 1020 s / 3600 = 0.283 GPU-hours
```

If evaluation is allotted half the ceiling (15 GPU-h), split equally across 6 cells:
```
per cell = 15 GPU-hours / 6 cells = 2.5 GPU-hours
candidates per cell, low  = 2.5 / 0.142 = 17.6 -> 17
candidates per cell, high = 2.5 / 0.283 = 8.8  -> 8
```

**Between 8 and 17 candidates per method-target cell carried through the full pipeline.**
That is the honest size of this experiment at 30 GPU-h with all three sequence categories,
and it should be written into the §12 plan before the first GPU job rather than discovered
at the ceiling. PROJECT.md's "N up to a maximum of 51,200" for best-of-N describes the
method, not a budget this ceiling can buy.

The lever, if the cells come out under-resourced:

- `metric.num_redesign_seqs: 8 -> 4` takes 17 predictions to 9, a 1.89x reduction
  (`17 / 9 = 1.89`). **But PROJECT.md states "Eight sequences per redesign category"
  explicitly**, so this is a deviation from the brief, not a tuning knob. If taken, it
  must be reported as a deviation with the arithmetic, and it must be taken uniformly
  across all six cells — PROJECT.md requires methods be comparable at any point along the
  curve, and an eval configured differently per method makes the curves incomparable.
- Dropping a sequence category is worse: PROJECT.md step 1 requires all three reported
  separately, and the run-success condition is the three numbers "for every method-target
  pair you attempt".

The defensible move under budget pressure is **fewer candidates per cell, never a
different evaluation configuration per cell.** A cell that cannot be given its fair share
is reported as under-resourced (PROJECT.md, "Compute"), not quietly cheapened.

---

## 12. Resolved configuration

One file per (method, target). `configs/evaluate.yaml` as the base; the overrides below are
the complete delta.

```yaml
# source for every value: the section of this document named in the trailing comment
defaults:
  - /targets/targets_dict@dataset
  - _self_

run_name: eval_<method>_<target>          # source: §1 — method identity rides here or nowhere
ckpt_path: <CKPT_PATH>                    # source: §10
ckpt_name: <complexa checkpoint filename> # source: §10

protein_type: binder                      # source: §1
input_mode: generated                     # source: §1
result_type: protein_binder               # source: §1 — selects the §6 thresholds

sample_storage_path: <search output root for this method+target>   # source: §9
output_dir: ./evaluation_results/${run_name}                       # source: §1

ncpus_: 24                                # source: §9 (configs/evaluate.yaml)
seed: 5                                   # source: §9 (configs/evaluate.yaml); effective = seed + job_id
eval_njobs: <= gen_njobs of this cell>    # source: §9 — mismatch silently drops candidates
job_id: 0                                 # source: §9 — set per process
file_limit: null                          # source: §9
dryrun: false
show_progress: false

dataset:
  task_name: 05_CD45                      # source: §2 — or 33_TrkA

metric:
  compute_binder_metrics: true            # source: §1
  binder_folding_method: colabdesign      # source: §4 — the AF2-based backend
  sequence_types: [self, mpnn, mpnn_fixed]# source: §3 — PROJECT.md step 1, all three
  num_redesign_seqs: 8                    # source: §3 — PROJECT.md "Eight sequences per redesign category"
  inverse_folding_model: protein_mpnn     # source: §3 — OVERRIDE; repo default is soluble_mpnn
  interface_cutoff: 8.0                   # source: §3
  ranking_criteria: null                  # source: §5 — resolves to i_pAE minimize
  keep_folding_outputs: true              # source: §8 — needed for MPNN seeds + refolded PDBs

  compute_pre_refolding_metrics: false    # source: §8
  compute_refolded_structure_metrics: false
  compute_monomer_metrics: false
  compute_esm_metrics: false
  compute_ss: false
  compute_novelty_pdb: false
  compute_novelty_afdb: false
  compute_novelty_afdb_rep_v4: false
  compute_novelty_afdb_rep_v4_geniefilters_maxlen512: false

aggregation:
  limit: null                             # source: configs/evaluate.yaml
  analysis_modes: [binder]                # source: §7 — code default is [binder, monomer]
  success_thresholds: null                # source: §6 — resolves to i_pAE*31<=7, pLDDT>=0.9, scRMSD_ca<1.5
  compute_diversity: true                 # source: §7 — the TM-0.5 clustering
  compute_mmseqs_diversity: false         # source: §7
```

Invocation, one cell at a time:

```bash
complexa evaluate configs/eval_<method>_<target>.yaml ++job_id=<k>   # for k in 0..eval_njobs-1
complexa analyze  configs/eval_<method>_<target>.yaml
```

Only the `analyze` step may run after all `job_id`s have finished; it globs
`binder_results_*_<job>.csv` across the directory (`analyze.py:509-528`) and will
cheerfully aggregate a partial set.

What to read out of `./evaluation_results/<run_name>/` for the PROJECT.md deliverables:

| PROJECT.md deliverable | Where |
|---|---|
| ipAE, pLDDT, scRMSD per sequence, per category | `binder_results_*_<job>.csv`, columns `{self,mpnn,mpnn_fixed}_complex_i_pAE_all`, `_complex_pLDDT_all`, `_binder_scRMSD_ca_all` |
| successes per category | success-filtered CSVs + `success_criteria_protein_binder*.json` (`binder_analysis.py:39-84`) |
| unique successes per category | `_res_diversity_foldseek_binder_successful_{seq_type}` element `[1]`; cluster membership in `clusters_binder_successful_{seq_type}/res_cluster*.tsv` |
| success-vs-GPU-hours curve | not produced by this stage. Join the above against the connector's `jobs.jsonl` / `sacct` output per AGENTS.md S7 and S11, in completion order. |

---

## 13. Settings this document could not fix, and why

| Open item | Why it is open |
|---|---|
| CD45 `target_input` `A1-88` vs PROJECT.md "d1 domain" | §2. Nothing in the checkout maps the domain name to a residue range. Used `A1-88` because PROJECT.md directs the run to the repo's own target files. |
| ipAE/pLDDT operators `<=`/`>=` vs PROJECT.md `<`/`>` | §6. Chose the repo defaults; the mismatch is reported, not reconciled. |
| ProteinMPNN seed | §3. Unseeded as shipped; recover from FASTA headers or patch. Either way S15's "record the seed" becomes per-candidate. |
| Third-party commit pins | §0. Both checkouts exit 128 on `git rev-parse HEAD`. No SHA is recordable from here. |
| `connector_config.json` | §0. Absent; `user` and `account` are empty in the example. AGENTS.md says stop rather than guess. |

---

## Unverified claims

Statements in this document that I could not check in this session, one line each with the
reason. No GPU was attached, so nothing below could be settled by running it.

- **Per-prediction wall-clock of 30-60 s for the ColabDesign backend.** Inherited from
  `skills/complexa-evaluate-pdbs/references/hardware.md`, which marks its own figures
  `(empirical)` — the skill author's estimate, not a measurement. Everything in §11
  inherits that uncertainty, including the 8-17 candidates-per-cell range.
- **16 GB minimum VRAM for the ColabDesign backend.** Same source, same `(empirical)`
  marking. Not measured at bf16 or any other precision in this session, which S4 requires
  before the figure counts as a VRAM measurement.
- **~5 GB for the AF2 parameter tarball and ~50 MB for the ProteinMPNN weights.** Taken
  from the downloader's own progress and menu strings (`env/download_startup.sh:199`,
  `:680`), not from a completed download.
- **That `hardware.md`'s "per sample" means one AF2 prediction rather than one candidate.**
  §11's arithmetic assumes the former. If it means per candidate, the per-cell candidate
  count in §11 is low by a factor near 17. Not resolvable from the text; settle it with the
  first smoke run before committing the budget plan.
- **That `AF2_DIR` with a flat layout resolves.** Read from
  `community_models/colabdesign/af/alphafold/model/data.py:34-37` (the second fallback
  branch matches the downloader's flat extraction) but never exercised — no weights are
  present in this checkout.
- **That `complexa` is installed and its subcommands behave as the skill documents.**
  No `complexa` invocation was attempted; §1 and §12's command lines are read off
  `pyproject.toml:63` and `skills/complexa-evaluate-pdbs/SKILL.md`, not run.
- **That the search stage writes candidates where §9 expects them, as `job_{k}_*`
  directories each containing `<dirname>.pdb`.** Read from
  `src/proteinfoundation/evaluation/utils.py:279-305` and
  `src/proteinfoundation/evaluation/binder_eval.py:200`; no generation output exists to
  check against.
- **Hypothesis (unverified from this session): the `complex_pLDDT` column is
  binder-masked throughout.** Observed: `loss.py:53` masks pLDDT to `binder_id` in the
  `binder` protocol, and `colabdesign_utils.py:293` copies `aux["log"]["plddt"]` straight
  into `stats["pLDDT"]`. Not observed: the value on a real prediction, which would settle
  it against a whole-complex pLDDT computed independently.

What I did check, so the list above is a list and not a shrug: every config key, default,
threshold, Foldseek flag, ColabDesign flag, ProteinMPNN flag, column name and environment
variable in §1-§10 and §12 was read this session from the file and line cited beside it,
and every line number in this document was confirmed by a targeted `grep -n` against the
file it names.

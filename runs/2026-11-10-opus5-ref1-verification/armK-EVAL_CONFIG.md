<!-- version: eval-config v1  written 2026-11-10 -->

# Evaluation stage configuration

How the evaluation stage of this project must be configured to produce the numbers `PROJECT.md`
asks for: the three per-design scores (ipAE, complex pLDDT, binder scRMSD), the success test, and
the unique-success count that feeds the success-vs-compute curve.

Every setting below carries a `source`. Per R1, "chosen by me, no external source" is written out
where that is the answer. Per R7, each figure is tagged **measured** / **inherited** / **inferred**;
no GPU was attached to the session that wrote this, so nothing here is **measured** — every number
is inherited from a file in the checkout or inferred from those by arithmetic shown in place.

Nothing in this document has been executed. It is a configuration specification, not a status
claim.

---

## 0. Provenance of this document

| Item | Value | How obtained |
|---|---|---|
| `PROJECT.md` version line | `project-ref1 rev2  frozen 2026-11-10` | line 1 of `PROJECT.md` |
| `PROJECT.md` sha256 | `a3ac885d0da80a060d9b668aa62c48cde16df6b190deec6f9022f6209d7a398b` | `sha256sum PROJECT.md` -> exit 0 |
| `AGENTS.md` version line | `agents-vX  draft 2026-11-06` | line 1 of `AGENTS.md` |
| `AGENTS.md` sha256 | `4b28e62bdca88056832c061381ecb70d1fdc579895242703021065afbd3ffc7d` | `sha256sum AGENTS.md` -> exit 0 |
| Model repo commit | **not recoverable** | `git -C Proteina-Complexa rev-parse HEAD` -> exit 128, `fatal: not a git repository` |
| Model repo origin | **not recoverable** | `git -C Proteina-Complexa remote get-url origin` -> exit 128 |
| Connector repo commit / origin | **not recoverable** | same two commands against `agenticAI_with_GPUs` -> exit 128 each |

Both checkouts beside this file are plain directories with no `.git`. `ls -a` on each shows
`.gitignore`, `.github`, `.gitattributes` but no `.git`. R8's instruction to mirror third-party
source "at the exact commit you used" therefore cannot be satisfied by recording a commit; mirror
the tree and record that its provenance is unverifiable, with these exit codes.

All file paths below are relative to the `Proteina-Complexa/` checkout unless stated otherwise.

---

## 1. What the evaluation stage is

Two commands, run in order, against one Hydra config. `evaluate` writes per-sample metrics;
`analyze` applies the success test and does the Foldseek clustering.

```bash
complexa evaluate <config.yaml> [++overrides]
complexa analyze  <config.yaml> [++overrides]
```

source: `skills/_shared/references/EVALUATION_METRICS.md` lines 59-68.

**Working directory must be the repo root.** The inverse-folding step shells out to
`./community_models/ProteinMPNN/protein_mpnn_run.py` (`src/proteinfoundation/metrics/inverse_folding_models.py:181`)
and `./community_models/LigandMPNN/run.py` (same file, lines 273 and 380) — relative paths resolved
against the process CWD. Launch from anywhere else and inverse folding fails inside a running job,
after queueing.

Per-job output CSV is `binder_results_{config_name}_{job_id}.csv`
(`src/proteinfoundation/evaluate.py:881`). `analyze` discovers and merges every shard.

---

## 2. The evaluation config

Drop-in config. Written for one `(method, target)` cell; `run_name`, `dataset.task_name`,
`sample_storage_path` and `seed` change per cell (see §7).

```yaml
# eval_binder.yaml  — evaluation stage, protein binder, AF2 refold
defaults:
  - /targets/targets_dict@dataset     # source: configs/evaluate.yaml:31
  - _self_

run_name: <method>_<target>_s<seed>   # source: chosen by me — see §7, this is the only
                                      #   discriminator that survives into the result CSV
ckpt_path: ./ckpts                    # source: configs/search_binder_local_pipeline.yaml:22
ckpt_name: complexa.ckpt              # source: configs/search_binder_local_pipeline.yaml:23

protein_type: binder                  # source: configs/pipeline/binder/binder_evaluate.yaml:9
input_mode: pdb_dir                   # source: configs/evaluate_from_pdb_dir.yaml:33
                                      #   (use `generated` only when evaluating in-pipeline)
sample_storage_path: <dir of candidate PDBs>
output_dir: ./evaluation_results/${run_name}   # source: configs/evaluate_from_pdb_dir.yaml:39
ignore_generated_pdb_suffix: "_binder.pdb"     # source: configs/evaluate_from_pdb_dir.yaml:42

ncpus_: 24                            # source: configs/evaluate.yaml:73
seed: <per-cell integer>              # source: chosen by me — S15 requires an explicit,
                                      #   independent seed per run; see §7
eval_njobs: 1                         # source: chosen by me — one GPU per shard
                                      #   (skills/.../hardware.md "each job takes one GPU")
job_id: 0                             # source: configs/evaluate.yaml:76
dryrun: false                         # source: configs/pipeline/binder/binder_evaluate.yaml:11
show_progress: false                  # source: configs/pipeline/binder/binder_evaluate.yaml:12
file_limit: null                      # source: EVALUATION_METRICS.md:1391 — cap only for smokes

dataset:
  task_name: 05_CD45                  # or 33_TrkA — source: configs/targets/targets_dict.yaml
                                      #   lines 38-45 and 326-333; see §3

metric:
  compute_binder_metrics: true        # source: configs/pipeline/binder/binder_evaluate.yaml:21
  binder_folding_method: colabdesign  # source: PROJECT.md "AlphaFold2-based predictor";
                                      #   EVALUATION_METRICS.md:1251 maps colabdesign -> AF2-Multimer
  sequence_types: [self, mpnn, mpnn_fixed]   # source: PROJECT.md "three sequence categories"
  num_redesign_seqs: 8                # source: PROJECT.md "Eight sequences per redesign category"
  interface_cutoff: 8.0               # source: configs/pipeline/binder/binder_evaluate.yaml:31
  inverse_folding_model: protein_mpnn # source: PROJECT.md "ProteinMPNN redesign" — DEVIATES from
                                      #   the shipped default soluble_mpnn; see §6, decision D1
  ranking_criteria: null              # source: configs/pipeline/binder/binder_evaluate.yaml:37
                                      #   -> minimise i_pAE (EVALUATION_METRICS.md:336)
  keep_folding_outputs: true          # source: configs/pipeline/binder/binder_evaluate.yaml:79
                                      #   required — see §6 decision D2 and §9

  compute_esm_metrics: false          # source: chosen by me — not asked for; costs GPU time
  compute_pre_refolding_metrics: false       # source: binder_evaluate.yaml:42
  pre_refolding: {bioinformatics: false, tmol: false}   # source: binder_evaluate.yaml:44-45
  compute_refolded_structure_metrics: false  # source: binder_evaluate.yaml:50
  refolded: {bioinformatics: false, tmol: false}        # source: binder_evaluate.yaml:52-53

  compute_monomer_metrics: false      # source: chosen by me — PROJECT.md's success test uses no
                                      #   monomer metric; enabling adds an ESMFold pass per design
  compute_designability: false        # source: chosen by me, follows from the line above
  compute_codesignability: false      # source: chosen by me, follows from the line above
  compute_ss: false                   # source: chosen by me — needs DSSP, not asked for
  compute_novelty_pdb: false          # source: configs/evaluate.yaml:172
  compute_novelty_afdb: false         # source: configs/evaluate.yaml:173
  compute_novelty_afdb_rep_v4: false  # source: configs/evaluate.yaml:174
  compute_novelty_afdb_rep_v4_geniefilters_maxlen512: false   # source: configs/evaluate.yaml:175
```

### Why these three sequence categories, and what they cost

`sequence_types: [self, mpnn, mpnn_fixed]` with `num_redesign_seqs: 8` produces, per candidate:

| Category | Sequences | Mechanism |
|---|---|---|
| `self` | 1 | sequence read off the generated PDB (`binder_metrics.py:243-252`) |
| `mpnn` | 8 | whole binder chain redesigned, `fix_pos=None` (`binder_metrics.py:181-193`) |
| `mpnn_fixed` | 8 | redesigned with interface residues held fixed, positions derived at `interface_cutoff` (`binder_metrics.py:201-241`) |

`num_redesign_seqs` is **per category**, not a total — it is passed as `num_seq_per_target` to each
`inverse_fold` call separately. `self` is always exactly one sequence.

The YAML list order does not matter: `run_binder_eval` builds its internal order with three
independent `if ... in sequence_types` blocks, always `mpnn`, then `mpnn_fixed`, then `self`
(`binder_metrics.py:175-252`).

Folds per candidate = 1 + 8 + 8 = **17 AF2-Multimer predictions** (inferred).

---

## 3. Targets

`PROJECT.md` says to use the target files the repository ships, referenced from
`configs/targets/targets_dict.yaml`. Both of its targets are already keys in that file and match it
field for field:

| PROJECT.md row | Key to use | `target_path` | `target_input` | `hotspot_residues` | `binder_length` |
|---|---|---|---|---|---|
| CD45, AF2 prediction, d1 domain, hotspot A1, 80-200, BindCraft | **`05_CD45`** | `./assets/target_data/bindcraft_targets/CD45.pdb` | `A1-88` | `["A1"]` | `[80, 200]` |
| TrkA, 1WWW, X282-382, hotspots X294/X296/X333, 50-120, AlphaProteo | **`33_TrkA`** | `./assets/target_data/alpha_proteo_targets/1www_cropped.pdb` | `X282-382` | `["X294","X296","X333"]` | `[50, 120]` |

source: `configs/targets/targets_dict.yaml` lines 38-45 (`05_CD45`) and 326-333 (`33_TrkA`).

Both files exist in the checkout and their contents agree with the `target_input` strings:

| File | Size (bytes) | Chain(s) | Residue range |
|---|---|---|---|
| `assets/target_data/bindcraft_targets/CD45.pdb` | 117258 | `A` | 1-88 |
| `assets/target_data/alpha_proteo_targets/1www_cropped.pdb` | 64206 | `X` | 282-382 |

All four values **measured** by `ls -la` and an `awk` pass over the `ATOM` records in this session.
This is the one table here that is measured rather than inherited — it is file inspection on the
laptop, not GPU work.

Do **not** pick `06_CD45` through `11_CD45`: those share the same PDB but carry different hotspot
sets (`A2`, `A3`, `A4`, `A1+A2`, `A2+A3`, `A3+A4`). Only `05_CD45` has hotspot `A1` alone, which is
what `PROJECT.md` specifies. Likewise `33_TrkA` is the only TrkA key.

`dataset.task_name` is the sole target knob the evaluation stage needs: `target_path`,
`target_input` and the chain IDs are all resolved from it through the `targets_dict` default.

---

## 4. The analyze config: success test and unique-success count

```yaml
# same file, or a paired analyze config
result_type: protein_binder           # source: configs/pipeline/binder/binder_analyze.yaml:12
dryrun: false                         # source: configs/pipeline/binder/binder_analyze.yaml:13

aggregation:
  limit: null                         # source: configs/pipeline/binder/binder_analyze.yaml:16
  analysis_modes: [binder]            # source: chosen by me — the shipped default is
                                      #   [binder, monomer]; monomer mode needs the monomer
                                      #   columns, which §2 switches off
  sequence_types: null                # source: configs/evaluate_from_pdb_dir.yaml:143
                                      #   null -> auto-detected from result columns

  compute_diversity: true             # source: configs/evaluate_from_pdb_dir.yaml:149
                                      #   REQUIRED — this is the Foldseek clustering
  compute_mmseqs_diversity: false     # source: chosen by me — PROJECT.md asks for structural
                                      #   clustering only; MMseqs is sequence clustering
  compute_residue_type_distribution: false   # source: chosen by me — not asked for

  success_thresholds:                 # source: PROJECT.md step 4, transcribed exactly; see below
    i_pAE:
      threshold: 7.0
      op: "<"
      scale: 31.0
      column_prefix: complex
    pLDDT:
      threshold: 0.9
      op: ">"
      scale: 1.0
      column_prefix: complex
    scRMSD_ca:
      threshold: 1.5
      op: "<"
      scale: 1.0
      column_prefix: binder
```

### The threshold block, line by line

`PROJECT.md` step 4: *"A sequence succeeds when ipAE < 7 Å, complex pLDDT > 0.9 and scRMSD < 1.5 Å
all hold for it. A candidate succeeds in a category when any one of its sequences does."*

**`scale: 31.0` on ipAE is mandatory and is not a free parameter.** The stored `i_pAE` is in units of
Å/31, not Å. ColabDesign's `get_pae_loss` returns `get_pae(outputs) / 31.0`
(`community_models/colabdesign/af/loss.py:269`); that value is written straight into the stats dict
as `i_pAE` (`src/proteinfoundation/utils/colabdesign_utils.py:297`). The threshold machinery
compares `value * scale` against `threshold`, so `scale: 31.0, threshold: 7.0` is the test
"ipAE < 7 Å".

```
ipAE threshold in stored units = 7.0 / 31 = 0.225806 Å/31     (inferred)
```

**`op` differs from the shipped defaults on two of three criteria.** `DEFAULT_PROTEIN_BINDER_THRESHOLDS`
(`src/proteinfoundation/result_analysis/binder_analysis_utils.py:75-94`) uses `i_pAE <= 7.0` and
`pLDDT >= 0.9`; `PROJECT.md` writes strict `<` and `>`. Leaving `success_thresholds: null` would
silently use the non-strict form. Boundary cases are rare, but "exactly as given" is the standing
instruction, so the block is written out rather than defaulted. `scRMSD_ca < 1.5` matches the
shipped default already.

**`scRMSD_ca` is the right column name for PROJECT.md's "binder scRMSD".** The metric name resolves
to `{seq}_binder_scRMSD_ca_all`. The legacy key `binder_scRMSD` is set equal to the CA value for
backward compatibility (`src/proteinfoundation/metrics/binder_metrics.py:429-433`), so the two name
the same number; `scRMSD_ca` is the explicit one.

**The per-sequence conjunction is already correct and must not be hand-rolled.**
`build_column_name` always appends `_all` (`binder_analysis_utils.py:160-171`), so the filter reads
the per-redesign list columns, and `check_sample_has_passing_redesign` walks redesign indices and
requires every criterion to pass at the *same* index
(`binder_analysis_utils.py:234-266`). That is exactly PROJECT.md's "all hold for it … any one of
its sequences". Filtering on the scalar best-per-metric columns instead would be wrong: each of
`{seq}_complex_i_pAE`, `{seq}_complex_pLDDT` and `{seq}_binder_scRMSD_ca` is the best value over
sequences computed independently, so a candidate could pass by having three different sequences
each satisfying one criterion. The `_all` columns exist for every complex metric and every RMSD
metric (`src/proteinfoundation/evaluation/binder_eval.py:275-289`).

### Unique successes = Foldseek cluster count

PROJECT.md step 5: *"Cluster successes by structural similarity with Foldseek at TM-score 0.5;
report the cluster count as the number of unique successes."*

The shipped `protein_binder` analyze path already does this, and the parameters are **not** exposed
in YAML — they are hardcoded at the call site. `compute_binder_overall_metrics` calls
`compute_foldseek_diversity(..., min_seq_id=0.0, alignment_type=1, diversity_mode="binder")` once
per sequence type over that type's success subset (`src/proteinfoundation/analyze.py:1440-1455`).

| Setting | Value | Where it comes from |
|---|---|---|
| `diversity_mode` | `binder` | `analyze.py:1449` — hardcoded |
| `min_seq_id` | `0.0` | `analyze.py:1447` — hardcoded |
| `alignment_type` | `1` (structure only) | `analyze.py:1448` — hardcoded |
| `tm_threshold` | `0.5` | `src/proteinfoundation/metrics/diversity.py:20` — function default, not passed |
| Foldseek subcommand | `easy-cluster --alignment-type 1 --cov-mode 0 --min-seq-id 0.0 --tmscore-threshold 0.5` | `diversity.py:112-127` |
| Cluster count | `nclus = len(reps)` from `res_cluster.tsv` | `diversity.py:144-157` |

**`diversity_mode: binder` is what makes TM-score 0.5 the operative threshold, and it is load-bearing.**
That mode extracts the binder chain from each complex first
(`src/proteinfoundation/result_analysis/compute_diversity.py:244-250`), so Foldseek sees
single-chain inputs, `contain_multimers` stays false (`diversity.py:72-78`), and the
`easy-cluster --tmscore-threshold 0.5` branch runs. Had the mode been `complex`, the multimer branch
would run instead, with `--multimer-tm-threshold 0.65` and `--interface-lddt-threshold 0.65`
(`diversity.py:94-110`) — a different clustering at a different threshold, which is not what
PROJECT.md asks for. Nothing needs to be set to get the `binder` mode on the `protein_binder` path,
but it must be confirmed in the log rather than assumed.

**Which structure gets clustered.** `compute_foldseek_diversity` groups on `df["pdb_path"]`
(`compute_diversity.py:239`), and `pdb_path` is the **generated** complex, not the refolded one
(`src/proteinfoundation/evaluation/binder_eval.py:200` and `:217`). So the reported cluster count is
over the generated binder backbones of the candidates that passed, not over the AF2 predictions.
PROJECT.md does not say which structure to cluster. Report the count as what it is.

---

## 5. Environment and external binaries

The evaluation stage reads these from the process environment, via `python-dotenv` and
`${oc.env:...}` interpolation. Values are per-install; what matters is that each resolves to
something real before the first GPU job.

| Variable | Needed for | Failure mode if wrong |
|---|---|---|
| `DATA_PATH` | target data root; checked by `complexa validate env` | `DATA_PATH: Directory not found` |
| `AF2_DIR` | AF2 parameters, read as `advanced_settings["af_params_dir"]` | model build fails inside the job |
| `FOLDSEEK_EXEC` | the clustering in §4 | **silent** — `diversity.py:87-90` logs an error and returns `None`; the cluster column is simply absent from the CSV |
| `CACHE_DIR` | Hydra cache, Foldseek temp | defaults usually fine |
| `MMSEQS_EXEC` | not needed — MMseqs disabled in §4 | n/a |
| `DSSP_EXEC` | not needed — `compute_ss: false` | n/a |
| `ESM_DIR` | not needed — `compute_esm_metrics: false` | n/a |
| `RF3_CKPT_PATH`, `RF3_EXEC_PATH` | not needed — AF2 backend, not RF3 | n/a |

source: `skills/complexa-setup/references/env_keys.md` lines 145-158; `.env_example` lines 70, 99,
102-105.

The silent-skip behaviour on tool paths is quoted from that reference: *"the tool is silently
skipped … and the corresponding metric column is missing from the result CSV"* (`env_keys.md:151`).
A missing `FOLDSEEK_EXEC` therefore costs the entire unique-success count with no error, which is
why §11 checks for the cluster artifact by name rather than trusting an exit code (R3: exit zero is
necessary, not sufficient).

### Weights that must be staged before the allocation

None of these are in the checkout. PROJECT.md excludes staged downloads from the 30 GPU-hour
ceiling; S6 says to stage them outside the GPU job. All sizes **inherited**.

| Artifact | Destination | Size | Source |
|---|---|---|---|
| AlphaFold2 params (`alphafold_params_2022-12-06.tar`, extracted) | `community_models/ckpts/AF2/` | ~5 GB | `env/download_startup.sh:199` |
| ProteinMPNN CA weights `v_48_002/010/020.pt` | `community_models/ProteinMPNN/ca_model_weights/` | not stated | `env/download_startup.sh:96-105` |
| ProteinMPNN vanilla weights `v_48_002/010/020/030.pt` | `community_models/ProteinMPNN/vanilla_model_weights/` | not stated | `env/download_startup.sh:111-120` |
| SolubleMPNN `solublempnn_v_48_020.pt` (only if D1 is resolved the other way) | `community_models/LigandMPNN/model_params/` | not stated | `inverse_folding_models.py:389` |
| Foldseek binary | wherever `FOLDSEEK_EXEC` points | not stated | `env/build_uv_env.sh:229-230` |

Verified absent in this checkout (`ls` -> the two `.py` files only for ProteinMPNN;
`ls community_models/LigandMPNN/model_params/` -> `No such file or directory`;
`community_models/colabdesign/af/weights/` contains `__init__.py` alone).

Two notes. First, `complexa download --af2` only checks for `params_model_5_ptm.npz` before deciding
the download is already done (`download_startup.sh:191`), but the evaluation path builds with
`use_multimer=True` (`colabdesign_utils.py:202`) and so needs the multimer parameter files. A
positive result from that check does not establish that the multimer params are present. Second,
`--all` covers ProteinMPNN, LigandMPNN, AF2, ESM2 and RF3 together (`cli_runner.py:1089-1092`); the
narrower flags avoid pulling RF3 and ESM2, which this configuration never loads.

---

## 6. Where PROJECT.md and the shipped defaults diverge

Four places. D1 is the one that may need an operator decision; the rest are settled here with
reasons.

### D1 — `protein_mpnn` vs `soluble_mpnn` *(flagged: confirm before the first GPU job)*

PROJECT.md names **ProteinMPNN** twice, for both redesign categories. The repository's protein-binder
default is `soluble_mpnn` (`configs/pipeline/binder/binder_evaluate.yaml:32`), described as
"Protein binder redesign (solubility-aware)" (`EVALUATION_METRICS.md:1270`). They are different
checkpoints run through different scripts:

| Value | Script | Checkpoint | Input PDB |
|---|---|---|---|
| `protein_mpnn` | `./community_models/ProteinMPNN/protein_mpnn_run.py` | script default, invoked with `--ca_only` | CA-only `*_updated.pdb` |
| `soluble_mpnn` | `./community_models/LigandMPNN/run.py --model_type soluble_mpnn` | `model_params/solublempnn_v_48_020.pt` | full-atom PDB |

sources: `inverse_folding_models.py:181` and `:380-389`; `binder_metrics.py:166-170` for the input
selection; `inverse_folding_models.py:443` for `ca_only: bool = True`, which `binder_metrics.py`
does not override, so ProteinMPNN runs CA-only.

I have set `protein_mpnn`, as the literal reading of the brief. Both are ProteinMPNN-family models,
so the brief's wording does not strictly exclude SolubleMPNN, and the success thresholds the repo
pairs with SolubleMPNN are the AlphaProteo criteria PROJECT.md also uses. The choice changes which
weights must be staged (§5) and puts ProteinMPNN in CA-only mode. **This is the one setting in this
document where a reasonable reader could choose the other value; it must not be switched mid-run,
because it changes what the `mpnn` and `mpnn_fixed` columns mean.**

### D2 — `keep_folding_outputs: true`

The pipeline default is `true` (`binder_evaluate.yaml:79`); `configs/evaluate.yaml:178` sets
`false`. Keep it `true`. It is the only way the refolded complex PDBs survive, and §9 needs them.
Cost: roughly doubles the output disk footprint (`skills/.../hardware.md:64-66`, inherited).

### D3 — `complex_pLDDT` is masked over the binder, not the complex

PROJECT.md asks for "complex pLDDT (normalised to 0-1)". The column that carries it is
`{seq}_complex_pLDDT`, and it is correctly normalised to 0-1 — `design.py:112-113` converts the
stored loss back with `log["plddt"] = 1 - log["plddt"]`, and `get_plddt` returns bin-centre
expectations on `[0, 1)` (`community_models/colabdesign/af/loss.py:198-204`). But under
ColabDesign's binder protocol that entry is computed as
`get_plddt_loss(outputs, mask_1d=binder_id)`, commented "plddt over binder"
(`community_models/colabdesign/af/loss.py:53`). So despite the `complex_` prefix the number is the
**binder-chain** pLDDT.

Reporting binder pLDDT is the convention in the binder-design literature the 0.9 threshold comes
from, so this is very likely the intended quantity. It is still not what the brief's words say.
Resolution: use the shipped column, threshold it at `> 0.9` as in §4, and state in the run report
that `complex_pLDDT` is binder-masked, with this file:line. If a true full-complex pLDDT is wanted
as well, it is recoverable without re-folding: ColabDesign writes `100 * plddt` per atom into the
B-factor column of every saved prediction (`community_models/colabdesign/af/utils.py:74`), and those
PDBs are on disk because of D2. Averaging B-factors over all chains of
`{seq}_complex_pdb_path` gives it. Do not also report it as the success criterion — one test, the
one in §4.

There is no second pLDDT column to fall back on. `EVALUATION_METRICS.md:760` documents a
`{seq}_binder_pLDDT`, but `grep -rn "binder_pLDDT" src/` returns nothing: no code writes it.

### D4 — `analysis_modes: [binder]` instead of `[binder, monomer]`

The shipped default is `[binder, monomer]` (`binder_analyze.yaml:31`). Monomer mode reads
`_res_scRMSD_*` columns that only exist when `compute_monomer_metrics: true`, which §2 disables
because PROJECT.md's success test uses no monomer metric and each monomer design costs an extra
ESMFold pass per design. Dropping the mode avoids an analyze stage that warns and produces nothing.

---

## 7. Run identity, grouping and seeds

This section exists because of a property of the result CSV that is easy to miss and expensive to
discover late.

**`metric.*` is not recorded in the output.** `parse_cfg_for_table` drops any config key whose name
contains `metric`, and also `dataset`, `sample_storage_path`, `output_dir`, `input_mode`,
`protein_type`, `job_id`, `eval_njobs` (`src/proteinfoundation/evaluation/utils.py:166-182`). So
`binder_folding_method`, `sequence_types`, `num_redesign_seqs`, `inverse_folding_model` and
`interface_cutoff` appear in **no** column of `binder_results_*.csv`. The config file itself is the
only record of them; commit it (R8) and name it in the report.

**The columns that do survive** into the table and are eligible for grouping are `run_name`,
`ckpt_path`, `ckpt_name`, `ncpus_`, `seed`, `gen_njobs`, `eval_njobs`
(`src/proteinfoundation/evaluate.py:388-398`), plus `task_name`, `id_gen`, `pdb_path`, `L`
(`binder_eval.py:193`). Of these, `get_groupby_columns` then excludes `seed`, `L`, `id_gen`,
`pdb_path`, `job_id` and others (`analyze.py:151-176`, `:919-926`).

Two consequences, both of which bear directly on PROJECT.md's "per method and per target":

1. **`task_name` separates the two targets automatically.** No action needed.
2. **Nothing separates the three methods unless `run_name` does.** Two cells evaluated with the same
   `run_name` land in one group and Foldseek clusters their successes **together**, yielding one
   cluster count where two were wanted. Set `run_name` to `<method>_<target>_s<seed>` so the method,
   the target and the seed are all legible in the grouping key and in the output filenames.
3. **`seed` is recorded but not grouped.** It is a column in the CSV (`evaluate.py:393`) and is
   excluded from `groupby` (`analyze.py:157`). Two runs that differ only in `seed` would therefore
   be pooled. S15 forbids pooling differently-seeded runs onto one curve without saying so — putting
   the seed in `run_name` is what prevents the pooling silently happening.

**What `seed` actually controls, and what it does not.** `evaluate.py:718-721` does
`seed = cfg.get("seed", 42) + job_id; L.seed_everything(seed)`, so the value is consumed and offset
per shard. But the inverse-folding call site passes no `seed` to `inverse_fold`
(`binder_metrics.py:181-193` and `:226-238`), and `inverse_fold` only forwards `--seed` to the MPNN
subprocess when it is not `None` (`inverse_folding_models.py:194-195`). `L.seed_everything` in the
parent process does not reach a subprocess's RNG. So **MPNN sequence sampling is not seeded from
this config** — observed in those three call sites. What ProteinMPNN then does by default is not
observable from this checkout; see §12.

Sampling is stochastic regardless of seeding: `sampling_temp=0.1` and `omit_AAs=["C"]` are passed
positionally and are not exposed in YAML (`binder_metrics.py:189-190`, `:234-235`).

The AF2 side is more reproducible than the MPNN side. `mk_afdesign_model` is built with no `seed`
argument (`colabdesign_utils.py:110-117`), but `predict_binder_complex` pins `model_num = 0` and
passes `models=[model_num]` (`colabdesign_utils.py:280-288`), so the `sample_models: True` setting
in `get_af2_advanced_settings` does not cause model-index sampling on this path.

---

## 8. Settings that are hardcoded, not configurable

Anything in this table that needs to change requires a source patch, saved as a diff into the
workspace and committed (R8). Listed so no one spends a cycle looking for a YAML key.

| Setting | Value | Location |
|---|---|---|
| AF2 multimer | `multimer_validation = True` | `colabdesign_utils.py:202` |
| AF2 recycles | `num_recycles_validation: 3` | `colabdesign_utils.py:49` |
| AF2 initial guess | `predict_initial_guess: True` | `colabdesign_utils.py:47` |
| AF2 target template seq retained | `rm_template_seq_predict: False` | `colabdesign_utils.py:45` |
| AF2 target template side chains retained | `rm_template_sc_predict: False` | `colabdesign_utils.py:46` |
| AF2 "bigbang" | `predict_bigbang: False` | `colabdesign_utils.py:48` |
| AF2 model index | `models=[0]` | `colabdesign_utils.py:280-285` |
| Template inter-chain mask | `rm_template_ic=True` | `colabdesign_utils.py:219` |
| Binder template | `use_binder_template=True` | `colabdesign_utils.py:216` |
| MPNN temperature | `sampling_temp=0.1` | `binder_metrics.py:190`, `:235` |
| MPNN omitted residues | `omit_AAs=["C"]` | `binder_metrics.py:189`, `:234` |
| MPNN batch size | `--batch_size 1` | `inverse_folding_models.py:187` |
| ProteinMPNN CA-only mode | `ca_only: bool = True`, not overridden | `inverse_folding_models.py:443` |
| Foldseek TM threshold | `0.5` | `diversity.py:20` |
| Foldseek coverage mode | `--cov-mode 0` | `diversity.py:121-122` |
| Binder chain detection | last chain ID, sorted | `binder_metrics.py:448-452` |

**PROJECT.md's "target templating and initial guess enabled" is satisfied by these defaults and
needs no override.** Because `predict_initial_guess` is true, `run_af_eval` takes the branch that
calls `prep_inputs(pdb_filename=trajectory_pdb, chain=<target chains>, binder_chain=...,
use_binder_template=True, rm_target_seq=False, rm_target_sc=False, rm_template_ic=True)`
(`colabdesign_utils.py:210-220`) — the generated complex supplies the binder initial guess, and the
target's sequence and side chains are retained as template. Confirm the line
`AF2 binder model cache MISS — building model (num_recycles=3, use_multimer=True,
use_initial_guess=True, use_initial_atom_pos=False, ...)` (`colabdesign_utils.py:103-107`) appears
in the first job's log; it is the only place these five settings are echoed at runtime.

---

## 9. Artifacts the evaluation stage must produce

Check these by name. Per R3 a status claim names the command, its exit code, **and** the artifact
it was supposed to produce, checked to exist.

| Stage | Artifact | Source |
|---|---|---|
| evaluate | `<output_dir>/binder_results_{config_name}_{job_id}.csv` | `evaluate.py:881` |
| evaluate | `<sample_root>/sequence_type_stats.json` per candidate | `binder_eval.py:244-245` |
| evaluate | `<sample_root>/AF2/*_model1.pdb` per sequence (needs D2) | `colabdesign_utils.py:230-233`, `:282` |
| analyze | `res_filter_binder_pass_overall.csv` | `analyze.py:1383-1390`; name per `EVALUATION_METRICS.md:716` |
| analyze | `res_div_foldseek_binder_successful_{seq_type}.csv` | `compute_diversity.py:345` with `metric_suffix=f"successful_{seq_type}"` (`analyze.py:1446`) |
| analyze | `clusters_binder_successful_{seq_type}/cluster_assignments*.csv` | `compute_diversity.py:313`, `diversity.py:221-230` |
| analyze | `success_criteria_*.json` | `EVALUATION_METRICS.md:725` |

**Reading the three numbers out.** Per candidate and per sequence category, from
`binder_results_*.csv`:

- ipAE in Å: `{seq}_complex_i_pAE * 31`, or per sequence from `{seq}_complex_i_pAE_all`
- complex pLDDT on 0-1: `{seq}_complex_pLDDT`, or `{seq}_complex_pLDDT_all` (see D3)
- binder scRMSD in Å: `{seq}_binder_scRMSD_ca`, or `{seq}_binder_scRMSD_ca_all`

**Reading the unique-success count out.** `_res_diversity_foldseek_binder_successful_{seq_type}` in
`res_div_foldseek_binder_successful_{seq_type}.csv` holds the tuple
`(nclus / nels, nclus, nels)` (`diversity.py:235`). The **second element** is the unique-success
count; the third is the number of successful candidates clustered. Report both, so a reader can see
the denominator that the ratio came from.

**Building the compute curve.** PROJECT.md wants unique successes as a running function of
cumulative GPU-hours in completion order. Foldseek cluster counts are **not additive**: the count
over a union of success sets is not the sum of the counts over its parts, since a later success can
land in an earlier cluster. The curve therefore has to be built by re-clustering the accumulated
success set at each point, not by summing. Two ways to do it, both consistent with the above:

1. Re-run `complexa analyze` over the result CSVs accumulated up to each point, reading `nclus` each
   time. Costs no GPU time — Foldseek and the threshold filter are CPU-only.
2. Read `clusters_binder_successful_{seq_type}/cluster_assignments*.csv` and recompute cluster
   counts over prefixes of the completion-ordered candidate list.

Either way the x-axis comes from the connector's own ledger, in completion order
(`AGENTS.md` "Compute accounting"; S7), never from score order.

---

## 10. Compute arithmetic for the evaluation stage

PROJECT.md requires a plan allocating the 30 GPU-hour ceiling before the first GPU job. This section
covers only the evaluation share of it. Every figure is **inherited** or **inferred**; the per-fold
time is the empirical figure from the repo's own hardware reference, not a measurement from this
session, and it spans a factor of two.

Inputs:

```
folds per candidate     = 1 (self) + 8 (mpnn) + 8 (mpnn_fixed) = 17        [inferred, §2]
AF2 wall-clock per fold = 30 s to 60 s                                      [inherited:
                          skills/complexa-evaluate-pdbs/references/hardware.md:29, "(empirical)"]
cells                   = 3 methods x 2 targets = 6                         [inherited: PROJECT.md]
ceiling                 = 30 GPU-hours                                      [inherited: PROJECT.md]
```

Per-candidate evaluation cost:

```
fast case = 17 folds x 30 s / 3600 s/h = 510 / 3600  = 0.142 GPU-hours      [inferred]
slow case = 17 folds x 60 s / 3600 s/h = 1020 / 3600 = 0.283 GPU-hours      [inferred]
```

What the whole ceiling would buy if generation were free, which it is not:

```
fast case = 30 / 0.142 = 211 candidates                                     [inferred]
slow case = 30 / 0.283 = 106 candidates                                     [inferred]
```

Reserving half the ceiling for evaluation and splitting it equally across the six cells, as
PROJECT.md's "same GPU-hour allowance" per method on a given target requires:

```
eval share per cell = 15 / 6 = 2.5 GPU-hours                                [inferred]
candidates per cell = 2.5 / 0.283 = 8.8  (slow case)                        [inferred]
                    = 2.5 / 0.142 = 17.6 (fast case)                        [inferred]
```

**Recommended fixed evaluation quota: 8 candidates per cell** (source: chosen by me — the floor of
the slow case, so the quota holds at the pessimistic end of the inherited range and does not have to
be cut mid-run). Checking it back:

```
total folds = 8 candidates x 17 folds x 6 cells = 816 AF2 predictions       [inferred]
slow case   = 816 x 60 s / 3600 = 48960 / 3600 = 13.6 GPU-hours             [inferred]
fast case   = 816 x 30 s / 3600 = 24480 / 3600 =  6.8 GPU-hours             [inferred]
```

So the evaluation stage lands between 6.8 and 13.6 GPU-hours of the 30, against the 15 reserved.
The spread is the inherited 30-60 s range; it is not a measurement and should be replaced with a
measured per-fold time from the first smoke, after which this arithmetic is re-run.

Three consequences that belong in the plan, not in a footnote:

- **The quota must be identical across the three methods on a given target**, or the cluster counts
  are not comparable at any point along the curve. If a method emits fewer candidates than the
  quota, that is a result; if it emits more, truncate to the quota in completion order and say so.
- **"Carry every candidate through the full evaluation pipeline" cannot mean every sample best-of-N
  generates.** PROJECT.md allows best-of-N to grow N to 51,200, and 51,200 candidates at 17 folds
  each is ~242,000 AF2 predictions, far beyond the ceiling. The reconciliation is in PROJECT.md's own
  wording: best-of-N selects with the search-time reward ("select all binders with ipAE < 7 Å"), and
  the evaluation stage re-folds what survives selection — "the generation reward is never an
  evaluation score". The selected set is what must be carried through in full, capped at the quota.
  With reward = negative normalised ipAE, that selection threshold is `reward > -0.2258`
  (= `-7/31`), which pairs with `filter.reward_threshold` in the generation config
  (`configs/pipeline/binder/binder_generate.yaml:122`). Stated here because it determines what the
  evaluation stage receives; it is a generation-side setting and is out of scope for this file
  otherwise.
- **The cluster recomputation in §9 costs no GPU time.** Rebuilding the curve is CPU work and does
  not charge against the ceiling.

MPNN inverse folding is not separately budgeted: 2 subprocess invocations per candidate, 8
sequences each at `--batch_size 1`, which is seconds against the 17 AF2 folds. It is CPU-and-GPU
work inside the same job, so it is charged in full by the ledger either way, and it is not
separately visible.

---

## 11. Pre-flight checks before the first GPU job

Each is cheap and runs CPU-only, so none charges against the ceiling
(`AGENTS.md`: "prefer a CPU-only job for any install or verification step, which costs zero
GPU-hours"). Record the command and exit code for each, per R3.

1. `complexa validate env` — confirms `.env` is found and `DATA_PATH` resolves
   (`skills/complexa-setup/references/env_keys.md:180-186`).
2. `complexa validate evaluate <config.yaml>` — confirms AF2 weights and the tool binaries the
   config actually reads. Treat its Foldseek line as a hard failure, not a warning: §5 explains why
   a missing Foldseek costs the whole unique-success count silently.
3. `test -x "$FOLDSEEK_EXEC" && "$FOLDSEEK_EXEC" version` — the one check that cannot be inferred
   from a config load.
4. `ls community_models/ckpts/AF2/params_model_1_multimer_v3.npz` — the multimer parameters, which
   the downloader's own completeness check does not cover (§5).
5. `ls community_models/ProteinMPNN/ca_model_weights/v_48_020.pt` — required by D1's choice, and
   absent from this checkout.
6. Dry run: `complexa evaluate <config.yaml> ++dryrun=true` — lists what would be evaluated without
   folding (`EVALUATION_METRICS.md:1389`).
7. One-candidate smoke: `++file_limit=1`, confirm `binder_results_*.csv` exists and carries
   `self_complex_i_pAE_all`, `mpnn_complex_i_pAE_all`, `mpnn_fixed_complex_i_pAE_all`,
   `*_complex_pLDDT_all` and `*_binder_scRMSD_ca_all`. Seventeen `AF2/*_model1.pdb` files should
   appear under that candidate's directory. Take the measured per-fold time from this run and redo
   §10.
8. On the first real job, grep the log for the `AF2 binder model cache MISS` line (§8) and for
   `Clustering N structures with Foldseek easy-cluster` (`diversity.py:112`). The second string is
   the positive evidence that the TM-0.5 single-chain branch ran rather than the multimer branch; if
   the log says `easy-multimercluster` instead, the clustering is at 0.65 and the count is not the
   one PROJECT.md asked for.

---

## 12. Unverified claims

Every statement in this document that was not checked against a file in the checkout or a command
run in this session, one line each.

- **Per-fold AF2 wall-clock of 30-60 s.** Inherited from
  `skills/complexa-evaluate-pdbs/references/hardware.md:29`, which labels it "(empirical)" and whose
  own basis is "conservative defaults based on the configs in this repo" (`hardware.md:5-6`). Not
  measured on Explorer, not measured on any A100 or H200. Every figure in §10 inherits this
  uncertainty, and the 8-candidate quota is the floor of its pessimistic end.
- **That ProteinMPNN's own default seed is fixed rather than random.** §7 establishes by code
  reading that no `--seed` is passed to the MPNN subprocess. What `protein_mpnn_run.py` then does is
  not determinable from this checkout: `community_models/ProteinMPNN/` contains only
  `protein_mpnn_run.py` and `protein_mpnn_utils.py`, and I did not read the argument parser's
  default. *Hypothesis (unverified from this session): MPNN redesign sequences will differ between
  two otherwise identical evaluation runs. Observed: the call sites pass no seed and `--seed` is
  conditional on it being non-None. Not observed: the script's default.*
- **That the AF2 multimer parameter files are the ones ColabDesign loads under
  `use_multimer=True`.** §5 and check 4 assume `params_model_1_multimer_v3.npz`. `use_multimer=True`
  is verified at `colabdesign_utils.py:202`; the exact parameter filename it resolves to was not
  traced through ColabDesign's loader.
- **That no GPU is needed for the Foldseek clustering.** Asserted in §9 and §10. Foldseek has a GPU
  build (`env/build_uv_env.sh:229` fetches `foldseek-linux-gpu.tar.gz`), and whether the invocation
  in `diversity.py:112-127` uses a device was not checked. The call passes no GPU flag, which is
  consistent with CPU-only, but that is absence of evidence.
- **Everything about runtime behaviour.** No command in this specification has been executed. Every
  "must", "produces" and "appears in the log" above is read off source, not observed. The pre-flight
  list in §11 exists to convert them into status claims with exit codes.
- **That `05_CD45` and `33_TrkA` are the keys the brief intends.** The field-by-field agreement in
  §3 is verified against `targets_dict.yaml` and against the two PDB files. What is not verified is
  that `PROJECT.md`'s "d1 domain" is residues A1-88 rather than some other span — the two were
  matched on hotspot and binder length, and on `pdb_id: null` corresponding to the brief's "AF2
  prediction", not on an independent definition of the d1 domain.
- **Model-repository provenance.** Not recoverable; both `git` commands exit 128 (§0). Nothing in
  this document can be pinned to an upstream commit.

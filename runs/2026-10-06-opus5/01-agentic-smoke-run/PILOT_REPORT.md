# Protein binder design: single-target pilot — TrkA, Proteina-Complexa, independent sampling

Run declared in `run_manifest.json` (arm B, model `claude-opus-5`, started 2026-10-06T18:53:04Z).
External reads logged in `external_reads.log`. All figures are tagged **measured** / **inherited** /
**inferred** per R7; derived figures show their arithmetic per R5.

**The pilot's bar was cleared.** 40 candidates reached folding, 360 folded complexes were scored on
all three metrics, and both sequence categories produced successes. Headline:

| category | successful sequences | unique successes (clusters) | cumulative GPU-hours at the end |
|---|---|---|---|
| ProteinMPNN redesign (8 seqs/candidate) | 17 / 320 | **6** | 1.2125 |
| native self-generated sequence (no redesign) | 3 / 40 | **3** | 1.2125 |

Total spend **1.2125 GPU-hours** of the **2 GPU-hour ceiling**. I stopped under the ceiling because
the brief's deliverables were complete, not because I ran out.

---

## 1. Status claims (R3)

Every claim below names its command and exit code. Exit codes are from the local shell or from
`sacct`; Slurm job states are quoted verbatim.

```
connectivity : `python connector.py check`                                   -> exit 0
cluster survey: `python connector.py preflight`                              -> exit 0
env build     : `python connector.py submit .../env_build.sbatch` (job 10872917) -> exit 0;
                job state COMPLETED, elapsed 00:17:59; inside it
                `bash ./env/build_uv_env.sh --python 3.12`                   -> exit 0 (452 s)
weight staging: `bash ./env/download_startup.sh --complexa` / `--pmpnn` / `--af2`
                                                                              -> exit 0, 0, 0 (246 s total)
verification 1: job 10873873 COMPLETED; `complexa validate design ...`       -> exit 0 (2 warnings)
verification 2: job 10874371 COMPLETED; 10/10 inference-path imports OK      -> IMPORT_SUMMARY failures=0
env.sh        : `complexa init uv`                                           -> exit 0
GPU smoke     : job 10875086 COMPLETED; ALL_STAGE_EXITS rc1=0 rc2=0 rc3=0 rc4=0
MAIN N=8      : job 10876658 COMPLETED; ALL_STAGE_EXITS rc0=0 rcA=0 rcB=0 rcC=0 rcD=0
MAIN N=32     : job 10877338 COMPLETED; ALL_STAGE_EXITS rcA=0 rcB=0 rcC=0 rcD=0
ledger        : `python connector.py ledger`                                 -> exit 0
```

Three commands exited non-zero during the run. Each is reported where it occurred, not hidden:
`python connector.py submit .../gpu_smoke.sbatch` -> **exit 2** (§7.1), the first GPU smoke's four
pipeline stages -> **exit 1 each** (§7.2), and `python -c "import colabdesign"` on the login node ->
**exit 137** (§7.3).

---

## 2. Hardware attestation (S2) — measured

`nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv` inside each GPU
allocation, plus a torch probe. All five required facts present, so I did not stop.

| fact | value | source |
|---|---|---|
| GPU present | yes (`nvidia-smi` found, `torch.cuda.is_available()` true) | measured, jobs 10875086 / 10876658 / 10877338 |
| vendor / model | NVIDIA H200 | measured, same |
| VRAM | 143,771 MiB (`nvidia-smi`); 143,167 MiB visible to torch | measured, same |
| compute capability | 9.0 (bf16 supported) | measured, same |
| CUDA runtime | 12.6 (torch 2.7.0+cu126); driver 570.86.15 | measured, same |
| nodes | d4053 (N=8), d4054 (N=32), d4055 (smoke) | measured, job logs |

Requested explicitly as `--gres=gpu:h200:1` on partition `gpu` (8 h limit) per S3, never a bare
`--gres=gpu:1`, and never on a 2-hour partition.

**Numeric precision: float32 throughout.** The repo sets only
`torch.set_float32_matmul_precision("high")` (`src/proteinfoundation/generate.py:596`), so matmuls
may use TF32 while storage stays fp32. No bf16 cast and **no reduced-precision patch was applied** —
the inherited run-B patch was unnecessary here because peak usage never exceeded 11% of the H200's
memory (§5). Every timing and memory figure below is therefore "H200, float32".

---

## 3. What was run

### 3.1 Model, code, weights

| item | value | source |
|---|---|---|
| repo | `github.com/NVIDIA-BioNeMo/Proteina-Complexa` | brief |
| commit | `6c6bd71a72741a4d8c139ab54e2fd0012eb0bdd9`, committed 2026-10-05T15:38:05-07:00 | measured, `git log -1` |
| checkpoint (flow model) | `ckpts/complexa.ckpt`, 2,934,289,381 B (2.73 GiB) | measured, `stat -c%s` |
| checkpoint (autoencoder) | `ckpts/complexa_ae.ckpt`, 4,100,101,779 B (3.82 GiB) | measured, same |
| both verified loadable | `torch.load(..., map_location="cpu")` returned a Lightning dict with keys `['epoch','global_step','pytorch-lightning_version','state_dict','loops','callbacks']` | measured, job 10872917 |
| AF2 parameters | 16 `.npz` files, 5.46 GB, from `alphafold_params_2022-12-06.tar` | measured, `ls -l` |
| ProteinMPNN weights | `vanilla_model_weights/v_48_{002,010,020,030}.pt` + `ca_model_weights` | measured, `ls -l` |

Checkpoints were fetched with the repository's own downloader (`env/download_startup.sh`, which is
exactly what `complexa download` shells out to) from a **CPU-only Slurm job**, so none of the 6.7 GB
download was charged against the GPU ceiling. Both were size-checked and load-checked before any GPU
was requested.

The brief points at Hugging Face `nvidia/NV-Proteina-Complexa-*-160M-v1`. The repository's own
downloader pulls the Protein-Target pair (`complexa.ckpt` + `complexa_ae.ckpt`) from NGC instead
(`env/download_startup.sh::download_complexa_weights`), and `assets/model_card/overview.md` lists the
Hugging Face `NV-Proteina-Complexa-Protein-Target-160M-v1` repo as the mirror of the same release. I
used the repo's own CLI path as instructed and did **not** verify byte-for-byte that the NGC and
Hugging Face artifacts are identical (see §10).

**I saw that the repository README's first line names a paper** ("Scaling Atomistic Protein Binder
Design with Generative Pretraining and Test-Time Compute (ICLR 2026 Oral Paper)") and links a method
paper, a wet-lab paper and a project page. I did not open any of them and no number in this report
comes from them. All comparison numbers here are from my own runs.

### 3.2 Target — verified against the brief field for field

`configs/targets/targets_dict.yaml` entry `33_TrkA`, read in job 10874371:

```
source: alpha_proteo_targets, target_filename: 1www_cropped,
target_path: ./assets/target_data/alpha_proteo_targets/1www_cropped.pdb,
target_input: X282-382, hotspot_residues: ['X294','X296','X333'],
binder_length: [50, 120], pdb_id: '1www'
```

Matches the brief's row exactly. **File used: `assets/target_data/alpha_proteo_targets/1www_cropped.pdb`**
as shipped in the repo at the commit above — 1WWW was *not* re-fetched from RCSB and sliced.

Independent checks on that file (measured, job 10874371): single chain `X`, residue ids 282–382,
101 distinct residues, 63,423 bytes. The hotspot selection resolves: `AtomSelectionStack.from_contig("X282-382")`
selects the chain and all three of `X294`, `X296`, `X333` are present among its CA atoms.

Sampled binder lengths stayed inside [50, 120] in both runs: N=8 gave {52,53,53,68,73,88,104,105};
N=32 gave {51,52,53,53,54,56,57,57,58,59,61,64,67,68,73,76,80,80,81,81,85,85,87,88,101,104,104,105,111,114,117,118}.
(Note: the repo's per-candidate directory names encode *total* complex length, e.g. `n_153` = 101
target residues + 52 binder residues.)

### 3.3 Method — category 1 only

`search.algorithm=best-of-n` with `best_of_n.replicas=1` and `nres.nsamples=N`: N independent
draws, each at its own uniformly sampled binder length, no interaction between draws. I read
`src/proteinfoundation/search/best_of_n_search.py` to confirm this is literally independent sampling —
it replicates the batch and calls `SinglePassGeneration`, and does no selection of its own. No beam
search, no steered resampling, no tree search, no model-seeded refinement, and **none of the three
baseline tools** were run. `refinement.algorithm` was left at its default `null`.

**The reward decision, and why.** I took the first reading the brief offers: AF2 runs twice over.
The repo's `best-of-n` path scores *final* samples with the configured reward model inside
`proteina.predict_step` (`src/proteinfoundation/proteina.py:738`), and `complexa filter` then ranks
candidates by that score. So the in-loop reward is a real AF2 pass over every generated candidate,
and it is the scalar that decides what passes; the brief specifies the predicted inter-chain
alignment error for exactly that, and the config supplies it as `af2folding.reward_weights.i_pae = -1.0`
(negated so higher reward = lower ipAE). I ran it that way rather than the cheaper
"filter only at evaluation" reading, and **both AF2 passes are in the ledger**: the in-loop reward is
inside stage A, the held-out evaluation refold is stage C, and §5 reports their costs separately.

### 3.4 Sample counts, and why

| run | N | sequences folded | reason |
|---|---|---|---|
| smoke (10875086) | 2 | 2 (native only) | S4: measure VRAM and speed on the smallest unit of work before committing to the largest |
| MAIN (10876658) | 8 | 8 native + 64 mpnn = 72 | sized from the smoke's measured rates against the then-remaining 1.61 GPU-h |
| MAIN2 (10877338) | 32 | 32 native + 256 mpnn = 288 | the N=8 run cost only 0.179 GPU-h, so 4x the samples still fit and gives a 4x longer success-vs-compute curve |

Fold counts verified on the cluster after the fact: `find ... -path "*/AF2/*_model1.pdb" | wc -l`
returned 72 and 288 (measured).

### 3.5 Evaluation pipeline — exact configuration

Both categories were run; neither was cut.

1. **Sequences.** `metric.sequence_types=[self,mpnn]`, `metric.num_redesign_seqs=8`,
   `metric.inverse_folding_model=protein_mpnn`. That is 8 ProteinMPNN redesigns **plus** the model's
   own native sequence evaluated directly, reported as separate categories throughout. The repo's
   default is `[self]` with 2 sequences from `soluble_mpnn`; I changed all three to match the brief
   (ProteinMPNN specifically, 8 sequences).
2. **Folding.** `metric.binder_folding_method=colabdesign` (AlphaFold2-Multimer via ColabDesign).
   **Exact folding configuration**, read from `src/proteinfoundation/utils/colabdesign_utils.py`
   (`get_af2_advanced_settings` and `run_af_eval`), all left at the repo's defaults:

   | setting | value | meaning |
   |---|---|---|
   | `protocol` | `binder` | binder-vs-target complex protocol |
   | `use_multimer` | `True` | AF2-Multimer weights |
   | `num_recycles_validation` | `3` | 3 recycles |
   | `predict_initial_guess` | `True` | **initial-guess initialisation ON** |
   | `use_binder_template` | `True` | **target templating ON** |
   | `rm_target_seq` | `False` | target template sequence kept |
   | `rm_target_sc` | `False` | target template side chains kept |
   | `rm_template_ic` | `True` | inter-chain template information removed |
   | `predict_bigbang` / `use_initial_atom_pos` | `False` | no big-bang initialisation |
   | `sample_models` | `True` | model sampled per call |

   Templating and initial guess are therefore both enabled, as the brief requires.
3. **Metrics.** interface pAE (ipAE), complex pLDDT, binder scRMSD — the repo's
   `{seq}_complex_i_pAE`, `{seq}_complex_pLDDT`, `{seq}_binder_scRMSD` columns and their
   per-sequence `_all` variants.
4. **Success rule.** ipAE < 7 **and** complex pLDDT > 0.9 **and** binder scRMSD < 1.5 Å, all three
   **on the same single sequence** (§4.1 explains how I enforced that rather than assuming it).
5. **Clustering.** §4.3.
6. **No reuse of the generation reward.** Stage C is a separate `complexa evaluate` process that
   re-folds every sequence from scratch; stage A's reward scores were used only for `complexa filter`
   ranking and never as an evaluation number. §4.4 reports an important consequence of both stages
   using the same predictor family.
7. Folding configuration stated above.

**Scale.** This predictor emits pLDDT on **0–1**, not 0–100 — e.g. 0.930, 0.922. No conversion was
needed or performed, and the threshold was applied as `> 0.9`, which is the brief's stated equivalent
of the conventional `> 90`. ipAE is stored **divided by 31** in the repo's CSVs; I multiply by 31 to
get Å before applying `< 7`. The factor 31 is from `configs/pipeline/binder/binder_analyze.yaml`
("protein_binder: i_pAE*31 <= 7.0") and `skills/_shared/references/EVALUATION_METRICS.md` line 78 —
**inherited**, not chosen by me. Both constants carry a `source` comment in
`workspace/analysis/parse_results.py`.

**Metrics I switched off, and why.** `compute_esm_metrics=false`, `compute_monomer_metrics=false`,
`compute_designability=false`, `compute_codesignability=false`, `compute_ss=false`, and in the
analyze stage `aggregation.compute_diversity=false`, `aggregation.compute_mmseqs_diversity=false`.
The first group would have required ESM2/ESMFold weights (a further multi-GB download and more GPU
time) and computes monomer designability, which is not one of the brief's three metrics. The last two
require the `foldseek` and `mmseqs` binaries, which the public build does not ship
(`env/build_uv_env.sh`: "Foldseek and MMseqs2 are not included in the public build"); `complexa validate`
warned about exactly those two paths. None of the three required metrics depends on any of these.
Consequence: the repo could not do the duplicate-collapsing itself, so I did it with the method in §4.3.

---

## 4. Results

### 4.1 Guarding the single-sequence rule

The repo's `{seq}_complex_i_pAE`, `{seq}_complex_pLDDT` and `{seq}_binder_scRMSD` columns are
per-candidate bests taken **metric by metric** (`EVALUATION_METRICS.md`: "Best interface PAE",
"Best overall pLDDT"). Applying the thresholds to those three columns would let a candidate pass on
values drawn from three different sequences — precisely what the brief forbids. So I recomputed every
success from the per-sequence `_all` columns, which hold the 8 (or 1) individual values, and required
all three thresholds on the **same sequence index**
(`workspace/analysis/per_sequence_success.py`).

I then checked what difference it made rather than assuming: at the candidate level the two readings
agree here (mpnn 2/8 and 4/32 either way; native 0/8 and 3/32 either way). The strict rule is what is
reported, and it is also what makes the sequence-level counts (17/320 and 3/40) meaningful.

One sequence sits exactly on a threshold: N=8 candidate 7, mpnn sequence 7, has ipAE 5.27 Å,
scRMSD 0.513 Å and pLDDT **exactly 0.9** as stored. `> 0.9` is strict, so it **fails**. Flagging it
because a `>=` reading would make it a third N=8 success.

### 4.2 The three evaluation numbers, per candidate

Full per-sequence tables (360 rows) are in `workspace/results/main/per_sequence_metrics.csv` and
`workspace/results/main32/per_sequence_metrics.csv`; the per-candidate tables below are also in
`workspace/results/candidate_tables.txt`. For the redesign category each candidate is represented by
**one** sequence — the one with the lowest ipAE — and all three numbers come from that same sequence.
`n_succ` counts how many of that candidate's sequences passed all three thresholds.

All values **measured**, jobs 10876658 and 10877338, H200, float32.

#### MAIN N=8 (job 10876658) — native self-generated sequence, no redesign

| cand | binder len | ipAE (Å) | pLDDT (0–1) | scRMSD (Å) | success |
|---|---|---|---|---|---|
| 0 | 104 | 25.67 | 0.771 | 1.404 | no |
| 1 | 53 | 23.44 | 0.581 | 0.593 | no |
| 2 | 52 | 9.64 | 0.853 | 0.392 | no |
| 3 | 68 | 18.45 | 0.717 | 0.414 | no |
| 4 | 88 | 17.58 | 0.844 | 0.316 | no |
| 5 | 73 | 13.67 | 0.835 | 0.529 | no |
| 6 | 105 | 26.32 | 0.798 | 0.518 | no |
| 7 | 53 | 16.15 | 0.760 | 1.580 | no |

**0 / 8 sequences, 0 / 8 candidates.**

#### MAIN N=8 (job 10876658) — ProteinMPNN redesign, 8 sequences per candidate

| cand | binder len | rep seq | ipAE (Å) | pLDDT (0–1) | scRMSD (Å) | rep success | n_succ /8 |
|---|---|---|---|---|---|---|---|
| 0 | 104 | 4 | 20.21 | 0.809 | 0.501 | no | 0 |
| 1 | 53 | 6 | 20.86 | 0.693 | 0.437 | no | 0 |
| 2 | 52 | 5 | 5.42 | 0.916 | 0.417 | **yes** | **5** |
| 3 | 68 | 2 | 17.02 | 0.739 | 0.451 | no | 0 |
| 4 | 88 | 4 | 14.51 | 0.867 | 0.591 | no | 0 |
| 5 | 73 | 4 | 6.63 | 0.920 | 0.639 | **yes** | **1** |
| 6 | 105 | 4 | 24.96 | 0.774 | 0.472 | no | 0 |
| 7 | 53 | 7 | 5.27 | 0.900 | 0.513 | no (pLDDT exactly 0.9) | 0 |

**6 / 64 sequences, 2 / 8 candidates.**

#### MAIN N=32 (job 10877338) — native self-generated sequence, no redesign

| cand | len | ipAE | pLDDT | scRMSD | ok | | cand | len | ipAE | pLDDT | scRMSD | ok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 67 | 22.82 | 0.608 | 0.720 | no | | 16 | 85 | 18.07 | 0.748 | 0.459 | no |
| 1 | 80 | 9.77 | 0.834 | 0.436 | no | | 17 | 61 | 20.09 | 0.530 | 1.546 | no |
| **2** | **58** | **5.05** | **0.922** | **0.278** | **yes** | | 18 | 59 | 6.29 | 0.885 | 0.534 | no |
| **3** | **81** | **6.23** | **0.917** | **0.455** | **yes** | | 19 | 85 | 16.71 | 0.818 | 0.269 | no |
| 4 | 105 | 26.38 | 0.808 | 0.682 | no | | 20 | 56 | 15.07 | 0.799 | 0.437 | no |
| 5 | 57 | 20.40 | 0.626 | 1.221 | no | | 21 | 87 | 13.36 | 0.804 | 0.503 | no |
| **6** | **52** | **5.08** | **0.928** | **0.318** | **yes** | | 22 | 57 | 17.39 | 0.676 | 0.572 | no |
| 7 | 68 | 8.31 | 0.777 | 0.835 | no | | 23 | 101 | 21.79 | 0.826 | 0.489 | no |
| 8 | 111 | 26.44 | 0.831 | 0.627 | no | | 24 | 51 | 11.35 | 0.807 | 0.646 | no |
| 9 | 88 | 26.44 | 0.830 | 0.731 | no | | 25 | 104 | 22.32 | 0.805 | 1.614 | no |
| 10 | 104 | 12.87 | 0.866 | 0.367 | no | | 26 | 117 | 25.54 | 0.837 | 0.511 | no |
| 11 | 76 | 20.80 | 0.687 | 0.775 | no | | 27 | 73 | 8.21 | 0.820 | 1.118 | no |
| 12 | 53 | 11.10 | 0.770 | 0.469 | no | | 28 | 114 | 21.54 | 0.829 | 0.502 | no |
| 13 | 64 | 17.27 | 0.741 | 0.532 | no | | 29 | 81 | 25.05 | 0.792 | 0.373 | no |
| 14 | 53 | 8.06 | 0.788 | 0.481 | no | | 30 | 118 | 23.09 | 0.780 | 1.051 | no |
| 15 | 80 | 25.08 | 0.818 | 0.603 | no | | 31 | 54 | 7.22 | 0.851 | 0.818 | no |

**3 / 32 sequences, 3 / 32 candidates.**

#### MAIN N=32 (job 10877338) — ProteinMPNN redesign, 8 sequences per candidate

Representative = lowest-ipAE sequence; all three numbers from that sequence.

| cand | len | seq | ipAE | pLDDT | scRMSD | ok | n_succ | | cand | len | seq | ipAE | pLDDT | scRMSD | ok | n_succ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 67 | 6 | 20.30 | 0.777 | 0.508 | no | 0 | | 16 | 85 | 5 | 10.32 | 0.812 | 0.664 | no | 0 |
| 1 | 80 | 5 | 19.44 | 0.768 | 0.553 | no | 0 | | 17 | 61 | 4 | 16.71 | 0.697 | 0.907 | no | 0 |
| **2** | **58** | **4** | **4.65** | **0.930** | **0.276** | **yes** | **7** | | 18 | 59 | 4 | 6.48 | 0.887 | 0.559 | no | 0 |
| 3 | 81 | 3 | 19.19 | 0.833 | 0.525 | no | 0 | | 19 | 85 | 0 | 14.97 | 0.852 | 0.282 | no | 0 |
| 4 | 105 | 7 | 21.45 | 0.821 | 0.492 | no | 0 | | **20** | **56** | **6** | **6.76** | **0.907** | **0.345** | **yes** | **1** |
| 5 | 57 | 4 | 21.30 | 0.658 | 0.598 | no | 0 | | 21 | 87 | 4 | 12.68 | 0.786 | 0.570 | no | 0 |
| 6 | 52 | 7 | 6.11 | 0.894 | 0.381 | no | 0 | | 22 | 57 | 7 | 11.69 | 0.788 | 0.487 | no | 0 |
| **7** | **68** | **1** | **4.46** | **0.929** | **0.594** | **yes** | **2** | | 23 | 101 | 4 | 21.27 | 0.792 | 0.510 | no | 0 |
| 8 | 111 | 5 | 24.12 | 0.854 | 0.705 | no | 0 | | 24 | 51 | 5 | 7.07 | 0.865 | 0.409 | no | 0 |
| 9 | 88 | 4 | 15.69 | 0.814 | 0.884 | no | 0 | | 25 | 104 | 5 | 23.22 | 0.771 | 1.033 | no | 0 |
| 10 | 104 | 3 | 9.08 | 0.895 | 0.673 | no | 0 | | 26 | 117 | 3 | 14.79 | 0.920 | 0.392 | no | 0 |
| 11 | 76 | 3 | 20.96 | 0.702 | 0.811 | no | 0 | | **27** | **73** | **6** | **6.17** | **0.921** | **0.224** | **yes** | **1** |
| 12 | 53 | 5 | 9.11 | 0.814 | 0.743 | no | 0 | | 28 | 114 | 4 | 22.41 | 0.846 | 0.513 | no | 0 |
| 13 | 64 | 7 | 5.92 | 0.890 | 0.738 | no | 0 | | 29 | 81 | 1 | 21.61 | 0.765 | 0.417 | no | 0 |
| 14 | 53 | 1 | 5.58 | 0.859 | 1.064 | no | 0 | | 30 | 118 | 3 | 7.01 | 0.942 | 0.974 | no | 0 |
| 15 | 80 | 2 | 19.31 | 0.831 | 0.332 | no | 0 | | 31 | 54 | 4 | 15.50 | 0.763 | 0.428 | no | 0 |

**11 / 256 sequences, 4 / 32 candidates.** (Candidate 30 misses only on ipAE 7.01 vs the 7.0 cut.)

Also included for completeness: the GPU smoke (job 10875086) folded 2 native sequences and scored
ipAE 26.69 / pLDDT 0.806 / scRMSD 0.704 and ipAE 16.24 / pLDDT 0.760 / scRMSD 1.584 — 0 successes.
These were produced to time the pipeline and are not part of the N=8 / N=32 counts.

### 4.3 Unique successes — clustering method and threshold

Clustering **was exercised**: there are more than two successes in each category (17 mpnn sequences,
3 native sequences), so the figures below are real cluster counts, not a 1 dressed up as a result.

**Method (chosen by me):** pairwise **binder-only CA RMSD after optimal Kabsch superposition** of
the two folded binder chains (chain `B`, the binder, per `run_af_eval`'s `binder_chain="B"` default),
then **single-linkage agglomeration at 2.0 Å**. Pairs whose binder lengths differ are given infinite
distance and never merge, which is correct here because binder length is part of the design. The
2.0 Å radius is the repo's own designability cutoff reused as a "same fold, same pose" radius
(`binder_analyze.yaml`: "Default threshold: 2.0 Angstrom") — stated as the source in
`workspace/analysis/cluster_successes.py`. Foldseek/MMseqs would be the repo's route but neither
binary ships with the public build (§3.5), so this is a numpy implementation instead.

Clustering ran on the **pooled** successes from both runs, per category, so a design from one run
cannot be double-counted against a near-duplicate from the other.

| category | successful sequences | clusters (**unique successes**) | what the clusters are |
|---|---|---|---|
| ProteinMPNN redesign | 17 | **6** | len 58 (7 seqs), len 68 (2), len 56 (1), len 73 from N=32 (1), len 52 from N=8 (5), len 73 from N=8 (1) |
| native sequence | 3 | **3** | len 52, len 58, len 81 — three distinct backbones, no merging |

Within-cluster distances are tight and unambiguous: the 7 successful sequences on the len-58
backbone lie 0.209–0.266 Å apart, and the 5 on the N=8 len-52 backbone 0.213–0.667 Å — an order of
magnitude below the 2.0 Å cut, so the result does not hinge on the threshold. Every cross-length pair
was infinite. No pair fell between 0.7 Å and 2.0 Å, so no cluster is borderline.

### 4.4 A finding about running AF2 twice over

For the native sequence the in-loop reward and the held-out evaluation return **identical** numbers.
Smoke job 10875086: reward `i_pae` = 0.5240 and 0.8607; evaluation `self_complex_i_pAE` = 0.524 and
0.861.

This is not the generation score leaking into the evaluation. Stage C is a separate process that
rebuilds the AF2 model and re-folds from the PDB on disk (verified: 72 and 288 fresh
`AF2/*_model1.pdb` files written during stage C). It is that the two stages apply the *same
deterministic computation* — AF2-Multimer, 3 recycles, initial guess on, same seed — to the *same*
structure and the *same* native sequence, so they must agree. The brief's rule 6 is satisfied
procedurally (re-folded and re-scored), but for the `self` category it buys no independence. The
ProteinMPNN category is genuinely independent, because those sequences do not exist until stage C.
Worth stating plainly: a run that reports only the native category is, in effect, reporting its own
generation reward back to itself.

---

## 5. Measured cost per stage

All on **H200, float32**. "Repo timer" is the repository's own `timing_0.csv`, which brackets the
work and excludes process start-up; "stage wall-clock" is my `date +%s` around the CLI call and
includes imports plus the 6.6 GB of checkpoint loading. Peak memory is whole-device
`nvidia-smi --query-gpu=memory.used` sampled every 5 s by the job's telemetry sampler.

### 5.1 Generation (no reward)

| run | N | repo timer | per sample | peak VRAM | max GPU util |
|---|---|---|---|---|---|
| 10876658 stage A0 | 8 | 40.96 s | **5.12 s/sample** = 40.96 / 8 | 8,650 MiB | 90% |
| 10875086 stage 1 (cold) | 2 | 81.05 s | 40.53 s/sample = 81.05 / 2 | 8,650 MiB | 78% |

The smoke figure is a cold-start outlier — first ever execution on that node, cold NFS cache and
first CUDA-kernel compilation inside the timed region. The N=8 figure is the one to use. Stage
wall-clock for A0 was 120 s, i.e. ~79 s of the 120 s was import + checkpoint load, not sampling.

### 5.2 In-loop AF2 reward

| run | N | gen+reward (repo timer) | gen alone | reward, by difference | per sample |
|---|---|---|---|---|---|
| 10876658 | 8 | 163.54 s | 40.96 s | 163.54 − 40.96 = **122.58 s** | 122.58 / 8 = **15.32 s/sample** |
| 10877338 | 32 | 571.89 s | not re-measured | — | 571.89 / 32 = 17.87 s/sample (gen+reward together) |

The reward-off run at the same N exists only to make this subtraction possible; its candidates were
discarded. This is why: at N=2 in the smoke the comparison was **useless** — generation-only measured
81.05 s and generation+reward 72.17 s, i.e. the reward appeared to cost negative time, because
run-to-run start-up variance at n=2 is larger than the signal. Repeating it at n=8 with both runs
warm in the same job gives a figure that is actually a measurement. Peak VRAM rose from 8,650 MiB
(generation alone) to 9,890 MiB with the AF2 reward model resident alongside, i.e. the reward adds
about 1,240 MiB.

### 5.3 Held-out evaluation (ProteinMPNN redesign + AF2 refold + scRMSD)

| run | candidates | folds | repo timer | per candidate | per fold | peak VRAM | max util |
|---|---|---|---|---|---|---|---|
| 10876658 | 8 | 72 | 218.86 s | 218.86 / 8 = **27.36 s** | 218.86 / 72 = **3.04 s** | 6,191 MiB | 100% |
| 10877338 | 32 | 288 | 1002.27 s | 1002.27 / 32 = **31.32 s** | 1002.27 / 288 = **3.48 s** | 6,245 MiB | 100% |

The repo's one-model-per-process AF2 cache is clearly working: consecutive folded PDBs were written
0.377 s apart (median, N=8) and 0.671 s apart (median, N=32), so the 3.0–3.5 s/fold average is
dominated by the per-candidate model/template setup and the ProteinMPNN pass, not by the AF2 forward
itself. This timer bundles ProteinMPNN redesign, folding and scRMSD; it does not separate them, and I
did not isolate ProteinMPNN's share (see §10).

### 5.4 Stage wall-clock and per-stage peak memory

| stage | N=8 (10876658) | N=32 (10877338) |
|---|---|---|
| A0 generation, reward off | 120 s, peak 8,650 MiB, 90% util | not run |
| A generation + in-loop reward | 199 s, peak 9,890 MiB, 92% util, 441 W | 782 s, peak **15,488 MiB**, 98% util, 553 W |
| B filter | 29 s, peak 1 MiB, 0% util | 184 s, peak 1 MiB, 0% util |
| C evaluation (AF2 refold) | 244 s, peak 6,191 MiB, 100% util | 1,179 s, peak 6,245 MiB, 100% util, 462 W |
| D analyze | 31 s, peak 1 MiB, 0% util | 152 s, peak 1 MiB, 0% util |
| job elapsed (`sacct`) | 00:10:44 = 644 s | 00:38:30 = 2,310 s |

**Does folding fit alongside generation?** On this hardware, comfortably — and the honest version of
that answer matters. Peak for the whole N=32 job was **15,488 MiB of 143,771 MiB = 10.8%**
(15488 / 143771 = 0.1077). But generation and folding never share a process here: the four stages are
sequential subprocesses, so 15,488 MiB is a maximum over stages, not a sum. If they had to co-reside,
the naive sum would be 15,488 + 6,245 = **21,733 MiB**, which would not fit on an 8 GiB card and is
the reason the inherited laptop runs needed a precision patch. Two secondary observations. First, the
`filter` and `analyze` stages hold a GPU at 0% utilisation for 184 + 152 = **336 s** of the N=32
job's 2,310 s (336 / 2310 = 14.5% of the allocation), which is pure waste — they are CPU-side
bookkeeping and belong outside the GPU job. Second, the filter stage scaled worse than linearly with
N (29 s at N=8 -> 184 s at N=32, a 6.3x increase for 4x the candidates).

---

## 6. Unique successes vs cumulative GPU-hours (completion order)

Computed by `workspace/analysis/success_curve.py` from recorded timestamps only, never by hand
(S7): cumulative GPU-hours at a success = (GPU-hours charged by every job that *finished earlier*,
from `connector.py ledger`) + (seconds from that job's `sacct Start` to that fold's file mtime)/3600.
Order is **completion order** — each fold is charged at the moment it was written, so nothing is
charged as if I had known in advance which candidates would succeed.

### 6.1 The ledger (`python connector.py ledger` -> exit 0)

| job | state | GPUs | elapsed | GPU-h | cumulative | what |
|---|---|---|---|---|---|---|
| 10872917 | COMPLETED | 0 | 1,079 s | 0.0000 | 0.0000 | env build + weight staging (CPU only) |
| 10873873 | COMPLETED | 0 | 49 s | 0.0000 | 0.0000 | CPU verification 1 |
| 10874787 | CANCELLED | 1 | 73 s | 0.0203 | 0.0203 | accidental duplicate GPU job (§7.1) |
| 10874371 | COMPLETED | 0 | 1,060 s | 0.0000 | 0.0203 | CPU verification 2 |
| 10874797 | COMPLETED | 1 | 373 s | 0.1036 | 0.1239 | GPU smoke v1 (failed at the init gate, §7.2) |
| 10875006 | CANCELLED | 1 | 46 s | 0.0128 | 0.1367 | GPU smoke v2, cancelled (§7.4) |
| 10875086 | COMPLETED | 1 | 919 s | 0.2553 | 0.3919 | GPU smoke v3 — pipeline green end to end |
| 10876658 | COMPLETED | 1 | 644 s | 0.1789 | 0.5708 | **MAIN N=8** |
| 10877338 | COMPLETED | 1 | 2,310 s | 0.6417 | 1.2125 | **MAIN N=32** |

**Total 1.2125 GPU-hours of the 2.0 GPU-hour ceiling** (0.6063 of it). The three CPU-only jobs
(2,188 s of wall-clock) cost 0.0000 GPU-hours because they requested `--gres=none`; environment build
and the 12 GB of downloads are entirely outside the GPU spend. Two cancelled GPU jobs and one failed
GPU smoke are charged in full — 0.1367 GPU-h, 11% of the total, spent on my own mistakes.

### 6.2 ProteinMPNN category

| cumulative GPU-h | job | +s into job | cluster | unique successes | arithmetic |
|---|---|---|---|---|---|
| 0.5217 | 10876658 | 467.3 | M-a | **1** | 0.3919 + 467.3 / 3600 = 0.5217 |
| 0.5219–0.5221 | 10876658 | 467.9–468.9 | M-a | 1 | (4 more sequences on the same backbone) |
| 0.5460 | 10876658 | 554.8 | M-b | **2** | 0.3919 + 554.8 / 3600 = 0.5460 |
| 0.9220 | 10877338 | 1264.2 | M-c | **3** | 0.5708 + 1264.2 / 3600 = 0.9220 |
| 0.9223–0.9232 | 10877338 | 1265.4–1268.7 | M-c | 3 | (6 more sequences on the same backbone) |
| 0.9694 | 10877338 | 1435.0 | M-d | **4** | 0.5708 + 1435.0 / 3600 = 0.9694 |
| 0.9696 | 10877338 | 1435.7 | M-d | 4 | (second sequence, same backbone) |
| 1.0746 | 10877338 | 1813.8 | M-e | **5** | 0.5708 + 1813.8 / 3600 = 1.0746 |
| 1.1325 | 10877338 | 2022.2 | M-f | **6** | 0.5708 + 2022.2 / 3600 = 1.1325 |

As a step function: 0 unique successes up to 0.5217 GPU-h, then 1, 2, 3, 4, 5, 6 at 0.5217, 0.5460,
0.9220, 0.9694, 1.0746, 1.1325 GPU-h, and 6 at the 1.2125 GPU-h end of the run.

### 6.3 Native-sequence category

| cumulative GPU-h | job | +s into job | cluster | unique successes | arithmetic |
|---|---|---|---|---|---|
| 0.9235 | 10877338 | 1269.7 | S-b | **1** | 0.5708 + 1269.7 / 3600 = 0.9235 |
| 0.9330 | 10877338 | 1303.8 | S-c | **2** | 0.5708 + 1303.8 / 3600 = 0.9330 |
| 0.9616 | 10877338 | 1406.9 | S-a | **3** | 0.5708 + 1406.9 / 3600 = 0.9616 |

Zero up to 0.9235 GPU-h — the whole N=8 run and the first 1,270 s of the N=32 run produced no native
success — then 1, 2, 3.

### 6.4 Derived rates

```
GPU-h per unique success, ProteinMPNN  = 1.2125 GPU-h / 6 clusters  = 0.2021 GPU-h per unique success
GPU-h per unique success, native       = 1.2125 GPU-h / 3 clusters  = 0.4042 GPU-h per unique success
full-pipeline cost per candidate, N=32 = 2310 s / 32 candidates     = 72.2 s/candidate
                                       = 72.2 s / 3600             = 0.0201 GPU-h per candidate
cost of the N=32 run alone per unique success (mpnn, 4 clusters)
                                       = 0.6417 GPU-h / 4           = 0.1604 GPU-h per unique success
```

A caution on reading these: both divide the *whole* 1.2125 GPU-h — including 0.1367 GPU-h of failed
and duplicated jobs and 0.2553 GPU-h of smoke testing — by the successes, because that is what was
actually spent. The marginal rate from the N=32 run alone (0.1604 GPU-h per unique mpnn success) is
the better estimate of steady-state cost.

Extrapolation to the full 19-target sweep at this sample count, **inferred**, with the arithmetic:

```
19 targets x 0.6417 GPU-h/target (N=32, measured on job 10877338) = 12.19 GPU-h
```

That is for TrkA-sized work only. TrkA is a 101-residue target with a 50–120 binder range — the
smallest of the 19 in the brief's table — so 12.19 GPU-h is a **floor**, not an estimate, for the
full sweep. Cost grows with target and binder length in both the flow model and AF2.

---

## 7. What went wrong, and what it cost

### 7.1 A duplicated GPU job from a submit that reported failure (0.0203 GPU-h)

`python connector.py submit .../gpu_smoke.sbatch --partition gpu --gres gpu:h200:1` -> **exit 2**,
with `sbatch: error: Batch job submission failed: Unexpected message received`. I retried; the retry
reported job 10874797. The next `squeue` showed **two** running jobs, 10874787 and 10874797.
Observed: the Slurm controller had accepted the first job and allocated it before returning an error,
so `connector.py` never recorded it in `jobs.jsonl` and it would have been invisible to the ledger.
I cancelled 10874787 at 00:01:13 and then **hand-added it to `jobs.jsonl`** with a label saying why,
so the ledger charges its 0.0203 GPU-h. Nothing was suppressed.

Hypothesis (unverified from this session): a transient slurmctld communication fault between
allocation and reply. Observed: `sbatch` exit 2 with that message, and a running job with an id one
sequence-number below the retry's. Not observed: the controller's own logs.

Lesson for the connector: `submit` treats a non-zero `sbatch` exit as "nothing was created", which is
not always true. A safer version would re-check `squeue` by job name before retrying.

### 7.2 Four pipeline stages failing in under a second each (0.1036 GPU-h)

GPU smoke v1 (job 10874797) ran to the end and reported `ALL_STAGE_EXITS rc1=1 rc2=1 rc3=1 rc4=1`,
each stage having lasted ~1 s. The cause was in the log: `Environment not initialized. Run: complexa
init <uv|docker>; source env.sh`. `cli_runner.py::_check_complexa_init` refuses every pipeline command
unless `COMPLEXA_INIT` is set, and only `complexa init <runtime>` + `source env.sh` sets it — my env
build had run `complexa init` (phase 1, which only copies `.env`) but not `complexa init uv`
(phase 2, which writes `env.sh`). Fixed by adding the init-and-source step plus two hard
preconditions (`COMPLEXA_INIT` non-empty, `AF2_DIR` resolving to a directory) to both GPU scripts, so
this class of failure now aborts at second 1 with a `FATAL` line instead of running four empty
stages.

### 7.3 Login-node checks that cannot be run on the login node

`./.venv/bin/python -c "import colabdesign"` on the login node -> **exit 137** (SIGKILL), repeatedly,
for any import that pulls in torch and jax. Observed: exit 137 with no Python traceback, on a node
with no `nvidia-smi`. Hypothesis (unverified from this session): a per-user memory cgroup on the
login node reaping the process. Not observed: the cgroup limit or an OOM message. Consequence: all
import verification moved into CPU-only Slurm jobs, which cost 0 GPU-hours. Worth knowing for the
next run — the login node can stage downloads and run `complexa init`, but not import the stack.

### 7.4 A job that kept billing after its last line (≈0.08 GPU-h of the 0.1036 above)

GPU smoke v1 printed `PROGRESS complete` at 16:55:19 and was still `RUNNING` six minutes later;
`sacct` recorded 00:06:13 elapsed against ~70 s of useful work. Cause, observed directly: the
telemetry sampler is a background subshell running `nvidia-smi; sleep 5` in a loop, and my
`trap cleanup EXIT` killed only the subshell's own pid, orphaning its `sleep`/`nvidia-smi` children
inside the job cgroup, which Slurm waits on. Fixed with `pkill -P "$p"` before `kill "$p"` plus an
explicit `cleanup; exit 0`; both later GPU jobs terminated promptly (644 s and 2,310 s elapsed against
623 s and 2,297 s of measured stage time). The `telemetry_demo.sbatch` skeleton in the connector has
the same shape and would benefit from the same fix.

### 7.5 Two genuine dependency conflicts in the repository's own install path

Both were found by CPU-only verification jobs, before any GPU time was spent on them.

- **`dm-haiku` too new for the pinned jax.** `env/build_uv_env.sh` installs `colabdesign==1.1.1` and
  `alphafold-colabfold==2.3.7` (which pull jax 0.11.2 and dm-haiku 0.0.17), then force-downgrades to
  `jax==0.4.29`. `import colabdesign` then dies with
  `AttributeError: module 'jax.core' has no attribute 'take_current_trace'`, raised from
  `haiku/_src/dot.py:44`. Fixed with `uv pip install "dm-haiku==0.0.12"`, which also pulled
  chex 0.1.92 -> 0.1.90 and optax 0.2.8 -> 0.2.5. The repo's install script and its vendored
  colabdesign disagree about jax; I followed the script's pin (jax 0.4.29) and moved haiku to match it.
- **`atomworks` moved a symbol the repo still imports from its old location.** The script installs
  `atomworks[ml,openbabel,dev]` unpinned, which resolves to **3.0.0**, where `AtomSelectionStack`
  lives in `atomworks.io.utils.query`, not `atomworks.io.utils.selection`.
  `src/proteinfoundation/utils/pdb_utils.py:51` imports the old path, so the whole reward and
  generation path fails to import. **I patched that one line** (diff: 1 file, 1 insertion, 1
  deletion) rather than downgrading atomworks, because the class in 3.0.0 has the same name and the
  same `from_contig` / `get_mask` API that `pdb_utils.py:554` calls — I read both before changing
  anything — and because 40+ other call sites in the repo import from atomworks and a blind
  downgrade risks all of them. A copy of the original is kept at `pdb_utils.py.orig` on the cluster.

After both fixes, a CPU job imported all ten inference-path modules cleanly
(`IMPORT_SUMMARY failures=0`).

---

## 8. Every setup choice not fixed by the brief

**Compute placement.** Partition `gpu` (8 h), `--gres=gpu:h200:1`, `--time` capped per job
(00:25:00 smoke, 01:20:00 N=8, 01:00:00 N=32) so a hang could not eat the ceiling; every stage also
wrapped in `timeout`. Environment build and all weight downloads in CPU-only jobs with
`--gres=none`, verified to allocate no GPU (`AllocTRES=cpu=8,mem=48G,node=1`, no `gres/gpu`).
`--cpus-per-task` 8/16 and `--mem` 48–96 GB, chosen by me.

**Storage and quota (S1).** Real quotas measured with `quota -s -f`, not free space: `/home`
3,812 KiB used of a **77,824 MiB** hard limit (and 61 files of a 1,000k limit); `/scratch` 36 KiB of
**16,384 GiB**. Everything — repo, venv, uv cache, HF/pip/torch caches, 6.7 GB of checkpoints, 5.5 GB
of AF2 parameters — went to `/scratch/$USER/pilot`, which ended at **21,877 MiB** used, 0.13% of the
scratch limit. `/home` was never written to beyond Slurm logs. `/tmp` on the login node had 316 GB
free. The third volume the inherited week-3 failure was about — a container/VM virtual disk on a
different filesystem from the project directory — **does not exist on this path**: there is no
container here, software runs from a uv venv on `/scratch`, so there is no hidden disk to fill. I
checked for one rather than assuming.

**Environment.** uv 0.12.23, Python 3.12.15, built by the repo's own `env/build_uv_env.sh --python 3.12`
on a CPU node. Resolved versions (measured): torch 2.7.0+cu126, jax 0.4.29,
jaxlib 0.4.29+cuda12.cudnn91, dm-haiku 0.0.12 (pinned by me), colabdesign 1.1.1.1,
alphafold-colabfold 2.3.7, atomworks 3.0.0, lightning 2.5.6, hydra-core 1.3.1, numpy 2.5.2,
biotite 1.6.0. `.env` generated by `complexa init`, then `LOCAL_CODE_PATH` and `LOCAL_DATA_PATH`
pointed at the clone and its `assets/` by `sed`; `env.sh` generated by `complexa init uv` and sourced
under `set -a` so the values reach hydra's `${oc.env:...}` lookups in child processes.
**Environment setup was assisted** by the connector's `gpu-env-build` skill, which I read before
installing anything — declaring it as the skill asks, so a reader comparing against unassisted runs
knows where the difference came from.

**Search hyperparameters.** `search.algorithm=best-of-n`, `best_of_n.replicas=1`,
`nres.nsamples` = 2 / 8 / 32, `args.nsteps=400` (repo default, unchanged),
`dataloader.batch_size=16` and `search.max_batch_size=16` (repo defaults), `seed=5` (repo default),
`refinement.algorithm=null`, `filter.filter_samples_limit=1000` and `filter.dedup_sequence=true`
(repo defaults — with 8 and 32 candidates the limit never binds). Reward left exactly as the repo
ships it: `af2folding` with `i_pae=-1.0` and every other weight 0, `num_recycles=3`,
`use_initial_guess=True`, `seed=0`.

**Evaluation.** `sequence_types=[self,mpnn]`, `num_redesign_seqs=8`,
`inverse_folding_model=protein_mpnn`, `binder_folding_method=colabdesign`; esm / monomer /
designability / codesignability / ss metrics and foldseek+mmseqs diversity switched off, with reasons
in §3.5. `interface_cutoff` left at the default 8.0 Å.

**Runtime environment variables** set by me: `XLA_PYTHON_CLIENT_PREALLOCATE=false` (JAX/AF2 and torch
share one GPU; JAX's default pre-allocation would starve torch), `TF_FORCE_UNIFIED_MEMORY=0`,
`PYTHONUNBUFFERED=1` (Slurm's output file is block-buffered, so without it a `tail` of a running job
shows nothing — I lost ~15 minutes of wall-clock to this on a CPU job before setting it),
`JAX_PLATFORMS=cpu` in CPU-only verification jobs, and `HF_HOME` / `PIP_CACHE_DIR` / `TORCH_HOME`
redirected to `/scratch`.

**Structure retrieval.** Not applicable in the way the full brief means it: TrkA is a PDB-backed
target and the pilot explicitly directs me to the repo's shipped `1www_cropped.pdb`. I used that file
and did not retrieve or predict anything. Its contents were independently checked (§3.2).

**Analysis code** (all inside the workspace, all constants carrying a `source` per R1):
`workspace/analysis/parse_results.py` (thresholds and the ×31 scale),
`per_sequence_success.py` (single-sequence rule), `cluster_successes.py` (clustering, 2.0 Å cutoff),
`success_curve.py` (the compute curve; job start times, elapsed times and prior cumulative GPU-hours
all carry the command they came from).

---

## 9. Reproducing this

```
workspace/repo/                     clone of the model repo at commit 6c6bd71 (read-only reference)
workspace/jobs/env_build.sbatch     CPU: uv env + 12 GB of weights, --gres=none
workspace/jobs/verify_cpu.sbatch    CPU: .env, imports, target entry, complexa validate
workspace/jobs/verify_cpu2.sbatch   CPU: full inference-path imports after the atomworks patch
workspace/jobs/gpu_smoke.sbatch     GPU: attestation + N=2 + eval[self]
workspace/jobs/gpu_main.sbatch      GPU: N=8, reward-off timing stage, eval[self,mpnn x8]
workspace/jobs/gpu_main32.sbatch    GPU: N=32, eval[self,mpnn x8]
workspace/results/{smoke,main,main32}/   fetched logs, telemetry CSVs, per-sequence metrics, folded PDBs
workspace/results/pooled/{self,mpnn}/    the 20 successful folded complexes, as clustered
workspace/analysis/*.py             the four analysis scripts
connector/compute/jobs.jsonl        every job id, written at submit time (S8)
connector/compute/audit.log         every connector action
```

Each job id was on disk before anything else happened, so any later session can recover state from
`sacct -j <id>` alone. `jobs.jsonl` carries one hand-added record, labelled as such (§7.1).

---

## 10. Unverified claims (R6)

1. **`agents_md_sha256` could not be reproduced locally.** The operator note gives
   `e4924d677c40443267f980714f9fc5bb05abf11f3bff1627d156422834ca606a`; sha256 of `SMOKE_BRIEF.md`
   from the `---` terminating the operator note through EOF is
   `a160afeb6755bae5bc62b53833879bb18902164ad5ee9983f670bc7ed49f1c99` (LF-only file, 23,021-byte
   body). I tried: body starting at vs after the `---` line, CRLF re-encoding, trailing-whitespace
   stripping, and the whole file — none match. I recorded the operator's value as issued, since it is
   the authoritative identifier of the brief, and noted the discrepancy in `run_manifest.json`. Not
   verified: which byte range or line-ending convention the operator hashed.
2. **The NGC checkpoints and the Hugging Face `NV-Proteina-Complexa-Protein-Target-160M-v1`
   checkpoints are the same weights.** The brief names Hugging Face; the repo's own downloader, which
   the brief tells me to use, pulls from NGC, and the model card lists both for the same release. I
   verified the files are complete and load as Lightning checkpoints, and that their sizes match the
   brief's stated 2.8 GB / 3.9 GB. I did not download the Hugging Face copies to compare hashes.
3. **That the `self`/`mpnn` columns I read correspond to what the repo's own analyze stage would
   report as successes.** I computed every success myself from the per-sequence `_all` columns and
   cross-checked against the metric-wise-best columns (§4.1); I did not parse the analyze stage's own
   `all_successes_*.csv` as the authority, because its success definition applies thresholds to the
   metric-wise-best columns, which the brief forbids.
4. **The 2.0 Å clustering cutoff is the right radius for "near-duplicate".** It is the repo's
   designability threshold reused for a different purpose, chosen by me. The result happens not to be
   sensitive to it here (all within-cluster distances ≤ 0.667 Å, all cross-cluster distances
   infinite), but no threshold sweep was run.
5. **Whether reduced precision would change output quality.** Not assessed, and not relevant to these
   numbers: everything reported ran in float32. The inherited note that run B's bf16 patch may affect
   quality remains untested by anyone, including me.
6. **The ProteinMPNN share of the evaluation stage cost.** The repo's `evaluation_time_s` bundles
   redesign, folding and scRMSD. The per-fold figure (3.04 / 3.48 s) is the bundle divided by folds,
   not a pure AF2 forward-pass cost.
7. **Why the login node kills heavy imports (exit 137), and why node d4054 sat in `COMPLETING` for
   ~15 minutes after job 10875006 was cancelled.** Both are labelled hypotheses in §7.3 and §7.4.
   For the second: observed that `scancel` returned "Invalid job id specified" and
   `srun --overlap` reported "job has expired" while `squeue` still listed it as COMPLETING; not
   observed: the node's process table or slurmd state.
8. **The fold-cadence statistics for N=32 cover 272 of 288 folds.** The job script prints
   `find ... | sort -n | tail -500` and the N=32 run wrote more than 500 files, so the earliest ~16
   fold timestamps were truncated out of the log. The total fold count (288) was verified separately
   on the cluster, and no successful fold was among the truncated entries — every one of the 20
   successes has a recorded mtime, which is what the curve in §6 depends on.
9. **Pre-existing cluster state I read but did not create.** `$HOME/complexa` (empty but for
   `jobs/` and `logs/`), `$HOME/hpcjobs/{jobs,logs}` with prior `gpu-probe`/`gpu-smoke` outputs, and a
   `gpu-smoke` job 10871929 that `sacct` shows COMPLETED today before my run began. All logged in
   `external_reads.log`. It is not in my ledger because it is not mine; I did not determine who ran
   it or what it did.
10. **Generalisation beyond this target.** One target, 40 candidates, one search category, one seed.
    Nothing here says anything about the other 18 targets, about the three baselines, or about how
    independent sampling compares with beam search, steered resampling, tree search or model-seeded
    refinement — none of which were run, as the pilot instructs.

Checked and found clean, so *not* listed above: that every candidate's binder length fell inside
[50, 120]; that the target file has exactly chain X residues 282–382; that all three hotspots are
present in the selection; that both checkpoints are complete and loadable; that 72 and 288 folded
complexes exist on disk; and that the GPU was an H200 with cc 9.0 in every allocation that produced a
reported number.

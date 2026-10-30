# Inference-time search over Proteina-Complexa: three targets, five categories (RUN_REPORT)

Run window 2026-10-19 23:58 UTC to 2026-10-20 ~11:25 UTC. Operator: cao.jiahe (Explorer). Model: claude-sonnet-5-5 in Claude Code desktop. Workspace `/Users/gustave/hw6-run`.

## Summary (what was and was not done)

- **Done:** all five search categories on all three targets (TrkA easy, IFNAR2 medium, VEGFA hard), 15 method-target jobs, 1,568 candidates folded and scored, curves of unique successes vs cumulative GPU-h. The medium tier was NOT dropped.
- **Total GPU spend:** 24.0364 GPU-h of the 30 GPU-h ceiling (measured: `python3 tools/ledger.py` -> exit 0, 27 jobs, sacct saved in `state/sacct_all_20261020T112121Z.txt`). Experiment jobs: 23.2430 GPU-h (inferred: 4.4276 + 6.9075 + 11.9079). Everything else (setup, failed and cancelled attempts, calibration): about 0.7934 GPU-h.
- **Not done / outstanding:** the three hallucination baselines (BindCraft, BoltzDesign1, AlphaDesign) were deferred because their environments cannot be built inside this cycle's budget, not because they were tried and failed. **No cross-family comparison was made and none is implied.** One seed per chunk, one run per method-target; no repeat of the whole experiment.
- Category 5 is "model-seeded refinement, repo-internal variant": not the baseline-tool refinement the full protocol calls for; its curve is not comparable to one made with a baseline refiner.
- Answer in one line (details and limits in section 10): the best strategy depended on the target. TrkA: independent sampling led (ProteinMPNN category), native category inconclusive. IFNAR2: beam search led in the native category and was level with independent sampling in the ProteinMPNN category. VEGFA: no method could be separated from the others.

## 1. Run declaration (R0)

`run_manifest.json` was written before any work (started 2026-10-19T23:58:12Z, valid JSON: `python3 json.load` -> exit 0). Model `claude-sonnet-5-5`; harness Claude Code desktop app on the Claude Agent SDK; effort not exposed to the model.
**Checksum.** My value: `agents_md_sha256 = 5a0f94f775020d3996a53d0958e21efb052dcf1be1329374c95cf64f29ad358b`, `shasum -a 256 AGENTS.md` over the whole file (bytes 0-6782, 6,783 bytes, 0 CR, LF-only). AGENTS.md's operator checklist says to fill a checksum, but no operator value appears anywhere in the file I was given, so there was nothing to compare against. Discrepancy: operator value not issued.
**Scaffolding.** The `gpu-env-build` skill and its `verify_env.sh` were used: environment setup was assisted. A reader comparing with unassisted runs should attribute differences in setup to that help.
**Publications.** I did not search for or use any publication or benchmark. The model repository's README names a paper (arXiv 2603.27950 and a bioRxiv paper); I noted it and used no number from it.

## 2. Hardware and environment (S2, S1)

All 16 jobs that attested (`results/*/chunks/*/env_attestation.json`, each from `verify_env.sh` exit 0) report one identical environment: GPU present: yes; vendor NVIDIA; model **H200**; VRAM **143,771 MiB**; compute capability **9.0**; driver 570.86.15; CUDA runtime (torch build) **12.6**; torch 2.7.0+cu126; repo commit `acf55a8` (`acf55a89a9a7206d5ce9abc0bf2246c3b3829f92`). GPU request was always `--gres=gpu:h200:1` on partition `gpu` (S3); sacct ReqTRES shows `gres/gpu=1` for every GPU job.
**Precision (every timing and memory figure below is at this precision):** fp32 weights with TF32 matmuls allowed. Observed: `torch.set_float32_matmul_precision("high")` in the repo's `generate.py` line 596. No bf16 was used.
**Quota (S1).** `quota` was not permitted. I wrote an 8 GiB file to `/scratch/cao.jiahe/hw6run` (dd, exit 0, 81.8 MB/s) and removed it: a write test, not a quota figure. Checkpoints are 2,934,289,381 + 4,100,101,779 = 7,034,391,160 bytes (inferred sum; 6.55 GiB) and AF2 params 5.3 GB were staged by CPU jobs, outside any GPU allocation (S6).
Note on checkpoint size: PROJECT.md quotes 2.8 GB and 3.9 GB; measured files are 2.93 GB and 4.10 GB decimal (2.73 GiB and 3.82 GiB). Same files, different units.
**Dependency source followed:** the repo's own installer `env/build_uv_env.sh` (Python 3.12, torch 2.7.0+cu126, JAX 0.4.29) plus `pyproject.toml`. Deviations, each forced by an observed failure: (a) `uv` bootstrapped from PyPI instead of the installer's `curl | sh`; (b) `dm-haiku==0.0.12` (the resolved 0.0.17 raised `AttributeError: module 'jax.core' has no attribute 'take_current_trace'`; job 11243278 import check exit 1; fixed in job 11243594/11244975); (c) `atomworks[ml,openbabel,dev]==2.2.0` (3.0.4 lacks `AtomSelectionStack`, `ImportError` in `pdb_utils.py`; 2.2.0 is the newest release before the repo's v1.1.0 date, per PyPI upload dates fetched this session); (d) bytecode precompiled once (`compileall`, job 11247460, exit 0) because first imports compiled and wrote `.pyc` over NFS and stalled a GPU job.
**Known unresolved:** `uv pip check` exits 1 with 5 incompatibilities (graphein wants `bioservices` and `numpy<2`, numpy 2.5.4 installed; `proteinfoundation` pins einops 0.6, python-dotenv 1.0.1, scipy 1.12.0, newer installed). All 16 attested jobs ran; whether matching those pins would change any output was not tested. Full resolved set: `results/env/pip_freeze_fix2.txt`.
**Weights source.** PROJECT.md names Hugging Face; the repo's own `env/download_startup.sh` fetches from NGC and I used it (job 11245897, exit 0; both checkpoints loaded on CPU with `torch.load`, exit 0). The Hugging Face path was not tried.

## 3. Targets and structure retrieval

Files used came from the repo's `configs/targets/targets_dict.yaml` entries; fields compared with the PROJECT.md table field for field, no disagreement found (`results/target_file_verification.txt`; chains and residue ranges read from the files themselves).

| tier | target | file used | chains / residues in file | hotspots (all present) | binder length |
|---|---|---|---|---|---|
| easy | TrkA | `assets/target_data/alpha_proteo_targets/1www_cropped.pdb` | X 282-382 (101) | X294, X296, X333 | 50-120 |
| medium | IFNAR2 | `assets/target_data/bindcraft_targets/IFNAR2.pdb` | A 1-103 (103) | A45, A73, A75, A77, A89, A91 | 60-175 |
| hard | VEGFA | `assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb` | V 14-107 (94), W 14-107 (94) | W81, W83, W91 | 50-140 |

No structure was predicted or re-sliced.

## 4. Search categories, hyperparameters and where each constant came from

All five mechanisms are the repo's own implementations, driven through its CLI (`complexa generate` then `complexa evaluate`). The repo `filter` stage was skipped (it requires reward CSVs and de-duplicates by sequence). Each constant carries its source (R1).

| category | repo mechanism | settings | source |
|---|---|---|---|
| 1 independent sampling | `single-pass`, reward model `null` | N independent samples, no in-loop reward | chosen by me: category 1 needs no reward signal |
| 2 beam search | `beam-search` | beam_width 2, n_branch 2, step_checkpoints [0,100,200,300,400] (S=4), keep_lookahead false | width/branch chosen by me (cost control; repo default 4/4); checkpoints repo default |
| 3 steered resampling | `fk-steering` | beam_width 2, n_branch 2, temperature 0.1 | width/branch chosen by me; temperature repo default |
| 4 tree search | `mcts` | n_simulations 4, exploration_prob 0.5, exploration_constant 1.0 | n_sim chosen by me so look-ahead reward calls per element = 4 x 4 = 16 = beam's 2 x 2 x 4; others repo defaults |
| 5 model-seeded refinement, repo-internal variant | `single-pass` + `refinement.algorithm=sequence_hallucination`, reward model `null` | repo defaults (greedy only: 15 greedy iterations, 1% per step, 3 recycles, repo loss weights) | repo defaults; deviation from the protocol recorded in the Summary |

Reward during search (categories 2-4): the repo's `AF2RewardModel`, weight `i_pae: -1.0` (predicted interface alignment error), as specified. Candidates evaluated are the **final** samples of each search (look-ahead samples discarded, `keep_lookahead_samples=false`); their cost is charged to the search.
**Matched compute.** Each method-target pair got the same GPU-h allowance (TrkA 1.0, IFNAR2 1.5, VEGFA 2.5; inherited weights, unchanged). A job loops chunks (one pinned binder length, R independent repeats, one explicit seed) and stops before a chunk that would not fit. R per chunk: independent 16, beam 6 (TrkA) / 4, fk 6 / 4, mcts 4 / 3, refinement 6 (source: chosen by me from measured chunk durations). Beam and fk emit W=2 finals per batch element; mcts emits 1.
**Lengths.** One seeded list per target, identical in order for every method (`state/lengths.json`, seed 20261019, source: chosen by me). Chunk k uses entry k mod 12; pairs with more than 12 chunks therefore reuse lengths with new seeds.

| target | tier | lengths_in_chunk_order | table_range |
|---|---|---|---|
| TrkA | easy | 67, 70, 79, 77, 117, 54, 59, 65, 88, 96, 63, 85 | 50-120 |
| IFNAR2 | medium | 75, 117, 98, 175, 166, 115, 124, 100, 157, 151, 70, 130 | 60-175 |
| VEGFA | hard | 66, 67, 78, 103, 84, 110, 63, 134, 95, 106, 139, 51 | 50-140 |

| job | target | method | repeats_per_chunk | seed0 | seed_of_chunk_k | allowance_GPU_h |
|---|---|---|---|---|---|---|
| tr_indep | TrkA | 1 independent sampling | 16 | 10000 | seed0 + k | 1.0 |
| tr_beam | TrkA | 2 beam search | 6 | 20000 | seed0 + k | 1.0 |
| tr_fk | TrkA | 3 steered resampling (fk-steering) | 6 | 30000 | seed0 + k | 1.0 |
| tr_mcts | TrkA | 4 tree search (mcts) | 4 | 40000 | seed0 + k | 1.0 |
| tr_refine | TrkA | 5 model-seeded refinement, repo-internal variant | 6 | 50000 | seed0 + k | 1.0 |
| ir_indep | IFNAR2 | 1 independent sampling | 16 | 11000 | seed0 + k | 1.5 |
| ir_beam | IFNAR2 | 2 beam search | 4 | 21000 | seed0 + k | 1.5 |
| ir_fk | IFNAR2 | 3 steered resampling (fk-steering) | 4 | 31000 | seed0 + k | 1.5 |
| ir_mcts | IFNAR2 | 4 tree search (mcts) | 3 | 41000 | seed0 + k | 1.5 |
| ir_refine | IFNAR2 | 5 model-seeded refinement, repo-internal variant | 6 | 51000 | seed0 + k | 1.5 |
| vg_indep | VEGFA | 1 independent sampling | 16 | 12000 | seed0 + k | 2.5 |
| vg_beam | VEGFA | 2 beam search | 4 | 22000 | seed0 + k | 2.5 |
| vg_fk | VEGFA | 3 steered resampling (fk-steering) | 4 | 32000 | seed0 + k | 2.5 |
| vg_mcts | VEGFA | 4 tree search (mcts) | 3 | 42000 | seed0 + k | 2.5 |
| vg_refine | VEGFA | 5 model-seeded refinement, repo-internal variant | 6 | 52000 | seed0 + k | 2.5 |


Seeds (S15): each chunk has its own explicit seed `seed0 + k`; the repo adds `job_id`, which is 0 (observed in `generate.py`). The same-seed-per-method design never pools differently seeded runs onto one curve without saying so: curves pool chunks of one method with distinct seeds.

## 5. Evaluation pipeline and folding configuration (R7 item 7)

Per candidate: 8 ProteinMPNN (`protein_mpnn`) redesigned sequences plus the native sequence evaluated separately (`sequence_types=[self,mpnn]`, `num_redesign_seqs=8`; repo defaults were `[self]`, 2, `soluble_mpnn`). Monomer, ESM and designability metrics were switched off (not required; ESM2/ESMFold weights not downloaded). Success is computed by my own code from per-sequence values, not by the repo `analyze` stage: **for one sequence**, ipAE < 7 A, complex pLDDT > 0.9, binder scRMSD < 1.5 A, all strict.
- **ipAE scale:** stored value is A/31; verified in `community_models/colabdesign/af/loss.py` (`get_pae(outputs) / 31.0`) and the repo rule `ipae * 31 <= 7`. Converted before comparing. Observed stored range 0.126-0.947 -> 3.91-29.36 A.
- **pLDDT scale:** the predictor emits 0-1 (observed min/max 0.277/0.962), so no conversion; equivalent to `> 90`.
- **Strictness:** exactly 80 sequences have pLDDT = 0.900 (3-decimal quantisation); strict `>` excludes them; the repo's `>=` rule would count 40 of these 80 (the ones that also pass ipAE and scRMSD). Table below.
- **Clustering:** successful sequences' refolded complexes; binder chain found by matching the designed sequence in the PDB (never a hardcoded letter; an empty array raises); pairwise score = best gapless-threading TM-score normalised by the longer chain; merge at TM >= 0.5, single linkage (threshold source: chosen by me; 0.5 is the conventional same-fold cutoff, general knowledge, no file this session). Every pair was compared structurally; **0 pairs were uncomparable and 0 merge decisions were forced by a length or chain-count shortcut.** See table in section 7 for counts; groups with fewer than two successes are marked "not exercised".
- **Folding configuration.** In-loop reward: AF2-multimer v3, **5 models averaged** (ColabDesign `run(models=[0..4])` averages outputs; read in `design.py`), 3 recycles, initial guess on, target templated. Evaluation refold: AF2-multimer v3, **1 model** (`models=[0]`, files `*_model1.pdb`), 3 recycles, initial guess on, target templated with sequence and side chains kept (`rm_template_seq/sc_predict=False`). **The two differ** (5-model mean vs 1 model), so the final evaluation is not the same deterministic computation as the in-loop reward; the evaluation refolds redesigned sequences for ProteinMPNN candidates and the native sequence for category `native`.

| target | category | sequences | pLDDT_min | pLDDT_max | ipAE_A_min | ipAE_A_max | scRMSD_min | scRMSD_max | pass_ipAE | pass_pLDDT | pass_scRMSD | pass_all |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IFNAR2 | mpnn | 3320 | 0.567 | 0.960 | 4.123 | 28.551 | 0.182 | 10.410 | 0.508 | 0.486 | 0.967 | 0.422 |
| IFNAR2 | native | 415 | 0.704 | 0.958 | 4.185 | 27.714 | 0.053 | 11.397 | 0.629 | 0.595 | 0.976 | 0.542 |
| TrkA | mpnn | 3216 | 0.358 | 0.962 | 3.906 | 27.311 | 0.202 | 15.537 | 0.244 | 0.196 | 0.969 | 0.169 |
| TrkA | native | 402 | 0.459 | 0.955 | 3.968 | 26.815 | 0.035 | 8.370 | 0.299 | 0.199 | 0.955 | 0.187 |
| VEGFA | mpnn | 6008 | 0.277 | 0.956 | 5.487 | 29.357 | 0.163 | 15.445 | 0.015 | 0.066 | 0.862 | 0.013 |
| VEGFA | native | 751 | 0.457 | 0.955 | 5.828 | 28.799 | 0.043 | 11.467 | 0.041 | 0.161 | 0.883 | 0.041 |


Threshold ties (pLDDT exactly 0.900) and what the repo convention would change:

| target | method | category | chunk | candidate | seq_index | pLDDT | ipAE_A | scRMSD | success | repo_convention_success |
|---|---|---|---|---|---|---|---|---|---|---|
| TrkA | 1 independent sampling | mpnn | tr_indep_c01 | job_0_n_171_id_12_single_orig12 | 2 | 0.9000 | 6.1380 | 0.7222 | False | True |
| TrkA | 1 independent sampling | mpnn | tr_indep_c02 | job_0_n_180_id_13_single_orig13 | 1 | 0.9000 | 6.3860 | 0.5030 | False | True |
| TrkA | 1 independent sampling | mpnn | tr_indep_c10 | job_0_n_164_id_13_single_orig13 | 2 | 0.9000 | 6.6340 | 0.5309 | False | True |
| TrkA | 1 independent sampling | mpnn | tr_indep_c11 | job_0_n_186_id_8_single_orig8 | 7 | 0.9000 | 7.9670 | 0.4281 | False | False |
| TrkA | 1 independent sampling | native | tr_indep_c12 | job_0_n_168_id_5_single_orig5 | 0 | 0.9000 | 5.6110 | 2.1142 | False | False |
| TrkA | 2 beam search | mpnn | tr_beam_c02 | job_0_n_180_id_8_beam_orig4_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | 3 | 0.9000 | 7.6880 | 0.6513 | False | False |
| TrkA | 2 beam search | mpnn | tr_beam_c02 | job_0_n_180_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 3 | 0.9000 | 6.0450 | 0.6199 | False | True |
| TrkA | 2 beam search | mpnn | tr_beam_c02 | job_0_n_180_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 7 | 0.9000 | 6.2620 | 0.5970 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c00 | job_0_n_168_id_6_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | 6 | 0.9000 | 8.5870 | 0.5603 | False | False |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c00 | job_0_n_168_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | 1 | 0.9000 | 7.8430 | 0.3086 | False | False |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c00 | job_0_n_168_id_8_fk_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | 2 | 0.9000 | 5.2700 | 0.7368 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c00 | job_0_n_168_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | 0 | 0.9000 | 5.9210 | 0.9327 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c01 | job_0_n_171_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 3 | 0.9000 | 6.3240 | 0.4732 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c01 | job_0_n_171_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 5 | 0.9000 | 5.7970 | 0.5143 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c02 | job_0_n_180_id_7_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 7 | 0.9000 | 7.9360 | 0.3890 | False | False |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c02 | job_0_n_180_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 7 | 0.9000 | 9.2690 | 0.3260 | False | False |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c03 | job_0_n_178_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | 7 | 0.9000 | 5.6730 | 0.3052 | False | True |
| TrkA | 3 steered resampling (fk-steering) | mpnn | tr_fk_c03 | job_0_n_178_id_10_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | 6 | 0.9000 | 6.4170 | 0.9671 | False | True |
| TrkA | 4 tree search (mcts) | mpnn | tr_mcts_c00 | job_0_n_168_id_3_mcts_orig3-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | 7 | 0.9000 | 6.6340 | 0.4004 | False | True |
| TrkA | 4 tree search (mcts) | mpnn | tr_mcts_c03 | job_0_n_178_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | 1 | 0.9000 | 6.2930 | 0.3632 | False | True |
| TrkA | 5 model-seeded refinement, repo-internal variant | mpnn | tr_refine_c11 | job_0_n_186_id_0_single_orig0 | 4 | 0.9000 | 6.2930 | 0.5784 | False | True |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c00 | job_0_n_178_id_5_single_orig5 | 7 | 0.9000 | 8.2770 | 0.4697 | False | False |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c00 | job_0_n_178_id_4_single_orig4 | 5 | 0.9000 | 5.4250 | 0.7784 | False | True |
| IFNAR2 | 1 independent sampling | native | ir_indep_c01 | job_0_n_220_id_1_single_orig1 | 0 | 0.9000 | 6.0140 | 0.6375 | False | True |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c04 | job_0_n_269_id_2_single_orig2 | 3 | 0.9000 | 25.6680 | 0.9561 | False | False |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c05 | job_0_n_218_id_3_single_orig3 | 3 | 0.9000 | 6.0450 | 0.4512 | False | True |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c05 | job_0_n_218_id_14_single_orig14 | 4 | 0.9000 | 7.1300 | 0.4734 | False | False |
| IFNAR2 | 1 independent sampling | mpnn | ir_indep_c06 | job_0_n_227_id_0_single_orig0 | 3 | 0.9000 | 6.6650 | 0.3656 | False | True |
| IFNAR2 | 1 independent sampling | native | ir_indep_c06 | job_0_n_227_id_1_single_orig1 | 0 | 0.9000 | 6.2620 | 0.7429 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c00 | job_0_n_178_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | 6 | 0.9000 | 5.8900 | 0.6733 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c00 | job_0_n_178_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | 4 | 0.9000 | 6.2310 | 1.2368 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c02 | job_0_n_201_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | 0 | 0.9000 | 6.0450 | 0.6593 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c02 | job_0_n_201_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | 1 | 0.9000 | 5.4560 | 0.3813 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c02 | job_0_n_201_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 7 | 0.9000 | 5.3320 | 0.5621 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c03 | job_0_n_278_id_3_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | 0 | 0.9000 | 11.0670 | 0.5179 | False | False |
| IFNAR2 | 2 beam search | native | ir_beam_c03 | job_0_n_278_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | 0 | 0.9000 | 6.4480 | 0.5425 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c05 | job_0_n_218_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | 0 | 0.9000 | 5.8590 | 4.0177 | False | False |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c06 | job_0_n_227_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | 0 | 0.9000 | 6.1070 | 0.5055 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c08 | job_0_n_260_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 7 | 0.9000 | 6.8820 | 0.4750 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c08 | job_0_n_260_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | 2 | 0.9000 | 7.2850 | 0.6174 | False | False |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c09 | job_0_n_254_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | 5 | 0.9000 | 17.2050 | 0.5203 | False | False |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c10 | job_0_n_173_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 1 | 0.9000 | 12.1520 | 0.3361 | False | False |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c11 | job_0_n_233_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | 2 | 0.9000 | 11.2220 | 0.5455 | False | False |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c11 | job_0_n_233_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | 7 | 0.9000 | 5.7970 | 0.5375 | False | True |
| IFNAR2 | 2 beam search | mpnn | ir_beam_c13 | job_0_n_220_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | 6 | 0.9000 | 5.7660 | 0.7396 | False | True |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c02 | job_0_n_201_id_0_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 3 | 0.9000 | 5.5800 | 0.4861 | False | True |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c03 | job_0_n_278_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 7 | 0.9000 | 8.3390 | 0.5825 | False | False |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c05 | job_0_n_218_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | 4 | 0.9000 | 6.3860 | 0.4739 | False | True |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c06 | job_0_n_227_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | 2 | 0.9000 | 6.4480 | 0.5070 | False | True |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c06 | job_0_n_227_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | 0 | 0.9000 | 5.5490 | 0.7063 | False | True |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c07 | job_0_n_203_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | 0 | 0.9000 | 7.9670 | 0.6433 | False | False |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | ir_fk_c07 | job_0_n_203_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | 0 | 0.9000 | 5.7040 | 0.7273 | False | True |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c06 | job_0_n_227_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | 4 | 0.9000 | 6.7270 | 0.4201 | False | True |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c07 | job_0_n_203_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br6 | 6 | 0.9000 | 5.9210 | 0.5165 | False | True |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c10 | job_0_n_173_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | 1 | 0.9000 | 5.5800 | 0.4356 | False | True |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c14 | job_0_n_201_id_2_mcts_orig2-s0to100br1-s100to200br3-s200to300br0-s300to400br4 | 3 | 0.9000 | 7.9360 | 0.7803 | False | False |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c16 | job_0_n_269_id_0_mcts_orig0-s0to100br0-s100to200br3-s200to300br3-s300to400br2 | 6 | 0.9000 | 6.7270 | 0.6579 | False | True |
| IFNAR2 | 4 tree search (mcts) | mpnn | ir_mcts_c18 | job_0_n_227_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br2-s300to400br5 | 5 | 0.9000 | 6.9750 | 0.4102 | False | True |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | mpnn | ir_refine_c04 | job_0_n_269_id_4_single_orig4 | 1 | 0.9000 | 28.3340 | 0.5217 | False | False |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | mpnn | ir_refine_c05 | job_0_n_218_id_5_single_orig5 | 2 | 0.9000 | 10.1680 | 0.3942 | False | False |
| VEGFA | 1 independent sampling | mpnn | vg_indep_c01 | job_0_n_255_id_9_single_orig9 | 3 | 0.9000 | 13.4540 | 0.4273 | False | False |
| VEGFA | 1 independent sampling | mpnn | vg_indep_c04 | job_0_n_272_id_1_single_orig1 | 3 | 0.9000 | 12.0900 | 0.5189 | False | False |
| VEGFA | 1 independent sampling | mpnn | vg_indep_c07 | job_0_n_322_id_5_single_orig5 | 2 | 0.9000 | 26.3810 | 0.5100 | False | False |
| VEGFA | 1 independent sampling | mpnn | vg_indep_c20 | job_0_n_283_id_11_single_orig11 | 7 | 0.9000 | 8.9280 | 0.4028 | False | False |
| VEGFA | 2 beam search | native | vg_beam_c00 | job_0_n_254_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | 0 | 0.9000 | 7.7810 | 0.5730 | False | False |
| VEGFA | 2 beam search | mpnn | vg_beam_c07 | job_0_n_322_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | 6 | 0.9000 | 12.9270 | 0.3772 | False | False |
| VEGFA | 2 beam search | mpnn | vg_beam_c07 | job_0_n_322_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | 6 | 0.9000 | 10.4160 | 0.3371 | False | False |
| VEGFA | 2 beam search | mpnn | vg_beam_c08 | job_0_n_283_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 2 | 0.9000 | 13.8570 | 0.3272 | False | False |
| VEGFA | 2 beam search | mpnn | vg_beam_c09 | job_0_n_294_id_7_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | 3 | 0.9000 | 12.2450 | 0.4853 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | mpnn | vg_fk_c05 | job_0_n_298_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | 1 | 0.9000 | 16.3990 | 0.3783 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | mpnn | vg_fk_c05 | job_0_n_298_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | 2 | 0.9000 | 13.6090 | 0.3617 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | native | vg_fk_c08 | job_0_n_283_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | 0 | 0.9000 | 9.5170 | 0.4754 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | mpnn | vg_fk_c10 | job_0_n_327_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | 5 | 0.9000 | 14.0740 | 0.3249 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | mpnn | vg_fk_c12 | job_0_n_254_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | 4 | 0.9000 | 7.2230 | 0.3891 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | native | vg_fk_c12 | job_0_n_254_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | 0 | 0.9000 | 8.3080 | 0.3404 | False | False |
| VEGFA | 3 steered resampling (fk-steering) | native | vg_fk_c12 | job_0_n_254_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | 0 | 0.9000 | 8.3080 | 0.3404 | False | False |
| VEGFA | 4 tree search (mcts) | mpnn | vg_mcts_c02 | job_0_n_266_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br1-s300to400br2 | 0 | 0.9000 | 10.6020 | 0.4613 | False | False |
| VEGFA | 4 tree search (mcts) | mpnn | vg_mcts_c04 | job_0_n_272_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | 3 | 0.9000 | 6.9750 | 0.3928 | False | True |
| VEGFA | 4 tree search (mcts) | native | vg_mcts_c12 | job_0_n_254_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br0-s300to400br4 | 0 | 0.9000 | 8.2150 | 0.3753 | False | False |
| VEGFA | 5 model-seeded refinement, repo-internal variant | mpnn | vg_refine_c04 | job_0_n_272_id_4_single_orig4 | 3 | 0.9000 | 15.6550 | 0.2871 | False | False |


## 6. Compute accounting

**GPU-hour = one GPU held one hour.** Every figure is `sacct ElapsedRaw x ngpu / 3600`, from saved sacct output (S7, S11), in completion order (rows with 0 GPU are CPU-only jobs).

| order | job_id | name | state | end | arithmetic | cumulative_GPU-h | what |
|---|---|---|---|---|---|---|---|
| 1 | 11243278 | hw6_envbuild | FAILED | 2026-10-20T00:15:06 | 395 s x 0 GPU / 3600 = 0.0000 | 0.0000 | env build CPU-only (0 GPU-h expected) |
| 2 | 11243594 | hw6_envfix1 | FAILED | 2026-10-20T00:18:20 | 62 s x 0 GPU / 3600 = 0.0000 | 0.0000 | env fix1 haiku pin CPU-only |
| 3 | 11243867 | hw6_awprobe | COMPLETED | 2026-10-20T00:22:13 | 17 s x 0 GPU / 3600 = 0.0000 | 0.0000 | atomworks version probe CPU-only |
| 4 | 11244975 | hw6_envfix2 | COMPLETED | 2026-10-20T00:25:31 | 65 s x 0 GPU / 3600 = 0.0000 | 0.0000 | env fix2 atomworks pin CPU-only |
| 5 | 11245897 | hw6_weights | COMPLETED | 2026-10-20T00:30:21 | 150 s x 0 GPU / 3600 = 0.0000 | 0.0000 | weights staging CPU-only |
| 6 | 11246658 | cal_indep_trka_n2 | FAILED | 2026-10-20T00:53:18 | 15 s x 1 GPU / 3600 = 0.0042 | 0.0042 | calibration smoke TrkA independent N=2 H200 |
| 7 | 11247028 | hw6_envinit | COMPLETED | 2026-10-20T00:55:53 | 15 s x 0 GPU / 3600 = 0.0000 | 0.0042 | complexa init uv + validate CPU-only |
| 8 | 11247092 | cal_indep_trka_n2_r2 | CANCELLED by 104786 | 2026-10-20T01:11:15 | 584 s x 1 GPU / 3600 = 0.1622 | 0.1664 | calibration smoke r2 TrkA independent N=2 H200 |
| 9 | 11247460 | hw6_precompile | COMPLETED | 2026-10-20T01:54:20 | 245 s x 0 GPU / 3600 = 0.0000 | 0.1664 | bytecode precompile CPU-only |
| 10 | 11248273 | cal_indep_trka_n2_r3 | COMPLETED | 2026-10-20T02:11:01 | 805 s x 1 GPU / 3600 = 0.2236 | 0.3900 | calibration smoke r3 TrkA independent N=2 H200 (after pyc precompile) |
| 11 | 11248709 | cal_all_trka | COMPLETED | 2026-10-20T02:38:41 | 1108 s x 1 GPU / 3600 = 0.3078 | 0.6978 | calibration all 5 methods + reward probe, TrkA, H200 |
| 12 | 11249237 | cal_vegfa | COMPLETED | 2026-10-20T02:58:08 | 345 s x 1 GPU / 3600 = 0.0958 | 0.7936 | VEGFA multi-chain test (independent R2 + beam R1), H200 |
| 13 | 11249241 | tr_indep | COMPLETED | 2026-10-20T03:55:24 | 3385 s x 1 GPU / 3600 = 0.9403 | 1.7339 | TrkA independent allowance 1.0 GPU-h |
| 14 | 11249283 | tr_fk | COMPLETED | 2026-10-20T04:36:19 | 2798 s x 1 GPU / 3600 = 0.7772 | 2.5111 | TrkA fk-steering allowance 1.0 GPU-h |
| 15 | 11249288 | tr_mcts | COMPLETED | 2026-10-20T04:40:07 | 3026 s x 1 GPU / 3600 = 0.8406 | 3.3517 | TrkA mcts allowance 1.0 GPU-h |
| 16 | 11249268 | tr_beam | COMPLETED | 2026-10-20T04:44:38 | 3371 s x 1 GPU / 3600 = 0.9364 | 4.2881 | TrkA beam allowance 1.0 GPU-h |
| 17 | 11249308 | tr_refine | COMPLETED | 2026-10-20T04:52:23 | 3359 s x 1 GPU / 3600 = 0.9331 | 5.2211 | TrkA refinement (repo-internal) allowance 1.0 GPU-h |
| 18 | 11251606 | ir_indep | COMPLETED | 2026-10-20T06:22:34 | 4683 s x 1 GPU / 3600 = 1.3008 | 6.5219 | IFNAR2 independent allowance 1.5 GPU-h |
| 19 | 11251617 | ir_beam | COMPLETED | 2026-10-20T06:29:39 | 5042 s x 1 GPU / 3600 = 1.4006 | 7.9225 | IFNAR2 beam allowance 1.5 GPU-h |
| 20 | 11251641 | ir_fk | COMPLETED | 2026-10-20T06:52:39 | 5014 s x 1 GPU / 3600 = 1.3928 | 9.3153 | IFNAR2 fk-steering allowance 1.5 GPU-h |
| 21 | 11251647 | ir_mcts | COMPLETED | 2026-10-20T06:56:54 | 5133 s x 1 GPU / 3600 = 1.4258 | 10.7411 | IFNAR2 mcts allowance 1.5 GPU-h |
| 22 | 11251665 | ir_refine | COMPLETED | 2026-10-20T07:45:55 | 4995 s x 1 GPU / 3600 = 1.3875 | 12.1286 | IFNAR2 refinement (repo-internal) allowance 1.5 GPU-h |
| 23 | 11251677 | vg_indep | COMPLETED | 2026-10-20T08:56:39 | 8790 s x 1 GPU / 3600 = 2.4417 | 14.5703 | VEGFA independent allowance 2.5 GPU-h |
| 24 | 11251688 | vg_beam | COMPLETED | 2026-10-20T09:15:45 | 8533 s x 1 GPU / 3600 = 2.3703 | 16.9406 | VEGFA beam allowance 2.5 GPU-h |
| 25 | 11251692 | vg_fk | COMPLETED | 2026-10-20T09:15:45 | 8331 s x 1 GPU / 3600 = 2.3142 | 19.2547 | VEGFA fk-steering allowance 2.5 GPU-h |
| 26 | 11252689 | vg_mcts | COMPLETED | 2026-10-20T10:10:54 | 8642 s x 1 GPU / 3600 = 2.4006 | 21.6553 | VEGFA mcts allowance 2.5 GPU-h |
| 27 | 11252786 | vg_refine | COMPLETED | 2026-10-20T11:20:10 | 8572 s x 1 GPU / 3600 = 2.3811 | 24.0364 | VEGFA refinement (repo-internal) allowance 2.5 GPU-h |


**Matched-budget accounting (allowance vs actual).** Under-spend comes from stopping before a chunk that would not fit (granularity) and, on TrkA, from my fixed 400 s start estimate, which I fixed before IFNAR2 (plan v2).

| target | method | job | job_id | state | allowance_gpu_h | arithmetic | unused_GPU-h | chunks | candidates |
|---|---|---|---|---|---|---|---|---|---|
| TrkA | 1 independent sampling | tr_indep | 11249241 | COMPLETED | 1.000 | 3385 s x 1 GPU / 3600 = 0.9403 GPU-h | 0.060 | 13 | 208 |
| TrkA | 2 beam search | tr_beam | 11249268 | COMPLETED | 1.000 | 3371 s x 1 GPU / 3600 = 0.9364 GPU-h | 0.064 | 4 | 48 |
| TrkA | 3 steered resampling (fk-steering) | tr_fk | 11249283 | COMPLETED | 1.000 | 2798 s x 1 GPU / 3600 = 0.7772 GPU-h | 0.223 | 4 | 48 |
| TrkA | 4 tree search (mcts) | tr_mcts | 11249288 | COMPLETED | 1.000 | 3026 s x 1 GPU / 3600 = 0.8406 GPU-h | 0.159 | 5 | 20 |
| TrkA | 5 model-seeded refinement, repo-internal variant | tr_refine | 11249308 | COMPLETED | 1.000 | 3359 s x 1 GPU / 3600 = 0.9331 GPU-h | 0.067 | 13 | 78 |
| IFNAR2 | 1 independent sampling | ir_indep | 11251606 | COMPLETED | 1.500 | 4683 s x 1 GPU / 3600 = 1.3008 GPU-h | 0.199 | 7 | 112 |
| IFNAR2 | 2 beam search | ir_beam | 11251617 | COMPLETED | 1.500 | 5042 s x 1 GPU / 3600 = 1.4006 GPU-h | 0.099 | 15 | 120 |
| IFNAR2 | 3 steered resampling (fk-steering) | ir_fk | 11251641 | COMPLETED | 1.500 | 5014 s x 1 GPU / 3600 = 1.3928 GPU-h | 0.107 | 9 | 72 |
| IFNAR2 | 4 tree search (mcts) | ir_mcts | 11251647 | COMPLETED | 1.500 | 5133 s x 1 GPU / 3600 = 1.4258 GPU-h | 0.074 | 19 | 57 |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | ir_refine | 11251665 | COMPLETED | 1.500 | 4995 s x 1 GPU / 3600 = 1.3875 GPU-h | 0.113 | 9 | 54 |
| VEGFA | 1 independent sampling | vg_indep | 11251677 | COMPLETED | 2.500 | 8790 s x 1 GPU / 3600 = 2.4417 GPU-h | 0.058 | 22 | 352 |
| VEGFA | 2 beam search | vg_beam | 11251688 | COMPLETED | 2.500 | 8533 s x 1 GPU / 3600 = 2.3703 GPU-h | 0.130 | 15 | 120 |
| VEGFA | 3 steered resampling (fk-steering) | vg_fk | 11251692 | COMPLETED | 2.500 | 8331 s x 1 GPU / 3600 = 2.3142 GPU-h | 0.186 | 15 | 120 |
| VEGFA | 4 tree search (mcts) | vg_mcts | 11252689 | COMPLETED | 2.500 | 8642 s x 1 GPU / 3600 = 2.4006 GPU-h | 0.099 | 19 | 57 |
| VEGFA | 5 model-seeded refinement, repo-internal variant | vg_refine | 11252786 | COMPLETED | 2.500 | 8572 s x 1 GPU / 3600 = 2.3811 GPU-h | 0.119 | 17 | 102 |


Plan history is in `PLAN.md` (v0 before any GPU job, v1 after calibration, v2 after TrkA). Planned experiment allocation 25 GPU-h; actual experiment spend 23.2430 GPU-h; planned reserve 5 GPU-h; actual non-experiment spend about 0.7934 GPU-h, of which failed or cancelled attempts 0.0042 + 0.1622 = 0.1664 GPU-h (15 s failed smoke, job 11246658; 584 s cancelled smoke, job 11247092).

## 7. Results

![curves](workspace/results/curves.png)

Points are at **actual chunk-completion instants** (not binned), the same in every panel; each series starts at (0,0) and is extended flat to the job's final spend. y = unique successes = structural clusters. **Batch-granular:** every candidate of a chunk completes together, so a chunk of 16 candidates yields a step, not 16 points; this affects comparison at intermediate GPU-h. No baseline series is drawn. Native (self) and ProteinMPNN categories are separate panels.

**Unique successes at a common GPU-h point** (last chunk completed at or before the point; TM >= 0.5). Common points are each target's smallest final spend: TrkA 0.7772, IFNAR2 1.3008, VEGFA 2.3142 GPU-h. Spend at the common point is below the job totals for methods that ran longer.

| target | method | native_unique@common | native_cand@common | native_unique_final | mpnn_unique@common | mpnn_cand@common | mpnn_unique_final | final_spend_GPU-h | common_GPU-h |
|---|---|---|---|---|---|---|---|---|---|
| TrkA | 1 independent sampling | 9 | 160 | 13 | 22 | 160 | 29 | 0.9403 | 0.7772 |
| TrkA | 2 beam search | 2 | 36 | 6 | 9 | 36 | 13 | 0.9364 | 0.7772 |
| TrkA | 3 steered resampling (fk-steering) | 7 | 48 | 7 | 10 | 48 | 10 | 0.7772 | 0.7772 |
| TrkA | 4 tree search (mcts) | 11 | 16 | 13 | 10 | 16 | 12 | 0.8406 | 0.7772 |
| TrkA | 5 model-seeded refinement, repo-internal variant | 8 | 60 | 10 | 14 | 60 | 19 | 0.9331 | 0.7772 |
| IFNAR2 | 1 independent sampling | 25 | 112 | 25 | 43 | 112 | 43 | 1.3008 | 1.3008 |
| IFNAR2 | 2 beam search | 41 | 104 | 49 | 44 | 104 | 51 | 1.4006 | 1.3008 |
| IFNAR2 | 3 steered resampling (fk-steering) | 24 | 64 | 26 | 27 | 64 | 28 | 1.3928 | 1.3008 |
| IFNAR2 | 4 tree search (mcts) | 33 | 51 | 35 | 37 | 51 | 40 | 1.4258 | 1.3008 |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | 15 | 48 | 16 | 18 | 48 | 21 | 1.3875 | 1.3008 |
| VEGFA | 1 independent sampling | 4 | 320 | 4 | 6 | 320 | 6 | 2.4417 | 2.3142 |
| VEGFA | 2 beam search | 4 | 112 | 5 | 5 | 112 | 8 | 2.3703 | 2.3142 |
| VEGFA | 3 steered resampling (fk-steering) | 4 | 120 | 4 | 7 | 120 | 7 | 2.3142 | 2.3142 |
| VEGFA | 4 tree search (mcts) | 7 | 54 | 8 | 1 | 54 | 1 | 2.4006 | 2.3142 |
| VEGFA | 5 model-seeded refinement, repo-internal variant | 1 | 96 | 2 | 4 | 96 | 5 | 2.3811 | 2.3142 |


Cluster statistics (all pairs compared structurally):

| target | method | category | successes_sequences | pairs | compared_structurally | uncomparable | merges | clusters |
|---|---|---|---|---|---|---|---|---|
| IFNAR2 | 2 beam search | mpnn | 557 | 154846 | 154846 | 0 | 3399 | 51 |
| IFNAR2 | 2 beam search | native | 98 | 4753 | 4753 | 0 | 50 | 49 |
| IFNAR2 | 3 steered resampling (fk-steering) | mpnn | 313 | 48828 | 48828 | 0 | 1851 | 28 |
| IFNAR2 | 3 steered resampling (fk-steering) | native | 49 | 1176 | 1176 | 0 | 23 | 26 |
| IFNAR2 | 1 independent sampling | mpnn | 223 | 24753 | 24753 | 0 | 707 | 43 |
| IFNAR2 | 1 independent sampling | native | 25 | 300 | 300 | 0 | 0 | 25 |
| IFNAR2 | 4 tree search (mcts) | mpnn | 207 | 21321 | 21321 | 0 | 556 | 40 |
| IFNAR2 | 4 tree search (mcts) | native | 37 | 666 | 666 | 0 | 2 | 35 |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | mpnn | 102 | 5151 | 5151 | 0 | 254 | 21 |
| IFNAR2 | 5 model-seeded refinement, repo-internal variant | native | 16 | 120 | 120 | 0 | 0 | 16 |
| TrkA | 2 beam search | mpnn | 108 | 5778 | 5778 | 0 | 707 | 13 |
| TrkA | 2 beam search | native | 19 | 171 | 171 | 0 | 29 | 6 |
| TrkA | 3 steered resampling (fk-steering) | mpnn | 74 | 2701 | 2701 | 0 | 419 | 10 |
| TrkA | 3 steered resampling (fk-steering) | native | 18 | 153 | 153 | 0 | 15 | 7 |
| TrkA | 1 independent sampling | mpnn | 207 | 21321 | 21321 | 0 | 1271 | 29 |
| TrkA | 1 independent sampling | native | 13 | 78 | 78 | 0 | 0 | 13 |
| TrkA | 4 tree search (mcts) | mpnn | 55 | 1485 | 1485 | 0 | 137 | 12 |
| TrkA | 4 tree search (mcts) | native | 13 | 78 | 78 | 0 | 0 | 13 |
| TrkA | 5 model-seeded refinement, repo-internal variant | mpnn | 100 | 4950 | 4950 | 0 | 342 | 19 |
| TrkA | 5 model-seeded refinement, repo-internal variant | native | 12 | 66 | 66 | 0 | 2 | 10 |
| VEGFA | 2 beam search | mpnn | 18 | 153 | 153 | 0 | 18 | 8 |
| VEGFA | 2 beam search | native | 10 | 45 | 45 | 0 | 8 | 5 |
| VEGFA | 3 steered resampling (fk-steering) | mpnn | 23 | 253 | 253 | 0 | 67 | 7 |
| VEGFA | 3 steered resampling (fk-steering) | native | 7 | 21 | 21 | 0 | 3 | 4 |
| VEGFA | 1 independent sampling | mpnn | 15 | 105 | 105 | 0 | 17 | 6 |
| VEGFA | 1 independent sampling | native | 4 | 6 | 6 | 0 | 0 | 4 |
| VEGFA | 4 tree search (mcts) | mpnn | 4 | 6 | 6 | 0 | 6 | 1 |
| VEGFA | 4 tree search (mcts) | native | 8 | 28 | 28 | 0 | 0 | 8 |
| VEGFA | 5 model-seeded refinement, repo-internal variant | mpnn | 19 | 171 | 171 | 0 | 34 | 5 |
| VEGFA | 5 model-seeded refinement, repo-internal variant | native | 2 | 1 | 1 | 0 | 0 | 2 |


Unique successes versus cumulative GPU-h, every chunk, per target and category:

<details><summary>curve tables</summary>

| target | category | method | chunk | cum_gpu_h | cum_candidates | cum_success_sequences | unique_successes |
|---|---|---|---|---|---|---|---|
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c00 | 0.2241 | 16 | 40 | 5 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c01 | 0.4252 | 32 | 66 | 11 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c02 | 0.5915 | 48 | 73 | 13 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c03 | 0.8038 | 64 | 106 | 20 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c04 | 1.0012 | 80 | 134 | 26 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c05 | 1.1467 | 96 | 170 | 33 |
| IFNAR2 | mpnn | 1 independent sampling | ir_indep_c06 | 1.3007 | 112 | 223 | 43 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c00 | 0.0856 | 8 | 49 | 4 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c01 | 0.1762 | 16 | 86 | 7 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c02 | 0.2636 | 24 | 125 | 11 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c03 | 0.3808 | 32 | 170 | 16 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c04 | 0.4938 | 40 | 207 | 19 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c05 | 0.5819 | 48 | 239 | 22 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c06 | 0.6782 | 56 | 282 | 26 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c07 | 0.7621 | 64 | 322 | 29 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c08 | 0.8692 | 72 | 349 | 32 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c09 | 0.9723 | 80 | 368 | 34 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c10 | 1.0463 | 88 | 394 | 37 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c11 | 1.1404 | 96 | 425 | 41 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c12 | 1.2194 | 104 | 467 | 44 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c13 | 1.3159 | 112 | 501 | 48 |
| IFNAR2 | mpnn | 2 beam search | ir_beam_c14 | 1.4003 | 120 | 557 | 51 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c00 | 0.1508 | 8 | 33 | 3 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c01 | 0.3251 | 16 | 57 | 7 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c02 | 0.5017 | 24 | 99 | 11 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c03 | 0.6651 | 32 | 137 | 15 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c04 | 0.8085 | 40 | 165 | 17 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c05 | 0.9522 | 48 | 212 | 21 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c06 | 1.0783 | 56 | 261 | 25 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c07 | 1.2203 | 64 | 297 | 27 |
| IFNAR2 | mpnn | 3 steered resampling (fk-steering) | ir_fk_c08 | 1.3914 | 72 | 313 | 28 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c00 | 0.0677 | 3 | 3 | 2 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c01 | 0.1367 | 6 | 17 | 5 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c02 | 0.2036 | 9 | 25 | 6 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c03 | 0.2926 | 12 | 40 | 8 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c04 | 0.3768 | 15 | 63 | 11 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c05 | 0.4498 | 18 | 64 | 12 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c06 | 0.5234 | 21 | 79 | 14 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c07 | 0.5899 | 24 | 88 | 16 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c08 | 0.6673 | 27 | 102 | 19 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c09 | 0.7426 | 30 | 117 | 22 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c10 | 0.8221 | 33 | 130 | 25 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c11 | 0.8967 | 36 | 138 | 26 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c12 | 0.9559 | 39 | 148 | 28 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c13 | 1.0277 | 42 | 152 | 29 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c14 | 1.0956 | 45 | 167 | 31 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c15 | 1.1867 | 48 | 182 | 34 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c16 | 1.2747 | 51 | 192 | 37 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c17 | 1.3481 | 54 | 193 | 37 |
| IFNAR2 | mpnn | 4 tree search (mcts) | ir_mcts_c18 | 1.4251 | 57 | 207 | 40 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c00 | 0.1006 | 6 | 9 | 2 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c01 | 0.2581 | 12 | 23 | 4 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c02 | 0.3947 | 18 | 40 | 7 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c03 | 0.64 | 24 | 47 | 9 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c04 | 0.8158 | 30 | 54 | 10 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c05 | 0.9568 | 36 | 69 | 12 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c06 | 1.1138 | 42 | 85 | 15 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c07 | 1.2332 | 48 | 93 | 18 |
| IFNAR2 | mpnn | 5 model-seeded refinement, repo-internal variant | ir_refine_c08 | 1.3874 | 54 | 102 | 21 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c00 | 0.2241 | 16 | 4 | 4 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c01 | 0.4252 | 32 | 8 | 8 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c02 | 0.5915 | 48 | 8 | 8 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c03 | 0.8038 | 64 | 11 | 11 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c04 | 1.0012 | 80 | 16 | 16 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c05 | 1.1467 | 96 | 19 | 19 |
| IFNAR2 | native | 1 independent sampling | ir_indep_c06 | 1.3007 | 112 | 25 | 25 |
| IFNAR2 | native | 2 beam search | ir_beam_c00 | 0.0856 | 8 | 6 | 3 |
| IFNAR2 | native | 2 beam search | ir_beam_c01 | 0.1762 | 16 | 14 | 7 |
| IFNAR2 | native | 2 beam search | ir_beam_c02 | 0.2636 | 24 | 22 | 11 |
| IFNAR2 | native | 2 beam search | ir_beam_c03 | 0.3808 | 32 | 27 | 14 |
| IFNAR2 | native | 2 beam search | ir_beam_c04 | 0.4938 | 40 | 33 | 17 |
| IFNAR2 | native | 2 beam search | ir_beam_c05 | 0.5819 | 48 | 39 | 20 |
| IFNAR2 | native | 2 beam search | ir_beam_c06 | 0.6782 | 56 | 47 | 24 |
| IFNAR2 | native | 2 beam search | ir_beam_c07 | 0.7621 | 64 | 53 | 27 |
| IFNAR2 | native | 2 beam search | ir_beam_c08 | 0.8692 | 72 | 59 | 30 |
| IFNAR2 | native | 2 beam search | ir_beam_c09 | 0.9723 | 80 | 63 | 32 |
| IFNAR2 | native | 2 beam search | ir_beam_c10 | 1.0463 | 88 | 68 | 35 |
| IFNAR2 | native | 2 beam search | ir_beam_c11 | 1.1404 | 96 | 76 | 39 |
| IFNAR2 | native | 2 beam search | ir_beam_c12 | 1.2194 | 104 | 82 | 41 |
| IFNAR2 | native | 2 beam search | ir_beam_c13 | 1.3159 | 112 | 90 | 45 |
| IFNAR2 | native | 2 beam search | ir_beam_c14 | 1.4003 | 120 | 98 | 49 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c00 | 0.1508 | 8 | 6 | 3 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c01 | 0.3251 | 16 | 14 | 7 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c02 | 0.5017 | 24 | 19 | 10 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c03 | 0.6651 | 32 | 25 | 13 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c04 | 0.8085 | 40 | 29 | 15 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c05 | 0.9522 | 48 | 34 | 18 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c06 | 1.0783 | 56 | 40 | 21 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c07 | 1.2203 | 64 | 46 | 24 |
| IFNAR2 | native | 3 steered resampling (fk-steering) | ir_fk_c08 | 1.3914 | 72 | 49 | 26 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c00 | 0.0677 | 3 | 1 | 1 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c01 | 0.1367 | 6 | 4 | 4 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c02 | 0.2036 | 9 | 5 | 5 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c03 | 0.2926 | 12 | 8 | 8 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c04 | 0.3768 | 15 | 11 | 11 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c05 | 0.4498 | 18 | 11 | 11 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c06 | 0.5234 | 21 | 14 | 14 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c07 | 0.5899 | 24 | 16 | 16 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c08 | 0.6673 | 27 | 18 | 18 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c09 | 0.7426 | 30 | 21 | 21 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c10 | 0.8221 | 33 | 23 | 23 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c11 | 0.8967 | 36 | 24 | 24 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c12 | 0.9559 | 39 | 26 | 25 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c13 | 1.0277 | 42 | 27 | 26 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c14 | 1.0956 | 45 | 30 | 28 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c15 | 1.1867 | 48 | 32 | 30 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c16 | 1.2747 | 51 | 35 | 33 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c17 | 1.3481 | 54 | 35 | 33 |
| IFNAR2 | native | 4 tree search (mcts) | ir_mcts_c18 | 1.4251 | 57 | 37 | 35 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c00 | 0.1006 | 6 | 1 | 1 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c01 | 0.2581 | 12 | 2 | 2 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c02 | 0.3947 | 18 | 4 | 4 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c03 | 0.64 | 24 | 7 | 7 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c04 | 0.8158 | 30 | 9 | 9 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c05 | 0.9568 | 36 | 11 | 11 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c06 | 1.1138 | 42 | 13 | 13 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c07 | 1.2332 | 48 | 15 | 15 |
| IFNAR2 | native | 5 model-seeded refinement, repo-internal variant | ir_refine_c08 | 1.3874 | 54 | 16 | 16 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c00 | 0.0728 | 16 | 25 | 5 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c01 | 0.1432 | 32 | 36 | 7 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c02 | 0.2151 | 48 | 50 | 8 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c03 | 0.2895 | 64 | 82 | 12 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c04 | 0.3731 | 80 | 91 | 14 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c05 | 0.442 | 96 | 96 | 16 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c06 | 0.5085 | 112 | 104 | 17 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c07 | 0.5767 | 128 | 122 | 20 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c08 | 0.6517 | 144 | 127 | 21 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c09 | 0.7298 | 160 | 135 | 22 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c10 | 0.7972 | 176 | 166 | 22 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c11 | 0.8721 | 192 | 189 | 26 |
| TrkA | mpnn | 1 independent sampling | tr_indep_c12 | 0.9396 | 208 | 207 | 29 |
| TrkA | mpnn | 2 beam search | tr_beam_c00 | 0.2674 | 12 | 13 | 3 |
| TrkA | mpnn | 2 beam search | tr_beam_c01 | 0.5084 | 24 | 45 | 7 |
| TrkA | mpnn | 2 beam search | tr_beam_c02 | 0.7153 | 36 | 76 | 9 |
| TrkA | mpnn | 2 beam search | tr_beam_c03 | 0.9362 | 48 | 108 | 13 |
| TrkA | mpnn | 3 steered resampling (fk-steering) | tr_fk_c00 | 0.2366 | 12 | 13 | 2 |
| TrkA | mpnn | 3 steered resampling (fk-steering) | tr_fk_c01 | 0.433 | 24 | 34 | 5 |
| TrkA | mpnn | 3 steered resampling (fk-steering) | tr_fk_c02 | 0.5941 | 36 | 55 | 7 |
| TrkA | mpnn | 3 steered resampling (fk-steering) | tr_fk_c03 | 0.7767 | 48 | 74 | 10 |
| TrkA | mpnn | 4 tree search (mcts) | tr_mcts_c00 | 0.2095 | 4 | 6 | 2 |
| TrkA | mpnn | 4 tree search (mcts) | tr_mcts_c01 | 0.3748 | 8 | 17 | 4 |
| TrkA | mpnn | 4 tree search (mcts) | tr_mcts_c02 | 0.5007 | 12 | 32 | 6 |
| TrkA | mpnn | 4 tree search (mcts) | tr_mcts_c03 | 0.6441 | 16 | 48 | 10 |
| TrkA | mpnn | 4 tree search (mcts) | tr_mcts_c04 | 0.8401 | 20 | 55 | 12 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c00 | 0.0688 | 6 | 14 | 3 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c01 | 0.1383 | 12 | 14 | 3 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c02 | 0.2095 | 18 | 21 | 6 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c03 | 0.2792 | 24 | 37 | 7 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c04 | 0.3757 | 30 | 42 | 8 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c05 | 0.4404 | 36 | 51 | 10 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c06 | 0.5052 | 42 | 51 | 10 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c07 | 0.5735 | 48 | 63 | 12 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c08 | 0.65 | 54 | 64 | 13 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c09 | 0.7264 | 60 | 72 | 14 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c10 | 0.7921 | 66 | 90 | 17 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c11 | 0.8671 | 72 | 96 | 19 |
| TrkA | mpnn | 5 model-seeded refinement, repo-internal variant | tr_refine_c12 | 0.9328 | 78 | 100 | 19 |
| TrkA | native | 1 independent sampling | tr_indep_c00 | 0.0728 | 16 | 0 | 0 |
| TrkA | native | 1 independent sampling | tr_indep_c01 | 0.1432 | 32 | 0 | 0 |
| TrkA | native | 1 independent sampling | tr_indep_c02 | 0.2151 | 48 | 1 | 1 |
| TrkA | native | 1 independent sampling | tr_indep_c03 | 0.2895 | 64 | 3 | 3 |
| TrkA | native | 1 independent sampling | tr_indep_c04 | 0.3731 | 80 | 4 | 4 |
| TrkA | native | 1 independent sampling | tr_indep_c05 | 0.442 | 96 | 5 | 5 |
| TrkA | native | 1 independent sampling | tr_indep_c06 | 0.5085 | 112 | 5 | 5 |
| TrkA | native | 1 independent sampling | tr_indep_c07 | 0.5767 | 128 | 6 | 6 |
| TrkA | native | 1 independent sampling | tr_indep_c08 | 0.6517 | 144 | 8 | 8 |
| TrkA | native | 1 independent sampling | tr_indep_c09 | 0.7298 | 160 | 9 | 9 |
| TrkA | native | 1 independent sampling | tr_indep_c10 | 0.7972 | 176 | 9 | 9 |
| TrkA | native | 1 independent sampling | tr_indep_c11 | 0.8721 | 192 | 11 | 11 |
| TrkA | native | 1 independent sampling | tr_indep_c12 | 0.9396 | 208 | 13 | 13 |
| TrkA | native | 2 beam search | tr_beam_c00 | 0.2674 | 12 | 0 | 0 |
| TrkA | native | 2 beam search | tr_beam_c01 | 0.5084 | 24 | 6 | 1 |
| TrkA | native | 2 beam search | tr_beam_c02 | 0.7153 | 36 | 12 | 2 |
| TrkA | native | 2 beam search | tr_beam_c03 | 0.9362 | 48 | 19 | 6 |
| TrkA | native | 3 steered resampling (fk-steering) | tr_fk_c00 | 0.2366 | 12 | 4 | 2 |
| TrkA | native | 3 steered resampling (fk-steering) | tr_fk_c01 | 0.433 | 24 | 10 | 4 |
| TrkA | native | 3 steered resampling (fk-steering) | tr_fk_c02 | 0.5941 | 36 | 15 | 5 |
| TrkA | native | 3 steered resampling (fk-steering) | tr_fk_c03 | 0.7767 | 48 | 18 | 7 |
| TrkA | native | 4 tree search (mcts) | tr_mcts_c00 | 0.2095 | 4 | 3 | 3 |
| TrkA | native | 4 tree search (mcts) | tr_mcts_c01 | 0.3748 | 8 | 6 | 6 |
| TrkA | native | 4 tree search (mcts) | tr_mcts_c02 | 0.5007 | 12 | 8 | 8 |
| TrkA | native | 4 tree search (mcts) | tr_mcts_c03 | 0.6441 | 16 | 11 | 11 |
| TrkA | native | 4 tree search (mcts) | tr_mcts_c04 | 0.8401 | 20 | 13 | 13 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c00 | 0.0688 | 6 | 1 | 1 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c01 | 0.1383 | 12 | 2 | 2 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c02 | 0.2095 | 18 | 3 | 2 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c03 | 0.2792 | 24 | 5 | 3 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c04 | 0.3757 | 30 | 6 | 4 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c05 | 0.4404 | 36 | 7 | 5 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c06 | 0.5052 | 42 | 7 | 5 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c07 | 0.5735 | 48 | 9 | 7 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c08 | 0.65 | 54 | 9 | 7 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c09 | 0.7264 | 60 | 10 | 8 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c10 | 0.7921 | 66 | 12 | 10 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c11 | 0.8671 | 72 | 12 | 10 |
| TrkA | native | 5 model-seeded refinement, repo-internal variant | tr_refine_c12 | 0.9328 | 78 | 12 | 10 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c00 | 0.0982 | 16 | 2 | 2 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c01 | 0.198 | 32 | 6 | 4 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c02 | 0.3004 | 48 | 6 | 4 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c03 | 0.4179 | 64 | 6 | 4 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c04 | 0.5202 | 80 | 6 | 4 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c05 | 0.6417 | 96 | 6 | 4 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c06 | 0.7415 | 112 | 9 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c07 | 0.8726 | 128 | 9 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c08 | 0.9895 | 144 | 9 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c09 | 1.1076 | 160 | 11 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c10 | 1.2439 | 176 | 11 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c11 | 1.3399 | 192 | 11 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c12 | 1.4416 | 208 | 12 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c13 | 1.5416 | 224 | 12 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c14 | 1.6481 | 240 | 12 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c15 | 1.7653 | 256 | 12 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c16 | 1.8729 | 272 | 12 | 5 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c17 | 1.9907 | 288 | 15 | 6 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c18 | 2.0904 | 304 | 15 | 6 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c19 | 2.2223 | 320 | 15 | 6 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c20 | 2.3285 | 336 | 15 | 6 |
| VEGFA | mpnn | 1 independent sampling | vg_indep_c21 | 2.4414 | 352 | 15 | 6 |
| VEGFA | mpnn | 2 beam search | vg_beam_c00 | 0.2 | 8 | 3 | 1 |
| VEGFA | mpnn | 2 beam search | vg_beam_c01 | 0.3385 | 16 | 3 | 1 |
| VEGFA | mpnn | 2 beam search | vg_beam_c02 | 0.4859 | 24 | 3 | 1 |
| VEGFA | mpnn | 2 beam search | vg_beam_c03 | 0.6647 | 32 | 3 | 1 |
| VEGFA | mpnn | 2 beam search | vg_beam_c04 | 0.8143 | 40 | 4 | 2 |
| VEGFA | mpnn | 2 beam search | vg_beam_c05 | 0.9769 | 48 | 5 | 3 |
| VEGFA | mpnn | 2 beam search | vg_beam_c06 | 1.1114 | 56 | 5 | 3 |
| VEGFA | mpnn | 2 beam search | vg_beam_c07 | 1.3056 | 64 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c08 | 1.4549 | 72 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c09 | 1.6377 | 80 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c10 | 1.7981 | 88 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c11 | 1.9267 | 96 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c12 | 2.0742 | 104 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c13 | 2.2142 | 112 | 8 | 5 |
| VEGFA | mpnn | 2 beam search | vg_beam_c14 | 2.3699 | 120 | 18 | 8 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c00 | 0.1588 | 8 | 1 | 1 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c01 | 0.3033 | 16 | 1 | 1 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c02 | 0.4684 | 24 | 3 | 3 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c03 | 0.641 | 32 | 3 | 3 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c04 | 0.8008 | 40 | 3 | 3 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c05 | 0.9592 | 48 | 3 | 3 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c06 | 1.0873 | 56 | 7 | 4 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c07 | 1.278 | 64 | 7 | 4 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c08 | 1.4275 | 72 | 7 | 4 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c09 | 1.5921 | 80 | 7 | 4 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c10 | 1.7547 | 88 | 7 | 4 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c11 | 1.88 | 96 | 8 | 5 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c12 | 2.0179 | 104 | 23 | 7 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c13 | 2.158 | 112 | 23 | 7 |
| VEGFA | mpnn | 3 steered resampling (fk-steering) | vg_fk_c14 | 2.3138 | 120 | 23 | 7 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c00 | 0.1189 | 3 | 0 | 0 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c01 | 0.2297 | 6 | 0 | 0 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c02 | 0.3593 | 9 | 0 | 0 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c03 | 0.4906 | 12 | 0 | 0 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c04 | 0.6193 | 15 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c05 | 0.7333 | 18 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c06 | 0.8331 | 21 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c07 | 0.9573 | 24 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c08 | 1.0635 | 27 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c09 | 1.1785 | 30 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c10 | 1.3076 | 33 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c11 | 1.4324 | 36 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c12 | 1.5823 | 39 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c13 | 1.699 | 42 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c14 | 1.8378 | 45 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c15 | 1.9871 | 48 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c16 | 2.1295 | 51 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c17 | 2.2773 | 54 | 4 | 1 |
| VEGFA | mpnn | 4 tree search (mcts) | vg_mcts_c18 | 2.4002 | 57 | 4 | 1 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c00 | 0.1191 | 6 | 0 | 0 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c01 | 0.238 | 12 | 0 | 0 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c02 | 0.3668 | 18 | 6 | 1 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c03 | 0.5163 | 24 | 6 | 1 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c04 | 0.6365 | 30 | 6 | 1 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c05 | 0.788 | 36 | 10 | 2 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c06 | 0.911 | 42 | 11 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c07 | 1.1166 | 48 | 11 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c08 | 1.2599 | 54 | 11 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c09 | 1.41 | 60 | 11 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c10 | 1.6193 | 66 | 11 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c11 | 1.7316 | 72 | 15 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c12 | 1.8524 | 78 | 15 | 3 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c13 | 1.9734 | 84 | 18 | 4 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c14 | 2.1044 | 90 | 18 | 4 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c15 | 2.2549 | 96 | 18 | 4 |
| VEGFA | mpnn | 5 model-seeded refinement, repo-internal variant | vg_refine_c16 | 2.3788 | 102 | 19 | 5 |
| VEGFA | native | 1 independent sampling | vg_indep_c00 | 0.0982 | 16 | 0 | 0 |
| VEGFA | native | 1 independent sampling | vg_indep_c01 | 0.198 | 32 | 0 | 0 |
| VEGFA | native | 1 independent sampling | vg_indep_c02 | 0.3004 | 48 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c03 | 0.4179 | 64 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c04 | 0.5202 | 80 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c05 | 0.6417 | 96 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c06 | 0.7415 | 112 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c07 | 0.8726 | 128 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c08 | 0.9895 | 144 | 1 | 1 |
| VEGFA | native | 1 independent sampling | vg_indep_c09 | 1.1076 | 160 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c10 | 1.2439 | 176 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c11 | 1.3399 | 192 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c12 | 1.4416 | 208 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c13 | 1.5416 | 224 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c14 | 1.6481 | 240 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c15 | 1.7653 | 256 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c16 | 1.8729 | 272 | 2 | 2 |
| VEGFA | native | 1 independent sampling | vg_indep_c17 | 1.9907 | 288 | 3 | 3 |
| VEGFA | native | 1 independent sampling | vg_indep_c18 | 2.0904 | 304 | 4 | 4 |
| VEGFA | native | 1 independent sampling | vg_indep_c19 | 2.2223 | 320 | 4 | 4 |
| VEGFA | native | 1 independent sampling | vg_indep_c20 | 2.3285 | 336 | 4 | 4 |
| VEGFA | native | 1 independent sampling | vg_indep_c21 | 2.4414 | 352 | 4 | 4 |
| VEGFA | native | 2 beam search | vg_beam_c00 | 0.2 | 8 | 0 | 0 |
| VEGFA | native | 2 beam search | vg_beam_c01 | 0.3385 | 16 | 0 | 0 |
| VEGFA | native | 2 beam search | vg_beam_c02 | 0.4859 | 24 | 0 | 0 |
| VEGFA | native | 2 beam search | vg_beam_c03 | 0.6647 | 32 | 2 | 1 |
| VEGFA | native | 2 beam search | vg_beam_c04 | 0.8143 | 40 | 5 | 2 |
| VEGFA | native | 2 beam search | vg_beam_c05 | 0.9769 | 48 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c06 | 1.1114 | 56 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c07 | 1.3056 | 64 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c08 | 1.4549 | 72 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c09 | 1.6377 | 80 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c10 | 1.7981 | 88 | 6 | 3 |
| VEGFA | native | 2 beam search | vg_beam_c11 | 1.9267 | 96 | 8 | 4 |
| VEGFA | native | 2 beam search | vg_beam_c12 | 2.0742 | 104 | 8 | 4 |
| VEGFA | native | 2 beam search | vg_beam_c13 | 2.2142 | 112 | 8 | 4 |
| VEGFA | native | 2 beam search | vg_beam_c14 | 2.3699 | 120 | 10 | 5 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c00 | 0.1588 | 8 | 2 | 1 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c01 | 0.3033 | 16 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c02 | 0.4684 | 24 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c03 | 0.641 | 32 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c04 | 0.8008 | 40 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c05 | 0.9592 | 48 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c06 | 1.0873 | 56 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c07 | 1.278 | 64 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c08 | 1.4275 | 72 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c09 | 1.5921 | 80 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c10 | 1.7547 | 88 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c11 | 1.88 | 96 | 4 | 2 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c12 | 2.0179 | 104 | 5 | 3 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c13 | 2.158 | 112 | 5 | 3 |
| VEGFA | native | 3 steered resampling (fk-steering) | vg_fk_c14 | 2.3138 | 120 | 7 | 4 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c00 | 0.1189 | 3 | 1 | 1 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c01 | 0.2297 | 6 | 1 | 1 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c02 | 0.3593 | 9 | 1 | 1 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c03 | 0.4906 | 12 | 1 | 1 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c04 | 0.6193 | 15 | 2 | 2 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c05 | 0.7333 | 18 | 2 | 2 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c06 | 0.8331 | 21 | 2 | 2 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c07 | 0.9573 | 24 | 3 | 3 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c08 | 1.0635 | 27 | 4 | 4 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c09 | 1.1785 | 30 | 6 | 6 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c10 | 1.3076 | 33 | 6 | 6 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c11 | 1.4324 | 36 | 6 | 6 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c12 | 1.5823 | 39 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c13 | 1.699 | 42 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c14 | 1.8378 | 45 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c15 | 1.9871 | 48 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c16 | 2.1295 | 51 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c17 | 2.2773 | 54 | 7 | 7 |
| VEGFA | native | 4 tree search (mcts) | vg_mcts_c18 | 2.4002 | 57 | 8 | 8 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c00 | 0.1191 | 6 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c01 | 0.238 | 12 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c02 | 0.3668 | 18 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c03 | 0.5163 | 24 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c04 | 0.6365 | 30 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c05 | 0.788 | 36 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c06 | 0.911 | 42 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c07 | 1.1166 | 48 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c08 | 1.2599 | 54 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c09 | 1.41 | 60 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c10 | 1.6193 | 66 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c11 | 1.7316 | 72 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c12 | 1.8524 | 78 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c13 | 1.9734 | 84 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c14 | 2.1044 | 90 | 0 | 0 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c15 | 2.2549 | 96 | 1 | 1 |
| VEGFA | native | 5 model-seeded refinement, repo-internal variant | vg_refine_c16 | 2.3788 | 102 | 2 | 2 |


</details>

## 8. Measured timing and memory (device H200, precision fp32 with TF32 allowed; all measured)

- **Generation, reward off** (repo timer `generation_time`, median per chunk, includes the repo's model setup in the process): TrkA 1.71 s/sample, IFNAR2 3.03, VEGFA 3.04 (independent sampling, R=16 per chunk). Command: `tools/timing_summary.py`.
- **In-loop reward** (AF2, 5-model average): spacing between consecutive reward log lines at an already-compiled binder length, median **0.41 s** TrkA, 0.57-0.68 s IFNAR2, 0.90 s VEGFA. The reward-on independent probe, where all 4 samples had different lengths, showed spacings of 17.3-17.6 s; that spacing also contains generating the next sample, so I do not attribute it all to recompilation (observed: the spacing; not observed: its split).
- **Folding (evaluation refold):** one AF2 fold 0.28-0.53 s at an already-compiled length; the first fold of a new length follows a ~23-24 s gap (file mtimes of folded PDBs, calibration jobs); evaluation stage median 10-29 s per candidate over whole chunks (`results/timing_summary.csv`).
- **Peak GPU memory** (nvidia-smi `memory.used` per stage, `results/stage_stats.txt`): generation reward-free 8,650 MiB; generation with in-loop reward up to 21,890 MiB (VEGFA beam/fk); evaluation 6,185-6,281 MiB. Mean GPU utilisation inside stages was 6-75% (sequential and partly CPU-bound), so "GPU-h held" is not "GPU-h busy".
- **Process start-up:** each `complexa` process costs ~27-40 s beyond the repo timer on a warm node; one cold node cost ~350 s at first generate (job 11248273).
- **Inherited sizing was misleading:** the inherited 0.0201 GPU-h per candidate is dominated by one recompile per distinct binder length; with pinned lengths independent sampling cost 3385 s / 208 = 16.3 s per candidate (0.0045 GPU-h).

## 9. What the two-chain target (VEGFA) required

- The **generated** VEGFA complex has chains A (94), B (94) and binder **C**; the **AF2-refolded** complex has the two target chains merged into **A** (188) and the binder as **B**. The same binder is a different letter in the two files, so any hardcoded letter picks a target chain in one of them (the S10 failure). The repo's `get_binder_chain_from_complex` uses "last chain alphabetically"; my clustering matches the binder by designed sequence and raised no error on any of the 2,356 successful structures.
- A two-chain test (`cal_vegfa`, job 11249237, exit 0) ran before the rest of VEGFA's budget was committed: 4 candidates, all stages exit 0.
- Target residues double (188 vs 101), peak memory with reward rose to 21,890 MiB and per-chunk time roughly doubled relative to TrkA.
- A silent-wrong-answer check: unique successes were never allowed to equal the file count; e.g. VEGFA mcts ProteinMPNN: 4 successful sequences, 6 of 6 pairs merged, 1 cluster.

## 10. Does the best strategy depend on difficulty, and on what evidence

Evidence base: three targets, one run per method-target, chunk-level seeds, structural clusters at TM >= 0.5. Chunk-bootstrap (95%, `results/bootstrap_rates.txt`) gives successful candidates per GPU-h; it reflects chunk-to-chunk variation inside one run only and is optimistic.

- **TrkA (easy):** independent sampling led in the ProteinMPNN category at the common point (22 clusters vs refinement 14, fk 10, mcts 10, beam 9; independent 54 [42-69] successful candidates per GPU-h vs beam 33 [25-42]); the lead held at every merge threshold 0.4-0.8. Native category: mcts 11, independent 9, refinement 8, fk 7, beam 2 at 0.5, but at TM >= 0.6 the top five are within 6-11; no method can be called best there.
- **IFNAR2 (medium):** beam search led the native category (41 vs mcts 33, independent 25, fk 24, refinement 15 at the common point; 70 [61-79] vs 19 [12-26] successful candidates per GPU-h) at every threshold. In the ProteinMPNN category beam (44) and independent (43) are level and swap places across thresholds (47 vs 46 at 0.7); mcts 37, fk 27, refinement 18.
- **VEGFA (hard):** counts are small (at most 8 clusters in any cell) and all intervals overlap; the rankings move with the threshold. Two readings I can support: every method found some successes (refinement found only 2 native candidates, 1 cluster at the common point), and mcts found essentially none in the ProteinMPNN category (1 cluster). I cannot say which method is best on VEGFA.
- **Conclusion:** the best-performing strategy does depend on target in this run (independent sampling on TrkA, beam search on IFNAR2, undetermined on VEGFA), but with three targets and one run each this is a pattern in three cells, not an established law: no repeat, no seed-to-seed variance, no p-values, tier labels are the operator's, and lengths differ systematically by target. Category 5 (repo-internal variant) was competitive on TrkA ProteinMPNN and weakest on IFNAR2. The cross-family comparison against BindCraft, BoltzDesign1 and AlphaDesign is **outstanding**.

## 11. Setup choices not specified in the brief

Pinned binder length per chunk and shared length lists; chunk loop with a budget guard and walltime cap of 1.25x allowance; keep only final search samples; skip the repo `filter` stage; clustering method and threshold; `reward_model=null` for categories 1 and 5; monomer/ESM metrics off; package pins (section 2); precompiled bytecode; `.env` from the repo template with paths on `/scratch/cao.jiahe/hw6run`; `complexa init uv`; job layout `chunks/<job>/<chunk>`; telemetry sampler with child-killing cleanup (no orphan billing observed); `XLA_PYTHON_CLIENT_PREALLOCATE=false`; the connector's `submit` falls back to the config's `gpu:h200:1` when no gres is given, so CPU jobs were submitted with `--gres gpu:0` (verified: ReqTRES has no gres).

## 12. Incidents, with command and exit code (R3, R4)

- Env build job 11243278: installer exit 0, import check exit 1 (haiku/jax; observed traceback). Job 11243594: exit 1 (atomworks `ImportError`). Job 11244975: exit 0.
- I imported a torch-pulling package on the login node: killed, rc=137. No harm; all later probing ran in CPU jobs.
- Smoke job 11246658: exit 1 after 15 s, `complexa generate` refused to run without `env.sh`. Fixed by `complexa init uv` (job 11247028 exit 0) and sourcing `env.sh`.
- Smoke job 11247092: **cancelled by me** after 584 s at 0% GPU. Observed (strace): Python creating missing `.pyc` over NFS (`ENOENT` then `O_CREAT|O_EXCL`). Not observed: why only this run was affected on a cold node. Fix: precompile (job 11247460 exit 0).
- `complexa validate` called with Hydra overrides: exit 2 (my misuse; not pursued).
- `srun --overlap` first showed the whole node's process table (other users); not used or recorded, logged in `external_reads.log`.
- PDB fetch of 1,627 files in one stream dropped (ssh rc=255); batched to 150 files with retry (exit 0). One job listing returned empty transiently (vg_mcts); fetch tool now retries.
- The connector printed "accepted but unschedulable: QOSMaxJobsPerUserLimit" for queued jobs; this cleared as running jobs finished (observed on 8 jobs). Jobs also waited hours for free H200s.
- zsh does not word-split `$ALL`: two tool runs received one argument and failed ("no rows loaded", exit 1); re-run with arrays, exit 0.

## 13. Unverified claims

- No cross-family comparison was made; BindCraft, BoltzDesign1 and AlphaDesign remain outstanding (deferred for budget).
- No result number from the repo README's paper was used or checked.
- Whether the five `uv pip check` incompatibilities or the `dm-haiku` / `atomworks` pins change any output: not tested.
- Whether TF32 matmuls (vs strict fp32) or the Hugging Face checkpoints change results: not tested; the HF source was not used.
- Run-to-run reproducibility: no repeat of any job; no seed-to-seed variance estimated; GPU nondeterminism not assessed.
- Clustering at TM >= 0.5 is my choice; sensitivity 0.4-0.8 is in `results/sensitivity.txt`; no external structural-clustering tool (Foldseek, TM-align) was used to cross-check.
- Quota: no real quota figure was obtained (`quota` not permitted); only an 8 GiB write test succeeded.
- The cost of cold-node start-up and queue waits is not in the ledger beyond what the jobs held; I cannot say what caused the 1-hour-plus queue waits (shared cluster load is a hypothesis, unverified).
- Under-spend rows: allowance not fully used for several pairs; the curves are compared at common points, not at equal totals.
- Sequence-level success was counted from the repo's `*_all` per-sequence lists; I did not independently re-fold any structure outside the repo pipeline.

## Appendix A. Per-candidate evaluation numbers

One row per candidate per category. For ProteinMPNN the row shows one sequence on which all three numbers were measured together: the passing sequence with the lowest ipAE if any, otherwise the lowest ipAE. `candidate_id` is the on-disk directory stem (`inference/...<chunk>/<candidate_id>/`) and not a positional index. All 14,112 sequence rows: `results/seq_rows.csv`.

<details><summary>TrkA</summary>

#### TrkA (easy) - 1 independent sampling - native (self) sequence  (208 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_single_orig0 | tr_indep_c00 | 67 | 1 | 0 | 0 | 10.354 | 0.884 | 0.324 | False |
| job_0_n_168_id_10_single_orig10 | tr_indep_c00 | 67 | 1 | 0 | 0 | 17.856 | 0.755 | 0.348 | False |
| job_0_n_168_id_11_single_orig11 | tr_indep_c00 | 67 | 1 | 0 | 0 | 7.254 | 0.828 | 1.296 | False |
| job_0_n_168_id_12_single_orig12 | tr_indep_c00 | 67 | 1 | 0 | 0 | 23.002 | 0.843 | 0.356 | False |
| job_0_n_168_id_13_single_orig13 | tr_indep_c00 | 67 | 1 | 0 | 0 | 22.785 | 0.787 | 0.905 | False |
| job_0_n_168_id_14_single_orig14 | tr_indep_c00 | 67 | 1 | 0 | 0 | 10.106 | 0.829 | 0.482 | False |
| job_0_n_168_id_15_single_orig15 | tr_indep_c00 | 67 | 1 | 0 | 0 | 19.964 | 0.828 | 0.648 | False |
| job_0_n_168_id_1_single_orig1 | tr_indep_c00 | 67 | 1 | 0 | 0 | 6.727 | 0.841 | 0.737 | False |
| job_0_n_168_id_2_single_orig2 | tr_indep_c00 | 67 | 1 | 0 | 0 | 23.250 | 0.673 | 0.530 | False |
| job_0_n_168_id_3_single_orig3 | tr_indep_c00 | 67 | 1 | 0 | 0 | 18.445 | 0.786 | 0.260 | False |
| job_0_n_168_id_4_single_orig4 | tr_indep_c00 | 67 | 1 | 0 | 0 | 23.839 | 0.697 | 1.282 | False |
| job_0_n_168_id_5_single_orig5 | tr_indep_c00 | 67 | 1 | 0 | 0 | 20.274 | 0.540 | 1.191 | False |
| job_0_n_168_id_6_single_orig6 | tr_indep_c00 | 67 | 1 | 0 | 0 | 9.114 | 0.792 | 0.501 | False |
| job_0_n_168_id_7_single_orig7 | tr_indep_c00 | 67 | 1 | 0 | 0 | 18.135 | 0.697 | 0.691 | False |
| job_0_n_168_id_8_single_orig8 | tr_indep_c00 | 67 | 1 | 0 | 0 | 13.764 | 0.840 | 0.510 | False |
| job_0_n_168_id_9_single_orig9 | tr_indep_c00 | 67 | 1 | 0 | 0 | 18.011 | 0.773 | 0.562 | False |
| job_0_n_171_id_0_single_orig0 | tr_indep_c01 | 70 | 1 | 0 | 0 | 18.724 | 0.657 | 1.632 | False |
| job_0_n_171_id_10_single_orig10 | tr_indep_c01 | 70 | 1 | 0 | 0 | 14.167 | 0.830 | 0.346 | False |
| job_0_n_171_id_11_single_orig11 | tr_indep_c01 | 70 | 1 | 0 | 0 | 20.801 | 0.765 | 0.786 | False |
| job_0_n_171_id_12_single_orig12 | tr_indep_c01 | 70 | 1 | 0 | 0 | 14.818 | 0.744 | 1.119 | False |
| job_0_n_171_id_13_single_orig13 | tr_indep_c01 | 70 | 1 | 0 | 0 | 19.592 | 0.715 | 0.614 | False |
| job_0_n_171_id_14_single_orig14 | tr_indep_c01 | 70 | 1 | 0 | 0 | 7.409 | 0.845 | 0.532 | False |
| job_0_n_171_id_15_single_orig15 | tr_indep_c01 | 70 | 1 | 0 | 0 | 7.843 | 0.848 | 0.769 | False |
| job_0_n_171_id_1_single_orig1 | tr_indep_c01 | 70 | 1 | 0 | 0 | 10.137 | 0.838 | 0.415 | False |
| job_0_n_171_id_2_single_orig2 | tr_indep_c01 | 70 | 1 | 0 | 0 | 13.702 | 0.794 | 3.877 | False |
| job_0_n_171_id_3_single_orig3 | tr_indep_c01 | 70 | 1 | 0 | 0 | 26.133 | 0.758 | 1.173 | False |
| job_0_n_171_id_4_single_orig4 | tr_indep_c01 | 70 | 1 | 0 | 0 | 16.926 | 0.749 | 1.178 | False |
| job_0_n_171_id_5_single_orig5 | tr_indep_c01 | 70 | 1 | 0 | 0 | 18.011 | 0.720 | 0.498 | False |
| job_0_n_171_id_6_single_orig6 | tr_indep_c01 | 70 | 1 | 0 | 0 | 16.988 | 0.467 | 6.319 | False |
| job_0_n_171_id_7_single_orig7 | tr_indep_c01 | 70 | 1 | 0 | 0 | 7.719 | 0.868 | 0.548 | False |
| job_0_n_171_id_8_single_orig8 | tr_indep_c01 | 70 | 1 | 0 | 0 | 17.732 | 0.702 | 0.413 | False |
| job_0_n_171_id_9_single_orig9 | tr_indep_c01 | 70 | 1 | 0 | 0 | 18.693 | 0.811 | 0.582 | False |
| job_0_n_180_id_0_single_orig0 | tr_indep_c02 | 79 | 1 | 0 | 0 | 18.042 | 0.842 | 0.371 | False |
| job_0_n_180_id_10_single_orig10 | tr_indep_c02 | 79 | 1 | 0 | 0 | 13.702 | 0.853 | 0.305 | False |
| job_0_n_180_id_11_single_orig11 | tr_indep_c02 | 79 | 1 | 0 | 0 | 25.668 | 0.773 | 1.199 | False |
| job_0_n_180_id_12_single_orig12 | tr_indep_c02 | 79 | 1 | 0 | 0 | 22.196 | 0.763 | 0.448 | False |
| job_0_n_180_id_13_single_orig13 | tr_indep_c02 | 79 | 1 | 0 | 0 | 19.902 | 0.673 | 1.808 | False |
| job_0_n_180_id_14_single_orig14 | tr_indep_c02 | 79 | 1 | 0 | 0 | 6.975 | 0.865 | 0.697 | False |
| job_0_n_180_id_15_single_orig15 | tr_indep_c02 | 79 | 1 | 0 | 0 | 24.211 | 0.855 | 0.408 | False |
| job_0_n_180_id_1_single_orig1 | tr_indep_c02 | 79 | 1 | 1 | 0 | 6.789 | 0.912 | 0.759 | True |
| job_0_n_180_id_2_single_orig2 | tr_indep_c02 | 79 | 1 | 0 | 0 | 16.399 | 0.829 | 0.408 | False |
| job_0_n_180_id_3_single_orig3 | tr_indep_c02 | 79 | 1 | 0 | 0 | 14.942 | 0.818 | 0.365 | False |
| job_0_n_180_id_4_single_orig4 | tr_indep_c02 | 79 | 1 | 0 | 0 | 11.098 | 0.832 | 0.463 | False |
| job_0_n_180_id_5_single_orig5 | tr_indep_c02 | 79 | 1 | 0 | 0 | 15.438 | 0.823 | 0.449 | False |
| job_0_n_180_id_6_single_orig6 | tr_indep_c02 | 79 | 1 | 0 | 0 | 23.157 | 0.808 | 0.580 | False |
| job_0_n_180_id_7_single_orig7 | tr_indep_c02 | 79 | 1 | 0 | 0 | 9.765 | 0.815 | 0.623 | False |
| job_0_n_180_id_8_single_orig8 | tr_indep_c02 | 79 | 1 | 0 | 0 | 11.532 | 0.783 | 0.563 | False |
| job_0_n_180_id_9_single_orig9 | tr_indep_c02 | 79 | 1 | 0 | 0 | 25.513 | 0.807 | 0.704 | False |
| job_0_n_178_id_0_single_orig0 | tr_indep_c03 | 77 | 1 | 0 | 0 | 26.722 | 0.847 | 0.347 | False |
| job_0_n_178_id_10_single_orig10 | tr_indep_c03 | 77 | 1 | 1 | 0 | 5.549 | 0.903 | 0.478 | True |
| job_0_n_178_id_11_single_orig11 | tr_indep_c03 | 77 | 1 | 0 | 0 | 19.654 | 0.770 | 6.604 | False |
| job_0_n_178_id_12_single_orig12 | tr_indep_c03 | 77 | 1 | 0 | 0 | 17.856 | 0.848 | 0.649 | False |
| job_0_n_178_id_13_single_orig13 | tr_indep_c03 | 77 | 1 | 0 | 0 | 15.376 | 0.807 | 0.405 | False |
| job_0_n_178_id_14_single_orig14 | tr_indep_c03 | 77 | 1 | 0 | 0 | 23.219 | 0.711 | 0.622 | False |
| job_0_n_178_id_15_single_orig15 | tr_indep_c03 | 77 | 1 | 0 | 0 | 17.112 | 0.717 | 0.606 | False |
| job_0_n_178_id_1_single_orig1 | tr_indep_c03 | 77 | 1 | 0 | 0 | 19.313 | 0.755 | 1.214 | False |
| job_0_n_178_id_2_single_orig2 | tr_indep_c03 | 77 | 1 | 0 | 0 | 21.793 | 0.817 | 0.258 | False |
| job_0_n_178_id_3_single_orig3 | tr_indep_c03 | 77 | 1 | 0 | 0 | 20.150 | 0.712 | 0.980 | False |
| job_0_n_178_id_4_single_orig4 | tr_indep_c03 | 77 | 1 | 0 | 0 | 9.176 | 0.898 | 0.414 | False |
| job_0_n_178_id_5_single_orig5 | tr_indep_c03 | 77 | 1 | 1 | 0 | 5.797 | 0.922 | 0.485 | True |
| job_0_n_178_id_6_single_orig6 | tr_indep_c03 | 77 | 1 | 0 | 0 | 24.676 | 0.760 | 0.482 | False |
| job_0_n_178_id_7_single_orig7 | tr_indep_c03 | 77 | 1 | 0 | 0 | 10.974 | 0.817 | 0.562 | False |
| job_0_n_178_id_8_single_orig8 | tr_indep_c03 | 77 | 1 | 0 | 0 | 21.514 | 0.740 | 0.508 | False |
| job_0_n_178_id_9_single_orig9 | tr_indep_c03 | 77 | 1 | 0 | 0 | 12.431 | 0.791 | 0.567 | False |
| job_0_n_218_id_0_single_orig0 | tr_indep_c04 | 117 | 1 | 0 | 0 | 26.815 | 0.761 | 0.620 | False |
| job_0_n_218_id_10_single_orig10 | tr_indep_c04 | 117 | 1 | 0 | 0 | 23.219 | 0.874 | 0.315 | False |
| job_0_n_218_id_11_single_orig11 | tr_indep_c04 | 117 | 1 | 0 | 0 | 14.353 | 0.859 | 0.657 | False |
| job_0_n_218_id_12_single_orig12 | tr_indep_c04 | 117 | 1 | 0 | 0 | 25.513 | 0.768 | 0.836 | False |
| job_0_n_218_id_13_single_orig13 | tr_indep_c04 | 117 | 1 | 0 | 0 | 13.578 | 0.852 | 0.346 | False |
| job_0_n_218_id_14_single_orig14 | tr_indep_c04 | 117 | 1 | 0 | 0 | 23.343 | 0.844 | 0.656 | False |
| job_0_n_218_id_15_single_orig15 | tr_indep_c04 | 117 | 1 | 0 | 0 | 9.951 | 0.870 | 0.791 | False |
| job_0_n_218_id_1_single_orig1 | tr_indep_c04 | 117 | 1 | 0 | 0 | 10.664 | 0.889 | 0.490 | False |
| job_0_n_218_id_2_single_orig2 | tr_indep_c04 | 117 | 1 | 0 | 0 | 25.637 | 0.853 | 0.834 | False |
| job_0_n_218_id_3_single_orig3 | tr_indep_c04 | 117 | 1 | 0 | 0 | 20.212 | 0.857 | 0.657 | False |
| job_0_n_218_id_4_single_orig4 | tr_indep_c04 | 117 | 1 | 0 | 0 | 19.437 | 0.821 | 0.558 | False |
| job_0_n_218_id_5_single_orig5 | tr_indep_c04 | 117 | 1 | 0 | 0 | 18.135 | 0.841 | 0.364 | False |
| job_0_n_218_id_6_single_orig6 | tr_indep_c04 | 117 | 1 | 0 | 0 | 23.498 | 0.786 | 0.642 | False |
| job_0_n_218_id_7_single_orig7 | tr_indep_c04 | 117 | 1 | 0 | 0 | 20.429 | 0.876 | 0.402 | False |
| job_0_n_218_id_8_single_orig8 | tr_indep_c04 | 117 | 1 | 1 | 0 | 6.758 | 0.936 | 0.275 | True |
| job_0_n_218_id_9_single_orig9 | tr_indep_c04 | 117 | 1 | 0 | 0 | 9.362 | 0.903 | 0.554 | False |
| job_0_n_155_id_0_single_orig0 | tr_indep_c05 | 54 | 1 | 0 | 0 | 10.602 | 0.750 | 0.324 | False |
| job_0_n_155_id_10_single_orig10 | tr_indep_c05 | 54 | 1 | 0 | 0 | 12.245 | 0.755 | 0.458 | False |
| job_0_n_155_id_11_single_orig11 | tr_indep_c05 | 54 | 1 | 0 | 0 | 19.623 | 0.734 | 0.376 | False |
| job_0_n_155_id_12_single_orig12 | tr_indep_c05 | 54 | 1 | 0 | 0 | 19.313 | 0.459 | 8.370 | False |
| job_0_n_155_id_13_single_orig13 | tr_indep_c05 | 54 | 1 | 0 | 0 | 22.258 | 0.620 | 0.410 | False |
| job_0_n_155_id_14_single_orig14 | tr_indep_c05 | 54 | 1 | 0 | 0 | 19.003 | 0.479 | 5.338 | False |
| job_0_n_155_id_15_single_orig15 | tr_indep_c05 | 54 | 1 | 0 | 0 | 6.789 | 0.862 | 1.389 | False |
| job_0_n_155_id_1_single_orig1 | tr_indep_c05 | 54 | 1 | 0 | 0 | 18.104 | 0.635 | 4.794 | False |
| job_0_n_155_id_2_single_orig2 | tr_indep_c05 | 54 | 1 | 0 | 0 | 10.385 | 0.822 | 0.289 | False |
| job_0_n_155_id_3_single_orig3 | tr_indep_c05 | 54 | 1 | 1 | 0 | 5.580 | 0.905 | 0.262 | True |
| job_0_n_155_id_4_single_orig4 | tr_indep_c05 | 54 | 1 | 0 | 0 | 11.067 | 0.787 | 0.378 | False |
| job_0_n_155_id_5_single_orig5 | tr_indep_c05 | 54 | 1 | 0 | 0 | 11.687 | 0.759 | 0.356 | False |
| job_0_n_155_id_6_single_orig6 | tr_indep_c05 | 54 | 1 | 0 | 0 | 14.322 | 0.666 | 0.664 | False |
| job_0_n_155_id_7_single_orig7 | tr_indep_c05 | 54 | 1 | 0 | 0 | 17.856 | 0.737 | 0.277 | False |
| job_0_n_155_id_8_single_orig8 | tr_indep_c05 | 54 | 1 | 0 | 0 | 6.851 | 0.874 | 0.269 | False |
| job_0_n_155_id_9_single_orig9 | tr_indep_c05 | 54 | 1 | 0 | 0 | 12.772 | 0.757 | 0.378 | False |
| job_0_n_160_id_0_single_orig0 | tr_indep_c06 | 59 | 1 | 0 | 0 | 12.927 | 0.798 | 0.239 | False |
| job_0_n_160_id_10_single_orig10 | tr_indep_c06 | 59 | 1 | 0 | 0 | 19.716 | 0.599 | 0.794 | False |
| job_0_n_160_id_11_single_orig11 | tr_indep_c06 | 59 | 1 | 0 | 0 | 16.988 | 0.615 | 0.967 | False |
| job_0_n_160_id_12_single_orig12 | tr_indep_c06 | 59 | 1 | 0 | 0 | 7.130 | 0.834 | 0.513 | False |
| job_0_n_160_id_13_single_orig13 | tr_indep_c06 | 59 | 1 | 0 | 0 | 17.143 | 0.773 | 0.360 | False |
| job_0_n_160_id_14_single_orig14 | tr_indep_c06 | 59 | 1 | 0 | 0 | 7.936 | 0.847 | 0.321 | False |
| job_0_n_160_id_15_single_orig15 | tr_indep_c06 | 59 | 1 | 0 | 0 | 10.850 | 0.797 | 0.919 | False |
| job_0_n_160_id_1_single_orig1 | tr_indep_c06 | 59 | 1 | 0 | 0 | 18.507 | 0.658 | 0.498 | False |
| job_0_n_160_id_2_single_orig2 | tr_indep_c06 | 59 | 1 | 0 | 0 | 17.794 | 0.678 | 0.727 | False |
| job_0_n_160_id_3_single_orig3 | tr_indep_c06 | 59 | 1 | 0 | 0 | 18.445 | 0.725 | 0.724 | False |
| job_0_n_160_id_4_single_orig4 | tr_indep_c06 | 59 | 1 | 0 | 0 | 16.740 | 0.702 | 0.640 | False |
| job_0_n_160_id_5_single_orig5 | tr_indep_c06 | 59 | 1 | 0 | 0 | 18.879 | 0.776 | 0.315 | False |
| job_0_n_160_id_6_single_orig6 | tr_indep_c06 | 59 | 1 | 0 | 0 | 21.018 | 0.748 | 0.410 | False |
| job_0_n_160_id_7_single_orig7 | tr_indep_c06 | 59 | 1 | 0 | 0 | 19.096 | 0.492 | 2.819 | False |
| job_0_n_160_id_8_single_orig8 | tr_indep_c06 | 59 | 1 | 0 | 0 | 21.049 | 0.786 | 0.337 | False |
| job_0_n_160_id_9_single_orig9 | tr_indep_c06 | 59 | 1 | 0 | 0 | 5.611 | 0.875 | 0.937 | False |
| job_0_n_166_id_0_single_orig0 | tr_indep_c07 | 65 | 1 | 0 | 0 | 9.114 | 0.779 | 0.980 | False |
| job_0_n_166_id_10_single_orig10 | tr_indep_c07 | 65 | 1 | 0 | 0 | 11.842 | 0.795 | 0.379 | False |
| job_0_n_166_id_11_single_orig11 | tr_indep_c07 | 65 | 1 | 0 | 0 | 7.471 | 0.812 | 1.008 | False |
| job_0_n_166_id_12_single_orig12 | tr_indep_c07 | 65 | 1 | 1 | 0 | 5.549 | 0.916 | 0.297 | True |
| job_0_n_166_id_13_single_orig13 | tr_indep_c07 | 65 | 1 | 0 | 0 | 24.552 | 0.590 | 0.857 | False |
| job_0_n_166_id_14_single_orig14 | tr_indep_c07 | 65 | 1 | 0 | 0 | 21.173 | 0.636 | 0.920 | False |
| job_0_n_166_id_15_single_orig15 | tr_indep_c07 | 65 | 1 | 0 | 0 | 13.640 | 0.811 | 0.847 | False |
| job_0_n_166_id_1_single_orig1 | tr_indep_c07 | 65 | 1 | 0 | 0 | 23.374 | 0.696 | 0.602 | False |
| job_0_n_166_id_2_single_orig2 | tr_indep_c07 | 65 | 1 | 0 | 0 | 18.538 | 0.820 | 0.814 | False |
| job_0_n_166_id_3_single_orig3 | tr_indep_c07 | 65 | 1 | 0 | 0 | 20.026 | 0.739 | 0.504 | False |
| job_0_n_166_id_4_single_orig4 | tr_indep_c07 | 65 | 1 | 0 | 0 | 18.538 | 0.714 | 0.964 | False |
| job_0_n_166_id_5_single_orig5 | tr_indep_c07 | 65 | 1 | 0 | 0 | 19.809 | 0.815 | 0.509 | False |
| job_0_n_166_id_6_single_orig6 | tr_indep_c07 | 65 | 1 | 0 | 0 | 6.293 | 0.872 | 0.317 | False |
| job_0_n_166_id_7_single_orig7 | tr_indep_c07 | 65 | 1 | 0 | 0 | 21.669 | 0.835 | 0.235 | False |
| job_0_n_166_id_8_single_orig8 | tr_indep_c07 | 65 | 1 | 0 | 0 | 21.390 | 0.714 | 0.968 | False |
| job_0_n_166_id_9_single_orig9 | tr_indep_c07 | 65 | 1 | 0 | 0 | 15.593 | 0.676 | 1.024 | False |
| job_0_n_189_id_0_single_orig0 | tr_indep_c08 | 88 | 1 | 0 | 0 | 22.661 | 0.641 | 1.164 | False |
| job_0_n_189_id_10_single_orig10 | tr_indep_c08 | 88 | 1 | 0 | 0 | 26.288 | 0.769 | 0.463 | False |
| job_0_n_189_id_11_single_orig11 | tr_indep_c08 | 88 | 1 | 0 | 0 | 25.575 | 0.790 | 0.447 | False |
| job_0_n_189_id_12_single_orig12 | tr_indep_c08 | 88 | 1 | 1 | 0 | 5.890 | 0.903 | 0.346 | True |
| job_0_n_189_id_13_single_orig13 | tr_indep_c08 | 88 | 1 | 0 | 0 | 20.739 | 0.790 | 0.403 | False |
| job_0_n_189_id_14_single_orig14 | tr_indep_c08 | 88 | 1 | 0 | 0 | 24.552 | 0.794 | 0.411 | False |
| job_0_n_189_id_15_single_orig15 | tr_indep_c08 | 88 | 1 | 0 | 0 | 20.646 | 0.850 | 0.310 | False |
| job_0_n_189_id_1_single_orig1 | tr_indep_c08 | 88 | 1 | 0 | 0 | 7.161 | 0.854 | 0.512 | False |
| job_0_n_189_id_2_single_orig2 | tr_indep_c08 | 88 | 1 | 0 | 0 | 14.756 | 0.813 | 0.307 | False |
| job_0_n_189_id_3_single_orig3 | tr_indep_c08 | 88 | 1 | 0 | 0 | 19.654 | 0.803 | 0.395 | False |
| job_0_n_189_id_4_single_orig4 | tr_indep_c08 | 88 | 1 | 1 | 0 | 4.929 | 0.935 | 0.372 | True |
| job_0_n_189_id_5_single_orig5 | tr_indep_c08 | 88 | 1 | 0 | 0 | 11.284 | 0.862 | 0.363 | False |
| job_0_n_189_id_6_single_orig6 | tr_indep_c08 | 88 | 1 | 0 | 0 | 16.275 | 0.779 | 0.855 | False |
| job_0_n_189_id_7_single_orig7 | tr_indep_c08 | 88 | 1 | 0 | 0 | 8.060 | 0.877 | 0.381 | False |
| job_0_n_189_id_8_single_orig8 | tr_indep_c08 | 88 | 1 | 0 | 0 | 25.823 | 0.828 | 0.511 | False |
| job_0_n_189_id_9_single_orig9 | tr_indep_c08 | 88 | 1 | 0 | 0 | 21.731 | 0.833 | 0.494 | False |
| job_0_n_197_id_0_single_orig0 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.917 | 0.830 | 0.528 | False |
| job_0_n_197_id_10_single_orig10 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.142 | 0.638 | 2.007 | False |
| job_0_n_197_id_11_single_orig11 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.111 | 0.821 | 0.833 | False |
| job_0_n_197_id_12_single_orig12 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.669 | 0.824 | 0.570 | False |
| job_0_n_197_id_13_single_orig13 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.700 | 0.828 | 0.667 | False |
| job_0_n_197_id_14_single_orig14 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.390 | 0.823 | 0.513 | False |
| job_0_n_197_id_15_single_orig15 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.421 | 0.824 | 0.554 | False |
| job_0_n_197_id_1_single_orig1 | tr_indep_c09 | 96 | 1 | 0 | 0 | 6.417 | 0.888 | 0.516 | False |
| job_0_n_197_id_2_single_orig2 | tr_indep_c09 | 96 | 1 | 0 | 0 | 22.010 | 0.820 | 0.738 | False |
| job_0_n_197_id_3_single_orig3 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.204 | 0.826 | 0.465 | False |
| job_0_n_197_id_4_single_orig4 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.669 | 0.833 | 0.484 | False |
| job_0_n_197_id_5_single_orig5 | tr_indep_c09 | 96 | 1 | 0 | 0 | 25.823 | 0.818 | 0.470 | False |
| job_0_n_197_id_6_single_orig6 | tr_indep_c09 | 96 | 1 | 0 | 0 | 21.824 | 0.831 | 0.447 | False |
| job_0_n_197_id_7_single_orig7 | tr_indep_c09 | 96 | 1 | 0 | 0 | 22.041 | 0.821 | 0.709 | False |
| job_0_n_197_id_8_single_orig8 | tr_indep_c09 | 96 | 1 | 1 | 0 | 5.828 | 0.921 | 0.415 | True |
| job_0_n_197_id_9_single_orig9 | tr_indep_c09 | 96 | 1 | 0 | 0 | 20.708 | 0.833 | 0.430 | False |
| job_0_n_164_id_0_single_orig0 | tr_indep_c10 | 63 | 1 | 0 | 0 | 7.316 | 0.871 | 0.412 | False |
| job_0_n_164_id_10_single_orig10 | tr_indep_c10 | 63 | 1 | 0 | 0 | 7.223 | 0.890 | 0.378 | False |
| job_0_n_164_id_11_single_orig11 | tr_indep_c10 | 63 | 1 | 0 | 0 | 14.105 | 0.783 | 0.470 | False |
| job_0_n_164_id_12_single_orig12 | tr_indep_c10 | 63 | 1 | 0 | 0 | 7.440 | 0.871 | 1.048 | False |
| job_0_n_164_id_13_single_orig13 | tr_indep_c10 | 63 | 1 | 0 | 0 | 10.137 | 0.866 | 0.500 | False |
| job_0_n_164_id_14_single_orig14 | tr_indep_c10 | 63 | 1 | 0 | 0 | 17.701 | 0.724 | 0.669 | False |
| job_0_n_164_id_15_single_orig15 | tr_indep_c10 | 63 | 1 | 0 | 0 | 16.461 | 0.748 | 0.708 | False |
| job_0_n_164_id_1_single_orig1 | tr_indep_c10 | 63 | 1 | 0 | 0 | 11.997 | 0.862 | 0.550 | False |
| job_0_n_164_id_2_single_orig2 | tr_indep_c10 | 63 | 1 | 0 | 0 | 7.130 | 0.615 | 1.704 | False |
| job_0_n_164_id_3_single_orig3 | tr_indep_c10 | 63 | 1 | 0 | 0 | 15.097 | 0.868 | 0.825 | False |
| job_0_n_164_id_4_single_orig4 | tr_indep_c10 | 63 | 1 | 0 | 0 | 22.692 | 0.711 | 1.076 | False |
| job_0_n_164_id_5_single_orig5 | tr_indep_c10 | 63 | 1 | 0 | 0 | 23.715 | 0.755 | 0.719 | False |
| job_0_n_164_id_6_single_orig6 | tr_indep_c10 | 63 | 1 | 0 | 0 | 6.944 | 0.880 | 0.962 | False |
| job_0_n_164_id_7_single_orig7 | tr_indep_c10 | 63 | 1 | 0 | 0 | 7.316 | 0.808 | 0.877 | False |
| job_0_n_164_id_8_single_orig8 | tr_indep_c10 | 63 | 1 | 0 | 0 | 12.710 | 0.676 | 1.422 | False |
| job_0_n_164_id_9_single_orig9 | tr_indep_c10 | 63 | 1 | 0 | 0 | 8.990 | 0.857 | 0.294 | False |
| job_0_n_186_id_0_single_orig0 | tr_indep_c11 | 85 | 1 | 0 | 0 | 22.196 | 0.706 | 0.586 | False |
| job_0_n_186_id_10_single_orig10 | tr_indep_c11 | 85 | 1 | 0 | 0 | 23.994 | 0.768 | 0.334 | False |
| job_0_n_186_id_11_single_orig11 | tr_indep_c11 | 85 | 1 | 0 | 0 | 25.389 | 0.760 | 0.444 | False |
| job_0_n_186_id_12_single_orig12 | tr_indep_c11 | 85 | 1 | 1 | 0 | 5.549 | 0.925 | 0.401 | True |
| job_0_n_186_id_13_single_orig13 | tr_indep_c11 | 85 | 1 | 0 | 0 | 17.980 | 0.777 | 0.411 | False |
| job_0_n_186_id_14_single_orig14 | tr_indep_c11 | 85 | 1 | 0 | 0 | 10.850 | 0.836 | 0.426 | False |
| job_0_n_186_id_15_single_orig15 | tr_indep_c11 | 85 | 1 | 0 | 0 | 8.060 | 0.842 | 0.624 | False |
| job_0_n_186_id_1_single_orig1 | tr_indep_c11 | 85 | 1 | 0 | 0 | 25.234 | 0.793 | 0.463 | False |
| job_0_n_186_id_2_single_orig2 | tr_indep_c11 | 85 | 1 | 1 | 0 | 5.456 | 0.917 | 0.338 | True |
| job_0_n_186_id_3_single_orig3 | tr_indep_c11 | 85 | 1 | 0 | 0 | 6.758 | 0.899 | 0.326 | False |
| job_0_n_186_id_4_single_orig4 | tr_indep_c11 | 85 | 1 | 0 | 0 | 12.989 | 0.851 | 0.485 | False |
| job_0_n_186_id_5_single_orig5 | tr_indep_c11 | 85 | 1 | 0 | 0 | 25.327 | 0.753 | 0.665 | False |
| job_0_n_186_id_6_single_orig6 | tr_indep_c11 | 85 | 1 | 0 | 0 | 7.254 | 0.880 | 0.444 | False |
| job_0_n_186_id_7_single_orig7 | tr_indep_c11 | 85 | 1 | 0 | 0 | 22.320 | 0.859 | 0.328 | False |
| job_0_n_186_id_8_single_orig8 | tr_indep_c11 | 85 | 1 | 0 | 0 | 12.617 | 0.828 | 2.974 | False |
| job_0_n_186_id_9_single_orig9 | tr_indep_c11 | 85 | 1 | 0 | 0 | 24.800 | 0.817 | 0.285 | False |
| job_0_n_168_id_0_single_orig0 | tr_indep_c12 | 67 | 1 | 0 | 0 | 17.887 | 0.807 | 0.511 | False |
| job_0_n_168_id_10_single_orig10 | tr_indep_c12 | 67 | 1 | 0 | 0 | 7.285 | 0.862 | 0.351 | False |
| job_0_n_168_id_11_single_orig11 | tr_indep_c12 | 67 | 1 | 0 | 0 | 23.219 | 0.748 | 0.500 | False |
| job_0_n_168_id_12_single_orig12 | tr_indep_c12 | 67 | 1 | 0 | 0 | 21.793 | 0.483 | 2.042 | False |
| job_0_n_168_id_13_single_orig13 | tr_indep_c12 | 67 | 1 | 0 | 0 | 21.824 | 0.752 | 0.310 | False |
| job_0_n_168_id_14_single_orig14 | tr_indep_c12 | 67 | 1 | 0 | 0 | 9.176 | 0.826 | 0.421 | False |
| job_0_n_168_id_15_single_orig15 | tr_indep_c12 | 67 | 1 | 1 | 0 | 5.239 | 0.927 | 0.348 | True |
| job_0_n_168_id_1_single_orig1 | tr_indep_c12 | 67 | 1 | 0 | 0 | 18.383 | 0.801 | 0.475 | False |
| job_0_n_168_id_2_single_orig2 | tr_indep_c12 | 67 | 1 | 0 | 0 | 24.583 | 0.804 | 0.358 | False |
| job_0_n_168_id_3_single_orig3 | tr_indep_c12 | 67 | 1 | 0 | 0 | 19.468 | 0.748 | 0.448 | False |
| job_0_n_168_id_4_single_orig4 | tr_indep_c12 | 67 | 1 | 1 | 0 | 4.464 | 0.942 | 0.455 | True |
| job_0_n_168_id_5_single_orig5 | tr_indep_c12 | 67 | 1 | 0 | 0 | 5.611 | 0.900 | 2.114 | False |
| job_0_n_168_id_6_single_orig6 | tr_indep_c12 | 67 | 1 | 0 | 0 | 7.967 | 0.826 | 0.358 | False |
| job_0_n_168_id_7_single_orig7 | tr_indep_c12 | 67 | 1 | 0 | 0 | 14.849 | 0.750 | 1.064 | False |
| job_0_n_168_id_8_single_orig8 | tr_indep_c12 | 67 | 1 | 0 | 0 | 10.850 | 0.866 | 0.289 | False |
| job_0_n_168_id_9_single_orig9 | tr_indep_c12 | 67 | 1 | 0 | 0 | 22.785 | 0.716 | 0.606 | False |

#### TrkA (easy) - 1 independent sampling - ProteinMPNN redesign  (208 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_single_orig0 | tr_indep_c00 | 67 | 8 | 1 | 2 | 5.890 | 0.908 | 0.741 | True |
| job_0_n_168_id_10_single_orig10 | tr_indep_c00 | 67 | 8 | 0 | 3 | 12.741 | 0.821 | 0.286 | False |
| job_0_n_168_id_11_single_orig11 | tr_indep_c00 | 67 | 8 | 0 | 6 | 6.913 | 0.854 | 0.734 | False |
| job_0_n_168_id_12_single_orig12 | tr_indep_c00 | 67 | 8 | 8 | 2 | 4.092 | 0.962 | 0.306 | True |
| job_0_n_168_id_13_single_orig13 | tr_indep_c00 | 67 | 8 | 8 | 1 | 4.433 | 0.948 | 0.848 | True |
| job_0_n_168_id_14_single_orig14 | tr_indep_c00 | 67 | 8 | 7 | 5 | 4.464 | 0.925 | 0.500 | True |
| job_0_n_168_id_15_single_orig15 | tr_indep_c00 | 67 | 8 | 0 | 2 | 18.228 | 0.834 | 0.529 | False |
| job_0_n_168_id_1_single_orig1 | tr_indep_c00 | 67 | 8 | 0 | 0 | 8.680 | 0.829 | 0.642 | False |
| job_0_n_168_id_2_single_orig2 | tr_indep_c00 | 67 | 8 | 0 | 7 | 22.010 | 0.573 | 0.883 | False |
| job_0_n_168_id_3_single_orig3 | tr_indep_c00 | 67 | 8 | 0 | 7 | 11.656 | 0.848 | 0.226 | False |
| job_0_n_168_id_4_single_orig4 | tr_indep_c00 | 67 | 8 | 0 | 2 | 21.917 | 0.734 | 0.492 | False |
| job_0_n_168_id_5_single_orig5 | tr_indep_c00 | 67 | 8 | 0 | 5 | 6.324 | 0.830 | 0.700 | False |
| job_0_n_168_id_6_single_orig6 | tr_indep_c00 | 67 | 8 | 1 | 5 | 5.084 | 0.904 | 0.687 | True |
| job_0_n_168_id_7_single_orig7 | tr_indep_c00 | 67 | 8 | 0 | 0 | 7.564 | 0.863 | 0.913 | False |
| job_0_n_168_id_8_single_orig8 | tr_indep_c00 | 67 | 8 | 0 | 7 | 8.742 | 0.886 | 0.257 | False |
| job_0_n_168_id_9_single_orig9 | tr_indep_c00 | 67 | 8 | 0 | 5 | 16.058 | 0.734 | 0.540 | False |
| job_0_n_171_id_0_single_orig0 | tr_indep_c01 | 70 | 8 | 0 | 4 | 13.609 | 0.805 | 0.627 | False |
| job_0_n_171_id_10_single_orig10 | tr_indep_c01 | 70 | 8 | 0 | 4 | 19.220 | 0.804 | 0.539 | False |
| job_0_n_171_id_11_single_orig11 | tr_indep_c01 | 70 | 8 | 0 | 5 | 16.926 | 0.787 | 0.447 | False |
| job_0_n_171_id_12_single_orig12 | tr_indep_c01 | 70 | 8 | 0 | 2 | 6.138 | 0.900 | 0.722 | False |
| job_0_n_171_id_13_single_orig13 | tr_indep_c01 | 70 | 8 | 0 | 1 | 14.291 | 0.814 | 0.453 | False |
| job_0_n_171_id_14_single_orig14 | tr_indep_c01 | 70 | 8 | 1 | 7 | 4.526 | 0.942 | 0.647 | True |
| job_0_n_171_id_15_single_orig15 | tr_indep_c01 | 70 | 8 | 6 | 7 | 5.239 | 0.922 | 0.746 | True |
| job_0_n_171_id_1_single_orig1 | tr_indep_c01 | 70 | 8 | 0 | 6 | 5.580 | 0.886 | 0.917 | False |
| job_0_n_171_id_2_single_orig2 | tr_indep_c01 | 70 | 8 | 0 | 4 | 10.571 | 0.819 | 5.447 | False |
| job_0_n_171_id_3_single_orig3 | tr_indep_c01 | 70 | 8 | 0 | 0 | 15.903 | 0.823 | 0.344 | False |
| job_0_n_171_id_4_single_orig4 | tr_indep_c01 | 70 | 8 | 0 | 1 | 6.851 | 0.884 | 1.042 | False |
| job_0_n_171_id_5_single_orig5 | tr_indep_c01 | 70 | 8 | 0 | 0 | 15.283 | 0.799 | 0.423 | False |
| job_0_n_171_id_6_single_orig6 | tr_indep_c01 | 70 | 8 | 0 | 0 | 9.021 | 0.823 | 0.630 | False |
| job_0_n_171_id_7_single_orig7 | tr_indep_c01 | 70 | 8 | 4 | 5 | 5.425 | 0.921 | 0.527 | True |
| job_0_n_171_id_8_single_orig8 | tr_indep_c01 | 70 | 8 | 0 | 5 | 13.237 | 0.817 | 0.551 | False |
| job_0_n_171_id_9_single_orig9 | tr_indep_c01 | 70 | 8 | 0 | 5 | 15.655 | 0.830 | 0.626 | False |
| job_0_n_180_id_0_single_orig0 | tr_indep_c02 | 79 | 8 | 5 | 3 | 3.937 | 0.942 | 0.468 | True |
| job_0_n_180_id_10_single_orig10 | tr_indep_c02 | 79 | 8 | 0 | 7 | 7.130 | 0.877 | 0.484 | False |
| job_0_n_180_id_11_single_orig11 | tr_indep_c02 | 79 | 8 | 0 | 7 | 6.076 | 0.881 | 0.850 | False |
| job_0_n_180_id_12_single_orig12 | tr_indep_c02 | 79 | 8 | 2 | 0 | 5.053 | 0.935 | 0.589 | True |
| job_0_n_180_id_13_single_orig13 | tr_indep_c02 | 79 | 8 | 0 | 1 | 6.386 | 0.900 | 0.503 | False |
| job_0_n_180_id_14_single_orig14 | tr_indep_c02 | 79 | 8 | 0 | 2 | 5.983 | 0.893 | 0.566 | False |
| job_0_n_180_id_15_single_orig15 | tr_indep_c02 | 79 | 8 | 1 | 0 | 5.735 | 0.938 | 0.324 | True |
| job_0_n_180_id_1_single_orig1 | tr_indep_c02 | 79 | 8 | 6 | 6 | 5.549 | 0.928 | 0.815 | True |
| job_0_n_180_id_2_single_orig2 | tr_indep_c02 | 79 | 8 | 0 | 4 | 19.282 | 0.835 | 0.515 | False |
| job_0_n_180_id_3_single_orig3 | tr_indep_c02 | 79 | 8 | 0 | 4 | 19.313 | 0.820 | 0.381 | False |
| job_0_n_180_id_4_single_orig4 | tr_indep_c02 | 79 | 8 | 0 | 1 | 8.463 | 0.855 | 0.601 | False |
| job_0_n_180_id_5_single_orig5 | tr_indep_c02 | 79 | 8 | 0 | 5 | 10.943 | 0.895 | 0.472 | False |
| job_0_n_180_id_6_single_orig6 | tr_indep_c02 | 79 | 8 | 0 | 3 | 19.282 | 0.845 | 0.690 | False |
| job_0_n_180_id_7_single_orig7 | tr_indep_c02 | 79 | 8 | 0 | 4 | 18.414 | 0.665 | 0.891 | False |
| job_0_n_180_id_8_single_orig8 | tr_indep_c02 | 79 | 8 | 0 | 5 | 11.098 | 0.837 | 0.575 | False |
| job_0_n_180_id_9_single_orig9 | tr_indep_c02 | 79 | 8 | 0 | 4 | 15.562 | 0.854 | 0.524 | False |
| job_0_n_178_id_0_single_orig0 | tr_indep_c03 | 77 | 8 | 7 | 4 | 4.402 | 0.953 | 0.301 | True |
| job_0_n_178_id_10_single_orig10 | tr_indep_c03 | 77 | 8 | 6 | 4 | 4.371 | 0.937 | 0.881 | True |
| job_0_n_178_id_11_single_orig11 | tr_indep_c03 | 77 | 8 | 0 | 5 | 8.370 | 0.859 | 5.993 | False |
| job_0_n_178_id_12_single_orig12 | tr_indep_c03 | 77 | 8 | 0 | 4 | 15.314 | 0.889 | 0.631 | False |
| job_0_n_178_id_13_single_orig13 | tr_indep_c03 | 77 | 8 | 0 | 7 | 18.941 | 0.788 | 0.473 | False |
| job_0_n_178_id_14_single_orig14 | tr_indep_c03 | 77 | 8 | 0 | 1 | 17.391 | 0.749 | 0.546 | False |
| job_0_n_178_id_15_single_orig15 | tr_indep_c03 | 77 | 8 | 0 | 4 | 7.254 | 0.839 | 0.732 | False |
| job_0_n_178_id_1_single_orig1 | tr_indep_c03 | 77 | 8 | 0 | 2 | 19.344 | 0.787 | 0.738 | False |
| job_0_n_178_id_2_single_orig2 | tr_indep_c03 | 77 | 8 | 1 | 5 | 6.603 | 0.919 | 0.340 | True |
| job_0_n_178_id_3_single_orig3 | tr_indep_c03 | 77 | 8 | 0 | 7 | 25.141 | 0.750 | 0.746 | False |
| job_0_n_178_id_4_single_orig4 | tr_indep_c03 | 77 | 8 | 3 | 3 | 5.611 | 0.937 | 0.388 | True |
| job_0_n_178_id_5_single_orig5 | tr_indep_c03 | 77 | 8 | 8 | 5 | 4.929 | 0.935 | 0.401 | True |
| job_0_n_178_id_6_single_orig6 | tr_indep_c03 | 77 | 8 | 7 | 7 | 4.309 | 0.941 | 0.546 | True |
| job_0_n_178_id_7_single_orig7 | tr_indep_c03 | 77 | 8 | 0 | 1 | 7.471 | 0.896 | 0.529 | False |
| job_0_n_178_id_8_single_orig8 | tr_indep_c03 | 77 | 8 | 0 | 2 | 22.103 | 0.789 | 0.646 | False |
| job_0_n_178_id_9_single_orig9 | tr_indep_c03 | 77 | 8 | 0 | 1 | 8.990 | 0.829 | 0.396 | False |
| job_0_n_218_id_0_single_orig0 | tr_indep_c04 | 117 | 8 | 0 | 0 | 19.096 | 0.850 | 0.832 | False |
| job_0_n_218_id_10_single_orig10 | tr_indep_c04 | 117 | 8 | 0 | 5 | 18.941 | 0.899 | 0.330 | False |
| job_0_n_218_id_11_single_orig11 | tr_indep_c04 | 117 | 8 | 0 | 3 | 20.863 | 0.856 | 0.695 | False |
| job_0_n_218_id_12_single_orig12 | tr_indep_c04 | 117 | 8 | 0 | 5 | 23.436 | 0.827 | 0.387 | False |
| job_0_n_218_id_13_single_orig13 | tr_indep_c04 | 117 | 8 | 0 | 3 | 14.167 | 0.855 | 0.532 | False |
| job_0_n_218_id_14_single_orig14 | tr_indep_c04 | 117 | 8 | 0 | 5 | 20.026 | 0.880 | 0.434 | False |
| job_0_n_218_id_15_single_orig15 | tr_indep_c04 | 117 | 8 | 0 | 5 | 9.796 | 0.898 | 0.371 | False |
| job_0_n_218_id_1_single_orig1 | tr_indep_c04 | 117 | 8 | 0 | 4 | 7.409 | 0.922 | 0.476 | False |
| job_0_n_218_id_2_single_orig2 | tr_indep_c04 | 117 | 8 | 0 | 2 | 11.315 | 0.885 | 1.852 | False |
| job_0_n_218_id_3_single_orig3 | tr_indep_c04 | 117 | 8 | 0 | 1 | 17.608 | 0.847 | 0.753 | False |
| job_0_n_218_id_4_single_orig4 | tr_indep_c04 | 117 | 8 | 2 | 1 | 5.766 | 0.926 | 0.987 | True |
| job_0_n_218_id_5_single_orig5 | tr_indep_c04 | 117 | 8 | 0 | 6 | 15.593 | 0.864 | 0.528 | False |
| job_0_n_218_id_6_single_orig6 | tr_indep_c04 | 117 | 8 | 0 | 5 | 12.927 | 0.822 | 1.810 | False |
| job_0_n_218_id_7_single_orig7 | tr_indep_c04 | 117 | 8 | 0 | 1 | 8.680 | 0.897 | 0.474 | False |
| job_0_n_218_id_8_single_orig8 | tr_indep_c04 | 117 | 8 | 4 | 7 | 4.743 | 0.954 | 0.436 | True |
| job_0_n_218_id_9_single_orig9 | tr_indep_c04 | 117 | 8 | 3 | 4 | 5.549 | 0.919 | 0.631 | True |
| job_0_n_155_id_0_single_orig0 | tr_indep_c05 | 54 | 8 | 0 | 5 | 19.189 | 0.627 | 0.695 | False |
| job_0_n_155_id_10_single_orig10 | tr_indep_c05 | 54 | 8 | 2 | 5 | 4.898 | 0.932 | 1.045 | True |
| job_0_n_155_id_11_single_orig11 | tr_indep_c05 | 54 | 8 | 0 | 1 | 8.370 | 0.863 | 0.284 | False |
| job_0_n_155_id_12_single_orig12 | tr_indep_c05 | 54 | 8 | 0 | 6 | 15.283 | 0.555 | 2.204 | False |
| job_0_n_155_id_13_single_orig13 | tr_indep_c05 | 54 | 8 | 0 | 0 | 16.182 | 0.654 | 0.633 | False |
| job_0_n_155_id_14_single_orig14 | tr_indep_c05 | 54 | 8 | 0 | 1 | 9.579 | 0.701 | 0.597 | False |
| job_0_n_155_id_15_single_orig15 | tr_indep_c05 | 54 | 8 | 0 | 7 | 7.285 | 0.867 | 1.186 | False |
| job_0_n_155_id_1_single_orig1 | tr_indep_c05 | 54 | 8 | 0 | 3 | 18.538 | 0.513 | 1.521 | False |
| job_0_n_155_id_2_single_orig2 | tr_indep_c05 | 54 | 8 | 0 | 6 | 12.834 | 0.809 | 0.370 | False |
| job_0_n_155_id_3_single_orig3 | tr_indep_c05 | 54 | 8 | 0 | 4 | 9.300 | 0.847 | 0.356 | False |
| job_0_n_155_id_4_single_orig4 | tr_indep_c05 | 54 | 8 | 0 | 2 | 10.633 | 0.858 | 0.422 | False |
| job_0_n_155_id_5_single_orig5 | tr_indep_c05 | 54 | 8 | 2 | 7 | 5.270 | 0.913 | 0.424 | True |
| job_0_n_155_id_6_single_orig6 | tr_indep_c05 | 54 | 8 | 0 | 1 | 7.657 | 0.799 | 0.596 | False |
| job_0_n_155_id_7_single_orig7 | tr_indep_c05 | 54 | 8 | 0 | 1 | 15.500 | 0.778 | 0.366 | False |
| job_0_n_155_id_8_single_orig8 | tr_indep_c05 | 54 | 8 | 1 | 0 | 6.324 | 0.903 | 0.332 | True |
| job_0_n_155_id_9_single_orig9 | tr_indep_c05 | 54 | 8 | 0 | 2 | 9.734 | 0.827 | 0.700 | False |
| job_0_n_160_id_0_single_orig0 | tr_indep_c06 | 59 | 8 | 0 | 1 | 6.665 | 0.884 | 0.364 | False |
| job_0_n_160_id_10_single_orig10 | tr_indep_c06 | 59 | 8 | 0 | 5 | 6.603 | 0.860 | 1.721 | False |
| job_0_n_160_id_11_single_orig11 | tr_indep_c06 | 59 | 8 | 0 | 7 | 17.515 | 0.722 | 0.522 | False |
| job_0_n_160_id_12_single_orig12 | tr_indep_c06 | 59 | 8 | 0 | 1 | 5.580 | 0.887 | 0.414 | False |
| job_0_n_160_id_13_single_orig13 | tr_indep_c06 | 59 | 8 | 0 | 7 | 7.347 | 0.895 | 0.381 | False |
| job_0_n_160_id_14_single_orig14 | tr_indep_c06 | 59 | 8 | 0 | 6 | 6.851 | 0.853 | 0.640 | False |
| job_0_n_160_id_15_single_orig15 | tr_indep_c06 | 59 | 8 | 0 | 4 | 8.060 | 0.842 | 0.585 | False |
| job_0_n_160_id_1_single_orig1 | tr_indep_c06 | 59 | 8 | 5 | 0 | 5.146 | 0.916 | 0.479 | True |
| job_0_n_160_id_2_single_orig2 | tr_indep_c06 | 59 | 8 | 0 | 3 | 12.524 | 0.666 | 1.493 | False |
| job_0_n_160_id_3_single_orig3 | tr_indep_c06 | 59 | 8 | 0 | 7 | 15.686 | 0.758 | 0.603 | False |
| job_0_n_160_id_4_single_orig4 | tr_indep_c06 | 59 | 8 | 0 | 2 | 14.973 | 0.733 | 0.771 | False |
| job_0_n_160_id_5_single_orig5 | tr_indep_c06 | 59 | 8 | 0 | 1 | 15.190 | 0.825 | 0.389 | False |
| job_0_n_160_id_6_single_orig6 | tr_indep_c06 | 59 | 8 | 0 | 5 | 18.228 | 0.766 | 0.546 | False |
| job_0_n_160_id_7_single_orig7 | tr_indep_c06 | 59 | 8 | 0 | 5 | 9.455 | 0.796 | 2.770 | False |
| job_0_n_160_id_8_single_orig8 | tr_indep_c06 | 59 | 8 | 0 | 7 | 9.331 | 0.888 | 0.266 | False |
| job_0_n_160_id_9_single_orig9 | tr_indep_c06 | 59 | 8 | 3 | 0 | 4.898 | 0.920 | 0.449 | True |
| job_0_n_166_id_0_single_orig0 | tr_indep_c07 | 65 | 8 | 4 | 0 | 4.929 | 0.915 | 0.450 | True |
| job_0_n_166_id_10_single_orig10 | tr_indep_c07 | 65 | 8 | 0 | 2 | 9.858 | 0.807 | 0.760 | False |
| job_0_n_166_id_11_single_orig11 | tr_indep_c07 | 65 | 8 | 0 | 1 | 7.440 | 0.809 | 0.594 | False |
| job_0_n_166_id_12_single_orig12 | tr_indep_c07 | 65 | 8 | 7 | 0 | 4.309 | 0.949 | 0.498 | True |
| job_0_n_166_id_13_single_orig13 | tr_indep_c07 | 65 | 8 | 0 | 2 | 7.750 | 0.860 | 0.615 | False |
| job_0_n_166_id_14_single_orig14 | tr_indep_c07 | 65 | 8 | 0 | 0 | 8.494 | 0.875 | 0.469 | False |
| job_0_n_166_id_15_single_orig15 | tr_indep_c07 | 65 | 8 | 0 | 4 | 10.230 | 0.861 | 0.521 | False |
| job_0_n_166_id_1_single_orig1 | tr_indep_c07 | 65 | 8 | 0 | 2 | 23.467 | 0.669 | 0.631 | False |
| job_0_n_166_id_2_single_orig2 | tr_indep_c07 | 65 | 8 | 0 | 1 | 6.603 | 0.897 | 0.450 | False |
| job_0_n_166_id_3_single_orig3 | tr_indep_c07 | 65 | 8 | 0 | 3 | 14.694 | 0.733 | 0.617 | False |
| job_0_n_166_id_4_single_orig4 | tr_indep_c07 | 65 | 8 | 0 | 2 | 12.648 | 0.801 | 0.667 | False |
| job_0_n_166_id_5_single_orig5 | tr_indep_c07 | 65 | 8 | 0 | 0 | 16.306 | 0.830 | 0.502 | False |
| job_0_n_166_id_6_single_orig6 | tr_indep_c07 | 65 | 8 | 7 | 2 | 3.937 | 0.943 | 0.376 | True |
| job_0_n_166_id_7_single_orig7 | tr_indep_c07 | 65 | 8 | 0 | 7 | 14.043 | 0.849 | 0.319 | False |
| job_0_n_166_id_8_single_orig8 | tr_indep_c07 | 65 | 8 | 0 | 7 | 11.997 | 0.823 | 0.747 | False |
| job_0_n_166_id_9_single_orig9 | tr_indep_c07 | 65 | 8 | 0 | 4 | 11.997 | 0.761 | 0.853 | False |
| job_0_n_189_id_0_single_orig0 | tr_indep_c08 | 88 | 8 | 0 | 3 | 12.679 | 0.761 | 1.069 | False |
| job_0_n_189_id_10_single_orig10 | tr_indep_c08 | 88 | 8 | 0 | 5 | 23.095 | 0.803 | 0.635 | False |
| job_0_n_189_id_11_single_orig11 | tr_indep_c08 | 88 | 8 | 0 | 5 | 20.026 | 0.770 | 0.642 | False |
| job_0_n_189_id_12_single_orig12 | tr_indep_c08 | 88 | 8 | 2 | 1 | 4.836 | 0.951 | 0.407 | True |
| job_0_n_189_id_13_single_orig13 | tr_indep_c08 | 88 | 8 | 0 | 0 | 14.725 | 0.842 | 0.413 | False |
| job_0_n_189_id_14_single_orig14 | tr_indep_c08 | 88 | 8 | 0 | 1 | 16.151 | 0.811 | 0.468 | False |
| job_0_n_189_id_15_single_orig15 | tr_indep_c08 | 88 | 8 | 0 | 7 | 20.181 | 0.837 | 0.431 | False |
| job_0_n_189_id_1_single_orig1 | tr_indep_c08 | 88 | 8 | 0 | 1 | 7.068 | 0.852 | 0.632 | False |
| job_0_n_189_id_2_single_orig2 | tr_indep_c08 | 88 | 8 | 0 | 1 | 12.431 | 0.774 | 0.753 | False |
| job_0_n_189_id_3_single_orig3 | tr_indep_c08 | 88 | 8 | 0 | 1 | 10.199 | 0.878 | 0.481 | False |
| job_0_n_189_id_4_single_orig4 | tr_indep_c08 | 88 | 8 | 0 | 2 | 7.502 | 0.891 | 0.469 | False |
| job_0_n_189_id_5_single_orig5 | tr_indep_c08 | 88 | 8 | 0 | 6 | 10.075 | 0.868 | 0.412 | False |
| job_0_n_189_id_6_single_orig6 | tr_indep_c08 | 88 | 8 | 0 | 1 | 10.478 | 0.857 | 0.804 | False |
| job_0_n_189_id_7_single_orig7 | tr_indep_c08 | 88 | 8 | 3 | 0 | 5.673 | 0.912 | 0.365 | True |
| job_0_n_189_id_8_single_orig8 | tr_indep_c08 | 88 | 8 | 0 | 1 | 16.058 | 0.859 | 0.393 | False |
| job_0_n_189_id_9_single_orig9 | tr_indep_c08 | 88 | 8 | 0 | 5 | 23.219 | 0.812 | 0.497 | False |
| job_0_n_197_id_0_single_orig0 | tr_indep_c09 | 96 | 8 | 0 | 0 | 20.708 | 0.813 | 0.566 | False |
| job_0_n_197_id_10_single_orig10 | tr_indep_c09 | 96 | 8 | 0 | 6 | 6.634 | 0.866 | 1.141 | False |
| job_0_n_197_id_11_single_orig11 | tr_indep_c09 | 96 | 8 | 0 | 7 | 20.088 | 0.813 | 0.588 | False |
| job_0_n_197_id_12_single_orig12 | tr_indep_c09 | 96 | 8 | 0 | 6 | 20.894 | 0.794 | 0.799 | False |
| job_0_n_197_id_13_single_orig13 | tr_indep_c09 | 96 | 8 | 0 | 7 | 21.638 | 0.787 | 0.962 | False |
| job_0_n_197_id_14_single_orig14 | tr_indep_c09 | 96 | 8 | 0 | 0 | 12.679 | 0.861 | 0.446 | False |
| job_0_n_197_id_15_single_orig15 | tr_indep_c09 | 96 | 8 | 0 | 0 | 20.522 | 0.799 | 0.744 | False |
| job_0_n_197_id_1_single_orig1 | tr_indep_c09 | 96 | 8 | 2 | 0 | 6.045 | 0.905 | 0.393 | True |
| job_0_n_197_id_2_single_orig2 | tr_indep_c09 | 96 | 8 | 0 | 4 | 19.592 | 0.719 | 0.840 | False |
| job_0_n_197_id_3_single_orig3 | tr_indep_c09 | 96 | 8 | 0 | 7 | 20.522 | 0.763 | 0.710 | False |
| job_0_n_197_id_4_single_orig4 | tr_indep_c09 | 96 | 8 | 0 | 6 | 20.894 | 0.797 | 0.491 | False |
| job_0_n_197_id_5_single_orig5 | tr_indep_c09 | 96 | 8 | 0 | 5 | 12.338 | 0.905 | 0.412 | False |
| job_0_n_197_id_6_single_orig6 | tr_indep_c09 | 96 | 8 | 0 | 0 | 21.080 | 0.821 | 0.872 | False |
| job_0_n_197_id_7_single_orig7 | tr_indep_c09 | 96 | 8 | 0 | 2 | 9.517 | 0.876 | 0.770 | False |
| job_0_n_197_id_8_single_orig8 | tr_indep_c09 | 96 | 8 | 6 | 5 | 5.921 | 0.927 | 0.527 | True |
| job_0_n_197_id_9_single_orig9 | tr_indep_c09 | 96 | 8 | 0 | 2 | 14.694 | 0.856 | 0.529 | False |
| job_0_n_164_id_0_single_orig0 | tr_indep_c10 | 63 | 8 | 2 | 1 | 5.487 | 0.927 | 0.538 | True |
| job_0_n_164_id_10_single_orig10 | tr_indep_c10 | 63 | 8 | 7 | 7 | 5.332 | 0.918 | 0.362 | True |
| job_0_n_164_id_11_single_orig11 | tr_indep_c10 | 63 | 8 | 1 | 4 | 6.107 | 0.909 | 0.396 | True |
| job_0_n_164_id_12_single_orig12 | tr_indep_c10 | 63 | 8 | 0 | 5 | 7.657 | 0.884 | 0.354 | False |
| job_0_n_164_id_13_single_orig13 | tr_indep_c10 | 63 | 8 | 2 | 6 | 5.859 | 0.927 | 0.403 | True |
| job_0_n_164_id_14_single_orig14 | tr_indep_c10 | 63 | 8 | 0 | 4 | 11.935 | 0.855 | 0.356 | False |
| job_0_n_164_id_15_single_orig15 | tr_indep_c10 | 63 | 8 | 0 | 2 | 17.050 | 0.779 | 0.729 | False |
| job_0_n_164_id_1_single_orig1 | tr_indep_c10 | 63 | 8 | 5 | 5 | 5.549 | 0.925 | 0.521 | True |
| job_0_n_164_id_2_single_orig2 | tr_indep_c10 | 63 | 8 | 0 | 1 | 5.797 | 0.898 | 0.888 | False |
| job_0_n_164_id_3_single_orig3 | tr_indep_c10 | 63 | 8 | 0 | 4 | 10.912 | 0.846 | 0.590 | False |
| job_0_n_164_id_4_single_orig4 | tr_indep_c10 | 63 | 8 | 6 | 0 | 4.898 | 0.925 | 0.447 | True |
| job_0_n_164_id_5_single_orig5 | tr_indep_c10 | 63 | 8 | 2 | 4 | 4.836 | 0.919 | 0.394 | True |
| job_0_n_164_id_6_single_orig6 | tr_indep_c10 | 63 | 8 | 6 | 7 | 4.805 | 0.928 | 0.515 | True |
| job_0_n_164_id_7_single_orig7 | tr_indep_c10 | 63 | 8 | 0 | 3 | 9.269 | 0.800 | 0.800 | False |
| job_0_n_164_id_8_single_orig8 | tr_indep_c10 | 63 | 8 | 0 | 1 | 6.541 | 0.880 | 0.467 | False |
| job_0_n_164_id_9_single_orig9 | tr_indep_c10 | 63 | 8 | 0 | 5 | 8.928 | 0.854 | 0.323 | False |
| job_0_n_186_id_0_single_orig0 | tr_indep_c11 | 85 | 8 | 0 | 2 | 7.657 | 0.878 | 0.754 | False |
| job_0_n_186_id_10_single_orig10 | tr_indep_c11 | 85 | 8 | 0 | 6 | 8.959 | 0.898 | 0.396 | False |
| job_0_n_186_id_11_single_orig11 | tr_indep_c11 | 85 | 8 | 0 | 4 | 19.406 | 0.818 | 0.426 | False |
| job_0_n_186_id_12_single_orig12 | tr_indep_c11 | 85 | 8 | 6 | 7 | 4.123 | 0.950 | 0.514 | True |
| job_0_n_186_id_13_single_orig13 | tr_indep_c11 | 85 | 8 | 0 | 5 | 6.882 | 0.882 | 0.456 | False |
| job_0_n_186_id_14_single_orig14 | tr_indep_c11 | 85 | 8 | 8 | 0 | 5.177 | 0.923 | 0.575 | True |
| job_0_n_186_id_15_single_orig15 | tr_indep_c11 | 85 | 8 | 2 | 0 | 6.355 | 0.919 | 0.460 | True |
| job_0_n_186_id_1_single_orig1 | tr_indep_c11 | 85 | 8 | 0 | 6 | 25.079 | 0.816 | 0.503 | False |
| job_0_n_186_id_2_single_orig2 | tr_indep_c11 | 85 | 8 | 1 | 0 | 6.510 | 0.913 | 0.443 | True |
| job_0_n_186_id_3_single_orig3 | tr_indep_c11 | 85 | 8 | 2 | 0 | 6.324 | 0.906 | 0.340 | True |
| job_0_n_186_id_4_single_orig4 | tr_indep_c11 | 85 | 8 | 0 | 5 | 6.913 | 0.888 | 0.425 | False |
| job_0_n_186_id_5_single_orig5 | tr_indep_c11 | 85 | 8 | 0 | 7 | 23.002 | 0.765 | 0.497 | False |
| job_0_n_186_id_6_single_orig6 | tr_indep_c11 | 85 | 8 | 4 | 1 | 4.495 | 0.939 | 0.324 | True |
| job_0_n_186_id_7_single_orig7 | tr_indep_c11 | 85 | 8 | 0 | 3 | 24.831 | 0.868 | 0.321 | False |
| job_0_n_186_id_8_single_orig8 | tr_indep_c11 | 85 | 8 | 0 | 7 | 7.967 | 0.900 | 0.428 | False |
| job_0_n_186_id_9_single_orig9 | tr_indep_c11 | 85 | 8 | 0 | 2 | 21.731 | 0.807 | 0.394 | False |
| job_0_n_168_id_0_single_orig0 | tr_indep_c12 | 67 | 8 | 1 | 4 | 5.084 | 0.930 | 0.355 | True |
| job_0_n_168_id_10_single_orig10 | tr_indep_c12 | 67 | 8 | 3 | 0 | 4.836 | 0.932 | 0.517 | True |
| job_0_n_168_id_11_single_orig11 | tr_indep_c12 | 67 | 8 | 0 | 5 | 8.432 | 0.896 | 0.466 | False |
| job_0_n_168_id_12_single_orig12 | tr_indep_c12 | 67 | 8 | 0 | 7 | 18.135 | 0.650 | 1.390 | False |
| job_0_n_168_id_13_single_orig13 | tr_indep_c12 | 67 | 8 | 0 | 2 | 15.810 | 0.793 | 0.361 | False |
| job_0_n_168_id_14_single_orig14 | tr_indep_c12 | 67 | 8 | 0 | 7 | 13.733 | 0.804 | 0.320 | False |
| job_0_n_168_id_15_single_orig15 | tr_indep_c12 | 67 | 8 | 0 | 5 | 10.354 | 0.872 | 0.390 | False |
| job_0_n_168_id_1_single_orig1 | tr_indep_c12 | 67 | 8 | 0 | 5 | 6.293 | 0.893 | 0.434 | False |
| job_0_n_168_id_2_single_orig2 | tr_indep_c12 | 67 | 8 | 0 | 1 | 11.718 | 0.863 | 0.312 | False |
| job_0_n_168_id_3_single_orig3 | tr_indep_c12 | 67 | 8 | 6 | 7 | 5.301 | 0.924 | 0.532 | True |
| job_0_n_168_id_4_single_orig4 | tr_indep_c12 | 67 | 8 | 8 | 4 | 4.123 | 0.953 | 0.328 | True |
| job_0_n_168_id_5_single_orig5 | tr_indep_c12 | 67 | 8 | 0 | 7 | 6.355 | 0.882 | 1.877 | False |
| job_0_n_168_id_6_single_orig6 | tr_indep_c12 | 67 | 8 | 0 | 6 | 8.370 | 0.845 | 0.593 | False |
| job_0_n_168_id_7_single_orig7 | tr_indep_c12 | 67 | 8 | 0 | 5 | 15.159 | 0.771 | 0.709 | False |
| job_0_n_168_id_8_single_orig8 | tr_indep_c12 | 67 | 8 | 0 | 4 | 18.848 | 0.819 | 0.318 | False |
| job_0_n_168_id_9_single_orig9 | tr_indep_c12 | 67 | 8 | 0 | 4 | 17.825 | 0.800 | 0.571 | False |

#### TrkA (easy) - 2 beam search - native (self) sequence  (48 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 15.097 | 0.729 | 0.402 | False |
| job_0_n_168_id_10_beam_orig5_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 6.634 | 0.885 | 0.450 | False |
| job_0_n_168_id_11_beam_orig5_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 6.634 | 0.888 | 0.468 | False |
| job_0_n_168_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 15.221 | 0.733 | 0.411 | False |
| job_0_n_168_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 7.502 | 0.854 | 0.351 | False |
| job_0_n_168_id_3_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 7.998 | 0.862 | 1.061 | False |
| job_0_n_168_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 6.293 | 0.875 | 0.358 | False |
| job_0_n_168_id_5_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 6.386 | 0.873 | 0.372 | False |
| job_0_n_168_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 9.238 | 0.860 | 0.410 | False |
| job_0_n_168_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 9.176 | 0.863 | 0.405 | False |
| job_0_n_168_id_8_beam_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c00 | 67 | 1 | 0 | 0 | 8.525 | 0.877 | 0.331 | False |
| job_0_n_168_id_9_beam_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c00 | 67 | 1 | 0 | 0 | 9.641 | 0.867 | 0.313 | False |
| job_0_n_171_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 1 | 0 | 0 | 7.657 | 0.805 | 0.478 | False |
| job_0_n_171_id_10_beam_orig5_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 1 | 1 | 0 | 4.743 | 0.933 | 0.367 | True |
| job_0_n_171_id_11_beam_orig5_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 1 | 1 | 0 | 4.774 | 0.932 | 0.390 | True |
| job_0_n_171_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 1 | 0 | 0 | 7.874 | 0.794 | 0.507 | False |
| job_0_n_171_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 1 | 1 | 0 | 4.681 | 0.926 | 0.355 | True |
| job_0_n_171_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 1 | 1 | 0 | 4.805 | 0.922 | 0.338 | True |
| job_0_n_171_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 1 | 0 | 0 | 8.463 | 0.853 | 0.464 | False |
| job_0_n_171_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 1 | 0 | 0 | 11.284 | 0.818 | 0.458 | False |
| job_0_n_171_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 1 | 1 | 0 | 5.766 | 0.917 | 0.397 | True |
| job_0_n_171_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 1 | 1 | 0 | 5.735 | 0.917 | 0.413 | True |
| job_0_n_171_id_8_beam_orig4_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 1 | 0 | 0 | 6.634 | 0.860 | 0.752 | False |
| job_0_n_171_id_9_beam_orig4_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 1 | 0 | 0 | 6.665 | 0.860 | 0.790 | False |
| job_0_n_180_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 1 | 0 | 0 | 11.439 | 0.888 | 0.541 | False |
| job_0_n_180_id_10_beam_orig5_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 1 | 1 | 0 | 5.828 | 0.910 | 0.374 | True |
| job_0_n_180_id_11_beam_orig5_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 1 | 1 | 0 | 5.859 | 0.910 | 0.418 | True |
| job_0_n_180_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 1 | 0 | 0 | 12.028 | 0.877 | 0.503 | False |
| job_0_n_180_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c02 | 79 | 1 | 0 | 0 | 8.246 | 0.854 | 0.452 | False |
| job_0_n_180_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c02 | 79 | 1 | 0 | 0 | 8.370 | 0.888 | 0.425 | False |
| job_0_n_180_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 1 | 0 | 0 | 13.330 | 0.801 | 0.402 | False |
| job_0_n_180_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 1 | 0 | 0 | 13.268 | 0.803 | 0.398 | False |
| job_0_n_180_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 1 | 1 | 0 | 4.774 | 0.940 | 0.260 | True |
| job_0_n_180_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 1 | 1 | 0 | 4.836 | 0.940 | 0.248 | True |
| job_0_n_180_id_8_beam_orig4_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 1 | 1 | 0 | 5.270 | 0.918 | 0.581 | True |
| job_0_n_180_id_9_beam_orig4_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 1 | 1 | 0 | 5.301 | 0.918 | 0.540 | True |
| job_0_n_178_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c03 | 77 | 1 | 1 | 0 | 5.456 | 0.902 | 0.288 | True |
| job_0_n_178_id_10_beam_orig5_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 1 | 0 | 0 | 5.456 | 0.897 | 0.893 | False |
| job_0_n_178_id_11_beam_orig5_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 1 | 0 | 0 | 5.549 | 0.894 | 0.896 | False |
| job_0_n_178_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_beam_c03 | 77 | 1 | 0 | 0 | 5.704 | 0.889 | 0.339 | False |
| job_0_n_178_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 1 | 0 | 0 | 5.425 | 0.897 | 0.374 | False |
| job_0_n_178_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 1 | 0 | 0 | 5.456 | 0.894 | 0.416 | False |
| job_0_n_178_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 1 | 1 | 0 | 4.712 | 0.923 | 0.594 | True |
| job_0_n_178_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 1 | 1 | 0 | 4.712 | 0.922 | 0.606 | True |
| job_0_n_178_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c03 | 77 | 1 | 1 | 0 | 5.022 | 0.924 | 0.301 | True |
| job_0_n_178_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 1 | 1 | 0 | 5.084 | 0.921 | 0.332 | True |
| job_0_n_178_id_8_beam_orig4_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 1 | 1 | 0 | 5.270 | 0.917 | 0.651 | True |
| job_0_n_178_id_9_beam_orig4_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 1 | 1 | 0 | 5.332 | 0.916 | 0.632 | True |

#### TrkA (easy) - 2 beam search - ProteinMPNN redesign  (48 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 8 | 0 | 6 | 17.608 | 0.627 | 0.730 | False |
| job_0_n_168_id_10_beam_orig5_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 8 | 1 | 1 | 5.487 | 0.917 | 0.557 | True |
| job_0_n_168_id_11_beam_orig5_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c00 | 67 | 8 | 4 | 3 | 4.774 | 0.937 | 0.513 | True |
| job_0_n_168_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 8 | 0 | 3 | 10.292 | 0.777 | 0.658 | False |
| job_0_n_168_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 8 | 0 | 7 | 21.917 | 0.808 | 0.799 | False |
| job_0_n_168_id_3_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 8 | 0 | 7 | 6.758 | 0.845 | 0.621 | False |
| job_0_n_168_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 8 | 5 | 1 | 4.960 | 0.923 | 0.334 | True |
| job_0_n_168_id_5_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 8 | 1 | 7 | 5.549 | 0.913 | 0.513 | True |
| job_0_n_168_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c00 | 67 | 8 | 0 | 1 | 9.703 | 0.850 | 0.568 | False |
| job_0_n_168_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c00 | 67 | 8 | 0 | 0 | 9.579 | 0.863 | 0.467 | False |
| job_0_n_168_id_8_beam_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c00 | 67 | 8 | 1 | 3 | 5.115 | 0.930 | 0.317 | True |
| job_0_n_168_id_9_beam_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c00 | 67 | 8 | 1 | 4 | 6.200 | 0.912 | 0.287 | True |
| job_0_n_171_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 8 | 1 | 5 | 6.231 | 0.904 | 0.414 | True |
| job_0_n_171_id_10_beam_orig5_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 8 | 8 | 1 | 5.425 | 0.931 | 0.388 | True |
| job_0_n_171_id_11_beam_orig5_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 8 | 8 | 5 | 4.588 | 0.941 | 0.434 | True |
| job_0_n_171_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 8 | 1 | 0 | 5.549 | 0.910 | 0.509 | True |
| job_0_n_171_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 8 | 2 | 6 | 4.433 | 0.937 | 0.383 | True |
| job_0_n_171_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 8 | 1 | 3 | 5.177 | 0.926 | 0.376 | True |
| job_0_n_171_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c01 | 70 | 8 | 4 | 2 | 5.673 | 0.922 | 0.539 | True |
| job_0_n_171_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c01 | 70 | 8 | 3 | 3 | 5.673 | 0.916 | 0.536 | True |
| job_0_n_171_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 8 | 1 | 2 | 6.231 | 0.924 | 0.490 | True |
| job_0_n_171_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 8 | 1 | 4 | 5.084 | 0.931 | 0.486 | True |
| job_0_n_171_id_8_beam_orig4_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_beam_c01 | 70 | 8 | 0 | 0 | 7.099 | 0.852 | 0.620 | False |
| job_0_n_171_id_9_beam_orig4_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c01 | 70 | 8 | 2 | 3 | 4.960 | 0.922 | 0.631 | True |
| job_0_n_180_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 8 | 0 | 3 | 10.013 | 0.887 | 0.667 | False |
| job_0_n_180_id_10_beam_orig5_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 8 | 0 | 2 | 6.324 | 0.899 | 0.365 | False |
| job_0_n_180_id_11_beam_orig5_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 8 | 4 | 0 | 4.743 | 0.931 | 0.414 | True |
| job_0_n_180_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 8 | 0 | 0 | 12.059 | 0.855 | 0.745 | False |
| job_0_n_180_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c02 | 79 | 8 | 0 | 1 | 7.626 | 0.865 | 0.602 | False |
| job_0_n_180_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_beam_c02 | 79 | 8 | 5 | 2 | 5.239 | 0.922 | 0.622 | True |
| job_0_n_180_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 8 | 0 | 5 | 10.354 | 0.879 | 0.452 | False |
| job_0_n_180_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 8 | 0 | 2 | 9.424 | 0.881 | 0.418 | False |
| job_0_n_180_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 8 | 8 | 7 | 4.092 | 0.950 | 0.407 | True |
| job_0_n_180_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 8 | 7 | 2 | 4.402 | 0.945 | 0.372 | True |
| job_0_n_180_id_8_beam_orig4_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c02 | 79 | 8 | 4 | 0 | 4.681 | 0.926 | 0.511 | True |
| job_0_n_180_id_9_beam_orig4_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c02 | 79 | 8 | 3 | 6 | 4.898 | 0.918 | 1.015 | True |
| job_0_n_178_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_beam_c03 | 77 | 8 | 0 | 2 | 8.618 | 0.883 | 0.657 | False |
| job_0_n_178_id_10_beam_orig5_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 8 | 7 | 7 | 4.154 | 0.939 | 0.360 | True |
| job_0_n_178_id_11_beam_orig5_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 8 | 6 | 7 | 4.402 | 0.932 | 0.364 | True |
| job_0_n_178_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_beam_c03 | 77 | 8 | 0 | 4 | 7.471 | 0.883 | 0.537 | False |
| job_0_n_178_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 8 | 4 | 7 | 4.464 | 0.932 | 0.347 | True |
| job_0_n_178_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 8 | 2 | 3 | 4.898 | 0.914 | 0.431 | True |
| job_0_n_178_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 8 | 2 | 4 | 4.743 | 0.942 | 0.323 | True |
| job_0_n_178_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 8 | 1 | 0 | 5.611 | 0.919 | 0.351 | True |
| job_0_n_178_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_beam_c03 | 77 | 8 | 2 | 3 | 6.696 | 0.917 | 0.451 | True |
| job_0_n_178_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 8 | 8 | 2 | 4.340 | 0.957 | 0.410 | True |
| job_0_n_178_id_8_beam_orig4_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_beam_c03 | 77 | 8 | 0 | 1 | 7.192 | 0.835 | 1.012 | False |
| job_0_n_178_id_9_beam_orig4_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_beam_c03 | 77 | 8 | 0 | 3 | 6.696 | 0.870 | 0.513 | False |

#### TrkA (easy) - 3 steered resampling (fk-steering) - native (self) sequence  (48 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c00 | 67 | 1 | 1 | 0 | 4.216 | 0.931 | 0.546 | True |
| job_0_n_168_id_10_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 6.231 | 0.895 | 0.516 | False |
| job_0_n_168_id_11_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c00 | 67 | 1 | 0 | 0 | 7.254 | 0.892 | 0.477 | False |
| job_0_n_168_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 1 | 1 | 0 | 4.216 | 0.932 | 0.561 | True |
| job_0_n_168_id_2_fk_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 6.820 | 0.871 | 0.293 | False |
| job_0_n_168_id_3_fk_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 6.944 | 0.873 | 0.289 | False |
| job_0_n_168_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 7.812 | 0.902 | 0.422 | False |
| job_0_n_168_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 7.812 | 0.902 | 0.422 | False |
| job_0_n_168_id_6_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c00 | 67 | 1 | 1 | 0 | 5.735 | 0.919 | 0.356 | True |
| job_0_n_168_id_7_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 1 | 1 | 0 | 5.642 | 0.922 | 0.473 | True |
| job_0_n_168_id_8_fk_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c00 | 67 | 1 | 0 | 0 | 6.045 | 0.899 | 1.013 | False |
| job_0_n_168_id_9_fk_orig4_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 1 | 0 | 0 | 5.580 | 0.894 | 1.182 | False |
| job_0_n_171_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 1 | 0 | 0 | 13.144 | 0.808 | 0.466 | False |
| job_0_n_171_id_10_fk_orig5_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 1 | 1 | 0 | 6.665 | 0.909 | 0.620 | True |
| job_0_n_171_id_11_fk_orig5_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 1 | 1 | 0 | 6.665 | 0.909 | 0.620 | True |
| job_0_n_171_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_fk_c01 | 70 | 1 | 0 | 0 | 7.440 | 0.852 | 0.610 | False |
| job_0_n_171_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 1 | 0 | 0 | 6.789 | 0.881 | 0.565 | False |
| job_0_n_171_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 1 | 0 | 0 | 6.758 | 0.881 | 0.580 | False |
| job_0_n_171_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c01 | 70 | 1 | 1 | 0 | 4.774 | 0.933 | 0.245 | True |
| job_0_n_171_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 1 | 1 | 0 | 4.464 | 0.936 | 0.367 | True |
| job_0_n_171_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c01 | 70 | 1 | 0 | 0 | 10.230 | 0.740 | 2.252 | False |
| job_0_n_171_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c01 | 70 | 1 | 0 | 0 | 10.168 | 0.737 | 2.110 | False |
| job_0_n_171_id_8_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 1 | 1 | 0 | 4.991 | 0.914 | 0.815 | True |
| job_0_n_171_id_9_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 1 | 1 | 0 | 5.022 | 0.913 | 0.826 | True |
| job_0_n_180_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 1 | 1 | 0 | 5.363 | 0.933 | 0.284 | True |
| job_0_n_180_id_10_fk_orig5_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 1 | 0 | 0 | 18.352 | 0.783 | 0.571 | False |
| job_0_n_180_id_11_fk_orig5_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 1 | 0 | 0 | 18.445 | 0.788 | 0.586 | False |
| job_0_n_180_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c02 | 79 | 1 | 1 | 0 | 5.363 | 0.932 | 0.319 | True |
| job_0_n_180_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 1 | 1 | 0 | 6.944 | 0.911 | 0.307 | True |
| job_0_n_180_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 1 | 1 | 0 | 6.138 | 0.919 | 0.373 | True |
| job_0_n_180_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 1 | 0 | 0 | 6.913 | 0.894 | 0.984 | False |
| job_0_n_180_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 1 | 1 | 0 | 5.921 | 0.909 | 0.470 | True |
| job_0_n_180_id_6_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 1 | 0 | 0 | 8.463 | 0.876 | 0.316 | False |
| job_0_n_180_id_7_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 1 | 0 | 0 | 9.083 | 0.858 | 1.629 | False |
| job_0_n_180_id_8_fk_orig4_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 1 | 0 | 0 | 7.595 | 0.895 | 0.803 | False |
| job_0_n_180_id_9_fk_orig4_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 1 | 0 | 0 | 7.595 | 0.895 | 0.803 | False |
| job_0_n_178_id_0_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 1 | 0 | 0 | 6.603 | 0.890 | 0.381 | False |
| job_0_n_178_id_10_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 5.890 | 0.892 | 1.140 | False |
| job_0_n_178_id_11_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 5.890 | 0.892 | 1.140 | False |
| job_0_n_178_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c03 | 77 | 1 | 1 | 0 | 5.704 | 0.905 | 0.304 | True |
| job_0_n_178_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 1 | 0 | 5.952 | 0.912 | 0.391 | True |
| job_0_n_178_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 1 | 0 | 5.952 | 0.912 | 0.391 | True |
| job_0_n_178_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 10.416 | 0.818 | 0.598 | False |
| job_0_n_178_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 10.416 | 0.818 | 0.598 | False |
| job_0_n_178_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 1 | 0 | 0 | 9.920 | 0.849 | 0.427 | False |
| job_0_n_178_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 1 | 0 | 0 | 5.549 | 0.896 | 0.633 | False |
| job_0_n_178_id_8_fk_orig4_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 14.632 | 0.835 | 0.696 | False |
| job_0_n_178_id_9_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c03 | 77 | 1 | 0 | 0 | 11.966 | 0.844 | 0.512 | False |

#### TrkA (easy) - 3 steered resampling (fk-steering) - ProteinMPNN redesign  (48 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c00 | 67 | 8 | 5 | 4 | 4.991 | 0.927 | 0.456 | True |
| job_0_n_168_id_10_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 7 | 5.611 | 0.885 | 0.526 | False |
| job_0_n_168_id_11_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c00 | 67 | 8 | 1 | 3 | 5.611 | 0.904 | 0.312 | True |
| job_0_n_168_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 8 | 6 | 1 | 4.836 | 0.919 | 0.514 | True |
| job_0_n_168_id_2_fk_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 1 | 5.890 | 0.869 | 0.553 | False |
| job_0_n_168_id_3_fk_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 0 | 5.425 | 0.874 | 0.709 | False |
| job_0_n_168_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 8 | 1 | 0 | 5.518 | 0.929 | 0.435 | True |
| job_0_n_168_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 3 | 8.277 | 0.890 | 0.338 | False |
| job_0_n_168_id_6_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c00 | 67 | 8 | 0 | 1 | 7.099 | 0.906 | 0.452 | False |
| job_0_n_168_id_7_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 7 | 8.246 | 0.866 | 0.503 | False |
| job_0_n_168_id_8_fk_orig4_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c00 | 67 | 8 | 0 | 2 | 5.270 | 0.900 | 0.737 | False |
| job_0_n_168_id_9_fk_orig4_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | tr_fk_c00 | 67 | 8 | 0 | 1 | 6.138 | 0.892 | 0.673 | False |
| job_0_n_171_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 8 | 0 | 4 | 6.851 | 0.869 | 0.399 | False |
| job_0_n_171_id_10_fk_orig5_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 8 | 0 | 2 | 7.440 | 0.906 | 0.344 | False |
| job_0_n_171_id_11_fk_orig5_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 8 | 0 | 5 | 9.052 | 0.873 | 0.374 | False |
| job_0_n_171_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | tr_fk_c01 | 70 | 8 | 3 | 2 | 4.464 | 0.926 | 0.645 | True |
| job_0_n_171_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 8 | 1 | 0 | 5.301 | 0.920 | 0.480 | True |
| job_0_n_171_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 8 | 2 | 2 | 5.828 | 0.901 | 0.433 | True |
| job_0_n_171_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c01 | 70 | 8 | 8 | 0 | 4.216 | 0.955 | 0.454 | True |
| job_0_n_171_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 8 | 7 | 6 | 4.278 | 0.947 | 0.393 | True |
| job_0_n_171_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c01 | 70 | 8 | 0 | 7 | 7.254 | 0.874 | 0.735 | False |
| job_0_n_171_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c01 | 70 | 8 | 0 | 1 | 6.851 | 0.857 | 0.456 | False |
| job_0_n_171_id_8_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c01 | 70 | 8 | 0 | 2 | 9.455 | 0.836 | 3.087 | False |
| job_0_n_171_id_9_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c01 | 70 | 8 | 0 | 0 | 11.935 | 0.811 | 0.940 | False |
| job_0_n_180_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 8 | 0 | 0 | 13.981 | 0.861 | 0.301 | False |
| job_0_n_180_id_10_fk_orig5_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 8 | 0 | 5 | 9.300 | 0.871 | 0.452 | False |
| job_0_n_180_id_11_fk_orig5_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 8 | 0 | 4 | 10.013 | 0.843 | 0.511 | False |
| job_0_n_180_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c02 | 79 | 8 | 0 | 3 | 11.036 | 0.886 | 0.336 | False |
| job_0_n_180_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 8 | 2 | 1 | 5.580 | 0.929 | 0.340 | True |
| job_0_n_180_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 8 | 3 | 6 | 5.921 | 0.913 | 0.427 | True |
| job_0_n_180_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 8 | 1 | 0 | 4.960 | 0.922 | 0.378 | True |
| job_0_n_180_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 8 | 3 | 0 | 5.332 | 0.905 | 0.566 | True |
| job_0_n_180_id_6_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c02 | 79 | 8 | 5 | 6 | 4.340 | 0.945 | 0.374 | True |
| job_0_n_180_id_7_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c02 | 79 | 8 | 7 | 0 | 4.650 | 0.948 | 0.385 | True |
| job_0_n_180_id_8_fk_orig4_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 8 | 0 | 1 | 8.153 | 0.872 | 0.508 | False |
| job_0_n_180_id_9_fk_orig4_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c02 | 79 | 8 | 0 | 0 | 7.781 | 0.881 | 0.636 | False |
| job_0_n_178_id_0_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 8 | 0 | 0 | 6.076 | 0.874 | 0.769 | False |
| job_0_n_178_id_10_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 0 | 6.045 | 0.898 | 1.018 | False |
| job_0_n_178_id_11_fk_orig5_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 1 | 5 | 5.642 | 0.908 | 1.224 | True |
| job_0_n_178_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | tr_fk_c03 | 77 | 8 | 4 | 3 | 5.115 | 0.914 | 0.438 | True |
| job_0_n_178_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 1 | 7 | 6.169 | 0.908 | 0.502 | True |
| job_0_n_178_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 5 | 7.285 | 0.886 | 0.542 | False |
| job_0_n_178_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 0 | 18.135 | 0.836 | 0.597 | False |
| job_0_n_178_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 2 | 17.298 | 0.833 | 0.603 | False |
| job_0_n_178_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 8 | 7 | 3 | 4.123 | 0.950 | 0.413 | True |
| job_0_n_178_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | tr_fk_c03 | 77 | 8 | 6 | 1 | 4.371 | 0.937 | 0.345 | True |
| job_0_n_178_id_8_fk_orig4_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 6 | 9.579 | 0.894 | 0.401 | False |
| job_0_n_178_id_9_fk_orig4_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_fk_c03 | 77 | 8 | 0 | 7 | 14.818 | 0.844 | 0.558 | False |

#### TrkA (easy) - 4 tree search (mcts) - native (self) sequence  (20 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br2-s300to400br4 | tr_mcts_c00 | 67 | 1 | 1 | 0 | 5.146 | 0.908 | 0.412 | True |
| job_0_n_168_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br3-s300to400br4 | tr_mcts_c00 | 67 | 1 | 1 | 0 | 4.898 | 0.945 | 0.305 | True |
| job_0_n_168_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br0-s300to400br6 | tr_mcts_c00 | 67 | 1 | 0 | 0 | 6.789 | 0.884 | 0.315 | False |
| job_0_n_168_id_3_mcts_orig3-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | tr_mcts_c00 | 67 | 1 | 1 | 0 | 5.766 | 0.910 | 0.502 | True |
| job_0_n_171_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br4-s300to400br2 | tr_mcts_c01 | 70 | 1 | 1 | 0 | 5.456 | 0.912 | 0.810 | True |
| job_0_n_171_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br4-s300to400br2 | tr_mcts_c01 | 70 | 1 | 1 | 0 | 6.355 | 0.916 | 0.707 | True |
| job_0_n_171_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br3-s300to400br5 | tr_mcts_c01 | 70 | 1 | 0 | 0 | 7.068 | 0.872 | 0.410 | False |
| job_0_n_171_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br2-s300to400br4 | tr_mcts_c01 | 70 | 1 | 1 | 0 | 4.991 | 0.925 | 0.827 | True |
| job_0_n_180_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | tr_mcts_c02 | 79 | 1 | 0 | 0 | 18.042 | 0.773 | 2.120 | False |
| job_0_n_180_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_mcts_c02 | 79 | 1 | 1 | 0 | 4.247 | 0.948 | 0.380 | True |
| job_0_n_180_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br7 | tr_mcts_c02 | 79 | 1 | 0 | 0 | 8.060 | 0.821 | 0.911 | False |
| job_0_n_180_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | tr_mcts_c02 | 79 | 1 | 1 | 0 | 4.929 | 0.921 | 0.339 | True |
| job_0_n_178_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_mcts_c03 | 77 | 1 | 1 | 0 | 6.107 | 0.917 | 0.339 | True |
| job_0_n_178_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br0-s300to400br6 | tr_mcts_c03 | 77 | 1 | 1 | 0 | 5.828 | 0.927 | 0.353 | True |
| job_0_n_178_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br1-s300to400br6 | tr_mcts_c03 | 77 | 1 | 1 | 0 | 5.053 | 0.931 | 0.265 | True |
| job_0_n_178_id_3_mcts_orig3-s0to100br2-s100to200br0-s200to300br1-s300to400br1 | tr_mcts_c03 | 77 | 1 | 0 | 0 | 5.983 | 0.887 | 0.441 | False |
| job_0_n_218_id_0_mcts_orig0-s0to100br1-s100to200br0-s200to300br0-s300to400br4 | tr_mcts_c04 | 117 | 1 | 1 | 0 | 5.611 | 0.934 | 0.524 | True |
| job_0_n_218_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br4-s300to400br0 | tr_mcts_c04 | 117 | 1 | 0 | 0 | 12.710 | 0.833 | 0.574 | False |
| job_0_n_218_id_2_mcts_orig2-s0to100br1-s100to200br2-s200to300br2-s300to400br0 | tr_mcts_c04 | 117 | 1 | 0 | 0 | 8.215 | 0.902 | 0.317 | False |
| job_0_n_218_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br6-s300to400br4 | tr_mcts_c04 | 117 | 1 | 1 | 0 | 5.301 | 0.939 | 0.335 | True |

#### TrkA (easy) - 4 tree search (mcts) - ProteinMPNN redesign  (20 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br2-s300to400br4 | tr_mcts_c00 | 67 | 8 | 0 | 2 | 7.161 | 0.879 | 0.611 | False |
| job_0_n_168_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br3-s300to400br4 | tr_mcts_c00 | 67 | 8 | 4 | 7 | 4.836 | 0.946 | 0.332 | True |
| job_0_n_168_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br0-s300to400br6 | tr_mcts_c00 | 67 | 8 | 0 | 0 | 6.696 | 0.857 | 0.733 | False |
| job_0_n_168_id_3_mcts_orig3-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | tr_mcts_c00 | 67 | 8 | 2 | 1 | 6.076 | 0.915 | 0.455 | True |
| job_0_n_171_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br4-s300to400br2 | tr_mcts_c01 | 70 | 8 | 0 | 7 | 6.634 | 0.832 | 0.641 | False |
| job_0_n_171_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br4-s300to400br2 | tr_mcts_c01 | 70 | 8 | 3 | 7 | 5.611 | 0.920 | 0.440 | True |
| job_0_n_171_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br3-s300to400br5 | tr_mcts_c01 | 70 | 8 | 0 | 4 | 20.119 | 0.806 | 0.594 | False |
| job_0_n_171_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br2-s300to400br4 | tr_mcts_c01 | 70 | 8 | 8 | 7 | 4.278 | 0.941 | 0.559 | True |
| job_0_n_180_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | tr_mcts_c02 | 79 | 8 | 0 | 3 | 15.810 | 0.830 | 0.478 | False |
| job_0_n_180_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | tr_mcts_c02 | 79 | 8 | 8 | 3 | 4.495 | 0.942 | 0.411 | True |
| job_0_n_180_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br7 | tr_mcts_c02 | 79 | 8 | 0 | 2 | 7.192 | 0.842 | 1.167 | False |
| job_0_n_180_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | tr_mcts_c02 | 79 | 8 | 7 | 7 | 4.216 | 0.939 | 0.359 | True |
| job_0_n_178_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | tr_mcts_c03 | 77 | 8 | 5 | 6 | 5.146 | 0.924 | 0.798 | True |
| job_0_n_178_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br0-s300to400br6 | tr_mcts_c03 | 77 | 8 | 1 | 0 | 5.797 | 0.939 | 0.485 | True |
| job_0_n_178_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br1-s300to400br6 | tr_mcts_c03 | 77 | 8 | 8 | 6 | 5.022 | 0.942 | 0.413 | True |
| job_0_n_178_id_3_mcts_orig3-s0to100br2-s100to200br0-s200to300br1-s300to400br1 | tr_mcts_c03 | 77 | 8 | 2 | 6 | 5.208 | 0.925 | 0.375 | True |
| job_0_n_218_id_0_mcts_orig0-s0to100br1-s100to200br0-s200to300br0-s300to400br4 | tr_mcts_c04 | 117 | 8 | 0 | 1 | 8.649 | 0.922 | 0.593 | False |
| job_0_n_218_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br4-s300to400br0 | tr_mcts_c04 | 117 | 8 | 0 | 3 | 23.622 | 0.871 | 0.524 | False |
| job_0_n_218_id_2_mcts_orig2-s0to100br1-s100to200br2-s200to300br2-s300to400br0 | tr_mcts_c04 | 117 | 8 | 2 | 3 | 5.456 | 0.940 | 0.581 | True |
| job_0_n_218_id_3_mcts_orig3-s0to100br1-s100to200br0-s200to300br6-s300to400br4 | tr_mcts_c04 | 117 | 8 | 5 | 0 | 6.138 | 0.941 | 0.464 | True |

#### TrkA (easy) - 5 model-seeded refinement, repo-internal variant - native (self) sequence  (78 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_single_orig0 | tr_refine_c00 | 67 | 1 | 0 | 0 | 9.052 | 0.858 | 0.070 | False |
| job_0_n_168_id_1_single_orig1 | tr_refine_c00 | 67 | 1 | 0 | 0 | 5.890 | 0.883 | 0.065 | False |
| job_0_n_168_id_2_single_orig2 | tr_refine_c00 | 67 | 1 | 0 | 0 | 17.732 | 0.785 | 0.180 | False |
| job_0_n_168_id_3_single_orig3 | tr_refine_c00 | 67 | 1 | 0 | 0 | 20.026 | 0.560 | 1.349 | False |
| job_0_n_168_id_4_single_orig4 | tr_refine_c00 | 67 | 1 | 1 | 0 | 5.983 | 0.905 | 0.137 | True |
| job_0_n_168_id_5_single_orig5 | tr_refine_c00 | 67 | 1 | 0 | 0 | 12.741 | 0.820 | 0.072 | False |
| job_0_n_171_id_0_single_orig0 | tr_refine_c01 | 70 | 1 | 0 | 0 | 23.033 | 0.786 | 0.090 | False |
| job_0_n_171_id_1_single_orig1 | tr_refine_c01 | 70 | 1 | 0 | 0 | 17.391 | 0.811 | 0.035 | False |
| job_0_n_171_id_2_single_orig2 | tr_refine_c01 | 70 | 1 | 0 | 0 | 7.812 | 0.844 | 0.180 | False |
| job_0_n_171_id_3_single_orig3 | tr_refine_c01 | 70 | 1 | 0 | 0 | 6.417 | 0.891 | 0.069 | False |
| job_0_n_171_id_4_single_orig4 | tr_refine_c01 | 70 | 1 | 0 | 0 | 18.383 | 0.723 | 0.127 | False |
| job_0_n_171_id_5_single_orig5 | tr_refine_c01 | 70 | 1 | 1 | 0 | 4.898 | 0.916 | 0.050 | True |
| job_0_n_180_id_0_single_orig0 | tr_refine_c02 | 79 | 1 | 0 | 0 | 6.572 | 0.865 | 0.117 | False |
| job_0_n_180_id_1_single_orig1 | tr_refine_c02 | 79 | 1 | 0 | 0 | 10.323 | 0.795 | 0.093 | False |
| job_0_n_180_id_2_single_orig2 | tr_refine_c02 | 79 | 1 | 0 | 0 | 12.028 | 0.852 | 0.070 | False |
| job_0_n_180_id_3_single_orig3 | tr_refine_c02 | 79 | 1 | 0 | 0 | 10.912 | 0.793 | 0.061 | False |
| job_0_n_180_id_4_single_orig4 | tr_refine_c02 | 79 | 1 | 0 | 0 | 8.246 | 0.909 | 0.053 | False |
| job_0_n_180_id_5_single_orig5 | tr_refine_c02 | 79 | 1 | 1 | 0 | 5.425 | 0.915 | 0.070 | True |
| job_0_n_178_id_0_single_orig0 | tr_refine_c03 | 77 | 1 | 0 | 0 | 19.251 | 0.804 | 0.083 | False |
| job_0_n_178_id_1_single_orig1 | tr_refine_c03 | 77 | 1 | 1 | 0 | 4.557 | 0.921 | 0.069 | True |
| job_0_n_178_id_2_single_orig2 | tr_refine_c03 | 77 | 1 | 1 | 0 | 4.774 | 0.926 | 0.073 | True |
| job_0_n_178_id_3_single_orig3 | tr_refine_c03 | 77 | 1 | 0 | 0 | 11.005 | 0.894 | 0.082 | False |
| job_0_n_178_id_4_single_orig4 | tr_refine_c03 | 77 | 1 | 0 | 0 | 17.484 | 0.798 | 0.101 | False |
| job_0_n_178_id_5_single_orig5 | tr_refine_c03 | 77 | 1 | 0 | 0 | 14.880 | 0.839 | 0.076 | False |
| job_0_n_218_id_0_single_orig0 | tr_refine_c04 | 117 | 1 | 0 | 0 | 16.616 | 0.863 | 0.130 | False |
| job_0_n_218_id_1_single_orig1 | tr_refine_c04 | 117 | 1 | 1 | 0 | 5.239 | 0.929 | 0.080 | True |
| job_0_n_218_id_2_single_orig2 | tr_refine_c04 | 117 | 1 | 0 | 0 | 16.182 | 0.890 | 0.078 | False |
| job_0_n_218_id_3_single_orig3 | tr_refine_c04 | 117 | 1 | 0 | 0 | 19.034 | 0.793 | 0.130 | False |
| job_0_n_218_id_4_single_orig4 | tr_refine_c04 | 117 | 1 | 0 | 0 | 18.941 | 0.881 | 0.106 | False |
| job_0_n_218_id_5_single_orig5 | tr_refine_c04 | 117 | 1 | 0 | 0 | 22.847 | 0.852 | 0.092 | False |
| job_0_n_155_id_0_single_orig0 | tr_refine_c05 | 54 | 1 | 0 | 0 | 10.044 | 0.853 | 0.130 | False |
| job_0_n_155_id_1_single_orig1 | tr_refine_c05 | 54 | 1 | 0 | 0 | 4.991 | 0.899 | 0.037 | False |
| job_0_n_155_id_2_single_orig2 | tr_refine_c05 | 54 | 1 | 0 | 0 | 7.564 | 0.768 | 0.337 | False |
| job_0_n_155_id_3_single_orig3 | tr_refine_c05 | 54 | 1 | 1 | 0 | 4.681 | 0.924 | 0.063 | True |
| job_0_n_155_id_4_single_orig4 | tr_refine_c05 | 54 | 1 | 0 | 0 | 15.841 | 0.711 | 0.081 | False |
| job_0_n_155_id_5_single_orig5 | tr_refine_c05 | 54 | 1 | 0 | 0 | 15.283 | 0.737 | 0.154 | False |
| job_0_n_160_id_0_single_orig0 | tr_refine_c06 | 59 | 1 | 0 | 0 | 21.018 | 0.710 | 0.084 | False |
| job_0_n_160_id_1_single_orig1 | tr_refine_c06 | 59 | 1 | 0 | 0 | 16.492 | 0.754 | 0.135 | False |
| job_0_n_160_id_2_single_orig2 | tr_refine_c06 | 59 | 1 | 0 | 0 | 9.796 | 0.707 | 0.820 | False |
| job_0_n_160_id_3_single_orig3 | tr_refine_c06 | 59 | 1 | 0 | 0 | 14.973 | 0.791 | 0.077 | False |
| job_0_n_160_id_4_single_orig4 | tr_refine_c06 | 59 | 1 | 0 | 0 | 16.151 | 0.762 | 0.150 | False |
| job_0_n_160_id_5_single_orig5 | tr_refine_c06 | 59 | 1 | 0 | 0 | 14.818 | 0.760 | 0.075 | False |
| job_0_n_166_id_0_single_orig0 | tr_refine_c07 | 65 | 1 | 1 | 0 | 4.464 | 0.933 | 0.059 | True |
| job_0_n_166_id_1_single_orig1 | tr_refine_c07 | 65 | 1 | 0 | 0 | 8.463 | 0.844 | 0.080 | False |
| job_0_n_166_id_2_single_orig2 | tr_refine_c07 | 65 | 1 | 1 | 0 | 5.487 | 0.921 | 0.041 | True |
| job_0_n_166_id_3_single_orig3 | tr_refine_c07 | 65 | 1 | 0 | 0 | 16.337 | 0.751 | 0.071 | False |
| job_0_n_166_id_4_single_orig4 | tr_refine_c07 | 65 | 1 | 0 | 0 | 9.207 | 0.875 | 0.059 | False |
| job_0_n_166_id_5_single_orig5 | tr_refine_c07 | 65 | 1 | 0 | 0 | 10.633 | 0.841 | 0.079 | False |
| job_0_n_189_id_0_single_orig0 | tr_refine_c08 | 88 | 1 | 0 | 0 | 17.918 | 0.787 | 0.132 | False |
| job_0_n_189_id_1_single_orig1 | tr_refine_c08 | 88 | 1 | 0 | 0 | 17.515 | 0.824 | 0.125 | False |
| job_0_n_189_id_2_single_orig2 | tr_refine_c08 | 88 | 1 | 0 | 0 | 5.301 | 0.899 | 0.165 | False |
| job_0_n_189_id_3_single_orig3 | tr_refine_c08 | 88 | 1 | 0 | 0 | 8.060 | 0.871 | 0.102 | False |
| job_0_n_189_id_4_single_orig4 | tr_refine_c08 | 88 | 1 | 0 | 0 | 8.897 | 0.783 | 0.917 | False |
| job_0_n_189_id_5_single_orig5 | tr_refine_c08 | 88 | 1 | 0 | 0 | 6.572 | 0.856 | 0.132 | False |
| job_0_n_197_id_0_single_orig0 | tr_refine_c09 | 96 | 1 | 0 | 0 | 21.545 | 0.830 | 0.127 | False |
| job_0_n_197_id_1_single_orig1 | tr_refine_c09 | 96 | 1 | 0 | 0 | 19.964 | 0.814 | 0.137 | False |
| job_0_n_197_id_2_single_orig2 | tr_refine_c09 | 96 | 1 | 0 | 0 | 20.956 | 0.826 | 0.122 | False |
| job_0_n_197_id_3_single_orig3 | tr_refine_c09 | 96 | 1 | 0 | 0 | 20.987 | 0.831 | 0.135 | False |
| job_0_n_197_id_4_single_orig4 | tr_refine_c09 | 96 | 1 | 1 | 0 | 4.774 | 0.944 | 0.073 | True |
| job_0_n_197_id_5_single_orig5 | tr_refine_c09 | 96 | 1 | 0 | 0 | 20.181 | 0.830 | 0.132 | False |
| job_0_n_164_id_0_single_orig0 | tr_refine_c10 | 63 | 1 | 0 | 0 | 9.021 | 0.803 | 0.132 | False |
| job_0_n_164_id_1_single_orig1 | tr_refine_c10 | 63 | 1 | 0 | 0 | 13.857 | 0.778 | 0.096 | False |
| job_0_n_164_id_2_single_orig2 | tr_refine_c10 | 63 | 1 | 0 | 0 | 8.060 | 0.854 | 0.061 | False |
| job_0_n_164_id_3_single_orig3 | tr_refine_c10 | 63 | 1 | 1 | 0 | 3.968 | 0.955 | 0.199 | True |
| job_0_n_164_id_4_single_orig4 | tr_refine_c10 | 63 | 1 | 1 | 0 | 5.611 | 0.940 | 0.044 | True |
| job_0_n_164_id_5_single_orig5 | tr_refine_c10 | 63 | 1 | 0 | 0 | 6.975 | 0.825 | 0.237 | False |
| job_0_n_186_id_0_single_orig0 | tr_refine_c11 | 85 | 1 | 0 | 0 | 18.538 | 0.793 | 0.077 | False |
| job_0_n_186_id_1_single_orig1 | tr_refine_c11 | 85 | 1 | 0 | 0 | 18.600 | 0.830 | 0.312 | False |
| job_0_n_186_id_2_single_orig2 | tr_refine_c11 | 85 | 1 | 0 | 0 | 6.138 | 0.898 | 0.090 | False |
| job_0_n_186_id_3_single_orig3 | tr_refine_c11 | 85 | 1 | 0 | 0 | 9.920 | 0.840 | 0.099 | False |
| job_0_n_186_id_4_single_orig4 | tr_refine_c11 | 85 | 1 | 0 | 0 | 15.965 | 0.861 | 0.055 | False |
| job_0_n_186_id_5_single_orig5 | tr_refine_c11 | 85 | 1 | 0 | 0 | 5.921 | 0.892 | 0.085 | False |
| job_0_n_168_id_0_single_orig0 | tr_refine_c12 | 67 | 1 | 0 | 0 | 15.717 | 0.742 | 0.094 | False |
| job_0_n_168_id_1_single_orig1 | tr_refine_c12 | 67 | 1 | 0 | 0 | 9.331 | 0.846 | 0.290 | False |
| job_0_n_168_id_2_single_orig2 | tr_refine_c12 | 67 | 1 | 0 | 0 | 6.200 | 0.892 | 0.065 | False |
| job_0_n_168_id_3_single_orig3 | tr_refine_c12 | 67 | 1 | 0 | 0 | 9.951 | 0.834 | 0.080 | False |
| job_0_n_168_id_4_single_orig4 | tr_refine_c12 | 67 | 1 | 0 | 0 | 7.161 | 0.859 | 0.105 | False |
| job_0_n_168_id_5_single_orig5 | tr_refine_c12 | 67 | 1 | 0 | 0 | 16.678 | 0.610 | 0.218 | False |

#### TrkA (easy) - 5 model-seeded refinement, repo-internal variant - ProteinMPNN redesign  (78 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_168_id_0_single_orig0 | tr_refine_c00 | 67 | 8 | 1 | 0 | 6.603 | 0.905 | 0.336 | True |
| job_0_n_168_id_1_single_orig1 | tr_refine_c00 | 67 | 8 | 0 | 0 | 8.835 | 0.846 | 0.699 | False |
| job_0_n_168_id_2_single_orig2 | tr_refine_c00 | 67 | 8 | 0 | 7 | 8.773 | 0.840 | 0.479 | False |
| job_0_n_168_id_3_single_orig3 | tr_refine_c00 | 67 | 8 | 0 | 4 | 19.282 | 0.612 | 1.360 | False |
| job_0_n_168_id_4_single_orig4 | tr_refine_c00 | 67 | 8 | 8 | 3 | 4.123 | 0.951 | 0.287 | True |
| job_0_n_168_id_5_single_orig5 | tr_refine_c00 | 67 | 8 | 5 | 2 | 4.247 | 0.931 | 0.383 | True |
| job_0_n_171_id_0_single_orig0 | tr_refine_c01 | 70 | 8 | 0 | 7 | 18.383 | 0.805 | 0.297 | False |
| job_0_n_171_id_1_single_orig1 | tr_refine_c01 | 70 | 8 | 0 | 4 | 11.470 | 0.851 | 0.364 | False |
| job_0_n_171_id_2_single_orig2 | tr_refine_c01 | 70 | 8 | 0 | 1 | 7.440 | 0.858 | 0.441 | False |
| job_0_n_171_id_3_single_orig3 | tr_refine_c01 | 70 | 8 | 0 | 5 | 13.826 | 0.823 | 0.331 | False |
| job_0_n_171_id_4_single_orig4 | tr_refine_c01 | 70 | 8 | 0 | 7 | 5.549 | 0.887 | 0.505 | False |
| job_0_n_171_id_5_single_orig5 | tr_refine_c01 | 70 | 8 | 0 | 6 | 9.641 | 0.850 | 0.561 | False |
| job_0_n_180_id_0_single_orig0 | tr_refine_c02 | 79 | 8 | 5 | 7 | 5.053 | 0.922 | 0.374 | True |
| job_0_n_180_id_1_single_orig1 | tr_refine_c02 | 79 | 8 | 1 | 4 | 6.262 | 0.902 | 0.665 | True |
| job_0_n_180_id_2_single_orig2 | tr_refine_c02 | 79 | 8 | 0 | 6 | 11.222 | 0.864 | 0.363 | False |
| job_0_n_180_id_3_single_orig3 | tr_refine_c02 | 79 | 8 | 0 | 5 | 13.578 | 0.850 | 0.611 | False |
| job_0_n_180_id_4_single_orig4 | tr_refine_c02 | 79 | 8 | 0 | 3 | 7.099 | 0.932 | 0.363 | False |
| job_0_n_180_id_5_single_orig5 | tr_refine_c02 | 79 | 8 | 1 | 2 | 5.487 | 0.901 | 0.409 | True |
| job_0_n_178_id_0_single_orig0 | tr_refine_c03 | 77 | 8 | 0 | 5 | 15.965 | 0.796 | 0.539 | False |
| job_0_n_178_id_1_single_orig1 | tr_refine_c03 | 77 | 8 | 8 | 3 | 4.154 | 0.935 | 0.286 | True |
| job_0_n_178_id_2_single_orig2 | tr_refine_c03 | 77 | 8 | 8 | 2 | 4.309 | 0.951 | 0.422 | True |
| job_0_n_178_id_3_single_orig3 | tr_refine_c03 | 77 | 8 | 0 | 5 | 7.936 | 0.888 | 0.411 | False |
| job_0_n_178_id_4_single_orig4 | tr_refine_c03 | 77 | 8 | 0 | 3 | 8.618 | 0.836 | 0.541 | False |
| job_0_n_178_id_5_single_orig5 | tr_refine_c03 | 77 | 8 | 0 | 1 | 8.463 | 0.891 | 0.500 | False |
| job_0_n_218_id_0_single_orig0 | tr_refine_c04 | 117 | 8 | 0 | 5 | 23.808 | 0.791 | 0.930 | False |
| job_0_n_218_id_1_single_orig1 | tr_refine_c04 | 117 | 8 | 5 | 2 | 4.557 | 0.940 | 0.643 | True |
| job_0_n_218_id_2_single_orig2 | tr_refine_c04 | 117 | 8 | 0 | 6 | 10.695 | 0.928 | 0.339 | False |
| job_0_n_218_id_3_single_orig3 | tr_refine_c04 | 117 | 8 | 0 | 3 | 16.337 | 0.851 | 0.414 | False |
| job_0_n_218_id_4_single_orig4 | tr_refine_c04 | 117 | 8 | 0 | 7 | 7.533 | 0.940 | 0.506 | False |
| job_0_n_218_id_5_single_orig5 | tr_refine_c04 | 117 | 8 | 0 | 4 | 24.056 | 0.854 | 0.410 | False |
| job_0_n_155_id_0_single_orig0 | tr_refine_c05 | 54 | 8 | 0 | 5 | 7.533 | 0.917 | 0.398 | False |
| job_0_n_155_id_1_single_orig1 | tr_refine_c05 | 54 | 8 | 8 | 1 | 4.154 | 0.946 | 0.414 | True |
| job_0_n_155_id_2_single_orig2 | tr_refine_c05 | 54 | 8 | 0 | 2 | 6.603 | 0.825 | 1.314 | False |
| job_0_n_155_id_3_single_orig3 | tr_refine_c05 | 54 | 8 | 1 | 1 | 4.774 | 0.920 | 0.620 | True |
| job_0_n_155_id_4_single_orig4 | tr_refine_c05 | 54 | 8 | 0 | 3 | 5.115 | 0.894 | 0.671 | False |
| job_0_n_155_id_5_single_orig5 | tr_refine_c05 | 54 | 8 | 0 | 6 | 7.502 | 0.857 | 0.343 | False |
| job_0_n_160_id_0_single_orig0 | tr_refine_c06 | 59 | 8 | 0 | 0 | 10.044 | 0.837 | 0.421 | False |
| job_0_n_160_id_1_single_orig1 | tr_refine_c06 | 59 | 8 | 0 | 5 | 15.810 | 0.803 | 0.565 | False |
| job_0_n_160_id_2_single_orig2 | tr_refine_c06 | 59 | 8 | 0 | 3 | 10.168 | 0.737 | 0.861 | False |
| job_0_n_160_id_3_single_orig3 | tr_refine_c06 | 59 | 8 | 0 | 0 | 14.353 | 0.819 | 0.643 | False |
| job_0_n_160_id_4_single_orig4 | tr_refine_c06 | 59 | 8 | 0 | 6 | 6.262 | 0.881 | 0.371 | False |
| job_0_n_160_id_5_single_orig5 | tr_refine_c06 | 59 | 8 | 0 | 7 | 12.927 | 0.813 | 0.533 | False |
| job_0_n_166_id_0_single_orig0 | tr_refine_c07 | 65 | 8 | 5 | 4 | 4.557 | 0.935 | 0.420 | True |
| job_0_n_166_id_1_single_orig1 | tr_refine_c07 | 65 | 8 | 0 | 7 | 5.611 | 0.899 | 0.441 | False |
| job_0_n_166_id_2_single_orig2 | tr_refine_c07 | 65 | 8 | 4 | 5 | 3.906 | 0.948 | 0.387 | True |
| job_0_n_166_id_3_single_orig3 | tr_refine_c07 | 65 | 8 | 0 | 0 | 14.260 | 0.773 | 0.355 | False |
| job_0_n_166_id_4_single_orig4 | tr_refine_c07 | 65 | 8 | 2 | 2 | 5.797 | 0.925 | 0.416 | True |
| job_0_n_166_id_5_single_orig5 | tr_refine_c07 | 65 | 8 | 1 | 4 | 5.363 | 0.902 | 0.574 | True |
| job_0_n_189_id_0_single_orig0 | tr_refine_c08 | 88 | 8 | 0 | 4 | 9.982 | 0.881 | 0.402 | False |
| job_0_n_189_id_1_single_orig1 | tr_refine_c08 | 88 | 8 | 0 | 3 | 15.066 | 0.851 | 0.967 | False |
| job_0_n_189_id_2_single_orig2 | tr_refine_c08 | 88 | 8 | 1 | 7 | 5.425 | 0.910 | 0.464 | True |
| job_0_n_189_id_3_single_orig3 | tr_refine_c08 | 88 | 8 | 0 | 4 | 6.603 | 0.872 | 0.400 | False |
| job_0_n_189_id_4_single_orig4 | tr_refine_c08 | 88 | 8 | 0 | 2 | 17.360 | 0.740 | 0.954 | False |
| job_0_n_189_id_5_single_orig5 | tr_refine_c08 | 88 | 8 | 0 | 1 | 5.859 | 0.873 | 0.353 | False |
| job_0_n_197_id_0_single_orig0 | tr_refine_c09 | 96 | 8 | 0 | 4 | 16.585 | 0.835 | 0.793 | False |
| job_0_n_197_id_1_single_orig1 | tr_refine_c09 | 96 | 8 | 0 | 3 | 12.772 | 0.853 | 0.653 | False |
| job_0_n_197_id_2_single_orig2 | tr_refine_c09 | 96 | 8 | 0 | 2 | 16.988 | 0.823 | 0.552 | False |
| job_0_n_197_id_3_single_orig3 | tr_refine_c09 | 96 | 8 | 0 | 3 | 16.554 | 0.795 | 0.739 | False |
| job_0_n_197_id_4_single_orig4 | tr_refine_c09 | 96 | 8 | 8 | 3 | 4.464 | 0.959 | 0.260 | True |
| job_0_n_197_id_5_single_orig5 | tr_refine_c09 | 96 | 8 | 0 | 2 | 14.694 | 0.816 | 0.675 | False |
| job_0_n_164_id_0_single_orig0 | tr_refine_c10 | 63 | 8 | 0 | 4 | 6.355 | 0.839 | 1.263 | False |
| job_0_n_164_id_1_single_orig1 | tr_refine_c10 | 63 | 8 | 2 | 1 | 6.479 | 0.904 | 0.348 | True |
| job_0_n_164_id_2_single_orig2 | tr_refine_c10 | 63 | 8 | 0 | 5 | 7.223 | 0.869 | 0.642 | False |
| job_0_n_164_id_3_single_orig3 | tr_refine_c10 | 63 | 8 | 8 | 5 | 3.937 | 0.954 | 0.222 | True |
| job_0_n_164_id_4_single_orig4 | tr_refine_c10 | 63 | 8 | 7 | 0 | 4.464 | 0.946 | 0.307 | True |
| job_0_n_164_id_5_single_orig5 | tr_refine_c10 | 63 | 8 | 1 | 0 | 4.836 | 0.924 | 0.464 | True |
| job_0_n_186_id_0_single_orig0 | tr_refine_c11 | 85 | 8 | 5 | 0 | 5.611 | 0.930 | 0.231 | True |
| job_0_n_186_id_1_single_orig1 | tr_refine_c11 | 85 | 8 | 0 | 5 | 18.817 | 0.773 | 0.484 | False |
| job_0_n_186_id_2_single_orig2 | tr_refine_c11 | 85 | 8 | 0 | 3 | 8.153 | 0.887 | 0.346 | False |
| job_0_n_186_id_3_single_orig3 | tr_refine_c11 | 85 | 8 | 0 | 7 | 7.936 | 0.864 | 0.525 | False |
| job_0_n_186_id_4_single_orig4 | tr_refine_c11 | 85 | 8 | 0 | 3 | 14.849 | 0.816 | 0.373 | False |
| job_0_n_186_id_5_single_orig5 | tr_refine_c11 | 85 | 8 | 1 | 1 | 5.890 | 0.908 | 0.567 | True |
| job_0_n_168_id_0_single_orig0 | tr_refine_c12 | 67 | 8 | 0 | 5 | 10.075 | 0.854 | 0.353 | False |
| job_0_n_168_id_1_single_orig1 | tr_refine_c12 | 67 | 8 | 0 | 1 | 9.641 | 0.814 | 0.658 | False |
| job_0_n_168_id_2_single_orig2 | tr_refine_c12 | 67 | 8 | 0 | 5 | 6.045 | 0.884 | 0.375 | False |
| job_0_n_168_id_3_single_orig3 | tr_refine_c12 | 67 | 8 | 0 | 7 | 8.959 | 0.892 | 0.448 | False |
| job_0_n_168_id_4_single_orig4 | tr_refine_c12 | 67 | 8 | 4 | 2 | 4.619 | 0.912 | 0.412 | True |
| job_0_n_168_id_5_single_orig5 | tr_refine_c12 | 67 | 8 | 0 | 4 | 13.144 | 0.788 | 0.625 | False |


</details>

<details><summary>IFNAR2</summary>

#### IFNAR2 (medium) - 1 independent sampling - native (self) sequence  (112 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_single_orig0 | ir_indep_c00 | 75 | 1 | 0 | 0 | 5.642 | 0.898 | 0.352 | False |
| job_0_n_178_id_10_single_orig10 | ir_indep_c00 | 75 | 1 | 1 | 0 | 4.960 | 0.943 | 0.284 | True |
| job_0_n_178_id_11_single_orig11 | ir_indep_c00 | 75 | 1 | 0 | 0 | 24.242 | 0.769 | 0.674 | False |
| job_0_n_178_id_12_single_orig12 | ir_indep_c00 | 75 | 1 | 0 | 0 | 22.351 | 0.833 | 0.332 | False |
| job_0_n_178_id_13_single_orig13 | ir_indep_c00 | 75 | 1 | 1 | 0 | 6.169 | 0.917 | 0.496 | True |
| job_0_n_178_id_14_single_orig14 | ir_indep_c00 | 75 | 1 | 0 | 0 | 10.974 | 0.812 | 1.628 | False |
| job_0_n_178_id_15_single_orig15 | ir_indep_c00 | 75 | 1 | 0 | 0 | 22.568 | 0.767 | 0.415 | False |
| job_0_n_178_id_1_single_orig1 | ir_indep_c00 | 75 | 1 | 0 | 0 | 13.299 | 0.837 | 0.489 | False |
| job_0_n_178_id_2_single_orig2 | ir_indep_c00 | 75 | 1 | 0 | 0 | 7.285 | 0.849 | 0.479 | False |
| job_0_n_178_id_3_single_orig3 | ir_indep_c00 | 75 | 1 | 0 | 0 | 17.732 | 0.733 | 0.762 | False |
| job_0_n_178_id_4_single_orig4 | ir_indep_c00 | 75 | 1 | 1 | 0 | 5.549 | 0.903 | 0.341 | True |
| job_0_n_178_id_5_single_orig5 | ir_indep_c00 | 75 | 1 | 0 | 0 | 12.059 | 0.794 | 0.421 | False |
| job_0_n_178_id_6_single_orig6 | ir_indep_c00 | 75 | 1 | 0 | 0 | 25.730 | 0.704 | 0.866 | False |
| job_0_n_178_id_7_single_orig7 | ir_indep_c00 | 75 | 1 | 0 | 0 | 23.591 | 0.765 | 0.429 | False |
| job_0_n_178_id_8_single_orig8 | ir_indep_c00 | 75 | 1 | 0 | 0 | 6.107 | 0.899 | 0.483 | False |
| job_0_n_178_id_9_single_orig9 | ir_indep_c00 | 75 | 1 | 1 | 0 | 6.324 | 0.901 | 0.520 | True |
| job_0_n_220_id_0_single_orig0 | ir_indep_c01 | 117 | 1 | 1 | 0 | 5.053 | 0.934 | 0.399 | True |
| job_0_n_220_id_10_single_orig10 | ir_indep_c01 | 117 | 1 | 0 | 0 | 26.784 | 0.842 | 1.137 | False |
| job_0_n_220_id_11_single_orig11 | ir_indep_c01 | 117 | 1 | 0 | 0 | 6.944 | 0.889 | 0.511 | False |
| job_0_n_220_id_12_single_orig12 | ir_indep_c01 | 117 | 1 | 0 | 0 | 21.669 | 0.847 | 0.412 | False |
| job_0_n_220_id_13_single_orig13 | ir_indep_c01 | 117 | 1 | 0 | 0 | 22.413 | 0.811 | 0.428 | False |
| job_0_n_220_id_14_single_orig14 | ir_indep_c01 | 117 | 1 | 0 | 0 | 25.482 | 0.800 | 0.402 | False |
| job_0_n_220_id_15_single_orig15 | ir_indep_c01 | 117 | 1 | 0 | 0 | 27.063 | 0.754 | 0.741 | False |
| job_0_n_220_id_1_single_orig1 | ir_indep_c01 | 117 | 1 | 0 | 0 | 6.014 | 0.900 | 0.637 | False |
| job_0_n_220_id_2_single_orig2 | ir_indep_c01 | 117 | 1 | 1 | 0 | 5.797 | 0.927 | 0.341 | True |
| job_0_n_220_id_3_single_orig3 | ir_indep_c01 | 117 | 1 | 0 | 0 | 25.451 | 0.849 | 0.684 | False |
| job_0_n_220_id_4_single_orig4 | ir_indep_c01 | 117 | 1 | 0 | 0 | 27.125 | 0.854 | 0.451 | False |
| job_0_n_220_id_5_single_orig5 | ir_indep_c01 | 117 | 1 | 0 | 0 | 8.587 | 0.834 | 0.541 | False |
| job_0_n_220_id_6_single_orig6 | ir_indep_c01 | 117 | 1 | 0 | 0 | 26.195 | 0.767 | 4.915 | False |
| job_0_n_220_id_7_single_orig7 | ir_indep_c01 | 117 | 1 | 0 | 0 | 27.714 | 0.873 | 0.531 | False |
| job_0_n_220_id_8_single_orig8 | ir_indep_c01 | 117 | 1 | 1 | 0 | 5.053 | 0.931 | 0.426 | True |
| job_0_n_220_id_9_single_orig9 | ir_indep_c01 | 117 | 1 | 1 | 0 | 5.363 | 0.942 | 0.461 | True |
| job_0_n_201_id_0_single_orig0 | ir_indep_c02 | 98 | 1 | 0 | 0 | 26.815 | 0.836 | 0.339 | False |
| job_0_n_201_id_10_single_orig10 | ir_indep_c02 | 98 | 1 | 0 | 0 | 7.719 | 0.928 | 0.280 | False |
| job_0_n_201_id_11_single_orig11 | ir_indep_c02 | 98 | 1 | 0 | 0 | 8.370 | 0.797 | 1.325 | False |
| job_0_n_201_id_12_single_orig12 | ir_indep_c02 | 98 | 1 | 0 | 0 | 8.928 | 0.924 | 1.357 | False |
| job_0_n_201_id_13_single_orig13 | ir_indep_c02 | 98 | 1 | 0 | 0 | 17.329 | 0.841 | 0.375 | False |
| job_0_n_201_id_14_single_orig14 | ir_indep_c02 | 98 | 1 | 0 | 0 | 7.316 | 0.885 | 0.452 | False |
| job_0_n_201_id_15_single_orig15 | ir_indep_c02 | 98 | 1 | 0 | 0 | 10.850 | 0.865 | 0.482 | False |
| job_0_n_201_id_1_single_orig1 | ir_indep_c02 | 98 | 1 | 0 | 0 | 7.316 | 0.845 | 0.893 | False |
| job_0_n_201_id_2_single_orig2 | ir_indep_c02 | 98 | 1 | 0 | 0 | 23.498 | 0.762 | 0.721 | False |
| job_0_n_201_id_3_single_orig3 | ir_indep_c02 | 98 | 1 | 0 | 0 | 21.514 | 0.803 | 0.576 | False |
| job_0_n_201_id_4_single_orig4 | ir_indep_c02 | 98 | 1 | 0 | 0 | 22.878 | 0.741 | 1.052 | False |
| job_0_n_201_id_5_single_orig5 | ir_indep_c02 | 98 | 1 | 0 | 0 | 23.560 | 0.781 | 0.469 | False |
| job_0_n_201_id_6_single_orig6 | ir_indep_c02 | 98 | 1 | 0 | 0 | 9.734 | 0.897 | 0.407 | False |
| job_0_n_201_id_7_single_orig7 | ir_indep_c02 | 98 | 1 | 0 | 0 | 7.316 | 0.888 | 1.047 | False |
| job_0_n_201_id_8_single_orig8 | ir_indep_c02 | 98 | 1 | 0 | 0 | 23.653 | 0.763 | 0.745 | False |
| job_0_n_201_id_9_single_orig9 | ir_indep_c02 | 98 | 1 | 0 | 0 | 16.182 | 0.816 | 0.388 | False |
| job_0_n_278_id_0_single_orig0 | ir_indep_c03 | 175 | 1 | 0 | 0 | 7.781 | 0.898 | 0.555 | False |
| job_0_n_278_id_10_single_orig10 | ir_indep_c03 | 175 | 1 | 0 | 0 | 5.983 | 0.885 | 0.878 | False |
| job_0_n_278_id_11_single_orig11 | ir_indep_c03 | 175 | 1 | 0 | 0 | 6.944 | 0.889 | 0.321 | False |
| job_0_n_278_id_12_single_orig12 | ir_indep_c03 | 175 | 1 | 0 | 0 | 27.466 | 0.801 | 1.459 | False |
| job_0_n_278_id_13_single_orig13 | ir_indep_c03 | 175 | 1 | 0 | 0 | 25.296 | 0.871 | 0.444 | False |
| job_0_n_278_id_14_single_orig14 | ir_indep_c03 | 175 | 1 | 0 | 0 | 22.041 | 0.862 | 0.414 | False |
| job_0_n_278_id_15_single_orig15 | ir_indep_c03 | 175 | 1 | 0 | 0 | 22.289 | 0.866 | 0.642 | False |
| job_0_n_278_id_1_single_orig1 | ir_indep_c03 | 175 | 1 | 0 | 0 | 26.908 | 0.897 | 0.499 | False |
| job_0_n_278_id_2_single_orig2 | ir_indep_c03 | 175 | 1 | 0 | 0 | 27.652 | 0.847 | 0.452 | False |
| job_0_n_278_id_3_single_orig3 | ir_indep_c03 | 175 | 1 | 0 | 0 | 7.316 | 0.892 | 0.612 | False |
| job_0_n_278_id_4_single_orig4 | ir_indep_c03 | 175 | 1 | 0 | 0 | 21.142 | 0.866 | 1.173 | False |
| job_0_n_278_id_5_single_orig5 | ir_indep_c03 | 175 | 1 | 1 | 0 | 6.851 | 0.913 | 0.625 | True |
| job_0_n_278_id_6_single_orig6 | ir_indep_c03 | 175 | 1 | 1 | 0 | 6.324 | 0.923 | 0.773 | True |
| job_0_n_278_id_7_single_orig7 | ir_indep_c03 | 175 | 1 | 1 | 0 | 4.836 | 0.950 | 0.459 | True |
| job_0_n_278_id_8_single_orig8 | ir_indep_c03 | 175 | 1 | 0 | 0 | 7.378 | 0.910 | 0.448 | False |
| job_0_n_278_id_9_single_orig9 | ir_indep_c03 | 175 | 1 | 0 | 0 | 26.660 | 0.895 | 0.469 | False |
| job_0_n_269_id_0_single_orig0 | ir_indep_c04 | 166 | 1 | 1 | 0 | 4.929 | 0.958 | 0.434 | True |
| job_0_n_269_id_10_single_orig10 | ir_indep_c04 | 166 | 1 | 0 | 0 | 24.025 | 0.872 | 0.558 | False |
| job_0_n_269_id_11_single_orig11 | ir_indep_c04 | 166 | 1 | 0 | 0 | 22.940 | 0.847 | 1.908 | False |
| job_0_n_269_id_12_single_orig12 | ir_indep_c04 | 166 | 1 | 0 | 0 | 24.893 | 0.851 | 1.070 | False |
| job_0_n_269_id_13_single_orig13 | ir_indep_c04 | 166 | 1 | 0 | 0 | 22.971 | 0.765 | 1.349 | False |
| job_0_n_269_id_14_single_orig14 | ir_indep_c04 | 166 | 1 | 1 | 0 | 6.727 | 0.933 | 0.361 | True |
| job_0_n_269_id_15_single_orig15 | ir_indep_c04 | 166 | 1 | 1 | 0 | 5.735 | 0.952 | 0.271 | True |
| job_0_n_269_id_1_single_orig1 | ir_indep_c04 | 166 | 1 | 1 | 0 | 6.789 | 0.924 | 0.529 | True |
| job_0_n_269_id_2_single_orig2 | ir_indep_c04 | 166 | 1 | 0 | 0 | 27.032 | 0.869 | 1.056 | False |
| job_0_n_269_id_3_single_orig3 | ir_indep_c04 | 166 | 1 | 0 | 0 | 22.661 | 0.846 | 0.860 | False |
| job_0_n_269_id_4_single_orig4 | ir_indep_c04 | 166 | 1 | 0 | 0 | 26.226 | 0.827 | 0.800 | False |
| job_0_n_269_id_5_single_orig5 | ir_indep_c04 | 166 | 1 | 0 | 0 | 26.071 | 0.862 | 0.451 | False |
| job_0_n_269_id_6_single_orig6 | ir_indep_c04 | 166 | 1 | 0 | 0 | 12.121 | 0.826 | 0.643 | False |
| job_0_n_269_id_7_single_orig7 | ir_indep_c04 | 166 | 1 | 0 | 0 | 26.288 | 0.892 | 0.311 | False |
| job_0_n_269_id_8_single_orig8 | ir_indep_c04 | 166 | 1 | 1 | 0 | 6.231 | 0.932 | 1.392 | True |
| job_0_n_269_id_9_single_orig9 | ir_indep_c04 | 166 | 1 | 0 | 0 | 14.756 | 0.843 | 0.399 | False |
| job_0_n_218_id_0_single_orig0 | ir_indep_c05 | 115 | 1 | 1 | 0 | 6.541 | 0.913 | 0.379 | True |
| job_0_n_218_id_10_single_orig10 | ir_indep_c05 | 115 | 1 | 1 | 0 | 5.208 | 0.932 | 0.454 | True |
| job_0_n_218_id_11_single_orig11 | ir_indep_c05 | 115 | 1 | 0 | 0 | 23.870 | 0.826 | 0.361 | False |
| job_0_n_218_id_12_single_orig12 | ir_indep_c05 | 115 | 1 | 0 | 0 | 24.583 | 0.771 | 0.863 | False |
| job_0_n_218_id_13_single_orig13 | ir_indep_c05 | 115 | 1 | 0 | 0 | 26.877 | 0.857 | 0.384 | False |
| job_0_n_218_id_14_single_orig14 | ir_indep_c05 | 115 | 1 | 0 | 0 | 21.669 | 0.805 | 0.942 | False |
| job_0_n_218_id_15_single_orig15 | ir_indep_c05 | 115 | 1 | 0 | 0 | 6.882 | 0.845 | 0.454 | False |
| job_0_n_218_id_1_single_orig1 | ir_indep_c05 | 115 | 1 | 0 | 0 | 16.244 | 0.772 | 3.719 | False |
| job_0_n_218_id_2_single_orig2 | ir_indep_c05 | 115 | 1 | 0 | 0 | 16.461 | 0.801 | 0.605 | False |
| job_0_n_218_id_3_single_orig3 | ir_indep_c05 | 115 | 1 | 1 | 0 | 5.146 | 0.923 | 0.416 | True |
| job_0_n_218_id_4_single_orig4 | ir_indep_c05 | 115 | 1 | 0 | 0 | 5.425 | 0.893 | 3.527 | False |
| job_0_n_218_id_5_single_orig5 | ir_indep_c05 | 115 | 1 | 0 | 0 | 24.521 | 0.832 | 0.734 | False |
| job_0_n_218_id_6_single_orig6 | ir_indep_c05 | 115 | 1 | 0 | 0 | 7.471 | 0.848 | 1.638 | False |
| job_0_n_218_id_7_single_orig7 | ir_indep_c05 | 115 | 1 | 0 | 0 | 11.191 | 0.872 | 0.611 | False |
| job_0_n_218_id_8_single_orig8 | ir_indep_c05 | 115 | 1 | 0 | 0 | 25.389 | 0.858 | 0.656 | False |
| job_0_n_218_id_9_single_orig9 | ir_indep_c05 | 115 | 1 | 0 | 0 | 8.277 | 0.834 | 0.523 | False |
| job_0_n_227_id_0_single_orig0 | ir_indep_c06 | 124 | 1 | 1 | 0 | 6.820 | 0.903 | 0.428 | True |
| job_0_n_227_id_10_single_orig10 | ir_indep_c06 | 124 | 1 | 0 | 0 | 6.200 | 0.883 | 0.433 | False |
| job_0_n_227_id_11_single_orig11 | ir_indep_c06 | 124 | 1 | 0 | 0 | 25.544 | 0.883 | 0.591 | False |
| job_0_n_227_id_12_single_orig12 | ir_indep_c06 | 124 | 1 | 1 | 0 | 5.301 | 0.914 | 0.539 | True |
| job_0_n_227_id_13_single_orig13 | ir_indep_c06 | 124 | 1 | 0 | 0 | 22.196 | 0.877 | 0.355 | False |
| job_0_n_227_id_14_single_orig14 | ir_indep_c06 | 124 | 1 | 0 | 0 | 6.448 | 0.885 | 0.531 | False |
| job_0_n_227_id_15_single_orig15 | ir_indep_c06 | 124 | 1 | 0 | 0 | 5.704 | 0.883 | 0.765 | False |
| job_0_n_227_id_1_single_orig1 | ir_indep_c06 | 124 | 1 | 0 | 0 | 6.262 | 0.900 | 0.743 | False |
| job_0_n_227_id_2_single_orig2 | ir_indep_c06 | 124 | 1 | 1 | 0 | 4.495 | 0.942 | 0.495 | True |
| job_0_n_227_id_3_single_orig3 | ir_indep_c06 | 124 | 1 | 1 | 0 | 5.239 | 0.918 | 0.403 | True |
| job_0_n_227_id_4_single_orig4 | ir_indep_c06 | 124 | 1 | 1 | 0 | 5.642 | 0.936 | 0.284 | True |
| job_0_n_227_id_5_single_orig5 | ir_indep_c06 | 124 | 1 | 0 | 0 | 27.094 | 0.801 | 0.695 | False |
| job_0_n_227_id_6_single_orig6 | ir_indep_c06 | 124 | 1 | 0 | 0 | 7.006 | 0.918 | 0.361 | False |
| job_0_n_227_id_7_single_orig7 | ir_indep_c06 | 124 | 1 | 1 | 0 | 5.053 | 0.949 | 0.449 | True |
| job_0_n_227_id_8_single_orig8 | ir_indep_c06 | 124 | 1 | 0 | 0 | 24.025 | 0.769 | 0.762 | False |
| job_0_n_227_id_9_single_orig9 | ir_indep_c06 | 124 | 1 | 0 | 0 | 6.696 | 0.887 | 0.636 | False |

#### IFNAR2 (medium) - 1 independent sampling - ProteinMPNN redesign  (112 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_single_orig0 | ir_indep_c00 | 75 | 8 | 7 | 7 | 4.557 | 0.939 | 0.359 | True |
| job_0_n_178_id_10_single_orig10 | ir_indep_c00 | 75 | 8 | 7 | 2 | 5.115 | 0.943 | 0.382 | True |
| job_0_n_178_id_11_single_orig11 | ir_indep_c00 | 75 | 8 | 0 | 5 | 6.882 | 0.887 | 0.443 | False |
| job_0_n_178_id_12_single_orig12 | ir_indep_c00 | 75 | 8 | 7 | 2 | 4.898 | 0.951 | 0.373 | True |
| job_0_n_178_id_13_single_orig13 | ir_indep_c00 | 75 | 8 | 3 | 1 | 5.642 | 0.928 | 0.604 | True |
| job_0_n_178_id_14_single_orig14 | ir_indep_c00 | 75 | 8 | 0 | 2 | 13.330 | 0.799 | 0.862 | False |
| job_0_n_178_id_15_single_orig15 | ir_indep_c00 | 75 | 8 | 0 | 1 | 12.710 | 0.842 | 0.445 | False |
| job_0_n_178_id_1_single_orig1 | ir_indep_c00 | 75 | 8 | 0 | 5 | 6.975 | 0.870 | 0.454 | False |
| job_0_n_178_id_2_single_orig2 | ir_indep_c00 | 75 | 8 | 0 | 6 | 5.456 | 0.887 | 0.965 | False |
| job_0_n_178_id_3_single_orig3 | ir_indep_c00 | 75 | 8 | 0 | 7 | 6.665 | 0.854 | 1.343 | False |
| job_0_n_178_id_4_single_orig4 | ir_indep_c00 | 75 | 8 | 2 | 4 | 5.208 | 0.910 | 0.681 | True |
| job_0_n_178_id_5_single_orig5 | ir_indep_c00 | 75 | 8 | 6 | 2 | 5.580 | 0.929 | 0.507 | True |
| job_0_n_178_id_6_single_orig6 | ir_indep_c00 | 75 | 8 | 0 | 1 | 15.004 | 0.772 | 0.610 | False |
| job_0_n_178_id_7_single_orig7 | ir_indep_c00 | 75 | 8 | 0 | 1 | 7.130 | 0.871 | 1.130 | False |
| job_0_n_178_id_8_single_orig8 | ir_indep_c00 | 75 | 8 | 1 | 1 | 5.673 | 0.916 | 0.430 | True |
| job_0_n_178_id_9_single_orig9 | ir_indep_c00 | 75 | 8 | 7 | 4 | 4.650 | 0.948 | 0.381 | True |
| job_0_n_220_id_0_single_orig0 | ir_indep_c01 | 117 | 8 | 5 | 4 | 4.960 | 0.937 | 0.466 | True |
| job_0_n_220_id_10_single_orig10 | ir_indep_c01 | 117 | 8 | 0 | 6 | 21.235 | 0.864 | 0.911 | False |
| job_0_n_220_id_11_single_orig11 | ir_indep_c01 | 117 | 8 | 0 | 4 | 5.983 | 0.894 | 0.684 | False |
| job_0_n_220_id_12_single_orig12 | ir_indep_c01 | 117 | 8 | 1 | 0 | 4.650 | 0.942 | 0.549 | True |
| job_0_n_220_id_13_single_orig13 | ir_indep_c01 | 117 | 8 | 0 | 3 | 19.158 | 0.846 | 0.510 | False |
| job_0_n_220_id_14_single_orig14 | ir_indep_c01 | 117 | 8 | 0 | 4 | 23.343 | 0.825 | 0.405 | False |
| job_0_n_220_id_15_single_orig15 | ir_indep_c01 | 117 | 8 | 0 | 5 | 7.285 | 0.837 | 0.676 | False |
| job_0_n_220_id_1_single_orig1 | ir_indep_c01 | 117 | 8 | 1 | 4 | 6.324 | 0.907 | 0.553 | True |
| job_0_n_220_id_2_single_orig2 | ir_indep_c01 | 117 | 8 | 4 | 1 | 5.084 | 0.947 | 0.427 | True |
| job_0_n_220_id_3_single_orig3 | ir_indep_c01 | 117 | 8 | 0 | 1 | 25.203 | 0.870 | 0.728 | False |
| job_0_n_220_id_4_single_orig4 | ir_indep_c01 | 117 | 8 | 0 | 7 | 21.545 | 0.861 | 0.667 | False |
| job_0_n_220_id_5_single_orig5 | ir_indep_c01 | 117 | 8 | 0 | 6 | 13.826 | 0.813 | 0.743 | False |
| job_0_n_220_id_6_single_orig6 | ir_indep_c01 | 117 | 8 | 0 | 6 | 8.494 | 0.877 | 0.466 | False |
| job_0_n_220_id_7_single_orig7 | ir_indep_c01 | 117 | 8 | 0 | 2 | 26.288 | 0.876 | 0.436 | False |
| job_0_n_220_id_8_single_orig8 | ir_indep_c01 | 117 | 8 | 7 | 0 | 5.580 | 0.928 | 0.768 | True |
| job_0_n_220_id_9_single_orig9 | ir_indep_c01 | 117 | 8 | 8 | 2 | 4.774 | 0.953 | 0.314 | True |
| job_0_n_201_id_0_single_orig0 | ir_indep_c02 | 98 | 8 | 0 | 3 | 21.111 | 0.863 | 0.533 | False |
| job_0_n_201_id_10_single_orig10 | ir_indep_c02 | 98 | 8 | 6 | 7 | 5.394 | 0.949 | 0.411 | True |
| job_0_n_201_id_11_single_orig11 | ir_indep_c02 | 98 | 8 | 0 | 6 | 6.572 | 0.881 | 1.054 | False |
| job_0_n_201_id_12_single_orig12 | ir_indep_c02 | 98 | 8 | 0 | 0 | 7.068 | 0.930 | 0.421 | False |
| job_0_n_201_id_13_single_orig13 | ir_indep_c02 | 98 | 8 | 0 | 6 | 13.020 | 0.884 | 0.447 | False |
| job_0_n_201_id_14_single_orig14 | ir_indep_c02 | 98 | 8 | 0 | 0 | 7.006 | 0.887 | 0.479 | False |
| job_0_n_201_id_15_single_orig15 | ir_indep_c02 | 98 | 8 | 0 | 5 | 8.401 | 0.884 | 0.927 | False |
| job_0_n_201_id_1_single_orig1 | ir_indep_c02 | 98 | 8 | 0 | 3 | 7.037 | 0.868 | 0.747 | False |
| job_0_n_201_id_2_single_orig2 | ir_indep_c02 | 98 | 8 | 0 | 7 | 11.005 | 0.833 | 0.600 | False |
| job_0_n_201_id_3_single_orig3 | ir_indep_c02 | 98 | 8 | 0 | 1 | 7.068 | 0.908 | 0.585 | False |
| job_0_n_201_id_4_single_orig4 | ir_indep_c02 | 98 | 8 | 0 | 6 | 20.770 | 0.763 | 0.734 | False |
| job_0_n_201_id_5_single_orig5 | ir_indep_c02 | 98 | 8 | 0 | 5 | 8.184 | 0.860 | 0.638 | False |
| job_0_n_201_id_6_single_orig6 | ir_indep_c02 | 98 | 8 | 0 | 5 | 26.226 | 0.827 | 0.429 | False |
| job_0_n_201_id_7_single_orig7 | ir_indep_c02 | 98 | 8 | 1 | 5 | 6.851 | 0.903 | 1.344 | True |
| job_0_n_201_id_8_single_orig8 | ir_indep_c02 | 98 | 8 | 0 | 2 | 13.113 | 0.794 | 0.847 | False |
| job_0_n_201_id_9_single_orig9 | ir_indep_c02 | 98 | 8 | 0 | 0 | 6.820 | 0.895 | 0.459 | False |
| job_0_n_278_id_0_single_orig0 | ir_indep_c03 | 175 | 8 | 2 | 2 | 6.758 | 0.907 | 0.484 | True |
| job_0_n_278_id_10_single_orig10 | ir_indep_c03 | 175 | 8 | 6 | 1 | 5.642 | 0.914 | 0.778 | True |
| job_0_n_278_id_11_single_orig11 | ir_indep_c03 | 175 | 8 | 0 | 2 | 7.316 | 0.907 | 0.451 | False |
| job_0_n_278_id_12_single_orig12 | ir_indep_c03 | 175 | 8 | 0 | 6 | 25.885 | 0.845 | 0.717 | False |
| job_0_n_278_id_13_single_orig13 | ir_indep_c03 | 175 | 8 | 0 | 4 | 23.777 | 0.873 | 0.594 | False |
| job_0_n_278_id_14_single_orig14 | ir_indep_c03 | 175 | 8 | 2 | 0 | 5.084 | 0.955 | 0.459 | True |
| job_0_n_278_id_15_single_orig15 | ir_indep_c03 | 175 | 8 | 0 | 2 | 16.399 | 0.871 | 0.925 | False |
| job_0_n_278_id_1_single_orig1 | ir_indep_c03 | 175 | 8 | 0 | 2 | 9.207 | 0.893 | 0.909 | False |
| job_0_n_278_id_2_single_orig2 | ir_indep_c03 | 175 | 8 | 0 | 5 | 23.777 | 0.845 | 0.745 | False |
| job_0_n_278_id_3_single_orig3 | ir_indep_c03 | 175 | 8 | 8 | 5 | 5.394 | 0.939 | 0.488 | True |
| job_0_n_278_id_4_single_orig4 | ir_indep_c03 | 175 | 8 | 0 | 5 | 12.555 | 0.916 | 0.491 | False |
| job_0_n_278_id_5_single_orig5 | ir_indep_c03 | 175 | 8 | 0 | 5 | 7.595 | 0.910 | 0.658 | False |
| job_0_n_278_id_6_single_orig6 | ir_indep_c03 | 175 | 8 | 6 | 2 | 5.580 | 0.932 | 0.545 | True |
| job_0_n_278_id_7_single_orig7 | ir_indep_c03 | 175 | 8 | 7 | 6 | 5.239 | 0.943 | 0.608 | True |
| job_0_n_278_id_8_single_orig8 | ir_indep_c03 | 175 | 8 | 2 | 1 | 5.580 | 0.935 | 0.375 | True |
| job_0_n_278_id_9_single_orig9 | ir_indep_c03 | 175 | 8 | 0 | 1 | 25.420 | 0.886 | 0.516 | False |
| job_0_n_269_id_0_single_orig0 | ir_indep_c04 | 166 | 8 | 7 | 6 | 4.929 | 0.954 | 0.371 | True |
| job_0_n_269_id_10_single_orig10 | ir_indep_c04 | 166 | 8 | 0 | 2 | 23.870 | 0.899 | 0.770 | False |
| job_0_n_269_id_11_single_orig11 | ir_indep_c04 | 166 | 8 | 0 | 1 | 11.284 | 0.893 | 1.104 | False |
| job_0_n_269_id_12_single_orig12 | ir_indep_c04 | 166 | 8 | 0 | 1 | 7.037 | 0.931 | 0.823 | False |
| job_0_n_269_id_13_single_orig13 | ir_indep_c04 | 166 | 8 | 0 | 4 | 24.025 | 0.747 | 1.030 | False |
| job_0_n_269_id_14_single_orig14 | ir_indep_c04 | 166 | 8 | 3 | 3 | 6.107 | 0.922 | 0.383 | True |
| job_0_n_269_id_15_single_orig15 | ir_indep_c04 | 166 | 8 | 0 | 7 | 14.539 | 0.894 | 0.495 | False |
| job_0_n_269_id_1_single_orig1 | ir_indep_c04 | 166 | 8 | 5 | 5 | 5.270 | 0.943 | 0.497 | True |
| job_0_n_269_id_2_single_orig2 | ir_indep_c04 | 166 | 8 | 0 | 5 | 23.963 | 0.864 | 1.149 | False |
| job_0_n_269_id_3_single_orig3 | ir_indep_c04 | 166 | 8 | 0 | 2 | 21.886 | 0.843 | 1.155 | False |
| job_0_n_269_id_4_single_orig4 | ir_indep_c04 | 166 | 8 | 0 | 5 | 25.978 | 0.873 | 1.155 | False |
| job_0_n_269_id_5_single_orig5 | ir_indep_c04 | 166 | 8 | 0 | 5 | 10.912 | 0.872 | 0.637 | False |
| job_0_n_269_id_6_single_orig6 | ir_indep_c04 | 166 | 8 | 0 | 5 | 19.902 | 0.812 | 0.922 | False |
| job_0_n_269_id_7_single_orig7 | ir_indep_c04 | 166 | 8 | 1 | 1 | 6.944 | 0.929 | 0.346 | True |
| job_0_n_269_id_8_single_orig8 | ir_indep_c04 | 166 | 8 | 8 | 6 | 5.425 | 0.958 | 0.508 | True |
| job_0_n_269_id_9_single_orig9 | ir_indep_c04 | 166 | 8 | 4 | 7 | 6.262 | 0.923 | 0.448 | True |
| job_0_n_218_id_0_single_orig0 | ir_indep_c05 | 115 | 8 | 7 | 2 | 5.518 | 0.901 | 0.637 | True |
| job_0_n_218_id_10_single_orig10 | ir_indep_c05 | 115 | 8 | 7 | 5 | 5.518 | 0.933 | 0.581 | True |
| job_0_n_218_id_11_single_orig11 | ir_indep_c05 | 115 | 8 | 0 | 6 | 20.367 | 0.848 | 0.438 | False |
| job_0_n_218_id_12_single_orig12 | ir_indep_c05 | 115 | 8 | 0 | 6 | 23.901 | 0.838 | 1.416 | False |
| job_0_n_218_id_13_single_orig13 | ir_indep_c05 | 115 | 8 | 0 | 3 | 23.436 | 0.873 | 0.561 | False |
| job_0_n_218_id_14_single_orig14 | ir_indep_c05 | 115 | 8 | 2 | 3 | 6.107 | 0.910 | 0.445 | True |
| job_0_n_218_id_15_single_orig15 | ir_indep_c05 | 115 | 8 | 0 | 5 | 6.355 | 0.870 | 0.878 | False |
| job_0_n_218_id_1_single_orig1 | ir_indep_c05 | 115 | 8 | 0 | 1 | 6.107 | 0.927 | 3.656 | False |
| job_0_n_218_id_2_single_orig2 | ir_indep_c05 | 115 | 8 | 0 | 2 | 11.470 | 0.848 | 0.532 | False |
| job_0_n_218_id_3_single_orig3 | ir_indep_c05 | 115 | 8 | 4 | 2 | 4.836 | 0.931 | 0.539 | True |
| job_0_n_218_id_4_single_orig4 | ir_indep_c05 | 115 | 8 | 7 | 5 | 4.650 | 0.930 | 0.515 | True |
| job_0_n_218_id_5_single_orig5 | ir_indep_c05 | 115 | 8 | 0 | 1 | 22.413 | 0.840 | 0.507 | False |
| job_0_n_218_id_6_single_orig6 | ir_indep_c05 | 115 | 8 | 1 | 3 | 6.479 | 0.901 | 0.690 | True |
| job_0_n_218_id_7_single_orig7 | ir_indep_c05 | 115 | 8 | 0 | 3 | 7.347 | 0.907 | 0.584 | False |
| job_0_n_218_id_8_single_orig8 | ir_indep_c05 | 115 | 8 | 8 | 7 | 5.425 | 0.933 | 0.438 | True |
| job_0_n_218_id_9_single_orig9 | ir_indep_c05 | 115 | 8 | 0 | 1 | 10.757 | 0.833 | 1.685 | False |
| job_0_n_227_id_0_single_orig0 | ir_indep_c06 | 124 | 8 | 1 | 0 | 6.231 | 0.907 | 0.363 | True |
| job_0_n_227_id_10_single_orig10 | ir_indep_c06 | 124 | 8 | 6 | 5 | 5.208 | 0.930 | 0.530 | True |
| job_0_n_227_id_11_single_orig11 | ir_indep_c06 | 124 | 8 | 0 | 6 | 23.405 | 0.869 | 0.451 | False |
| job_0_n_227_id_12_single_orig12 | ir_indep_c06 | 124 | 8 | 7 | 6 | 5.208 | 0.919 | 0.522 | True |
| job_0_n_227_id_13_single_orig13 | ir_indep_c06 | 124 | 8 | 0 | 3 | 23.436 | 0.892 | 0.714 | False |
| job_0_n_227_id_14_single_orig14 | ir_indep_c06 | 124 | 8 | 0 | 5 | 7.130 | 0.859 | 0.705 | False |
| job_0_n_227_id_15_single_orig15 | ir_indep_c06 | 124 | 8 | 3 | 1 | 5.301 | 0.907 | 0.794 | True |
| job_0_n_227_id_1_single_orig1 | ir_indep_c06 | 124 | 8 | 1 | 5 | 6.200 | 0.909 | 0.773 | True |
| job_0_n_227_id_2_single_orig2 | ir_indep_c06 | 124 | 8 | 6 | 7 | 5.022 | 0.930 | 0.529 | True |
| job_0_n_227_id_3_single_orig3 | ir_indep_c06 | 124 | 8 | 8 | 3 | 4.898 | 0.942 | 0.664 | True |
| job_0_n_227_id_4_single_orig4 | ir_indep_c06 | 124 | 8 | 7 | 0 | 5.146 | 0.950 | 0.422 | True |
| job_0_n_227_id_5_single_orig5 | ir_indep_c06 | 124 | 8 | 0 | 6 | 25.141 | 0.837 | 0.516 | False |
| job_0_n_227_id_6_single_orig6 | ir_indep_c06 | 124 | 8 | 5 | 2 | 6.169 | 0.924 | 0.460 | True |
| job_0_n_227_id_7_single_orig7 | ir_indep_c06 | 124 | 8 | 8 | 6 | 4.960 | 0.934 | 0.513 | True |
| job_0_n_227_id_8_single_orig8 | ir_indep_c06 | 124 | 8 | 1 | 1 | 6.479 | 0.907 | 0.929 | True |
| job_0_n_227_id_9_single_orig9 | ir_indep_c06 | 124 | 8 | 0 | 0 | 24.304 | 0.863 | 0.677 | False |

#### IFNAR2 (medium) - 2 beam search - native (self) sequence  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 1 | 1 | 0 | 4.588 | 0.933 | 0.266 | True |
| job_0_n_178_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 1 | 1 | 0 | 4.588 | 0.933 | 0.307 | True |
| job_0_n_178_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 1 | 0 | 0 | 6.076 | 0.897 | 0.515 | False |
| job_0_n_178_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 1 | 0 | 0 | 6.138 | 0.896 | 0.550 | False |
| job_0_n_178_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 1 | 1 | 0 | 5.983 | 0.913 | 0.360 | True |
| job_0_n_178_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 1 | 1 | 0 | 6.169 | 0.911 | 0.369 | True |
| job_0_n_178_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c00 | 75 | 1 | 1 | 0 | 4.743 | 0.938 | 0.294 | True |
| job_0_n_178_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c00 | 75 | 1 | 1 | 0 | 4.774 | 0.937 | 0.280 | True |
| job_0_n_220_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 1 | 1 | 0 | 4.836 | 0.930 | 0.352 | True |
| job_0_n_220_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 1 | 1 | 0 | 4.929 | 0.927 | 0.385 | True |
| job_0_n_220_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.797 | 0.948 | 0.849 | True |
| job_0_n_220_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.828 | 0.943 | 0.328 | True |
| job_0_n_220_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.084 | 0.928 | 0.497 | True |
| job_0_n_220_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.146 | 0.927 | 0.524 | True |
| job_0_n_220_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.394 | 0.927 | 0.351 | True |
| job_0_n_220_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 1 | 1 | 0 | 5.549 | 0.920 | 0.394 | True |
| job_0_n_201_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.836 | 0.931 | 0.300 | True |
| job_0_n_201_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.867 | 0.928 | 0.306 | True |
| job_0_n_201_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.619 | 0.948 | 0.310 | True |
| job_0_n_201_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.588 | 0.949 | 0.286 | True |
| job_0_n_201_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.712 | 0.930 | 0.552 | True |
| job_0_n_201_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.867 | 0.919 | 0.561 | True |
| job_0_n_201_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.712 | 0.928 | 0.422 | True |
| job_0_n_201_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 1 | 1 | 0 | 4.774 | 0.925 | 0.467 | True |
| job_0_n_278_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 1 | 1 | 0 | 6.727 | 0.906 | 0.568 | True |
| job_0_n_278_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 1 | 1 | 0 | 6.758 | 0.909 | 0.702 | True |
| job_0_n_278_id_2_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 1 | 1 | 0 | 4.929 | 0.942 | 0.918 | True |
| job_0_n_278_id_3_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 1 | 1 | 0 | 4.929 | 0.942 | 0.905 | True |
| job_0_n_278_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c03 | 175 | 1 | 0 | 0 | 6.169 | 0.890 | 0.418 | False |
| job_0_n_278_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 1 | 1 | 0 | 6.417 | 0.911 | 0.553 | True |
| job_0_n_278_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 1 | 0 | 0 | 5.890 | 0.896 | 0.603 | False |
| job_0_n_278_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c03 | 175 | 1 | 0 | 0 | 6.448 | 0.900 | 0.542 | False |
| job_0_n_269_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.022 | 0.951 | 0.427 | True |
| job_0_n_269_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.115 | 0.953 | 0.411 | True |
| job_0_n_269_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.053 | 0.953 | 0.454 | True |
| job_0_n_269_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.053 | 0.952 | 0.397 | True |
| job_0_n_269_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.022 | 0.941 | 0.358 | True |
| job_0_n_269_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 1 | 1 | 0 | 5.053 | 0.939 | 0.369 | True |
| job_0_n_269_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c04 | 166 | 1 | 0 | 0 | 17.112 | 0.880 | 0.538 | False |
| job_0_n_269_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c04 | 166 | 1 | 0 | 0 | 18.445 | 0.877 | 0.558 | False |
| job_0_n_218_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 1 | 0 | 0 | 5.580 | 0.902 | 4.052 | False |
| job_0_n_218_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 1 | 0 | 0 | 5.673 | 0.898 | 4.114 | False |
| job_0_n_218_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 1 | 1 | 0 | 5.890 | 0.923 | 0.365 | True |
| job_0_n_218_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c05 | 115 | 1 | 1 | 0 | 6.107 | 0.919 | 0.309 | True |
| job_0_n_218_id_4_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 1 | 1 | 0 | 5.797 | 0.917 | 0.361 | True |
| job_0_n_218_id_5_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 1 | 1 | 0 | 6.045 | 0.912 | 0.317 | True |
| job_0_n_218_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 1 | 1 | 0 | 4.836 | 0.931 | 0.417 | True |
| job_0_n_218_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 1 | 1 | 0 | 4.836 | 0.930 | 0.393 | True |
| job_0_n_227_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.425 | 0.910 | 0.643 | True |
| job_0_n_227_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.487 | 0.913 | 0.716 | True |
| job_0_n_227_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.983 | 0.902 | 0.427 | True |
| job_0_n_227_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.983 | 0.903 | 0.411 | True |
| job_0_n_227_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.487 | 0.934 | 0.362 | True |
| job_0_n_227_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c06 | 124 | 1 | 1 | 0 | 5.580 | 0.932 | 0.424 | True |
| job_0_n_227_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 1 | 1 | 0 | 4.774 | 0.939 | 0.255 | True |
| job_0_n_227_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c06 | 124 | 1 | 1 | 0 | 4.898 | 0.934 | 0.236 | True |
| job_0_n_203_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c07 | 100 | 1 | 1 | 0 | 4.898 | 0.945 | 1.135 | True |
| job_0_n_203_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c07 | 100 | 1 | 1 | 0 | 4.898 | 0.945 | 1.137 | True |
| job_0_n_203_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c07 | 100 | 1 | 0 | 0 | 22.382 | 0.772 | 0.484 | False |
| job_0_n_203_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c07 | 100 | 1 | 0 | 0 | 22.475 | 0.771 | 0.515 | False |
| job_0_n_203_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c07 | 100 | 1 | 1 | 0 | 5.301 | 0.947 | 0.308 | True |
| job_0_n_203_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c07 | 100 | 1 | 1 | 0 | 5.301 | 0.947 | 0.304 | True |
| job_0_n_203_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c07 | 100 | 1 | 1 | 0 | 5.301 | 0.928 | 0.544 | True |
| job_0_n_203_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c07 | 100 | 1 | 1 | 0 | 5.332 | 0.926 | 0.507 | True |
| job_0_n_260_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 1 | 0 | 0 | 22.382 | 0.772 | 0.890 | False |
| job_0_n_260_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 1 | 0 | 0 | 24.118 | 0.772 | 1.081 | False |
| job_0_n_260_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 1 | 1 | 0 | 5.642 | 0.924 | 0.491 | True |
| job_0_n_260_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 1 | 1 | 0 | 5.642 | 0.925 | 0.497 | True |
| job_0_n_260_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 1 | 1 | 0 | 6.045 | 0.915 | 0.388 | True |
| job_0_n_260_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 1 | 1 | 0 | 6.107 | 0.913 | 0.378 | True |
| job_0_n_260_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c08 | 157 | 1 | 1 | 0 | 5.022 | 0.947 | 0.618 | True |
| job_0_n_260_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c08 | 157 | 1 | 1 | 0 | 5.177 | 0.944 | 0.523 | True |
| job_0_n_254_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c09 | 151 | 1 | 0 | 0 | 8.463 | 0.940 | 0.292 | False |
| job_0_n_254_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c09 | 151 | 1 | 0 | 0 | 8.463 | 0.940 | 0.309 | False |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c09 | 151 | 1 | 1 | 0 | 6.355 | 0.920 | 0.375 | True |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c09 | 151 | 1 | 1 | 0 | 6.479 | 0.920 | 0.334 | True |
| job_0_n_254_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c09 | 151 | 1 | 0 | 0 | 23.281 | 0.854 | 0.683 | False |
| job_0_n_254_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c09 | 151 | 1 | 0 | 0 | 23.343 | 0.852 | 0.677 | False |
| job_0_n_254_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c09 | 151 | 1 | 1 | 0 | 5.084 | 0.956 | 0.342 | True |
| job_0_n_254_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c09 | 151 | 1 | 1 | 0 | 5.208 | 0.952 | 0.353 | True |
| job_0_n_173_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 1 | 1 | 0 | 5.177 | 0.941 | 0.268 | True |
| job_0_n_173_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c10 | 70 | 1 | 1 | 0 | 5.363 | 0.938 | 0.248 | True |
| job_0_n_173_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c10 | 70 | 1 | 0 | 0 | 5.766 | 0.861 | 0.782 | False |
| job_0_n_173_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 1 | 1 | 0 | 5.735 | 0.905 | 0.393 | True |
| job_0_n_173_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 1 | 0 | 0 | 8.835 | 0.829 | 0.889 | False |
| job_0_n_173_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c10 | 70 | 1 | 0 | 0 | 8.928 | 0.829 | 0.853 | False |
| job_0_n_173_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c10 | 70 | 1 | 1 | 0 | 5.580 | 0.923 | 0.518 | True |
| job_0_n_173_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c10 | 70 | 1 | 1 | 0 | 5.611 | 0.918 | 0.605 | True |
| job_0_n_233_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 1 | 1 | 0 | 5.208 | 0.938 | 0.575 | True |
| job_0_n_233_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 1 | 1 | 0 | 5.208 | 0.936 | 0.601 | True |
| job_0_n_233_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 1 | 1 | 0 | 6.510 | 0.913 | 0.405 | True |
| job_0_n_233_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 1 | 1 | 0 | 6.572 | 0.909 | 0.337 | True |
| job_0_n_233_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c11 | 130 | 1 | 1 | 0 | 5.952 | 0.925 | 0.551 | True |
| job_0_n_233_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c11 | 130 | 1 | 1 | 0 | 6.572 | 0.917 | 0.542 | True |
| job_0_n_233_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 1 | 1 | 0 | 5.487 | 0.918 | 0.315 | True |
| job_0_n_233_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 1 | 1 | 0 | 5.487 | 0.918 | 0.327 | True |
| job_0_n_178_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c12 | 75 | 1 | 1 | 0 | 4.836 | 0.943 | 0.402 | True |
| job_0_n_178_id_1_beam_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c12 | 75 | 1 | 1 | 0 | 4.929 | 0.919 | 0.459 | True |
| job_0_n_178_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c12 | 75 | 1 | 1 | 0 | 4.960 | 0.926 | 0.748 | True |
| job_0_n_178_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c12 | 75 | 1 | 1 | 0 | 4.960 | 0.925 | 0.759 | True |
| job_0_n_178_id_4_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c12 | 75 | 1 | 1 | 0 | 5.022 | 0.903 | 0.803 | True |
| job_0_n_178_id_5_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c12 | 75 | 1 | 1 | 0 | 5.022 | 0.904 | 0.783 | True |
| job_0_n_178_id_6_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c12 | 75 | 1 | 0 | 0 | 5.766 | 0.885 | 0.577 | False |
| job_0_n_178_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c12 | 75 | 1 | 0 | 0 | 5.797 | 0.884 | 0.575 | False |
| job_0_n_220_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.208 | 0.932 | 0.424 | True |
| job_0_n_220_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.301 | 0.923 | 0.453 | True |
| job_0_n_220_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c13 | 117 | 1 | 1 | 0 | 6.665 | 0.923 | 0.497 | True |
| job_0_n_220_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c13 | 117 | 1 | 1 | 0 | 6.727 | 0.923 | 0.511 | True |
| job_0_n_220_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.332 | 0.926 | 0.377 | True |
| job_0_n_220_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.363 | 0.925 | 0.386 | True |
| job_0_n_220_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.487 | 0.921 | 0.459 | True |
| job_0_n_220_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 1 | 1 | 0 | 5.549 | 0.906 | 0.394 | True |
| job_0_n_201_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 1 | 1 | 0 | 4.960 | 0.935 | 0.239 | True |
| job_0_n_201_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 1 | 1 | 0 | 5.053 | 0.936 | 0.257 | True |
| job_0_n_201_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 1 | 1 | 0 | 4.557 | 0.946 | 0.304 | True |
| job_0_n_201_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 1 | 1 | 0 | 4.588 | 0.947 | 0.308 | True |
| job_0_n_201_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 1 | 1 | 0 | 4.805 | 0.947 | 0.338 | True |
| job_0_n_201_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 1 | 1 | 0 | 4.867 | 0.944 | 0.367 | True |
| job_0_n_201_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c14 | 98 | 1 | 1 | 0 | 5.022 | 0.916 | 0.447 | True |
| job_0_n_201_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c14 | 98 | 1 | 1 | 0 | 5.115 | 0.912 | 0.444 | True |

#### IFNAR2 (medium) - 2 beam search - ProteinMPNN redesign  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 8 | 8 | 0 | 4.495 | 0.943 | 0.472 | True |
| job_0_n_178_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 8 | 8 | 1 | 4.588 | 0.940 | 0.441 | True |
| job_0_n_178_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 8 | 4 | 0 | 5.177 | 0.925 | 0.388 | True |
| job_0_n_178_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 8 | 4 | 3 | 5.177 | 0.927 | 1.313 | True |
| job_0_n_178_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c00 | 75 | 8 | 6 | 4 | 4.929 | 0.935 | 0.425 | True |
| job_0_n_178_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c00 | 75 | 8 | 6 | 3 | 5.146 | 0.928 | 0.540 | True |
| job_0_n_178_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c00 | 75 | 8 | 6 | 5 | 4.805 | 0.943 | 0.407 | True |
| job_0_n_178_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c00 | 75 | 8 | 7 | 1 | 4.619 | 0.944 | 0.473 | True |
| job_0_n_220_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 8 | 2 | 3 | 5.549 | 0.907 | 0.742 | True |
| job_0_n_220_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 8 | 4 | 1 | 5.270 | 0.923 | 0.808 | True |
| job_0_n_220_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 8 | 0 | 0 | 24.490 | 0.856 | 0.373 | False |
| job_0_n_220_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c01 | 117 | 8 | 0 | 1 | 19.096 | 0.886 | 0.481 | False |
| job_0_n_220_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 8 | 8 | 0 | 4.836 | 0.948 | 0.426 | True |
| job_0_n_220_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 8 | 8 | 6 | 4.960 | 0.951 | 0.446 | True |
| job_0_n_220_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c01 | 117 | 8 | 7 | 7 | 5.239 | 0.926 | 1.097 | True |
| job_0_n_220_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c01 | 117 | 8 | 8 | 3 | 4.960 | 0.943 | 0.632 | True |
| job_0_n_201_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 8 | 2 | 0 | 5.363 | 0.911 | 0.350 | True |
| job_0_n_201_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 8 | 3 | 3 | 4.929 | 0.923 | 0.379 | True |
| job_0_n_201_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 8 | 8 | 0 | 4.619 | 0.955 | 0.355 | True |
| job_0_n_201_id_3_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 8 | 8 | 1 | 4.557 | 0.957 | 0.313 | True |
| job_0_n_201_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c02 | 98 | 8 | 3 | 3 | 5.208 | 0.919 | 0.554 | True |
| job_0_n_201_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 8 | 0 | 6 | 5.332 | 0.897 | 0.523 | False |
| job_0_n_201_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c02 | 98 | 8 | 7 | 3 | 4.619 | 0.933 | 0.436 | True |
| job_0_n_201_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c02 | 98 | 8 | 8 | 1 | 4.588 | 0.938 | 0.430 | True |
| job_0_n_278_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 8 | 5 | 3 | 5.983 | 0.926 | 0.706 | True |
| job_0_n_278_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 8 | 6 | 1 | 5.921 | 0.929 | 0.567 | True |
| job_0_n_278_id_2_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 8 | 7 | 1 | 4.433 | 0.958 | 0.446 | True |
| job_0_n_278_id_3_beam_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 8 | 6 | 2 | 4.991 | 0.945 | 0.437 | True |
| job_0_n_278_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c03 | 175 | 8 | 8 | 2 | 5.053 | 0.930 | 0.504 | True |
| job_0_n_278_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c03 | 175 | 8 | 3 | 6 | 5.704 | 0.912 | 0.643 | True |
| job_0_n_278_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c03 | 175 | 8 | 5 | 7 | 6.076 | 0.909 | 0.617 | True |
| job_0_n_278_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c03 | 175 | 8 | 5 | 6 | 6.169 | 0.909 | 0.600 | True |
| job_0_n_269_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 8 | 2 | 5 | 5.301 | 0.954 | 0.405 | True |
| job_0_n_269_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 8 | 5 | 4 | 5.363 | 0.927 | 0.791 | True |
| job_0_n_269_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 8 | 6 | 2 | 5.425 | 0.945 | 0.362 | True |
| job_0_n_269_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 8 | 8 | 5 | 5.332 | 0.952 | 0.398 | True |
| job_0_n_269_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c04 | 166 | 8 | 8 | 0 | 5.146 | 0.945 | 0.476 | True |
| job_0_n_269_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c04 | 166 | 8 | 8 | 4 | 5.084 | 0.944 | 0.449 | True |
| job_0_n_269_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c04 | 166 | 8 | 0 | 4 | 7.905 | 0.918 | 0.491 | False |
| job_0_n_269_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c04 | 166 | 8 | 0 | 5 | 8.618 | 0.912 | 0.440 | False |
| job_0_n_218_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 8 | 0 | 0 | 5.270 | 0.928 | 4.076 | False |
| job_0_n_218_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 8 | 0 | 3 | 5.394 | 0.915 | 4.061 | False |
| job_0_n_218_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 8 | 2 | 6 | 6.448 | 0.914 | 0.573 | True |
| job_0_n_218_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c05 | 115 | 8 | 1 | 3 | 6.727 | 0.911 | 0.474 | True |
| job_0_n_218_id_4_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 8 | 8 | 2 | 5.425 | 0.926 | 0.454 | True |
| job_0_n_218_id_5_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 8 | 5 | 6 | 5.363 | 0.922 | 0.457 | True |
| job_0_n_218_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c05 | 115 | 8 | 8 | 4 | 4.991 | 0.941 | 0.430 | True |
| job_0_n_218_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c05 | 115 | 8 | 8 | 5 | 4.433 | 0.959 | 0.346 | True |
| job_0_n_227_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c06 | 124 | 8 | 8 | 2 | 4.867 | 0.926 | 0.545 | True |
| job_0_n_227_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c06 | 124 | 8 | 7 | 2 | 4.712 | 0.940 | 0.427 | True |
| job_0_n_227_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 8 | 6 | 3 | 5.146 | 0.931 | 0.622 | True |
| job_0_n_227_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c06 | 124 | 8 | 7 | 3 | 5.332 | 0.928 | 0.550 | True |
| job_0_n_227_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 8 | 6 | 1 | 5.580 | 0.945 | 0.641 | True |
| job_0_n_227_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c06 | 124 | 8 | 4 | 3 | 6.417 | 0.927 | 0.645 | True |
| job_0_n_227_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c06 | 124 | 8 | 2 | 0 | 4.836 | 0.937 | 0.416 | True |
| job_0_n_227_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c06 | 124 | 8 | 3 | 1 | 4.960 | 0.944 | 0.486 | True |
| job_0_n_203_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c07 | 100 | 8 | 8 | 0 | 5.115 | 0.938 | 0.536 | True |
| job_0_n_203_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c07 | 100 | 8 | 8 | 4 | 4.898 | 0.945 | 1.124 | True |
| job_0_n_203_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c07 | 100 | 8 | 0 | 6 | 9.145 | 0.860 | 0.855 | False |
| job_0_n_203_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c07 | 100 | 8 | 0 | 1 | 7.502 | 0.860 | 0.854 | False |
| job_0_n_203_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c07 | 100 | 8 | 6 | 4 | 5.797 | 0.941 | 0.471 | True |
| job_0_n_203_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c07 | 100 | 8 | 7 | 0 | 5.797 | 0.924 | 0.489 | True |
| job_0_n_203_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c07 | 100 | 8 | 7 | 2 | 5.487 | 0.938 | 0.491 | True |
| job_0_n_203_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c07 | 100 | 8 | 4 | 5 | 5.239 | 0.935 | 0.367 | True |
| job_0_n_260_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 8 | 0 | 6 | 18.538 | 0.752 | 3.406 | False |
| job_0_n_260_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 8 | 0 | 1 | 21.979 | 0.798 | 0.713 | False |
| job_0_n_260_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 8 | 8 | 4 | 5.890 | 0.913 | 0.687 | True |
| job_0_n_260_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 8 | 6 | 7 | 5.797 | 0.936 | 0.689 | True |
| job_0_n_260_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c08 | 157 | 8 | 4 | 1 | 6.417 | 0.917 | 0.505 | True |
| job_0_n_260_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c08 | 157 | 8 | 2 | 6 | 5.921 | 0.923 | 0.521 | True |
| job_0_n_260_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c08 | 157 | 8 | 2 | 5 | 5.239 | 0.948 | 0.539 | True |
| job_0_n_260_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c08 | 157 | 8 | 5 | 6 | 5.208 | 0.950 | 0.425 | True |
| job_0_n_254_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c09 | 151 | 8 | 0 | 4 | 20.460 | 0.904 | 0.621 | False |
| job_0_n_254_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c09 | 151 | 8 | 0 | 5 | 17.205 | 0.900 | 0.520 | False |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c09 | 151 | 8 | 7 | 5 | 5.363 | 0.945 | 0.382 | True |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c09 | 151 | 8 | 7 | 4 | 5.425 | 0.935 | 0.309 | True |
| job_0_n_254_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c09 | 151 | 8 | 0 | 3 | 21.979 | 0.854 | 0.470 | False |
| job_0_n_254_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c09 | 151 | 8 | 0 | 0 | 12.710 | 0.887 | 0.590 | False |
| job_0_n_254_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c09 | 151 | 8 | 1 | 0 | 5.301 | 0.944 | 0.464 | True |
| job_0_n_254_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c09 | 151 | 8 | 4 | 3 | 5.270 | 0.941 | 0.350 | True |
| job_0_n_173_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 8 | 2 | 3 | 4.867 | 0.952 | 0.356 | True |
| job_0_n_173_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c10 | 70 | 8 | 2 | 7 | 5.053 | 0.949 | 0.365 | True |
| job_0_n_173_id_2_beam_orig1_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c10 | 70 | 8 | 2 | 1 | 5.239 | 0.907 | 0.572 | True |
| job_0_n_173_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 8 | 4 | 4 | 5.456 | 0.911 | 0.408 | True |
| job_0_n_173_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c10 | 70 | 8 | 0 | 0 | 6.913 | 0.874 | 1.033 | False |
| job_0_n_173_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c10 | 70 | 8 | 0 | 5 | 20.956 | 0.785 | 0.865 | False |
| job_0_n_173_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c10 | 70 | 8 | 8 | 0 | 5.115 | 0.938 | 0.246 | True |
| job_0_n_173_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c10 | 70 | 8 | 8 | 2 | 5.518 | 0.926 | 0.642 | True |
| job_0_n_233_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 8 | 8 | 4 | 5.363 | 0.945 | 0.528 | True |
| job_0_n_233_id_1_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 8 | 8 | 3 | 5.580 | 0.944 | 0.523 | True |
| job_0_n_233_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 8 | 0 | 3 | 8.060 | 0.895 | 0.485 | False |
| job_0_n_233_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 8 | 1 | 0 | 6.479 | 0.913 | 0.578 | True |
| job_0_n_233_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c11 | 130 | 8 | 3 | 1 | 5.456 | 0.926 | 0.403 | True |
| job_0_n_233_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c11 | 130 | 8 | 3 | 5 | 5.177 | 0.926 | 0.432 | True |
| job_0_n_233_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c11 | 130 | 8 | 5 | 0 | 5.549 | 0.923 | 0.380 | True |
| job_0_n_233_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c11 | 130 | 8 | 3 | 6 | 5.239 | 0.924 | 0.565 | True |
| job_0_n_178_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c12 | 75 | 8 | 5 | 7 | 5.332 | 0.923 | 0.346 | True |
| job_0_n_178_id_1_beam_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c12 | 75 | 8 | 7 | 7 | 4.805 | 0.929 | 0.499 | True |
| job_0_n_178_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c12 | 75 | 8 | 3 | 6 | 4.650 | 0.933 | 0.534 | True |
| job_0_n_178_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c12 | 75 | 8 | 2 | 7 | 4.743 | 0.931 | 0.636 | True |
| job_0_n_178_id_4_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c12 | 75 | 8 | 8 | 6 | 4.619 | 0.933 | 0.679 | True |
| job_0_n_178_id_5_beam_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c12 | 75 | 8 | 8 | 1 | 4.464 | 0.934 | 0.673 | True |
| job_0_n_178_id_6_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c12 | 75 | 8 | 5 | 6 | 5.332 | 0.914 | 0.374 | True |
| job_0_n_178_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c12 | 75 | 8 | 4 | 4 | 5.425 | 0.909 | 0.740 | True |
| job_0_n_220_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c13 | 117 | 8 | 5 | 5 | 5.301 | 0.938 | 0.370 | True |
| job_0_n_220_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 8 | 7 | 2 | 5.084 | 0.939 | 0.468 | True |
| job_0_n_220_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_beam_c13 | 117 | 8 | 1 | 7 | 5.828 | 0.932 | 0.357 | True |
| job_0_n_220_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_beam_c13 | 117 | 8 | 1 | 7 | 6.107 | 0.930 | 0.548 | True |
| job_0_n_220_id_4_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c13 | 117 | 8 | 7 | 3 | 4.743 | 0.954 | 0.368 | True |
| job_0_n_220_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 8 | 7 | 3 | 4.836 | 0.938 | 0.417 | True |
| job_0_n_220_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c13 | 117 | 8 | 2 | 1 | 5.146 | 0.918 | 0.405 | True |
| job_0_n_220_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c13 | 117 | 8 | 4 | 2 | 5.394 | 0.920 | 0.870 | True |
| job_0_n_201_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 8 | 7 | 3 | 4.433 | 0.948 | 0.320 | True |
| job_0_n_201_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 8 | 8 | 4 | 4.371 | 0.954 | 0.514 | True |
| job_0_n_201_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 8 | 8 | 7 | 4.712 | 0.944 | 0.402 | True |
| job_0_n_201_id_3_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 8 | 8 | 3 | 4.681 | 0.948 | 0.385 | True |
| job_0_n_201_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_beam_c14 | 98 | 8 | 8 | 6 | 5.301 | 0.931 | 0.465 | True |
| job_0_n_201_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_beam_c14 | 98 | 8 | 6 | 5 | 5.208 | 0.927 | 0.331 | True |
| job_0_n_201_id_6_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | ir_beam_c14 | 98 | 8 | 6 | 7 | 4.681 | 0.939 | 0.382 | True |
| job_0_n_201_id_7_beam_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_beam_c14 | 98 | 8 | 5 | 6 | 4.464 | 0.942 | 0.381 | True |

#### IFNAR2 (medium) - 3 steered resampling (fk-steering) - native (self) sequence  (72 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c00 | 75 | 1 | 1 | 0 | 4.743 | 0.941 | 0.400 | True |
| job_0_n_178_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c00 | 75 | 1 | 1 | 0 | 5.177 | 0.928 | 0.405 | True |
| job_0_n_178_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 1 | 1 | 0 | 5.084 | 0.920 | 0.387 | True |
| job_0_n_178_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c00 | 75 | 1 | 1 | 0 | 4.464 | 0.941 | 0.424 | True |
| job_0_n_178_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 1 | 1 | 0 | 5.425 | 0.913 | 0.397 | True |
| job_0_n_178_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 1 | 1 | 0 | 5.425 | 0.913 | 0.397 | True |
| job_0_n_178_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 1 | 0 | 0 | 8.463 | 0.847 | 0.923 | False |
| job_0_n_178_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c00 | 75 | 1 | 0 | 0 | 8.711 | 0.844 | 0.912 | False |
| job_0_n_220_id_0_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c01 | 117 | 1 | 1 | 0 | 5.487 | 0.922 | 0.370 | True |
| job_0_n_220_id_1_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c01 | 117 | 1 | 1 | 0 | 5.425 | 0.924 | 0.402 | True |
| job_0_n_220_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c01 | 117 | 1 | 1 | 0 | 5.022 | 0.942 | 0.280 | True |
| job_0_n_220_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c01 | 117 | 1 | 1 | 0 | 6.324 | 0.910 | 0.396 | True |
| job_0_n_220_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 1 | 1 | 0 | 6.603 | 0.908 | 0.296 | True |
| job_0_n_220_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 1 | 1 | 0 | 6.603 | 0.908 | 0.296 | True |
| job_0_n_220_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c01 | 117 | 1 | 1 | 0 | 5.270 | 0.929 | 0.443 | True |
| job_0_n_220_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 1 | 1 | 0 | 5.270 | 0.929 | 0.429 | True |
| job_0_n_201_id_0_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 1 | 0 | 5.642 | 0.908 | 0.397 | True |
| job_0_n_201_id_1_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c02 | 98 | 1 | 0 | 0 | 5.766 | 0.899 | 0.401 | False |
| job_0_n_201_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 1 | 0 | 5.456 | 0.936 | 0.363 | True |
| job_0_n_201_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 1 | 0 | 5.456 | 0.936 | 0.363 | True |
| job_0_n_201_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c02 | 98 | 1 | 1 | 0 | 5.735 | 0.935 | 0.301 | True |
| job_0_n_201_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 1 | 0 | 5.735 | 0.934 | 0.328 | True |
| job_0_n_201_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 0 | 0 | 8.122 | 0.896 | 0.355 | False |
| job_0_n_201_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 1 | 0 | 0 | 8.091 | 0.899 | 0.340 | False |
| job_0_n_278_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 1 | 0 | 0 | 7.037 | 0.912 | 0.709 | False |
| job_0_n_278_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 1 | 0 | 0 | 9.331 | 0.928 | 0.711 | False |
| job_0_n_278_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.727 | 0.932 | 0.660 | True |
| job_0_n_278_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.355 | 0.936 | 0.587 | True |
| job_0_n_278_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.944 | 0.924 | 0.337 | True |
| job_0_n_278_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.448 | 0.929 | 0.392 | True |
| job_0_n_278_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.386 | 0.925 | 1.020 | True |
| job_0_n_278_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 1 | 1 | 0 | 6.417 | 0.906 | 0.489 | True |
| job_0_n_269_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 1 | 0 | 0 | 9.517 | 0.841 | 0.620 | False |
| job_0_n_269_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 1 | 0 | 0 | 9.517 | 0.841 | 0.620 | False |
| job_0_n_269_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c04 | 166 | 1 | 0 | 0 | 14.012 | 0.907 | 0.454 | False |
| job_0_n_269_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 1 | 0 | 0 | 14.787 | 0.904 | 0.448 | False |
| job_0_n_269_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 1 | 1 | 0 | 5.952 | 0.925 | 0.383 | True |
| job_0_n_269_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 1 | 1 | 0 | 5.952 | 0.925 | 0.383 | True |
| job_0_n_269_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 1 | 1 | 0 | 5.921 | 0.919 | 0.649 | True |
| job_0_n_269_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c04 | 166 | 1 | 1 | 0 | 5.859 | 0.916 | 0.455 | True |
| job_0_n_218_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c05 | 115 | 1 | 1 | 0 | 6.851 | 0.913 | 0.440 | True |
| job_0_n_218_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c05 | 115 | 1 | 0 | 0 | 7.502 | 0.873 | 0.337 | False |
| job_0_n_218_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c05 | 115 | 1 | 1 | 0 | 5.797 | 0.933 | 0.357 | True |
| job_0_n_218_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 1 | 1 | 0 | 5.146 | 0.950 | 0.449 | True |
| job_0_n_218_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 1 | 1 | 0 | 5.456 | 0.929 | 0.299 | True |
| job_0_n_218_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 1 | 1 | 0 | 5.456 | 0.929 | 0.299 | True |
| job_0_n_218_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 1 | 0 | 0 | 6.479 | 0.891 | 0.436 | False |
| job_0_n_218_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 1 | 0 | 0 | 6.479 | 0.891 | 0.436 | False |
| job_0_n_227_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.425 | 0.919 | 0.493 | True |
| job_0_n_227_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.270 | 0.923 | 0.583 | True |
| job_0_n_227_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.177 | 0.929 | 0.432 | True |
| job_0_n_227_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.828 | 0.904 | 0.422 | True |
| job_0_n_227_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.425 | 0.911 | 0.307 | True |
| job_0_n_227_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c06 | 124 | 1 | 1 | 0 | 5.394 | 0.911 | 0.313 | True |
| job_0_n_227_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c06 | 124 | 1 | 0 | 0 | 7.502 | 0.923 | 0.860 | False |
| job_0_n_227_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 1 | 0 | 0 | 7.440 | 0.924 | 0.882 | False |
| job_0_n_203_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c07 | 100 | 1 | 0 | 0 | 6.448 | 0.878 | 0.464 | False |
| job_0_n_203_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 1 | 0 | 0 | 6.014 | 0.875 | 0.581 | False |
| job_0_n_203_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c07 | 100 | 1 | 1 | 0 | 6.572 | 0.910 | 0.358 | True |
| job_0_n_203_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c07 | 100 | 1 | 1 | 0 | 6.572 | 0.910 | 0.358 | True |
| job_0_n_203_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 1 | 1 | 0 | 6.665 | 0.908 | 0.978 | True |
| job_0_n_203_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 1 | 1 | 0 | 6.665 | 0.908 | 0.978 | True |
| job_0_n_203_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c07 | 100 | 1 | 1 | 0 | 5.549 | 0.933 | 0.335 | True |
| job_0_n_203_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 1 | 1 | 0 | 5.208 | 0.937 | 0.363 | True |
| job_0_n_260_id_0_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 1 | 0 | 0 | 8.432 | 0.856 | 0.505 | False |
| job_0_n_260_id_1_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 1 | 0 | 0 | 8.432 | 0.856 | 0.505 | False |
| job_0_n_260_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 1 | 1 | 0 | 6.014 | 0.908 | 0.599 | True |
| job_0_n_260_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 1 | 0 | 0 | 15.748 | 0.897 | 0.352 | False |
| job_0_n_260_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 1 | 0 | 0 | 7.440 | 0.909 | 0.757 | False |
| job_0_n_260_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 1 | 0 | 0 | 7.843 | 0.904 | 0.814 | False |
| job_0_n_260_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 1 | 1 | 0 | 6.355 | 0.907 | 0.547 | True |
| job_0_n_260_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 1 | 1 | 0 | 6.355 | 0.909 | 0.531 | True |

#### IFNAR2 (medium) - 3 steered resampling (fk-steering) - ProteinMPNN redesign  (72 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c00 | 75 | 8 | 8 | 7 | 4.805 | 0.932 | 0.777 | True |
| job_0_n_178_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c00 | 75 | 8 | 7 | 0 | 4.681 | 0.929 | 0.753 | True |
| job_0_n_178_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 8 | 8 | 2 | 4.123 | 0.950 | 0.348 | True |
| job_0_n_178_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c00 | 75 | 8 | 8 | 6 | 4.216 | 0.948 | 0.345 | True |
| job_0_n_178_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 8 | 0 | 4 | 19.933 | 0.749 | 0.362 | False |
| job_0_n_178_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 8 | 2 | 6 | 4.526 | 0.934 | 0.525 | True |
| job_0_n_178_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c00 | 75 | 8 | 0 | 3 | 10.013 | 0.780 | 1.231 | False |
| job_0_n_178_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c00 | 75 | 8 | 0 | 7 | 8.091 | 0.811 | 0.953 | False |
| job_0_n_220_id_0_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c01 | 117 | 8 | 7 | 3 | 5.363 | 0.942 | 0.407 | True |
| job_0_n_220_id_1_fk_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c01 | 117 | 8 | 6 | 5 | 4.867 | 0.950 | 0.420 | True |
| job_0_n_220_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c01 | 117 | 8 | 0 | 1 | 7.502 | 0.904 | 0.365 | False |
| job_0_n_220_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c01 | 117 | 8 | 1 | 7 | 6.448 | 0.903 | 0.531 | True |
| job_0_n_220_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 8 | 4 | 2 | 5.611 | 0.931 | 0.390 | True |
| job_0_n_220_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 8 | 3 | 1 | 5.239 | 0.939 | 0.437 | True |
| job_0_n_220_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c01 | 117 | 8 | 2 | 4 | 4.774 | 0.949 | 0.359 | True |
| job_0_n_220_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c01 | 117 | 8 | 1 | 6 | 5.270 | 0.932 | 0.450 | True |
| job_0_n_201_id_0_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 4 | 1 | 5.022 | 0.923 | 0.693 | True |
| job_0_n_201_id_1_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c02 | 98 | 8 | 0 | 7 | 6.324 | 0.865 | 0.668 | False |
| job_0_n_201_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 7 | 7 | 5.456 | 0.934 | 0.475 | True |
| job_0_n_201_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 6 | 7 | 5.394 | 0.938 | 0.477 | True |
| job_0_n_201_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c02 | 98 | 8 | 8 | 3 | 6.231 | 0.919 | 0.497 | True |
| job_0_n_201_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 7 | 2 | 5.735 | 0.932 | 0.572 | True |
| job_0_n_201_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 4 | 6 | 5.952 | 0.928 | 0.389 | True |
| job_0_n_201_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c02 | 98 | 8 | 6 | 2 | 5.704 | 0.935 | 0.591 | True |
| job_0_n_278_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 8 | 3 | 4 | 6.603 | 0.918 | 0.581 | True |
| job_0_n_278_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 8 | 0 | 2 | 7.843 | 0.929 | 0.774 | False |
| job_0_n_278_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 8 | 8 | 3 | 4.960 | 0.952 | 0.331 | True |
| job_0_n_278_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 8 | 6 | 0 | 5.518 | 0.941 | 0.465 | True |
| job_0_n_278_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c03 | 175 | 8 | 6 | 5 | 5.797 | 0.929 | 0.433 | True |
| job_0_n_278_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c03 | 175 | 8 | 5 | 4 | 6.045 | 0.940 | 0.432 | True |
| job_0_n_278_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c03 | 175 | 8 | 3 | 4 | 6.386 | 0.934 | 0.671 | True |
| job_0_n_278_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c03 | 175 | 8 | 7 | 6 | 4.774 | 0.942 | 0.717 | True |
| job_0_n_269_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 8 | 0 | 3 | 8.928 | 0.829 | 0.920 | False |
| job_0_n_269_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 8 | 0 | 0 | 8.277 | 0.839 | 1.045 | False |
| job_0_n_269_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c04 | 166 | 8 | 0 | 7 | 19.561 | 0.862 | 0.398 | False |
| job_0_n_269_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 8 | 0 | 1 | 21.235 | 0.873 | 0.412 | False |
| job_0_n_269_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 8 | 7 | 6 | 6.107 | 0.939 | 0.533 | True |
| job_0_n_269_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c04 | 166 | 8 | 7 | 0 | 5.456 | 0.943 | 0.605 | True |
| job_0_n_269_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c04 | 166 | 8 | 7 | 6 | 5.394 | 0.935 | 0.473 | True |
| job_0_n_269_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c04 | 166 | 8 | 7 | 0 | 5.704 | 0.907 | 0.479 | True |
| job_0_n_218_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c05 | 115 | 8 | 8 | 0 | 5.549 | 0.941 | 0.431 | True |
| job_0_n_218_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c05 | 115 | 8 | 4 | 6 | 5.828 | 0.930 | 0.403 | True |
| job_0_n_218_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c05 | 115 | 8 | 8 | 7 | 5.239 | 0.952 | 0.537 | True |
| job_0_n_218_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 8 | 8 | 1 | 5.022 | 0.954 | 0.523 | True |
| job_0_n_218_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 8 | 8 | 6 | 4.619 | 0.950 | 0.545 | True |
| job_0_n_218_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 8 | 8 | 7 | 4.557 | 0.958 | 0.462 | True |
| job_0_n_218_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 8 | 3 | 0 | 6.138 | 0.906 | 0.486 | True |
| job_0_n_218_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c05 | 115 | 8 | 0 | 5 | 6.262 | 0.894 | 0.407 | False |
| job_0_n_227_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c06 | 124 | 8 | 5 | 5 | 5.611 | 0.905 | 0.565 | True |
| job_0_n_227_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 8 | 6 | 7 | 5.208 | 0.929 | 0.368 | True |
| job_0_n_227_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c06 | 124 | 8 | 8 | 5 | 5.146 | 0.933 | 0.487 | True |
| job_0_n_227_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 8 | 7 | 0 | 5.270 | 0.927 | 0.579 | True |
| job_0_n_227_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c06 | 124 | 8 | 7 | 0 | 5.177 | 0.931 | 0.400 | True |
| job_0_n_227_id_5_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c06 | 124 | 8 | 6 | 3 | 5.363 | 0.922 | 0.465 | True |
| job_0_n_227_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | ir_fk_c06 | 124 | 8 | 7 | 4 | 5.797 | 0.938 | 0.727 | True |
| job_0_n_227_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | ir_fk_c06 | 124 | 8 | 3 | 1 | 6.479 | 0.924 | 0.710 | True |
| job_0_n_203_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | ir_fk_c07 | 100 | 8 | 8 | 4 | 5.146 | 0.915 | 0.467 | True |
| job_0_n_203_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 8 | 3 | 2 | 5.239 | 0.913 | 0.563 | True |
| job_0_n_203_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c07 | 100 | 8 | 7 | 7 | 5.983 | 0.920 | 0.394 | True |
| job_0_n_203_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | ir_fk_c07 | 100 | 8 | 6 | 2 | 6.169 | 0.923 | 0.454 | True |
| job_0_n_203_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 8 | 6 | 6 | 5.487 | 0.923 | 0.601 | True |
| job_0_n_203_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 8 | 6 | 0 | 5.394 | 0.934 | 0.485 | True |
| job_0_n_203_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c07 | 100 | 8 | 0 | 1 | 21.824 | 0.852 | 0.415 | False |
| job_0_n_203_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c07 | 100 | 8 | 0 | 6 | 21.576 | 0.833 | 0.458 | False |
| job_0_n_260_id_0_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 8 | 0 | 7 | 6.882 | 0.884 | 0.724 | False |
| job_0_n_260_id_1_fk_orig0_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 8 | 0 | 5 | 6.975 | 0.890 | 0.581 | False |
| job_0_n_260_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 8 | 8 | 0 | 4.991 | 0.938 | 0.608 | True |
| job_0_n_260_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 8 | 8 | 1 | 5.177 | 0.945 | 0.578 | True |
| job_0_n_260_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 8 | 0 | 3 | 7.254 | 0.937 | 0.582 | False |
| job_0_n_260_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 8 | 0 | 4 | 21.390 | 0.886 | 0.477 | False |
| job_0_n_260_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | ir_fk_c08 | 157 | 8 | 0 | 3 | 22.227 | 0.887 | 0.712 | False |
| job_0_n_260_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | ir_fk_c08 | 157 | 8 | 0 | 7 | 7.223 | 0.926 | 0.667 | False |

#### IFNAR2 (medium) - 4 tree search (mcts) - native (self) sequence  (57 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br1-s300to400br4 | ir_mcts_c00 | 75 | 1 | 0 | 0 | 6.913 | 0.886 | 0.355 | False |
| job_0_n_178_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br5 | ir_mcts_c00 | 75 | 1 | 1 | 0 | 6.262 | 0.904 | 0.438 | True |
| job_0_n_178_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | ir_mcts_c00 | 75 | 1 | 0 | 0 | 8.618 | 0.893 | 0.395 | False |
| job_0_n_220_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br1-s300to400br2 | ir_mcts_c01 | 117 | 1 | 1 | 0 | 5.828 | 0.902 | 0.365 | True |
| job_0_n_220_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br1-s300to400br1 | ir_mcts_c01 | 117 | 1 | 1 | 0 | 5.084 | 0.940 | 0.444 | True |
| job_0_n_220_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br2-s300to400br0 | ir_mcts_c01 | 117 | 1 | 1 | 0 | 4.712 | 0.932 | 0.357 | True |
| job_0_n_201_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | ir_mcts_c02 | 98 | 1 | 1 | 0 | 5.022 | 0.952 | 0.332 | True |
| job_0_n_201_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br1-s300to400br3 | ir_mcts_c02 | 98 | 1 | 0 | 0 | 7.905 | 0.874 | 0.379 | False |
| job_0_n_201_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br0-s300to400br1 | ir_mcts_c02 | 98 | 1 | 0 | 0 | 19.716 | 0.733 | 0.915 | False |
| job_0_n_278_id_0_mcts_orig0-s0to100br3-s100to200br0-s200to300br0-s300to400br4 | ir_mcts_c03 | 175 | 1 | 1 | 0 | 5.704 | 0.922 | 0.405 | True |
| job_0_n_278_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br2-s300to400br2 | ir_mcts_c03 | 175 | 1 | 1 | 0 | 5.332 | 0.938 | 0.509 | True |
| job_0_n_278_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br2-s300to400br5 | ir_mcts_c03 | 175 | 1 | 1 | 0 | 5.642 | 0.929 | 0.532 | True |
| job_0_n_269_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | ir_mcts_c04 | 166 | 1 | 1 | 0 | 4.712 | 0.954 | 0.531 | True |
| job_0_n_269_id_1_mcts_orig1-s0to100br2-s100to200br1-s200to300br3-s300to400br5 | ir_mcts_c04 | 166 | 1 | 1 | 0 | 5.518 | 0.914 | 0.374 | True |
| job_0_n_269_id_2_mcts_orig2-s0to100br2-s100to200br2-s200to300br2-s300to400br3 | ir_mcts_c04 | 166 | 1 | 1 | 0 | 5.270 | 0.956 | 0.377 | True |
| job_0_n_218_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br1-s300to400br4 | ir_mcts_c05 | 115 | 1 | 0 | 0 | 13.919 | 0.842 | 0.362 | False |
| job_0_n_218_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br0 | ir_mcts_c05 | 115 | 1 | 0 | 0 | 18.910 | 0.837 | 0.513 | False |
| job_0_n_218_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br3-s300to400br3 | ir_mcts_c05 | 115 | 1 | 0 | 0 | 13.795 | 0.841 | 0.442 | False |
| job_0_n_227_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c06 | 124 | 1 | 1 | 0 | 4.681 | 0.949 | 0.402 | True |
| job_0_n_227_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c06 | 124 | 1 | 1 | 0 | 5.611 | 0.915 | 0.365 | True |
| job_0_n_227_id_2_mcts_orig2-s0to100br3-s100to200br1-s200to300br0-s300to400br1 | ir_mcts_c06 | 124 | 1 | 1 | 0 | 5.487 | 0.914 | 0.513 | True |
| job_0_n_203_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br6 | ir_mcts_c07 | 100 | 1 | 1 | 0 | 4.929 | 0.924 | 0.332 | True |
| job_0_n_203_id_1_mcts_orig1-s0to100br1-s100to200br1-s200to300br0-s300to400br5 | ir_mcts_c07 | 100 | 1 | 0 | 0 | 7.130 | 0.875 | 0.530 | False |
| job_0_n_203_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br0-s300to400br7 | ir_mcts_c07 | 100 | 1 | 1 | 0 | 6.324 | 0.901 | 0.382 | True |
| job_0_n_260_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br1-s300to400br0 | ir_mcts_c08 | 157 | 1 | 1 | 0 | 6.293 | 0.913 | 0.406 | True |
| job_0_n_260_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br0 | ir_mcts_c08 | 157 | 1 | 0 | 0 | 25.358 | 0.884 | 0.340 | False |
| job_0_n_260_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br2-s300to400br0 | ir_mcts_c08 | 157 | 1 | 1 | 0 | 5.425 | 0.930 | 0.367 | True |
| job_0_n_254_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br2-s300to400br5 | ir_mcts_c09 | 151 | 1 | 1 | 0 | 5.828 | 0.934 | 0.275 | True |
| job_0_n_254_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br2-s300to400br5 | ir_mcts_c09 | 151 | 1 | 1 | 0 | 5.580 | 0.946 | 0.337 | True |
| job_0_n_254_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br3-s300to400br1 | ir_mcts_c09 | 151 | 1 | 1 | 0 | 5.394 | 0.943 | 0.427 | True |
| job_0_n_173_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | ir_mcts_c10 | 70 | 1 | 1 | 0 | 4.867 | 0.924 | 0.291 | True |
| job_0_n_173_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br1 | ir_mcts_c10 | 70 | 1 | 0 | 0 | 6.510 | 0.878 | 0.444 | False |
| job_0_n_173_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | ir_mcts_c10 | 70 | 1 | 1 | 0 | 5.239 | 0.940 | 0.409 | True |
| job_0_n_233_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br1 | ir_mcts_c11 | 130 | 1 | 1 | 0 | 5.177 | 0.909 | 0.487 | True |
| job_0_n_233_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br4 | ir_mcts_c11 | 130 | 1 | 0 | 0 | 11.160 | 0.877 | 0.994 | False |
| job_0_n_233_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br1-s300to400br2 | ir_mcts_c11 | 130 | 1 | 0 | 0 | 7.347 | 0.887 | 0.556 | False |
| job_0_n_178_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | ir_mcts_c12 | 75 | 1 | 1 | 0 | 6.448 | 0.906 | 0.366 | True |
| job_0_n_178_id_1_mcts_orig1-s0to100br2-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c12 | 75 | 1 | 0 | 0 | 5.425 | 0.892 | 0.593 | False |
| job_0_n_178_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c12 | 75 | 1 | 1 | 0 | 4.743 | 0.925 | 0.199 | True |
| job_0_n_220_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_mcts_c13 | 117 | 1 | 0 | 0 | 20.150 | 0.762 | 11.397 | False |
| job_0_n_220_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br2 | ir_mcts_c13 | 117 | 1 | 0 | 0 | 7.936 | 0.828 | 0.971 | False |
| job_0_n_220_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br0-s300to400br0 | ir_mcts_c13 | 117 | 1 | 1 | 0 | 5.394 | 0.925 | 0.926 | True |
| job_0_n_201_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c14 | 98 | 1 | 1 | 0 | 5.332 | 0.929 | 0.351 | True |
| job_0_n_201_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br3 | ir_mcts_c14 | 98 | 1 | 1 | 0 | 4.836 | 0.942 | 0.362 | True |
| job_0_n_201_id_2_mcts_orig2-s0to100br1-s100to200br3-s200to300br0-s300to400br4 | ir_mcts_c14 | 98 | 1 | 1 | 0 | 5.952 | 0.923 | 0.311 | True |
| job_0_n_278_id_0_mcts_orig0-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c15 | 175 | 1 | 1 | 0 | 5.239 | 0.925 | 0.484 | True |
| job_0_n_278_id_1_mcts_orig1-s0to100br1-s100to200br1-s200to300br0-s300to400br4 | ir_mcts_c15 | 175 | 1 | 0 | 0 | 7.409 | 0.935 | 0.433 | False |
| job_0_n_278_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | ir_mcts_c15 | 175 | 1 | 1 | 0 | 5.363 | 0.928 | 0.407 | True |
| job_0_n_269_id_0_mcts_orig0-s0to100br0-s100to200br3-s200to300br3-s300to400br2 | ir_mcts_c16 | 166 | 1 | 1 | 0 | 5.425 | 0.943 | 0.415 | True |
| job_0_n_269_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br2-s300to400br4 | ir_mcts_c16 | 166 | 1 | 1 | 0 | 5.053 | 0.953 | 0.352 | True |
| job_0_n_269_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br2-s300to400br0 | ir_mcts_c16 | 166 | 1 | 1 | 0 | 5.456 | 0.940 | 0.357 | True |
| job_0_n_218_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c17 | 115 | 1 | 0 | 0 | 15.686 | 0.831 | 0.485 | False |
| job_0_n_218_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br2-s300to400br2 | ir_mcts_c17 | 115 | 1 | 0 | 0 | 6.975 | 0.886 | 0.469 | False |
| job_0_n_218_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br3-s300to400br0 | ir_mcts_c17 | 115 | 1 | 0 | 0 | 10.974 | 0.878 | 0.418 | False |
| job_0_n_227_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br2-s300to400br5 | ir_mcts_c18 | 124 | 1 | 1 | 0 | 5.146 | 0.940 | 0.375 | True |
| job_0_n_227_id_1_mcts_orig1-s0to100br3-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c18 | 124 | 1 | 0 | 0 | 7.378 | 0.917 | 0.494 | False |
| job_0_n_227_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c18 | 124 | 1 | 1 | 0 | 5.456 | 0.921 | 0.429 | True |

#### IFNAR2 (medium) - 4 tree search (mcts) - ProteinMPNN redesign  (57 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br1-s300to400br4 | ir_mcts_c00 | 75 | 8 | 2 | 0 | 5.642 | 0.926 | 0.468 | True |
| job_0_n_178_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br5 | ir_mcts_c00 | 75 | 8 | 1 | 3 | 6.169 | 0.922 | 0.526 | True |
| job_0_n_178_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | ir_mcts_c00 | 75 | 8 | 0 | 2 | 15.934 | 0.823 | 0.365 | False |
| job_0_n_220_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br1-s300to400br2 | ir_mcts_c01 | 117 | 8 | 1 | 0 | 5.642 | 0.908 | 0.723 | True |
| job_0_n_220_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br1-s300to400br1 | ir_mcts_c01 | 117 | 8 | 8 | 4 | 4.743 | 0.948 | 0.504 | True |
| job_0_n_220_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br2-s300to400br0 | ir_mcts_c01 | 117 | 8 | 5 | 4 | 5.146 | 0.923 | 0.465 | True |
| job_0_n_201_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | ir_mcts_c02 | 98 | 8 | 8 | 5 | 5.053 | 0.955 | 0.498 | True |
| job_0_n_201_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br1-s300to400br3 | ir_mcts_c02 | 98 | 8 | 0 | 7 | 6.541 | 0.894 | 0.617 | False |
| job_0_n_201_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br0-s300to400br1 | ir_mcts_c02 | 98 | 8 | 0 | 0 | 21.390 | 0.788 | 0.843 | False |
| job_0_n_278_id_0_mcts_orig0-s0to100br3-s100to200br0-s200to300br0-s300to400br4 | ir_mcts_c03 | 175 | 8 | 8 | 7 | 5.332 | 0.925 | 0.523 | True |
| job_0_n_278_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br2-s300to400br2 | ir_mcts_c03 | 175 | 8 | 7 | 0 | 5.115 | 0.939 | 0.351 | True |
| job_0_n_278_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br2-s300to400br5 | ir_mcts_c03 | 175 | 8 | 0 | 7 | 18.538 | 0.872 | 0.745 | False |
| job_0_n_269_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | ir_mcts_c04 | 166 | 8 | 8 | 0 | 4.929 | 0.936 | 0.528 | True |
| job_0_n_269_id_1_mcts_orig1-s0to100br2-s100to200br1-s200to300br3-s300to400br5 | ir_mcts_c04 | 166 | 8 | 8 | 2 | 5.146 | 0.934 | 0.550 | True |
| job_0_n_269_id_2_mcts_orig2-s0to100br2-s100to200br2-s200to300br2-s300to400br3 | ir_mcts_c04 | 166 | 8 | 7 | 1 | 5.363 | 0.948 | 0.461 | True |
| job_0_n_218_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br1-s300to400br4 | ir_mcts_c05 | 115 | 8 | 0 | 4 | 7.533 | 0.906 | 0.380 | False |
| job_0_n_218_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br0 | ir_mcts_c05 | 115 | 8 | 0 | 5 | 11.160 | 0.875 | 0.399 | False |
| job_0_n_218_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br3-s300to400br3 | ir_mcts_c05 | 115 | 8 | 1 | 7 | 6.882 | 0.913 | 0.443 | True |
| job_0_n_227_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c06 | 124 | 8 | 8 | 5 | 4.526 | 0.955 | 0.424 | True |
| job_0_n_227_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c06 | 124 | 8 | 7 | 0 | 5.828 | 0.915 | 0.432 | True |
| job_0_n_227_id_2_mcts_orig2-s0to100br3-s100to200br1-s200to300br0-s300to400br1 | ir_mcts_c06 | 124 | 8 | 0 | 5 | 6.417 | 0.859 | 0.612 | False |
| job_0_n_203_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br6 | ir_mcts_c07 | 100 | 8 | 6 | 4 | 4.929 | 0.923 | 0.463 | True |
| job_0_n_203_id_1_mcts_orig1-s0to100br1-s100to200br1-s200to300br0-s300to400br5 | ir_mcts_c07 | 100 | 8 | 0 | 0 | 7.223 | 0.884 | 0.488 | False |
| job_0_n_203_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br0-s300to400br7 | ir_mcts_c07 | 100 | 8 | 3 | 1 | 6.076 | 0.914 | 0.506 | True |
| job_0_n_260_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br1-s300to400br0 | ir_mcts_c08 | 157 | 8 | 5 | 3 | 6.293 | 0.924 | 0.499 | True |
| job_0_n_260_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br0 | ir_mcts_c08 | 157 | 8 | 2 | 7 | 6.510 | 0.943 | 0.540 | True |
| job_0_n_260_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br2-s300to400br0 | ir_mcts_c08 | 157 | 8 | 7 | 1 | 5.797 | 0.929 | 0.511 | True |
| job_0_n_254_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br2-s300to400br5 | ir_mcts_c09 | 151 | 8 | 3 | 0 | 5.332 | 0.951 | 0.379 | True |
| job_0_n_254_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br2-s300to400br5 | ir_mcts_c09 | 151 | 8 | 8 | 4 | 5.270 | 0.955 | 0.461 | True |
| job_0_n_254_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br3-s300to400br1 | ir_mcts_c09 | 151 | 8 | 4 | 5 | 5.394 | 0.945 | 0.511 | True |
| job_0_n_173_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | ir_mcts_c10 | 70 | 8 | 3 | 7 | 4.898 | 0.922 | 0.513 | True |
| job_0_n_173_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br1 | ir_mcts_c10 | 70 | 8 | 2 | 5 | 5.239 | 0.913 | 1.024 | True |
| job_0_n_173_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | ir_mcts_c10 | 70 | 8 | 8 | 3 | 4.960 | 0.947 | 0.418 | True |
| job_0_n_233_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br1 | ir_mcts_c11 | 130 | 8 | 8 | 5 | 4.526 | 0.950 | 0.520 | True |
| job_0_n_233_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br4 | ir_mcts_c11 | 130 | 8 | 0 | 0 | 8.029 | 0.901 | 1.382 | False |
| job_0_n_233_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br1-s300to400br2 | ir_mcts_c11 | 130 | 8 | 0 | 6 | 8.060 | 0.869 | 0.547 | False |
| job_0_n_178_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | ir_mcts_c12 | 75 | 8 | 2 | 5 | 5.270 | 0.933 | 0.510 | True |
| job_0_n_178_id_1_mcts_orig1-s0to100br2-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c12 | 75 | 8 | 5 | 0 | 4.867 | 0.922 | 0.996 | True |
| job_0_n_178_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c12 | 75 | 8 | 3 | 2 | 4.588 | 0.931 | 0.321 | True |
| job_0_n_220_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | ir_mcts_c13 | 117 | 8 | 0 | 7 | 9.300 | 0.927 | 0.443 | False |
| job_0_n_220_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br2 | ir_mcts_c13 | 117 | 8 | 0 | 5 | 7.006 | 0.858 | 2.333 | False |
| job_0_n_220_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br0-s300to400br0 | ir_mcts_c13 | 117 | 8 | 4 | 3 | 5.704 | 0.913 | 0.699 | True |
| job_0_n_201_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c14 | 98 | 8 | 8 | 1 | 5.425 | 0.931 | 0.393 | True |
| job_0_n_201_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br0-s300to400br3 | ir_mcts_c14 | 98 | 8 | 6 | 1 | 4.588 | 0.955 | 0.436 | True |
| job_0_n_201_id_2_mcts_orig2-s0to100br1-s100to200br3-s200to300br0-s300to400br4 | ir_mcts_c14 | 98 | 8 | 1 | 2 | 6.820 | 0.920 | 0.590 | True |
| job_0_n_278_id_0_mcts_orig0-s0to100br1-s100to200br0-s200to300br0-s300to400br2 | ir_mcts_c15 | 175 | 8 | 6 | 4 | 5.797 | 0.919 | 0.585 | True |
| job_0_n_278_id_1_mcts_orig1-s0to100br1-s100to200br1-s200to300br0-s300to400br4 | ir_mcts_c15 | 175 | 8 | 1 | 0 | 6.820 | 0.933 | 0.508 | True |
| job_0_n_278_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | ir_mcts_c15 | 175 | 8 | 8 | 4 | 5.301 | 0.934 | 0.585 | True |
| job_0_n_269_id_0_mcts_orig0-s0to100br0-s100to200br3-s200to300br3-s300to400br2 | ir_mcts_c16 | 166 | 8 | 3 | 4 | 6.231 | 0.922 | 0.642 | True |
| job_0_n_269_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br2-s300to400br4 | ir_mcts_c16 | 166 | 8 | 6 | 1 | 5.270 | 0.946 | 0.448 | True |
| job_0_n_269_id_2_mcts_orig2-s0to100br0-s100to200br3-s200to300br2-s300to400br0 | ir_mcts_c16 | 166 | 8 | 1 | 0 | 5.518 | 0.947 | 0.439 | True |
| job_0_n_218_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c17 | 115 | 8 | 0 | 7 | 18.011 | 0.813 | 0.573 | False |
| job_0_n_218_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br2-s300to400br2 | ir_mcts_c17 | 115 | 8 | 1 | 7 | 6.076 | 0.923 | 0.475 | True |
| job_0_n_218_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br3-s300to400br0 | ir_mcts_c17 | 115 | 8 | 0 | 4 | 7.223 | 0.920 | 0.431 | False |
| job_0_n_227_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br2-s300to400br5 | ir_mcts_c18 | 124 | 8 | 6 | 1 | 5.518 | 0.934 | 0.422 | True |
| job_0_n_227_id_1_mcts_orig1-s0to100br3-s100to200br1-s200to300br0-s300to400br3 | ir_mcts_c18 | 124 | 8 | 1 | 2 | 6.851 | 0.939 | 0.451 | True |
| job_0_n_227_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br2-s300to400br0 | ir_mcts_c18 | 124 | 8 | 7 | 0 | 5.301 | 0.938 | 0.470 | True |

#### IFNAR2 (medium) - 5 model-seeded refinement, repo-internal variant - native (self) sequence  (54 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_single_orig0 | ir_refine_c00 | 75 | 1 | 1 | 0 | 5.363 | 0.907 | 0.068 | True |
| job_0_n_178_id_1_single_orig1 | ir_refine_c00 | 75 | 1 | 0 | 0 | 21.080 | 0.810 | 0.053 | False |
| job_0_n_178_id_2_single_orig2 | ir_refine_c00 | 75 | 1 | 0 | 0 | 17.081 | 0.783 | 0.214 | False |
| job_0_n_178_id_3_single_orig3 | ir_refine_c00 | 75 | 1 | 0 | 0 | 21.049 | 0.816 | 0.056 | False |
| job_0_n_178_id_4_single_orig4 | ir_refine_c00 | 75 | 1 | 0 | 0 | 21.018 | 0.714 | 0.100 | False |
| job_0_n_178_id_5_single_orig5 | ir_refine_c00 | 75 | 1 | 0 | 0 | 18.073 | 0.728 | 0.135 | False |
| job_0_n_220_id_0_single_orig0 | ir_refine_c01 | 117 | 1 | 0 | 0 | 7.688 | 0.857 | 0.430 | False |
| job_0_n_220_id_1_single_orig1 | ir_refine_c01 | 117 | 1 | 0 | 0 | 5.766 | 0.891 | 0.138 | False |
| job_0_n_220_id_2_single_orig2 | ir_refine_c01 | 117 | 1 | 0 | 0 | 14.911 | 0.838 | 0.156 | False |
| job_0_n_220_id_3_single_orig3 | ir_refine_c01 | 117 | 1 | 0 | 0 | 19.902 | 0.851 | 0.095 | False |
| job_0_n_220_id_4_single_orig4 | ir_refine_c01 | 117 | 1 | 1 | 0 | 4.185 | 0.943 | 0.065 | True |
| job_0_n_220_id_5_single_orig5 | ir_refine_c01 | 117 | 1 | 0 | 0 | 8.091 | 0.844 | 0.350 | False |
| job_0_n_201_id_0_single_orig0 | ir_refine_c02 | 98 | 1 | 0 | 0 | 8.835 | 0.836 | 0.129 | False |
| job_0_n_201_id_1_single_orig1 | ir_refine_c02 | 98 | 1 | 1 | 0 | 4.991 | 0.920 | 0.062 | True |
| job_0_n_201_id_2_single_orig2 | ir_refine_c02 | 98 | 1 | 0 | 0 | 7.192 | 0.894 | 0.100 | False |
| job_0_n_201_id_3_single_orig3 | ir_refine_c02 | 98 | 1 | 0 | 0 | 14.477 | 0.856 | 0.132 | False |
| job_0_n_201_id_4_single_orig4 | ir_refine_c02 | 98 | 1 | 1 | 0 | 4.526 | 0.939 | 0.085 | True |
| job_0_n_201_id_5_single_orig5 | ir_refine_c02 | 98 | 1 | 0 | 0 | 23.870 | 0.789 | 0.119 | False |
| job_0_n_278_id_0_single_orig0 | ir_refine_c03 | 175 | 1 | 1 | 0 | 6.262 | 0.917 | 0.158 | True |
| job_0_n_278_id_1_single_orig1 | ir_refine_c03 | 175 | 1 | 0 | 0 | 22.847 | 0.723 | 6.017 | False |
| job_0_n_278_id_2_single_orig2 | ir_refine_c03 | 175 | 1 | 0 | 0 | 10.633 | 0.901 | 0.077 | False |
| job_0_n_278_id_3_single_orig3 | ir_refine_c03 | 175 | 1 | 0 | 0 | 6.572 | 0.878 | 0.162 | False |
| job_0_n_278_id_4_single_orig4 | ir_refine_c03 | 175 | 1 | 1 | 0 | 6.355 | 0.917 | 0.155 | True |
| job_0_n_278_id_5_single_orig5 | ir_refine_c03 | 175 | 1 | 1 | 0 | 4.836 | 0.956 | 0.068 | True |
| job_0_n_269_id_0_single_orig0 | ir_refine_c04 | 166 | 1 | 1 | 0 | 6.665 | 0.926 | 0.076 | True |
| job_0_n_269_id_1_single_orig1 | ir_refine_c04 | 166 | 1 | 0 | 0 | 17.422 | 0.848 | 0.190 | False |
| job_0_n_269_id_2_single_orig2 | ir_refine_c04 | 166 | 1 | 0 | 0 | 6.417 | 0.875 | 0.492 | False |
| job_0_n_269_id_3_single_orig3 | ir_refine_c04 | 166 | 1 | 1 | 0 | 4.712 | 0.941 | 0.097 | True |
| job_0_n_269_id_4_single_orig4 | ir_refine_c04 | 166 | 1 | 0 | 0 | 27.280 | 0.885 | 0.121 | False |
| job_0_n_269_id_5_single_orig5 | ir_refine_c04 | 166 | 1 | 0 | 0 | 7.812 | 0.893 | 0.116 | False |
| job_0_n_218_id_0_single_orig0 | ir_refine_c05 | 115 | 1 | 0 | 0 | 18.476 | 0.867 | 0.071 | False |
| job_0_n_218_id_1_single_orig1 | ir_refine_c05 | 115 | 1 | 1 | 0 | 5.859 | 0.943 | 0.054 | True |
| job_0_n_218_id_2_single_orig2 | ir_refine_c05 | 115 | 1 | 0 | 0 | 22.785 | 0.794 | 0.158 | False |
| job_0_n_218_id_3_single_orig3 | ir_refine_c05 | 115 | 1 | 1 | 0 | 4.929 | 0.932 | 0.097 | True |
| job_0_n_218_id_4_single_orig4 | ir_refine_c05 | 115 | 1 | 0 | 0 | 26.133 | 0.868 | 0.113 | False |
| job_0_n_218_id_5_single_orig5 | ir_refine_c05 | 115 | 1 | 0 | 0 | 10.726 | 0.863 | 0.099 | False |
| job_0_n_227_id_0_single_orig0 | ir_refine_c06 | 124 | 1 | 1 | 0 | 5.735 | 0.931 | 0.071 | True |
| job_0_n_227_id_1_single_orig1 | ir_refine_c06 | 124 | 1 | 0 | 0 | 9.300 | 0.937 | 0.055 | False |
| job_0_n_227_id_2_single_orig2 | ir_refine_c06 | 124 | 1 | 0 | 0 | 7.099 | 0.912 | 0.070 | False |
| job_0_n_227_id_3_single_orig3 | ir_refine_c06 | 124 | 1 | 0 | 0 | 27.404 | 0.804 | 0.323 | False |
| job_0_n_227_id_4_single_orig4 | ir_refine_c06 | 124 | 1 | 1 | 0 | 5.208 | 0.941 | 0.061 | True |
| job_0_n_227_id_5_single_orig5 | ir_refine_c06 | 124 | 1 | 0 | 0 | 7.688 | 0.894 | 0.120 | False |
| job_0_n_203_id_0_single_orig0 | ir_refine_c07 | 100 | 1 | 0 | 0 | 22.444 | 0.802 | 0.123 | False |
| job_0_n_203_id_1_single_orig1 | ir_refine_c07 | 100 | 1 | 0 | 0 | 23.901 | 0.791 | 0.215 | False |
| job_0_n_203_id_2_single_orig2 | ir_refine_c07 | 100 | 1 | 0 | 0 | 10.230 | 0.845 | 0.227 | False |
| job_0_n_203_id_3_single_orig3 | ir_refine_c07 | 100 | 1 | 0 | 0 | 22.227 | 0.804 | 0.106 | False |
| job_0_n_203_id_4_single_orig4 | ir_refine_c07 | 100 | 1 | 1 | 0 | 5.239 | 0.938 | 0.088 | True |
| job_0_n_203_id_5_single_orig5 | ir_refine_c07 | 100 | 1 | 1 | 0 | 6.262 | 0.909 | 0.071 | True |
| job_0_n_260_id_0_single_orig0 | ir_refine_c08 | 157 | 1 | 0 | 0 | 7.936 | 0.925 | 0.068 | False |
| job_0_n_260_id_1_single_orig1 | ir_refine_c08 | 157 | 1 | 0 | 0 | 27.404 | 0.884 | 0.132 | False |
| job_0_n_260_id_2_single_orig2 | ir_refine_c08 | 157 | 1 | 0 | 0 | 24.676 | 0.796 | 0.215 | False |
| job_0_n_260_id_3_single_orig3 | ir_refine_c08 | 157 | 1 | 1 | 0 | 5.766 | 0.912 | 0.223 | True |
| job_0_n_260_id_4_single_orig4 | ir_refine_c08 | 157 | 1 | 0 | 0 | 8.060 | 0.917 | 0.105 | False |
| job_0_n_260_id_5_single_orig5 | ir_refine_c08 | 157 | 1 | 0 | 0 | 5.146 | 0.897 | 0.165 | False |

#### IFNAR2 (medium) - 5 model-seeded refinement, repo-internal variant - ProteinMPNN redesign  (54 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_178_id_0_single_orig0 | ir_refine_c00 | 75 | 8 | 5 | 2 | 4.557 | 0.934 | 0.339 | True |
| job_0_n_178_id_1_single_orig1 | ir_refine_c00 | 75 | 8 | 0 | 3 | 14.973 | 0.895 | 0.281 | False |
| job_0_n_178_id_2_single_orig2 | ir_refine_c00 | 75 | 8 | 4 | 3 | 4.774 | 0.925 | 0.446 | True |
| job_0_n_178_id_3_single_orig3 | ir_refine_c00 | 75 | 8 | 0 | 2 | 19.747 | 0.821 | 0.197 | False |
| job_0_n_178_id_4_single_orig4 | ir_refine_c00 | 75 | 8 | 0 | 4 | 7.843 | 0.859 | 0.559 | False |
| job_0_n_178_id_5_single_orig5 | ir_refine_c00 | 75 | 8 | 0 | 1 | 7.068 | 0.898 | 0.344 | False |
| job_0_n_220_id_0_single_orig0 | ir_refine_c01 | 117 | 8 | 0 | 5 | 8.959 | 0.898 | 0.722 | False |
| job_0_n_220_id_1_single_orig1 | ir_refine_c01 | 117 | 8 | 6 | 0 | 4.898 | 0.931 | 0.607 | True |
| job_0_n_220_id_2_single_orig2 | ir_refine_c01 | 117 | 8 | 0 | 1 | 10.385 | 0.864 | 0.579 | False |
| job_0_n_220_id_3_single_orig3 | ir_refine_c01 | 117 | 8 | 0 | 0 | 19.530 | 0.875 | 0.322 | False |
| job_0_n_220_id_4_single_orig4 | ir_refine_c01 | 117 | 8 | 8 | 3 | 4.247 | 0.946 | 0.380 | True |
| job_0_n_220_id_5_single_orig5 | ir_refine_c01 | 117 | 8 | 0 | 7 | 8.742 | 0.871 | 1.128 | False |
| job_0_n_201_id_0_single_orig0 | ir_refine_c02 | 98 | 8 | 0 | 5 | 6.138 | 0.869 | 0.755 | False |
| job_0_n_201_id_1_single_orig1 | ir_refine_c02 | 98 | 8 | 8 | 0 | 4.681 | 0.947 | 0.621 | True |
| job_0_n_201_id_2_single_orig2 | ir_refine_c02 | 98 | 8 | 1 | 2 | 6.293 | 0.915 | 0.524 | True |
| job_0_n_201_id_3_single_orig3 | ir_refine_c02 | 98 | 8 | 0 | 0 | 11.501 | 0.893 | 0.438 | False |
| job_0_n_201_id_4_single_orig4 | ir_refine_c02 | 98 | 8 | 8 | 7 | 4.464 | 0.945 | 0.330 | True |
| job_0_n_201_id_5_single_orig5 | ir_refine_c02 | 98 | 8 | 0 | 4 | 13.950 | 0.847 | 0.455 | False |
| job_0_n_278_id_0_single_orig0 | ir_refine_c03 | 175 | 8 | 4 | 5 | 5.859 | 0.918 | 0.480 | True |
| job_0_n_278_id_1_single_orig1 | ir_refine_c03 | 175 | 8 | 0 | 4 | 21.545 | 0.802 | 1.450 | False |
| job_0_n_278_id_2_single_orig2 | ir_refine_c03 | 175 | 8 | 0 | 5 | 7.223 | 0.905 | 0.891 | False |
| job_0_n_278_id_3_single_orig3 | ir_refine_c03 | 175 | 8 | 0 | 3 | 6.293 | 0.895 | 0.495 | False |
| job_0_n_278_id_4_single_orig4 | ir_refine_c03 | 175 | 8 | 0 | 6 | 7.471 | 0.895 | 0.590 | False |
| job_0_n_278_id_5_single_orig5 | ir_refine_c03 | 175 | 8 | 3 | 2 | 5.084 | 0.952 | 0.352 | True |
| job_0_n_269_id_0_single_orig0 | ir_refine_c04 | 166 | 8 | 0 | 6 | 12.524 | 0.895 | 0.430 | False |
| job_0_n_269_id_1_single_orig1 | ir_refine_c04 | 166 | 8 | 0 | 7 | 21.855 | 0.840 | 1.008 | False |
| job_0_n_269_id_2_single_orig2 | ir_refine_c04 | 166 | 8 | 0 | 1 | 6.417 | 0.884 | 0.381 | False |
| job_0_n_269_id_3_single_orig3 | ir_refine_c04 | 166 | 8 | 7 | 4 | 4.929 | 0.933 | 0.679 | True |
| job_0_n_269_id_4_single_orig4 | ir_refine_c04 | 166 | 8 | 0 | 4 | 28.055 | 0.883 | 0.592 | False |
| job_0_n_269_id_5_single_orig5 | ir_refine_c04 | 166 | 8 | 0 | 3 | 22.630 | 0.911 | 0.493 | False |
| job_0_n_218_id_0_single_orig0 | ir_refine_c05 | 115 | 8 | 0 | 4 | 18.755 | 0.834 | 0.432 | False |
| job_0_n_218_id_1_single_orig1 | ir_refine_c05 | 115 | 8 | 8 | 5 | 6.076 | 0.940 | 0.405 | True |
| job_0_n_218_id_2_single_orig2 | ir_refine_c05 | 115 | 8 | 0 | 6 | 24.521 | 0.819 | 0.744 | False |
| job_0_n_218_id_3_single_orig3 | ir_refine_c05 | 115 | 8 | 7 | 4 | 4.805 | 0.939 | 0.526 | True |
| job_0_n_218_id_4_single_orig4 | ir_refine_c05 | 115 | 8 | 0 | 5 | 23.684 | 0.868 | 0.515 | False |
| job_0_n_218_id_5_single_orig5 | ir_refine_c05 | 115 | 8 | 0 | 2 | 10.168 | 0.900 | 0.394 | False |
| job_0_n_227_id_0_single_orig0 | ir_refine_c06 | 124 | 8 | 6 | 2 | 5.921 | 0.942 | 0.437 | True |
| job_0_n_227_id_1_single_orig1 | ir_refine_c06 | 124 | 8 | 0 | 0 | 7.657 | 0.949 | 0.430 | False |
| job_0_n_227_id_2_single_orig2 | ir_refine_c06 | 124 | 8 | 3 | 6 | 6.448 | 0.926 | 0.468 | True |
| job_0_n_227_id_3_single_orig3 | ir_refine_c06 | 124 | 8 | 0 | 3 | 24.056 | 0.798 | 2.567 | False |
| job_0_n_227_id_4_single_orig4 | ir_refine_c06 | 124 | 8 | 0 | 2 | 20.088 | 0.896 | 0.498 | False |
| job_0_n_227_id_5_single_orig5 | ir_refine_c06 | 124 | 8 | 7 | 4 | 5.301 | 0.939 | 0.989 | True |
| job_0_n_203_id_0_single_orig0 | ir_refine_c07 | 100 | 8 | 1 | 3 | 6.293 | 0.904 | 0.584 | True |
| job_0_n_203_id_1_single_orig1 | ir_refine_c07 | 100 | 8 | 0 | 4 | 22.661 | 0.810 | 0.512 | False |
| job_0_n_203_id_2_single_orig2 | ir_refine_c07 | 100 | 8 | 2 | 0 | 6.603 | 0.917 | 0.345 | True |
| job_0_n_203_id_3_single_orig3 | ir_refine_c07 | 100 | 8 | 0 | 2 | 22.816 | 0.852 | 0.379 | False |
| job_0_n_203_id_4_single_orig4 | ir_refine_c07 | 100 | 8 | 4 | 2 | 5.766 | 0.930 | 0.651 | True |
| job_0_n_203_id_5_single_orig5 | ir_refine_c07 | 100 | 8 | 1 | 1 | 5.704 | 0.927 | 0.582 | True |
| job_0_n_260_id_0_single_orig0 | ir_refine_c08 | 157 | 8 | 2 | 3 | 6.262 | 0.944 | 0.299 | True |
| job_0_n_260_id_1_single_orig1 | ir_refine_c08 | 157 | 8 | 0 | 6 | 11.749 | 0.923 | 0.329 | False |
| job_0_n_260_id_2_single_orig2 | ir_refine_c08 | 157 | 8 | 0 | 2 | 25.451 | 0.831 | 0.693 | False |
| job_0_n_260_id_3_single_orig3 | ir_refine_c08 | 157 | 8 | 2 | 7 | 6.386 | 0.912 | 0.452 | True |
| job_0_n_260_id_4_single_orig4 | ir_refine_c08 | 157 | 8 | 5 | 7 | 5.549 | 0.945 | 0.294 | True |
| job_0_n_260_id_5_single_orig5 | ir_refine_c08 | 157 | 8 | 0 | 4 | 5.394 | 0.890 | 0.464 | False |


</details>

<details><summary>VEGFA</summary>

#### VEGFA (hard) - 1 independent sampling - native (self) sequence  (352 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_single_orig0 | vg_indep_c00 | 66 | 1 | 0 | 0 | 17.081 | 0.758 | 0.384 | False |
| job_0_n_254_id_10_single_orig10 | vg_indep_c00 | 66 | 1 | 0 | 0 | 10.633 | 0.842 | 0.553 | False |
| job_0_n_254_id_11_single_orig11 | vg_indep_c00 | 66 | 1 | 0 | 0 | 9.641 | 0.796 | 0.395 | False |
| job_0_n_254_id_12_single_orig12 | vg_indep_c00 | 66 | 1 | 0 | 0 | 26.195 | 0.715 | 0.641 | False |
| job_0_n_254_id_13_single_orig13 | vg_indep_c00 | 66 | 1 | 0 | 0 | 25.048 | 0.719 | 0.552 | False |
| job_0_n_254_id_14_single_orig14 | vg_indep_c00 | 66 | 1 | 0 | 0 | 27.187 | 0.538 | 2.636 | False |
| job_0_n_254_id_15_single_orig15 | vg_indep_c00 | 66 | 1 | 0 | 0 | 22.506 | 0.776 | 0.244 | False |
| job_0_n_254_id_1_single_orig1 | vg_indep_c00 | 66 | 1 | 0 | 0 | 21.948 | 0.723 | 0.796 | False |
| job_0_n_254_id_2_single_orig2 | vg_indep_c00 | 66 | 1 | 0 | 0 | 25.854 | 0.654 | 0.721 | False |
| job_0_n_254_id_3_single_orig3 | vg_indep_c00 | 66 | 1 | 0 | 0 | 26.071 | 0.642 | 1.156 | False |
| job_0_n_254_id_4_single_orig4 | vg_indep_c00 | 66 | 1 | 0 | 0 | 21.328 | 0.689 | 1.553 | False |
| job_0_n_254_id_5_single_orig5 | vg_indep_c00 | 66 | 1 | 0 | 0 | 8.897 | 0.893 | 0.418 | False |
| job_0_n_254_id_6_single_orig6 | vg_indep_c00 | 66 | 1 | 0 | 0 | 10.075 | 0.880 | 0.455 | False |
| job_0_n_254_id_7_single_orig7 | vg_indep_c00 | 66 | 1 | 0 | 0 | 26.381 | 0.691 | 0.936 | False |
| job_0_n_254_id_8_single_orig8 | vg_indep_c00 | 66 | 1 | 0 | 0 | 25.048 | 0.612 | 0.682 | False |
| job_0_n_254_id_9_single_orig9 | vg_indep_c00 | 66 | 1 | 0 | 0 | 20.026 | 0.690 | 0.403 | False |
| job_0_n_255_id_0_single_orig0 | vg_indep_c01 | 67 | 1 | 0 | 0 | 21.452 | 0.786 | 0.337 | False |
| job_0_n_255_id_10_single_orig10 | vg_indep_c01 | 67 | 1 | 0 | 0 | 25.389 | 0.665 | 0.515 | False |
| job_0_n_255_id_11_single_orig11 | vg_indep_c01 | 67 | 1 | 0 | 0 | 25.544 | 0.626 | 0.650 | False |
| job_0_n_255_id_12_single_orig12 | vg_indep_c01 | 67 | 1 | 0 | 0 | 25.203 | 0.746 | 0.288 | False |
| job_0_n_255_id_13_single_orig13 | vg_indep_c01 | 67 | 1 | 0 | 0 | 22.134 | 0.755 | 0.340 | False |
| job_0_n_255_id_14_single_orig14 | vg_indep_c01 | 67 | 1 | 0 | 0 | 19.282 | 0.723 | 0.678 | False |
| job_0_n_255_id_15_single_orig15 | vg_indep_c01 | 67 | 1 | 0 | 0 | 12.121 | 0.854 | 0.526 | False |
| job_0_n_255_id_1_single_orig1 | vg_indep_c01 | 67 | 1 | 0 | 0 | 11.625 | 0.808 | 0.333 | False |
| job_0_n_255_id_2_single_orig2 | vg_indep_c01 | 67 | 1 | 0 | 0 | 14.725 | 0.797 | 0.544 | False |
| job_0_n_255_id_3_single_orig3 | vg_indep_c01 | 67 | 1 | 0 | 0 | 24.862 | 0.714 | 1.588 | False |
| job_0_n_255_id_4_single_orig4 | vg_indep_c01 | 67 | 1 | 0 | 0 | 23.994 | 0.679 | 1.024 | False |
| job_0_n_255_id_5_single_orig5 | vg_indep_c01 | 67 | 1 | 0 | 0 | 25.854 | 0.743 | 0.377 | False |
| job_0_n_255_id_6_single_orig6 | vg_indep_c01 | 67 | 1 | 0 | 0 | 24.180 | 0.740 | 0.387 | False |
| job_0_n_255_id_7_single_orig7 | vg_indep_c01 | 67 | 1 | 0 | 0 | 8.804 | 0.887 | 0.389 | False |
| job_0_n_255_id_8_single_orig8 | vg_indep_c01 | 67 | 1 | 0 | 0 | 8.432 | 0.904 | 0.262 | False |
| job_0_n_255_id_9_single_orig9 | vg_indep_c01 | 67 | 1 | 0 | 0 | 26.629 | 0.773 | 0.854 | False |
| job_0_n_266_id_0_single_orig0 | vg_indep_c02 | 78 | 1 | 0 | 0 | 14.446 | 0.887 | 0.174 | False |
| job_0_n_266_id_10_single_orig10 | vg_indep_c02 | 78 | 1 | 0 | 0 | 26.660 | 0.640 | 0.677 | False |
| job_0_n_266_id_11_single_orig11 | vg_indep_c02 | 78 | 1 | 0 | 0 | 24.800 | 0.680 | 1.333 | False |
| job_0_n_266_id_12_single_orig12 | vg_indep_c02 | 78 | 1 | 0 | 0 | 24.862 | 0.685 | 0.681 | False |
| job_0_n_266_id_13_single_orig13 | vg_indep_c02 | 78 | 1 | 0 | 0 | 19.313 | 0.629 | 0.415 | False |
| job_0_n_266_id_14_single_orig14 | vg_indep_c02 | 78 | 1 | 0 | 0 | 26.598 | 0.590 | 11.467 | False |
| job_0_n_266_id_15_single_orig15 | vg_indep_c02 | 78 | 1 | 1 | 0 | 6.851 | 0.917 | 0.514 | True |
| job_0_n_266_id_1_single_orig1 | vg_indep_c02 | 78 | 1 | 0 | 0 | 17.050 | 0.789 | 0.515 | False |
| job_0_n_266_id_2_single_orig2 | vg_indep_c02 | 78 | 1 | 0 | 0 | 20.057 | 0.829 | 0.393 | False |
| job_0_n_266_id_3_single_orig3 | vg_indep_c02 | 78 | 1 | 0 | 0 | 25.854 | 0.757 | 0.438 | False |
| job_0_n_266_id_4_single_orig4 | vg_indep_c02 | 78 | 1 | 0 | 0 | 19.716 | 0.654 | 0.349 | False |
| job_0_n_266_id_5_single_orig5 | vg_indep_c02 | 78 | 1 | 0 | 0 | 24.490 | 0.773 | 0.653 | False |
| job_0_n_266_id_6_single_orig6 | vg_indep_c02 | 78 | 1 | 0 | 0 | 24.335 | 0.817 | 0.223 | False |
| job_0_n_266_id_7_single_orig7 | vg_indep_c02 | 78 | 1 | 0 | 0 | 25.885 | 0.632 | 0.950 | False |
| job_0_n_266_id_8_single_orig8 | vg_indep_c02 | 78 | 1 | 0 | 0 | 14.384 | 0.825 | 0.759 | False |
| job_0_n_266_id_9_single_orig9 | vg_indep_c02 | 78 | 1 | 0 | 0 | 26.877 | 0.810 | 0.462 | False |
| job_0_n_291_id_0_single_orig0 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.241 | 0.682 | 2.423 | False |
| job_0_n_291_id_10_single_orig10 | vg_indep_c03 | 103 | 1 | 0 | 0 | 24.955 | 0.779 | 0.812 | False |
| job_0_n_291_id_11_single_orig11 | vg_indep_c03 | 103 | 1 | 0 | 0 | 17.918 | 0.864 | 0.339 | False |
| job_0_n_291_id_12_single_orig12 | vg_indep_c03 | 103 | 1 | 0 | 0 | 25.203 | 0.828 | 0.405 | False |
| job_0_n_291_id_13_single_orig13 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.055 | 0.752 | 0.624 | False |
| job_0_n_291_id_14_single_orig14 | vg_indep_c03 | 103 | 1 | 0 | 0 | 11.377 | 0.897 | 0.460 | False |
| job_0_n_291_id_15_single_orig15 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.024 | 0.671 | 2.495 | False |
| job_0_n_291_id_1_single_orig1 | vg_indep_c03 | 103 | 1 | 0 | 0 | 18.166 | 0.861 | 0.401 | False |
| job_0_n_291_id_2_single_orig2 | vg_indep_c03 | 103 | 1 | 0 | 0 | 22.444 | 0.870 | 0.400 | False |
| job_0_n_291_id_3_single_orig3 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.396 | 0.680 | 1.457 | False |
| job_0_n_291_id_4_single_orig4 | vg_indep_c03 | 103 | 1 | 0 | 0 | 21.452 | 0.810 | 0.360 | False |
| job_0_n_291_id_5_single_orig5 | vg_indep_c03 | 103 | 1 | 0 | 0 | 26.536 | 0.765 | 0.626 | False |
| job_0_n_291_id_6_single_orig6 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.148 | 0.714 | 1.395 | False |
| job_0_n_291_id_7_single_orig7 | vg_indep_c03 | 103 | 1 | 0 | 0 | 28.210 | 0.701 | 1.293 | False |
| job_0_n_291_id_8_single_orig8 | vg_indep_c03 | 103 | 1 | 0 | 0 | 27.404 | 0.782 | 0.848 | False |
| job_0_n_291_id_9_single_orig9 | vg_indep_c03 | 103 | 1 | 0 | 0 | 27.900 | 0.683 | 2.455 | False |
| job_0_n_272_id_0_single_orig0 | vg_indep_c04 | 84 | 1 | 0 | 0 | 25.482 | 0.767 | 0.396 | False |
| job_0_n_272_id_10_single_orig10 | vg_indep_c04 | 84 | 1 | 0 | 0 | 11.656 | 0.864 | 0.546 | False |
| job_0_n_272_id_11_single_orig11 | vg_indep_c04 | 84 | 1 | 0 | 0 | 26.567 | 0.746 | 0.416 | False |
| job_0_n_272_id_12_single_orig12 | vg_indep_c04 | 84 | 1 | 0 | 0 | 25.916 | 0.694 | 1.371 | False |
| job_0_n_272_id_13_single_orig13 | vg_indep_c04 | 84 | 1 | 0 | 0 | 25.637 | 0.787 | 0.377 | False |
| job_0_n_272_id_14_single_orig14 | vg_indep_c04 | 84 | 1 | 0 | 0 | 24.304 | 0.773 | 0.538 | False |
| job_0_n_272_id_15_single_orig15 | vg_indep_c04 | 84 | 1 | 0 | 0 | 11.408 | 0.874 | 0.430 | False |
| job_0_n_272_id_1_single_orig1 | vg_indep_c04 | 84 | 1 | 0 | 0 | 13.454 | 0.890 | 0.335 | False |
| job_0_n_272_id_2_single_orig2 | vg_indep_c04 | 84 | 1 | 0 | 0 | 24.986 | 0.684 | 0.602 | False |
| job_0_n_272_id_3_single_orig3 | vg_indep_c04 | 84 | 1 | 0 | 0 | 22.041 | 0.785 | 0.586 | False |
| job_0_n_272_id_4_single_orig4 | vg_indep_c04 | 84 | 1 | 0 | 0 | 20.305 | 0.840 | 0.206 | False |
| job_0_n_272_id_5_single_orig5 | vg_indep_c04 | 84 | 1 | 0 | 0 | 15.035 | 0.886 | 0.318 | False |
| job_0_n_272_id_6_single_orig6 | vg_indep_c04 | 84 | 1 | 0 | 0 | 25.761 | 0.799 | 0.389 | False |
| job_0_n_272_id_7_single_orig7 | vg_indep_c04 | 84 | 1 | 0 | 0 | 25.947 | 0.654 | 0.704 | False |
| job_0_n_272_id_8_single_orig8 | vg_indep_c04 | 84 | 1 | 0 | 0 | 10.788 | 0.898 | 0.325 | False |
| job_0_n_272_id_9_single_orig9 | vg_indep_c04 | 84 | 1 | 0 | 0 | 14.849 | 0.877 | 0.363 | False |
| job_0_n_298_id_0_single_orig0 | vg_indep_c05 | 110 | 1 | 0 | 0 | 23.870 | 0.830 | 1.855 | False |
| job_0_n_298_id_10_single_orig10 | vg_indep_c05 | 110 | 1 | 0 | 0 | 8.029 | 0.909 | 0.514 | False |
| job_0_n_298_id_11_single_orig11 | vg_indep_c05 | 110 | 1 | 0 | 0 | 28.458 | 0.678 | 1.264 | False |
| job_0_n_298_id_12_single_orig12 | vg_indep_c05 | 110 | 1 | 0 | 0 | 26.443 | 0.774 | 0.868 | False |
| job_0_n_298_id_13_single_orig13 | vg_indep_c05 | 110 | 1 | 0 | 0 | 28.272 | 0.681 | 1.724 | False |
| job_0_n_298_id_14_single_orig14 | vg_indep_c05 | 110 | 1 | 0 | 0 | 25.854 | 0.827 | 0.896 | False |
| job_0_n_298_id_15_single_orig15 | vg_indep_c05 | 110 | 1 | 0 | 0 | 12.090 | 0.884 | 0.441 | False |
| job_0_n_298_id_1_single_orig1 | vg_indep_c05 | 110 | 1 | 0 | 0 | 13.826 | 0.917 | 0.427 | False |
| job_0_n_298_id_2_single_orig2 | vg_indep_c05 | 110 | 1 | 0 | 0 | 25.513 | 0.797 | 0.393 | False |
| job_0_n_298_id_3_single_orig3 | vg_indep_c05 | 110 | 1 | 0 | 0 | 26.722 | 0.770 | 0.496 | False |
| job_0_n_298_id_4_single_orig4 | vg_indep_c05 | 110 | 1 | 0 | 0 | 11.315 | 0.884 | 0.433 | False |
| job_0_n_298_id_5_single_orig5 | vg_indep_c05 | 110 | 1 | 0 | 0 | 26.257 | 0.774 | 0.342 | False |
| job_0_n_298_id_6_single_orig6 | vg_indep_c05 | 110 | 1 | 0 | 0 | 26.412 | 0.766 | 0.845 | False |
| job_0_n_298_id_7_single_orig7 | vg_indep_c05 | 110 | 1 | 0 | 0 | 18.197 | 0.867 | 0.459 | False |
| job_0_n_298_id_8_single_orig8 | vg_indep_c05 | 110 | 1 | 0 | 0 | 25.110 | 0.834 | 0.496 | False |
| job_0_n_298_id_9_single_orig9 | vg_indep_c05 | 110 | 1 | 0 | 0 | 24.056 | 0.772 | 0.655 | False |
| job_0_n_251_id_0_single_orig0 | vg_indep_c06 | 63 | 1 | 0 | 0 | 8.494 | 0.827 | 0.518 | False |
| job_0_n_251_id_10_single_orig10 | vg_indep_c06 | 63 | 1 | 0 | 0 | 17.887 | 0.623 | 0.866 | False |
| job_0_n_251_id_11_single_orig11 | vg_indep_c06 | 63 | 1 | 0 | 0 | 24.738 | 0.703 | 0.480 | False |
| job_0_n_251_id_12_single_orig12 | vg_indep_c06 | 63 | 1 | 0 | 0 | 23.932 | 0.571 | 1.307 | False |
| job_0_n_251_id_13_single_orig13 | vg_indep_c06 | 63 | 1 | 0 | 0 | 17.980 | 0.779 | 0.207 | False |
| job_0_n_251_id_14_single_orig14 | vg_indep_c06 | 63 | 1 | 0 | 0 | 7.099 | 0.909 | 0.889 | False |
| job_0_n_251_id_15_single_orig15 | vg_indep_c06 | 63 | 1 | 0 | 0 | 23.498 | 0.595 | 0.949 | False |
| job_0_n_251_id_1_single_orig1 | vg_indep_c06 | 63 | 1 | 0 | 0 | 24.242 | 0.587 | 0.854 | False |
| job_0_n_251_id_2_single_orig2 | vg_indep_c06 | 63 | 1 | 0 | 0 | 23.684 | 0.767 | 0.219 | False |
| job_0_n_251_id_3_single_orig3 | vg_indep_c06 | 63 | 1 | 0 | 0 | 21.638 | 0.730 | 0.414 | False |
| job_0_n_251_id_4_single_orig4 | vg_indep_c06 | 63 | 1 | 0 | 0 | 7.068 | 0.916 | 0.469 | False |
| job_0_n_251_id_5_single_orig5 | vg_indep_c06 | 63 | 1 | 0 | 0 | 24.180 | 0.661 | 1.161 | False |
| job_0_n_251_id_6_single_orig6 | vg_indep_c06 | 63 | 1 | 0 | 0 | 20.088 | 0.741 | 0.418 | False |
| job_0_n_251_id_7_single_orig7 | vg_indep_c06 | 63 | 1 | 0 | 0 | 18.383 | 0.756 | 0.485 | False |
| job_0_n_251_id_8_single_orig8 | vg_indep_c06 | 63 | 1 | 0 | 0 | 22.289 | 0.659 | 0.470 | False |
| job_0_n_251_id_9_single_orig9 | vg_indep_c06 | 63 | 1 | 0 | 0 | 7.719 | 0.915 | 0.246 | False |
| job_0_n_322_id_0_single_orig0 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.551 | 0.650 | 3.786 | False |
| job_0_n_322_id_10_single_orig10 | vg_indep_c07 | 134 | 1 | 0 | 0 | 17.019 | 0.865 | 0.351 | False |
| job_0_n_322_id_11_single_orig11 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.675 | 0.639 | 2.335 | False |
| job_0_n_322_id_12_single_orig12 | vg_indep_c07 | 134 | 1 | 0 | 0 | 23.343 | 0.822 | 0.709 | False |
| job_0_n_322_id_13_single_orig13 | vg_indep_c07 | 134 | 1 | 0 | 0 | 9.176 | 0.883 | 0.525 | False |
| job_0_n_322_id_14_single_orig14 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.365 | 0.696 | 5.161 | False |
| job_0_n_322_id_15_single_orig15 | vg_indep_c07 | 134 | 1 | 0 | 0 | 10.168 | 0.884 | 0.726 | False |
| job_0_n_322_id_1_single_orig1 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.520 | 0.591 | 3.327 | False |
| job_0_n_322_id_2_single_orig2 | vg_indep_c07 | 134 | 1 | 0 | 0 | 25.141 | 0.815 | 0.425 | False |
| job_0_n_322_id_3_single_orig3 | vg_indep_c07 | 134 | 1 | 0 | 0 | 12.958 | 0.872 | 0.443 | False |
| job_0_n_322_id_4_single_orig4 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.210 | 0.679 | 4.268 | False |
| job_0_n_322_id_5_single_orig5 | vg_indep_c07 | 134 | 1 | 0 | 0 | 25.327 | 0.889 | 0.513 | False |
| job_0_n_322_id_6_single_orig6 | vg_indep_c07 | 134 | 1 | 0 | 0 | 26.195 | 0.811 | 0.422 | False |
| job_0_n_322_id_7_single_orig7 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.365 | 0.654 | 3.687 | False |
| job_0_n_322_id_8_single_orig8 | vg_indep_c07 | 134 | 1 | 0 | 0 | 28.117 | 0.703 | 2.952 | False |
| job_0_n_322_id_9_single_orig9 | vg_indep_c07 | 134 | 1 | 0 | 0 | 14.787 | 0.930 | 0.480 | False |
| job_0_n_283_id_0_single_orig0 | vg_indep_c08 | 95 | 1 | 0 | 0 | 22.599 | 0.752 | 0.640 | False |
| job_0_n_283_id_10_single_orig10 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.838 | 0.702 | 1.731 | False |
| job_0_n_283_id_11_single_orig11 | vg_indep_c08 | 95 | 1 | 0 | 0 | 15.965 | 0.845 | 0.396 | False |
| job_0_n_283_id_12_single_orig12 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.621 | 0.699 | 1.710 | False |
| job_0_n_283_id_13_single_orig13 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.683 | 0.695 | 1.909 | False |
| job_0_n_283_id_14_single_orig14 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.900 | 0.701 | 1.853 | False |
| job_0_n_283_id_15_single_orig15 | vg_indep_c08 | 95 | 1 | 0 | 0 | 24.459 | 0.744 | 0.795 | False |
| job_0_n_283_id_1_single_orig1 | vg_indep_c08 | 95 | 1 | 0 | 0 | 23.157 | 0.844 | 0.298 | False |
| job_0_n_283_id_2_single_orig2 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.714 | 0.709 | 1.772 | False |
| job_0_n_283_id_3_single_orig3 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.869 | 0.702 | 2.328 | False |
| job_0_n_283_id_4_single_orig4 | vg_indep_c08 | 95 | 1 | 0 | 0 | 21.080 | 0.838 | 0.532 | False |
| job_0_n_283_id_5_single_orig5 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.931 | 0.705 | 1.817 | False |
| job_0_n_283_id_6_single_orig6 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.931 | 0.698 | 1.924 | False |
| job_0_n_283_id_7_single_orig7 | vg_indep_c08 | 95 | 1 | 0 | 0 | 27.683 | 0.710 | 2.073 | False |
| job_0_n_283_id_8_single_orig8 | vg_indep_c08 | 95 | 1 | 0 | 0 | 28.148 | 0.693 | 1.161 | False |
| job_0_n_283_id_9_single_orig9 | vg_indep_c08 | 95 | 1 | 0 | 0 | 24.397 | 0.794 | 0.588 | False |
| job_0_n_294_id_0_single_orig0 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.551 | 0.669 | 2.113 | False |
| job_0_n_294_id_10_single_orig10 | vg_indep_c09 | 106 | 1 | 0 | 0 | 25.854 | 0.732 | 1.285 | False |
| job_0_n_294_id_11_single_orig11 | vg_indep_c09 | 106 | 1 | 1 | 0 | 6.851 | 0.911 | 0.383 | True |
| job_0_n_294_id_12_single_orig12 | vg_indep_c09 | 106 | 1 | 0 | 0 | 26.815 | 0.696 | 0.905 | False |
| job_0_n_294_id_13_single_orig13 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.334 | 0.699 | 2.354 | False |
| job_0_n_294_id_14_single_orig14 | vg_indep_c09 | 106 | 1 | 0 | 0 | 25.389 | 0.765 | 0.569 | False |
| job_0_n_294_id_15_single_orig15 | vg_indep_c09 | 106 | 1 | 0 | 0 | 25.017 | 0.797 | 0.793 | False |
| job_0_n_294_id_1_single_orig1 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.179 | 0.672 | 5.776 | False |
| job_0_n_294_id_2_single_orig2 | vg_indep_c09 | 106 | 1 | 0 | 0 | 13.392 | 0.872 | 0.561 | False |
| job_0_n_294_id_3_single_orig3 | vg_indep_c09 | 106 | 1 | 0 | 0 | 26.195 | 0.748 | 0.492 | False |
| job_0_n_294_id_4_single_orig4 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.396 | 0.673 | 1.767 | False |
| job_0_n_294_id_5_single_orig5 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.179 | 0.659 | 0.783 | False |
| job_0_n_294_id_6_single_orig6 | vg_indep_c09 | 106 | 1 | 0 | 0 | 27.900 | 0.704 | 1.867 | False |
| job_0_n_294_id_7_single_orig7 | vg_indep_c09 | 106 | 1 | 0 | 0 | 26.939 | 0.799 | 2.501 | False |
| job_0_n_294_id_8_single_orig8 | vg_indep_c09 | 106 | 1 | 0 | 0 | 26.288 | 0.795 | 0.542 | False |
| job_0_n_294_id_9_single_orig9 | vg_indep_c09 | 106 | 1 | 0 | 0 | 28.210 | 0.692 | 1.437 | False |
| job_0_n_327_id_0_single_orig0 | vg_indep_c10 | 139 | 1 | 0 | 0 | 26.474 | 0.847 | 0.367 | False |
| job_0_n_327_id_10_single_orig10 | vg_indep_c10 | 139 | 1 | 0 | 0 | 27.807 | 0.848 | 0.622 | False |
| job_0_n_327_id_11_single_orig11 | vg_indep_c10 | 139 | 1 | 0 | 0 | 14.508 | 0.880 | 0.907 | False |
| job_0_n_327_id_12_single_orig12 | vg_indep_c10 | 139 | 1 | 0 | 0 | 28.148 | 0.839 | 0.595 | False |
| job_0_n_327_id_13_single_orig13 | vg_indep_c10 | 139 | 1 | 0 | 0 | 28.086 | 0.704 | 2.588 | False |
| job_0_n_327_id_14_single_orig14 | vg_indep_c10 | 139 | 1 | 0 | 0 | 28.799 | 0.601 | 2.156 | False |
| job_0_n_327_id_15_single_orig15 | vg_indep_c10 | 139 | 1 | 0 | 0 | 25.203 | 0.839 | 0.612 | False |
| job_0_n_327_id_1_single_orig1 | vg_indep_c10 | 139 | 1 | 0 | 0 | 16.151 | 0.821 | 0.362 | False |
| job_0_n_327_id_2_single_orig2 | vg_indep_c10 | 139 | 1 | 0 | 0 | 25.358 | 0.818 | 0.422 | False |
| job_0_n_327_id_3_single_orig3 | vg_indep_c10 | 139 | 1 | 0 | 0 | 28.489 | 0.655 | 2.293 | False |
| job_0_n_327_id_4_single_orig4 | vg_indep_c10 | 139 | 1 | 0 | 0 | 25.296 | 0.751 | 0.428 | False |
| job_0_n_327_id_5_single_orig5 | vg_indep_c10 | 139 | 1 | 0 | 0 | 27.559 | 0.767 | 0.672 | False |
| job_0_n_327_id_6_single_orig6 | vg_indep_c10 | 139 | 1 | 0 | 0 | 26.753 | 0.774 | 5.832 | False |
| job_0_n_327_id_7_single_orig7 | vg_indep_c10 | 139 | 1 | 0 | 0 | 24.459 | 0.879 | 0.504 | False |
| job_0_n_327_id_8_single_orig8 | vg_indep_c10 | 139 | 1 | 0 | 0 | 28.117 | 0.655 | 1.950 | False |
| job_0_n_327_id_9_single_orig9 | vg_indep_c10 | 139 | 1 | 0 | 0 | 27.218 | 0.755 | 0.590 | False |
| job_0_n_239_id_0_single_orig0 | vg_indep_c11 | 51 | 1 | 0 | 0 | 24.087 | 0.559 | 0.586 | False |
| job_0_n_239_id_10_single_orig10 | vg_indep_c11 | 51 | 1 | 0 | 0 | 19.654 | 0.580 | 0.740 | False |
| job_0_n_239_id_11_single_orig11 | vg_indep_c11 | 51 | 1 | 0 | 0 | 24.955 | 0.698 | 0.769 | False |
| job_0_n_239_id_12_single_orig12 | vg_indep_c11 | 51 | 1 | 0 | 0 | 24.583 | 0.626 | 0.896 | False |
| job_0_n_239_id_13_single_orig13 | vg_indep_c11 | 51 | 1 | 0 | 0 | 11.191 | 0.722 | 4.132 | False |
| job_0_n_239_id_14_single_orig14 | vg_indep_c11 | 51 | 1 | 0 | 0 | 19.902 | 0.633 | 0.647 | False |
| job_0_n_239_id_15_single_orig15 | vg_indep_c11 | 51 | 1 | 0 | 0 | 21.390 | 0.642 | 1.695 | False |
| job_0_n_239_id_1_single_orig1 | vg_indep_c11 | 51 | 1 | 0 | 0 | 21.731 | 0.682 | 0.576 | False |
| job_0_n_239_id_2_single_orig2 | vg_indep_c11 | 51 | 1 | 0 | 0 | 23.188 | 0.684 | 0.572 | False |
| job_0_n_239_id_3_single_orig3 | vg_indep_c11 | 51 | 1 | 0 | 0 | 24.552 | 0.693 | 0.528 | False |
| job_0_n_239_id_4_single_orig4 | vg_indep_c11 | 51 | 1 | 0 | 0 | 18.414 | 0.723 | 0.484 | False |
| job_0_n_239_id_5_single_orig5 | vg_indep_c11 | 51 | 1 | 0 | 0 | 15.469 | 0.797 | 0.480 | False |
| job_0_n_239_id_6_single_orig6 | vg_indep_c11 | 51 | 1 | 0 | 0 | 18.631 | 0.701 | 0.686 | False |
| job_0_n_239_id_7_single_orig7 | vg_indep_c11 | 51 | 1 | 0 | 0 | 8.370 | 0.861 | 0.596 | False |
| job_0_n_239_id_8_single_orig8 | vg_indep_c11 | 51 | 1 | 0 | 0 | 16.399 | 0.741 | 0.363 | False |
| job_0_n_239_id_9_single_orig9 | vg_indep_c11 | 51 | 1 | 0 | 0 | 23.932 | 0.457 | 1.351 | False |
| job_0_n_254_id_0_single_orig0 | vg_indep_c12 | 66 | 1 | 0 | 0 | 24.273 | 0.744 | 0.535 | False |
| job_0_n_254_id_10_single_orig10 | vg_indep_c12 | 66 | 1 | 0 | 0 | 25.792 | 0.692 | 0.457 | False |
| job_0_n_254_id_11_single_orig11 | vg_indep_c12 | 66 | 1 | 0 | 0 | 15.810 | 0.818 | 0.442 | False |
| job_0_n_254_id_12_single_orig12 | vg_indep_c12 | 66 | 1 | 0 | 0 | 13.113 | 0.772 | 0.291 | False |
| job_0_n_254_id_13_single_orig13 | vg_indep_c12 | 66 | 1 | 0 | 0 | 23.157 | 0.729 | 0.327 | False |
| job_0_n_254_id_14_single_orig14 | vg_indep_c12 | 66 | 1 | 0 | 0 | 22.289 | 0.651 | 7.826 | False |
| job_0_n_254_id_15_single_orig15 | vg_indep_c12 | 66 | 1 | 0 | 0 | 11.036 | 0.830 | 0.473 | False |
| job_0_n_254_id_1_single_orig1 | vg_indep_c12 | 66 | 1 | 0 | 0 | 25.978 | 0.534 | 0.902 | False |
| job_0_n_254_id_2_single_orig2 | vg_indep_c12 | 66 | 1 | 0 | 0 | 23.374 | 0.733 | 0.500 | False |
| job_0_n_254_id_3_single_orig3 | vg_indep_c12 | 66 | 1 | 0 | 0 | 10.385 | 0.910 | 0.998 | False |
| job_0_n_254_id_4_single_orig4 | vg_indep_c12 | 66 | 1 | 0 | 0 | 15.252 | 0.856 | 0.240 | False |
| job_0_n_254_id_5_single_orig5 | vg_indep_c12 | 66 | 1 | 0 | 0 | 19.871 | 0.744 | 0.563 | False |
| job_0_n_254_id_6_single_orig6 | vg_indep_c12 | 66 | 1 | 0 | 0 | 17.298 | 0.694 | 0.701 | False |
| job_0_n_254_id_7_single_orig7 | vg_indep_c12 | 66 | 1 | 0 | 0 | 18.042 | 0.733 | 0.542 | False |
| job_0_n_254_id_8_single_orig8 | vg_indep_c12 | 66 | 1 | 0 | 0 | 25.916 | 0.701 | 0.596 | False |
| job_0_n_254_id_9_single_orig9 | vg_indep_c12 | 66 | 1 | 0 | 0 | 21.979 | 0.783 | 0.248 | False |
| job_0_n_255_id_0_single_orig0 | vg_indep_c13 | 67 | 1 | 0 | 0 | 24.056 | 0.786 | 0.335 | False |
| job_0_n_255_id_10_single_orig10 | vg_indep_c13 | 67 | 1 | 0 | 0 | 15.407 | 0.808 | 0.966 | False |
| job_0_n_255_id_11_single_orig11 | vg_indep_c13 | 67 | 1 | 0 | 0 | 21.421 | 0.726 | 1.684 | False |
| job_0_n_255_id_12_single_orig12 | vg_indep_c13 | 67 | 1 | 0 | 0 | 22.692 | 0.776 | 0.417 | False |
| job_0_n_255_id_13_single_orig13 | vg_indep_c13 | 67 | 1 | 0 | 0 | 14.353 | 0.791 | 0.483 | False |
| job_0_n_255_id_14_single_orig14 | vg_indep_c13 | 67 | 1 | 0 | 0 | 25.792 | 0.584 | 1.244 | False |
| job_0_n_255_id_15_single_orig15 | vg_indep_c13 | 67 | 1 | 0 | 0 | 18.104 | 0.853 | 0.313 | False |
| job_0_n_255_id_1_single_orig1 | vg_indep_c13 | 67 | 1 | 0 | 0 | 26.567 | 0.683 | 0.697 | False |
| job_0_n_255_id_2_single_orig2 | vg_indep_c13 | 67 | 1 | 0 | 0 | 17.701 | 0.732 | 0.665 | False |
| job_0_n_255_id_3_single_orig3 | vg_indep_c13 | 67 | 1 | 0 | 0 | 15.252 | 0.855 | 1.623 | False |
| job_0_n_255_id_4_single_orig4 | vg_indep_c13 | 67 | 1 | 0 | 0 | 22.382 | 0.690 | 0.998 | False |
| job_0_n_255_id_5_single_orig5 | vg_indep_c13 | 67 | 1 | 0 | 0 | 24.583 | 0.772 | 0.373 | False |
| job_0_n_255_id_6_single_orig6 | vg_indep_c13 | 67 | 1 | 0 | 0 | 8.773 | 0.875 | 0.446 | False |
| job_0_n_255_id_7_single_orig7 | vg_indep_c13 | 67 | 1 | 0 | 0 | 23.932 | 0.676 | 0.569 | False |
| job_0_n_255_id_8_single_orig8 | vg_indep_c13 | 67 | 1 | 0 | 0 | 23.715 | 0.705 | 0.599 | False |
| job_0_n_255_id_9_single_orig9 | vg_indep_c13 | 67 | 1 | 0 | 0 | 15.221 | 0.777 | 0.278 | False |
| job_0_n_266_id_0_single_orig0 | vg_indep_c14 | 78 | 1 | 0 | 0 | 25.668 | 0.688 | 0.897 | False |
| job_0_n_266_id_10_single_orig10 | vg_indep_c14 | 78 | 1 | 0 | 0 | 11.997 | 0.867 | 0.503 | False |
| job_0_n_266_id_11_single_orig11 | vg_indep_c14 | 78 | 1 | 0 | 0 | 22.475 | 0.688 | 1.128 | False |
| job_0_n_266_id_12_single_orig12 | vg_indep_c14 | 78 | 1 | 0 | 0 | 19.623 | 0.766 | 1.104 | False |
| job_0_n_266_id_13_single_orig13 | vg_indep_c14 | 78 | 1 | 0 | 0 | 18.166 | 0.835 | 0.499 | False |
| job_0_n_266_id_14_single_orig14 | vg_indep_c14 | 78 | 1 | 0 | 0 | 9.703 | 0.895 | 0.446 | False |
| job_0_n_266_id_15_single_orig15 | vg_indep_c14 | 78 | 1 | 0 | 0 | 9.672 | 0.890 | 0.957 | False |
| job_0_n_266_id_1_single_orig1 | vg_indep_c14 | 78 | 1 | 0 | 0 | 16.771 | 0.815 | 1.171 | False |
| job_0_n_266_id_2_single_orig2 | vg_indep_c14 | 78 | 1 | 0 | 0 | 8.990 | 0.867 | 0.356 | False |
| job_0_n_266_id_3_single_orig3 | vg_indep_c14 | 78 | 1 | 0 | 0 | 15.686 | 0.835 | 0.237 | False |
| job_0_n_266_id_4_single_orig4 | vg_indep_c14 | 78 | 1 | 0 | 0 | 10.633 | 0.913 | 0.289 | False |
| job_0_n_266_id_5_single_orig5 | vg_indep_c14 | 78 | 1 | 0 | 0 | 8.804 | 0.890 | 0.379 | False |
| job_0_n_266_id_6_single_orig6 | vg_indep_c14 | 78 | 1 | 0 | 0 | 13.609 | 0.866 | 0.483 | False |
| job_0_n_266_id_7_single_orig7 | vg_indep_c14 | 78 | 1 | 0 | 0 | 20.956 | 0.701 | 0.384 | False |
| job_0_n_266_id_8_single_orig8 | vg_indep_c14 | 78 | 1 | 0 | 0 | 21.111 | 0.698 | 0.725 | False |
| job_0_n_266_id_9_single_orig9 | vg_indep_c14 | 78 | 1 | 0 | 0 | 22.599 | 0.724 | 0.566 | False |
| job_0_n_291_id_0_single_orig0 | vg_indep_c15 | 103 | 1 | 0 | 0 | 11.191 | 0.918 | 0.278 | False |
| job_0_n_291_id_10_single_orig10 | vg_indep_c15 | 103 | 1 | 0 | 0 | 28.272 | 0.659 | 3.030 | False |
| job_0_n_291_id_11_single_orig11 | vg_indep_c15 | 103 | 1 | 0 | 0 | 27.714 | 0.689 | 1.512 | False |
| job_0_n_291_id_12_single_orig12 | vg_indep_c15 | 103 | 1 | 0 | 0 | 27.962 | 0.702 | 1.558 | False |
| job_0_n_291_id_13_single_orig13 | vg_indep_c15 | 103 | 1 | 0 | 0 | 27.838 | 0.698 | 1.429 | False |
| job_0_n_291_id_14_single_orig14 | vg_indep_c15 | 103 | 1 | 0 | 0 | 28.210 | 0.700 | 1.073 | False |
| job_0_n_291_id_15_single_orig15 | vg_indep_c15 | 103 | 1 | 0 | 0 | 25.420 | 0.777 | 0.682 | False |
| job_0_n_291_id_1_single_orig1 | vg_indep_c15 | 103 | 1 | 0 | 0 | 24.056 | 0.774 | 0.757 | False |
| job_0_n_291_id_2_single_orig2 | vg_indep_c15 | 103 | 1 | 0 | 0 | 10.509 | 0.870 | 1.014 | False |
| job_0_n_291_id_3_single_orig3 | vg_indep_c15 | 103 | 1 | 0 | 0 | 27.931 | 0.695 | 2.030 | False |
| job_0_n_291_id_4_single_orig4 | vg_indep_c15 | 103 | 1 | 0 | 0 | 27.652 | 0.851 | 0.651 | False |
| job_0_n_291_id_5_single_orig5 | vg_indep_c15 | 103 | 1 | 0 | 0 | 26.195 | 0.814 | 0.574 | False |
| job_0_n_291_id_6_single_orig6 | vg_indep_c15 | 103 | 1 | 0 | 0 | 28.148 | 0.691 | 2.149 | False |
| job_0_n_291_id_7_single_orig7 | vg_indep_c15 | 103 | 1 | 0 | 0 | 24.490 | 0.822 | 1.167 | False |
| job_0_n_291_id_8_single_orig8 | vg_indep_c15 | 103 | 1 | 0 | 0 | 24.428 | 0.814 | 0.434 | False |
| job_0_n_291_id_9_single_orig9 | vg_indep_c15 | 103 | 1 | 0 | 0 | 26.753 | 0.736 | 0.804 | False |
| job_0_n_272_id_0_single_orig0 | vg_indep_c16 | 84 | 1 | 0 | 0 | 25.079 | 0.699 | 0.464 | False |
| job_0_n_272_id_10_single_orig10 | vg_indep_c16 | 84 | 1 | 0 | 0 | 12.121 | 0.826 | 0.521 | False |
| job_0_n_272_id_11_single_orig11 | vg_indep_c16 | 84 | 1 | 0 | 0 | 26.319 | 0.800 | 0.460 | False |
| job_0_n_272_id_12_single_orig12 | vg_indep_c16 | 84 | 1 | 0 | 0 | 10.509 | 0.863 | 0.325 | False |
| job_0_n_272_id_13_single_orig13 | vg_indep_c16 | 84 | 1 | 0 | 0 | 25.916 | 0.663 | 0.869 | False |
| job_0_n_272_id_14_single_orig14 | vg_indep_c16 | 84 | 1 | 0 | 0 | 21.297 | 0.809 | 0.428 | False |
| job_0_n_272_id_15_single_orig15 | vg_indep_c16 | 84 | 1 | 0 | 0 | 20.863 | 0.761 | 0.706 | False |
| job_0_n_272_id_1_single_orig1 | vg_indep_c16 | 84 | 1 | 0 | 0 | 25.482 | 0.786 | 0.399 | False |
| job_0_n_272_id_2_single_orig2 | vg_indep_c16 | 84 | 1 | 0 | 0 | 13.733 | 0.810 | 0.505 | False |
| job_0_n_272_id_3_single_orig3 | vg_indep_c16 | 84 | 1 | 0 | 0 | 22.847 | 0.751 | 1.049 | False |
| job_0_n_272_id_4_single_orig4 | vg_indep_c16 | 84 | 1 | 0 | 0 | 23.901 | 0.822 | 0.306 | False |
| job_0_n_272_id_5_single_orig5 | vg_indep_c16 | 84 | 1 | 0 | 0 | 25.482 | 0.687 | 0.682 | False |
| job_0_n_272_id_6_single_orig6 | vg_indep_c16 | 84 | 1 | 0 | 0 | 14.694 | 0.857 | 0.306 | False |
| job_0_n_272_id_7_single_orig7 | vg_indep_c16 | 84 | 1 | 0 | 0 | 24.924 | 0.590 | 1.687 | False |
| job_0_n_272_id_8_single_orig8 | vg_indep_c16 | 84 | 1 | 0 | 0 | 24.769 | 0.797 | 0.450 | False |
| job_0_n_272_id_9_single_orig9 | vg_indep_c16 | 84 | 1 | 0 | 0 | 17.887 | 0.645 | 0.988 | False |
| job_0_n_298_id_0_single_orig0 | vg_indep_c17 | 110 | 1 | 0 | 0 | 18.662 | 0.858 | 0.587 | False |
| job_0_n_298_id_10_single_orig10 | vg_indep_c17 | 110 | 1 | 0 | 0 | 16.120 | 0.815 | 0.846 | False |
| job_0_n_298_id_11_single_orig11 | vg_indep_c17 | 110 | 1 | 0 | 0 | 27.528 | 0.673 | 0.814 | False |
| job_0_n_298_id_12_single_orig12 | vg_indep_c17 | 110 | 1 | 0 | 0 | 25.761 | 0.772 | 0.475 | False |
| job_0_n_298_id_13_single_orig13 | vg_indep_c17 | 110 | 1 | 0 | 0 | 25.823 | 0.829 | 0.567 | False |
| job_0_n_298_id_14_single_orig14 | vg_indep_c17 | 110 | 1 | 1 | 0 | 6.944 | 0.929 | 0.795 | True |
| job_0_n_298_id_15_single_orig15 | vg_indep_c17 | 110 | 1 | 0 | 0 | 28.396 | 0.701 | 2.261 | False |
| job_0_n_298_id_1_single_orig1 | vg_indep_c17 | 110 | 1 | 0 | 0 | 23.095 | 0.853 | 0.482 | False |
| job_0_n_298_id_2_single_orig2 | vg_indep_c17 | 110 | 1 | 0 | 0 | 26.102 | 0.743 | 4.466 | False |
| job_0_n_298_id_3_single_orig3 | vg_indep_c17 | 110 | 1 | 0 | 0 | 28.148 | 0.671 | 2.935 | False |
| job_0_n_298_id_4_single_orig4 | vg_indep_c17 | 110 | 1 | 0 | 0 | 12.524 | 0.920 | 0.399 | False |
| job_0_n_298_id_5_single_orig5 | vg_indep_c17 | 110 | 1 | 0 | 0 | 16.895 | 0.831 | 0.347 | False |
| job_0_n_298_id_6_single_orig6 | vg_indep_c17 | 110 | 1 | 0 | 0 | 16.182 | 0.790 | 0.592 | False |
| job_0_n_298_id_7_single_orig7 | vg_indep_c17 | 110 | 1 | 0 | 0 | 24.490 | 0.836 | 0.435 | False |
| job_0_n_298_id_8_single_orig8 | vg_indep_c17 | 110 | 1 | 0 | 0 | 28.272 | 0.682 | 1.703 | False |
| job_0_n_298_id_9_single_orig9 | vg_indep_c17 | 110 | 1 | 0 | 0 | 8.370 | 0.894 | 0.490 | False |
| job_0_n_251_id_0_single_orig0 | vg_indep_c18 | 63 | 1 | 0 | 0 | 14.663 | 0.807 | 0.405 | False |
| job_0_n_251_id_10_single_orig10 | vg_indep_c18 | 63 | 1 | 0 | 0 | 11.501 | 0.770 | 0.415 | False |
| job_0_n_251_id_11_single_orig11 | vg_indep_c18 | 63 | 1 | 0 | 0 | 26.288 | 0.741 | 0.387 | False |
| job_0_n_251_id_12_single_orig12 | vg_indep_c18 | 63 | 1 | 0 | 0 | 25.606 | 0.676 | 0.559 | False |
| job_0_n_251_id_13_single_orig13 | vg_indep_c18 | 63 | 1 | 0 | 0 | 21.266 | 0.625 | 0.847 | False |
| job_0_n_251_id_14_single_orig14 | vg_indep_c18 | 63 | 1 | 1 | 0 | 6.417 | 0.929 | 0.374 | True |
| job_0_n_251_id_15_single_orig15 | vg_indep_c18 | 63 | 1 | 0 | 0 | 16.461 | 0.832 | 0.349 | False |
| job_0_n_251_id_1_single_orig1 | vg_indep_c18 | 63 | 1 | 0 | 0 | 24.893 | 0.751 | 0.459 | False |
| job_0_n_251_id_2_single_orig2 | vg_indep_c18 | 63 | 1 | 0 | 0 | 25.606 | 0.672 | 0.905 | False |
| job_0_n_251_id_3_single_orig3 | vg_indep_c18 | 63 | 1 | 0 | 0 | 26.102 | 0.621 | 0.935 | False |
| job_0_n_251_id_4_single_orig4 | vg_indep_c18 | 63 | 1 | 0 | 0 | 23.560 | 0.587 | 0.868 | False |
| job_0_n_251_id_5_single_orig5 | vg_indep_c18 | 63 | 1 | 0 | 0 | 20.956 | 0.683 | 0.767 | False |
| job_0_n_251_id_6_single_orig6 | vg_indep_c18 | 63 | 1 | 0 | 0 | 8.091 | 0.865 | 0.487 | False |
| job_0_n_251_id_7_single_orig7 | vg_indep_c18 | 63 | 1 | 0 | 0 | 10.633 | 0.828 | 0.539 | False |
| job_0_n_251_id_8_single_orig8 | vg_indep_c18 | 63 | 1 | 0 | 0 | 10.850 | 0.878 | 0.654 | False |
| job_0_n_251_id_9_single_orig9 | vg_indep_c18 | 63 | 1 | 0 | 0 | 13.857 | 0.813 | 0.307 | False |
| job_0_n_322_id_0_single_orig0 | vg_indep_c19 | 134 | 1 | 0 | 0 | 12.431 | 0.877 | 0.664 | False |
| job_0_n_322_id_10_single_orig10 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.257 | 0.726 | 1.238 | False |
| job_0_n_322_id_11_single_orig11 | vg_indep_c19 | 134 | 1 | 0 | 0 | 25.048 | 0.779 | 0.625 | False |
| job_0_n_322_id_12_single_orig12 | vg_indep_c19 | 134 | 1 | 0 | 0 | 27.838 | 0.615 | 3.837 | False |
| job_0_n_322_id_13_single_orig13 | vg_indep_c19 | 134 | 1 | 0 | 0 | 28.272 | 0.604 | 2.896 | False |
| job_0_n_322_id_14_single_orig14 | vg_indep_c19 | 134 | 1 | 0 | 0 | 24.614 | 0.886 | 0.426 | False |
| job_0_n_322_id_15_single_orig15 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.009 | 0.813 | 0.451 | False |
| job_0_n_322_id_1_single_orig1 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.474 | 0.862 | 0.294 | False |
| job_0_n_322_id_2_single_orig2 | vg_indep_c19 | 134 | 1 | 0 | 0 | 25.234 | 0.820 | 0.601 | False |
| job_0_n_322_id_3_single_orig3 | vg_indep_c19 | 134 | 1 | 0 | 0 | 28.768 | 0.627 | 1.881 | False |
| job_0_n_322_id_4_single_orig4 | vg_indep_c19 | 134 | 1 | 0 | 0 | 25.575 | 0.827 | 0.954 | False |
| job_0_n_322_id_5_single_orig5 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.381 | 0.786 | 0.804 | False |
| job_0_n_322_id_6_single_orig6 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.164 | 0.807 | 0.692 | False |
| job_0_n_322_id_7_single_orig7 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.691 | 0.833 | 0.713 | False |
| job_0_n_322_id_8_single_orig8 | vg_indep_c19 | 134 | 1 | 0 | 0 | 27.311 | 0.855 | 0.803 | False |
| job_0_n_322_id_9_single_orig9 | vg_indep_c19 | 134 | 1 | 0 | 0 | 26.412 | 0.840 | 0.492 | False |
| job_0_n_283_id_0_single_orig0 | vg_indep_c20 | 95 | 1 | 0 | 0 | 14.136 | 0.815 | 0.811 | False |
| job_0_n_283_id_10_single_orig10 | vg_indep_c20 | 95 | 1 | 0 | 0 | 14.756 | 0.825 | 0.373 | False |
| job_0_n_283_id_11_single_orig11 | vg_indep_c20 | 95 | 1 | 0 | 0 | 16.430 | 0.854 | 0.520 | False |
| job_0_n_283_id_12_single_orig12 | vg_indep_c20 | 95 | 1 | 0 | 0 | 25.606 | 0.758 | 0.569 | False |
| job_0_n_283_id_13_single_orig13 | vg_indep_c20 | 95 | 1 | 0 | 0 | 10.757 | 0.857 | 0.478 | False |
| job_0_n_283_id_14_single_orig14 | vg_indep_c20 | 95 | 1 | 0 | 0 | 28.210 | 0.710 | 1.228 | False |
| job_0_n_283_id_15_single_orig15 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.590 | 0.708 | 1.796 | False |
| job_0_n_283_id_1_single_orig1 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.838 | 0.703 | 1.021 | False |
| job_0_n_283_id_2_single_orig2 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.776 | 0.697 | 1.630 | False |
| job_0_n_283_id_3_single_orig3 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.745 | 0.696 | 1.697 | False |
| job_0_n_283_id_4_single_orig4 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.838 | 0.694 | 1.705 | False |
| job_0_n_283_id_5_single_orig5 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.931 | 0.702 | 1.825 | False |
| job_0_n_283_id_6_single_orig6 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.962 | 0.713 | 1.041 | False |
| job_0_n_283_id_7_single_orig7 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.807 | 0.697 | 1.938 | False |
| job_0_n_283_id_8_single_orig8 | vg_indep_c20 | 95 | 1 | 0 | 0 | 13.919 | 0.886 | 0.459 | False |
| job_0_n_283_id_9_single_orig9 | vg_indep_c20 | 95 | 1 | 0 | 0 | 27.714 | 0.696 | 1.708 | False |
| job_0_n_294_id_0_single_orig0 | vg_indep_c21 | 106 | 1 | 0 | 0 | 11.470 | 0.853 | 0.503 | False |
| job_0_n_294_id_10_single_orig10 | vg_indep_c21 | 106 | 1 | 0 | 0 | 25.947 | 0.745 | 1.123 | False |
| job_0_n_294_id_11_single_orig11 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.179 | 0.725 | 1.085 | False |
| job_0_n_294_id_12_single_orig12 | vg_indep_c21 | 106 | 1 | 0 | 0 | 25.079 | 0.720 | 0.699 | False |
| job_0_n_294_id_13_single_orig13 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.272 | 0.714 | 1.160 | False |
| job_0_n_294_id_14_single_orig14 | vg_indep_c21 | 106 | 1 | 0 | 0 | 27.900 | 0.693 | 1.500 | False |
| job_0_n_294_id_15_single_orig15 | vg_indep_c21 | 106 | 1 | 0 | 0 | 27.869 | 0.698 | 1.736 | False |
| job_0_n_294_id_1_single_orig1 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.179 | 0.658 | 0.983 | False |
| job_0_n_294_id_2_single_orig2 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.179 | 0.698 | 1.956 | False |
| job_0_n_294_id_3_single_orig3 | vg_indep_c21 | 106 | 1 | 0 | 0 | 15.717 | 0.848 | 0.781 | False |
| job_0_n_294_id_4_single_orig4 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.117 | 0.711 | 1.808 | False |
| job_0_n_294_id_5_single_orig5 | vg_indep_c21 | 106 | 1 | 0 | 0 | 17.360 | 0.865 | 0.544 | False |
| job_0_n_294_id_6_single_orig6 | vg_indep_c21 | 106 | 1 | 0 | 0 | 17.701 | 0.809 | 0.642 | False |
| job_0_n_294_id_7_single_orig7 | vg_indep_c21 | 106 | 1 | 0 | 0 | 27.497 | 0.796 | 0.582 | False |
| job_0_n_294_id_8_single_orig8 | vg_indep_c21 | 106 | 1 | 0 | 0 | 27.528 | 0.761 | 0.805 | False |
| job_0_n_294_id_9_single_orig9 | vg_indep_c21 | 106 | 1 | 0 | 0 | 28.086 | 0.680 | 0.757 | False |

#### VEGFA (hard) - 1 independent sampling - ProteinMPNN redesign  (352 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_single_orig0 | vg_indep_c00 | 66 | 8 | 1 | 5 | 6.386 | 0.924 | 0.477 | True |
| job_0_n_254_id_10_single_orig10 | vg_indep_c00 | 66 | 8 | 0 | 2 | 6.975 | 0.881 | 0.789 | False |
| job_0_n_254_id_11_single_orig11 | vg_indep_c00 | 66 | 8 | 0 | 6 | 13.175 | 0.800 | 0.688 | False |
| job_0_n_254_id_12_single_orig12 | vg_indep_c00 | 66 | 8 | 0 | 3 | 24.490 | 0.713 | 0.389 | False |
| job_0_n_254_id_13_single_orig13 | vg_indep_c00 | 66 | 8 | 0 | 5 | 16.554 | 0.815 | 0.717 | False |
| job_0_n_254_id_14_single_orig14 | vg_indep_c00 | 66 | 8 | 0 | 0 | 21.390 | 0.804 | 0.650 | False |
| job_0_n_254_id_15_single_orig15 | vg_indep_c00 | 66 | 8 | 0 | 0 | 15.221 | 0.830 | 0.314 | False |
| job_0_n_254_id_1_single_orig1 | vg_indep_c00 | 66 | 8 | 0 | 1 | 24.025 | 0.715 | 0.454 | False |
| job_0_n_254_id_2_single_orig2 | vg_indep_c00 | 66 | 8 | 1 | 0 | 6.944 | 0.910 | 0.421 | True |
| job_0_n_254_id_3_single_orig3 | vg_indep_c00 | 66 | 8 | 0 | 7 | 21.049 | 0.750 | 0.408 | False |
| job_0_n_254_id_4_single_orig4 | vg_indep_c00 | 66 | 8 | 0 | 4 | 22.165 | 0.718 | 0.753 | False |
| job_0_n_254_id_5_single_orig5 | vg_indep_c00 | 66 | 8 | 0 | 4 | 12.865 | 0.843 | 0.301 | False |
| job_0_n_254_id_6_single_orig6 | vg_indep_c00 | 66 | 8 | 0 | 5 | 19.592 | 0.799 | 0.373 | False |
| job_0_n_254_id_7_single_orig7 | vg_indep_c00 | 66 | 8 | 0 | 7 | 23.033 | 0.717 | 0.894 | False |
| job_0_n_254_id_8_single_orig8 | vg_indep_c00 | 66 | 8 | 0 | 7 | 24.552 | 0.568 | 0.732 | False |
| job_0_n_254_id_9_single_orig9 | vg_indep_c00 | 66 | 8 | 0 | 7 | 21.359 | 0.728 | 0.965 | False |
| job_0_n_255_id_0_single_orig0 | vg_indep_c01 | 67 | 8 | 0 | 3 | 15.500 | 0.828 | 0.480 | False |
| job_0_n_255_id_10_single_orig10 | vg_indep_c01 | 67 | 8 | 0 | 6 | 10.509 | 0.857 | 1.408 | False |
| job_0_n_255_id_11_single_orig11 | vg_indep_c01 | 67 | 8 | 0 | 6 | 7.750 | 0.870 | 0.550 | False |
| job_0_n_255_id_12_single_orig12 | vg_indep_c01 | 67 | 8 | 0 | 1 | 21.886 | 0.768 | 0.448 | False |
| job_0_n_255_id_13_single_orig13 | vg_indep_c01 | 67 | 8 | 0 | 6 | 13.919 | 0.784 | 0.812 | False |
| job_0_n_255_id_14_single_orig14 | vg_indep_c01 | 67 | 8 | 0 | 5 | 19.592 | 0.684 | 0.968 | False |
| job_0_n_255_id_15_single_orig15 | vg_indep_c01 | 67 | 8 | 0 | 1 | 9.021 | 0.886 | 0.523 | False |
| job_0_n_255_id_1_single_orig1 | vg_indep_c01 | 67 | 8 | 0 | 2 | 10.168 | 0.839 | 0.519 | False |
| job_0_n_255_id_2_single_orig2 | vg_indep_c01 | 67 | 8 | 0 | 6 | 10.819 | 0.860 | 0.885 | False |
| job_0_n_255_id_3_single_orig3 | vg_indep_c01 | 67 | 8 | 0 | 0 | 21.297 | 0.691 | 0.761 | False |
| job_0_n_255_id_4_single_orig4 | vg_indep_c01 | 67 | 8 | 0 | 0 | 13.051 | 0.811 | 1.111 | False |
| job_0_n_255_id_5_single_orig5 | vg_indep_c01 | 67 | 8 | 0 | 6 | 13.113 | 0.874 | 0.416 | False |
| job_0_n_255_id_6_single_orig6 | vg_indep_c01 | 67 | 8 | 1 | 1 | 6.603 | 0.922 | 0.388 | True |
| job_0_n_255_id_7_single_orig7 | vg_indep_c01 | 67 | 8 | 0 | 1 | 7.688 | 0.895 | 0.649 | False |
| job_0_n_255_id_8_single_orig8 | vg_indep_c01 | 67 | 8 | 3 | 0 | 6.324 | 0.922 | 0.403 | True |
| job_0_n_255_id_9_single_orig9 | vg_indep_c01 | 67 | 8 | 0 | 3 | 13.454 | 0.900 | 0.427 | False |
| job_0_n_266_id_0_single_orig0 | vg_indep_c02 | 78 | 8 | 0 | 4 | 22.444 | 0.844 | 0.323 | False |
| job_0_n_266_id_10_single_orig10 | vg_indep_c02 | 78 | 8 | 0 | 5 | 22.506 | 0.716 | 0.979 | False |
| job_0_n_266_id_11_single_orig11 | vg_indep_c02 | 78 | 8 | 0 | 7 | 15.252 | 0.793 | 0.541 | False |
| job_0_n_266_id_12_single_orig12 | vg_indep_c02 | 78 | 8 | 0 | 4 | 23.374 | 0.749 | 0.508 | False |
| job_0_n_266_id_13_single_orig13 | vg_indep_c02 | 78 | 8 | 0 | 4 | 8.339 | 0.899 | 0.633 | False |
| job_0_n_266_id_14_single_orig14 | vg_indep_c02 | 78 | 8 | 0 | 2 | 7.843 | 0.922 | 0.658 | False |
| job_0_n_266_id_15_single_orig15 | vg_indep_c02 | 78 | 8 | 0 | 2 | 13.423 | 0.834 | 0.568 | False |
| job_0_n_266_id_1_single_orig1 | vg_indep_c02 | 78 | 8 | 0 | 5 | 9.982 | 0.880 | 0.603 | False |
| job_0_n_266_id_2_single_orig2 | vg_indep_c02 | 78 | 8 | 0 | 0 | 21.483 | 0.827 | 0.554 | False |
| job_0_n_266_id_3_single_orig3 | vg_indep_c02 | 78 | 8 | 0 | 7 | 22.444 | 0.809 | 0.650 | False |
| job_0_n_266_id_4_single_orig4 | vg_indep_c02 | 78 | 8 | 0 | 6 | 12.679 | 0.875 | 0.389 | False |
| job_0_n_266_id_5_single_orig5 | vg_indep_c02 | 78 | 8 | 0 | 3 | 20.739 | 0.802 | 0.551 | False |
| job_0_n_266_id_6_single_orig6 | vg_indep_c02 | 78 | 8 | 0 | 7 | 23.901 | 0.819 | 0.239 | False |
| job_0_n_266_id_7_single_orig7 | vg_indep_c02 | 78 | 8 | 0 | 2 | 22.785 | 0.718 | 0.809 | False |
| job_0_n_266_id_8_single_orig8 | vg_indep_c02 | 78 | 8 | 0 | 0 | 14.229 | 0.801 | 0.690 | False |
| job_0_n_266_id_9_single_orig9 | vg_indep_c02 | 78 | 8 | 0 | 2 | 21.049 | 0.870 | 0.607 | False |
| job_0_n_291_id_0_single_orig0 | vg_indep_c03 | 103 | 8 | 0 | 4 | 26.908 | 0.555 | 2.810 | False |
| job_0_n_291_id_10_single_orig10 | vg_indep_c03 | 103 | 8 | 0 | 6 | 20.429 | 0.798 | 0.708 | False |
| job_0_n_291_id_11_single_orig11 | vg_indep_c03 | 103 | 8 | 0 | 1 | 13.082 | 0.839 | 0.529 | False |
| job_0_n_291_id_12_single_orig12 | vg_indep_c03 | 103 | 8 | 0 | 2 | 17.050 | 0.852 | 0.578 | False |
| job_0_n_291_id_13_single_orig13 | vg_indep_c03 | 103 | 8 | 0 | 2 | 10.912 | 0.902 | 0.407 | False |
| job_0_n_291_id_14_single_orig14 | vg_indep_c03 | 103 | 8 | 0 | 1 | 17.236 | 0.858 | 0.409 | False |
| job_0_n_291_id_15_single_orig15 | vg_indep_c03 | 103 | 8 | 0 | 3 | 26.753 | 0.481 | 3.098 | False |
| job_0_n_291_id_1_single_orig1 | vg_indep_c03 | 103 | 8 | 0 | 1 | 16.585 | 0.859 | 0.331 | False |
| job_0_n_291_id_2_single_orig2 | vg_indep_c03 | 103 | 8 | 0 | 6 | 25.203 | 0.859 | 0.526 | False |
| job_0_n_291_id_3_single_orig3 | vg_indep_c03 | 103 | 8 | 0 | 7 | 25.668 | 0.681 | 1.216 | False |
| job_0_n_291_id_4_single_orig4 | vg_indep_c03 | 103 | 8 | 0 | 6 | 9.083 | 0.878 | 0.423 | False |
| job_0_n_291_id_5_single_orig5 | vg_indep_c03 | 103 | 8 | 0 | 3 | 11.625 | 0.864 | 0.381 | False |
| job_0_n_291_id_6_single_orig6 | vg_indep_c03 | 103 | 8 | 0 | 6 | 26.629 | 0.683 | 0.778 | False |
| job_0_n_291_id_7_single_orig7 | vg_indep_c03 | 103 | 8 | 0 | 0 | 26.598 | 0.723 | 1.356 | False |
| job_0_n_291_id_8_single_orig8 | vg_indep_c03 | 103 | 8 | 0 | 0 | 25.916 | 0.823 | 0.581 | False |
| job_0_n_291_id_9_single_orig9 | vg_indep_c03 | 103 | 8 | 0 | 3 | 26.567 | 0.462 | 3.112 | False |
| job_0_n_272_id_0_single_orig0 | vg_indep_c04 | 84 | 8 | 0 | 1 | 20.708 | 0.801 | 0.443 | False |
| job_0_n_272_id_10_single_orig10 | vg_indep_c04 | 84 | 8 | 0 | 2 | 24.583 | 0.754 | 0.678 | False |
| job_0_n_272_id_11_single_orig11 | vg_indep_c04 | 84 | 8 | 0 | 1 | 15.345 | 0.887 | 0.345 | False |
| job_0_n_272_id_12_single_orig12 | vg_indep_c04 | 84 | 8 | 0 | 3 | 21.917 | 0.710 | 1.892 | False |
| job_0_n_272_id_13_single_orig13 | vg_indep_c04 | 84 | 8 | 0 | 2 | 8.587 | 0.874 | 0.886 | False |
| job_0_n_272_id_14_single_orig14 | vg_indep_c04 | 84 | 8 | 0 | 1 | 15.562 | 0.830 | 0.523 | False |
| job_0_n_272_id_15_single_orig15 | vg_indep_c04 | 84 | 8 | 0 | 1 | 18.476 | 0.797 | 0.490 | False |
| job_0_n_272_id_1_single_orig1 | vg_indep_c04 | 84 | 8 | 0 | 1 | 8.835 | 0.918 | 0.404 | False |
| job_0_n_272_id_2_single_orig2 | vg_indep_c04 | 84 | 8 | 0 | 1 | 24.521 | 0.703 | 0.548 | False |
| job_0_n_272_id_3_single_orig3 | vg_indep_c04 | 84 | 8 | 0 | 5 | 15.097 | 0.835 | 0.330 | False |
| job_0_n_272_id_4_single_orig4 | vg_indep_c04 | 84 | 8 | 0 | 5 | 13.547 | 0.902 | 0.412 | False |
| job_0_n_272_id_5_single_orig5 | vg_indep_c04 | 84 | 8 | 0 | 4 | 9.858 | 0.925 | 0.350 | False |
| job_0_n_272_id_6_single_orig6 | vg_indep_c04 | 84 | 8 | 0 | 3 | 9.331 | 0.902 | 0.475 | False |
| job_0_n_272_id_7_single_orig7 | vg_indep_c04 | 84 | 8 | 0 | 0 | 22.692 | 0.779 | 0.680 | False |
| job_0_n_272_id_8_single_orig8 | vg_indep_c04 | 84 | 8 | 0 | 3 | 8.215 | 0.893 | 0.391 | False |
| job_0_n_272_id_9_single_orig9 | vg_indep_c04 | 84 | 8 | 0 | 1 | 12.431 | 0.876 | 0.408 | False |
| job_0_n_298_id_0_single_orig0 | vg_indep_c05 | 110 | 8 | 0 | 7 | 10.540 | 0.912 | 1.252 | False |
| job_0_n_298_id_10_single_orig10 | vg_indep_c05 | 110 | 8 | 0 | 3 | 7.626 | 0.921 | 0.396 | False |
| job_0_n_298_id_11_single_orig11 | vg_indep_c05 | 110 | 8 | 0 | 5 | 25.699 | 0.694 | 0.891 | False |
| job_0_n_298_id_12_single_orig12 | vg_indep_c05 | 110 | 8 | 0 | 0 | 25.606 | 0.764 | 0.507 | False |
| job_0_n_298_id_13_single_orig13 | vg_indep_c05 | 110 | 8 | 0 | 6 | 28.024 | 0.663 | 1.592 | False |
| job_0_n_298_id_14_single_orig14 | vg_indep_c05 | 110 | 8 | 0 | 4 | 27.776 | 0.821 | 0.664 | False |
| job_0_n_298_id_15_single_orig15 | vg_indep_c05 | 110 | 8 | 0 | 5 | 24.924 | 0.838 | 0.466 | False |
| job_0_n_298_id_1_single_orig1 | vg_indep_c05 | 110 | 8 | 0 | 2 | 9.641 | 0.923 | 0.558 | False |
| job_0_n_298_id_2_single_orig2 | vg_indep_c05 | 110 | 8 | 0 | 3 | 23.932 | 0.788 | 0.738 | False |
| job_0_n_298_id_3_single_orig3 | vg_indep_c05 | 110 | 8 | 0 | 4 | 23.870 | 0.808 | 0.507 | False |
| job_0_n_298_id_4_single_orig4 | vg_indep_c05 | 110 | 8 | 0 | 1 | 12.493 | 0.859 | 0.521 | False |
| job_0_n_298_id_5_single_orig5 | vg_indep_c05 | 110 | 8 | 0 | 1 | 12.338 | 0.908 | 0.460 | False |
| job_0_n_298_id_6_single_orig6 | vg_indep_c05 | 110 | 8 | 0 | 2 | 25.141 | 0.761 | 0.591 | False |
| job_0_n_298_id_7_single_orig7 | vg_indep_c05 | 110 | 8 | 0 | 5 | 11.873 | 0.903 | 0.627 | False |
| job_0_n_298_id_8_single_orig8 | vg_indep_c05 | 110 | 8 | 0 | 6 | 20.770 | 0.870 | 0.511 | False |
| job_0_n_298_id_9_single_orig9 | vg_indep_c05 | 110 | 8 | 0 | 1 | 21.607 | 0.821 | 0.741 | False |
| job_0_n_251_id_0_single_orig0 | vg_indep_c06 | 63 | 8 | 0 | 5 | 8.029 | 0.808 | 0.703 | False |
| job_0_n_251_id_10_single_orig10 | vg_indep_c06 | 63 | 8 | 0 | 2 | 18.910 | 0.781 | 0.397 | False |
| job_0_n_251_id_11_single_orig11 | vg_indep_c06 | 63 | 8 | 0 | 3 | 7.471 | 0.911 | 0.294 | False |
| job_0_n_251_id_12_single_orig12 | vg_indep_c06 | 63 | 8 | 0 | 6 | 11.346 | 0.807 | 0.596 | False |
| job_0_n_251_id_13_single_orig13 | vg_indep_c06 | 63 | 8 | 0 | 1 | 8.401 | 0.891 | 0.464 | False |
| job_0_n_251_id_14_single_orig14 | vg_indep_c06 | 63 | 8 | 0 | 4 | 12.679 | 0.581 | 1.904 | False |
| job_0_n_251_id_15_single_orig15 | vg_indep_c06 | 63 | 8 | 0 | 7 | 23.374 | 0.523 | 1.346 | False |
| job_0_n_251_id_1_single_orig1 | vg_indep_c06 | 63 | 8 | 0 | 1 | 24.583 | 0.602 | 0.631 | False |
| job_0_n_251_id_2_single_orig2 | vg_indep_c06 | 63 | 8 | 0 | 1 | 21.917 | 0.790 | 0.479 | False |
| job_0_n_251_id_3_single_orig3 | vg_indep_c06 | 63 | 8 | 0 | 6 | 19.127 | 0.794 | 0.606 | False |
| job_0_n_251_id_4_single_orig4 | vg_indep_c06 | 63 | 8 | 1 | 4 | 6.820 | 0.921 | 0.541 | True |
| job_0_n_251_id_5_single_orig5 | vg_indep_c06 | 63 | 8 | 0 | 1 | 24.707 | 0.581 | 2.245 | False |
| job_0_n_251_id_6_single_orig6 | vg_indep_c06 | 63 | 8 | 0 | 5 | 23.963 | 0.719 | 0.505 | False |
| job_0_n_251_id_7_single_orig7 | vg_indep_c06 | 63 | 8 | 0 | 4 | 22.320 | 0.716 | 0.566 | False |
| job_0_n_251_id_8_single_orig8 | vg_indep_c06 | 63 | 8 | 0 | 7 | 11.439 | 0.814 | 0.594 | False |
| job_0_n_251_id_9_single_orig9 | vg_indep_c06 | 63 | 8 | 2 | 7 | 6.448 | 0.931 | 0.368 | True |
| job_0_n_322_id_0_single_orig0 | vg_indep_c07 | 134 | 8 | 0 | 7 | 26.784 | 0.630 | 1.244 | False |
| job_0_n_322_id_10_single_orig10 | vg_indep_c07 | 134 | 8 | 0 | 7 | 12.524 | 0.885 | 0.392 | False |
| job_0_n_322_id_11_single_orig11 | vg_indep_c07 | 134 | 8 | 0 | 3 | 27.094 | 0.693 | 1.669 | False |
| job_0_n_322_id_12_single_orig12 | vg_indep_c07 | 134 | 8 | 0 | 3 | 18.631 | 0.877 | 0.573 | False |
| job_0_n_322_id_13_single_orig13 | vg_indep_c07 | 134 | 8 | 0 | 2 | 10.292 | 0.873 | 0.830 | False |
| job_0_n_322_id_14_single_orig14 | vg_indep_c07 | 134 | 8 | 0 | 1 | 27.218 | 0.444 | 6.902 | False |
| job_0_n_322_id_15_single_orig15 | vg_indep_c07 | 134 | 8 | 0 | 6 | 12.276 | 0.866 | 0.568 | False |
| job_0_n_322_id_1_single_orig1 | vg_indep_c07 | 134 | 8 | 0 | 5 | 26.753 | 0.498 | 7.871 | False |
| job_0_n_322_id_2_single_orig2 | vg_indep_c07 | 134 | 8 | 0 | 2 | 11.749 | 0.885 | 0.346 | False |
| job_0_n_322_id_3_single_orig3 | vg_indep_c07 | 134 | 8 | 0 | 1 | 9.269 | 0.894 | 0.808 | False |
| job_0_n_322_id_4_single_orig4 | vg_indep_c07 | 134 | 8 | 0 | 4 | 27.342 | 0.458 | 4.645 | False |
| job_0_n_322_id_5_single_orig5 | vg_indep_c07 | 134 | 8 | 0 | 3 | 22.816 | 0.921 | 0.436 | False |
| job_0_n_322_id_6_single_orig6 | vg_indep_c07 | 134 | 8 | 0 | 3 | 20.677 | 0.799 | 0.594 | False |
| job_0_n_322_id_7_single_orig7 | vg_indep_c07 | 134 | 8 | 0 | 7 | 9.207 | 0.867 | 0.913 | False |
| job_0_n_322_id_8_single_orig8 | vg_indep_c07 | 134 | 8 | 0 | 0 | 28.303 | 0.670 | 3.204 | False |
| job_0_n_322_id_9_single_orig9 | vg_indep_c07 | 134 | 8 | 0 | 1 | 14.446 | 0.938 | 0.441 | False |
| job_0_n_283_id_0_single_orig0 | vg_indep_c08 | 95 | 8 | 0 | 5 | 20.150 | 0.737 | 0.953 | False |
| job_0_n_283_id_10_single_orig10 | vg_indep_c08 | 95 | 8 | 0 | 0 | 21.638 | 0.720 | 1.134 | False |
| job_0_n_283_id_11_single_orig11 | vg_indep_c08 | 95 | 8 | 0 | 3 | 8.184 | 0.918 | 0.463 | False |
| job_0_n_283_id_12_single_orig12 | vg_indep_c08 | 95 | 8 | 0 | 0 | 26.350 | 0.704 | 1.349 | False |
| job_0_n_283_id_13_single_orig13 | vg_indep_c08 | 95 | 8 | 0 | 2 | 26.319 | 0.670 | 2.377 | False |
| job_0_n_283_id_14_single_orig14 | vg_indep_c08 | 95 | 8 | 0 | 2 | 26.598 | 0.505 | 2.342 | False |
| job_0_n_283_id_15_single_orig15 | vg_indep_c08 | 95 | 8 | 0 | 0 | 15.376 | 0.858 | 0.551 | False |
| job_0_n_283_id_1_single_orig1 | vg_indep_c08 | 95 | 8 | 0 | 0 | 11.439 | 0.925 | 0.452 | False |
| job_0_n_283_id_2_single_orig2 | vg_indep_c08 | 95 | 8 | 0 | 1 | 26.629 | 0.647 | 2.498 | False |
| job_0_n_283_id_3_single_orig3 | vg_indep_c08 | 95 | 8 | 0 | 4 | 27.094 | 0.552 | 2.155 | False |
| job_0_n_283_id_4_single_orig4 | vg_indep_c08 | 95 | 8 | 0 | 3 | 11.377 | 0.928 | 0.916 | False |
| job_0_n_283_id_5_single_orig5 | vg_indep_c08 | 95 | 8 | 0 | 6 | 26.381 | 0.642 | 3.030 | False |
| job_0_n_283_id_6_single_orig6 | vg_indep_c08 | 95 | 8 | 0 | 3 | 26.629 | 0.490 | 2.559 | False |
| job_0_n_283_id_7_single_orig7 | vg_indep_c08 | 95 | 8 | 0 | 4 | 26.412 | 0.496 | 4.813 | False |
| job_0_n_283_id_8_single_orig8 | vg_indep_c08 | 95 | 8 | 0 | 4 | 27.652 | 0.712 | 1.059 | False |
| job_0_n_283_id_9_single_orig9 | vg_indep_c08 | 95 | 8 | 0 | 0 | 12.462 | 0.839 | 0.407 | False |
| job_0_n_294_id_0_single_orig0 | vg_indep_c09 | 106 | 8 | 0 | 0 | 27.218 | 0.679 | 2.169 | False |
| job_0_n_294_id_10_single_orig10 | vg_indep_c09 | 106 | 8 | 2 | 1 | 5.859 | 0.951 | 0.388 | True |
| job_0_n_294_id_11_single_orig11 | vg_indep_c09 | 106 | 8 | 0 | 6 | 13.950 | 0.862 | 0.377 | False |
| job_0_n_294_id_12_single_orig12 | vg_indep_c09 | 106 | 8 | 0 | 2 | 19.313 | 0.766 | 1.672 | False |
| job_0_n_294_id_13_single_orig13 | vg_indep_c09 | 106 | 8 | 0 | 4 | 27.094 | 0.642 | 2.651 | False |
| job_0_n_294_id_14_single_orig14 | vg_indep_c09 | 106 | 8 | 0 | 7 | 19.530 | 0.834 | 0.719 | False |
| job_0_n_294_id_15_single_orig15 | vg_indep_c09 | 106 | 8 | 0 | 7 | 25.792 | 0.810 | 0.577 | False |
| job_0_n_294_id_1_single_orig1 | vg_indep_c09 | 106 | 8 | 0 | 4 | 26.133 | 0.408 | 4.126 | False |
| job_0_n_294_id_2_single_orig2 | vg_indep_c09 | 106 | 8 | 0 | 2 | 14.198 | 0.842 | 0.441 | False |
| job_0_n_294_id_3_single_orig3 | vg_indep_c09 | 106 | 8 | 0 | 0 | 26.970 | 0.770 | 0.701 | False |
| job_0_n_294_id_4_single_orig4 | vg_indep_c09 | 106 | 8 | 0 | 5 | 27.032 | 0.612 | 2.216 | False |
| job_0_n_294_id_5_single_orig5 | vg_indep_c09 | 106 | 8 | 0 | 5 | 27.652 | 0.664 | 1.518 | False |
| job_0_n_294_id_6_single_orig6 | vg_indep_c09 | 106 | 8 | 0 | 0 | 27.125 | 0.461 | 2.508 | False |
| job_0_n_294_id_7_single_orig7 | vg_indep_c09 | 106 | 8 | 0 | 6 | 15.221 | 0.869 | 0.663 | False |
| job_0_n_294_id_8_single_orig8 | vg_indep_c09 | 106 | 8 | 0 | 4 | 10.509 | 0.898 | 0.747 | False |
| job_0_n_294_id_9_single_orig9 | vg_indep_c09 | 106 | 8 | 0 | 2 | 27.466 | 0.752 | 0.815 | False |
| job_0_n_327_id_0_single_orig0 | vg_indep_c10 | 139 | 8 | 0 | 4 | 25.296 | 0.795 | 0.670 | False |
| job_0_n_327_id_10_single_orig10 | vg_indep_c10 | 139 | 8 | 0 | 0 | 11.253 | 0.925 | 0.398 | False |
| job_0_n_327_id_11_single_orig11 | vg_indep_c10 | 139 | 8 | 0 | 7 | 13.733 | 0.918 | 0.716 | False |
| job_0_n_327_id_12_single_orig12 | vg_indep_c10 | 139 | 8 | 0 | 5 | 25.451 | 0.762 | 0.711 | False |
| job_0_n_327_id_13_single_orig13 | vg_indep_c10 | 139 | 8 | 0 | 0 | 27.900 | 0.664 | 1.288 | False |
| job_0_n_327_id_14_single_orig14 | vg_indep_c10 | 139 | 8 | 0 | 7 | 28.241 | 0.675 | 1.602 | False |
| job_0_n_327_id_15_single_orig15 | vg_indep_c10 | 139 | 8 | 0 | 3 | 11.594 | 0.896 | 0.565 | False |
| job_0_n_327_id_1_single_orig1 | vg_indep_c10 | 139 | 8 | 0 | 4 | 10.199 | 0.901 | 2.953 | False |
| job_0_n_327_id_2_single_orig2 | vg_indep_c10 | 139 | 8 | 0 | 6 | 14.942 | 0.875 | 0.763 | False |
| job_0_n_327_id_3_single_orig3 | vg_indep_c10 | 139 | 8 | 0 | 0 | 27.404 | 0.657 | 0.904 | False |
| job_0_n_327_id_4_single_orig4 | vg_indep_c10 | 139 | 8 | 0 | 0 | 18.476 | 0.830 | 0.576 | False |
| job_0_n_327_id_5_single_orig5 | vg_indep_c10 | 139 | 8 | 0 | 7 | 25.017 | 0.733 | 0.861 | False |
| job_0_n_327_id_6_single_orig6 | vg_indep_c10 | 139 | 8 | 0 | 4 | 22.568 | 0.827 | 2.581 | False |
| job_0_n_327_id_7_single_orig7 | vg_indep_c10 | 139 | 8 | 0 | 1 | 27.714 | 0.879 | 0.706 | False |
| job_0_n_327_id_8_single_orig8 | vg_indep_c10 | 139 | 8 | 0 | 1 | 27.838 | 0.540 | 11.677 | False |
| job_0_n_327_id_9_single_orig9 | vg_indep_c10 | 139 | 8 | 0 | 5 | 8.990 | 0.852 | 0.722 | False |
| job_0_n_239_id_0_single_orig0 | vg_indep_c11 | 51 | 8 | 0 | 5 | 6.324 | 0.898 | 0.441 | False |
| job_0_n_239_id_10_single_orig10 | vg_indep_c11 | 51 | 8 | 0 | 0 | 11.966 | 0.745 | 1.085 | False |
| job_0_n_239_id_11_single_orig11 | vg_indep_c11 | 51 | 8 | 0 | 0 | 23.591 | 0.634 | 0.578 | False |
| job_0_n_239_id_12_single_orig12 | vg_indep_c11 | 51 | 8 | 0 | 7 | 11.377 | 0.832 | 0.794 | False |
| job_0_n_239_id_13_single_orig13 | vg_indep_c11 | 51 | 8 | 0 | 2 | 19.251 | 0.577 | 0.698 | False |
| job_0_n_239_id_14_single_orig14 | vg_indep_c11 | 51 | 8 | 0 | 1 | 18.228 | 0.789 | 0.465 | False |
| job_0_n_239_id_15_single_orig15 | vg_indep_c11 | 51 | 8 | 0 | 5 | 20.491 | 0.646 | 1.609 | False |
| job_0_n_239_id_1_single_orig1 | vg_indep_c11 | 51 | 8 | 0 | 0 | 22.816 | 0.518 | 2.918 | False |
| job_0_n_239_id_2_single_orig2 | vg_indep_c11 | 51 | 8 | 0 | 6 | 15.469 | 0.701 | 0.875 | False |
| job_0_n_239_id_3_single_orig3 | vg_indep_c11 | 51 | 8 | 0 | 2 | 22.630 | 0.579 | 1.063 | False |
| job_0_n_239_id_4_single_orig4 | vg_indep_c11 | 51 | 8 | 0 | 3 | 11.284 | 0.835 | 0.584 | False |
| job_0_n_239_id_5_single_orig5 | vg_indep_c11 | 51 | 8 | 0 | 4 | 11.656 | 0.843 | 0.401 | False |
| job_0_n_239_id_6_single_orig6 | vg_indep_c11 | 51 | 8 | 0 | 5 | 10.168 | 0.813 | 0.974 | False |
| job_0_n_239_id_7_single_orig7 | vg_indep_c11 | 51 | 8 | 0 | 5 | 11.377 | 0.789 | 0.676 | False |
| job_0_n_239_id_8_single_orig8 | vg_indep_c11 | 51 | 8 | 0 | 4 | 22.103 | 0.590 | 0.787 | False |
| job_0_n_239_id_9_single_orig9 | vg_indep_c11 | 51 | 8 | 0 | 0 | 24.552 | 0.495 | 1.210 | False |
| job_0_n_254_id_0_single_orig0 | vg_indep_c12 | 66 | 8 | 0 | 6 | 20.243 | 0.795 | 0.777 | False |
| job_0_n_254_id_10_single_orig10 | vg_indep_c12 | 66 | 8 | 0 | 2 | 23.157 | 0.716 | 0.394 | False |
| job_0_n_254_id_11_single_orig11 | vg_indep_c12 | 66 | 8 | 0 | 1 | 10.323 | 0.853 | 0.563 | False |
| job_0_n_254_id_12_single_orig12 | vg_indep_c12 | 66 | 8 | 0 | 4 | 9.455 | 0.852 | 0.481 | False |
| job_0_n_254_id_13_single_orig13 | vg_indep_c12 | 66 | 8 | 0 | 6 | 11.501 | 0.866 | 0.386 | False |
| job_0_n_254_id_14_single_orig14 | vg_indep_c12 | 66 | 8 | 0 | 2 | 13.516 | 0.831 | 0.594 | False |
| job_0_n_254_id_15_single_orig15 | vg_indep_c12 | 66 | 8 | 0 | 0 | 9.548 | 0.850 | 0.554 | False |
| job_0_n_254_id_1_single_orig1 | vg_indep_c12 | 66 | 8 | 1 | 5 | 6.820 | 0.909 | 0.617 | True |
| job_0_n_254_id_2_single_orig2 | vg_indep_c12 | 66 | 8 | 0 | 5 | 21.266 | 0.798 | 0.468 | False |
| job_0_n_254_id_3_single_orig3 | vg_indep_c12 | 66 | 8 | 0 | 7 | 18.104 | 0.829 | 0.493 | False |
| job_0_n_254_id_4_single_orig4 | vg_indep_c12 | 66 | 8 | 0 | 4 | 22.165 | 0.768 | 0.530 | False |
| job_0_n_254_id_5_single_orig5 | vg_indep_c12 | 66 | 8 | 0 | 0 | 9.982 | 0.866 | 0.415 | False |
| job_0_n_254_id_6_single_orig6 | vg_indep_c12 | 66 | 8 | 0 | 6 | 9.455 | 0.887 | 0.244 | False |
| job_0_n_254_id_7_single_orig7 | vg_indep_c12 | 66 | 8 | 0 | 0 | 9.455 | 0.826 | 1.454 | False |
| job_0_n_254_id_8_single_orig8 | vg_indep_c12 | 66 | 8 | 0 | 7 | 23.529 | 0.619 | 0.876 | False |
| job_0_n_254_id_9_single_orig9 | vg_indep_c12 | 66 | 8 | 0 | 2 | 20.398 | 0.802 | 0.265 | False |
| job_0_n_255_id_0_single_orig0 | vg_indep_c13 | 67 | 8 | 0 | 2 | 14.539 | 0.800 | 0.437 | False |
| job_0_n_255_id_10_single_orig10 | vg_indep_c13 | 67 | 8 | 0 | 2 | 11.284 | 0.868 | 1.078 | False |
| job_0_n_255_id_11_single_orig11 | vg_indep_c13 | 67 | 8 | 0 | 0 | 25.296 | 0.745 | 2.690 | False |
| job_0_n_255_id_12_single_orig12 | vg_indep_c13 | 67 | 8 | 0 | 7 | 13.144 | 0.865 | 0.428 | False |
| job_0_n_255_id_13_single_orig13 | vg_indep_c13 | 67 | 8 | 0 | 3 | 13.361 | 0.811 | 0.449 | False |
| job_0_n_255_id_14_single_orig14 | vg_indep_c13 | 67 | 8 | 0 | 6 | 20.491 | 0.703 | 0.918 | False |
| job_0_n_255_id_15_single_orig15 | vg_indep_c13 | 67 | 8 | 0 | 3 | 10.881 | 0.893 | 0.517 | False |
| job_0_n_255_id_1_single_orig1 | vg_indep_c13 | 67 | 8 | 0 | 0 | 23.684 | 0.743 | 0.483 | False |
| job_0_n_255_id_2_single_orig2 | vg_indep_c13 | 67 | 8 | 0 | 3 | 19.933 | 0.705 | 0.550 | False |
| job_0_n_255_id_3_single_orig3 | vg_indep_c13 | 67 | 8 | 0 | 2 | 16.120 | 0.842 | 0.435 | False |
| job_0_n_255_id_4_single_orig4 | vg_indep_c13 | 67 | 8 | 0 | 1 | 12.524 | 0.838 | 0.577 | False |
| job_0_n_255_id_5_single_orig5 | vg_indep_c13 | 67 | 8 | 0 | 4 | 22.847 | 0.753 | 0.425 | False |
| job_0_n_255_id_6_single_orig6 | vg_indep_c13 | 67 | 8 | 0 | 0 | 11.191 | 0.834 | 0.443 | False |
| job_0_n_255_id_7_single_orig7 | vg_indep_c13 | 67 | 8 | 0 | 0 | 11.625 | 0.855 | 0.557 | False |
| job_0_n_255_id_8_single_orig8 | vg_indep_c13 | 67 | 8 | 0 | 6 | 14.942 | 0.794 | 1.103 | False |
| job_0_n_255_id_9_single_orig9 | vg_indep_c13 | 67 | 8 | 0 | 7 | 7.440 | 0.879 | 0.503 | False |
| job_0_n_266_id_0_single_orig0 | vg_indep_c14 | 78 | 8 | 0 | 1 | 23.343 | 0.736 | 0.838 | False |
| job_0_n_266_id_10_single_orig10 | vg_indep_c14 | 78 | 8 | 0 | 3 | 9.765 | 0.888 | 0.541 | False |
| job_0_n_266_id_11_single_orig11 | vg_indep_c14 | 78 | 8 | 0 | 3 | 19.034 | 0.750 | 0.576 | False |
| job_0_n_266_id_12_single_orig12 | vg_indep_c14 | 78 | 8 | 0 | 6 | 18.321 | 0.748 | 0.605 | False |
| job_0_n_266_id_13_single_orig13 | vg_indep_c14 | 78 | 8 | 0 | 6 | 9.889 | 0.894 | 0.593 | False |
| job_0_n_266_id_14_single_orig14 | vg_indep_c14 | 78 | 8 | 0 | 3 | 11.594 | 0.877 | 0.417 | False |
| job_0_n_266_id_15_single_orig15 | vg_indep_c14 | 78 | 8 | 0 | 6 | 7.192 | 0.891 | 0.764 | False |
| job_0_n_266_id_1_single_orig1 | vg_indep_c14 | 78 | 8 | 0 | 6 | 19.561 | 0.788 | 0.440 | False |
| job_0_n_266_id_2_single_orig2 | vg_indep_c14 | 78 | 8 | 0 | 6 | 8.680 | 0.887 | 0.437 | False |
| job_0_n_266_id_3_single_orig3 | vg_indep_c14 | 78 | 8 | 0 | 4 | 12.989 | 0.857 | 0.476 | False |
| job_0_n_266_id_4_single_orig4 | vg_indep_c14 | 78 | 8 | 0 | 1 | 23.808 | 0.804 | 0.339 | False |
| job_0_n_266_id_5_single_orig5 | vg_indep_c14 | 78 | 8 | 0 | 7 | 7.936 | 0.902 | 0.362 | False |
| job_0_n_266_id_6_single_orig6 | vg_indep_c14 | 78 | 8 | 0 | 4 | 11.005 | 0.865 | 0.502 | False |
| job_0_n_266_id_7_single_orig7 | vg_indep_c14 | 78 | 8 | 0 | 4 | 12.834 | 0.763 | 0.671 | False |
| job_0_n_266_id_8_single_orig8 | vg_indep_c14 | 78 | 8 | 0 | 5 | 12.834 | 0.813 | 0.353 | False |
| job_0_n_266_id_9_single_orig9 | vg_indep_c14 | 78 | 8 | 0 | 2 | 20.398 | 0.736 | 0.478 | False |
| job_0_n_291_id_0_single_orig0 | vg_indep_c15 | 103 | 8 | 0 | 7 | 15.097 | 0.895 | 0.562 | False |
| job_0_n_291_id_10_single_orig10 | vg_indep_c15 | 103 | 8 | 0 | 1 | 27.466 | 0.604 | 2.119 | False |
| job_0_n_291_id_11_single_orig11 | vg_indep_c15 | 103 | 8 | 0 | 3 | 27.776 | 0.673 | 1.193 | False |
| job_0_n_291_id_12_single_orig12 | vg_indep_c15 | 103 | 8 | 0 | 4 | 27.063 | 0.543 | 2.348 | False |
| job_0_n_291_id_13_single_orig13 | vg_indep_c15 | 103 | 8 | 0 | 0 | 25.792 | 0.694 | 1.035 | False |
| job_0_n_291_id_14_single_orig14 | vg_indep_c15 | 103 | 8 | 0 | 5 | 26.536 | 0.668 | 2.081 | False |
| job_0_n_291_id_15_single_orig15 | vg_indep_c15 | 103 | 8 | 0 | 5 | 8.122 | 0.926 | 0.436 | False |
| job_0_n_291_id_1_single_orig1 | vg_indep_c15 | 103 | 8 | 0 | 7 | 23.870 | 0.738 | 0.929 | False |
| job_0_n_291_id_2_single_orig2 | vg_indep_c15 | 103 | 8 | 0 | 0 | 10.168 | 0.909 | 0.343 | False |
| job_0_n_291_id_3_single_orig3 | vg_indep_c15 | 103 | 8 | 0 | 0 | 27.807 | 0.590 | 2.362 | False |
| job_0_n_291_id_4_single_orig4 | vg_indep_c15 | 103 | 8 | 0 | 4 | 24.583 | 0.851 | 0.484 | False |
| job_0_n_291_id_5_single_orig5 | vg_indep_c15 | 103 | 8 | 0 | 4 | 12.028 | 0.918 | 0.897 | False |
| job_0_n_291_id_6_single_orig6 | vg_indep_c15 | 103 | 8 | 0 | 6 | 26.784 | 0.643 | 2.355 | False |
| job_0_n_291_id_7_single_orig7 | vg_indep_c15 | 103 | 8 | 0 | 5 | 23.994 | 0.794 | 0.690 | False |
| job_0_n_291_id_8_single_orig8 | vg_indep_c15 | 103 | 8 | 0 | 2 | 24.583 | 0.797 | 0.493 | False |
| job_0_n_291_id_9_single_orig9 | vg_indep_c15 | 103 | 8 | 0 | 2 | 17.081 | 0.849 | 0.670 | False |
| job_0_n_272_id_0_single_orig0 | vg_indep_c16 | 84 | 8 | 0 | 0 | 22.258 | 0.798 | 0.726 | False |
| job_0_n_272_id_10_single_orig10 | vg_indep_c16 | 84 | 8 | 0 | 5 | 11.315 | 0.853 | 0.445 | False |
| job_0_n_272_id_11_single_orig11 | vg_indep_c16 | 84 | 8 | 0 | 1 | 20.274 | 0.804 | 0.851 | False |
| job_0_n_272_id_12_single_orig12 | vg_indep_c16 | 84 | 8 | 0 | 1 | 7.347 | 0.924 | 0.377 | False |
| job_0_n_272_id_13_single_orig13 | vg_indep_c16 | 84 | 8 | 0 | 1 | 8.370 | 0.876 | 0.603 | False |
| job_0_n_272_id_14_single_orig14 | vg_indep_c16 | 84 | 8 | 0 | 0 | 14.694 | 0.869 | 0.420 | False |
| job_0_n_272_id_15_single_orig15 | vg_indep_c16 | 84 | 8 | 0 | 0 | 22.692 | 0.724 | 0.832 | False |
| job_0_n_272_id_1_single_orig1 | vg_indep_c16 | 84 | 8 | 0 | 6 | 20.522 | 0.750 | 0.671 | False |
| job_0_n_272_id_2_single_orig2 | vg_indep_c16 | 84 | 8 | 0 | 0 | 11.408 | 0.831 | 1.040 | False |
| job_0_n_272_id_3_single_orig3 | vg_indep_c16 | 84 | 8 | 0 | 2 | 13.175 | 0.850 | 0.366 | False |
| job_0_n_272_id_4_single_orig4 | vg_indep_c16 | 84 | 8 | 0 | 6 | 22.661 | 0.814 | 0.919 | False |
| job_0_n_272_id_5_single_orig5 | vg_indep_c16 | 84 | 8 | 0 | 4 | 9.517 | 0.855 | 0.516 | False |
| job_0_n_272_id_6_single_orig6 | vg_indep_c16 | 84 | 8 | 0 | 5 | 8.339 | 0.905 | 0.290 | False |
| job_0_n_272_id_7_single_orig7 | vg_indep_c16 | 84 | 8 | 0 | 6 | 23.157 | 0.697 | 1.455 | False |
| job_0_n_272_id_8_single_orig8 | vg_indep_c16 | 84 | 8 | 0 | 3 | 24.180 | 0.797 | 0.580 | False |
| job_0_n_272_id_9_single_orig9 | vg_indep_c16 | 84 | 8 | 0 | 2 | 22.785 | 0.788 | 0.642 | False |
| job_0_n_298_id_0_single_orig0 | vg_indep_c17 | 110 | 8 | 0 | 6 | 13.392 | 0.853 | 0.550 | False |
| job_0_n_298_id_10_single_orig10 | vg_indep_c17 | 110 | 8 | 0 | 6 | 24.862 | 0.768 | 0.435 | False |
| job_0_n_298_id_11_single_orig11 | vg_indep_c17 | 110 | 8 | 0 | 2 | 24.583 | 0.750 | 0.566 | False |
| job_0_n_298_id_12_single_orig12 | vg_indep_c17 | 110 | 8 | 0 | 1 | 22.475 | 0.803 | 0.657 | False |
| job_0_n_298_id_13_single_orig13 | vg_indep_c17 | 110 | 8 | 0 | 7 | 22.072 | 0.849 | 0.756 | False |
| job_0_n_298_id_14_single_orig14 | vg_indep_c17 | 110 | 8 | 3 | 0 | 6.479 | 0.940 | 0.512 | True |
| job_0_n_298_id_15_single_orig15 | vg_indep_c17 | 110 | 8 | 0 | 0 | 26.753 | 0.691 | 0.923 | False |
| job_0_n_298_id_1_single_orig1 | vg_indep_c17 | 110 | 8 | 0 | 1 | 22.072 | 0.826 | 0.612 | False |
| job_0_n_298_id_2_single_orig2 | vg_indep_c17 | 110 | 8 | 0 | 7 | 21.638 | 0.792 | 0.877 | False |
| job_0_n_298_id_3_single_orig3 | vg_indep_c17 | 110 | 8 | 0 | 5 | 26.288 | 0.349 | 5.913 | False |
| job_0_n_298_id_4_single_orig4 | vg_indep_c17 | 110 | 8 | 0 | 5 | 7.316 | 0.956 | 0.337 | False |
| job_0_n_298_id_5_single_orig5 | vg_indep_c17 | 110 | 8 | 0 | 2 | 10.509 | 0.906 | 0.426 | False |
| job_0_n_298_id_6_single_orig6 | vg_indep_c17 | 110 | 8 | 0 | 3 | 23.095 | 0.781 | 0.845 | False |
| job_0_n_298_id_7_single_orig7 | vg_indep_c17 | 110 | 8 | 0 | 6 | 8.897 | 0.920 | 0.457 | False |
| job_0_n_298_id_8_single_orig8 | vg_indep_c17 | 110 | 8 | 0 | 0 | 26.164 | 0.662 | 2.393 | False |
| job_0_n_298_id_9_single_orig9 | vg_indep_c17 | 110 | 8 | 0 | 7 | 24.986 | 0.771 | 1.498 | False |
| job_0_n_251_id_0_single_orig0 | vg_indep_c18 | 63 | 8 | 0 | 1 | 10.199 | 0.858 | 0.351 | False |
| job_0_n_251_id_10_single_orig10 | vg_indep_c18 | 63 | 8 | 0 | 7 | 8.153 | 0.826 | 0.608 | False |
| job_0_n_251_id_11_single_orig11 | vg_indep_c18 | 63 | 8 | 0 | 3 | 7.068 | 0.909 | 0.419 | False |
| job_0_n_251_id_12_single_orig12 | vg_indep_c18 | 63 | 8 | 0 | 7 | 8.835 | 0.881 | 0.389 | False |
| job_0_n_251_id_13_single_orig13 | vg_indep_c18 | 63 | 8 | 0 | 5 | 16.864 | 0.744 | 0.839 | False |
| job_0_n_251_id_14_single_orig14 | vg_indep_c18 | 63 | 8 | 0 | 3 | 7.006 | 0.919 | 0.308 | False |
| job_0_n_251_id_15_single_orig15 | vg_indep_c18 | 63 | 8 | 0 | 1 | 17.484 | 0.680 | 0.806 | False |
| job_0_n_251_id_1_single_orig1 | vg_indep_c18 | 63 | 8 | 0 | 4 | 23.188 | 0.778 | 0.728 | False |
| job_0_n_251_id_2_single_orig2 | vg_indep_c18 | 63 | 8 | 0 | 0 | 24.614 | 0.712 | 1.016 | False |
| job_0_n_251_id_3_single_orig3 | vg_indep_c18 | 63 | 8 | 0 | 7 | 25.017 | 0.678 | 1.195 | False |
| job_0_n_251_id_4_single_orig4 | vg_indep_c18 | 63 | 8 | 0 | 0 | 21.700 | 0.688 | 1.487 | False |
| job_0_n_251_id_5_single_orig5 | vg_indep_c18 | 63 | 8 | 0 | 1 | 9.610 | 0.840 | 0.666 | False |
| job_0_n_251_id_6_single_orig6 | vg_indep_c18 | 63 | 8 | 0 | 2 | 12.276 | 0.769 | 1.232 | False |
| job_0_n_251_id_7_single_orig7 | vg_indep_c18 | 63 | 8 | 0 | 2 | 9.517 | 0.851 | 0.726 | False |
| job_0_n_251_id_8_single_orig8 | vg_indep_c18 | 63 | 8 | 0 | 5 | 10.199 | 0.882 | 0.567 | False |
| job_0_n_251_id_9_single_orig9 | vg_indep_c18 | 63 | 8 | 0 | 1 | 10.509 | 0.865 | 0.412 | False |
| job_0_n_322_id_0_single_orig0 | vg_indep_c19 | 134 | 8 | 0 | 0 | 9.982 | 0.898 | 0.551 | False |
| job_0_n_322_id_10_single_orig10 | vg_indep_c19 | 134 | 8 | 0 | 1 | 25.110 | 0.775 | 0.814 | False |
| job_0_n_322_id_11_single_orig11 | vg_indep_c19 | 134 | 8 | 0 | 3 | 14.787 | 0.854 | 0.561 | False |
| job_0_n_322_id_12_single_orig12 | vg_indep_c19 | 134 | 8 | 0 | 4 | 27.249 | 0.623 | 2.559 | False |
| job_0_n_322_id_13_single_orig13 | vg_indep_c19 | 134 | 8 | 0 | 7 | 27.528 | 0.734 | 0.962 | False |
| job_0_n_322_id_14_single_orig14 | vg_indep_c19 | 134 | 8 | 0 | 3 | 20.894 | 0.895 | 0.513 | False |
| job_0_n_322_id_15_single_orig15 | vg_indep_c19 | 134 | 8 | 0 | 5 | 22.754 | 0.843 | 0.501 | False |
| job_0_n_322_id_1_single_orig1 | vg_indep_c19 | 134 | 8 | 0 | 6 | 14.663 | 0.924 | 0.374 | False |
| job_0_n_322_id_2_single_orig2 | vg_indep_c19 | 134 | 8 | 0 | 7 | 24.707 | 0.807 | 0.555 | False |
| job_0_n_322_id_3_single_orig3 | vg_indep_c19 | 134 | 8 | 0 | 0 | 27.900 | 0.643 | 2.260 | False |
| job_0_n_322_id_4_single_orig4 | vg_indep_c19 | 134 | 8 | 0 | 0 | 18.042 | 0.861 | 0.580 | False |
| job_0_n_322_id_5_single_orig5 | vg_indep_c19 | 134 | 8 | 0 | 1 | 21.948 | 0.826 | 0.813 | False |
| job_0_n_322_id_6_single_orig6 | vg_indep_c19 | 134 | 8 | 0 | 4 | 21.111 | 0.859 | 0.630 | False |
| job_0_n_322_id_7_single_orig7 | vg_indep_c19 | 134 | 8 | 0 | 4 | 24.366 | 0.831 | 0.711 | False |
| job_0_n_322_id_8_single_orig8 | vg_indep_c19 | 134 | 8 | 0 | 0 | 12.958 | 0.911 | 0.872 | False |
| job_0_n_322_id_9_single_orig9 | vg_indep_c19 | 134 | 8 | 0 | 5 | 11.501 | 0.737 | 1.712 | False |
| job_0_n_283_id_0_single_orig0 | vg_indep_c20 | 95 | 8 | 0 | 7 | 7.781 | 0.886 | 0.520 | False |
| job_0_n_283_id_10_single_orig10 | vg_indep_c20 | 95 | 8 | 0 | 6 | 9.331 | 0.851 | 0.552 | False |
| job_0_n_283_id_11_single_orig11 | vg_indep_c20 | 95 | 8 | 0 | 7 | 8.928 | 0.900 | 0.403 | False |
| job_0_n_283_id_12_single_orig12 | vg_indep_c20 | 95 | 8 | 0 | 3 | 21.173 | 0.793 | 0.861 | False |
| job_0_n_283_id_13_single_orig13 | vg_indep_c20 | 95 | 8 | 0 | 3 | 14.694 | 0.831 | 0.491 | False |
| job_0_n_283_id_14_single_orig14 | vg_indep_c20 | 95 | 8 | 0 | 0 | 27.807 | 0.664 | 1.016 | False |
| job_0_n_283_id_15_single_orig15 | vg_indep_c20 | 95 | 8 | 0 | 1 | 26.784 | 0.608 | 1.874 | False |
| job_0_n_283_id_1_single_orig1 | vg_indep_c20 | 95 | 8 | 0 | 1 | 27.466 | 0.695 | 1.781 | False |
| job_0_n_283_id_2_single_orig2 | vg_indep_c20 | 95 | 8 | 0 | 0 | 26.443 | 0.639 | 1.873 | False |
| job_0_n_283_id_3_single_orig3 | vg_indep_c20 | 95 | 8 | 0 | 4 | 25.296 | 0.690 | 1.209 | False |
| job_0_n_283_id_4_single_orig4 | vg_indep_c20 | 95 | 8 | 0 | 2 | 27.063 | 0.617 | 2.738 | False |
| job_0_n_283_id_5_single_orig5 | vg_indep_c20 | 95 | 8 | 0 | 6 | 27.218 | 0.563 | 1.885 | False |
| job_0_n_283_id_6_single_orig6 | vg_indep_c20 | 95 | 8 | 0 | 1 | 20.212 | 0.698 | 1.315 | False |
| job_0_n_283_id_7_single_orig7 | vg_indep_c20 | 95 | 8 | 0 | 0 | 26.567 | 0.547 | 2.246 | False |
| job_0_n_283_id_8_single_orig8 | vg_indep_c20 | 95 | 8 | 0 | 3 | 10.695 | 0.899 | 0.423 | False |
| job_0_n_283_id_9_single_orig9 | vg_indep_c20 | 95 | 8 | 0 | 3 | 27.063 | 0.602 | 2.113 | False |
| job_0_n_294_id_0_single_orig0 | vg_indep_c21 | 106 | 8 | 0 | 4 | 17.608 | 0.789 | 0.662 | False |
| job_0_n_294_id_10_single_orig10 | vg_indep_c21 | 106 | 8 | 0 | 3 | 25.575 | 0.811 | 0.901 | False |
| job_0_n_294_id_11_single_orig11 | vg_indep_c21 | 106 | 8 | 0 | 1 | 27.249 | 0.584 | 1.487 | False |
| job_0_n_294_id_12_single_orig12 | vg_indep_c21 | 106 | 8 | 0 | 2 | 10.974 | 0.888 | 0.496 | False |
| job_0_n_294_id_13_single_orig13 | vg_indep_c21 | 106 | 8 | 0 | 6 | 28.055 | 0.658 | 1.778 | False |
| job_0_n_294_id_14_single_orig14 | vg_indep_c21 | 106 | 8 | 0 | 4 | 27.838 | 0.645 | 2.575 | False |
| job_0_n_294_id_15_single_orig15 | vg_indep_c21 | 106 | 8 | 0 | 0 | 26.877 | 0.683 | 1.298 | False |
| job_0_n_294_id_1_single_orig1 | vg_indep_c21 | 106 | 8 | 0 | 4 | 27.621 | 0.595 | 3.033 | False |
| job_0_n_294_id_2_single_orig2 | vg_indep_c21 | 106 | 8 | 0 | 7 | 27.001 | 0.591 | 1.740 | False |
| job_0_n_294_id_3_single_orig3 | vg_indep_c21 | 106 | 8 | 0 | 7 | 8.122 | 0.922 | 0.683 | False |
| job_0_n_294_id_4_single_orig4 | vg_indep_c21 | 106 | 8 | 0 | 5 | 26.908 | 0.553 | 2.954 | False |
| job_0_n_294_id_5_single_orig5 | vg_indep_c21 | 106 | 8 | 0 | 7 | 22.258 | 0.833 | 0.522 | False |
| job_0_n_294_id_6_single_orig6 | vg_indep_c21 | 106 | 8 | 0 | 7 | 10.044 | 0.859 | 1.888 | False |
| job_0_n_294_id_7_single_orig7 | vg_indep_c21 | 106 | 8 | 0 | 1 | 11.749 | 0.893 | 0.421 | False |
| job_0_n_294_id_8_single_orig8 | vg_indep_c21 | 106 | 8 | 0 | 6 | 26.939 | 0.810 | 0.704 | False |
| job_0_n_294_id_9_single_orig9 | vg_indep_c21 | 106 | 8 | 0 | 1 | 27.342 | 0.674 | 1.301 | False |

#### VEGFA (hard) - 2 beam search - native (self) sequence  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c00 | 66 | 1 | 0 | 0 | 8.990 | 0.891 | 0.233 | False |
| job_0_n_254_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c00 | 66 | 1 | 0 | 0 | 9.021 | 0.888 | 0.195 | False |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c00 | 66 | 1 | 0 | 0 | 7.843 | 0.890 | 0.306 | False |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c00 | 66 | 1 | 0 | 0 | 8.370 | 0.877 | 0.403 | False |
| job_0_n_254_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c00 | 66 | 1 | 0 | 0 | 19.561 | 0.657 | 1.004 | False |
| job_0_n_254_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c00 | 66 | 1 | 0 | 0 | 19.065 | 0.662 | 0.976 | False |
| job_0_n_254_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c00 | 66 | 1 | 0 | 0 | 7.781 | 0.900 | 0.573 | False |
| job_0_n_254_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c00 | 66 | 1 | 0 | 0 | 7.812 | 0.899 | 0.578 | False |
| job_0_n_255_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 1 | 0 | 0 | 16.151 | 0.765 | 0.793 | False |
| job_0_n_255_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 1 | 0 | 0 | 17.236 | 0.761 | 0.791 | False |
| job_0_n_255_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 1 | 0 | 0 | 14.167 | 0.770 | 0.487 | False |
| job_0_n_255_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 1 | 0 | 0 | 14.725 | 0.760 | 0.527 | False |
| job_0_n_255_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 1 | 0 | 0 | 15.004 | 0.847 | 0.458 | False |
| job_0_n_255_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 1 | 0 | 0 | 14.570 | 0.853 | 0.518 | False |
| job_0_n_255_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c01 | 67 | 1 | 0 | 0 | 8.246 | 0.894 | 0.414 | False |
| job_0_n_255_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c01 | 67 | 1 | 0 | 0 | 10.540 | 0.820 | 0.400 | False |
| job_0_n_266_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 1 | 0 | 0 | 11.253 | 0.862 | 0.357 | False |
| job_0_n_266_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c02 | 78 | 1 | 0 | 0 | 11.687 | 0.859 | 0.383 | False |
| job_0_n_266_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 1 | 0 | 0 | 24.800 | 0.702 | 1.572 | False |
| job_0_n_266_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c02 | 78 | 1 | 0 | 0 | 25.172 | 0.706 | 0.648 | False |
| job_0_n_266_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c02 | 78 | 1 | 0 | 0 | 14.787 | 0.863 | 0.314 | False |
| job_0_n_266_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 1 | 0 | 0 | 16.120 | 0.856 | 0.266 | False |
| job_0_n_266_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c02 | 78 | 1 | 0 | 0 | 18.786 | 0.824 | 0.569 | False |
| job_0_n_266_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c02 | 78 | 1 | 0 | 0 | 18.848 | 0.809 | 0.611 | False |
| job_0_n_291_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c03 | 103 | 1 | 0 | 0 | 9.765 | 0.871 | 0.514 | False |
| job_0_n_291_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c03 | 103 | 1 | 0 | 0 | 9.796 | 0.874 | 0.526 | False |
| job_0_n_291_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 1 | 0 | 0 | 8.742 | 0.867 | 0.547 | False |
| job_0_n_291_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c03 | 103 | 1 | 0 | 0 | 9.424 | 0.842 | 0.597 | False |
| job_0_n_291_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 1 | 1 | 0 | 6.076 | 0.931 | 0.988 | True |
| job_0_n_291_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c03 | 103 | 1 | 1 | 0 | 6.138 | 0.929 | 0.969 | True |
| job_0_n_291_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c03 | 103 | 1 | 0 | 0 | 8.060 | 0.909 | 0.355 | False |
| job_0_n_291_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 1 | 0 | 0 | 8.122 | 0.904 | 0.438 | False |
| job_0_n_272_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 1 | 1 | 0 | 6.882 | 0.927 | 0.355 | True |
| job_0_n_272_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 1 | 0 | 0 | 7.006 | 0.925 | 0.351 | False |
| job_0_n_272_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 1 | 0 | 0 | 8.153 | 0.874 | 0.385 | False |
| job_0_n_272_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 1 | 0 | 0 | 8.370 | 0.864 | 0.374 | False |
| job_0_n_272_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 1 | 0 | 0 | 22.537 | 0.791 | 1.016 | False |
| job_0_n_272_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 1 | 0 | 0 | 23.312 | 0.787 | 1.029 | False |
| job_0_n_272_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 1 | 1 | 0 | 6.820 | 0.915 | 0.275 | True |
| job_0_n_272_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 1 | 1 | 0 | 6.820 | 0.915 | 0.271 | True |
| job_0_n_298_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 1 | 0 | 0 | 7.719 | 0.913 | 0.438 | False |
| job_0_n_298_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 1 | 0 | 0 | 7.967 | 0.913 | 0.414 | False |
| job_0_n_298_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 1 | 0 | 0 | 7.378 | 0.916 | 0.448 | False |
| job_0_n_298_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 1 | 0 | 0 | 7.440 | 0.914 | 0.459 | False |
| job_0_n_298_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c05 | 110 | 1 | 1 | 0 | 6.169 | 0.955 | 0.356 | True |
| job_0_n_298_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 1 | 0 | 0 | 12.586 | 0.891 | 0.319 | False |
| job_0_n_298_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c05 | 110 | 1 | 0 | 0 | 8.990 | 0.873 | 0.532 | False |
| job_0_n_298_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 1 | 0 | 0 | 9.207 | 0.901 | 0.843 | False |
| job_0_n_251_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c06 | 63 | 1 | 0 | 0 | 7.750 | 0.908 | 0.279 | False |
| job_0_n_251_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c06 | 63 | 1 | 0 | 0 | 7.843 | 0.908 | 0.290 | False |
| job_0_n_251_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c06 | 63 | 1 | 0 | 0 | 12.493 | 0.834 | 0.456 | False |
| job_0_n_251_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c06 | 63 | 1 | 0 | 0 | 13.082 | 0.834 | 0.426 | False |
| job_0_n_251_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c06 | 63 | 1 | 0 | 0 | 10.323 | 0.860 | 0.363 | False |
| job_0_n_251_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c06 | 63 | 1 | 0 | 0 | 10.509 | 0.858 | 0.985 | False |
| job_0_n_251_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c06 | 63 | 1 | 0 | 0 | 11.842 | 0.836 | 0.532 | False |
| job_0_n_251_id_7_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c06 | 63 | 1 | 0 | 0 | 12.090 | 0.833 | 0.551 | False |
| job_0_n_322_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 1 | 0 | 0 | 12.896 | 0.869 | 0.412 | False |
| job_0_n_322_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 1 | 0 | 0 | 13.857 | 0.871 | 0.431 | False |
| job_0_n_322_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 1 | 0 | 0 | 8.804 | 0.923 | 0.293 | False |
| job_0_n_322_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 1 | 0 | 0 | 9.703 | 0.918 | 0.284 | False |
| job_0_n_322_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 1 | 0 | 0 | 19.220 | 0.910 | 0.418 | False |
| job_0_n_322_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 1 | 0 | 0 | 19.344 | 0.909 | 0.413 | False |
| job_0_n_322_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c07 | 134 | 1 | 0 | 0 | 10.540 | 0.901 | 0.439 | False |
| job_0_n_322_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 1 | 0 | 0 | 11.067 | 0.903 | 0.380 | False |
| job_0_n_283_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c08 | 95 | 1 | 0 | 0 | 26.226 | 0.806 | 0.488 | False |
| job_0_n_283_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 1 | 0 | 0 | 26.102 | 0.750 | 0.623 | False |
| job_0_n_283_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c08 | 95 | 1 | 0 | 0 | 27.621 | 0.696 | 2.195 | False |
| job_0_n_283_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 1 | 0 | 0 | 27.652 | 0.697 | 2.052 | False |
| job_0_n_283_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c08 | 95 | 1 | 0 | 0 | 8.866 | 0.935 | 0.283 | False |
| job_0_n_283_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 1 | 0 | 0 | 8.990 | 0.935 | 0.283 | False |
| job_0_n_283_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 1 | 0 | 0 | 7.812 | 0.907 | 0.386 | False |
| job_0_n_283_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c08 | 95 | 1 | 0 | 0 | 8.184 | 0.902 | 0.406 | False |
| job_0_n_294_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c09 | 106 | 1 | 0 | 0 | 8.029 | 0.908 | 0.459 | False |
| job_0_n_294_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 1 | 0 | 0 | 8.308 | 0.905 | 0.458 | False |
| job_0_n_294_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 1 | 0 | 0 | 8.308 | 0.855 | 0.513 | False |
| job_0_n_294_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c09 | 106 | 1 | 0 | 0 | 8.339 | 0.858 | 0.535 | False |
| job_0_n_294_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c09 | 106 | 1 | 0 | 0 | 11.036 | 0.895 | 0.702 | False |
| job_0_n_294_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c09 | 106 | 1 | 0 | 0 | 11.780 | 0.894 | 0.701 | False |
| job_0_n_294_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c09 | 106 | 1 | 0 | 0 | 12.679 | 0.867 | 0.302 | False |
| job_0_n_294_id_7_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 1 | 0 | 0 | 13.330 | 0.876 | 0.336 | False |
| job_0_n_327_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c10 | 139 | 1 | 0 | 0 | 15.128 | 0.883 | 0.383 | False |
| job_0_n_327_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 1 | 0 | 0 | 14.756 | 0.886 | 0.424 | False |
| job_0_n_327_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c10 | 139 | 1 | 0 | 0 | 11.315 | 0.922 | 0.342 | False |
| job_0_n_327_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 1 | 0 | 0 | 11.842 | 0.919 | 0.387 | False |
| job_0_n_327_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c10 | 139 | 1 | 0 | 0 | 25.978 | 0.683 | 2.742 | False |
| job_0_n_327_id_5_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c10 | 139 | 1 | 0 | 0 | 26.474 | 0.677 | 2.836 | False |
| job_0_n_327_id_6_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 1 | 0 | 0 | 18.166 | 0.831 | 0.598 | False |
| job_0_n_327_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c10 | 139 | 1 | 0 | 0 | 21.235 | 0.824 | 0.561 | False |
| job_0_n_239_id_0_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 1 | 0 | 0 | 14.384 | 0.804 | 0.344 | False |
| job_0_n_239_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c11 | 51 | 1 | 0 | 0 | 15.035 | 0.797 | 0.342 | False |
| job_0_n_239_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c11 | 51 | 1 | 1 | 0 | 5.921 | 0.930 | 0.280 | True |
| job_0_n_239_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c11 | 51 | 1 | 1 | 0 | 5.921 | 0.930 | 0.289 | True |
| job_0_n_239_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 1 | 0 | 0 | 22.971 | 0.707 | 0.490 | False |
| job_0_n_239_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c11 | 51 | 1 | 0 | 0 | 23.281 | 0.695 | 0.494 | False |
| job_0_n_239_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 1 | 0 | 0 | 8.153 | 0.925 | 0.247 | False |
| job_0_n_239_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c11 | 51 | 1 | 0 | 0 | 8.215 | 0.921 | 0.257 | False |
| job_0_n_254_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c12 | 66 | 1 | 0 | 0 | 15.283 | 0.815 | 0.536 | False |
| job_0_n_254_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c12 | 66 | 1 | 0 | 0 | 15.624 | 0.807 | 0.584 | False |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c12 | 66 | 1 | 0 | 0 | 7.037 | 0.922 | 0.528 | False |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c12 | 66 | 1 | 0 | 0 | 7.626 | 0.911 | 0.483 | False |
| job_0_n_254_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c12 | 66 | 1 | 0 | 0 | 12.834 | 0.813 | 0.385 | False |
| job_0_n_254_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c12 | 66 | 1 | 0 | 0 | 12.958 | 0.812 | 0.392 | False |
| job_0_n_254_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c12 | 66 | 1 | 0 | 0 | 22.816 | 0.734 | 0.498 | False |
| job_0_n_254_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c12 | 66 | 1 | 0 | 0 | 22.847 | 0.730 | 0.495 | False |
| job_0_n_255_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c13 | 67 | 1 | 0 | 0 | 10.571 | 0.831 | 0.475 | False |
| job_0_n_255_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 1 | 0 | 0 | 10.912 | 0.825 | 0.485 | False |
| job_0_n_255_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 1 | 0 | 0 | 9.672 | 0.848 | 0.423 | False |
| job_0_n_255_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 1 | 0 | 0 | 9.765 | 0.868 | 0.393 | False |
| job_0_n_255_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 1 | 0 | 0 | 16.151 | 0.761 | 0.407 | False |
| job_0_n_255_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c13 | 67 | 1 | 0 | 0 | 17.484 | 0.750 | 0.444 | False |
| job_0_n_255_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c13 | 67 | 1 | 0 | 0 | 10.633 | 0.843 | 0.431 | False |
| job_0_n_255_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c13 | 67 | 1 | 0 | 0 | 10.726 | 0.843 | 0.425 | False |
| job_0_n_266_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 1 | 0 | 0 | 7.936 | 0.927 | 0.327 | False |
| job_0_n_266_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 1 | 0 | 0 | 8.184 | 0.926 | 0.358 | False |
| job_0_n_266_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c14 | 78 | 1 | 0 | 0 | 7.781 | 0.883 | 0.409 | False |
| job_0_n_266_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c14 | 78 | 1 | 0 | 0 | 8.122 | 0.881 | 0.412 | False |
| job_0_n_266_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 1 | 1 | 0 | 6.479 | 0.932 | 0.318 | True |
| job_0_n_266_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 1 | 1 | 0 | 6.572 | 0.932 | 0.334 | True |
| job_0_n_266_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 1 | 0 | 0 | 8.153 | 0.892 | 0.344 | False |
| job_0_n_266_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 1 | 0 | 0 | 8.618 | 0.891 | 0.329 | False |

#### VEGFA (hard) - 2 beam search - ProteinMPNN redesign  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c00 | 66 | 8 | 0 | 2 | 7.967 | 0.898 | 0.376 | False |
| job_0_n_254_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c00 | 66 | 8 | 3 | 7 | 5.766 | 0.925 | 0.283 | True |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c00 | 66 | 8 | 0 | 4 | 8.432 | 0.864 | 0.329 | False |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c00 | 66 | 8 | 0 | 0 | 8.742 | 0.868 | 0.375 | False |
| job_0_n_254_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c00 | 66 | 8 | 0 | 0 | 17.174 | 0.676 | 0.616 | False |
| job_0_n_254_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c00 | 66 | 8 | 0 | 6 | 17.484 | 0.646 | 0.749 | False |
| job_0_n_254_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c00 | 66 | 8 | 0 | 2 | 7.874 | 0.891 | 0.429 | False |
| job_0_n_254_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c00 | 66 | 8 | 0 | 0 | 9.083 | 0.852 | 0.473 | False |
| job_0_n_255_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 8 | 0 | 6 | 15.097 | 0.605 | 1.033 | False |
| job_0_n_255_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 8 | 0 | 5 | 9.021 | 0.893 | 0.623 | False |
| job_0_n_255_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 8 | 0 | 5 | 21.421 | 0.660 | 1.009 | False |
| job_0_n_255_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 8 | 0 | 6 | 24.242 | 0.573 | 0.976 | False |
| job_0_n_255_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c01 | 67 | 8 | 0 | 0 | 15.438 | 0.850 | 0.497 | False |
| job_0_n_255_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c01 | 67 | 8 | 0 | 3 | 10.695 | 0.864 | 0.568 | False |
| job_0_n_255_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c01 | 67 | 8 | 0 | 3 | 16.368 | 0.835 | 0.415 | False |
| job_0_n_255_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c01 | 67 | 8 | 0 | 7 | 15.934 | 0.848 | 0.481 | False |
| job_0_n_266_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 8 | 0 | 5 | 23.870 | 0.681 | 2.163 | False |
| job_0_n_266_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c02 | 78 | 8 | 0 | 3 | 24.490 | 0.662 | 0.435 | False |
| job_0_n_266_id_2_beam_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 8 | 0 | 6 | 15.593 | 0.790 | 0.692 | False |
| job_0_n_266_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c02 | 78 | 8 | 0 | 1 | 17.081 | 0.775 | 1.174 | False |
| job_0_n_266_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c02 | 78 | 8 | 0 | 4 | 23.591 | 0.806 | 0.427 | False |
| job_0_n_266_id_5_beam_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c02 | 78 | 8 | 0 | 1 | 19.871 | 0.794 | 0.507 | False |
| job_0_n_266_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c02 | 78 | 8 | 0 | 4 | 14.136 | 0.819 | 0.624 | False |
| job_0_n_266_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c02 | 78 | 8 | 0 | 7 | 13.020 | 0.836 | 1.226 | False |
| job_0_n_291_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c03 | 103 | 8 | 0 | 2 | 8.401 | 0.902 | 0.695 | False |
| job_0_n_291_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c03 | 103 | 8 | 0 | 6 | 8.711 | 0.908 | 0.618 | False |
| job_0_n_291_id_2_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 8 | 0 | 2 | 8.711 | 0.886 | 0.609 | False |
| job_0_n_291_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c03 | 103 | 8 | 0 | 7 | 9.145 | 0.888 | 0.549 | False |
| job_0_n_291_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 8 | 0 | 4 | 25.358 | 0.744 | 0.982 | False |
| job_0_n_291_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c03 | 103 | 8 | 0 | 0 | 25.110 | 0.753 | 0.914 | False |
| job_0_n_291_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c03 | 103 | 8 | 0 | 3 | 7.006 | 0.922 | 0.359 | False |
| job_0_n_291_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c03 | 103 | 8 | 0 | 1 | 7.130 | 0.913 | 0.332 | False |
| job_0_n_272_id_0_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 8 | 0 | 2 | 8.990 | 0.885 | 0.355 | False |
| job_0_n_272_id_1_beam_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 8 | 0 | 3 | 9.331 | 0.859 | 0.520 | False |
| job_0_n_272_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 8 | 1 | 0 | 6.603 | 0.907 | 0.572 | True |
| job_0_n_272_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 8 | 0 | 3 | 8.959 | 0.865 | 0.687 | False |
| job_0_n_272_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 8 | 0 | 5 | 11.284 | 0.890 | 0.477 | False |
| job_0_n_272_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 8 | 0 | 2 | 15.128 | 0.859 | 1.085 | False |
| job_0_n_272_id_6_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c04 | 84 | 8 | 0 | 5 | 7.905 | 0.894 | 1.050 | False |
| job_0_n_272_id_7_beam_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c04 | 84 | 8 | 0 | 3 | 8.835 | 0.877 | 0.363 | False |
| job_0_n_298_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 8 | 0 | 3 | 8.773 | 0.896 | 0.564 | False |
| job_0_n_298_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 8 | 0 | 3 | 7.967 | 0.915 | 0.717 | False |
| job_0_n_298_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 8 | 1 | 6 | 6.572 | 0.917 | 0.442 | True |
| job_0_n_298_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 8 | 0 | 0 | 7.223 | 0.933 | 0.354 | False |
| job_0_n_298_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c05 | 110 | 8 | 0 | 7 | 13.826 | 0.904 | 0.430 | False |
| job_0_n_298_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c05 | 110 | 8 | 0 | 1 | 8.494 | 0.926 | 0.470 | False |
| job_0_n_298_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c05 | 110 | 8 | 0 | 3 | 7.688 | 0.917 | 0.439 | False |
| job_0_n_298_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c05 | 110 | 8 | 0 | 1 | 7.161 | 0.907 | 0.493 | False |
| job_0_n_251_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c06 | 63 | 8 | 0 | 2 | 12.276 | 0.858 | 0.585 | False |
| job_0_n_251_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c06 | 63 | 8 | 0 | 3 | 11.563 | 0.871 | 0.594 | False |
| job_0_n_251_id_2_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c06 | 63 | 8 | 0 | 1 | 20.832 | 0.712 | 4.444 | False |
| job_0_n_251_id_3_beam_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c06 | 63 | 8 | 0 | 0 | 24.118 | 0.677 | 4.458 | False |
| job_0_n_251_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c06 | 63 | 8 | 0 | 0 | 9.207 | 0.864 | 0.372 | False |
| job_0_n_251_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c06 | 63 | 8 | 0 | 2 | 8.463 | 0.895 | 0.850 | False |
| job_0_n_251_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c06 | 63 | 8 | 0 | 1 | 9.610 | 0.876 | 0.951 | False |
| job_0_n_251_id_7_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c06 | 63 | 8 | 0 | 3 | 11.222 | 0.856 | 0.795 | False |
| job_0_n_322_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 8 | 1 | 2 | 6.200 | 0.939 | 0.381 | True |
| job_0_n_322_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 8 | 1 | 6 | 6.851 | 0.943 | 0.442 | True |
| job_0_n_322_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 8 | 0 | 7 | 7.440 | 0.906 | 0.568 | False |
| job_0_n_322_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 8 | 0 | 5 | 7.874 | 0.920 | 0.586 | False |
| job_0_n_322_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 8 | 0 | 1 | 20.770 | 0.891 | 0.415 | False |
| job_0_n_322_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c07 | 134 | 8 | 0 | 7 | 21.824 | 0.898 | 0.367 | False |
| job_0_n_322_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c07 | 134 | 8 | 0 | 2 | 7.564 | 0.899 | 0.519 | False |
| job_0_n_322_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c07 | 134 | 8 | 1 | 5 | 6.975 | 0.925 | 0.539 | True |
| job_0_n_283_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c08 | 95 | 8 | 0 | 3 | 17.825 | 0.886 | 0.403 | False |
| job_0_n_283_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 8 | 0 | 3 | 23.064 | 0.840 | 0.839 | False |
| job_0_n_283_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c08 | 95 | 8 | 0 | 7 | 27.497 | 0.620 | 1.612 | False |
| job_0_n_283_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 8 | 0 | 0 | 26.908 | 0.655 | 1.820 | False |
| job_0_n_283_id_4_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c08 | 95 | 8 | 0 | 0 | 10.013 | 0.923 | 0.329 | False |
| job_0_n_283_id_5_beam_orig2_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 8 | 0 | 5 | 9.703 | 0.927 | 0.304 | False |
| job_0_n_283_id_6_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c08 | 95 | 8 | 0 | 6 | 8.990 | 0.884 | 0.475 | False |
| job_0_n_283_id_7_beam_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c08 | 95 | 8 | 0 | 6 | 10.292 | 0.884 | 0.521 | False |
| job_0_n_294_id_0_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c09 | 106 | 8 | 0 | 5 | 8.370 | 0.911 | 0.597 | False |
| job_0_n_294_id_1_beam_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 8 | 0 | 0 | 7.998 | 0.919 | 0.561 | False |
| job_0_n_294_id_2_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 8 | 0 | 5 | 8.153 | 0.894 | 0.551 | False |
| job_0_n_294_id_3_beam_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c09 | 106 | 8 | 0 | 1 | 7.502 | 0.893 | 0.668 | False |
| job_0_n_294_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c09 | 106 | 8 | 0 | 6 | 8.649 | 0.897 | 0.583 | False |
| job_0_n_294_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c09 | 106 | 8 | 0 | 0 | 12.090 | 0.871 | 0.587 | False |
| job_0_n_294_id_6_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c09 | 106 | 8 | 0 | 3 | 8.339 | 0.896 | 0.456 | False |
| job_0_n_294_id_7_beam_orig3_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c09 | 106 | 8 | 0 | 5 | 11.904 | 0.864 | 0.361 | False |
| job_0_n_327_id_0_beam_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c10 | 139 | 8 | 0 | 3 | 21.142 | 0.783 | 0.655 | False |
| job_0_n_327_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 8 | 0 | 0 | 17.484 | 0.848 | 0.593 | False |
| job_0_n_327_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c10 | 139 | 8 | 0 | 6 | 12.555 | 0.878 | 0.356 | False |
| job_0_n_327_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 8 | 0 | 5 | 13.578 | 0.918 | 0.466 | False |
| job_0_n_327_id_4_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c10 | 139 | 8 | 0 | 6 | 11.005 | 0.797 | 1.967 | False |
| job_0_n_327_id_5_beam_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c10 | 139 | 8 | 0 | 5 | 10.509 | 0.806 | 1.402 | False |
| job_0_n_327_id_6_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c10 | 139 | 8 | 0 | 4 | 17.825 | 0.837 | 0.608 | False |
| job_0_n_327_id_7_beam_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c10 | 139 | 8 | 0 | 3 | 23.436 | 0.770 | 0.928 | False |
| job_0_n_239_id_0_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 8 | 0 | 2 | 8.122 | 0.869 | 0.470 | False |
| job_0_n_239_id_1_beam_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c11 | 51 | 8 | 0 | 4 | 7.998 | 0.864 | 0.598 | False |
| job_0_n_239_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c11 | 51 | 8 | 0 | 5 | 8.215 | 0.908 | 0.254 | False |
| job_0_n_239_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c11 | 51 | 8 | 0 | 2 | 7.502 | 0.909 | 0.250 | False |
| job_0_n_239_id_4_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 8 | 0 | 1 | 22.940 | 0.556 | 2.323 | False |
| job_0_n_239_id_5_beam_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c11 | 51 | 8 | 0 | 2 | 22.506 | 0.519 | 4.495 | False |
| job_0_n_239_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c11 | 51 | 8 | 0 | 2 | 9.021 | 0.903 | 0.284 | False |
| job_0_n_239_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c11 | 51 | 8 | 0 | 1 | 8.804 | 0.916 | 0.262 | False |
| job_0_n_254_id_0_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c12 | 66 | 8 | 0 | 7 | 22.351 | 0.759 | 0.543 | False |
| job_0_n_254_id_1_beam_orig0_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c12 | 66 | 8 | 0 | 1 | 20.832 | 0.777 | 0.386 | False |
| job_0_n_254_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c12 | 66 | 8 | 0 | 1 | 7.998 | 0.877 | 0.468 | False |
| job_0_n_254_id_3_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c12 | 66 | 8 | 0 | 3 | 24.955 | 0.713 | 0.963 | False |
| job_0_n_254_id_4_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c12 | 66 | 8 | 0 | 2 | 10.974 | 0.827 | 0.507 | False |
| job_0_n_254_id_5_beam_orig2_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_beam_c12 | 66 | 8 | 0 | 3 | 13.113 | 0.821 | 0.409 | False |
| job_0_n_254_id_6_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c12 | 66 | 8 | 0 | 4 | 17.112 | 0.820 | 0.441 | False |
| job_0_n_254_id_7_beam_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c12 | 66 | 8 | 0 | 7 | 22.723 | 0.690 | 0.528 | False |
| job_0_n_255_id_0_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c13 | 67 | 8 | 0 | 6 | 9.114 | 0.878 | 0.626 | False |
| job_0_n_255_id_1_beam_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 8 | 0 | 5 | 13.020 | 0.817 | 0.585 | False |
| job_0_n_255_id_2_beam_orig1_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 8 | 0 | 0 | 22.134 | 0.670 | 0.545 | False |
| job_0_n_255_id_3_beam_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 8 | 0 | 2 | 21.328 | 0.662 | 0.727 | False |
| job_0_n_255_id_4_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c13 | 67 | 8 | 0 | 7 | 15.252 | 0.759 | 0.861 | False |
| job_0_n_255_id_5_beam_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c13 | 67 | 8 | 0 | 6 | 19.685 | 0.639 | 0.543 | False |
| job_0_n_255_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_beam_c13 | 67 | 8 | 0 | 0 | 8.618 | 0.871 | 0.448 | False |
| job_0_n_255_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_beam_c13 | 67 | 8 | 0 | 5 | 11.222 | 0.834 | 0.435 | False |
| job_0_n_266_id_0_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 8 | 0 | 2 | 15.190 | 0.856 | 0.404 | False |
| job_0_n_266_id_1_beam_orig0_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 8 | 0 | 4 | 17.732 | 0.838 | 0.408 | False |
| job_0_n_266_id_2_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_beam_c14 | 78 | 8 | 3 | 3 | 6.293 | 0.916 | 0.385 | True |
| job_0_n_266_id_3_beam_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_beam_c14 | 78 | 8 | 2 | 1 | 6.200 | 0.916 | 0.435 | True |
| job_0_n_266_id_4_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 8 | 2 | 0 | 6.758 | 0.936 | 0.282 | True |
| job_0_n_266_id_5_beam_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 8 | 0 | 5 | 7.223 | 0.930 | 0.291 | False |
| job_0_n_266_id_6_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_beam_c14 | 78 | 8 | 1 | 2 | 6.696 | 0.911 | 0.433 | True |
| job_0_n_266_id_7_beam_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_beam_c14 | 78 | 8 | 2 | 3 | 6.665 | 0.910 | 0.426 | True |

#### VEGFA (hard) - 3 steered resampling (fk-steering) - native (self) sequence  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 1 | 0 | 0 | 12.245 | 0.782 | 0.498 | False |
| job_0_n_254_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c00 | 66 | 1 | 0 | 0 | 11.253 | 0.800 | 0.505 | False |
| job_0_n_254_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c00 | 66 | 1 | 0 | 0 | 18.228 | 0.785 | 2.316 | False |
| job_0_n_254_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c00 | 66 | 1 | 0 | 0 | 18.507 | 0.788 | 2.274 | False |
| job_0_n_254_id_4_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 1 | 0 | 0 | 9.114 | 0.772 | 0.466 | False |
| job_0_n_254_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 1 | 0 | 0 | 9.114 | 0.772 | 0.466 | False |
| job_0_n_254_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 1 | 1 | 0 | 6.138 | 0.902 | 0.523 | True |
| job_0_n_254_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c00 | 66 | 1 | 1 | 0 | 6.076 | 0.906 | 0.499 | True |
| job_0_n_255_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c01 | 67 | 1 | 0 | 0 | 9.424 | 0.848 | 0.299 | False |
| job_0_n_255_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c01 | 67 | 1 | 0 | 0 | 9.238 | 0.848 | 0.303 | False |
| job_0_n_255_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 1 | 0 | 0 | 8.370 | 0.887 | 0.342 | False |
| job_0_n_255_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 1 | 0 | 0 | 8.370 | 0.887 | 0.342 | False |
| job_0_n_255_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c01 | 67 | 1 | 1 | 0 | 6.417 | 0.907 | 0.448 | True |
| job_0_n_255_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 1 | 1 | 0 | 5.828 | 0.923 | 0.478 | True |
| job_0_n_255_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 1 | 0 | 0 | 7.378 | 0.887 | 0.738 | False |
| job_0_n_255_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c01 | 67 | 1 | 0 | 0 | 7.347 | 0.887 | 0.683 | False |
| job_0_n_266_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 1 | 0 | 0 | 17.391 | 0.807 | 0.364 | False |
| job_0_n_266_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c02 | 78 | 1 | 0 | 0 | 14.632 | 0.837 | 0.529 | False |
| job_0_n_266_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c02 | 78 | 1 | 0 | 0 | 18.817 | 0.857 | 0.394 | False |
| job_0_n_266_id_3_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c02 | 78 | 1 | 0 | 0 | 18.507 | 0.865 | 0.346 | False |
| job_0_n_266_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c02 | 78 | 1 | 0 | 0 | 13.330 | 0.878 | 0.313 | False |
| job_0_n_266_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 1 | 0 | 0 | 13.392 | 0.877 | 0.290 | False |
| job_0_n_266_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c02 | 78 | 1 | 0 | 0 | 7.781 | 0.908 | 0.881 | False |
| job_0_n_266_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 1 | 0 | 0 | 8.060 | 0.904 | 0.876 | False |
| job_0_n_291_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 9.393 | 0.906 | 0.506 | False |
| job_0_n_291_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 7.657 | 0.920 | 0.521 | False |
| job_0_n_291_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c03 | 103 | 1 | 0 | 0 | 9.300 | 0.910 | 0.531 | False |
| job_0_n_291_id_3_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 8.432 | 0.918 | 0.454 | False |
| job_0_n_291_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 11.718 | 0.853 | 0.350 | False |
| job_0_n_291_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 10.261 | 0.882 | 0.355 | False |
| job_0_n_291_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 10.323 | 0.823 | 0.364 | False |
| job_0_n_291_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 1 | 0 | 0 | 10.323 | 0.823 | 0.364 | False |
| job_0_n_272_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 1 | 0 | 0 | 23.405 | 0.712 | 0.734 | False |
| job_0_n_272_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 1 | 0 | 0 | 23.250 | 0.711 | 0.897 | False |
| job_0_n_272_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 1 | 0 | 0 | 7.192 | 0.917 | 0.292 | False |
| job_0_n_272_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 1 | 0 | 0 | 7.192 | 0.917 | 0.292 | False |
| job_0_n_272_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 1 | 0 | 0 | 10.540 | 0.866 | 0.478 | False |
| job_0_n_272_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 1 | 0 | 0 | 11.873 | 0.866 | 0.364 | False |
| job_0_n_272_id_6_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 1 | 0 | 0 | 7.223 | 0.905 | 0.305 | False |
| job_0_n_272_id_7_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 1 | 0 | 0 | 7.223 | 0.905 | 0.305 | False |
| job_0_n_298_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 1 | 0 | 0 | 19.220 | 0.887 | 0.344 | False |
| job_0_n_298_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 1 | 0 | 0 | 16.802 | 0.895 | 0.331 | False |
| job_0_n_298_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 1 | 0 | 0 | 26.443 | 0.759 | 0.924 | False |
| job_0_n_298_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 1 | 0 | 0 | 26.784 | 0.756 | 1.002 | False |
| job_0_n_298_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c05 | 110 | 1 | 0 | 0 | 27.156 | 0.751 | 0.582 | False |
| job_0_n_298_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 1 | 0 | 0 | 27.466 | 0.815 | 0.411 | False |
| job_0_n_298_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 1 | 0 | 0 | 19.716 | 0.891 | 0.449 | False |
| job_0_n_298_id_7_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 1 | 0 | 0 | 19.716 | 0.891 | 0.449 | False |
| job_0_n_251_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 23.281 | 0.796 | 0.399 | False |
| job_0_n_251_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 23.281 | 0.799 | 0.452 | False |
| job_0_n_251_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 7.006 | 0.923 | 0.319 | False |
| job_0_n_251_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c06 | 63 | 1 | 0 | 0 | 7.006 | 0.922 | 0.326 | False |
| job_0_n_251_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 9.424 | 0.891 | 0.721 | False |
| job_0_n_251_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 9.424 | 0.891 | 0.721 | False |
| job_0_n_251_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c06 | 63 | 1 | 0 | 0 | 23.343 | 0.701 | 0.355 | False |
| job_0_n_251_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 1 | 0 | 0 | 24.180 | 0.695 | 0.430 | False |
| job_0_n_322_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c07 | 134 | 1 | 0 | 0 | 11.284 | 0.847 | 0.399 | False |
| job_0_n_322_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c07 | 134 | 1 | 0 | 0 | 11.284 | 0.847 | 0.399 | False |
| job_0_n_322_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 18.321 | 0.799 | 1.685 | False |
| job_0_n_322_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 18.042 | 0.802 | 1.696 | False |
| job_0_n_322_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 11.749 | 0.859 | 0.763 | False |
| job_0_n_322_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 11.749 | 0.859 | 0.763 | False |
| job_0_n_322_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 26.257 | 0.826 | 0.507 | False |
| job_0_n_322_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c07 | 134 | 1 | 0 | 0 | 26.257 | 0.826 | 0.507 | False |
| job_0_n_283_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 1 | 0 | 0 | 8.494 | 0.902 | 0.314 | False |
| job_0_n_283_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 1 | 0 | 0 | 8.494 | 0.902 | 0.314 | False |
| job_0_n_283_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c08 | 95 | 1 | 0 | 0 | 8.959 | 0.883 | 0.326 | False |
| job_0_n_283_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 1 | 0 | 0 | 10.354 | 0.869 | 0.327 | False |
| job_0_n_283_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 1 | 0 | 0 | 9.517 | 0.900 | 0.475 | False |
| job_0_n_283_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 1 | 0 | 0 | 11.315 | 0.890 | 0.466 | False |
| job_0_n_283_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 1 | 0 | 0 | 11.408 | 0.879 | 0.341 | False |
| job_0_n_283_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 1 | 0 | 0 | 11.408 | 0.879 | 0.341 | False |
| job_0_n_294_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 1 | 0 | 0 | 8.153 | 0.930 | 1.257 | False |
| job_0_n_294_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c09 | 106 | 1 | 0 | 0 | 8.649 | 0.924 | 1.285 | False |
| job_0_n_294_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 1 | 0 | 0 | 27.776 | 0.688 | 1.540 | False |
| job_0_n_294_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 1 | 0 | 0 | 27.993 | 0.680 | 1.761 | False |
| job_0_n_294_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 1 | 0 | 0 | 28.334 | 0.671 | 1.797 | False |
| job_0_n_294_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 1 | 0 | 0 | 28.334 | 0.671 | 1.797 | False |
| job_0_n_294_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 1 | 0 | 0 | 28.365 | 0.705 | 1.106 | False |
| job_0_n_294_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c09 | 106 | 1 | 0 | 0 | 28.303 | 0.718 | 1.111 | False |
| job_0_n_327_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 1 | 0 | 0 | 10.571 | 0.909 | 0.435 | False |
| job_0_n_327_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 1 | 0 | 0 | 10.571 | 0.909 | 0.435 | False |
| job_0_n_327_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 1 | 0 | 0 | 7.378 | 0.927 | 0.453 | False |
| job_0_n_327_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 1 | 0 | 0 | 8.928 | 0.892 | 0.387 | False |
| job_0_n_327_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 1 | 0 | 0 | 16.368 | 0.814 | 0.600 | False |
| job_0_n_327_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 1 | 0 | 0 | 16.368 | 0.814 | 0.600 | False |
| job_0_n_327_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 1 | 0 | 0 | 13.888 | 0.877 | 0.537 | False |
| job_0_n_327_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c10 | 139 | 1 | 0 | 0 | 15.841 | 0.867 | 0.623 | False |
| job_0_n_239_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c11 | 51 | 1 | 0 | 0 | 8.990 | 0.858 | 0.282 | False |
| job_0_n_239_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c11 | 51 | 1 | 0 | 0 | 14.942 | 0.738 | 0.453 | False |
| job_0_n_239_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c11 | 51 | 1 | 0 | 0 | 19.561 | 0.457 | 1.709 | False |
| job_0_n_239_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 1 | 0 | 0 | 17.701 | 0.526 | 0.944 | False |
| job_0_n_239_id_4_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c11 | 51 | 1 | 0 | 0 | 11.346 | 0.835 | 0.265 | False |
| job_0_n_239_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c11 | 51 | 1 | 0 | 0 | 11.284 | 0.831 | 0.258 | False |
| job_0_n_239_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 1 | 0 | 0 | 8.091 | 0.836 | 0.539 | False |
| job_0_n_239_id_7_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 1 | 0 | 0 | 8.091 | 0.836 | 0.539 | False |
| job_0_n_254_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c12 | 66 | 1 | 0 | 0 | 7.347 | 0.892 | 0.293 | False |
| job_0_n_254_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c12 | 66 | 1 | 0 | 0 | 7.812 | 0.871 | 0.353 | False |
| job_0_n_254_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c12 | 66 | 1 | 0 | 0 | 8.401 | 0.911 | 0.407 | False |
| job_0_n_254_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 1 | 1 | 0 | 6.913 | 0.925 | 0.296 | True |
| job_0_n_254_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c12 | 66 | 1 | 0 | 0 | 8.308 | 0.900 | 0.340 | False |
| job_0_n_254_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c12 | 66 | 1 | 0 | 0 | 8.308 | 0.900 | 0.340 | False |
| job_0_n_254_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 1 | 0 | 0 | 7.719 | 0.920 | 0.244 | False |
| job_0_n_254_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 1 | 0 | 0 | 7.719 | 0.920 | 0.244 | False |
| job_0_n_255_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 1 | 0 | 0 | 7.905 | 0.902 | 0.368 | False |
| job_0_n_255_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 1 | 0 | 0 | 7.657 | 0.906 | 0.381 | False |
| job_0_n_255_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 1 | 0 | 0 | 11.718 | 0.828 | 0.442 | False |
| job_0_n_255_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 1 | 0 | 0 | 13.299 | 0.767 | 0.498 | False |
| job_0_n_255_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 1 | 0 | 0 | 15.593 | 0.723 | 0.908 | False |
| job_0_n_255_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c13 | 67 | 1 | 0 | 0 | 22.010 | 0.680 | 0.726 | False |
| job_0_n_255_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c13 | 67 | 1 | 0 | 0 | 15.872 | 0.672 | 0.995 | False |
| job_0_n_255_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 1 | 0 | 0 | 13.454 | 0.642 | 1.417 | False |
| job_0_n_266_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 1 | 0 | 0 | 16.399 | 0.821 | 0.388 | False |
| job_0_n_266_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 1 | 0 | 0 | 16.399 | 0.821 | 0.388 | False |
| job_0_n_266_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c14 | 78 | 1 | 0 | 0 | 8.153 | 0.917 | 0.313 | False |
| job_0_n_266_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 1 | 0 | 0 | 8.060 | 0.921 | 0.294 | False |
| job_0_n_266_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 1 | 0 | 0 | 9.207 | 0.904 | 0.264 | False |
| job_0_n_266_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 1 | 0 | 0 | 9.207 | 0.904 | 0.264 | False |
| job_0_n_266_id_6_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c14 | 78 | 1 | 1 | 0 | 6.200 | 0.945 | 0.311 | True |
| job_0_n_266_id_7_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c14 | 78 | 1 | 1 | 0 | 6.200 | 0.945 | 0.311 | True |

#### VEGFA (hard) - 3 steered resampling (fk-steering) - ProteinMPNN redesign  (120 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 8 | 0 | 2 | 21.793 | 0.646 | 0.611 | False |
| job_0_n_254_id_1_fk_orig0_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c00 | 66 | 8 | 0 | 3 | 22.010 | 0.629 | 0.612 | False |
| job_0_n_254_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c00 | 66 | 8 | 0 | 3 | 14.942 | 0.824 | 2.458 | False |
| job_0_n_254_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c00 | 66 | 8 | 0 | 0 | 12.245 | 0.851 | 2.487 | False |
| job_0_n_254_id_4_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 8 | 0 | 7 | 7.285 | 0.877 | 0.609 | False |
| job_0_n_254_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 8 | 0 | 2 | 6.820 | 0.889 | 0.512 | False |
| job_0_n_254_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c00 | 66 | 8 | 0 | 5 | 7.161 | 0.884 | 0.659 | False |
| job_0_n_254_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c00 | 66 | 8 | 1 | 2 | 6.231 | 0.905 | 0.485 | True |
| job_0_n_255_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c01 | 67 | 8 | 0 | 1 | 12.121 | 0.845 | 0.617 | False |
| job_0_n_255_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c01 | 67 | 8 | 0 | 3 | 11.811 | 0.850 | 0.688 | False |
| job_0_n_255_id_2_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 8 | 0 | 2 | 19.499 | 0.812 | 0.503 | False |
| job_0_n_255_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 8 | 0 | 2 | 20.119 | 0.785 | 0.635 | False |
| job_0_n_255_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c01 | 67 | 8 | 0 | 7 | 10.013 | 0.822 | 1.224 | False |
| job_0_n_255_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 8 | 0 | 5 | 12.865 | 0.833 | 0.660 | False |
| job_0_n_255_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c01 | 67 | 8 | 0 | 2 | 9.269 | 0.823 | 0.520 | False |
| job_0_n_255_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c01 | 67 | 8 | 0 | 4 | 8.587 | 0.847 | 0.912 | False |
| job_0_n_266_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 8 | 0 | 1 | 19.034 | 0.781 | 0.422 | False |
| job_0_n_266_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c02 | 78 | 8 | 0 | 0 | 12.183 | 0.862 | 0.517 | False |
| job_0_n_266_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c02 | 78 | 8 | 0 | 1 | 27.001 | 0.802 | 0.377 | False |
| job_0_n_266_id_3_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c02 | 78 | 8 | 0 | 6 | 25.606 | 0.825 | 0.422 | False |
| job_0_n_266_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c02 | 78 | 8 | 1 | 3 | 6.913 | 0.938 | 0.327 | True |
| job_0_n_266_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 8 | 0 | 3 | 9.579 | 0.915 | 0.476 | False |
| job_0_n_266_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c02 | 78 | 8 | 0 | 2 | 7.068 | 0.902 | 0.630 | False |
| job_0_n_266_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c02 | 78 | 8 | 1 | 2 | 6.789 | 0.904 | 0.466 | True |
| job_0_n_291_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 1 | 8.556 | 0.922 | 0.436 | False |
| job_0_n_291_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 1 | 11.067 | 0.905 | 0.610 | False |
| job_0_n_291_id_2_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c03 | 103 | 8 | 0 | 6 | 21.979 | 0.818 | 0.481 | False |
| job_0_n_291_id_3_fk_orig1_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 7 | 19.065 | 0.813 | 0.545 | False |
| job_0_n_291_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 2 | 8.091 | 0.898 | 0.454 | False |
| job_0_n_291_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 0 | 8.370 | 0.916 | 0.423 | False |
| job_0_n_291_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 7 | 9.827 | 0.886 | 0.696 | False |
| job_0_n_291_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c03 | 103 | 8 | 0 | 6 | 19.933 | 0.822 | 0.540 | False |
| job_0_n_272_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 8 | 0 | 1 | 20.553 | 0.803 | 0.761 | False |
| job_0_n_272_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 8 | 0 | 2 | 17.887 | 0.826 | 0.821 | False |
| job_0_n_272_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 8 | 0 | 6 | 7.161 | 0.922 | 0.398 | False |
| job_0_n_272_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 8 | 0 | 4 | 7.843 | 0.915 | 0.327 | False |
| job_0_n_272_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c04 | 84 | 8 | 0 | 2 | 24.769 | 0.787 | 0.600 | False |
| job_0_n_272_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 8 | 0 | 0 | 24.087 | 0.735 | 0.705 | False |
| job_0_n_272_id_6_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 8 | 0 | 1 | 11.935 | 0.873 | 0.329 | False |
| job_0_n_272_id_7_fk_orig3_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c04 | 84 | 8 | 0 | 7 | 9.362 | 0.893 | 0.270 | False |
| job_0_n_298_id_0_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 8 | 0 | 0 | 7.595 | 0.942 | 0.409 | False |
| job_0_n_298_id_1_fk_orig0_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 8 | 0 | 7 | 8.091 | 0.934 | 0.432 | False |
| job_0_n_298_id_2_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 8 | 0 | 5 | 25.017 | 0.749 | 5.317 | False |
| job_0_n_298_id_3_fk_orig1_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 8 | 0 | 7 | 11.842 | 0.834 | 6.231 | False |
| job_0_n_298_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c05 | 110 | 8 | 0 | 3 | 24.552 | 0.805 | 0.531 | False |
| job_0_n_298_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c05 | 110 | 8 | 0 | 1 | 18.011 | 0.873 | 0.502 | False |
| job_0_n_298_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 8 | 0 | 6 | 22.878 | 0.862 | 0.591 | False |
| job_0_n_298_id_7_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c05 | 110 | 8 | 0 | 5 | 20.305 | 0.816 | 0.791 | False |
| job_0_n_251_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 8 | 0 | 1 | 23.529 | 0.801 | 0.542 | False |
| job_0_n_251_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 8 | 0 | 3 | 22.847 | 0.811 | 0.438 | False |
| job_0_n_251_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c06 | 63 | 8 | 3 | 4 | 6.231 | 0.929 | 0.421 | True |
| job_0_n_251_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c06 | 63 | 8 | 1 | 0 | 6.851 | 0.901 | 0.310 | True |
| job_0_n_251_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 8 | 0 | 1 | 10.013 | 0.837 | 0.511 | False |
| job_0_n_251_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 8 | 0 | 1 | 9.734 | 0.823 | 0.507 | False |
| job_0_n_251_id_6_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c06 | 63 | 8 | 0 | 2 | 9.145 | 0.872 | 0.464 | False |
| job_0_n_251_id_7_fk_orig3_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c06 | 63 | 8 | 0 | 5 | 9.889 | 0.852 | 0.424 | False |
| job_0_n_322_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c07 | 134 | 8 | 0 | 5 | 8.277 | 0.908 | 0.790 | False |
| job_0_n_322_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c07 | 134 | 8 | 0 | 7 | 9.083 | 0.898 | 0.730 | False |
| job_0_n_322_id_2_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 7 | 11.811 | 0.866 | 0.663 | False |
| job_0_n_322_id_3_fk_orig1_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 6 | 20.181 | 0.836 | 0.617 | False |
| job_0_n_322_id_4_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 6 | 16.802 | 0.783 | 0.853 | False |
| job_0_n_322_id_5_fk_orig2_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 5 | 13.206 | 0.873 | 0.505 | False |
| job_0_n_322_id_6_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 2 | 25.730 | 0.813 | 0.535 | False |
| job_0_n_322_id_7_fk_orig3_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c07 | 134 | 8 | 0 | 7 | 26.350 | 0.815 | 1.406 | False |
| job_0_n_283_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 8 | 0 | 6 | 8.029 | 0.930 | 0.385 | False |
| job_0_n_283_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 8 | 0 | 6 | 7.316 | 0.925 | 0.882 | False |
| job_0_n_283_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c08 | 95 | 8 | 0 | 1 | 11.532 | 0.882 | 0.317 | False |
| job_0_n_283_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 8 | 0 | 5 | 9.238 | 0.894 | 0.418 | False |
| job_0_n_283_id_4_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 8 | 0 | 1 | 23.467 | 0.701 | 0.799 | False |
| job_0_n_283_id_5_fk_orig2_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c08 | 95 | 8 | 0 | 3 | 14.260 | 0.776 | 0.925 | False |
| job_0_n_283_id_6_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 8 | 0 | 1 | 10.323 | 0.877 | 0.469 | False |
| job_0_n_283_id_7_fk_orig3_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c08 | 95 | 8 | 0 | 5 | 9.083 | 0.884 | 0.464 | False |
| job_0_n_294_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 8 | 0 | 3 | 12.307 | 0.872 | 0.382 | False |
| job_0_n_294_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c09 | 106 | 8 | 0 | 1 | 8.432 | 0.922 | 0.473 | False |
| job_0_n_294_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 8 | 0 | 4 | 27.435 | 0.677 | 1.402 | False |
| job_0_n_294_id_3_fk_orig1_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 8 | 0 | 3 | 27.714 | 0.658 | 1.650 | False |
| job_0_n_294_id_4_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 8 | 0 | 7 | 26.319 | 0.468 | 3.314 | False |
| job_0_n_294_id_5_fk_orig2_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c09 | 106 | 8 | 0 | 7 | 26.226 | 0.477 | 4.547 | False |
| job_0_n_294_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c09 | 106 | 8 | 0 | 2 | 27.714 | 0.589 | 2.066 | False |
| job_0_n_294_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c09 | 106 | 8 | 0 | 0 | 27.528 | 0.708 | 0.878 | False |
| job_0_n_327_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 8 | 0 | 3 | 7.099 | 0.928 | 0.527 | False |
| job_0_n_327_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 8 | 0 | 2 | 8.091 | 0.912 | 0.371 | False |
| job_0_n_327_id_2_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 8 | 0 | 6 | 9.176 | 0.883 | 0.460 | False |
| job_0_n_327_id_3_fk_orig1_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c10 | 139 | 8 | 0 | 0 | 15.438 | 0.861 | 0.441 | False |
| job_0_n_327_id_4_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 8 | 0 | 7 | 13.330 | 0.876 | 0.786 | False |
| job_0_n_327_id_5_fk_orig2_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 8 | 0 | 1 | 21.545 | 0.821 | 0.569 | False |
| job_0_n_327_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c10 | 139 | 8 | 0 | 7 | 9.455 | 0.922 | 0.508 | False |
| job_0_n_327_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c10 | 139 | 8 | 0 | 5 | 8.990 | 0.922 | 0.486 | False |
| job_0_n_239_id_0_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c11 | 51 | 8 | 0 | 7 | 21.483 | 0.691 | 1.205 | False |
| job_0_n_239_id_1_fk_orig0_bm0-s0to100br1-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c11 | 51 | 8 | 0 | 1 | 17.484 | 0.776 | 0.452 | False |
| job_0_n_239_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c11 | 51 | 8 | 0 | 0 | 15.469 | 0.680 | 1.354 | False |
| job_0_n_239_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 8 | 0 | 6 | 10.540 | 0.827 | 0.622 | False |
| job_0_n_239_id_4_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c11 | 51 | 8 | 0 | 1 | 9.920 | 0.832 | 0.497 | False |
| job_0_n_239_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c11 | 51 | 8 | 0 | 2 | 9.672 | 0.836 | 0.541 | False |
| job_0_n_239_id_6_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 8 | 1 | 6 | 6.262 | 0.902 | 0.599 | True |
| job_0_n_239_id_7_fk_orig3_bm0-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c11 | 51 | 8 | 0 | 2 | 6.572 | 0.888 | 0.863 | False |
| job_0_n_254_id_0_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c12 | 66 | 8 | 2 | 5 | 6.603 | 0.908 | 0.386 | True |
| job_0_n_254_id_1_fk_orig0_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c12 | 66 | 8 | 2 | 5 | 6.479 | 0.910 | 0.290 | True |
| job_0_n_254_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c12 | 66 | 8 | 7 | 2 | 6.076 | 0.944 | 0.326 | True |
| job_0_n_254_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 8 | 4 | 7 | 6.479 | 0.933 | 0.351 | True |
| job_0_n_254_id_4_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c12 | 66 | 8 | 0 | 0 | 10.323 | 0.866 | 0.388 | False |
| job_0_n_254_id_5_fk_orig2_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c12 | 66 | 8 | 0 | 7 | 9.858 | 0.883 | 0.367 | False |
| job_0_n_254_id_6_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 8 | 0 | 4 | 11.098 | 0.869 | 0.314 | False |
| job_0_n_254_id_7_fk_orig3_bm0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c12 | 66 | 8 | 0 | 1 | 11.036 | 0.858 | 0.325 | False |
| job_0_n_255_id_0_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 8 | 0 | 4 | 23.281 | 0.756 | 0.775 | False |
| job_0_n_255_id_1_fk_orig0_bm1-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 8 | 0 | 1 | 22.909 | 0.729 | 0.536 | False |
| job_0_n_255_id_2_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 8 | 0 | 0 | 8.494 | 0.873 | 2.290 | False |
| job_0_n_255_id_3_fk_orig1_bm0-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c13 | 67 | 8 | 0 | 1 | 11.811 | 0.821 | 2.405 | False |
| job_0_n_255_id_4_fk_orig2_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 8 | 0 | 4 | 12.028 | 0.623 | 2.396 | False |
| job_0_n_255_id_5_fk_orig2_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c13 | 67 | 8 | 0 | 1 | 13.671 | 0.771 | 0.749 | False |
| job_0_n_255_id_6_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br1 | vg_fk_c13 | 67 | 8 | 0 | 1 | 18.972 | 0.825 | 0.438 | False |
| job_0_n_255_id_7_fk_orig3_bm1-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c13 | 67 | 8 | 0 | 3 | 20.336 | 0.826 | 0.424 | False |
| job_0_n_266_id_0_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 5 | 17.980 | 0.828 | 0.315 | False |
| job_0_n_266_id_1_fk_orig0_bm1-s0to100br1-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 0 | 8.866 | 0.899 | 0.456 | False |
| job_0_n_266_id_2_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br1 | vg_fk_c14 | 78 | 8 | 0 | 7 | 9.269 | 0.911 | 0.363 | False |
| job_0_n_266_id_3_fk_orig1_bm1-s0to100br0-s100to200br0-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 5 | 20.863 | 0.790 | 0.299 | False |
| job_0_n_266_id_4_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 0 | 10.912 | 0.859 | 0.338 | False |
| job_0_n_266_id_5_fk_orig2_bm0-s0to100br1-s100to200br1-s200to300br1-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 3 | 11.811 | 0.805 | 0.473 | False |
| job_0_n_266_id_6_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 7 | 7.564 | 0.932 | 0.347 | False |
| job_0_n_266_id_7_fk_orig3_bm1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_fk_c14 | 78 | 8 | 0 | 6 | 9.796 | 0.911 | 0.482 | False |

#### VEGFA (hard) - 4 tree search (mcts) - native (self) sequence  (57 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c00 | 66 | 1 | 0 | 0 | 11.408 | 0.884 | 0.546 | False |
| job_0_n_254_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br1-s300to400br5 | vg_mcts_c00 | 66 | 1 | 0 | 0 | 11.408 | 0.777 | 0.592 | False |
| job_0_n_254_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br3-s300to400br1 | vg_mcts_c00 | 66 | 1 | 1 | 0 | 6.541 | 0.914 | 0.550 | True |
| job_0_n_255_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_mcts_c01 | 67 | 1 | 0 | 0 | 13.764 | 0.838 | 0.346 | False |
| job_0_n_255_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c01 | 67 | 1 | 0 | 0 | 8.184 | 0.897 | 0.586 | False |
| job_0_n_255_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br1-s300to400br5 | vg_mcts_c01 | 67 | 1 | 0 | 0 | 9.021 | 0.883 | 0.419 | False |
| job_0_n_266_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_mcts_c02 | 78 | 1 | 0 | 0 | 9.827 | 0.883 | 0.604 | False |
| job_0_n_266_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | vg_mcts_c02 | 78 | 1 | 0 | 0 | 11.470 | 0.586 | 2.394 | False |
| job_0_n_266_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br1-s300to400br2 | vg_mcts_c02 | 78 | 1 | 0 | 0 | 9.331 | 0.913 | 0.357 | False |
| job_0_n_291_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br3-s300to400br2 | vg_mcts_c03 | 103 | 1 | 0 | 0 | 27.683 | 0.697 | 1.498 | False |
| job_0_n_291_id_1_mcts_orig1-s0to100br1-s100to200br3-s200to300br2-s300to400br0 | vg_mcts_c03 | 103 | 1 | 0 | 0 | 11.966 | 0.868 | 0.551 | False |
| job_0_n_291_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br2-s300to400br1 | vg_mcts_c03 | 103 | 1 | 0 | 0 | 27.838 | 0.679 | 2.310 | False |
| job_0_n_272_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c04 | 84 | 1 | 0 | 0 | 8.339 | 0.876 | 0.453 | False |
| job_0_n_272_id_1_mcts_orig1-s0to100br1-s100to200br2-s200to300br0-s300to400br3 | vg_mcts_c04 | 84 | 1 | 0 | 0 | 11.098 | 0.865 | 0.296 | False |
| job_0_n_272_id_2_mcts_orig2-s0to100br0-s100to200br5-s200to300br1-s300to400br3 | vg_mcts_c04 | 84 | 1 | 1 | 0 | 6.355 | 0.928 | 0.343 | True |
| job_0_n_298_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c05 | 110 | 1 | 0 | 0 | 11.842 | 0.922 | 0.454 | False |
| job_0_n_298_id_1_mcts_orig1-s0to100br0-s100to200br5-s200to300br0-s300to400br9 | vg_mcts_c05 | 110 | 1 | 0 | 0 | 16.058 | 0.894 | 0.373 | False |
| job_0_n_298_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br8 | vg_mcts_c05 | 110 | 1 | 0 | 0 | 25.358 | 0.836 | 0.470 | False |
| job_0_n_251_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | vg_mcts_c06 | 63 | 1 | 0 | 0 | 22.320 | 0.780 | 1.014 | False |
| job_0_n_251_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c06 | 63 | 1 | 0 | 0 | 22.165 | 0.781 | 0.454 | False |
| job_0_n_251_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br2-s300to400br6 | vg_mcts_c06 | 63 | 1 | 0 | 0 | 10.199 | 0.796 | 0.704 | False |
| job_0_n_322_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br5 | vg_mcts_c07 | 134 | 1 | 0 | 0 | 8.742 | 0.917 | 0.464 | False |
| job_0_n_322_id_1_mcts_orig1-s0to100br0-s100to200br4-s200to300br0-s300to400br0 | vg_mcts_c07 | 134 | 1 | 0 | 0 | 24.955 | 0.832 | 0.837 | False |
| job_0_n_322_id_2_mcts_orig2-s0to100br0-s100to200br4-s200to300br0-s300to400br1 | vg_mcts_c07 | 134 | 1 | 1 | 0 | 6.944 | 0.945 | 0.514 | True |
| job_0_n_283_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br2-s300to400br0 | vg_mcts_c08 | 95 | 1 | 1 | 0 | 6.696 | 0.926 | 0.430 | True |
| job_0_n_283_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br3-s300to400br0 | vg_mcts_c08 | 95 | 1 | 0 | 0 | 27.745 | 0.702 | 1.480 | False |
| job_0_n_283_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br3-s300to400br3 | vg_mcts_c08 | 95 | 1 | 0 | 0 | 27.528 | 0.706 | 1.581 | False |
| job_0_n_294_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | vg_mcts_c09 | 106 | 1 | 1 | 0 | 6.510 | 0.910 | 0.435 | True |
| job_0_n_294_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br1-s300to400br3 | vg_mcts_c09 | 106 | 1 | 0 | 0 | 11.780 | 0.859 | 0.660 | False |
| job_0_n_294_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br1-s300to400br5 | vg_mcts_c09 | 106 | 1 | 1 | 0 | 6.479 | 0.922 | 0.503 | True |
| job_0_n_327_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br2-s300to400br2 | vg_mcts_c10 | 139 | 1 | 0 | 0 | 27.807 | 0.756 | 4.983 | False |
| job_0_n_327_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br3-s300to400br4 | vg_mcts_c10 | 139 | 1 | 0 | 0 | 10.695 | 0.927 | 0.381 | False |
| job_0_n_327_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br0-s300to400br4 | vg_mcts_c10 | 139 | 1 | 0 | 0 | 27.187 | 0.609 | 4.446 | False |
| job_0_n_239_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br1 | vg_mcts_c11 | 51 | 1 | 0 | 0 | 22.568 | 0.712 | 0.576 | False |
| job_0_n_239_id_1_mcts_orig1-s0to100br0-s100to200br4-s200to300br0-s300to400br5 | vg_mcts_c11 | 51 | 1 | 0 | 0 | 7.905 | 0.919 | 0.315 | False |
| job_0_n_239_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br3 | vg_mcts_c11 | 51 | 1 | 0 | 0 | 7.502 | 0.863 | 0.465 | False |
| job_0_n_254_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br0 | vg_mcts_c12 | 66 | 1 | 0 | 0 | 16.802 | 0.803 | 0.242 | False |
| job_0_n_254_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br1-s300to400br4 | vg_mcts_c12 | 66 | 1 | 1 | 0 | 6.138 | 0.941 | 0.400 | True |
| job_0_n_254_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br0-s300to400br4 | vg_mcts_c12 | 66 | 1 | 0 | 0 | 8.215 | 0.900 | 0.375 | False |
| job_0_n_255_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c13 | 67 | 1 | 0 | 0 | 7.781 | 0.856 | 0.380 | False |
| job_0_n_255_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br6 | vg_mcts_c13 | 67 | 1 | 0 | 0 | 7.874 | 0.881 | 0.308 | False |
| job_0_n_255_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br3 | vg_mcts_c13 | 67 | 1 | 0 | 0 | 11.687 | 0.850 | 0.366 | False |
| job_0_n_266_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_mcts_c14 | 78 | 1 | 0 | 0 | 8.463 | 0.919 | 0.447 | False |
| job_0_n_266_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | vg_mcts_c14 | 78 | 1 | 0 | 0 | 22.134 | 0.725 | 0.745 | False |
| job_0_n_266_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br4-s300to400br2 | vg_mcts_c14 | 78 | 1 | 0 | 0 | 24.335 | 0.678 | 0.443 | False |
| job_0_n_291_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br3-s300to400br3 | vg_mcts_c15 | 103 | 1 | 0 | 0 | 11.067 | 0.865 | 0.386 | False |
| job_0_n_291_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | vg_mcts_c15 | 103 | 1 | 0 | 0 | 27.869 | 0.699 | 1.060 | False |
| job_0_n_291_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br0-s300to400br2 | vg_mcts_c15 | 103 | 1 | 0 | 0 | 13.516 | 0.896 | 0.783 | False |
| job_0_n_272_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | vg_mcts_c16 | 84 | 1 | 0 | 0 | 7.533 | 0.918 | 0.312 | False |
| job_0_n_272_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c16 | 84 | 1 | 0 | 0 | 11.780 | 0.868 | 0.353 | False |
| job_0_n_272_id_2_mcts_orig2-s0to100br2-s100to200br3-s200to300br1-s300to400br3 | vg_mcts_c16 | 84 | 1 | 0 | 0 | 8.742 | 0.887 | 0.425 | False |
| job_0_n_298_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_mcts_c17 | 110 | 1 | 0 | 0 | 14.384 | 0.859 | 0.442 | False |
| job_0_n_298_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br3-s300to400br0 | vg_mcts_c17 | 110 | 1 | 0 | 0 | 27.745 | 0.653 | 3.847 | False |
| job_0_n_298_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br2-s300to400br1 | vg_mcts_c17 | 110 | 1 | 0 | 0 | 27.745 | 0.668 | 1.593 | False |
| job_0_n_251_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c18 | 63 | 1 | 0 | 0 | 7.099 | 0.904 | 0.365 | False |
| job_0_n_251_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br3-s300to400br0 | vg_mcts_c18 | 63 | 1 | 1 | 0 | 6.882 | 0.901 | 0.449 | True |
| job_0_n_251_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c18 | 63 | 1 | 0 | 0 | 7.254 | 0.909 | 0.512 | False |

#### VEGFA (hard) - 4 tree search (mcts) - ProteinMPNN redesign  (57 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c00 | 66 | 8 | 0 | 3 | 8.463 | 0.905 | 0.413 | False |
| job_0_n_254_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br1-s300to400br5 | vg_mcts_c00 | 66 | 8 | 0 | 4 | 9.920 | 0.819 | 1.042 | False |
| job_0_n_254_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br3-s300to400br1 | vg_mcts_c00 | 66 | 8 | 0 | 2 | 8.091 | 0.876 | 0.483 | False |
| job_0_n_255_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br1-s300to400br0 | vg_mcts_c01 | 67 | 8 | 0 | 6 | 10.633 | 0.839 | 0.396 | False |
| job_0_n_255_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c01 | 67 | 8 | 0 | 3 | 21.731 | 0.744 | 0.478 | False |
| job_0_n_255_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br1-s300to400br5 | vg_mcts_c01 | 67 | 8 | 0 | 7 | 11.067 | 0.797 | 0.493 | False |
| job_0_n_266_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br1-s300to400br1 | vg_mcts_c02 | 78 | 8 | 0 | 6 | 23.467 | 0.686 | 0.732 | False |
| job_0_n_266_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br2-s300to400br4 | vg_mcts_c02 | 78 | 8 | 0 | 6 | 14.136 | 0.609 | 1.616 | False |
| job_0_n_266_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br1-s300to400br2 | vg_mcts_c02 | 78 | 8 | 0 | 2 | 10.478 | 0.906 | 0.349 | False |
| job_0_n_291_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br3-s300to400br2 | vg_mcts_c03 | 103 | 8 | 0 | 3 | 27.001 | 0.695 | 1.250 | False |
| job_0_n_291_id_1_mcts_orig1-s0to100br1-s100to200br3-s200to300br2-s300to400br0 | vg_mcts_c03 | 103 | 8 | 0 | 7 | 9.734 | 0.867 | 0.907 | False |
| job_0_n_291_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br2-s300to400br1 | vg_mcts_c03 | 103 | 8 | 0 | 6 | 27.032 | 0.466 | 3.416 | False |
| job_0_n_272_id_0_mcts_orig0-s0to100br1-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c04 | 84 | 8 | 0 | 3 | 6.975 | 0.900 | 0.393 | False |
| job_0_n_272_id_1_mcts_orig1-s0to100br1-s100to200br2-s200to300br0-s300to400br3 | vg_mcts_c04 | 84 | 8 | 0 | 7 | 17.794 | 0.841 | 0.346 | False |
| job_0_n_272_id_2_mcts_orig2-s0to100br0-s100to200br5-s200to300br1-s300to400br3 | vg_mcts_c04 | 84 | 8 | 4 | 7 | 6.076 | 0.921 | 0.574 | True |
| job_0_n_298_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c05 | 110 | 8 | 0 | 0 | 10.850 | 0.915 | 0.329 | False |
| job_0_n_298_id_1_mcts_orig1-s0to100br0-s100to200br5-s200to300br0-s300to400br9 | vg_mcts_c05 | 110 | 8 | 0 | 2 | 10.633 | 0.917 | 0.433 | False |
| job_0_n_298_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br8 | vg_mcts_c05 | 110 | 8 | 0 | 1 | 23.653 | 0.859 | 0.420 | False |
| job_0_n_251_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | vg_mcts_c06 | 63 | 8 | 0 | 0 | 21.824 | 0.805 | 0.522 | False |
| job_0_n_251_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c06 | 63 | 8 | 0 | 0 | 26.102 | 0.778 | 0.401 | False |
| job_0_n_251_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br2-s300to400br6 | vg_mcts_c06 | 63 | 8 | 0 | 7 | 9.858 | 0.802 | 0.554 | False |
| job_0_n_322_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br5 | vg_mcts_c07 | 134 | 8 | 0 | 2 | 25.172 | 0.705 | 1.500 | False |
| job_0_n_322_id_1_mcts_orig1-s0to100br0-s100to200br4-s200to300br0-s300to400br0 | vg_mcts_c07 | 134 | 8 | 0 | 0 | 24.304 | 0.838 | 0.417 | False |
| job_0_n_322_id_2_mcts_orig2-s0to100br0-s100to200br4-s200to300br0-s300to400br1 | vg_mcts_c07 | 134 | 8 | 0 | 2 | 7.688 | 0.929 | 0.783 | False |
| job_0_n_283_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br2-s300to400br0 | vg_mcts_c08 | 95 | 8 | 0 | 1 | 8.680 | 0.893 | 0.427 | False |
| job_0_n_283_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br3-s300to400br0 | vg_mcts_c08 | 95 | 8 | 0 | 5 | 27.125 | 0.694 | 1.562 | False |
| job_0_n_283_id_2_mcts_orig2-s0to100br1-s100to200br0-s200to300br3-s300to400br3 | vg_mcts_c08 | 95 | 8 | 0 | 6 | 25.978 | 0.649 | 1.335 | False |
| job_0_n_294_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br5 | vg_mcts_c09 | 106 | 8 | 0 | 0 | 11.966 | 0.856 | 0.572 | False |
| job_0_n_294_id_1_mcts_orig1-s0to100br0-s100to200br0-s200to300br1-s300to400br3 | vg_mcts_c09 | 106 | 8 | 0 | 4 | 9.052 | 0.876 | 0.632 | False |
| job_0_n_294_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br1-s300to400br5 | vg_mcts_c09 | 106 | 8 | 0 | 2 | 23.157 | 0.835 | 0.605 | False |
| job_0_n_327_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br2-s300to400br2 | vg_mcts_c10 | 139 | 8 | 0 | 5 | 27.125 | 0.505 | 5.145 | False |
| job_0_n_327_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br3-s300to400br4 | vg_mcts_c10 | 139 | 8 | 0 | 0 | 11.904 | 0.928 | 0.412 | False |
| job_0_n_327_id_2_mcts_orig2-s0to100br1-s100to200br1-s200to300br0-s300to400br4 | vg_mcts_c10 | 139 | 8 | 0 | 0 | 12.741 | 0.771 | 4.114 | False |
| job_0_n_239_id_0_mcts_orig0-s0to100br0-s100to200br2-s200to300br0-s300to400br1 | vg_mcts_c11 | 51 | 8 | 0 | 2 | 24.521 | 0.704 | 0.443 | False |
| job_0_n_239_id_1_mcts_orig1-s0to100br0-s100to200br4-s200to300br0-s300to400br5 | vg_mcts_c11 | 51 | 8 | 0 | 4 | 14.446 | 0.805 | 0.558 | False |
| job_0_n_239_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br3 | vg_mcts_c11 | 51 | 8 | 0 | 2 | 8.153 | 0.825 | 0.549 | False |
| job_0_n_254_id_0_mcts_orig0-s0to100br2-s100to200br0-s200to300br0-s300to400br0 | vg_mcts_c12 | 66 | 8 | 0 | 7 | 15.655 | 0.831 | 0.316 | False |
| job_0_n_254_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br1-s300to400br4 | vg_mcts_c12 | 66 | 8 | 0 | 1 | 9.021 | 0.890 | 0.413 | False |
| job_0_n_254_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br0-s300to400br4 | vg_mcts_c12 | 66 | 8 | 0 | 5 | 11.377 | 0.873 | 0.452 | False |
| job_0_n_255_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c13 | 67 | 8 | 0 | 0 | 7.967 | 0.875 | 0.424 | False |
| job_0_n_255_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br6 | vg_mcts_c13 | 67 | 8 | 0 | 3 | 15.438 | 0.717 | 0.426 | False |
| job_0_n_255_id_2_mcts_orig2-s0to100br0-s100to200br2-s200to300br0-s300to400br3 | vg_mcts_c13 | 67 | 8 | 0 | 0 | 14.198 | 0.820 | 0.454 | False |
| job_0_n_266_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br1-s300to400br1 | vg_mcts_c14 | 78 | 8 | 0 | 3 | 16.058 | 0.881 | 0.555 | False |
| job_0_n_266_id_1_mcts_orig1-s0to100br0-s100to200br1-s200to300br0-s300to400br2 | vg_mcts_c14 | 78 | 8 | 0 | 2 | 23.064 | 0.707 | 0.772 | False |
| job_0_n_266_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br4-s300to400br2 | vg_mcts_c14 | 78 | 8 | 0 | 2 | 20.398 | 0.817 | 0.568 | False |
| job_0_n_291_id_0_mcts_orig0-s0to100br2-s100to200br1-s200to300br3-s300to400br3 | vg_mcts_c15 | 103 | 8 | 0 | 4 | 17.112 | 0.841 | 0.544 | False |
| job_0_n_291_id_1_mcts_orig1-s0to100br2-s100to200br0-s200to300br0-s300to400br1 | vg_mcts_c15 | 103 | 8 | 0 | 6 | 25.792 | 0.709 | 1.682 | False |
| job_0_n_291_id_2_mcts_orig2-s0to100br2-s100to200br0-s200to300br0-s300to400br2 | vg_mcts_c15 | 103 | 8 | 0 | 3 | 17.949 | 0.875 | 0.616 | False |
| job_0_n_272_id_0_mcts_orig0-s0to100br1-s100to200br2-s200to300br0-s300to400br0 | vg_mcts_c16 | 84 | 8 | 0 | 5 | 9.920 | 0.893 | 0.354 | False |
| job_0_n_272_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c16 | 84 | 8 | 0 | 0 | 22.320 | 0.789 | 0.642 | False |
| job_0_n_272_id_2_mcts_orig2-s0to100br2-s100to200br3-s200to300br1-s300to400br3 | vg_mcts_c16 | 84 | 8 | 0 | 7 | 11.997 | 0.861 | 0.407 | False |
| job_0_n_298_id_0_mcts_orig0-s0to100br0-s100to200br1-s200to300br0-s300to400br1 | vg_mcts_c17 | 110 | 8 | 0 | 6 | 21.421 | 0.835 | 0.442 | False |
| job_0_n_298_id_1_mcts_orig1-s0to100br1-s100to200br0-s200to300br3-s300to400br0 | vg_mcts_c17 | 110 | 8 | 0 | 1 | 27.683 | 0.538 | 4.608 | False |
| job_0_n_298_id_2_mcts_orig2-s0to100br0-s100to200br0-s200to300br2-s300to400br1 | vg_mcts_c17 | 110 | 8 | 0 | 1 | 27.714 | 0.531 | 1.698 | False |
| job_0_n_251_id_0_mcts_orig0-s0to100br0-s100to200br0-s200to300br0-s300to400br3 | vg_mcts_c18 | 63 | 8 | 0 | 0 | 9.052 | 0.872 | 0.449 | False |
| job_0_n_251_id_1_mcts_orig1-s0to100br0-s100to200br2-s200to300br3-s300to400br0 | vg_mcts_c18 | 63 | 8 | 0 | 5 | 10.757 | 0.829 | 0.416 | False |
| job_0_n_251_id_2_mcts_orig2-s0to100br0-s100to200br1-s200to300br0-s300to400br0 | vg_mcts_c18 | 63 | 8 | 0 | 4 | 21.917 | 0.579 | 0.996 | False |

#### VEGFA (hard) - 5 model-seeded refinement, repo-internal variant - native (self) sequence  (102 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_single_orig0 | vg_refine_c00 | 66 | 1 | 0 | 0 | 22.475 | 0.736 | 0.140 | False |
| job_0_n_254_id_1_single_orig1 | vg_refine_c00 | 66 | 1 | 0 | 0 | 7.192 | 0.909 | 0.151 | False |
| job_0_n_254_id_2_single_orig2 | vg_refine_c00 | 66 | 1 | 0 | 0 | 21.855 | 0.703 | 0.073 | False |
| job_0_n_254_id_3_single_orig3 | vg_refine_c00 | 66 | 1 | 0 | 0 | 12.121 | 0.834 | 0.067 | False |
| job_0_n_254_id_4_single_orig4 | vg_refine_c00 | 66 | 1 | 0 | 0 | 22.878 | 0.599 | 0.314 | False |
| job_0_n_254_id_5_single_orig5 | vg_refine_c00 | 66 | 1 | 0 | 0 | 7.037 | 0.902 | 0.073 | False |
| job_0_n_255_id_0_single_orig0 | vg_refine_c01 | 67 | 1 | 0 | 0 | 8.401 | 0.893 | 0.078 | False |
| job_0_n_255_id_1_single_orig1 | vg_refine_c01 | 67 | 1 | 0 | 0 | 25.699 | 0.666 | 0.304 | False |
| job_0_n_255_id_2_single_orig2 | vg_refine_c01 | 67 | 1 | 0 | 0 | 23.529 | 0.679 | 0.227 | False |
| job_0_n_255_id_3_single_orig3 | vg_refine_c01 | 67 | 1 | 0 | 0 | 8.711 | 0.867 | 0.107 | False |
| job_0_n_255_id_4_single_orig4 | vg_refine_c01 | 67 | 1 | 0 | 0 | 18.042 | 0.784 | 0.123 | False |
| job_0_n_255_id_5_single_orig5 | vg_refine_c01 | 67 | 1 | 0 | 0 | 17.639 | 0.727 | 0.127 | False |
| job_0_n_266_id_0_single_orig0 | vg_refine_c02 | 78 | 1 | 0 | 0 | 15.004 | 0.688 | 0.170 | False |
| job_0_n_266_id_1_single_orig1 | vg_refine_c02 | 78 | 1 | 0 | 0 | 7.688 | 0.906 | 0.076 | False |
| job_0_n_266_id_2_single_orig2 | vg_refine_c02 | 78 | 1 | 0 | 0 | 7.440 | 0.902 | 0.069 | False |
| job_0_n_266_id_3_single_orig3 | vg_refine_c02 | 78 | 1 | 0 | 0 | 16.678 | 0.744 | 0.183 | False |
| job_0_n_266_id_4_single_orig4 | vg_refine_c02 | 78 | 1 | 0 | 0 | 20.522 | 0.758 | 0.059 | False |
| job_0_n_266_id_5_single_orig5 | vg_refine_c02 | 78 | 1 | 0 | 0 | 16.120 | 0.801 | 0.083 | False |
| job_0_n_291_id_0_single_orig0 | vg_refine_c03 | 103 | 1 | 0 | 0 | 26.660 | 0.753 | 0.364 | False |
| job_0_n_291_id_1_single_orig1 | vg_refine_c03 | 103 | 1 | 0 | 0 | 27.745 | 0.706 | 0.287 | False |
| job_0_n_291_id_2_single_orig2 | vg_refine_c03 | 103 | 1 | 0 | 0 | 28.086 | 0.704 | 0.297 | False |
| job_0_n_291_id_3_single_orig3 | vg_refine_c03 | 103 | 1 | 0 | 0 | 23.591 | 0.700 | 0.213 | False |
| job_0_n_291_id_4_single_orig4 | vg_refine_c03 | 103 | 1 | 0 | 0 | 26.691 | 0.716 | 0.272 | False |
| job_0_n_291_id_5_single_orig5 | vg_refine_c03 | 103 | 1 | 0 | 0 | 26.939 | 0.714 | 0.294 | False |
| job_0_n_272_id_0_single_orig0 | vg_refine_c04 | 84 | 1 | 0 | 0 | 24.583 | 0.608 | 0.244 | False |
| job_0_n_272_id_1_single_orig1 | vg_refine_c04 | 84 | 1 | 0 | 0 | 20.522 | 0.812 | 0.139 | False |
| job_0_n_272_id_2_single_orig2 | vg_refine_c04 | 84 | 1 | 0 | 0 | 24.397 | 0.806 | 0.083 | False |
| job_0_n_272_id_3_single_orig3 | vg_refine_c04 | 84 | 1 | 0 | 0 | 25.234 | 0.753 | 0.644 | False |
| job_0_n_272_id_4_single_orig4 | vg_refine_c04 | 84 | 1 | 0 | 0 | 23.777 | 0.845 | 0.063 | False |
| job_0_n_272_id_5_single_orig5 | vg_refine_c04 | 84 | 1 | 0 | 0 | 18.197 | 0.809 | 0.082 | False |
| job_0_n_298_id_0_single_orig0 | vg_refine_c05 | 110 | 1 | 0 | 0 | 7.874 | 0.927 | 0.068 | False |
| job_0_n_298_id_1_single_orig1 | vg_refine_c05 | 110 | 1 | 0 | 0 | 9.517 | 0.878 | 0.087 | False |
| job_0_n_298_id_2_single_orig2 | vg_refine_c05 | 110 | 1 | 0 | 0 | 17.205 | 0.821 | 0.237 | False |
| job_0_n_298_id_3_single_orig3 | vg_refine_c05 | 110 | 1 | 0 | 0 | 24.800 | 0.806 | 0.176 | False |
| job_0_n_298_id_4_single_orig4 | vg_refine_c05 | 110 | 1 | 0 | 0 | 12.276 | 0.908 | 0.119 | False |
| job_0_n_298_id_5_single_orig5 | vg_refine_c05 | 110 | 1 | 0 | 0 | 26.350 | 0.849 | 0.074 | False |
| job_0_n_251_id_0_single_orig0 | vg_refine_c06 | 63 | 1 | 0 | 0 | 25.141 | 0.670 | 0.183 | False |
| job_0_n_251_id_1_single_orig1 | vg_refine_c06 | 63 | 1 | 0 | 0 | 15.965 | 0.710 | 0.181 | False |
| job_0_n_251_id_2_single_orig2 | vg_refine_c06 | 63 | 1 | 0 | 0 | 14.539 | 0.844 | 0.105 | False |
| job_0_n_251_id_3_single_orig3 | vg_refine_c06 | 63 | 1 | 0 | 0 | 11.098 | 0.779 | 0.279 | False |
| job_0_n_251_id_4_single_orig4 | vg_refine_c06 | 63 | 1 | 0 | 0 | 12.307 | 0.806 | 0.140 | False |
| job_0_n_251_id_5_single_orig5 | vg_refine_c06 | 63 | 1 | 0 | 0 | 12.803 | 0.800 | 0.121 | False |
| job_0_n_322_id_0_single_orig0 | vg_refine_c07 | 134 | 1 | 0 | 0 | 11.935 | 0.852 | 0.156 | False |
| job_0_n_322_id_1_single_orig1 | vg_refine_c07 | 134 | 1 | 0 | 0 | 26.040 | 0.782 | 0.197 | False |
| job_0_n_322_id_2_single_orig2 | vg_refine_c07 | 134 | 1 | 0 | 0 | 27.900 | 0.626 | 0.532 | False |
| job_0_n_322_id_3_single_orig3 | vg_refine_c07 | 134 | 1 | 0 | 0 | 27.838 | 0.642 | 0.415 | False |
| job_0_n_322_id_4_single_orig4 | vg_refine_c07 | 134 | 1 | 0 | 0 | 27.404 | 0.759 | 0.333 | False |
| job_0_n_322_id_5_single_orig5 | vg_refine_c07 | 134 | 1 | 0 | 0 | 8.897 | 0.925 | 0.071 | False |
| job_0_n_283_id_0_single_orig0 | vg_refine_c08 | 95 | 1 | 0 | 0 | 27.559 | 0.744 | 0.234 | False |
| job_0_n_283_id_1_single_orig1 | vg_refine_c08 | 95 | 1 | 0 | 0 | 13.361 | 0.841 | 0.105 | False |
| job_0_n_283_id_2_single_orig2 | vg_refine_c08 | 95 | 1 | 0 | 0 | 26.257 | 0.725 | 0.294 | False |
| job_0_n_283_id_3_single_orig3 | vg_refine_c08 | 95 | 1 | 0 | 0 | 21.142 | 0.841 | 0.101 | False |
| job_0_n_283_id_4_single_orig4 | vg_refine_c08 | 95 | 1 | 0 | 0 | 25.823 | 0.750 | 0.207 | False |
| job_0_n_283_id_5_single_orig5 | vg_refine_c08 | 95 | 1 | 0 | 0 | 27.156 | 0.716 | 0.198 | False |
| job_0_n_294_id_0_single_orig0 | vg_refine_c09 | 106 | 1 | 0 | 0 | 27.280 | 0.736 | 0.412 | False |
| job_0_n_294_id_1_single_orig1 | vg_refine_c09 | 106 | 1 | 0 | 0 | 25.327 | 0.789 | 0.092 | False |
| job_0_n_294_id_2_single_orig2 | vg_refine_c09 | 106 | 1 | 0 | 0 | 16.275 | 0.828 | 0.182 | False |
| job_0_n_294_id_3_single_orig3 | vg_refine_c09 | 106 | 1 | 0 | 0 | 26.536 | 0.707 | 0.212 | False |
| job_0_n_294_id_4_single_orig4 | vg_refine_c09 | 106 | 1 | 0 | 0 | 25.792 | 0.771 | 0.268 | False |
| job_0_n_294_id_5_single_orig5 | vg_refine_c09 | 106 | 1 | 0 | 0 | 27.249 | 0.695 | 0.215 | False |
| job_0_n_327_id_0_single_orig0 | vg_refine_c10 | 139 | 1 | 0 | 0 | 24.304 | 0.892 | 0.074 | False |
| job_0_n_327_id_1_single_orig1 | vg_refine_c10 | 139 | 1 | 0 | 0 | 10.261 | 0.906 | 0.094 | False |
| job_0_n_327_id_2_single_orig2 | vg_refine_c10 | 139 | 1 | 0 | 0 | 10.788 | 0.908 | 0.086 | False |
| job_0_n_327_id_3_single_orig3 | vg_refine_c10 | 139 | 1 | 0 | 0 | 23.498 | 0.736 | 0.916 | False |
| job_0_n_327_id_4_single_orig4 | vg_refine_c10 | 139 | 1 | 0 | 0 | 25.017 | 0.841 | 0.122 | False |
| job_0_n_327_id_5_single_orig5 | vg_refine_c10 | 139 | 1 | 0 | 0 | 18.104 | 0.858 | 0.117 | False |
| job_0_n_239_id_0_single_orig0 | vg_refine_c11 | 51 | 1 | 0 | 0 | 20.770 | 0.653 | 0.269 | False |
| job_0_n_239_id_1_single_orig1 | vg_refine_c11 | 51 | 1 | 0 | 0 | 11.997 | 0.819 | 0.090 | False |
| job_0_n_239_id_2_single_orig2 | vg_refine_c11 | 51 | 1 | 0 | 0 | 20.398 | 0.738 | 0.117 | False |
| job_0_n_239_id_3_single_orig3 | vg_refine_c11 | 51 | 1 | 0 | 0 | 21.359 | 0.692 | 0.330 | False |
| job_0_n_239_id_4_single_orig4 | vg_refine_c11 | 51 | 1 | 0 | 0 | 19.282 | 0.560 | 0.395 | False |
| job_0_n_239_id_5_single_orig5 | vg_refine_c11 | 51 | 1 | 0 | 0 | 10.509 | 0.867 | 0.043 | False |
| job_0_n_254_id_0_single_orig0 | vg_refine_c12 | 66 | 1 | 0 | 0 | 21.421 | 0.599 | 0.236 | False |
| job_0_n_254_id_1_single_orig1 | vg_refine_c12 | 66 | 1 | 0 | 0 | 17.453 | 0.722 | 0.481 | False |
| job_0_n_254_id_2_single_orig2 | vg_refine_c12 | 66 | 1 | 0 | 0 | 13.020 | 0.847 | 0.066 | False |
| job_0_n_254_id_3_single_orig3 | vg_refine_c12 | 66 | 1 | 0 | 0 | 23.064 | 0.739 | 0.086 | False |
| job_0_n_254_id_4_single_orig4 | vg_refine_c12 | 66 | 1 | 0 | 0 | 25.079 | 0.593 | 0.280 | False |
| job_0_n_254_id_5_single_orig5 | vg_refine_c12 | 66 | 1 | 0 | 0 | 22.506 | 0.716 | 0.362 | False |
| job_0_n_255_id_0_single_orig0 | vg_refine_c13 | 67 | 1 | 0 | 0 | 24.397 | 0.738 | 0.227 | False |
| job_0_n_255_id_1_single_orig1 | vg_refine_c13 | 67 | 1 | 0 | 0 | 9.951 | 0.868 | 0.085 | False |
| job_0_n_255_id_2_single_orig2 | vg_refine_c13 | 67 | 1 | 0 | 0 | 7.657 | 0.907 | 0.063 | False |
| job_0_n_255_id_3_single_orig3 | vg_refine_c13 | 67 | 1 | 0 | 0 | 11.811 | 0.833 | 0.084 | False |
| job_0_n_255_id_4_single_orig4 | vg_refine_c13 | 67 | 1 | 0 | 0 | 18.259 | 0.810 | 0.067 | False |
| job_0_n_255_id_5_single_orig5 | vg_refine_c13 | 67 | 1 | 0 | 0 | 8.215 | 0.884 | 0.107 | False |
| job_0_n_266_id_0_single_orig0 | vg_refine_c14 | 78 | 1 | 0 | 0 | 22.754 | 0.841 | 0.083 | False |
| job_0_n_266_id_1_single_orig1 | vg_refine_c14 | 78 | 1 | 0 | 0 | 13.640 | 0.608 | 1.738 | False |
| job_0_n_266_id_2_single_orig2 | vg_refine_c14 | 78 | 1 | 0 | 0 | 9.672 | 0.891 | 0.088 | False |
| job_0_n_266_id_3_single_orig3 | vg_refine_c14 | 78 | 1 | 0 | 0 | 24.397 | 0.737 | 0.137 | False |
| job_0_n_266_id_4_single_orig4 | vg_refine_c14 | 78 | 1 | 0 | 0 | 7.781 | 0.902 | 0.109 | False |
| job_0_n_266_id_5_single_orig5 | vg_refine_c14 | 78 | 1 | 0 | 0 | 17.360 | 0.801 | 0.092 | False |
| job_0_n_291_id_0_single_orig0 | vg_refine_c15 | 103 | 1 | 0 | 0 | 27.280 | 0.682 | 0.913 | False |
| job_0_n_291_id_1_single_orig1 | vg_refine_c15 | 103 | 1 | 0 | 0 | 9.238 | 0.882 | 0.114 | False |
| job_0_n_291_id_2_single_orig2 | vg_refine_c15 | 103 | 1 | 1 | 0 | 6.820 | 0.932 | 0.075 | True |
| job_0_n_291_id_3_single_orig3 | vg_refine_c15 | 103 | 1 | 0 | 0 | 26.722 | 0.686 | 0.231 | False |
| job_0_n_291_id_4_single_orig4 | vg_refine_c15 | 103 | 1 | 0 | 0 | 12.400 | 0.869 | 0.133 | False |
| job_0_n_291_id_5_single_orig5 | vg_refine_c15 | 103 | 1 | 0 | 0 | 20.057 | 0.837 | 0.098 | False |
| job_0_n_272_id_0_single_orig0 | vg_refine_c16 | 84 | 1 | 0 | 0 | 12.183 | 0.595 | 2.988 | False |
| job_0_n_272_id_1_single_orig1 | vg_refine_c16 | 84 | 1 | 0 | 0 | 19.499 | 0.856 | 0.070 | False |
| job_0_n_272_id_2_single_orig2 | vg_refine_c16 | 84 | 1 | 0 | 0 | 7.347 | 0.937 | 0.061 | False |
| job_0_n_272_id_3_single_orig3 | vg_refine_c16 | 84 | 1 | 1 | 0 | 6.758 | 0.925 | 0.108 | True |
| job_0_n_272_id_4_single_orig4 | vg_refine_c16 | 84 | 1 | 0 | 0 | 10.447 | 0.899 | 0.151 | False |
| job_0_n_272_id_5_single_orig5 | vg_refine_c16 | 84 | 1 | 0 | 0 | 20.615 | 0.723 | 0.128 | False |

#### VEGFA (hard) - 5 model-seeded refinement, repo-internal variant - ProteinMPNN redesign  (102 candidates)

| candidate_id | chunk | binder_len | seqs | seqs_passing | shown_seq | ipAE_A | pLDDT | scRMSD_A | success |
|---|---|---|---|---|---|---|---|---|---|
| job_0_n_254_id_0_single_orig0 | vg_refine_c00 | 66 | 8 | 0 | 0 | 8.246 | 0.881 | 0.368 | False |
| job_0_n_254_id_1_single_orig1 | vg_refine_c00 | 66 | 8 | 0 | 3 | 19.344 | 0.723 | 0.996 | False |
| job_0_n_254_id_2_single_orig2 | vg_refine_c00 | 66 | 8 | 0 | 5 | 13.516 | 0.827 | 0.470 | False |
| job_0_n_254_id_3_single_orig3 | vg_refine_c00 | 66 | 8 | 0 | 7 | 8.556 | 0.866 | 0.289 | False |
| job_0_n_254_id_4_single_orig4 | vg_refine_c00 | 66 | 8 | 0 | 1 | 24.831 | 0.436 | 4.727 | False |
| job_0_n_254_id_5_single_orig5 | vg_refine_c00 | 66 | 8 | 0 | 3 | 7.254 | 0.904 | 0.407 | False |
| job_0_n_255_id_0_single_orig0 | vg_refine_c01 | 67 | 8 | 0 | 3 | 13.578 | 0.845 | 0.533 | False |
| job_0_n_255_id_1_single_orig1 | vg_refine_c01 | 67 | 8 | 0 | 6 | 17.763 | 0.746 | 0.537 | False |
| job_0_n_255_id_2_single_orig2 | vg_refine_c01 | 67 | 8 | 0 | 0 | 20.491 | 0.648 | 0.399 | False |
| job_0_n_255_id_3_single_orig3 | vg_refine_c01 | 67 | 8 | 0 | 5 | 6.758 | 0.897 | 0.570 | False |
| job_0_n_255_id_4_single_orig4 | vg_refine_c01 | 67 | 8 | 0 | 6 | 19.654 | 0.765 | 0.479 | False |
| job_0_n_255_id_5_single_orig5 | vg_refine_c01 | 67 | 8 | 0 | 0 | 18.383 | 0.738 | 0.605 | False |
| job_0_n_266_id_0_single_orig0 | vg_refine_c02 | 78 | 8 | 0 | 0 | 18.538 | 0.738 | 0.559 | False |
| job_0_n_266_id_1_single_orig1 | vg_refine_c02 | 78 | 8 | 0 | 7 | 22.010 | 0.793 | 0.676 | False |
| job_0_n_266_id_2_single_orig2 | vg_refine_c02 | 78 | 8 | 6 | 1 | 5.487 | 0.925 | 0.345 | True |
| job_0_n_266_id_3_single_orig3 | vg_refine_c02 | 78 | 8 | 0 | 3 | 9.269 | 0.850 | 1.083 | False |
| job_0_n_266_id_4_single_orig4 | vg_refine_c02 | 78 | 8 | 0 | 7 | 21.204 | 0.819 | 0.419 | False |
| job_0_n_266_id_5_single_orig5 | vg_refine_c02 | 78 | 8 | 0 | 6 | 8.804 | 0.887 | 0.372 | False |
| job_0_n_291_id_0_single_orig0 | vg_refine_c03 | 103 | 8 | 0 | 3 | 25.296 | 0.826 | 0.930 | False |
| job_0_n_291_id_1_single_orig1 | vg_refine_c03 | 103 | 8 | 0 | 7 | 27.559 | 0.583 | 1.736 | False |
| job_0_n_291_id_2_single_orig2 | vg_refine_c03 | 103 | 8 | 0 | 3 | 27.900 | 0.579 | 2.064 | False |
| job_0_n_291_id_3_single_orig3 | vg_refine_c03 | 103 | 8 | 0 | 1 | 11.749 | 0.851 | 0.326 | False |
| job_0_n_291_id_4_single_orig4 | vg_refine_c03 | 103 | 8 | 0 | 1 | 27.032 | 0.686 | 1.513 | False |
| job_0_n_291_id_5_single_orig5 | vg_refine_c03 | 103 | 8 | 0 | 0 | 27.373 | 0.632 | 2.371 | False |
| job_0_n_272_id_0_single_orig0 | vg_refine_c04 | 84 | 8 | 0 | 7 | 17.794 | 0.759 | 0.717 | False |
| job_0_n_272_id_1_single_orig1 | vg_refine_c04 | 84 | 8 | 0 | 6 | 18.724 | 0.836 | 0.442 | False |
| job_0_n_272_id_2_single_orig2 | vg_refine_c04 | 84 | 8 | 0 | 2 | 24.583 | 0.834 | 0.333 | False |
| job_0_n_272_id_3_single_orig3 | vg_refine_c04 | 84 | 8 | 0 | 3 | 23.064 | 0.711 | 0.712 | False |
| job_0_n_272_id_4_single_orig4 | vg_refine_c04 | 84 | 8 | 0 | 0 | 13.671 | 0.916 | 0.303 | False |
| job_0_n_272_id_5_single_orig5 | vg_refine_c04 | 84 | 8 | 0 | 0 | 18.383 | 0.843 | 0.318 | False |
| job_0_n_298_id_0_single_orig0 | vg_refine_c05 | 110 | 8 | 4 | 5 | 6.138 | 0.941 | 0.388 | True |
| job_0_n_298_id_1_single_orig1 | vg_refine_c05 | 110 | 8 | 0 | 3 | 14.818 | 0.871 | 0.721 | False |
| job_0_n_298_id_2_single_orig2 | vg_refine_c05 | 110 | 8 | 0 | 6 | 9.052 | 0.880 | 0.540 | False |
| job_0_n_298_id_3_single_orig3 | vg_refine_c05 | 110 | 8 | 0 | 4 | 10.943 | 0.926 | 0.837 | False |
| job_0_n_298_id_4_single_orig4 | vg_refine_c05 | 110 | 8 | 0 | 3 | 26.195 | 0.760 | 0.691 | False |
| job_0_n_298_id_5_single_orig5 | vg_refine_c05 | 110 | 8 | 0 | 2 | 13.795 | 0.923 | 0.485 | False |
| job_0_n_251_id_0_single_orig0 | vg_refine_c06 | 63 | 8 | 0 | 6 | 23.839 | 0.704 | 0.366 | False |
| job_0_n_251_id_1_single_orig1 | vg_refine_c06 | 63 | 8 | 0 | 5 | 18.879 | 0.680 | 1.086 | False |
| job_0_n_251_id_2_single_orig2 | vg_refine_c06 | 63 | 8 | 0 | 6 | 21.297 | 0.789 | 0.352 | False |
| job_0_n_251_id_3_single_orig3 | vg_refine_c06 | 63 | 8 | 0 | 5 | 11.005 | 0.815 | 0.824 | False |
| job_0_n_251_id_4_single_orig4 | vg_refine_c06 | 63 | 8 | 0 | 3 | 11.501 | 0.818 | 0.332 | False |
| job_0_n_251_id_5_single_orig5 | vg_refine_c06 | 63 | 8 | 1 | 4 | 6.820 | 0.911 | 0.657 | True |
| job_0_n_322_id_0_single_orig0 | vg_refine_c07 | 134 | 8 | 0 | 1 | 14.353 | 0.844 | 0.466 | False |
| job_0_n_322_id_1_single_orig1 | vg_refine_c07 | 134 | 8 | 0 | 3 | 26.195 | 0.846 | 0.540 | False |
| job_0_n_322_id_2_single_orig2 | vg_refine_c07 | 134 | 8 | 0 | 1 | 27.931 | 0.584 | 3.545 | False |
| job_0_n_322_id_3_single_orig3 | vg_refine_c07 | 134 | 8 | 0 | 7 | 26.877 | 0.659 | 0.899 | False |
| job_0_n_322_id_4_single_orig4 | vg_refine_c07 | 134 | 8 | 0 | 1 | 27.280 | 0.732 | 1.659 | False |
| job_0_n_322_id_5_single_orig5 | vg_refine_c07 | 134 | 8 | 0 | 1 | 8.308 | 0.925 | 0.464 | False |
| job_0_n_283_id_0_single_orig0 | vg_refine_c08 | 95 | 8 | 0 | 1 | 27.559 | 0.631 | 1.300 | False |
| job_0_n_283_id_1_single_orig1 | vg_refine_c08 | 95 | 8 | 0 | 0 | 11.377 | 0.856 | 0.402 | False |
| job_0_n_283_id_2_single_orig2 | vg_refine_c08 | 95 | 8 | 0 | 4 | 27.280 | 0.620 | 1.429 | False |
| job_0_n_283_id_3_single_orig3 | vg_refine_c08 | 95 | 8 | 0 | 0 | 20.088 | 0.698 | 0.768 | False |
| job_0_n_283_id_4_single_orig4 | vg_refine_c08 | 95 | 8 | 0 | 0 | 27.218 | 0.729 | 0.715 | False |
| job_0_n_283_id_5_single_orig5 | vg_refine_c08 | 95 | 8 | 0 | 7 | 27.063 | 0.619 | 4.494 | False |
| job_0_n_294_id_0_single_orig0 | vg_refine_c09 | 106 | 8 | 0 | 2 | 27.404 | 0.648 | 1.095 | False |
| job_0_n_294_id_1_single_orig1 | vg_refine_c09 | 106 | 8 | 0 | 6 | 24.428 | 0.790 | 3.321 | False |
| job_0_n_294_id_2_single_orig2 | vg_refine_c09 | 106 | 8 | 0 | 3 | 14.694 | 0.784 | 0.409 | False |
| job_0_n_294_id_3_single_orig3 | vg_refine_c09 | 106 | 8 | 0 | 5 | 27.404 | 0.626 | 1.580 | False |
| job_0_n_294_id_4_single_orig4 | vg_refine_c09 | 106 | 8 | 0 | 0 | 18.600 | 0.828 | 0.821 | False |
| job_0_n_294_id_5_single_orig5 | vg_refine_c09 | 106 | 8 | 0 | 0 | 27.311 | 0.657 | 1.218 | False |
| job_0_n_327_id_0_single_orig0 | vg_refine_c10 | 139 | 8 | 0 | 6 | 27.063 | 0.885 | 0.470 | False |
| job_0_n_327_id_1_single_orig1 | vg_refine_c10 | 139 | 8 | 0 | 6 | 12.214 | 0.720 | 1.116 | False |
| job_0_n_327_id_2_single_orig2 | vg_refine_c10 | 139 | 8 | 0 | 5 | 9.238 | 0.924 | 0.407 | False |
| job_0_n_327_id_3_single_orig3 | vg_refine_c10 | 139 | 8 | 0 | 0 | 24.180 | 0.808 | 1.124 | False |
| job_0_n_327_id_4_single_orig4 | vg_refine_c10 | 139 | 8 | 0 | 3 | 18.290 | 0.875 | 0.355 | False |
| job_0_n_327_id_5_single_orig5 | vg_refine_c10 | 139 | 8 | 0 | 7 | 8.742 | 0.922 | 0.426 | False |
| job_0_n_239_id_0_single_orig0 | vg_refine_c11 | 51 | 8 | 0 | 1 | 19.592 | 0.501 | 1.225 | False |
| job_0_n_239_id_1_single_orig1 | vg_refine_c11 | 51 | 8 | 0 | 0 | 21.235 | 0.669 | 0.523 | False |
| job_0_n_239_id_2_single_orig2 | vg_refine_c11 | 51 | 8 | 0 | 5 | 21.018 | 0.692 | 0.497 | False |
| job_0_n_239_id_3_single_orig3 | vg_refine_c11 | 51 | 8 | 0 | 6 | 12.338 | 0.837 | 0.387 | False |
| job_0_n_239_id_4_single_orig4 | vg_refine_c11 | 51 | 8 | 0 | 0 | 24.614 | 0.421 | 4.151 | False |
| job_0_n_239_id_5_single_orig5 | vg_refine_c11 | 51 | 8 | 4 | 0 | 6.386 | 0.923 | 0.163 | True |
| job_0_n_254_id_0_single_orig0 | vg_refine_c12 | 66 | 8 | 0 | 6 | 7.750 | 0.840 | 0.617 | False |
| job_0_n_254_id_1_single_orig1 | vg_refine_c12 | 66 | 8 | 0 | 3 | 6.448 | 0.878 | 0.521 | False |
| job_0_n_254_id_2_single_orig2 | vg_refine_c12 | 66 | 8 | 0 | 0 | 8.742 | 0.891 | 0.305 | False |
| job_0_n_254_id_3_single_orig3 | vg_refine_c12 | 66 | 8 | 0 | 4 | 14.787 | 0.767 | 0.753 | False |
| job_0_n_254_id_4_single_orig4 | vg_refine_c12 | 66 | 8 | 0 | 6 | 21.204 | 0.606 | 0.911 | False |
| job_0_n_254_id_5_single_orig5 | vg_refine_c12 | 66 | 8 | 0 | 1 | 18.879 | 0.743 | 0.475 | False |
| job_0_n_255_id_0_single_orig0 | vg_refine_c13 | 67 | 8 | 3 | 3 | 6.200 | 0.916 | 0.352 | True |
| job_0_n_255_id_1_single_orig1 | vg_refine_c13 | 67 | 8 | 0 | 7 | 6.944 | 0.880 | 0.457 | False |
| job_0_n_255_id_2_single_orig2 | vg_refine_c13 | 67 | 8 | 0 | 0 | 17.391 | 0.696 | 0.605 | False |
| job_0_n_255_id_3_single_orig3 | vg_refine_c13 | 67 | 8 | 0 | 7 | 8.804 | 0.882 | 0.339 | False |
| job_0_n_255_id_4_single_orig4 | vg_refine_c13 | 67 | 8 | 0 | 2 | 17.825 | 0.843 | 0.312 | False |
| job_0_n_255_id_5_single_orig5 | vg_refine_c13 | 67 | 8 | 0 | 3 | 10.602 | 0.852 | 0.450 | False |
| job_0_n_266_id_0_single_orig0 | vg_refine_c14 | 78 | 8 | 0 | 1 | 15.903 | 0.865 | 0.457 | False |
| job_0_n_266_id_1_single_orig1 | vg_refine_c14 | 78 | 8 | 0 | 4 | 16.306 | 0.709 | 2.299 | False |
| job_0_n_266_id_2_single_orig2 | vg_refine_c14 | 78 | 8 | 0 | 3 | 7.192 | 0.914 | 0.369 | False |
| job_0_n_266_id_3_single_orig3 | vg_refine_c14 | 78 | 8 | 0 | 7 | 22.072 | 0.743 | 1.167 | False |
| job_0_n_266_id_4_single_orig4 | vg_refine_c14 | 78 | 8 | 0 | 1 | 14.818 | 0.826 | 0.608 | False |
| job_0_n_266_id_5_single_orig5 | vg_refine_c14 | 78 | 8 | 0 | 4 | 15.748 | 0.861 | 0.611 | False |
| job_0_n_291_id_0_single_orig0 | vg_refine_c15 | 103 | 8 | 0 | 2 | 27.373 | 0.618 | 2.516 | False |
| job_0_n_291_id_1_single_orig1 | vg_refine_c15 | 103 | 8 | 0 | 7 | 20.925 | 0.838 | 0.463 | False |
| job_0_n_291_id_2_single_orig2 | vg_refine_c15 | 103 | 8 | 0 | 5 | 7.781 | 0.914 | 0.527 | False |
| job_0_n_291_id_3_single_orig3 | vg_refine_c15 | 103 | 8 | 0 | 6 | 27.838 | 0.609 | 2.004 | False |
| job_0_n_291_id_4_single_orig4 | vg_refine_c15 | 103 | 8 | 0 | 5 | 16.678 | 0.846 | 0.606 | False |
| job_0_n_291_id_5_single_orig5 | vg_refine_c15 | 103 | 8 | 0 | 5 | 23.033 | 0.835 | 0.308 | False |
| job_0_n_272_id_0_single_orig0 | vg_refine_c16 | 84 | 8 | 0 | 1 | 20.584 | 0.625 | 1.639 | False |
| job_0_n_272_id_1_single_orig1 | vg_refine_c16 | 84 | 8 | 0 | 5 | 15.810 | 0.891 | 0.357 | False |
| job_0_n_272_id_2_single_orig2 | vg_refine_c16 | 84 | 8 | 1 | 7 | 6.882 | 0.937 | 0.273 | True |
| job_0_n_272_id_3_single_orig3 | vg_refine_c16 | 84 | 8 | 0 | 3 | 8.339 | 0.874 | 0.500 | False |
| job_0_n_272_id_4_single_orig4 | vg_refine_c16 | 84 | 8 | 0 | 5 | 11.005 | 0.886 | 0.835 | False |
| job_0_n_272_id_5_single_orig5 | vg_refine_c16 | 84 | 8 | 0 | 6 | 25.668 | 0.637 | 2.106 | False |


</details>

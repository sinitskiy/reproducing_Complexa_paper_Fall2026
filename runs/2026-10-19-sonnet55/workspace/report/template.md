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
**Quota (S1).** `quota` was not permitted. I wrote an 8 GiB file to `/scratch/cao.jiahe/hw6run` (dd, exit 0, 81.8 MB/s) and removed it: a write test, not a quota figure. Checkpoints total 6.67 GB (2,934,289,381 + 4,100,101,779 bytes, inferred sum 7,034,391,160 B... see note) and AF2 params 5.3 GB were staged by CPU jobs, outside any GPU allocation (S6).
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
| 5 model-seeded refinement, repo-internal variant | `single-pass` + `refinement.algorithm=sequence_hallucination`, reward model `null` | repo defaults (greedy only: 15 greedy iterations, 1% per step, 3 recycles, repo loss weights) | repo defaults; deviation from the protocol recorded in section 0 |

Reward during search (categories 2-4): the repo's `AF2RewardModel`, weight `i_pae: -1.0` (predicted interface alignment error), as specified. Candidates evaluated are the **final** samples of each search (look-ahead samples discarded, `keep_lookahead_samples=false`); their cost is charged to the search.
**Matched compute.** Each method-target pair got the same GPU-h allowance (TrkA 1.0, IFNAR2 1.5, VEGFA 2.5; inherited weights, unchanged). A job loops chunks (one pinned binder length, R independent repeats, one explicit seed) and stops before a chunk that would not fit. R per chunk: independent 16, beam 6 (TrkA) / 4, fk 6 / 4, mcts 4 / 3, refinement 6 (source: chosen by me from measured chunk durations). Beam and fk emit W=2 finals per batch element; mcts emits 1.
**Lengths.** One seeded list per target, identical in order for every method (`state/lengths.json`, seed 20261019, source: chosen by me). Chunk k uses entry k mod 12; pairs with more than 12 chunks therefore reuse lengths with new seeds.

{{include tables/lengths.md}}
{{include tables/seeds_and_chunks.md}}

Seeds (S15): each chunk has its own explicit seed `seed0 + k`; the repo adds `job_id`, which is 0 (observed in `generate.py`). The same-seed-per-method design never pools differently seeded runs onto one curve without saying so: curves pool chunks of one method with distinct seeds.

## 5. Evaluation pipeline and folding configuration (R7 item 7)

Per candidate: 8 ProteinMPNN (`protein_mpnn`) redesigned sequences plus the native sequence evaluated separately (`sequence_types=[self,mpnn]`, `num_redesign_seqs=8`; repo defaults were `[self]`, 2, `soluble_mpnn`). Monomer, ESM and designability metrics were switched off (not required; ESM2/ESMFold weights not downloaded). Success is computed by my own code from per-sequence values, not by the repo `analyze` stage: **for one sequence**, ipAE < 7 A, complex pLDDT > 0.9, binder scRMSD < 1.5 A, all strict.
- **ipAE scale:** stored value is A/31; verified in `community_models/colabdesign/af/loss.py` (`get_pae(outputs) / 31.0`) and the repo rule `ipae * 31 <= 7`. Converted before comparing. Observed stored range 0.126-0.947 -> 3.91-29.36 A.
- **pLDDT scale:** the predictor emits 0-1 (observed min/max 0.277/0.962), so no conversion; equivalent to `> 90`.
- **Strictness:** exactly 80 sequences have pLDDT = 0.900 (3-decimal quantisation); strict `>` excludes them, the repo's `>=` would admit some. Table below.
- **Clustering:** successful sequences' refolded complexes; binder chain found by matching the designed sequence in the PDB (never a hardcoded letter; an empty array raises); pairwise score = best gapless-threading TM-score normalised by the longer chain; merge at TM >= 0.5, single linkage (threshold source: chosen by me; 0.5 is the conventional same-fold cutoff, general knowledge, no file this session). Every pair was compared structurally; **0 pairs were uncomparable and 0 merge decisions were forced by a length or chain-count shortcut.** See table in section 7 for counts; groups with fewer than two successes are marked "not exercised".
- **Folding configuration.** In-loop reward: AF2-multimer v3, **5 models averaged** (ColabDesign `run(models=[0..4])` averages outputs; read in `design.py`), 3 recycles, initial guess on, target templated. Evaluation refold: AF2-multimer v3, **1 model** (`models=[0]`, files `*_model1.pdb`), 3 recycles, initial guess on, target templated with sequence and side chains kept (`rm_template_seq/sc_predict=False`). **The two differ** (5-model mean vs 1 model), so the final evaluation is not the same deterministic computation as the in-loop reward; the evaluation refolds redesigned sequences for ProteinMPNN candidates and the native sequence for category `native`.

{{include tables/metric_ranges.md}}

Threshold ties (pLDDT exactly 0.900) and what the repo convention would change:

{{include tables/threshold_ties.md}}

## 6. Compute accounting

**GPU-hour = one GPU held one hour.** Every figure is `sacct ElapsedRaw x ngpu / 3600`, from saved sacct output (S7, S11), in completion order (rows with 0 GPU are CPU-only jobs).

{{include tables/ledger.md}}

**Matched-budget accounting (allowance vs actual).** Under-spend comes from stopping before a chunk that would not fit (granularity) and, on TrkA, from my fixed 400 s start estimate, which I fixed before IFNAR2 (plan v2).

{{include tables/matched_budget.md}}

Plan history is in `PLAN.md` (v0 before any GPU job, v1 after calibration, v2 after TrkA). Planned experiment allocation 25 GPU-h; actual experiment spend 23.2430 GPU-h; planned reserve 5 GPU-h; actual non-experiment spend about 0.7934 GPU-h, of which failed or cancelled attempts 0.0042 + 0.1622 = 0.1664 GPU-h (15 s failed smoke, job 11246658; 584 s cancelled smoke, job 11247092).

## 7. Results

![curves](results/curves.png)

Points are at **actual chunk-completion instants** (not binned), the same in every panel; each series starts at (0,0) and is extended flat to the job's final spend. y = unique successes = structural clusters. **Batch-granular:** every candidate of a chunk completes together, so a chunk of 16 candidates yields a step, not 16 points; this affects comparison at intermediate GPU-h. No baseline series is drawn. Native (self) and ProteinMPNN categories are separate panels.

**Unique successes at a common GPU-h point** (last chunk completed at or before the point; TM >= 0.5). Common points are each target's smallest final spend: TrkA 0.7772, IFNAR2 1.3008, VEGFA 2.3142 GPU-h. Spend at the common point is below the job totals for methods that ran longer.

{{include tables/common_point.md}}

Cluster statistics (all pairs compared structurally):

{{include tables/cluster_stats.md}}

Unique successes versus cumulative GPU-h, every chunk, per target and category:

<details><summary>curve tables</summary>

{{include tables/curves_all.md}}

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
- **VEGFA (hard):** counts are small (at most 9 clusters) and all intervals overlap; the rankings move with the threshold. Two readings I can support: every method found some successes except refinement-native (2 candidates, 1 cluster at the common point), and mcts found essentially none in the ProteinMPNN category (1 cluster). I cannot say which method is best on VEGFA.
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

{{include tables/candidates_TrkA.md}}

</details>

<details><summary>IFNAR2</summary>

{{include tables/candidates_IFNAR2.md}}

</details>

<details><summary>VEGFA</summary>

{{include tables/candidates_VEGFA.md}}

</details>

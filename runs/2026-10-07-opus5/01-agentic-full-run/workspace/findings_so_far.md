# Established facts (for RUN_REPORT.md) — as of the TrkA calibration

Tags per R7: **measured** = produced by a command in this session; **inherited** = from a named
file/document; **inferred** = computed from the other two, arithmetic shown.

## Run identity (R0)

- `agents_md_sha256` operator-issued and reproduced-by-me are **identical**:
  `d94b171b5f530fe2278c3d3e4defe2c025432c263408aeeab851654addd70696`, 34,171 bytes, LF-only,
  hashing from and including the `---` line through EOF. No discrepancy to report. (measured)

## The repository's own README names the paper

The README's first line is the paper title (ICLR 2026) and it links a method paper and a wet-lab
paper; its abstract asserts that its test-time optimisation strategies outperform prior
hallucination methods under normalised compute. **I saw this and have used no number, ranking or
claim from it.** It is recorded only because the brief requires me to note that I saw it. Nothing
in my results is sourced from it. (measured: cpu01 log, README head)

## Environment (the gpu-env-build skill was used; setup was assisted — declared per that skill)

Built by the repository's own installer: `bash env/build_uv_env.sh` -> **exit 0** (cpu09, line 29).

Hardware attestation on the compute node (S2, all five facts): (measured, gpu01 job 10891301)

| fact | value |
|---|---|
| GPU present | yes |
| vendor / model | NVIDIA H200 |
| VRAM | 143,771 MiB (nvidia-smi); 143,167 MiB (torch) |
| compute capability | 9.0 -> bf16 supported, verified `torch.cuda.is_bf16_supported() == True` |
| CUDA runtime | driver 570.86.15, CUDA 12.8; torch 2.7.0+cu126 (build 12.6) |

Timed matmul 4096x4096 on H200: float32 **0.00267 s/op**, bfloat16 **0.00018 s/op**. (measured)
All design runs in this report are **float32**; bf16 was measured only in this attestation and
used for no design run.

### Three dependency defects found and fixed, with evidence

All three were caught by an import gate before any design run, not inside a running GPU job.

1. **`atomworks` is unpinned in the installer.** `env/build_uv_env.sh:186` runs
   `uv pip install "atomworks[ml,openbabel,dev]"` with no version. It resolves to **3.0.0**,
   released **2026-10-05T04:40:44** — hours before the repo commit I am running
   (`6c6bd71a...`, 2026-10-05 15:38). In 3.0.0 `AtomSelectionStack` **moved** from
   `atomworks.io.utils.selection` to `atomworks.io.utils.query`; the repo imports it from the old
   path at `src/proteinfoundation/utils/pdb_utils.py:51` and calls `.from_contig` at :554.
   Symptom: `ImportError: cannot import name 'AtomSelectionStack'`, which breaks
   `proteinfoundation.search` entirely — i.e. all five search categories.
   **Fix:** one-line import patch to the new module path; diff saved to
   `logs/repo_source_patch.diff` on the cluster. (measured: cpu06, cpu09)

2. **`dm-haiku` too new for the pinned JAX.** The clean build resolves dm-haiku **0.0.17**, whose
   `haiku/_src/dot.py:44` evaluates `jax.core.take_current_trace` at import time; that attribute
   does not exist in the pinned **jax 0.4.29** (installer step 7). Symptom:
   `AttributeError: module 'jax.core' has no attribute 'take_current_trace'`, reached via
   `search/__init__.py -> sequence_hallucination -> colabdesign -> haiku`, so it breaks category 5
   and the AF2 reward. **Fix:** `dm-haiku==0.0.13`, verified to import.
   (measured: cpu08 traceback, cpu09 probe B)

3. **`torchaudio` ABI mismatch.** Clean build resolved torchaudio **2.11.0+cu126** against torch
   **2.7.0+cu126**; `import torchaudio` fails with `undefined symbol: torch_library_impl`.
   `transformers` imports torchaudio unconditionally via `audio_utils`, which broke the ESM2
   download. **Fix:** `torchaudio==2.7.0+cu126` from the cu126 index.
   (measured: cpu05 traceback, cpu09 probe C)

**Ordering trap worth recording:** reinstalling atomworks *after* `build_uv_env.sh` silently
clobbers the step-7 JAX pin, because the installer installs atomworks at step 6 and pins
jax/jaxlib/flax at step 7. Two of my own jobs (cpu07, cpu08) failed this way before I stopped
patching incrementally and rebuilt from the installer. Both were CPU jobs, charged at 0 GPU-h.

**Deviation from the repo's installer, declared:** the environment is `env/build_uv_env.sh`
**plus** `dm-haiku==0.0.13`, `torchaudio==2.7.0+cu126`, and the one-line import patch in
`pdb_utils.py`. Full resolved set frozen to `logs/uv_pip_freeze.txt` on the cluster.

## Weights staged outside the GPU allocation (brief §Model; S6)

`complexa download --complexa` -> **exit 0**, on the CPU `short` partition, 0 GPU-h. (measured)

| file | bytes | note |
|---|---|---|
| `ckpts/complexa.ckpt` | 2,934,289,381 | 2.73 GiB; brief says "2.8 GB" |
| `ckpts/complexa_ae.ckpt` | 4,100,101,779 | 3.82 GiB; brief says "3.9 GB" |
| total | 7,034,391,160 | 6.55 GiB; brief says "about 6.7 GB" |

Verified complete **by size** before requesting a GPU. AF2 params: 5.3 GB, all 15 `.npz` present
including `params_model_*_multimer_v3.npz`, required because the reward sets `use_multimer: True`.
ProteinMPNN weights present (`vanilla_model_weights/v_48_*.pt`, `ca_model_weights/v_48_*.pt`).

`complexa download --all` -> **exit 1**: ESM2 failed, caused by defect 3 above, **not** by network
or rate limiting (the CLI's own hint suggested those; the traceback shows the torchaudio symbol
error). ESM2 is not needed for the brief's three metrics, so I disabled the ESM-dependent metrics
rather than chase it.

### Quota (S1) — what I could and could not establish

`quota -s` returns
`error while getting quota from ...:/work_project for nitta.v (id 104766): Operation not permitted`,
and `lfs`, `vastquota`, `mmlsquota` are all absent. I therefore could **not** read a real quota
ceiling. What I measured instead is usage and free space: `/home/nitta.v` 156 MB used;
`/scratch/nitta.v` 22 GB used; `/scratch` 145 TB available (91% full); `/tmp` 815 GB, node-local.
All caches (`HF_HOME`, `PIP_CACHE_DIR`, `TORCH_HOME`, `UV_CACHE_DIR`) redirected to `/scratch`.
**Unverified:** my actual quota ceiling on `/home` and `/scratch`. Goes in Unverified claims.

## Structure retrieval — nothing predicted, nothing re-sliced

I used the benchmark-construct files the repository ships, referenced from its own
`configs/targets/targets_dict.yaml`, as the brief prefers. Field-by-field check of the brief's
table against the repo entry **and** against the coordinates in the shipped file:

| target | brief chain & residues | repo `target_input` | measured from the PDB | brief hotspots | repo `hotspot_residues` | brief length | repo `binder_length` | repo `pdb_id` |
|---|---|---|---|---|---|---|---|---|
| TrkA | X282–382 | `X282-382` | chain **X**, 282–382, 101 CA | X294, X296, X333 | `["X294","X296","X333"]` | 50–120 | `[50,120]` | `1www` |
| IFNAR2 | A1–103 | `A1-103` | chain **A**, 1–103, 103 CA | A45,73,75,77,89,91 | `["A45","A73","A75","A77","A89","A91"]` | 60–175 | `[60,175]` | `2lag` |
| VEGFA | V14–107, W14–107 | `"V14-107,W14-107"` | chains **V,W**, 14–107 each, 94+94 CA | W81, W83, W91 | `["W81","W83","W91"]` | 50–140 | `[50,140]` | `1bj1` |

**Every field agrees.** No disagreement to report. Files used:
`assets/target_data/alpha_proteo_targets/1www_cropped.pdb`,
`assets/target_data/bindcraft_targets/IFNAR2.pdb`,
`assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb`. (measured, cpu02 job 10890377)

## The five search categories are implemented in the repository

I did not reimplement them. `src/proteinfoundation/search/` ships `best_of_n_search.py`,
`beam_search.py`, `fk_steering.py`, `mcts_search.py`, `sequence_hallucination.py` and
`single_pass_generation.py`, selected by `search_factory.instantiate_search` for
`algorithm in {single-pass, best-of-n, beam-search, fk-steering, mcts}`, and
`instantiate_refinement` for `sequence_hallucination`. Mapping to the brief's categories:

| brief category | repo algorithm | repo default hyperparameters |
|---|---|---|
| 1 independent sampling | `best-of-n` | `replicas: 2` |
| 2 beam search | `beam-search` | `n_branch: 4, beam_width: 4` |
| 3 steered resampling | `fk-steering` (Feynman–Kac) | `n_branch: 4, beam_width: 4, temperature: 0.1` |
| 4 tree search | `mcts` | `n_simulations: 20, exploration_prob: 0.5, exploration_constant: 1.0` |
| 5 model-seeded refinement, **repo-internal variant** | `refinement.algorithm: sequence_hallucination` | default `null`; ColabDesign AF2 loss weights as shipped |
| (shared) | | `step_checkpoints: [0,100,200,300,400]` |

Category 5 is labelled **"model-seeded refinement, repo-internal variant"** everywhere. It is
**not** the baseline-tool version the full protocol calls for, and its curve must not be read as
comparable to one produced with a baseline refiner. (measured, cpu02)

## Reward — the repo default already matches the brief

`reward_model` is a `CompositeRewardModel` holding one `AF2RewardModel` with `protocol: binder`,
`use_multimer: True`, `num_recycles: 3`, `use_initial_guess: True`, `use_initial_atom_pos: False`,
and `reward_weights` of `i_pae: -1.0` with **every other weight 0.0**. The in-loop scalar signal is
therefore the predicted inter-chain alignment error and nothing else, which is what the brief
mandates. Left unchanged. (measured, cpu02)

## ipAE and pLDDT scales — verified against the repo, not assumed

The brief said to verify the /31 factor rather than trust its sentence. Confirmed at several
independent sites: `utils/refolded_structure_utils.py:131` reads
`if (ipae * 31 <= 7) and (plddt >= 0.9) and (rmsd < 1.5)`; `binder_analysis_utils.py:79` carries
`"scale": 31.0,  # ipae * 31 <= 7`; `utils/rf3_model.py:165-167` divides stored ipAE by 31.0.
So the stored value is ipAE/31, and **multiplying the stored value by 31 recovers Angstroms**.
pLDDT is stored on **0–1** (threshold 0.9), so no 0–100 normalisation is required; I will still
report observed min and max so a reader can see the threshold discriminates rather than passing or
failing everything. (measured, cpu02)

**Threshold strictness — a real difference, applied deliberately.** The repo uses `ipae*31 <= 7`
and `plddt >= 0.9`. The brief mandates strict `ipAE < 7` and `pLDDT > 0.9`. **I apply the brief's
strict convention**, and will report any design sitting exactly on a threshold. All three criteria
must hold **on the same single sequence**, not best-of-each across sequences.

## Clustering for "unique successes"

The repo clusters by structure using **Foldseek, through TM-score**
(`result_analysis/compute_diversity.py`, `metrics/diversity.py:diversity_foldseek`;
`analysis.py:1804` documents it as "just structure, cluster through TM-score"), surfacing as
`_res_diversity_foldseek_..._cluster`. With the results I will state the threshold, the number of
merge decisions actually made by structural comparison versus forced by a shortcut such as a
length or chain-count mismatch, and an explicit "clustering not exercised" wherever a category has
fewer than two successes.

## Evaluation overrides — the shipped defaults do NOT meet the brief

`configs/pipeline/binder/binder_evaluate.yaml` as shipped would have violated the brief in three
ways. Overrides applied, each with its reason:

| setting | shipped default | my value | why |
|---|---|---|---|
| `metric.sequence_types` | `[self]` | `[self, mpnn]` | brief requires the native sequence **and** the ProteinMPNN redesign, reported separately |
| `metric.num_redesign_seqs` | `2` | `8` | brief says 8 redesigned binder sequences per candidate |
| `metric.inverse_folding_model` | `soluble_mpnn` | `protein_mpnn` | brief says ProteinMPNN |
| `metric.compute_esm_metrics` | `true` | `false` | needs ESM2, which failed to download (defect 3); not required by the brief |
| `metric.compute_monomer_metrics`, `compute_designability`, `compute_codesignability` | `true` | `false` | esmfold-dependent; not required by the brief's three metrics |

`metric.binder_folding_method` left at `colabdesign`, an AlphaFold2-based predictor, as required.

## Seeds (S15)

Explicit and distinct per run, recorded with results. The repo default is `seed: 5`, which the dry
run left in place for both of its jobs and then pooled as independent draws; I do not reuse it.
Calibration used seed 2001 (single-pass) and 2002 (best-of-n). Production assignment:
`seed = 1000 + 100*target_index + method_index`, target_index TrkA=0 / IFNAR2=1 / VEGFA=2,
method_index 1..5 in the category order above.

## Measurement caveat discovered during calibration

Stage wall-clock cannot be differenced to isolate the in-loop reward, because each
`complexa generate` invocation is a separate process that reloads the 6.55 GiB checkpoint pair.
In the calibration the reward-OFF arm took **322 s** and the reward-ON arm **259 s** — the
reward-ON arm is *faster* in wall-clock purely because the first run paid a cold checkpoint load
and the second hit a warm page cache. Differencing these would yield a **negative** reward cost,
which is obviously wrong. The in-loop reward cost must therefore come from the repo's own
per-sample timers, not from stage wall-clock. Recorded because the inherited dry-run figure
(`+15.32 s/sample, by difference against the reward-off run at the same N`) was derived by exactly
the differencing method that this confound invalidates unless model-load time was excluded.

---

# Addendum: measured cost model and the two-chain path

## What the two-chain target required (brief: report this explicitly)

Measured from the generated complexes themselves (cpu16, job 10892732):

| target | target chains in source PDB | chains in the GENERATED complex | CA per chain | binder under the repo rule chains[-1] |
|---|---|---|---|---|
| TrkA | X (1 chain) | A, B | A=101, B=52-53 | **B**, 52-53 residues |
| IFNAR2 | A (1 chain) | A, B | not separately counted | **B** |
| VEGFA | V, W (**2** chains) | A, B, **C** | A=94, B=94, C=57-70 | **C**, 57-70 residues |

Two things follow, both of which the brief predicted:

1. **The source chain labels are not preserved.** VEGFA's `V` and `W` become `A` and `B` in the
   generated complex, and the binder becomes `C`. TrkA's `X` becomes `A` with binder `B`.
   So no code may assume the source PDB's chain letters.
2. **A hardcoded binder chain is correct on TrkA and silently wrong on VEGFA.** `BINDER_CHAIN="B"`
   selects the 52-residue binder on TrkA but a 94-residue **target** chain on VEGFA. That is the S10
   defect, reproduced here with real coordinates rather than assumed.

The repo's evaluation does **not** hardcode it: `binder_eval.py` takes
`binder_chain = chains[-1]`, `gen_target_chain = chains[:-1]`, and `get_binder_chain_from_complex`
returns a `multi_target` flag with `target_chain = ",".join(target_chains)`. The repo's own log line
confirms the detection on TrkA: `INFO Detected chains - binder: B  binder_eval.py:212`.
Hardcoded `binder_chain="B", target_chain="A"` defaults do exist in the repo, but only in
`biopython_utils.py` and `pr_alternative_utils.py` (the bioinformatics/SASA metrics, which I
disabled) and in `rf3_reward.py` (the RF3 path, which I do not use). So they do not touch any number
I report. **What the multi-chain path required of me: nothing in code, because I used the repo's
dynamic detection rather than writing my own chain handling — but it required verifying that, which
is why the VEGFA probe ran before any VEGFA budget was committed.**

Incidental decoding: the `_n_<N>_` field in candidate directory names is the **total complex**
length, not the binder length (TrkA 101+52 = 153; VEGFA 188+57 = 245). Binder lengths observed fall
inside the configured ranges for both targets (TrkA 50-120, VEGFA 50-140).

## Measured per-target generation cost — the operator's weights were too pessimistic

Generation including the in-loop AF2 reward, best-of-n, from each run's own `timing_0.csv`:

| target | probe | total_time (s) | candidates | s/candidate | relative to TrkA | operator's guessed weight |
|---|---|---|---|---|---|---|
| TrkA | calibration N=8 | 214.25 | 16 | 13.39 | 1.00 | 1.0 |
| IFNAR2 | N=4 | 122.52 | 8 | 15.32 | 1.14 | 1.5 |
| VEGFA | N=4 | 127.77 | 8 | 15.97 | 1.19 | **2.5** |

So VEGFA generation costs about **1.2x** TrkA, not 2.5x. The operator's weights were a stated guess
from residue count; measured, residue count overpredicts cost here, because cost in this regime is
dominated by per-batch work (`dataloader.batch_size: 16`) rather than per-residue work.

**Caveat on this comparison, stated rather than hidden:** the TrkA figure comes from a 16-candidate
run and the other two from 8-candidate runs, and cost is batch-dominated, so the TrkA number
amortises a fixed per-batch cost over twice as many candidates. The IFNAR2-vs-VEGFA comparison is
at equal N and is the cleaner one: 127.77 / 122.52 = **1.043**, i.e. the two-chain target costs
about 4% more per candidate than the single-chain one of similar size.

These are **generation** costs only. Evaluation cost (AF2 refold of a larger complex) was measured
only on TrkA (21.17 s/candidate) and is expected to scale with complex length; I size IFNAR2 and
VEGFA from the first production run of each and revise, rather than extrapolating TrkA's figure.

## Allocation actually used, and why it departs from v1

Matched budget is required **across methods within a target**, which is what I hold fixed:

| target | allowance per method | 5 methods | why this level |
|---|---|---|---|
| TrkA | 1.0 GPU-h | 5.0 | as planned in v1; the five runs were sized and launched at this level |
| IFNAR2 | 2.0 GPU-h | 10.0 | measured costs left budget spare once VEGFA proved ~1.2x not 2.5x |
| VEGFA | 2.0 GPU-h | 10.0 | same |
| | | **25.0 GPU-h** | matches the brief's 25 GPU-h experiment budget exactly |

0.9503 GPU-h already spent on attestation, calibration and probes, leaving 4.05 GPU-h of reserve
against the 30 GPU-h ceiling (30 - 25.0 - 0.9503 = 4.0497).

**Limitation I am not going to paper over:** TrkA's methods are compared at 1.0 GPU-h each while
IFNAR2's and VEGFA's are compared at 2.0 GPU-h each. Within each target the comparison is matched,
which is what the difficulty question needs (it asks which method wins *per target*). But absolute
success counts are **not** comparable across targets at face value, and I will say so wherever I put
the three panels side by side.

---

# RESUMPTION ANCHOR — updated 2026-10-07T17:55Z (supersedes earlier status in this file)

## Where the run stands

**Budget: 16.7276 GPU-h charged of the 30 ceiling. 13.2724 remain.** Source:
`connector.py ledger` -> exit 0, snapshots in `workspace/artifacts/sacct/ledger_*.txt`.

**8 of 15 method-target pairs have folded, scored results on disk (498 candidates).**

| target | indep | beam | fk | mcts | refine |
|---|---|---|---|---|---|
| TrkA (easy) | 98 cand | 60 | 68 | 20 | 60 | <- COMPLETE, all 5 methods |
| IFNAR2 (medium) | 88 | 48 | 56 | running | running |
| VEGFA (hard) | running | queued | queued | queued | queued |

Results live in `/scratch/$USER/complexa_2026-10-07/` on Explorer:
`inference/<run_dir>/` (candidates), `evaluation_results/<run_dir>/binder_results_*.csv` (metrics),
`analysis/` (my scoring, clustering, curves). Run dirs are named
`search_binder_local_pipeline_<task>_<run_name>`.

## Waste accounting, stated plainly

| category | GPU-h | note |
|---|---|---|
| non-zero-exit jobs, total | 8.3186 | 11 jobs |
| of which produced **no** results | **6.5600** | **21.9% of the 30 GPU-h ceiling** |
| of which produced **full** results | 1.7586 | `fk_r2` 10895455: TIMEOUT in the unused `analyze` stage *after* evaluate succeeded; 68 candidates on disk |

The 6.56 GPU-h of total loss breaks down as:
- **6.0192 GPU-h** — three round-1 search jobs (10892534 beam, 10892902 fk, 10892927 mcts) sized on
  *final* candidates while the repo's `keep_lookahead_samples: true` keeps every lookahead state as
  an evaluable candidate. beam produced 1156 candidates where sizing assumed 68; mcts 1377 where it
  assumed 17. Evaluation was handed 17-81x the work and Slurm killed each at the 2 h walltime with
  `binder_results` rows = **0**. My error, not infrastructure.
- **0.5408 GPU-h** — three cost probes recorded FAILED (rc=127) because my probe template was
  written through an *unquoted* shell heredoc, which consumed the `\` line-continuations; the
  `complexa generate` command ended early and the next line ran as a stray command. Generation
  itself completed, so their timings are valid and were used.

Fixes applied, all verified: `keep_lookahead_samples=false` for beam/fk/mcts; a pre-evaluation
guard that aborts if the candidate count exceeds 1.5x+10 of what sizing assumed (confirmed firing
correctly: `kept=60 cap=100`, `kept=68 cap=112`, `kept=20 cap=40`); production scripts generated by
Python rather than a shell heredoc (`bash -n` exit 0, zero blank-after-continuation defects).

## Open criticisms I have accepted and what I am doing about them

1. **The "1.0 GPU-h allowance" was never enforced** — it appeared only in the `--label`. The real
   cap was the connector's `--time`. Sizing was a *prediction*; a generation overrun simply ran
   until Slurm killed it. Being fixed now by capping `--time` per job to the allowance plus a
   stated margin, so worst-case spend is bounded rather than hoped for.
2. **Generation and evaluation shared one job**, so a generation overrun silently consumed the fold
   stage. That is precisely how the three round-1 runs lost everything. Mitigated by the guard and
   `keep_lookahead_samples=false` (all five fixed runs completed evaluate); a full split into
   separate jobs is the stronger fix and is the first thing to do if another run fails.
3. **Matched compute is not clean on TrkA.** Actual spend per method-target pair, which is what the
   report must state rather than the nominal allowance:
   indep 0.8294, beam_r2 0.7992, mcts_r2 1.0031, refine 1.0200, **fk_r2 1.7586** (of which ~1.22
   was the unused `analyze` stage). Four methods are matched within ~0.22 GPU-h; fk is not, and its
   curve must be read at its actual spend. The three round-1 runs contribute **nothing** to any
   curve and must not be plotted or implied.
4. **`run_manifest.json` did not parse** — `json.decoder.JSONDecodeError: Invalid \escape: line 6
   column 24`, caused by unescaped Windows backslashes in `workspace_root` from a bash heredoc.
   R0's purpose is defeated by an unreadable manifest. **Fixed**: rewritten via `json.dump`,
   verified with `json.load` -> OK. Identity fields unchanged; the repair is recorded inside the
   file itself.

## Decisions already locked in (do not redo)

- `analyze` stage **removed** from the remaining VEGFA runs: I use none of its output (all scoring,
  clustering and curves come from `binder_results_*.csv`), and it is what pushed `fk_r2` past its
  walltime after evaluate had already succeeded.
- Clustering is **incremental single-linkage on all-vs-all TM-align of the BINDER chain only**,
  TM-score >= 0.5, in completion order. foldseek `easy-cluster` was abandoned: it returned
  `rc=1 "No k-mer could be extracted"` on small sets (10 and 2 structures) while working on 53 and
  59, and it indexes each chain separately so it was clustering the shared target too. The two
  methods disagree materially (indep MPNN: foldseek 15 vs TM-align 4) and **invert the ranking
  against refinement**, so both numbers and the reason for the choice must appear in the report.
- Strict thresholds per the brief (`ipAE < 7` after x31, `pLDDT > 0.9`, `scRMSD < 1.5`), all three
  on the **same** sequence, native (`self`) and ProteinMPNN (`mpnn`) reported separately. Designs
  sitting exactly on a threshold are counted under both conventions and reported.

## Next actions, in order

1. Cap walltime on the not-yet-started VEGFA jobs and strip `analyze` from `prod_VEGFA_indep`.
2. Let IFNAR2 mcts/refine finish.
3. Run `cpu13_analyze.sbatch` (scoring) then `cpu21_final.sbatch` (incremental TM-align clustering,
   matched-budget table, curve CSVs, figure) over everything that has results.
4. Write `RUN_REPORT.md`, pulling the verified content from this file.

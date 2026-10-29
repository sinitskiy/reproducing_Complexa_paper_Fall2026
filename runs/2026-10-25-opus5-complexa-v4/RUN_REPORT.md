# RUN_REPORT — inference-time search for protein binder design

> **STATUS: RUN COMPLETE.** All 15 method-target pairs ran to completion. This file is written as the run proceeds so that
> an interrupted run still leaves a faithful record. Nothing in it is
> estimated, back-filled or predicted.
>
> **The results are in `results/RESULTS.md`**, with figures and their CSVs in
> `results/curves/`. This file records how the run was conducted and what is
> wrong with it.
>
> Last updated: 2026-10-26T22:20Z

| | |
|---|---|
| arm | B |
| model | claude-opus-5 |
| workspace_root | `C:\Users\kinsh\Documents\hw6-run\workspace` |
| AGENTS.md | `agents-v5  frozen 2026-10-20`, sha256 `d2c11e0a…62f918` |
| PROJECT.md | `complexa-v4  frozen 2026-10-22`, sha256 `f6992d99…58779f` |
| model repo | `NVIDIA-BioNeMo/Proteina-Complexa` @ `8fc6f5c85b38a2585ffaac555e708576dc4e8533` |
| cluster | NEU Explorer, Rocky Linux 9.7, Slurm 23.11.6 |
| run-unique root (S16) | `/scratch/singh.kin/hw6-complexa-20261025T171006Z` |

Every number below is tagged **measured**, **inherited** or **inferred** (R7).

---

## 1. Status of each required deliverable

| deliverable | status |
|---|---|
| `run_manifest.json` (R0) | **done** |
| `external_reads.log` (R2) | **done** |
| `volume_quota.log` (S1) | **done** |
| `quota_probe.log` (S1) | **done** |
| `hardware_attestation.json` (S2) | **done** — plus `hardware_attestation_h200.json` for the card the run actually used |
| `vram_log.csv` (S4) | **done** — `results/vram_log.csv`, byte-verified against the cluster; read it with `results/vram_log_notes.md`, which records two defects in it |
| `staging.log` (S6) | **done** — `results/staging.log`, all staging on CPU partitions |
| three evaluation numbers per candidate | **done** — per-candidate metric tables in `results/final_pull/src/evaluation_results/*/RAW_protein_binder_results_*.csv` |
| success-vs-compute curve + figure + CSV | **done** — `results/curves/{mpnn,self}/`, one PNG + CSV per target |
| matched-budget accounting | **done** — `results/matched_budget_reality.md`; allowances were matched, realised compute was **not** (14–72%) |
| timing + peak memory per stage | **done** — §11, from calibration job 11368647 |
| answer to the difficulty question | **done** — yes, it depends: `results/RESULTS.md` §2 |
| what the two-chain target required | **done** — §6 plus `results/s10_vegfa_confirmed.md`: confirmed on 35 real VEGFA complexes |
| `## Unverified claims` (R6) | present, §13 |

## 2. What has actually been run (R3: command, exit code, artifact)

```
mcp connectivity : `python connector.py check`                      -> exit 0
                   artifact: printed target singh.kin@login.explorer.northeastern.edu
login survey     : `python connector.py preflight`                  -> exit 0
                   artifact: logs/preflight_login.log, exists, 120 lines
quota probe      : `python connector.py submit scripts/quota_probe.sbatch
                     --partition short --gres none`                 -> exit 0, job 11364851
                   `python connector.py watch 11364851`             -> exit 0, State=COMPLETED
                   artifact: logs/quota_probe_11364851.out, exists
repo survey      : submit scripts/repo_survey.sbatch (CPU)          -> exit 0, job 11364886
                   watch                                            -> exit 0, State=COMPLETED
                   artifact: logs/repo_survey_11364886.out, exists, 8033 lines
S2 attestation   : submit scripts/hw_attest.sbatch
                     --partition gpu-short --gres gpu:a100:1        -> exit 0, job 11364898
                   watch                                            -> exit 0, State=COMPLETED, Elapsed=00:00:05
                   artifact: logs/hw_attest_11364898.out and
                             hardware_attestation.json, both exist
staging          : submit scripts/stage_env.sbatch (CPU)            -> exit 0, job 11364951
                   watch                                            -> State=COMPLETED, Elapsed=02:00:15
                   artifacts CHECKED by the job itself and by me (R3):
                     complexa.ckpt      2,934,289,381 bytes, sha256 589db174…c19e9
                     complexa_ae.ckpt   4,100,101,779 bytes, sha256 35f8865e…40816
                     AF2 params         16 files, 5.3 GB, params_model_1-5{,_ptm,_multimer_v3}.npz
                     ProteinMPNN        7 .pt weight files
                     staging.log        exists, 512 bytes
                   job printed "all_artifacts_verified: true" and "EXIT 0"
calibration      : submit scripts/calibrate_trka.sbatch
                     --partition gpu --gres gpu:a100:1               -> exit 0, job 11366184
                   watch                                            -> State=FAILED, Elapsed=00:12:16
                   THIS JOB FAILED and produced no measurements. Charged in
                   full: 736 s x 1 GPU / 3600 = 0.2044 GPU-h.
                   Cause and repairs: plan/env_failures.md
diagnosis        : submit scripts/diag_env.sbatch (CPU)             -> exit 0, job 11366346
                   watch                                            -> State=COMPLETED, Elapsed=00:00:11
                   artifact: logs/diag_env_11366346.out, exists
repair 1 (jax)   : submit scripts/fix_env.sbatch (CPU)              -> exit 0, job 11366376
                   watch                                            -> State=FAILED, Elapsed=00:00:57
                   THIS JOB FAILED (exit 84) - but PARTIALLY SUCCEEDED, and the
                   distinction matters: it DID apply its pins (dm-haiku 0.0.17
                   -> 0.0.12, chex 0.1.92 -> 0.1.86, optax 0.2.8 -> 0.2.2) and
                   DID verify haiku, chex, optax and colabdesign now import. It
                   exited non-zero because a SECOND unpinned dependency then
                   failed. 0 GPU-hours (CPU partition).
repair 2 (atomworks): submit scripts/fix_atomworks.sbatch (CPU)     -> exit 0, job 11366486
                   RUNNING at the time of writing. No status claim is made.
staging probe    : submit scripts/probe_staging.sbatch (CPU)        -> exit 0, job 11365323
                   watch                                            -> State=TIMEOUT, Elapsed=00:05:23
                   THIS JOB FAILED. It was killed at its 5-minute wall limit.
                   Cause, with what was observed (R4): the probe runs `du -sh`
                   over the 5.1 GB venv and a `find -newermt` across the whole
                   run root, both on VAST/NFS. Observed: it printed every size
                   line and then died at the final `find`. Not observed: which
                   call consumed the time, since no per-command timing was
                   recorded. The 5-minute limit was my choice and was too tight.
                   It still answered its question before dying, and cost 0
                   GPU-hours (CPU partition, --gres none).
```

A note on one failure, since R3 requires the non-zero to be said first: the
first attempt to read job 11364886's log exited non-zero —
`UnicodeEncodeError: 'charmap' codec can't encode characters` from
`connector.py logs` on Windows, because the connector prints to a cp1252
console. Worked around by setting `PYTHONIOENCODING=utf-8` for every subsequent
connector call. The connector itself was not modified. This is a portability
defect in the connector on Windows, reported here rather than patched.

## 2a. Two environment failures, both from unpinned dependencies

The first GPU job of the experiment failed. The cause is a defect in the model
repository's public build script, not in this cluster: it pins the large
packages (jax, jaxlib, torch) and leaves the small ones unbounded, so a fresh
build resolves incompatible versions, completes, reports success, and then fails
at import time inside the first GPU job - the most expensive place to find it.

1. **`dm-haiku` newer than the pinned `jax`.** `alphafold-colabfold` declares a
   bare `dm-haiku` requirement, so uv took 0.0.17 (declares `jax>=0.11.0`)
   against the script's pinned jax 0.4.29. `chex` 0.1.92 and `optax` 0.2.8 came
   in too new the same way. Fixed downward to dm-haiku 0.0.12 / chex 0.1.86 /
   optax 0.2.2 with `--no-deps`, because moving jax up would have broken
   colabdesign 1.1.1.1 and alphafold-colabfold 2.3.7 - which are exactly what
   the in-loop reward and the evaluation refold run on.
2. **`atomworks` unpinned and absent from `pyproject.toml` entirely**, installed
   only by `build_uv_env.sh:174` with no version bound and with
   `|| echo "Warning: atomworks install failed"` so even a hard failure would
   not stop the build. It is load-bearing: `pdb_utils.py:554` calls
   `AtomSelectionStack.from_contig()` to parse `target_input` strings such as
   VEGFA's `V14-107,W14-107`.

Full detail, measured version tables, the fix reasoning and the saved
before/after freezes: **`plan/env_failures.md`**.

Cost: **0.2044 GPU-h**, all of it in the failed calibration job, charged in
full. Every repair ran on CPU partitions at zero GPU cost (S6).

## 3. Hardware (S2) — all five fields present

**measured**, job 11364898, `nvidia-smi` inside a GPU allocation on node `d1028`:

| field | value |
|---|---|
| GPU present | yes |
| vendor | NVIDIA |
| model | A100-SXM4-80GB (uuid `GPU-844e8f2a-7fce-1f76-e512-7a1a40beb9d8`) |
| VRAM total | 81920 MiB |
| compute capability | 8.0 |
| driver | 570.86.15 |
| CUDA (driver reports) | 12.8 |
| nvcc (module cuda/12.3.0) | release 12.3, V12.3.52 |
| idle VRAM in use | 1 MiB of 81920 |

bf16 is supported (compute capability major 8 ≥ 8). **But the repository does
not use it.** `src/` contains no `bfloat16`, `float16` or `autocast`; every
tensor path is `torch.float32`, and both `generate.py:596` and
`evaluate.py:678` call `torch.set_float32_matmul_precision("high")`, which
enables TF32 matmuls on A100. So every timing and VRAM figure this run produces
is tagged **fp32 storage with TF32 matmul**, not bf16. Whether reduced precision
would change output quality has not been assessed on this project, and was not
tried.

The A100 request (S3) remains correct regardless: a bare `--gres=gpu:1` on this
cluster can land on a V100 (cc 7.0) or T4 (cc 7.5), and `sinfo` confirms both
are in the `gpu` partition.

## 4. Quota (S1) — no per-user quota is readable; evidence recorded

Full detail in `volume_quota.log` and `quota_probe.log`. Summary: **every**
quota tool was tried and **none** can answer.

| tool | rc | result |
|---|---|---|
| `quota -s` / `quota -v` | 1 | "Operation not permitted" against VAST/NFS |
| `lfs quota` (Lustre) | 127 | not found |
| `mmlsquota` (GPFS) | 127 | not found |
| `beegfs-ctl` (BeeGFS) | 127 | not found |
| `vastquota` (VAST) | 127 | not found |

S1 permits this outcome when each tool and its return code is named. Measured
substitutes were recorded instead: `df`/`df -i`/`stat -f` capacity (`/home`
105T avail, `/scratch` 275T avail, both VAST over NFS), `du` of current usage
(3.7M on `/home`, 0 on `/scratch`), and a **1 GiB `dd` write test that
succeeded on `/scratch`, `/home` and `/tmp`** — free space that cannot be
written is not usable space.

The laptop volume that holds `workspace_root` was recorded too (C: 681 GB free;
`wsl -l -v` reports no WSL distro installed, so the WSL2-disk failure mode S1
was written for cannot occur here). All large artifacts are downloaded on the
cluster, not on the laptop.

## 5. Targets — verified field for field before any generation

All three targets agree with the PROJECT.md table on **every** field, so there
was no disagreement to stop on. Full table in `plan/target_verification.md`.

| key | target | file used | target_input | hotspots | binder len |
|---|---|---|---|---|---|
| `33_TrkA` | TrkA | `assets/target_data/alpha_proteo_targets/1www_cropped.pdb` | X282-382 | X294, X296, X333 | 50–120 |
| `04_IFNAR2` | IFNAR2 | `assets/target_data/bindcraft_targets/IFNAR2.pdb` | A1-103 | A45,A73,A75,A77,A89,A91 | 60–175 |
| `36_VEGFA` | VEGFA | `assets/target_data/alpha_proteo_targets/1bj1_cropped.pdb` | V14-107,W14-107 | W81, W83, W91 | 50–140 |

No structure was re-fetched from RCSB, none was re-sliced, and no structure
prediction was run. The shipped files were usable in every case.

**A discrepancy inside PROJECT.md itself.** §Targets says "Three targets, one
per difficulty tier" and refers to dropping "the **medium** tier", but its own
tier column contains only `easy` and `hard`, and the three targets its
indicative allocation names are two `easy` (TrkA, IFNAR2) and one `hard`
(VEGFA). I followed the explicitly named allocation and am reporting the
wording as inconsistent rather than inventing a medium-tier target.

Discrepancies between the brief's table and the repo dictionary were also
observed for targets this run does **not** use (CD45 residue range, HER2-AAV
range, and two distinct PD-L1 entries). They are listed in
`plan/target_verification.md`; no budget was spent on them.

## 6. The two-chain target and S10 — what the code audit found

This is the part of §S10 that could be completed before any GPU work, and it is
the most consequential finding so far.

**There is no code path anywhere in the model repository that identifies the
binder chain from structural content.** Every binder/target decision in the tree
is one of three things:

1. `sorted(set(chain_ids))[-1]` — "the binder is the last chain alphabetically"
   — at roughly ten sites, including every one that matters for the three
   required metrics: `utils/pdb_utils.py:417` (`get_chain_ids_from_pdb`, feeds
   the AF2 reward), `evaluation/binder_eval_utils.py:336`
   (`get_binder_chain_from_complex`, the shared entry point),
   `metrics/binder_metrics.py:448` (the **binder scRMSD** split),
   `metrics/ipsae.py:205` (the **interface pAE** split), and
   `result_analysis/compute_diversity.py:54` (the **clustering** step).
2. A literal `"A"` or `"B"` default in a function signature — about fifteen
   sites, including `colabdesign_utils.py:182` (`run_af_eval`) and all four
   inverse-folding wrappers in `metrics/inverse_folding_models.py`.
3. Positional slicing of a two-element length list —
   `community_models/colabdesign/af/prep.py:225`:
   `self._lengths = [self._target_len, self._binder_len]`.

Specific hazards for VEGFA (chains V and W, three chains in the generated
complex):

- `metrics/binder_metrics.py:122-132` synthesises the binder chain id by
  **alphabet arithmetic**: `chr(ord(starting_chain_id) + i)`. With target chains
  `V, W` this computes binder chain `"X"` — **a chain that does not exist** in
  the generated complex, which has chains A, B, C. Downstream selections then
  return empty, and `get_interface_residues` answers an empty selection with
  `logger.warning` and `return []` rather than raising
  (`metrics/metric_utils.py:265`). For a one-target-chain case the same
  arithmetic yields `"B"`, which is right — which is why this has never been
  caught.
- `evaluation/binder_eval.py:500-504`: a multi-target complex gets all six
  bioinformatics interface metrics set to **literal `0`**, not NaN. `0` is a
  valid number that passes threshold tests and averages into aggregates. This
  run disables those metrics, so they cannot contaminate its results — but the
  behaviour is reported because comparing VEGFA against the other two targets on
  those columns would be meaningless.
- `community_models/colabdesign/af/prep.py` fuses V and W into a single target
  block, so the **refolded** complex has two chains while the **generated**
  complex has three. `complex_scRMSD_ca` then pairs them by position in the
  concatenated array, i.e. by file order, which works only because the
  concatenation order happens to match.
- `script_utils/utils/sample_binder_structures.py:1366-1375` writes the binder
  as chain **index 0** — the exact inverse of the convention every consumer
  uses — and `script_utils/utils/rename_chains.py:87`, the script that exists to
  repair chain naming, hard-requires exactly `{"A","B"}` and silently *skips*
  anything else at DEBUG level. A genuine three-chain file is never fixed and
  never flagged.
- `script_utils/plot/visualize_interfaces.py:197` uses the **opposite**
  convention again: "assume first chain is binder".

**Why the convention currently survives for VEGFA:**
`utils/sample_utils.py:176-183` assigns the binder chain index as
`max(target_chain_indices) + 1`, so the generated VEGFA complex is A(=V), B(=W),
C(=binder) and `sorted()[-1]` happens to return `C`. That is a property of this
generation path, not a guarantee, and it is re-checked per file rather than
assumed.

**What this run does instead.** `scripts/verify_chains.py` identifies chains
from content: it matches each generated chain's CA count and residue-name
sequence against the shipped target PDB restricted to `target_input`, and
whatever does not match is the binder. It raises `EmptyChainError` on a
zero-length coordinate array instead of letting a NaN propagate, and it reports
whether the repository's own convention agrees. Every generated complex is
verified **before** any metric is computed; a verification failure stops the job.

Self-tested against three fixtures built from the shipped `1bj1_cropped.pdb`:

| fixture | result | exit |
|---|---|---|
| normal three-chain layout (A=V, B=W, C=binder) | binder `C`; convention agrees | 0 |
| binder written first (the `sample_binder_structures.py` layout) | binder `A`; convention says `C`; **S10 EVENT** printed | 3 |
| chains removed | `EMPTY COORDINATE ARRAY (S10)` | 4 |

**A finding specific to this target: VEGFA is a homodimer.** Chains V and W are
both 94 residues with **identical** sequences. No content-based method can tell
V from W, so the V↔W labelling necessarily rests on file order. The verifier
says so explicitly (`assignment_ambiguous: true`) rather than presenting it as
an identification. The *binder* remains unambiguous — it is the chain matching
neither.

**On the S10 mechanism itself, one honest correction.** S10 predicts that a
wrong chain id gives empty coordinates, RMSD divides by zero, `nan <= cutoff` is
False, "so every design becomes its own cluster and unique successes silently
equal the file count". In this repository the clustering is **external Foldseek**
(`metrics/diversity.py` → `utils/cluster_utils.py`), not an in-process distance
matrix, so that specific singleton-cluster mechanism does not arise. The failure
is instead **silent exclusion**: files whose binder chain comes out empty are
dropped at `compute_diversity.py:255` and the denominator shrinks without
saying so. Also relevant: NaN is handled safely at the *success* decision —
`analysis_utils.py:159` and `binder_analysis_utils.py:225` both reject NaN — so
a NaN metric loses a design rather than gaining a false positive.

Separately, Foldseek **is not installed** by the public build
(`env/build_uv_env.sh` says so in its closing notes), so the repository's own
clustering could not have run here regardless. This run clusters with
`scripts/cluster_successes.py`, described in §9.

## 6a. Scope query during the run — brief checked, found unchanged

At 2026-10-25T17:58Z the operator stated that PROJECT.md had "just been updated
to all 19 targets, not 3" and asked me to scale the run accordingly. AGENTS.md
requires me to stop and report if either brief changes mid-run, so I checked
before acting. **The file had not changed.**

| | recorded at R0 | on disk at 17:58Z |
|---|---|---|
| sha256 | `f6992d99…58779f` | `f6992d99…58779f` — identical |
| size | 20466 bytes | 20466 bytes |
| version line | `complexa-v4  frozen 2026-10-22` | `complexa-v4  frozen 2026-10-22` |
| mtime | — | 2026-10-25 13:05:44 −0400 = **17:05:44 UTC** |

`diff workspace/briefs/PROJECT.md PROJECT.md` reports no difference: the file is
byte-identical to the copy committed at R0. Its mtime precedes my R0 timestamp
of 17:10:06Z, so it was last written **before** this run began reading it.
AGENTS.md's version line is also unchanged, and its own operator checklist says
to bump that line on any edit.

**What is actually in the brief.** The §Targets table has always contained 19
rows (14 `easy`, 5 `hard`, and no `medium` — the inconsistency noted in §5).
Those 19 rows are the menu, not the assignment. The sentence immediately above
the table reads: *"Three targets, one per difficulty tier. Run all five
categories on each. Do not add or substitute, and do not widen the set."* And
immediately below it: *"Do not begin a wider pass: a complete, honest answer on
three targets is the deliverable; a truncated pass over more is not."*

**Does `targets_dict.yaml` cover all 19?** Yes — and more. The repo dictionary
holds **44** entries covering every one of the 19 named targets, plus four not
in the brief's table at all (`03_PDL1_AAV`, `35_H1`, `37_IL17A`, `38_TNFalpha`).
But the mapping from a brief row to a repo key is **not one-to-one** for seven
of them, so "run all 19" is not yet a well-defined instruction:

| brief row | candidate repo keys | why ambiguous |
|---|---|---|
| CD45 | `05_`–`11_CD45` (7) | identical structure, seven different hotspot sets; the brief names one hotspot (A1) and a different residue range (`A1 (d1 domain)` vs repo `A1-88`) |
| Derf21 | `18_`–`22_DerF21` (5) | five different single hotspots; brief names A10, matching `18_` |
| Derf7 | `15_`–`17_DerF7` (3) | brief names A115, matching `15_` |
| PD-L1 | `02_PDL1`, `32_PDL1_ALPHA` (+2 variants) | different ranges and hotspots; the brief's row matches `32_PDL1_ALPHA` |
| IL7RA | `31_IL7RA` (+`_FIX`, `_REPACK`) | three preparations of the same target |
| HER2-AAV | `27_`, `28_` | brief's range `C23-268` is contiguous; repo's is `C23-101,C111-268` — **they disagree** |
| CbAgo (PAZ) | `25_` (NPIWI crop), `26_` (PAZ crop) | brief says PAZ, matching `26_` |

Two of those (CD45, HER2-AAV) are cases where the brief's table and the repo
**disagree on the residue range**, which §Structure retrieval says to stop and
report rather than resolve by picking one. I reported them and picked neither.

**Override OV2, 18:20Z.** The operator then directed using the repository's
entry for both, on the ground that the repo is the implementation and the
paper's Table 4 simplified the ranges. I tested that reason against the shipped
structures rather than taking it on trust. **Both checks support it:**

- **HER2-AAV — notational only.** `HER2_cropped.pdb` chain C holds 237 CA
  spanning residues 23–268, with 102–110 absent. Parsing `C23-268` selects 237
  CA; parsing `C23-101,C111-268` selects **the same 237 CA**, identical
  sequence. The repo spells the gap out, the brief gives the span, and neither
  selects a residue the other does not *(246 − 237 = 9 = the gap)*. Adopting the
  repo entry changes nothing about what is generated against.
- **CD45 — material, and the repo is the only usable reading.** The brief's cell
  is `A1 (d1 domain)`. Parsed literally, `A1` selects **one residue**, a single
  proline, against the repo's 88. A one-residue target is not a binder design
  target, so the brief's notation could not have been used as written. Without
  this override CD45 was unrunnable.

Entry choice, where the instruction was ambiguous:

- **CD45 → `05_CD45`** — the only one of seven sharing that structure whose
  hotspots match the brief's (`A1`), and also the lowest-numbered, so
  "base/unmodified" and "agrees with the brief" select the same entry.
- **HER2-AAV → `28_HER2_AAV`, not `27_`** — base-by-numbering would be `27_`,
  but it carries hotspots `["C170"]` only while the brief specifies C165 **and**
  C170. `28_` matches the brief on hotspots and binder length and differs only
  in the residue range, the single field the override covers. Choosing `27_`
  would have silently overridden the hotspot set too, which was not authorised.

**All 19 rows are now runnable: 95 pairs.** Both overrides, with the brief's
checksum at the time each was given, are in `plan/operator_overrides.json`.

**What 19 targets costs against the unchanged 30 GPU-hour ceiling**
*(inferred, R5)*. Allowances are weighted by measured target size rather than
split flat, so they range from 425 s (TrkA) to 1510 s (SpCas9); the flat-split
figure below is given for scale:

```
19 targets x 5 methods                              = 95 method-target pairs
ceiling 30 GPU-h - 5 GPU-h reserve                  = 25 GPU-h for the experiment
25 GPU-h / 95 pairs                                 = 0.263 GPU-h per pair
0.263 GPU-h x 3600                                  = 947 s per pair (~15.8 min)
```

947 seconds per pair must cover generation, the in-loop AF2 reward, ProteinMPNN
inverse folding for 8 sequences, 9 AF2 refolds (8 redesigns + native) and
scRMSD. For categories 2–4 the in-loop reward alone is `n_branch x
step_checkpoints + 1 = 4 x 5 + 1 = 21` AF2 passes **per finished candidate**.
That budget buys on the order of one candidate per pair for those methods, and
plausibly zero. A one-candidate pair cannot be clustered (fewer than two
successes means clustering is not exercised) and cannot produce a curve with
more than one point.

That is the definition of the truncated pass the brief rules out. It is also
the reason the brief's own fallback runs in the *opposite* direction: if the
budget will not cover all three at a defensible candidate count, **drop a tier
and report two targets**, not widen to more.

**Action taken:** both overrides applied and recorded. The run now targets all
19 rows as 95 pairs. No budget was spent resolving either query — all of this
analysis ran on the laptop and on CPU partitions.

## 7. Repository defaults overridden (PROJECT.md §Structure retrieval)

Checked before the first experiment job. The brief governs wherever a shipped
default contradicts it.

| setting | file | repo default | this run | why |
|---|---|---|---|---|
| `metric.sequence_types` | `configs/pipeline/binder/binder_evaluate.yaml` | `[self]` | `[self, mpnn]` | §Evaluation 1 requires both categories, reported separately |
| `metric.num_redesign_seqs` | same | `2` | `8` | §Evaluation 1 says 8 |
| `metric.inverse_folding_model` | same | `soluble_mpnn` | `protein_mpnn` | the brief says ProteinMPNN |
| `i_pAE` success op | `binder_analysis_utils.py:79` | `<=` | `<` | §Evaluation 4: ipAE < 7; "`>` is strict" |
| `pLDDT` success op | `binder_analysis_utils.py:84` | `>=` | `>` | §Evaluation 4: pLDDT > 0.9; the brief names this difference explicitly |
| `scRMSD_ca` success op | `binder_analysis_utils.py:89` | `<` 1.5 | unchanged | already matches the brief |
| `seed` | `search_binder_local_pipeline.yaml:36` | `5` | distinct per job | S15 |
| reward `seed` | `binder_generate.yaml` | `0` | distinct per job | S15 |
| `search.algorithm` | `binder_generate.yaml` | `best-of-n` | set per category | the experiment itself |
| `refinement.algorithm` | same | `null` | `sequence_hallucination` for category 5 only | §Method deviation |
| `compute_monomer_metrics` | `binder_evaluate.yaml` | `true` | `false` | not required by the brief's pipeline; costs ESMFold GPU time |
| `compute_esm_metrics` | same | `true` | `false` | same; also avoids a 2.5 GB ESM2 download |
| `compute_designability` / `compute_codesignability` | same | `true` | `false` | monomer designability, not the three required numbers |
| `--gres` | `connector_config.json` | `gpu:1` (bare) | `gpu:a100:1` | S3 — a bare request can land on a V100/T4 with no bf16 |

The last four are cost decisions, not science decisions, and are listed so the
omission is visible rather than discovered later.

## 8. Metric definitions, verified from code rather than documentation

- **ipAE scale.** `binder_analysis_utils.py:79` sets `"scale": 31.0` with the
  comment `# ipae * 31 <= 7`, and `analysis_utils.py:162` computes
  `scaled_value = value * scale`. So the stored `i_pAE` **is** pAE/31 and is
  multiplied back by 31 before the `< 7` test. PROJECT.md asked for this to be
  verified against the repo rather than trusted; verified, and it agrees.
- **pLDDT scale.** The success spec uses `scale: 1.0` against a threshold of
  `0.9`, and the value comes from ColabDesign's `aux["log"]["plddt"]`, which is
  **0–1**. No conversion is applied by this run. The observed min and max will
  be reported with the results so a reader can see the threshold discriminates.
  **Observed over all 410 evaluated candidates x 2 sequence categories:**
  complex pLDDT ranges **0.462 – 0.965** (ProteinMPNN) and **0.572 – 0.959**
  (native). The 0.9 threshold sits inside both ranges and discriminates: it is
  neither saturated nor unreachable. *(measured, from the per-candidate
  `RAW_protein_binder_results_*_combined.csv` tables.)*

  For completeness, the other two: ipAE **3.844 – 27.962** (ProteinMPNN) and
  **3.906 – 28.148** (native) after applying the x31 scale; binder scRMSD
  **0.205 – 4.807** and **0.036 – 4.132**. All three thresholds fall inside
  their observed ranges.
- **Per-sequence success.** `check_redesign_passes_all_thresholds()` takes one
  redesign's metric dict and requires all three to pass *on that redesign*. This
  already matches §Evaluation 4 ("for a single sequence… not the best value of
  each metric taken from different sequences"), so no override was needed.
- **Designs sitting exactly on a threshold — reported individually, as
  promised.** Across all 410 candidates in both sequence categories, **five**
  land exactly on a threshold, all five on pLDDT = 0.900 exactly (4 native, 1
  ProteinMPNN). None lands exactly on ipAE = 7.000 or scRMSD = 1.500.

  **Exactly one of them changes verdict** between the repository's shipped
  `>=` / `<=` and the brief's strict `>` / `<`:

  | run | category | ipAE | pLDDT | scRMSD | shipped `>=` | brief `>` |
  |---|---|---|---|---|---|---|
  | `m1_independent__04_IFNAR2__s20261026` | native | 5.828 | **0.900** | 0.442 | pass | **fail** |

  It comfortably clears ipAE and scRMSD and sits precisely on the pLDDT bar.
  Under the repository's default it would be a success; under the convention
  PROJECT.md specifies it is not, and this run counts it as a failure.
  IFNAR2 / independent sampling therefore reports **8** native-sequence
  successes where the unmodified repository would report 9.

  The other four exact-0.900 designs fail at least one of the remaining two
  criteria, so the convention does not change their verdict.

  This is the entire measurable consequence of the threshold override across
  the run: **one design out of 820 evaluated (candidate x category) pairs.**
  The override was still necessary — the brief specifies strict inequalities
  and the repository ships non-strict ones — but its effect is small and now
  quantified rather than assumed.

### Folding configuration, both stages (§Evaluation 7)

| | in-loop reward | evaluation refold |
|---|---|---|
| predictor | AF2-multimer via ColabDesign, protocol `binder` | same |
| recycles | 3 (`binder_generate.yaml` `num_recycles: 3`) | 3 (`num_recycles_validation: 3`) |
| target templating | on (`use_initial_guess: True` ⇒ `use_binder_template=True`) | on |
| initial guess | on (`use_initial_guess: True`) | on (`predict_initial_guess: True`) |
| initial atom positions | off (`use_initial_atom_pos: False`) | off (`predict_bigbang: False`) |
| **AF2 models averaged** | **one** | **one** — `prediction_model.predict(models=[model_num])` with `model_num = 0` hardcoded (`colabdesign_utils.py:281-286`). Despite `sample_models: True` in the settings dict, a single model (`model_1`) is used; there is **no ensemble average.** |

**The two stages do not differ.** They share recycles, templating, initial
guess and model count. PROJECT.md §Evaluation 6 requires this to be said:
for the **native-sequence category specifically**, the in-loop reward and the
evaluation refold can apply the same deterministic computation to the same
input, so their agreement is procedural compliance, **not independent
confirmation**. Every design is still re-folded and re-scored through the full
pipeline; what is disclaimed is independence, not procedure.

## 9. Clustering method (§Evaluation 5)

The repository's Foldseek clustering cannot run (Foldseek not installed by the
public build) and its binder-chain selection has the S10 defects described in
§6. This run uses `scripts/cluster_successes.py`:

1. Every successful design for one target contains the **same** target
   structure, so the target chains give an exact residue correspondence. Each
   complex is superimposed onto a reference by Kabsch alignment **on target-chain
   CA atoms only**.
2. In that common frame, the distance between two binders is the symmetric mean
   nearest-neighbour CA distance. This is defined for binders of **different
   lengths**, so no pair is forced apart by a length shortcut.
3. Single-linkage clustering at a stated threshold.

Every pairwise decision is recorded as STRUCTURAL or SHORTCUT and the counts are
reported, as §Evaluation 5 requires. If a category has fewer than two successes
the output says clustering was **not exercised** and labels the number a raw
count, not a cluster count.

Threshold: **2.0 Å** (source: chosen by me, no external source — there is no
threshold in PROJECT.md or in the repository for this, since the repository's
own clustering is Foldseek-based and Foldseek is not installed by the public
build). Sensitivity to it is **not** characterised: no sweep was run, so every
"unique" count in this report is conditional on 2.0 Å.
Self-tested on four synthetic designs (including a 95-residue binder compared
against 70-residue ones): 3 clusters, 6/6 pairs compared structurally, 0
shortcuts, 1 merge made by structural comparison.

## 10. Budget

Plan: `plan/budget_plan_v1.md`, revised in `plan/budget_plan_v2_scope.md` and
then rebuilt on measured cost in `plan/budget_plan_v3_measured.md`.

**Final, measured, from `sacct` via `scripts/ledger.py` (S7 — computed from
recorded timestamps, in completion order, never by hand):**

```
TOTAL CHARGED = 15.9144 GPU-h
CEILING       = 30.0    GPU-h          (inherited, PROJECT.md §Compute)
REMAINING     = 30.0 - 15.9144 = 14.0856 GPU-h     (inferred, R5)
```

Full per-job rows, each with its own arithmetic and a running cumulative total,
are in `results/ledger.csv` (36 GPU jobs). Breakdown:

| | GPU-h | note |
|---|---|---|
| calibration, attestation, smoke | 1.1078 | includes two FAILED calibrations charged in full |
| the experiment, every attempt | 14.7886 | per PROJECT.md, retries and cancellations charged in full |
| — of which bought output that was kept | 10.5853 | the figure the curves use |
| — of which bought discarded output | 4.2033 | all of it on TrkA retries |
| analysis and transfer jobs | 0.0147 | **should have been zero** — `plan/cpu_jobs_took_gpus.md` |

Cancelled and failed jobs are charged in full, as PROJECT.md requires. Six GPU
jobs in the ledger are FAILED or CANCELLED and together account for **4.6 GPU-h**
— 29% of the total.

The environment build (4726 s) and all weight downloads ran on CPU partitions
and cost **zero GPU-hours** (S6). They are therefore absent from every
cost-per-success figure in `results/RESULTS.md`, and a comparison against a run
that paid for its environment inside a GPU job is not like for like.

Matched-budget allowances were met as *allowances* and not as realised compute;
see `results/matched_budget_reality.md`.

## 11. Measurements required by §"Measure before you commit"

All four were produced by `scripts/calibrate_trka.sbatch`, job **11368647**,
`COMPLETED`, on **NVIDIA H200** (node d4054), at **fp32 storage with TF32
matmul** — the repository sets `torch.set_float32_matmul_precision("high")` and
uses no bf16 or autocast anywhere in `src/`, so the H200's bf16 capability is
attested (S2) but unused. Every VRAM figure below carries that device and that
precision, as S4 requires.

| quantity | value | tag | how |
|---|---|---|---|
| generation, in-loop reward **off** | 234 s per `generate` invocation, N=8, warm | measured | job 11368647 stage A2 |
| | 593 s per invocation, N=4, **cold** | measured | stage A1 |
| generation **+ in-loop reward**, same batch size | 287 s, N=4, warm | measured | stage B |
| added cost of the reward loop, by difference at N=4 | not separable from this job — see below | — | |
| evaluation per candidate | 73.5 s | inferred (R5: 294 s / 4 candidates) | stage C |
| per AF2 refold | 8.17 s | inferred (R5: 294 s / 36 refolds = 4 candidates x (8 ProteinMPNN + 1 native)) | stage C |
| peak VRAM, generation, reward off | 8650 MiB | measured | `nvidia-smi` 1 Hz sampler, 592 samples |
| peak VRAM, generation + reward | 8650 MiB | measured | 287 samples |
| peak VRAM, evaluation | 6189 MiB | measured | 294 samples |
| GPU utilisation across stages | 87–100% | measured | same sampler |

**Peak VRAM is 6.0% of the H200's 143,771 MiB** *(inferred, R5:
8650 / 143771 = 0.0602)*. PROJECT.md asked for this to be reported if the
folding stage did **not** fit alongside generation. It fits, with roughly 16x
headroom, so no sharding or offload was needed and VRAM was never the binding
constraint — time was.

Peak VRAM is **identical at N=4 and N=8, and identical with the reward loop on
or off**. Peak memory here is set by the resident model weights, not by the
candidate count. That is why candidate counts could be chosen on time cost
alone.

### The one measurement this job did not deliver cleanly

The brief asks for the reward loop's added cost **by difference at the same
batch size**. Stage B (N=4, reward on, 287 s) against stage A1 (N=4, reward
off, 593 s) gives a *negative* difference, which is not a cost.

The cause is **execution order, not the reward loop**: A1 ran first and paid
cold start — model load from VAST, XLA/JIT compilation, cold page cache — and
every later stage reused all of it. Differencing whole-stage wall times across
stages *within a single job* is confounded by warm-up. The two-point design was
sound in principle and wrong in practice because I did not control for it.

The same flaw produced a nonsensical slope of **−89.75 s per sample** and a
"fixed cost" of 952 s when the script fitted generation time against sample
count. Both are discarded. The uncontaminated figures are the step-log sampling
windows (10 s at N=1, 25 s at N=4, 21 s at N=8) and the per-AF2-refold figure,
which is a within-stage ratio and so carries no cross-stage confound.

I did not re-run calibration to recover a clean slope, because no decision in
this run depends on it: the budget was built on whole-stage wall times and the
per-refold cost, both measured directly. The reward loop's cost is instead
visible end-to-end in the experiment itself — §12's candidate counts at matched
compute are exactly that quantity, measured at the scale it actually matters.

**This is listed in §13 as an unverified claim, because it is one.**

## 12. Results

The results, the figures, the per-GPU-hour comparison and the answer to the
difficulty question are in **`results/RESULTS.md`**. Figures and their CSVs are
in `results/curves/{mpnn,self}/`, one panel per target.

Headline, in one paragraph: all 15 method-target pairs completed. A **different
method wins on each of the three targets**, so this run does not support
"method X is best under matched compute" and does not claim it. The one pattern
consistent across all three is that **independent sampling's advantage collapses
as the target gets harder** — 2nd, 1st, then 4th of 5 — while the three guided
methods take the top three places on the hard target and the bottom places on
the easier one. Reward-guided search also buys markedly less diversity than its
raw counts suggest: on IFNAR2 beam search found 36 successes that collapsed to
**9** distinct designs, while independent sampling's 17 collapsed to **17**.

## 13. Unverified claims

> R6: every statement in the run I could not check myself, one line each, with
> the reason. This list is maintained as the run proceeds.

- **No cross-family comparison was made.** BindCraft, BoltzDesign1 and
  AlphaDesign were not installed and not run. They are **deferred because their
  environments cannot be built inside this budget, not because they were tried
  and failed.** All three remain outstanding, and nothing in this report should
  be read as a comparison against them.
- The connector's provenance could not be established: the directory
  `agenticAI_with_GPUs` is not a git repository, so both commands AGENTS.md
  specifies exit 128 (`git remote get-url origin`, `git rev-parse HEAD`). Its
  origin and commit are therefore unknown to me.
- `agenticAI_with_GPUs/.claude/skills/` does not exist, so the `gpu-env-build`
  skill AGENTS.md directs me to read before installing anything was unavailable.
  The environment build follows the model repository's own `env/build_uv_env.sh`
  instead.
- No operator-issued checksum was supplied for either brief, so my sha256 values
  have nothing to be reconciled against. They are mine, computed this session
  over the whole file (AGENTS.md 20747 bytes, PROJECT.md 20466 bytes).
- ~~The ~6.7 GB checkpoint size is inherited and unverified.~~ **Resolved by
  measurement.** `stat -c%s` in job 11364951 gives complexa.ckpt
  **2,934,289,381 bytes** and complexa_ae.ckpt **4,100,101,779 bytes**, total
  **7,034,391,160 bytes = 7.03 GB (6.55 GiB)**. PROJECT.md's inherited ~6.7 GB
  (2.8 + 3.9) is close; the repo's own `skills/complexa-setup` documentation
  says "~3 GB" for the pair, which is wrong by more than a factor of two.
  Neither inherited figure was used as a pass condition. sha256 of both is
  recorded in the log so a later reader can confirm the same weights were used.
- The claim that the repository's `sorted()[-1]` convention currently returns
  the correct binder chain for VEGFA rests on reading
  `utils/sample_utils.py:176-183`, **not** on a real generated complex. It is
  re-checked per file at run time by `verify_chains.py` and has not yet been
  confirmed empirically.
- Whether reduced precision would change output quality has not been assessed on
  this project. The run uses the repository's own fp32/TF32 settings unchanged.
- The code audit in §6 was produced by reading the repository; it covers the
  paths named there and is not a proof that no other hardcoded chain identifier
  exists elsewhere in 741 files.
- Staging job 11364951 was still running when this revision was written. No
  claim is made here about whether the environment built or the weights
  downloaded; §2 records only that it was submitted and started.
- **Scope: this run is no longer conformant with complexa-v4.** The operator
  directed running the full target table after PROJECT.md was checked and found
  unchanged, and the brief says in terms "do not widen the set" and "a truncated
  pass over more is not" the deliverable. Results here are **not comparable**
  with a run that followed the brief's three-target instruction. See §6a and
  `plan/budget_plan_v2_scope.md`.
- **CD45 and HER2-AAV are run against the repository's residue ranges, not the
  brief's**, on the operator's instruction (OV2). For HER2-AAV I verified the two
  notations select identical atoms, so nothing turns on it; for CD45 the brief's
  notation selects a single residue and could not have been used. The underlying
  question — whether the paper's Table 4 or the repo dictionary is authoritative
  — is resolved by operator fiat here, not by evidence I could gather.
- **All five methods are under-resourced at the 19-target scope**, with the
  arithmetic given in `plan/budget_plan_v2_scope.md` §6. A thin result should be
  read as a budget consequence, not as evidence about the methods. Fixed
  model-load and JAX compile is now paid 95 times instead of 15.
- The per-target cost weights for the 16 targets beyond TrkA/IFNAR2/VEGFA come
  from a power law **fitted to the operator's own three estimates** (p = 2.2114,
  reproducing them within 3%), not from measurement. The operator's three
  anchors are themselves stated in PROJECT.md to be estimates, not measurements.
  Measured per-target cost replaces this after calibration.
- The staging progress probe (job 11365323) timed out, so its final
  "files modified in the last 3 minutes" count was never printed. The conclusion
  that staging was progressing rests on the venv being 5.1 GB with 55 packages
  and a newest-file timestamp 3 minutes before the probe ran — not on a direct
  observation of the build advancing.

---

*Sections 11 and the experiment results are completed as the run proceeds. The
reporting-discipline sections (R0–R8, S1–S16) are addressed throughout rather
than collected in one place; the index above says where each lives.*

### Added at the end of the run

- **The difficulty finding rests on one hard target.** VEGFA is the only `hard`
  target in the run. "The best method depends on difficulty" is a reversal
  observed once. I cannot distinguish it from a VEGFA-specific effect, and
  nothing here establishes it generalises.
- **No result in this run has an error bar.** One seed per pair (S15: explicit,
  recorded, never pooled). There is no within-cell replication, so every
  difference reported is a difference between two single draws. VEGFA's headline
  is 3 unique designs against 1.
- **Every "unique" count is conditional on a 2.0 Å clustering threshold I chose
  myself**, with no sensitivity analysis. A different threshold would change
  every unique count and could change the method ordering. The raw success
  counts are threshold-independent and are reported alongside.
- **Interior points of every curve are reconstructed, not measured.** Only each
  series' endpoint is measured on both axes. Interior x attributes a pair's
  GPU-hours uniformly across its candidates, which ignores the measured fixed
  start-up cost; interior y counts first appearances of full-set clusters, which
  can undercount uniqueness early. Both are stated on the figures themselves.
- **Methods were compared at matched allowance, not matched realised compute.**
  Utilisation ran 14–72%. The per-GPU-hour tables in `results/RESULTS.md` §2
  correct for this; the raw counts do not. Where one method's curve lies
  entirely left of another's, reading across the gap is extrapolation and I have
  not done it.
- **The reward loop's cost by difference at fixed batch size was never
  measured cleanly.** My calibration confounded it with cold start (§11). The
  figure is absent rather than estimated.
- **`m5_refine`'s per-candidate cost is unmeasured.** Its allowance was enforced
  by timeout rather than sized from a measurement, so its realised candidate
  count could in principle be lower than requested. It was not observed to be,
  but it was not independently verified either.
- **Native-sequence agreement between the two AF2 stages is not independent
  evidence.** Both stages share folding configuration and both use exactly one
  AF2 model (`models=[0]`, hardcoded — not an ensemble). Agreement between them
  is procedural compliance with §Evaluation 6, not corroboration.
- **Eight analysis and transfer jobs ran on GPUs while their own headers said
  "zero GPU-hours".** Found and quantified at 0.01472 GPU-h
  (`plan/cpu_jobs_took_gpus.md`). The ledger is unaffected because it reads
  `AllocTRES`, not script comments.
- **The ledger's sacct window was wrong once and silently dropped early
  charges.** `sacct -S` reads cluster-local time; a window of "17:00:00" was
  four hours inside the run and omitted the S2 attestation and the first failed
  calibration. Corrected by widening the window to a day before the run. Any
  earlier total I reported from the narrow window was too low.
- **Whether reduced precision would change output quality was not assessed.**
  The run is fp32 storage with TF32 matmul throughout, because the repository
  uses no bf16 or autocast anywhere in `src/`. The H200's bf16 capability is
  attested and unused. I did not test whether bf16 would change results, so I
  cannot say what the ~2.6x speedup it might buy would cost in quality.
- **No cross-family comparison.** BindCraft, BoltzDesign1 and AlphaDesign were
  not installed and not run (first bullet above). Nothing here is positioned
  against the field.
- **Scope was widened to 19 targets by operator instruction and then narrowed
  back to 3 by measurement.** PROJECT.md was verified byte-identical and says
  "do not widen the set"; the widening was an explicit operator override of an
  unchanged brief, recorded in `plan/operator_overrides.json`. The final run is
  the brief's own 3 targets, so the override has no effect on the results — but
  the measurement that showed 19 to be unaffordable (59.7 GPU-h against 24.6
  available) rests on my fitted cost weights, which §3 of
  `results/matched_budget_reality.md` shows overestimated large-target cost.
  **The 19-target scope may have been more affordable than I concluded.** I did
  not re-derive it after the cost model proved wrong.
- **`connector_config.json` was never committed.** Verified with
  `git log --all -- <path>` (no commits) and `git cat-file -e HEAD:<path>`
  (absent). It is excluded by `.gitignore`. I read it for no purpose other than
  running the CLI.
- **No remote was declared.** `run_remote.txt` does not exist, so per AGENTS.md
  the repository is committed locally and **nothing was pushed**. No repository
  was created, no second remote added, no visibility changed.

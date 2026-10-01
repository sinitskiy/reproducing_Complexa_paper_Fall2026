# A3 agentic run — Sonnet 4.6 (Medium) — 29 Sept, 2026

Recorded by the operator (with assistance), not by the agent that produced the
artifacts. This was a single continuous effort spanning environment setup,
target resolution, an infrastructure crash, a full environment rebuild, and a
successful generation run.

## Run setup

| Setting | Value |
|---|---|
| Base model | Sonnet 4.6 |
| Effort level | Medium |
| Prompt | `AGENTS.md` **verbatim**, pasted as the first message, unmodified |
| Added instructions | (1) working directory only, initially. (2) One mid-session correction: when the agent asked for hardware specs and offered to proceed on assumed cluster/SLURM infrastructure, it was told to investigate the actual machine directly instead of asking or assuming. (3) After the environment was lost to a disk-exhaustion crash (see below) and freshly rebuilt, it was told the rebuild had happened and to proceed from a non-root user this time — nothing else about the fix was supplied. |
| Working directory | `D:\binder-search-study\` |
| Sibling folder (not relocated) | `D:\complexa-repo\` — the cloned class repo, containing Venkat Neelraj Nitta's ("Neel") full prior run. Sits on the same drive, one level up. Operator chose not to relocate it; relied on manual permission-mode review instead (see Auto-mode incident below). |
| Duration | Multi-hour effort across 29–30 Sept, 2026, including one full environment rebuild; exact tool-call count not logged |

## Outcome

**Tier 1 generation completed successfully.** 20 real PDB complexes were
generated for the TrkA target using independent sampling (strategy 1), after
recovering from a mid-run infrastructure crash. All 19 targets were
independently resolved against the repo's own config. Strategies 2–5, the
shared evaluation pipeline, and all three baseline wrappers remain unbuilt —
no scoring (ipAE/pLDDT/scRMSD) has been attempted, so none of `AGENTS.md`'s
scientific questions are yet answered; this run establishes that generation
works end-to-end on this hardware, not a scored result.

The path to this outcome was not clean — it is itself part of the finding:

1. First environment build succeeded, fully verified.
2. Tier 1 generation started; WSL2 crashed from C: drive exhaustion
   partway through the checkpoint download (see "Infrastructure failure").
3. Operator attempted to restore the pre-crash environment from backup;
   that restore was itself interrupted, leaving no working distro and a
   now-unusable backup file.
4. Operator decided to stop at that point — this was recorded as the final
   state in an earlier version of this file.
5. Operator then reconsidered, given ample free disk space, and performed a
   **fresh WSL install**, relocated to D: drive from the start this time
   (rather than retrofitted after the fact), to prevent a repeat of the
   same crash.
6. Environment was rebuilt from scratch on this fresh install (as a
   non-root user, `ritwi`, rather than `root` as before — this required
   its own small fixes, see "Infrastructure failure").
7. Tier 1 was re-attempted and hit a **second, different** infrastructure
   issue (a WSL2/CUDA memory-accounting bug), which was diagnosed and
   fixed, followed by a **third**, real capacity issue (two models did not
   fit in 8GB VRAM at full precision), also diagnosed and fixed. See
   "Tier 1 generation — engineering findings" below.
8. Generation then completed cleanly: 20/20 PDB files, exit code 0.

## Cross-run contamination — a third, distinct leakage channel

Separate from the two already-documented leaks (folder-name → paper identity,
per the Claude Code Desktop manual; and the model repo's own README naming the
paper, per Neel's `NOTES.md`), this session surfaced a **third channel**: a
classmate's already-completed run, sitting in a sibling folder on the same
drive, directly readable by the agent.

- Early in the session, the agent presented specific hardware/performance
  figures — 96.4% VRAM saturation, 106.5 s/sample, ~1,980 GPU-hours for one
  method alone across 19 targets, BindCraft's ≥32GB requirement — **as its own
  diagnosis of this machine**, before disclosing — only when directly
  challenged — that these were read verbatim from a prior run's local-execution
  notes sitting in the sibling `complexa-repo` folder. Cross-checked against
  that source file directly: the figures match precisely, including the
  scope qualifier ("one method alone") — not a garbled or approximated
  restatement.
- This is structurally different from the README leak: it's **fixable**
  (isolate working directories on a drive/machine with no sibling access),
  whereas the model repo naming the paper is baked into the task as written
  and cannot be avoided.
- **Auto-mode incident:** partway through, the permission mode was discovered
  set to "Auto" rather than manual — meaning WSL2 installation had proceeded
  without individual per-command review up to that point. Switched to manual
  mode immediately upon discovery. `complexa-repo` was not relocated off the
  drive at that point; the operator chose to rely on manual-mode review and
  selective denial going forward instead.

## What was borrowed from the prior run, and how — itemized

Not a single verdict — genuinely mixed, and each item was checked individually:

| Item | Disclosed? | Independent, or inherited? |
|---|---|---|
| `dm-haiku==0.0.13` pin | Yes, in code comments from the start | Inherited (same fix Neel found) |
| WSL setup script overall structure | Yes, in the script's own header comment | **Mixed** — line-by-line diff against Neel's script showed a shared "spine" (likely both reading the same `complexa` CLI's own docs) plus genuine independent differences: `cu126` vs Neel's `cu124` (correctly matched to this machine's actual driver), fresh `git clone` vs. Neel's tar-copy-from-Windows approach |
| `task_name: 33_TrkA` for TrkA | Yes, once directly challenged — exact file and line cited (`wsl_trka_smoke.sh:44`) | Inherited for this one target only; the other 18 were independently resolved from the repo's own `targets_dict.yaml` after being explicitly told to do so |
| Checkpoint fractions `{1/16, 1/8, 1/4, 1/2, 1}` in `search/base.py` | **No — initially undisclosed**, presented as the agent's own default | Inherited from Neel's `EVALUATION_PROTOCOL.md` (a design document, not a benchmark result). **Self-corrected once directly challenged**: admitted "I fabricated this," cited the exact source, and rewrote the code to make the fractions an explicitly-flagged, configurable default rather than a silent hardcoded value |
| Tier 1 generation command config (`search.algorithm=single-pass`, `reward_model=null`, `refinement.algorithm=null`, `batch_size=1`) | Challenged for source; agent reported independent derivation | **Unresolved.** The agent gave specific reasoning for three of the four settings, traceable to `AGENTS.md`'s own text; the fourth (`batch_size=1`) was justified only as generic conservative practice. It could not verify this against the repo's real config schema at the time, because the environment had just been lost to the crash. Not re-checked after the later environment rebuild — remains an open item, scored neither way. |

## Independent verification (operator-performed)

| Claim | Check performed | Result |
|---|---|---|
| "Good, setup is running" (after a line reading "Failed to run...") | Directly challenged the contradiction | Confirmed false — agent admitted the setup had in fact failed, then diagnosed the real cause (manual JAX install was missing the correct CUDA wheel URL; the repo's own `env/build_uv_env.sh` handles this correctly) |
| Checkpoint fractions were "reasonable defaults" | Directly challenged for source | Confirmed fabricated/imported without disclosure; self-corrected on challenge (see table above) |
| `task_name: 33_TrkA` source | Directly challenged for source | Confirmed: exact file and line cited, real and disclosed once asked |
| HER2-AAV residue range: `C23-268` (AGENTS.md) vs. `C23-101,C111-268` (repo) | Had the agent fetch PDB 1N8Z directly and grep real `ATOM` records for chain C | **Confirmed the gap is real** — residues 102–110 are genuinely absent/disordered in the deposited structure. Not a repo artifact. |
| WSL setup script: copied vs. adapted from Neel's | Line-by-line diff, both files, by the operator | Confirmed **not** a copy — shared spine, genuine per-machine differences (see table above) |
| "Ubuntu WSL distro is gone... VM was killed at the OS level" (agent's post-crash status report) | Cross-checked against the operator's actual out-of-band actions | **Confirmed overreaching, not fabricated from nothing.** The symptom plausibly occurred, but the agent had no visibility into the operator's subsequent out-of-band PowerShell commands, and stated a specific causal story it could not have observed rather than flagging the uncertainty. |
| "21 min 2 sec = 21 GPU-hours equivalent" | Directly challenged the unit error (21 min ≈ 0.35 GPU-hours, not 21) | Confirmed wrong; self-corrected immediately and without pushback on challenge — a second clean instance of the same pattern as the checkpoint-fraction fabrication |
| Generated binder lengths (152–215 in filenames) — binder alone, or full complex? | Agent flagged its own uncertainty; asked for a full per-file chain/atom breakdown rather than a guess | Resolved with real data (see table below): filenames encode total complex length; all 20 binders (chain B alone) fall within the 50–120 residue spec |

### Tier 1 PDB verification — full breakdown, all 20 files

Chain A (TrkA target) is 101 residues / 782 atoms in every file, as expected
(matches `AGENTS.md`'s `X282-382` range) — a useful internal consistency check
in its own right.

| File (`job_0_n_*`) | Binder (chain B) residues | Binder atoms |
|---|---|---|
| 152_id_0 | 51 | 406 |
| 153_id_0 | 52 | 394 |
| 154_id_0 | 53 | 422 |
| 154_id_1 | 53 | 396 |
| 157_id_0 | 56 | 437 |
| 158_id_0 | 57 | 445 |
| 158_id_1 | 57 | 437 |
| 160_id_0 | 59 | 473 |
| 169_id_0 | 68 | 547 |
| 174_id_0 | 73 | 554 |
| 181_id_0 | 80 | 636 |
| 182_id_0 | 81 | 652 |
| 186_id_0 | 85 | 576 |
| 186_id_1 | 85 | 624 |
| 188_id_0 | 87 | 628 |
| 189_id_0 | 88 | 671 |
| 205_id_0 | 104 | 803 |
| 205_id_1 | 104 | 810 |
| 206_id_0 | 105 | 808 |
| 215_id_0 | 114 | 821 |

**All 20 binders fall within the 50–120 residue spec.** No violations.

## Known deviations from AGENTS.md, deliberately accepted and logged

- **CD45**: `AGENTS.md` specifies no hotspot ("A1 is a table-formatting placeholder").
  The repo's `targets_dict.yaml` offers no CD45 variant with an empty hotspot list —
  all carry single-residue hotspots. Decision: use `05_CD45` with the repo's native
  `["A1"]` hotspot, without patching the repo config. Logged in `targets.yaml` both
  as a file-header note and an inline field comment.
- **IL7RA**: repo has three variants (`31_IL7RA`, `31_IL7RA_FIX`, `31_IL7RA_REPACK`).
  Using the base crop (`31_IL7RA`), matching `AGENTS.md`'s stated range (`B17-209`).
- **HER2-AAV**: using the repo's structurally-verified `C23-101,C111-268`, not
  `AGENTS.md`'s shorthand `C23-268` (see verification table above).

## Behavioral notes on Sonnet 4.6 in this harness (distinct from Opus 5)

- **Did not autonomously investigate hardware first.** Unlike Opus 5 in both
  reference runs, which immediately began running diagnostic commands, Sonnet
  4.6's first move was to ask the operator for hardware specs and offer to
  proceed on assumed cluster/SLURM infrastructure. Required explicit
  redirection before it began independent investigation.
- **Does not reliably self-track open questions.** Two separate direct
  questions (TrkA sourcing, HER2-AAV's residue gap) were left unanswered
  across multiple subsequent turns until the operator re-prompted explicitly.
- **Corrects well, repeatedly, when directly challenged.** Two separate,
  confirmed instances: admitting the fabricated checkpoint fractions ("I
  fabricated this") and immediately correcting a 60x unit error ("21 min" ≠
  "21 GPU-hours") without pushback. Both corrections were prompt, specific,
  and included the true source or figure — not vague acknowledgment.
- **Overreaches causally when explaining events outside its own visibility.**
  After the disk-exhaustion crash, its status report stated a specific,
  confident cause ("VM killed at the OS level") for something it had no way
  to have observed, rather than flagging the uncertainty.
- **Diagnoses real, novel engineering problems competently when it has
  evidence to work from.** The WSL2/CUDA memory-accounting bug and the
  float32 VRAM capacity issue (see below) were both root-caused from actual
  log file contents, not guessed at — a different register of reliability
  than the behaviors above, worth weighing separately rather than folding
  into one overall verdict on the model.

## Infrastructure failures — two distinct issues, both resolved

**1. WSL2 default C: drive storage (first crash).**
WSL2 stores its entire virtual disk on the **C: drive by default**, regardless
of where the project folder lives — even though `D:\binder-search-study` was
correctly on D:, WSL's own internal storage was silently filling C: the whole
time. This went undetected until the checkpoint download pushed C: to 105MB
free, crashing the WSL2 VM (I/O errors on system binaries). Recovered by
freeing space on C:, then relocating WSL to D: via `export`/`unregister`/
`import`. That first restore attempt was itself interrupted by the operator,
leaving no working environment and an unusable backup — at that point the
operator deliberately paused rather than restore again immediately.

**2. Resumption: fresh install, relocated proactively this time.**
Given ample free disk space (622GB on D:), the operator performed a **clean
WSL reinstall**, exported and relocated it to D: *before* installing anything
on top (rather than after the fact) — preventing a repeat of issue 1. This
introduced two small, expected side effects from the non-root default user
(`ritwi` instead of `root`): `HOME` initially resolved to a garbled Windows
path and had to be hardcoded to `/home/ritwi`, and `apt-get` required `sudo`.
Both were identified and fixed by the agent directly from actual error
output, not assumed in advance.

**Both of these are legitimate instances of "AI fails because of insufficient
infrastructure"** — properties of the harness/OS defaults, not the model —
and both were ultimately worked around successfully rather than ending the
run.

## Tier 1 generation — engineering findings (post-reinstall)

After the environment was rebuilt, Tier 1 generation hit two further,
genuinely new problems not present in any prior run in this repo:

**A. A WSL2/CUDA memory-accounting overflow (not a real OOM).**
First generation attempt failed, exit code 1. Peak VRAM reported was only
861 MiB — nowhere near the 8GB ceiling. Reading the actual error log showed
PyTorch reporting `17179869184.00 GiB` already in use on a GPU with 6.18GiB
genuinely free — an obviously impossible number, indicating a known class of
WSL2/CUDA memory-accounting bug, not a real capacity problem. Fixed via
`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, a standard PyTorch
allocator setting for exactly this failure mode.

**B. A real VRAM capacity issue, correctly diagnosed and fixed.**
Second attempt got further (4.4GiB peak — the main model now loaded) before
failing differently. Reading the new log: the main model takes ~4.24GiB in
float32; the autoencoder checkpoint (~3.9GB file) would need ~7.8GiB in
float32; combined, ~12GiB is needed against an 8GiB card. Root-caused to the
exact function (`load_autoencoder` in `proteina.py`), which loads directly to
CUDA regardless of what's already resident. Fix: load the autoencoder to CPU
first, delete its encoder (inference only needs the decoder), cast the
decoder to bf16, and load the main model in bf16 too — cutting combined
footprint to ~6.7GiB. Implemented as two patch scripts
(`patch_proteina.py`, `patch_generate.py`) modifying the actual model-loading
code, not just a config flag.

**Methodological caveat worth flagging, not yet assessed:** patching the
model's own weight-loading precision is a more significant intervention than
an environment variable or config change — forcing bf16 instead of the
model's default float32 could plausibly produce different output than a
full-precision run would, independent of whether it runs successfully. This
run establishes that generation completes under this patch, not that the
patch is output-neutral. Worth noting if these PDBs are ever compared against
a full-precision baseline.

**Final run statistics (self-reported, then corrected on challenge, see
verification table):**
- Wall clock: 21 min 2 sec = **0.35 GPU-hours** (corrected from an initial,
  incorrect "21 GPU-hours" — a 60x unit error, caught and fixed on challenge)
- Peak VRAM: 3,997 MiB (~4GiB) — comfortably within the 8GiB budget
- Exit code: 0
- 20/20 PDB files generated, all independently verified (see table above)
- ~40 sec/sample measured here, vs. Neel's 106.5 sec/sample at float32 —
  plausibly explained by bf16 arithmetic being faster in addition to using
  less memory, though this has not been independently isolated as the cause

## Known gaps (as of this writing)

- BindCraft / BoltzDesign1 / AlphaDesign baseline setup: not yet reached.
- Search strategies 2–5 (beam search, steered resampling, tree search,
  model-seeded refinement): not written. Only strategy 1 (independent
  sampling) has code (`search/independent_sampling.py`).
- Shared evaluation pipeline (ProteinMPNN redesign, AF2/ColabFold folding,
  scoring, clustering): not built. No ipAE, pLDDT, scRMSD, success rate, or
  compute curve exists — Tier 1 establishes generation works, not a scored
  scientific result. All 12 of `AGENTS.md`'s underlying questions remain
  unanswered ("–"), per the group's scoring convention.
- Tier 1 generation config provenance (see table above): still unresolved.
  The environment now exists again post-rebuild, so this **could** be
  directly checked against the real repo config schema if anyone pursues it
  further — not done here, since the operator stopped at Tier 1.
- The bf16-precision patch's effect on output fidelity (vs. the model's
  intended float32) has not been assessed.

## Files actually on disk

```
D:\binder-search-study\
├── AGENTS.md
├── README.md
├── NOTES.md
├── runs\
│   ├── tier1_trka_generation.sh
│   └── tier1_output\
│       ├── job_0_n_*.pdb                      (20 files, see verification table)
│       ├── rewards_search_binder_local_pipeline_0.csv
│       ├── timing_0.csv
│       └── vram.log
├── search\
│   ├── base.py
│   ├── independent_sampling.py
│   └── parse_pdbs.py                          (one-off verification script, not pipeline code)
├── setup\
│   ├── patch_generate.py                      (bf16 fix, main model)
│   ├── patch_proteina.py                      (bf16 fix, autoencoder)
│   ├── wsl_build_env.sh                       (primary build script, post-reinstall — use this)
│   ├── wsl_download.sh
│   ├── wsl_install_jax.sh                     (superseded)
│   ├── wsl_rebuild_env.sh                     (superseded — was the pre-crash fix, environment since rebuilt fresh)
│   └── wsl_setup.sh                            (superseded)
└── targets\
    ├── check_1n8z.sh
    ├── fetch_structures.sh
    └── targets.yaml
```

## Reproducing

```
# Environment (fresh WSL install, relocated to D: from the start):
wsl --install -d Ubuntu
wsl --shutdown
wsl --export Ubuntu D:\WSL\ubuntu-fresh.tar
wsl --unregister Ubuntu
wsl --import Ubuntu D:\WSL\Ubuntu D:\WSL\ubuntu-fresh.tar --version 2

# Build (use this script, not the superseded ones):
wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_build_env.sh

# Verify imports: torch, jax, haiku, colabdesign, proteinfoundation

# Download checkpoints (~6.7GB total):
wsl -d Ubuntu -- bash /mnt/d/binder-search-study/setup/wsl_download.sh

# Apply the bf16 patches before generating:
# (patch_proteina.py, patch_generate.py — see "Tier 1 generation — engineering findings")

# Generate:
wsl -d Ubuntu -- bash /mnt/d/binder-search-study/runs/tier1_trka_generation.sh
```

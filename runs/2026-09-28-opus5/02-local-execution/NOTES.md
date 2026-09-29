# Local execution: TrkA smoke test — SUCCEEDED

Run on the project laptop, 2026-09-28. Separate from the agentic run: here we tried to actually
execute part of the pipeline rather than plan it.

**Result: the Complexa generation pipeline runs on an 8 GB RTX 4060 laptop GPU under WSL2.**
Two TrkA binder complexes were generated. The measurements below replace two of the agentic run's
estimates with real numbers, and both estimates turn out to have been directionally right.

---

## 1. Measurements

| Quantity | Measured |
|---|---|
| Peak VRAM | **7896 MiB of 8188 MiB (96.4 %)** |
| Generation time | **213.09 s for 2 samples = 106.5 s/sample** |
| End-to-end stage time | 237.0 s (253.7 s including CLI overhead) |
| Complex sizes generated | 154 and 206 residues total |
| Exit status | `GEN_EXIT=0`, 2 PDB files |

Configuration: `search.algorithm=single-pass`, `reward_model=null`, `refinement.algorithm=null`,
`dataloader.batch_size=1`, `nsamples=2`. That is **generation only** — no search, no AF2 reward,
no evaluation.

### Outputs verified

| File | Chain A (target) | Chain B (binder) | Atoms |
|---|---|---|---|
| `job_0_n_154_..._orig0.pdb` | 101 residues | 53 residues | 1204 |
| `job_0_n_206_..._orig0.pdb` | 101 residues | 105 residues | 1590 |

Chain A is 101 residues, matching TrkA `X282-382`. Binder lengths 53 and 105 both fall inside the
task's TrkA range of 50–120. The model also emitted its own sequences (`aatype` column in
`rewards_*.csv`), consistent with this model being evaluated on self-generated sequences.

---

## 2. What this says about the agentic run's blockers

**B2 (8 GB insufficient) — CONFIRMED, and tighter than estimated.** The agent estimated 7.0–13.0 GB
for AF2-Multimer and predicted only TrkA would fit. We measured **7896 MiB for generation alone**
on a 206-residue complex, before any AF2 scoring. The largest planned complex is 381 residues. So
the ceiling is hit earlier than the agent's reasoning implied: generation alone, not just AF2,
exhausts this card.

**B3 (compute gap) — CONFIRMED in order of magnitude.** From the measured 106.5 s/sample:

- one independent-sampling cell at the planned 3520 search samples ≈ **104 GPU-hours**,
  generation only, excluding every AF2 call;
- that one method across 19 targets ≈ **1,980 GPU-hours** on this GPU.

The agent modelled ~15,966 GPU-hours on an RTX 4060 for the whole sweep. Our measurement of a
single method's generation cost is consistent with that being the right order of magnitude.

**B1 (JAX CUDA is Linux-only) — CONFIRMED, and stronger than stated.** The agent framed B1 as
blocking "the reward and scoring path." It is worse than that. `search/__init__.py` line 12 imports
`SequenceHallucination`, which does `import jax` at module load, *unconditionally* — regardless of
`search.algorithm`, `refinement.algorithm` or `reward_model`. Installing CPU-only JAX just moved
the failure to `haiku`, then `colabdesign`. **There is no JAX-free subset of this pipeline, not
even pure generation.** A full install is mandatory.

Note that JAX CUDA works fine under WSL2: `jax devices: [cuda(id=0)]`.

---

## 3. Windows is not viable; WSL2 is

**Windows: blocked.** `torch` CUDA itself works on Windows (verified: `torch 2.6.0+cu124`,
`cuda_available=True`, real GPU matmul). The blocker is packaging:

1. `mdtraj==1.10.2` — no Windows wheel; wheels first appear in 1.11.1.
2. `scipy==1.12.0` — pins `numpy<1.29`, but `mdtraj>=1.11.1` needs `numpy>=2.0`. Cascades.
3. `cpdb-protein` — C extension, **sdist-only on every platform**, needs MSVC 14+ (admin install).
   Notably it has **zero imports anywhere in `src/`**: a declared dependency the code never uses.

**WSL2 Ubuntu: works.** GPU passthrough via the existing Windows driver, no extra driver install.
All repository pins install unmodified.

---

## 4. Setup gotchas (all cost real time; listed for whoever repeats this)

1. **`uv pip install -e .` is not a valid install.** `pyproject.toml` omits `atomworks` and
   `toolz`, which `patches/atomworks_patches.py` imports at module load. Use
   `env/build_uv_env.sh`.
2. **`--minimal` cannot run generation.** It skips JAX/ColabFold, but the unconditional import
   chain in section 2 means generation needs them anyway. Use the full build.
3. **`dm-haiku` is unpinned.** The build script pins `jax==0.4.29` but lets the resolver take the
   newest haiku (0.0.17), which expects `jax.core.take_current_trace` and fails. **Pin
   `dm-haiku==0.0.13`.** This is the single least obvious fix here.
4. **CRLF line endings.** Cloning on Windows rewrites every `.sh` to CRLF, which breaks them under
   bash. Clone inside WSL, or `sed -i 's/\r$//'`.
5. **`DATA_PATH` ships as the placeholder `/path/to/PFM_data`.** Set it to `<repo>/assets`.
6. **`complexa init` needs a runtime argument** (`complexa init uv`), then `source env.sh`.
7. **Windows path mangling.** Git Bash rewrites `/mnt/c/...` to `C:/Program Files/Git/mnt/c/...`.
   Invoke `wsl` from PowerShell, or put commands in a script file.

---

## 5. Working environment

```
WSL2 Ubuntu (GPU passthrough)   NVIDIA GeForce RTX 4060 Laptop GPU, 8188 MiB
python 3.12.14                  torch 2.7.0+cu126   (cuda: True)
jax 0.4.29 (cuda:0)             dm-haiku 0.0.13     (pinned down from 0.0.17)
atomworks 2.2.1                 biotite 1.6.0        toolz 1.1.0
checkpoints                     complexa.ckpt 2.8 GB + complexa_ae.ckpt 3.9 GB
```

Reproduce with the scripts in `setup/`, in order: `wsl_setup.sh`, `wsl_download.sh`,
`wsl_build_full.sh`, `wsl_fix_haiku.sh`, `wsl_trka_smoke.sh`, `wsl_collect.sh`.

Two scripts in `setup/` are dead ends kept for the record, not part of the working sequence:
`wsl_build_proper.sh` (the `--minimal` build, which cannot run generation — see section 2) and
`wsl_add_cpu_jax.sh` (the CPU-JAX attempt, which only moved the failure from `jax` to `haiku`).

Generated structures and metrics are in `output/`.

---

## 6. What this does NOT show

No ipAE, no pLDDT, no scRMSD, no success rate, no point on a success-vs-compute curve. Those all
require the AF2 evaluation stage, which was deliberately disabled here. This establishes only that
generation runs, what it costs, and that the hardware ceiling is real.

The natural next step, if wanted, is one AF2 evaluation of these two structures to measure whether
the scoring stage fits in the remaining VRAM — which, given generation alone peaked at 96.4 %,
it very likely does not.

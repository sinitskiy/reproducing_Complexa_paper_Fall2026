# Local execution: TrkA smoke test on Apple Silicon (MPS blocked, CPU SUCCEEDED)

Run on the project laptop, 2026-09-29. Same purpose as the reference session's local-execution
phase: not to plan the pipeline, but to actually try running part of it, and log what really
happens. This machine is architecturally different from the reference laptop — no NVIDIA GPU
exists here at all, so "does CUDA work" isn't the question; the question is whether *anything*
in this pipeline runs on Apple Silicon.

**Result: generation runs — on CPU. The Metal (MPS) backend does not, and cannot without
changing the model's numerics.** Two TrkA binder complexes were generated in 88.43s on the CPU
backend. The MPS backend failed with a real, load-bearing float64 incompatibility, not a
packaging issue.

---

## 0. Host, stated plainly

| | This run | Reference run (2026-09-28) |
|---|---|---|
| Machine | MacBook Pro, Apple M4 Pro, 24 GB unified memory | Windows 11 laptop, RTX 4060 Laptop GPU, 8 GB VRAM |
| GPU vendor | Apple Silicon (no CUDA device exists, ever) | NVIDIA (blocked by Windows packaging, not by hardware) |
| Working backend found | CPU (Lightning `accelerator="cpu"`) | CUDA under WSL2 (`accelerator="gpu"`) |
| Disk used (clone + venv + uv cache + checkpoints) | 8.9 GB repo/venv + 3.2 GB uv cache + 6.6 GB checkpoints ≈ **18.7 GB** | not reported |

This is the same distinction the source protocol document draws explicitly: an Apple Silicon
laptop has no CUDA device *at all* — this is not a driver or packaging problem that a different
runtime (WSL2, Docker) can route around, because there is no NVIDIA GPU to route to.

## 1. What actually installed (better than the reference's Windows experience)

Contrary to expectation, **every Python dependency installed cleanly on macOS/arm64** — the
opposite of the reference run's Windows experience, where `mdtraj`, `scipy`/`numpy` pins, and
`cpdb-protein` all hard-blocked native Windows install:

| Package | Windows (reference) | macOS/arm64 (this run) |
|---|---|---|
| `torch` | CUDA build only; CPU-only `torch==2.1.0+cpu` present, `cuda_available=False` | plain PyPI wheel (`torch==2.14.0`); **MPS available: True, MPS built: True** |
| `cpdb-protein==0.2.0` | sdist-only, needs MSVC 14+ (admin install) | built from source with Xcode Command Line Tools' clang, no issue |
| `mdtraj==1.10.2` | no Windows wheel until 1.11.1 | installed without incident |
| `jax` | `jax-cuda12-plugin`/`pjrt` have no Windows wheel tags at all | CPU jax installed from plain PyPI (landed on `jax==0.11.2`, `CpuDevice(id=0)`) |
| `torch_scatter`/`torch_sparse`/`torch_cluster` | (not reached) | **no macOS/arm64 prebuilt wheels exist** (upstream only ships prebuilt wheels for `torch-2.7.0+cu126` via `data.pyg.org`); built from source against the local torch install in ~42s / ~2min respectively, using `--no-build-isolation` (plain `uv pip install` fails: `ModuleNotFoundError: No module named 'torch'` inside the build sandbox, because the build script imports torch directly and isolated builds can't see the already-installed one) |

`proteinfoundation.search` — the module the reference run identified as importing `jax` (via
`SequenceHallucination`) **unconditionally at load time, regardless of `search.algorithm` or
`reward_model`** — imports cleanly here. Verified directly: `python -c "import
proteinfoundation.search"` succeeds. Confirms the reference's read of that import chain; this
host simply has no trouble satisfying it, because plain CPU jax is a normal PyPI wheel on
macOS/arm64, unlike CUDA jax on Windows.

## 2. The real blocker: two hardcoded CUDA-only points in the shipped code

Neither of these is a packaging gap. They are literal source-code choices in the version of
the repo cloned for this run (`git clone https://github.com/NVIDIA-BioNeMo/Proteina-Complexa` —
see §5 for what that URL actually resolves to now):

1. `src/proteinfoundation/generate.py:52` (also `filter.py:54`, `partial_autoencoder/inference.py:106`):
   `assert torch.cuda.is_available(), "CUDA not available"  # Needed for ESMfold and designability`
   — asserted unconditionally in `setup()`, run at the top of every `generate`/`filter` invocation
   regardless of whether ESMfold or designability metrics are actually requested.
2. `src/proteinfoundation/generate.py:651-653`: `L.Trainer(accelerator="gpu", devices=1, ...)`
   — Lightning's `"gpu"` accelerator specifically means CUDA; it does not fall back to any other
   backend.

Neither point is reachable by any environment/dependency fix — the CLI's own `--help` text says
so directly: `"Complexa Binder Design Pipeline - Single GPU execution"`. This is a stronger,
more clear-cut blocker than anything in the reference run: their blockers (JAX-CUDA-on-Windows,
8 GB VRAM ceiling) were properties of *that OS/driver combination* and were worked around by
switching runtime (WSL2) on the *same* GPU. Here there is no GPU to switch to — the fix requires
the vendor's own code to support a non-CUDA accelerator, which, as shipped, it does not.

**Patch applied** (full diff: [`setup/mac_03_cuda_to_mps.patch`](setup/mac_03_cuda_to_mps.patch)):
commented out the assert, changed `accelerator="gpu"` → `accelerator="mps"`. This is a real
source-code patch, not a config override — flagged clearly here and in the setup scripts. No
other file was touched.

## 3. Attempt 1: `accelerator="mps"` — fails on a genuine Metal limitation

With the patch applied, Lightning accepted the device: log shows `GPU available: True (mps),
used: True`. The run reached the actual model — checkpoint loaded, dataloader built, the
flow-matching forward pass began — and failed **inside the neural network forward pass**, not at
device selection:

```
File ".../nn/feature_factory/seq_feats.py", line 393, in _get_sidechain_angles
    coords = batch["coords"].double()  # [b, n, 37, 3]
TypeError: Cannot convert a MPS Tensor to float64 dtype as the MPS framework doesn't support
float64. Please use float32 instead.
```

This is a **real, load-bearing limitation of Apple's Metal Performance Shaders backend**: MPS has
no float64 support at all, in any PyTorch version, and the side-chain angle feature computation
in `seq_feats.py` requires double precision. Full log: [`output/mps_attempt_log.txt`](output/mps_attempt_log.txt).

Fixing this would mean patching the model's numerics (replacing `.double()` with `.float()` at
every call site that touches an MPS tensor), which changes floating-point precision inside the
actual generative model — a correctness-affecting change this run does not attempt to validate.
Reported as a genuine blocker, not patched further.

Peak process RSS sampled every 2s before the crash: **~3.00 GB** (`ps -o rss`, sampled while the
forward pass was in flight; not a full-run peak since the process errored partway through the
first sample). See [`output/mem_samples_mps_attempt_rss.csv`](output/mem_samples_mps_attempt_rss.csv).

## 4. Attempt 2: `accelerator="cpu"` — SUCCEEDS

Same patch file, `accelerator="mps"` → `"cpu"` (float64 is fine on CPU). Same command otherwise
(`task_name=33_TrkA`, `search.algorithm=single-pass`, `reward_model=null`,
`refinement.algorithm=null`, `dataloader.batch_size=1`, `nres.nsamples=2`, default seed 5).

**Result: 2 PDB complexes generated, exit 0.**

| Quantity | Measured |
|---|---|
| Total generation time | **88.43s** for 2 samples (`timing_0.csv`) — CLI-reported wall time 93.6s / 97.9s incl. overhead |
| Time per sample | **44.2 s/sample** |
| Peak process RSS (unified memory, not discrete VRAM) | **~3.42 GB** |
| Complex sizes generated | 154 and 206 residues total — **identical** to the reference run's TrkA outputs |
| Exit status | 0, 2 PDB files |

### Outputs verified

| File | Chain A (target) atoms | Chain B (binder) atoms |
|---|---|---|
| `job_0_n_154_id_0_single_orig0.pdb` | 782 | 421 |
| `job_0_n_206_id_0_single_orig0.pdb` | 782 | 831 |

Chain A atom count (782) is identical across both files, as expected — same TrkA target crop
(`X282-382`) in both. **The job names (`n_154`, `n_206`) exactly match the reference run's
output filenames.** Because both runs used the same default seed (5) and the same
`(task_name=33_TrkA, nsamples=2, binder_length=[50,120])` sampling config, the two runs drew the
same binder lengths from `UniformInt` — a genuine, incidental cross-check that the generation
config was reproduced faithfully, independent of hardware or OS. Self-generated sequences
present in the `aatype` column of `rewards_search_binder_local_pipeline_0.csv`, consistent with
this model not requiring a separate redesign step.

### CPU vs the reference's CUDA/WSL2 result

| | This run (CPU, M4 Pro) | Reference (CUDA, RTX 4060 Laptop via WSL2) |
|---|---|---|
| s/sample | **44.2 s** | 106.5 s |
| Peak memory | ~3.4 GB unified | 7896 / 8188 MiB (96.4%) dedicated VRAM |

CPU inference on this Apple Silicon chip was **~2.4x faster per sample** than CUDA inference on
the reference's laptop GPU, for this specific configuration (single 160M-parameter model, batch
size 1, no reward model, no search). This is a genuinely surprising real measurement, not an
estimate — plausible given the small model size, Apple's Accelerate-backed CPU matmul, and the
complete absence of PCIe host↔device transfer overhead that a discrete-GPU path pays on every
step. It should **not** be read as "CPU beats GPU generally" — it says CPU beats *this particular
memory-constrained laptop GPU* on *this particular small model and batch size*; it says nothing
about throughput at the batch sizes an actual search run would use (batch 16-64), where GPU
parallelism would very likely reverse this.

Full log: [`output/cpu_run_log.txt`](output/cpu_run_log.txt). Memory trace:
[`output/mem_samples_cpu_rss.csv`](output/mem_samples_cpu_rss.csv).

## 5. Does running AGENTS.md's instructions reveal the source paper? — re-confirmed, independently

`AGENTS.md` names the clone URL as `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. That URL was
cloned directly for this run (`git clone --depth 1 https://github.com/NVIDIA-BioNeMo/Proteina-Complexa.git`,
no redirect override) and it succeeded. The README's first line, verified by direct read of the
cloned file:

> `# Scaling Atomistic Protein Binder Design with Generative Pretraining and Test-Time Compute (ICLR 2026 Oral Paper)`

with full author list and links to the paper. **This independently reproduces the reference
run's finding** — a second, separate clone, on different hardware, a day later, same result.
Blinding is unachievable as the task is written; this is a property of the task (`AGENTS.md`
itself instructs cloning this exact repo), not of the agent or the operator's discipline.

One new, minor wrinkle this run surfaced that the reference run did not report: the repo's own
**installation instructions** (`README.md`, "Option 1: UV Environment") give a *different* clone
URL — `git clone https://github.com/NVIDIA-Digital-Bio/Proteina-Complexa` — implying the GitHub
org was renamed from `NVIDIA-BioNeMo` to `NVIDIA-Digital-Bio` at some point after `AGENTS.md` was
written. The old URL still resolves (GitHub's automatic org-rename redirect), so this does not
change the finding, but it means the exact clone command in `AGENTS.md` is now stale, one more
small, independently-checkable fact worth recording.

## 6. Known gaps / what this does not show

Same limitation as the reference run, for the same reason: no ipAE, pLDDT, scRMSD, success rate,
or point on a success-vs-compute curve. Those require the AF2 evaluation stage
(`metric.binder_folding_method=colabdesign`), which needs the AF2 community-model weights —
not downloaded for this run (deliberately: this smoke test mirrors the reference's
generation-only scope, `reward_model=null`, `refinement.algorithm=null`). Whether AF2 folding via
`colabdesign`/JAX can run on this Metal/CPU host at all is **untested** and should not be assumed
either way from what's here — the MPS float64 failure was in the *generative* model's own
side-chain feature code, not in AF2/colabdesign, so it does not directly predict colabdesign's
fate on MPS.

Also untested: `filter.py` and `partial_autoencoder/inference.py`, which contain the identical
`assert torch.cuda.is_available()` pattern — patched in `generate.py` only, since that is all this
smoke test exercises.

## 7. Reproducing

```
bash setup/mac_00_probe_hardware.sh
bash setup/mac_01_build_env.sh   <path-to-fresh-clone>
bash setup/mac_02_download_ckpts.sh <same-path>
patch -p1 -d <same-path> < setup/mac_03_cuda_to_mps.patch   # then hand-edit accelerator="cpu" for attempt 2
bash setup/mac_04_run_smoke_test.sh <same-path>
```

The repo clone, `.venv`, and `.uv-cache` (8.9 GB + 2.4 GB + 3.2 GB) are excluded from this
directory, same policy as the reference run's excluded 235 MB clone. Re-clone
`https://github.com/NVIDIA-BioNeMo/Proteina-Complexa` to rerun.

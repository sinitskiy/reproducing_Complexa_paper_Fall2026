# Subtask 1.0, and everything for 1.1–1.3 that does not need the cluster

Jiahe Cao, 2026-10-14. Nothing here has been pushed.

**What this is.** 1.0 asked for one shared install recipe. 1.1–1.3 are runs, and runs need a GPU on Explorer, which this machine does not have. So this package is the whole of 1.0, plus every part of 1.1–1.3 that could be built and *verified* off-cluster — with an explicit list at the end of what is left and who has to be at a terminal to do it.

Three things were found while building it that change what the §1 runs should do. They are in **Findings** below rather than buried in a script.

---

## Layout

```
install/   00_bootstrap.sbatch           miniconda, the four clones, shared AF2 params, TM-align
           01_install_bindcraft.sbatch
           02_install_boltzdesign1.sbatch
           03_install_alphadesign.sbatch  the hard one
           04_record_versions.sbatch      the §2.5 / R8 environment record
           05_install_scoring_stack.sbatch  ProteinMPNN + dl_binder_design, both pinned
           06_fix_torch_cu128.sbatch       torch built for CUDA 13 against a 12.8 driver
           07_fix_haiku_pin.sbatch         FAILED; kept as the record of why
           08_fix_haiku_nodeps.sbatch      the one that worked: dm-haiku 0.0.13 --no-deps
           09_install_af2_evaluator.sbatch the evaluator env, with the PyRosetta deviation
           10_patch_alphadesign_binder_size.sh  upstream x[50] hardcode; login node, no GPU
           11_wait_for_pyrosetta_mirror.sbatch  superseded by 12; kept as the record
           12_fix_cert_and_install_pyrosetta.sbatch  east mirror + the intermediate it omits
           13_pin_numpy_for_jaxlib.sbatch   numpy 1.26.4 and dm-haiku 0.0.13
           14_fix_biopython_scopdata.sh    Bio.Data.SCOPData, removed in 1.80
           15_fix_cudnn_for_jaxlib.sbatch  AF2 was on CPU; cuDNN 9 -> 8.9.7.29
           16_patch_bindcraft_pyrosetta_mirror.sh  written, NOT applied; see its header
           17_fix_boltzdesign_homodimer_msa.sh  one MSA per sequence, not per chain
           18_patch_dl_interface_multichain.sh   hold ALL target chains, not just one
           19_relabel_target_chains.py     13 of 19 targets need the binder to sort first
configs/   fix_target_config_paths.py    repoints all 57 configs at a real directory
           upstream/                     the week-3 configs, generators and wrappers
runs/      10_precompute_msa.sbatch       BoltzDesign1's MSA, on a CPU node, before any GPU
           20_run_baseline.sbatch         one tool on one target, with a cap that binds
           30_score_designs.sbatch        cif->pdb, ProteinMPNN 8 seqs, AF2 initial guess
           submit_phase2.sh               BoltzDesign1 + AlphaDesign, minus VEGFA
analysis/  extract_week4_complexa_arm.py  lifts week 4's curves into the merge table
           collect_baseline_results.py    raw design counts; never unique successes
           cif_to_pdb.py                  Boltz mmCIF -> PDB, binder first, both layouts
           normalize_pdb_chains.py        binder -> chain A, decided by sequence
           score_and_cluster.py           the success rule and the registered collapse
           TrkA_arms.csv  IFNAR2_arms.csv  VEGFA_arms.csv  checkpoint_grid.csv
```

The numbering is chronological, not a dependency order: `06`–`08` and `10`–`13` are repairs
written after a run failed, and each one's header says what it is repairing. `07` and `11`
failed and are kept anyway — `07` is the evidence for why `08` and `13` pin one package at
a time with `--no-deps` instead of letting the resolver move jax, and `11` is the record of
what was tried before anyone noticed `pyrosetta_installer` ships a second mirror.

## Order

```
sbatch install/00_bootstrap.sbatch              # measured: 313 s, incl. the 5.3 GB AF2 download
sbatch install/01_install_bindcraft.sbatch      # these three can run in parallel after 00
sbatch install/02_install_boltzdesign1.sbatch
sbatch install/03_install_alphadesign.sbatch
sbatch install/05_install_scoring_stack.sbatch  # independent of 01-03
python3 configs/fix_target_config_paths.py \
    --structures-root /scratch/$USER/complexa_week5/targets/structures/proteina_complexa_bundled \
    --baselines-root  /scratch/$USER/complexa_week5/baselines
sbatch install/04_record_versions.sbatch        # on a GPU node, commit the output
bash   runs/submit_phase2.sh                    # MSAs + BoltzDesign1 + AlphaDesign
sbatch runs/20_run_baseline.sbatch bindcraft TrkA
python3 analysis/collect_baseline_results.py --root /scratch/$USER/complexa_week5 --out-dir .
```

Chain them with `--dependency=afterok:<jobid>` rather than waiting at a terminal. That is not just convenience: when the first attempt failed at `conda create`, `afterok` cancelled the version-record job and all three GPU runs automatically, so three failed installs cost **zero GPU seconds**.

Everything up to `04_record_versions` is shared and should be run **once, by one person**. Four people building four environments makes a difference between targets indistinguishable from a difference between operators, and Q3 and Q6 are precisely the cross-target questions.

Install costs nothing against the budget: `EVALUATION_PROTOCOL.md` §2.2 excludes weight downloads, environment builds and container pulls.

---

## What each install step is working around

Each of these came from reading the tools' own install scripts at the pinned commits, not from memory.

**A private Miniconda under `/scratch`, not `module load miniconda3`.** `install_bindcraft.sh` hardcodes `source ${CONDA_BASE}/bin/activate ${CONDA_BASE}/envs/BindCraft`, where `CONDA_BASE` comes from `conda info --base`. With a module-loaded system conda that directory is read-only; and if the site redirects `conda create` to `~/.conda/envs`, the env lands where the next line does not look. Owning `CONDA_BASE` makes every assumption in both install scripts hold with **no patching**. `00_bootstrap` asserts `conda info --base` equals the expected path and refuses to continue otherwise, because the failure is otherwise 40 minutes downstream.

**`~/.boltz` symlinked onto `/scratch` before BoltzDesign1's setup runs.** `setup.sh` hardcodes `Path('~/.boltz')` for several GB of weights and `boltzdesign.py` reads the same path at run time, so one symlink fixes both. `02_install_boltzdesign1` refuses to run if it is missing rather than discovering a home-quota failure three GB in.

**One AF2 parameter download — but only AlphaDesign can use it.** BindCraft's installer and alpha-design's `download_params.sh` fetch the *identical* file from the *identical* URL (`alphafold_params_2022-12-06.tar`, ~5.3 GB), so `00_bootstrap` fetches it once into `shared/af2_params` and `03_install_alphadesign` skips `download_params.sh`.

**Correction, 2026-10-14:** an earlier draft of this file claimed that saves two downloads. It does not. Reading `install_bindcraft.sh` again at the pinned commit, its parameter stage is unconditional — `wget -O "${install_dir}/params/alphafold_params_2022-12-06.tar"` with no skip check — so **BindCraft downloads its own 5.3 GB copy regardless**. Avoiding that would mean patching its installer or pre-symlinking `BindCraft/params`, and neither is worth the risk of breaking an install to save disk that is not scarce (365 TB free on `/scratch`) or budget that is not charged (§2.2). So: one shared copy that AlphaDesign uses, one private copy that BindCraft insists on. Real saving is one download, not two.

**`novobench`.** alpha-design's README lists it as a required second checkout and our week-3 baseline notes omit it. Without it the failure appears as an import error at run time rather than at install time.

**JAX pinned *after* the editable installs, not before.** alpha-design's `setup.py` asks for `"alphafold @ git+...@v2.3.1"` alongside an unpinned `"jax[cuda12]"`. Pinning first just gets clobbered by the resolver — which is exactly the week-4 failure in `runs/2026-10-07-opus5/.../jobs/cpu08_repair_env.sbatch`, where installing atomworks after the build wiped a pinned jax 0.4.29 and needed a repair job. Here the pin does not even exist to clobber, so `03_install_alphadesign` installs, then pins, then verifies the import chain, and **exits non-zero rather than leaving a half-built env** that would fail on a GPU node and burn an allocation.

**Everything builds on a CPU node.** The login node SIGKILLs `python -m venv` (observed 2026-10-06). Partition `short` is CPU-only and allows two days.

**PyRosetta needs no credential.** BindCraft installs it from `west.rosettacommons.org` with a plain `--find-links` URL and no login; I tested the endpoint and it returns HTTP 200 with the cp310 wheels listed. BoltzDesign1 uses `pyrosetta-installer`. Both just need outbound internet from the build node, which CPU nodes have.

---

## Findings

### 1. The 13.2 vs 26.74 GPU-hour discrepancy is a double count, and it is reproducible

Week 4 reports its spend two ways: the analysis says **13.2 GPU-hours summed over cells**, the run README says **26.74 GPU-hours across 68 jobs**. Reconciling them from `curve_points_corrected.csv`:

| basis | total |
|---|---:|
| sum over 30 cells (target × method × category) | **26.4229 GPU-h** |
| sum over 15 units (target × method) | **13.2131 GPU-h** |
| ratio | **1.9998** |

The `mpnn` and `self` rows for the same (target, method) differ by **at most 1.23 seconds** of cumulative spend. They are not two runs; they are one generation run scored two ways. So **13.2 is the correct per-arm total** and the 30-cell sum double-counts.

The trap is that 26.42 lands within 1.2% of the README's independently-measured 26.74 from `sacct`. Anyone reconciling the two could conclude the 30-cell sum is corroborated by Slurm. It is not — they agree by coincidence, on different bases (`sacct` covers all 68 jobs including CPU-only and failed ones).

This matters for 1.4 directly: if the baseline spend is summed over a scoring grid rather than over arms, the comparison is off by the number of scoring categories. Worth telling Kinshuk before he builds the accounting on top of either figure.

### 2. AlphaDesign cannot express VEGFA's hotspots unambiguously

`AGENTS.md` gives VEGFA as chains **V14–107, W14–107** with hotspots **W81, W83, W91**. The three tools encode that differently:

| tool | field | value | chain carried? |
|---|---|---|---|
| bindcraft | `target_hotspot_residues` | `W81,W83,W91` | yes, prefixed |
| boltzdesign1 | `contact_residues` + `constraint_target` | `81,83,91` + `W` | yes, separately |
| alphadesign | `target_index` | `81:83:91` | **no** |

**Verified against the coordinates on 2026-10-14, not inferred from the configs.** Parsing `1bj1_cropped.pdb` on the cluster and asking which chains contain each hotspot residue number:

```
VEGFA   chains in pdb: ['V', 'W']
        81 -> ['V', 'W']    83 -> ['V', 'W']    91 -> ['V', 'W']
TrkA    chains in pdb: ['X']      294/296/333 -> ['X'] each
IFNAR2  chains in pdb: ['A']      45/73/75/77/89/91 -> ['A'] each
```

So the ambiguity is real: each VEGFA hotspot number exists in both monomers of the homodimer. BindCraft resolves it by carrying the chain inside the hotspot string (`W81,W83,W91`); BoltzDesign1 resolves it with a separate `constraint_target: "W"` field. **AlphaDesign has neither** — a bare `81:83:91` and no chain field in its config or its wrapper — so the run would target an unknown epitope, possibly the wrong monomer.

*(My first pass flagged all three tools as ambiguous. That was a false positive from my own check, which stripped the chain letter before matching. Only AlphaDesign is actually affected.)*

**So AlphaDesign on VEGFA is not being run.** `runs/submit_phase2.sh` submits AlphaDesign for TrkA and IFNAR2 and skips VEGFA with the reason recorded inline. "AlphaDesign cannot be run on VEGFA as specified" is an honest result; a design count against an unknown epitope is not. Fixing it properly means deciding how to express a chain-qualified hotspot to `alphadesign.binder_inputs`, which is a change to a group file.

### 3. There is no shared preprocessing cache, so §2.2's exclusion is currently unjustified

`EVALUATION_PROTOCOL.md` §2.2 excludes target preprocessing from the compute budget, and states the reason explicitly: it is "computed **once per target and reused by every arm** from a shared read-only cache."

No such cache exists. There is no MSA artifact anywhere in the repository — no `.a3m`, no mmseqs output. The only template-related file in the week-4 run is `jobs/cpu15_templates.sbatch`, a diagnostic that *checks whether* target templates exist, and **its output is not archived**, so even the answer it found is unavailable.

Meanwhile BoltzDesign1 with `use_msa=true` POSTs to `https://api.colabfold.com` at run time, from inside the vendored `boltz` package (`main.py:530`, `data/msa/mmseqs2.py:27,46`) where its own CLI cannot redirect it.

So as things stand, each arm would compute its own preprocessing, and the exclusion has no basis — preprocessing would have to be **charged per arm**, which changes the accounting 1.4 is defining. `runs/10_precompute_msa.sbatch` is the first half of fixing that; the second half needs a decision, noted in the script.

---

### 4. What only showed up once it actually ran on Explorer

Added 2026-10-14, after staging the files and submitting the chain. None of this is visible from reading the repository, and two of them stop the installs dead.

**TM-align is not installed and no module provides one.** `module -t avail` has no tmalign/usalign/tmtools entry and there is nothing under `/shared/*/tmalign*`. This is a hole I put there: `CLUSTERING_PREREGISTRATION.md` (2.1) registers single linkage at TM-score ≥ 0.5 as the duplicate-collapse rule, and R8 (2.2) requires the alignment binary's version string to ship with any count derived from it. Neither is possible without the binary, and `04_record_versions.sbatch` only *warned* about it. `00_bootstrap.sbatch` now downloads and compiles it, and writes `shared/tool_versions.txt`.

**`run_alphadesign.py` never passes `--param_path`.** Reading the wrapper: it accepts only `--alphadesign-repo` and `--target`, builds a `binder_inputs` command and a `template_binder_simple.py` command, and the AF2 parameter path appears in neither — although alpha-design's own README lists it as required for the design script. This is the second omission in the week-3 AlphaDesign prep, after the missing `novobench` checkout. `20_run_baseline.sbatch` exports `AF_PARAMS`, which is as far as a run script can honestly go; a `--param_path` passthrough is a one-line change to a group file and belongs in a reviewed commit.

**Current Miniconda refuses to create an environment until Anaconda's Terms of Service are accepted.** All three installs failed within 12 seconds of reaching their `conda create` line:

```
CondaToSNonInteractiveError: Terms of Service have not been accepted for the
following channels. Please accept or remove them before proceeding:
    - https://repo.anaconda.com/pkgs/main
    - https://repo.anaconda.com/pkgs/r
```

This bites BindCraft's `install_bindcraft.sh` and BoltzDesign1's `setup.sh` as much as our own script, because all three call `conda create` with the default channels. **Accepting a Terms of Service is the account owner's decision, not something a script or an assistant should do on their behalf**, so the fix here is to not need it: `~/.condarc` is set to

```
channels:
  - conda-forge
channel_priority: strict
```

conda-forge carries everything these three environments need, it is the conventional channel for scientific Python, and `repo.anaconda.com` is then never contacted. `03_install_alphadesign.sbatch` additionally passes `--override-channels -c conda-forge` explicitly. If someone later prefers to accept the ToS instead, that is a one-line `conda tos accept` and their call to make.

Worth noting what the dependency chain did when this happened: `--dependency=afterok` cancelled the version-record job and all three BindCraft runs automatically. **Three installs failed and zero GPU seconds were spent.** That is the chain working as intended rather than a happy accident.

**Scoring the designs needs two more repositories that nobody has listed.** §1 says to "score it through the same AF2 pipeline the Complexa runs use". Reading what that pipeline actually is, in `runs/2026-09-29-sonnet5-xhigh-v2/evaluation/`:

- `af2_initial_guess_eval.py` is a subprocess wrapper around **`nrbennet/dl_binder_design`**'s `af2_initial_guess/predict.py` — that repo is what supplies "an AlphaFold2-based predictor with target templating and initial-guess initialization", which is what `AGENTS.md` step 2 requires. It is not installed, not cloned, and appears in no subtask.
- `mpnn_redesign.py` is a subprocess wrapper around **`dauparas/ProteinMPNN`** at commit `8907e667`, for `AGENTS.md` step 1's eight redesigned sequences per candidate. Also not installed and not listed.

The AF2 parameters are fine — the shared download includes all five `params_model_*_multimer_v3.npz`, which is what AF2-multimer needs.

**So §1 as scoped produces designs, not comparable numbers.** Getting from one to the other needs the two repos above plus the folding compute, and that is a separate piece of work from installing the three generators. This is worth saying plainly in the week-5 report rather than discovering it at analysis time: *the baseline runs can complete and still leave the six blocked questions blocked*, because scoring is downstream of them and its infrastructure does not exist yet.

The alternative path is Proteina-Complexa's own evaluation code, which is what week 4 actually used. That means cloning `NVIDIA-BioNeMo/Proteina-Complexa` (public) and rebuilding the environment week 4 spent hours on, including the JAX pin that needed a repair job. Either way it is not free.

**And the first path is now measured, not estimated: it does not build.** `05_install_scoring_stack.sbatch` cloned both repos fine and then failed at `conda env create -f include/af2_binder_design.yml`:

```
tensorflow 2.21.0 would require tensorflow-base ... which requires
  libtensorflow_cc ... which requires
    libjpeg-turbo >=3.2.0,<4.0a0, which conflicts with any installable
    versions previously reported.
FATAL: AF2 evaluator environment build failed
```

The environment file is from a 2023 repository that assumed the Anaconda default channels and a 2022-era TensorFlow/JAX stack; on conda-forge the solve is unsatisfiable. Three ways forward, none of them mine to pick:

1. **Accept the Anaconda ToS and retry on the default channels.** The yml was written against those, so it may well solve there. This is the account owner's decision, which is why it has not been done.
2. **Relax the pins.** Cheap, and wrong for this particular environment: §1 of the protocol requires each arm to declare its predictors in writing, and the evaluator is the one component every arm is compared through. Silently floating its dependencies is the opposite of that.
3. **Use Proteina-Complexa's own evaluation**, as week 4 did, and accept rebuilding that environment.

Also worth fixing when someone picks this up: **dl_binder_design has no pinned commit anywhere in this project.** `05_install_scoring_stack.sbatch` takes the default branch tip and says so in its log, which is the honest placeholder, not an answer. *(Done on 2026-10-15 — pinned at `cafa3853`; see "Resolved 2026-10-15" below.)*

**And underneath the solver conflict there is a harder requirement.** `dl_binder_design`'s README, on both of its environments:

> Both of these environments require PyRosetta which requires a license that is free to academics [...] Your `~/.condarc` should look something like this:
> ```
> channels:
> - https://USERNAME:PASSWORD@conda.graylab.jhu.edu
> ```
> If you do not provide this USERNAME and PASSWORD, you will get a CondaHTTPError

So the evaluator's own install path wants **a PyRosetta licence username and password written into `~/.condarc`**. That is a credential, and handling credentials is not something a script or an assistant should do on someone's behalf — **this is left entirely to Jiahe**, including whether to register for the academic licence at all.

Note that the solver conflict above fired *before* that channel was ever reached, so the two problems are independent: even with credentials in place, `af2_binder_design.yml` would still have to solve.

There is a way around it, and it is no longer hypothetical — **it has now worked twice on this cluster, with no credential of any kind**:

- BindCraft installs PyRosetta from `west.rosettacommons.org` over a plain unauthenticated `--find-links` index (tested: HTTP 200, cp310 wheels listed).
- BoltzDesign1's `setup.sh` uses the `pyrosetta-installer` pip package, and its install completed with **`pyrosetta 2026.39+release.49e05e797c`** present and importable.

So one could build the AF2 evaluator environment without the conda PyRosetta package and pip-install it the same way the two generators already do. But that is a **deviation from the evaluator's declared environment**, and §1 of `EVALUATION_PROTOCOL.md` requires each arm's predictors to be declared in writing, with the evaluator being the single component every arm is compared through. Deviating silently is exactly what that section exists to prevent.

**Net effect on §1 at the time the above was written.** The three generators install and can run; the designs they produce are real. Turning those designs into the three numbers (`ipAE`, complex `pLDDT`, binder `scRMSD`) required an evaluator whose environment either needed a licence credential or needed a documented deviation. Neither was a thing to decide quietly, so §1 was reported as "designs produced, scoring blocked".

#### Resolved 2026-10-15, both halves, and what the resolution costs

Everything above stands as the record of what was actually hit. Both blockers have since been cleared, each in a way that has to be carried forward rather than forgotten.

**The solver conflict: gone, and it was a symptom.** Jiahe accepted the Anaconda Terms of Service for `repo.anaconda.com/pkgs/main` and `pkgs/r` on 2026-10-15, which is option 1 above and was always his call, not a script's. `~/.condarc` was then rewritten to `channels: [conda-forge, nvidia, defaults]` with `channel_priority: flexible`. With `defaults` reachable, `af2_binder_design.yml` solved: `conda env create rc=0`, 6.8 GB. The `libjpeg-turbo` conflict never had anything to do with libjpeg-turbo — it was conda-forge being forced to supply a stack the file was never written against. Worth remembering the next time a transitive pin looks like the problem.

**TensorFlow still had to move to pip, for a different reason.** With `defaults` available the solve succeeded but the *link* step did not:

```
ClobberError: ... path: 'lib/libtensorflow_cc.so', 'include/xla/xla_data.pb.h'
```

conda-forge ships TensorFlow as `tensorflow-base` plus `libtensorflow_cc`, and at 2.21.0 the two claim the same files. That is a packaging defect in the channel, not a version constraint anything here can satisfy, so `09_install_af2_evaluator.sbatch` moves `tensorflow` from the conda dependencies to the pip block. Same package, same version (`tensorflow 2.21.0`), different packaging.

**PyRosetta: the deviation was taken, and it is named in every artefact that touches it.** The licensed `conda.graylab.jhu.edu` channel needs a username and password in `~/.condarc`. Credentials are not something a script or an assistant should handle on someone's behalf, and Jiahe chose the documented-deviation path rather than registering. So `pyrosetta` is commented out of the conda dependencies and installed through `pyrosetta-installer` — the same credential-free route BoltzDesign1's own `setup.sh` already uses on this cluster. Everything else in the environment is unchanged from upstream.

That sentence is not filed once and forgotten. It is in the header of `09_install_af2_evaluator.sbatch`, printed by that job on completion, repeated in `30_score_designs.sbatch`'s header, and written into `scored/scoring_run.txt` next to every number the pipeline produces. The point of §1 is that a reader of the numbers can see what produced them without going to find out, so the deviation travels with the numbers rather than living in a document beside them.

**The evaluator is now pinned.** `dl_binder_design` is fixed at **`cafa3853`** (authored 2024-01-10), which is also the current tip — upstream has not committed since, so pinning changes nothing about what installs and everything about whether the next person gets the same evaluator. `ProteinMPNN` stays at `8907e667`. `05_install_scoring_stack.sbatch` now checks out the pin, verifies `rev-parse` matches, and fails loudly if it does not. This is the one component every arm is compared through, so a baseline scored against a different commit of either repo is not comparable to these numbers — and nothing in the numbers themselves would show it.

**A calibration observation on the TM-score 0.5 threshold, now that TM-align exists.** Running it on two of our own targets:

```
IFNAR2.pdb vs IFNAR2.pdb        TM-score = 1.00000      (sanity check)
IFNAR2.pdb vs 1www_cropped.pdb  TM-score = 0.52058      (IFNAR2 vs TrkA)
                                Aligned length 82, RMSD 3.50, Seq_ID 0.061
```

Two unrelated receptor ectodomains — 6% sequence identity — score **0.52**, above the cut registered in `CLUSTERING_PREREGISTRATION.md`. This is not a defect in the rule: both are small β-sandwich receptor domains, so "same fold" is the structurally correct verdict, and that is exactly what TM-score 0.5 is calibrated to detect (Xu & Zhang 2010 give P = 5.5 × 10⁻⁷ for *non-homologous single-domain* pairs reaching it).

What it does establish is how the resulting numbers should be read. Binders in this benchmark are 50–175 residues, the same size regime as these two domains, so **"unique successes" under the registered rule counts distinct folds, not distinct molecules.** Two binders with the same topology and little sequence in common will merge. That is the intended behaviour — collapsing mode collapse is the point — but a reader who takes "30 unique successes" to mean 30 chemically distinct candidates is reading it wrong. The cluster-size distribution §3.6 also requires is what distinguishes the two, which is a further reason not to report the count alone.

**`channel_priority: strict` has a cost, and BindCraft is where it shows.** AlphaDesign installed in 609 s and BoltzDesign1 in 1590 s, both fine. BindCraft's `conda install` was still solving at 59 minutes with only 11 items in its `site-packages`. Its constraint set is the hardest of the three — `jax>=0.4,<=0.6.0`, `jaxlib>=0.4,<=0.6.0=*cuda*`, `numpy<2.0.0`, `flax<0.10.0`, `cuda-nvcc`, `cudnn` and about twenty more, all of which the upstream script expected to resolve across `defaults` + `conda-forge` + `nvidia` with flexible priority. Restricting it to conda-forge alone and adding strict priority narrows the feasible set considerably.

`flexible` was tried next and did not help either: 25 minutes in, `site-packages` was still at 11 items.

Querying conda-forge directly says why it is slow rather than impossible. Its jaxlib CUDA builds for Python 3.10 inside the `<=0.6.0` window are old ones like `0.4.1 cuda112py310hf0bc174_201`; everything recent is `cuda129_py311`–`py314` at 0.9.x. So a solution exists, but the feasible region is a narrow corner of a very large space, and BindCraft asks for `numpy<2.0.0`, `flax<0.10.0`, `cuda-nvcc`, `cudnn` and about twenty more at the same time.

**So the remaining lever is the one that needs permission.** `install_bindcraft.sh` was written and tested against `defaults` + `conda-forge` + `nvidia`; restricting it to conda-forge alone is what made the solve intractable. Accepting the Anaconda ToS and letting it use the channels it expects is the change most likely to work first time — and it is Jiahe's call, not a script's.

**Two dependency faults that only a GPU node could expose.** The first three run attempts died in seconds on import and argument errors; once those were fixed the runs reached the GPU and failed on something real.

*BoltzDesign1 — torch built for the wrong CUDA.* It got as far as `Using device: cuda:0`, loaded ProDy, and died loading the Boltz checkpoint:

```
RuntimeError: The NVIDIA driver on your system is too old (found version 12080).
```

pip had resolved `torch 2.14.1`, built against CUDA 13.0; the driver reports CUDA 12.8. **Week 4 already recorded this exact property of the cluster** in `runs/2026-10-06-smoke-h200/build_torch_env.sbatch`: *"Driver 570.86.15 reports CUDA 12.8, so take the cu128 wheels rather than the default index."* It was missing from the baseline recipe only because BoltzDesign1's `setup.sh` chooses its own torch. Fixed by `06_fix_torch_cu128.sbatch`.

*AlphaDesign — pinning one package left its peers mismatched.* The install verified cleanly, then the first run died at:

```
haiku/_src/dot.py:44   take_current_trace = jax.core.take_current_trace
AttributeError: module 'jax.core' has no attribute 'take_current_trace'
```

`jax.core.take_current_trace` is a newer JAX API. `setup.py`'s unbounded `jax[cuda12]` installed jax 0.6.2 plus a contemporaneous dm-haiku; step 5 then pinned JAX back to 0.4.29 for this driver and **left dm-haiku where it was**.

This is week 4's `cpu08` repair one layer deeper, and the general form is worth putting in the brief: **an unbounded dependency cannot be repaired by pinning a single package afterwards.** The whole co-dependent set — jax, jaxlib, dm-haiku, chex, optax, alphafold — has to be pinned together, which is a change to the brief rather than to a run script. `07_fix_haiku_pin.sbatch` tries the contemporaneous dm-haiku releases and verifies the whole import chain, reporting failure rather than leaving a broken environment for a GPU node to discover.

**AlphaDesign: five rounds, five distinct root causes, and the last one is inside upstream's own code.** Reported here as blocked rather than pursued further, because continuing costs allocation for the least informative of the three tools.

| round | failure | fix |
|---|---|---|
| 1 | `unrecognized arguments: --param-path` | my run script passed a flag the wrapper does not accept — removed |
| 2 | `unknown option --sequence` | **off-by-one in the group's `run_alphadesign.py`**: `template[:1] + args + template[2:]` drops the script path and keeps the literal `"{binder_input_args}"` placeholder. Correct is `[:2] + args + [3:]` |
| 3 | `jax.core has no attribute 'take_current_trace'` | dm-haiku too new for the pinned jax 0.4.29 |
| 4 | `jax has no attribute 'linear_util'` | pinning dm-haiku let pip pull jax back to 0.6.2 — fixed with `--no-deps` plus a re-pin; **dm-haiku 0.0.13 is the compatible version** |
| 5 | `FileNotFoundError: ./params/params_model_1_ptm.npz` | the missing `--param_path` passthrough, made visible. Worked around with `ln -s shared/af2_params alpha-design/params` |
| 6 | `IndexError: size of axis is 186 but boolean axis is 151` | **upstream's own `binder_inputs` emits two mutually inconsistent arguments** |

Round 6 is the one that stops it. The arithmetic is exact: TrkA's target chain X is 101 residues, the config's `binder_size` is 85, and `binder_length_range_source` is `[50, 120]`.

```
101 + 85 = 186     the array alphadesign/initialization.py:62 is indexing
101 + 50 = 151     the boolean mask it is indexing with
```

`binder_inputs` emitted `--sequence <101aa>:x[50]` using the range minimum while `--init_sequence` was built from `binder_size` 85. The two disagree before alpha-design ever gets to design anything, and both come out of upstream's own argument generator, not our wrapper.

**That is four separate defects in the week-3 AlphaDesign prep** — missing `novobench`, missing `--param_path`, the wrapper's slicing bug, and no `params/` directory — **plus an upstream inconsistency underneath them.** Combined with Figure 7 showing AlphaDesign at essentially zero unique successes, the honest recommendation is to drop it from §1 and say so, rather than spend a GPU allocation on a tool that cannot currently express a binder length consistently.

**Login-node limits bite conda too.** A `conda create` run interactively on the login node to test the fix was `Killed` with rc=137 while solving — the same limiter that SIGKILLs `python -m venv`. Environment creation has to happen inside a batch job, which is where all of these scripts already put it.

**The repository is private, so nothing can be cloned onto the cluster.** The three tool repos are public and the cluster clones them directly, but our own `baselines/` and `targets/structures/` had to be staged — downloaded locally with existing credentials and copied up, 88 files and 3.0 MB. **No token was placed on the cluster, and none should be.** Two practical notes for whoever repeats this: recursive `scp` of the 19 PDB files closed the connection repeatedly where `tar czf - targets | ssh explorer 'tar xzf -'` succeeded first time; and Explorer's system `python3` is **3.9.25**, so `Path.write_text(newline=...)` (3.10+) raises `TypeError` — `fix_target_config_paths.py` now uses `open(..., newline="")`, which works on both.

---

---

### 5. The three generators disagree about chain order, and getting it wrong does not raise

Found on 2026-10-15, the first time AlphaDesign produced output.

`AGENTS.md` step 1 asks for eight ProteinMPNN-redesigned **binder** sequences per candidate. The way that is expressed in ProteinMPNN is to fix the target chain and let it redesign everything else, which `30_score_designs.sbatch` does with `--chain_list "B"`. That is correct only if B is the target.

Measured, not assumed:

| | chain A | chain B |
|---|---|---|
| BoltzDesign1 `complex.cif` | binder | target |
| AlphaDesign `result_0.pdb` | target, 101 res (TrkA) | binder, 85 res |
| BindCraft | not yet measured | |

So the same flag means opposite things on the two tools we have output from.

**The failure mode is the dangerous kind.** Fixing the wrong chain does not error, does not warn, and does not produce anything that looks malformed. ProteinMPNN happily redesigns the 101-residue target while holding the binder fixed, AF2 folds the result, and the pipeline reports ipAE, pLDDT and scRMSD for it. Those numbers answer the inverse question — how well can we redesign TrkA against a fixed binder — and nothing downstream can tell that from the intended one. It would have gone into the comparison as a baseline number.

`analysis/normalize_pdb_chains.py` settles it by evidence: whichever chain matches the known target sequence is the target, and the other is the binder. On AlphaDesign's TrkA output the target chain matches at identity 1.00, which is what you would expect from a construct that was never designed. A length-based tie-break is deliberately **not** offered — the entire point is to stop guessing, and binder lengths in our range (50–120) overlap plenty of target lengths.

It refuses in two cases rather than picking:

- **No chain matches the target** (best identity below 0.90). Something other than this target is in the file.
- **Both chains match the target.** That is a homodimer, and which copy the binder sits on cannot be read off the structure. This is the same class of problem as AlphaDesign on VEGFA in Finding 2, arriving by a different route — worth noting, because it means VEGFA would have been caught here too even if its hotspot ambiguity had not been caught first.

**BindCraft's chain order still needs measuring** once its install finishes. The normaliser handles it either way without being told, but the table above should be completed rather than left with a blank cell.

### 6. The evaluator took five separate repairs to reach a usable state, and four of them were dated pins

Written 2026-10-15, after the evaluator environment finally imported everything it needs.

`dl_binder_design`'s `af2_binder_design.yml` is a 2023 file. Standing it up in 2026 produced five failures in a row, each one hidden behind the last. The sequence is worth recording because the shape of it generalises: **an environment file does not describe an environment, it describes a resolution, and a resolution has a date.**

| | what failed | why | fix |
|---|---|---|---|
| 1 | `conda env create` unsolvable, blamed `libjpeg-turbo` | the Anaconda ToS had not been accepted, so the solve was forced onto conda-forge alone and had to supply a stack the file was never written against | accept the ToS; the file then solves as written |
| 2 | `ClobberError` on `lib/libtensorflow_cc.so` | conda-forge splits TensorFlow into `tensorflow-base` + `libtensorflow_cc`, and at 2.21.0 the two claim the same files | move `tensorflow` to the pip block |
| 3 | PyRosetta download times out | `west.rosettacommons.org` went down, and both routes the yml and BindCraft use point at it | use the east mirror, with the intermediate certificate it omits |
| 4 | `import jax` → `AttributeError: _ARRAY_API not found` | `jaxlib 0.4.20+cuda12.cudnn89` was compiled against NumPy 1.x; the env had NumPy 2.4.6 because the yml constrains numpy not at all | `numpy==1.26.4` |
| 5 | `import haiku` → `module 'jax.core' has no attribute 'take_current_trace'` | `dm-haiku` is unpinned in the yml, so pip installed 0.0.17 against jax 0.4.20 | `dm-haiku==0.0.13`, `--no-deps` |

Four of the five (1, 2, 4, 5) are the same failure wearing different clothes: **a pin written at time T, resolved at time T+3 years, against repositories that have moved underneath it.** Numbers 4 and 5 are not deviations from the declared environment — the yml pins `jax[cuda12_pip]==0.4.20` and says nothing about numpy or dm-haiku, because at the time it was written there was nothing to say. 1.26.4 and 0.0.13 are the versions that pin always implied.

Three things this cost that are worth generalising from:

**Each failure hid the next.** Nothing could reveal the haiku problem until jax imported, and jax could not import until numpy was fixed, and the env did not exist until the ToS was accepted. A single "it doesn't work" at the start was five problems in a trenchcoat, and no amount of thinking about the first error would have predicted the fifth.

**The import check was in the wrong place.** `09_install_af2_evaluator.sbatch` verifies every import — in its step 5. Four consecutive runs died at step 4 on the PyRosetta download, so the numpy and haiku problems sat undiscovered for hours while looking like a download problem. A verification stage only earns its keep if the thing it verifies is cheap enough to reach.

**One of the failures was mine, and it looked identical to theirs.** `12` reported `FATAL: pyrosetta not usable` after a completely successful 1.7 GB install, because the verify block asked for `pyrosetta.__version__` and pyrosetta has no such attribute. The `afterok` chain then cancelled the scoring job. A verification step that can fail on its own bugs is a sixth failure mode, and the only defence is to make it check behaviour rather than metadata — the current version imports, calls `init()`, builds a pose and checks its residue count.

### 7. `west.rosettacommons.org` is a single point of failure for two of the three generators

Separable from Finding 6 because it is not about dated pins, and because it will happen again.

BindCraft's `install_bindcraft.sh:106` and `dl_binder_design`'s evaluator environment both obtain PyRosetta, and until 2026-10-15 both did so through `west.rosettacommons.org`. When that host stopped answering at about 02:30 EDT — HTTP 000 after a full 25 s timeout on both of its index paths, resolving to `files.ipd.uw.edu` — two of the three baselines and the entire scoring pipeline were blocked at once. BoltzDesign1 was unaffected only because its PyRosetta had already been installed the previous day, from the same host.

The resolution is in `install/12`, and it is worth stating what it actually was, because "the mirror was down" is only the first half:

- `pyrosetta_installer` carries **two** mirrors and uses the first by default. `_PYROSETTA_RELEASES_URLS_ = [WEST, EAST]`, so `install_pyrosetta(mirror=1)` reaches `graylab.jhu.edu` instead. Nothing in the documentation suggests trying this.
- The east mirror answers in 0.9 s but fails certificate verification instantly, because **it sends only its leaf certificate and omits the intermediate**. Browsers paper over this by caching intermediates they have seen before; `curl`, `urllib` and `pip` do not. The leaf is valid — `CN=graylab.jhu.edu`, `InCommon RSA OV SSL CA 3`, 2026-05-18 to 2026-12-02 — and names the missing piece in its own AIA extension.
- Supplying that intermediate and re-verifying is the whole fix. The chain then terminates at `Sectigo Public Server Authentication Root R46`, already one of certifi's 121 roots, so **nothing new is trusted and verification stays complete**. `curl -k`, `--trusted-host` and `ssl._create_unverified_context` would all have "worked" too, by turning verification off on a 1.7 GB download of code that then gets executed as root-adjacent native extensions.

Two smaller things found along the way, both recorded in `12`'s header:

- `openssl s_client` does not honour `http_proxy`/`https_proxy`, and this cluster reaches the outside through one at `10.99.0.130:3128`. Verifying the chain offline worked on the login node and silently produced a 0-byte certificate on a compute node. The check now runs through `urllib`, which is what the installer itself uses.
- `pyrosetta_installer`'s own wheel path is broken against the east mirror: it cannot read a version from that layout and builds `pyrosetta-0-cp311-cp311-linux_x86_64.whl`, with the version literally `0`. It 404s, falls back to a source tarball, and that did not take either. The `pip --find-links` fallback in `12`'s step 3 is what actually installed the package, which makes that branch load-bearing rather than defensive.

**For the write-up:** the deviation on record is unchanged in substance. PyRosetta comes from RosettaCommons' own public distribution rather than the licensed `conda.graylab.jhu.edu` channel. Only the mirror changed, and all three environments now hold the same build, `2026.39+release.49e05e797c`.

### 8. The two worst problems of the week were both silent, and both were defaults nobody set

Findings 6 and 7 are about things that broke. These two did not break. They worked, produced correct output, and cost ten and forty times what they should have — which is why they survived hours of attention aimed at the things that were failing loudly.

**AF2 ran on CPU while holding an H200.** `30_score_designs.sbatch` was folding at 148–260 s per structure. Nothing errored. The scorefiles were correct; the GPU/CPU comparison afterwards agrees to the third decimal (`result_0`: ipAE 25.594 on CPU, 25.600 on GPU). Only the rate was wrong, and only by a factor of sixteen.

The first hypothesis was XLA recompiling per sequence length, and **measuring killed it**: AlphaDesign's designs are all 85-residue binders on the same 101-residue target, a single shape, and `result_0` took 260 s while `result_1` took 148 s. No speedup on a repeated shape means it was never compilation. Asked on the GPU node itself, via `srun --overlap` into the running job:

```
CUDA backend failed to initialize: Found cuDNN version 0, but JAX was built
against version 8904, which is newer.
jax.devices(): [CpuDevice(id=0)]
default backend: cpu
```

`jaxlib 0.4.20+cuda12.cudnn89` is built against cuDNN 8.9.4; pip had installed `nvidia-cudnn-cu12 9.27.0.42`. cuDNN 9 is not API-compatible with 8.x and jaxlib cannot read a version out of it at all, hence `version 0`. `af2_binder_design.yml` pins `jax[cuda12_pip]==0.4.20` and lets that extra pull whatever the index currently offers.

Two things worth taking from it. First, **a CPU answer on the login node is correct and tells you nothing** — the login node has no GPU, so the check has to run inside a GPU allocation. Second, **the verification has to exercise cuDNN specifically**: `install/15` runs a convolution, because a matmul alone passes through cuBLAS with cuDNN still broken and would not have caught this.

After the fix: one XLA compile at 82 s, then **5 s per structure**. The 432 folds that were going to need ten hours now need about forty minutes, and the earlier worry about the six-hour walltime evaporated rather than being solved.

**conda spent four hours on a dependency solve because the fast solver was installed but not enabled.** `install_bindcraft.sh`'s `conda install` of twenty-odd packages with open ranges (`jax>=0.4,<=0.6.0`, `jaxlib>=0.4,<=0.6.0=*cuda*`, `flax<0.10.0`, `numpy<2.0.0`) ran for 3 h 58 m without converging, in state `R` the whole time, with the environment still at 11 packages and 137 MB.

`conda --version` reports 26.7.1 and `conda-libmamba-solver 26.7.0` and `libmamba 2.3.2` are both present in base — but `conda config --show solver` reported nothing set, so every solve was running on the classic solver.

**This corrected an earlier conclusion of ours.** `~/.condarc` carried a note blaming the slow solves on having forced conda-forge as the only channel, written when accepting the Anaconda ToS appeared to fix things. The channel configuration does matter, but it was not the bottleneck; the solver was. Both were changed at once and the first explanation was assumed rather than tested. The note has been corrected in place, with the pre-change file kept at `~/.condarc.before_libmamba.bak`.

**What these two have in common** is the thing worth generalising. Neither was a pin, a version conflict or a missing file. Both were *defaults that nobody chose*: pip's current cuDNN, conda's classic solver. Nothing in any environment file mentions either, so nothing in any environment file could be audited to find them. The only signal in both cases was **a rate that did not match the hardware**, and the only reason either was caught is that the rate was looked at rather than waited through.

Every loud failure this week pointed at itself. These two had to be gone looking for.

### 9. One biological fact — VEGFA is a homodimer — broke four separate things, three of them without erroring

Every other target in this set is a single chain. VEGFA is two identical copies of a 94-residue monomer, and that single difference surfaced four times in four unrelated places.

| | what broke | errors? | fixable? |
|---|---|---|---|
| 1 | AlphaDesign cannot say which chain its hotspots are on | no — would run and produce a number | **no** |
| 2 | `normalize_pdb_chains.py` refused "both chains match the target" | yes, by design | became decidable at 3 chains |
| 3 | BoltzDesign1 named one MSA per **chain**, so two identical sequences got two MSAs | yes, Boltz rejects the YAML | `install/17` |
| 4 | `dl_interface_design`'s MPNN stage assumes the target is exactly one chain | no — redesigns half the target | `install/18` |

**1 is the one that stays broken.** AlphaDesign's `target_index` is a bare `81:83:91` with no chain field anywhere in its config or its wrapper, so those residues could be on either copy of the dimer. Running it would produce a design count against an unknown epitope. Finding 2 has the detail; "AlphaDesign cannot be run on VEGFA as specified" is the result.

**2 inverted rather than broke.** The normaliser refused a two-chain complex where both chains matched the target, on the grounds that which copy the binder sits on cannot be read off the structure. That was correct while every case had two chains — two matching chains leave no binder at all. With three chains the logic turns over: whichever chains match the target **are** the target, however many, and the one that does not is the binder. It still refuses when no chain matches, when every chain matches, or when more than one fails to.

**3 was a naming scheme breaking an invariant.** `input_utils.py:314` built `{target}_{chain}_env/msa.npz`. One path per chain is the same as one path per sequence for a monomer, which is why TrkA and IFNAR2 pass this step. For a homodimer it produces two names for one sequence, and Boltz enforces the invariant the naming quietly breaks:

```
ValueError: All proteins with the same sequence must share the same MSA!
boltz/src/boltz/data/parse/schema.py:572
```

`install/17` keys the path on the sequence: the first chain carrying a sequence owns the file, later chains reuse it. The MSA is also computed once rather than twice, which §2.2 wants anyway. VEGFA went from dying at 62 s to producing designs.

**4 is the dangerous one, and it is worth reading closely** because the code looks right.

```python
masked_chains  = sample_feats.chains[:-1]
visible_chains = [sample_feats.chains[-1]]
```

"Design every chain except the last." On `[A, B]` that is exactly "design the binder, hold the target". On `[A, B, C]` it designs **A and B** — the binder plus one copy of the target — and holds only C, while `self.fixed_res` is built from `self.chains[0]` and `self.chains[1]` and never mentions C at all.

Nothing errors. Eight sequences per candidate come out, they thread, they fold, they score. The numbers describe an experiment in which half the target was free to change, which is not the experiment `AGENTS.md` step 1 asks for.

`install/18` inverts it to "design the first chain, hold everything after it", which our normalisers guarantee is correct, and which is byte-identical for two chains — asserted rather than argued:

```
2 chains: was design=[A]     hold=[C]       -> now design=[A] hold=[B]        unchanged
3 chains: was design=[A,B]   hold=[C]       -> now design=[A] hold=[B,C]      changed
4 chains: was design=[A,B,C] hold=[D]       -> now design=[A] hold=[B,C,D]    changed
```

`cif_to_pdb.py` had the same shape of bug and the same silence: it took exactly two chains and dropped the rest without a word, which on VEGFA writes a well-formed PDB of the binder and **half** the target. The interface in question spans the dimer. It now takes any number of target chains and says how many it found. Regression: TrkA 16/16 byte-identical, VEGFA now 118-residue binder plus 188 residues of target across 2 chains.

**Three of four produced wrong answers rather than errors.** That ratio is the finding, not the individual bugs. A target shape that appears once in nineteen is a shape nothing was tested against, and the failures it produces are mostly the quiet kind.

### 10. Thirteen of nineteen targets would have failed BoltzDesign1, and finding that out was luck

IFNAR2 failed where TrkA succeeded. Sequence lengths matched the MSA dimensions, the MSA matched the structure, the YAML was well formed, the residue counts agreed. The only difference left standing was **which letter the target chain has**:

```
TrkA    target=X  binder=A   ->  16 designs, scored
IFNAR2  target=A  binder=B   ->  IndexError, dead in 62 s

IndexError: index 42333 is out of bounds for axis 0 with size 42333
boltz/src/boltz/data/feature/featurizer.py:342, construct_paired_msa
  res_type = msa[chain_id].residues[res_start + res_idx][0]
```

42333 is exactly 411 MSA sequences × 103 residues — one index past the end of the array.

**Established by experiment, not by reading.** IFNAR2's structure was copied with chain A renamed to X, the coordinate columns verified byte-identical, the config's chain fields updated and nothing else touched. It produced a 119-residue binder in eleven minutes. Same sequence, same MSA, same hotspot residue numbers, same coordinates, different chain letter, different outcome.

**The mechanism is still not established, and chasing it was declined.** The obvious explanation — a list indexed in the wrong order — is ruled out: `featurizer.py:177` builds a dict keyed by chain, not an ordered list. Pinning it down would mean instrumenting upstream on GPU time to understand a bug we would route around whatever the answer turned out to be. It is on record as *an upstream defect triggered when a target chain sorts at or before the binder*, and that is enough to act on.

**A correction to our own first proposal.** The fix that came to mind was to make `generate_target_configs.py` hand the binder an earlier letter. It cannot:

```python
def pick_binder_chain(target_chains):
    for letter in string.ascii_uppercase:
        if letter not in target_chains:
            return letter
```

That already returns the first free letter. When the target occupies A there is no letter before A, so the binder necessarily sorts second. **The target chains are the thing that has to move**, which means relabelling structures.

`install/19 --check` across all nineteen is the part that matters:

```
6 already sort binder-first:   HER2-AAV  IL7RA  Insulin  SARS-CoV-2_RBD  TrkA  VEGFA
13 need relabelling:           BBF-14  BHRF1  Betv1  CD45  CbAgo__PAZ_  Claudin1
                               CrSAS6  Derf21  Derf7  IFNAR2  PD-1  PD-L1  SpCas9
```

**Two of the three targets assigned this week were in the safe six.** Had the third been as well, this defect would have sat undiscovered until somebody ran one of the thirteen, and it would have presented then exactly as it presented now: an `IndexError` naming no option, no file and no cause.

`install/19` writes `*_relabelled.pdb` copies with target chains mapped to late letters, sets `binder_id` to A, moves `constraint_target` with the mapping, and **verifies the coordinate columns are byte-identical before using the output**, deleting it and failing if they are not. Originals and `.json.orig` configs are kept beside the copies. For IFNAR2 the whole diff is four lines, all of them chain identifiers — hotspot residue numbers and length bounds are untouched, because residue numbering belongs to the construct and not to the chain's name.

Only BoltzDesign1's configs are touched. BindCraft carries the chain inside its hotspot tokens (`W81,W83,W91`) and AlphaDesign is not run on the affected targets for an unrelated reason, so relabelling their inputs would change what those tokens mean.

## What the runs actually produced

Measured on Explorer, 2026-10-14. **Total GPU spend across every attempt in this session: about 240 GPU-seconds**, because `--dependency=afterok` and fail-fast scripts meant failures cost seconds rather than hours.

| target | tool | outcome | GPU-h | on disk |
|---|---|---|---:|---|
| **TrkA** | **BoltzDesign1** | **completed** | **0.1839** | **2 `.cif`, 1 metrics `.csv`, 9.8 MB** |
| TrkA | AlphaDesign | blocked | 0.0039 | — |
| TrkA | BindCraft | install never finished | — | — |
| IFNAR2 | BoltzDesign1 | blocked, upstream bug | 0.0225 | — |
| IFNAR2 | AlphaDesign | blocked | 0.0022 | — |
| VEGFA | BoltzDesign1 | blocked, homodimer | 0.0278 | — |
| VEGFA | AlphaDesign | not attempted, by decision | — | — |

**§2.5 comparability holds**: every run used `NVIDIA H200` with driver `570.86.15`, a single SKU and driver, which is also what the 2026-10-07 Complexa run used. So these numbers can sit next to week 4's without a hardware caveat.

### The one that worked

BoltzDesign1 on TrkA, 662 GPU-seconds, **one binder of 98 residues** (inside the config's 50–120 range), with the folded complex and the apo form as `.cif`, plus `confidence_*.json`, `pae_*.npz` and `plddt_*.npz`. Its own metrics file reads:

```
target,length,iteration,apo_holo_rmsd,complex_plddt,iptm,helix_loss
TrkA,98,1,4.4820,0.8776,0.9337,-0.1178
```

Two things to be careful about before anyone quotes those numbers.

**They are not our three criteria.** `complex_plddt` happens to share a name, and at 0.8776 it is *below* the `> 0.9` threshold — but it comes from Boltz, not from the AF2 re-fold `AGENTS.md` step 2 requires. `apo_holo_rmsd` is apo-versus-holo, not the designed-versus-refolded scRMSD we score on. `iptm` is related to but not ipAE. The `pae_*.npz` and `plddt_*.npz` files are in exactly the shape `evaluation/scoring.py` expects, so they could be scored — **but scoring BoltzDesign1 with Boltz is the mistake `ENDPOINT_SCOPE_RULING.md` exists to prevent**, in its own arm's version. Those files are raw material for the held-out evaluator, not a result.

**The run used 6.1% of B_max and stopped on its own.** 662 of 10,800 seconds. It was not budget-limited; `boltzdesign.py` finished and exited. So this is "what the tool does by default", not "what the tool achieves given the search arm's budget", and the two are different quantities.

### How BoltzDesign1 actually spends a budget, measured

`--num_designs` looks like the answer and is not. Setting it to 16 was accepted — the flag appears in the command — and the run still produced exactly one design, in *less* time than the default run (543 s against 662 s).

What the two runs do show is that **each invocation is an independent stochastic sample**:

| run | settings | binder length | apo-holo RMSD | complex pLDDT | ipTM | GPU-s |
|---|---|---:|---:|---:|---:|---:|
| 1 | defaults | 98 | 4.4820 | 0.8776 | 0.9337 | 662 |
| 2 | `num_designs: 16` | 70 | 0.4662 | 0.8989 | 0.8837 | 543 |

Same target, same config otherwise, different binder length sampled from the `[50, 120]` range and substantially different metrics. **So the way to spend a budget with this tool is to call it repeatedly, not to pass a larger number.**

`20_run_baseline.sbatch` now loops for `boltzdesign1`: it checks the remaining budget before each call, refuses to start one that cannot finish (300 s floor, below the fastest observed design), and parks each result into `designs/design_NN/` — without that the tool overwrites the same `results_final` path and only the last design survives. The ledger gained `invocations` and `designs_parked`. A first-call failure is reported as a failure; a later one keeps the designs already produced.

At ~546 s per design, a 3 GPU-hour budget fits roughly 18.

**Two things worth noticing beyond the mechanics.** First, this is the kind of fact `AGENTS.md`'s own compute section assumes someone has established — "report unique successes as a running function of cumulative GPU-hours" presupposes the tool can be driven to spend them, and for this tool that takes a loop rather than a flag.

Second, the variance between runs 1 and 2 is itself data the project does not otherwise have: **no method in the week-4 table was run twice.** A 98-residue design with apo-holo RMSD 4.48 and a 70-residue design with 0.47, from identical settings, says the per-run spread is large relative to the differences the week-4 table reports between methods. Anyone reading single-run numbers as a method ranking should see this first.

### Why the other five did not run, each for a different reason

**IFNAR2 / BoltzDesign1 — an off-by-one inside vendored `boltz`:**

```
boltz/data/feature/featurizer.py:342
  res_type = msa[chain_id].residues[res_start + res_idx][0]
IndexError: index 42333 is out of bounds for axis 0 with size 42333
```

The index equals the array length exactly. This is upstream code, reached only after the MSA was fetched and the design pipeline had started.

**VEGFA / BoltzDesign1 — the homodimer:**

```
ValueError: All proteins with the same sequence must share the same MSA!
```

VEGFA's target is chains V and W, measured earlier as 94 residues each spanning 14–107 — identical sequences. Boltz requires identical chains to share one MSA, and the config passes `pdb_target_ids V,W` as two separate entries.

**This is the same structural fact that makes AlphaDesign's VEGFA hotspots ambiguous**, surfacing in a second tool in a different way. VEGFA is hard for both tools for one underlying reason, which is worth stating as a property of the target rather than as two unrelated bugs.

**AlphaDesign on everything** — six rounds, documented above.

**BindCraft on everything** — the install never completed; see the channel-priority section.

### What this means for §1 as written

§1 asked for three baselines on three targets, scored through the AF2 pipeline. What exists after a full day on the cluster is **one baseline on one target, with structures and confidence files but no AF2 scoring**, because the evaluator's environment does not build and needs a licence decision.

That is a real result and should be reported as one, not as a shortfall. The six blocked questions stay blocked — but the reason is now specific and actionable per tool, rather than "no baseline has ever been run".

---

## Scored results, 2026-10-15

Everything below was scored on a GPU through the evaluator described above. Anything
scored before `install/15` ran was computed on CPU and is archived under
`scored.cpu-run-0443/` rather than reported here — see Finding 8.

### TrkA, BoltzDesign1: 1 unique native, 3 unique after redesign

The first complete baseline number, and it is the one that justifies the whole
duplicate-collapse rule.

| design | scRMSD | ipAE | complex pLDDT | |
|---|---|---|---|---|
| design_01 | 0.559 | 5.137 | 0.934 | **pass** |
| design_02 | 1.177 | 9.739 | 0.857 | |
| design_03 | 0.783 | 5.749 | 0.920 | **pass** |
| design_04 | 0.371 | 4.112 | 0.952 | **pass** |
| design_05 | 0.567 | 6.801 | 0.918 | **pass** |
| design_06 | 2.933 | 12.279 | 0.797 | |
| design_07 | 2.203 | 9.621 | 0.843 | |
| design_08 | 7.457 | 11.989 | 0.819 | |
| design_09 | 4.963 | 26.610 | 0.762 | |
| design_10 | 10.118 | 27.470 | 0.763 | |
| design_11 | 1.881 | 25.317 | 0.872 | |
| design_12 | 0.462 | 10.034 | 0.910 | |
| design_13 | 0.749 | 9.229 | 0.887 | |
| design_14 | 1.450 | 8.453 | 0.866 | |
| design_15 | 2.345 | 11.863 | 0.786 | |
| design_16 | 2.460 | 6.730 | 0.877 | |

Thresholds: scRMSD < 1.5 Å, ipAE < 7, complex pLDDT > 0.9, **all three on the same
sequence**.

**Then the collapse takes 4 to 1.** All four passing designs link pairwise at
TM-score ≥ 0.5 and fall into a single cluster:

```
4 distinct structures behind the passing sequences
4 pairs linked at TM-score >= 0.5
unique screen-level successes (upper bound): 1
cluster sizes: [4]
members: design_01;design_03;design_04;design_05
```

Their binder lengths are 59, 84, 68 and 95 residues — substantially different — and
they still fold to the same architecture. That is the case for collapsing on
**structure** rather than on sequence or length, and it is why the registered rule
names TM-score first.

**Reported without the collapse, this number would be four times too large.** Week 4
hit the same thing harder: 295 raw successes on IFNAR2 against 9 unique. §2.1 is not
bookkeeping, it is the only thing that makes the count mean what it says.

Three near-misses worth keeping in view, because they show the gate working rather
than a threshold being generous:

- `design_05` passes at ipAE 6.801 against a cutoff of 7.
- `design_16` clears ipAE at 6.730 and misses pLDDT by 0.023.
- `design_12` has the second-best scRMSD in the set (0.462) and a passing pLDDT
  (0.910), and fails on ipAE at 10.034.

`design_12` is the useful one to quote: on two of three criteria it is among the best
designs here. The rule is a gate, not a score, so it does not place.

#### And the redesigned category is where it gets interesting: 28 of 128 pass, 3 unique

```
self: 4/16   pass, 1 unique    cluster 1 (4): design_01 design_03 design_04 design_05
mpnn: 28/128 pass, 3 unique    cluster 1 (1): design_02
                               cluster 2 (1): design_12
                               cluster 3 (5): design_01 design_03 design_04 design_14 design_16
```

I predicted the 28 passing redesigns would collapse to one or two, on the reasoning that
eight sequences on one backbone must fold alike. **That was wrong, and the way it was
wrong is the finding.** The two extra unique successes are `design_02` and `design_12`,
and both of them **failed as natives**:

```
design_02   native    scRMSD 1.177   ipAE  9.739   pLDDT 0.857   fail
            best MPNN scRMSD 0.565   ipAE  6.208   pLDDT 0.913   pass  (1 of 8)
design_12   native    scRMSD 0.462   ipAE 10.034   pLDDT 0.910   fail
            best MPNN scRMSD 0.984   ipAE  6.672   pLDDT 0.918   pass  (1 of 8)
```

Each forms its own cluster, so these are not variants of the architecture that already
worked — they are two **additional** binding solutions that BoltzDesign1 had already
found and whose own sequences could not express. The redesign stage is not just
producing more candidates per design; it is recovering backbones the generator got right
and the sequence got wrong.

The counter-example is in the same table. `design_05` passes natively at ipAE 6.801, two
tenths inside the cutoff, and **none of its eight redesigns pass**. A backbone with no
margin loses it when the sequence changes.

And `design_14` and `design_16` fail natively, pass after redesign, and land in cluster 3
alongside 01/03/04 — so they are **not** new discoveries, and the collapse says so rather
than letting them inflate the count.

Across both categories there are three distinct architectures: the 01/03/04 one, found
both ways; `design_02`'s; and `design_12`'s. That sentence is an observation, not a
reported metric — AGENTS.md asks for the two categories separately, and a combined
number would need cross-category clustering, which is a separate step.

One thing the numbers do **not** show: the ipAE range is 4.11–27.47 for natives and
4.24–27.54 for redesigns. Redesign did not lift the distribution. It moved two
individual backbones across a threshold they were already near.

### TrkA, AlphaDesign, native sequences: 0 of 48 pass

```
scRMSD  range  1.08 - 12.24    pass (<1.5):  8
ipAE    range 18.18 - 26.39    pass (<7):    0
pLDDT   range 0.633 - 0.766    pass (>0.9):  0
all three on the same sequence: 0
```

The middle row is the finding. Eight of the 48 produce a binder whose own fold is
self-consistent, so AlphaDesign is making stable proteins — but **not one has an
interface AF2 will credit**, and the best of them is 18.18 against a cutoff of 7. AF2's
PAE saturates near 31, so 18–26 is not "close to the threshold", it is "no interface
predicted".

**ProteinMPNN redesign does not rescue it.** All 368 redesigned sequences that scored
run ipAE 16.45–28.80, against the natives' 18.18–26.39 — the best redesign is 1.7 better
than the best native and still more than twice the cutoff. pLDDT improves
(0.633–0.766 native against 0.734–0.821 redesigned) and scRMSD moves in both
directions, which together say what one would expect: ProteinMPNN gave those backbones
sequences that fold more convincingly on their own, and changed nothing about whether
they sit on TrkA. The problem is the backbone, not the sequence on it.

Same target, same evaluator, same budget, same GPU SKU: BoltzDesign1's best native ipAE
is 4.112 and AlphaDesign's is 18.18.

**The two tools answer the redesign question in opposite directions, and that is the
most useful comparison in this package:**

| | unique, native | unique, redesigned | what redesign did |
|---|---|---|---|
| BoltzDesign1 TrkA | 1 | **3** | unlocked two further architectures |
| AlphaDesign TrkA | 0 | **0** | 368 sequences, no movement |

Whether redesign helps depends on whether the backbone is on the binding site at all.
BoltzDesign1's are, so the sequence is the remaining variable and changing it recovers
designs. AlphaDesign's are not, so a better sequence is a better sequence for a protein
that is not where it needs to be.

This is consistent with the source paper's own Figure 7, where AlphaDesign contributes
almost no unique successes, and with its behaviour on IFNAR2, where 2 h 50 m of budget
produced 4 designs to TrkA's 48. **It should be written up as a measured property of
the tool on this target, not as a run that needs repeating.**

### A reproducible upstream crash in the MPNN threading step, 16 of 384 — and a zero-byte file that hid two of them

`dl_interface_design.py` wrote 370 of an expected 384 files on AlphaDesign's TrkA
designs. Two candidates, `result_17` and `result_42`, appeared to produce one sequence
each instead of eight.

**They produced none.** Both `_dldesign_0.pdb` files are **zero bytes**:

```
result_17_dldesign_0        0 bytes   ATOM    0
result_42_dldesign_0        0 bytes   ATOM    0
result_16_dldesign_0   234981 bytes   ATOM 2889   (a working one, for scale)
```

The crash happens *inside* `pose.dump_pdb()`, so the file is created and then nothing is
written to it. Upstream catches the exception and moves to the next structure without
removing the empty file it just left behind. So the real shortfall is **16 of 384, not
14**, and the earlier count of "one each" was my own file-count check being fooled by a
file that exists and contains nothing.

AF2 then skips both without a word. `predict.py`'s `input_check` only verifies that
residue indices are unique (predict.py:368-380); a zero-byte PDB loads as an empty pose,
`pose.size()` is 0, the loop body never runs, and the check passes. Nothing is rejected
— there is simply nothing there. That is why the fold count came out at 368 against 370
files, and why neither tag appears anywhere in the scoring log. Same two in both independent runs, including the one after the
working directories were isolated, so it is **not** the `temp.pdb` race.

ProteinMPNN did its part. With `-debug`, on a compute node:

```
ProteinMPNN generated 8 sequences in 9 seconds
Traceback (most recent call last):
  File ".../dl_interface_design.py", line 243, in proteinmpnn
    self.struct_manager.dump_pose(sample_feats.pose, outtag)
  File ".../dl_interface_design.py", line 391, in dump_pose
    pose.dump_pdb(pdbfile)
RuntimeError:
  ERROR: ResidueType LEU does not have an atom numbered 1084855138
  core/chemical/ResidueType.hh:398
```

`1084855138` is not a plausible atom index; it is uninitialised memory read as an int.
And the failure is in **writing** the pose, not in threading it — which fits the shape
of the loop:

```python
for idx, (seq, score) in enumerate(seqs_scores):
    sample_feats.thread_mpnn_seq(seq)
    self.struct_manager.dump_pose(sample_feats.pose, outtag)
```

One pose object, mutated in place eight times, dumped after each. PyRosetta's internal
atom bookkeeping evidently comes apart after some particular run of mutations, which is
why it looks stochastic across candidates and is perfectly reproducible for a given one.

**The inputs are not at fault, checked rather than assumed.** Both failing PDBs were
compared against `result_16`, which threads all eight: no duplicate atom names within
any residue, the same atom-name vocabulary, the same 186 residues. Atom totals differ
(1515, 1518, 1493) only because the side chains differ.

**Not patched, deliberately.** A fix means reloading the pose from disk before each
threading, which changes the MPNN stage for every candidate on every target to recover
16 predictions out of 384. The cost of the bug is that two candidates are sampled once
instead of eight times; the per-sequence table carries fewer rows for them and says so.
Changing a shared stage mid-campaign to chase 3.6% of one category is the worse trade,
and it would make the runs before and after incomparable.

Two things are worth a line each in the write-up.

**The MPNN redesign stage silently drops candidates it cannot thread.** Upstream catches
the exception, prints the class without the message, and carries on. The only reason we
know which ones is that the job counts and names them.

**A zero-byte file is indistinguishable from a real one in any count of files.** Our own
shortfall check was a count of files and reported "result_17: 1" for a candidate that had
produced nothing. `30_score_designs.sbatch` should count non-empty files and drop
zero-byte PDBs before folding, with both reported — queued behind the run in flight,
since editing the script does not change a job Slurm has already copied.

This is the third thing this week that kept running while quietly producing less than it
appeared to, after cuDNN silently falling back to CPU and the threading exception being
swallowed. See Finding 8: the failures that announce themselves are the cheap ones.

### Still running

AlphaDesign TrkA's redesigned category (384 sequences), BoltzDesign1 TrkA's redesigned
category (128), AlphaDesign IFNAR2 (4 + 32), and the whole BindCraft column behind its
install.

## Budget

**`B_max` does not exist.** §2.4 says it is "set per difficulty stratum (Section 5)"; §5 says "`B_max` is set per stratum" and that "stratum assignment and the reasoning for each target are committed with the protocol". Searching every markdown file in the repository: there is **no numeric `B_max` and no stratum assignment table**. §5's three strata (A/B/C) are defined but never applied to the 19 targets.

**Subtask 1.5 is settled, with the field names.** Measured on Explorer directly, `sacctmgr show qos`:

```
QOS          MaxTRESPU     MaxSubmitJobsPU
normal       (none)        (none)
gpu          gres/gpu=4    8
multigpu     gres/gpu=8    8
courses-gpu  gres/gpu=2
```

`PU` is **per user**, so QOS `gpu` allows 4 GPUs and 8 queued jobs *each*, not shared across the account. Poornima's finding holds. The split by target therefore buys real parallelism.

**The 8-job ceiling is now confirmed the hard way**, not just read off `sacctmgr`. Submitting a ninth GPU job returned:

```
sbatch: error: QOSMaxSubmitJobPerUserLimit
sbatch: error: Batch job submission failed: Job violates accounting/QOS policy
```

So plan for **at most 8 GPU jobs queued per person at a time**. With three tools × three targets that is nine, which does not fit in one batch — hence `runs/submit_phase2.sh` holding the second tool back rather than chaining everything at once.

Separately, three difficulty taxonomies are now in circulation with nothing mapping between them: the protocol's Stratum A/B/C (defined, unassigned), week 4's easy/medium/hard (assigned to three targets, and traced by that run's own caveat to a figure caption in the source paper rather than derived), and the paper's Figure 7 split of 12 easy / 7 hard.

So `20_run_baseline.sbatch` takes `B_MAX_SECONDS` as an overridable variable and defaults to **3 GPU-hours**, as a proposal with this reasoning:

- Week 4's search arm spent **0.39–1.17 GPU-h** per (target, method), median 0.90. Capping the baselines at that would likely leave BindCraft with zero completed designs, since its config runs to `number_of_final_designs: 100` with no internal time limit.
- 3 GPU-h is ~2.5× the search arm's maximum. That gets the baselines far enough up their curve to be visible, while the comparison against the search arm is read off at **x ≤ 1.17 GPU-h**, where both arms have data. §2.4 asks for exactly that — comparisons read at every checkpoint across the budget range, not at one hand-picked value.
- It fits inside partition `gpu`'s 8-hour walltime with margin, so walltime never binds before the budget does.

`analysis/checkpoint_grid.csv` gives the five §2.4 checkpoints against week 4's measured maximum (1.1717 GPU-h) so the two arms can be compared on a shared grid. It is labelled as derived from measurement, **not** as a registered `B_max`.

**Setting a real `B_max` is upstream of 1.4 and nobody owns it.** It needs the stratum assignment first, and that is a structural-biology judgement about the 19 targets — §7's feasibility guide is the natural place for it.

---

## What is verified, and how

| Claim | How it was checked |
|---|---|
| All 57 configs point at a laptop path; nothing else is wrong | Read all 9 configs for the three targets across the three tools; only the path field is stale, every chain ID / hotspot / length matches `AGENTS.md` |
| Every referenced structure file exists in the repo | Cross-checked all 9 basenames against the directory listing of `targets/structures/proteina_complexa_bundled` — 19 files, all 9 resolve |
| The path fix changes exactly one field per file | Ran it against a fabricated structures tree; read back and diffed every config against the original — **9/9 changed exactly one key**, the tool's own path field |
| The fix refuses to write blind | Tested with a structures directory that did not contain the expected names: reported 9 problems, wrote nothing, exited 1 |
| Week 4's curves extract correctly | `extract_week4_complexa_arm.py` reproduces the week-4 README's ProteinMPNN table exactly — TrkA 8/5/8/6/8, IFNAR2 21/9/16/12/17, VEGFA 1/3/4/0/1 |
| The 13.2 / 26.4 ratio | Computed both sums from `curve_points_corrected.csv`; ratio 1.9998, and `mpnn` vs `self` cumulative spend differs by ≤ 1.23 s per unit |
| PyRosetta needs no credential | `curl` on the `--find-links` URL in `install_bindcraft.sh`: HTTP 200, cp310 wheels listed, no redirect to a login page |
| All `.sbatch` files parse | `bash -n` on each, locally and again on the cluster |
| The bootstrap does what it claims | Ran it: 313 s, miniconda base at the expected path, four repos at their pinned commits, 16 AF2 parameter files including all five multimer models, TM-align 20220412 compiled |
| TM-align actually works | Self-comparison of `IFNAR2.pdb` returns TM-score 1.00000 |
| The config fix works on the cluster too | Ran it against the real structures directory: **57 configs rewritten, read-back check passed** |
| Installing JAX *after* the editable installs is the right order | AlphaDesign installed clean in 609 s with `alphafold 2.3.1`, `jax 0.4.29`, `jaxlib 0.4.29+cuda12.cudnn91`, and all three imports passing. pip's own warning — `jax 0.6.2 requires jaxlib>=0.6.2, but you have 0.4.29+cuda12.cudnn91` — is the resolver complaining that the step-5 pin overrode what `setup.py`'s unbounded `jax[cuda12]` had pulled. Pinning first would have been clobbered, which is the week-4 `cpu08` failure |
| The `~/.boltz` symlink matters | BoltzDesign1 installed in 1590 s with `boltz 0.4.1`, `torch 2.14.1` (CUDA 13.0), `pyrosetta 2026.39`, five LigandMPNN parameter files, and **3.7 GB of Boltz weights sitting on `/scratch`** rather than in a 3.8 MB home directory |
| `DAlphaBall.gcc` is not a glibc mismatch | Probed after install: exits 255 (a usage error, not 126/127) and `ldd` reports no missing shared libraries, so the precompiled binary can execute here. Rosetta scoring is disabled anyway, but the surprise is now ruled out rather than deferred |
| The structure files really are the targets `AGENTS.md` specifies | Extracted the target chains straight from the coordinates on the cluster. `TrkA` chain X = 101 residues spanning **282–382**; `IFNAR2` chain A = 103 residues spanning **1–103**; `VEGFA` chains V and W = 94 residues each spanning **14–107**. `AGENTS.md`'s table gives `X282–382`, `A1–103`, `V14–107, W14–107`. **All four match exactly** — so the bundled structures, the configs and the brief agree, which nobody had checked before |
| BindCraft will find its weights from any working directory | Its `af_params_dir` and `dalphaball_path` are empty strings in our advanced settings, and `bindcraft.py` line 37 fills them via `perform_advanced_settings_check(advanced_settings, bindcraft_folder)` where `bindcraft_folder = os.path.dirname(os.path.realpath(__file__))`. So they resolve against the repo, not the cwd — which matters because `20_run_baseline.sbatch` runs from the results directory. `design_path` *is* cwd-relative, so designs land under `results/<target>/bindcraft/bindcraft_runs/<target>/`, which the collector's recursive glob picks up |
| CPU nodes can reach the MSA server | `curl https://api.colabfold.com/` from a compute node returns HTTP 404 — no root route, but the host responds, so TLS and routing work. The 404 is reachability, not failure; only a `000` would mean blocked |
| `afterok` prevents wasted GPU time | Five install failures across three rounds cancelled the version-record job and all three GPU runs automatically: **zero GPU seconds spent** |

---

## What was left when this package was written

*Kept as written. It was the plan before anything ran; the status block after it is what actually happened. Reading them in that order is the point — items 1–3 turned out to be the easy part.*

**None of this is blocked on a decision — it is blocked on shell access to Explorer.**

1. **Run `install/00`–`03`.** Roughly 1 h, 4 h, 4 h, 6 h of wall time, almost all of it downloading. Nothing is interactive. The logs are written to be readable afterwards by someone who was not watching.
2. **Run `configs/fix_target_config_paths.py` on the cluster**, after the repo is cloned, so `$USER` resolves. The script prints what it changed and reads back to confirm.
3. **Run `install/04_record_versions.sbatch` on a GPU node** and commit the output next to each target's results. §2.5 cannot be asserted retroactively.
4. **Decide the MSA question** in `runs/10_precompute_msa.sbatch`'s closing note — pre-run boltz's own MSA step and keep the `.a3m` (in scope), or point it at a local mmseqs2 (not in scope this week).
5. **Check AlphaDesign's chain handling before the VEGFA run** (Finding 2).
6. **Settle `B_max`**, or run with the 3 GPU-h default and label it a proposal in the report.

A first pass can skip AlphaDesign entirely. It is the hardest install, our notes on it were incomplete, and the source paper's own Figure 7 shows it producing almost no unique successes — so it is both the most expensive and the least informative of the three. **BindCraft is the one whose number is worth quoting**, and it additionally unblocks our own search category 5, which `AGENTS.md` defines as refinement using a baseline tool's own optimiser and which week 4 had to run with a repo-internal substitute.

---

## Status on 2026-10-15

### Done

| | |
|---|---|
| `00`–`03` installs | run; BindCraft rebuilt once the Anaconda ToS was accepted |
| `fix_target_config_paths.py` | run on the cluster, 57 configs repointed |
| `04_record_versions.sbatch` | run on a GPU node, §2.5 record written |
| `05` scoring stack | ProteinMPNN `8907e667` + dl_binder_design **pinned at `cafa3853`** |
| `09` AF2 evaluator env | built, 6.8 GB, with the PyRosetta deviation recorded in four places |
| `12` PyRosetta | installed from the EAST mirror after west went down; chain completed with the intermediate graylab omits, and verified before any download |
| `13` evaluator pins | numpy 1.26.4 and dm-haiku 0.0.13; all eight imports, a jax.numpy round trip and a pyrosetta pose verified |
| AlphaDesign TrkA | running on the patched source, 40 designs |
| AlphaDesign IFNAR2 | running, 2 designs — a result, not a stall; see below |
| BoltzDesign1 / TrkA | 16 designs at 94.5% of `B_max` |
| `cif_to_pdb.py` | 16/16 complexes converted, both directory layouts, apo correctly excluded |
| `30_score_designs.sbatch` | written: cif→pdb, ProteinMPNN 8 seqs, AF2 initial-guess fold |
| `score_and_cluster.py` | written: the success rule and the registered collapse, nothing else |
| AlphaDesign `IndexError` | **upstream bug found and fixed**, see below |

### Running

`bl01_bindcraft` is still in its conda solve at 2 h 50 m - a twenty-package install with open version ranges (`jax>=0.4,<=0.6.0`, `jaxlib>=0.4,<=0.6.0=*cuda*`, `flax<0.10.0`, `numpy<2.0.0`) across conda-forge and nvidia. It is not hung: `ps` on c0281 shows the solver in state `R` and burning CPU, and the log has simply had nothing to say since the job started because conda's progress output buffers when it is not writing to a terminal.

It will then fail, and the recovery is already chained rather than waiting on anyone. `install_bindcraft.sh:106` pip-installs PyRosetta from west, which is down, and line 107 exits 1 if the import fails. So `12` runs `afterany` on it to install PyRosetta into the BindCraft env from the east mirror, then `01` reruns - and on that rerun the script's own `pip install pyrosetta` finds the requirement already satisfied and returns without touching the dead host. Upstream's installer needs no patching.

`score_TrkA_bd` is queued at priority 8888 behind other users' jobs. All four h200 nodes are `MIXED` with 7 or 8 of their 8 GPUs allocated; there are no reservations in the system and nothing is drained, so this is ordinary contention.

### AlphaDesign on IFNAR2: 2 designs, and that is the finding

TrkA produced 40 designs in the same wall time that IFNAR2 produced 2, and the reason is not speed. Measured:

```
IFNAR2   125 iterations    2 completed   best score 0.844, reached once
         recent scores: 0.47 0.43 0.45 0.21 0.13 0.17 0.29 0.29
TrkA     175 iterations   40 completed   completed designs score 0.81-0.96
```

The iteration rates are comparable, so "the 118-residue binder is slower than the 85-residue one" does not explain a 20x gap in output. What the trace shows is an optimisation that touched its acceptance threshold once and then fell back to a third of it. AlphaDesign is not slow on IFNAR2; it is **failing to find designs it will accept**.

That is consistent with the source paper's own Figure 7, where AlphaDesign produces almost no unique successes. **It should be reported as a measured result - N designs, of which M pass the three criteria - and not as an incomplete run.** Expect a single-digit number here, and do not read it as a problem with the setup.

### Item 5 of the old list is now two separate answers

The old item read "check AlphaDesign's chain handling before the VEGFA run". That turned out to be two unrelated problems that happened to surface together.

**VEGFA is still blocked, and permanently so as specified.** Residues 81, 83 and 91 each exist in both chain V and chain W of `1bj1_cropped.pdb`. BindCraft carries the chain inside the hotspot token (`W81,W83,W91`) and BoltzDesign1 carries it in a separate `constraint_target` field, so both are unambiguous. AlphaDesign's `target_index` is a bare `81:83:91` with no chain field anywhere in its config or its wrapper. Running it would target an unknown epitope, possibly the wrong monomer of the homodimer, and produce a number nobody can interpret. Not running it is the result.

**TrkA and IFNAR2 were blocked by something else entirely — an upstream bug, now fixed.** `alphadesign/binder_inputs.py:33` builds the argument string with a hardcoded binder length. The `--sequence` half carries a literal `x[50]`; the `--init_sequence` and `--pdb` halves carry `binder_constraint`, which is `"X" * binder_size` and does honour `--binder_size`.

At `--binder_size 85` against the 101-residue TrkA target the two halves of the same command therefore disagree, 101+50=151 against 101+85=186, and it surfaces far downstream as

```
IndexError: index 186 is out of bounds for axis 0 with size 151
```

naming neither the option nor the file responsible.

It is worth ruling out the charitable reading: `x[50]` is not a range with a sampled length. The Lark grammar at `blueprints/blueprint_parser.py:21` is `free: "x[" num "]"` with `num: INT`. One integer, no range form in the grammar at all.

`install/10_patch_alphadesign_binder_size.sh` makes it `x[{binder_size}]` and passes `binder_size` to `.format()`. At the default 50 the patched string is byte-identical to the original, so nothing that previously worked changes; at any other value the unpatched code raises and produces nothing. The patch can only convert a crash into a run. It is applied to the `/scratch` copy with a `.orig` beside it, and verified at three binder sizes before being trusted:

```
binder_size=50   --sequence says 101+50=151   --init_sequence says 151   ok
binder_size=85   --sequence says 101+85=186   --init_sequence says 186   ok
binder_size=120  --sequence says 101+120=221  --init_sequence says 221   ok
```

The 50 row is the one that matters: it proves the patch is a no-op everywhere the original already worked.

**Carry this with any AlphaDesign number.** The generator is upstream `bd6dddc8` plus that one-line fix. §1 asks for each arm's setup in writing, and a patched generator counts.

### BindCraft may not be deliverable, and the reason is a dependency solve

As of 2026-10-15 BindCraft has produced nothing on any target, and the blocker is one
line of its own installer:

```
CONDA_OVERRIDE_CUDA=12.8 conda install pip pandas matplotlib numpy<2.0.0 biopython
  scipy pdbfixer seaborn libgfortran5 tqdm jupyter ffmpeg fsspec py3dmol chex dm-haiku
  flax<0.10.0 dm-tree joblib ml-collections immutabledict optax jax>=0.4,<=0.6.0
  jaxlib>=0.4,<=0.6.0=*cuda* cuda-nvcc cudnn -c conda-forge -c nvidia -y
```

Twenty-odd packages with open version ranges. Two attempts:

```
classic solver    3 h 58 m   never converged (cancelled)
libmamba          1 h 45 m   still solving, 99.4% CPU, continuous
```

**Correcting an earlier conclusion of ours twice over.** `~/.condarc` first blamed the
slow solves on forcing conda-forge as the only channel; that was wrong, and the note has
been corrected in place. Enabling libmamba was then expected to fix it, and the honest
reading now is that it has not - it is still running after nearly two hours at full CPU.
The problem is the constraint set, not the solver.

A third correction worth recording as method rather than fact: the stall was briefly
diagnosed from `sacct`'s `TotalCPU`, which read `00:00.031` after 1 h 46 m and looked
like a hung process. **`sacct`'s TotalCPU and MaxRSS are not populated for a RUNNING
job** - Slurm aggregates them at completion. The process's own accounting says otherwise:

```
2793808  R  elapsed 01:44:53  TIME 01:44:21  %CPU 99.4
twelve seconds later: TIME 01:44:34        -> computing
```

The same tool was trusted correctly earlier the same night to measure peak memory on
*completed* jobs, and incorrectly here on a *running* one. Which fields are meaningful
depends on the job's state.

**If it never converges**, there are two ways out and neither is a script's to choose:

1. **Pin the open ranges.** `jax>=0.4,<=0.6.0` becomes an exact version. It will solve.
   It is also no longer the environment BindCraft declares, and §1 requires each arm's
   predictors to be declared in writing - so it is a deviation needing sign-off, not a
   convenience.
2. **Report the gap.** "BindCraft could not be installed; its dependency solve did not
   converge in N hours under either solver" is a result, and week 4's report already
   carries gaps stated that way.

The job has over a day of walltime left, so nothing needs deciding yet. What should not
happen is a third solver being tried on the assumption that the last two were the
problem.

### Two things that still need a person

1. **`B_max`.** Still the 3 GPU-h default, still unsettled. Anything reported against it is a proposal, not a measurement, and should be labelled that way.
2. **The MSA question** in `10_precompute_msa.sbatch`'s closing note — pre-run boltz's own MSA step and keep the `.a3m`, or point it at a local mmseqs2. The first is in scope, the second is not.

Neither blocks the current runs.

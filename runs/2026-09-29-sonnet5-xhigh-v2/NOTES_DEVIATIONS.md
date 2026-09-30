# Deviations, assumptions, and setup choices not fully specified by AGENTS.md

Per AGENTS.md's own instructions ("state every setup choice you made that wasn't fully specified
above," "record the exact repo/commit/version and settings you used," "document whatever choices
you make and why"), every place this build deviated from a literal reading of AGENTS.md, or had to
resolve an ambiguity, is listed here.

## 0. This is a built-but-not-executed pipeline

This machine (MacBook, Apple M4 Pro) has no NVIDIA GPU/CUDA. Proteina-Complexa, BindCraft,
BoltzDesign1, AlphaDesign, ProteinMPNN, and the AF2-initial-guess folder all require CUDA and, in
several cases, explicitly refuse to start without one (e.g. BindCraft's `check_jax_gpu()`). Nothing
in this repository is a fabricated result. Every script either (a) already ran for real on this
machine (structure retrieval, target/config generation, all scoring/clustering/compute-tracking
math and its unit tests), (b) is real code written against each tool's actual, verified CLI/API,
ready to run once pointed at GPU hardware, but not yet executed end-to-end, or (c) — for
Proteina-Complexa generation specifically, with reward_model=null and refinement.algorithm=null —
was later actually executed successfully on CPU after two source patches; see the correction at
the end of this file. `reporting/` reflects the state as of the original build — no
success-vs-compute numbers are reported because the full search+reward+refinement pipeline still
requires GPU hardware and was not measured.

## 1. AlphaDesign is not a Zenodo release

AGENTS.md specifies AlphaDesign as a "public Zenodo release (not GitHub)." Verified against the
Zenodo API: the only records under this name (`10.5281/zenodo.5770456`, `10.5281/zenodo.15208893`)
are simulation **data** (MD/Rosetta trajectory archives), not code or model weights. The real code
is on GitHub: [mjendrusch/alpha-design](https://github.com/mjendrusch/alpha-design)
(`bd6dddc8217716926385249e6b4856bc9b6b3f3c`), used instead. See `baselines/alphadesign/README.md`
for the full writeup, including a self-correction during this build: an initial research pass
found `--max_iter`/`--total_iter` flags and assumed `design_max_iter` didn't exist, but a closer
read of `examples/template_binder_simple.py` found `design_max_iter=200` is real and already the
script's own default — AGENTS.md's "default settings, design_max_iter=200" turned out to be
exactly satisfiable, just not from a Zenodo source.

## 2. Structure retrieval: Proteina-Complexa's own bundled files are authoritative

While building the pipeline we found that NVIDIA-BioNeMo/Proteina-Complexa (the model repo
AGENTS.md already requires cloning) ships `configs/targets/targets_dict.yaml`, which references
the exact benchmark-construct PDB files for (as far as we found) every target in AGENTS.md's table,
bundled at `assets/target_data/{bindcraft_targets,alpha_proteo_targets}/*.pdb`. We fetch these
directly (`targets/fetch_structures.py`, no GPU needed) and use them as the pipeline's actual
structure source, rather than independently re-fetching from RCSB/AlphaFold DB ourselves. Reasons:

- **CbAgo has no AlphaFold DB entry at all** (verified: `alphafold.ebi.ac.uk/api/prediction/P0DYD1`
  returns 404). AGENTS.md's fallback instruction for "AF2 prediction" targets is to "retrieve an
  existing structure file... or generate your own AF2 prediction." The bundled
  `CbAgo_cropped_PAZ.pdb` is exactly the former — an existing structure file for this exact
  construct (residues A180-276) — so no GPU-side AF2 run is needed after all.
- **HER2-AAV's residue range in AGENTS.md's table, "C23-268," is a simplification.** The actual
  benchmark construct (and the bundled file) is two segments, `C23-101,C111-268` — residues 102-110
  are excluded. A naive single-range slice of the raw RCSB `1N8Z.pdb` (which we did fetch
  independently, into `targets/structures/cross_check/`, before finding this) would have wrongly
  included those 9 residues.
- **CD45's "d1 domain," left as a qualitative label in AGENTS.md** (with residue "A1" explicitly
  flagged as a table-formatting placeholder, not a hotspot), is given a concrete numeric range,
  `A1-88`, in the repo's own `targets_dict.yaml` (entries `05_CD45` through `11_CD45`). We use
  `A1-88` rather than inventing a domain boundary against primary structural literature ourselves.
  Hotspots are still left empty (`[]`) per AGENTS.md's explicit instruction not to treat "A1" (or
  any of the repo's own single-position hotspot sweeps for this target) as a real hotspot.
- For every other target, the bundled file's `target_input` matched AGENTS.md's table verbatim —
  we treat this as corroboration that AGENTS.md's table was itself derived from this same source
  (or a shared upstream one), not as two independent benchmarks that happen to agree.

Independently-fetched RCSB/AlphaFold-DB files are kept in `targets/structures/cross_check/` for
provenance but are not what any config generator or downstream script uses.

## 3. Model-seeded refinement uses Proteina-Complexa's own refinement stage, not custom glue

AGENTS.md category 5 asks to "use this model to produce a starting candidate, then refine it
further using one of the baseline tools' own optimization procedure." Rather than writing brittle
external glue code to hand a Proteina-Complexa sample to a separately-installed BindCraft process
(which would depend on an unconfirmed ColabDesign warm-start API), we found that
`binder_generate.yaml`'s own `refinement.algorithm: sequence_hallucination` stage is, field for
field, BindCraft's ColabDesign hallucination loop ported directly into the Proteina-Complexa repo
(see `proteina_complexa/model_seeded_refinement/refinement_config.yaml`'s header comment for the
side-by-side field mapping — this is not a coincidence, given the same repo also bundles
BindCraft's own target files, per note 2 above). Using this native stage against a
Proteina-Complexa-seeded starting candidate satisfies the category as specified, using a real,
already-integrated code path instead of a speculative one.

## 4. pLDDT threshold scale

AGENTS.md's success criterion is "complex pLDDT > 0.9." AlphaFold2 natively reports pLDDT on a
0-100 scale. We interpret 0.9 as a normalized 0-1 scale (i.e. equivalent to the conventional
pLDDT > 90 cutoff) — see `evaluation/scoring.py::normalize_plddt_0_1` and
`evaluation/success.py::PLDDT_THRESHOLD`.

## 5. AlphaDesign's binder length is a single value, not a range

BindCraft and BoltzDesign1 both accept a `[min, max]` binder-length range per target; AlphaDesign's
DSL (`examples/template_binder_simple.py`) only accepts one fixed `binder_size`. We use the
midpoint of each target's `binder_length_range` (from `targets/targets.yaml`), rounded to the
nearest integer. See `baselines/alphadesign/generate_target_configs.py`.

## 6. Clustering method and threshold

AGENTS.md step 5 asks for near-duplicate successful designs to be collapsed "by structural
similarity," with the clustering method and threshold stated explicitly. We use TM-score (computed
via the real `tmtools` TM-align binding, no GPU needed) with single-linkage clustering
(implemented as connected components over a TM-score >= 0.6 graph) — the same convention
RFdiffusion's binder-design papers use for this exact purpose. See `evaluation/clustering.py`.

## 7. Success-vs-compute curve: online vs. batch clustering can disagree slightly

The running "unique successes vs. cumulative GPU-hours" curve (AGENTS.md's "Compute" section) is
built incrementally as jobs complete, using greedy online clustering
(`evaluation.clustering.is_novel_design`) so the curve never needs to be rewritten retroactively.
The final, authoritative "unique successes" figure per AGENTS.md step 5 uses full transitive
clustering (`evaluation.clustering.cluster_designs`) instead. These can disagree by at most a small
amount in a specific edge case (a "chain" of near-duplicates A~B~C where A and C aren't directly
similar enough to merge but both merge with B) — documented in detail in
`orchestration/run_experiment.py`'s module docstring, where it's also shown that the online curve's
running total can only be equal to or higher than the final batch count, never lower.

## 8. Search hyperparameters and compute-matching rationale

See `proteina_complexa/HYPERPARAMETERS.md` for every hyperparameter choice (particle/beam/branch
counts, UCB constants, the compute-matching principle across the four non-refinement search
categories) and why. These are documented starting points, not claims of optimality — they should
be revisited using `evaluation/compute_tracking.py`'s real logged GPU-hours once methods are
actually run, since per-job cost (especially for steered resampling's reward-oracle overhead) may
differ from the equal-sample-count assumption used to set them.

## 9. GPU-hour figures are not yet measured

Nothing in `proteina_complexa/HYPERPARAMETERS.md`, `orchestration/`, or elsewhere claims a measured
GPU-hour cost for any method — costs are tracked as a real ledger structure
(`evaluation/compute_tracking.py`) to be populated once jobs actually run on GPU hardware, not
estimated or fabricated here.

---

## 10. Correction and reconciliation: generation-only CPU execution succeeds

Section 0 above, and this run's earlier investigation, correctly found that
`AF2RewardModel.__init__` calls `torch.cuda.current_device()`, causing a real,
reproducible `AssertionError('Torch not compiled with CUDA enabled')` — this
traceback is genuine and still reproduces today with the default config
(preserved at `/tmp/complexa_full_error3.log`). The word "unconditionally" was
not correct: this crash only occurs because the default config instantiates a
reward model. It had not been tested with `reward_model=null`.

With `reward_model=null` and `refinement.algorithm=null`, plus two additional
source patches — commenting out the `assert torch.cuda.is_available()` in
`setup()`, and changing the Lightning `Trainer`'s `accelerator="gpu"` to
`accelerator="cpu"` (a second hard-coded CUDA reference not previously
located) — generation succeeds for real. Verified: exit code 0, real PDB
output with spot-checked coordinates, real `rewards_*.csv` with real `aatype`
sequences, `timing_0.csv` showing 89.47s for 2 samples. An `accelerator="mps"`
attempt failed first, exactly as predicted, on a genuine Metal float64
limitation (`seq_feats.py:393`, `coords = batch["coords"].double()`) — not a
packaging issue.

This result is consistent with an independently-run session
(`reproducing_Complexa_paper_Fall2026/runs/2026-09-29-sonnet5-xhigh/
02-local-execution/`) on the same class of hardware, which reported the same
success via the same two patches.

Accurate statement: the full pipeline (search + reward scoring + refinement) is
genuinely, unconditionally CUDA-locked, as originally found. Generation alone,
with reward and refinement disabled, is not — it requires two source patches
but then runs correctly on CPU.

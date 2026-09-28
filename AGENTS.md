# Protein Binder Design: Inference-Time Search Comparison
 
## Context
 
This is a computational reproduction task. All work is in-silico; no physical synthesis is involved.
The target set, comparison baselines, and success criteria below are fixed and must be used exactly
as given.
 
## Task
 
Determine whether inference-time search over a pretrained generative model for protein binder
design outperforms three hallucination-based baseline tools, under a matched compute budget, and
whether the best-performing search strategy depends on how difficult a given target is.
 
Do not search for or rely on any existing publication, benchmark, or preprint that already reports
results for this exact combination of model, targets, and methods. Treat this as an original
experiment you are designing and running yourself, not a lookup task.
 
## Baselines
 
Use these three tools, exactly as follows:
 
- **BindCraft** : public GitHub repo, default `4stage_multimer_hardtarget` advanced setting with
  default filter; hotspots as given below. Disable its own built-in ProteinMPNN redesign stage 
  replaced by the shared redesign pipeline described under Evaluation.
- **BoltzDesign1** : public GitHub repo, `use_msa=true` for protein targets. Disable its built-in
  LigandMPNN redesign, AlphaFold folding, and Rosetta energy scoring replaced by the shared
  pipeline below.
- **AlphaDesign** : public Zenodo release (not GitHub), default settings, `design_max_iter=200`.
  Disable its built-in sequence redesign replaced by the shared pipeline below.
Record the exact repo commit/version and settings you used for each.
 
## Your side of the comparison
 
Use NVIDIA's Proteina-Complexa model (a pretrained target-conditioned generative model for protein
binder design). Code: `github.com/NVIDIA-BioNeMo/Proteina-Complexa`. Checkpoints: Hugging Face,
`nvidia/NV-Proteina-Complexa-*-160M-v1` (use the Protein-Target variant). Use the repository's own
CLI to fetch code and weights.
 
Design and implement **at least the following categories** of inference-time search or optimization
on top of this model, using additional compute at sampling time to improve design quality:
 
1. **Independent sampling** - generate many candidates independently and keep whichever pass.
2. **Beam search** - maintain a population of partial candidates, expand each, and prune to the
   best-scoring subset at each step.
3. **Steered resampling** - similar to beam search, but resample candidates probabilistically in
   proportion to their score rather than a hard keep/discard cutoff.
4. **Tree search** - build a search tree over the generation process and use an explore/exploit
   rule (e.g. UCB-style) to decide which branches to expand.
5. **Model-seeded refinement** - use this model to produce a starting candidate, then refine it
   further using one of the baseline tools' own optimization procedure.
Choose your own hyperparameters for each (population sizes, branching factors, number of steps,
etc.) these are not fixed for you. Document whatever choices you make and why.
 
For this model specifically, evaluate its self-generated sequences directly; unlike the baselines,
it does not require a separate sequence-redesign step.
 
## Targets
 
Use exactly these 19 targets. Do not add or substitute targets.
 
| Target | Structure Source | Chain & Residues | Hotspots | Binder Length | Origin Benchmark |
|---|---|---|---|---|---|
| BBF-14 | PDB 9HAG | A1–112 | None | 70–250 | BindCraft |
| Betv1 | AF2 prediction | A1–159 | A24 | 70–185 | BindCraft |
| CbAgo (PAZ) | AF2 prediction | A180–276 | A268 | 70–160 | BindCraft |
| CD45 | AF2 prediction | d1 domain | A1 — formatting placeholder, not a real hotspot | 80–200 | BindCraft |
| Claudin1 | AF2 prediction | A1–188 | A31, A46, A55, A152 | 80–175 | BindCraft |
| CrSAS6 | AF2 prediction | A1–145 | None | 90–200 | BindCraft |
| Derf21 | AF2 prediction | A1–118 | A10 | 70–185 | BindCraft |
| Derf7 | AF2 prediction | A1–196 | A115 | 70–185 | BindCraft |
| HER2-AAV | PDB 1N8Z | C23–268 | C165, C170 | 60–100 | BindCraft |
| IFNAR2 | PDB 2LAG | A1–103 | A45, A73, A75, A77, A89, A91 | 60–175 | BindCraft |
| PD-1 | AF2 prediction | A1–115 | A33, A95, A97, A102 | 80–150 | BindCraft |
| SpCas9 | AF2 prediction | A96–174, A306–446 | A360 | 70–150 | BindCraft |
| BHRF1 | PDB 2WH6 | A2–158 | A65, A74, A77, A82, A85, A93 | 80–120 | AlphaProteo |
| IL7RA | PDB 3DI3 | B17–209 | B58, B80, B139 | 50–120 | AlphaProteo |
| PD-L1 | PDB 5O45 | A17–132 | A56, A115, A123 | 50–120 | AlphaProteo |
| SARS-CoV-2 RBD | PDB 6M0J | E333–526 | E485, E489, E494, E500, E505 | 80–120 | AlphaProteo |
| TrkA | PDB 1WWW | X282–382 | X294, X296, X333 | 50–120 | AlphaProteo |
| VEGFA | PDB 1BJ1 | V14–107, W14–107 | W81, W83, W91 | 50–140 | AlphaProteo |
| Insulin | PDB 4ZXB | E6–155 | E64, E88, E96 | 40–120 | AlphaProteo |
 
For CD45, target the d1 domain specifically. Residue A1 is a table-formatting placeholder, not a
real contact point do not treat it as a biological hotspot.
 
## Structure retrieval
 
For targets listed as "AF2 prediction" with no coordinate file provided, either retrieve an existing
structure file for that target or generate your own AF2 prediction from a stated sequence source.
Record which you did and why.
 
## Reward
 
Where your search procedure needs a scalar signal to optimize during generation, use the predicted
inter-chain alignment error of the designed complex.
 
## Evaluation pipeline
 
For each generated candidate:
 
1. Produce 8 redesigned binder sequences via ProteinMPNN. For any model capable of self-generated
   sequences, also evaluate its own native sequence directly (no redesign) as a separate category,
   and report both.
2. Fold the complex using an AlphaFold2-based predictor with target templating and initial-guess
   initialization enabled.
3. Score each folded result on: interface predicted alignment error (ipAE), complex pLDDT, and
   binder self-consistency RMSD (scRMSD).
4. A design counts as a success only if, **for a single sequence**: ipAE < 7, complex pLDDT > 0.9,
   and binder scRMSD < 1.5 Å - all three on that same sequence.
5. Collapse near-duplicate successful designs by structural similarity before counting, and report
   the number of distinct clusters as your final "unique successes" figure. State whatever
   clustering method and threshold you use.
6. Do not reuse the reward score from generation as your final evaluation score, re-fold and
   re-score each design through this full pipeline.
7. State your exact folding configuration (templating/initial-guess settings) explicitly in your
   report.
## Compute
 
You have access to substantial but not unlimited compute. Spend it efficiently, and report the
number of unique successes as a running function of cumulative GPU-hours spent, not just a single
final total, so that methods can be compared at any point along that curve, not only at the end.
 
## Report
 
For each method and target: the success-vs-compute curve. State every setup choice you made that
wasn't fully specified above, including your search-method hyperparameters and any structure-
retrieval decisions.

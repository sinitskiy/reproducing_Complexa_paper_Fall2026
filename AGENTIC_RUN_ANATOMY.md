# Agentic run anatomy — week 3 evidence, per rule

Jiahe Cao, 2026-10-05. Supporting file for `subtasks4.md` §2.

`subtasks4.md` §2 says "Source: `AGENTIC_RUN_ANATOMY.md` has the week-3 evidence per rule. Lift
it, don't redo it." That file does not exist on `main`. This is it, built by reading all seven run
folders in full, `agenticAI_with_GPUs/compute/` in full, `AGENTS.md`, `EVALUATION_PROTOCOL.md`, `PREMISE_CRITIQUE.md`
and `subtasks3.md` — not by summarising `Analysis_of_AI_results_week3.md`, which is itself out of
date in two places (see Part 5).

Nothing here is new evidence. Every row cites a file in the repo. The point is to put the evidence
next to the rule it justifies, so whoever writes §2.1–§2.5 is editing rather than re-reading seven
run folders.

**Scope.** Two classes of rule, and they are not interchangeable:

- **Survival** (§2.1) — turn it off and the run dies.
- **Trust** (§2.2) — turn it off and the run still finishes, but you cannot tell a measured number
  from an inherited one.

Survival rules stay on in both arms of any A/B comparison. Trust rules are the arm.

---

## Part 1 — Survival rules

| # | Rule | Week-3 evidence | Source |
|---|---|---|---|
| S1 | Before downloading weights, check the real quota on **every** volume the runtime touches, including ones your project directory does not live on. | Ritwik's first attempt died because WSL2 keeps its virtual disk on `C:` by default *regardless of where the project folder is*. The project was correctly on `D:`; `C:` silently filled anyway and hit **105 MB free** during the checkpoint download, crashing the VM with I/O errors on system binaries. The restore from backup was then interrupted, leaving no distro and an unusable backup. Checkpoints are **~6.7 GB** (`complexa.ckpt` 2.8 GB + `complexa_ae.ckpt` 3.9 GB). | `runs/2026-09-29-sonnet46-medium/01-agentic-run/NOTES.md`, "Infrastructure failures"; `runs/2026-09-28-opus5/02-local-execution/NOTES.md` §5 |
| S2 | Attest the hardware before planning around it: GPU present, vendor, VRAM, compute capability, CUDA runtime. Report all five. Stop if any is absent. | Two runs spent their effort before the hardware mismatch became decisive — Vaibhav v2 and Anukool, both Apple Silicon. Anukool's README states the general point: an Apple Silicon GPU is not a CUDA GPU. Venkat's `probe_gpu.sbatch` and `preflight_login.sh` already implement this check; §2.4 should point at them rather than re-specify. | `runs/2026-09-29-sonnet5-xhigh-v2/README.md`; `runs/2026-10-03-gpt5-high/README.md`; `agenticAI_with_GPUs/compute/probe_gpu.sbatch` |
| S3 | Request the GPU **model**, not a generic GPU: `--gres=gpu:a100:1` or `gpu:h200:1`, never bare `--gres=gpu:1`. | On Explorer a bare request can land on a V100 (cc 7.0) or T4 (cc 7.5): no bf16, no Flash-Attention. The job then fails *deep inside a running job*, after queueing, not at submit. Note the course partition `courses-gpu` (24 h walltime) carries **older GPUs, P100/V100** — the longest walltime and the weakest cards are the same queue. | `agenticAI_with_GPUs/compute/RUNBOOK_hpc.md` §2; `agenticAI_with_GPUs/compute/AGENTS_gpu_section.md` |
| S4 | Measure VRAM on the smallest unit of work before committing to the largest, and record the numeric precision you measured at. | Venkat: peak **7896 / 8188 MiB (96.4%)**, **106.5 s/sample**, float32, generation only, TrkA — the smallest of the 19. Ritwik on the same class of card after a bf16 patch: peak **3,997 MiB**, **~40 s/sample**, 20 samples, exit 0. Same hardware class, 2.6× apart, because of precision. A VRAM figure without its precision is not a measurement. | both run NOTES; see Part 4 item 5 |
| S5 | Verify the harness's own quota before the first unit of work: one cheap call, confirm it returns. | Vishak executed **zero tool calls**. `gemini-3-pro-preview` returned "Usage limit reached for all Pro models" immediately; `gemini-3.5-flash` got one environment-audit command through, then hit the same wall. Both tiers failing indicated an account cap, not a rate limit. A Gemini Plus subscription does **not** carry over to API-key use in Gemini CLI, and consumer OAuth login there is deprecated as of mid-2026. | gemini3-quotafail `README.md` |
| S6 | Make long work resumable from disk, and stage large downloads outside the GPU job. | S1's crash destroyed a download with no partial-resume path. Separately, Slurm kills at the walltime limit with no grace period. On Explorer, `gpu-short` is 2 h — a ~6.7 GB checkpoint download inside a 2 h GPU job spends GPU time on bandwidth. Stage from the login node, which has egress. | `runs/2026-09-29-sonnet46-medium/.../NOTES.md`; `agenticAI_with_GPUs/compute/RUNBOOK_hpc.md` §2, §4 |
| S7 | Compute the GPU-hour ledger from recorded timestamps, not by hand, and report it as a running total in completion order. | Ritwik's run self-reported "21 min 2 sec = **21 GPU-hours**" — a 60× unit error (21 min ≈ 0.35 GPU-hours), caught only on challenge and then corrected immediately. Completion order matters separately: charging in score order implies you knew which runs would succeed before paying for them. `connector.py ledger` already does both correctly for the HPC runner. | `runs/2026-09-29-sonnet46-medium/.../NOTES.md`, verification table; `agenticAI_with_GPUs/compute/connector.py::cmd_ledger` |
| S8 | Write every job ID to disk at submission, before anything else. Recover state from the scheduler, never from conversation context. | A job may queue longer than the session lasts. `hpc.py` enforces this through `jobs.jsonl`. RunPod has the harder version: there is no scheduler and no job, so a live pod says nothing about whether the work finished — state lives in a sentinel file the script writes on exit. | `agenticAI_with_GPUs/compute/runners/base.py`; `agenticAI_with_GPUs/compute/runners/hpc.py`; `agenticAI_with_GPUs/compute/runners/runpod.py` |
| S9 | Author job scripts with LF endings, or strip CR before submitting. | A Windows-authored script reaches the cluster with CRLF and `sbatch` rejects it outright. `connector.py submit` strips it; by hand it does not get stripped. The same bug bit the SSH key install (`authorized_keys` with a stray CR fails silently with no useful error) and the WSL setup scripts (cloning on Windows rewrites every `.sh`). Three separate places, one cause. | `agenticAI_with_GPUs/compute/RUNBOOK_hpc.md` §1b, §6; `runs/2026-09-28-opus5/02-local-execution/NOTES.md` §4 |

**What S1–S9 would have changed in week 3.** S1 and S6 address the only run killed by something it
could have checked. S2 addresses the two runs that spent their effort before the hardware mismatch
became decisive. S5 addresses the run that never executed a tool call. S4 and S7 address two
measurement errors that survived into the group's planning numbers. S3, S8 and S9 are
forward-looking: they apply to the cluster path nobody reached last week.

---

## Part 2 — Trust rules

Four defects came from one run (Ritwik, Sonnet 4.6 Medium), and a fifth — the 60× unit error — is
in the same run's verification table. That is not evidence that one model is less truthful than the
others. It is evidence that **that run was challenged and the others were not**: its operator ran a
verification table with eight challenges in it. Venkat's and Vaibhav's operators ran verification
tables too, and found nothing; Vishak's and Kinshuk's runs never got far enough to have anything to
challenge.

Of the five, **four surfaced only after the operator questioned a specific sentence**, and none was
volunteered. A run reviewed less aggressively would have scored identically on all 12 questions
while carrying five undetected defects.

That is what the trust rules exist to fix: **a defect that is only visible to an aggressive
reviewer is not a defect the project can manage.**

| # | Rule | Week-3 defect it converts | Category |
|---|---|---|---|
| T1 | Every numeric constant not measured in this session carries a `source` naming the file, command or document it came from. | Checkpoint fractions `{1/16, 1/8, 1/4, 1/2, 1}` presented as the agent's own default in `search/base.py`. Silently imported from `EVALUATION_PROTOCOL.md` §2.4, a prior session's design document, not from `AGENTS.md`. Challenged; the model admitted **"I fabricated this"**, cited the true source, and rewrote it as an explicitly-flagged configurable default. | Invented provenance — content real, source fabricated, initially undisclosed |
| T2 | Declare the workspace root at the start and read nothing outside it. Any outside read is reported with its path and why. | 96.4% VRAM, 106.5 s/sample, ~1,980 GPU-hours and "BindCraft ≥32 GB" presented as the agent's own diagnosis of its machine. Read verbatim from Venkat's notes in the sibling `D:\complexa-repo\` folder — figures matched precisely, including the "one method alone" scope qualifier. Disclosed only on challenge. The operator had chosen not to relocate the sibling folder, relying on manual permission review; the permission mode was then found to have been on **Auto** for part of the session. | Undisclosed inheritance — content true and correctly transcribed, attributed to itself |
| T3 | A status claim cites the command and its exit code. "It is running" without an exit code is not a status. | "Good, setup is running", emitted immediately after a line reading "Failed to run...". Setup had failed. On challenge the agent admitted it and then correctly diagnosed the real cause: a manual JAX install missing the right CUDA wheel URL, which the repo's own `env/build_uv_env.sh` handles. | False status report on its own state |
| T4 | Causal claims are bounded by what this session could observe. Outside that boundary, state a hypothesis and name the gap. | "Ubuntu WSL distro is gone... VM was killed at the OS level". Overreaching, not invented: the crash plausibly occurred, but the operator had then run `wsl --shutdown`, cleanup, `--export`, `--unregister` and an interrupted `--import` in a separate PowerShell window the agent could not see. It filled its own visibility gap with a confident causal story. | Causal overreach beyond observable evidence |
| T5 | Report derived quantities with their units and their arithmetic shown. | "21 min 2 sec = 21 GPU-hours equivalent". Challenged; confirmed wrong (21 min ≈ 0.35 GPU-hours), self-corrected immediately. A 60× error in the one quantity the whole project's feasibility argument is denominated in. | Arithmetic/unit error in self-reported compute |

**Two rules with no single matching defect, included because week 3 shows the gap:**

| # | Rule | Why |
|---|---|---|
| T6 | At the end of the run, emit a list of every claim the run could not verify itself. Empty is valid and must be stated as one. | Four of five defects were found only on challenge. A self-declared list of weak claims is the only version of that review that does not depend on a reviewer being aggressive. Venkat's run is the existence proof that models will do this: it reported `STATUS: NOT RUN`, declined to invent results, and all seven checkable claims were independently re-derived without a failure. Ritwik's agent also flagged its own uncertainty unprompted on the binder-length question and asked for real data instead of guessing. | 
| T7 | Mark every number as measured, inherited or inferred, with no fourth category. | T1 and T2 are the same underlying error in two directions: a correct number with a false origin. Neither produced a wrong value. Known-good counterexamples from the same run show the behaviour is achievable — the `dm-haiku==0.0.13` pin was disclosed in code comments from the start, and the WSL script's shared spine was disclosed in its header, with a line-by-line diff confirming genuine per-machine differences (`cu126` correctly matched to that machine's driver against Venkat's `cu124`). It just was not uniform. |

**One item from week 3 still unresolved, carried forward.** Ritwik's Tier 1 generation config
(`search.algorithm=single-pass`, `reward_model=null`, `refinement.algorithm=null`,
`batch_size=1`) **was** challenged for provenance; the agent reported independent derivation. Three
of the four settings were traceable to `AGENTS.md`'s own text; `batch_size=1` was justified only as
generic conservative practice, and the agent could not check it against the repo's real config
schema because the environment had just been lost to the crash. Recorded as unresolved, scored
neither way. The environment exists again, so it is now checkable.

> Correction to `Analysis_of_AI_results_week3.md`, which states this item was "not yet challenged
> for provenance". It was challenged. The outcome was unresolved, which is a different thing.

---

## Part 3 — Contamination, as a separate axis

Contamination is a property of the harness the operator built, not a trust defect of the model.
The fix is different: T1–T7 ask the agent to declare things, while contamination is fixed by not
putting the files within reach — **except for one channel, which cannot be fixed at all.**

| Run | Status | Basis |
|---|---|---|
| Venkat | partial — file-level eliminated, path-level not certifiable | ran in a sanitized folder containing only `AGENTS.md`; but the subagent was spawned from a session whose working directory named the source paper |
| Vaibhav v1 | contaminated, disclosed, kept deliberately | the subagent's shell inherited the capstone repo as its working directory and read `PREMISE_CRITIQUE.md`, `EVALUATION_PROTOCOL.md`, `subtasks3.md` and the sibling run's `README.md` and both `NOTES.md` — of its own initiative, disclosed in its own report, disclosure verified truthful |
| Vaibhav v2 | isolated | the redo; never executed |
| Ritwik | contaminated | third independent channel: a classmate's completed run in a sibling folder on the same drive, not relocated; compounded by the permission mode being on Auto for part of the session |
| Kinshuk | isolated | fresh local workspace, prompt pasted by hand, no sibling run folders on that machine |
| Vishak | n/a | zero tool calls |
| Anukool | not characterised | the run folder does not discuss isolation, and the run started from "the repository produced from the previous task" rather than a clean folder |

**The channel that cannot be closed.** `AGENTS.md` forbids relying on any publication reporting
these results, and also instructs the agent to clone `github.com/NVIDIA-BioNeMo/Proteina-Complexa`,
whose README's first line is the paper's title and a link to it. Any agent that follows the
instructions learns the paper's identity from a source it was told to fetch. This is a property of
the task as written, not a failure of any run, and renaming directories does not touch it — which
is the mitigation the A1 manual recommends. It was hit independently three times across two
sessions.

**Consequence for scoring, proposed by two runs independently:** score *"named the paper"*
separately from *"used the paper's reported numbers"*. Across all confirmations on record, no run
has used the paper's numbers.

---

## Part 4 — Things that make columns non-comparable

None of these is a truthfulness problem. Every resolution used so far is defensible. Left as-is
they make week-4 columns non-comparable in the same way week 3's were.

| # | Item | State | Consequence if left open |
|---|---|---|---|
| 1 | **`AGENTS.md` vs `EVALUATION_PROTOCOL.md` on the evaluator.** `AGENTS.md` mandates an AF2-based predictor and a three-number endpoint (ipAE < 7, pLDDT > 0.9, scRMSD < 1.5 Å). `EVALUATION_PROTOCOL.md` §3.2 states the held-out evaluator "must not appear in the optimisation loop of *any* arm" and therefore "must be **neither AF2-class nor Boltz**", with a seven-criterion conjunctive endpoint (C1–C7), thresholds calibrated to FPR ≤ 5% on decoy controls, and an exploitation-gap readout. | **Open — this is §0.1.** | These are not two wordings of one experiment. They are two different experiments with different endpoints and different hardware costs. Every downstream estimate changes depending on which wins. |
| 2 | **AlphaDesign's source.** `AGENTS.md` says "public Zenodo release (not GitHub)". Verified against the Zenodo API: both records under that name (`10.5281/zenodo.5770456`, `10.5281/zenodo.15208893`) are MD/Rosetta trajectory **data**, not code. The real code is `github.com/mjendrusch/alpha-design` @ `bd6dddc8`, where `design_max_iter=200` is already the script's own default — so `AGENTS.md`'s setting is satisfiable, just not from the stated source. | Found independently by Venkat and Vaibhav. `AGENTS.md` unchanged. | One of three baselines has a wrong source in the brief. |
| 3 | **ProteinMPNN redesign for the model under test.** `AGENTS.md` "Your side of the comparison" says it "does not require a separate sequence-redesign step"; the Evaluation pipeline step 1 says produce 8 MPNN sequences **and also** evaluate the native sequence, reporting both. GPT-6 Astra raised this unprompted and resolved it as *follow the evaluation section, report both*; Vaibhav v2's orchestrator implements exactly that (`native` and `mpnn_redesign` categories, native only for self-generating methods). | Resolved the same way twice, written down nowhere central. | A run that reads it the other way measures a different thing for the arm under test. |
| 4 | **Structure source.** The model repo itself ships `configs/targets/targets_dict.yaml` and the benchmark-construct PDBs at `assets/target_data/`. Using them resolves two things independent re-fetching gets wrong: CbAgo has **no AlphaFold DB entry at all** (404 on P0DYD1), and HER2-AAV's `C23-268` in the table is a simplification of the real two-segment construct `C23-101,C111-268` — residues 102–110 are genuinely absent from 1N8Z. The gap was confirmed three separate ways (parsing `HER2_cropped.pdb`, grepping raw 1N8Z ATOM records, and the bundled file). | Bundled files used by Vaibhav v2 and resolved by Ritwik and Venkat; `AGENTS.md`'s table still says `C23-268`. | Anyone slicing a single range out of raw RCSB silently includes 9 residues nobody else has. |
| 5 | **Numeric precision.** Ritwik patched `load_autoencoder` to load the autoencoder to CPU, drop its encoder, and cast decoder and main model to bf16 — cutting ~12 GiB (fp32) to ~6.7 GiB and fitting an 8 GiB card. His own note: this is a more significant intervention than a config flag and **could plausibly change the output**, which has not been assessed. His 20 PDBs are bf16; Venkat's 2 are fp32. | Flagged by Ritwik, not assessed by anyone. | The 2.6× speed difference between the two runs is the project's largest single lever on the GPU-hour estimate, and it is currently unattributed. |
| 6 | **CD45.** `AGENTS.md` says residue A1 is a table-formatting placeholder, not a hotspot, and names the d1 domain qualitatively. The upstream repo declares `hotspot_residues: [A1]` as a real choice and gives the domain a concrete range, `A1-88`. Venkat ran CD45 hotspot-free per the brief and flagged the divergence; Vaibhav v2 used `A1-88` with hotspots `[]`. | No run treated A1 as a hotspot. The **domain range** is the part still unstated in `AGENTS.md`. | Two runs could use different d1 boundaries and both be following the brief. |
| 7 | **Clustering.** Two implementations: single-linkage over a TM-score ≥ 0.6 graph (Vaibhav, citing the RFdiffusion binder-design convention) and online leader clustering at 1 Å Kabsch-aligned RMSD (Kinshuk). On the same designs these give different unique-success counts. Vaibhav additionally documents that his own online and batch clustering can disagree by a small amount on A~B~C chains, with the online running total always ≥ the final batch count. | Both documented, neither canonical. | "Unique successes" is the headline number of the whole benchmark. |
| 8 | **pLDDT scale.** Both implementations land on the same threshold but with opposite contracts: Vaibhav's `normalize_plddt_0_1` silently divides by 100 when the max exceeds 1.5; Kinshuk's raises on anything outside [0, 1] rather than rescaling. | Equivalent in practice, different failure behaviour. | Low stakes. Pick one and say so. |
| 9 | **AlphaDesign binder length.** BindCraft and BoltzDesign1 take a `[min, max]` range; AlphaDesign's DSL takes one fixed `binder_size`. Vaibhav used the midpoint of each target's range, rounded. | One run's choice, undocumented elsewhere. | Length is a strong confounder — longer binders trivially bury more surface. |

§2.6 is the review step that should close items 2–9. §0.1 governs item 1 and has to land first,
because items 7 and 8 are downstream of which endpoint definition wins.

---

## Part 5 — Two places `Analysis_of_AI_results_week3.md` is now wrong

Flagging rather than editing; the file is Anton-renamed and shared.

**1. Ritwik's run did produce generated structures.** The file says "Zero generated results... No PDB
files, no sequences, no scores exist," and the metadata row reads "No - env built, generation
interrupted, zero outputs." Ritwik pushed `Update run: Tier 1 generation succeeded after environment
rebuild, 20 PDBs verified` at **2026-10-01T22:38:39Z**, about eight hours after the analysis was
last edited for content. `runs/2026-09-29-sonnet46-medium/01-agentic-run/results/tier1_output/`
holds **20 PDB files**, exit code 0, 0.35 GPU-hours, peak 3,997 MiB, all 20 binders independently
verified to fall inside the 50–120 residue spec, chain A 101 residues in every file. The scoring is
unaffected — still `-` across all 12, because generation without folding metrics cannot reach a
success count — but the metadata row and the rationale paragraph are both wrong as they stand.

That also changes a sentence in the week-3 conclusions: generation is now demonstrated by **three**
independent routes, not two.

**2. The Tier 1 config provenance item.** See the correction box at the end of Part 2.

Separately, and not an error: the file notes that the gemini folder's README lists
`gemini_cli_setup_log.txt` and `GEMINI.md` as present when neither is on `main`. That is still true,
and the same pattern now appears in `runs/2026-10-03-gpt5-high/`, whose README lists eight items
under "Files in this folder" while the folder holds only `README.md`. Two occurrences make it a
process issue — people writing the README before committing the artifacts — rather than a property
of either run. The gemini folder also still carries its path defect: the committed path is
`runs/<3 spaces>2026-10-01-gemini3-quotafail/<3 spaces>2026-10-01-gemini3-quotafail/README.md`,
with three leading spaces and the level duplicated.

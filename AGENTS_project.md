<!-- version: agents-project-v3  draft 2026-12-07 -->
<!-- Operator note. Computational instructions specific to this project.
     The bio/chem scope of the work is in PROJECT.md, not here. -->

# Protein binder design: inference-time search comparison: computational instructions

These are the project-specific computational instructions. There are other files with instructions that apply to
more than one project, and they are beside this file:

| File | Covers |
|---|---|
| `agenticAI_with_GPUs/AGENTS_general.md` | Workspace, reporting rules, survival rules that apply to any run |
| `agenticAI_with_GPUs/AGENTS_gpu.md` | The connector, and survival rules for work sent to an external GPU |
| `agenticAI_with_GPUs/AGENTS_hpc.md` | The instructions specific to Slurm clusters |
| `agenticAI_with_GPUs/AGENTS_explorer.md` | The instructions specific to the Explorer cluster |
| `agenticAI_with_GPUs/AGENTS_aws.md` | AWS, if requested by the operator explicitly to run on AWS |

**Read all that apply to the backend you were given, before the first unit of work.** Where
this file and one of them disagree, this file governs; say in your report that it did.

The other attached file `PROJECT.md` holds the scientific aspects of this project.

---

## What the operator set up for you

**The GPU connector** is the directory named `agenticAI_with_GPUs` beside this file; its CLI is
`agenticAI_with_GPUs/compute/connector.py`, and its skills are in
`agenticAI_with_GPUs/.claude/skills/`. How to use it, what to record about it and how to handle
`audit.log`, `jobs.jsonl` and `connector_config.json` are in `agenticAI_with_GPUs/AGENTS_gpu.md`,
whose own paths are relative to that directory.

The **recording module** is `agenticAI_with_GPUs/compute/emit.py`, in that same directory.
`connector.py submit` stages it to the cluster and exports what it needs, so there is nothing for
you or the operator to stage. What is specific to this project is in `rules.json` and in
**Recording what the run produces**, below.

---

## Recording what the run produces

**This project records with `emit`.** Record every design, every scored sequence, every clustering
decision and every job's cost — including failed jobs and ones cancelled while pending. How it
works, what to call and what it guarantees are in `agenticAI_with_GPUs/AGENTS_general.md`; the
Slurm-specific parts are in `AGENTS_hpc.md`. The thresholds are in `rules.json`, beside
`PROJECT.md`.

Three things are this project's alone:

**`brief_sha256` is the SHA-256 of this file**, the same value you put in `agents_md_sha256` under
R0. The shared brief files are recorded in R0's `shared_briefs`, not there.

**`compared_structurally=True` only if structures were actually compared.** The brief asks how many
merges were real structural comparisons rather than shortcuts on length or chain count, because a
cluster count where nothing was ever compared is not a clustering result.

**A stage's real output directory may not be the run folder.** It can be a composite like
`<config>_<task>_<run_name>`, depending on how the job script names its working path. Confirm it by
checking what a stage actually wrote rather than assuming it matches `$RUN_DIR` or `$RUN_ID`; a run
lost time looking under the wrong assumed name before finding it under the composite one.

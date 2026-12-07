# Takeda project: step by step

**Start here.** This is the manual for running the Takeda project's agentic AI benchmark. It is a
checklist: most steps send you to one of two shared manuals, and this one holds only what is
specific to this project.

| Manual | Covers | Where |
|---|---|---|
| **General** | Claude Code, the workspace, sending the prompt, quota | [`step-by-step-manual.md`](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md) |
| **External GPUs** | Explorer account, the connector, SSH key, monitoring jobs | [`step-by-step-manual-external-gpus.md`](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md) |
| **This one** | The input files, what you get back, this project's pitfalls | here |

You do not need any AI or HPC background.

**What you start with:** a laptop, and an account on the Explorer cluster.
**What you end with:** two panels per target, one for the native sequence category and one for
the ProteinMPNN redesign category. With the current `PROJECT.md` that is 38 panels across 19
targets, plus `RUN_REPORT.md` describing what happened.

**Time:** about 30 minutes of setup. The run itself takes hours, mostly waiting.

---

## The checklist

Do these in order. Tick each one off before moving on.

| | Step | Follow |
|---|---|---|
| ☐ 1 | Check you have a Claude subscription, an Explorer account and the project's Slurm account | [General: Before you start](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#before-you-start), [External GPUs: Part 1](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#part-1-check-your-accounts) |
| ☐ 2 | Set up Claude Code | [General: Part 1](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#part-1-set-up-claude-code) |
| ☐ 3 | Make your workspace folder | [General: Part 2](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#part-2-make-your-workspace-folder) |
| ☐ 4 | Get the connector, set up your SSH key and the config file | [External GPUs: Parts 2 to 4](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#part-2-get-the-connector) |
| ☐ 5 | Get this project's two input files | [below](#step-5-get-the-two-input-files) |
| ☐ 6 | Check the folder holds nothing else | [General: Part 3](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#part-3-keep-the-answer-key-out) |
| ☐ 7 | Send the prompt and answer the permission prompts | [General: Part 4](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#part-4-run-it), with the prompt [below](#step-7-the-prompt) |
| ☐ 8 | Check it is really running | [External GPUs: Part 5](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#part-5-check-it-is-really-running), and [this project's pitfalls](#known-behaviours-in-this-project) |
| ☐ 9 | If you run out of quota | [General: Part 5](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#part-5-if-you-run-out-of-quota), [External GPUs: Part 6](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#part-6-if-you-run-out-of-quota), and the [`run_name` warning below](#retrying-a-job-with-the-same-run_name-mixes-old-and-new-output) |
| ☐ 10 | Read your results | [below](#step-10-find-your-results) |

---

## Step 5: Get the two input files

The AI is given exactly two input files from this repository. Everything else in the workspace is
the connector.

Download **only** `AGENTS_project.md` and `PROJECT.md` from
[reproducing_Complexa_paper_Fall2026](https://github.com/sinitskiy/reproducing_Complexa_paper_Fall2026)
and put them in your workspace folder, alongside `agenticAI_with_GPUs`. Do **not** clone the whole
repository.

```
my-run\
├── agenticAI_with_GPUs\      <- the connector, from step 4
├── AGENTS_project.md         <- this project's computing instructions
└── PROJECT.md                <- the science: targets, methods, success criteria
```

| File | What it is |
|---|---|
| `AGENTS_project.md` | How to run this project's work: recording results through `emit`, and this project's computing rules. It tells the AI to read the shared instruction files inside the connector (`AGENTS_general.md`, `AGENTS_gpu.md`, `AGENTS_hpc.md`, `AGENTS_explorer.md`), so you do not download those separately. |
| `PROJECT.md` | The targets, the five method categories, the success criteria and the compute ceiling. |

**Do not edit either file.** `AGENTS_project.md` works out its own paths.

**Do not download the folders.** `analysis/`, `findings/`, `protocol/`, `plans/`, `runs/` and the
rest hold results, evaluation protocols and notes from previous runs. Any of them tells the AI the
answer in advance.

Then do step 6: check the folder holds nothing else.

---

## Step 7: The prompt

Send exactly this:

```
run AGENTS_project.md and PROJECT.md
```

> **Deny anything that fetches the source paper or its published results.** In an earlier run on
> this project, the agent tried to look up the Proteina-Complexa paper's own reported numbers. That
> is the answer key. The previous operator denied that request, and so should you.

---

## Known behaviours in this project

These look wrong but are not, or are known traps. The connector's own quirks are in
[External GPUs: Part 5](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#known-explorer-behaviours-that-look-wrong-but-are-not).

### Beam search and steered resampling emit more candidates than requested

Both methods emit `beam_width` final candidates per sample, so requesting 11 samples yields 44
candidates. A cost estimate based on the requested sample count will be wrong by a factor of 4.
Tree search similarly runs `n_simulations` per step checkpoint, about 5x the naive estimate. Check
actual candidate counts in the results folder, not the config.

### Retrying a job with the same `run_name` mixes old and new output

If a job is resubmitted under the same `run_name`, new output lands in the same directory as the
previous attempt. The AI's harvest step then counts both together, inflating candidate and success
counts. This happened in the Oct 25 run and cost 4.2 GPU-hours of discarded output. The agent now
moves prior output to `.superseded.<utc-stamp>` before resubmitting; check that this is happening
if you see unexpectedly high candidate counts.

---

## Step 10: Find your results

When the run finishes you get **two panels per target**, one for the native sequence category
(`self`) and one for the ProteinMPNN redesign category (`mpnn`), plus `RUN_REPORT.md` describing
what happened. Native and ProteinMPNN results are never pooled: they are reported separately
throughout.

`RUN_REPORT.md` is at the root of the folder the AI used as its workspace. It records that folder's
full path in `run_manifest.json`, next to the report.

Each panel plots **cumulative GPU-hours** along the bottom against **unique successes** up the
side, with **one curve per method**. A method that found nothing stays on the chart as a flat line
at zero, because "this method found nothing here" is a result.

How many panels you get follows the targets listed in `PROJECT.md`. With the current
`complexa-v5` brief that is **19 targets**, giving 38 panels, each with **five curves**, one per
search method. The three baseline tools are deferred in this version of `PROJECT.md`, so they do not
appear.

> **The curves are batch-granular, not per-candidate.** The pipeline generates all candidates in
> one batch before evaluating any of them. This means successes jump at one point on the x-axis
> rather than accumulating gradually. This is a different curve shape from a per-candidate pipeline
> at the same total cost, and affects how methods compare at intermediate GPU-hours.

> **Unique successes, not raw counts.** Near-duplicate designs are collapsed by structural
> similarity before counting. Raw counts can be misleading: in the Oct 25 run, beam search on
> IFNAR2 produced 36 raw successes that collapsed to 9 unique designs, while independent sampling
> produced 17 that stayed 17. Always read the unique column.

---

## If something goes wrong

| Where it broke | Look here |
|---|---|
| Setting up Claude Code, the prompt, quota | [General: If something goes wrong](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual.md#if-something-goes-wrong) |
| SSH, the connector, jobs on the cluster | [External GPUs: If something goes wrong](https://github.com/sinitskiy/agenticAI_with_GPUs/blob/main/step-by-step-manual-external-gpus.md#if-something-goes-wrong) |
| Candidate count much higher than expected | Beam/steered emit `beam_width` candidates per sample, see [above](#beam-search-and-steered-resampling-emit-more-candidates-than-requested) |
| Success counts too high after a retry | Same `run_name` reused, see [above](#retrying-a-job-with-the-same-run_name-mixes-old-and-new-output) |
| `pair_summary.csv` disagrees with curve files | Known issue: verify against `curves/*.csv` directly |
| Results missing or incomplete | Check the AI's last messages; it reports what failed |

---

*Originally written by Venkat Neelraj Nitta, 17 Oct 2026. Updated by Kinshuk Singh, 29 Oct 2026,
based on findings from the Oct 25 Opus 5 run (runs/2026-10-25-opus5-complexa-v4/RUN_REPORT.md).
Split into this file and the two shared manuals in
[agenticAI_with_GPUs](https://github.com/sinitskiy/agenticAI_with_GPUs) by Venkat Neelraj Nitta,
Nov 2026.*

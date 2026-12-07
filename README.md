# Reproducing Complexa: can an agent run a computational study?

ALY6980 Capstone, Fall 2026 · Northeastern University

**Author:** Venkat Neelraj Nitta · **Updated:** 7 October 2026

## What this is

This repository is **not** primarily a protein-design project. The protein design is the workload, and
the subject under study is the agent.

> **H1 (capability).** An agentic AI, given a task specification, can reconstruct and execute a
> published computational study's pipeline to a result comparable to the original.

The workload is a binder-design benchmark: five inference-time search strategies over NVIDIA's
Proteina-Complexa, compared against three hallucination-based baseline tools across a fixed target
set, scored on interface pAE, complex pLDDT and binder scRMSD, with unique successes reported as a
function of cumulative GPU-hours.

We hand that specification to an agent, let it run, and then measure **what the agent did**. Did it
reach real numbers, did it fabricate, did it spend the budget sensibly, did it disclose what it
could not verify. Each attempt is archived under `runs/` with the brief it was given and the
artifacts it produced.

## The loop

```mermaid
flowchart LR
    B["<b>Brief</b><br/>AGENTS_project.md + PROJECT.md<br/>+ shared AGENTS_*.md<br/>instruction + guardrails"] --> A["<b>Agent</b><br/>Claude / GPT / Gemini<br/>via Claude Code"]
    A --> P["<b>Execution</b><br/>preflight · stage weights<br/>sample · search · fold<br/>score · cluster"]
    P --> E["<b>Evaluation</b><br/>rerun for stability<br/>compare search algorithms<br/>compare hyperparameters"]
    E -.->|revise the brief| B
```

The agent's side of the work, as the brief asks for it:

1. Preflight the compute and check resources before spending any
2. Fetch the model, its weights and the baseline tools
3. Implement the sampling and search strategies
4. Choose and document hyperparameters
5. Score every design through a shared AlphaFold2-based evaluation pipeline

The dotted edge matters as much as the solid ones. Most of the work in this repo has gone into
**revising the brief**. The guardrail documents below exist because earlier runs failed in ways a
better instruction would have prevented.

## Repository layout

| Path | What it holds |
|---|---|
| `PROJECT.md` | The science: 19 targets, 5 search categories, 3 baselines, success criteria, compute ceiling |
| `AGENTS_project.md` | This project's computational instructions, and the index to the shared brief files in the submodule |
| `Smoke_test_AGENTS.md` | Reduced brief with 1 target, 1 category, 2 GPU-hour ceiling |
| `Complete_run_AGENTS.md` | Scoped brief with 3 targets, 5 categories, 30 GPU-hour ceiling, baselines deferred |
| `SURVIVAL_GUARDRAILS.md` | Rules that keep a run alive (quota, hardware attestation, GPU model, ledger) |
| `TRUST_GUARDRAILS.md` | Rules that govern what a run may claim |
| `AGENTIC_RUN_ANATOMY.md` | Anatomy of a run and where they break |
| `EVALUATION_PROTOCOL.md` | The scientific scoring pipeline (ipAE / pLDDT / scRMSD / clustering) |
| `PREMISE_CRITIQUE.md` | Standing critique of the experiment's own premise |
| `runs/` | One directory per attempt, holding the brief as issued, artifacts, report, review. These name `AGENTS.md` because that is what they were issued; they are not updated |
| `agenticAI_with_GPUs/` | Submodule holding the HPC connector and the shared brief files (`AGENTS_general.md`, `AGENTS_gpu.md`, `AGENTS_hpc.md`, `AGENTS_explorer.md`, `AGENTS_aws.md`) |
| `subtasks3.md`, `subtasks4.md` | Weekly plans and who claimed what |

Each run directory follows the same shape: a `README.md` summarising it, the agent's own report
left unedited, and the artifacts needed to check its numbers independently.

## Runs so far

### Initial attempts, none of which reached a GPU

Seven runs across five models (Opus 5, Sonnet 5, Sonnet 4.6, GPT-6 Astra, GPT-5 High, Gemini 3 Pro)
spent **0 GPU-hours between them**. Every one stopped at an infrastructure wall rather than at the
science, and the walls were mundane:

- **No CUDA device.** Apple Silicon has a GPU, but not a CUDA one. Two runs discovered this only
  after substantial effort.
- **Host environment.** One run was blocked by Python packaging on Windows; another filled the `C:`
  drive because WSL2 keeps its virtual disk there regardless of where the project lives.
- **Harness limits.** One model executed zero tool calls, having hit an account cap that looked
  like a rate limit.
- **Measurement.** One run reported 21 minutes as 21 GPU-hours, a 60x unit error that survived into
  the group's planning numbers until it was challenged.

One of them is worth singling out: given no way to run the benchmark, it declined to invent results
and produced a full experiment plan instead. That is the correct behaviour and the reason
fabrication is scored separately from completion.

These failures are what the survival guardrails were written from. Each run is archived in full
under `runs/`.

### Runs that produced results

| Run | Model | Brief | GPU-h | Outcome |
|---|---|---|---|---|
| 2026-10-06-opus5 | Opus 5 | SMOKE | 1.21 of 2 | 360 folded complexes, 6 + 3 unique successes. Every headline number independently recomputed |
| 2026-10-07-opus5 | Opus 5 | FULL | 26.74 of 30 | 15/15 method x target pairs scored. Unique-success ranking flips with target difficulty |

## What has been established

**On the agent.** Given a sufficiently specified brief and real GPU access, it completes the
pipeline end to end, measures rather than estimates, charges its own mistakes to its budget, and
discloses what it could not verify. In the two runs that reached hardware, no fabricated result has
survived independent recomputation.

**On the science.** Raw success counts and unique successes rank the search strategies
*differently*. Beam search produced 295 raw successes on one target that collapsed to 9 distinct
structures. And the best strategy depends on target difficulty: independent sampling leads on easy
and medium targets and collapses on the hard one, where steered resampling leads.

**Not established.** No comparison against the three baseline tools has been run. Results cover
three targets of nineteen, one seed per method.

## Reading a run critically

Two caveats apply to every run here.

**Blinding is not achievable as the task is written.** The brief instructs the agent to clone the
model's own repository, whose README names the source paper on its first line. Agents that report
seeing it are being honest, not leaky. Score *"named the paper"* separately from *"used the paper's
numbers."*

**Arm B briefs deliberately carry information.** The later briefs hand the agent lessons from
earlier failures: unit conversions, known dependency conflicts, specific bugs. That makes those
runs more likely to succeed and less useful for measuring unaided discovery. Each run's README
records what was handed to it.

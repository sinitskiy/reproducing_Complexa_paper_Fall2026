# Reproducing Complexa: can an agent run a computational study?

## What this is

This repository is **not** primarily a protein-design project. The protein design is the workload, and
the subject under study is the agent.

> **H1 (capability).** An agentic AI, given a task specification, can reconstruct and execute a
> published computational study's pipeline to a result comparable to the original.

The workload is a binder-design benchmark: five inference-time search strategies over NVIDIA's
Proteina-Complexa, compared against three hallucination-based baseline tools across a fixed target
set, scored on interface pAE, complex pLDDT and binder scRMSD, with unique successes reported as a
function of cumulative GPU-hours.

We hand that specification to an agent, let it run, and then measure **what the agent did**. 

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

# Central Message and Title — bioRxiv Paper

*Kinshuk Singh. Week 7, Task 4.1. 2026-10-29.*

## Central Message

We present the first proof-of-concept study for agentic AI in biopharma.

## Supporting evidence

- A different method wins on each of the three targets tested: steered resampling
  on TrkA, independent sampling on IFNAR2, beam search on VEGFA.
- Independent sampling degrades monotonically with difficulty — ranks 2nd, 1st,
  then 4th of 5 as targets get harder.
- Guided search re-finds the same basin: beam search on IFNAR2 produced 36 raw
  successes that collapsed to 9 unique designs. Independent sampling produced 17
  that stayed 17 — not one near-duplicate.
- Evidence rests on n=3 targets, one hard, one seed per pair. No claim survives
  beyond this scope without replication.

## Title options

1. Inference-Time Search Strategies for Protein Binder Design: A Reproducibility
   Study with Agentic AI
2. Does Guided Search Help? Reproducing Inference-Time Compute Scaling for Protein
   Binder Design
3. What the Agent Got Right and Wrong: An Agentic Reproduction of Inference-Time
   Search for Protein Binder Design
4. An Agent Can Run the Cluster: Autonomous Reproduction of a Protein Design
   Pipeline, and the Errors That Go Unnoticed

## What this does not claim

- A single best method across all targets
- That guided search is better on hard targets in general (one observation)
- Anything about the 16 targets not yet run

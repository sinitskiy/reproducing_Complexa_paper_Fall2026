# Subtasks, Week 3 (Reproducing Complexa, Didi et al. ICLR 2026)

Numbering and ownership as posted by the professor. HPC access is granted for the
whole class, agentic runs don't require it as a precondition.

---

## A1. (URGENT) Manual for agentic AI runs in Claude Code Desktop
**Claimed by:** Poornima Tagaram

A video or detailed doc manual of a successful agentic AI run in Claude Code Desktop
for last week's prompt, detailed enough for any student (even bio) to reproduce
themselves.

---

## A2. Final version of the input to AI (AGENTS.md)
**Claimed by:** Srushti Patil

Single canonical `.md` file instructing the AI to reproduce Sec. 4.2 paragraph 1,
without naming the reference paper. One version only, in `AGENTS.md` on GitHub.

---

## A3. Agentic AI runs
**Claimed by:** Vishak Shashikumar, Venkat Neelraj Nitta, Vaibhav Yadav, Kinshuk Singh, Ritwik Mohan, Fnu Anukool

Several independent runs with the A2 prompt, varying settings (base model, effort
level, modifications of AGENTS.md, etc.). Log any infra issues on Teams and spend a
reasonable amount of time fixing them. Share all intermediate scripts/outputs, not
just final results.

---

## A4. Analysis of AI results
**Claimed by: Kinshuk Singh, Jiahe Cao**

Table on GitHub (`Analysis_of_AI_results.md`): rows = key questions from last week,
columns = each A3 run, cells = `-` (not attempted) / `H` (hallucinated) / `+`
(real, file-backed). Depends on A3 producing runs to grade.

---

## B1 / B2. Bio-focused subtasks
**Claimed by:** *(unclaimed, titles not yet set by professor)*

Proposed, pending confirmation:
- **B1**, biological sanity-check of `AGENTS.md`: find errors or insufficient info in `AGENTS.md`.
- **B2**, biological sanity-check of AI results: flag AI answers that are well-formed but
  biologically implausible.

Both feed A4's grading and depend on A3 producing at least one run.

---

## Forward-looking (non-blocking, not an official item)
Orchestration planning (LangGraph / Claude Agent SDK / custom harness) for future
sprints, only worth doing once A4's grading shows whether post-hoc file-checking is
enough or not. 

---

## Dependency summary

```
A1 (manual)               [independent]

A2 --> A3 --> A4
        |      ^
        +----> B1, B2 (feed A4)
```

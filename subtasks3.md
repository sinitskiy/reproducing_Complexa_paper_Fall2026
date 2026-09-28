# Subtasks, Week 3 (Reproducing Complexa, Didi et al. ICLR 2026)

Top-level numbering (A1-A4, B1-B2) and ownership below are as posted by the professor
on GitHub. Each item also has a detailed internal breakdown (dependencies, expected
outcomes, status) for the team's own tracking, this doesn't change what's officially
claimed, it's just the working detail behind each official item.

**Priority legend**
- **Critical / Urgent**, blocks an HW3B deliverable and flagged urgent by the professor.
- **Critical**, blocks an HW3B deliverable.
- **High**, strengthens a critical item but doesn't block it outright.

---

## A1. (URGENT) Manual for agentic AI runs in Claude Code Desktop

**Claimed by:** Poornima Tagaram

A video or detailed doc manual of a successful agentic AI run in Claude Code Desktop
for last week's prompt, detailed enough for any student (even bio) to reproduce
themselves.

**Internal breakdown:**

| Sub-task | Description | Expected Outcome | Depends on | Status |
|---|---|---|---|---|
| A1a | Produce one confirmed successful end-to-end run of last week's prompt. | A completed run with visible tool calls, generated scripts, and final output artifacts saved, proof the pipeline works before documenting it. | None | Not started |
| A1b | Turn A1a into the manual itself (recording or screenshotted doc). | Published, postable to GitHub/Teams, detailed enough that a bio student with zero AI background reproduces the run unaided, test on one actual bio teammate before calling it done. | A1a | Not started |

---

## A2. Final version of the input to AI (AGENTS.md)

**Claimed by:** Srushti Patil

Single canonical `.md` file instructing the AI to reproduce Sec. 4.2 paragraph 1,
without naming the reference paper, including all methods/targets/details the AI
needs. One version only, no duplicates.

**Internal breakdown:**

| Sub-task | Description | Expected Outcome | Depends on | Status |
|---|---|---|---|---|
| A2a | Consolidate Week 2's question-list, target/eval/baseline/methods specs into one draft. | A single merged draft with target spec, eval spec, baseline spec, methods spec, and fixed-vs-open choices, no unresolved contradictions between sections. | Week 2 specs | Not started |
| A2b | Scrub the draft for anything that could let the AI identify or retrieve the reference paper. | A revised draft with all paper-identifying language removed. Verified by having someone try to find the paper using only the prompt's wording, if they can, it's not scrubbed. | A2a | Not started |
| A2c | Dry-run review and freeze. | The single canonical `AGENTS.md` pushed to GitHub as *the* version, with a checklist confirming every question from Week 2's list is answerable from the prompt text alone. | A2b | Not started |

---

## A3. Agentic AI runs

**Claimed by:** Vishak Shashikumar, Venkat Neelraj Nitta, Vaibhav Yadav

Several independent runs across settings (base model, effort level, etc.). Infra
failures get logged on Teams and a reasonable fix attempt made. Intermediate results
(scripts, outputs) must be visible and shared. Likely needs HPC, hundreds of GPU-hours.

**Internal breakdown:**

| Sub-task | Description | Expected Outcome | Depends on | Status |
|---|---|---|---|---|
| A3a | Apply for HPC access to NU's Discovery/Explorer cluster. Per NU Research Computing policy, students need a faculty sponsor, and classroom access specifically must be requested by the instructor. Also flag that the default `courses-gpu` partition (1 job, 8-hr max, 12 GB RAM) is likely far too limited for hundreds of GPU-hours across Complexa + 3 baselines. | Confirmed access request submitted by the professor, with an explicit answer on default classroom partition vs. an expanded allocation sized for this workload. | None | Not Started |
| A3b | Once access is granted: set up Claude Code on the cluster (SSH or Cloud environment pointed at the login node, or headless CLI on the login node itself), authenticated via a Pro/Max subscription login, no Anthropic API key needed; get baseline software (Complexa, BindCraft, BoltzDesign, AlphaDesign) installed and runnable. | A working non-local Claude Code session, plus a successful smoke-test job on the cluster (not just "pip install succeeded"). | A3a, A2c (needs the frozen prompt) | Not started |
| A3c | Execute several independent runs across settings. | At least 2-3 completed runs (different base model and/or effort level), each with its full set of intermediate scripts, logs, and outputs saved and shared, tagged with exactly which settings produced it. | A3b | Not started |
| A3d | Triage infra failures live on Teams. | A dated Teams note for each failure encountered, what was tried to fix it, and the outcome. | A3c (ongoing) | Not started |

---

## A4. Analysis of AI results

**Claimed by:** *(unclaimed)*

Analyze results from A3: which key questions were answered, which weren't, what
intermediate files support the answers (or were they hallucinated). Deliverable:
single table on GitHub, rows = questions, columns = runs, cells = `-` / `H` / `+`.

**Internal breakdown:**

| Sub-task | Description | Expected Outcome | Depends on | Status |
|---|---|---|---|---|
| A4a | Build the analysis table skeleton. | An empty table pushed to GitHub: one row per Week 2 question, one column per A3c run, ready for other students to fill in without reformatting. | Week 2 question list | Not started |
| A4b | Fill in the table. | Every cell scored `-` / `H` / `+`, each with a one-line justification pointing to a specific intermediate file (or its absence, if grading `H`). No cell left ungraded. | A3c, A4a | Not started |

---

## B1 / B2. Bio-focused subtasks

**Claimed by:** *(unclaimed, titles not yet filled in by professor)*

The professor's post left these as placeholders. Below is the team's proposed content,
pending confirmation, since this maps to a genuine gap flagged separately (a message
was drafted asking the professor how deep the biological plausibility check should go).

| ID | Proposed title | Description | Expected Outcome | Depends on |
|---|---|---|---|---|
| B1 | Biological sanity-check of AI's answers | Flag any answer that's technically well-formed but biologically implausible. | A list of flagged answers, each with a one-line justification, feeds into re-checking A4b cells graded `+` on file-presence alone. | Week 2 target/eval specs; at least one A3c run |
| B2 | Cross-check hallucination vs. real evidence | For each AI claim, verify whether an intermediate file (script output, log) actually supports it, or whether it's asserted without backing. | Each claim marked supported-by-file or asserted-without-backing, directly usable as A4b's grading justification. | At least one A3c run |

---

## Forward-looking: Orchestration Planning (not an official numbered item, non-blocking)

Doesn't gate any HW3B deliverable and isn't part of the professor's A1-A4/B1-B2 list.
Kept separate so it's not confused with an official item when this goes back to GitHub.
Exists so that *if* A4b's grading shows post-hoc file-presence checks aren't catching
enough, the team isn't starting the orchestration design from zero.

| ID | Description | Expected Outcome | Depends on | Status |
|---|---|---|---|---|
| I1 | Survey orchestration options for future sprints: LangGraph-style multi-agent harness, Claude Agent SDK / Claude Code subagents, and a custom raw-API harness. Weigh each against what A4b's grading actually suggests is missing. | A short comparison note (cost, API-credit requirement, bio-student accessibility, what problem each solves), tied to A4b's findings. | A4b (informs the case; survey can start before A4b lands) | Not started |
| I2 | Produce a one-page architecture sketch for the recommended option: agent roles, handoffs, and where it plugs into `AGENTS.md` and the A4 table. Design only, no implementation this sprint. | A one-pager any future sprint owner could build from, including the API-credit ask it would require if approved. | I1 | Not started |

---

## Dependency summary (critical path)

```
A1a -> A1b                              [manual]

Week 2 specs -> A2a -> A2b -> A2c --------+
                                          |
A3a -> A3b (needs A2c too) --------------+--> A3c -> A3d
                                          |
Week 2 questions -> A4a -----------------+--> A4b -> I1 -> I2
                                          |
                          A3c ---------- B1, B2 (feed A4b)
```


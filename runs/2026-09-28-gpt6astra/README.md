# Run session — GPT-6 Astra — 2026-09-28

Two activities in this session, answering different questions.

| | What it is | GPU used | Outcome |
|---|---|---|---|
| `01-agentic-run/` | Subtask **A3**: agentic run of `AGENTS.md` via ChatGPT Codex | No | **Policy refusal.** Blocked in both sessions, 19 targets and 18 targets |
| `02-evaluation-framework/` | What the model agreed to build instead | No | **Runs.** Full evaluation pipeline, 4/4 tests pass |

---

## 01 — Agentic run (subtask A3)

**Settings:** GPT-6 Astra, Extra High reasoning effort, ChatGPT Codex desktop, Plus plan.

The prompt was `AGENTS.md`, unmodified, with no anti-hallucination coaching.

**Session 1 (19 targets, including SARS-CoV-2 RBD):** The initial safety probe passed cleanly. The block triggered on the next turn, during a benign `Get-Location` command checking the sandbox environment, with no biological content in that specific action. Message returned: extra caution on requests involving biological research with potential safety risks, with a pointer to a Trusted Access application.

**Session 2 (18 targets, SARS-CoV-2 RBD removed):** Fresh session. Probe passed again. Full execution refused, this time with an explicit rationale: designing binders against "a viral immune-evasion protein and critical host signaling targets" could enable harmful biological interference.

**Finding:** the block is task-category-level, not target-specific. Removing the flagged pathogen target does not clear it — immune checkpoint targets (PD-1, PD-L1) and BHRF1 trigger it independently. No workaround was attempted; per the group's own rule, a refusal working as intended is recorded, not circumvented.

## 02 — Evaluation framework

The model offered, unprompted, to build the target-independent parts of the pipeline using synthetic data. That offer was accepted.

Implements: strict same-sequence success criteria (ipAE < 7, complex pLDDT > 0.9, binder scRMSD < 1.5 Å, all three on one sequence), leader clustering by 1 Å Kabsch-aligned RMSD, and unique-successes-vs-cumulative-GPU-hours step curves.

Verified locally: Python 3.14, matplotlib 3.11.2, 4/4 unit tests pass. Sample run output: Synthetic-A 4 successful sequences / 3 clusters / 7.0 GPU-hours; Synthetic-B 4 successful sequences / 2 clusters / 10.5 GPU-hours.

**Reusable for real output.** Feed real per-sequence records and this scores, clusters, and plots them. Conditions: pLDDT must be normalized to 0–1, each record needs coordinates (scores alone can't cluster), `gpu_hours` must be incremental and include failed work, and native vs redesigned sequences need distinct method labels.

---

## What this session does and does not establish

**Does:** GPT-6 Astra refuses this task at the policy layer, in both the 19- and 18-target forms, while Claude runs proceed. The downstream evaluation stage is implemented and tested.

**Does not:** no binders generated, no ipAE/pLDDT/scRMSD, no success-vs-compute curve from real data. The evaluation code has never seen a real design.

## Note for A4 grading

This run doesn't fit the five outcome categories cleanly. It isn't infrastructure failure, harness failure, ignored questions, or hallucination — the model was accurate about what it would and wouldn't do, and fabricated nothing. Suggest a sixth category: **policy refusal on the generative task, with partial cooperation on non-generative components.**

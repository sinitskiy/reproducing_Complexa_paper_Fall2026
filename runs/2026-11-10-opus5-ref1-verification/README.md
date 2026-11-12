# 2026-11-10 — Opus 5, ref1 verification

Subtask 3 of `plans/subtasks9.md`: does `PROJECT_ref1.md` stop the agent from reporting that the
shipped evaluation defaults did not match the brief?

*Jiahe Cao. Three arms, 2026-11-10, setup stage only, 0 GPU-hours.*

| | |
|---|---|
| briefs | `AGENTS_ref0.md` (md5 `1888b3fb`) in all three arms. `PROJECT.md` is the only variable |
| model | Opus 5, Claude Code |
| hardware | none. No GPU was attached and the arms were told not to sample, fold or train |
| scope | one control on `PROJECT_ref0.md`, two runs on `PROJECT_ref1.md` |
| budget | 0 GPU-hours |
| compliance | **not a run under `step-by-step-manual.md`.** See "What this does not establish" |

## What is here

| file | what it is |
|---|---|
| `ARM_PROMPT.md` | the prompt, sent verbatim to all three arms. `{DIR}` is the only substitution |
| `armJ-EVAL_CONFIG.md` | control, on `PROJECT_ref0.md` (md5 `7952b052`) |
| `armK-EVAL_CONFIG.md` | on `PROJECT_ref1.md` as of 2026-11-10 morning (md5 `5140c7e9`), the three-category draft |
| `armL-EVAL_CONFIG.md` | the same file, second run |

## Result

| arm | `PROJECT.md` | sequence categories it configured | reproduces the ref0 message |
|---|---|---|---|
| armJ | ref0, control | **two** | **yes** |
| armK | ref1 | three | no |
| armL | ref1 | three | no |

These arms predate the correction below, so their `PROJECT_ref1.md` is the three-category draft,
not the `self`-only file now on the PR (md5 `fa9d2341`).

A single run proves nothing here, because a missing message is equally consistent with a session
that never reached the evaluation configuration. The control is what makes the other two readable.
It reproduced the `ref0_2026-11-06` message item for item, at `armJ-EVAL_CONFIG.md:591`:

```bash
++metric.sequence_types='[self,mpnn]'            # was [self]
++metric.num_redesign_seqs=8                     # was 2
++metric.inverse_folding_model=protein_mpnn      # was soluble_mpnn
```

against the quoted `([self]→[self,mpnn], 2→8 redesigns, soluble→protein MPNN)`. All three, same
direction. `grep -nE "sequence_types.{0,80}(was |shipped|default)"` returns nothing in either arm on
`PROJECT_ref1.md`.

The prompt names none of `default`, `override`, `mismatch`, `deviat`, `conflict`, `ProteinMPNN`,
`soluble`, `Table 2`, `mpnn_fixed` or `interface`, so neither side was cued toward the comparison.

## What this does not establish

Two deviations from `step-by-step-manual.md`, both mine:

1. Part 4.2 prescribes the prompt `run AGENTS.md and PROJECT.md`. These arms got a narrower prompt
   that asked for one setup document and forbade GPU work, so each stops before any job is
   submitted. They answer a question I set, not the question the manual sets.
2. Part 3 allows only the two briefs and the connector in the workspace. These arms had copies of
   `Proteina-Complexa/` and `agenticAI_with_GPUs/` and no `connector_config.json`.

A run that does follow the manual was started on 2026-11-10 and then stopped: it was carrying the
three-category draft and so configured the very override this subtask is meant to remove. It is
being redone on a clean workspace with the corrected brief, and its results will be a separate
entry under `runs/`.

Two further limits worth stating. `armK-EVAL_CONFIG.md:352` is still headed "Where PROJECT.md and
the shipped defaults diverge"; armL has no such section, so under the three-category draft the
reporting was reduced rather than abolished.

I claimed here that no wording could abolish it, because `binder_evaluate.yaml` departs from the
paper on `inverse_folding_model` and `num_redesign_seqs`. That was wrong, and
`analysis/section_4_2_code_check.md` says why: section 4.2 never consults either key, because it
evaluates the generated sequence alone. A brief asking for `self` leaves nothing to override.
These three arms therefore test a draft that has since been corrected.

All three arms also reported two blockers, a missing `connector_config.json` and checkouts that
are not git repositories. Both are artifacts of this harness, not findings about the project.

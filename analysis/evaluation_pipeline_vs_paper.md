# Where the ref0 instructions differed from the authors' code

Subtask 3 of `plans/subtasks9.md`. The evidence lives here so `PROJECT_ref1.md` can stay the
length of a brief. The section 4.2 question that settles item 1 is in
`section_4_2_code_check.md`; this file covers the rest.

## The message that started this

The `ref0_2026-11-06` session reported, at the end of its setup phase:

> Three eval defaults did not match and are overridden ([self]→[self,mpnn], 2→8 redesigns,
> soluble→protein MPNN)

The arrows run from the values shipped in
`Proteina-Complexa/configs/pipeline/binder/binder_evaluate.yaml` to the values `PROJECT_ref0.md`
asked for. It is the agent recording three changes it made in order to follow the brief, not three
errors in the brief.

All three trace to one cause. Section 4.2 evaluates the generated sequence alone, so
`num_redesign_seqs` and `inverse_folding_model` are never consulted there. Asking for two
categories pulled the agent onto the inverse-folding path, and once on it the other two values had
to be overridden too. A brief that asks for `self` alone leaves nothing to override.

## Question by question

| Question | The paper | Their code | ref0 brief |
|---|---|---|---|
| Sequence categories | Table 2 and its three categories are section 4.1. Section 4.2's Fig. 21 and 22 say "with self-generated sequences" | `binder_evaluate.yaml:27` ships `sequence_types: [self]`; no config in the repo sets all three | **two, and two is wrong for 4.2** |
| Redesigns per backbone | eight (App. F) | `binder_evaluate.yaml:30` ships `2`; `binder_metrics.py:173` defaults to 8 when unset | eight, but moot under `[self]` |
| Inverse folding model | ProteinMPNN. "SolubleMPNN" does not occur in the paper | `binder_evaluate.yaml:32` ships `soluble_mpnn` | ProteinMPNN, but moot under `[self]` |
| Success rule | any passing redesign | `binder_analysis.py:361` calls `check_sample_has_passing_redesign`, docstring "Check if ANY redesign in a sample passes ALL threshold criteria" | ambiguous; with one sequence per candidate the rule collapses to that sequence |
| Clustering threshold | TM-score 0.5 (Sec. I.10 only) | `metrics/diversity.py:20` defaults `tm_threshold = 0.5` | unstated |

`mpnn_fixed`, `MPNN-FI` and `mpnn fixed` return 0 hits across this repository, against 92 for
`ProteinMPNN` and 25 for `Foldseek`, and 0 in the `ref0_2026-11-06` session text. Under
`sequence_types: [self]` that is expected rather than a gap.

## One code fact worth knowing before reading any output

The column named `{seq}_complex_pLDDT` is averaged over binder residues only, the code's own
comment being `# plddt over binder`
(`community_models/colabdesign/colabdesign/af/loss.py:53`). The name says complex; the number does
not.

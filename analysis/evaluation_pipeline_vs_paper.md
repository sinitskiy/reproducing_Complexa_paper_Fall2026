# What the Complexa authors evaluated, and where our ref0 instructions differed

Subtask 3 of `plans/subtasks9.md`. The evidence lives here so that `PROJECT_ref1.md` can stay the
length of a brief.

## The message that started this

The `ref0_2026-11-06` session reported, at the end of its setup phase:

> Three eval defaults did not match and are overridden ([self]→[self,mpnn], 2→8 redesigns,
> soluble→protein MPNN)

The arrows run from the values shipped in
`Proteina-Complexa/configs/pipeline/binder/binder_evaluate.yaml` to the values `PROJECT_ref0.md`
asked for. It is the agent recording three changes it made in order to follow the brief, not three
errors in the brief. On two of the three the brief was already right.

## What the paper and their code actually say

| Question | The paper | Their code | Our ref0 brief |
|---|---|---|---|
| Sequence categories | Table 2 reports three: Self, MPNN, MPNN-FI. Sec. 4.1 asks for redesign "with and without preserving interface residues" | `binder_evaluate.yaml:27` ships `sequence_types: [self]`, with `#[self, mpnn, mpnn_fixed]` commented beside it | **two** |
| Redesigns per backbone | eight (App. F) | `binder_evaluate.yaml:30` ships `2`; the code's own `binder_eval_utils.py:50` sets `DEFAULT_NUM_REDESIGN_SEQS_PROTEIN = 8` | eight, correct |
| Inverse folding model | ProteinMPNN. "SolubleMPNN" does not occur in the paper | `binder_evaluate.yaml:32` ships `soluble_mpnn` | ProteinMPNN, correct |
| Success rule | any passing redesign | `binder_analysis.py:361` calls `check_sample_has_passing_redesign`, whose docstring is "Check if ANY redesign in a sample passes ALL threshold criteria" | ambiguous |
| Clustering threshold | TM-score 0.5 (Sec. I.10) | `src/proteinfoundation/metrics/diversity.py:20` sets `tm_threshold: float = 0.5` | unstated |

One row is a real error. Item 1 asked for two of the three categories, so a unique-success count
produced under it is missing a column of Table 2 and cannot be compared with the published numbers.
Code search over this repository returns 0 hits for `mpnn_fixed`, `MPNN-FI` and `mpnn fixed`,
against 92 for `ProteinMPNN` and 25 for `Foldseek`. The `ref0_2026-11-06` session text contains 0
occurrences of `mpnn_fixed` as well, which is what a brief asking for two categories produces.

The other two rows are the shipped config departing from the paper while the brief followed it.

## Two things the brief cannot fix

`binder_evaluate.yaml` differs from the paper on `inverse_folding_model` and `num_redesign_seqs`.
Any brief faithful to the paper therefore makes a faithful agent override those two keys and report
that it did. Getting rid of that report means pinning the paper's values in a checked-in evaluation
config, not adding prose to the brief.

Separately, two code facts that will bite whoever reads the output. The column named
`{seq}_complex_pLDDT` is averaged over binder residues only, the code's own comment being
`# plddt over binder` (`community_models/colabdesign/colabdesign/af/loss.py:53`). And Foldseek
switches to `easy-multimercluster` at `--multimer-tm-threshold 0.65` when handed multi-chain PDBs
(`metrics/diversity.py:24,91-125`), so the TM-score 0.5 threshold holds only if the binder chain is
extracted first.

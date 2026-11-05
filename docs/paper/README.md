# Paper skeleton

LaTeX source for the bioRxiv submission. Build with:

```
latexmk -pdf manuscript.tex
```

(`make` also works where GNU Make is installed; it is not on Windows by
default, so latexmk is the portable route.)

Working title:

> **An Agent Can Run the Cluster: Autonomous Reproduction of a Protein Design
> Pipeline, and the Errors That Go Unnoticed**

`manuscript.pdf` is committed, not ignored — most of the team cannot build
LaTeX locally. Rebuild and commit it whenever the text changes.

## Where the layout comes from

The structure is copied from the three preprints by the same group, all of
which are already in `refs.bib`:

| DOI | Short |
|---|---|
| `10.64898/2026.06.23.734132` | Gulluoglu et al., *Three Case Studies* |
| `10.64898/2026.06.24.734302` | Ahmed et al., *Real Science Is Harder Than Benchmarks I* |
| `10.64898/2026.09.03.749176` | Bhutada et al., *…II* |

What all three do, and what this skeleton therefore does:

- Two-column body under a single-column title/author/abstract block.
- **Unnumbered** headings. No numbered sections anywhere.
- Section order: Abstract → Introduction → Results → Discussion → **Methods** →
  Acknowledgements → References → Appendix. Methods comes *after* Discussion.
- Subsections are bold **run-in heads ending in a period**, not display
  headings — use the `\runin{...}` macro. The Introduction and Discussion have
  none; Results and Methods are built entirely from them.
- Superscript numeric (Vancouver) citations, `\cite{}` via natbib.
- Author line: superscript letters key affiliations, `*` marks equal-contribution
  co-first authors, `§` marks the corresponding author.
- **No** keywords line, data availability, code availability, author
  contributions or competing-interests section in the body. bioRxiv collects the
  competing-interest statement at submission.
- Tables and figures inline where first discussed, with multi-sentence captions
  that *state the finding* rather than naming the contents.
- Methods always ends with a **"Use of AI in preparing this manuscript"**
  run-in paragraph. All three reference papers carry one.
- The Appendix holds the verbatim prompts given to the AI systems; Results
  refers to it as "(see Appendix)".

## Files

```
manuscript.tex                preamble, front matter, include list
sections/00_abstract.tex      one paragraph, beats mapped to R1-R4
sections/01_introduction.tex  unsubdivided, ~6-9 paragraphs
sections/02_results.tex       one run-in head + one figure per Result
sections/03_discussion.tex    unsubdivided, concessive, ~6-10 paragraphs
sections/04_methods.tex       run-in head per paragraph
sections/05_acknowledgements.tex
sections/06_appendix.tex      verbatim prompts, supplementary tables
refs.bib                      copied from ../../analysis/bibliography.bib
figures/                      figure sources
```

`refs.bib` is a **copy**, not a link. Re-copy it when
`analysis/bibliography.bib` changes.

## Drafting conventions

Every slot is a `\todo{...}`, which renders in grey so nothing unfilled can
pass unnoticed in the PDF. Delete the `\todo` macro definition from
`manuscript.tex` before submission — the build then fails loudly on anything
left unwritten.

Results is built around the four Results in the HW8B plan, one run-in head and
one multi-panel figure each:

| | Result |
|---|---|
| R1 | The agent reproduced the whole pipeline on GPUs |
| R2 | The original results are partly confirmed, partly questioned |
| R3 | The most capable model tier was not required |
| R4 | Error classes the run reported as success, and how to catch them |

Content hooks already in the repo:

- `docs/PAPER_CENTRAL_MESSAGE.md` — title options and the central claim
- `docs/figures_for_our_paper.md` — figure caption templates
- `findings/ERROR_REGISTER.md` — material for the agent-failure results
- `analysis/previous_literature.md` — related-work notes

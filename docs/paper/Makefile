PDF = manuscript.pdf

all: $(PDF)

$(PDF): manuscript.tex refs.bib $(wildcard sections/*.tex) $(wildcard figures/*)
	latexmk -pdf -interaction=nonstopmode -halt-on-error manuscript.tex

clean:
	latexmk -C
	rm -f *.bbl *.blg

.PHONY: all clean

# From MLPerf Inference to MLPerf Endpoints: Lessons from Benchmarking AI Serving

ISCA 2027 Industry Track submission. Abstract due December 6, full paper December 13, 2026.
Limit: 11 pages excluding references.

This is a private working repository for coauthors. Please do not share the draft outside the author list.

## Build

```bash
latexmk -pdf main.tex          # builds main.pdf (recent TeX Live)
bash draft.sh v2               # builds a stamped review copy in drafts/ and tags draft-v2
```

`main.pdf` is the clean build used for submission. Review copies carry a gray stamp on every page
(draft label, commit, date) so comments map back to the exact source.

## Reproduce the data, figures, and tables

Every number, figure, and generated table in the paper is rebuilt from the published MLPerf result
files in `data/raw/` by one script. Nothing is downloaded during the rebuild.

**1. Install the tools.**

- Python 3 (built with CPython 3.14) and the pinned packages:
  ```bash
  python3 -m pip install -r artifact/requirements.txt
  ```
- TeX Live with `latexmk` and BibTeX.
- `pdftotext` and `pdfinfo` from poppler (`brew install poppler` on macOS, `apt install poppler-utils` on Linux).

**2. Run the rebuild** from the repository root:

```bash
bash artifact/reproduce.sh                        # full run, a few minutes
PYTHON=/path/to/python3 bash artifact/reproduce.sh   # use a specific interpreter
```

It runs each stage in order:

1. It moves every generated output aside, so a stale file cannot pass for a new one.
2. It runs every analysis from `data/raw/` to `artifact/analyses/<unit>/results.json`.
3. It draws the figures and generated tables and writes `artifact/numbers/numbers.tex`.
4. It checks that every number printed in the prose traces to an analysis result.
5. It builds `main.pdf`.
6. It compares each output with the copy it moved aside.

A good run ends with `REPRODUCE OK`. A failure names the step and its log
(under `$TMPDIR/reproduce-<timestamp>/logs/`).

**3. After an intended change** to an analysis or a figure, the outputs differ from the previous run
by design. Run once with `--accept-changes` to record the new outputs, then once more without it to
confirm the result is stable:

```bash
bash artifact/reproduce.sh --accept-changes
bash artifact/reproduce.sh
```

Commit the regenerated `results.json`, figure, `numbers.tex`, and `provenance.yml` files together
with the code change. [`artifact/README.md`](artifact/README.md) covers the stages, the provenance
records, and the exact package versions. [`data/RAW_DATA_INVENTORY.md`](data/RAW_DATA_INVENTORY.md)
says where each raw file came from.

## Layout

```
main.tex              preamble, \val{} number macro, section inputs
sections/             one .tex file per section (abstract, sec1_intro ... sec8_conclusion)
references.bib        bibliography
artifact/             every number, figure, and generated table in the paper
  analyses/<unit>/    analysis.py + results.json + METHOD.md per analysis unit
  numbers/            registry.yml -> numbers.tex (the \val{key} values the prose prints)
  figures/figNN_*/    plot.py + the figure PDF
  tables/tabNN_*/     table.py (Tables I, II) or hand-kept .tex with SOURCES.md (Table IV)
  claims/, verify/    claim provenance and the prose-number check
  sources/            cached rule documents and public pages the paper cites
  reproduce.sh        rebuilds everything from data/raw and checks it
data/raw/             published MLPerf result files and public sources (read only)
drafts/               stamped review copies that were shared
submission/           HotCRP abstract text
```

## Editing rules

- **Numbers.** Every data-derived number in the prose is printed by `\val{key}` from
  `artifact/numbers/numbers.tex`. Do not type a computed number into the text. If you need a new
  one, say so in a comment or an issue and it will be added to the analysis code.
- **Neutral naming.** The paper text names no vendor, chip, cloud, or product. Submitters appear as
  Sub-A through Sub-E. Model names, HBM generations, and cited benchmark names are fine. Files under
  `artifact/` and `data/` may name systems so the analysis stays exact.
- **Tables I and II are generated.** Edit `artifact/tables/tab0*/table.py`, not the `.tex` output.
- **Sources.** Every factual claim about another benchmark or about the MLPerf rules is sourced in
  `artifact/tables/tab04_related/SOURCES.md` or the cited rule documents. Please add the source with
  any new claim.

## How to contribute

- Comments on the shared PDF: cite draft, page, and line, for example "v1 p5 l.312".
- Edits: open a branch and a pull request against `main`, one topic per pull request. Keep changes
  to the sections you own where possible, since the paper is already at its page limit and any
  added sentence needs a matching cut.

## Check before merging

```bash
bash artifact/reproduce.sh     # ends with REPRODUCE OK
```

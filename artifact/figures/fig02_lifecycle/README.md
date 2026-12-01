# Figure 2: Model lifecycle, suite coverage, and model half-life

Paper label `fig:lifecycle`, printed as Figure 2 on page 3 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec2_corpus.tex` as a full-width figure with three panels: (a) a full-width heatmap on top, then (b) suite coverage and (c) model half-life side by side beneath it. The panel heads are set in the `.tex` (`\figpanelhead`): "a Submitters per model family, by workload type and era", "b Suite coverage per round", "c Model half-life".

## Caption (as compiled)

> MLPerf renews its datacenter suites in years, and after v5.0 submitters ran a shrinking share of Inference. (a) Closed datacenter submitters per round for each of the 23 Inference model families, grouped by workload type. Shaded column bands mark the generative and stateful eras, each opened by the first round of its type. A red bar marks a retired family's last round, labeled with its final over its peak submitters. (b) Families offered and median families per submitter (left) and mean coverage (right, 0 to 1). (c) Share of a snapshot's workloads still measured against months after the snapshot; dots mark each suite's half-life, where the share falls to one half.

## Files

- `plot_a_heatmap.py`: panel (a). Writes `fig_model_heatmap.pdf` and `fig_model_heatmap.png`.
- `plot_b_coverage.py`: panel (b). Writes `fig_suite_coverage.pdf` and `fig_suite_coverage.png`.
- `plot_c_halflife.py`: panel (c). Writes `fig_halflife.pdf` and `fig_halflife.png`.
- `provenance.yml`: generated; one record per script (labels `fig:lifecycle (a)`, `(b)`, `(c)`; each run replaces its own record and keeps the others).
- `README.md`: this file.

The PNG files are 300 dpi previews; the paper includes the PDFs.

## Inputs

Keys read, from `provenance.yml`:

- (a) [`artifact/analyses/lesson1/results.json`](../../analyses/lesson1/results.json): `submitters_matrix`, `family_order`, `family_public_names`, `lifecycle`, `inf_rounds`. [`artifact/analyses/generations/results.json`](../../analyses/generations/results.json): `type_definitions` (workload type of each family and the type names), `era_rounds` (Closed datacenter rounds in each era). Methods: [`lesson1/METHOD.md`](../../analyses/lesson1/METHOD.md), [`generations/METHOD.md`](../../analyses/generations/METHOD.md).
- (b) [`artifact/analyses/lesson1/results.json`](../../analyses/lesson1/results.json): `coverage_by_round`, `inf_rounds`.
- (c) [`artifact/analyses/halflife/results.json`](../../analyses/halflife/results.json): `survival_series`, `headline`. Method: [`halflife/METHOD.md`](../../analyses/halflife/METHOD.md).

## What each visual element encodes

Panel (a), heatmap:

- Two blocks side by side on one canvas with the same round columns. Left block: rows of Gen I Predictive families. Right block: Gen II Generative, then Gen III Stateful agentic. Each group has a bold header row with the type name from `type_definitions`; within a group, rows keep `family_order`. Rows are labeled with public model names.
- Each cell prints the number of distinct Closed datacenter submitters of that family in that round (`submitters_matrix`); a single-hue blue scale (light to dark navy) repeats the number. Digits are white on cells above 0.42 of the maximum and dark otherwise. Empty rounds have no cell.
- Column bands: no shading for the predictive era, light gray for the generative era, a slightly darker gray for the stateful era. Era labels ("Predictive era", "Generative era", "Stateful era") sit above the round labels with a white halo, and a dotted slate line marks the start of each later era.
- A vermilion vertical bar just right of a retired family's last cell marks its exit round; the number beside it (vermilion, white halo) is `lifecycle.final_over_peak`.
- A gray note along the bottom edge repeats the key: cell, red bar, shaded columns.

Panel (b), suite coverage (two strips side by side):

- Left strip: gray bars are families offered (`families_offered`) and blue dots the median families per submitter (`median_families_per_submitter`), on one families axis (0 to 12).
- Right strip: the vermilion line with dots is mean coverage (`mean_coverage_frac`) on its own 0 to 1 axis.
- Round labels are rotated 90 degrees; one legend row above both strips.

Panel (c), model half-life:

- Step lines (post-step on the stored monthly grid) give the share of a snapshot's workloads still measured against months after the snapshot (`survival_series`): Inference datacenter blue, Training teal, SPEC CPU slate.
- A dotted gray horizontal line marks one half. A dot in each suite's color sits at (`headline.<suite>.halflife_months`, 0.5).
- Direct labels in each suite's color print the half-life in whole months ("Inference ... mo", "Training ... mo", "SPEC CPU ... mo").

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current scripts.

- `plot_a_heatmap.py:56-65`: assigns round columns to eras from `era_rounds`, asserting the eras tile `inf_rounds` in order (`:58`, `:63`).
- `plot_a_heatmap.py:66`, `:117`: shade = count / maximum count over all families (`vmax`); `:119` switches digit color at 0.42 of the maximum.
- `plot_a_heatmap.py:90-103`: era bands, era labels, and dotted era lines (placement only).
- `plot_a_heatmap.py:120-126`: exit bar at the retired family's exit round; final/peak printed with two decimals (`"%.2f"`, `:125`).
- `plot_a_heatmap.py:70-83`: layout in inches and the color map (drawing choices, not data).
- `plot_b_coverage.py:44-50`: layout in inches (4.62 x 1.42 in, two strips); `:55` and `:63`: fixed y ranges 0 to 12 families and 0 to 1 coverage. No data value is transformed in panel (b).
- `plot_c_halflife.py:41`: step drawing of the stored monthly series; `:43`: half-life dot at (`halflife_months`, 0.5).
- `plot_c_halflife.py:45`: log x axis from 6 to 300 months; `:59` ticks at 6, 12, 24, 60, 120, 240. Five series (Training, Inference, SPEC CPU, SPEC family, TPC) with a legend. Inputs for the classic suites: `artifact/sources/benchmark_renewal/spec_workloads.json` and `tpc_workloads.json`. The monthly step can cross 0.5 a month or two after the dot, which marks the exact breakpoint.
- `plot_c_halflife.py:55-57`: half-life months printed with `%.0f` (rounded to whole months); label positions are layout.

## Caveats

- (a) Grouping is by workload type (`type_definitions`), and eras are spans of time (`era_rounds`), so predictive rows run on into the generative and stateful eras.
- (b) The coverage decline the text describes is after v5.0 only (lesson1 METHOD).
- (c) The half-life is computed on a finer grid than the monthly series drawn, so a dot can sit slightly off its step. Inference uses the datacenter track; `halflife/METHOD.md` explains why the edge half-life is not reported as a suite property. The share is not monotone, because snapshots drop out of the average as months grow (METHOD.md).

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig02_lifecycle
/usr/local/bin/python3 plot_a_heatmap.py
/usr/local/bin/python3 plot_b_coverage.py
/usr/local/bin/python3 plot_c_halflife.py
```

Each run rewrites its record in `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

# Figure 2: Model lifecycle, suite coverage, and model half-life

Paper label `fig:lifecycle`, printed as Figure 2 on page 3 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec2_corpus.tex` as a full-width figure. `plot.py` draws all three panels into one file, `fig_lifecycle.pdf` (7.0 x 4.38 in), with their panel letters and titles: (a) a heatmap across the top with a first-workload strip under it, then (b) suite coverage and (c) model half-life side by side beneath it.

## Caption (as compiled)

> Models turn over in two to two and a half years, and after v5.0 the median submitter ran fewer of the models offered. (a) Closed datacenter submitters per Inference model family (rows) and round (columns), darker for more, with the generative and agentic eras shaded. A red bar ends a retired family, labeled with its last round's submitters over its busiest round's, and framed cells mark the first round of the Gen III families. The strip below, on its own month axis, gives the round in which each MLPerf suite added its first Gen III workload. (b) Families offered (gray bars), the median number a submitter ran (blue bars), and mean coverage, the share of offered families a submitter ran (red line). (c) Share of a snapshot's workloads still in the suite after a delay, on a log axis, with the SPEC and TPC curves dashed or dotted. Markers show half-lives, also given in the key, of 24 months for Training and 29 for Inference, against 58 for the SPEC family (SPEC's benchmarks other than CPU, embedded, graphics, and tools), 107 for SPEC CPU, and 220 for TPC. A curve can step up at long delays, where few snapshots remain.

## Files

- `plot.py`: reads the `results.json` files named under Inputs and writes `fig_lifecycle.pdf` (the file the paper includes) and `fig_lifecycle.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

Keys read, from `provenance.yml`:

- (a) [`artifact/analyses/lesson1/results.json`](../../analyses/lesson1/results.json): `submitters_matrix`, `family_order`, `family_public_names`, `lifecycle`, `inf_rounds`. [`artifact/analyses/generations/results.json`](../../analyses/generations/results.json): `type_definitions` (workload type of each family and the type names), `era_rounds` (Closed datacenter rounds in each era). [`artifact/analyses/suites_state/results.json`](../../analyses/suites_state/results.json): `era_boundaries` (`stateful_entries_by_suite`, `suites_with_stateful_workload`) for the strip under the heatmap. Methods: [`lesson1/METHOD.md`](../../analyses/lesson1/METHOD.md), [`generations/METHOD.md`](../../analyses/generations/METHOD.md).
- (b) [`artifact/analyses/lesson1/results.json`](../../analyses/lesson1/results.json): `coverage_by_round`, `inf_rounds`.
- (c) [`artifact/analyses/halflife/results.json`](../../analyses/halflife/results.json): `survival_series`, `headline`. Method: [`halflife/METHOD.md`](../../analyses/halflife/METHOD.md).

## What each visual element encodes

Panel (a), heatmap and strip:

- Two blocks side by side on one row scale, with the round columns split at the end of the predictive era. Left block: Gen I rows over every round. Right block: Gen II, then Gen III rows over the generative and stateful era rounds. Each group has a bold header row with its type name from `type_definitions.names`; within a group, rows keep `family_order`. Rows are labeled with public model names.
- Each cell prints the number of distinct Closed datacenter submitters of that family in that round (`submitters_matrix`); a single-hue blue scale repeats the number. Digits are white on cells above 0.43 of the maximum and dark otherwise. Empty rounds have no cell.
- Column bands: no shading for the predictive era, light gray for the generative era, a slightly darker gray for the stateful era. The generative band stops above the Gen III rows, so they stay white before their era. Era labels sit above the round labels; the stateful era label is the Gen III type name without its "Gen III " prefix. A dashed slate line marks the start of each later era, broken where a label or exit bar sits on it.
- A vermilion bar just right of a retired family's last cell marks its exit round; the number beside it (vermilion, bold at 0.5 or more) is `lifecycle.final_over_peak`.
- Families whose first round is the latest round get a framed cell, a dotted leader from the row label, and a bracket labeled "first round".
- The strip under the heatmap has its own month axis: one diamond per suite at the month of its first Gen III workload (`era_boundaries.stateful_entries_by_suite`), labeled with the suite and round; each month's entries are centered in their month bin. Its title is built from the same short type name.

Panel (b), suite coverage (two strips stacked on one round axis):

- Upper strip: mean coverage (`mean_coverage_frac`) as a vermilion line with dots on a 0 to 1 axis, with the pre-v5.1 minimum as a dotted reference and the v5.1 value labeled.
- Lower strip: gray bars are families offered (`families_offered`) and narrow blue bars the median families per submitter (`median_families_per_submitter`), on one families axis.
- Rounds from the generative era on are shaded, and a dashed vermilion line marks v5.1. Direct labels name the "offered" and "median run" bars. The panel title states the v5.1 coverage and, when offerings held, the families offered.

Panel (c), model half-life:

- Step lines (post-step on the stored monthly grid) give the share of a snapshot's workloads still measured against months after the snapshot (`survival_series`) for Training, Inference datacenter, SPEC family, SPEC CPU, and TPC, on a log month axis (6 to 300) with a years axis on top.
- A solid hairline marks one half. A marker in each series' style sits at (`headline.<series>.halflife_months`, 0.5); each legend entry prints its half-life in whole months.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:62-71`: assigns round columns to eras from `era_rounds`, asserting the eras tile `inf_rounds` in order (`:64`, `:69`).
- `plot.py:72`, `:153`: shade = count / maximum count over all families (`vmax`); `:156` switches digit color at 0.43 of the maximum.
- `plot.py:309-310`: the short stateful name is `type_definitions.names.stateful` without its "Gen III " prefix (asserted present).
- `plot.py:410`: final/peak printed with two decimals (`.2f`); bold at 0.5 or more (`:412`).
- `plot.py:300-304`, `:439-441`: the panel (a) title counts the families in `family_order`, the retired families, and the retired families with `final_over_peak` of 0.5 or more.
- `plot.py:445-495`: strip entries binned by calendar month and centered in their bin (placement only).
- `plot.py:210`, `:213`, `:249-250`: panel (b) coverage values printed with two decimals; `:207-209` the dotted reference is the minimum mean coverage before v5.1.
- `plot.py:259`: log x axis from 6 to 300 months; `:287`: half-life months rounded to whole months in the legend.
- `plot.py:520`: the panel (c) title is a fixed string, not computed from `headline`.

## Caveats

- (a) Grouping is by workload type (`type_definitions`), and eras are spans of time (`era_rounds`), so predictive rows run on into the generative and stateful eras.
- (b) The coverage decline the text describes is after v5.0 only (lesson1 METHOD).
- (c) The half-life is computed on a finer grid than the monthly series drawn, so a dot can sit slightly off its step. Inference uses the datacenter track; `halflife/METHOD.md` explains why the edge half-life is not reported as a suite property. The share is not monotone, because snapshots drop out of the average as months grow (METHOD.md).

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder (stage 3, step `fig02/plot`). To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig02_lifecycle
/usr/local/bin/python3 plot.py
```

The run rewrites its record in `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

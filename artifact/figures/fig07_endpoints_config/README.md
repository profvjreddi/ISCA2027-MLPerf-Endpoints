# Figure 7: Declared configuration along one Endpoints curve

Paper label `fig:endpoints-config`, printed as Figure 7 on page 11 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec5b_findings.tex` as a column-width figure:
`\includegraphics[width=0.92\columnwidth]{artifact/figures/fig07_endpoints_config/fig_endpoints_config.pdf}`.

## Caption (as compiled)

> One published curve mixes many configurations. One v1.0 curve of Kimi K3 (Sub-A, HBM4 tray, 48 accelerators, 13 load points). Top, system output throughput, unconnected because each point declares its own configuration. Bottom, declared settings per point (prefill and decode as pools x accelerators per pool, drafter length in draft tokens per step, compute trays in use, accelerators used of the 48 provisioned), with a cell shaded where its value differs from the point to its left; a tray holds 4 accelerators. The dots are Sub-A's dashed red HBM4 curve of Figure 6c. Concurrency is evenly spaced, not to scale, and 192 and 193 are separately published points.

## Point it carries

Submitters retune along a curve, so a published curve is an envelope of configurations and every point must declare its own.

## Files

- `plot.py`: reads only the `results.json` files named under Inputs and writes `fig_endpoints_config.pdf` (the file the paper includes) and `fig_endpoints_config.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

Keys read, from `provenance.yml`:

- [`artifact/analyses/findings-curves/results.json`](../../analyses/findings-curves/results.json): `fig6b_series` (the drawn curve: per point concurrency, system tokens/s, partition string, drafter length, trays in use, plus the submitter label and provisioned accelerators) and `e2_figb_curve` (asserted to be the same curve with the same number of points). Method: [`findings-curves/METHOD.md`](../../analyses/findings-curves/METHOD.md).
- [`artifact/analyses/pools_inuse/results.json`](../../analyses/pools_inuse/results.json): `fig7_curve_points` (accelerators in pools at each concurrency, the "Acc. used" strip). Method: [`pools_inuse/METHOD.md`](../../analyses/pools_inuse/METHOD.md).
- [`artifact/analyses/endpoints/results.json`](../../analyses/endpoints/results.json): `table2_rows` (to find the curve's row, assert its point and accelerator counts, and name its accelerator class) and `display_names` (the printed model name and accelerator class).

## What each visual element encodes

- Panel header "Declared configuration changes with load". A gray note at top left gives the submitter, accelerator class, model, accelerators provisioned, and number of points.
- Top: system output throughput in thousands of tok/s per load point, vermilion red dots only (each point is a separately declared configuration, so no line joins them). The red matches Sub-A's HBM4 curve in Figure 6c.
- Bottom: five strips, one cell per load point, top to bottom "Prefill", "Decode", "Drafter", "Trays", "Acc. used". Prefill and decode cells read pools x accelerators per pool; drafter is draft tokens per step; trays are compute trays in use; acc. used is accelerators in pools of the provisioned total. A cell is shaded salmon when its value differs from the point to its left, and pale gray otherwise; the script prints the grayscale luma of both fills, so the change reads in grayscale.
- x axis: concurrency (sessions), rotated labels, evenly spaced and not to scale.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:39`: maps each concurrency to `accelerators_in_pools` from `pools_inuse` `fig7_curve_points`.
- `plot.py:45`: asserts the drawn curve is `e2_figb_curve` with the same number of points.
- `plot.py:48-59`: the internal accelerator code (Acc-k) by first appearance in `table2_rows`, and an assert that the curve's row has the drawn point and accelerator counts (label and check only).
- `plot.py:61-63`: printed accelerator class and model name from `display_names`.
- `plot.py:71`, `:76`: system tokens/s divided by 1e3 for the y axis; `:77` y limit at 1.15 x the largest value.
- `plot.py:79-81`: the curve note (placement only).
- `plot.py:88-90` `pool()`: the pool cell text "NxM" is parsed from the stored `partition` string by regex.
- `plot.py:108`: a cell is shaded when its value differs from the previous load point.
- `plot.py:102-104`: grayscale luma of the two fills, printed to stdout only.
- `plot.py:116`: concurrency tick labels printed with a thousands separator.

## Caveats

- The drawn curve is one of the declaring v1.0 curves; how many curves change a declared setting along the curve is in `findings-curves` (`e2_curves_declared_config_varies`), which the text states.
- Configuration is declared by the submitter, not measured.

## Rebuild

```bash
cd artifact/figures/fig07_endpoints_config && /usr/local/bin/python3 plot.py
```

`artifact/reproduce.sh` runs it in its figure stage. Each run rewrites `provenance.yml` (paper label, script sha256, command, git commit, every `results.json` read with the keys read, raw inputs, and output hashes) and exits 1 on provenance drift.

# Figure 7: Declared configuration along one Endpoints curve

Paper label `fig:endpoints-config`, printed as Figure 7 on page 11 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec5b_findings.tex` as a one-column figure:
`\includegraphics[width=0.92\columnwidth]{artifact/figures/fig07_endpoints_config/fig_endpoints_config.pdf}`.

## Caption (as compiled)

> A published curve changes its configuration from one load point to the next. The curve is Sub-A's HBM4 Kimi K3 curve of Figure 6c, 13 load points on 48 provisioned accelerators. (a) Throughput at each point, unconnected because each point declares its own configuration. (b) Each point's declared prefill and decode workers or ranks (workers x accelerators per worker, where one pool can hold several ranks), one row per worker layout, with a gray line where the layout repeats and a dark rule where it changes, 8 times in 12 steps. The strip below gives the drafter length (draft tokens per step). Blue squares and the blue band mark points on all provisioned accelerators, and red dots and the red band mark points on 32. Each band gives its compute trays in use (4 accelerators each). Columns are evenly spaced, and 192 and 193 are separate published points.

## Point it carries

Submitters retune along a curve, so a published curve is an envelope of configurations and every point must declare its own.

## Files

- `plot.py`: reads only the `results.json` files named under Inputs and writes `fig_endpoints_config.pdf` (the file the paper includes) and `fig_endpoints_config.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

Keys read, from `provenance.yml`:

- [`artifact/analyses/findings-curves/results.json`](../../analyses/findings-curves/results.json): `fig6b_series` (the drawn curve: per point concurrency, system tokens/s, partition string, drafter length, trays in use, plus the submitter label and provisioned accelerators) and `e2_figb_curve` (asserted to be the same curve with the same number of points, distinct worker layouts, and layout changes). Method: [`findings-curves/METHOD.md`](../../analyses/findings-curves/METHOD.md).
- [`artifact/analyses/pools_inuse/results.json`](../../analyses/pools_inuse/results.json): `fig7_curve_points` (accelerators in pools at each concurrency, the two bands, their labels, and the marker style). Method: [`pools_inuse/METHOD.md`](../../analyses/pools_inuse/METHOD.md).
- [`artifact/analyses/endpoints/results.json`](../../analyses/endpoints/results.json): `table2_rows` (to find the curve's row, assert its point and accelerator counts, and name its accelerator class) and `display_names` (the printed model name and accelerator class).

## What each visual element encodes

The figure is 3.21 x 3.10 in, with one evenly spaced column per load point shared by both panels and the drafter strip.

- (a) Panel title "Throughput", followed by the submitter label, accelerator class, and model name. System output throughput in thousands of tok/s per load point, as markers on thin gray stems with no line joining them (each point is a separately declared configuration). Marker style encodes the accelerators in use: a hollow blue square at the full provisioned count, a filled vermilion circle at the smaller count. A slate bracket over the one step where concurrency rises by one is labeled with the two concurrencies and the two accelerator counts.
- (b) Panel title "Worker layout: N changes in M steps". One row per distinct worker layout, labeled "prefill | decode", each side read as workers x accelerators per worker. The rows are grouped into two bands split by a dashed line: a pale blue band for the layouts used on all provisioned accelerators and a pale vermilion band for the layouts used on the smaller count. Each band carries a bold label with its accelerators, trays in use, and how many of the points fall in it. Each point is a marker (same style as in a) on its layout's row. Consecutive points on the same layout are joined by a gray line; at a layout change, a dark vertical rule at the column boundary joins the two rows, with thin light run-in stubs on either side.
- Drafter strip under (b): drafter length (draft tokens per step) as gray blocks spanning runs of equal value, with a dark rule at each change.
- Under the strip, each column is labeled with its concurrency (sessions) on two alternating tiers, each with a thin tick up to the strip; the axis label reads "Concurrency (sessions), evenly spaced", so the spacing is not to scale.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:48`: maps each concurrency to `accelerators_in_pools` from `pools_inuse` `fig7_curve_points`.
- `plot.py:54`: asserts the drawn curve is `e2_figb_curve` with the same number of points.
- `plot.py:58-69`: the internal accelerator code (Acc-k) by first appearance in `table2_rows`, and an assert that the curve's row has the drawn point and accelerator counts (label and check only).
- `plot.py:71-72`: printed accelerator class and model name from `display_names`; the submitter label is `fig6b_series` `submitter_label` (`:245`).
- `plot.py:82`: system tokens/s divided by 1e3 for the y axis; `:129` fixes the y range.
- `plot.py:73-76` `pool()`: the row text "NxM" is parsed from the stored `partition` string by regex (`:83-84`).
- `plot.py:89`, `:250`: the worker layout is the (prefill, decode) pair; the panel (b) title counts the points where it differs from the previous point, out of n - 1 steps, asserted equal to `e2_figb_curve` `partition_changes` (`:107`).
- `plot.py:91-92`: the two band capacities are the distinct accelerator counts in use, the larger asserted equal to `accelerators_provisioned`.
- `plot.py:99-106`: layouts are assigned to rows by band in order of first use; three per band and the number of distinct layouts (`partition_distinct`) are asserted.
- `plot.py:109-111`: per band, the trays in use (asserted to take one value) and the number of points; `:197-204` print them as the band labels.
- `plot.py:113-115`: the one step where concurrency rises by one (asserted unique); `:141-155` draw its bracket and note (placement only).
- `plot.py:136-140`, `:184-191`: marker style from the accelerators in use.
- `plot.py:171-183`: a gray link when consecutive layouts match, otherwise a dark vertical rule at the boundary.
- `plot.py:213-224`: drafter runs of equal value, with a rule at each change.
- `plot.py:258`: concurrency column labels printed with a thousands separator.
- `plot.py:268-284`: asserts that no panel (a) label touches a marker and that the concurrency tiers and the axis title keep at least 1 pt apart; no output change.

## Caveats

- The drawn curve is one of the declaring v1.0 curves; how many curves change a declared setting along the curve is in `findings-curves` (`e2_curves_declared_config_varies`), which the text states.
- Configuration is declared by the submitter, not measured.

## Rebuild

```bash
cd artifact/figures/fig07_endpoints_config && /usr/local/bin/python3 plot.py
```

`artifact/reproduce.sh` runs it in its figure stage. Each run rewrites `provenance.yml` (paper label, script sha256, command, git commit, every `results.json` read with the keys read, raw inputs, and output hashes) and exits 1 on provenance drift.

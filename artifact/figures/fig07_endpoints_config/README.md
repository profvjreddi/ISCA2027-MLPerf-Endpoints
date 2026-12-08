# Figure 7: Declared configuration along one Endpoints curve

Paper label `fig:endpoints-config`, printed as Figure 7 on page 11 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec5b_findings.tex` as a full-width figure:
`\includegraphics[width=0.95\textwidth]{artifact/figures/fig07_endpoints_config/fig_endpoints_config.pdf}`.

## Caption (as compiled)

> A published curve changes its configuration from one load point to the next. The curve is Sub-A's HBM4 Kimi K3 curve of Figure 6c, 13 load points on 48 provisioned accelerators. (a) Throughput at each point, unconnected because each point declares its own configuration. (b) Each point's declared prefill and decode workers or ranks (workers x accelerators per worker, where one pool can hold several ranks), drafter length (draft tokens per step), and accelerators used, with compute trays in use in parentheses (4 accelerators each). Blue squares and cells mark points on all provisioned accelerators, red dots and cells points on 32. A dark rule and bold text mark a value that differs from the point to its left, and the worker layout changes 8 times in 12 steps. Columns are evenly spaced, and 192 and 193 are separate published points.

## Point it carries

Submitters retune along a curve, so a published curve is an envelope of configurations and every point must declare its own.

## Files

- `plot.py`: reads only the `results.json` files named under Inputs and writes `fig_endpoints_config.pdf` (the file the paper includes) and `fig_endpoints_config.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

Keys read, from `provenance.yml`:

- [`artifact/analyses/findings-curves/results.json`](../../analyses/findings-curves/results.json): `fig6b_series` (the drawn curve: per point concurrency, system tokens/s, partition string, drafter length, trays in use, plus the submitter label and provisioned accelerators) and `e2_figb_curve` (asserted to be the same curve with the same number of points). Method: [`findings-curves/METHOD.md`](../../analyses/findings-curves/METHOD.md).
- [`artifact/analyses/pools_inuse/results.json`](../../analyses/pools_inuse/results.json): `fig7_curve_points` (accelerators in pools at each concurrency, the "Acc. used (trays)" row and the marker style). Method: [`pools_inuse/METHOD.md`](../../analyses/pools_inuse/METHOD.md).
- [`artifact/analyses/endpoints/results.json`](../../analyses/endpoints/results.json): `table2_rows` (to find the curve's row, assert its point and accelerator counts, and name its accelerator class) and `display_names` (the printed model name and accelerator class).

## What each visual element encodes

The figure is 6.78 x 2.66 in, with one evenly spaced column per load point shared by both panels.

- (a) Panel title "Throughput at each load point", followed by the submitter label, accelerator class, and model name. System output throughput in thousands of tok/s per load point, as markers on thin gray stems with no line joining them (each point is a separately declared configuration). The exact value is printed above each marker. Marker style encodes the accelerators in use: a hollow blue square at the full provisioned count, a filled vermilion circle at the smaller count. The key at the top right gives, for each style, the accelerators, trays, and how many of the points use it. A slate bracket over the one step where concurrency rises by one is labeled with the two concurrencies and the two accelerator counts.
- (b) Panel title "Declared configuration: worker layout changes N times in M steps". A ledger with one row per declared setting, top to bottom "Prefill", "Decode", "Drafter", "Acc. used (trays)", and one cell per load point. Prefill and decode cells read workers x accelerators per worker; drafter is draft tokens per step; the last row is accelerators in use with compute trays in use in parentheses. Cells are pale gray, except the accelerators-used row, which is tinted pale blue at the full count and vermilion at the smaller count, matching the markers above.
- (b) A value that differs from the point to its left is set in bold, with a dark rule at the cell's left edge. In the two worker rows, one rule spans both rows wherever the prefill and decode layout changes.
- Under the ledger, each column is labeled with its concurrency (sessions); the axis label reads "Concurrency (sessions), evenly spaced", so the spacing is not to scale.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:49`: maps each concurrency to `accelerators_in_pools` from `pools_inuse` `fig7_curve_points`.
- `plot.py:55`: asserts the drawn curve is `e2_figb_curve` with the same number of points.
- `plot.py:58-69`: the internal accelerator code (Acc-k) by first appearance in `table2_rows`, and an assert that the curve's row has the drawn point and accelerator counts (label and check only).
- `plot.py:71-73`: printed accelerator class and model name from `display_names`.
- `plot.py:84`: system tokens/s divided by 1e3 for the y axis; `:120` fixes the y range at 0 to 32.5, and `:224-226` assert every value label stays inside it.
- `plot.py:76-78` `pool()`: the cell text "NxM" is parsed from the stored `partition` string by regex (`:86-87`).
- `plot.py:92-95`: asserts that trays and accelerators in use take exactly two values and move together, and that the larger count equals `accelerators_provisioned`; the last ledger row prints both as "accelerators (trays)".
- `plot.py:96-97`, `:197-199`: the worker layout is the (prefill, decode) pair; the panel (b) title counts the points where it differs from the previous point, out of n - 1 steps.
- `plot.py:98-100`: the one step where concurrency rises by one (asserted unique); `:135-145` draw its bracket and note (placement only).
- `plot.py:113-114`, `:126-134`: marker style from the accelerators in use; each value printed with `.1f` above its marker.
- `plot.py:188-190`: the key counts the points at each accelerator count (`count`).
- `plot.py:163`, `:171`: a cell is bold when its value differs from the previous load point; `:172-180` draw the change rules.
- `plot.py:106`, `:167`: fills, with the accelerators-used tint keyed to the count.
- `plot.py:200-205`: concurrency column labels printed with a thousands separator.
- `plot.py:210-227`: asserts that no panel (a) label touches a marker or another label and that the key clears the panel title; no output change.

## Caveats

- The drawn curve is one of the declaring v1.0 curves; how many curves change a declared setting along the curve is in `findings-curves` (`e2_curves_declared_config_varies`), which the text states.
- Configuration is declared by the submitter, not measured.

## Rebuild

```bash
cd artifact/figures/fig07_endpoints_config && /usr/local/bin/python3 plot.py
```

`artifact/reproduce.sh` runs it in its figure stage. Each run rewrites `provenance.yml` (paper label, script sha256, command, git commit, every `results.json` read with the keys read, raw inputs, and output hashes) and exits 1 on provenance drift.

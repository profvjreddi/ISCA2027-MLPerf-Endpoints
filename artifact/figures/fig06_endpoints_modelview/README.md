# Figure 6: Endpoints Model view (core Endpoints results figure)

Paper label `fig:endpoints-modelview`, printed as Figure 6 of the compiled `main.pdf` (page from `main.aux`; it moves with edits). Included by `sections/sec4_endpoints.tex` as a full-width figure at `0.93\textwidth`:
`\includegraphics[width=0.93\textwidth]{artifact/figures/fig06_endpoints_modelview/fig_endpoints_modelview.pdf}`.

## Caption (as compiled)

> In the Model view of the v1.0 results, a newer system's throughput advantage grows as each user needs a faster response. (a) to (c) One panel per model for the 12 v1.0 multi-turn curves (11 drawn), system output throughput against the whole-turn per-user rate, each panel on its own y axis. Sub-A's pair is labeled, HBM4 tray dashed red and HBM3e tray solid blue, and other submitters are gray. Marker shape marks the submitter. Each line is a step frontier through measured points, and a point is hollow when another point of its curve has both higher throughput and a higher per-user rate. Dotted lines mark 100 tok/s per user. (d) Sub-A's HBM4 over HBM3e throughput against the per-user rate (log axis), colored by model. Filled dots pair each HBM3e frontier point inside the pair's shared range with the best HBM4 throughput at an equal or faster per-user rate. Open diamonds, joined by thin lines, interpolate at the preset per-user targets inside each shared range (25 to 200 tok/s), dashed lines mark the three pairs' ratios of peaks, which nearly coincide, and the solid line marks parity.

## What it shows

System output throughput against `e2e_avg_interactivity` (the whole-turn per-user rate), the agentic publication chart the Endpoints rules define, for every multi-turn v1.0 curve. The design has three small multiples, one per model, plus a fourth panel with Sub-A's HBM4 over HBM3e tray throughput ratio. The pre-registered tests are in [`interactivity/PREREG.md`](../../analyses/interactivity/PREREG.md) and [`interactivity/METHOD.md`](../../analyses/interactivity/METHOD.md).

## Files

- `plot.py`: writes `fig_endpoints_modelview.pdf` (included) and `fig_endpoints_modelview.png` (200 dpi).
- `provenance.yml`: generated when `plot.py` runs.
- `README.md`: this file.

## Inputs

Keys read, from `provenance.yml`:

- [`artifact/analyses/interactivity/results.json`](../../analyses/interactivity/results.json): `fig_series` (per-curve points and frontiers), `gen_pairs` (`R_interp`, the interpolated ratio at each preset target, panel d diamonds), `targets_tok_s_user`, `label_maps` (accelerator codes), `fig_gen_ratio_series` (loaded, not drawn).
- [`artifact/analyses/stepcost/results.json`](../../analyses/stepcost/results.json): `fig7d_series` (`acc1_anchored_points` for the panel d dots and `peak_ratio` for the dashed lines), `curves` (maps each pair group to its model).
- [`artifact/analyses/endpoints/results.json`](../../analyses/endpoints/results.json): `display_names` (public model names and accelerator class names), `model_labels`.

## What each visual element encodes

- Panels a to c, one per model, titled with the public model name; each on its own linear y axis (system output tok/s, thousands) and a linear x axis from 0 ("Whole-turn per-user rate (tok/s)").
- Sub-A's two curves are drawn in color: HBM3e tray solid blue, HBM4 tray dashed vermilion red, each with a direct label ("Sub-A HBM3e", "Sub-A HBM4") at its peak point. Curves of other submitters are drawn in light gray with their accelerator class's dash pattern (dash-dot for the third class), thinner and behind.
- Marker shape marks the submitter (circle Sub-A, square Sub-B, diamond Sub-C, up triangle Sub-D, down triangle Sub-E). A filled marker is a frontier point; a hollow marker is dominated (another point of its curve has both higher throughput and a higher per-user rate).
- Each line is the pre-registered step frontier: at a per-user rate x, the best measured throughput among frontier points with rate at least x, so no segment implies an unmeasured operating point.
- A dotted gray vertical line marks 100 tok/s per user in each panel, labeled "100 tok/s" in panel a and "100" in b and c.
- Panel a: the CPU server curve (Sub-C) is not drawn at linear scale; a gray note "Not drawn: CPU server (Sub-C), at most N tok/s per user" gives its ceiling. Panel c: a note gives the accelerator counts of the smaller system and of the others.
- Panel d, titled "HBM4 over HBM3e, Sub-A": y is HBM4 over HBM3e tray throughput (0 to 6.3), x is the per-user rate on a log axis (15 to 700, ticks at the preset targets of 25 and above plus 500). For each of the three model pairs, in one color per model (near black, ochre with a dark edge, purple): filled circles are the measured ratios (each HBM3e frontier point against the best HBM4 throughput at an equal or faster rate); open diamonds joined by a thin line are the interpolated ratios at the preset targets; a dashed horizontal line in the same color is that pair's ratio of peaks. A short model label sits by each series. A solid gray line at 1.0 is labeled "parity".
- One shared legend under the panels (two rows): Sub-A HBM3e and HBM4 lines, "others" lines per accelerator class, submitter glyphs, "filled: frontier (a to c)", "hollow: dominated (a to c)", "measured ratio (d)", "interpolated at target (d)", "ratio of peaks (d)".

## Display transforms

Line numbers refer to the current `plot.py`.

- `plot.py:75-87`, `:101-108`, `:158`: system throughput / 1e3 for the y axis (thousands of tok/s); the step drawing of each frontier (`step_xy`).
- `plot.py:90-91`, `:97-99`, `:158`: curves of submitters other than Sub-A drawn in light gray (`FADE`), thinner and behind (layout only).
- `plot.py:151-152`: the CPU curve is skipped at linear scale; `:112` and `:305` drop its legend entries there.
- `plot.py:183-191`: Sub-A pair labels placed at each curve's peak-throughput point, offset 3% of the x range.
- `plot.py:194-204`: panel c system-size note from the accelerator counts in `fig_series` (`min`/`max`).
- `plot.py:205-218`: panel a CPU note prints the CPU curve's highest frontier per-user rate, rounded (`max`, `round`).
- `plot.py:171-180`: dotted guide at 100 tok/s (`READ_AT`, asserted to be a preset target).
- `plot.py:241-244`: panel d diamonds from `gen_pairs.<G>.R_interp`, dropping targets where the ratio is null.
- `plot.py:245-247`: panel d filled dots from `fig7d_series.<G>.acc1_anchored_points`.
- `plot.py:252-254`: one dashed ratio-of-peaks line per pair (`fig7d_series.<G>.peak_ratio`); solid parity line at 1.0.
- `plot.py:232-237`: panel d colors per model and label positions chosen by eye (`TONE`, `LAB`); no value is computed.
- `plot.py:257-260`: panel d log x axis 15 to 700, y 0 to 6.3.
- `plot.py:64-66`, `:94-95`, `:107`, `:122-127`: line styles, marker shapes, sizes, and edge widths (layout only).
- `plot.py:135-138`: both outputs saved at 200 dpi.

## Caveats

- The panel notes and pair labels use selections (`max`, `min`) on values from results; no new statistic is computed.
- `results.json` keys `audit_curve_raw_ids` and `dataset_identity_per_curve.*.containers` hold raw directory names. They exist for traceability and are never printed.

## Rebuild

```bash
cd artifact/figures/fig06_endpoints_modelview && /usr/local/bin/python3 plot.py
```

`artifact/reproduce.sh` runs the same command in its figure stage. Each run rewrites `provenance.yml` (the paper label, script sha256, command, git commit, every `results.json` read with the keys read, raw inputs, and output hashes), and the script exits 1 on provenance drift.

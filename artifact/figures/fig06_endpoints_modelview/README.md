# Figure 6: Endpoints Model view (core Endpoints results figure)

Paper label `fig:endpoints-modelview`, printed as Figure 6 of the compiled `main.pdf` (page from `main.aux`; it moves with edits). Included by `sections/sec4_endpoints.tex` as a full-width figure at `0.93\textwidth`:
`\includegraphics[width=0.93\textwidth]{artifact/figures/fig06_endpoints_modelview/fig_endpoints_modelview.pdf}`.

## Caption (as compiled)

> A newer system's advantage is larger when each user needs faster replies. Sub-A's newer HBM4 platform serves 1.83 to 1.88x the throughput of its older HBM3e platform at peak, and 2.8 to 4.7x at the fastest preset per-user rate both reach. (a) to (c) Total output throughput against the whole-turn per-user rate, one column per model. Each line traces the best throughput reached at each rate. Sub-A's two rack-scale platforms are highlighted (HBM4 red dashed, HBM3e blue solid), other submitters' curves are gray, and dotted lines mark 100 tok/s per user. A hollow point is beaten on both axes by a point of its own curve. Throughput is per system, so a hollow point can use fewer trays than the point that beats it. (d) Newer over older throughput at matched per-user rate, under each model's panel, with the ratio of peaks dashed and parity solid, and shading at rates only the HBM4 platform reaches.

## What it shows

System output throughput against `e2e_avg_interactivity` (the whole-turn per-user rate), the agentic publication chart the Endpoints rules define, for every multi-turn v1.0 curve that runs on accelerators (the CPU curve is not drawn). The design has three small multiples, one per model (panels a to c), and under each one a lane of panel d with Sub-A's HBM4 over HBM3e throughput ratio on the same x axis. The pre-registered tests are in [`interactivity/PREREG.md`](../../analyses/interactivity/PREREG.md) and [`interactivity/METHOD.md`](../../analyses/interactivity/METHOD.md).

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

- Panels a to c, one per model, titled with the public model name; each on its own linear y axis ("Output (thousand tok/s)", system output tok/s in thousands) and a linear x axis from 0. The x tick labels are printed only on the panel d lanes below, and one shared x label reads "Whole-turn per-user rate (tok/s)".
- Sub-A's two curves are drawn in color: HBM3e solid blue, HBM4 dashed vermilion red. Curves of other submitters are drawn in light gray with their accelerator class's dash pattern (dash-dot for the third class), thinner and behind. The CPU curve is not drawn in any panel.
- Marker shape marks the submitter (circle Sub-A, square Sub-C, up triangle Sub-B, down triangle Sub-E). A filled marker is a frontier point; a hollow marker is dominated (another point of its curve has both higher throughput and a higher per-user rate).
- Each line is the pre-registered step frontier: at a per-user rate x, the best measured throughput among frontier points with rate at least x, so no segment implies an unmeasured operating point.
- A dotted slate vertical line marks 100 tok/s per user in every panel and lane, labeled "100 tok/s" once, in panel b.
- Panel d, titled "Sub-A newer / older throughput at matched rate", is three lanes, one under each model on that model's x axis; y is HBM4 over HBM3e throughput ("HBM4 / HBM3e", 0.75 to 6.1, ticks 1x to 5x). In each lane: open vermilion diamonds joined by a line are the ratios interpolated at the preset per-user targets; filled black dots are the measured step ratios (each HBM3e frontier point against the best HBM4 throughput at an equal or faster rate); a dashed blue line is the pair's ratio of peaks, drawn up to the HBM3e curve's highest per-user rate and labeled "peak" with its value at its end; the range past that rate is shaded gray and labeled "HBM4 only"; a solid gray line at 1.0 is parity. The last interpolated ratio is printed in bold vermilion above its diamond.
- Legend across the top: "Sub-A HBM4", "Sub-A HBM3e", one gray "others" line per accelerator class the other submitters use, the Sub-C, Sub-B, and Sub-E glyphs, and "hollow: dominated". Legend above panel d, at the right: "interpolated at preset target", "measured step ratio", "parity".

## Display transforms

Line numbers refer to the current `plot.py`.

- `plot.py:213-225` `step_xy()`: the step drawing of each frontier; `:91` and `:97` divide system throughput by 1e3 for the y axis (thousands of tok/s).
- `plot.py:84`: curves with accelerator `CPU` are dropped from panels a to c.
- `plot.py:85-90`: Sub-A's Acc-1 and Acc-2 curves in color; curves of other submitters in light gray (`CONTEXT`), thinner and behind (layout only). `plot.py:98`: a point is filled when its `frontier` flag is set, else hollow.
- `plot.py:62-68`: model titles and accelerator class names from `display_names`. The "Sub-A HBM4" and "Sub-A HBM3e" legend labels and the Sub-C, Sub-B, Sub-E glyph entries are fixed strings (`plot.py:172-180`).
- `plot.py:229-233`: axis limits and ticks are fixed per panel (layout only).
- `plot.py:234-235`, `:267-273`: dotted guide at 100 tok/s (`GUIDE`, asserted to be a preset target), labeled in panel b only.
- `plot.py:124-133`: panel d diamonds from `gen_pairs.<G>.R_interp`, dropping targets where the ratio is null.
- `plot.py:135-142`: panel d filled dots from `fig7d_series.<G>.acc1_anchored_points`.
- `plot.py:278-280`: `ceiling` = the highest per-user rate on Sub-A's Acc-1 (HBM3e) frontier; `:144-148` draw the dashed ratio-of-peaks line (`fig7d_series.<G>.peak_ratio`) up to it, and `:285` shades the range past it ("HBM4 only", `:290-292`).
- `plot.py:293-297`: ratio of peaks printed with `.2f` at the line's end.
- `plot.py:298-307`: the last non-null interpolated ratio printed with `.1f` above its diamond.
- `plot.py:149-151`: solid parity line at 1.0; `:163` y tick labels printed with `%g` and a times sign.
- `plot.py:328-348`: asserts that no label box touches a plotted mark and that the top legend fits the figure; no output change.
- `plot.py:245-248`: both outputs saved at 200 dpi.

## Caveats

- The ratio-of-peaks line end uses a selection (`max`) on values from results; no new statistic is computed.
- The CPU curve is in `fig_series` but is not drawn.
- `results.json` keys `audit_curve_raw_ids` and `dataset_identity_per_curve.*.containers` hold raw directory names. They exist for traceability and are never printed.

## Rebuild

```bash
cd artifact/figures/fig06_endpoints_modelview && /usr/local/bin/python3 plot.py
```

`artifact/reproduce.sh` runs the same command in its figure stage. Each run rewrites `provenance.yml` (the paper label, script sha256, command, git commit, every `results.json` read with the keys read, raw inputs, and output hashes), and the script exits 1 on provenance drift.

# Figure 1: MLPerf family tree, 2018 to 2026

Paper label `fig:family`, printed as Figure 1 on page 2 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec1_intro.tex` as a full-width figure.

## Caption (as compiled)

> Caption: see `\caption` of `fig:family` in `sections/sec1_intro.tex`. Dots are sized by Closed results; the Inference v0.5 dot counts all 166 Closed v0.5 results, taken from the Tableau export because the public extract keeps only Offline and Server rows.

## Files

- `plot.py`: reads only the `results.json` named under Inputs and writes `fig1_mlperf_family_tree.pdf` (the file the paper includes) and `fig1_mlperf_family_tree.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/corpus/results.json`](../../analyses/corpus/results.json), keys read (from `provenance.yml`): `fig1_lanes`, `inf_round_dates`, `feat_inf_power_closed_dc`, `feat_network_division_rounds`, `feat_inf_multinode_closed_dc`, `feat_interactive_scenario_first`, `feat_trn_power_rounds`. Method: [`corpus/METHOD.md`](../../analyses/corpus/METHOD.md).

## What each visual element encodes

- Nine horizontal lanes, top to bottom: Training, Storage, HPC, Endpoints (this paper), Inference datacenter, Inference edge, Client, Mobile, Tiny. Datacenter lanes are blue and device lanes slate gray; labeled brackets in the left margin ("datacenter", "devices"), drawn in the group color, repeat the split so it survives grayscale.
- The time axis runs from June 2018 to the end of 2026. Gridlines sit at year boundaries, and each year label is centered in its visible span.
- A filled dot is a published round, placed at its date. Dot area is proportional to the round's distinct Closed results (`closed_results`, `K_AREA` = 0.22 points squared per result), with the diameter floored at 3 points so the smallest rounds stay visible. Dots are opaque: the lane color blended onto white, with a lane-colored edge. The key under the axis shows reference dots for the floor ("≤40", every count drawn at the floor size), 100, and 1,000.
- A hollow circle (white fill, lane-colored stroke) is a round whose files carry no date, placed by version order at its release month and drawn at its count-scaled area (key: "no date in result files").
- The Inference v0.5 trunk is a dark gray dot halfway between the datacenter and edge lanes, sized like the other dots and labeled directly to its left with its round and Closed result count (v0.5 rows come from the Tableau export, since the public extract lacks the v0.5 SingleStream and MultiStream rows; see corpus METHOD.md and artifact/common/inference_rows.py).
- The Endpoints lane has a bold label, a light blue band with a blue outline that starts in January of the year Endpoints began, and a thicker, darker lifeline. Each release is a blue square of fixed size with a dark edge (key: "Endpoints release"); its release name and load-curve count are printed above the band, one release per row, with a short blue leader from the upper label to the band. A blue note left of the band reads "load curves per release, placed by month".
- Client releases are short vertical ticks, with the note "releases, no central results".
- Dashed gray connectors are parentage between suites assigned by the authors (`AUTHOR_EDGES` in `plot.py`); the data do not record lineage (key: "lineage"). The connector into Endpoints is dashed but blue and slightly thicker.
- Red (vermilion) triangles with labels are reporting milestones read from results, not dated rule revisions (key: "milestone"): power metering first and last metered round on the Inference datacenter lane, multi-node closed datacenter systems and the Interactive scenario on one row under that lane, and Training power reporting (a row of triangles over the Training dots, labeled "power reported"). A red horizontal bar with end ticks over the Inference datacenter lane marks the Network division span.

## Display transforms

Every operation the script applies between a `results.json` value and the page. None changes a stored value; each changes units, selects, scales, or places a label. Line numbers refer to the current `plot.py`.

- `plot.py:96-97` `dt()`: ISO dates to Matplotlib date numbers for the time axis.
- `plot.py:85-87` `dot_s()`: dot area = `K_AREA` (0.22 pt^2 per Closed result, `plot.py:72`) x `closed_results`, floored at `MIN_D` squared (3.0 pt diameter, `plot.py:77`). `plot.py:78`: `N_FLOOR` = `int(MIN_D ** 2 / K_AREA)`, the largest count drawn at the floor, printed as the first key label.
- `plot.py:90-93` `flat()`: the lane color blended onto white at `DOT_ALPHA` (0.85, `plot.py:80`), so dots are opaque over the connectors.
- `plot.py:112-116` `dot_r_pt()`: radius in points from `dot_s()`, used only to offset markers and labels.
- Layout of lanes: `plot.py:47-64` (`HE_GAP` 0.30, `EP_GAP` 0.55, and `DC_GAP` 0.40 lane units of extra room above Endpoints, above Inference datacenter, and between the two Inference lanes; the v0.5 trunk at the midpoint of the two Inference lanes, `plot.py:64`).
- `plot.py:127-144`: x range 2018-06-01 to 2027-01-01; gridlines at year boundaries and each year label centered in its visible span (placement only).
- `plot.py:158-166`: the "datacenter" and "devices" brackets in the left margin.
- Endpoints emphasis (layout only): bold lane label (`plot.py:149-152`); tinted band from January of the first Endpoints year, +/-0.30 lane units (`plot.py:154-156`); blue connector that stops at the band's lower edge (`plot.py:183-186`); thicker, darker lifeline (`plot.py:194`).
- `plot.py:176-189`: branch connectors drop to each child lane's first point; the Client connector drops straight to its first tick (`plot.py:180-182`), and the two Inference lanes branch from the trunk along a horizontal run (`plot.py:188-189`). Parentage is `AUTHOR_EDGES` (`plot.py:66-69`), not data.
- `plot.py:191-195`: each lifeline runs from the lane's earliest to latest date.
- `plot.py:197-214`: Client ticks; Endpoints squares at the fixed area `EP_S` (38.0 pt^2, `plot.py:73`), not scaled by any count; dated rounds as filled dots and undated rounds as hollow circles, both at `dot_s(closed_results)`.
- `plot.py:215-221`: the Inference v0.5 trunk dot and its label, placed the dot radius plus 3 pt left of the dot; the label prints the round name and `closed_results`.
- `plot.py:224-275`: milestone markers sit off the lane by the dot radius plus fixed point gaps (`marker_off`, `plot.py:224-225`; `pt2dy`, `plot.py:100-103`). The Network division bar sits above the largest Inference datacenter dot in its span (`plot.py:246-255`). The multi-node and Interactive milestones share one row below the largest Inference datacenter dot (`plot.py:256-266`). The "power reported" label sits left of the first Training power marker (`plot.py:271-275`).
- `plot.py:277-290`: each Endpoints release label prints the round name and `closed_results` (its load-curve count), right-aligned to the square's right edge in two stacked rows above the band, with a leader from the upper label to the band (placement only).
- `plot.py:291-294`: the Endpoints note (4 pt left of the band) and the Client note (5 pt left of the first tick).
- `plot.py:314`: key dot values `N_FLOOR`, 100, and 1,000 are legend values on the results scale, not data. `plot.py:317-352`: the one-row key is laid out from measured label widths and centered on the figure (placement only).

## Caveats

- Lane lineage (dashed connectors) is a design choice by the authors, not data. The caption says so.
- Undated rounds are placed at their release month; Endpoints releases at their release month.
- The diameter floor makes every round with at most `N_FLOOR` Closed results the same size, so dot area is proportional to the count only above the floor. The key labels the floor size.
- Layout constants in `plot.py` (dot scale `K_AREA`, diameter floor `MIN_D`, square size `EP_S`, marker offsets) are drawing choices, not data.

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig01_family_tree && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

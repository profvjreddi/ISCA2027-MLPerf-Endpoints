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

- Nine horizontal lanes, top to bottom: Training, Storage, HPC, Endpoints (this paper), Inference datacenter, Inference edge, Mobile, Tiny, Client. Datacenter lanes are blue and device lanes slate gray; labeled brackets in the left margin ("datacenter", "devices"), drawn in the group color, repeat the split so it survives grayscale.
- A filled dot is a published round, placed at its date. Dot area is proportional to the round's distinct Closed results (`K_AREA` = 0.22 points squared per result; key row 1, with 10, 100, and 1,000 reference dots).
- An open ring around a dot marks a round whose files carry no date; it is placed at its release month. The ring has a fixed minimum size and is a marker, not a quantity (key: "no date in result files").
- The Inference v0.5 trunk is a dark dot halfway between the datacenter and edge lanes, labeled with its Closed result count and "before the track split" (v0.5 rows come from the Tableau export, since the public extract lacks the v0.5 SingleStream and MultiStream rows; see corpus METHOD.md and artifact/common/inference_rows.py).
- The Endpoints lane has a bold label, a light blue band with a blue outline that starts in the year Endpoints began, and a thicker, darker lifeline. Each release is a blue square with a dark edge on its own area scale (curves, not results; key row 2 with 10 and 20 reference squares). A blue note left of the band names the first and last releases and says they sit at their months.
- Client releases are short vertical ticks, with the note "releases, no central results".
- Dashed gray connectors are parentage between suites assigned by the authors (`AUTHOR_EDGES` in `plot.py`); the data do not record lineage. The connector into Endpoints is dashed but blue and slightly thicker.
- Red (vermilion) triangles with labels are reporting milestones read from results, not dated rule revisions: power metering first and last metered round on the Inference datacenter lane, multi-node closed datacenter systems, the Interactive scenario, and Training power reporting (a row of triangles over the Training dots, labeled "power reported"). A red horizontal bar with end ticks over the Inference datacenter lane marks the Network division span.

## Display transforms

Every operation the script applies between a `results.json` value and the page. None changes a stored value; each changes units, selects, scales, or places a label. Line numbers refer to the current `plot.py`.

- `plot.py:76-77` `dt()`: ISO dates to Matplotlib date numbers for the time axis.
- `plot.py:87-93` `dot_r_pt()`: radius in points from area (square root of `K_AREA` x `all_results`, or `K_AREA_EP` x curves on the Endpoints lane), used only to offset markers.
- `plot.py:196-202`: dot area = `K_AREA` (0.03 pt^2, `plot.py:66`) x `all_results`; undated rounds get an open ring of area `max(RING_S, 1.6 x K_AREA x n)` (`plot.py:199`).
- `plot.py:189-195`: Endpoints square area = `K_AREA_EP` (6.0 pt^2 per curve, `plot.py:70`) x `all_results` (curves).
- `plot.py:203-209`: the Inference v0.5 trunk dot and its label, offset 38 days left of the first edge round.
- Layout of lanes: `plot.py:51-57` (`EP_GAP` 0.40 and `DC_GAP` 0.25 lane units below Endpoints and Inference datacenter; the v0.5 trunk at the midpoint of the two Inference lanes).
- Endpoints emphasis (layout only): bold lane label (`plot.py:44`, `:122-123`); tinted band from January of the first Endpoints year, +/-0.30 lane units (`plot.py:125-128`); blue branch connector (`plot.py:167-170`); thicker, darker lifeline (`plot.py:179-181`).
- `plot.py:153-174`: branch connectors start at each child lane's first point; the Client connector drops 40 days left of its tick and steps right (`plot.py:159-166`). Parentage is `AUTHOR_EDGES` (`plot.py:60-63`), not data.
- `plot.py:177-181`: each lifeline runs from the lane's earliest to latest date.
- `plot.py:212-259`: rule-event markers and labels are offset from the lane by the dot radius plus fixed point gaps (`pt2dy`, `plot.py:80-84`). The Network division bar sits above the largest Inference datacenter dot in its span (`plot.py:239-247`). The "power reported" label sits 30 days left of the first Training power round (`plot.py:257`).
- `plot.py:264-267`: the Endpoints note (25 days left of the band; prints the first and last release names) and the Client note (40 days left of the first tick).
- `plot.py:279`: key dot sizes 100, 1,000, and 10,000 are hand-typed legend values on the results scale; `plot.py:293`: key squares 10 and 20 are hand-typed legend values on the curve scale. Neither is data.

## Caveats

- Lane lineage (dashed connectors) is a design choice by the authors, not data. The caption says so.
- Undated rounds are placed at their release month; Endpoints releases at their release month.
- Layout constants in `plot.py` (dot scales `K_AREA` and `K_AREA_EP`, ring size, marker offsets) are drawing choices, not data.

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig01_family_tree && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

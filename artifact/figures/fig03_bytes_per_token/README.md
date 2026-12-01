# Figure 3: Bytes per token (Lesson 2)

Paper label `fig:bytes`, printed as Figure 3 on page 5 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec3_lesson1.tex` as a full-width figure.

## Caption (as compiled)

> Large LLMs ran faster on the part with larger, faster HBM at equal compute, and 4-bit weights took over by v6.1. (a) Per-accelerator throughput of the larger-memory part over the smaller part, one mark per round, model, and scenario both ran on one node (red large LLMs, blue small LLMs, gray non-LLM). Filled dots compare best results across submitters, hollow dots one submitter's own, and bars mark medians. Two small-LLM cells, labeled, pair best results from different submitters. Dashed lines sit at parity and at the 1.43x bandwidth ratio. (b) Share of Closed datacenter results by lowest named weight precision, 4-bit on the red bars. The diagonal-hatched bar stands for v0.7 to v4.1, which lack the field.

## Files

- `plot.py`: reads only the `results.json` named under Inputs and writes `fig3_bytes_per_token.pdf` (the file the paper includes) and `fig3_bytes_per_token.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/lesson2/results.json`](../../analyses/lesson2/results.json), keys read (from `provenance.yml`): `points_bvb`, `points_ss`, `rated_bw_ratio`, `rated_flops_ratio`, `capacity_ratio`, `class_tick_models`, `round_order`, `prec_shares_pct`, `prec_totals`, `cdc_rows_by_round`, `early_rounds_without_precision`. Method: [`lesson2/METHOD.md`](../../analyses/lesson2/METHOD.md).

## What each visual element encodes

- (a) Panel header: "Equal compute, HBM <bw>x bandwidth, <cap>x capacity", both ratios from results. One dot per round, model, and scenario cell: per-accelerator throughput of the larger-memory part over the smaller part. Classes left to right: large LLMs (vermilion red), small LLMs (blue), non-LLM workloads (slate gray); the class tick labels name representative models (`class_tick_models`). Filled dots with a thin white edge (left of each class) compare best against best across submitters (`points_bvb`); hollow dots (right of each class) compare one submitter's own results (`points_ss`). Horizontal position inside a group is a swarm offset and carries no data.
- (a) A black horizontal bar behind each group marks its median; `n=` just below the axis counts the group's cells. Gray dashed lines at the rated compute ratio and the rated bandwidth ratio are labeled with their values (`rated_flops_ratio`, `rated_bw_ratio`).
- (a) Thin blue leader lines point from the note "best results from different submitters" to the two highest small-LLM best-against-best cells.
- (a) Legend: best vs. best (filled), same submitter (hollow), median (bar).
- (b) Stacked bars per round: share of Closed datacenter results by lowest named weight precision (`prec_shares_pct`), bottom to top 4-bit (vermilion red), 8-bit (blue with a dot hatch), 16-bit (white with blue horizontal lines), 32-bit (near black), unstated (light gray). The 4-bit share is printed in bold on the red bar, rotated inside it when 20% or more, otherwise above the bar in red.
- (b) The first slot, a white bar with diagonal hatching labeled "precision not recorded", stands for rounds v0.7 to v4.1, whose files lack the field. The N row under the axis prints each round's row count (`prec_totals`); under the collapsed slot it prints how many rounds the slot stands for.
- (b) Legend above the panel: the five precisions plus "not recorded".

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:52-75` `offsets()`: deterministic beeswarm offsets; horizontal position within a group carries no data.
- `plot.py:82`: points are split by `cls` before drawing.
- `plot.py:91-92`: each group's median bar is `np.median` of the drawn ratios, computed in the plot.
- `plot.py:94`: each group's `n=` label is `len()` of the drawn ratios, computed in the plot.
- `plot.py:97-98`, `:125`: rated compute, bandwidth, and capacity ratios printed with `.2f`.
- `plot.py:108-109`: the two labeled small-LLM cells are `sorted(ratio)[-2:]` of the best-vs-best small-LLM points, with an assert that both exceed `rated_bw_ratio - 0.05`; `:112-117` draw the leaders and note (placement only).
- `plot.py:134-139`: panel (b) rounds = `round_order` filtered to rounds with precision data or in `early_rounds_without_precision`; rounds with `cdc_rows_by_round == 0` (v0.5) are dropped from the axis.
- `plot.py:141-149`: the early rounds still on the axis (v0.7 to v4.1) collapse into one hatched slot labeled with the first and last such round; the assert checks they are the leading rounds.
- `plot.py:170`: the N row prints `prec_totals[r]`, or the number of collapsed rounds for the hatched slot (a count of rounds, not a sum of rows).
- `plot.py:180-186`: stacked bars are the cumulative sum of `prec_shares_pct` in the order 4, 8, 16, 32-bit, unstated.
- `plot.py:187-199`: the 4-bit share printed with `.1f`, inside the bar at `v4 / 2` when `v4 >= 20`, else above it at `v4 + 2.0` (placement only).
- `plot.py:159-167`: grayscale luma of the fill colors, printed to stdout only.

## Caveats

- **Computation in plot.** `plot.py` computes the group medians (`np.median`) and the per-group counts (`len`) that panel (a) draws, from the per-cell ratios in results. These two summaries are not keys of `results.json`.
- `plot.py` picks the two highest small-LLM best-against-best ratios to label, and asserts they lie near the bandwidth line.

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig03_bytes_per_token && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

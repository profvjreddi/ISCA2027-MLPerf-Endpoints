# Figure 3: Bytes per token (Section II-A)

Paper label `fig:bytes`, printed as Figure 3 on page 5 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec2_corpus.tex` as a full-width figure.

## Caption (as compiled)

> Large LLMs ran a median 1.18x faster per accelerator on the part with more and faster HBM at matched rated compute, and 4-bit weights took over by v6.1. (a) Throughput of the larger-memory part (1.43x the HBM bandwidth, 1.76x the capacity) over the smaller's, one mark per model, round, and scenario on single-node systems. Filled dots compare the best results across submitters, hollow dots the results within one submitter, which holds software roughly fixed, and bars mark medians. Dashed lines mark the spec-sheet compute and bandwidth ratios. (b) Share of Closed datacenter results by the lowest weight precision they name, with 4-bit in red. The public exports carry no precision through v4.1 (dashed bar).

## Files

- `plot.py`: reads only the `results.json` named under Inputs and writes `fig3_bytes_per_token.pdf` (the file the paper includes) and `fig3_bytes_per_token.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/lesson2/results.json`](../../analyses/lesson2/results.json), keys read (from `provenance.yml`): `points_bvb`, `points_ss`, `rated_bw_ratio`, `rated_flops_ratio`, `capacity_ratio`, `class_tick_models`, `round_order`, `prec_shares_pct`, `prec_totals`, `cdc_rows_by_round`, `early_rounds_without_precision`. Method: [`lesson2/METHOD.md`](../../analyses/lesson2/METHOD.md).

## What each visual element encodes

- (a) Panel title "Large LLMs: <median>x median on the larger-memory part", the median of the large-LLM best-against-best ratios. One horizontal dot strip per workload class on a ratio axis (0.95 to 1.63, ticks 1.0x to 1.6x): one dot per round, model, and scenario cell, giving per-accelerator throughput of the larger-memory part over the smaller part. Rows top to bottom: large LLMs (vermilion red), small LLMs (slate gray), non-LLM workloads (blue); the row labels name representative models (`class_tick_models`). Each row has two lanes: filled dots with a thin white edge (upper lane) compare best against best across submitters (`points_bvb`); hollow dots (lower lane) compare one submitter's own results (`points_ss`). Vertical position within a lane is a collision-avoiding offset and carries no data.
- (a) A short black vertical tick in each lane marks its median. A Med./n table at the right of the panel prints each lane's median (in the row's color, bold for large LLMs) and its number of cells, with a filled or hollow glyph before each median naming the lane's comparison.
- (a) Gray dashed vertical rules at the rated compute ratio and the rated bandwidth ratio, with the span between them shaded light gray, are labeled at the top with their values ("x compute", "x HBM BW"); a third label above the bandwidth label gives the capacity ratio ("x HBM capacity", no rule) (`rated_flops_ratio`, `rated_bw_ratio`, `capacity_ratio`). The bandwidth rule breaks around the small-LLM dot that sits on it.
- (a) Thin slate leaders point from the note "different submitters" to the two highest small-LLM best-against-best cells.
- (a) Legend above the panel: best vs. best (filled), within one submitter (hollow), median (tick).
- (b) Panel title "4-bit rose from <first>% to <last>%", the 4-bit shares of the first and latest rounds with precision data. One horizontal 100% bar per round, top to bottom from the earliest round with precision data to the latest: share of Closed datacenter results by lowest named weight precision (`prec_shares_pct`), left to right 4-bit (vermilion red), 8-bit (pale blue with a blue edge), 16-bit (light gray), 32-bit (near black), unstated (lightest gray with a gray edge). The x axis is "Closed datacenter results (%)", 0 to 100.
- (b) Each row is labeled at the left with the round and its row count ("N=", `prec_totals`) and, beneath in red, its 4-bit share (bold for the latest round).
- (b) The top row, a light gray bar with a dashed edge reading "precision not in public exports", stands for rounds v0.7 to v4.1, whose files lack the field. Its label gives the first and last such round and how many rounds it stands for; a small gap separates it from the rows below.
- (b) Legend above the panel: the five precisions.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:72-88` `lane_offsets()`: deterministic collision-aware vertical offsets; vertical position within a lane carries no data.
- `plot.py:98-104`: points are split by `cls` and by comparison (`points_bvb`, `points_ss`) before drawing.
- `plot.py:109-127`: rows are stacked from the measured lane extents and spare height is spread over the gaps (placement only).
- `plot.py:134-136`: each lane's median tick is `np.median` of the drawn ratios, computed in the plot.
- `plot.py:138-149`: shaded span and dashed rules at `rated_flops_ratio` and `rated_bw_ratio`; the bandwidth rule is cut around any small-LLM best-against-best dot within one dot width of it.
- `plot.py:163-170`: rated compute, bandwidth, and capacity ratios printed with `.2f`.
- `plot.py:172-175`: the two labeled small-LLM cells are the two highest-ratio best-vs-best small-LLM points, with asserts that both exceed `rated_bw_ratio - 0.05` and that `points_ss` has no within-submitter pair for either; `:176-187` draw the note and leaders (placement only).
- `plot.py:189`, `:193`: the panel (a) title prints the median of the large-LLM best-vs-best ratios with `.2f`, computed in the plot.
- `plot.py:216`, `:220`: the Med. column prints `np.median` of each lane's ratios with `.2f` and the n column `len()` of them, computed in the plot.
- `plot.py:235-240`: panel (b) rounds = `round_order` filtered to rounds with precision data or in `early_rounds_without_precision`; rounds with `cdc_rows_by_round == 0` (v0.5) are dropped and named on stdout.
- `plot.py:242-250`: the early rounds still on the axis (v0.7 to v4.1) collapse into one slot labeled with the first and last such round; the assert checks they are the leading rounds.
- `plot.py:277-280`: the collapsed row's label prints the number of rounds it stands for (a count of rounds, not a sum of rows).
- `plot.py:281-285`: each round's label prints `prec_totals[r]` and the 4-bit share with `.1f`.
- `plot.py:287-289`: the collapsed row is one full-width dashed bar.
- `plot.py:291-301`: stacked bars are the cumulative sum of `prec_shares_pct` in the order 4, 8, 16, 32-bit, unstated.
- `plot.py:304-306`: the panel (b) title prints the first and latest rounds' 4-bit shares with `.1f`.
- `plot.py:312-321`: asserts that every drawn point array and stacked share equals its `results.json` value, and prints a PASS line.

## Precision before v5.0 (extracted, not plotted)

The dashed top bar of panel (b) says the *public exports* carry no precision before v5.0, which stays true. The
results repositories do record a declared weight type for every round from v0.7 (v0.5 has no datacenter category),
and [`artifact/analyses/precision_history/`](../../analyses/precision_history/METHOD.md) extracts it. For v5.0 and v5.1
its class counts per round equal those from the official exports (`matches_official_exports`). The figure does not
use the earlier rounds, because before v5.0 the field can name the weights before quantization rather than the weights
that were served: one submitter's 32 v4.1 Llama 2 70B rows declare `fp16` while its own code README quantizes to FP8
(`v41_llama2_declared_fp16_but_readme_fp8`). The plotted series starts where the official exports carry the field;
extending it would add bars from a field whose meaning in those rounds is uncertain. Execution precision is not
tested for any round.
The paper uses the extraction for two bounds on declarations in the extracted repository results, in the Section II-A text: in each round from v0.7 through
v4.1, at most `prec-early-max-wide-pct` percent named 32 bits as their lowest weight precision or declared unchanged
weights, and at least `prec-early-min-narrow-pct` percent named 8 bits or fewer. Both hold under either population
rule and are rounded outward.

## Caveats

- **Computation in plot.** `plot.py` computes the lane medians (`np.median`) and the per-lane counts (`len`) that panel (a) draws and prints, and the large-LLM median in its title, from the per-cell ratios in results. The plot does not read these summaries from `results.json`; the paper prints the large-LLM median from `bvb_large_llm.median` there.
- `plot.py` picks the two highest small-LLM best-against-best ratios to label, and asserts they lie near the bandwidth line and have no within-submitter pair.

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig03_bytes_per_token && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

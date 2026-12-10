# Section V figure: three readings of the same submitted points

Paper label `fig:views`, a `figure*` at `\textwidth` input by `sections/sec5a_findings.tex`. It replaces the earlier
`fig06_endpoints_modelview`.

## What it shows

- (a) For the ten DeepSeek-V4.1-Flash multi-turn curves, throughput per point-rated kilowatt (rules s4.5.3) against
  `e2e_avg_interactivity`, log axes. Each curve is its step frontier, the best throughput per kW at each E2E
  interactivity or faster, through submitted points only. Sub-A's two HBM4 deployments (24 accelerators red, 4 blue)
  are the worked pair; other four-accelerator trays gray solid, eight-accelerator servers gray dashed. Dotted lines
  mark the preset targets 50, 100, 200; arrows give the worked pair's ratio at 100 and 200.
- (b) The same curves against a bound on TTFT P90: at each bound, the best throughput per kW among points with TTFT
  P90 at or below it. Arrows give the worked pair's ratio at 0.2 s and 1 s; the script asserts both equal
  `worked_pair_ttft`.
- (c) Sub-A HBM4 over HBM3e throughput, one line per model, at each preset target both curves reach: interpolated
  (`gen_pairs` `R_interp`, open diamonds, joined) and read from the step frontiers (`R_step`, dots). The shaded band
  spans the three `peak_ratio` values.

## Inputs

- `artifact/analyses/views/results.json`: `points`, `curves`, `worked_pair`, `worked_pair_ttft`.
- `artifact/analyses/interactivity/results.json`: `targets_tok_s_user`, `gen_pairs`.
- `artifact/analyses/endpoints/results.json`: `model_labels`, `display_names`.

## Files

- `plot.py` writes `fig_views.pdf` (included) and `fig_views.png` (200 dpi); `provenance.yml` is generated.

# Section V figure: throughput per provisioned kilowatt against E2E interactivity

Paper label `fig:views`, included by `sections/sec5a_findings.tex` at `\columnwidth`. Panel a only for now; the
latency-target panel is added with Section V-B.

## What it shows

For the ten DeepSeek-V4.1-Flash multi-turn curves, throughput per point-rated kilowatt (rules s4.5.3) against
`e2e_avg_interactivity`, both on log axes. Each curve is drawn as its step frontier, the best throughput per kW at
each E2E interactivity or faster, through submitted points only, with every point marked. Sub-A's two HBM4
deployments (24 accelerators red, 4 blue) are the worked pair; other four-accelerator tray curves are gray solid,
eight-accelerator server curves gray dashed. Dotted lines mark the three fastest preset targets (50, 100, 200), and
arrows give the worked pair's ratio at 100 and 200. The x range covers every point.

## Inputs

- `artifact/analyses/views/results.json`: `points`, `curves`, `worked_pair`.
- `artifact/analyses/interactivity/results.json`: `targets_tok_s_user`.

## Files

- `plot.py` writes `fig_views.pdf` (included) and `fig_views.png` (200 dpi); `provenance.yml` is generated.

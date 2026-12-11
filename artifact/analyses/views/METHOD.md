# Views unit method: the Section V reading of the v1.0 multi-turn curves per provisioned kilowatt

`analysis.py` writes every number printed in the Section V subsections built on this unit. It is extended one
subsection at a time; each key below names the subsection that prints it.

## Inputs

- `artifact/analyses/endpoints/results.json`: `table2_rows` (cohort, Sub-label, package, model, accelerator class,
  trays, accelerators, `rated_kw`, the Table II rating), `submitter_anonymization` (resolves Sub-labels to result
  folders; folder names are not written), `display_names`.
- `artifact/analyses/interactivity/results.json`: `targets_tok_s_user` (the preset per-user targets of
  `interactivity/PREREG.md` s2).
- Per point, under `data/raw/endpoints/endpoints_results_v1.0/<cohort>/<submitter>/<package>/results/<system>/<model>/r<C>/`:
  `result_summary.json` (`tps`, `e2e_avg_interactivity`, `ttft.percentiles["90.0"]`), `point.yaml` (`concurrency`,
  `nodes_used`, `model_precision`, `runtime_settings.load_pattern`), `system_desc.json` (`serving_framework`).
  Per curve, `results/<system>/system_power.json` (`nodes_provisioned`).

## Definitions

- Curves: the 18 v1.0 curves whose workload is multi-turn tool use (every point asserts load pattern
  `agentic_inference`). Single-turn curves are left out because their per-user axis is a per-token rate.
- Measured: `tps` (output tokens of counted turns over the timed window), `e2e_avg_interactivity`, TTFT P90.
- Rated: `point_kw = rated_kw x Y / N` (rules s4.5.3), N = provisioned nodes, Y = declared `nodes_used` summed over
  ensembles, Y = N when a point declares none. No point carries metered power.
- Derived: `tps_per_kw = tps / point_kw`; peak = best over a curve's points; step frontier at x* = best over points
  with `e2e_avg_interactivity >= x*` (no interpolation); every ratio and count.
- Form: `server` = eight accelerators per server; `tray` = four-accelerator trays in a 72-way scale-up domain.

## Keys printed in Section V-A (Throughput per Kilowatt and E2E Interactivity)

- `accelerator_range`, `peak_spread_by_model`: spread of curve peaks across a model's curves, raw and per kW.
- `peak_order_changes_per_kw` (+ `_rows`, `_max_raw_gap`): same-model pairs whose order at peak changes per kW.
- `max_interactivity_by_form`: fastest E2E interactivity per curve, range by model and form.
- `best_tray_over_best_server_per_kw`: best tray curve over best server curve per kW, at peak and at each target.
- `worked_pair`: Sub-A DeepSeek-V4.1-Flash on HBM4 trays, 4 accelerators (2026-11-C1) and 24 (2026-12-C0); larger
  over smaller per kW at peak and at each target; also records that the two packages differ in serving framework
  and declared precision.
- `peak_order_changes_same_hw_other_rating_path`: of the order changes, those between curves of one accelerator class
  and size whose ratings take different Tier-3 paths (each curve's `rating_path` is endpoints `power_method`).
- `best_tray_over_best_server_same_memory_per_kw`: the tray-over-server comparison within one memory type.
- `worked_pair_frontier_points`: the point each side's step frontier rests on at each target, with its concurrency
  (sessions in flight), accelerators engaged, and their ratio.
- `worked_pair_joint` (not yet printed): the same pair under a joint target, E2E interactivity at the fastest
  preset target and TTFT P90 at most 0.2 s, an illustrative bound.

## Caveats

- Ratings are provisioned capacity, not energy; rack-scaled ratings divide a rack figure evenly across trays.
- `nodes_used` declarations are reviewable but not verifiable from the published files.
- The step frontier depends on where submitters placed points; it never credits a curve with an unmeasured point.

## Section V-B: TTFT bounds

TTFT does not apply to a dedicated Offline run (rules), so the one Offline point (Sub-F GPT-OSS-120B,
`load_pattern: max_throughput`) never enters a TTFT statistic. All 21 v1.0 curves enter, single-turn included
(`curves_single_turn`, `points_single_turn`).

- `ttft_floor`: per curve, the lowest TTFT P90 among its points; counts of curves at or below 0.5, 1, 2 s.
- `ttft_bounds_s`: the bounds, chosen by us. The rules set no TTFT bound.
- `ttft_leader_changes`, `ttft_leader_switches`, `ttft_leader_change_rows`: for every same-model pair, the leader by
  best throughput per point kW among points at or below each bound of 0.2, 0.5, 1, 2, 5, 10 s and no bound, at bounds
  where both curves qualify. A switch is a near tie when the two curves are within 10 percent at either bound.
- `ttft_leader_grid_sensitivity`: the same counts under grids starting at 1 s (6 pairs change), at 0.5 s, and a
  doubling grid from 0.25 s (10 each). The printed grid includes the sub-second bounds the figure uses.
- `worked_pair_ttft`, `worked_pair_ttft_points`: the worked pair under TTFT bounds alone, and the point each side
  rests on (concurrency, accelerators engaged, sessions per accelerator).
- `kimi_pair_ttft`: Sub-A Kimi K3, HBM4 over HBM3e trays (48 accelerators each) under each bound, both TTFT floors,
  and the largest gap between consecutive TTFT P90 values of the HBM4 curve.
- `ds_tray_over_server_ttft`: best DeepSeek-V4.1-Flash tray over best server per kW under each bound (not printed).

Per-point ratings use the unrounded Tier 3 rating (`table2_rows.rated_kw_unrounded`); Table II prints it to 0.01 kW. The near-tie split of leader changes sits close to its 10% cutoff for one pair, so `ttft_near_tie_sensitivity` records the split under cutoffs of 5, 10, 15, and 20%.

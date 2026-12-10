# Interactivity unit method: the Endpoints Model view (system_tps vs e2e_avg_interactivity)

> **Cohorts.** Counts written in this note describe the two November cohorts (2026-11-C0, 2026-11-C1:
> 137 points on 14 curves) unless a passage says otherwise. Since 2026-12-10 the unit also reads cohort
> 2026-12-C0 (190 points on 21 curves in all); `results.json` holds the current values, and the paper prints
> only those. Submitter labels follow the three-cohort order (Sub-B, Sub-C and Sub-D were Sub-D, Sub-B and
> Sub-C before; pre-registration files keep the labels of their date).
> The pre-registered model-ratio test (Part F, H5a) keeps its registered cohorts 2026-11-C0 and 2026-11-C1, where
> each submitter and platform has one curve per model; its values are unchanged. The data-freeze check covers all
> three cohorts against their saved tree listings.

`analysis.py` reads `data/raw` and writes every number in this note to `results.json` (key names in brackets). `artifact/figures/fig06_endpoints_modelview/plot.py` reads only `results.json` and writes `artifact/figures/fig06_endpoints_modelview/fig_endpoints_modelview.{pdf,png}`. The tests were fixed in `PREREG.md` before any outcome was computed; its SHA-256 is in `results.json` [`prereg_sha256`]. PREREG was written with preliminary numbers in view (disclosed there). Nothing is sampled; there are no seeds.

Kinds: measured = a value in a `result_summary.json` (or a log-log interpolation between two
such values, flagged in the key's formula); derived = a ratio or fraction of measured values;
rated = provisioned power from the Tier 3 rule; declared = a constant parsed from the rules or the
agentic README; count; metadata.

## Inputs and data freeze

- `endpoints/mlperf_endpoints_v1.0_public.csv` (137 rows) names each point's
  `result_summary.json`; `config.yaml`, `point.yaml`, `system_desc.json` in the same folder;
  `results/<system>/system_power.json` per curve; each package's `src/` and `docs/`.
- The rules file: `e2e_avg_interactivity` is defined at line 1291, the agentic publication chart
  (y = `system_tps`, x = `e2e_avg_interactivity`, higher is better on both) at line 1322,
  `tps_per_user = 1000 / tpot_p90_ms` at line 1290; section 4.2 is marked TENTATIVE
  [`rule_lines`].
- Data freeze [`data_freeze`]: the C0 snapshot is root tree `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`,
  the C1 snapshot root tree `2c114431cf82db291b7af134a6a685cfa9c15d79` (the values that
  `raw_manifest.json` lists as `pinned_upstream_commits`; the trees API returns the same value as
  the tree SHA, so they name tree content; the commit SHA pointing at each tree is not in
  `data/raw`). Every local file's git blob SHA-1 matches its tree entry: 1,728 of 1,728 (C0) and
  495 of 495 (C1), 0 mismatches, 0 local-only; 51 and 23 tree entries (repo metadata, per-point
  `sample_idx_map.json`, server logs) were not downloaded. All 137 `result_summary.json` files
  match.
- v0.7: 0 of 200 v0.7 result files (and 0 JSON files at all) carry `e2e_avg_interactivity`
  [`v07_files_with_e2e_interactivity`], so the Model view is v1.0 only.
- All 137 v1.0 points carry `tps` and `e2e_avg_interactivity`
  [`n_points_with_e2e_interactivity_and_tps`]. CSV `system_tps` equals `tps` within 1.9e-7
  relative [`csv_tps_vs_summary_max_abs_rel_diff`]; the script uses `tps`.

## Curves, labels, frontier, interpolation

A curve is a (release, cohort, submitter, submission package, system, model) group: 14 curves,
12 multi-turn with 119 points [`n_curves`, `n_multiturn_curves`, `n_multiturn_points`]. Labels
follow Section 4: the Sub-X rule is re-derived and asserted equal to
`artifact/analyses/endpoints/results.json`; Acc-1 = 288 GB HBM3e, 4 per tray, 72-way domain; Acc-2 = 288 GB
HBM4, 4 per tray, 72-way domain; Acc-3 = 141 GB HBM3e, 8 per server; CPU [`label_maps`]. Raw
names appear only in `audit_curve_raw_ids` and `dataset_identity_per_curve.*.containers`
(audit only, never print).

Frontier: points not dominated by another point of the same curve. 6 points on 3 curves are
dominated and are drawn hollow but enter no statistic [`dominated_points`]. Throughput at a
required interactivity x* is (primary) log-log linear interpolation between the bracketing
frontier points and (secondary) the best measured frontier point with interactivity >= x*. Both
are NA outside the frontier's interactivity range; no extrapolation. Targets 10, 25, 50, 100, 200
tok/s/user, all reported [`targets_tok_s_user`, `per_curve`]; the top of the grid, 200, is stored as
`targets_top_tok_s_user` and the rule's name and definition as `interpolation_rule`. Peak = largest `tps`. The two
single-turn curves are kept in `per_curve` and test 3 but their x is still
`e2e_avg_interactivity`; the rules chart single-turn curves against `tps_per_user` instead.

## Test 1: Acc-2 vs Acc-1, same submitter, model, dataset label [`gen_pairs`, `H1_summary`, `H1_scratch`]

Three pairs, all Sub-A: G1 35B (agentic_coding; C0 vs C1), G2 552B
(mlperf_agentic_inference_dataset; C0 vs C1), G3 largest MoE (agentic_combined; both C0,
48 accelerators each). Rated kW (Table 2 ratings, recomputed from `system_power.json` and
asserted equal to Table 2): 7.50 vs 12.61 kW (G1, G2) and 90.00 vs 151.33 kW (G3), ratio 1.681.

| Pair | Ratio of peaks | R at targets (primary) | R on shared grid (min to max, geomean) | Per rated kW: peaks; grid |
|---|---|---|---|---|
| G1 | 1.826 | 100: 2.158; 200: 2.835 | 2.088 to 4.487, 2.911 | 1.086; 1.242 to 2.668 |
| G2 | 1.878 | 50: 1.868; 100: 2.819; 200: 3.394 | 1.818 to 3.657, 2.665 | 1.117; 1.081 to 2.175 |
| G3 | 1.833 | 25: 2.513; 50: 4.783; 100: 4.702 | 1.982 to 5.541, 3.702 | 1.090; 1.179 to 3.295 |

Secondary (measured points, no interpolation) R: G1 2.345 (100), 3.232 (200); G2 1.872, 2.434,
3.916; G3 2.602, 5.094, 4.597. G3 sensitivity with the rules 4.5.3 per-point power (scaled by
`nodes_used`): R 1.587, 2.845, 2.592 at 25, 50, 100; ratio of peaks 1.09.

Timed-window share. Each point's `window_share` is
`n_samples_completed / output_sequence_lengths_full_run.n_turns_counted` from its `result_summary.json`: the share of
issued turns that fall inside the timed window. For each pair, `bracketing_points_at_largest_shared_target` lists the
measured frontier points that R at the largest shared target interpolates between (`bracket()`, the same points and
log-log weights `interp()` uses; one point when the target is a frontier x), with concurrency, weight and window share;
`peak_points` gives the same for each curve's peak. `gen_pairs_range.window_share_bracketing_points` is the range over
the 12 bracketing points of the three pairs: 0.884 to 0.976. At the peaks the shares are lower, 0.554 to 0.908
(`window_share_peak_points`). Shares are measured; any correction for the shorter mean input of a truncated window is
modeled and is not computed here.

H1 (R at the largest shared target over the ratio of peaks > 1.10): **held on all three pairs**
(R/P = 1.552, 1.808, 2.565). H1-scratch: all three ratios of peaks lie in [1.6, 2.0]; G1 R(200) =
2.835 lies in [2.6, 3.2]: **held**.

## Test 2: cross-submitter overlays and dataset identity [`overlays`, `dataset_identity_per_curve`, `official_dataset`]

The dataset file is not in `data/raw`, so identity can only be declared. The README gives the
official dataset SHA-256 `1beb24c8...14ae` and 613 trajectories. D1 (package contains that
SHA-256): 11 of 12 multi-turn curves; Sub-E's largest-MoE curve contains no dataset hash and points
at `agentic_combined_v6.jsonl`. D3 (trajectories a multiple of 613): 12 of 12. D4 (sampling
parameters and agentic flags identical within a curve, and between the overlaid curves; no
differences from the model's spec YAML): passes for every overlay pair.

Labels are not consistent sources of identity: the config dataset name, the point.yaml
`dataset`, the CSV `dataset` and the package name disagree within some submissions (Sub-C's 35B
curve is `agentic_coding` in config.yaml and `mlperf_agentic_inference_dataset` elsewhere; Sub-C's
largest-MoE curve is `agentic_combined` in config.yaml). The 35B model's spec YAML itself names its
dataset entry `agentic_coding` with path `agentic_combined.jsonl`. Labels are names of the
dataset entry, not dataset identifiers.

| Overlay (Acc-1) | Dataset verdict | R = b/a at targets | Shared grid min to max | Max fold (grid and vertices; grid only) | H2 |
|---|---|---|---|---|---|
| 35B, Sub-A vs Sub-C | shared (declared) | 1.029 (100), 1.041 (200) | 0.994 to 1.172 | 1.172; 1.172 | not held |
| 552B, Sub-A vs Sub-C | shared (declared) | 0.985 (50), 0.865 (100), 0.836 (200) | 0.827 to 0.985 | 1.209; 1.209 | not held |
| largest, Sub-A vs Sub-C | shared (declared) | 0.925 (25), 0.946 (50) | 0.762 to 0.957 | 1.323; 1.312 | not held |
| largest, Sub-A vs Sub-E | not established (D1) | 1.044, 0.973, 0.984 | 0.929 to 1.044 | 1.077; 1.076 | not held |
| largest, Sub-C vs Sub-E | not established (D1) | 1.129, 1.029 | 1.011 to 1.349 | 1.363; 1.349 | not held |

Max fold. `max_fold_difference` is max(R, 1/R) over the 64-point grid **and** the
frontier vertices of both curves inside the shared range (`overlays.*.sup`, which also names the curve and
concurrency of the vertex where each extreme falls). Each frontier's log throughput is piecewise linear in log
per-user rate, so log R is piecewise linear between the union of the two curves' vertices and its extremes lie at a
vertex or a range end; a grid can miss them. The grid-only value is kept as `max_fold_difference_grid`. The change
matters for the largest-MoE Sub-A vs Sub-C pair: 1.323 at the Sub-A vertex at concurrency 192, against 1.312 on the
grid. H2 is pre-registered on the grid and is evaluated unchanged (`within_band_grid`); no verdict changes.

H2 (shared dataset and every ratio within 1.15-fold): **not held on any pair**. The 35B pair is
within the band at every target but reaches 1.172 at the high-interactivity end of the shared
range. The largest-MoE Sub-A vs Sub-C comparison is also between a 48-accelerator and a
32-accelerator system. The only pair inside the band (Sub-A vs Sub-E, 1.077-fold; 1.076 on the grid) lacks a
declared dataset on the Sub-E side.

Shared recipe (reported next to any overlay statement): 35B Sub-A/Sub-C share an identical
serving-container digest and 8 identical `src/` files; 552B Sub-A/Sub-C share 29 identical `src/`
files (Jaccard 0.326 over distinct contents); largest-MoE Sub-C/Sub-E share an identical
container digest and 12 files.

## Test 3: prefill-overhead ratio [`prefill_ratio_per_curve`, `H3`, `Q_vs_S_spearman_multiturn`]

Q = e2e_avg_interactivity / (1000 / median TPOT ms). Q90 uses p90 TPOT (the rules'
`tps_per_user`). S = `ttft.total` / `latency.total`.

Median Q: 552B multi-turn 0.731 (Sub-A Acc-1), 0.736 (Sub-C Acc-1), 0.721 (Sub-A Acc-2), 0.829
(Sub-B Acc-3); controls 0.904 to 1.003 (two single-turn curves, three 35B accelerator curves).
552B range over all points 0.394 to 0.831; control range 0.869 to 1.007. H3 (every 552B median
< 0.80 and every control >= 0.85): **not held**, because the Acc-3 552B curve has median 0.829.
It holds for the three 552B curves on Acc-1 and Acc-2. H3-scratch: the control range lies in
[0.85, 1.05] (held); the 552B range does not lie in [0.35, 0.80] (not held, 0.831). Q90 exceeds 1
on 112 of 137 points [`Q90_above_1_points`] (p90 TPOT is slower than the whole-turn average), so `tps_per_user` and
`e2e_avg_interactivity` disagree in both directions.
`H3_counts` (added 2026-12-05, audit finding H15) holds the counts the paper prints: 3 of the 4 552B
multi-turn curves below the 0.80 bound, controls held.

Post-hoc, not pre-registered [`Q_decomposition_post_hoc`, `x_vs_client_token_rate_max_abs_rel_diff`]:
the published scalar equals total output tokens over summed `latency.total` exactly (relative
difference 0.0), so Q factors exactly into (1 - S) x D, where D = median TPOT x tokens /
(post-first-token time). On the three 552B Acc-1/Acc-2 curves the median time-before-first-token
share is small (1 - S median 0.965 to 0.978) and D carries the gap (median 0.748 to 0.756); 1 - S
falls to 0.516 only at the highest-concurrency points, which is where Q reaches 0.394. On the
largest MoE the pattern reverses: D is 1.063 to 1.070 and 1 - S has median 0.756 to 0.854 (15% to
24% of turn time before the first token). Spearman(Q, S) over all multi-turn points is -0.189.
So the scratch explanation "prefill of growing context dominates" fits the largest MoE and the
top-concurrency 552B points, not the bulk of the 552B curves. Why D < 1 on 552B (token-weighted
decode slower than the per-response median TPOT) cannot be determined from the published fields.

## Test 4: fraction of peak kept [`per_curve.*.frac_peak_interp`, `frac_peak_step`]

Descriptive. At 100 tok/s/user (primary): 35B Acc-1 0.83 and 0.85, Acc-2 0.98; 552B Acc-1 0.43
and 0.38, Acc-2 0.65; largest MoE Acc-1 0.07 (Sub-A, Sub-E), Acc-2 0.19. At 200: 35B 0.55, 0.58,
Acc-2 0.86; 552B 0.13, 0.11, Acc-2 0.24. Many low targets are NA because a curve's lowest
measured interactivity is above them (for example the 35B curves start near 60 to 90 tok/s/user).

## Test 5: model choice and ceilings [`model_ratios_per_accelerator`, `H5a`, `H5b`, `interactivity_ceiling`]

Per provisioned accelerator at matched interactivity, same submitter and accelerator: 35B vs 552B
differ by 1.07 to 3.31-fold, and on Acc-2 at 100 tok/s/user the 552B model is the higher one;
either single-tray model vs the largest MoE differ by 92 to 343-fold (sensitivity per engaged
accelerator: 61 to 264-fold). H5a (> 10-fold somewhere): **held**, entirely from comparisons with
the largest MoE, which runs on 32 to 48-accelerator disaggregated systems. Ceiling: CPU 18.97
tok/s/user against a minimum of 555.8 over the 35B accelerator curves; H5b **held**. Accelerator-curve
ceilings range from 84 (Acc-3, 552B) to 1,089 (Acc-2, 35B).

## Caveats

- v1.0 only; v0.7 lacks the field.
- Official vs Provisional status is not in `data/raw`; nothing here can say which points are
  Official.
- Rules section 4.2 (the chart) is marked TENTATIVE.
- Dataset identity is declared, not verified (the dataset file is absent from `data/raw`).
- Shared recipes: overlaid curves from different submitters share serving containers or source
  files, so close curves are not independent replications.
- Workload labels (agentic_coding, agentic_combined, mlperf_agentic_inference_dataset) are entry
  names that disagree across a submission's own files; they are not used as dataset identity.
- G1 and G2 pair a C0 curve with a C1 curve; the software stack differs as well as the
  accelerator, so the ratio is a system-generation ratio, not a chip ratio.
- Rated kW is a provisioned rating, not measured power; no point has measured power.
- 19 points have a negative `tpot.min` in their result file [`tpot_min_negative_points`]; the
  median and p90 are used, never the minimum.
- The rules define turn time as server-side; the published scalar equals tokens over the file's
  `latency.total`, and whether that latency is client- or server-measured cannot be told from the
  file.

## Paper guidance

Claims the results support (plain words):
1. On the same submitter, model and dataset label, the HBM4 system (Acc-2) delivers about 1.8 to
   1.9 times the peak throughput of the HBM3e system (Acc-1), and the advantage grows when each
   user needs faster responses: 2.8x at 200 tok/s/user on the 35B model, 3.4x at 200 on the 552B
   model, 4.7x at 100 on the largest model (log-log interpolation; the measured-point variant
   gives 3.2x, 3.9x, 4.6x). [`gen_pairs`]
2. Per rated kilowatt the peak advantage is about 1.1x, but at high required interactivity it is
   still 1.7x to 2.8x (35B at 200: 1.69x; 552B at 200: 2.02x; largest at 100: 2.80x).
   [`gen_pairs.*.per_kw_*`] Say "rated", never "measured" power.
3. Decode speed overstates per-user speed on the 552B curves: the whole-turn rate is about 0.72
   to 0.74 of the median decode rate on Acc-1/Acc-2 (0.83 on Acc-3), against 0.90 to 1.00 on
   single-turn and 35B curves. [`H3`, `prefill_ratio_per_curve`] Do not attribute it to prefill
   for the 552B model (see claim not supported 3).
4. On the largest model, 15% to 24% of turn time (curve medians) passes before the first token.
   [`Q_decomposition_post_hoc`; post-hoc, say so]
5. Required interactivity costs throughput unevenly: at 100 tok/s/user the 35B systems keep
   0.83 to 0.98 of peak, the 552B systems 0.38 to 0.65, the largest-model systems 0.07 to 0.19.
   [`per_curve`]
6. The CPU system never exceeds 19 tok/s/user on the 35B model; accelerator systems reach 556 to
   1,089 on the same model. [`H5b`, `interactivity_ceiling`]
7. Model choice moves per-accelerator throughput at matched interactivity by about two orders of
   magnitude between the single-tray models and the largest model. [`model_ratios_per_accelerator`]
8. Every v1.0 point publishes the rules' agentic chart quantities; v0.7 points do not.

Claims the results do NOT support:
1. "Different submitters on the same hardware trace the same frontier." The pre-registered 15%
   agreement test failed on every pair (up to 1.17x, 1.21x, 1.31x apart), one pair lacks a
   declared dataset, and paired curves share containers and source files. At most: "on the 35B
   model two submitters' curves lie within 4.1% at 100 and 200 tok/s/user and share a serving
   container", with the shared-recipe caveat.
2. "The same workload" on the basis of the workload label. Labels disagree within a submission.
3. "Prefill of growing context makes the 552B whole-turn rate fall below the decode rate." Time
   before the first token is 2% to 3.5% of turn time at the curve medians there; the gap is on the
   decode side, cause unknown.
4. Any chip-level or architecture-level ratio from G1 or G2 (different cohorts and software).
5. Any efficiency claim in measured energy terms.
6. "Model size predicts throughput": the 552B model matches or beats the 35B model per
   accelerator at 100 tok/s/user on Acc-2.
7. Anything about v0.7 on this axis, or about Official status.

# Surface unit method: deployments, the four published dimensions, and each curve's range

`analysis.py` reads `data/raw` and three upstream results files and writes every number below to `results.json`
(key names in brackets). Standard library plus PyYAML. It runs after `interactivity`, whose frontier and
interpolation it reproduces and asserts against.

## Part A. Deployment (v0.7 and v1.0)

- Input: `endpoints/mlperf_endpoints_all_versions.csv`. A curve is a (release, cohort, submitter, system, model)
  group, the rule of `corpus` (`ep_curves_total`); the curve and point totals are asserted equal to `corpus`.
- Classification (authors' rule `CLOUD` in `analysis.py`): a curve is cloud-hosted when its submitter is a cloud
  service provider renting the system it measured, or its system name is a cloud instance type; every other curve
  is on-premises. The evidence the rule cites is asserted present in the raw files where they carry it (the v0.7
  cloud provider's system descriptions name its A4X-MAX instances; its v1.0 descriptions give an
  `availability_url` on its cloud domain). One v0.7 cloud provider's files name no instance type; its class rests on
  the submitter being a cloud provider. The rule is a judgment about where the measured system runs, not about who
  submitted it; raw names appear only in `audit_deployment_per_curve`.
- Outputs: curves, points and submitters per class [`deployment_curves`, `deployment_points`,
  `deployment_submitters`, `deployment_curves_by_release`], and the class of both curves in each cross-submitter
  same-platform overlay of `interactivity` [`overlay_pairs_deployment`, `overlay_pairs_cloud_vs_on_prem`]. The three
  overlays the paper prints (Sub-A against Sub-B on the HBM3e platform) each pair an on-premises curve with a
  cloud-hosted one.
- No v1.0 point is in the Serviced division, so no result measures a managed service.

## Part B. Surface (v1.0)

- Inputs: `endpoints/mlperf_endpoints_v1.0_public.csv` and, per point, the `result_summary.json` and `point.yaml` it
  names. Fields: `tps`, `e2e_avg_interactivity`, `ttft.percentiles["90.0"]` (P90 is the rules' primary TTFT
  percentile in v1.0, s4.1), concurrency, CSV `region`, `nodes_used`.
- A curve is a (release, cohort, submitter, submission_package, system, model) group, as in `interactivity`
  (14 curves, 12 multi-turn). Curves are matched to `interactivity` by peak throughput, and the non-dominated
  frontier and log-log interpolation at the preset targets (10, 25, 50, 100, 200 tok/s/user) are asserted to equal
  its `per_curve.*.T_interp` to 1e-9.
- P90 TTFT at a curve's peak-throughput point and at its lowest-concurrency point, over multi-turn curves
  [`mt_peak_ttft_p90_s`, `mt_lowest_conc_ttft_p90_s`]. This replaces the P99 statistic the paper printed earlier
  (`interactivity` `mt_peak_ttft_p99_s`), since the rules report P90.
- TTFT falling with load: a curve counts when P90 TTFT at some load point is at least 1.10 times lower than at the
  next lower concurrency [`curves_ttft_falls_with_load`, `ttft_largest_fall_per_curve`].
- Same-model comparisons: every pair of multi-turn curves of one model, at every preset target inside both
  frontiers. Throughput is interpolated as in `interactivity`, and P90 TTFT is interpolated in log-log space between
  the same two frontier points with the same weights. A comparison counts when the curve with more throughput has
  P90 TTFT at least 1.10 times the other's [`pair_comparisons`, `pair_leader_slower_ttft`,
  `pair_comparisons_detail`]. Interpolated TTFT between two points that may use different configurations is an
  approximation; the measured points behind each value are in `interactivity` `bracketing_points_*`.
- The three generation pairs of `interactivity` at each target: throughput ratio (asserted equal to its
  `gen_pairs.*.R_interp`) and P90 TTFT ratio, newer over older [`gen_pairs_ttft`].

## Part C. Range (v1.0)

- Per curve [`range_per_curve`]: lowest and highest concurrency, points, regions covered (CSV `region`: low_latency,
  low_concurrency, med_concurrency, high_concurrency), peak throughput, throughput at the lowest concurrency, rated
  kW (`interactivity` `per_curve.*.rated_kw`), and peak throughput per kW with each point's rating scaled by
  `nodes_used` over provisioned trays (provisioned trays when a point declares none), the per-point rule of the
  rules s4.5.3 as `interactivity` applies it.
- Summary [`range_summary`]: spans of concurrency and throughput within curves, peak throughput across curves.
- CPU against the same model [`cpu_vs_same_model`]: the one curve without accelerators serves Qwen3.6-35B-A3B; it
  is compared with the three accelerator curves of that model on peak throughput, peak throughput per kW, and the
  range of whole-turn per-user rates. Per-kW values are not compared across models, since tokens per kW depend
  on the model as much as on the system.

## Part D. Service-level bound (v1.0)

- Per curve [`perkw_under_ttft_bound`]: the highest throughput per provisioned kW (per-point rating as in Part C)
  among load points whose P90 TTFT is within 0.5, 1.0, 1.5 or 3.0 s, and with no bound. Measured points only, no
  interpolation. The bounds are illustrative service levels the authors chose, not rules; the paper prints 1.5 s
  [`ttft_bound_printed_s`].
- Generation pairs G2 and G3 at the printed bound and unbounded, newer over older [`gen_pairs_perkw_bound`].
- From `crossings/results.json` `pairs`: cross-submitter same-model pairs on the same accelerator class and count,
  and how many of their step frontiers cross [`crossings_same_class_size`]. The crossings caveat applies: these
  curves lie within 1.17 to 1.32 times of each other, so a crossing near equal throughput is within run-to-run and
  configuration variation.

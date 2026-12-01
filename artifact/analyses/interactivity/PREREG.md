# Pre-registration: the Endpoints Model view (system_tps vs e2e_avg_interactivity)

Written 2026-11-24, before `analysis.py` existed and before any outcome below was computed in
this unit. Its SHA-256 is recorded in `results.json` (`prereg_sha256`); any edit after the first
run changes that hash and must be listed under "Amendments" at the end with the reason.

**Disclosure (not blind).** The orchestrator handed this unit five scratch findings with scratch
numbers (about 1.8x at peak, about 2.9x at 200 tok/s/user on the 35B model, ratios 0.39 to 0.74
on 552B multi-turn curves, a CPU ceiling near 19 tok/s/user). This pre-registration was written
with those numbers in view. Before writing it the experimenter looked only at metadata (CSV
grouping columns, config.yaml dataset blocks and sampling parameters, which packages contain the
official dataset SHA-256, field presence in result_summary.json), not at any throughput or
interactivity value. The tests below are fixed so that the scratch numbers can fail.

## 1. Data and curve set

- Release: Endpoints v1.0 only. v0.7 result files do not carry `e2e_avg_interactivity`; the
  script counts this (`v07_files_with_e2e_interactivity`) and v0.7 is not plotted.
- Source of every outcome value: `result_summary.json` in each point directory named by
  `source_path` in `data/raw/endpoints/mlperf_endpoints_v1.0_public.csv` (137 rows). Fields used:
  `tps` (y, system output tokens/s), `e2e_avg_interactivity` (x, tok/s/user), `tpot.median` and
  `tpot.percentiles.90.0` (ns), `ttft.total`, `latency.total` (ns),
  `output_sequence_lengths.total`. The CSV `system_tps` is checked against `tps`
  (`csv_tps_vs_summary_max_abs_rel_diff`), never used in place of it.
- Curve: one (release, cohort, submitter, submission_package [the result_id], system, model)
  group of CSV rows; one point per concurrency. Expected 14 curves; 12 multi-turn (dataset not
  `deepseek_r1_eval` / `mlperf_gpt_oss_performance`), 2 single-turn. The Model view and tests
  1, 2, 4, 5 use the 12 multi-turn curves. Test 3 also reports the 2 single-turn curves.
- Anonymization: the Section 4 rule (submitters Sub-A..Sub-E by most curves, earliest cohort,
  name; Acc-1 = 288 GB HBM3e 4 per tray 72-way domain; Acc-2 = 288 GB HBM4 4 per tray 72-way
  domain; Acc-3 = 141 GB HBM3e 8 per server; CPU). The script re-derives it from raw and asserts it
  equals `analysis/endpoints/results.json` `submitter_anonymization` and Table 2 classes.

## 2. Frontier and interpolation (one scoring path for every curve)

1. Frontier: the points of a curve not dominated by another point of the same curve (another
   point with x >= and y >= and one strictly greater). Dominated points are kept in the data and
   drawn hollow, but never enter a statistic. The count of dominated points is reported.
2. Throughput at a required interactivity x*: **primary** = log-log linear interpolation of y
   between the two frontier points that bracket x*; **NA** when x* is below the frontier's
   smallest x or above its largest x (no extrapolation). **Secondary (measured operating point,
   no interpolation)** = the largest y among frontier points with x >= x*, NA under the same range
   rule. Both are reported for every curve and target.
3. Targets: x* in {10, 25, 50, 100, 200} tok/s/user. Reason: a factor of about 2 between steps,
   from a human reading pace (10) to fast agent loops (200); 200 is where the scratch claim was
   made, and 10 is included so that slow platforms have at least one target inside range. Every
   target is reported for every curve, NA included; none is dropped.
4. Peak: largest `tps` on the curve (any point; the peak is always on the frontier).
5. Fraction of peak kept at x*: T(x*)/peak (test 4), both interpolation variants.

## 3. Generational comparison (test 1)

Pairs allowed: same submitter, same model, same dataset label in config.yaml, Acc-1 vs Acc-2. From
the CSV grouping columns these are exactly three, all Sub-A:

| Pair | Model | Label | Acc-1 curve | Acc-2 curve |
|---|---|---|---|---|
| G1 | 35B MoE (3B active) | agentic_coding | C0, 1 tray | C1, 1 tray |
| G2 | 552B MoE | mlperf_agentic_inference_dataset | C0, 1 tray | C1, 1 tray |
| G3 | largest MoE | agentic_combined | C0, 12 trays | C0, 12 trays |

The script asserts it finds exactly these three. G1 and G2 cross cohorts (C0 vs C1), so the
software stack may also differ; that is a caveat, not a test.

Statistics per pair:
- R(x*) = T_Acc-2(x*) / T_Acc-1(x*) at each target in the shared range (both variants).
- R over the shared range: on 64 log-spaced x values between max(min x) and min(max x) of the two
  frontiers, the minimum, maximum, and geometric mean of R (primary interpolation only), and the
  x at which the min and max occur.
- Peak ratio P = peak_Acc-2 / peak_Acc-1.
- Per rated kW: the same R and P divided by (rated kW Acc-2 / rated kW Acc-1), with the provisioned
  rating per curve that Table 2 prints (Tier 3 recompute from `system_power.json`; the script
  recomputes it from raw and asserts equality with `analysis/endpoints/results.json`
  `table2_rows`). Sensitivity: the rules' per-point normalized metric (rules 4.5.3, provisioned
  rating scaled by `nodes_used`/provisioned trays when declared), relevant only for G3.

**H1 (holds if, for a pair):** R at the largest target inside that pair's shared range is greater
than P, by more than 10% (R/P > 1.10), on the primary interpolation. Reported per pair; the
finding "the generation gap grows with required interactivity" is written only for pairs where
H1 holds.
**H1-scratch:** P on G1, G2, G3 within [1.6, 2.0] ("about 1.8x"), and R(200) on G1 within
[2.6, 3.2] ("about 2.9x"). Reported as held / not held / NA.
**Failure sentence:** "On pair Gk the Acc-2/Acc-1 throughput ratio does not grow with required
interactivity: it is P at peak and R(x*) at x* tok/s/user." If R(x*) is NA at 200 for a pair, the
sentence says that the curves do not both reach 200 tok/s/user.

## 4. Cross-submitter overlays and dataset identity (test 2)

Candidate overlays: same model, same accelerator class, different submitter. From the grouping
columns: largest MoE on Acc-1 (Sub-A, Sub-B, Sub-E), 35B on Acc-1 (Sub-A, Sub-B), 552B on Acc-1
(Sub-A, Sub-B).

Dataset-identity check, per curve, from raw text only (the dataset file itself is not in
`data/raw`, so identity can only be *declared*, never verified by hashing the file):
- D1: the submission package contains the official dataset SHA-256 (parsed from
  `agentic_specs/endpoints_10_Agentic_Inference_README.md`, not typed) in any text file.
- D2: the basename of `datasets[0].path` in every point's config.yaml, and whether a point.yaml
  `dataset_name` binds that basename to the official SHA-256.
- D3: `num_trajectories_to_issue` at every point is a positive multiple of the dataset size parsed
  from the README (613).
- D4: model sampling parameters in config.yaml (`temperature`, `top_p`, `top_k`,
  `max_new_tokens`, `min_new_tokens`, `presence_penalty`, `repetition_penalty`, chat template
  kwargs) and the agentic flags (`enable_salt`, `inject_tool_delay`,
  `stop_issuing_on_first_user_complete`, `turn_timeout_s`) equal across the overlaid curves, and
  compared to the model's spec YAML in `agentic_specs/`.
- Also reported, not part of the verdict: dataset label in config and point.yaml, the
  `docs/dataset.md` SHA-256, serving container digests in system_desc.json, and the share of
  identical `src/` files (by SHA-256) between the two packages (the shared-recipe check).

Verdict per overlaid pair: **shared (declared)** when both curves pass D1, D3, D4; otherwise
**not established**, with the failing item named.

**H2 (holds if, for an overlay pair whose dataset verdict is shared):** at every target inside the
shared range, the two curves' primary throughput ratio lies in [1/1.15, 1.15], and the 64-point
shared-range ratio also lies there. An agreement sentence may be written only for pairs where the
dataset verdict is shared AND H2 holds, and it must carry the shared-recipe numbers next to it
(curves that share serving containers and source files are not independent replications).
**Failure sentence:** "Submitters on the same hardware do not trace the same frontier on model M:
throughput differs by up to F-fold at matched interactivity" or "Agreement cannot be claimed on
model M because the curves do not declare the same dataset (item Dk)."

## 5. Prefill-overhead ratio (test 3)

Per point: Q = e2e_avg_interactivity / (1000 / tpot_median_ms), with tpot_median_ms =
`tpot.median` / 1e6. Q < 1 means the per-user rate over whole turns is below the decode rate
between tokens, i.e. time before the first token and other non-decode turn time is a large share.
Secondary: Q90 using `tpot.percentiles.90.0` (the rules' `tps_per_user`). Mechanism check per
point: S = `ttft.total` / `latency.total` (share of client-observed turn time spent before the
first token). Reported per curve: min, median, max of Q, Q90, S, and Spearman rank correlation of
Q with S across all multi-turn points.

Negative control: single-turn curves (no growing context); the 35B multi-turn curves.

**H3 (holds if):** every 552B multi-turn curve has median Q < 0.80, AND every single-turn curve
and every 35B multi-turn accelerator curve has median Q >= 0.85.
**H3-scratch:** the 552B multi-turn Q range is within [0.35, 0.80] and the single-turn and 35B
accelerator curves within [0.85, 1.05].
**Failure sentence:** "Decode speed does not systematically overstate per-user speed on the 552B
curves: median Q is q there against q' on the controls."

## 6. Fraction of peak kept (test 4)

Descriptive, no threshold: T(x*)/peak for every curve and target, both variants. No claim of a
universal knee is pre-registered; if one is written it must cite the per-curve table.

## 7. Model choice and interactivity ceilings (test 5)

- Same submitter, same accelerator class, different model, per provisioned accelerator
  (throughput / CSV `total_accelerators`): ratios 35B : 552B, 35B : largest, 552B : largest at
  each target in range, primary interpolation. Sets: Sub-A Acc-1, Sub-A Acc-2, Sub-B Acc-1.
  Sensitivity for largest MoE: per accelerator engaged (`nodes_used` x accelerators per tray) where
  declared.
- **H5a (holds if):** at some target inside the shared range of at least one set, the largest
  per-accelerator ratio between two models exceeds 10. Reported with every ratio.
- Ceiling: max x of each curve's frontier. **H5b (holds if):** the CPU curve's max x is lower
  than the minimum of the max x over every accelerator curve of the same model (35B), and lies in
  [15, 25] (scratch "near 19").
- **Failure sentence:** "Model choice changes per-accelerator throughput by at most F-fold at
  matched interactivity" / "The CPU platform's interactivity ceiling (x) is not below the
  accelerator curves'."

## 8. Data freeze

Record the root tree SHAs of the C0 and C1 snapshots
(`endpoints_results_2026_11_C{0,1}_tree.json`) and recompute the git blob SHA-1 of every local
file under `endpoints_results_v1.0/2026-11-C{0,1}/` against the tree listing: counts matched,
mismatched, local-only, tree-only. Record the rules-file SHA-256 and the line numbers of the
`e2e_avg_interactivity` definition and of the agentic publication chart row, found by search.

## Amendments

(none)

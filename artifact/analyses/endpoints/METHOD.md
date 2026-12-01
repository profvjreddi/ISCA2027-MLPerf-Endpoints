# Endpoints unit method: MLPerf Endpoints as the benchmark the lessons call for

`analysis.py` reads only `data/raw` and writes every number used by `sections/sec4_endpoints.tex`
and Table 2 to `results.json` (key names in brackets). `artifact/tables/tab02_endpoints/table.py` reads only `results.json` and
writes `artifact/tables/tab02_endpoints/table_endpoints.tex`. The manifest block in `results.json` records the script hash,
command, library versions, run time, the SHA-256 of the five named inputs, and a SHA-256 of the
sorted file listing of the v1.0 results tree. Nothing is sampled, so there are no seeds. Kinds:
a count is a tally of published files, rows, or declarations; measured is a value the benchmark
client produced; derived is a ratio or difference of other values; rated is a provisioned power
value from the Tier 3 rule; declared is a constant stated in the rules text or the agentic README
(minimum points, durations, accuracy-run counts, overhead fractions, Appendix D defaults, accuracy
thresholds), parsed rather than tallied; metadata is a label or date.

## Inputs

- `endpoints/mlperf_endpoints_v1.0_public.csv`: one row per published load point (137 rows). Its
  `source_path` column names each point's `result_summary.json`; the point directory is the folder
  that holds it.
- `endpoints/endpoints_results_v1.0/` (cohorts `2026-11-C0` and `2026-11-C1`): for every point the
  script opens `point.yaml`, `config.yaml`, `system_desc.json`, `result_summary.json` and
  `accuracy_results.json`; for every curve it opens `results/<system>/system_power.json` and the
  submitted `src/` tree.
- `endpoints/endpoints_policies_endpoints_rules.md`: the rules document, "Version 1.0 Draft,
  2026-05-05" [`rules_version`]. Rule constants (minimum points, minimum durations, accuracy-run
  counts, overhead fractions, Appendix D defaults) are parsed from its text with regular
  expressions, not typed in.
- `endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md`: the multi-turn benchmark
  README. Model sizes, approved checkpoint revisions, and the inline and SWE-bench thresholds are
  parsed from its tables.
- `hardware_specs/master_workload_pruning_matrix.csv`: size and type strings for the two
  single-turn models (rows "Endpoints Serving: DeepSeek-R1 671B" and "Endpoints Serving:
  GPT-OSS-120B").
- `endpoints/endpoints_v1.0_system_power.json` is hashed in the manifest as a cross-reference; the
  per-curve descriptors are read from the tree directly.

## Curves, submitters, models (Section 4 opening; Table 2 rows)

A curve is a distinct (cohort, submission package, system) triple in the CSV. This gives 14
curves and 137 points [`n_curves`, `n_points`], 10 curves and 100 points in C0 and 4 curves and 37
points in C1 [`curves_by_cohort`, `points_by_cohort`], from 5 distinct `submitter` strings
[`n_submitters`]. All points are Standardized division and Available [`divisions`,
`availability`]. A point is multi-turn when its `dataset` is not `deepseek_r1_eval` or
`mlperf_gpt_oss_performance`; this gives 119 multi-turn points on 12 curves and 18 single-turn
points [`n_agentic_points`, `n_agentic_curves`, `n_single_turn_points`].

Submitters are anonymized as Sub-A to Sub-E in the order: most curves first, then earliest
cohort, then name [`submitter_anonymization`, kept for audit only]. Model labels are built from
the parsed size strings [`model_labels`, `model_size_sources`]: the single-turn models become
"671B MoE, reasoning" and "120B MoE", the multi-turn models "35B MoE (3B active)" and "552B MoE".
The fifth model is labeled "largest MoE". Its size does appear in the README table, and the script
checks that it is the largest by total parameters [`kimi_largest_by_readme`], but the authors'
memo bars printing that size, so the label withholds it.

## Per-point declarations (Sections 4.1 to 4.3; Table 2 flag columns)

- Pinned checkpoints. `point.yaml` `link_to_model` contains a 40-hex commit on 137 of 137 points
  [`points_with_pinned_revision`]. The README lists 8 approved checkpoint revisions
  [`approved_agentic_checkpoint_revisions`]; all 119 multi-turn points use one of them
  [`agentic_points_revision_in_approved_list`]. v1.0 opened for rolling submission on 2026-10-12
  [`rules_v1_open_date`].
- Sessions. In `config.yaml`, the multi-turn dataset block (`agentic_inference`) is read for
  `routing_headers`, `enable_salt`, `inject_tool_delay` and `stop_issuing_on_first_user_complete`.
  All 119 multi-turn points have a non-empty routing header, salt on, tool delay on, and the
  stop flag false [`agentic_routing_header_points`, `agentic_salt_points`,
  `agentic_tool_delay_points`, `agentic_stop_on_first_false_points`]. Two header names occur
  [`agentic_routing_header_names`]; the paper says "a session-ID header" for both.
  The salt's effect on cache reuse is cited to the multi-turn README (Salting Mechanism:
  reuse fully allowed within a trajectory, system prompt allowed within the same iteration of
  the dataset, disallowed across iterations), not to the general rules, which define only a
  per-query salt and leave multi-turn salting to benchmark-specific flags (rules lines 884-927).
- Models per curve. Every curve covers exactly one model [`models_per_curve` = [1]], so no curve
  compares models. The three multi-turn models carry 4 curves each and the two single-turn
  models 1 each [`curves_per_model`]. The ledger (Table tab:ledger, row 1) therefore says "Each
  curve covers one model", not "one curve per model".
- Measured input length. `config.yaml` `settings.metrics_isl` is true on 16 of 119 multi-turn
  points, on 2 of 12 curves [`agentic_isl_measured_points`, `agentic_isl_measured_curves`]. The
  CSV `input_tokens_mean` is above zero on the same 16 points [`agentic_isl_csv_nonzero_points`];
  0.0 in the CSV means not measured. On those 16 points the per-point mean input length per turn
  ranges from 60,513.7 to 80,250.5 tokens [`agentic_isl_mean_range_tokens`, measured], printed as
  60.5k to 80.3k.
- Endpoint address. `config.yaml` `endpoint_config.endpoints` is classified as loopback (every URL
  contains 127.0.0.1 or localhost), templated (every URL is a launch-time template), or host
  address. Loopback holds on 62 of 137 points [`endpoint_url_kinds_points`].
- Speculative decoding. A point counts when `point.yaml` `speculative_decoding` is non-null:
  122 of 137 points on 12 of 14 curves [`spec_points`, `spec_curves`].
- Trays, disaggregation and domain. A tray is the CSV `nodes` unit. 64 points have `nodes` > 1
  [`multitray_points`]; `system_desc.json` `disaggregated` is true on all 64
  [`multitray_disaggregated`] and on none of the 73 single-tray points
  [`singletray_disaggregated`]. The scale-up domain size is the integer after "NVL" in
  `accelerator_interconnect`; it is 72 for every multi-tray point and every such point has total
  accelerators at most 72 [`multitray_scaleup_domain_sizes`, `multitray_within_one_domain`].
- What each point states. 130 of the 137 points have CSV `total_accelerators` > 0
  [`accelerator_points`]. All 130 give a non-null `system_desc.json` `disaggregated`
  [`accelerator_points_disaggregated_field_stated`] and a non-empty `accelerator_interconnect`
  [`accelerator_points_interconnect_stated`]; the other 7 (CPU-only) state neither
  [`non_accelerator_points`, `points_disaggregated_field_stated`]. Only 121 of the 130 interconnect
  strings carry a domain size ("NVL<digits>") [`accelerator_points_interconnect_names_domain`];
  the rest name a link generation and bandwidth. Rules 8.2 describe the interconnect field without
  requiring a domain size, so the prose claims only that the interconnect is recorded.
- Trays engaged. `point.yaml` `nodes_used` (summed over entries) is declared on 85 points
  [`nodes_used_declared_points`]; on 26 of them it is below the CSV `nodes`
  [`nodes_used_below_provisioned_points`]; it takes more than one value on 3 curves
  [`curves_nodes_used_varies`], each alternating between 8 and 12 trays (Table 2 shows the range).
  The field is Optional (rules 8.3, the `nodes_used` row of the point.yaml table); a point that
  omits it is normalized by the full provisioned power (rules 4.5.3). The prose therefore says the
  submitter may declare trays engaged and that an omitting point is charged for the whole system;
  it does not claim trays are declared at every point. No count of omitting points is printed.
- Host-DRAM KV tier. For each curve the script scans `.yaml/.yml/.json/.sh/.py` files under the
  package's `src/` for `host_cache_size: <bytes>`. A curve is marked when any value is above zero.
  4 of 14 curves are marked, all for the largest MoE, with per-worker values of 104, 128 and
  160 GiB (bytes / 2^30) [`curves_declaring_host_kv_tier`, `host_kv_tier_gib_values`,
  `host_kv_tier_models`]. 3 of the 4 also contain zero settings
  [`curves_with_host_kv_zero_settings_too`]. Counting distinct file contents (SHA-256) gives 169
  files with the setting and 160 with a positive value [`host_kv_distinct_config_files`]; this is
  a file count, not the memo's per-worker-configuration count, and the paper prints neither.

## Rated power (Section 4.4; Table 2 power column)

Each curve's `system_power.json` is recomputed with the rules' Tier 3 model. For node sets with
`power_method == node_scaling`: kW = `published_power.value_kw` x `nodes_provisioned` /
`nodes_in_published_rack` (rules 4.5.2.1). For `component_sum`: per tray, CPU count x CPU TDP +
accelerator count x accelerator TDP + scale-up power, where scale-up power for
`bandwidth_estimate` is `aggregate_bandwidth_tbps` x 8 x `energy_per_bit_pj` watts; the sum is
multiplied by trays and by (1 + f), f = 0.30 liquid or 0.50 air [`overhead_fraction`]. A TDP comes
from the descriptor's `tdp_per_unit` when present; otherwise from the Appendix D default parsed
from the rules (ARM CPU up to 128 cores 300 W; the named accelerator's default)
[`appendix_d_defaults_used`]. The method label records whether ratings were all defaults (CS-d),
all cited by the submitter (CS-c), or mixed (CS-m). Totals are rounded to two decimals once.

The seven descriptors that state `provisioned_power_kw` agree with the recompute within 0.01 kW
[`rated_kw_recompute_mismatch` = 0]; seven leave it empty and the table prints the recompute
[`curves_without_stated_kw`]. Methods: 6 rack scaling, 8 component sum (5 default, 2 cited,
1 mixed) [`power_methods_by_curve`]. No descriptor is measured and no point directory holds a
power file [`measured_power_curves`, `per_point_power_files`]. For the 288 GB HBM3e
four-accelerator tray, the per-tray ratings are 8.434 and 8.436 kW (component sum; default
TDPs and mixed cited/default TDPs) against 7.50 kW (rack scaling) [`same_tray_rated_kw`]. The
ratio the prose prints pairs the default-TDP component-sum tray with the rack-scaling tray,
both taken unrounded per tray: 8.4344 / 7.50 = 1.1246, printed as 1.125
[`same_tray_pair_kw`, `same_tray_component_over_rack_scaling`]. The 8.436 kW mixed-TDP tray is
not the pair behind that ratio. The cooling factor is 1.5 / 1.3 = 1.154
[`air_over_liquid_rating_factor`]. The largest HBM4 system (48 accelerators) is rated 151.33 kW
by rack scaling and the largest HBM3e system (72 accelerators) 151.82 kW by component sum with
default TDPs [`largest_rated`, which records both methods]. The HBM4 system is not a rack: it is
12 of the 18 trays of a rack published at 227 kW, and rack scaling gives 227 x 12 / 18
[`largest_rated.hbm4_trays`, `hbm4_rack_trays`, `hbm4_rack_kw`; per-row `rack_trays`, `rack_kw`
in `table2_rows`]. The HBM3e system is a full 18-tray, 72-accelerator rack
[`largest_rated.hbm3e_trays`]. The prose says "48-accelerator system ... 12 of the 18 trays in its
rack" and "full 72-accelerator rack". Because the two ratings come from
different Tier 3 methods, their near equality is a property of the rating rules and is not a
like-for-like hardware comparison. The prose says only that, because the two methods differ,
 ratings are not comparable across racks, and names each method beside its rating; it makes no
 claim that the rating masks or exposes a generation. Per rules 4.5.3, the
per-point denominator is the rating scaled by trays engaged over trays provisioned, so it varies
only on the 3 curves whose `nodes_used` varies [`curves_point_power_varies`].

The cited minimum point counts (7 multi-turn, 8 single-turn) come from rules 5.3 [`min_points`];
published curves hold 7 to 16 points [`points_per_curve_range`]. No curve has a point at
concurrency 1; the lowest concurrency of each curve ranges from 8 to 32 across the 14 curves
[`min_concurrency_per_curve`], so the prose describes the sweep as running from a low-concurrency
point of at most 32 users to saturation.

## Timing rule and accuracy gate (Section 4.5)

- Drain example. For the Sub-D curve at concurrency 1,024 (eight-accelerator 141 GB HBM3e
  server), `result_summary.json` gives `duration_ns` = 15,519,707,636,050 (4.311 h timed window)
  and 129,730 completed timed turns; `output_sequence_lengths_full_run.n_turns_counted` gives
  163,224 turns in the full run. The drain share is (163,224 - 129,730) / 163,224 = 0.2052
  [`fig5_label_checks.krai_r1024_*`; measured counts, derived share].
- Metric definitions (TTFT P90, TPS per user = 1000 / TPOT P90) are rule text, section 4.1.
- Steady state. `result_summary.json` `steady_state` is null on 137 of 137 points and no
  `point.yaml` has a `steady_state` block [`points_with_steady_state_block`,
  `points_with_steady_state_in_point_yaml`]. Each point directory holds one
  `result_summary.json` [`result_summary_files_per_point`].
- Durations (not printed in the paper). CSV `duration_s` is compared with the rules 6.2 example
  minimums [`min_duration_rule_s`]; 136 of 137 points meet them, the exception is one Sub-B
  single-turn point [`points_meeting_min_duration`, `points_below_min_duration_by_curve`]. Section
  6.2 is marked work in progress.
- Inline accuracy. The `performance` entry in `accuracy_results.json` is the inline score. All 119
  multi-turn points carry one and all meet the README threshold for their model
  [`agentic_points_with_inline_score`, `agentic_points_inline_meets_threshold`]; the smallest
  margin is 0.0003 (0.03 percentage points) [`agentic_inline_margin_min`].
- SWE-bench. Entries named `swe_bench` are collected across a curve's points: every multi-turn
  curve has exactly 4 [`agentic_curves_swe_runs`], each of 200 tasks [`swe_tasks_per_run`], and
  the mean of the 4 meets the README threshold on 12 of 12 curves
  [`agentic_curves_swe_mean_meets_threshold`]. These are submitter-harness scores, not independent
  labels.
- Single-turn curves each have accuracy entries at 5 points
  [`single_turn_accuracy_points_per_curve`], matching the rules' 5 required runs
  [`accuracy_runs_required`].

## Rule status (Section 4.6 ledger)

Every numbered heading in the rules (83) is scanned; a heading counts as marked when TENTATIVE
appears before the next heading and within 400 characters of it. Eleven headings carry the
marker: 2.2.1, 2.9, 2.9.3, 2.9.4, 2.9.5, 2.9.6, 2.9.9, 4.1, 4.2, 4.5 and 5.7. The list is
complete, not a selected subset [`rules_sections_marked_tentative`,
`rules_sections_marked_tentative_count`]. The power section (4.5) is among them; section 6 is marked work in progress, and the 2.9.8 tolerance values are WIP
[`rules_sections_marked_tentative`, `rules_s6_work_in_progress`, `rules_s2_9_8_tolerance_wip`].

## Fig. 5 (architecture) label audit

`figures/fig5_endpoints_architecture` was made by `artifact/figures/fig05_endpoints_architecture/plot.py`, outside this
unit. Its panel (b) values reproduce from raw [`fig5_label_checks`]: 4.31 h timed, 129,730
timed turns, 5.32 h and 163,224 turns in the full run, inline score 0.5313, drain 33,494 turns
(20.5%). The durations the panel prints come from keys too: the timed window
[`fig5_label_checks.krai_r1024_timed_s`, from `duration_ns`, printed in hours as 4.31 h] and the drain
[`fig5_label_checks.krai_r1024_drain_s`, full-run `duration_s` in `accuracy_results.json` minus the
timed window, printed as 1.00 h]. redrew panel (b) to print hours, the drain share, and the
accuracy as text; the audit (2026-11-24) moved the label check from the earlier seconds
strings to these. The point's configuration, which the caption ("eight-accelerator server", "concurrency
of 1,024") and the panel (b) axis label ("8-acc. HBM3e server, C=1,024") state, is read from the
point's own files and is declared, not measured: `point.yaml` `concurrency` = 1,024
[`krai_r1024_concurrency`]; `system_desc.json` gives one node with 8 accelerators of HBM3e memory
[`krai_r1024_nodes`, `krai_r1024_total_accelerators`, `krai_r1024_accelerator_memory_type`].
Earlier, `svg_r1024_labels_present` confirmed the axis label, both duration labels, the drain-share label, and the accuracy label in the SVG text equal the
strings rebuilt from these keys. Panel (b) is now cut, so the check is now
`svg_r1024_labels_absent_panel_b_cut` (each of those strings is absent from the SVG); the values above
stay as keys and the text cites the drain share from `session_workload`. The figure script itself still writes the concurrency as the
literal `1 << 10` and the accelerator count as the literal "8-acc."; the check above is what ties
those labels to raw, and moving the script to read `point.yaml` and `system_desc.json` is left to
the script's owner. Panel (a) was revised outside this unit: the "R1 Rolling two-week submission cohorts"
banner, which had no support in the raw rules, README or repository README
[`fig5_label_checks.two_week_cohort_in_raw` = false], is gone, and the "(7-16 load points)" note
now sits on the client box, where the sweep belongs. One defect remains (non-blocking, owned by
the figure script): the R2 box "Session tags (per query / per conversation)" merges two
mechanisms, the salt (per trajectory repeat and per conversation) and the session-ID header (per
conversation). The prose keeps them separate. The panel also draws client and server on
separate hosts, while 62 of 137 points used a loopback address; the prose states the loopback
count beside the boundary claim. The section cites panel (a) four times (the network boundary, R1 rolling cohorts, R2
session routing, R3 rated power) and panel (b) once (the drain share).

## Memory-use fields (added 2026-11-21, must-fix pass)

`point_memory_use_fields` walks every key path of the 192 per-point `result_summary.json` and `final_snapshot.json` files outside `src/` and the public v1.0 CSV header, and lists key segments that contain `mem`, `hbm`, `dram` or `kv` (case-insensitive). Both lists are empty, so no per-point measured field reports memory or KV-cache use. Section 4 and the Lesson 2 takeaway rest on this key. Declared host-DRAM KV tiers in configuration files (findings-work e6) are declarations, not measurements, and are not affected. Not yet independently audited.

## Design-dimension cell of every point (added 2026-11-24; Table I part (a))

Part G of `analysis.py` places every published point of both releases in the design grid the rules
define (division, client scenario, publication status, workload type), reading each point's own
files. v0.7 points are found through `mlperf_endpoints_v0.7_public.csv` `source_url` (the path after
the pinned commit), v1.0 points through `source_path`.

- `point_division_by_release`, `point_status_by_release` (declared): `system_desc.json` `division`
  and `system_availability_status`. v0.7 100 of 100 Standardized and Available; v1.0 137 of 137.
- `point_client_scenario_by_release` (declared): the first of `scenario`, `client_scenario`,
  `deployment_scenario` present in `system_desc.json`, else "not recorded". v0.7: 9 of 100 points
  (one curve) record "CoP", 91 record none; v1.0: none of 137 records one. No point of either
  release names Client over Network. `rules_system_desc_fields_scenario` parses the field table of
  rules section 8.2 (51 field names) and finds no field whose name contains "scenario" or "client",
  so v1.0 has no place to record the scenario. The v1.0 scenario therefore comes from a cited
  source, not a field: the v1.0 Submitter's Guide offers only Standardized with Client on Prem
  (`artifact/sources/SUBMITTERS_GUIDE_NOTES.md`, item 1). The paper may say "the v1.0 results are
  Client on Prem" citing the guide; it must not attribute that to a per-point field. For v0.7 it may
  say only that the 9 points that record a scenario record CoP and none records CoN.
- `point_workload_type_by_release`, `curve_workload_type_by_release` (declared, count): from
  `point.yaml` `runtime_settings.load_pattern` (v0.7 files `points/point_N.yaml`), with
  `agentic_inference` = multi-turn session replay and `concurrency` = single-turn requests. v0.7:
  100 single-turn points on 10 curves; v1.0: 119 multi-turn points on 12 curves and 18 single-turn
  points on 2 curves. The v1.0 split is asserted equal to the dataset-name split (`n_agentic_points`),
  and every curve has one load pattern (asserted).
- `v07_files_with_multiturn_marker` (count): 0 of 692 v0.7 `.json`/`.yaml` files outside `src/`
  contain "agentic", "multi_turn"/"multi-turn", "e2e_avg_interactivity" or "X-Session-ID", which
  corroborates that v0.7 has no multi-turn workload.
- `dimension_cells` (count): curves and points per (division | client scenario as recorded |
  status) and release. Table I part (a) prints the v0.7 and v1.0 totals in the Standardized, CoP row
  with a dagger and a note that states the recorded scenario counts above.


## Part H: metric clocks

The rules (section 4.1) define the turn time behind `e2e_avg_interactivity` as server-side time from receipt of a request to completion of its response, excluding tool-call execution. The published value in every `result_summary.json` is written by the reference client. Part H tests what it is computed from: `e2e_interactivity_equals_osl_over_client_latency_points` counts points where it equals `output_sequence_lengths.total / (latency.total / 1e9)`, the per-sample latency the client's metrics collector records (`metrics/final_snapshot.json` series `sample_latency_ns`, checked against the summary in `client_snapshot_matches_summary_points` where a snapshot is published). `tps_equals_osl_over_client_duration_points` does the same for `tps` over `duration_ns`. `agentic_points_steady_state_disabled` and `single_turn_points_steady_state_setting_absent` split the `settings.steady_state` values of each config.yaml by workload type. The files do not define the start and end events of the client's sample latency; the keys establish only which record the published value comes from. Part H also reads `model_precision` from every point.yaml (rules section 8.3 lists it among the fields each point's YAML specifies): `point_yaml_model_precision_values` (raw strings), `point_yaml_model_precision_distinct`, `point_yaml_precision_unstated_points` and `point_yaml_precision_unstated_curves` (absent, empty, or `unspecified`). These differ from lesson2 `ep_v10_submissions_no_precision`, which reads system_desc.json only.

## public model names and hardware by technology (`display_names`) asks the paper to name the Endpoints models and to describe hardware by technology instead of
the codes Acc-1 to Acc-3. `analysis.py` writes one key, `display_names`, that every printed label now uses
(Table I via `artifact/tables/tab02_endpoints/table.py`, Fig. 6 via
`artifact/figures/fig06_endpoints_modelview/plot.py`, Fig. 7 via `artifact/figures/fig07_endpoints_config/plot.py`).
The internal keys do not change: `model_labels`, the Acc-k codes in the interactivity and stepcost units, and
every result keyed by them stay as they were, so no number moves.

Model names come from raw text: the Supported Models table of the multi-turn README (row names) and the workload
matrix (`Reference_Model` and `Workload` strings). The script checks that each raw id is the public name
lowercased with punctuation dropped, and that each short form is a prefix-like part of the public name.

| raw model id | public name (`public_name`) | short form in Table I and Fig. 6 d (`short`) | label before | source |
|---|---|---|---|---|
| `qwen3_6-35b-a3b` | Qwen3.6-35B-A3B | Qwen3.6 | 35B MoE (3B active) | README Supported Models row |
| `deepseek-v4_1-flash` | DeepSeek-V4.1-Flash | DeepSeek-V4.1 | 552B MoE | README Supported Models row |
| `kimi-k3` | Kimi K3 | Kimi K3 | largest MoE | README Supported Models row |
| `deepseek-r1` | DeepSeek-R1 | DeepSeek-R1 | 671B MoE, reasoning | workload matrix `Reference_Model` |
| `gpt-oss-120b` | GPT-OSS-120B | GPT-OSS | 120B MoE | workload matrix `Workload` |

Hardware descriptors are built from the stored accelerator class string (memory capacity and type, devices per
tray or server, scale-up domain). "GPU" is printed only because every point `system_desc.json` of every curve in
those classes contains the string "GPU" (`curves_with_gpu_in_every_system_desc` equals `curves` for all three
accelerator classes; the CPU curve's files do not). "Rack-scale" is printed only for the two classes whose
interconnect names a 72-way domain. No vendor, product, or cloud name is printed.

| class string (`accel_class`) | internal code | descriptor (`descriptor`) | short form (`short`) | curves |
|---|---|---|---|---|
| 288~GB HBM3e, 4 per tray, 72-way domain | Acc-1 | HBM3e rack-scale GPU tray | HBM3e tray | 9 |
| 288~GB HBM4, 4 per tray, 72-way domain | Acc-2 | HBM4 rack-scale GPU tray | HBM4 tray | 3 |
| 141~GB HBM3e, 8 per server | Acc-3 | eight-GPU HBM3e server | HBM3e server | 1 |
| CPU only (2 sockets) | CPU | two-socket CPU server | CPU server | 1 |

The author notes call the HBM4 tray the HBM3e tray's successor. The raw files support the shared packaging
(4 per tray, 288 GB per device, 72-way domain) and the memory types; the generational order is the authors'
description, not a value the script derives.

Kimi K3's size is printed in the multi-turn README (2.8T total, 104B active). Table I still names it without a
size, following the authors' earlier plan; printing the size is an author decision, and the value would come from
`model_size_sources`.

## commit field, weight precision, target cohort, timed-window share (audit A)

All read from the same per-point files as Part A (137 v1.0 points, 14 curves); all counts.

- `result_summary_git_sha_null_points`: points whose `result_summary.json` has `git_sha` null or absent: 103 of 137
  (Sub-B 46, Sub-A 43, Sub-C 7, Sub-E 7). The rules (section 2.1.1) say the client logs the commit SHA used for the
  run; the other 34 points carry one of 2 distinct SHAs (`result_summary_git_sha_distinct`).
- `sysdesc_weight_dtype_unnamed_curves`: curves none of whose points' `system_desc.json` `weights.weight_dtype` names a
  precision: 8 of 14, null on 7 and the string "unspecified" on 1. This reads `weight_dtype` alone; lesson2
  `ep_v10_submissions_no_precision` (7) falls back to the top-level `model_precision` when `weight_dtype` is empty and
  stays as it was.
- `curves_target_cohort_2026_10_c1`: curves with a point whose `point.yaml` `target_cohort` is `2026-10-C1`: 8 of 14.
  The published cohort is the folder name (`2026-11-C0` or `2026-11-C1`); `target_cohort` is the cohort the point was
  prepared for.
- `timed_window_turn_share`: over the 119 multi-turn points, `n_samples_completed /
  output_sequence_lengths_full_run.n_turns_counted`, the share of issued turns inside the timed window: min 0.554,
  median 0.924, max 0.994. These shares are measured. The share on the points behind the generation ratios is in
  interactivity `gen_pairs_range.window_share_bracketing_points`.

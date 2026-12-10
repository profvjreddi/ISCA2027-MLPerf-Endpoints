# Lesson 4 method: Inference power metering faded, stayed on one node, and rarely left near-peak load

> **Cohorts.** Counts written in this note describe the two November cohorts (2026-11-C0, 2026-11-C1:
> 137 points on 14 curves) unless a passage says otherwise. Since 2026-12-10 the unit also reads cohort
> 2026-12-C0 (190 points on 21 curves in all); `results.json` holds the current values, and the paper prints
> only those. Submitter labels follow the three-cohort order (Sub-B, Sub-C and Sub-D were Sub-D, Sub-B and
> Sub-C before; pre-registration files keep the labels of their date).

`analysis.py` reads only `data/raw` and writes every number below to `results.json` (key names in
brackets). `artifact/figures/fig05_power_coverage/plot.py` reads only `results.json` and draws Fig. 5 (`artifact/figures/fig05_power_coverage/fig5_power_coverage.{pdf,png}`).
The manifest block in `results.json` records the script hash, command, library versions, run time,
and the SHA-256 of all six inputs. Nothing is sampled, so there are no seeds. Kinds follow the
memo: a count is a tally of published rows or files; measured is a value a submitter's meter
produced; derived is a ratio or quantile of measured values; rated is a provisioned value computed
from component ratings; modeled is a fitted slope.

## Inputs and filters

Inference numbers come from `inference/mlperf_inference_all_14_rounds_public.csv.gz`. "Closed
datacenter" means `division == 'closed'` and `track == 'datacenter'` exactly, which excludes the 12
v5.0 rows tagged `datacenter,edge` and leaves 9,086 rows over 13 rounds, v0.7 to v6.1. A row
carries power when `has_power` is True. Training numbers come from
`training/mlperf_training_all_versions.csv`, restricted to `source == 'mlcommons_tableau_master_2026_11'`
(the other source repeats v0.5 and v0.6 and holds no power rows). Endpoints numbers come from
`endpoints/mlperf_endpoints_v1.0_public.csv`, `endpoints/endpoints_v1.0_system_power.json`, and the
file tree under `endpoints/endpoints_results_v1.0/`.

## Part A. Coverage faded (Fig. 5a, top)

For each round the script counts closed datacenter rows and the rows that carry power, and divides
the second by the first [`cdc_power_by_round`, `cdc_power_share_pct_by_round`]. Power first
appears in v1.0. The share rises to a peak of 15.2% in v2.0 and falls to 2.2% in v5.0 and v5.1;
v6.0 and v6.1 carry none [`cdc_power_share_peak`, `cdc_power_first_last_round`]. Across all
rounds, 610 of 9,086 closed datacenter rows carry power [`cdc_power_total`]. The line in Fig. 5a
is this share, drawn from v1.0 on. The figure therefore shows 12 rounds, v1.0 to v6.1, holding 8,577
rows; v0.7 (509 rows, no power) is not drawn [`cdc_plotted_rounds`]. The caption cites this key, not
the full-corpus 9,086 rows and 13 rounds, and `artifact/figures/fig05_power_coverage/plot.py` prints the same n on the top panel
("n = 8,577 results, 12 rounds") so that every panel carries its n. Both the bars and the line are labeled "count and derived
share": the bars are counts, the share is derived. Each nonzero bar carries its count; the two zero bars (v6.0, v6.1) carry no label, because the empty
slot and the 0% share marker beneath it already show the value. The share line is drawn unclipped so those 0% markers on
the axis floor render whole.

The panel (a) header, "Inference metering faded and stayed on one node", is scoped to Inference.
The same panel also plots the largest metered Training run (the diamond, Part B), which is not a
single node, so the header names Inference to avoid reading as a claim about Training.

The bars count distinct `organization` strings among the power rows of each round, as published
[`cdc_power_orgs_by_round`]. The series from v1.0 is 3, 3, 6, 6, 4, 2, 4, 2, 1, 1, 0, 0. It is
not monotonic, so the paper should say it fell from a peak of 6 (v2.0 and v2.1) to 0
[`cdc_power_orgs_peak`], never that it fell each round. One organization appears as "Dell EMC" in
v1.0 and "Dell" later; the two names never occur in the same round, so per-round counts are not
affected. Organization names are kept in `results.json` for audit only; the paper names none.
Counting closed organizations on any track gives a peak of 9 in v3.0 and 0 in v6.0 and v6.1
[`closed_anytrack_power_orgs_by_round`].

The official exports for the last two rounds agree with the merged file. The v6.0 summary file
(`inference/inference_v6.0_summary_results.json`) has 0 power rows among 520, and the v6.1 csv
(`inference/inference_v6.1.csv`) has 0 among 492, with `design_power_watts` empty in every row
[`v60_official_power_rows`, `v61_official_power_rows`].

## Part B. Inference metering never left one node (Fig. 5a, bottom)

For each round the script takes the largest `total_accelerators` over all closed datacenter rows
(gray line) and over the rows that carry power (blue line) [`scale_by_round`]. `total_accelerators`
is the system total; the Lesson 3 unit checks that it equals nodes times accelerators per node in
every row where all three fields exist. The blue line stops after v5.1 because no later row carries
power. The largest metered system in a round is 8 to 18 accelerators, over every round with power
[`max_metered_acc_range`]. That range is a per-round maximum, not the size of every metered result:
metered rows span 1 to 18 accelerators, with 24, 16, 12, 126, 12, 2, 360, 40 and 18 rows at 1, 2, 3,
4, 5, 6, 8, 16 and 18 accelerators [`cdc_metered_acc_counts`]. Every power row reports one node
[`max_metered_nodes_cdc`]. The Inference harness itself was not single-node: the largest closed
datacenter system spans 4 nodes in v4.1, 18 in v5.0 and v5.1, and 72 in v6.0 and v6.1
[`scale_by_round`, `max_nodes`]. Only metering stayed on one node, and the Endpoints architecture
figure (panel a title "MLPerf Inference with optional power: single-node metering") and the
takeaway are scoped that way. Over all
Inference divisions and tracks, 0 of 10,314 power rows have more than one node
[`multinode_power_rows_any_division`, `max_nodes_power_rows_any_division`]. This key covers MLPerf
Inference only. Training did meter multi-node runs (below), so the section title, the takeaway and the
paragraph that cite this key all say "Inference"; an unscoped "no multi-node result has ever carried
power" is false. Meanwhile the largest closed datacenter system grows to 72
accelerators in v5.0 and 512 in v6.1 [`max_system_acc_v61`].

Training has 35 power rows; 30 records remain after dropping rows identical in round, submitter,
system, benchmark, average power, energy and time, from 4 organizations in v4.0, v4.1, v5.0 and v6.1
[`trn_power_rows`]. The 30 are records, not runs: a run metered at both the AC and the DC boundary is
published under two system names (suffix `-AC-Power` and `-DC-Power`) and counts twice. Removing that
suffix and dropping records identical in round, submitter, system base name, benchmark, time and
accelerator count leaves 19 runs [`trn_power_runs`], which reproduces the audit. An earlier version of
this file called the 30 "unique" runs; that was wrong. The paper quotes neither count. The largest metered Training run uses 512 accelerators on 64 nodes in v4.0
[`trn_max_metered`]; the diamond in Fig. 5a sits at that round's Training release date. On the
system name that marks AC metering, `avg_power_watts / 1000` is 498 kW for the GPT-3 175B benchmark
and 385 kW for the Llama-2-70B LoRA benchmark [`trn_max_metered_kw_ac`, measured]. The same runs
appear again under a DC-metered system name [`trn_metered_systems_in_max_round`]. These values are
measured under the Training power rule, which lets interconnect power be estimated from its maximum
specified power rather than metered (`training/training_policies_power_measurement.adoc`, section
"Measure or Estimate Interconnects"); the figure label says so. The largest Training system in that
same round has 11,616 accelerators [`trn_max_system_in_round_of_max_metered`]. Do not quote a
median of the two benchmarks.

The hollow marker is the largest Endpoints v1.0 system. For each of the 14 entries in
`endpoints_v1.0_system_power.json` the script sums `nodes_provisioned` times the accelerator
`count_per_node` over node sets. The largest is 72 accelerators, in two descriptor files, both with
`power_method == 'component_sum'` [`ep_largest_system`]. Its power is a provisioned (rated) value
built from component ratings, not a meter reading, hence the label "rated, not measured". Endpoints
cohorts carry only a year and month (`2026-11-C0`, `2026-11-C1`), so the marker sits at 2026-11-01
[`ep_cohort_month`]. Its label sits below and left of the marker, between the largest-system
line and the v5.1 largest-metered marker at 8 accelerators, so neither is covered by the label halo.

## Part C. Mostly near-peak load was sampled (Fig. 5b)

**Pairs.** The script keeps closed-division rows that carry power with `power_unit == 'watts'` in the
Server or Offline scenario. A pair is one Server row and one Offline row with the same release,
organization, system name, public id and canonical model. Six rows whose key and scenario repeat
are dropped as ambiguous, which leaves 273 pairs. MLPerf publishes one run twice when it meets both
the 99% and 99.9% accuracy targets, so 22 pairs whose four measured values (Server and Offline
throughput, Server and Offline power) repeat within the same release, organization and system are
kept once. That leaves 251 pairs from 11 organizations and 43 systems, all on the datacenter track,
v1.0 to v5.1 [`so_pairs_counts`].

**Ratios.** For each pair the throughput ratio is Server `result` divided by Offline `result`, and the
power ratio is Server `power_result` divided by Offline `power_result`. `power_result` is the
published average AC wall power over the run. Both inputs are measured; the ratios are derived. Over
the 251 pairs the median throughput ratio is 0.898 (interquartile range 0.842 to 0.954) and the
median power ratio is 0.997 (0.968 to 1.012) [`so_all`].

**Outlier.** One pair, a v3.0 recommendation-model pair, has a throughput ratio of 0.0013 while its
power ratio is 0.957 [`so_outlier`]. No other pair is below 0.36. The script excludes pairs with a
throughput ratio below 0.01 as a likely unit error; whether it is one is an open question for the
authors. The plotted set has 250 pairs, with the same medians, 0.898 and 0.997, and a throughput
interquartile range of 0.843 to 0.954 [`so_plot`]. The shaded band in Fig. 5b is that range.

**What the window shows.** Offline is the throughput-maximizing scenario, so a throughput ratio near
1 means the Server run also ran near saturation. Only 4 of the 250 pairs (1.6%) fall below half of
Offline throughput, and 28 (11.2%) below three quarters [`so_share_thr_below`]. In 96.8% of pairs
the power ratio exceeds the throughput ratio [`so_share_pw_above_thr`]. This must not be written as
"power fell less than throughput": in 110 of the 250 pairs (0.44) the power ratio is at least 1, so
power did not fall at all [`so_pw_not_below_1`]; among the 28 pairs below
three quarters the median power ratio is 0.931 at a median throughput ratio of 0.648
[`so_low_load_pw_median`]. The data therefore show that Server and Offline sampled a narrow,
near-peak window. They do not show that power is flat with load, because part load was almost never
measured.

**Era colors.** Pairs from rounds released before 2024 (210 pairs, 9 organizations) are gray; pairs
from 2024 on (40 pairs, 6 organizations) are vermilion. Medians are 0.903 and 0.996 before 2024 and
0.882 and 1.003 from 2024 on [`so_era_2021to2023`, `so_era_2024on`]. Dropping the 1 pair whose
model name contains "interactive" changes no median by more than 0.001
[`so_sens_no_interactive_models`].

**Reference lines.** The dashed line y = 1 is where Server power equals Offline power. The dotted line
y = x is where power falls in proportion to throughput. Both are reference geometry, not data.

**Fit (modeled, not drawn).** The figure draws no fit. For reference only, the Theil-Sen slope of
power ratio on throughput ratio over pairs with throughput ratio at least 0.3 is 0.159 (95% interval
0.089 to 0.235, OLS 0.27, n = 250); before 2024 it is 0.194, and from 2024 on it is -0.017 (-0.164 to
0.134, n = 40) [`so_slope_power_on_throughput`, modeled]. The narrow range of throughput ratios
makes these slopes weakly identified.

## Part D. MaxQ and MaxP were never metered together

Within closed datacenter Offline and Server rows, a MaxQ row is one whose `system_name` contains
"MaxQ" and that carries power. A match key is (release, organization, accelerator string, total
accelerators, model, scenario). The script computes two readings. In the per-key reading
[`maxq_pairs`], each key keeps its best metered MaxQ result and is matched to the best non-MaxQ
result of that key: 363 pairs, 309 after dedup. In the per-row reading [`maxq_pairs_per_row`], every
metered MaxQ row is matched to the best non-MaxQ result of its key, with missing accelerator or model
strings kept as their own value: 379 pairs, 321 after dedup, which reproduces the audit's
independent recompute. An earlier version of this file described the per-row method but quoted the
per-key counts (363 / 309); the audit flagged that mismatch. Both readings give 0 metered non-MaxQ
sides, a median of 0.833 and 4 organizations, and the paper quotes no MaxQ pair count. A second check on the
hardware key alone (release, organization, accelerator, total accelerators) finds 28 keys with a
metered MaxQ row, 26 with a metered non-MaxQ row, and 0 with both [`maxq_hw_keys_metered_both`].
After dropping pairs that repeat their measured values, MaxQ delivers a median 0.833 of the best
non-MaxQ throughput (n = 309 per key, 321 per row, 4 organizations) [`maxq_pairs`,
`maxq_pairs_per_row`, derived]. Non-MaxQ rows are the
default, throughput-tuned configurations, so the paper calls them "default (non-MaxQ)", never
"untuned". The record shows the throughput given up (the 0.833) but not the power saved, because the
default side is never metered. Running near saturation (Part C) explains why part load is rarely
sampled; it does not explain why MaxQ and default were never metered together, so the paper states the
two as separate facts and never joins them with "so". The claim that one system is never metered at two settings holds
only for MaxQ versus default: Part C pairs 250 systems each metered in both Server and Offline, with
throughput ratios as low as 0.362 [`so_min_thr_plot`].

## Part E. What Endpoints records instead

Endpoints v1.0 has 14 curves (distinct submission package and system) with 137 points; a curve has 7
to 16 load points, and its highest concurrency is 24 to 1,325 times its lowest [`ep_curves`]. The 14
power descriptors cover 8 distinct systems; 8 use `component_sum`, 6 use `node_scaling`, and none is
measured [`ep_power_descriptors`]. The only power-related column in the public point table is
`power_method` [`ep_point_power_columns`], every curve carries one method across all its points, and
of the 15 files under `endpoints_results_v1.0/` whose name contains "power", 14 sit at the system
level under `results/<system>/` and none inside a point directory (the fifteenth is a copy under
`src/`) [`ep_power_files`]. One rated number therefore serves every point on a curve, so it cannot
move with load.

## Not used here

The 1 Hz trace floors are pre-run samples, not a defined idle state, and this unit does not use
them. No organization, vendor or accelerator name enters the figure.

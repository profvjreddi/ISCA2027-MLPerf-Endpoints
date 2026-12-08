# Lesson 3 method: MLPerf Inference measured one server while serving moved to racks

`analysis.py` reads only `data/raw` and writes every number below to `results.json` (key names in
brackets). `artifact/figures/fig04_system_scale/plot.py` reads only `results.json` and draws Fig. 4
(`artifact/figures/fig04_system_scale/fig4_system_scale.{pdf,png}`). The manifest block in `results.json` records the script
hash, command, library versions, run time, and the SHA-256 of both inputs. Nothing is sampled, so
there are no seeds. Every quantity here is a count or an order statistic of fields that submitters
declared in their results; the only throughput-derived values are in Part D.

## Inputs and filters

Inference numbers come from `inference/mlperf_inference_all_14_rounds_public.csv.gz`. The script
keeps rows with `division == 'closed'` and `track == 'datacenter'` exactly, which excludes the 12
v5.0 rows tagged `datacenter,edge` and leaves 13 rounds, v0.7 to v6.1 [`cdc_rows_by_round`]. Rows
flagged `inferred` (results the submitter derived from another scenario, present only in v6.0 and
v6.1 [`inferred_rows_by_round`]) are kept in the primary series and removed in the sensitivity
series (every key prefixed `noinf_`).

Training numbers come from `training/mlperf_training_all_versions.csv`, restricted to
`source == 'mlcommons_tableau_master_2026_11'` and closed division, which gives 2,715 rows over 15
rounds, v0.5 to v6.1 [`trn_closed_rows`]. (The 2,747 figure in the plan memo counts that source
before the closed filter.)

## Part A. How large an Inference system was

**What a system's size is.** `total_accelerators` is the system total. Wherever `nodes`,
`accelerators_per_node` and `total_accelerators` are all present (8,674 rows), the total equals
nodes times accelerators per node in every row [`inf_total_eq_nodes_x_apn_share`]. Rows whose
total is 0 or missing also have an empty accelerator field; they are host-CPU-only systems
[`cpu_only_rows_by_round`].

**Single-node rounds.** For v0.7 through v4.0 the script counts rows and rows with `nodes == 1`.
All 5,948 rows in those eight rounds report one node, none is missing the field, and none reports
more [`early_rows_v07_v40`, `early_rows_single_node`, `early_rows_nodes_missing`,
`early_rows_multi_node`]. The first round with a multi-node row is v4.1 [`first_multinode_round`].

**Multi-node share by round** [`multinode_rows_by_round`] is rows with `nodes > 1` divided by all
closed datacenter rows of the round, CPU-only rows included (for example 109 of 457 in v6.1). This
share is not a measure of scale; Part B explains why.

**Rows by size bin** [`row_bins_by_round`]. Fig. 4a draws the system-based shares (`system_bins_by_round`), not these row shares. Among rows with at least one
accelerator, the script counts rows with total accelerators at most 8, 9 to 72, and above 72, and
divides each count by the number of such rows in the round. The bins use the accelerator total,
never the `nodes` field. The edges are the eight-accelerator server and the 72-accelerator rack.
The three shares of a round sum to 100%. The denominator is rows with at least one accelerator (v0.7: 468 of the 509
closed datacenter rows), so prose must describe a row share as a share "of v0.7 rows with an
accelerator" or "of the plotted rows", never of all rows [`row_bins_by_round`, `cdc_rows_by_round`].

The 9-to-72 band in the early rounds is not multi-node. All 480 rows above eight accelerators in
v0.7 to v4.0 are single-node servers, with at most 24 accelerators in one node
[`early_gt8_rows`, `early_gt8_rows_single_node`, `early_gt8_max_accelerators_per_node`]. The 24 is
the maximum over v0.7 to v4.0 (reached in v2.1); the per-round maximum is in
`early_gt8_max_total_by_round` (v0.7: 21, matching `systems_by_round` v0.7 max), with row counts in
`early_gt8_rows_by_round`. Prose about one round must cite that round's maximum. They are
servers populated with many accelerator cards; the raw accelerator strings are kept in
`early_gt8_accelerator_strings` for audit only. This is why v0.7 shows a larger 9-to-72 share than
any later round.

**Median and largest system (Fig. 4b dumbbells)** [`systems_by_round`, `median_system_values`,
`max_system_values`]. A system is one distinct (release, organization, system_name); its size is
the largest `total_accelerators` among its rows. CPU-only systems are dropped before taking the
median, because a 0 is an absent accelerator, not a small system. The median over v0.7 to v6.1 is
7, 4, 8, 8, 8, 8, 8, 8, 5, 8, 8, 8, 8, so it never exceeds 8 [`median_system_range_v07_v61`]. The
largest system is at most 24 accelerators through v4.0 [`max_system_early_v07_v40`], reaches 72 in
v5.0 and v5.1, 288 in v6.0 and 512 in v6.1. The 512-accelerator v6.1 system is 64 nodes of 8
accelerators and is not a tray-based rack product, so it is a cluster of eight-accelerator servers
linked over the network [`max_system_last_round_nodes`, `max_system_last_round_apn`,
`max_system_last_round_is_tray`].

**Who builds the tail** [`systems_by_round`, `rows_gt8_org_concentration`]. Organization names
are normalized (lowercase, alphanumerics only, one corporate suffix removed; the same rule as the
corpus unit). For each round the script counts system entries above 8 accelerators and the
organizations that submitted them, plus two organization denominators:
`orgs_with_accel_systems` (organizations with at least one row with one or more accelerators,
the denominator used for the tail) and `orgs_all_rows` (every organization with a closed
datacenter row, CPU-only included). In v6.1 these are 28 and 29. In v0.7, 12 system entries above
eight came from 6 of the 12 organizations with an accelerator system. Through v5.1 the entries
above eight come from at most 6 organizations per round (v6.0: 8 of 23). In v6.1, 22 entries
above eight came from 13 of the 28 organizations with an accelerator system.

**Entries are names, not machines.** A system entry is a distinct (release, organization,
system_name). Above 72 accelerators in v6.1 there are 4 entries from 3 organizations, but two of
them are the same 64-node, 8-per-node cluster submitted under two system_names that differ only
by model and serving software. Counting hardware configurations, distinct (organization,
accelerator string, nodes, total_accelerators), gives 3 configurations from 3 organizations
[`hw_configs_gt72`, `hw_orgs_gt72`; raw entries in `gt72_system_entries_detail`, audit only]. In
v6.0 the effect runs the other way: 2 entries but 3 configurations, because one organization
submitted an 11-node and a 12-node cluster under one name. Prose must say "configurations" with
the hardware count or "system entries" with the entry count, never "systems" for either.

**Key sensitivity** [`systems_by_round_total_in_key`, `system_key_sensitivity_changes`]. Because
the system size is the maximum over a name's rows, the key merges same-named entries of different
sizes. The clearest case is one organization's rack product, entered under one system_name at 72
and at 288 accelerators in v6.0 and v6.1. Adding `total_accelerators` to the key changes: the
v0.7 median from 7 to 8, the v4.1 median from 5 to 4, v6.0 entries above 72 from 2 to 3 and above
8 from 10 to 12, and v6.1 entries above 8 from 22 to 23 (plus the per-round entry count in v0.7,
v2.0, v4.1, v6.0 and v6.1). The largest system never changes. The claim that the median stays at
or below 8 holds under both keys.

**Fig. 4 n** [`fig4_n_ranges`, `fig4_trn_n_range`]. Both panels use 38 to 86 distinct system
entries per round, and each row is labeled with its n (`system_bins_by_round.<r>.n`). Behind them are
424 to 940 Inference rows with at least one accelerator per round (CPU-only rows excluded).
The bracket over v0.7 to v4.0 counts the plotted rows: all 5,605 rows with at least one
accelerator report one node [`early_rows_with_accel_v07_v40`, `early_rows_with_accel_single_node`];
the 5,948 in `early_rows_v07_v40` adds the CPU-only rows, which are also single-node, and the caption
must say which count it uses. `fig4_trn_n_range` (60 to 258 Training rows per round where the
system-total field is present) is not drawn in Fig. 4. The bins count total accelerators, not nodes, so the
9-to-72 segments in v0.7 to v4.0 are single servers with many cards and do not contradict the
"all single-node" bracket.

**Fig. 4a rendering.** Rows are rounds, and the round and n labels sit in a gutter left of
panel (a) that both panels share. Panel (a) draws only the share above eight accelerators: the >72
segment in vermilion and the 9-to-72 segment in gray, which differ in grayscale; the at-most-8
share is printed as its range over rounds. `artifact/figures/fig04_system_scale/plot.py` asserts
that no panel (a) label box touches a bar, that no panel (b) label touches a dumbbell, and that the
panel (a) legend sits above the axes.

## Part B. What a multi-node row is

On tray-based rack products the `nodes` field counts compute trays, not servers. Every multi-node
row whose accelerator or system name contains GB200, GB300 or VR200 reports 4 accelerators per
node (146 rows) [`tray_rows_apn_values`], so a full 72-accelerator rack appears as 18 nodes: every
one of the 109 multi-node tray rows with exactly 72 accelerators reports `nodes == 18`
[`tray_full_rack_nodes_values`, {18: 109}]. The
script splits each round's multi-node rows into four classes [`multinode_decomposition`]:
tray product with exactly 72 accelerators (one full rack); tray product with fewer than 72
(a partial rack, still inside one coherent domain); tray product with more than 72 (several racks);
and every other multi-node row (servers linked by NICs). In v6.1, 60 of the 109 multi-node rows
are full 72-accelerator racks, 19 are partial racks (14 of them are 8 accelerators on two trays),
4 span several racks, and 26 are other multi-node systems. The token list GB200|GB300|VR200 is the
only hand-written classification input, and its names stay out of the paper.

## Part C. Training ran large from its first round that records size

**The per-era field.** Before v4.0 Training has no `nodes` or `accelerator_count`
values [`trn_pre_v40_nodes_present`], and `accelerators_per_node` holds the system total. Two
checks support this. Among pre-v4.0 rows whose system name carries a node-count token `_n<k>`
(218 rows), the field exceeds the token in all 218 and equals 8 times the token in 205
[`trn_pre_v40_named_node_rows_apn_gt_node_token`, `trn_pre_v40_named_node_rows_apn_eq_8x_token`].
From v4.0, `accelerator_count` equals nodes times accelerators per node in every row
[`trn_v40plus_acc_eq_nodes_x_apn_share`]. The script therefore takes the system total from
`accelerators_per_node` for v0.6 to v3.1 and from `accelerator_count` from v4.0 on.

**The Training share** is [`trn_systems_by_round`]: distinct (round, submitter, system name) Training systems
with a positive system total (CPU-only excluded), each sized by its largest total, above 8 divided by all such systems.
Fig. 4 does not draw it. [`trn_by_round`] keeps the older row-based share as a sensitivity. v0.5 has no
accelerator fields and has no share. v0.6 has the field on 60 of 62 rows, and 90% of those are
above eight accelerators. The share counts accelerators and must not be called
multi-node, and a share above eight alone does not show cluster scale (early Inference rows above
eight are single servers of up to 24). Prose that says Training measured large systems from its
first round that records system size (v0.6; v0.5 has `rows_with_total` = 0) cites scale directly: the v0.6 median Training row (over the 60 rows with a system total) is 96 accelerators [`trn_by_round`
v0.6 median].

**Largest Training system** [`trn_by_round` max, `trn_max_pre_v40`]: 1,536 in v0.6 and 10,752 in
v3.1, the largest before v4.0.

**Training nodes > 1** [`trn_nodes_gt1_by_round_v40plus`]: share of Training closed rows with
`nodes > 1`, from v4.0 (the first round with the field), 33.7% in v4.0 and 71.7% in v6.1 over
1,226 rows in v4.0 to v6.1.

## Part D. Supporting aside: retention across nodes for the large MoE

This is a caveated aside, not a headline. The script keeps closed datacenter rows of
`deepseek-r1` (accuracy suffix stripped) in the offline and server scenarios, with a single
accelerator type (strings containing `+`, ` and ` or `(x` are dropped). Per-accelerator
throughput is `result / total_accelerators` (measured result, derived division). For every
multi-node row above eight accelerators, retention is its per-accelerator throughput divided by the
best per-accelerator throughput among rows with at most 8 accelerators in the same release,
scenario and accelerator string [`moe_retention`]. Rows are "rack" when they are a tray product
with at most 72 accelerators and "nic" otherwise (16-accelerator two-server systems and the
288-accelerator four-rack system).

Server scenario: median 0.649 over 4 NIC cells versus 0.973 over 7 rack cells. "Systems" here
has two counts [`moe_retention` `systems_org_name`, `systems_release_org_name`]. Counting distinct
(organization, system_name) across rounds, so a same-named system in two rounds counts once, the
NIC cells come from 3 systems and the rack cells from 5; under the unit-wide key (release,
organization, system_name) they are 4 and 7. The plan memo's 3 uses the first key; prose that
cites a system count must name which. The per-size breakdown [`moe_retention` `size_cells`, `size_systems_org_name`, `size_systems_release_org_name`, `size_releases`] shows how much of the NIC
result rests on one machine: of the 4 NIC Server cells, 2 are 16-accelerator systems (v6.1) and 2 are
288-accelerator cells, which are 1 system under the (organization, system_name) key, entered in v6.0
and v6.1, and 2 entries under the unit-wide key. Prose must not call it "a single" system without
saying it supplies two cells. Caveats that must travel with the sentence: every NIC baseline comes from a different
submitter, and only 2 NIC cells have a same-submitter baseline (median 0.753); 5 of the 7 rack
server cells also use another submitter's baseline; and on tray products the 8-accelerator
baseline is itself two trays.

Offline scenario, same construction: median 0.945 over 4 NIC cells versus 0.962 over 7 rack cells
[`moe_retention` `nic_offline`, `rack_offline`]. The NIC-versus-rack gap appears only in the Server
scenario, and prose that reports the Server medians must report the Offline medians beside them.
The baseline is always drawn from the same release; prose must say "in the same round".

## Part E. Sensitivity without inferred rows

Dropping the inferred rows changes only v6.0 and v6.1. The multi-node share becomes 52 of 389 in
v6.0 and 73 of 353 in v6.1 [`noinf_multinode_rows_by_round`]. The v6.1 full-rack count falls from
60 to 32, because many inferred rows are rack systems [`noinf_multinode_decomposition`]. Median
and largest system size do not change in any round [`noinf_systems_by_round`,
`noinf_median_max_changed_rounds` = []]. The bar shares move by a few points in v6.0 and v6.1
[`noinf_row_bins_by_round`]; the largest move over all rounds and bins is 4.58 points, in the v6.1
9-to-72 bin [`noinf_max_bar_share_move_pts`], printed as 4.6. That figure is for row shares; the plotted bars are system
shares, which move at most 2.51 points (v6.1, 9-to-72 bin), comparing `system_bins_by_round` with
`noinf_system_bins_by_round`.

## What is not computed here

The Endpoints counts in the plan memo (points on more than one tray, disaggregation, one rack
domain) belong to the Endpoints unit and are not recomputed in this unit; the section only
points forward to them.

# Method: submitter spread on identical hardware

Script: `analysis.py`, run with `/usr/local/bin/python3 analysis.py` from this folder. It reads one raw file, `data/raw/inference/mlperf_inference_all_14_rounds_public.csv.gz`, and writes `results.json` (a manifest with the input SHA-256, the script SHA-256, library versions, run time, bootstrap seed and repetitions, plus every number below with its kind, N, filter and formula). It also writes `groups_internal.csv`, an internal working file that lists each group with accelerator and organization names. That file is for checking only. `results.json` holds no vendor, chip or submitter name. The folder is not a git repository, so the script hash identifies the code. Every number in this file is computed by the script; the values quoted here come from the run recorded in `results.json` and change if the script or input changes.

## Question

When different organizations submit the same accelerator type in the same count per node, on one node, for the same benchmark, scenario and round of Closed datacenter Inference, how far apart are their results? The answer measures how much a submitter's system choices and tuning add beyond the nominal hardware. It does not isolate tuning: host, memory, cooling, power limits, firmware and software version also differ between submitters (see Caveats).

## Universe and filters

Rows are kept in this order; `filter_steps` records the count after each step.

1. `division == "closed"` and `track == "datacenter"`: 9,086 rows. The 12 v5.0 rows tagged "datacenter,edge" are left out, as in the corpus and lesson1 units.
2. Deduplicate on the corpus result key (release, track, public_id, system_name, model_raw, scenario, accuracy). No Closed datacenter row repeats, so 9,086 remain.
3. `nodes == 1`: 8,853.
4. An accelerator string and a positive integer `accelerators_per_node` present: 8,264. This drops CPU-only systems, which have no accelerator.
5. `result > 0`: 8,264 (no row drops).
6. `inferred == False`: 8,147. Inferred rows are derived by the submitter from another scenario, so they are not separate measurements. A sensitivity keeps them.

## Definitions

**Organization.** `organization` normalized with the corpus rule `norm_org` (lowercase, letters and digits only, one corporate suffix stripped). Joint-partner strings (the 11 in the corpus `JOINT` list) count as their own organizations. Renamed organizations are not merged.

**Benchmark.** `canonical_model` with spelling aliases folded (`-99.0` to `-99`, `3d-u-net` to `3d-unet`, `resnet` to `resnet50`, the v6.0 long names of the vision-language and text-to-video models to their v6.1 short names). Accuracy targets (99 and 99.9) and the interactive LLM variant stay separate benchmarks because their rules differ.

**Hardware.** The accelerator string normalized at level 1 (`norm_l1` from the corpus unit: lowercase, trademark marks removed, letters and digits only) plus the integer `accelerators_per_node`. Level 1 keeps form factor, memory size and partition (MIG) labels, so two SKUs of one chip stay apart. A sensitivity uses the corpus level-2 normalization (`acc_l2`), which merges SKUs and is therefore an upper-bound grouping, not identical hardware.

**Group.** (release, benchmark, scenario, unit, hardware). The 3,784 groups in the universe split by number of organizations as `groups_by_n_orgs`.

**Organization value.** When one organization has several rows in a group (different systems, a power run, a preview system), the script keeps its best row: highest throughput, or lowest latency for the `latency_s` unit (single-stream, 2 groups). The spread is therefore between each organization's best effort.

**Spread.** For a group with k >= 2 organizations: ratio = max/min of the organization values, and coefficient of variation (CV) = sample standard deviation (ddof = 1) divided by the mean. For k >= 3, `max_over_median` (best value over the median value, inverted for latency) checks whether the spread comes from one low outlier. Quantiles use numpy linear interpolation. `share_ratio_gt_*` is the fraction of groups whose ratio exceeds 1.10, 1.25, 1.50 or 2.00.

**Uncertainty.** Groups are not independent: one system appears in many benchmarks and scenarios, and the 99 and 99.9 targets often repeat the same run. The interval on each median is a cluster bootstrap: resample (release, accelerator, count) clusters with replacement (4,000 repetitions, fixed seed) and take the 2.5 and 97.5 percentiles of the median. 112 clusters hold the 1,281 groups with k >= 2.

## Main results (from `results.json`)

- Groups with >= 2 organizations: 1,281 (`groups_k_ge2`); with >= 3: 597 (`groups_k_ge3`). They span 112 hardware clusters, 36 accelerator strings and 47 organizations, and hold 5,147 rows.
- Median ratio, k >= 2: 1.041 (95% cluster interval 1.033 to 1.048); quartiles 1.016 and 1.098; 90th percentile 1.257. Median CV 0.021 (0.018 to 0.025). 24.4% of groups exceed 1.10, 10.4% exceed 1.25, 4.3% exceed 1.50 and 1.7% exceed 2.00 (`spread_all`).
- k >= 3: median ratio 1.055 (1.048 to 1.070, 53 clusters); best over median 1.023 (`spread_k_ge3`, `spread_k_ge3_max_over_median`). The spread mostly reflects one or two lagging organizations, not a single leader far ahead.
- By scenario (`spread_by_scenario`): Offline 706 groups, median ratio 1.028; Server 562 groups, 1.065; Interactive 11 groups, 1.180; single-stream 2 groups. Server spreads about twice as wide as Offline in median excess over 1. Interactive and single-stream rest on too few groups to support a claim.
- By round (`spread_by_round`): medians range from 1.018 (v0.7) to 1.093 (v1.1) with no monotone trend.
- tokens/s (LLM-style) groups: 269, median 1.042; other units: 1,012, median 1.040 (`spread_by_unit_family`).

- Server against Offline (`server_over_offline_excess`): Server's median excess over 1 is 2.31 times Offline's (95% cluster interval 1.93 to 2.82). Restricted to two-organization groups it is 2.26 (1.65 to 2.91, 300 Server and 381 Offline groups), so the gap does not come from a difference in organizations per group.

## Kinds and constructed inputs

Every entry in `results.json` has kind `derived` (computed by this script from the raw file). No entry is hand-typed. Entries that depend on the accelerator-to-vendor regex map (`VENDOR_RX`) or on the joint-partner list (`JOINT_RAW`) carry a `rests_on_constructed_inputs` field naming those inputs.

## Within-organization baseline (`within_org_spread`)

When one organization has two or more rows in one group, its own rows spread by a median 1.033 (1,418 cases, 75th percentile 1.162). Those rows include power-measured runs, which often run under power limits. With power-measured rows removed, the same-organization spread is a median 1.015 (1,090 cases, quartiles 1.004 and 1.055). Between organizations the median is 1.041 (`spread_all`). Changing submitter therefore adds spread beyond what one submitter's own repeat systems show: about 4% median excess against about 1.5%. The two are not perfect controls for each other (an organization's second row is often a different system or a different software release), so this supports "submitter choices add spread", not a precise size for it.

## Ties and possible republication (`ties_and_possible_republication`)

22 groups have a ratio of exactly 1 and 60 have a ratio below 1.001. That pattern is consistent with one result published under more than one organization (a partner republishing a vendor's or another partner's run). 32 groups have two or more organizations tied for the best value. In 13 groups a joint-partner string sits next to one of its own partners, so one company is counted twice. Sensitivities: dropping the 60 groups below 1.001 gives median 1.044 (1,221 groups, `sens_drop_ratio_below_1001`); removing the joint string's row in those 13 groups gives median 1.041 (`sens_drop_joint_when_partner_present`). The headline spread does not depend on them.

## Vendor's own submission

The accelerator vendor is taken from the accelerator string by a regular-expression map (`VENDOR_RX` in `analysis.py`, constructed). All rows map to a vendor. The vendor "submitted" in a group when a normalized organization equals the vendor's normalized name. 640 of the 1,281 groups contain the vendor's own submission (`vendor_present_groups`), across 4 vendors (591, 32, 10 and 7 groups).

Tie rule. Organizations whose value equals the group best within a relative tolerance of 1e-9 share the lead. The vendor is among tied leaders in 19 groups, so lead counts are reported three ways: untied leads only, ties counted as leads, and fractional credit (1 divided by the number tied), which has the same expectation as an untied lead under random order. Ranks are competition ranks (1 plus the number of organizations strictly better), so tied organizations share the better rank.

- Group level (`vendor_leads`): the vendor leads alone in 164 groups, leads or ties in 183, and has fractional credit 173.3, against 208.3 expected if the k organizations were ordered at random (sum of 1/k). The lower-tail Poisson-binomial probability, P(X <= observed), is 0.014 for 183 and 4.4e-5 for 164. These p-values treat the 640 groups as independent, which they are not.
- Rank histogram (competition ranks): 183 first, 209 second, 128 third, then 65, 31, 10, 6, 4, 2, 2.
- The vendor is close to the leader: within 1% in 278 groups, within 3% in 410, within 5% in 475, more than 10% behind in 87 (`vendor_proximity_to_leader`). When it does not lead or tie, the leader is a median 3.0% ahead.
- k >= 3 (`vendor_leads_k_ge3`): 70 untied, 76 with ties, 72.8 fractional, against 110.8 expected (445 groups).
- One vote per hardware cluster (`vendor_leads_cluster_vote`): each (release, accelerator, count) cluster compares the vendor's lead credit with that cluster's own expectation (sum of 1/k over its vendor-present groups). With ties as leads the vendor is above expectation in 22 clusters and below in 27 (3 equal), two-sided sign test p = 0.57. With fractional credit it is 21 above and 30 below (p = 0.26). For the largest vendor alone it is 16 above and 26 below with ties as leads (p = 0.16), and 15 above and 29 below with fractional credit (p = 0.049). The largest-vendor result moves across the 0.05 line with the tie rule and is one of four cluster tests, so it does not establish a deficit.
- The pooled count is dominated by one vendor (591 of 640 groups; 153 leads with ties, 143.3 fractional, against 192.9 expected). The other 3 vendors combined lead in 30 of 49 groups against 15.4 expected, but those 49 groups sit in only 8 clusters (6 above expectation, 1 below, sign test p = 0.125) (`vendor_leads_split_largest_vs_rest`). The other-vendor side is too small to support a claim.
- Counting a joint string that contains the vendor's name as the vendor changes nothing (`sens_vendor_leads_joint_counts_as_vendor`).
- Removing the vendor's own rows leaves 1,086 groups with median ratio 1.041 (`spread_excluding_vendor_org`): spread among system builders alone is the same.

Supported claim: at the group level the vendor leads less often than random order would give, but with one vote per hardware cluster this cannot be distinguished from chance. The paper should say no more than that, and should say that the vendor's own result is usually within a few percent of the best.

## Host CPU control

`host_cpu` is present for every row; it is normalized with the corpus `cpu_l2` rule (marks, parentheticals, clock and core-count phrases removed), and `host_processors_per_node` is added to the key.

- CPU-matched groups (key adds host CPU and processors per node): 527 groups with >= 2 organizations (140 with >= 3), median ratio 1.024 (`spread_cpu_matched`). This number is descriptive only. A CPU-matched group is a subset of a main group's organizations, and max/min over a subset can never exceed max/min over the full set, so it cannot be compared with the main median. The earlier paired comparison and the statement that matching the host CPU halves the excess were artifacts of this and have been removed.
- Size-controlled test (`cpu_matched_subset_null`): each CPU-matched organization subset, evaluated on the main group's organization-best values, is compared with the mean ratio of all same-size organization subsets of the same main group. Using every CPU-matched subgroup (527 subsets in 461 main groups), the matched subsets have median ratio 1.024 against 1.028 for random same-size subsets; among proper subsets, 170 are below their null and 194 above (sign test p = 0.23). Neither variant shows that sharing a host CPU reduces spread beyond the drop in organization count.
- Two-organization groups only (`spread_by_cpu_homogeneity`): when the two organization-best rows report one host CPU the median ratio is 1.013 (139 groups); with different CPUs it is 1.030 (545 groups). This holds k fixed, but some one-CPU pairs may be one system published under two organizations (see the ratio-exactly-1 count above), so it is weak evidence at most. The all-k split (161 one-CPU groups at 1.016, 1,120 mixed at 1.045) is confounded by k.
- `cpu_matched_vs_main_k2_only`: CPU-matched two-organization groups 1.021 (387) against main two-organization groups 1.026 (684), again with the subset caveat.

The data do not show a host-CPU effect on spread. The CPU string stands for the whole host platform here; matched systems can still differ in memory, PCIe topology, cooling and power limits.

Software: groups where all organization-best rows share the same software tokens after `sw_l2` (version numbers removed): 1,073, median 1.042; different tokens: 208, median 1.039 (`spread_by_software_homogeneity`). The coarse software field does not separate the spread; version-level differences are invisible to this test.

## Sensitivities (all in `results.json`)

Vendor leads are shown as fractional credit, with the ties-as-lead count in parentheses.

| Key | Change | Groups | Median ratio | Vendor leads / groups (expected) |
|---|---|---|---|---|
| `sens_include_inferred` | inferred rows kept | 1,300 | 1.041 | 176.3 (186) / 648 (210.0) |
| `sens_exclude_power_rows` | has_power rows removed | 1,266 | 1.041 | 163.3 (173) / 629 (204.4) |
| `sens_available_only` | preview and rdi removed | 1,205 | 1.041 | 173.2 (183) / 624 (204.8) |
| `sens_drop_joint_orgs` | joint strings removed | 1,277 | 1.041 | 173.3 (183) / 640 (208.9) |
| `sens_one_accuracy_target` | 99.9 dropped when 99 exists | 931 | 1.042 | 115.8 (122) / 450 (144.7) |
| `sens_accelerator_level2` | SKUs merged (not identical hardware) | 1,113 | 1.071 | 151.3 (158) / 528 (147.0) |
| `sens_any_node_count` | any node count, nodes in key | 1,305 | 1.041 | 176.3 (186) / 660 (216.8) |
| `sens_drop_ratio_below_1001` | groups with ratio < 1.001 removed | 1,221 | 1.044 | not computed |
| `sens_drop_joint_when_partner_present` | joint string removed next to its partner | 1,281 | 1.041 | not computed |

The median spread is stable under every change that keeps hardware identical. Merging SKUs widens the spread (median 1.071, 90th percentile 1.608) and removes the group-level vendor deficit, which shows that level-1 matching matters. The vendor columns are group-level counts and inherit the dependence caveat above.

## Caveats

- Identical accelerator string and count is not identical hardware. The accelerator string does not record configurable power limits or cooling (one accelerator string in the data carries an explicit power cap in its name; most do not), host memory, interconnect or firmware. The spread is an upper bound on what tuning and software add.
- The largest ratios (up to 14.3) are few (1.7% of groups above 2) and concentrate in early Server results for one recommender benchmark and in a few two-organization groups; they were not removed. The median and quartiles are not sensitive to them. They are listed in `groups_internal.csv` for inspection.
- Groups are clustered: the same systems appear across benchmarks, scenarios and accuracy targets. The cluster bootstrap addresses this for the medians and the Server/Offline ratio; for the vendor question the cluster vote is the test to trust, and the group-level p-values are indicative only.
- Organization names are normalized spellings, not companies. A vendor that submits under a joint name, a subsidiary or a former name is not counted as the vendor. Some results appear to be republished under a second organization (see Ties and possible republication).
- Organizations self-select into groups. The spread is among submitters who chose to publish; a submitter whose result was poor could choose not to submit.
- It rejected the earlier host-CPU and vendor interpretations; this version replaces them as described above. The fix round itself was made by the author of the analysis and has not been rerun independently.

# Lesson 2 method: bytes, not peak compute, moved LLM serving results

> Since the 2026-12-09 author meeting the paper has no Lesson 2 of this name. The bandwidth comparison and the
> precision shares print in Section II-A beside Fig. 3, and the free-text precision count in the new Lesson 2
> (From Stateless Servers to Stateful Racks). The unit keeps its name so its keys and paths stay stable.

`analysis.py` reads only `data/raw` and writes every number below to `results.json` (key names in
brackets). `artifact/figures/fig03_bytes_per_token/plot.py` reads only `results.json` and draws Fig. 3. The manifest block in
`results.json` records the script hash, command, library versions, run time, and the SHA-256 of
every input. No sampling is involved, so there are no seeds.

## Part A. Two accelerators that differ only in memory

**Rated specifications.** The spec file `hardware_specs/epoch_nvidia_sxm_specs.csv` gives rated
dense FP16/BF16 tensor throughput, rated TDP and HBM bandwidth for the two parts. The script
divides the higher-bandwidth part's value by the lower-bandwidth part's value for each column
[`rated_flops_ratio`, `rated_tdp_ratio`, `rated_bw_ratio`]. The compute ratio rounds to 1.00, the
TDP ratio is exactly 1, and the bandwidth ratio is 1.43. HBM capacity is not a column in that
file, so the script parses it from the accelerator strings in the results file (80 GB and
141 GB) [`capacity_gb_lo`, `capacity_gb_hi`, `capacity_ratio`]. All four are rated values from
datasheets, not measurements. In the paper the parts are called the 80 GB part and the 141 GB part.

**Rows compared.** From `inference/mlperf_inference_all_14_rounds_public.csv.gz` the script keeps
rows with division `closed`, track exactly `datacenter`, `nodes == 1`, a positive
`total_accelerators`, a non-empty `result`, a scenario of offline, server or interactive, and an
accelerator string exactly equal to one of the two parts [`pair_rows_in_filter`, over every
release from v2.1 to v6.1, by release in `pair_rows_by_release`]. Only some of those rows sit in a
compared cell: the rows of either part whose cell holds both parts are counted in
[`pair_rows_in_compared_cells`, with the number of such cells as its `n`], and the rows in the
releases that hold any compared cell (v4.0 to v5.1) in [`pair_rows_in_compared_releases`]. The
Fig. 3a caption quotes `pair_rows_in_compared_cells`. It strips the
accuracy-target suffix (`-99`, `-99.0`, `-99.9`) from the model name, so a model's two accuracy
variants share one cell, and maps two spelling aliases (`3d-u-net`, `resnet50`). The per-accelerator
throughput of a row is `result / total_accelerators`. Throughput is measured by the submitter's
run; the per-accelerator division and every ratio below are derived.

**Cells and ratios.** A cell is one (round, model, scenario, unit) combination in which both
parts appear. Grouping by unit matters in exactly one place: in v4.0 the 70B dense server
scenario mixes tokens/s rows with queries/s rows that only the 80 GB part reports
[`cells_with_mixed_units`], and grouping keeps the ratio inside one unit.

- *Best vs. best* [`bvb_*`, `points_bvb`]: the highest per-accelerator throughput of the 141 GB part
  in the cell divided by the highest of the 80 GB part, across all submitters.
- *Same submitter* [`ss_*`, `points_ss`]: the same quotient computed only within one organization
  that submitted both parts in the cell. Organization names are normalized (lowercase,
  alphanumerics only, one corporate suffix removed). This removes most of the software difference
  between submitters, which the best-vs-best ratio carries.

**Workload classes.** Large LLMs are the 70B dense model (with its interactive variant), the 405B
dense model and the 8x7B mixture-of-experts model. Small LLMs are GPT-J and the 8B dense model.
Everything else is non-LLM (image classification, object detection, BERT, DLRM, 3D U-Net, SDXL).
The class map is written by hand from model names. No larger LLM appears in a cell, because no
round has both parts on such a model under these filters [`bvb_other_llm` n = 0]. For each class
the script reports the number of cells, their median, minimum and maximum, the number of distinct
(round, model) pairs [`n_release_model`], and the number of cells above the bandwidth ratio and
below 1.

**Independence.** Cells are not independent. Offline and server cells of the same model and round
share systems and software, and the 70B dense model and its interactive variant are one model.
The script applies that rule when it counts: `n_release_model` folds the interactive variant into
the 70B dense model [`model_family_fold`] before counting distinct (round, model) pairs, and this
folded count is the effective sample size. The unfolded count, which treats the interactive
variant as a separate model, is kept as `n_release_model_unfolded` for comparison only. The fold
changes only the large-LLM class (best vs. best 7 to 6, same submitter 6 to 5, as printed by the
script). The `sens_noinferred_*` summaries carry the same folded `n_release_model`.

**Matched cells.** For each class, the cells that have both a best-vs-best and a same-submitter
ratio are compared in two ways. Against the cell's median same-submitter ratio [`matched_*`],
the large-LLM best-vs-best ratio is lower in 8 of 12 cells. Against every same-submitter ratio in
the cell [`matched_*_vs_all_ss`], it is lower than all of them in 6, higher than all of them in 2,
and between them in 4; six of the 12 cells have two to four same-submitter ratios. The paper
states the median version and says only that a faster stack on the larger-memory part is
unlikely to explain the gain, because the 12 cells come from at most six non-independent round and
model pairs and one submitter can still run different software on the two parts.

**What the ratio cannot separate.** The 141 GB part has both 1.43x bandwidth and 1.76x capacity.
Larger capacity allows larger batches and longer KV-cache residency, which raises throughput on
its own. The data cannot attribute the gain between the two. A ratio above the bandwidth ratio
[`n_above_bw_ratio`] cannot be a pure bandwidth effect.

**Inferred rows.** The script repeats every class summary after dropping cells that contain a
row flagged `inferred` [`sens_noinferred_*`]. Five rows in the filter are inferred
[`pair_rows_inferred`], none of them in a compared cell, so the summaries do not change.

**Plotted values, panel (a).** Each class is a horizontal row on the ratio axis with two lanes:
each filled dot in the upper lane is one best-vs-best cell ratio, and each hollow dot in the lower
lane is one same-submitter ratio. Dots in a lane are spread vertically by a deterministic
collision rule (each dot, in value order, takes the first vertical slot where its center is at
least one marker ellipse from every placed dot); vertical position carries no data. A short black
vertical tick spanning the lane marks the median of the plotted values, and a Med./n column at
the right prints each lane's median and count. The dashed lines sit at `rated_flops_ratio` and
`rated_bw_ratio`, with the span between them shaded. The row labels come from one hand-written map of model names to sizes (`SIZE_LABEL` in
`analysis.py`, GPT-J size from `gptj_params_b`) and are written to [`class_tick_models`]; the
script asserts that the listed models are exactly those in the compared cells.

**Cells above the bandwidth ratio.** `n_above_bw_ratio` in each class summary counts cells whose
ratio exceeds `rated_bw_ratio`. Large LLMs have one such best-vs-best cell and two same-submitter
cells, so the paper says the *median* gain stays below the bandwidth ratio and gives prefill as a
likely reason, not a measured one (no per-phase timing exists in the public results). Two
small-LLM best-vs-best cells are also high; `bvb_small_llm_cells_org` shows that no organization
ran both parts in either cell (`n_shared_orgs` = 0).

## Part B. Weight precision

**Rows.** Precision exists only in the per-round official exports:
`inference/inference_v5.0_summary_results.json`, `..._v5.1_...`, `..._v6.0_...` and
`inference/inference_v6.1.csv`. The script keeps closed rows whose suite (system type) is exactly
`datacenter`. This excludes the 12 v5.0 rows tagged `datacenter,edge`. All result rows are kept,
including latency and token-rate rows, so N counts results, not systems [`prec_totals`,
`prec_N_total`].

**Class rule.** The field `weight_data_types` is free text. The class of a row is the lowest bit
width the text names, tested in the order 4-bit (`fp4`, `int4`, `uint4`, `nvfp4`, `mxfp4`),
6-bit, 8-bit (`fp8`, `int8`, `f8`, `u8`, `e4m3`), 16-bit (`fp16`, `bf16`, `bfloat16`), 32-bit
(`fp32`, `f32`). An empty field or `Dummy` is `unstated` [`prec_counts`, `prec_shares_pct`].
No 6-bit or unclassifiable string occurs [`prec_classes_seen`]. A string that names 4-bit and a
wider format counts as 4-bit; this happens only in v6.1 [`fp4_mixed_string_rows`], and some of
those strings describe the KV-cache format alongside the weights [`wdt_rows_mentioning_kv`].
Integer 4-bit formats appear in v5.1 and v6.0 [`int4_rows`]. The count of distinct raw strings
per round [`wdt_distinct_strings`] shows how loosely the field is written.

**Shares.** The 4-bit share of a round is its 4-bit row count divided by its row total
[`fp4_share_first_pct`, `fp4_share_last_pct`]. The elapsed time is the difference of the v5.0 and
v6.1 `release_date` values in the public file, divided by 30.4375 days per month
[`prec_span_days`, `prec_span_months`].

**Inferred rows.** v6.0 and v6.1 flag some rows as inferred from another scenario
[`prec_inferred_rows`]. The primary series includes them. Dropping them changes the v6.0 and v6.1
4-bit shares [`sens_noinferred_fp4`]; the rise over four rounds holds either way.

**Submitters.** For each round the script counts normalized organization names with at least one
4-bit row and all normalized names in the filter [`submitters_with_4bit`]. Raw names give the
same counts [`submitters_with_4bit_rawnames`]. These differ from the memo's 4/20 and 13/29 because
the memo counted the `datacenter,edge` rows and matched only the `fp4` substring, which misses
the v5.1 integer 4-bit rows.

**Second vendor.** Rows whose accelerator string matches `AMD`, `Instinct` or `MI3xx`, with rows
naming both vendors dropped, give the same per-round counts for the second accelerator vendor
[`vendorB_fp4`]. This is a name rule and stays out of print except in neutral form.

**Earlier rounds.** The 14-round tableau export
(`inference/mlperf_inference_all_14_rounds_tableau.csv.gz`) has a `weight_data_types` column for
every round. The script counts its non-empty values per round
[`tableau_weight_dtype_nonempty_by_round`]: zero for v0.5 to v4.1 (and for v5.0, whose values
come only from its own summary file) [`early_rounds_without_precision`]. Those with closed
datacenter rows (v0.7 to v4.1) are drawn as one dashed bar; v0.5 has none [`cdc_rows_by_round`]. The claim this supports is that the public results files
carry no precision value before v5.0. The earlier results repositories do carry a `weight_data_types`
field in each result's measurement JSON (empty in a few rows); `artifact/analyses/precision_history/` extracts it and explains why
the figure does not plot it.

**Accuracy targets by model.** The script parses the datacenter benchmark table of the v6.1 rules
(the block after "The Datacenter suite includes") and records, per model, whether its quality
column lists 99%, 99.9%, or both [`rules_v61_dc_accuracy_targets`]. Only the 70B dense model and
DLRMv3 have a 99.9%-only target; the 405B, 8x7B MoE, DeepSeek-r1, GPT-OSS-120B and Qwen3-VL
targets are 99% only. Each v6.1 4-bit row is assigned its model's target after stripping the
`-99`/`-99.9` and `-interactive` suffixes and mapping the v6.1 export's alternate model spellings to
the rules-table names (`MODEL_ALIASES`: `llama3_1-8b`, `dlrm-v3`, `e2e-rag-db`, `e2e-rag-qna`; row counts
in [`v61_aliases_mapped`]) [`fp4_rows_v61_by_target`]. All v6.1 rows per target class are in
[`rows_v61_by_target`] and the 4-bit share within each class in [`fp4_share_v61_by_target_pct`].
The raw split of 4-bit rows by target mostly reflects how many rows each model has; within class,
the 99.9%-only models have the higher 4-bit share, so the paper makes no claim that the stricter
target slowed 4-bit adoption. It states only the 70B result below; per-round 4-bit counts by raw
model string are in [`fp4_rows_by_model`], and 4-bit 70B rows submitted under the older 99% variant
(v5.0 to v6.0) in [`fp4_rows_llama2_70b_99_v50_v61`, `fp4_rows_llama2_70b_99_by_round`]. The rules
file is the v6.1 version only, so the paper scopes the 99.9% statement to the 70B model in v6.1.

**Accuracy check.** The v6.1 rules (`inference/inference_policies_inference_rules.adoc`) list a
single accuracy target for the 70B dense model, 99.9% of the FP32 reference ROUGE-1, ROUGE-2 and
ROUGE-L, plus generated tokens per sample above 90% of the reference. The script parses the
reference values from the rules table [`acc70b_ref`], computes the floors [`acc70b_floor`], parses
the four values from each v6.1 row's `Accuracy` text, and counts the 4-bit rows that clear every
floor [`acc70b_v61_4bit_pass_floor` of `acc70b_v61_4bit_rows`]. It also reports the lowest ROUGE-1
among those rows and its margin above the floor [`acc70b_v61_4bit_min_rouge1`,
`acc70b_v61_4bit_min_margin_rouge1_pct`]. The ROUGE values are measured by the submitter's
accuracy run; the floors and margin are derived.

**Plotted values, panel (b).** For v5.0 to v6.1 each round is one horizontal 100% bar that
stacks `prec_shares_pct` from 4-bit at the left through 8-bit, 16-bit, 32-bit, and unstated. The
row label at the left gives the round with N (`prec_totals`) and, beneath it in red, the 4-bit
share. The rounds in `early_rounds_without_precision` that have closed datacenter rows
(`cdc_rows_by_round` > 0, v0.7 to v4.1) collapse into one full-width light gray bar with a dashed
edge, reading "precision not in public exports", at the top; its length carries no data, and its
label gives the first and last such round and how many rounds it stands for. A round with
`cdc_rows_by_round` = 0 (v0.5) is dropped from the panel, and the script names it on stdout. The
fills are vermilion (4-bit), a pale blue with a blue edge (8-bit), light gray (16-bit), near
black (32-bit), and the lightest gray with a gray edge (unstated), so neighboring segments differ
in lightness and the 8-bit edge separates it from its neighbors. Every plotted segment has a
legend key, including `unstated`.

## Part C. Endpoints v1.0 precision and KV-cache fields (takeaway box)

The script walks `endpoints/endpoints_results_v1.0` for `system_desc.json` (one per submitted
point) and `serving_config.json` files; the manifest records the file count and a SHA-256 over the
sorted relative paths and per-file hashes [`manifest.inputs.endpoints_v1.0_desc_and_config`].

- *Weight precision.* A description states it in `weights.weight_dtype` or, in some submissions,
  in `model_precision`. The script takes the first present value and tabulates the raw strings
  [`ep_v10_weight_precision_values`, `ep_v10_weight_precision_distinct`]. A description states no
  precision when neither field is present or the value is `unspecified` [`ep_v10_desc_no_precision`].
  A submission (`<round dir>/<submitter>/<submission>`) states none when none of its descriptions
  does [`ep_v10_submissions_no_precision` of `ep_v10_submissions`]; the paper quotes this pair.
- *Host-memory KV cache.* Serving configurations with a non-empty `CPU_KV_CACHE_*` setting are
  counted with their `HOST_GPU_COUNT` and whether `VLLM_KV_OFFLOADING_SIZE_GIB` is set
  [`ep_v10_cpu_kv_cache_configs`]. All such files come from one submission on a host with no
  accelerator, and none sets an offload size, so the record does not show a host-memory tier
  behind HBM. The earlier draft's claim that Endpoints lets a configuration declare such a tier is
  not supported by this data and was removed from the paper.

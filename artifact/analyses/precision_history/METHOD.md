# Unit precision_history: declared weight precision before v5.0

## Question

Fig. 3b shows the weight precision of Closed datacenter Inference results only from v5.0, because the public exports
carry no precision before then. Do the results repositories record it for earlier rounds, and can the series be
extended back to v0.7?

## Short answer

They record it, and the series can be extracted, but **it is not plotted**. Before v5.0 the field can name the
weights before quantization rather than the weights that were served, so a pre-v5.0 bar would not mean the same thing
as a v5.0 bar. The paper states only two bounds on what was declared (see "What the paper says").

## Data

`data/raw/inference/results_repos_precision/<round>.tar.gz`, one per round v0.5 to v5.1: byte copies from the
MLCommons `inference_results_<round>` repositories at the commits in `SOURCE.json` there [`repo_commits`].
`artifact/repro/fetch_results_repos_precision.sh` rebuilds them (network; not part of `reproduce.sh`). It checks out
the commits recorded in `SOURCE.json` and reads every file from the git tree objects rather than a checkout, so paths
that differ only in case stay distinct; a checkout on a case-insensitive file system merges them
[`case_variant_systems`: one pair in v3.1, typed differently]. Each tar holds, for every
`closed/<org>/results/<system>/<benchmark>/<scenario>/performance/run_1/mlperf_log_summary.txt` whose
`closed/<org>/systems/<system>.json` exists: that summary, the system description, and the first (in path order)
`closed/<org>/measurements/<system>/<benchmark>/<scenario>/*.json` that carries `weight_data_types`. One more file,
`evidence/v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md`, is the evidence below.

## Populations and class rule

- A row is one performance summary (one result) in a datacenter scenario (Offline, Server, Interactive)
  [`edge_scenario_rows_dropped`]. Two population rules are kept:
  - **dc**: the system description's `system_type` is exactly `datacenter`. This is the lesson2 Part B rule, and for
    v5.0 and v5.1 its class counts per round equal those from the official exports (asserted; a comparison of
    totals, not a row-by-row join) [`matches_official_exports`]. Counts and shares: [`prec_hist_counts`,
    `prec_hist_shares_pct`, `prec_hist_totals`].
  - **dce**: `system_type` includes `datacenter` (adds `datacenter,edge` systems). For v0.7 to v4.1 this is closer to
    the published table's `track == datacenter` rows that the rest of the paper uses in most rounds, though not
    all (v4.0 overshoots) [`dce_vs_table`;
    `sensitivity_with_datacenter_edge`].

  The printed bounds hold under both [`early_by_population`].
- v0.5 has no datacenter category [`rounds_without_datacenter_rows`]. Every summary in the dc population reports a
  VALID run [`invalid_summaries_in_population`]; every row has a measurement JSON [`rows_without_measurement_json`].
- The class is the lowest bit width the free text names, tested 4, 6, 8, 16, 32 bits in that order (the lesson2 rule,
  widened for older spellings such as `float8`, `half`, `float`, `8-bit`; no width is read out of a longer number, so
  `fp64` is not 6-bit and `16-bit` is not 6-bit). Strings that name several widths take the lowest
  [`multi_width_strings`]; most are `int8,fp16`, so "8 bits or fewer" means the lowest named width, as in Fig. 3b.
  "No change." (v0.7 to v1.1) is its own class, `unchanged`: the type field names no width, though the
  `weight_transformations` text of many such records describes INT8 weights.
  Every string and its class is listed [`weight_strings_by_class`, `unclassified_or_unchanged_strings`].

## Size against the published table

The dc row counts are 82% to 101% of each round's non-power Closed datacenter rows in the 14-round table
[`coverage_vs_published_table`]; the dce counts are closer [`dce_vs_table`]. These compare counts, not rows, so they do
not prove row-level coverage. Adding the `datacenter,edge` systems accounts for under half of the summed shortfall
[`table_gap_recovered_pooled`; per round `table_gap_recovered_by_datacenter_edge`]; the rest is not traced.

## Why the pre-v5.0 field is not plotted

The field is self-declared free text, and before v5.0 it can name the weights a submitter started from. One
submitter's 32 v4.1 Llama 2 70B rows all declare `fp16` with `weight_transformations` "quantization, affine fusion",
while that submitter's own code README in the same repository quantizes the model with `--qformat fp8`
[`v41_llama2_declared_fp16_but_readme_fp8`, asserted]. Across v0.7 to v4.1, most 16- or 32-bit rows name quantization
among their transformations [`wide_rows_quantization_pooled_pct`; per round, lowest
`wide_rows_quantization_min_round_pct`; `wide_rows_with_quantization_transform`]. Text like "quantization, affine
fusion" does not say whether the declared type is the input or the output, so this does not measure how often the
field names starting weights. The declared 16-bit share from v3.1 to v4.1, and its fall to about 1% in v5.0, may
therefore reflect how the field was filled in as well as what ran. The declared 16-bit rows come mainly from the
strict-accuracy variants and the LLMs [`early_16bit_rows_by_benchmark`]. The first 4-bit rows (v4.0, v4.1) describe
quantizing a 32-bit model [`early_4bit_transformations`], so a round's declared distribution says nothing about the
width a later submission started from.

## What the paper says

Two bounds on declarations in the extracted repository results, each taken over every round from v0.7 through v4.1
and both population rules, and
rounded outward so the printed words hold for the unrounded values:

- at most [`early_max_wide_both_pct`] percent named 32 bits as their lowest weight precision or declared unchanged
  weights (worst case [`early_max_wide_both_where`]); printed as `prec-early-max-wide-pct`, rounded up.
- at least [`early_min_narrow_both_pct`] percent named 8 bits or fewer (worst case [`early_min_narrow_both_where`]);
  printed as `prec-early-min-narrow-pct`, rounded down.

The paper does not say what ran, and does not say the move to 4-bit began from 8 bits: the early 4-bit rows start
from 32-bit models, and the declared field cannot show what any later submission converted from. [`use_in_paper`]

## Not tested

Whether the 4-bit era also has declared types that differ from what ran; v5.0 onward is taken as the official exports
record it, as in lesson2. Which rows make up the rest of the shortfall against the published table. Whether a mixed
string such as `int8,fp16` describes weights only or also activations.

# Unit precision_history: declared weight precision before v5.0

## Question

Fig. 3b shows the weight precision of Closed datacenter Inference results only from v5.0, because the public exports
carry no precision before then. Do the results repositories record it for earlier rounds, and can the series be
extended back to v0.7?

## Short answer

They record it, and the series can be extracted, but **it is not plotted**. Before v5.0 the field can name the
starting weights rather than the precision that ran, so a pre-v5.0 bar would not mean the same thing as a v5.0 bar.
The paper may state only bounds that survive that ambiguity (see "What the paper may say").

## Data

`data/raw/inference/results_repos_precision/<round>.tar.gz`, one per round v0.5 to v5.1: byte copies from the
MLCommons `inference_results_<round>` repositories at the commits in `SOURCE.json` there [`repo_commits`].
`artifact/repro/fetch_results_repos_precision.sh` rebuilds them (network; not part of `reproduce.sh`). Each tar holds,
for every `closed/<org>/results/<system>/<benchmark>/<scenario>/performance/run_1/mlperf_log_summary.txt` whose
`closed/<org>/systems/<system>.json` exists: that summary, the system description, and the first
`closed/<org>/measurements/<system>/<benchmark>/<scenario>/*.json` that carries `weight_data_types`. One more file,
`evidence/v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md`, is the evidence below.

## Population and class rule

- A row is one performance summary (one result) whose system description has `system_type` exactly `datacenter`, in
  a datacenter scenario (Offline, Server, Interactive), the lesson2 Part B population. Three SingleStream or
  MultiStream summaries under datacenter-typed systems in v3.1 are left out [`edge_scenario_rows_dropped`]. v0.5 has
  no datacenter category [`rounds_without_datacenter_rows`]. Every summary in the population reports a VALID run
  [`invalid_summaries_in_population`]; every row has a measurement JSON [`rows_without_measurement_json`].
- The class is the lowest bit width the free text names, tested 4, 6, 8, 16, 32 bits in that order (the lesson2
  rule, widened for older spellings such as `float8`, `half`, `float`, `8-bit`). The text "No change." (v0.7 to
  v1.1) is its own class, `unchanged`, because the reference weights it points to are not named
  [`unclassified_or_unchanged_strings`]. Counts and shares per round: [`prec_hist_counts`, `prec_hist_shares_pct`,
  `prec_hist_totals`].

## Checks

1. **Same answer as the official exports where both exist.** For v5.0 and v5.1 the repository class counts equal
   lesson2's counts from the official exports, row for row (asserted) [`matches_official_exports`].
2. **Coverage of the published table.** The repository rows are 82% to 101% of each round's non-power Closed
   datacenter rows in the 14-round table [`coverage_vs_published_table`]. Most of the gap is systems typed
   `datacenter,edge`, which the rule leaves out; widening the population to them changes no share by more than a few
   points [`sensitivity_with_datacenter_edge`].

## Why the pre-v5.0 field is not plotted

The field is self-declared free text, and before v5.0 it often names the weights a submitter started from. One
submitter's 32 v4.1 Llama 2 70B rows all declare `fp16` with `weight_transformations` "quantization, affine fusion",
while that submitter's own code README in the same repository quantizes the model with `--qformat fp8`
[`v41_llama2_declared_fp16_but_readme_fp8`, asserted]. Across v0.7 to v4.1, most 16- or 32-bit rows name quantization
among their transformations [`wide_rows_with_quantization_transform`]. So the declared 16-bit share from v3.1 to v4.1,
and its fall to about 1% in v5.0, partly reflect how the field was filled in, not only what ran. The declared 16-bit
rows come mainly from the strict-accuracy variants (BERT-99.9, RNN-T) and the LLMs [`early_16bit_rows_by_benchmark`].

## What the paper may say

A declared type is at least as wide as what ran, so:

- declared 32-bit is an upper bound on 32-bit execution. In no round from v0.7 to v4.1 did 32-bit plus "No change."
  exceed [`early_max_32bit_or_unchanged_pct`] percent (in [`early_max_32bit_or_unchanged_round`]); 32-bit alone never
  exceeded [`early_max_32bit_pct`] percent. There was no 32-bit era to move away from in Closed datacenter results.
- declared 8 bits or fewer is a lower bound on narrow execution: at least [`early_min_8bit_or_narrower_pct`] percent
  in every round from v0.7 to v4.1 (lowest in [`early_min_8bit_or_narrower_round`]), and
  [`first_dc_round_8bit_pct`] percent in v0.7.

The paper prints only the first bound (key `prec-early-max-wide-pct`, Lesson 2). [`use_in_paper`]

## Not tested

Whether the 4-bit era also has declared types that differ from what ran; v5.0 onward is taken as the official exports
record it, as in lesson2. On a case-insensitive file system, two result folders differing only in case would collide
during the fetch; no such pair was observed in the population counts, which match the exports for v5.0 and v5.1.

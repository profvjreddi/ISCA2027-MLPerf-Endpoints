# Generations unit: method

> **Cohorts.** Counts written in this note describe the two November cohorts (2026-11-C0, 2026-11-C1:
> 137 points on 14 curves) unless a passage says otherwise. Since 2026-12-10 the unit also reads cohort
> 2026-12-C0 (190 points on 21 curves in all); `results.json` holds the current values, and the paper prints
> only those. Submitter labels follow the three-cohort order (Sub-B, Sub-C and Sub-D were Sub-D, Sub-B and
> Sub-C before; pre-registration files keep the labels of their date).

Run with `/usr/local/bin/python3` from each script's folder, or through `artifact/reproduce.sh` (stage 2c, after every unit this one reads). The pre-registration is `PREREG.md`; `analysis.py` asserts its SHA-256.

## Generations

The three generation names and year ranges are the authors' definitions (author notes), not values the
data produce:

| Generation | Definition used here | Rounds (`gen_rounds`) |
|---|---|---|
| Gen I Predictive | Inference rounds dated 2019 to 2022 | v0.5 to v2.1; Closed datacenter rows from v0.7 (v0.5 has none) |
| Gen II Generative | Inference rounds dated 2023 to 2025 | v3.0 to v5.1 |
| Gen III Stateful | Endpoints v1.0 multi-turn curves (2026) | 12 curves |
| (none) Inference 2026 | Inference rounds dated 2026, beside Endpoints | v6.0, v6.1 |

The assignment is by round year, so a Gen II round can hold Gen I workloads (v3.0 holds only Gen I families) and the
2026 Inference rounds hold Gen II-style workloads. They are reported in their own record `inference_2026` and in
the table's notes, never merged into Gen III. Endpoints single-turn curves enter only the Gen III sensitivities.

## Cells

| Row | Key(s) | Rule |
|---|---|---|
| Years | `gen_rounds`, `gen_definitions` | first and last round dates of the generation (corpus `inf_round_dates`); Gen III from 2026 |
| Most-run workloads (printed name; was Most-submitted) | `representative_workloads` | top three families by submitter-rounds (sum over the generation's rounds of lesson1 `submitters_matrix`), named by lesson1 `family_public_names`; Gen III by multi-turn curves per model, named by endpoints `display_names` |
| Most-submitted new workloads | `representative_new_workloads` | same ranking restricted to families whose lesson1 `lifecycle.entry` is in the generation (added after the run, see deviations) |
| Unit of work, State, Harness | `descriptive_cells` | short descriptions; each carries the quoted source words, file and line, checked present by `analysis.py` and again by the audit |
| Results on 72 or more accelerators | `ge72_share`, `gen3_ge72_curves`, `gen3_curves_on_72way_domain_hardware` | Closed datacenter rows with `total_accelerators >= 72` over all rows; Gen III curves whose largest point uses at least 72 accelerators, plus the curves on hardware whose class names a 72-way domain |
| Most common lowest weight precision | `dominant_lowest_weight_precision` | lesson2 class rule (lowest bit width named); Gen II from lesson2 `prec_counts` for v5.0 and v5.1, the only Gen II rounds that record precision; Gen III per curve from the v1.0 public CSV `model_precision` |
| Workloads still measured 24 months after entry | `turnover_24_months` | lesson1 `inf_surv24_table` and `inf_surv24_fisher_p`; its entry-year split equals the Gen I / Gen II year split |
| SPEC CPU column | `spec_contrast` | halflife `spec_summary.snapshot_labels`, `headline.spec.snapshots`, `headline.spec.workloads`, `halflife_years.spec` only |

## Results (all measured from `data/raw` or audited keys; see `results.json`)

By workload type (the keys the generations table prints; Gen I = predictive, Gen II = generative, Gen III =
Endpoints v1.0 multi-turn curves):

- Closed datacenter rows (`closed_dc_rows_by_type`): 6,587 predictive, 2,497 generative, 2 stateful; they sum to
  corpus `inf_rows_closed_dc` (9,086). By era (`closed_dc_rows_by_type_and_era`): predictive rows 4,482 in the
  predictive era (v0.7 to v3.0), 2,071 in the generative era (v3.1 to v6.0), 34 in the stateful era (v6.1);
  generative rows 2,076 and 421; stateful rows 2, all in v6.1.
- At least 72 accelerators (`ge72_by_type`): Gen I 2 of 6,587 (below 0.1%, both in the generative era, 2 of 2,071);
  Gen II 127 of 2,497 (5.1%), of which 57 of 2,076 (2.7%) in the generative era and 70 of 421 (16.6%) in v6.1
  (`ge72_by_type_and_era`); stateful Closed rows 0 of 2. With the denominator restricted to rows with a positive
  accelerator count (`sens_ge72_by_type_positive_acc`): 2 of 6,090 and 127 of 2,405 (5.3%).
- Gen III: 0 of 12 multi-turn curves used 72 or more accelerators (largest 48; `gen3_ge72_curves`); 10 of 12 ran
  on hardware with a 72-way scale-up domain (`gen3_curves_on_72way_domain_hardware`). Across all 14 v1.0 curves,
  2 used 72 (`sens_gen3_ge72_all_v10_curves`).
- Most-submitted workloads (`representative_by_type`, by submitter-rounds): Gen I ResNet-50, 3D-UNet, BERT; Gen II
  Llama 2 70B, GPT-J, Stable Diffusion XL; the two stateful Closed families (E2E RAG vector DB, E2E RAG QnA) one
  submitter-round each. Gen III DeepSeek-V4.1-Flash, Kimi K3, Qwen3.6-35B-A3B with 4 curves each
  (`representative_workloads.gen3`).
- Lowest weight precision, v5.0 to v6.1 (`precision_by_type`): Gen I 8-bit in 83.3% of 508 results (16-bit
  14.2%, 4-bit 1.4%, 32-bit 1.2%); Gen II 8-bit 50.7% and 4-bit 46.4% of 1,809 results; the 2 stateful Closed rows
  are one 4-bit and one 32-bit. Gen III multi-turn curves are 4-bit in 6 of 12, 8-bit in 5, unstated in 1
  (`dominant_lowest_weight_precision.gen3`).
- 24-month survival (`turnover_24_months_by_type_in_force`, the row Table I prints): 7 of 8 predictive and
  3 of 4 generative families still measured (Fisher p = 1.00). This uses the half-life headline's exit convention: a
  family counts as measured until the round after its last result (lesson1 `inf_surv24_families_in_force`). The
  earlier last-round dating, where a family must be present in the first round on or after entry plus 24 months, is
  kept as the named sensitivity (`turnover_24_months_by_type`, copied into `sensitivity_last_round_exit`): 6 of 8 and
  1 of 4 (p = 0.22). DLRM v2, SDXL and Mixtral are the families that differ. Neither version is
  significant at 0.05. Gen III is not yet measurable.

By round year (the year-based keys, kept for the record and no longer printed by the table):

- Closed datacenter rows (`closed_dc_rows_by_gen`): 3,545 (Gen I years), 4,633 (Gen II years), 908 (Inference
  2026); they sum to corpus `inf_rows_closed_dc`.
- At least 72 accelerators (`ge72_share`): 0 of 3,545, 11 of 4,633 (0.24%), 118 of 908 (13.0%). With a positive
  accelerator count (`sens_ge72_positive_acc`): 3,366, 4,280 (0.26%), and 851 (13.9%). Without inferred rows
  (`sens_ge72_no_inferred`), Inference 2026 is 78 of 742 (10.5%).
- Most-submitted workloads (`representative_workloads`): Gen I years ResNet-50, BERT, 3D-UNet; Gen II years
  RetinaNet, ResNet-50, 3D-UNet (three Gen I families); Gen II entrants (`representative_new_workloads`) Llama 2
  70B, GPT-J, DLRM v2; Inference 2026 GPT-OSS-120B, Llama 2 70B, Llama 3.1 8B. Ranking by row count instead
  (`sens_representative_by_rows`) changes Gen I to BERT, DLRM, ResNet-50 and Gen II to BERT, Llama 2 70B,
  RetinaNet.
- Precision (`dominant_lowest_weight_precision`): no round of the Gen I years records weight precision; Gen II
  years (v5.0 and v5.1) are 8-bit in 1,140 of 1,411 results (80.8%); Inference 2026 is 4-bit in 630 of 908
  (69.4%).
- 24-month survival (`turnover_24_months`): 6 of 7 and 1 of 5 entrants still measured (Fisher p = 0.072).

Both groupings:

- SPEC CPU (`spec_contrast`): CPU89 to CPU2026, 7 suites, 112 workloads, workload half-life 8.9 years (halflife).
- Model weight footprint: omitted. The only weight size stated in the READMEs in `data/raw` is for an edge
  example model (Qwen3.6-27B, about 16.8 GB as a 4-bit GGUF) that has no result (`weight_footprint_check`).
  Parameter counts are not footprints without a precision, and the old footprints were computed with assumed
  bytes per parameter.

## Deviations from the pre-registration

1. `representative_new_workloads` was added after the first run. The pre-registered ranking put three Gen I
   families at the top of the Gen II rounds; the table prints both rows.
2. `gen3_curves_on_72way_domain_hardware` was added after the first run, because the pre-registered measure (0 of
   12) alone hides that 10 of the 12 curves ran on rack-scale hardware while using at most 48 accelerators.
3. The harness text was reworded once after the first run ("LoadGen issues queries from a trace held in DRAM"),
   to match the quoted rule exactly. No number changed.
4. the paper now names a generation by its workload type and an era by time (suites_state
   METHOD.md). Keys added, none changed: `type_definitions` (family type from suites_state `entrants_by_suite`;
   names Gen I Predictive, Gen II Generative, Gen III Agentic), `era_rounds` (Inference rounds per era from
   suites_state `era_boundaries`; predictive v0.7 to v3.0, generative v3.1 to v6.0, stateful v6.1),
   `closed_dc_rows_by_type`, `closed_dc_rows_by_type_and_era`, `representative_by_type`, `ge72_by_type`,
   `ge72_by_type_and_era`, `sens_ge72_by_type_positive_acc`, `precision_by_type` (per-row classes from the
   v5.0 to v6.1 exports, asserted equal to lesson2 `prec_counts` per round), and `turnover_24_months_by_type`
   (lesson1 `inf_surv24_families` split by type; Fisher p 0.22, 6 of 8 predictive vs 1 of 4 generative). The
   generations table now reads these keys; the year-based keys stay for the record. This unit now reads
   suites_state, so reproduce.sh runs suites_state before generations.

## Caveats

- The rule and README texts are the versions in `data/raw` (current at the 2026 rounds). Earlier rule versions are
  not in `data/raw`, so the descriptive cells say what the rules state now, not what each 2019 version said.
- Gen II precision covers only the 2025 rounds; v3.0 to v4.1 carry no precision field.
- The 24-month comparison has 7 and 5 families; it is not significant and the paper should not present it as a
  difference between generations without its p-value.

## Comparison with an older version of the table

| Old row / column | Old cell | New cell | Why |
|---|---|---|---|
| Header, SPEC CPU | 1989 to 2026 | CPU89 to CPU2026 (7 suites) | from halflife keys only |
| Suite Turnover, SPEC | 107 to 130 mo suite interval | workload half-life 8.9 years | the interval values are in no audited key; halflife holds the half-life |
| Suite Turnover, Gen I | rounds fell to half at v4.1 to v5.0 | 6 of 7 still measured at 24 months | the cohort half-life method is not in any audited unit; lesson1 survival is |
| Suite Turnover, Gen II | 2023 to 24 rounds censored; 2025 rounds 12 mo (n=2) | 1 of 5 | same; the n=2 12-month value is dropped |
| Suite Turnover, Gen III | not yet measurable (two-week cohorts) | not yet measurable | "two-week cohorts" dropped: endpoints `fig5_label_checks.two_week_cohort_in_raw` is false |
| Representative, SPEC | scalar and vector CPU suites | 112 workloads in all | no audited key names SPEC workloads by kind |
| Representative, Gen I | ResNet-50, BERT, DLRM | ResNet-50, BERT, 3D-UNet | pre-registered submitter-round ranking; DLRM is second by rows |
| Representative, Gen II | 70B to 405B LLMs, 671B MoE | RetinaNet, ResNet-50, 3D-UNet; new: Llama 2 70B, GPT-J, DLRM v2 | measured ranking; sizes replaced by public names |
| Representative, Gen III | 552B reasoning, 2.8T MoE | DeepSeek-V4.1-Flash, Kimi K3, Qwen3.6-35B-A3B | public names (endpoints `display_names`), all three multi-turn models |
| Model Weight Footprint (all columns) | 0.008 to 64 GB; 51.2 to 680 MB; 12 to 405 GB; 335.5 GB to 1.4 TB | row omitted | no weight size for a benchmark model in `data/raw` or the READMEs |
| Context and KV State, SPEC | static per-run input | empty | no audited key |
| Context and KV State, Gen I | stateless single pass | none kept across queries | sourced to the Inference rules caching clause |
| Context and KV State, Gen II | single turn (804-token 671B prompts, as replayed in Endpoints v1.0) | KV cache within one query only | the 804-token value described an Endpoints v1.0 curve, not Gen II Inference |
| Context and KV State, Gen III | multi-turn (60.5K to 80.3K mean, 2 logged curves) + host-DRAM KV | conversation context reused across turns | the input-length range holds for 2 of 12 curves (endpoints `agentic_isl_mean_range_tokens`) and host-memory KV for 4 (`curves_declaring_host_kv_tier`); both stay available to prose from endpoints keys |
| Results with at least 72 accelerators, SPEC | 1 host socket | empty | no audited key |
| same, Gen I | 0% of 3,366 | 0 of 3,545 (0.0%) | denominator now all rows; 3,366 (positive accelerator count) is the sensitivity |
| same, Gen II | 0.3% of 4,292 | 11 of 4,633 (0.2%) | denominator now all rows; 4,292 is not reproduced (positive-count denominator is 4,280, 0.26%) |
| same, Gen III | 13.9% of 851 (Inference v6.0 to v6.1) | 0 of 12 curves; 10 of 12 on 72-way domains | Gen III is Endpoints; the Inference 2026 value moves to the notes (118 of 908, 13.0%; 13.9% of 851 reproduced as the sensitivity) |
| Dominant Precision, SPEC | FP64 / INT32 / INT64 | empty | no audited key |
| same, Gen I | FP16 / INT8 | not recorded | no Gen I round records weight precision (lesson2) |
| same, Gen II | FP8 shifting to FP4 | 8-bit, 80.8% of 1,411 (v5.0 and v5.1 only) | measured share of the rounds that record it |
| same, Gen III | block-scaled FP4 (70.9%, Inference v6.1) | 4-bit, 6 of 12 curves | Gen III is Endpoints; Inference 2026 4-bit share (69.4% of 908) moves to the notes; 70.9% is v6.1 alone (lesson2 `fp4_share_last_pct`) |
| Benchmark Perimeter, SPEC | in-memory binary harness | empty | no audited key |
| same, Gen I and II | in-memory LoadGen | LoadGen issues queries from a trace held in DRAM | quoted from the Inference rules |
| same, Gen III | streaming HTTP, sticky sessions | reference HTTP client, streaming responses | quoted; the session header is in the State row's sources |
| Scope line | 63,763 rows, 9,086 Closed datacenter rows, 24 curves, 20 Storage KV-cache runs | dropped | the table no longer uses Storage; row counts are in corpus keys |
| Caption | "Seven years of MLPerf results trace ..." | new caption | the old claim is not a table value |

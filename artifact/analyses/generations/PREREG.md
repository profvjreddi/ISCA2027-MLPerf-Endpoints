# Generations table: pre-registration

Written 2026-11-24 before `analysis.py` existed or ran. Not edited after the first run; any later change is
recorded in METHOD.md under "Deviations from the pre-registration". `analysis.py` asserts the SHA-256 of this
file and copies it into `results.json` under `manifest.prereg_sha256`.

Disclosure: before writing this file the session had seen (1) the old table
`archive/tables/table1_serving_generations.md` and its provenance sheet, whose numbers predate the audits;
(2) value counts of `total_accelerators` in the Closed datacenter Inference rows; (3) the existing audited keys
lesson2 `prec_counts` (v5.0 to v6.1), lesson1 `inf_surv24_table`, halflife `headline.spec`, endpoints
`point_yaml_model_precision_values` and `corpus_concentration`. The rules below were fixed with those values in
view; every primary choice has a stated sensitivity so that no cell depends on one unannounced choice.

## Question

Which measurable properties separate the three workload generations of MLPerf serving benchmarks, and what
values does the public record give for each, with every cell computed from `data/raw` or an audited key?

## Generation assignment (author-approved definitions, not derived)

- Gen I Predictive: MLPerf Inference rounds whose release date falls in 2019 through 2022.
- Gen II Generative: MLPerf Inference rounds whose release date falls in 2023 through 2025.
- Gen III Stateful: MLPerf Endpoints v1.0 curves whose workload type is multi-turn (2026).
- Inference rounds dated 2026 (v6.0, v6.1) continue beside Endpoints. They are reported in a separate record
  `inference_2026` and are not merged into any generation.
- Endpoints single-turn curves (v0.7 and v1.0) are Gen II workloads served through Endpoints; they enter only a
  sensitivity (all Endpoints curves).

Closed datacenter rows: `division == "closed"` and `track == "datacenter"` exactly in
`data/raw/inference/mlperf_inference_all_14_rounds_public.csv.gz` (the 12 v5.0 `datacenter,edge` rows are out,
as in lesson1 and lesson2).

## Cells (one record per generation per row)

1. Years: first and last release date of the generation's rounds with any Closed datacenter row, and of the
   generation's rounds overall (v0.5, 2019, has no datacenter row). Gen III: the Endpoints cohort labels of the
   multi-turn curves.
2. Representative workloads: the three model families with the most submitter-rounds (sum over the
   generation's rounds of distinct normalized Closed datacenter submitters), from lesson1 `submitters_matrix`
   and named by lesson1 `family_public_names`. Families tied with the third are all listed and the tie is
   reported. Gen III: Endpoints multi-turn models ranked by curve count, named by endpoints `display_names`.
   Sensitivity: ranking by Closed datacenter row count, computed from raw with this unit's own family rules.
3. Unit of work: descriptive text, each tied to a file and line range in `data/raw` whose quoted words the script
   checks are present at those lines.
4. State kept between requests: descriptive, same sourcing rule.
5. Share of results with at least 72 accelerators. Gen I and Gen II: Closed datacenter rows with
   `total_accelerators >= 72` over all Closed datacenter rows of the generation (a row with 0 or missing
   accelerators counts as fewer than 72). Sensitivities: denominator restricted to rows with
   `total_accelerators > 0`; rows flagged `inferred` excluded. Gen III: a curve counts when the largest
   `total_accelerators` over its points in `endpoints/mlperf_endpoints_v1.0_public.csv` is at least 72; the
   denominator is the multi-turn curves. Sensitivities: all v1.0 curves; per point. `inference_2026`: the same
   row rule over v6.0 and v6.1.
6. Dominant lowest weight precision. Class of a result = lowest bit width named in its weight-precision text,
   lesson2 rule (4-bit, 6-bit, 8-bit, 16-bit, 32-bit; empty, `Dummy`, `unspecified`, absent = unstated). The
   cell gives the most common class and its share of all results (unstated counted in the denominator).
   Gen I: no Gen I round records precision (lesson2 `early_rounds_without_precision`), so the cell says not
   recorded. Gen II: lesson2 `prec_counts` summed over the Gen II rounds that record precision (v5.0, v5.1),
   with the Gen II rounds that do not listed. Gen III: per multi-turn curve, the lowest class over its points'
   `model_precision` (v1.0 public CSV); a curve whose points are all unstated is unstated. `inference_2026`:
   lesson2 `prec_counts` summed over v6.0 and v6.1.
7. Harness: descriptive, same sourcing rule as cell 3 (in-memory LoadGen for Inference; HTTP reference client
   for Endpoints). The Inference Network division (lanes in corpus `network_division_summary`) is noted.
8. Turnover: lesson1 `inf_surv24_table` (families followed 24 months after entry, entry 2022 or earlier versus
   2023 or later) with `inf_surv24_fisher_p`; Gen III not yet measurable (no Endpoints model has been
   measurable for 24 months; corpus `ep_plot_dates`). The entry-year split equals the Gen I / Gen II year split.

SPEC CPU contrast column: only values from halflife `results.json` (snapshot labels and count, workload count,
half-life in years). Every other SPEC cell is left empty.

Model weight footprint: included only if `data/raw` or a benchmark README states a weight size for a benchmark
model; otherwise the row is omitted and the omission recorded.

## Failure sentence

If a cell cannot be computed from `data/raw` or an audited key, the cell is printed as not recorded and the
reason is stored; no value is carried over from the old table.

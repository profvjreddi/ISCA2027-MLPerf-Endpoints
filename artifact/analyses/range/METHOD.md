# Method: corpus range unit (Fig. `fig_corpus_range`)

Run order: `/usr/local/bin/python3 analysis.py` (reads `data/raw` and `artifact/analyses/hwclass/hwclass_map.csv`, writes `results.json` with a manifest of input SHA-256 hashes). Every plotted number is a key in `results.json`. `results.json` holds no vendor or product names.

Record kinds: `count` (rows, results or system entries counted in the raw files), `derived` (quantiles and checks computed from counts, with a `formula`), `constructed` (placements or class labels made by the authors; the class labels come from the hwclass unit's constructed map).

## Scope

Seven lanes: Inference datacenter, Inference edge, Training, HPC, Storage, Mobile, Tiny. Closed division only, reference implementations removed, as in `artifact/analyses/corpus` and `artifact/analyses/hwclass`. Inference datacenter is `track == "datacenter"`; edge is a track containing `edge` (includes the v5.0 rows tagged `datacenter,edge`). Training is the corpus deduplicated universe (Tableau rows plus older-export rows whose key is not in Tableau), minus the `Reference` submitter. Automotive (2 Closed results), AlgoPerf, Endpoints and Client are out of scope: they have one round or no comparable system fields. All-division values are reported as a sensitivity.

The loaders and normalizers (`norm_org`, `clean_str`, `norm_l1`, Training dedup with the `hmap` benchmark mapping, the Mobile and Tiny reference filter, corpus `RESULT_KEYS`) are copied from `artifact/analyses/hwclass/analysis.py` and `artifact/analyses/corpus/analysis.py`, not imported, because importing those scripts would rerun them and rewrite their outputs.

## Dimension 1: results per lane (count)

Distinct corpus `RESULT_KEYS` tuples in Closed rows. `check_results_vs_corpus` compares each lane with `artifact/analyses/corpus/results.json` `results_by_suite_division` and records any difference.

## Dimension 2: accelerators per system (count)

Fields, as in corpus `div_accelerators_per_system`:

- Inference: `total_accelerators`.
- Training: `accelerator_count`, falling back to `accelerators_per_node` only on rows with no `nodes` value.
- HPC: `accelerators_per_node`, which holds the system total.
- Storage: the number of simulated accelerators. For v3.0 it is the `num_accelerators` column. For v0.5 to v2.0 it is the `result` of the metric row whose `units` is `# Simulated Accelerators`; that row is joined to its result by (round, public_id, system, workload_category, workload, num_hosts). Storage emulates the accelerators' I/O load; it measures no accelerator. The figure marks the lane as simulated. The corpus record `storage_simulated_accelerators` used only `num_accelerators` (v3.0); this unit adds the v0.5 to v2.0 metric rows, so its maximum differs and the difference is recorded.
- Mobile and Tiny: the raw `Total Accelerators` column. It is 1 on every row (checked in code, `fixed_one_check`), including Tiny rows that name no accelerator, so it carries no information about system size. The figure shows these lanes at 1 with an explicit "fixed at 1" note, not as a measured range.

Values > 0 only. The unit of the quantiles is a distinct system entry: (round, public_id, system name, count). A system that posts many results counts once per round and submission, so the median is not weighted toward systems with many benchmarks. `accelerators_per_system_closed` reports N entries, min, 25th percentile, median, 75th percentile, max, and the number of Closed result rows whose count is missing or 0 (CPU-only systems mostly record 0 or nothing). Quantiles use `numpy.percentile` with linear interpolation.

## Dimension 3: hardware classes present (count over a constructed map)

Each row takes the class of its hardware string from `artifact/analyses/hwclass/hwclass_map.csv` (the accelerator string when present, else the host string, matched on `(field, norm_l1 string)`, same rule as the hwclass unit). Unmatched strings are counted (`class_map_unmatched`). `results_per_class_closed` gives Closed results per class per lane, using the class of each result key's first row. `check_classes_vs_hwclass` compares these with `artifact/analyses/hwclass/results.json` `results_per_class_per_suite_closed`.

Storage records the type of the simulated accelerator for v0.5 to v2.0 only (`simulated_accelerator`). It is not mapped to a class; the figure leaves Storage's class cells empty and labels the lane simulated. `storage_simulated_type_recorded` counts the Closed results that carry a type.

The figure draws each present class as a dot whose size bin is the number of Closed results (1 to 9, 10 to 99, 100 to 999, 1000 or more), so a class that rests on a handful of results reads as such. Cells with fewer than 10 results are listed in `small_cells`.

## Caveats

- Class labels are the hwclass unit's author judgments (`constructed`); edge-part labels are the least certain (see `artifact/analyses/hwclass/METHOD.md`).
- Accelerator counts are submitter entries. For Training, older rounds store the system total in `accelerators_per_node`, hence the fallback rule.
- The Storage counts are simulated load generators, not hardware.
- This unit was produced and checked by the same author. Its checks against the corpus and hwclass units are consistency checks, not independent verification.

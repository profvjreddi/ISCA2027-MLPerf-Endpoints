# Method: timed machine time per Endpoints v1.0 curve

> **Cohorts.** Counts written in this note describe the two November cohorts (2026-11-C0, 2026-11-C1:
> 137 points on 14 curves) unless a passage says otherwise. Since 2026-12-10 the unit also reads cohort
> 2026-12-C0 (190 points on 21 curves in all); `results.json` holds the current values, and the paper prints
> only those. Submitter labels follow the three-cohort order (Sub-B, Sub-C and Sub-D were Sub-D, Sub-B and
> Sub-C before; pre-registration files keep the labels of their date).

Script `analysis.py` reads `artifact/analyses/endpoints/results.json` (`table2_rows`, `submitter_anonymization`, `display_names`) and, for each of the 14 v1.0 curves, the per-point `result_summary.json` files in `data/raw/endpoints/endpoints_results_v1.0/<cohort>/<submitter>/<package>/results/*/*/r*/`. It asserts that the file count equals the curve's point count.

## Measure
Timed hours per curve = sum over its performance points of `duration_ns` / 3.6e12. `duration_ns` is the timed window (Section IV-A). Accelerator-hours = timed hours x provisioned accelerators (the CPU curve has 0 accelerators and is excluded from accelerator-hour statistics).

## Keys
`curves` (per curve: submitter label, cohort, model, workload, accelerator class, accelerators, points, timed_hours, accelerator_hours, longest_point_hours), `timed_hours_range`, `timed_hours_median`, `timed_hours_total`, `accelerator_hours_range`, `accelerator_hours_total`.

## Caveats
A lower bound on machine time. Not counted: the drain after each timed window, warm-up, the four SWE-bench accuracy runs of each multi-turn curve, failed or repeated runs, and setup. Submitter folder names are resolved only in memory; `results.json` holds the anonymized labels, and its manifest records the count and a digest of the raw files' sha256 rather than their paths (`inputs.json` lists the paths).

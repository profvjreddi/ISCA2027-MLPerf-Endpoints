# Table II: the 14 Endpoints v1.0 load curves

Paper label `tab:endpoints`, printed as Table II on page 10 of the compiled `main.pdf` (from `main.aux`). Column width (`table`). Included by `sections/sec5a_findings.tex` as `\input{artifact/tables/tab02_endpoints/table_endpoints}`, at the opening of Section V. The folder name (`tab02`) predates the current numbering; the printed number is II.

## Caption (as compiled)

> The 14 Endpoints v1.0 load curves.

The caption's count is `n_curves`. A one-line note sits under the table:

> *Notes.* Coh., cohort; Sub., submitter (anonymized); tray, a rack-scale platform of 4-GPU trays in one 72-GPU domain, with #acc. the accelerators provisioned; MT/ST, multi-/single-turn; Pts, load points.

The tray size and domain size in the note are parsed from the stored accelerator class strings (`table.py:102-112`, `:147-149`).

## Files

- `table.py`: reads only endpoints `results.json` and writes `table_endpoints.tex`. It types no data value.
- `table_endpoints.tex`: the generated table (do not edit by hand).
- `provenance.yml`: generated when `table.py` runs. Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/endpoints/results.json`](../../analyses/endpoints/results.json), keys read (from `provenance.yml`): `table2_rows`, `display_names`, `n_curves`, `n_points`, `dimension_cells`, `curve_workload_type_by_release`, `point_workload_type_by_release`, `point_client_scenario_by_release`, `point_status_by_release`, `point_division_by_release`, `rules_system_desc_fields_scenario`. Method: [`endpoints/METHOD.md`](../../analyses/endpoints/METHOD.md).
- Only `table2_rows`, `display_names`, and `n_curves` reach the printed table. The design-cell keys feed asserts that every point of both releases is Standardized and Available with no point recording client over network (`table.py:56-68`); the former design-cell grid is still built (`table.py:71-85`) but no longer printed.

## What each column holds

One row per v1.0 curve, seven columns:

- **Coh.**: cohort, the part of the stored cohort after the last "-" (C0 or C1).
- **Sub.**: anonymized submitter (Sub-A to Sub-E).
- **Model**: the model's short public name (`display_names.models.<id>.short`).
- **Platform**: accelerator class by technology (`display_names.accelerator_classes.<class>.short`: HBM3e tray, HBM4 tray, HBM3e server, CPU server).
- **#acc.**: accelerators provisioned; "none" for the CPU server.
- **Load**: MT (multi-turn) or ST (single-turn), from `workload`.
- **Pts**: load points of the curve.

Rows are grouped multi-turn first, then by model size (parameter count parsed from the model label, "largest" last), accelerator code, cohort, and submitter.

## Display transforms

Line numbers refer to the current `table.py`.

- `table.py:31-37`: internal accelerator codes Acc-1, Acc-2, ... by first appearance in `table2_rows` (CPU rows keep CPU), the same rule the interactivity unit asserts; used only as a sort key.
- `table.py:50-52` `size_key()`: parameter count parsed from the model label for ordering.
- `table.py:88-89`: row order (ordering only).
- `table.py:91-96`: cohort suffix, short model name, platform name, "none" for zero accelerators, MT or ST.
- `table.py:102-122`: the accelerator glossary parsed from the stored class strings, with asserts that the tray classes share GPU count, capacity, and domain size; only the tray size and domain size are printed (in the note).
- `table.py:135`: caption count from `n_curves`.

## Rebuild

```bash
cd artifact/tables/tab02_endpoints && /usr/local/bin/python3 table.py
```

`artifact/reproduce.sh` runs it in its figure and table stage. Each run rewrites `provenance.yml` and exits 1 on provenance drift.

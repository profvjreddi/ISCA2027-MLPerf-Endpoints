# Artifact: reproducing every number, figure, and table in the paper

This folder holds everything that turns the public MLPerf record in `data/raw/` into the numbers,
figures, and tables of the paper (`main.tex`, `sections/*.tex`).

## One command

From the paper folder:

```bash
artifact/reproduce.sh                   # raw data -> every results.json, figure, table; prose check; LaTeX; provenance checks
artifact/reproduce.sh --accept-changes  # after an intended change: report, do not fail on, outputs that differ from the previous run
artifact/reproduce.sh --keep            # do not move existing outputs aside first (also skips the output comparison)
PYTHON=/path/to/python3 artifact/reproduce.sh
```

It stops at the first failing step and prints the step, the end of its log, and the log folder
(`$TMPDIR/reproduce-<UTC stamp>/logs/`). Before rebuilding it moves every generated output aside to
`$TMPDIR/reproduce-<UTC stamp>/previous/` (nothing is deleted; the restore command is printed), so a
script that fails to write cannot hide behind a stale file. It fails on:

- any analysis, figure, table, or LaTeX error;
- any printed number that is `UNSOURCED` or `union_only` in `verify/prose_numbers.py`, or that `claims/build_claims_provenance.py --check` cannot trace to a unit key under its paragraph's own `% source:` pointers (record in `claims/provenance.yml`, see `claims/README.md`);
- an undefined reference or citation, or a missing file, in `main.log`;
- provenance drift: a `provenance.yml` or `inputs.json` whose recorded sha256 no longer matches the file
  (`verify/check_provenance.py`), or a rebuilt figure, table, or results value that differs from the
  copy moved aside (`verify/compare_outputs.py`, unless `--accept-changes`);
- any write under `data/raw` (checked from the file trace when `MANIFEST.json` is written).

The last full run took 142 s on the machine below (`started_utc` 2026-11-25T15:59:37Z to `finished_utc`
2026-11-25T16:01:59Z in [`MANIFEST.json`](MANIFEST.json)), which also records the run's code SHA, dirty flag, command, step
timings, Python and package versions, and the sha256 of every raw input read and every output written.

## Environment

| Item | Version used for the paper |
|---|---|
| Python | CPython 3.14.3 at `/usr/local/bin/python3` (macOS, arm64) |
| pandas | 3.0.5 |
| numpy | 2.5.3 |
| scipy | 1.17.1 |
| PyYAML | 6.0.3 |
| matplotlib | 3.11.1 (Agg backend) |
| Pillow | 12.2.0 (PNG output through matplotlib) |
| TeX | TeX Live 2026, pdfTeX 1.40.29, latexmk 4.88, BibTeX, IEEEtran class |
| Other tools | `pdftotext` and `pdfinfo` (poppler), `git` |

[`requirements.txt`](requirements.txt) pins the Python packages; every other import is the standard
library. No script uses the network (`repro/repull_check.py`, which is not part of the rebuild, calls
the repository host's API). `data/` is a real folder in the project (not a link): `data/raw/` holds the
raw inputs, `data/manifest.json` and `data/isca_master_data.json` sit beside it. Every script finds the paper
folder from its own location, so the folder can live anywhere.

## Layout

```
artifact/
  reproduce.sh, requirements.txt, README.md, MANIFEST.json
  common/     isca_style.py (house style, ensure_deterministic_env), provenance.py (the one provenance
              writer)
  analyses/<unit>/   analysis.py, METHOD.md, results.json, inputs.json (generated raw-input ledger);
              some units also have PREREG.md or side files (hwclass_map.csv)
  figures/<figNN_name>/   plot.py, provenance.yml (generated), README.md, the pdf and png (also svg in
              fig05_endpoints_architecture)
  tables/<tabNN_name>/    table.py, provenance.yml (generated), README.md, the .tex; tab04 is hand-written
  numbers/    registry.yml (one entry per printed number: unit, path, format), build_numbers.py, numbers.tex
              (generated: the text of every \val{key} in the paper), README.md
  claims/     build_claims_provenance.py, provenance.yml (generated: every printed number traced to a unit
              key under its paragraph's own % source: pointers), README.md
  verify/     prose_numbers.py, check_provenance.py, compare_outputs.py
  repro/      trace/sitecustomize.py (file trace), write_unit_inputs.py, write_manifest.py, repull_check.py
  sources/    archived Endpoints public page, submitters-guide notes, research notes and their manifest, and
              repo_cache/ (repository files read by analyses/source_facts, sha256-checked)
```

## Paper figure and table to folder

The printed numbers and pages below are read from `main.aux` of the current build (`main.pdf`, 15 pages by
`pdfinfo`, internal draft with line numbers; the body and Acknowledgements end on page 13, label `LastBodyPage`). Folder numbers match the printed
numbers. Table III (`tab:lesson-status`) is written inline in
`sections/sec6_discussion.tex` and has no folder.

| Paper (printed) | Page | Label | Folder | File to include, width | Script | Results read |
|---|---|---|---|---|---|---|
| Figure 1 | 2 | `fig:family` | [`figures/fig01_family_tree`](figures/fig01_family_tree) | `fig1_mlperf_family_tree.pdf`, 0.94 textwidth | `plot.py` | corpus |
| Figure 2 | 3 | `fig:lifecycle` | [`figures/fig02_lifecycle`](figures/fig02_lifecycle) | `fig_lifecycle.pdf` (panels a, b, c in one file, drawn 7.0 in wide) | `plot.py` | lesson1, generations, suites_state (a); lesson1 (b); halflife (c) |
| Table I | 4 | `tab:generations` | [`tables/tab01_generations`](tables/tab01_generations) | `table_generations.tex` (`table*`), input by `sections/sec2_corpus.tex` | `table.py` | generations, suites_state |
| Figure 3 | 6 | `fig:bytes` | [`figures/fig03_bytes_per_token`](figures/fig03_bytes_per_token) | `fig3_bytes_per_token.pdf`, 0.9 textwidth | `plot.py` | lesson2 |
| Figure 4 | 7 | `fig:scale` | [`figures/fig04_system_scale`](figures/fig04_system_scale) | `fig4_system_scale.pdf`, 0.9 columnwidth | `plot.py` | lesson3 |
| Figure 5 | 7 | `fig:endpoints-arch` | [`figures/fig05_endpoints_architecture`](figures/fig05_endpoints_architecture) | `fig5_endpoints_architecture.pdf`, columnwidth | `plot.py` | none; reads `data/raw`; labels checked by `endpoints` key `fig5_label_checks` |
| Figure 6 | 9 | `fig:endpoints-modelview` | [`figures/fig06_endpoints_modelview`](figures/fig06_endpoints_modelview) | `fig_endpoints_modelview.pdf`, `figure*` at 0.93 textwidth | `plot.py` | interactivity, stepcost, endpoints |
| Table II | 10 | `tab:endpoints` | [`tables/tab02_endpoints`](tables/tab02_endpoints) | `table_endpoints.tex` (`table`, column width), input by `sections/sec5a_findings.tex` | `table.py` | endpoints |
| Figure 7 | 11 | `fig:endpoints-config` | [`figures/fig07_endpoints_config`](figures/fig07_endpoints_config) | `fig_endpoints_config.pdf`, 0.92 columnwidth | `plot.py` | findings-curves, pools_inuse, endpoints |
| Table III | 12 | `tab:lesson-status` | none (inline) | `table` (column width) in `sections/sec6_discussion.tex` | hand-written; numbers are `\val{}` macros | findings-work, interactivity, source_facts |
| Table IV | 12 | `tab:related-compare` | [`tables/tab04_related`](tables/tab04_related) | `table_related.tex` (`table`, column width), input by `sections/sec7_related.tex` | hand-written, sources in `SOURCES.md` | none |

Every other number in the text comes from the `results.json` of the unit its `%` source comment names;
[`claims/provenance.yml`](claims/provenance.yml) (see
[`claims/README.md`](claims/README.md)) records, paragraph by paragraph, the unit key and transform behind each
printed number. Rule and client numbers taken from the public Endpoints repositories (run durations, C_min, the
32-point cap, review calendar, reproducibility margins, client capacities and TTFT bias) are keys of the unit
[`analyses/source_facts`](analyses/source_facts), which reads the repository files cached with sha256 in
`sources/repo_cache/` (network-free; `analysis.py --fetch` refills the cache at the recorded commits). Cited web
figures come from the `impact` unit, which extracts each value from a saved quote with its URL and access date.

## Order of the rebuild

```
stage 0   preflight                                       interpreter, packages, data/raw, latexmk, pdftotext
stage 1   move generated outputs aside                    $TMPDIR/reproduce-<stamp>/previous (skipped with --keep)
stage 2a  figures/fig05_endpoints_architecture/plot.py    data/raw -> Fig. 5 (endpoints/analysis.py checks its SVG labels)
stage 2b  analyses that read only data/raw                corpus, endpoints, findings-curves, findings-work, frame, halflife,
                                                          hwclass, impact, lesson1-4, multinode_scaling, rules_changelog, spread,
                                                          swebench_provenance, source_facts (reads
                                                          sources/repo_cache, not data/raw)
stage 2c  analyses that read another unit                 session_workload, range, interactivity, stepcost
                                                          (after interactivity), suites_state, crossings,
                                                          curve_cost, pools_inuse, precision_history, generations
stage 2d  repro/write_unit_inputs.py                      analyses/<unit>/inputs.json from the file trace
stage 3   figures/*/plot.py (fig01, fig02, fig03,         outputs + provenance.yml
          fig04, fig06, fig07),
          tables/tab01 and tab01 table.py,
          numbers/build_numbers.py                        numbers/numbers.tex (every \val{key} number)
stage 4   verify/prose_numbers.py,                        manuscript numbers vs results.json; claims provenance
          claims/build_claims_provenance.py --check       (every printed number traced under its paragraph's pointers)
stage 5   latexmk                                         main.pdf
stage 6   verify/check_provenance.py, compare_outputs.py  provenance drift and output drift
stage 7   repro/write_manifest.py                         MANIFEST.json
```

## How provenance is recorded and checked

- **Per analysis unit.** `analyses/<unit>/results.json` carries a `manifest` block written by the unit
  (script hash, inputs, run time; formats differ by unit). After the analyses run,
  `repro/write_unit_inputs.py` writes `analyses/<unit>/inputs.json` from the file-open trace: every
  `data/raw` file the unit's `analysis.py` opened, every other artifact file it read, and every file it
  wrote, each with sha256.
- **Per figure and table.** Each script calls `common/provenance.py` (`PROV = provenance.start(...)` near
  the top, `PROV.write()` at the end). The writer records the files the script opens and the exact
  results keys it reads, and writes `provenance.yml` in the folder: paper label, script sha256, command,
  git commit and dirty flag, time, Python and package versions, each `results.json` read with its sha256
  and keys, every raw input behind those results (from the ledgers, following upstream units) with its
  sha256, and the sha256 of each output. It re-hashes every raw input and fails on any mismatch with
  the ledger.
- **After the run.** `verify/check_provenance.py` re-hashes everything every `provenance.yml` and
  `inputs.json` names and fails on any difference (run it any time). `verify/compare_outputs.py`
  compares the rebuilt outputs with the copies moved aside before the run: figure and table files byte
  for byte, `results.json` by the value of its results block, `main.pdf` by its text.
- **Numbers.** The section files type no data-derived number (exceptions in `numbers/README.md`; the two
  generated tables are written by their `table.py`). Each is written `\val{key}`, and
  `numbers/build_numbers.py` (stage 3) writes its printed text to `numbers/numbers.tex` from
  `numbers/registry.yml` (unit, path into that unit's `results.json`, format); it fails on a missing path or a
  non-numeric value. [`numbers/README.md`](numbers/README.md) lists what stays typed and why.
- **Prose.** `verify/prose_numbers.py` counts every `\val{key}` (failing on one not defined in `numbers.tex`)
  and extracts every number still typed in `sections/*.tex` and the `\input`
  tables and matches it against `analyses/*/results.json` at the printed precision. A number is `ok`
  when it matches a unit that the file's `%` comments cite, `union_only` when only another unit matches,
  and `UNSOURCED` when nothing matches; the rebuild fails on either of the last two. Integers 0 to 12
  are reported as non-discriminating.
- **Claims.** `claims/build_claims_provenance.py --check` (stage 4) writes `claims/provenance.yml`: for every
  paragraph that prints a number or cites a source, each printed number with the unit, key path, value,
  and transform that match it under the paragraph's own `% source:` pointers, plus each unit's script,
  `METHOD.md`, and raw inputs with sha256. The rebuild fails if a discriminating number
  has no match or matches only at file scope. Details: [`claims/README.md`](claims/README.md).

## Computation in plot scripts

Plot and table scripts are meant to read results keys only. Four folders (five scripts) do more:

| Folder | What the script computes | Why it was left |
|---|---|---|
| `figures/fig05_endpoints_architecture` | Reads `data/raw` itself and computes values (durations, drain share, accuracy, rated-power arithmetic); none is drawn now, they go only to its sidecar receipts marked "not drawn" | Moving it into a unit is a large change to a large script; its drawn labels are checked against the SVG by `analyses/endpoints/analysis.py` (`fig5_label_checks`) |
| `figures/fig03_bytes_per_token` | Lane medians (`np.median`) and per-lane counts drawn and printed in panel (a), and the large-LLM median in its title | Moving them would add keys to `lesson2/results.json`; results were kept identical |
| `figures/fig06_endpoints_modelview` | Selects the highest per-user rate on each Sub-A HBM3e frontier, where the panel (d) ratio-of-peaks line ends and the "HBM4 only" shading begins | A selection and a unit division on results values |
| `tables/tab02_endpoints`, `figures/fig07_endpoints_config` | Assign Acc-1, Acc-2, ... codes by first appearance in the `table2_rows` order | Label construction and sort key; `interactivity/analysis.py` repeats and asserts the rule |

Half-life values printed in Figure 2c are `halflife/results.json` `headline.<suite>.halflife_months`, formatted
to whole months; no script computes them.

### Display transforms

Besides the computations above, the scripts apply display transforms: unit changes, selections, binning,
print rounding, and label placement. None changes a stored value. Each folder README lists them with
`file:line` under "Display transforms"; the ones that change what a reader sees are:

| Folder | Transform (file:line) |
|---|---|
| `figures/fig01_family_tree` | dot area 0.22 pt^2 per Closed result, diameter floored at 3 pt (`plot.py:72`, `:77`, `:85-87`); Endpoints squares at a fixed 38 pt^2, labeled with their curve counts (`:73`, `:202-206`, `:277-285`); key sizes floor / 100 / 1,000 are legend values (`:314`); lifelines span min to max date (`:191-195`) |
| `figures/fig02_lifecycle` | (a) shade = count / max count (`plot.py:72`, `:153`), final/peak with two decimals (`:410`), stateful era label = Gen III type name without its prefix (`:309-310`); (c) log x axis 6 to 300 months (`:259`), half-lives rounded to whole months (`:287`), panel title a fixed string (`:520`) |
| `figures/fig03_bytes_per_token` | lane medians and n computed (`plot.py:134`, `:216`, `:220`); title median computed (`:189`, `:193`); labeled cells = the two highest small-LLM best-vs-best ratios (`:172-175`); rounds without Closed datacenter rows dropped (`:235-240`); early rounds collapsed into one dashed bar (`:242-250`, `:287-289`); stacked shares (`:291-301`) |
| `figures/fig04_system_scale` | only the >8 tail drawn, bin shares x 100 (`plot.py:63-64`); stacked bars (`:125-128`); shaded rows and divider end at the last round <= v4.0 (`:52`, `:80-81`); bracket at fixed rows (`:129-133`); at-most-8 share printed as a min to max range (`:145-149`); "Median ≤8" a fixed string (`:209-212`) |
| `figures/fig06_endpoints_modelview` | throughput / 1e3 (`plot.py:91`, `:97`); other submitters gray (`:85-90`); CPU curve not drawn (`:84`); panel d interpolated diamonds (`:124-133`); one ratio-of-peaks line per pair, ending at the HBM3e curve's highest rate (`:144-148`, `:278-283`); "HBM4 only" shading past that rate (`:285`) |
| `figures/fig07_endpoints_config` | system tokens/s / 1e3 (`plot.py:82`); bands, band labels, and marker style from `pools_inuse` (`:48`, `:91-92`, `:109-111`); layout rows parsed from `partition` (`:73-76`, `:83-84`); gray link or dark rule between neighbors (`:171-183`); worker layout changes counted in the panel (b) title and asserted against `partition_changes` (`:89`, `:107`, `:250`) |
| `tables/tab02_endpoints` | Acc-k sort key (`table.py:31-37`); row order (`:88-89`); cohort, platform, and Load codes (`:91-96`) |
| `tables/tab01_generations` | thousands separators (`table.py:57-58`); one-decimal shares (`:61-62`); "<0.1%" below 0.05% (`:108-110`); context range as min to max and rounded turns per session (`:131-133`) |

## Endpoints data freeze and the re-pull before submission

**What is frozen.** The Endpoints per-point result trees in `data/raw/endpoints/` were harvested
by `scripts/harvest_mlperf_raw.py` on 2026-11-19 (`data/raw/raw_manifest.json`
`generated_at_utc`) from three pinned commits of the public result repositories:

| Snapshot (`raw_manifest.json` key) | Public repository, branch | Pinned commit | That commit's tree | Commit date (UTC) | Local folder under `data/raw/` |
|---|---|---|---|---|---|
| `endpoints_results_2026_11_C0` | `mlcommons/endpoints_results`, branch `2026-11-C0` | `4e45d3263f9c8aa6a92dedc9f9735c405ce79256` | `a9d2c24c4a434e9b43877342ccdd5e6388803ae8` | 2026-11-04 17:13:59 | `endpoints/endpoints_results_v1.0/2026-11-C0/` |
| `endpoints_results_2026_11_C1` | `mlcommons/endpoints_results`, branch `2026-11-C1` | `2c114431cf82db291b7af134a6a685cfa9c15d79` | `3681bc5e3ac07d21c31270c4ba2fcb653da6d7da` | 2026-11-18 16:21:16 | `endpoints/endpoints_results_v1.0/2026-11-C1/` |
| `endpoints_results_v0.7` | `mlcommons/endpoints_results_v0.7`, branch `main` | `b5328511abb79c84b520e3c7775fb2336b773f37` | `cdfc9725737c8aaa67713a5e6f84a1c969c77edf` | 2026-07-28 06:52:47 | `endpoints/endpoints_results_v0.7/` |

The pinned values are commit SHAs: the repository host's commits API resolves each to a commit, and the
trees API, given a commit SHA, returns that commit's tree but echoes the commit SHA in its `sha`
field, which is why the saved `*_tree.json` listings show the commit SHA. The tree SHAs and dates
in the table come from the re-pull check below (run 2026-11-24, report and raw API responses in
its `--out` folder), not from `data/raw`. The derived files `mlperf_endpoints_v1.0_public.csv`, `mlperf_endpoints_all_versions.csv` (its v1.0 rows)
and `endpoints_v1.0_system_power.json` are rebuilt from these folders by
`artifact/repro/build_endpoints_index.py`; `reproduce.sh` runs it with `--check` before the analyses and
fails if any file differs from the rebuild. The rebuild reproduces the 137 rows of the two November cohorts
byte for byte and adds the rows of cohort 2026-12-C0. `endpoints_v1.0_all137.json` is the November harvest's
listing and is read by no unit.

`artifact/analyses/interactivity/analysis.py` (key `data_freeze`) checks offline that every local file's
git blob SHA-1 equals the entry in the saved listing for its cohort. Its note says the pinned
values are root tree SHAs and that the commit SHA is not in `data/raw`; the re-pull check shows
they are commit SHAs (see Known issues below).

**Re-pull before submission.** Run, from the paper folder:

```bash
/usr/local/bin/python3 artifact/repro/repull_check.py                  # needs `gh` logged in; read-only
/usr/local/bin/python3 artifact/repro/repull_check.py --fetch-changed  # also download and diff changed files
```

For each pinned snapshot it fetches the commit and its recursive file listing from the repository host, compares
that listing entry by entry with the one saved in `data/raw`, matches the git blob SHA-1 of every
local file against it, lists the repository's branches to see whether the cohort branch has moved
past the pin, and (if it has) lists the files the newer commit changes. With `--fetch-changed` it
downloads each differing blob and writes `diff -u` against the local copy. Every output (raw API
responses, `report.json`, `blobs/`, `diffs/`) goes to `--out` (default
`$TMPDIR/repull-<UTC stamp>/`); it refuses an `--out` inside `data/raw` and never writes there.

Exit status and what to do:

- `0`: the local files equal the pinned commits and no cohort branch has moved. The freeze is current.
- `3`: the local files equal the pins, but upstream has moved (corrections or late results). Read
  `report.json` `upstream_changes_since_pin` and the diffs. Updating the snapshot means re-running
  the harvest with new pins in the shared raw-data checkout (not from this folder), then
  `artifact/reproduce.sh` and a review of every changed `results.json` value.
- `1`: a local file differs from, or is missing in, its pinned commit. The snapshot no longer
  matches its pin; stop and find out why before submitting.
- `2`: usage or network error.

Result on 2026-11-24: exit 0. C0 1734/1734 local files match the pin, C1 499/499, v0.7
1250/1250; no local-only files; the fetched listings equal the saved ones; each cohort branch
still points at its pinned commit. Upstream-only files (45, 19, 52) are files the harvest did not
copy (sample index maps, logs, repository housekeeping files). These local counts include dot
files, which is why they exceed the `data_freeze` counts (1728, 495).

## Determinism

- `results.json` files embed their own run time (`run_utc`) and the sha256 of upstream results files,
  so their bytes differ from run to run even when every value is the same; compare the results block.
- Every figure script calls `isca_style.ensure_deterministic_env()`, which re-executes it with
  `PYTHONHASHSEED=0`, `SOURCE_DATE_EPOCH=1700000000`, and `TZ=UTC`; figure PDFs, SVGs, and PNGs repeat
  byte for byte (the PDF creation date reads 2023-11-14 by design).
- The LaTeX step sets `SOURCE_DATE_EPOCH=1700000000`, the same fixed value as the figures (no git needed), so `main.pdf` has a fixed creation
  date and `/ID`. `FORCE_SOURCE_DATE` is not set, so no typeset text depends on it.

## Known issues

- Path strings that are part of an output were left as they were, so that outputs stay identical:
  results values that name a source by its old path (for example endpoints `fig5_label_checks` source
  `figures/fig5_endpoints_architecture.{svg,png}`, interactivity `prereg_sha256` source
  `analysis/interactivity/PREREG.md`, several `source=` strings that say `analysis/<unit>`), the first
  comment line of `tables/tab02_endpoints/table_endpoints.tex`, the `%` comment lines of the
  hand-written `tables/tab04_related/table_related.tex`, and the check snippet inside
  `figures/fig05_endpoints_architecture/fig5_endpoints_architecture.provenance.md` (which also names the
  paper folder by absolute path). `results.json` manifests and code comments may also still say
  `analysis/<unit>`; the folder is now `artifact/analyses/<unit>`.
- `analyses/interactivity/results.json` `data_freeze.note` says the pinned values are root tree SHAs
  and that the commit SHA is not in `data/raw`; they are commit SHAs (see the data freeze above). Its
  `audit_curve_raw_ids` and its `manifest.cwd` record absolute paths, so the file's bytes depend on
  where the folder is checked out.

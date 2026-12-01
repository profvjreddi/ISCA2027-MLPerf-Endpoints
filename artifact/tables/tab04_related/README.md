# Table IV: serving benchmarks and tools compared (hand-written)

Paper label `tab:related-compare`, printed as Table IV on page 12 of the compiled `main.pdf` (from `main.aux`). Column width (`table`). Included by `sections/sec7_related.tex` as `\input{artifact/tables/tab04_related/table_related}`. The folder name (`tab04`) predates the current numbering; the printed number is IV.

## Caption (as compiled)

> Serving benchmarks and tools (filled circle yes, half-filled circle partial, open circle no).

The symbols are `\cmY` (`\CIRCLE`), `\cmP` (`\LEFTcircle`), and `\cmN` (`\Circle`), defined at the top of `table_related.tex`.

## Layout

- Five rows: SPECpower, MLPerf Inference, InferenceX, GenAI-Perf (three benchmarks and one benchmarking tool), and Endpoints v1.0 (bold, below a rule). Each row except Endpoints carries its citation.
- One benchmark column plus seven criteria columns, in order: **Client-timed**, **Load sweep**, **Multi-turn**, **Output check**, **Power**, **Per-point config**, **Peer review**. Every criteria cell is one of the three symbols.
- Notes under the table define the columns: client-timed, a client outside the system starts and stops the clock; load sweep, a required curve over load levels (with how MLPerf Inference and the user-driven tool differ); output check, a required accuracy or output test; power, metered at every load level (yes) or optional, telemetry, or rated (partial); multi-turn, a defined, timed multi-turn workload (partial for an optional mode or one single-stream replay); per-point config, the parallelism, batching, and precision recorded at each load point; peer review, review by competing submitters before a result is final. Grade changes in rounds 43, 45, and 46 are logged at the end of `SOURCES.md` and supersede earlier sections there.

## This table is hand-written

No script generates it, so there is no `provenance.yml`; `artifact/verify/check_provenance.py` lists this folder as hand-written. Every cell is the authors' reading of public sources, not a computed value.

- The source of each cell, one line per cell with the quoted passage and its URL, file, or section line, is in [`SOURCES.md`](SOURCES.md), one section per row (SPECpower; MLPerf Inference; InferenceX and GenAI-Perf; MLPerf Endpoints v1.0).
- How the cells map onto the current symbols (Client-timed from "Timed at"; Load sweep from sweep, levels, user-chosen, or one point; the other columns unchanged) is in `SOURCES.md`, sections "Table simplification" and "Power column added", which also give the Power mapping (metered = yes; optional, telemetry, or rated = partial).
- `SOURCES.md` also keeps sections for rows dropped from the table but still cited in the Related Work text, and a list of unverified cells.

## Files

- `table_related.tex`: the table as `\input` by the paper. Its leading `%` comment lines are an edit history and name older folder paths.
- `SOURCES.md`: the source of every cell and the column definitions.
- `README.md`: this file.

## How it is checked

- `artifact/verify/prose_numbers.py` scans this file like a section, because a section `\input`s it. The table prints no record-derived number.
- The cell symbols are not computed; check them against `SOURCES.md`.

## Rebuild

Nothing to rebuild. Edit `table_related.tex` and `SOURCES.md` together.

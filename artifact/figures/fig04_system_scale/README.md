# Figure 4: System scale by round (Lesson 3)

Paper label `fig:scale`, printed as Figure 4 on page 6 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec3_lesson3.tex` as a column-width figure.

## Caption (as compiled)

> The median Inference system never grew past one eight-accelerator server, while the largest reached 512 accelerators in v6.1. Rows are rounds, each with its number of systems (n), counting each submitter's system name once per round at its largest configuration. (a) Share of Closed datacenter Inference systems with more than eight accelerators. Every system was a single node through v4.0 (shaded rows and bracket), and multi-node systems appear from v4.1 (dotted line). (b) Median (blue squares) and largest (red dots) accelerators per Inference system, on a log axis. CPU-only systems are excluded.

## Files

- `plot.py`: reads only the `results.json` named under Inputs and writes `fig4_system_scale.pdf` (the file the paper includes) and `fig4_system_scale.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/lesson3/results.json`](../../analyses/lesson3/results.json), keys read (from `provenance.yml`): `inf_release_dates`, `system_bins_by_round`, `systems_by_round`, `early_systems_v07_v40`, `early_systems_single_node`, `max_system_early_v07_v40`, `early_gt8_max_accelerators_per_node`, `first_multinode_round`. Method: [`lesson3/METHOD.md`](../../analyses/lesson3/METHOD.md).

## What each visual element encodes

The unit is a distinct system: each system counts once per round, however many benchmarks it ran. Rows are Inference rounds (`inf_release_dates`), v0.7 at the top to the latest at the bottom, shared by both panels. The left gutter prints each round and, under the header "n", its system count (`system_bins_by_round.<r>.n`). A column right of panel (b) prints the release year ('YY) centered on its rounds, with a thin bracket when a year holds two rounds.

- Rows v0.7 to v4.0 are shaded light slate in both panels, and a dotted slate divider runs under v4.0 across both panels and the gutter between them; a small extra gap separates the two groups of rows.
- (a) Panel title ">72 from" the first round with a nonzero share above 72 accelerators. One horizontal stacked bar per round: share of distinct Closed datacenter systems with at least one accelerator that have more than 8 accelerators, split into more than 72 (vermilion red, from zero) and 9 to 72 (gray, stacked after it) (`system_bins_by_round.share_gt72`, `share_9to72`). The x axis is "Share >8 accel. (%)", 0 to 40. Legend above the panel: ">72", "9–72".
- (a) A slate bracket at the right of the panel spans rows v0.7 to v4.0, labeled in bold "Single-node only (≤`max_system_early_v07_v40`)". A second label under the divider, "rest ≤8 accel.", prints the range (minimum to maximum) of the at-most-8 share over all rounds (`share_le8`); that share is not drawn as a bar.
- (b) Panel title doubles as the key: a hollow blue square and "Median ≤8;", then a red dot and "largest" with the latest round's maximum. One median-to-maximum dumbbell per round of accelerators per distinct Inference system (`systems_by_round.median`, `.max`) on a log2 x axis: hollow blue square at the median, filled vermilion dot at the maximum, joined by a gray segment for rows through v4.0 and a translucent red segment after. Gray dashed vertical references at 8 and 72 are labeled "8 (server)" and "72 (rack)" above the panel. A bold label under the divider reads "Multi-node from" `first_multinode_round`, and the latest round's maximum is printed in red beside its dot.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:46-47`: rows are the rounds of `inf_release_dates`, in stored order; `:52` `last_early` = last round `<= "v4.0"` (string order), the end of the shaded single-node rows.
- `plot.py:54`, `:56`: asserts that every early system is single-node and that the early maximum is a per-node count.
- `plot.py:62-75`: the drawn tails (`share_9to72`, `share_gt72` x 100) and the medians and maxima are checked against the `results.json` values and a PASS line is printed.
- `plot.py:77`: `first_gt72` = first round with `share_gt72 > 0`, printed in the panel (a) title (`:199`).
- `plot.py:80-81`: rows after `last_early` shift down 0.45 row; the divider sits midway between v4.0 and the next row (placement only).
- `plot.py:90-93`, `:188-194`: the shaded early rows, the dotted divider in both panels, and its connector across the gutter.
- `plot.py:97-102`: round names and per-round n (thousands separator) in the left gutter.
- `plot.py:106-117`: release years grouped by calendar year from `inf_release_dates`, printed as 'YY.
- `plot.py:125-128`: stacked horizontal bars, >72 from zero and 9 to 72 starting at the >72 value; x axis 0 to 40 (`:120`).
- `plot.py:129-133`: the bracket is drawn at fixed data coordinates spanning the first eight rows (v0.7 to v4.0), not computed from `last_early` (placement only).
- `plot.py:142`: `max_system_early_v07_v40` printed with `:g` in the bracket label.
- `plot.py:145-149`: `share_le8` x 100; its minimum and maximum over all rounds printed with `.0f` in the "rest" label.
- `plot.py:155-159`: log2 x axis in panel (b), range 2 to 1800, ticks 2 to 512; reference lines at 8 and 72 (`:163-164`) are bin edges, not data.
- `plot.py:165-174`: dumbbell segments from median to maximum and their markers.
- `plot.py:181-186`: the multi-node label prints `first_multinode_round`; the last-round maximum is printed with `:g` at 1.36 x its value (placement and formatting only).
- `plot.py:209-212`: the panel (b) title prints the last-round maximum with `:g`. The "≤8" after "Median" is a fixed string; `plot.py` does not check it against `systems_by_round`.
- `plot.py:229-248`: overlap assertions on rendered boxes (legend above panel (a), title inside the figure, the multi-node and endpoint labels versus the dumbbells, the single-node and rest labels versus the bars, the two reference labels); no output change.

## Caveats

- The bin edges 8 and 72 are reference values, not data.
- CPU-only systems are dropped from both panels.
- Panel (a) draws only the share above eight accelerators; the at-most-8 share appears only as the printed range.
- The single-node bracket's span is a layout constant; the shading and divider follow `last_early`.

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig04_system_scale && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

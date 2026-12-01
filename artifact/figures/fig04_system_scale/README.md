# Figure 4: System scale by round (Lesson 3)

Paper label `fig:scale`, printed as Figure 4 on page 6 of the compiled `main.pdf` (from `main.aux`). Included by `sections/sec3_lesson3.tex` as a column-width figure.

## Caption (as compiled)

> The median Inference system never exceeded eight accelerators while the largest grew past one rack. (a) Share of Closed datacenter Inference systems per release by accelerators per system (light gray at most eight, blue 9 to 72, black more than 72). The bracket marks rounds through v4.0, all single-node, the dotted line v4.1, where multi-node systems begin, and the teal line the share of Closed Training systems above eight accelerators. Each submitter's system name counts once per round at its largest configuration, however many benchmarks it ran, and full 72-accelerator racks fall in the blue bin. (b) Median (blue) and largest (red) accelerators per Inference system, log axis. CPU-only systems are excluded.

## Files

- `plot.py`: reads only the `results.json` named under Inputs and writes `fig4_system_scale.pdf` (the file the paper includes) and `fig4_system_scale.png` (300 dpi preview).
- `provenance.yml`: generated when `plot.py` runs (see Rebuild). Not hand-written.
- `README.md`: this file.

## Inputs

- [`artifact/analyses/lesson3/results.json`](../../analyses/lesson3/results.json), keys read (from `provenance.yml`): `inf_release_dates`, `system_bins_by_round`, `systems_by_round`, `trn_systems_by_round`, `early_systems_v07_v40`, `early_systems_single_node`, `max_system_early_v07_v40`, `early_gt8_max_accelerators_per_node`, `first_multinode_round`. Method: [`lesson3/METHOD.md`](../../analyses/lesson3/METHOD.md).

## What each visual element encodes

The unit is a distinct system: each system counts once per round, however many benchmarks it ran. Both panels share one calendar axis (each round at its release date); panel (a) prints round names under its bars and panel (b) prints years. Faint vertical year lines run through both panels.

- (a) Panel header "Inference systems by size". One stacked bar per Inference release: share of distinct Closed datacenter systems with at least one accelerator, binned by accelerators per system, light gray at most 8, blue 9 to 72, black more than 72 (`system_bins_by_round`). Below each bar, the rotated round name and, in a separate row after "n =", the system count.
- (a) The teal line with hollow teal markers is the share of Closed Training systems above eight accelerators (`trn_systems_by_round.share_gt8`; CPU-only systems excluded), each marker at its own Training release date; the first Training round is labeled in teal.
- (a) A slate bracket above the bars spans the first round through v4.0, labeled that every system is one node and that blue there means one server with 9 to `max_system_early_v07_v40` accelerators. A dotted slate line just before the `first_multinode_round` bar is labeled "multi-node from" that round.
- (a) Legend under the panel: the three bins and "Training >8 accel.".
- (b) Panel header "Inference system size, CPU-only dropped". Median (blue) and largest (vermilion red) accelerators per distinct Inference system per round (`systems_by_round`) on a log2 axis, with gray dashed references labeled "8-accel. server" and "72-accel. rack". Direct labels: "largest system", "median system", the last round with its maximum, and the first round and first multi-node round at their median markers.

## Display transforms

Every operation between a `results.json` value and the page. None changes a stored value. Line numbers refer to the current `plot.py`.

- `plot.py:49`, `:69`: release dates to Matplotlib date numbers; both panels share this axis (`sharex`, `:54`), and `:85` hides panel (a)'s year labels. `:79-81` draw faint year lines in both panels.
- `plot.py:64`: bin shares x 100 (`system_bins_by_round.<r>.share_*`) for the percent axis; `:67` stacks them (cumulative sum).
- `plot.py:68-70`: Training `share_gt8` x 100; Training rounds whose share is null are dropped.
- `plot.py:47`: `last_early` = last Inference round `<= "v4.0"` (string order), the end of the single-node bracket.
- `plot.py:97`: per-round n printed with a thousands separator.
- `plot.py:104-107`: the bracket spans the first round to `last_early`, widened by half a bar (`bw` = 110 days, `:61`).
- `plot.py:108`, `:112`: asserts that every early system is single-node and that the early maximum is a per-node count; `:116-119` print `max_system_early_v07_v40` with `:g` in the bracket label.
- `plot.py:120-125`: dotted line before the `first_multinode_round` bar and its label (round name from results).
- `plot.py:139-143`: log2 y axis in panel (b), range 2 to 1024; reference lines at 8 and 72 (`:134-136`) are bin edges, not data.
- `plot.py:147-151`: "largest system" label at the mean x of v0.7, v1.0, v1.1 and 1.45 x their maximum; "median system" between rounds 5 and 6 at median / 1.3; last-round maximum printed with `:g` (placement and formatting only).
- `plot.py:153-157`: round names placed at the first round and at `first_multinode_round`.
- `plot.py:163-191`: overlap assertions on rendered label boxes (labels versus markers in (b), labels versus the Training line in (a), bracket label versus multi-node label, legend versus round labels); no output change.

## Caveats

- The bin edges 8 and 72 are reference values, not data.
- CPU-only systems are dropped from both panels.
- Training uses the per-era system-total field (lesson3 METHOD).

## Rebuild

The figure is rebuilt with everything else by `artifact/reproduce.sh` from the paper folder. To rebuild only this figure after the analyses have run (their `results.json` and `inputs.json` must be current):

```bash
cd artifact/figures/fig04_system_scale && /usr/local/bin/python3 plot.py
```

Each run rewrites `provenance.yml` here (`artifact/common/provenance.py`): the paper label, the script and its sha256, the command, the git commit and dirty flag, the Python and package versions, every `results.json` read with its sha256 and the exact results keys read, every raw input behind those results with its sha256, and the sha256 of each output. The script exits 1 if a raw input or `results.json` no longer matches its unit's `inputs.json` ledger. `artifact/verify/check_provenance.py` re-checks the record later.

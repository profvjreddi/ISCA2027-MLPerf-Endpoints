# Method: do curves of different submitters cross?

Script `analysis.py` reads two upstream results files and writes `results.json` (manifest with input and script SHA-256, then every number with its filter).

## Question
On the same model, does the order of two submitters' v1.0 multi-turn curves depend on the per-user rate a deployment requires? If it does, a single operating point would rank them differently depending on where it is taken.

## Inputs
- `artifact/analyses/interactivity/results.json` `fig_series`: each v1.0 multi-turn curve's measured frontier (whole-turn per-user rate x, system throughput y), submitter, accelerator class, accelerators, cohort. CPU curves are excluded (one curve, never in a shared range).
- `artifact/analyses/endpoints/results.json` `display_names`, `model_labels`: public model names.

## Rule
Each curve is the official step frontier, f(x) = the largest throughput among its frontier points with per-user rate at least x. No interpolation. For each pair of curves on one model from different submitters, the shared range runs from the larger of the two minimum rates to the smaller of the two maximum rates. On every frontier rate of either curve inside that range, rel(x) = f_a(x)/f_b(x) - 1. The pair crosses if rel takes both signs. `flip_rates` lists the rates where the sign changes.

## Keys
`pairs` (one record per pair), `n_pairs`, `n_pairs_crossing`, `n_pairs_crossing_same_accelerator_class`, `n_pairs_crossing_same_class_and_size`, `crossing_models`.

## Caveats
- Each point is one run. The paper reports that overlaid curves on the same tray lie 1.17 to 1.31 times apart and share serving stacks, so small sign changes near equal throughput are within run-to-run and configuration variation. Pairs with many flips at low per-user rates (closely spaced points) cross repeatedly where the curves nearly coincide; only the sign at the two ends and the size of the gap should be read.
- Pairs with different system sizes (Kimi K3: 32 vs 48 accelerators) compare systems, not hardware.

# Software unit method: same-hardware curve families in v1.0 (Section V-C)

`analysis.py` reads only `data/raw` and `artifact/analyses/endpoints/results.json` (it asserts that its Sub-label rule reproduces the endpoints `submitter_anonymization`) and writes `results.json`, whose `manifest` records the script hash, the command, and input hashes. Rerun: `python -I artifact/analyses/software/analysis.py`.

## Corpus check

v1.0 holds 21 curves and 190 points (10/4/7 curves, 100/37/53 points in 2026-11-C0, 2026-11-C1, 2026-12-C0); all 190
points are `state: complete`. Keys `v10_curves`, `v10_points`, `v10_*_by_cohort`, `v10_points_not_complete`.

Sub-X rule (curves per submitter folder over all three cohorts; most curves, then earliest cohort, then name) gives
Sub-A Sub-A (7), Sub-B Sub-B (6), Sub-C Sub-C (5), Sub-D Sub-D, org Sub-E, Sub-F Sub-F, as expected
(`submitter_anonymization`). This differs from the labels inside `artifact/analyses/interactivity/results.json`, which

## Pair selection (outcome-blind)

Same-hardware family = same submitter, model, accelerator model, accelerator memory, accelerators per node, node count,
host processor model (`hw_key`). Exactly two families exist in v1.0 (`same_hardware_families_found`), both Sub-B on
DeepSeek-V4.1-Flash:

- HBM3 eight-accelerator server: three curves, all 2026-12-C0, all on one host (provenance `host:`), runs 2026-10-21 to 2026-11-02.
  Stacks: stock framework nightly (no patches), + MoE kernel patches, + MoE and sparse-attention decode patches (plus a
  memory-buffer patch). Same base image digest for all three.
- HBM3e eight-accelerator server: 2026-11-C1 curve (framework 0.30.0, runs 2026-10-10/11 on three hosts) and two
  2026-12-C0 resubmissions (framework 0.32.0 unmodified; 0.32.0 + custom patch), runs 2026-11-05/06 on two other hosts of the same server model.

Within a family the curves are ordered by the median client start time of their points (measured, from
`server_configs/README.md` or `point.yaml`); the earliest is the baseline. This order matches stack layering on both
servers, and it was fixed before looking at ratios.

Excluded from the software claim: Sub-A's HBM4 tray DeepSeek-V4.1-Flash curves (2026-11-C1, 4 accelerators,
aggregated DEP4; 2026-12-C0, 24 provisioned, 20 or 24 engaged per point from `src/.../point_<c>/*_config.yaml`
`SLURM_NODES` x 4, disaggregated prefill/decode, forked framework build). Per engaged accelerator its peak ratio is 1.06
and its matched-rate ratio runs 1.08 to 5.10 (1.12 at 50, 1.42 at 100, 2.76 at 200 tok/s/user), but scale, pool
layout, and software change together (`scale_changed_pairs`). No other same-platform software pair exists: Sub-A's
other cross-cohort curves change platform (HBM3e to HBM4).

## Comparisons (one scoring path for all pairs)

- Peak ratio: max tps over max tps (measured values; ratio derived).
- Shared concurrencies: tps and E2E interactivity ratios at equal concurrency; in all four pairs, 7 of 7 later points are
  higher on both axes (`*_dominating_points`).
- Matched E2E interactivity: frontier = non-dominated (e2e, tps) points; throughput between frontier points by log-log
  linear interpolation (same rule as `artifact/analyses/interactivity`); 64 log-spaced rates over the shared frontier
  range; min, max, geomean reported. Interpolated values are not official (rules s5.2).
- Step ratio (no interpolation): for each baseline frontier point, the best later-curve frontier throughput at an equal or
  higher E2E interactivity, over the baseline throughput. Where the later curve has no point as slow as the baseline
  point, it pairs with a faster later point, which understates the gain. Step minima range 1.14 to 1.91.
- Control: different submitters, same model, accelerator model, accelerator count, and identical serving-framework string
  (trailing parenthetical removed), both packages holding the official dataset SHA-256. Three such pairs exist; the Kimi
  K3 pair (Sub-A vs Sub-E) fails the hash check and is reported but not used. The two used pairs (HBM3e tray
  platform, 4 accelerators, DeepSeek-V4.1-Flash and Qwen3.6-35B-A3B, Sub-A vs Sub-C, 2026-11-C0) lie at most 1.21x apart
  (geomean fold at most 1.11x). The controls run on a different platform from the Sub-B servers; they estimate
  cross-site spread for a shared stack, not run-to-run noise on the Sub-B servers. The 1.17 and 1.21 values agree with
  `artifact/analyses/interactivity` overlays (1.17, 1.21).
- 3 of 32 step ratios (all from the HBM3e 0.30 -> 0.32 upgrade, at 36 to 74 tok/s/user) fall at or below 1.21.

## Declared differences within each pair (from files, `pairs.*.settings_differing_at_shared_conc`, `server_flags_differing_at_shared_conc`)

- HBM3e 0.30 -> 0.32: framework release (and its bundled libraries, e.g. a newer attention-kernel library per
  `docs/software_disclosure.md`); `gpu-memory-utilization` 0.85 -> 0.90 at c512 only; same layout (TP8 at c32-64, TP2xDP4
  from c128), same drafter k=5, same max-num-seqs and batched tokens, same trajectories per point. Different physical
  nodes of the same server model (provenance `host:`).
- HBM3e 0.30 -> 0.32 + patch: also the custom patch (sparse-attention indexer kernels, scheduler change), FP8 activation
  quantization in the expert GEMMs (W4A8; a numerics change disclosed in `point.yaml`), MXFP8 linear kernels routed to an
  emulation path, larger graph-capture size, `max-num-batched-tokens` at c32-64, and drafter k=3 from c128.
- HBM3 stock -> patched: patched image (kernel patches), graph capture mode (FULL_DECODE_ONLY -> FULL_AND_PIECEWISE),
  max-num-seqs, explicit prefix caching, max-model-len, bounded SWA replay flag, warmup (0 requests -> 1 or 153 synthetic
  requests), and at high concurrency the stock curve issues more trajectories per point (up to 3,065 vs 2,452), so its
  timed window covers more dataset passes. The MoE-kernel curve's c512 point uses TP2xDP4 instead of TP4xDP2.

## Measured vs derived vs assumed

- Measured (published): tps, e2e_avg_interactivity, inline accuracy score (`accuracy_results.json`, dataset
  `performance`), SWE-bench score at mandatory points, mean output length per turn, client start times, hosts.
- Derived: every ratio, peak, frontier, interpolation, geomean, run-date gap, rated kW (component sum with the rules'
  overhead fraction; 9.9 kW HBM3, 9.73 kW HBM3e).
- Assumed: cohort publication dates (C0 first Wednesday, C1 third Wednesday; 2026-11-18 and 2026-12-02), from the
  paper's Section IV-D reading of the rules. No result file carries a publication date. The 14-day cohort gap is
  therefore assumed; the 26-day run gap is measured.

## Caveats and what the data cannot support

- One run per point; no repeat runs exist, so run-to-run variance on these servers is unknown.
- Cannot attribute gains to individual changes: each later stack changes several settings at once.
- HBM3e curves ran on different physical nodes of one server model; host-to-host variation is folded into the gain.
- The HBM3 stock curve's extra trajectories at high concurrency change the turn mix in the timed window
  (Section V Scope and Limits notes that timed-window share moves with load).
- The HBM3e patched stack changes numerics (FP8 activations). Inline accuracy (52.5% to 53.6% over all six curves) and
  SWE-bench (0.98 to 0.99) stay in one band, but these are submitter-reported scores from one run each.
- The cross-server reordering compares different hardware and different software together; it shows that the ordering
  of two servers depends on which stacks are compared, not which hardware is faster.
- "Faster on both axes at equal concurrency" is expected in a closed loop (faster turns raise throughput at fixed
  concurrency), so it restates the shift rather than adding an independent test.
- Time framing: the HBM3 server's three stacks share one cohort, so they show dispersion across stacks on one machine,
  not gains over time; only the HBM3e pair spans cohorts.

## Independent cross-check (Codex, read-only, high reasoning effort, 2026-12-10)

Recomputed from data/raw before opening results.json, then compared:
- Agreed: HBM3 full-patch/stock peak 2.0481, matched 2.1594 to 2.3018; HBM3e 0.32/0.30 peak 1.3481, matched 1.2401 to
  1.4838; HBM3 MoE peak 1.5158, matched 1.7096 to 1.8641; HBM3e patched peak 1.7170, matched 1.7622 to 2.0353 (all to
  floating-point precision). Run gap 26.04 days (median of per-concurrency gaps 26.08). HBM3 run span 11.19 days.
  Control folds 1.2087 and 1.1725; 3 of 32 step ratios within the spread. Accuracy 52.52% to 53.59%; output length
  840 to 912 (timed-window `output_sequence_lengths.avg`; full-run field gives 820 to 881). Seeds, sampling, checkpoint
  and official dataset hash consistent across all 44 Sub-B points. Engaged counts 4 vs 20/24 reproduce.
- Checked a stronger version of the cross-server sentence: on one common interval (15.7 to 59.6 tok/s/user) the three
  geomeans are 0.587, 1.302, 1.427 (pairwise-overlap values in the draft are 0.563, 1.300, 1.453); the ordering holds.
- Disagreements fixed in writeup.tex: (1) "release is the only declared change" removed; the newer HBM3e deployment
  also changes router keep-alive/retry settings outside the server YAML and ran on different nodes. (2) The 14-day gap
  is now "cohorts scheduled 14 days apart" (assumed schedule). (3) "kernels give" replaced by "the stack with ... gives",
  and the text states graph capture, warmup, sequence cap, and conversations per point also change. (4) "Software also
  reorders the hardware" replaced by "the order of the two servers depends on which stacks are compared". (5) The HBM4
  later curve is disaggregated at 9 of 10 points, now "mostly in disaggregated pools". (6) Text names the 64-rate grid;
  sampling at every breakpoint gives a maximum of 1.4876 for the HBM3e upgrade (1.49 vs the grid's 1.48).
- Codex caution kept as a caveat: the two control pairs do not measure run-to-run variance and do not bound spread in
  general; the accuracy range from one run per point cannot establish equivalence.

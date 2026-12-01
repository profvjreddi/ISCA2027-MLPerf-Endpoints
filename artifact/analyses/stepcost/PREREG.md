# Pre-registration: step-cost model of the generation gap (unit `stepcost`)

Written 2026-11-24, before `analysis.py` existed and before any outcome below was computed in
this unit. Its SHA-256 is recorded in `results.json` (`prereg_sha256`); any edit after the first
run changes that hash and must be listed under "Amendments" at the end with the reason.

**Disclosure (not blind).** The orchestrator handed this unit an exploratory scratch fit with
numbers in view: for the three same-submitter generation pairs G1 (35B), G2 (552B), G3 (largest
MoE), median TPOT per point is close to linear in concurrency C (r^2 0.77 to 0.999), and Acc-2
lowers the intercept a by about 1.4x to 4.5x and the slope b by about 1.2x to 3x. The scratch fit
is not a receipt and no number of it is reused. The measured ratios R(x) of
`artifact/analyses/interactivity` (G1 2.8x at 200, G2 3.4x at 200, G3 4.7x at 100 tok/s/user) are
also in view. Before writing this file the experimenter looked only at metadata of the six
curves: point counts, concurrencies, and the declared configuration per point (partitioning,
drafter length, trays in use) from the `findings-curves` loader. No TPOT value was fitted in this
unit before this file was written.

## 1. Data

- Curves: the six curves of the three pairs in `artifact/analyses/interactivity` `gen_pairs`
  (G1, G2, G3; Acc-1 and Acc-2 each). Curve membership and labels are read from that unit's
  `audit_curve_raw_ids` and asserted equal to a regrouping of the public CSV.
- Per point, from the point's `result_summary.json` (path from the CSV `source_path`):
  concurrency C (CSV `concurrency`, asserted equal to `point.yaml` `concurrency`), `tpot.median`
  and `tpot.percentiles.90.0` (ns, converted to ms), `e2e_avg_interactivity`, `tps`.
- Declared configuration per point: (partition, drafter length, trays in use), from the
  `findings-curves` loader prefix executed unchanged (as `partition_base` does), its hash in the
  manifest.
- Measured ratios: `artifact/analyses/interactivity/results.json` `fig_gen_ratio_series` (the
  64-point shared-range grid, log-log interpolation) and `per_curve.*` frontiers via `fig_series`.
- No vendor specification number enters anywhere.

## 2. The fit (one scoring path for every curve and variant)

Primary: ordinary least squares, per curve, of median TPOT (ms) on C, all points of the curve
(dominated points included, since the fit describes the server's step time, not the frontier):
TPOT = a + b C. Reported per curve: a, b, their OLS standard errors, r^2, N, residual range.
Per pair: a1/a2 and b1/b2 (Acc-1 over Acc-2, so values above 1 mean Acc-2 is lower).

Robustness variants (same code path, one input swapped):
- R1 p90: p90 TPOT in place of median TPOT.
- R2 log: ln TPOT = alpha + beta ln C (power law), with C(x) = ((1000/x) / e^alpha)^(1/beta).
- R3 config: only the points that carry the curve's most common declared configuration
  (partition, drafter length, trays in use, compared as declared; ties broken by the
  configuration of the lowest concurrency); fitted only if that set has at least 3 points,
  otherwise reported as NA with the count.
- R4 whole-turn: 1000 / `e2e_avg_interactivity` (ms per output token over whole turns) in place
  of median TPOT, so the model lives on the same axis as the Model view.

## 3. The prediction test

Model. At a required per-user rate x (tok/s/user), the supportable concurrency is
C_i(x) = (1000/x - a_i) / b_i, and throughput is about x C_i(x), so the modeled ratio is
R_model(x) = C_2(x) / C_1(x) (Acc-2 over Acc-1). This is a fitted model, not a measurement.

Measured R(x): the interactivity unit's 64-point grid `fig_gen_ratio_series.<pair>.series` on
the e2e_avg_interactivity axis (primary). In the primary test the model's x is read as that same
number (the model treats the required whole-turn rate as a decode rate; R4 removes this
mismatch).

Error per grid point: |ln R_model(x) - ln R(x)|. Where C_1(x) <= 0 or C_2(x) <= 0 the model
predicts no supportable user although both systems were measured there; the error is then +inf
(it counts against the model in the median; the count is reported).

Statistic per pair: median absolute log error (MALE) over the grid. **Pass on a pair:
MALE < ln 1.25 (0.2231), that is, the model is within 25% of the measured ratio at the median
grid point.** Also reported: maximum absolute log error, and the share of grid points within
ln 1.25.

**Primary decision: the model explains the growth of the generation gap only if the primary
fit passes on all three pairs.**

Secondary (reported with the same threshold, not used for the decision):
- S1 measured-point ratios: R_step(x) = T_step,2(x) / T_step,1(x), with T_step the best measured
  throughput among frontier points with interactivity >= x (the interactivity unit's step rule),
  evaluated at every frontier x of either curve inside the shared range. No interpolation.
- S2 decode axis: measured R on the decode-rate axis (x = 1000 / median TPOT), computed with the
  interactivity unit's frontier and log-log interpolation rules applied to (decode rate, tps), on
  a 64-point log grid of the shared decode-rate range; compared with the primary fit.
- Each robustness variant R1 to R4 against the primary measured grid.

## 4. The decomposition

R_model(x) = F(x) x S, exactly, with
- floor factor F(x) = (1000/x - a_2) / (1000/x - a_1) (swap the floor to Acc-2's, keep Acc-1's
  slope), and
- slope factor S = b_1 / b_2 (swap the slope, keep Acc-1's floor); S does not depend on x.

Because the product is exact, the shares are order-free: floor share(x) = ln F(x) / ln R_model(x),
slope share = ln S / ln R_model(x). Reported per pair at every target inside the shared range,
at the largest shared target, at the smallest grid point and the largest grid point.

**D1 (pre-registered): the floor carries the growth.** At the largest shared target the floor
share exceeds 0.5 on all three pairs, and on each pair the floor share is larger at the largest
grid x than at the smallest grid x. D1 is evaluated on the primary fit only, and only claimed if
the primary prediction test passes on that pair.

## 5. Failure sentences (fixed now)

- If the primary MALE is ln 1.25 or more on any pair: "A linear step-cost model fitted to each
  curve does not reproduce the measured generation ratio within 25% on <pairs>; the paper may
  report the linear fits descriptively (TPOT rises close to linearly with concurrency, r^2 range)
  but may not say that the floor and slope explain the growth of the gap."
- If D1 fails on any pair: "The floor does not carry the growth on <pairs>"; the paper may not
  attribute the growth of the gap to per-step costs independent of batch.
- If R3 (fixed configuration) cannot be fitted on a curve, the paper must say that the fit on
  that curve joins several declared configurations.

## 6. What the paper may and may not say (fixed now)

- a and b are fitted from published points; they mix hardware and software (each curve's
  framework, partitioning, drafter, precision) and, on G3, configurations that change along the
  curve. They are not hardware constants and are never compared with specification sheets.
- The roofline reading (floor = per-step costs independent of batch such as weight reads, launch
  and communication; slope = per-user costs such as KV reads and per-token compute) is an
  interpretation, labeled as such, not a measurement.

## 7. Figure rule (fixed now)

Figure 7d is redrawn from measured-point ratios (S1) in every case. The modeled R(x) line is
added to panel d only if the primary test passes on all three pairs; otherwise the model is
reported in text (or not at all) and panel d shows measured points only.

## Amendments

1. 2026-11-24, after the first run (original SHA-256
   `429a27bcb10699b9b57c459aac55ce34812e6882b73ea41e164f9b7b16478e96`). Figure only; no test,
   threshold, or decision changed. Drawn at every frontier x of either curve, the S1 ratios
   alternate by construction: at an Acc-2 frontier x the numerator is that measured Acc-2 point
   and the denominator a faster Acc-1 point, and at an Acc-1 frontier x the reverse, so the marks
   zigzag between two bands. Figure 7d therefore draws the S1 ratios at Acc-1 frontier points
   only (each measured Acc-1 point against the best measured Acc-2 point at the same or higher
   interactivity, conservative for Acc-2). All S1 ratios stay in `results.json`
   (`fig7d_series.*.measured_points`), and the S1 score is computed on all of them as registered.

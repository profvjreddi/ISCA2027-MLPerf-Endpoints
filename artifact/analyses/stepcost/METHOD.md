# Step-cost unit method: a fitted model of the Acc-2 over Acc-1 generation ratio

`analysis.py` reads `data/raw` (the v1.0 public CSV, each point's `result_summary.json` and `point.yaml`), the interactivity unit's `results.json` (pair membership, the measured ratio grid, the frontier points), and the `findings-curves` loader prefix (declared configuration per point, executed unchanged as `partition_base` does; its hash is in the manifest). It writes `results.json`. The tests were fixed in `PREREG.md` before any fit was computed; the first-run SHA-256 was `429a27bc...8e96` and the file now carries one figure-only amendment (current hash in `prereg_sha256`). Nothing is sampled.

Kinds. measured: per-point TPOT, interactivity, tps (`points`). derived: measured-point ratios (S1,
S2). modeled: every fitted parameter, every modeled ratio, every decomposition share. No vendor
specification number is used anywhere.

## What the model is

For each curve, an ordinary least-squares line of median time per output token (TPOT, ms) on
concurrency C: TPOT = a + b C. Read as a cost per decode step, a is the part that does not grow with
the number of users (the floor) and b the increment per added user (the slope). If each user needs a
per-user rate x, the step time may be at most 1000/x ms, so the supportable concurrency is
C(x) = (1000/x - a)/b and throughput is about x C(x). The ratio of two systems at the same x is then
R_model(x) = C_2(x)/C_1(x), and it factors exactly into a floor factor F(x) = (1000/x - a_2)/(1000/x - a_1)
and a slope factor S = b_1/b_2. S does not depend on x, so in this model any growth of the ratio with
x comes from the floor by construction; the test is whether the model reproduces the measured ratio.

This is a fitted model, not a measurement. a and b mix hardware and software: each curve has its own
framework release, partitioning, drafter length and precision, G1 and G2 pair a C0 curve with a C1
curve, and on G3 the declared configuration changes along both curves (5 and 8 distinct
configurations; `curves.*.n_declared_configs`). The roofline reading (floor = per-step costs
independent of batch, such as weight reads, launch and communication; slope = per-user costs, such as
KV reads and per-token compute) is an interpretation only.

## Fits [`fits`, `fit_ratios`, `primary_r2_range`]

| Pair | a (ms), Acc-1 / Acc-2 | b (ms per user), Acc-1 / Acc-2 | a1/a2 | b1/b2 | r^2 Acc-1 / Acc-2 |
|---|---|---|---|---|---|
| G1 35B | 1.160 / 0.261 | 0.0190 / 0.0092 | 4.45 | 2.07 | 0.999 / 0.989 |
| G2 552B | 4.117 / 2.481 | 0.0051 / 0.0044 | 1.66 | 1.16 | 0.830 / 0.983 |
| G3 largest | 12.51 / 9.21 | 0.0357 / 0.0118 | 1.36 | 3.02 | 0.910 / 0.771 |

Median TPOT is close to linear in C on G1 (r^2 0.99 or more) and less so on G2 Acc-1 and on G3 (0.77
to 0.91). The scratch description (r^2 0.77 to 0.999; floor ratios about 1.4 to 4.5; slope ratios
about 1.2 to 3) reproduces.

## Prediction test [`prediction_test`, `primary_decision`, `threshold_fraction`]

Error = |ln R_model(x) - ln R(x)| on the interactivity unit's 64-point grid; pass if the median (MALE)
is below ln 1.25 = 0.223 (model within 25% at the median grid point); +inf where a modeled
concurrency is zero or negative although both systems were measured there.

| Variant | G1 | G2 | G3 |
|---|---|---|---|
| **Primary (median TPOT, linear)** | **0.060 pass** | **0.457 fail** (6 of 64 grid points undefined; model 0.65x measured at the median) | **0.243 fail** (13 undefined; model 1.23x) |
| R1 p90 TPOT | 0.047 pass | 0.385 fail | 0.502 fail |
| R2 power law (ln TPOT on ln C) | 0.220 pass | 0.249 fail | 0.134 pass |
| R3 modal declared configuration | 0.074 pass | 0.457 fail (same points) | 2.255 fail (Acc-2 modal set has 3 points) |
| R4 whole-turn ms per token (1000/x) | 0.069 pass | 0.151 pass | 0.260 fail |
| S1 measured-point ratios (step rule) | 0.141 pass | 0.492 fail | 0.427 fail |
| S2 decode-rate axis | 0.063 pass | 0.493 fail | 1.542 fail |

**Primary decision: the model does not explain the growth of the generation gap** (passes on G1 only). Failure sentence (PREREG s5): a linear step-cost model fitted to each curve does not reproduce the measured generation ratio within 25% on G2 and G3. The axis mismatch between TPOT and whole-turn interactivity does not explain the failure on G3 (S2 and R4 both fail there). On G2 the Acc-1 line lies above the measured TPOT of the low-concurrency points (2.58 ms measured at C = 16 against an intercept of 4.12 ms; residuals run from -1.6 ms at low C through +2.3 ms at C = 512 back to -1.7 ms at C = 2,048, a concave shape), so the modeled Acc-1 floor cuts off users the system did serve. On G3 the fixed-configuration fit has too few points on Acc-2 and the all-points fit joins many configurations. Post hoc and not used for any decision: the power-law variant R2 is within 25% on G1 and G3 and just outside on G2 (0.249), so TPOT bends below a straight line in C on these curves.

## Decomposition [`decomposition`, `D1`]

| Pair | x | floor factor F | slope factor S | R_model | floor share |
|---|---|---|---|---|---|
| G1 | 100 | 1.10 | 2.07 | 2.28 | 0.12 |
| G1 | 200 | 1.23 | 2.07 | 2.55 | 0.22 |
| G1 | 556 (grid max) | 2.41 | 2.07 | 4.97 | 0.55 |
| G2 | 100 | 1.28 | 1.16 | 1.49 | 0.62 |
| G2 | 200 | 2.85 | 1.16 | 3.32 | 0.87 |
| G3 | 25 | 1.12 | 3.02 | 3.38 | 0.09 |
| G3 | 50 | 1.44 | 3.02 | 4.35 | 0.25 |
| G3 | 100 | undefined (1000/x below the Acc-1 floor) | | | |

D1 (floor share above 0.5 at the largest shared target and rising across the grid) **does not hold
on any pair**: on G1 the floor share at 200 tok/s/user is 0.22, and on G2 and G3 the decomposition is
undefined at the grid's top end. On the one pair where the model passes (G1), the slope carries most
of the modeled ratio at every target and the floor adds the growth (share 0.11 at the grid's low end,
0.55 at its top). That is a statement about a fitted model on one pair, not a measurement.

## Figure series [`fig7d_series`]

Panel d of the former Fig. 6 (retired; `fig:views` panel c, which drew `gen_pairs` R_step, was also removed on 2026-12-10) draws the S1 ratios at Acc-1 frontier points as filled dots, with the ratio of peaks (`peak_ratio`) as a dashed line (`acc1_anchored_points`; PREREG
amendment 1). The modeled line (`model_line`) is null: PREREG s7 allows it only if the primary test
passes on all three pairs.

## Paper guidance

May say (plain words):
1. "We tested a fitted model in which time per output token rises linearly with concurrency, so that a
   newer system can lower a fixed per-step cost and a per-user cost. Fitted per curve, it reproduces the
   measured Acc-2 over Acc-1 ratio within 25% on the 35B pair only, so the published points leave the
   cause of the growth open." [`primary_decision`, `threshold_fraction`]
2. Descriptively: median TPOT rises close to linearly with concurrency on the 35B curves (r^2 0.99 or
   more) and less so on the larger models (0.77 to 0.91). [`fits`] Optional.
3. Panel d shows ratios of measured points only. [`fig7d_series`]

May not say:
1. That the floor (or the slope) explains or carries the growth of the generation gap. D1 failed and
   the model failed on two of three pairs.
2. Any hardware reading of a or b (weight bandwidth, launch overhead, KV bandwidth) as measured. They
   are fitted values that mix hardware, software and configuration.
3. Any comparison of a or b with vendor specifications.
4. That a power-law fit explains the gap: R2 was a robustness variant, it failed on G2, and choosing it
   after seeing the outcome would be post hoc.

## Post-hoc comparison: matched configurations [`matched_config_ratios`]

Not pre-registered (added after the PREREG tests, 2026-11; marked post hoc in the paper since 2026-12-05).
For the DeepSeek-V4.1-Flash and Kimi K3 pairs, it pairs load points at the same concurrency whose
per-point declarations give the same worker layout, drafter length, and trays on both platforms, and
reports the newer platform's throughput over the older one's at those points. Other settings (for example
decode routing) can still differ, and the pairs are at equal concurrency, not at equal per-user rate.

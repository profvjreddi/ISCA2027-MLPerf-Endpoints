# Model half-life: method

Script: `analysis.py` reads only `data/raw` and writes `results.json` (aggregates and counts, no vendor, chip, or model names) and `internal_workloads.json` (per-workload spells with names, for auditing only, not for the paper). Run it with `/usr/local/bin/python3 analysis.py` from this folder; it takes about 110 seconds. `results.json` carries a manifest with the SHA-256 of every input and of `analysis.py`, the library versions, the run time, and the bootstrap seed and replicate counts (seed 20261123; 1,000,000 replicates per MLPerf and SPEC CPU suite, 200,000 for the monthly TPC and SPEC family series, was 2,000). The folder is not a git repository, so the script hash identifies the code. Every number below is a key in `results.json`.

## Definition

A benchmark is observed at snapshots (rounds or releases) s_0 < s_1 < ... < s_K. Each snapshot has a set of workloads. **Model half-life** is the time t after which half of the workloads that a benchmark measures at a given moment are no longer measured. For one snapshot k, the survival fraction f_k(t) is the share of its workloads that are still measured t months later. The suite's survival curve S(t) averages f_k(t) over snapshots, and the half-life is the smallest t with S(t) <= 0.5. This definition only needs a dated list of workloads per snapshot, so any benchmark can use it.

**S(t) is not monotone.** The set of snapshots that contribute at t shrinks as t grows (only snapshots followed for longer than t count), so S(t) can step up when a snapshot with low survival drops out of the average. The primary half-life is the first crossing of 0.5. The script also reports the last crossing, the first t after which S(t) stays at or below 0.5 (`halflife_snapshot_last_crossing_months`, also in `headline`). Datacenter: 29.2 first crossing, 30.7 last crossing. Edge: 41.1 against 42.7. Combined (34.1), Training (24.1), and SPEC CPU (107.0) are the same under both rules. `S_curve_upward_steps` counts the upward steps of each curve.

**When a workload counts as measured (convention).** The primary convention is "in force": a snapshot's workload set stays in force from its date until the next snapshot. A workload whose run of consecutive snapshots ends at s_b therefore leaves at the date of s_{b+1}, the first snapshot without it. The alternative "last measured" convention dates the exit at s_b. The true exit lies between the two dates, so the two values bracket the half-life for MLPerf, where rounds are about six months apart (median spacing 5.7 months for Inference, 6.6 for Training). For SPEC CPU only the in-force convention is meaningful. A SPEC suite stays in use until the next release replaces it, and more than half of every release after CPU89 is dropped at the next release, so the last-measured value is 0 by construction (`spec_summary.last_measured_convention_note`).

A month is 365.25/12 = 30.4375 days, as in lesson1.

**Gaps.** A workload that is absent for a round and then returns has two spells. The primary analysis treats a gap as an exit followed by a re-entry. The `bridge_gaps` sensitivity merges the spells. One Inference edge family (one gap), the combined suite (one), and SPEC CPU (one application dropped after CPU2000 and back in CPU2026) are affected. Datacenter and Training have no gaps.

## Estimators and censoring

Workloads present in the final snapshot are right-censored: their exit has not happened yet. The earlier cohort-by-entry trend (46 to 12 months) was rejected because late cohorts are censored after a short follow-up. This unit reports no trend over cohorts or eras, and none of its quantities is split by entry date.

1. **Snapshot average (primary, `halflife_snapshot_months`).** At each t, only snapshots followed for longer than t (date of s_K minus date of s_k > t) contribute. Each contributing snapshot has every workload's status known at t, so no censored observation enters. S(t) is the unweighted mean of f_k(t) over contributing snapshots: each moment counts equally. The script evaluates S at every breakpoint, so the half-life is exact for the step function. The price of avoiding censoring is a shift in composition: at long t only early snapshots contribute. The script stores how many snapshots contribute at each t and the range of snapshots behind the half-life (`snapshots_contributing_at_halflife_range`).
2. **Pooled-residual Kaplan-Meier (cross-check, `halflife_km_pooled_residual_months`).** Every (snapshot, workload) pair gives a residual time until exit. The residual is censored at the follow-up of that snapshot when the workload is still in the final snapshot. A Kaplan-Meier fit over all pairs handles censoring and uses all snapshots, including recent ones. Its median is the like-for-like censoring-aware counterpart of the primary estimate. It weights snapshots by their number of workloads.
3. **Lifetime-from-entry Kaplan-Meier (`median_lifetime_km_entry_months`).** This is a Kaplan-Meier fit over spells from entry to exit, censored at the final snapshot. Its median is the median lifetime of a new workload. That is a different quantity from the half-life: the half-life describes the workloads measured at a moment, which over-represents long-lived ones.

**Uncertainty.** The primary interval (`halflife_snapshot_ci95`) is a percentile bootstrap over workloads. All spells of a workload are resampled together. A second interval (`halflife_snapshot_ci95_snapshot_boot`) resamples snapshots. Replicates in which S(t) never reaches 0.5 within follow-up count as +infinity. When such replicates exceed 2.5%, the upper bound is reported as not reached (`null`, with `..._upper_not_reached: true`). The half-life can only take values near multiples of the snapshot spacing, so its resolution is about one round (about 6 months for MLPerf) or one release interval (35 to 130 months for SPEC CPU).

**Bootstrap convergence.** With 2,000 replicates the interval ends moved with the seed, and all suites drew from one generator, so each interval also depended on how many draws the suites before it used. Now:
- Each suite has its own streams: `numpy.random.default_rng([SEED, int(sha256(suite name)[:8], 16)]).spawn(2)`, one for workload draws and one for snapshot draws (`suite_rng`). Replicates are drawn in fixed chunks of 20,000 (`DRAW_CHUNK`).
- Replicate counts are `N_BOOT` = 1,000,000 for the MLPerf suites and SPEC CPU, and `N_BOOT_MONTHLY` = 200,000 for the monthly TPC and SPEC family series, which cost about 40 times more per replicate. The figure band (`snapshot_avg_ci95_lo/hi`) uses the first 20,000 replicates (`BAND_REPS`).
- Replicates are evaluated in batches (`boot_workloads`, `boot_snapshots`). A replicate is a vector of workload multiplicities, and every count the estimators use is linear in it. The first 200 replicates of every suite are recomputed by the per-replicate functions, and the run fails unless they agree exactly (`boot_selfcheck_replicates`).
- `S <= 0.5` is tested as `S <= 0.5 + 1e-9` everywhere (`HALF`), so an exact tie at one half counts as a crossing whatever the floating-point summation order. This moved no headline or printed value. It moved one sensitivity value, SPEC CPU `bridge_gaps.median_lifetime_km_entry_months`, from 122.0 to 107.0, where the KM product is exactly one half.
- The half-life takes discrete values, so a percentile can sit on the boundary between two of them, and no replicate count makes such an end stable. `*_ci95_mc` (copied to `headline.*.ci95_mc_check`) gives, for each interval end, the bootstrap share below it and at or below it, the distance of 2.5% (97.5%) from each in Monte Carlo standard errors, and `stable` (more than 3 standard errors on both sides).
- Inference datacenter: 22.6 to 42.7. Both ends are stable (5.3 and 5.5 standard errors). The lower end is 22.6, not the 23.6 that some 2,000- and 20,000-replicate runs returned, because 2.58% of replicates fall at or below 22.6.
- TPC: the lower end is **not stable**. 2.54% of replicates fall at or below 54 and 1.55% below it. A separate 2,000,000-replicate check by the author of the analysis (scratch script, not part of the artifact) put P(h <= 54) at 0.02501 (standard error 0.00011), with no replicate between 54 and 61 and P(h <= 61) = 0.0253. So the 2.5th percentile lies on the boundary between 54 and 61 (62 in runs where 61 draws few replicates), and no replicate count settles it; a printed lower end should give the range or round it (for example "about 55 to 60") rather than one figure.
- SPEC family (earlier dating; now 48 to 76 over 40 workloads): 48 to 86. The upper end is 2.3 standard errors inside its bracket at 200,000 replicates (`stable` false under the 3-standard-error rule): 97.58% of replicates fall at or below 86 and 97.15% below it. A 1,000,000-replicate check by the author of the analysis (scratch, not in the artifact) gave P(h <= 86) = 0.9755 (standard error 0.00015) and P(h <= 85) = 0.9713, so 86 is the converged upper end.

**Retirement events** (`retirement_events`) are spells that end before the final snapshot. `retirement_event_dates_distinct` counts the distinct dates on which they happen. That count is the effective number of independent events when retirements cluster at a few rounds.

## Suites, fields, filters

- **MLPerf Inference** (`inference/mlperf_inference_all_14_rounds_public.csv.gz`). Workload = model family. The family regex list is lesson1's, extended with edge-only aliases seen in closed edge rows: `ssd-small`/`ssd-w/-mobilenet-v1`, `mobilenet-v1`, `nmt`, `pointpainting`, `yolo-95`/`yolo-99`, `agentic-edge`, `llama3.1-8b-edge` (into the 8B family), `3d-u-net-99`. Every closed row maps to a family (asserted). A family is measured in a round if it has at least one closed row (`division=='closed'`), as in lesson1.
  - **3D-UNet dataset change.** The `3d-unet` family keeps one name across a change of task. The README model tables (`data/raw/inference/inference_README.md`) list BraTS 2019 (brain tumor) for v0.7, v1.0, and v1.1 and KiTS19 (kidney tumor) from v2.0 on. The primary analysis follows the results files and counts one workload. The `split_3dunet_dataset` sensitivity counts the BraTS rounds and the KiTS19 rounds as two workloads, so the BraTS workload retires at v2.0. It lowers the half-life: datacenter 24.1 (primary 29.2), edge 35.9 (41.1), combined 30.7 (34.1).
  - Datacenter: `track=='datacenter'`, v0.7 to v6.1, 13 rounds, 23 families. This matches lesson1 (asserted), and the 12 retirement events equal lesson1's `retired_n`.
  - Edge: `track=='edge'`, v0.7 to v6.1, 13 rounds, 14 families. v0.5 is excluded from the primary because it predates the datacenter/edge split. `include_v0_5` is the sensitivity.
  - Combined: closed rows of any track (edge, datacenter, and the 12 v5.0 rows tagged `datacenter,edge`), v0.5 to v6.1, 14 rounds, 29 families. `exclude_v0_5` is the sensitivity.
- **MLPerf Training** (`training/mlperf_training_all_versions.csv`). The lesson1 loader is used: tableau master rows plus historical rows that match no tableau row on (round, public_id, benchmark, minutes), `division=='closed'`, with `bert_1`/`bert_large` and `stable_diffusion_v2`/`stable_diffusion` merged. That gives 15 rounds and 24 families (asserted). The 17 retirement events equal lesson1's `trn_retired_n`.
- **SPEC CPU** (`spec_cpu/spec_cpu_suites_1989_2026.json`). There are 7 releases (CPU89 to CPU2026), dated by year-month. Workload = the file's `distinct_applications` entry, which is application-level membership: SPEC's own name matching folds variants such as two `mdlj` programs or `sjeng`/`deepsjeng`. The script checks that consecutive-release intersections reproduce the file's `carried_over_from_previous_apps` and counts (`spec_carryover_consistent` = true), and that its month spacing reproduces the file's `months_since_previous_release` (`spec_spacing_matches_file` = true). The SPEC lists are a curated file (source receipt: SPEC archive and Henning), not results rows, so SPEC values are derived from constructed input.

## Sensitivities (in each `*_summary.sensitivity`)

- `bridge_gaps`: spells merged across gaps.
- `final_round_exits_censored`: exits first observed at the final round are treated as censored. They cannot yet be told apart from a one-round gap.
- `min_2_orgs` (MLPerf): a family counts as measured only with at least 2 distinct normalized organizations (lesson1 `norm_org`).
- `readme_offered_list` (Inference combined): presence comes from the model tables in `inference/inference_README.md` for each version, which list what was offered rather than what was submitted. Those tables list reference implementations and may be incomplete; for example, the v6.0 table omits the text-to-image model, which the v6.1 table lists.
- `split_3dunet_dataset` (Inference datacenter, edge, combined): 3D-UNet on BraTS 2019 (v0.7 to v1.1) and on KiTS19 (v2.0 on) are two workloads. Values are above.
- `inf_exits_still_listed_in_readme`: for each results-based exit, the script checks whether the README still lists the family, with the matching category from v1.0 on, in the round where it is first absent. Datacenter: 0 of 12. Edge: 7 of 12. Combined: 5 of 17.

## Results (in months; see `headline` and `*_summary`)

| Suite | Half-life (primary, first crossing) | Last crossing | 95% CI, workload bootstrap | Last-measured bracket | Pooled-residual KM | Retirement events (distinct dates) | Workloads / snapshots |
|---|---|---|---|---|---|---|---|
| Inference datacenter | 29.2 | 30.7 | 22.6 to 42.7 | 23.7 | 23.9 | 12 (7) | 23 / 13 |
| Inference edge | 41.1 | 42.7 | 19.1 to not reached | 24.1 | 24.0 | 12 (6) | 14 / 13 |
| Inference combined | 34.1 | 34.1 | 22.6 to not reached | 24.0 | 24.0 | 17 (7) | 29 / 14 |
| Training | 24.1 | 24.1 | 23.2 to 35.6 | 16.8 | 23.5 | 17 (10) | 24 / 15 |
| SPEC CPU | 107.0 | 107.0 | 80.0 to 122.0 (snapshot bootstrap 70.0 to 130.0) | n/a | 107.0 | 75 (6) | 112 / 7 |

Fractions still measured at fixed horizons are in `frac_still_measured_at_months`, with the number of contributing snapshots. For datacenter: 0.57 at 24 months (9 snapshots) and 0.38 at 36 months (7). For Training: 0.55 at 24 months (10) and 0.28 at 36 months (9).

## Caveats for the paper

- "Measured" means at least one closed submission, not that the suite offered the model. For datacenter the two agree on every exit (0 of 12 exits still listed). For edge, 7 of 12 exits are rounds in which the README still lists the family, so the edge half-life measures how long submitters kept running a model, not how long the suite kept it. The edge estimate is also the least stable: 146,990 of 1,000,000 workload-bootstrap replicates never reach 0.5, `min_2_orgs` gives 23.7, and `bridge_gaps` gives 48.3. The paper should not report an edge half-life as a suite property.
- The primary and pooled-KM estimates differ for Inference (datacenter 29.2 against 23.9) because they weight eras differently. The primary uses only snapshots followed past t (v0.7 to v4.0 at the half-life); the KM uses all snapshots, weighted by workload count. The gap is not evidence that half-lives are shrinking, and the paper should not present it as a trend.
- MLPerf retirements cluster at a few rounds (7 distinct exit dates for datacenter, 10 for Training). The workload bootstrap treats exits as independent and may understate uncertainty. The snapshot bootstrap is the more conservative interval where the two differ.
- The SPEC CPU half-life is set by release cadence. Fewer than half of each release's applications carry into the next one after CPU89 (`carry_forward_frac`: 0.90, 0.47, 0.39, 0.15, 0.45, 0.38). S(t) therefore drops near one release interval, and the 107-month value equals the CPU2017 to CPU2026 interval. Its 75 events fall on 6 release dates, so the snapshot bootstrap (70 to 130) is the honest interval. Comparing SPEC with MLPerf in months compares release cadences as much as workload turnover.
- MLPerf follow-up is at most 71 months (datacenter and edge), 82 (combined), and 95 (Training). Every reported half-life falls well inside its follow-up, except the edge and combined upper bounds.
- The 3D-UNet family changes dataset at v2.0 (BraTS 2019 to KiTS19). Counting the two as separate workloads lowers the datacenter half-life from 29.2 to 24.1 months (`split_3dunet_dataset`).

## Paper guidance

- Do not report an edge or a combined half-life. The edge value measures how long submitters kept running a model (7 of 12 exits are still listed in the README), and both have workload-bootstrap upper bounds that are not reached.
- The SPEC CPU value (107 months) equals one release interval (the CPU2017 to CPU2026 gap), and its snapshot-bootstrap interval (70 to 130 months) spans single release gaps. It reflects release cadence, not workload turnover, and should be presented that way if it is shown at all.
- Quote MLPerf Inference datacenter as about two to two and a half years: 24 to 29 months across the 3D-UNet split sensitivity and the primary, workload-bootstrap CI 22.6 to 42.7, from 23 workloads with 12 retirements on 7 distinct dates.
- Quote MLPerf Training as about two years: 24.1 months, workload-bootstrap CI 23.2 to 35.4, from 24 workload families with 17 retirements on 10 distinct dates.

## TPC and SPEC family-wide

Input: `artifact/sources/benchmark_renewal/` (curated; every entry and exit month is quoted from a saved TPC or
SPEC page; see its README). Snapshots are monthly from the first entry month to 2026-11, and a benchmark is in
force at a snapshot when entry <= snapshot < exit. The estimator, bootstrap, and in-force convention are the
same as for MLPerf; the last-measured alternative does not apply to dated entry and exit months, and the
sensitivity runs are not computed. Benchmarks without a sourced entry month, or retired without a sourced exit
month, are left out (`workloads_left_out`): 5 TPC (TPC-App, TPC-DI, TPC-VMS, TPCx-HS v1, TPCx-AI v1) and
2 SPEC (SPECjAppServer2001, SDM91). dated SPECsfs93 (1993-03, SFS user manual) and SPEC HPC96 (1995-12, SPEC
newsletter), so the SPEC family has 40 workloads and a half-life of 58 months (95% interval 48 to 76; see results.json
`headline.spec_family`). The interval notes below predate that change. TPC's upper confidence bound is not reached within the follow-up.

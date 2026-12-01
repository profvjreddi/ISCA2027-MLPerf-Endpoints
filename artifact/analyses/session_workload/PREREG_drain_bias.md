# Pre-registration: direction of the drain bias (unit `session_workload`, part E)

Written 2026-11-24, before any outcome below was computed. Its SHA-256 is recorded in
`results.json` (`drain_bias_prereg_sha256`); any later edit must be listed under "Amendments".

**Disclosure (not blind).** Before writing this file the experimenter opened one point's files
(the single-server 552B MoE point at concurrency 32, Sub-D) and saw its numbers: timed `tps`
2,301, full-run output 17,463,404 tokens over a total duration of 7,845.9 s, so a whole-run rate
near 2,226 tokens/s on that one point. Field presence was counted on all 137 points (which files
carry `metrics/final_snapshot.json` and which fields `accuracy_results.json` carries); no other
point's values were read.

## Question

The published v1.0 numbers are totals over the timed window, which closes (for issue) when the
first simulated user finishes its last trajectory; turns issued after that, the drain, are run
and scored but untimed. Can the direction of the difference between a whole-run total (timed
window plus drain) and the published timed-window total be established from `data/raw`, for
(a) system throughput and (b) per-user interactivity?

## Fields

- Timed: `result_summary.json` `tps`, `output_sequence_lengths.total`, `duration_ns`,
  `e2e_avg_interactivity`, `latency.total`.
- Whole run: `output_sequence_lengths_full_run.output_sequence_lengths.total` and
  `.n_turns_counted` (all 119 multi-turn points); whole-run duration from
  `accuracy_results.json` (`accuracy_scores[dataset_name == "performance"].duration_s`, 119 of 119
  multi-turn points) and from `metrics/final_snapshot.json` `total_duration_ns` (37 multi-turn
  points); `tracked_duration_ns` and `legacy_loadgen_window_duration_ns` (37 points).

## Preconditions (checked before any outcome is read; failure stops the part)

P1. `tps` = `output_sequence_lengths.total` / (`duration_ns` / 1e9) within 1e-6 relative on every
    multi-turn point (the timed throughput is timed tokens over timed duration).
P2. On every point that has both, `duration_s` (accuracy, performance) equals
    `total_duration_ns` / 1e9 within 0.01 s, and `duration_ns` equals `tracked_duration_ns`.
    If P2 fails, only the 37 points with `final_snapshot.json` are used.
P3. Whole-run duration >= timed duration and whole-run tokens >= timed tokens on every point.

## Outcomes

E1 (throughput). Whole-run throughput = whole-run output tokens / whole-run duration; ratio
W = whole-run throughput / published `tps`, per multi-turn point. Hypothesis H-E1: W < 1 on every
multi-turn point (the drain has fewer active users, so the whole-run total is lower). Reported:
count of points with W < 1, W min, median, max; Spearman of W with the drain share (turn-based,
existing key) and with concurrency. If W >= 1 on any point, H-E1 fails and the direction is
reported as mixed with the count.

E2 (interactivity). Whole-run interactivity would need summed whole-turn latency over the drain
turns (or per-turn timing). Expected verdict: not computable. The part checks each published file
type for any whole-run latency field (a key containing "latency" or "ttft" or "tpot" under a
whole-run block, or a whole-run series in `final_snapshot.json`) and reports what it finds. If
none exists, the verdict is "direction not established", with the reason that the two
mechanisms that act on the drain (fewer concurrent users, which shortens each step; later turns
of open sessions, which carry longer contexts) push per-user rate in opposite directions and no
published field separates them.

E3 (steady-state window vs whole timed run). Also checked: whether any field allows a
throughput or interactivity over a window inside the timed run (a steady-state block or a
time series). `steady_state` is null on 137 of 137 points (existing key); the
`legacy_loadgen_window_duration_ns` field gives a duration without the tokens or latencies inside
it, so it cannot give a rate. Expected verdict: not established.

## Failure sentences (fixed now)

- If H-E1 fails: "Whole-run throughput is above the timed throughput on k of N points, so the
  direction of the throughput bias is not uniform."
- If P2 fails on the 119-point source: the throughput direction is stated for the 37 points only.

## Amendments

(none)

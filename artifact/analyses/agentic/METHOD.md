# Agentic unit method: what the v1.0 multi-turn points ask of a server (Section V-E)

`analysis.py` reads only `data/raw` and `artifact/analyses/endpoints/results.json` (it asserts that its Sub-label rule reproduces the endpoints `submitter_anonymization`) and writes `results.json`, whose `manifest` records the script hash, the command, and input hashes. Rerun: `python -I artifact/analyses/agentic/analysis.py`.

## Inventory and filters

- v1.0 holds 21 curves and 190 points over 2026-11-C0, 2026-11-C1, 2026-12-C0 (`v10_curves`, `v10_points`). A curve
  is (cohort, submitter folder, package, system, model).
- Anonymization by v1.0 curves per submitter folder, then earliest cohort, then name: Sub-A 7, Sub-B 6, Sub-C 5,
  Sub-D 1, Sub-E 1, Sub-F 1 (`anonymization_curve_counts`). This matches the expected order (Sub-A A, Sub-B B,
  Sub-C C, Sub-D D, org E, Sub-F F); folder names are kept here only, not in results.json or the figure.
- Multi-turn: every point of a curve has `point.yaml runtime_settings.load_pattern == agentic_inference`; each has
  `finish_reason_counts.tool_calls > 0`. 164 points on 18 curves (Qwen3.6-35B-A3B 4, DeepSeek-V4.1-Flash 10,
  Kimi K3 4). 2026-12-C0 adds 45 points on 6 DeepSeek-V4.1-Flash curves. The trajectory count is read from
  `config.yaml` (performance dataset `agentic_inference.num_trajectories_to_issue`), because `point.yaml` omits it on
  most packages; the script also asserts `enable_salt` and `inject_tool_delay` are true on every point.
- Platform class from `system_desc.json`: no accelerator gives CPU server; 8 accelerators per node gives
  "<memory> eight-accelerator server"; otherwise "<memory> tray platform".

## Quantities and kinds

Measured (from `result_summary.json`): tps, e2e_avg_interactivity, n_samples_completed, duration_ns, latency.total,
ttft.total, output_sequence_lengths (windowed and full run), tpot.median, finish_reason_counts,
input_sequence_lengths (51 points only), inline score (`accuracy_results.json`).
Submitter-reported: SWE-bench scores (no per-task receipts), prefix-cache hit rates quoted in package docs.
Declared: thresholds (README table), dataset size and SHA-256, trajectories issued, host_cache_size in configs.

Derived, all identities on the measured sums (checked: max relative difference 0 for tps = output tokens /
duration and E2E = output tokens / summed latency, `identity_max_abs_reldiff`):
- in-flight share = sum latency / (C x duration) = tps / (C x E2E)
- TTFT share of turn time = sum TTFT / sum latency
- user-time bands in the figure: generating (sum latency - sum TTFT)/(C x duration), awaiting first token
  sum TTFT/(C x duration), between turns 1 - in-flight share
- between-turn time per turn = (C x duration - sum latency) / n
- E2E over the per-token rate = E2E x median TPOT; wall-clock per-user rate over it = that x in-flight share
- input over output = mean windowed input / mean windowed output per turn

## Results that the write-up uses

- Tool-call turns 76.8% to 86.9% of timed turns (`tool_call_turn_share`); 158 of 164 points have finish-reason
  counts that sum exactly to n (the rest differ by one turn).
- Input: 51 points on 7 single-node curves (CPU server, HBM3e and HBM3 eight-accelerator servers; Qwen3.6 and
  DeepSeek-V4.1-Flash only). Mean 59,566 to 80,250 input tokens per turn, 66.6x to 207x mean output; per-turn
  p1 1,979 to 2,303 and max 253,695. No multi-tray curve and no Kimi K3 point counts input tokens.
- Mean input vs timed-window share (n timed / n full run): Spearman 0.82 to 1.00, positive on 7 of 7 curves.
- Between-turn time per turn at each curve's lowest concurrency: 1.56 to 1.77 s on 18 of 18 curves, while mean turn
  latency spans 0.34 to 20.4 s (59x). Over all points the between-turn time per turn has median 1.82 s and max
  18.4 s (window-tail effect, below).
- In-flight share 0.18 (Sub-A HBM4 Qwen3.6, C=32, about 5.8 turns) to 0.955 (CPU server, C=32).
- TTFT share of turn time: Qwen3.6 2.0% to 10.6%, DeepSeek 1.8% to 48.4%, Kimi 11.4% to 55.8%; at each curve's
  highest concurrency Kimi is 34.6% to 55.8%. TTFT share rises with concurrency on only 9 of 18 curves (Spearman),
  so the write-up states model and highest-load values, not a general rise with load.
- E2E / (1/median TPOT) 0.394 to 0.999 (median 0.823), below 1 on 164 of 164. Decomposition: the median of
  (1 - TTFT share) is 0.944 and pooled decode rate x median TPOT is 0.70 to 1.10 (median 0.92), so pooling over long
  turns contributes as much as TTFT to the gap; the TTFT share alone correlates weakly with the ratio (Spearman -0.13).
  The write-up therefore does not attribute the whole gap to TTFT.
- tps/C over 1/median TPOT 0.157 to 0.924 (median 0.653).
- Accuracy: inline passes 164 of 164 (closest margin 0.03 points, Sub-D CPU server C=12, 0.5589 vs 0.5586); full-run
  OSL in band 164 of 164 (no partial blocks); 18 of 18 curves have exactly four SWE-bench entries, one per mandatory
  region, and all means pass (Qwen 0.700 to 0.712 vs 0.69, DeepSeek 0.976 to 0.988 vs 0.964, Kimi 0.939 to 0.944 vs
  0.935).
- Dataset: 17 of 18 packages contain the official SHA-256 in some text file; Sub-E's Kimi K3 package does not and
  mounts `agentic_combined_v6.jsonl`. Turns per pass 20,402.5 to 20,403 on every point (150 of 164 integer).
  Passes issued 1 to 144.
- Kimi K3 host KV: 74 config files, 19 distinct worker configurations, 18 set host_cache_size > 0 (104, 128,
  160 GiB). Same method and values as artifact/analyses/findings-work E6; no new Kimi curves in 2026-12-C0.
- Prefix-cache hit rate: Sub-B's two HBM3 eight-accelerator DeepSeek packages quote medians of 95.3% to 98.4% from
  replica logs that were over 256 KiB and are not in data/raw. Submitter-reported; not recomputable.

## Caveats and confounds

- The timed window ends when the last turn issued before the stop completes, so near the end users drop out of
  timed work while the clock runs. That tail counts as "between turns" and inflates it at points whose turns are
  long relative to the window (between-turn time per turn reaches 18.4 s on the CPU server at C=256). The claim on
  the pause uses only each curve's lowest-concurrency point, where the tail is smallest.
- The pause includes the dataset's tool delays and client overhead together; the dataset file (and its
  `delay_seconds`) is not in data/raw, so the split between them is not observable. "Set by the workload, not the
  system" rests on the pause staying within 1.56 to 1.77 s while turn time varies 59x across models and platforms.
- Context growth within a session is not measured: no per-turn index is published. The window-share correlation is
  indirect, and window share also falls with concurrency, where configuration changes too.
- Platform comparisons mix hardware, software stack, submitter, accelerator count, and cohort. Each point is one run.
- TTFT includes queueing and prefill; no file separates them.
- Input lengths come from single-node curves only; multi-tray and Kimi K3 points do not record them.
- SWE-bench scores and prefix-cache hit rates are submitter-reported.

## What the data could not support

- The coding vs workflow split of the 613 conversations. The inline scorer distinguishes them
  (artifact/sources/ENDPOINTS_REPOS_RESEARCH.md cites the client's scoring.py), but no file in data/raw gives the
  counts, and the dataset JSONL is not in data/raw. Not reported.
- Context growth by turn index, turns per conversation distribution, tool-delay distribution: not published.
- Per-tier KV traffic, cache hit rates from raw logs: not published (logs over 256 KiB not copied).


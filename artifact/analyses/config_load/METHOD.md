# Config-load unit method: declared deployments along v1.0 load curves (Section V-D)

`analysis.py` reads only `data/raw` and `artifact/analyses/endpoints/results.json` (it asserts that its Sub-label rule reproduces the endpoints `submitter_anonymization`) and writes `results.json`, whose `manifest` records the script hash, the command, and input hashes. Rerun: `python -I artifact/analyses/config_load/analysis.py`.

## Inputs and enumeration

Only `data/raw/endpoints/endpoints_results_v1.0/{2026-11-C0,2026-11-C1,2026-12-C0}`. A curve is one
cohort/submitter/package; a point is an `r<C>` folder with `result_summary.json`. Measured counts: 21 curves, 190 points
(10/4/7 curves and 100/37/53 points by cohort, printed from `v10_curves_by_cohort`, `v10_points_by_cohort`).

Anonymization (recomputed, `anon_map_counts`): Sub-A 7 curves, Sub-B 6, Sub-C 5, Sub-D 1, Sub-E 1, Sub-F 1. This matches
the expected order (Sub-A A, Sub-B B, Sub-C C, Sub-D D, org E, Sub-F F). Submitter names appear only in curve ids inside
`results.json` (directory paths), never in the figure or prose.

## Per-point settings and their sources (all declared by submitters, none measured)

| curve family | layout source | kind |
|---|---|---|
| Sub-B (Sub-B, 6 curves) | `results/.../r<C>/server_configs/server_config_resolved.yaml` (single engine with DP, or a replica list) | per-point record |
| Sub-F (Sub-F) | `results/.../r<C>/server_configs/servers_from_logs.json` (vLLM start-up args from server logs) | per-point record |
| Sub-D CPU (Sub-D) | `results/.../r<C>/serving_config.json` `point_parallelism` | per-point record |
| Kimi K3 (Sub-A x2, Sub-C, Sub-E) | `src/**/configs/<platform>*/point_<C>.yaml`, PREFILL_CONFIG / DECODE_CONFIG artifacts and NUM_CTX/CTX_GPUS/NUM_GEN/GEN_GPUS; Sub-C GKE copies cross-checked equal | launch recipe |
| Sub-C DeepSeek-R1, GPT-OSS-120B (single turn) | upstream recipe copied into `src/trtllm-gke/configs/<system>/point_<C>/` (`*_config.yaml`, `server-ctx.yaml`, `server-gen.yaml`); GKE port `18nodes/point_<C>` cross-checked equal | launch recipe, run status pending (see caveats) |
| Sub-A Dec. DeepSeek-V4.1-Flash (HBM4, 24 acc.) | `point_<C>/disagg_config.yaml` or `agg_config.yaml` | launch recipe |
| Single-tray DeepSeek-V4.1-Flash (Sub-A x2, Sub-C) | `point_<C>/dsv4.1_flash_config.yaml` or GKE point recipe flags | launch recipe |
| Single-tray Qwen3.6 (Sub-A x2, Sub-C) | layout from `system_desc.json` (TP1 x DP4); batch limit from `point_<C>/server.yaml` | per-point record + recipe |

Checks in code: the recipe's serving mode equals `system_desc.json` `disaggregated` at every point where that flag is
set; worker width equals tp x cp (TRT-LLM); engaged accelerators fit within the declared `nodes_used` trays; Sub-F's two
server files agree with each other.

Settings (six, `dims`): serving mode; worker layout (role, workers x accelerators); attention split (accelerators that
split one request's decode attention: TRT-LLM `(1 if enable_attention_dp else tensor_parallel_size) x context_parallel_size`,
vLLM `tensor-parallel-size`, so a vLLM DEP engine with TP1 counts 1); accelerators engaged (sum of the groups); drafter
length (`point.yaml`, same depth-first rule as `artifact/analyses/findings-curves`); decode batch limit (`max_batch_size`
per TRT-LLM rank, `max-num-seqs` per vLLM engine). Decode instances = decode-side accelerators / attention split.

Derived: every count of curves that vary, the lowest-versus-highest comparisons, the scale groups, and the example
selection. Assumed: the grouping threshold of more than eight accelerators (`multi_tray_threshold_accelerators`).
Measured: throughput (`tps`) and E2E interactivity (`e2e_avg_interactivity`) used only in panel (a).

## Results (keys in results.json)

- 12 of 21 curves change mode, layout or attention split (`curves_parallel_varies`); 15 change any of the six (`curves_any_varies`).
- Points: 190 published (`v10_points`), 189 with a target concurrency (`v10_points_with_target_concurrency`). The one
  dedicated Offline run (Sub-F C = 6396, `max_throughput`, `dedicated_offline_points`) is set aside from every change count and
  from the lowest/highest comparison; it is counted only in the Sub-F record-mismatch sentence, which covers all published points.
- By scale (`change_matrix`): more than eight accelerators 7/7; eight-accelerator servers 5/7; one 4-accelerator tray 0/6
  (2 change drafter or batch limit only); CPU 0/1 (engaged accelerators, drafter and batch limit not applicable).
- Direction: attention split smaller at highest load on 10/10 curves where it differs; decode instances more on 11/11;
  drafter shorter on 6/6. These are lowest-versus-highest point comparisons, not monotone trends.
- Example (`example_curve`, selection rule in code): Sub-A HBM3e Kimi K3, 16 points, 48 provisioned. C 12-80 prefill 1x8 TP8,
  decode 3-5 x 8 context parallel (Helix, TP1 CP8, EP8); C 192-384 prefill 16x1, decode 2x16 CP16; C 448-1024 decode 1x16
  attention DP + EP16. Drafter 5 -> 3; engaged 48/32 alternate with the decode worker count. Sub-C and Sub-E HBM3e Kimi curves
  declare the identical deployment, drafter, batch limit and engaged count at every one of their points
  (`example_same_class_curves`): same recipe, not independent evidence.
- Mode switch (`mode_switch_curve`): Sub-A HBM4 DeepSeek-V4.1-Flash (2026-12-C0) disaggregated at 9 points (2 or 4 prefill x 2,
  1 decode x 16; 20 or 24 accelerators), aggregated 6 x DEP4 (24 accelerators) at C = 18432.
- Record mismatch (`sf_*` keys): Sub-F `system_desc.json` says "TP8 PP1 EP1 DP1" at all 8 published points;
  `servers_from_logs.json` shows 1 TP8 server at C = 32 and 8 TP1 servers at the other 7 (6 load-curve points plus the
  Offline run; `points_system_desc_tp_disagrees_with_server_record` counts the 6 load-curve points).
- A worker layout with its prefill/decode technique recurs after a different one on 4 curves (`curves_deployments_recur`);
  the full six-setting combination recurs on 1 (`curves_full_settings_recur`, the HBM4 Kimi K3 curve). The 4 are: Sub-C DeepSeek-R1, Sub-C GPT-OSS-120B, Sub-A HBM4 Kimi K3,
  Sub-A HBM4 DeepSeek-V4.1-Flash (Dec.). The HBM4 Kimi K3 curve (current Fig. 7) alternates.

## Fig. 7 recommendation

Replace Fig. 7. The current Fig. 7 draws the HBM4 Kimi K3 curve, whose layouts alternate (8 layout changes in 12 steps,
engaged 32/48 alternating). That curve shows per-point tuning but reads as noise against the claim that configuration
follows load. The HBM3e Kimi K3 curve moves through three decode techniques in contiguous runs (context parallel x8, context
parallel x16, attention data parallel x16), which is the clearest single example, and panel (b) adds the across-curve
frequency the current figure lacks. The alternation stays in prose as a counterpoint.

## Caveats and things the data cannot support

- All settings are declared. A recipe is what the submitter says launches the point; only Sub-B, Sub-D and Sub-F publish
  per-point server records, and Sub-F's records are reconstructed from server logs ("Not recorded at launch").
- Sub-C's DeepSeek-R1 and GPT-OSS-120B READMEs state cluster runs as in progress / none yet for the recipe version
  (`artifact/analyses/findings-curves` METHOD). Leaving those two curves out: 10 of 19 curves change parallel layout
  (`curves_parallel_varies_confirmed`), 14 of 19 any setting.
- The batch limit means different things across frameworks (per rank vs per engine); it is used only to count changes.
- One run per point; several settings change together; no throughput effect is attributed to any setting. The prose says
  "consistent with" for the latency-versus-throughput reading and states that the records show the choice, not its effect.
- Section IV currently says every multi-tray point runs disaggregated. With 2026-12-C0 that is false for one point
  (`points_multi_tray_aggregated`: Sub-A HBM4 DeepSeek-V4.1-Flash C = 18432, 24 accelerators on 6 trays, aggregated).
  The paper qualifies that sentence.
- The current Sec. V-B counts (`config-curves-total` etc.) mix v0.7 with November v1.0 and use config_summary/README
  sources; the counts here are v1.0 only, all three cohorts, with launch recipes. They are not interchangeable.
- The results site's display of these records was not checked (no data for it); the draft makes no claim about the site.

## Independent cross-check (Codex, read-only, high effort)

Prompt and full output: `/private/tmp/claude-501/s/548584964074/scratchpad/config/codex_prompt.txt`, `codex_out.txt`.
Codex rebuilt the layouts from `data/raw` before reading this folder's code.

Agreed: 21 curves / 190 points; 12 of 21 with varying parallel layout; 7/7, 5/7, 0/6 by scale; attention split smaller at the
highest load on 10/10 curves; decode instances more on 11/11; drafter shorter on 6/6; the HBM3e Kimi K3 recipes (1x8 TP8
prefill, 5x8 then 3x8 Helix CP8 decode up to C = 80; 16x1 prefill and 2x16 CP16 decode at 192-384; 1x16 attention-DP EP16
decode from 448; drafter 5 -> 3); the December HBM4 DeepSeek-V4.1-Flash switch to 6 aggregated engines of 4 at C = 18432
(and that it contradicts the Sec. IV sentence); the Sub-F system_desc versus server-log mismatch.

Disagreed, and fixed:
1. The single-tray DeepSeek-V4.1-Flash parser concatenated the Sub-C package's recipes for two platforms and took the
   other platform's `--max-num-seqs`. Now only `configs/<this platform>*/point_<C>/` is read and the GKE copy must agree.
   Result: any-setting count 16 -> 15; panel (b) single-tray batch-limit cell 2/6 -> 1/6. Layout counts unchanged.
2. The Sub-F `r6396` folder is a dedicated Offline run (no target concurrency) and had been taken as the highest-load point.
   Now set aside (see above). Direction counts unchanged.
3. "The changes run in one direction" overstated a lowest-versus-highest comparison; the example's split goes 8 -> 16 -> 1 and
   its drafter shortens at C = 16, not at the layout steps. Prose now says the direction holds between the curve's ends,
   names the non-monotone split, and drops "at the same steps".
4. "Splits only the experts" went beyond the recipe fields; now "places the experts across all of them". The recurrence
   sentence now says "a worker layout returns" (4 curves); the full-settings recurrence (1 curve) is recorded in results.json.
5. CPU TP ranks were counted as accelerators engaged; now not applicable. "Six settings" is now "up to six", and the figure
   marks undeclared or inapplicable cells. The 10-of-19 count without the two pending-run single-turn curves is in the prose.

Not changed: Codex noted that decode instance counts are derived from topology and do not measure simultaneous execution;
the prose calls them a count of independent decode attention instances and makes no runtime claim.

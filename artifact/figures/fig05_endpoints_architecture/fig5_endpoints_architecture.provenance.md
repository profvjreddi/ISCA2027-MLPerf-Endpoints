# Human-Auditable Provenance Sheet: `fig5_endpoints_architecture`

### 1. Summary and Scope
- **Artifact ID:** `fig5_endpoints_architecture`
- **Target Manuscript Section:** `§V Architecture of MLPerf Endpoints (Figure 5)`
- **Core Architectural Claim:** MLPerf Endpoints replaces single-scenario in-DRAM LoadGen execution with tagged HTTP/SSE Pareto sweeps (64-bit single-turn query tag, two 4-hex multi-turn replay/conversation tags) and STOP_PERFORMANCE_TRACKING windowing, isolating 33,494 post-stop drain turns (20.5%, 1.00 h) from 4.31 h (129,730 pre-stop turns) of tracked completion at C=1,024.
- **Data Classification:** Panel `a` (the only panel drawn): `schematic` normative perimeter rules; the former panel `b` values (`measured` r1024 execution timeline + `tdp_proxy` Tier-3 system_power.json) are kept as receipts, not drawn.
- **Generator Script:** `artifact/figures/fig05_endpoints_architecture/plot.py`
- **Input Artifacts and SHA-256 Hashes:**
  - `data/raw/endpoints/endpoints_policies_endpoints_rules.md` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `47aec0ea8687ba6fd16f34f513f1375bd5de8859912040a8dac6069379e35845`)
  - `data/raw/endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `f1f1877f115031006d6b10cc3feb1f2c98c215fb1ad7f7137765ed828c273297`)
  - `data/raw/endpoints/mlperf_endpoints_v1.0_public.csv` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `8a3975447d9fca570b3856a99e2859685559a418e54a323a90cb21ccf9846b9c`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r1024/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `b6652d838ca354241caf2424c727f7c369e38027d30dbceedff040eacb6dc390`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r12/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `9dd6fa573afc243614d197f66760ba0151ea8118a5e0b2a335fd6c24d26ad8ef`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r13/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `5839874befa788394d41184b9ae2740eeba6ea51a550735e1dee37f095e52802`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r16/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `2574b3eec6dafd5926718086d57b1df90af9df9af1d1eaf044b7c95f400f1301`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r192/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `c8986d1643744b17236f8137211d5f6e60bda46df21232362ae0eb288f352700`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r24/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `36f1ae89671884008609fe5890e255d1c678a0b975b06f6ede44b72edf3974c1`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r288/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `3a48ec434d35335a43dd7966d2cdd2582e8b5f7bd7890c0974f4a093e812e651`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r32/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `0a66e2ffc43e331453c6b73116c6e6aa00b5c02bfb59cc4903d8adf720d5f136`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r384/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `0a089940b323d90ecddbf7166a54fea6e4c5deb9eee69700f229150a498a2726`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r448/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `0e151bb9926aa0549ff64dab6a280545cf8e70da1e473d5510ebcfced26c60ce`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r48/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `7695f044a596eb8eec6b5cb31828a7d74a89be12dc567940ffcb654bd085422b`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r512/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `1109c6de372a49d3e1bf2949880bdddbec57dd0a6041bd4436583268521eaf94`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r576/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `032e1d0333553566e4fb4b00baa9433429e197952681adc0da075f5f396de7a0`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r64/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `ad6b12cfecb77f1d539f5635e2cebac18ec7f4311925fd11ef003adb083d88fe`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r640/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `3021ad1e82f21c2ea0b62ffe1e798ef32c1cef2f316432ed6f4d5fb17eec2d37`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C0/NVIDIA/1.0.0.kimi-k3.agentic_combined.1/results/NVIDIA_GB300_NVL72_(TRT-LLM_+_Dynamo)/kimi-k3/r80/point.yaml` (commit `4e45d3263f9c8aa6a92dedc9f9735c405ce79256`, SHA-256 `f5c01f24c41f5bab4185706c11c09432b33f8456fa10cd185a389ed90a5051f2`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/report.txt` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `90258a5e4e99a5133e90e0af2b636d66c5df91a8595a4e388e5eb7632234bd45`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/result_summary.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `4017eeba2e81d808d0b42df772d52754558283f6547ca9595977105860dbb573`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/accuracy_results.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `7cbf51925082bfa3e83728a3c502bc502b5603074fc01ee8755d7d870ea84aaa`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r32/accuracy_results.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `db3cb0d504088b467adba660ee3065e429dbcfcda8378fb5b60a57ce8c158e2c`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r40/accuracy_results.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `bdbc562da068b88c28c82b831ba40912b6a9edbca97c2b9b99d8b04ea87c2323`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r512/accuracy_results.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `7aa7f96526418faa0691e591c907678228051bc3f44e495ff2a7a5e4d0d53796`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r64/accuracy_results.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `86e27f7d448358004311ed94a1dc6b47a0a4a51fc23607f401d2271eb8c6bd04`)
  - `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/system_power.json` (commit `2c114431cf82db291b7af134a6a685cfa9c15d79`, SHA-256 `d5692a9c938f26b1ba0306e8b6635bd778b665b7ef85eeb96f6021c6fddf9778`)
- **Output Artifacts and SHA-256 Hashes:**
  - `artifact/figures/fig05_endpoints_architecture/fig5_endpoints_architecture.pdf` (SHA-256 `9a1204fb8e19dab4f30ec9331dd38696112fc45b29141673c5dffe28063016e0`)
  - `artifact/figures/fig05_endpoints_architecture/fig5_endpoints_architecture.svg` (SHA-256 `75619e445b6d840d7866865bcc5c882b455ea9c0b92392bb9f18278fcdff6c80`)
  - `artifact/figures/fig05_endpoints_architecture/fig5_endpoints_architecture.png` (SHA-256 `381cd3bcd73d9c9254b5cbc0cd4f8ecdd80ed00a8dfc8184a2e2631c75e72be9`)
  - `artifact/figures/fig05_endpoints_architecture/fig5_endpoints_architecture.provenance.yml` (SHA-256 `e5c08992118cdda18f401515e846beb8f46bdeadaab0501382a27719102ec27e`)

### 2. Cohort Filters and Exclusions
- **Division Gate:** `Standardized` `Client-on-Prem` (`CoP`) division (`endpoints_rules.md` §2.9.5, §4.3, §4.5, §5.3) and `2026-11-C1` `agentic_combined` `r1024` submission.
- **Availability Gate:** `Available` `Standardized` `r1024` point with complete `report.txt`, `result_summary.json`, `accuracy_results.json`, and `system_power.json`.
- **Power Envelope Separation:** Panel `a` contrasts optional 1 Hz AC metering in `MLPerf Power` against `Tier-3` `system_power.json` (`9.73 kW` `component_sum` with D.1 `5 pJ/bit` default + `+50%` air overhead) in `Endpoints v1.0`.
- **Schema Normalization and Deduplication:** Pre-stop tracked duration and turn count come directly from `result_summary.json`; full-run duration (`5.32 h`) and total turns (`163,224 = 8 × 20,403`) come directly from `report.txt` and `output_sequence_lengths_full_run`.
- **Sample Sizes (`N`):** `N = 1` `C = 1,024` `r1024` receipt (`163,224` full turns; `129,730` pre-stop; `33,494` post-stop) within the `14`-curve `v1.0` corpus (`*max_curve_pys` `n = 16`, `*swe_ac_files` `n = 4`).

### 3. Point-by-Point Human Verification Table

| Panel | Plotted Label | Displayed Text | Exact Value | N | Algebraic Formula and Raw Inputs | Source File Path and Row/Key Filter |
| :--- | :--- | :--- | ---: | ---: | :--- | :--- |
| `a` | `Endpoints per-query tag entropy floor` | `not drawn (Session tags box; single-turn 64-bit tag)` | `64.000000` | `1` | `min_bytes * bits_per_byte` (`min_bytes=8, bits_per_byte=8`) | `data/raw/endpoints/endpoints_policies_endpoints_rules.md` (Normative Rule (§2.9.5.1)) |
| `a` | `Endpoints v1.0 minimum submitted curve points (observed)` | `not drawn: 7 to 16 points per curve` | `7.000000` | `21` | `min(curve_point_counts)` (`curve_point_counts=[7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 8.0, 8.0, 9.0, 9.0, 9.0, 9.0, 9.0, 10.0, 10.0, 10.0, 10.0, 11.0, 13.0, 16.0], rule_minimum_agentic_pts=7`) | `data/raw/endpoints/mlperf_endpoints_v1.0_public.csv` (Standardized / Available) |
| `a` | `Endpoints v1.0 maximum submitted curve points` | `not drawn: 7 to 16 points per curve` | `16.000000` | `14` | `low_lat_pts + low_c_pts + med_c_pts + high_c_pts` (`low_lat_pts=1, low_c_pts=2, med_c_pts=5, high_c_pts=8`) | `data/raw/endpoints/mlperf_endpoints_v1.0_public.csv` (Standardized / Available) |
| `b` | `C=1024 timed window duration (hours), previously labeled steady-state duration` | `not drawn (panel b cut): Timed window, 4.31 h` | `4.311030` | `1` | `duration_ns / 3600000000000.0` (`duration_ns=15519707636050`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/result_summary.json` (Standardized / Available) |
| `b` | `C=1024 pre-stop tracked turns` | `not drawn (panel b cut): not printed` | `129730.000000` | `1` | `stop_turns + length_turns + tool_turns` (`stop_turns=12759, length_turns=6018, tool_turns=110953`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/result_summary.json` (Standardized / Available) |
| `b` | `C=1024 untimed post-stop drain duration (hours)` | `not drawn (panel b cut): not printed (bar length only)` | `1.004315` | `1` | `(full_duration_s - steady_duration_s) / 3600.0` (`full_duration_s=19135.24, steady_duration_s=15519.707636`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/report.txt` (Standardized / Available) |
| `b` | `C=1024 untimed drain turns` | `not drawn (panel b cut): not printed` | `33494.000000` | `1` | `full_turns - steady_turns` (`full_turns=163224, steady_turns=129730`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/result_summary.json` (Standardized / Available) |
| `b` | `C=1024 untimed drain turn share (%)` | `not drawn (panel b cut): Untimed drain, 20.5% of turns` | `20.520267` | `1` | `100.0 * (full_turns - steady_turns) / full_turns` (`full_turns=163224, steady_turns=129730`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/result_summary.json` (Standardized / Available) |
| `b` | `C=1024 full-run duration (hours)` | `not drawn (panel b cut): not printed (bar length only)` | `5.315344` | `1` | `full_duration_s / 3600.0` (`full_duration_s=19135.24`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/report.txt` (Standardized / Available) |
| `b` | `C=1024 full-run total turns` | `not drawn (panel b cut): not printed` | `163224.000000` | `8` | `passes * turns_per_pass` (`passes=8, turns_per_pass=20403`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/report.txt` (Standardized / Available) |
| `b` | `C=1024 full-run inline accuracy score (%)` | `not drawn (panel b cut): Accuracy over all turns, 53.1%` | `53.130000` | `163224` | `raw_score * 100.0` (`raw_score=0.5313`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/deepseek-v4_1-flash/r1024/accuracy_results.json` (Standardized / Available) |
| `b` | `C=1024 8-acc server provisioned Tier-3 power (kW)` | `not drawn (panel b cut): caption: consortium-estimated 9.73 kW rating` | `9.730000` | `1` | `round((cpu_n * cpu_w + acc_n * acc_w + bw_tbps * 8.0 * pj_per_bit) * 1.5 / 1000.0, 2)` (`cpu_n=2, cpu_w=300, acc_n=8, acc_w=700, bw_tbps=7.2, pj_per_bit=5`) | `data/raw/endpoints/endpoints_results_v1.0/2026-11-C1/Krai/1.0.0.deepseek-v4_1-flash.agentic_combined.1/results/HPE_Cray_XD670_(8x_H200-SXM-141GB,_vLLM)/system_power.json` (Standardized / Available) |
| `b` | `Fixed SWE-bench region count` | `not drawn (panel b cut): caption: SWE-bench Verified, 200 tasks x 4 runs` | `4.000000` | `1` | `ultra_low + low + medium + high` (`ultra_low=1, low=1, medium=1, high=1`) | `data/raw/endpoints/endpoints_policies_endpoints_rules.md` (Normative Rule (§4.3)) |
| `b` | `SWE-bench Verified pinned task count per run` | `not drawn (panel b cut): caption: SWE-bench Verified, 200 tasks x 4 runs` | `200.000000` | `4` | `curve_total_swe_samples / swe_regions` (`curve_total_swe_samples=800, swe_regions=4`) | `data/raw/endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md` (Normative Rule (§4.3)) |

### 4. Copy-Paste Terminal Verification Snippet

```bash
python3 - << 'EOF'
import collections, csv, json, pathlib, re, xml.etree.ElementTree as ET, yaml

root = pathlib.Path.cwd()  # run from the paper folder (the one holding data/ and artifact/)
raw = root / "data" / "raw"
fig_dir = root / "artifact" / "figures" / "fig05_endpoints_architecture"
sidecar = yaml.safe_load((fig_dir / "fig5_endpoints_architecture.provenance.yml").read_text(encoding="utf-8"))
expected = {p["neutral_label"]: float(p["plotted_value"]) for p in sidecar["data_points"]}
tol = 1e-4

rules = (raw / "endpoints/endpoints_policies_endpoints_rules.md").read_text(encoding="utf-8")
ag_readme = (raw / "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md").read_text(encoding="utf-8")
tag_bits = float(re.search(r"#### 2\.9\.5\.1.*?(\d+)\s+bits", rules, re.S).group(1))
min_pts = float(re.search(r"Agentic benchmarks require \*\*(\d+) points\*\*", rules).group(1))
swe_n = float(re.search(r"Agentic \| \*\*(\d+)\*\*", rules).group(1))
swe_tasks = float(re.search(r"`[^`]*num_instances` must be set to `(\d+)`", ag_readme).group(1))

with open(raw / "endpoints/mlperf_endpoints_v1.0_public.csv", encoding="utf-8") as fh:
    ep10 = list(csv.DictReader(fh))
max_pts = float(max(collections.Counter((r["cohort"], r["submitter"], r["submission_package"]) for r in ep10).values()))

r1024 = next(p for p in (raw / "endpoints/endpoints_results_v1.0").rglob("r1024") if "1.0.0.deepseek-v4_1-flash.agentic_combined.1" in str(p))
rep = (r1024 / "report.txt").read_text(encoding="utf-8")
sm = json.loads((r1024 / "result_summary.json").read_text(encoding="utf-8"))
ac = json.loads((r1024 / "accuracy_results.json").read_text(encoding="utf-8"))
sp = json.loads((r1024.parent.parent / "system_power.json").read_text(encoding="utf-8"))

steady_s = float(sm["duration_ns"]) / 1e9
steady_h = steady_s / 3600.0
full_s = float(re.search(r"duration=([0-9.]+)s", rep).group(1))
full_h = full_s / 3600.0
drain_h = (full_s - steady_s) / 3600.0
steady_turns = float(sm["n_samples_completed"])
full_turns = float(sm["output_sequence_lengths_full_run"]["n_turns_counted"])
drain_turns = full_turns - steady_turns
drain_pct = 100.0 * drain_turns / full_turns
inline_pct = float(ac["accuracy_scores"][0]["score"]) * 100.0

ns0 = sp["node_sets"][0]["components"]
cpu_w = ns0["cpu"]["count_per_node"] * ns0["cpu"]["tdp_per_unit"]["value_w"]
acc_w = ns0["accelerator"]["count_per_node"] * ns0["accelerator"]["tdp_per_unit"]["value_w"]
su = ns0["scale_up_network"]
su_w = su["aggregate_bandwidth_tbps"] * 8.0 * su["energy_per_bit_pj"]["value_pj"]
prov_kw = round((cpu_w + acc_w + su_w) * 1.5 / 1000.0, 2)

checks = {
    "Endpoints per-query tag entropy floor": tag_bits,
    "Endpoints v1.0 minimum submitted curve points (observed)": min_pts,
    "Endpoints v1.0 maximum submitted curve points": max_pts,
    "C=1024 timed window duration (hours), previously labeled steady-state duration": steady_h,
    "C=1024 pre-stop tracked turns": steady_turns,
    "C=1024 untimed post-stop drain duration (hours)": drain_h,
    "C=1024 untimed drain turns": drain_turns,
    "C=1024 untimed drain turn share (%)": drain_pct,
    "C=1024 full-run duration (hours)": full_h,
    "C=1024 full-run total turns": full_turns,
    "C=1024 full-run inline accuracy score (%)": inline_pct,
    "C=1024 8-acc server provisioned Tier-3 power (kW)": prov_kw,
    "Fixed SWE-bench region count": swe_n,
    "SWE-bench Verified pinned task count per run": swe_tasks,
}
for k, v in checks.items():
    print(f"{k}: recomputed={v:.6f} vs sidecar={expected[k]:.6f}")
    assert abs(v - expected[k]) <= tol

svg_txt = "".join(ET.fromstring((fig_dir / "fig5_endpoints_architecture.svg").read_text(encoding="utf-8")).itertext())
safe_f5 = {"round": round, "min": min}
for pt in sidecar["data_points"]:
    val = float(eval(pt["formula"], {"__builtins__": {}}, {**safe_f5, **pt["raw_inputs"]}))
    assert abs(val - float(pt["plotted_value"])) <= tol
    if not pt["displayed_text"].startswith(("not drawn", "not printed", "caption:")):
        assert pt["displayed_text"] in svg_txt, f"Missing SVG text: {pt['displayed_text']}"
print("FIG 5 VERIFICATION PASSED.")
EOF
```

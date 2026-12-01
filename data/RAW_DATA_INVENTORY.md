# Local Raw Data Archive Inventory (`data/raw/`)

All benchmark result tables, system metadata manifests, power telemetry logs, policy histories, and historical SPEC CPU specifications used across the ISCA study are staged locally inside [`data/raw/`](raw/) and cryptographically indexed in [`data/raw/raw_manifest.json`](raw/raw_manifest.json).

- **Archived files in `data/raw/`:** `4,728` files (`109.31 MB` on disk)
- **Offline verification command:** `python3 scripts/harvest_mlperf_raw.py --verify-offline` (verifies every SHA-256 digest and row count without network calls)

---

## 1. Suite-by-Suite Local Coverage Summary

| Suite | Version Span | Rounds Staged Locally | Primary Unified Local Table | Record Count | Status & Notes |
| :--- | :--- | :---: | :--- | ---: | :--- |
| **MLPerf Training** | `v0.5` – `v6.1` (2018–2026) | `15 / 15` | [`raw/training/mlperf_training_all_versions.csv`](raw/training/mlperf_training_all_versions.csv) | `2,822` | Complete across all 15 rounds (incl. `v6.1` LLM post-training RL & `v6.0` MLLOG/`scaling.json` logs) |
| **MLPerf Inference** | `v0.5` – `v6.1` (2019–2026) | `14 / 14` | [`raw/inference/mlperf_inference_all_14_rounds_public.csv.gz`](raw/inference/mlperf_inference_all_14_rounds_public.csv.gz) & [`mlperf_inference_all_14_rounds_tableau.csv.gz`](raw/inference/mlperf_inference_all_14_rounds_tableau.csv.gz) | `63,763` / `89,744` | All 14 rounds locally staged (`v4.1` gap filled via `mlperf_inference_v4.1_normalized.csv`, `936` normalized perf rows) |
| **MLPerf Endpoints** | `v0.7` – `v1.0` (2026) | `2 / 2` (`3` cohorts) | [`raw/endpoints/mlperf_endpoints_all_versions.csv`](raw/endpoints/mlperf_endpoints_all_versions.csv) | `237` | `v0.7` (`100` pts) + rolling `v1.0` cohorts `2026-11-C0` (`100` pts) & `2026-11-C1` (`37` pts) + `14` `system_power.json` |
| **MLPerf Storage** | `v0.5` – `v3.0` (2023–2026) | `4 / 4` | [`raw/storage/mlperf_storage_all_versions.csv`](raw/storage/mlperf_storage_all_versions.csv) | `1,319` | `v0.5`–`v2.0` (`1,179` unrolled metric rows across `453` submissions) + `v3.0` (`140` submissions from `471` `summary.json` runs across training, checkpointing, KV cache, VDB) |
| **MLPerf HPC** | `v0.7` – `v3.0` (2020–2023) | `4 / 4` | [`raw/hpc/mlperf_hpc_all_versions.csv`](raw/hpc/mlperf_hpc_all_versions.csv) | `165` | Complete across all 4 published rounds (suite retired by MLCommons in Jan 2025) |
| **MLPerf Mobile** | `v0.7` – `v6.0` (2020–2026) | `11 / 11` | [`raw/mobile/mlperf_mobile_public.csv`](raw/mobile/mlperf_mobile_public.csv) | `292` | Complete across all 11 rounds (`v0.7` through `v6.0` on-device LLM release) |
| **MLPerf Tiny** | `v0.5` – `v1.4` (2021–2026) | `7 / 7` | [`raw/tiny/mlperf_tiny_public.csv`](raw/tiny/mlperf_tiny_public.csv) | `663` | Complete across all 7 rounds (`v0.5` through `v1.4` + `tiny_results_v1.4` logs) |
| **MLPerf Client** | `v0.5` – `v2.0.1` (2024–2026) | `8` releases | [`raw/client/mlperf_client_releases_v0.5_v2.0.json`](raw/client/mlperf_client_releases_v0.5_v2.0.json) | `0` central rows (`8` releases) | Executable desktop harness (`mlcommons/mlperf_client`); no consortium-hosted public results repo exists |
| **MLPerf Automotive & AlgoPerf** | `v0.5` (2024–2025) | `2 / 2` | [`raw/automotive_and_algoperf/mlperf_automotive_v0.5.csv`](raw/automotive_and_algoperf/mlperf_automotive_v0.5.csv) & [`mlperf_algoperf_v0.5.csv`](raw/automotive_and_algoperf/mlperf_algoperf_v0.5.csv) | `9` / `17` | Official `summary_results.json` (`Automotive v0.5`) and `AlgoPerf v0.5` table |
| **SPEC CPU** | `CPU89` – `CPU2026` (1989–2026) | `7 / 7` | [`raw/spec_cpu/spec_cpu_suites_1989_2026.json`](raw/spec_cpu/spec_cpu_suites_1989_2026.json) | `7` suites (`198` entries) | Exact release dates, inter-release intervals, benchmark rosters, carryover lineages, and memory footprints |

---

## 2. Version-by-Version Matrix

### 2.1 MLPerf Training (`15 / 15` Rounds Local)

| Round | Release Date | Local Per-Round CSV | Valid Result Rows | Notes |
| :--- | :---: | :--- | ---: | :--- |
| `v0.5` | `2018-12-12` | [`raw/training/per_round/training_v0.5.csv`](raw/training/per_round/training_v0.5.csv) | `89` | Includes Open/Reference rows from historical archive |
| `v0.6` | `2019-07-10` | [`raw/training/per_round/training_v0.6.csv`](raw/training/per_round/training_v0.6.csv) | `103` | Official MLCommons summary export |
| `v0.7` | `2020-07-29` | [`raw/training/per_round/training_v0.7.csv`](raw/training/per_round/training_v0.7.csv) | `138` | Official MLCommons summary export |
| `v1.0` | `2021-06-23` | [`raw/training/per_round/training_v1.0.csv`](raw/training/per_round/training_v1.0.csv) | `149` | Official MLCommons summary export |
| `v1.1` | `2021-12-01` | [`raw/training/per_round/training_v1.1.csv`](raw/training/per_round/training_v1.1.csv) | `186` | Official MLCommons summary export |
| `v2.0` | `2022-06-29` | [`raw/training/per_round/training_v2.0.csv`](raw/training/per_round/training_v2.0.csv) | `262` | Official MLCommons summary export |
| `v2.1` | `2022-11-09` | [`raw/training/per_round/training_v2.1.csv`](raw/training/per_round/training_v2.1.csv) | `199` | Official MLCommons summary export |
| `v3.0` | `2023-06-27` | [`raw/training/per_round/training_v3.0.csv`](raw/training/per_round/training_v3.0.csv) | `259` | Official MLCommons summary export |
| `v3.1` | `2023-11-08` | [`raw/training/per_round/training_v3.1.csv`](raw/training/per_round/training_v3.1.csv) | `209` | Official MLCommons summary export |
| `v4.0` | `2024-06-12` | [`raw/training/per_round/training_v4.0.csv`](raw/training/per_round/training_v4.0.csv) | `205` | Official MLCommons summary export |
| `v4.1` | `2024-11-13` | [`raw/training/per_round/training_v4.1.csv`](raw/training/per_round/training_v4.1.csv) | `153` | Official MLCommons summary export |
| `v5.0` | `2025-06-04` | [`raw/training/per_round/training_v5.0.csv`](raw/training/per_round/training_v5.0.csv) | `205` | Official MLCommons summary export |
| `v5.1` | `2025-11-05` | [`raw/training/per_round/training_v5.1.csv`](raw/training/per_round/training_v5.1.csv) | `185` | Official MLCommons summary export |
| `v6.0` | `2026-05-20` | [`raw/training/per_round/training_v6.0.csv`](raw/training/per_round/training_v6.0.csv) | `229` | Also includes 141 raw MLLOG `result_0.txt` + 60 `scaling.json` in `raw/training/training_results_v6.0/` |
| `v6.1` | `2026-11-11` | [`raw/training/per_round/training_v6.1.csv`](raw/training/per_round/training_v6.1.csv) | `251` | Includes `qwen35_397b_grpo` LLM post-training RL, `dlrmv4` HSTU, `deepseekv3_671b` |

### 2.2 MLPerf Inference (`14 / 14` Rounds Local)

| Round | Release Date | Tableau Master Valid Rows | Deduplicated `mlperf_inference_public.csv.gz` Rows | Additional Local Raw Artifacts |
| :--- | :---: | ---: | ---: | :--- |
| `v0.5` | `2019-11-06` | `654` | `110` | `inference_v0.5_tableau.csv` |
| `v0.7` | `2020-10-21` | `1,679` | `953` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v1.0` | `2021-04-21` | `3,674` | `2,790` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v1.1` | `2021-09-22` | `2,478` | `1,814` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v2.0` | `2022-04-06` | `8,292` | `3,632` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v2.1` | `2022-09-08` | `10,357` | `3,414` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v3.0` | `2023-04-05` | `12,077` | `7,288` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v3.1` | `2023-09-11` | `17,573` | `13,427` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v4.0` | `2024-03-27` | `11,341` | `9,485` | Included in `hpca2025_mlperf_power_historical.csv.gz` |
| `v4.1` | `2024-08-28` | `972` | `936` | `inference_v4.1_tableau.csv` (fills prior aggregate gap) |
| `v5.0` | `2025-04-02` | `18,127` | `17,454` | `inference_v5.0_summary_results.json` |
| `v5.1` | `2025-09-09` | `1,496` | `1,448` | `inference_v5.1_summary_results.json` + 12 Lenovo B200 `spl.txt` power logs |
| `v6.0` | `2026-04-01` | `522` | `520` | `inference_v6.0_summary_results.json` |
| `v6.1` | `2026-09-16` | `502` | `492` | `inference_v6.1.csv` (`492` raw summary rows) |

### 2.3 MLPerf Endpoints (`v0.7` & `v1.0` Rolling Cohorts Local)

| Release / Cohort | Pinned GitHub Ref | Curves | Operating Points | `report.txt` Files | `system_power.json` | `src/` & `server_configs/` Files | Local Artifacts |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `v0.7` (2026-07) | `mlcommons/endpoints_results_v0.7@b5328511ab` | `10` | `100` (`99` complete) | `52` | `0` | `481` `src/` | [`mlperf_endpoints_v0.7_public.csv`](raw/endpoints/mlperf_endpoints_v0.7_public.csv), `endpoints_results_v0.7/` |
| `v1.0` (`2026-11-C0`, Nov 4) | `mlcommons/endpoints_results@4e45d3263f` | `10` | `100` | `46` | `10` | `1308` `src/` + `46` `server_configs/` (`C0+C1`) | [`mlperf_endpoints_v1.0_public.csv`](raw/endpoints/mlperf_endpoints_v1.0_public.csv), `endpoints_results_v1.0/2026-11-C0/` |
| `v1.0` (`2026-11-C1`, Nov 18) | `mlcommons/endpoints_results@2c114431cf` | `4` | `37` | `9` | `4` | `112` `docs/*.md` (`C0+C1`) | [`mlperf_endpoints_v1.0_public.csv`](raw/endpoints/mlperf_endpoints_v1.0_public.csv), `endpoints_results_v1.0/2026-11-C1/` |

### 2.4 MLPerf Storage (`v0.5`–`v3.0`) & MLPerf HPC (`v0.7`–`v3.0`)

| Suite | Round | Release Date | Local Per-Round CSV | Rows | Workloads Covered |
| :--- | :--- | :---: | :--- | ---: | :--- |
| **Storage** | `v0.5` | `2023-09-11` | [`raw/storage/per_round/storage_v0.5.csv`](raw/storage/per_round/storage_v0.5.csv) | `176` | 3D U-Net, BERT-Large training data ingestion |
| **Storage** | `v1.0` | `2024-08-14` | [`raw/storage/per_round/storage_v1.0.csv`](raw/storage/per_round/storage_v1.0.csv) | `333` | 3D U-Net, ResNet-50, CosmoFlow training data ingestion |
| **Storage** | `v2.0` | `2025-08-06` | [`raw/storage/per_round/storage_v2.0.csv`](raw/storage/per_round/storage_v2.0.csv) | `670` | 3D U-Net, ResNet-50, CosmoFlow + Llama 3 checkpointing |
| **Storage** | `v3.0` | `2026-09-01` | [`raw/storage/per_round/storage_v3.0.csv`](raw/storage/per_round/storage_v3.0.csv) | `140` | Training, Llama 3 checkpointing, LLM KV Cache, VectorDB (`471` run summaries) |
| **HPC** | `v0.7` | `2020-11-18` | [`raw/hpc/per_round/hpc_v0.7.csv`](raw/hpc/per_round/hpc_v0.7.csv) | `15` | CosmoFlow, DeepCAM, OpenCatalyst (`v1.0+`), HACC (`v3.0`) |
| **HPC** | `v1.0` | `2021-11-17` | [`raw/hpc/per_round/hpc_v1.0.csv`](raw/hpc/per_round/hpc_v1.0.csv) | `55` | CosmoFlow, DeepCAM, OpenCatalyst (`v1.0+`), HACC (`v3.0`) |
| **HPC** | `v2.0` | `2022-11-16` | [`raw/hpc/per_round/hpc_v2.0.csv`](raw/hpc/per_round/hpc_v2.0.csv) | `49` | CosmoFlow, DeepCAM, OpenCatalyst (`v1.0+`), HACC (`v3.0`) |
| **HPC** | `v3.0` | `2023-11-13` | [`raw/hpc/per_round/hpc_v3.0.csv`](raw/hpc/per_round/hpc_v3.0.csv) | `46` | CosmoFlow, DeepCAM, OpenCatalyst (`v1.0+`), HACC (`v3.0`) |

### 2.5 MLPerf Mobile (`v0.7`–`v6.0`) & MLPerf Tiny (`v0.5`–`v1.4`)

- **Mobile (`11` rounds in [`raw/mobile/mlperf_mobile_public.csv`](raw/mobile/mlperf_mobile_public.csv), `292` rows):** `v0.7`: `38`, `v1.0`: `41`, `v1.1`: `30`, `v2.0`: `22`, `v2.1`: `27`, `v3.0`: `24`, `v3.1`: `18`, `v4.0`: `39`, `v4.1`: `19`, `v5.0`: `27`, `v6.0`: `7`
- **Tiny (`7` rounds in [`raw/tiny/mlperf_tiny_public.csv`](raw/tiny/mlperf_tiny_public.csv), `663` rows):** `v0.5`: `25`, `v0.7`: `93`, `v1.0`: `100`, `v1.1`: `152`, `v1.2`: `91`, `v1.3`: `70`, `v1.4`: `132`

### 2.6 Historical SPEC CPU (`CPU89` – `CPU2026`, 1989–2026)

| Suite | Release | Months Since Prior | Benchmark Entries | Distinct Apps | Carried From Prior | Target Rate Memory (GB/copy) | Target Speed Memory (GB) |
| :--- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `CPU89` | `1989-10` | — | `10` | `10` | `0` | `0.008` | `0.008` |
| `CPU92` | `1992-09` | `35` | `20` | `19` | `9` | `0.032` | `0.032` |
| `CPU95` | `1995-08` | `35` | `18` | `18` | `9` | `0.064` | `0.064` |
| `CPU2000` | `1999-12` | `52` | `26` | `26` | `7` | `0.2` | `0.2` |
| `CPU2006` | `2006-08` | `80` | `29` | `29` | `4` | `0.9` | `0.9` |
| `CPU2017` | `2017-06` | `130` | `43` | `24` | `13` | `2.0` | `16.0` |
| `CPU2026` | `2026-05` | `107` | `52` | `38` | `9` | `2.0` | `64.0` |

---

## 3. Hardware Specifications & Supporting Provenance Tables (`raw/hardware_specs/`)

- [`epoch_nvidia_sxm_specs.csv`](raw/hardware_specs/epoch_nvidia_sxm_specs.csv) & [`laics_2025_card_specs.csv`](raw/hardware_specs/laics_2025_card_specs.csv) — Accelerator FP/INT tensor throughput, HBM bandwidth, capacity, and TDP specifications.
- [`ai_energy_score_public.csv`](raw/hardware_specs/ai_energy_score_public.csv) — Public AI Energy Score single-GPU benchmark table.
- Longitudinal pairing & power-calibration receipts (`mlperf_contract_inventory.csv`, `mlperf_fixed_scale_frontiers.csv`, `mlperf_release_frontiers.csv`, `matched_wall_energy_gains.csv`, `energy_and_power_audit.json`, `workflows_and_agents.json`).

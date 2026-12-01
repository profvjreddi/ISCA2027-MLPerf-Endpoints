# Google MLPerf Endpoints v0.7 Submission — DeepSeek-R1 on GB300 NVL72

This submission contains Google’s MLPerf Endpoints Standardized / Client-on-Prem submission for DeepSeek-R1 on a GB300 NVL72 system using TensorRT-LLM.

## Submission summary

* Submitter: Google
* Division: Standardized
* Scenario: Client-on-Prem (CoP)
* Availability: Available
* System: `GB300-NVL72_GB300-288GB_aarch64x72_TRT`
* Model: `deepseek-r1`
* Serving framework: TensorRT-LLM
* Maximum supported concurrency: 8192
* Endpoint: `internal://google/gb300-nvl72-x72-trtllm`

## Submitted Pareto points

The submitted DeepSeek-R1 points are:

* `point_4`
* `point_48`
* `point_64`
* `point_256`
* `point_512`
* `point_1024`
* `point_2048`
* `point_4096`
* `point_8192`

All submitted points passed the DeepSeek-R1 accuracy target. Higher-concurrency runs that did not pass accuracy are intentionally excluded.

## System

| Property | Value |
|---|---|
| System | GB300-NVL72 (18 nodes, 72× GB300 GPUs) |
| Model | DeepSeek-R1 671B |
| Division | Standardized (CoP) |
| Availability | Available |
| Serving Framework | TensorRT-LLM 1.3.0rc14 (disaggregated prefill/decode) |
| Weights | nvidia/DeepSeek-R1-NVFP4-v2 (NVFP4 weights, FP8 KV cache) |
| Speculative Decoding | MTP (3 next-token prediction layers) |
| Max Supported Concurrency | 8192 |

## Layout
```text
Google/
├── README.md
├── systems/
│   └── GB300-NVL72_GB300-288GB_aarch64x72_TRT.json
├── documentation/
│   └── calibration.adoc
├── pareto/
│   └── GB300-NVL72_GB300-288GB_aarch64x72_TRT/
│       └── deepseek-r1/
│           ├── points/
│           │   └── point_<concurrency>.yaml
│           └── results/
│               └── point_<concurrency>/
│                   ├── system_desc.json
│                   ├── config.yaml
│                   ├── results_summary.json
│                   └── accuracy/
│                       └── results.json
└── src/
    ├── configs/
    │   └── GB300-NVL72_GB300-288GB_aarch64x72_TRT/
    │       └── deepseek-r1/
    │           └── point_<concurrency>/
    ├── deepseek-r1/
    ├── sflow/
    └── tools/
```

## Submitted Points

| Concurrency | Region | System TPS | TPS/User | TTFT P50 | TTFT P95 | Accuracy (EM) |
|---|---|---|---|---|---|---|
| 4 | Low Latency | 1,234 | 308.5 | 160 ms |  192 ms | 81.08 |
| 48 | Low Throughput | 10,864 | 226.3 |  281 ms | 163 ms | 81.06 |
| 64 | Med Throughput | 14,294 | 223.3 |  164 ms | 291 ms | 80.63 |
| 256 | Med Throughput | 44,857 | 175.2 |  296 ms | 2,465 ms | 81.02 |
| 512 | High Throughput | 82,717 | 161.5 |  233 ms | 309 ms | 81.27 |
| 1024 | High Throughput | 132,474 | 129.3 |  261 ms | 322 ms | 81.40 |
| 2048 | High Throughput | 200,860 | 98.1 |  298 ms | 1,428 ms | 80.70 |
| 4096 | High Throughput | 325,843 | 79.6 |  337 ms | 2,908 ms | 80.63 |
| 8192 | High Throughput | 408,369 | 49.8 |  345 ms | 6,380 ms | 81.59 |

Accuracy target: exact_match ≥ 80.54 (99% of reference 81.3582). All 9 points pass.

## Reproduce notes

Each submitted point has a matching configuration directory under:

```text
src/configs/GB300-NVL72_GB300-288GB_aarch64x72_TRT/deepseek-r1/point_<concurrency>/
```

These directories contain the client, server, environment, and configuration used to reproduce the measurement point.

The `pareto/.../results/point_<concurrency>/` directories contain the measured result summaries, client config, system description, and accuracy results used by `endpoints-submission-cli submissions create-local`.

Reproduce a measurement point:
1. Acquire weights: `git clone https://huggingface.co/nvidia/DeepSeek-R1-NVFP4-v2`
2. Server and client configs for each point are in `src/configs/GB300-NVL72_GB300-288GB_aarch64x72_TRT/deepseek-r1/point_<C>/`.
3. Launch the TRT-LLM disaggregated serving stack using the server configs (`server-ctx.yaml`, `server-gen.yaml`, `server-env.yaml`).
4. Run the benchmark client with the corresponding `client.yaml`.

## Software Stack

| Component | Version |
|---|---|
| TensorRT-LLM | 1.3.0rc14 |
| CUDA Driver | 580.126.09 |
| OS | Ubuntu 24.04.3 LTS |

## Validation

The submission was validated locally with:

```bash
endpoints-submission-cli submissions create-local \
  --path /home/xiaotongyang_google_com/mlperf-endpoints/Google/ \
  --division standardized \
  --availability available \
  --scenario cop \
  --dry-run
```

The dry run passed before final submission.


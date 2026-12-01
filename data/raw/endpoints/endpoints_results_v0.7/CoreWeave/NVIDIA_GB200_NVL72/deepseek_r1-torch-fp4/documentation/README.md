# CoreWeave MLPerf Endpoints v0.7 Submission — DeepSeek-R1 on GB200 NVL72

CoreWeave's MLPerf Endpoints (v0.7, beta) Standardized submission for DeepSeek-R1 on a
NVIDIA GB200 NVL72 system, served with disaggregated TensorRT-LLM.

The serving stack, model, dataset, and launch harness follow NVIDIA's submission; CoreWeave's
changes are the cluster-specific adaptations described under [Reproduce](#reproduce) below.
Weight/calibration details are in [`documentation/calibration.adoc`](documentation/calibration.adoc).

## Submission summary

* Submitter: CoreWeave (`gshtrasberg@coreweave.com`)
* Division: Standardized
* Scenario: Client-on-Prem (CoP)
* Availability: Available
* System: `NVIDIA_GB200_NVL72`
* Model: `deepseek-r1` (`model_id: deepseek_r1-torch-fp4`)
* Serving framework: TensorRT-LLM (`1.3.0rc14`, disaggregated prefill/decode)
* Maximum supported concurrency: 16384

## System

| Property | Value |
|---|---|
| System | NVIDIA GB200 NVL72 — **17 nodes, 68× GB200 GPUs** |
| Host | 1× Grace (Neoverse-V2, 144 vCPU), 960 GiB LPDDR5X/node |
| Accelerator | NVIDIA GB200, 186 GiB HBM3e, NVLink 5 + NVSwitch (NVL72) |
| Model | DeepSeek-R1 671B |
| Division | Standardized (CoP) |
| Availability | Available |
| Serving framework | TensorRT-LLM 1.3.0rc14 (disaggregated prefill/decode) |
| Weights | `nvidia/DeepSeek-R1-0528-NVFP4-v2` (NVFP4 weights, FP8 KV cache) |
| Speculative decoding | MTP, 3 next-token layers (reduced to 1 at `point_8192`/`point_16384`) |
| Max supported concurrency | 16384 |

> CoreWeave runs each point on **68 GPUs / 17 nodes** (a single context/prefill server),
> versus NVIDIA's 72 GPUs / 18 nodes.

## Submitted points

Ten DeepSeek-R1 measurement points, all perf **+** accuracy. Metrics are from
`pareto/NVIDIA_GB200_NVL72/deepseek_r1-torch-fp4/results/point_<C>/`.

| Concurrency | Region | System TPS | TPS/User | TTFT P50 | TTFT P95 | Accuracy |
|---|---|---|---|---|---|---|
| 16    | Low Latency     | 4,017   | 318.5 | 237 ms | 14,812 ms | 80.74 |
| 32    | Low Latency     | 7,057   | 223.6 | 172 ms | 291 ms    | 80.74 |
| 48    | Low Throughput  | 10,486  | 222.7 | 187 ms | 316 ms    | 81.13 |
| 256   | Med Throughput  | 46,676  | 188.9 | 336 ms | 2,262 ms  | 80.99 |
| 512   | Med Throughput  | 78,792  | 158.8 | 423 ms | 1,679 ms  | 81.20 |
| 1024  | High Throughput | 127,636 | 128.0 | 317 ms | 1,680 ms  | 80.97 |
| 2048  | High Throughput | 193,265 | 96.4  | 368 ms | 1,362 ms  | 81.08 |
| 4096  | High Throughput | 290,646 | 73.7  | 372 ms | 4,348 ms  | 80.95 |
| 8192  | High Throughput | 389,091 | 51.1  | 514 ms | 14,163 ms | 81.22 |
| 16384 | High Throughput | 441,740 | 28.1  | 329 ms | 5,770 ms  | 80.77 |

System TPS = total output tokens ÷ measurement duration; TPS/User = 1 ÷ median TPOT.
Accuracy is `deepseek_r1_accuracy` exact-match over the full 4388-sample MLPerf eval set.
All points meet the DeepSeek-R1 accuracy target (99% of the reference, exact-match ≥ 80.54).

## Warmup

**No warmup was performed for any measurement point.** Every point's client is configured
with `warmup_connections: 0`, and each point YAML declares:

```yaml
warmup:
  enabled: false
  duration_s: 0
  requests_issued: 0
  requests_completed: 0
  concurrency: 1
  data_source: n/a
  initialization_steps: []
```

Because no warmup requests were issued, **no performance-dataset samples were used for
warmup** (§6.3.1). Consequently the v0.7 salting requirement does not apply and salting is
not enabled; KV-cache block reuse is disabled on the servers regardless
(`enable_block_reuse: false` in `server-ctx.yaml`/`server-gen.yaml`). All reported metrics
are collected from the measurement period only.

## Layout

```text
CoreWeave/
├── README.md                       # this file
├── documentation/
│   └── calibration.adoc            # weight-transformation / calibration disclosure
├── systems/
│   └── NVIDIA_GB200_NVL72.json
├── pareto/
│   └── NVIDIA_GB200_NVL72/
│       └── deepseek_r1-torch-fp4/
│           ├── points/
│           │   └── point_<C>.yaml
│           └── results/
│               └── point_<C>/
│                   ├── results.json          # accuracy_scores + outputs
│                   ├── results_summary.json  # throughput / latency distributions
│                   ├── config.yaml
│                   └── system_desc.json
└── src/
    └── deepseek_r1-torch-fp4/
        ├── trtllm_disagg_endpoints.yaml      # sflow workflow template
        └── point_<C>/                        # client / server / env configs per point
            ├── client.yaml
            ├── dsr1_config.yaml
            ├── server-ctx.yaml
            ├── server-gen.yaml
            ├── server-env.yaml
            ├── endpoint_env.yaml
            └── slurm_env.yaml
```

## Reproduce

Each submitted point is self-contained under `src/deepseek_r1-torch-fp4/point_<C>/` (client,
server, and env configs); measured outputs are under
`pareto/NVIDIA_GB200_NVL72/deepseek_r1-torch-fp4/results/point_<C>/`.

The stack is disaggregated TensorRT-LLM launched with NVIDIA's `nv-sflow` harness (SLURM +
Pyxis/Enroot), using the `trtllm_disagg_endpoints.yaml` template. Container images (arm64):
TRT-LLM `nvcr.io/nvidia/tensorrt-llm/release:1.3.0rc14`, the MLPerf `inference-endpoint`
client (`release/v0.5`), and the LiveCodeBench service (accuracy phase).

1. **Weights:** `git clone https://huggingface.co/nvidia/DeepSeek-R1-0528-NVFP4-v2`.
2. **Serve:** launch the disaggregated ctx/gen/frontend TRT-LLM servers from `server-ctx.yaml`,
   `server-gen.yaml`, and `server-env.yaml`.
3. **Benchmark:** run `inference-endpoint benchmark from-config -c client.yaml --mode both`
   (`type: submission` → performance then accuracy in one job).

Each point runs on **68 GPUs / 17 nodes** on a CoreWeave SLURM cluster (partition `gb200`,
account `cw-sup`). CoreWeave's launch differs from NVIDIA's reference only in values already
baked into the committed per-point configs: one context server instead of two (68 GPU/17 node
vs 72/18), SLURM `pmi2` + `--gres` GPU requests (vs `pmix` + `--exclusive`), and node-writable
HF cache paths.

> If your cluster is not SLURM + Pyxis/Enroot with these conventions, follow NVIDIA's
> published launch instructions for this benchmark and apply only the config values above.

## Software stack

| Component | Version |
|---|---|
| Serving framework | TensorRT-LLM 1.3.0rc14 |
| Inference backend | CUDA 13.2 |
| GPU driver | 595.71.05 |
| OS | Ubuntu 24.04 |

## Validation

The submission was validated with the MLPerf Endpoints submission checker
(`endpoints-submission-cli check-submission CoreWeave`), which passed with no §9.1 errors on
the submitted `CoreWeave/` folder.

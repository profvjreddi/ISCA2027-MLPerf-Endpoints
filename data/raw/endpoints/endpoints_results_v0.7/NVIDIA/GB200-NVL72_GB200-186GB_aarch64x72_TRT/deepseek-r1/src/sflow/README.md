# nv-sflow Runbook — Launch any point in `src/configs`

This document covers how to launch endpoint-based multi-node benchmarks with `nv-sflow`
from this repo's **`NVIDIA/src/configs/`** tree, in both interactive and batch modes.

The launch recipe is **uniform across every `(system, model, point)`** in `src/configs`:
you swap only the per-point config path and the model-config filename. Each point's
`<model>_config.yaml` carries explicit in-container paths to its own
`/work/NVIDIA/src/configs/<system>/<model>/point_<C>/` server/client files.

Three templates select the workflow:
- **`trtllm_disagg_endpoints_perf_only.yaml`** (perf-only) — runs the online performance point; works
  for **every** point.
- **`trtllm_disagg_endpoints.yaml`** (perf + accuracy) — adds the offline accuracy
  phase (full MLPerf 5-subset, in-run LiveCodeBench). Wired for the **deepseek-r1
  submission points** (their `client.yaml` is `type: submission`; the `deepseek_r1` scorer
  is DSR1-specific).
- **`trtllm_disagg_endpoints_gptoss_e2e.yaml`** (perf + accuracy, **gpt-oss**) — online
  perf + accuracy (aime25 / gpqa / livecodebench) in one run, using the package-native
  scorers (`pass_at_1`, `code_bench_scorer`) — no DSR1 evaluator. Use it for
  gpt-oss-120b perf+accuracy launches under
  [`configs/.../gpt-oss-120b/`](../configs/GB300-NVL72_GB300-288GB_aarch64x72_TRT/gpt-oss-120b/).

---

## Dependency

A SLURM-managed cluster with **Pyxis** and **Enroot** support is required. `nv-sflow`
relies on Pyxis/Enroot to launch containerized job steps via `srun` across multiple nodes.

---

## Section 1: Installation (on the login node)

Install `uv` and `sflow` once:

```bash
# Download uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Set up the virtual environment and install sflow
uv venv
uv pip install "sflow @ git+https://github.com/NVIDIA/nv-sflow.git@main"
source .venv/bin/activate
```

---

## Section 2: Container Environment Preparation

A run uses up to three containers, decoupled so each can be sized/built independently:

| Container | Used by | Required for |
| --- | --- | --- |
| **Backend** (TRT-LLM server) | ctx / gen / frontend server steps | every run |
| **Frontend** (endpoint client) | the `endpoint_benchmark` client step | every run |
| **LCB service** (LiveCodeBench sandbox) | the `lcb_service` step | **perf+accuracy only** (deepseek-r1 submission points **and** gpt-oss-120b accuracy points) |

### 2.1 Backend Container

`CONTAINER_IMAGE` defaults to `docker://nvcr.io/nvidia/tensorrt-llm/release:1.3.0rc14`
(pyxis imports per-node at job start). For faster 18-node startup, pre-import to a local
`.sqsh` once via `copy_sqsh_to_local.yaml`, then pass the path with `--set CONTAINER_IMAGE=`:

```bash
TMPDIR=/tmp uv run sflow batch \
  -f NVIDIA/src/sflow/tools/copy_sqsh_to_local.yaml \
  --set DOCKER_IMAGE=docker://nvcr.io/nvidia/tensorrt-llm/release:1.3.0rc14 \
  --set DUMP_DIR=<your-sqsh-dir> \
  --set SQSH_NAME=trtllm_release_1.3.0rc14 \
  --account=<acct> --partition=<part> --time=00:30:00 \
  -o /tmp/import_trtllm.sh --submit
```

Output: `<your-sqsh-dir>/trtllm_release_1.3.0rc14.sqsh`. Pass for all subsequent runs:
```
--set CONTAINER_IMAGE=<your-sqsh-dir>/trtllm_release_1.3.0rc14.sqsh
```

### 2.2 Frontend Client Container

**Every run — perf and perf+accuracy — uses the same endpoint client image,**
`inference-endpoint`. It ships the `inference-endpoint` CLI and (for the accuracy point)
the baked deepseek_r1 evaluator + venv + `mlperf_eval/`. The simplest path is to pull the
published image:

```
registry.gitlab.com/nvidia/mlperf-inference-partner/nv-mlpinf-partner/inference-endpoint:bbc8697385c312691a2121582c124c4da5a6682d
```

This image tag is the **single source of truth** for the published client image: when bumping the
client, update the sha here, in the per-point `slurm_env.yaml` pins (kept hardcoded for
reproducibility), and in `tools/generate_client_sqsh.yaml` — every other mention in this doc points
back to this box. The tag is the **`release/v0.5` tip** of **mlcommons/endpoints** (`bbc86973`).
This box is **the single source of truth for the endpoint image**: every point's `slurm_env.yaml`
`ENDPOINT_CONTAINER_IMAGE` pin must match the sha shown here.
It bakes the accuracy behavior the deepseek-r1 submission relies on: **in online (concurrency) mode
the accuracy phase runs at the point's perf concurrency, not `MAX_THROUGHPUT`.** This is REQUIRED
for low-decode-slot points (GB200 deepseek-r1 **c32 / c128 / c256**, gen `max_batch_size ≤ 4`):
under `MAX_THROUGHPUT` their long-reasoning streams are torn down once issued, so outputs truncate
and accuracy collapses to a ~28–52% artifact. Use the `release/v0.5` tip (the tag above); do **not** use
older tags (e.g. `08fb4ba4`) for those points. Higher-concurrency points (c512+) are unaffected.

**Multi-node servers require `HF_HOME` on a shared, writable mount.** Each point's `server-env.yaml`
sets `HF_HOME=/work/.hf_cache` so every node of a multi-node (DEP) ctx/gen server shares the
`trust_remote_code` modules; the default per-node, read-only `/root/.cache` makes multi-node gen
workers fail during model load with `fcntl.flock [Errno 116] Stale file handle`.

Pass it to `ENDPOINT_CONTAINER_IMAGE` via the `docker://` scheme directly, or pre-import
it to a local `.sqsh` with `copy_sqsh_to_local.yaml` (see Section 2.1) for faster
multi-node startup:

```bash
TMPDIR=/tmp uv run sflow batch \
  -f NVIDIA/src/sflow/tools/copy_sqsh_to_local.yaml \
  --set DOCKER_IMAGE=docker://<published client image tag from the box above> \
  --set DUMP_DIR=<your-sqsh-dir> \
  --set SQSH_NAME=endpoint_client_<sha8> \
  --account=<acct> --partition=<part> --time=00:30:00 \
  -o /tmp/import_client.sh --submit
```

Output: `<your-sqsh-dir>/endpoint_client_<sha8>.sqsh`. Pass either form as
`--set ENDPOINT_CONTAINER_IMAGE=<docker:// ref or .sqsh path>`.

#### Alternative: build it yourself

To build the client image instead of pulling it, use
`NVIDIA/src/sflow/tools/generate_client_sqsh.yaml` (builds from `ubuntu:24.04`, `uv pip
install`s `inference-endpoint` from the pinned `mlcommons/endpoints` ref):

```bash
TMPDIR=/tmp uv run sflow batch \
  -f NVIDIA/src/sflow/tools/generate_client_sqsh.yaml \
  --set DUMP_DIR=<your-sqsh-dir> \
  --account=<acct> --partition=<part> --time=00:30:00 \
  -o /tmp/build_client.sh --submit
```

Output: `<DUMP_DIR>/<SQSH_NAME>_<ref8>.sqsh` (e.g. `endpoint_client_bbc86973.sqsh`);
override the ref with `--set ENDPOINTS_GIT_REF=<ref>`.

**For gpt-oss-120b perf+accuracy**, populate the harmony tiktoken cache once on the login
node (`NVIDIA/src/sflow/tools/setup_harmony_cache.sh`); those point configs expect it at
`$WORK_DIR/harmony_cache_gptoss/` (compute nodes are offline, so it must be pre-populated).
These launches also need a client image built from the pinned `release/v0.5` — build it
with the **"build it yourself"** recipe in §2.2 (`generate_client_sqsh.yaml`,
`--set ENDPOINTS_GIT_REF=<pinned ref from Section 2.2>`).

### 2.2.1 Submission client contract (deepseek-r1) — common to every point

The per-point `client.yaml` files are intentionally lean (data only); this is the shared
contract they all follow, kept here rather than duplicated as a comment in each file:

- **`type: submission` + `benchmark_mode: online`** → `inference-endpoint benchmark from-config
  --mode both` runs the **performance** phase, then the **accuracy** phase, in one job.
- **Performance phase** — online at the point's `target_concurrency` over the eval set;
  `api_type: openai_completions` posts the MLPerf pre-tokenized prompts verbatim (exact ISL);
  `enable_block_reuse: false` on the ctx server prevents prefix-cache "cheating" when prompts
  repeat across the `n_samples_to_issue` loop.
- **Accuracy phase** — the full MLPerf 4388-sample, 5-subset eval, scored by the `deepseek_r1`
  scorer (math500/aime/gpqa/mmlu_pro in-run; livecodebench via the co-located lcb-service on
  `localhost:13835`). With the release/v0.5 client image it runs at the point's online concurrency
  (accuracy-load-pattern note above), not `MAX_THROUGHPUT`.
- **`model_params.name` MUST equal `basename(MODEL_PATH)`** — the id `trtllm-serve` registers;
  `tokenizer_name: "${MODEL_DIR}"` (local path) drives the client perf-metrics tokenizer and
  avoids an HF 401 on the served id.
- **`max_new_tokens: 20000`** (deepseek-r1), `temperature: 0.0`, `top_p: 1.0`, `streaming: 'on'`.
- **`report_dir`** = `/work/build/runs/dsr1_<sys>x72_c<C>`; the follow-on LCB scorer reads
  `<report_dir>/deepseek_eval/deepseek_r1_accuracy_{outputs.parquet,results.json}`.

Per-point, only `name`, `target_concurrency`, `n_samples_to_issue`, and `report_dir` differ.

### 2.3 LCB Service Container (accuracy only — deepseek-r1 submission points & gpt-oss-120b accuracy points)

**Only perf+accuracy points need this; every perf-only point runs without it.** The
accuracy step grades the LiveCodeBench subset against a co-located WebSocket sandbox on
`localhost:13835` (gpt-oss reaches it via the package-native `code_bench_scorer`, deepseek-r1
via its evaluator). Use the published `release_v6` image, imported to a `.sqsh`
**on an aarch64 node** (the image is arm64-only):

```bash
TMPDIR=/tmp uv run sflow batch \
  -f NVIDIA/src/sflow/tools/copy_sqsh_to_local.yaml \
  --set DOCKER_IMAGE=docker://registry.gitlab.com/nvidia/mlperf-inference-partner/nv-mlpinf-partner/lcb-service:release_v6 \
  --set DUMP_DIR=<your-sqsh-dir> \
  --set SQSH_NAME=lcb-service_release_v6 \
  --account=<acct> --partition=<part> --time=00:30:00 \
  -o /tmp/import_lcb.sh --submit
```

Pass the result as `--set LCB_CONTAINER_IMAGE=<your-sqsh-dir>/lcb-service_release_v6.sqsh`.

> ⚠ The `lcb_service` task runs under `bash -c` (hardcoded in nv-sflow's `srun.py`). The
> `release_v6` image includes `/bin/sh` (static busybox) and a `/bin/bash` wrapper script —
> do **not** use an older build that copies busybox directly as `/bin/bash` (fails with
> `bash: applet not found`). The image is built from mlcommons/endpoints' `lcb_serve.dockerfile`.

---

## Section 3.0: Values You Must Set Before Launching

Anything marked **REQUIRED** has no default and the run fails without it. Paths under
`SCRATCH_DIR` are referenced *inside the container* (mounted at `/home/mlperf_inference_storage`).

> The same values apply to every `point_<C>/` — swap the path and the model-config filename
> (`dsr1_config.yaml` for deepseek-r1, `gptoss_config.yaml` for gpt-oss-120b). Each
> `<model>_config.yaml` lists explicit `/work/NVIDIA/src/configs/<system>/<model>/point_<C>/...`
> paths for its server/client files. The `LCB_CONTAINER_IMAGE` and `HF_TOKEN` rows below apply
> **only to accuracy points** (deepseek-r1 submission points and gpt-oss-120b accuracy points).

| Value | File / location | Default | Set it to |
| --- | --- | --- | --- |
| `WORK_DIR` | `…/point_<C>/slurm_env.yaml` | _(empty, **REQUIRED**)_ | Repo root (this repo); mounted at `/work`. `--set WORK_DIR=$PWD` |
| `ENDPOINT_CONTAINER_IMAGE` | `…/point_<C>/slurm_env.yaml` | _(empty, **REQUIRED**)_ | Endpoint client image (Section 2.2) — `docker://…inference-endpoint:<tag>` or a pre-imported `.sqsh`; same image for perf and accuracy |
| `SCRATCH_DIR` | `…/point_<C>/slurm_env.yaml` | a clone path | Host dir with **model + dataset** (→ `/home/mlperf_inference_storage`) |
| `SLURM_ACCOUNT` | `…/point_<C>/slurm_env.yaml` | _(set)_ | Your SLURM account (or `--account=` for `sflow batch`) |
| `CONTAINER_IMAGE` | `…/point_<C>/slurm_env.yaml` | `docker://…trt-llm…1.3.0rc14` | Leave as-is or override with pre-imported `.sqsh` (Section 2.1) |
| `MODEL_PATH` | `…/point_<C>/{dsr1,gptoss}_config.yaml` | model path under scratch | In-container path to the weights |
| **Accuracy points only (deepseek-r1 submission + gpt-oss-120b accuracy):** | | | |
| `LCB_CONTAINER_IMAGE` | `…/point_<C>/slurm_env.yaml` | _(empty, **REQUIRED for acc**)_ | lcb-service `.sqsh` (Section 2.3) |
| `HF_TOKEN` | `…/point_<C>/slurm_env.yaml` (gpt-oss) | _(empty)_ | **REQUIRED for gpt-oss-120b accuracy** -- the `gpqa` accuracy dataset is a gated HF dataset and 401s without it. Pass `--set HF_TOKEN=<hf_...>` at submit so the secret stays out of committed files. Empty/unused for deepseek-r1 (its accuracy uses a committed parquet). |

**Cluster allocation (`sflow batch` only) — set via CLI flags, NOT the yaml.** In batch
mode `sflow` builds the `#SBATCH` directives from flags and ignores the yaml
`SLURM_PARTITION` / `SLURM_TIME` / `SLURM_NODES`:

| Flag | Use |
| --- | --- |
| `--nodes=18` | **Full NVL72 = 72 GPUs** (18 × 4) — required for a submission point |
| `--partition=<your_partition>` | Your GPU partition |
| `--time=04:30:00` | Walltime. **Required** (perf ~4000s + accuracy + startup); the partition default often kills the job early |

---

## Section 3.1: Quickstart — Interactive Launch

### Generic pattern (perf-only — works for every point)

Run from the **repo root** (so `$PWD` ↔ `/work` and the `-f` paths line up):

```bash
sflow run \
  -f NVIDIA/src/configs/<SYSTEM>/<MODEL>/point_<C>/<MODEL>_config.yaml \
  -f NVIDIA/src/configs/<SYSTEM>/<MODEL>/point_<C>/slurm_env.yaml \
  -f NVIDIA/src/sflow/templates/trtllm_disagg_endpoints_perf_only.yaml \
  --set WORK_DIR=$PWD \
  --set ENDPOINT_CONTAINER_IMAGE=<endpoint client image (Section 2.2)> \
  --set SCRATCH_DIR=<host dir with models + datasets> \
  --set SLURM_ACCOUNT=<your_slurm_account> \
  --tui
```

`<MODEL>_config.yaml` is `dsr1_config.yaml` (deepseek-r1) or `gptoss_config.yaml` (gpt-oss-120b).
Example — GB300 deepseek-r1 `point_512`:
```bash
sflow run \
  -f NVIDIA/src/configs/GB300-NVL72_GB300-288GB_aarch64x72_TRT/deepseek-r1/point_512/dsr1_config.yaml \
  -f NVIDIA/src/configs/GB300-NVL72_GB300-288GB_aarch64x72_TRT/deepseek-r1/point_512/slurm_env.yaml \
  -f NVIDIA/src/sflow/templates/trtllm_disagg_endpoints_perf_only.yaml \
  --set WORK_DIR=$PWD --set ENDPOINT_CONTAINER_IMAGE=<endpoint client image (Section 2.2)> \
  --set SCRATCH_DIR=<…> --set SLURM_ACCOUNT=<…> --tui
```

### Perf + accuracy (GB200 deepseek-r1 `point_1024`)

Use the **perf+accuracy** template (`trtllm_disagg_endpoints.yaml`) and add the accuracy
`--set` (`LCB_CONTAINER_IMAGE` from Section 2.3):

```bash
sflow run \
  -f NVIDIA/src/configs/GB200-NVL72_GB200-186GB_aarch64x72_TRT/deepseek-r1/point_1024/dsr1_config.yaml \
  -f NVIDIA/src/configs/GB200-NVL72_GB200-186GB_aarch64x72_TRT/deepseek-r1/point_1024/slurm_env.yaml \
  -f NVIDIA/src/sflow/templates/trtllm_disagg_endpoints.yaml \
  --set WORK_DIR=$PWD \
  --set ENDPOINT_CONTAINER_IMAGE=<endpoint client image (Section 2.2)> \
  --set LCB_CONTAINER_IMAGE=<.../lcb-service.sqsh> \
  --set SCRATCH_DIR=<host dir with models + datasets> \
  --set SLURM_ACCOUNT=<your_slurm_account> \
  --tui
```

For **gpt-oss-120b** Perf+Accuracy, swap in `trtllm_disagg_endpoints_gptoss_e2e.yaml` (the
separate gpt-oss template — **not** the deepseek-r1 `trtllm_disagg_endpoints.yaml`), point the
`-f` config/slurm paths at the target `gpt-oss-120b/point_<C>/`, and add
`--set HF_TOKEN=…` (gpqa is gated) alongside
`--set LCB_CONTAINER_IMAGE=…`. Use a client image built from the latest `release/v0.5` (§2.2).
Per-point scores (weighted, aime25, gpqa, livecodebench) are in each point's pareto
`points/point_<C>.yaml` `accuracy:` block.

### Available points & modes

The authoritative list of `(system, model)` points and their per-point **validation
status** lives in the parent [`NVIDIA/README.md`](../../README.md) — sections
**Systems & models** and **Validation status**. This runbook only documents how to
launch a chosen point.

Use `trtllm_disagg_endpoints_perf_only.yaml` for a performance-only launch. For
perf+accuracy, deepseek-r1 points with `client.yaml type: submission` use
`trtllm_disagg_endpoints.yaml` (the `deepseek_r1` scorer), while gpt-oss-120b points
with `client.yaml type: online` and accuracy tasks use the separate
`trtllm_disagg_endpoints_gptoss_e2e.yaml` with package-native scorers.

**High-concurrency variants — the `_segment` templates.** `trtllm_disagg_endpoints_segment.yaml`
(perf+accuracy) and `trtllm_disagg_endpoints_segment_perf_only.yaml` (perf-only) are
explicit-placement versions of the two deepseek-r1 templates above: instead of relying on task
declaration order, every task is pinned with `resources.nodes.{indices,exclude,count}`. This
(a) keeps each multi-node gen server on a single NVLink-block slice, and (b) lands the benchmark
client (and, for `_segment.yaml`, the LCB sidecar) on a **standalone node**, off the GPU servers.
Use them when:
- you want the **client on its own node** (no CPU contention with a gen worker), and/or
- you are at **c16384 or higher** — they have only been **tested at c16k and up**, NOT validated
  below it; sub-c16k points should keep the order-based templates above.

They MUST be launched **with `--segment=<gen-server node-count>`** (DEP16→4, DEP8→2) **and an
overprovisioned `--nodes`** — a multiple of `--segment` that also covers the client/control reserve
(e.g. `--nodes=20` for the 18-GPU-node c16384 / c28080 points: 18 server + 2 control). See the
`_segment` template files' inline comments for the full per-task placement and the exact `#SBATCH`
flags they expect.

---

## Section 3.2: Quickstart — Asynchronous Sbatch Launch

Submissions use the full NVL72 rack — **18 nodes × 4 GPUs = 72 GPUs** (`--nodes=18`).
Perf-only (any point):

```bash
sflow batch \
  -f NVIDIA/src/configs/<SYSTEM>/<MODEL>/point_<C>/<MODEL>_config.yaml \
  -f NVIDIA/src/configs/<SYSTEM>/<MODEL>/point_<C>/slurm_env.yaml \
  -f NVIDIA/src/sflow/templates/trtllm_disagg_endpoints_perf_only.yaml \
  --set WORK_DIR=$PWD \
  --set ENDPOINT_CONTAINER_IMAGE=<endpoint client image (Section 2.2)> \
  --set SCRATCH_DIR=<host dir with models + datasets> \
  --nodes=18 \
  --time=04:00:00 \
  --partition=<your_slurm_partition> \
  --account=<your_slurm_account> \
  -o build/sbatch_scripts/run.sh \
  --submit
```

For **perf + accuracy** (GB200 deepseek-r1 `point_1024`): swap in
`trtllm_disagg_endpoints.yaml`, add `--set LCB_CONTAINER_IMAGE=…`, and use `--time=04:30:00`.

---

## Section 3.3: How a run executes

**Perf-only** — `trtllm_disagg_endpoints_perf_only.yaml` (workflow `trtllm_disagg_perf_only`):

1. **`prefill_server`** / **`decode_server`** — the disaggregated TRT-LLM ctx/gen workers
   (`--extra_llm_api_options` = the point's `server-ctx.yaml` / `server-gen.yaml`;
   env from `server-env.yaml`).
2. **`frontend_server`** — `NUM_FRONTEND_SERVERS` disaggregated frontends; each assembles
   its `server_config` from the ctx/gen URLs (`generate_master_yaml.py`).
3. **`endpoint_benchmark`** — renders the resolved endpoint YAML from `ENDPOINT_CONFIG`
   (`client.yaml`) + the live frontend URLs (`generate_endpoint_yaml.py`), then runs
   `inference-endpoint benchmark from-config`. The `online` client → performance phase only.

**Perf + accuracy** — `trtllm_disagg_endpoints.yaml` (workflow `trtllm_disagg`),
for GB200 deepseek-r1 `point_1024`, adds:

- **`lcb_service`** — the LiveCodeBench WebSocket sandbox on `localhost:13835` (the `lcb_sqsh`
  operator), co-located with the client on node 0.
- `endpoint_benchmark` instead runs `--mode both` and depends on `lcb_service`: because
  `client.yaml` is `type: submission`, it runs the **performance phase** (concurrency=1024)
  then the **accuracy phase** (full MLPerf set, at the point's online concurrency — **not**
  MAX_THROUGHPUT; see §2.2 / §2.2.1 — scored). The
  `deepseek_r1` scorer grades the 4 text subsets in-run and LiveCodeBench via `lcb_service`.

If the LCB subset comes back `unscored` (e.g. the service was unreachable), re-run the
accuracy phase with `lcb_service` co-located — it must share the client's network namespace
so the `deepseek_r1` scorer reaches it on `localhost:13835`.

---

## Section 3.4: Troubleshooting

**`pyxis: failed to import docker image` → `mktemp: failed to create directory '<TMPDIR>/enroot.XXXXXXXXXX'`.**
enroot derives its import scratch from `${TMPDIR:-/tmp}`, and `sbatch` propagates the
submitting shell's env to compute nodes. If `TMPDIR` points at a login-node-only path,
every `docker://` import fails. Submit with a cluster-wide-valid `TMPDIR` — `TMPDIR=/tmp
sflow batch …` — or `unset TMPDIR`. (Local `.sqsh` images need no import.)

**`bash: applet not found` or `/bin/sh: No such file or directory` (lcb_service).**
An older lcb image copied busybox directly as `/bin/bash`, which fails because busybox-musl
omits the bash applet. Use the `release_v6` image (Section 2.3) — it ships a proper
`/bin/bash` wrapper over `/bin/sh`.

**Job-name warning** `Please set a name …`: cosmetic; pass `-J <account>-<subproject>.<details>`.

---

## Deep Dive

### nv-sflow config format

Each run combines several YAML files, each configuring a different component:

| Category | Files | Description |
| --- | --- | --- |
| **Orchestrator configs** | `<model>_config.yaml`, `slurm_env.yaml` | Topology + variable definitions (server counts/ports, server-config paths, the `ENDPOINT_CONFIG` client path) and SLURM/operator/backend definitions (container images incl. `LCB_CONTAINER_IMAGE`, nodes, partition, account, time). |
| **Endpoint client config** | `client.yaml` | The benchmarking client. deepseek-r1 = `type: submission` (`--mode both` runs both phases in one job). gpt-oss-120b accuracy = `type: online` with a perf dataset + aime25/gpqa/livecodebench accuracy datasets (package-native scorers). |
| **Backend server configs** | `server-ctx.yaml`, `server-gen.yaml`, `server-env.yaml` | Per-component TRT-LLM server config (ctx/gen) + shared env vars. |
| **Recipe template** | `trtllm_disagg_endpoints_perf_only.yaml` (perf) / `trtllm_disagg_endpoints.yaml` (deepseek-r1 perf+acc) / `trtllm_disagg_endpoints_gptoss_e2e.yaml` (gpt-oss perf+acc) | The workflow: launch disagg servers + frontends, then the `endpoint_benchmark` client. The perf+acc templates additionally start `lcb_service`; deepseek-r1 runs `--mode both`. |

### How the configs work together

`sflow run -f <model>_config.yaml -f slurm_env.yaml -f <template>.yaml --set …` aggregates
the experiment variables, the SLURM/operator/backend definitions, and the recipe into one
run definition. The `<model>_config.yaml` resolves `${{ variables.* }}` references — its
`TRTLLM_YAML_*` / `ENDPOINT_CONFIG*` / `ENDPOINT_ENV_YAML` point at the sibling files in
the same `point_<C>/` directory (under `/work/NVIDIA/src/configs/…`), so a point is
self-contained and reproducible.

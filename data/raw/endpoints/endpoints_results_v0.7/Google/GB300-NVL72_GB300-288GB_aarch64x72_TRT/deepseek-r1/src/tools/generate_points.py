"""Regenerate pareto/<sys>/<model>/points/point_<C>.yaml from results + src/configs.

Per D10 this emits the repo's own canonical schema (NOT the official checker's).

Design (refines spec 6.1): gpt-oss run topology (gen_type, worker counts) is not in the
moved server configs — it only lives in the current points. So we RECOMPUTE the
results-derived fields (metrics, region) from the measured results_summary.json, normalize
runtime_settings.load_pattern -> "concurrency", nest the loadgen seeds under
runtime_settings.runtime and declare a no-op warmup block (§8.1/§6.3.3 official-checker
schema), and otherwise PRESERVE the
identity/provenance blocks (parallelism, server_caps, run_id, source, predicted,
dataset, result_status) carried in the existing point. runtime_settings values are
taken from src/configs/client.yaml when present, else inherited from the existing point
(GB200 dsr1 + GB300 gpt-oss point_22528 have empty config placeholders for now).
Metrics come from the measured results_summary.json only (no fabrication). Idempotent.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # NVIDIA/src on path
from tools.regions import compute_regions, assign_region            # noqa: E402
from tools.endpoints_metrics import metrics_from_summary            # noqa: E402

REPO = Path(__file__).resolve().parents[3]
PARETO = REPO / "NVIDIA" / "pareto"
CONFIGS = REPO / "NVIDIA" / "src" / "configs"
TOTAL_GPUS = 72

# Accuracy gates for the per-point accuracy.status (pass | fail | unverified).
# DeepSeek-R1 uses exact_match percentage. Target = 99% of the MLCommons reference
# eval: 81.3582 * 0.99 = 80.544618.
DEEPSEEK_R1_REFERENCE_EXACT_MATCH = 81.3582
DEEPSEEK_R1_ACCURACY_TARGET = DEEPSEEK_R1_REFERENCE_EXACT_MATCH * 0.99
# gpt-oss-120b uses a weighted accuracy over aime25/gpqa/livecodebench (not a single
# exact_match). Target = 0.823 (= 82.30% = 83.13 reference × 0.99). Weights = unique
# problem counts per dataset.
GPTOSS_ACCURACY_TARGET = 0.823
GPTOSS_DATASET_N = {"aime25": 30, "gpqa": 198, "livecodebench": 1055}
# max_supported_concurrency (M) is PER (system, model) and is DERIVED, not declared:
# M = the max concurrency among the SUBMITTED pareto points for that (system, model)
# (computed in write_points() from the result dirs). Self-maintaining — add or drop a
# point and M follows. region = f(M, concurrency). The systems/<id>.json
# max_supported_concurrency MUST equal this derived value for the §9.1 checker to agree.

_METRIC_KEYS = (
    "tps_per_gpu", "tps_per_user_sys", "tps_per_user_tpot", "system_tps_derived",
    "osl_mean", "ttft_p50_ms", "ttft_p95_ms", "ttft_p99_ms", "tpot_p50_ms", "tpot_p95_ms",
    "throughput_req_per_s", "output_tps", "duration_s", "n_samples_completed",
)
_RUNTIME_KEYS = (
    "min_duration_ms", "max_duration_ms", "n_samples_to_issue", "min_sample_count",
    "scheduler_random_seed", "dataloader_random_seed",
)


def _load_yaml(p: Path):
    import yaml
    return yaml.safe_load(p.read_text()) if p.exists() else {}


def _accuracy_status(score, target: float) -> str:
    return "pass" if (score is not None and score >= target) else "fail"


def deepseek_r1_accuracy_status(exact_match) -> str:
    return _accuracy_status(exact_match, DEEPSEEK_R1_ACCURACY_TARGET)


def _config_vars(cfgdir: Path) -> dict:
    """Topology variables from the per-point launch config (dsr1_config.yaml / gptoss_config.yaml):
    {NUM_GEN_SERVERS, NUM_CTX_SERVERS, GPUS_PER_GEN_RANK, GPUS_PER_CTX_RANK, NUM_FRONTEND_SERVERS, ...}."""
    for name in ("dsr1_config.yaml", "gptoss_config.yaml"):
        cfg = _load_yaml(cfgdir / name)
        if cfg:
            return {k: (v or {}).get("value") for k, v in (cfg.get("variables") or {}).items()}
    return {}


def _gen_type_from_config(cfgdir: Path, model: str):
    """gen_type from server-gen.yaml: dep<n> when attention-DP is on, else tep<n>, n = expert
    parallel size. deepseek-r1 always tags the MTP step (-mtp<layers>, 0 when no speculative
    config); gpt-oss carries no MTP tag. None if the gen config has no expert-parallel size."""
    g = _load_yaml(cfgdir / "server-gen.yaml") or {}
    ep = g.get("moe_expert_parallel_size")
    if ep is None:
        return None
    gt = ("dep" if g.get("enable_attention_dp") else "tep") + str(ep)
    if model == "deepseek-r1":
        spec = g.get("speculative_config") or {}
        layers = spec.get("num_nextn_predict_layers", 0) if spec.get("decoding_type") == "MTP" else 0
        gt += f"-mtp{layers}"
    return gt


def _parallelism_from_configs(cfgdir: Path, model: str, existing: dict):
    """Build the `parallelism` block from src/configs — topology from the launch config and
    gen_type from server-gen.yaml — so it's sourced from the configs, not duplicated/inherited.
    `tp` and `sweep_family` aren't in the configs, so they're carried (in place) from the
    existing point. Returns None if the configs are absent (caller keeps the inherited block)."""
    v = _config_vars(cfgdir)
    gt = _gen_type_from_config(cfgdir, model)
    if not v or gt is None:
        return None
    ng, nc = v.get("NUM_GEN_SERVERS"), v.get("NUM_CTX_SERVERS")
    gpg, gpc = v.get("GPUS_PER_GEN_RANK"), v.get("GPUS_PER_CTX_RANK")
    total = v.get("TOTAL_GPUS")
    if not isinstance(total, int):              # TOTAL_GPUS is a ${{ ... }} expression in the yaml
        total = ng * gpg + nc * gpc if None not in (ng, gpg, nc, gpc) else None
    ex = existing.get("parallelism") or {}
    par = {"tp": ex.get("tp"), "gen_type": gt}
    if "sweep_family" in ex:                     # dsr1 carries this metadata; gpt-oss doesn't
        par["sweep_family"] = ex["sweep_family"]
    par.update({"num_gen_workers": ng, "num_ctx_workers": nc, "num_frontends": v.get("NUM_FRONTEND_SERVERS"),
                "gpus_per_gen": gpg, "gpus_per_ctx": gpc, "total_gpus": total})
    return par


def build_point(sys_id: str, model: str, pdir: Path, points_dir: Path, M: int) -> tuple[int, dict]:
    c = int(pdir.name.split("_")[1])
    existing = _load_yaml(points_dir / f"point_{c}.yaml") or {}   # identity skeleton (present today)
    cfgdir = CONFIGS / sys_id / model / pdir.name
    client = _load_yaml(cfgdir / "client.yaml") or {}
    region = assign_region(c, compute_regions(M))
    m = metrics_from_summary(pdir / "results_summary.json", TOTAL_GPUS, c)
    rt = (client.get("settings") or {}).get("runtime") or {}

    point = dict(existing)               # preserve key order + identity/provenance blocks
    point["concurrency"] = c
    point["region"] = region
    point["is_pareto_optimal"] = True

    # parallelism (gen_type + topology) is sourced from src/configs (launch config + server-gen),
    # not inherited — so a point whose configs exist always gets it (e.g. GB200 c4, whose skeleton
    # had none). Falls back to the inherited block when the configs are absent.
    par = _parallelism_from_configs(cfgdir, model, existing)
    if par is not None:
        point["parallelism"] = par

    rs = dict(point.get("runtime_settings") or {})
    rs["load_pattern"] = "concurrency"   # normalize (was ConcurrencyScheduler)
    rs["target_concurrency"] = c
    if client.get("model_params"):
        rs["stream_all_chunks"] = (client["model_params"].get("streaming") == "on")
    for k in _RUNTIME_KEYS:
        if k in rt:
            rs[k] = rt[k]
    # §8.1 (official checker): loadgen seeds must be NESTED under runtime_settings.runtime
    # (both ==42), not flat. Prefer the flat value (from client.yaml / inherited), then an
    # already-nested value, else the spec default 42. Keeps the generator idempotent.
    prev_runtime = rs.get("runtime") or {}
    rs["runtime"] = {
        "scheduler_random_seed": rs.pop("scheduler_random_seed",
                                        prev_runtime.get("scheduler_random_seed", 42)),
        "dataloader_random_seed": rs.pop("dataloader_random_seed",
                                         prev_runtime.get("dataloader_random_seed", 42)),
    }
    point["runtime_settings"] = rs

    # §6.3.3 (official checker): every point must declare a warmup block. The silicon runs had
    # warmup disabled (client.yaml warmup.enabled:false), so this is the canonical no-op warmup.
    # data_source is the literal "n/a" (NOT the dataset dict — that produced a YAML &anchor/alias);
    # concurrency is fixed at 1 and initialization_steps is empty.
    point["warmup"] = {
        "duration_s": 0,
        "requests_issued": 0,
        "requests_completed": 0,
        "data_source": "n/a",
        "concurrency": 1,
        "initialization_steps": [],
    }

    # round derived floats to 6 dp for clean, stable point files (ints/None untouched)
    point["metrics"] = {
        k: (round(m[k], 6) if isinstance(m[k], float) else m[k]) for k in _METRIC_KEYS
    }

    # accuracy block — from results/<point>/accuracy/results.json when present;
    # status = pass/fail vs model target, else unverified.
    import json
    acc_path = pdir / "accuracy" / "results.json"
    if acc_path.exists():
        a = json.loads(acc_path.read_text())
        if "accuracy_scores" in a:
            # gpt-oss-120b schema: per-dataset {score}; status from the weighted accuracy.
            scores = a["accuracy_scores"]
            num = den = 0.0
            per = {}
            for name, n in GPTOSS_DATASET_N.items():
                key = next((k for k in scores if k.split("::")[0] == name), None)
                if key is not None and isinstance(scores[key].get("score"), (int, float)):
                    s = float(scores[key]["score"])
                    per[name] = round(s, 4)
                    num += s * n
                    den += n
            weighted = num / den if den else None
            point["accuracy"] = {
                "weighted": round(weighted, 4) if weighted is not None else None,
                "aime25": per.get("aime25"),
                "gpqa": per.get("gpqa"),
                "livecodebench": per.get("livecodebench"),
                "status": _accuracy_status(weighted, GPTOSS_ACCURACY_TARGET),
            }
        else:
            # deepseek-r1 schema: single exact_match + per_dataset.livecodebench.
            em = a.get("exact_match")
            lcb = ((a.get("per_dataset") or {}).get("livecodebench") or {}).get("exact_match")
            point["accuracy"] = {
                "exact_match": round(em, 4) if isinstance(em, float) else em,
                "livecodebench": round(lcb, 4) if isinstance(lcb, float) else lcb,
                "status": deepseek_r1_accuracy_status(em),
            }
    else:
        point["accuracy"] = {"exact_match": None, "livecodebench": None, "status": "unverified"}

    # Provenance: the point's `source:` block (if any) is carried verbatim from the
    # committed point via `point = dict(existing)` above. source.yaml has been retired —
    # generate_points no longer reads it (it only ever re-derived values already present
    # here, all redacted/duplicated). No new dependency on source.yaml.
    return c, point


def write_points(check: bool = False) -> list[str]:
    import yaml
    changed: list[str] = []
    for pts_dir in sorted(PARETO.glob("*/*/points")):
        sys_id, model = pts_dir.parts[-3], pts_dir.parts[-2]
        res = pts_dir.parent / "results"
        point_dirs = sorted(p for p in res.glob("point_*") if p.is_dir())
        if not point_dirs:
            continue
        # M = max_supported_concurrency = max concurrency among the SUBMITTED pareto
        # points for this (system, model). Derived here so it always tracks the points.
        M = max(int(p.name.split("_")[1]) for p in point_dirs)
        for pdir in point_dirs:
            c, point = build_point(sys_id, model, pdir, pts_dir, M)
            txt = yaml.safe_dump(point, sort_keys=False, default_flow_style=False)
            tgt = pts_dir / f"point_{c}.yaml"
            if not tgt.exists() or tgt.read_text() != txt:
                changed.append(str(tgt.relative_to(REPO)))
                if not check:
                    tgt.write_text(txt)
    return changed


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="report stale points without writing (exit 1 if any)")
    a = ap.parse_args()
    changed = write_points(check=a.check)
    if a.check and changed:
        print("STALE points (run generate_points.py without --check):")
        for c in changed:
            print(" ", c)
        sys.exit(1)
    print(f"{'would update' if a.check else 'updated'} {len(changed)} point(s)")


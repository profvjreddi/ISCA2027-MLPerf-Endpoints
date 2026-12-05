"""Compare the declared serving settings at the two ends of each published load curve."""
import json
from pathlib import Path
import re

import yaml


HERE = Path(__file__).resolve().parent
RAW = HERE.parents[2] / "data/raw/endpoints/endpoints_results_v1.0"
DRAFT_KEYS = ("max_draft_len", "num_speculative_tokens", "num_nextn_predict_layers")


def results(unit):
    return json.loads((HERE.parent / unit / "results.json").read_text())["results"]


def draft_length(point):
    spec = point.get("speculative_decoding") or {}
    for section in (spec, spec.get("params", {}), spec.get("configuration", {}),
                    spec.get("vllm_speculative_config", {})):
        for key in DRAFT_KEYS:
            if isinstance(section.get(key), int):
                return section[key]
    return None


def prefill_host_bytes(package, concurrency):
    # Prefer the deployed GKE recipe over the bundled upstream configurations.
    configs = list(package.glob(f"src/*/*nodes/point_{concurrency}/*.yaml"))
    if not configs:
        configs = list(package.glob(f"src/*/configs/*/point_{concurrency}.yaml"))
    if len(configs) != 1:
        raise ValueError(f"Expected one worker recipe for {package.name} at {concurrency}")
    for item in yaml.safe_load(configs[0].read_text())["artifacts"]:
        if "PREFILL_CONFIG" in item["name"]:
            config = yaml.safe_load(item["content"])
            return config["kv_cache_config"]["host_cache_size"]
    raise ValueError(f"Missing prefill configuration in {configs[0]}")


# findings-curves reconciles per-point descriptions, README tables, and launch recipes.
partitions = results("findings-curves")["e2_partition_lo_hi_table"]["value"]
systems = {row["package"]: row for row in results("endpoints")["table2_rows"]["value"]}
pools, drafts, host = {}, {}, {}
for release, rows in partitions.items():
    for row in rows:
        curve = row["curve"]
        ends = {}
        for end, field in (("low", "partition_lo"), ("high", "partition_hi")):
            match = re.match(r"prefill (\d+)[x×](?:DEP)?(\d+).*? \| decode (\d+)[x×](?:DEP)?(\d+)",
                             row[field] or "")
            if match:
                ctx_workers, ctx_width, gen_workers, gen_width = map(int, match.groups())
                ends[end] = dict(prefill=ctx_workers * ctx_width, decode=gen_workers * gen_width,
                                 decode_workers=gen_workers, decode_width=gen_width)
        if len(ends) == 2:
            pools[curve] = ends
        if release != "v1.0":
            continue

        _, cohort, submitter, package_name = curve.split("|")
        package = RAW / cohort / submitter / package_name
        points = sorted((yaml.safe_load(f.read_text()) for f in package.glob("results/*/*/*/point.yaml")),
                        key=lambda p: p["concurrency"])
        system = systems[package_name]
        assert len(points) == system["points"]
        if curve in pools:
            for end, point in (("low", points[0]), ("high", points[-1])):
                ends[end].update(concurrency=point["concurrency"], provisioned=system["accelerators"])
        lengths = [draft_length(point) for point in points]
        if None not in lengths:
            drafts[curve] = [lengths[0], lengths[-1]]
        if system["model"] == "kimi-k3":
            high = points[-1]["concurrency"]
            if prefill_host_bytes(package, high) > 0:
                host[curve] = high

report = {
    "e2_pool_endpoints": {"value": pools, "kind": "declared"},
    "e2_shorter_draft_at_highest_load": {"value": sum(hi < lo for lo, hi in drafts.values()),
                                         "N": len(drafts), "endpoints": drafts, "kind": "count"},
    "e2_kimi_highest_load_range": {"value": [min(host.values()), max(host.values())],
                                   "curves_with_host_cache_at_highest_load": host, "kind": "declared"},
}
(HERE / "results.json").write_text(json.dumps({"results": report}, indent=1) + "\n")

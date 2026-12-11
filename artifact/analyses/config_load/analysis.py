#!/usr/bin/env python3
"""Sec. V draft, team config: how the declared deployment changes from load point to load point.

Reads only data/raw/endpoints/endpoints_results_v1.0/<cohort>/... (three cohorts) and writes results.json next to
this script. Every per-point setting is read from a file the submitter published for that point:

  per-point record   result folder files: system_desc.json (disaggregated, config_summary, parallel fields),
                     point.yaml (drafter length, nodes_used), server_configs/* and serving_config.json where present.
  launch recipe      the package's src/ recipe for that concurrency (point_<C>.yaml or point_<C>/...), which fixes the
                     worker counts, accelerators per worker, tensor/expert parallel sizes, attention data parallelism
                     and batch limits that the per-point record summarizes or omits.

For every point the script derives one normalized deployment:
  mode          disaggregated (separate prefill and decode workers) or aggregated
  groups        [(role, workers, accelerators per worker)]
  attn_shard    accelerators that split one request's attention on the decode side (aggregated: the serving side);
                TRT-LLM: 1 if enable_attention_dp else tensor_parallel_size; vLLM: tensor-parallel-size
  dec_instances decode-side accelerators / attn_shard (independent attention batches)
  engaged       accelerators in the declared groups
  drafter       draft tokens per step (point.yaml, authoritative as in artifact/analyses/findings-curves)
  dec_batch     maximum sequences per decode-side engine (max_batch_size / max-num-seqs), where the recipe states it

Nothing here is measured except the throughput and E2E interactivity read from result_summary.json; all settings are
declared by submitters. Run: <venv>/bin/python -I analysis.py
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
V10 = os.path.join(ROOT, "data", "raw", "endpoints", "endpoints_results_v1.0")
COHORTS = ["2026-11-C0", "2026-11-C1", "2026-12-C0"]   # publication order
READ = []                                              # every file read, for the manifest


def rd(path):
    READ.append(os.path.relpath(path, ROOT))
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def jl(path):
    return json.loads(rd(path))


def yl(path):
    return yaml.safe_load(rd(path))


# ------------------------------------------------------------------ enumerate curves and points
curves = []
for coh in COHORTS:
    for sub in sorted(os.listdir(os.path.join(V10, coh))):
        sdir = os.path.join(V10, coh, sub)
        if not os.path.isdir(sdir):
            continue
        for pkg in sorted(os.listdir(sdir)):
            for mdir in sorted(glob.glob(os.path.join(sdir, pkg, "results", "*", "*"))):
                pts = [p for p in glob.glob(os.path.join(mdir, "r*")) if re.fullmatch(r"r\d+", os.path.basename(p))
                       and os.path.exists(os.path.join(p, "result_summary.json"))]
                if not pts:
                    continue
                curves.append({"cohort": coh, "submitter": sub, "package": pkg, "pkgdir": os.path.join(sdir, pkg),
                               "system_dir": os.path.basename(os.path.dirname(mdir)), "model": os.path.basename(mdir),
                               "pts": sorted(pts, key=lambda p: int(os.path.basename(p)[1:]))})

# submitter anonymization: most curves, then earliest cohort, then name
by_sub = {}
for c in curves:
    s = by_sub.setdefault(c["submitter"], {"n": 0, "first": COHORTS.index(c["cohort"])})
    s["n"] += 1
    s["first"] = min(s["first"], COHORTS.index(c["cohort"]))
order = sorted(by_sub, key=lambda s: (-by_sub[s]["n"], by_sub[s]["first"], s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
ANON_COUNTS = {ANON[s]: by_sub[s]["n"] for s in order}
_EPA = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"]["submitter_anonymization"]["value"]
assert {k: v for k, v in _EPA.items() if k in ANON} == ANON, "submitter labels differ from the endpoints unit"
# the eight-accelerator server curve whose launch records are reconstructed from server logs (servers_from_logs.json)
LOG_RECORD_SUB = "Sub-F"


def platform_class(sd):
    nts = sd.get("node_types") or []
    acc = [a for n in nts for a in (n.get("accelerator_info") or [])]
    if not acc:
        return "CPU server"
    mem = acc[0]["accelerator_memory_type"].replace("HBM3E", "HBM3e")
    per = int(acc[0]["accelerators_per_node"])
    return f"{mem} eight-accelerator server" if per == 8 else f"{mem} tray platform"


MODEL_NAMES = {"kimi-k3": "Kimi K3", "deepseek-v4_1-flash": "DeepSeek-V4.1-Flash", "qwen3_6-35b-a3b": "Qwen3.6-35B-A3B",
               "gpt-oss-120b": "GPT-OSS-120B", "deepseek-r1": "DeepSeek-R1"}

# ------------------------------------------------------------------ recipe helpers
FLAG = r"--{0}[ =]['\"]?(\d+)"


def flag(text, name):
    v = re.findall(FLAG.format(re.escape(name)), text)
    return [int(x) for x in v]


def spec_tokens(text):
    return [int(x) for x in re.findall(r'"num_speculative_tokens"\s*:\s*(\d+)', text)]


def var(d, name):
    v = (d.get("variables") or {}).get(name)
    return v.get("value") if isinstance(v, dict) else v


def artifacts(d):
    out = {}
    for a in d.get("artifacts") or []:
        if isinstance(a, dict) and "name" in a and isinstance(a.get("content"), str):
            out[a["name"]] = a["content"]
    if isinstance(d.get("artifacts"), dict):
        for k, a in d["artifacts"].items():
            if isinstance(a, dict) and isinstance(a.get("content"), str):
                out[k] = a["content"]
    return out


def trt_worker(cfg):
    tp = int(cfg["tensor_parallel_size"])
    cp = int(cfg.get("context_parallel_size") or 1)
    adp = bool(cfg.get("enable_attention_dp"))
    # accelerators that split one request's attention: tensor-parallel heads (unless attention is data parallel)
    # times context-parallel sequence shards
    return {"tp": tp, "cp": cp, "cp_type": (cfg.get("cp_config") or {}).get("cp_type"), "ep": cfg.get("moe_expert_parallel_size"),
            "attn_dp": adp, "attn_shard": (1 if adp else tp) * cp, "width": tp * cp,
            "max_batch": cfg.get("max_batch_size"),
            "draft": (cfg.get("speculative_config") or {}).get("max_draft_len")}


def recipe_point_files(pkgdir, C):
    """All src files that belong to concurrency C: point_<C>.yaml, point_<C>/*, *point<C>.yaml."""
    out = []
    for f in glob.glob(os.path.join(pkgdir, "src", "**", "*"), recursive=True):
        if not os.path.isfile(f):
            continue
        rel = os.path.relpath(f, pkgdir)
        if re.search(rf"(^|/)point_{C}(\.yaml$|/)", rel) or re.search(rf"point{C}\.yaml$", rel):
            out.append(f)
    return sorted(out)


# ------------------------------------------------------------------ per-curve parsers -> list of groups
def parse_trt_dynamo(files, C, sysid):
    """Sub-A / Sub-E / Sub-C Kimi K3 recipes: variables NUM_CTX, CTX_GPUS, NUM_GEN, GEN_GPUS; PREFILL/DECODE_CONFIG."""
    plat = sysid.split("_aarch")[0]   # e.g. GB300-NVL72_GB300-288GB; packages may carry recipes for two platforms
    ys = [f for f in files if re.search(rf"/configs/{re.escape(plat)}[^/]*/point_{C}\.yaml$", f)]
    assert len(ys) == 1, (files, C, plat)
    d = yl(ys[0])
    # GKE port copies (Sub-C) must declare the same worker counts and sizes
    for gk in [f for f in files if re.search(rf"/\d+nodes/point_{C}/[^/]*point{C}\.yaml$", f)]:
        g = yl(gk)
        assert all(str(var(g, k)) == str(var(d, k)) for k in ("NUM_CTX", "CTX_GPUS", "NUM_GEN", "GEN_GPUS")), (gk, C)
    art = artifacts(d)
    pre, dec = trt_worker(yaml.safe_load(art["PREFILL_CONFIG"])), trt_worker(yaml.safe_load(art["DECODE_CONFIG"]))
    nc, cg, ng, gg = (int(var(d, k)) for k in ("NUM_CTX", "CTX_GPUS", "NUM_GEN", "GEN_GPUS"))
    assert pre["width"] == cg and dec["width"] == gg, (C, pre, dec, cg, gg)
    return "disaggregated", [dict(role="prefill", workers=nc, acc=cg, **pre), dict(role="decode", workers=ng, acc=gg, **dec)], \
        os.path.relpath(ys[0], ROOT)


def parse_trt_gke(files, C):
    """Sub-C DeepSeek-R1 and GPT-OSS-120B (single turn, 72 accelerators). Primary: the upstream recipe copied into
    configs/<system>/point_<C>/ (variables in *_config.yaml, worker configs server-ctx.yaml / server-gen.yaml).
    Cross-check: the GKE port recipe 18nodes/point_<C>/*point<C>.yaml must give the same worker counts and sizes."""
    up = [f for f in files if "/configs/" in f]
    var_f = [f for f in up if re.search(r"_config\.yaml$", f)]
    ctx_f = [f for f in up if f.endswith("server-ctx.yaml")]
    gen_f = [f for f in up if f.endswith("server-gen.yaml")]
    assert len(var_f) == len(ctx_f) == len(gen_f) == 1, (C, up)
    d = yl(var_f[0])
    nc, cg, ng, gg = (int(var(d, k)) for k in ("NUM_CTX_SERVERS", "GPUS_PER_CTX_RANK", "NUM_GEN_SERVERS", "GPUS_PER_GEN_RANK"))
    pre, dec = trt_worker(yl(ctx_f[0])), trt_worker(yl(gen_f[0]))
    gke = [f for f in files if re.search(rf"point{C}\.yaml$", f)]
    assert len(gke) == 1, (C, files)
    g = yl(gke[0])
    assert tuple(int(var(g, k)) for k in ("NUM_CTX_SERVERS", "GPUS_PER_CTX_RANK", "NUM_GEN_SERVERS", "GPUS_PER_GEN_RANK")) == (nc, cg, ng, gg), C
    assert pre["width"] == cg and dec["width"] == gg, (C, pre, dec, cg, gg)
    return "disaggregated", [dict(role="prefill", workers=nc, acc=cg, **pre), dict(role="decode", workers=ng, acc=gg, **dec)], \
        os.path.relpath(var_f[0], ROOT)


def vllm_worker(args):
    tp = flag(args, "tensor-parallel-size")
    dp = flag(args, "data-parallel-size") or [1]
    ms = flag(args, "max-num-seqs")
    return tp[-1], dp[-1], (ms[-1] if ms else None), ("--enable-expert-parallel" in args)


def parse_vllm_disagg_or_agg(files, C):
    """Sub-A December DeepSeek-V4.1-Flash recipe on 24 HBM4 accelerators: disagg_config.yaml or agg_config.yaml."""
    dis = [f for f in files if f.endswith("disagg_config.yaml")]
    agg = [f for f in files if f.endswith("agg_config.yaml") and not f.endswith("disagg_config.yaml")]
    if dis:
        d = yl(dis[0])
        groups = []
        for role, key in (("prefill", "PREFILL"), ("decode", "DECODE")):
            tp, dp, ms, ep = vllm_worker(var(d, f"{key}_VLLM_ARGS"))
            w, g = int(var(d, f"{key}_WORKERS")), int(var(d, f"{key}_GPUS_PER_WORKER"))
            # vLLM DEP layout: tensor-parallel-size 1 with expert parallelism across the worker's g ranks (data-parallel attention)
            groups.append(dict(role=role, workers=w, acc=g, tp=tp, ep=g if ep else 1, attn_dp=(tp == 1 and g > 1), cp=1,
                               attn_shard=tp, max_batch=ms, draft=(spec_tokens(var(d, f"{key}_VLLM_ARGS")) or [None])[-1]))
        return "disaggregated", groups, os.path.relpath(dis[0], ROOT)
    d = yl(agg[0])
    text = rd(agg[0])
    keys = {k: var(d, k) for k in (d.get("variables") or {})}
    args = " ".join(str(v) for v in keys.values() if isinstance(v, str))
    tp, dp, ms, ep = vllm_worker(args)
    # one DEP engine per 4-accelerator node: SLURM_NODES engines of data-parallel-size x tensor-parallel-size ranks;
    # the recipe launches SLURM_NODES x GPUS_PER_NODE single-accelerator ranks
    w, g = [int(keys["SLURM_NODES"])], [dp * tp]
    assert g[0] == 4 and "count: ${{ variables.SLURM_NODES * variables.GPUS_PER_NODE }}" in rd(agg[0].replace("agg_config.yaml", "vllm_agg_perf_acc.yaml")), C
    return "aggregated", [dict(role="aggregated", workers=w[0], acc=g[0], tp=tp, ep=g[0] if ep else 1, attn_dp=(tp == 1 and g[0] > 1),
                               attn_shard=tp, max_batch=ms, draft=(spec_tokens(text) or [None])[-1])], os.path.relpath(agg[0], ROOT)


def parse_vllm_4acc(files, C, sd, sysid):
    """Single-tray aggregated recipes (DeepSeek-V4.1-Flash): one DEP4 engine. Packages may hold recipes for two
    platforms; only the recipe under configs/<this platform>*/point_<C>/ is read, and a GKE port copy (Sub-C) must agree."""
    plat = sysid.split("_aarch")[0]
    cand = [f for f in files if re.search(rf"/configs/{re.escape(plat)}[^/]*/point_{C}/dsv4\.1_flash_config\.yaml$", f)]
    assert len(cand) == 1, (C, plat, files)
    text = rd(cand[0])
    for gk in [f for f in files if re.search(rf"gke_vllm_point{C}\.yaml$", f)]:
        assert vllm_worker(rd(gk)) == vllm_worker(text), (gk, vllm_worker(rd(gk)), vllm_worker(text))
    tp, dp, ms, ep = vllm_worker(text)
    assert tp == int(sd["tensor_parallel"]), (C, tp, sd["tensor_parallel"])
    accs = int(sd["expert_parallel"] or 1) * tp if ep else int(sd["data_parallel"] or 1) * tp
    return "aggregated", [dict(role="aggregated", workers=1, acc=accs, tp=tp, ep=accs if ep else 1, attn_dp=(tp == 1 and accs > 1),
                               attn_shard=tp, max_batch=ms, draft=(spec_tokens(text) or [None])[-1])], \
        ";".join(os.path.relpath(f, ROOT) for f in cand)


def parse_qwen(files, C, sd, sysid):
    """Qwen3.6 single-tray recipes: server.yaml or the GKE point recipe of the matching platform."""
    cand = [f for f in files if re.search(r"(server\.yaml|gke_dynamo_point\d+\.yaml)$", f)]
    plat = [f for f in cand if sysid.split("_")[0] in f] or cand
    text = " ".join(rd(f) for f in plat)
    ms = [int(x) for x in re.findall(r"max-num-seqs[\"']?\s*[:=]\s*[\"']?(\d+)", text)]
    tp = int(sd["tensor_parallel"])
    dp = int(sd["data_parallel"])
    return "aggregated", [dict(role="aggregated", workers=dp, acc=tp, tp=tp, ep=1, attn_dp=False, attn_shard=tp,
                               max_batch=(sorted(set(ms))[-1] if len(set(ms)) == 1 else None), draft=None)], \
        ";".join(os.path.relpath(f, ROOT) for f in plat)


def parse_krai(ptdir, sd):
    f = os.path.join(ptdir, "server_configs", "server_config_resolved.yaml")
    d = yl(f)
    if "replicas" in d:
        reps = d["replicas"]
        tps = {int(r["vllm_args"]["tensor-parallel-size"]) for r in reps}
        mss = {int(r["vllm_args"]["max-num-seqs"]) for r in reps if "max-num-seqs" in r["vllm_args"]}
        dps = {int(r["vllm_args"].get("data-parallel-size", 1)) for r in reps}
        sts = {json.loads(r["vllm_args"]["speculative-config"])["num_speculative_tokens"] for r in reps if "speculative-config" in r["vllm_args"]}
        assert len(tps) == len(dps) == 1 and len(mss) <= 1 and len(sts) <= 1, (ptdir, tps, mss, dps)
        tp, dp = tps.pop(), dps.pop()
        w = len(reps) * dp
        ep = any("enable-expert-parallel" in r["vllm_args"] for r in reps)
        ms = mss.pop() if mss else None
        draft = sts.pop() if sts else None
    else:
        fp = d["vllm_config"]["fixed_params"]
        tp, dp = int(fp["tensor-parallel-size"]), int(fp.get("data-parallel-size", 1))
        w, ep, ms = dp, bool(fp.get("enable-expert-parallel")), fp.get("max-num-seqs")
        draft = (fp.get("speculative-config") or {}).get("num_speculative_tokens")
    return "aggregated", [dict(role="aggregated", workers=w, acc=tp, tp=tp, ep=(w * tp if ep else 1), attn_dp=False, attn_shard=tp,
                               max_batch=(int(ms) if ms is not None else None), draft=draft)], os.path.relpath(f, ROOT)


def parse_azure(ptdir):
    """Sub-F GPT-OSS-120B: per-server vLLM start-up arguments copied from the server logs of that point."""
    f = os.path.join(ptdir, "server_configs", "servers_from_logs.json")
    d = jl(f)
    srv = d["servers"]
    tps = {int(x["non_default_args"].get("tensor_parallel_size", 1)) for x in srv}
    mss = {int(x["non_default_args"]["max_num_seqs"]) for x in srv if "max_num_seqs" in x["non_default_args"]}
    assert len(tps) == 1 and len(mss) <= 1, (ptdir, tps, mss)
    n, tp = len(srv), tps.pop()
    assert tp == int(d["tensor_parallel"]), ptdir
    return "aggregated", [dict(role="aggregated", workers=n, acc=tp, tp=tp, ep=1, attn_dp=False, attn_shard=tp,
                               max_batch=(mss.pop() if mss else None), draft=None)], os.path.relpath(f, ROOT)


def parse_cpu(ptdir):
    f = os.path.join(ptdir, "serving_config.json")
    pp = jl(f)["point_parallelism"]
    n, tp = int(pp["REPLICA_COUNT"]), int(pp["TP_SIZE"])
    return "aggregated", [dict(role="aggregated", workers=n, acc=tp, tp=tp, ep=1, attn_dp=False, attn_shard=tp, max_batch=None,
                               draft=None)], os.path.relpath(f, ROOT)


def drafter_len(py):
    sd = py.get("speculative_decoding")
    if not isinstance(sd, dict) or not sd:
        return None
    keys = ("max_draft_len", "num_speculative_tokens", "speculative_num_steps", "num_nextn_predict_layers", "num_draft_tokens")
    stack = [sd]
    while stack:
        x = stack.pop(0)
        if isinstance(x, dict):
            for k in keys:
                if isinstance(x.get(k), int):
                    return x[k]
            stack.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            stack.extend(x)
    return None


def technique(g):
    """How one decode (or serving) engine spreads a request's attention over its accelerators."""
    width = g["acc"]
    if width == 1:
        return "1 accelerator"
    if g.get("attn_dp"):
        return f"attention data parallel x{width}"
    if g.get("cp", 1) > 1:
        return f"context parallel x{g['cp']}" + (f", TP{g['tp']}" if g["tp"] > 1 else "")
    return f"tensor parallel x{g['tp']}"


# ------------------------------------------------------------------ build per-point records
records = []
for c in curves:
    cid = f"{c['cohort']}/{c['submitter']}/{c['package']}"
    c["id"] = cid
    c["anon"] = ANON[c["submitter"]]
    pts = []
    for p in c["pts"]:
        C = int(os.path.basename(p)[1:])
        rs = jl(os.path.join(p, "result_summary.json"))
        lp = (rs.get("run_config") or {}).get("load_pattern") or {}
        offline_dedicated = lp.get("target_concurrency") is None   # e.g. a max_throughput Offline run
        sd = jl(os.path.join(p, "system_desc.json"))
        py = yl(os.path.join(p, "point.yaml"))
        files = recipe_point_files(c["pkgdir"], C)
        sysid = sd.get("system_desc_id") or c["system_dir"]
        pkg, sub, model = c["package"], c["submitter"], c["model"]
        src_kind = "launch recipe"
        if model == "kimi-k3":
            mode, groups, src = parse_trt_dynamo(files, C, sysid)
        elif model in ("deepseek-r1",) or (model == "gpt-oss-120b" and ANON[sub] == "Sub-C"):
            mode, groups, src = parse_trt_gke(files, C)
        elif ANON[sub] == "Sub-B":
            mode, groups, src = parse_krai(p, sd)
            src_kind = "per-point record"
        elif ANON[sub] == "Sub-F":
            mode, groups, src = parse_azure(p)
            src_kind = "per-point record"
        elif ANON[sub] == "Sub-D":
            mode, groups, src = parse_cpu(p)
            src_kind = "per-point record"
        elif model == "qwen3_6-35b-a3b":
            mode, groups, src = parse_qwen(files, C, sd, sysid)
        elif model == "deepseek-v4_1-flash" and any(f.endswith(("disagg_config.yaml", "agg_config.yaml")) for f in files):
            mode, groups, src = parse_vllm_disagg_or_agg(files, C)
        elif model == "deepseek-v4_1-flash":
            mode, groups, src = parse_vllm_4acc(files, C, sd, sysid)
        else:
            raise SystemExit(f"no parser for {cid} C={C}")
        # cross-check the recipe against the per-point disaggregation flag
        dflag = sd.get("disaggregated")
        if dflag is not None:
            assert bool(dflag) == (mode == "disaggregated"), (cid, C, dflag, mode)
        dec = [g for g in groups if g["role"] in ("decode", "aggregated")]
        assert len(dec) == 1
        dec = dec[0]
        engaged = sum(g["workers"] * g["acc"] for g in groups) if ANON[sub] != "Sub-D" else None   # CPU ranks are not accelerators
        nodes_used = sum(int(n["nodes"]) for n in (py.get("nodes_used") or [])) or None
        per_node = None
        for n in sd.get("node_types") or []:
            for a in n.get("accelerator_info") or []:
                per_node = int(a["accelerators_per_node"])
        prov_nodes = sum(int(n.get("number_of_nodes") or 0) for n in sd.get("node_types") or [])
        pts.append({
            "concurrency": C, "offline_dedicated": offline_dedicated, "tps": float(rs["tps"]), "e2e_interactivity": rs.get("e2e_avg_interactivity"),
            "mode": mode, "disaggregated_flag": dflag,
            "groups": [{k: g.get(k, 1 if k == "cp" else None) for k in ("role", "workers", "acc", "tp", "cp", "ep", "attn_dp", "attn_shard", "max_batch")}
                       for g in groups],
            "dec_cp": dec.get("cp", 1), "dec_tech": technique(dec), "pre_tech": technique(groups[0]) if mode == "disaggregated" else None,
            "layout": " | ".join(f"{g['role'][0].upper()} {g['workers']}x{g['acc']}" for g in groups),
            "attn_shard": dec["attn_shard"], "dec_accelerators": dec["workers"] * dec["acc"],
            "dec_instances": dec["workers"] * dec["acc"] // dec["attn_shard"],
            "dec_tp": dec["tp"], "dec_attn_dp": dec["attn_dp"], "dec_batch": dec["max_batch"],
            "engaged": engaged, "nodes_used": nodes_used, "acc_per_node": per_node, "provisioned_nodes": prov_nodes,
            "drafter": drafter_len(py), "recipe_drafter": dec.get("draft"),
            "config_summary": sd.get("config_summary") if isinstance(sd.get("config_summary"), str) else None,
            "sd_tp": sd.get("tensor_parallel"), "sd_dp": sd.get("data_parallel"),
            "source_kind": src_kind, "source": src,
        })
        if engaged and nodes_used and per_node and per_node == 4:
            # trays engaged by the declared groups must fit in the declared trays (rounded up)
            assert -(-engaged // per_node) <= nodes_used, (cid, C, engaged, nodes_used)
    sd0 = jl(os.path.join(c["pts"][0], "system_desc.json"))
    c["platform"] = platform_class(sd0)
    c["offline_points"] = [q for q in pts if q["offline_dedicated"]]
    c["points"] = [q for q in pts if not q["offline_dedicated"]]   # load-curve points; dedicated Offline runs set aside
    records.append(c)

# ------------------------------------------------------------------ per-curve change summary
DIMS = [("mode", "serving mode (disaggregated or aggregated)"),
        ("layout", "worker layout (workers x accelerators per role)"),
        ("attn_shard", "accelerators sharing one request's decode attention"),
        ("engaged", "accelerators engaged"),
        ("drafter", "drafter length"),
        ("dec_batch", "decode batch limit")]
PARALLEL_DIMS = ("mode", "layout", "attn_shard")


def steps(vals):
    return sum(1 for a, b in zip(vals, vals[1:]) if a != b)


summ = []
for c in records:
    P = c["points"]
    row = {"curve": c["id"], "anon": c["anon"], "cohort": c["cohort"], "model": MODEL_NAMES[c["model"]], "platform": c["platform"],
           "n_points": len(P), "single_turn": c["model"] in ("deepseek-r1", "gpt-oss-120b"),
           "source_kinds": sorted({q["source_kind"] for q in P}),
           "src_run_status_unconfirmed": ANON[c["submitter"]] == "Sub-C" and c["model"] in ("deepseek-r1", "gpt-oss-120b")}
    for k, _ in DIMS:
        vals = [q[k] for q in P]
        row[k + "_declared_all"] = all(v is not None for v in vals)
        known = [v for v in vals if v is not None]
        row[k + "_distinct"] = len(set(map(str, known)))
        row[k + "_varies"] = len(set(map(str, known))) > 1
        row[k + "_changes"] = steps(known)
    row["parallel_varies"] = any(row[k + "_varies"] for k in PARALLEL_DIMS)
    row["any_varies"] = any(row[k + "_varies"] for k, _ in DIMS)
    lo, hi = P[0], P[-1]
    row["lo"] = {k: lo[k] for k in ("concurrency", "mode", "layout", "attn_shard", "dec_instances", "engaged", "drafter", "dec_batch")}
    row["hi"] = {k: hi[k] for k in ("concurrency", "mode", "layout", "attn_shard", "dec_instances", "engaged", "drafter", "dec_batch")}
    row["n_steps"] = len(P) - 1
    row["layout_or_mode_steps"] = steps([(q["mode"], q["layout"], q["attn_shard"]) for q in P])
    row["distinct_deployments"] = len({(q["mode"], q["layout"], q["attn_shard"], q["engaged"], q["drafter"], q["dec_batch"]) for q in P})
    summ.append(row)

acc_rows = [r for r in summ if r["platform"] != "CPU server"]
tot_points = sum(r["n_points"] for r in summ)


def count(rows, key):
    return sum(1 for r in rows if r[key])


res = {}


def put(key, value, kind, note):
    res[key] = {"value": value, "kind": kind, "note": note}


put("v10_curves", len(summ), "measured", "v1.0 curves with at least one result_summary.json, three cohorts")
put("v10_points", tot_points + sum(len(c["offline_points"]) for c in records), "measured",
    "v1.0 points with a result_summary.json, including dedicated Offline runs")
put("v10_points_with_target_concurrency", tot_points, "measured", "load-curve points used for every change count")
put("dedicated_offline_points", [(c["id"], q["concurrency"]) for c in records for q in c["offline_points"]], "measured",
    "points whose run_config.load_pattern.target_concurrency is null; set aside")
put("v10_curves_by_cohort", {coh: sum(1 for r in summ if r["cohort"] == coh) for coh in COHORTS}, "measured", "")
put("v10_points_by_cohort", {coh: sum(len(c["points"]) + len(c["offline_points"]) for c in records if c["cohort"] == coh) for coh in COHORTS}, "measured", "")
put("anon_map_counts", ANON_COUNTS, "derived", "Sub-X by curves desc, earliest cohort, name; submitter names are kept out of this file")
put("accelerator_curves", len(acc_rows), "measured", "curves on accelerators (all but the CPU server)")
put("curves_parallel_varies", count(summ, "parallel_varies"), "derived",
    "curves whose serving mode, worker layout, or decode attention sharding takes more than one value")
put("curves_any_varies", count(summ, "any_varies"), "derived", "curves where any of the six settings takes more than one value")
for k, label in DIMS:
    put(f"curves_{k}_varies", count(summ, k + "_varies"), "derived", label)
    put(f"curves_{k}_declared_all", count(summ, k + "_declared_all"), "derived", label + ": stated at every point")

# the same counts leaving out the two single-turn curves whose recipes come with 'cluster runs not yet' status
conf = [r for r in summ if not r["src_run_status_unconfirmed"]]
put("curves_confirmed_sources", len(conf), "derived",
    "curves whose per-point settings come from a per-point record or a recipe without a pending-run status line")
put("curves_unconfirmed_sources", len(summ) - len(conf), "derived", "single-turn Sub-C curves whose READMEs list cluster runs as pending")
put("curves_parallel_varies_confirmed", count(conf, "parallel_varies"), "derived", "as curves_parallel_varies, on those curves")
put("curves_any_varies_confirmed", count(conf, "any_varies"), "derived", "")
put("curves_mode_varies_list", [r["curve"] for r in summ if r["mode_varies"]], "derived", "")
put("curves_parallel_varies_list", [r["curve"] for r in summ if r["parallel_varies"]], "derived", "")
put("curves_constant_list", [(r["curve"], r["platform"], r["model"]) for r in summ if not r["any_varies"]], "derived", "")

# constant-parallelism curves: what they share
const_par = [r for r in summ if not r["parallel_varies"]]
put("curves_parallel_constant", len(const_par), "derived", "")
put("curves_parallel_constant_single_tray_or_server", sum(1 for r in const_par if (r["lo"]["engaged"] or 0) <= 8), "derived",
    "constant-parallelism curves whose deployment engages at most eight accelerators (one tray or one server)")
multi = [r for r in summ if max((q["engaged"] or 0) for q in next(c for c in records if c["id"] == r["curve"])["points"]) > 8]
put("curves_multi_tray", len(multi), "derived", "curves with any point engaging more than eight accelerators")
put("curves_multi_tray_parallel_varies", count(multi, "parallel_varies"), "derived", "")

# direction: decode attention sharding and independent decode instances, lowest vs highest load
shard_diff = [r for r in summ if r["lo"]["attn_shard"] != r["hi"]["attn_shard"]]
put("curves_attn_shard_lo_hi_differs", len(shard_diff), "derived", "")
put("curves_attn_shard_hi_smaller", sum(1 for r in shard_diff if r["hi"]["attn_shard"] < r["lo"]["attn_shard"]), "derived",
    "of those, highest-load point shards attention over fewer accelerators")
inst_diff = [r for r in summ if r["lo"]["dec_instances"] != r["hi"]["dec_instances"]]
put("curves_dec_instances_lo_hi_differs", len(inst_diff), "derived", "")
put("curves_dec_instances_hi_more", sum(1 for r in inst_diff if r["hi"]["dec_instances"] > r["lo"]["dec_instances"]), "derived",
    "of those, highest-load point runs more independent decode attention instances")
put("attn_shard_lo_hi_pairs", [(r["anon"], r["model"], r["platform"], r["lo"]["attn_shard"], r["hi"]["attn_shard"],
                                r["lo"]["dec_instances"], r["hi"]["dec_instances"]) for r in summ], "derived", "")
dr = [r for r in summ if r["lo"]["drafter"] is not None and r["hi"]["drafter"] is not None and r["lo"]["drafter"] != r["hi"]["drafter"]]
put("curves_drafter_lo_hi_differs", len(dr), "derived", "")
put("curves_drafter_hi_shorter", sum(1 for r in dr if r["hi"]["drafter"] < r["lo"]["drafter"]), "derived", "")

# disaggregation is a per-point choice too
mode_rows = [r for r in summ if r["mode_varies"]]
put("curves_mode_varies", len(mode_rows), "derived", "")
pts_all = [(c, q) for c in records for q in c["points"]]
put("points_disaggregated", sum(1 for c, q in pts_all if q["mode"] == "disaggregated"), "derived", "")
multi_tray_agg = [(c["id"], q["concurrency"], q["engaged"], q["nodes_used"]) for c, q in pts_all
                  if q["mode"] == "aggregated" and q["acc_per_node"] == 4 and (q["engaged"] or 0) > 4]
put("points_multi_tray_aggregated", multi_tray_agg, "derived",
    "aggregated points engaging more than one 4-accelerator tray (Sec. IV states every multi-tray point is disaggregated)")

# record vs launch: points where the config_summary in system_desc.json disagrees with the launch evidence on TP
mism = []
for c, q in pts_all:
    if q["sd_tp"] is not None and q["source_kind"] == "per-point record" and int(q["sd_tp"]) != q["dec_tp"]:
        mism.append((c["id"], q["concurrency"], int(q["sd_tp"]), q["dec_tp"], q["groups"][0]["workers"]))
put("points_system_desc_tp_disagrees_with_server_record", mism, "derived",
    "system_desc.json tensor_parallel versus the per-point server launch record")
put("n_points_system_desc_tp_disagrees", len(mism), "derived", "")

# ------------------------------------------------------------------ example curve for the figure
# clearest example: among multi-turn curves whose declared deployments form contiguous runs along load (no deployment
# recurs after a different one), the one with the most distinct deployments, then the most points
def deployment(q):
    return (q["mode"], q["layout"], q["pre_tech"], q["dec_tech"])


def contiguous(seq):
    seen, prev = set(), None
    for x in seq:
        if x != prev and x in seen:
            return False
        seen.add(x)
        prev = x
    return True


cands = []
for c in records:
    P = c["points"]
    if c["model"] in ("deepseek-r1", "gpt-oss-120b"):
        continue
    deps = [deployment(q) for q in P]
    if len(set(deps)) > 1 and contiguous(deps):
        cands.append((len(set(deps)), len(P), c["id"]))
put("example_candidates", sorted(cands, reverse=True), "derived",
    "(distinct deployments, points, curve) for multi-turn curves whose deployments form contiguous runs along load")
put("curves_deployments_recur", [c["id"] for c in records if len({deployment(q) for q in c["points"]}) > 1
                                 and not contiguous([deployment(q) for q in c["points"]])], "derived",
    "curves on which a worker layout with its prefill and decode technique returns after a different one")


def full(q):
    return deployment(q) + (q["attn_shard"], q["engaged"], q["drafter"], q["dec_batch"])


put("curves_full_settings_recur", [c["id"] for c in records if not contiguous([full(q) for q in c["points"]])], "derived",
    "curves on which the full six-setting combination returns after a different one")
EX = sorted(cands, reverse=True)[0][2]
exc = next(c for c in records if c["id"] == EX)
put("example_curve", {"curve": EX, "anon": exc["anon"], "model": MODEL_NAMES[exc["model"]], "platform": exc["platform"],
                      "cohort": exc["cohort"], "n_points": len(exc["points"]),
                      "provisioned_accelerators": exc["points"][0]["provisioned_nodes"] * exc["points"][0]["acc_per_node"]},
    "derived", "")
put("example_points", [{k: q[k] for k in ("concurrency", "tps", "e2e_interactivity", "mode", "layout", "groups", "attn_shard",
                                          "dec_instances", "engaged", "drafter", "dec_batch", "source")} for q in exc["points"]],
    "measured+declared", "tps and E2E interactivity measured; all other fields declared")
EP = exc["points"]
regs = []
for q in EP:
    if not regs or deployment(q) != regs[-1]["dep"]:
        regs.append({"dep": deployment(q), "pts": []})
    regs[-1]["pts"].append(q)
put("example_deployments", [{"layout": r["dep"][1], "prefill": r["dep"][2], "decode": r["dep"][3],
                             "concurrency": [r["pts"][0]["concurrency"], r["pts"][-1]["concurrency"]], "n": len(r["pts"]),
                             "engaged": sorted({q["engaged"] for q in r["pts"]}), "drafter": sorted({q["drafter"] for q in r["pts"]}),
                             "dec_batch": sorted({q["dec_batch"] for q in r["pts"]}),
                             "e2e": [min(q["e2e_interactivity"] for q in r["pts"]), max(q["e2e_interactivity"] for q in r["pts"])],
                             "tps": [min(q["tps"] for q in r["pts"]), max(q["tps"] for q in r["pts"])]} for r in regs],
    "measured+declared", "contiguous runs of one deployment along the example curve; e2e and tps measured")
lo_reg = [q for q in EP if q["dec_tech"] == EP[0]["dec_tech"]]
hi_reg = [q for q in EP if q["dec_tech"] == EP[-1]["dec_tech"]]
put("example_regime_low", {"concurrency_max": max(q["concurrency"] for q in lo_reg), "n": len(lo_reg),
                           "layouts": sorted({q["layout"] for q in lo_reg}), "attn_shard": EP[0]["attn_shard"],
                           "dec_tp": EP[0]["dec_tp"], "dec_attn_dp": EP[0]["dec_attn_dp"],
                           "prefill": EP[0]["groups"][0], "decode": EP[0]["groups"][1],
                           "dec_batch": sorted({q["dec_batch"] for q in lo_reg})}, "declared", "")
put("example_regime_high", {"concurrency_min": min(q["concurrency"] for q in hi_reg), "n": len(hi_reg),
                            "layouts": sorted({q["layout"] for q in hi_reg}), "attn_shard": EP[-1]["attn_shard"],
                            "dec_tp": EP[-1]["dec_tp"], "dec_attn_dp": EP[-1]["dec_attn_dp"],
                            "prefill": EP[-1]["groups"][0], "decode": EP[-1]["groups"][1],
                            "dec_batch": sorted({q["dec_batch"] for q in hi_reg})}, "declared", "")
put("example_e2e_range", {"low_regime": [min(q["e2e_interactivity"] for q in lo_reg), max(q["e2e_interactivity"] for q in lo_reg)],
                          "high_regime": [min(q["e2e_interactivity"] for q in hi_reg), max(q["e2e_interactivity"] for q in hi_reg)]},
    "measured", "E2E interactivity, tokens/s per user")
put("example_tps_range", {"low_regime": [min(q["tps"] for q in lo_reg), max(q["tps"] for q in lo_reg)],
                          "high_regime": [min(q["tps"] for q in hi_reg), max(q["tps"] for q in hi_reg)]}, "measured", "system tokens/s")
pk = max(EP, key=lambda q: q["tps"])
put("example_peak_point", {"concurrency": pk["concurrency"], "tps": pk["tps"], "layout": pk["layout"]}, "measured+declared", "")
put("example_layout_steps", steps([(q["mode"], q["layout"], q["attn_shard"]) for q in EP]), "derived", "")
put("example_distinct_layouts", len({q["layout"] for q in EP}), "derived", "")
put("example_drafter_values", sorted({q["drafter"] for q in EP if q["drafter"] is not None}), "declared", "")
put("example_engaged_values", sorted({q["engaged"] for q in EP}), "declared", "")

# Sub-E reproduces the example's layouts on its own system of the same class?
twin = [c for c in records if c["model"] == exc["model"] and c["platform"] == exc["platform"] and c["id"] != EX]
tw = []
for c in twin:
    m = {q["concurrency"]: q for q in EP}
    shared = [q for q in c["points"] if q["concurrency"] in m]
    same = sum(1 for q in shared if deployment(q) == deployment(m[q["concurrency"]])
               and (q["drafter"], q["dec_batch"], q["engaged"]) == (m[q["concurrency"]]["drafter"], m[q["concurrency"]]["dec_batch"], m[q["concurrency"]]["engaged"]))
    tw.append({"curve": c["id"], "anon": c["anon"], "shared_concurrencies": len(shared), "same_layout": same,
               "n_points": len(c["points"])})
put("example_same_class_curves", tw, "derived", "other curves of the same model and platform class: layouts at shared concurrencies")

# the 24-accelerator HBM4 DeepSeek curve that switches to aggregated serving
for r in mode_rows:
    c = next(x for x in records if x["id"] == r["curve"])
    put("mode_switch_curve", {"curve": r["curve"], "anon": r["anon"], "model": r["model"], "platform": r["platform"],
                              "cohort": r["cohort"],
                              "points": [(q["concurrency"], q["mode"], q["layout"], q["attn_shard"], q["dec_instances"], q["engaged"],
                                          q["tps"], q["e2e_interactivity"]) for q in c["points"]]}, "measured+declared", "")

# eight-accelerator server example (Sub-F GPT-OSS-120B): record versus server launch evidence
for r in summ:
    if r["anon"] == LOG_RECORD_SUB:
        c = next(x for x in records if x["id"] == r["curve"])
        put("hbm3_server_gptoss_points", [(q["concurrency"], q["layout"], q["dec_tp"], q["config_summary"], q["tps"], q["e2e_interactivity"])
                                          for q in c["points"]], "measured+declared", "")

# how often, by deployment scale: curves that change each setting / curves that declare it
def scale_group(r):
    c = next(x for x in records if x["id"] == r["curve"])
    mx = max((q["engaged"] or 0) for q in c["points"])
    if r["platform"] == "CPU server":
        return "CPU server"
    if mx > 8:
        return "more than 8 accelerators"
    if c["points"][0]["acc_per_node"] == 8:
        return "eight-accelerator server"
    return "one 4-accelerator tray"


GROUPS = ["more than 8 accelerators", "eight-accelerator server", "one 4-accelerator tray", "CPU server"]
mat = {}
for gname in GROUPS:
    rows = [r for r in summ if scale_group(r) == gname]
    mat[gname] = {"n_curves": len(rows), "n_points": sum(r["n_points"] for r in rows),
                  "parallel_varies": sum(1 for r in rows if r["parallel_varies"]),
                  "any_varies": sum(1 for r in rows if r["any_varies"])}
    for k, _ in DIMS:
        mat[gname][k] = {"varies": sum(1 for r in rows if r[k + "_varies"]),
                         "declared": sum(1 for r in rows if r[k + "_distinct"] > 0)}
put("change_matrix", mat, "derived", "per deployment-scale group: curves where each setting takes more than one value / curves declaring it")
put("dims", DIMS, "derived", "")
put("curves_8acc_server", mat["eight-accelerator server"]["n_curves"], "derived", "")
put("curves_8acc_server_parallel_varies", mat["eight-accelerator server"]["parallel_varies"], "derived", "")
put("curves_4acc_tray", mat["one 4-accelerator tray"]["n_curves"], "derived", "")
put("curves_4acc_tray_parallel_varies", mat["one 4-accelerator tray"]["parallel_varies"], "derived", "")
put("curves_4acc_tray_any_varies", mat["one 4-accelerator tray"]["any_varies"], "derived", "")
# ---- scalar keys quoted in writeup.tex
put("ex_n_points", len(EP), "measured", "points on the example curve")
put("ex_provisioned_accelerators", EP[0]["provisioned_nodes"] * EP[0]["acc_per_node"], "declared", "")
put("ex_n_decode_techniques", len({q["dec_tech"] for q in EP}), "derived", "")
for i, name in enumerate(["low", "mid", "high"]):
    run = [q for q in EP if q["dec_tech"] == sorted({q["dec_tech"] for q in EP}, key=lambda t: [x["dec_tech"] for x in EP].index(t))[i]]
    put(f"ex_{name}_c_min", run[0]["concurrency"], "declared", "")
    put(f"ex_{name}_c_max", run[-1]["concurrency"], "declared", "")
    put(f"ex_{name}_dec_tech", run[0]["dec_tech"], "declared", "")
    put(f"ex_{name}_attn_shard", run[0]["attn_shard"], "derived", "accelerators sharing one request's decode attention")
    put(f"ex_{name}_dec_workers", sorted({q["groups"][1]["workers"] for q in run}), "declared", "")
    put(f"ex_{name}_dec_acc", sorted({q["groups"][1]["acc"] for q in run}), "declared", "")
    put(f"ex_{name}_pre_workers", sorted({q["groups"][0]["workers"] for q in run}), "declared", "")
    put(f"ex_{name}_pre_acc", sorted({q["groups"][0]["acc"] for q in run}), "declared", "")
    put(f"ex_{name}_pre_tp", sorted({q["groups"][0]["tp"] for q in run}), "declared", "")
    put(f"ex_{name}_dec_ep", sorted({q["groups"][1]["ep"] for q in run}), "declared", "")
    put(f"ex_{name}_dec_batch", [min(q["dec_batch"] for q in run), max(q["dec_batch"] for q in run)], "declared",
        "max_batch_size per decode rank, as the recipe states it")
    put(f"ex_{name}_engaged", sorted({q["engaged"] for q in run}), "declared", "")
    put(f"ex_{name}_e2e", [min(q["e2e_interactivity"] for q in run), max(q["e2e_interactivity"] for q in run)], "measured", "")
    put(f"ex_{name}_tps", [min(q["tps"] for q in run), max(q["tps"] for q in run)], "measured", "")
put("ex_drafter_lowest_load", EP[0]["drafter"], "declared", "")
put("ex_drafter_highest_load", EP[-1]["drafter"], "declared", "")
put("ex_engaged_values", sorted({q["engaged"] for q in EP}), "declared", "")
put("ex_same_recipe_curves", len(tw), "derived", "other curves of the same model and platform class")
put("ex_same_recipe_all_points_match", all(t["same_layout"] == t["shared_concurrencies"] == t["n_points"] for t in tw), "derived",
    "every point of those curves declares the example's deployment, drafter, batch limit and engaged accelerators at the same concurrency")
ms = next(x for x in records if x["id"] == mode_rows[0]["curve"])
dis = [q for q in ms["points"] if q["mode"] == "disaggregated"]
agg = [q for q in ms["points"] if q["mode"] == "aggregated"]
put("ms_anon", ms["anon"], "derived", "")
put("ms_platform", ms["platform"], "derived", "")
put("ms_n_points", len(ms["points"]), "measured", "")
put("ms_n_disagg_points", len(dis), "declared", "")
put("ms_disagg_c_max", max(q["concurrency"] for q in dis), "declared", "")
put("ms_agg_c", [q["concurrency"] for q in agg], "declared", "")
put("ms_disagg_layouts", sorted({q["layout"] for q in dis}), "declared", "")
put("ms_disagg_engaged", sorted({q["engaged"] for q in dis}), "declared", "")
put("ms_agg_layout", [q["layout"] for q in agg], "declared", "")
_agl = [re.match(r"A (\d+)x(\d+)$", x) for x in res["ms_agg_layout"]["value"]]
assert len(_agl) == 1 and _agl[0], res["ms_agg_layout"]["value"]
put("ms_agg_engines", int(_agl[0].group(1)), "declared", "aggregated engines at the aggregated point")
put("ms_agg_engine_acc", int(_agl[0].group(2)), "declared", "accelerators per aggregated engine")
put("ms_agg_engaged", [q["engaged"] for q in agg], "declared", "")
put("ms_dec_instances_disagg", sorted({q["dec_instances"] for q in dis}), "derived", "")
put("ms_dec_instances_agg", [q["dec_instances"] for q in agg], "derived", "")
put("ms_agg_tps_over_prev", agg[0]["tps"] / ms["points"][ms["points"].index(agg[0]) - 1]["tps"], "derived",
    "throughput at the aggregated point over the next-lower-load point (different deployment and load; not an effect size)")
az = next((x for x in records if x["anon"] == LOG_RECORD_SUB), None)
if az:
    AZP = sorted(az["points"] + az["offline_points"], key=lambda q: q["concurrency"])   # all published points, Offline run included
    put("sf_anon", az["anon"], "derived", "")
    put("sf_n_points", len(AZP), "measured", "all published points of the curve, including its dedicated Offline run")
    put("sf_system_desc_tp_values", sorted({int(q["sd_tp"]) for q in AZP}), "declared", "system_desc.json tensor_parallel")
    put("sf_points_one_server", [q["concurrency"] for q in AZP if q["groups"][0]["workers"] == 1], "declared", "")
    put("sf_points_eight_servers", len([q for q in AZP if q["groups"][0]["workers"] == 8]), "declared", "")
    put("sf_eight_server_count", sorted({q["groups"][0]["workers"] for q in AZP if q["groups"][0]["workers"] > 1}), "declared", "")
put("n_curves_deployments_recur", len(res["curves_deployments_recur"]["value"]), "derived", "")
put("n_curves_full_settings_recur", len(res["curves_full_settings_recur"]["value"]), "derived", "")
put("n_dims", len(DIMS), "derived", "settings read per point")
put("multi_tray_threshold_accelerators", 8, "assumed", "grouping threshold chosen for the figure (more than one eight-accelerator server)")
t4 = [r for r in summ if scale_group(r) == "one 4-accelerator tray" and r["any_varies"]]
put("curves_4acc_tray_varies_only_drafter_or_batch", all(not any(r[k + "_varies"] for k in ("mode", "layout", "attn_shard", "engaged")) for r in t4),
    "derived", "the single-tray curves that change a setting change only drafter length or batch limit")
put("summary_rows", summ, "derived", "one row per curve")
put("points_by_curve", {c["id"]: [{k: q[k] for k in ("concurrency", "mode", "layout", "attn_shard", "dec_instances", "dec_tp", "dec_cp", "dec_tech", "pre_tech",
                                                     "dec_attn_dp", "engaged", "nodes_used", "drafter", "dec_batch", "tps",
                                                     "e2e_interactivity", "source_kind", "source")}
                                   for q in c["points"]] for c in records}, "measured+declared", "")

# ------------------------------------------------------------------ manifest
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


reads = sorted(set(READ))
lh = hashlib.sha256()
for f in reads:
    lh.update(f.encode())
    lh.update(sha(os.path.join(ROOT, f)).encode())
out = {"manifest": {"script": os.path.relpath(__file__, ROOT), "script_sha256": sha(__file__),
                    "command": "python -I %s" % os.path.relpath(__file__, ROOT),
                    "python": sys.version.split()[0], "yaml": yaml.__version__,
                    "run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "n_files_read": len(reads), "files_read_sha256": lh.hexdigest()},
       "results": res}
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(out, fh, indent=1, default=str)
print(json.dumps({k: v["value"] for k, v in res.items() if not isinstance(v["value"], (list, dict)) or k in (
    "v10_curves_by_cohort", "anon_map_counts", "example_curve", "curves_mode_varies_list")}, indent=1, default=str))

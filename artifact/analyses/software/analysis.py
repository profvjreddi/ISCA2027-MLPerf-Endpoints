#!/usr/bin/env python3
"""Unit software (Section V-C): how much a serving result on fixed hardware moves when only the software
stack changes, read from the v1.0 Endpoints results (cohorts 2026-11-C0, 2026-11-C1, 2026-12-C0).

Reads only data/raw (read-only) and writes results.json next to this script. No outcome number is typed
here. Hand-written content: regexes, the preset per-user targets copied from the interactivity unit's
PREREG (10, 25, 50, 100, 200 tok/s/user), the grid size (64, as that unit), and the cohort schedule rule
(C0 = first Wednesday, C1 = third Wednesday of the month, the paper's Section IV-D reading of the rules),
which is an assumption, not a field of the result files.

Method.
  1. Every v1.0 point: result_summary.json (tps, e2e_avg_interactivity, state, failures, output length,
     inline accuracy from accuracy_results.json), system_desc.json (hardware, serving framework, layout),
     point.yaml (drafter length, precision, target cohort), config.yaml (client sampling, dataset path,
     trajectories, seeds), server_configs/provenance.txt (host) and the client start time recorded in
     server_configs/README.md or point.yaml.
  2. Sub-X labels: curves per published submitter folder over all three cohorts, ordered by most curves,
     then earliest cohort, then name.
  3. Same-hardware families: curves of one submitter and model on the same accelerator model, accelerator
     count, accelerator memory, host processor model and node count. Within a family the curves are ordered
     by the median client start time of their points (outcome-blind); the earliest is the baseline.
  4. Per pair (baseline, later): peak ratio; ratios at each shared concurrency (throughput and E2E
     interactivity, and whether the later point is at least as good on both); matched E2E interactivity
     on the non-dominated frontier with log-log interpolation (64 log-spaced rates over the shared range,
     and the preset targets in range); a step ratio with no interpolation (for each baseline frontier
     point, the best later-curve throughput at an equal or higher E2E interactivity); differences in
     declared settings; accuracy and output length; hosts; run and cohort dates; rated power identity.
  5. Control: pairs of different submitters with the same model, accelerator model, accelerator count, and
     the same serving framework string (parenthetical notes stripped), both holding the official dataset
     hash. Their matched-rate spread bounds what differs between results when the stack is shared.
  6. Same submitter, model and accelerator model with a different accelerator count (scale changes with
     software): per engaged accelerator only, reported and kept out of the software comparison.
Ported from the Section V software team draft (drafts/sec5/software), with its independent cross-check.
Submitter labels come from artifact/analyses/endpoints submitter_anonymization; this unit asserts its own
ordering rule reproduces them and writes no submitter folder name.
Run: <venv>/bin/python -I analysis.py
"""
import datetime as dt
import glob
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "endpoints")
TREE = os.path.join(RAW, "endpoints_results_v1.0")
COHORTS = ["2026-11-C0", "2026-11-C1", "2026-12-C0"]
README = os.path.join(RAW, "agentic_specs", "endpoints_10_Agentic_Inference_README.md")
RULES = os.path.join(RAW, "endpoints_policies_endpoints_rules.md")
OUT = os.path.join(HERE, "results.json")
TARGETS = [10, 25, 50, 100, 200]   # copied from artifact/analyses/interactivity/PREREG.md
GRID_N = 64                        # as artifact/analyses/interactivity

RES = {}


def put(key, value, kind, formula=None, source=None, note=None):
    assert key not in RES, key
    RES[key] = {"value": value, "kind": kind}
    if formula:
        RES[key]["formula"] = formula
    if source:
        RES[key]["source"] = source
    if note:
        RES[key]["note"] = note


def jload(p):
    with open(p) as f:
        return json.load(f)


def yload(p):
    with open(p) as f:
        return yaml.safe_load(f)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------ 1. points
TS_RES = [
    re.compile(r"client (?:started|launched)(?: at)? (\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})"),
]


def client_start(pdir):
    for f in ("server_configs/README.md", "point.yaml"):
        p = os.path.join(pdir, f)
        if not os.path.exists(p):
            continue
        txt = open(p, errors="replace").read()
        for rx in TS_RES:
            m = rx.search(txt)
            if m:
                return dt.datetime.fromisoformat(m.group(1) + "T" + m.group(2)).replace(tzinfo=dt.timezone.utc)
    return None


def host_of(pdir):
    p = os.path.join(pdir, "server_configs", "provenance.txt")
    if not os.path.exists(p):
        return None
    m = re.search(r"^host:\s*(\S+)", open(p, errors="replace").read(), re.M)
    return m.group(1) if m else None


def inline_accuracy(pdir):
    p = os.path.join(pdir, "accuracy_results.json")
    if not os.path.exists(p):
        return None, None
    a = jload(p)
    perf = swe = None
    for s in a.get("accuracy_scores", []):
        if s.get("dataset_name") == "performance":
            perf = s.get("score")
        if s.get("dataset_name") == "swe_bench":
            swe = s.get("score")
    return perf, swe


POINTS = []
for coh in COHORTS:
    for rs in sorted(glob.glob(os.path.join(TREE, coh, "*", "*", "results", "*", "*", "r*", "result_summary.json"))):
        pdir = os.path.dirname(rs)
        rel = os.path.relpath(pdir, TREE).split(os.sep)
        _, sub, pkg, _, system, model, rc = rel
        s = jload(rs)
        d = jload(os.path.join(pdir, "system_desc.json"))
        py = os.path.join(pdir, "point.yaml")
        pt = yload(py) if os.path.exists(py) else {}
        cy = os.path.join(pdir, "config.yaml")
        cf = yload(cy) if os.path.exists(cy) else {}
        nt = d.get("node_types") or []
        acc = (nt[0].get("accelerator_info") or [{}])[0] if nt else {}
        spec = (pt.get("speculative_decoding") or {}).get("configuration") or {}
        mp = cf.get("model_params") or {}
        ds = (cf.get("datasets") or [{}])[0]
        ag = ds.get("agentic_inference") or {}
        perf, swe = inline_accuracy(pdir)
        POINTS.append(dict(
            cohort=coh, submitter=sub, pkg=pkg, system=system, model=model, conc=int(rc[1:]), pdir=pdir,
            tps=s.get("tps"), e2e=s.get("e2e_avg_interactivity"), state=s.get("state"), complete=s.get("complete"),
            n_failed=s.get("n_samples_failed"), osl_mean=(s.get("output_sequence_lengths") or {}).get("avg"),
            acc_inline=perf, acc_swe=swe,
            fw=d.get("serving_framework"), cfg=d.get("config_summary"),
            acc_model=acc.get("accelerator_model_name"), acc_mem=acc.get("accelerator_memory_capacity"),
            acc_memtype=acc.get("accelerator_memory_type"), acc_per_node=acc.get("accelerators_per_node"),
            acc_ic=acc.get("accelerator_interconnect"),
            nodes=sum((n.get("number_of_nodes") or 0) for n in nt) if nt else None,
            host_cpu=nt[0].get("host_processor_model_name") if nt else None,
            tp=d.get("tensor_parallel"), dp=d.get("data_parallel"), pp=d.get("pipeline_parallel"),
            spec_k=spec.get("num_speculative_tokens"), precision=pt.get("model_precision"),
            target_cohort=pt.get("target_cohort"), dataset_label=pt.get("dataset") or ds.get("name"),
            dataset_path=os.path.basename(ds.get("path") or "") or None,
            n_traj=ag.get("num_trajectories_to_issue"),
            sampling=json.dumps({k: mp.get(k) for k in ("temperature", "top_k", "top_p", "max_new_tokens",
                                                        "min_new_tokens", "chat_template_kwargs")}, sort_keys=True),
            seeds=json.dumps((cf.get("settings") or {}).get("runtime"), sort_keys=True),
            host=host_of(pdir), started=client_start(pdir),
        ))

CURVE_KEYS = ("cohort", "submitter", "pkg", "system", "model")
CURVES = {}
for p in POINTS:
    CURVES.setdefault(tuple(p[k] for k in CURVE_KEYS), []).append(p)
for k in CURVES:
    CURVES[k].sort(key=lambda p: p["conc"])

put("v10_curves", len(CURVES), "count", formula="distinct (cohort, submitter, package, system, model) over the three cohorts")
put("v10_points", len(POINTS), "count", formula="result_summary.json files under endpoints_results_v1.0/<cohort>/")
put("v10_curves_by_cohort", {c: sum(1 for k in CURVES if k[0] == c) for c in COHORTS}, "count")
put("v10_points_by_cohort", {c: sum(1 for p in POINTS if p["cohort"] == c) for c in COHORTS}, "count")
put("v10_points_not_complete", sum(1 for p in POINTS if p["state"] != "complete" or p["complete"] is not True), "count")

# ------------------------------------------------------------------ 2. Sub-X
nc, first = {}, {}
for k in CURVES:
    nc[k[1]] = nc.get(k[1], 0) + 1
    first[k[1]] = min(first.get(k[1], k[0]), k[0])
order = sorted(nc, key=lambda s: (-nc[s], COHORTS.index(first[s]), s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
_EP = os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")
assert {k: v for k, v in jload(_EP)["results"]["submitter_anonymization"]["value"].items() if k in ANON} == ANON, \
    "submitter labels differ from the endpoints unit"
put("submitter_labels_match_endpoints", True, "metadata",
    formula="v1.0 curves per published submitter folder, all three cohorts; most curves, then earliest cohort, then "
            "name; asserted equal to endpoints submitter_anonymization")
put("curves_per_submitter", {ANON[s]: nc[s] for s in order}, "count")


def hw_label(p):
    mt = p["acc_memtype"] or ""
    if not p["acc_per_node"]:
        return "CPU server"
    if re.search(r"NVL\d+", str(p["acc_ic"] or "")):
        return "%s tray platform" % mt
    words = {8: "eight"}
    return "%s %s-accelerator server" % (mt, words.get(p["acc_per_node"], str(p["acc_per_node"])))


def curve_id(k):
    p = CURVES[k][0]
    return "%s | %s | %s | %s | %s" % (ANON[k[1]], hw_label(p), p["model"], k[0], k[2])


def engaged_from_cfg(p):
    """Accelerators one point engages, from config_summary 'TPa PPb EPc DPd' (TP x PP x DP; EP shares the
    same accelerators) or from the TP/PP/DP fields."""
    m = re.search(r"TP(\d+)\s+PP(\d+)\s+EP(\d+)\s+DP(\d+)", str(p["cfg"] or ""))
    if m:
        return int(m.group(1)) * int(m.group(2)) * int(m.group(4))
    return None


# ------------------------------------------------------------------ dataset identity (official hash in package)
readme = open(README).read()
OFFICIAL_SHA = re.search(r"\b([0-9a-f]{64})\b", readme[readme.lower().find("sha"):]).group(1)
put("official_dataset_sha256", OFFICIAL_SHA, "declared", source=os.path.relpath(README, ROOT))


def package_has_official_sha(k):
    root = os.path.join(TREE, k[0], k[1], k[2])
    for dp, _, fs in os.walk(root):
        for f in fs:
            fp = os.path.join(dp, f)
            try:
                if os.path.getsize(fp) > (8 << 20):
                    continue
                if OFFICIAL_SHA in open(fp, errors="ignore").read():
                    return True
            except OSError:
                continue
    return False


# ------------------------------------------------------------------ frontier tools (as artifact/analyses/interactivity)
def frontier(pts):
    keep = []
    for i, (x, y, c) in enumerate(pts):
        if not any((x2 >= x and y2 >= y and (x2 > x or y2 > y)) for j, (x2, y2, _) in enumerate(pts) if j != i):
            keep.append((x, y, c))
    return sorted(keep)


def interp(fr, xq):
    fx = np.array([a[0] for a in fr])
    fy = np.array([a[1] for a in fr])
    if xq < fx.min() or xq > fx.max():
        return None
    return float(np.exp(np.interp(math.log(xq), np.log(fx), np.log(fy))))


def curve_pts(k, per_acc=None):
    out = []
    for p in CURVES[k]:
        y = p["tps"] / per_acc(p) if per_acc else p["tps"]
        out.append((p["e2e"], y, p["conc"]))
    return out


def gm(v):
    return float(math.exp(sum(math.log(x) for x in v) / len(v)))


def matched(ka, kb, per_acc_a=None, per_acc_b=None):
    """Ratios of curve b over curve a at matched E2E interactivity."""
    fa, fb = frontier(curve_pts(ka, per_acc_a)), frontier(curve_pts(kb, per_acc_b))
    lo, hi = max(fa[0][0], fb[0][0]), min(fa[-1][0], fb[-1][0])
    out = {"frontier_a": fa, "frontier_b": fb, "shared_range": None}
    if lo >= hi:
        return out
    xs = [float(v) for v in np.clip(np.exp(np.linspace(math.log(lo), math.log(hi), GRID_N)), lo, hi)]
    r = [interp(fb, x) / interp(fa, x) for x in xs]
    # extrema of the interpolated ratio fall at frontier breakpoints, which the log grid can step over
    xe = sorted(set(xs) | {p[0] for p in fa + fb if lo <= p[0] <= hi})
    re_ = [interp(fb, x) / interp(fa, x) for x in xe]
    out.update(shared_range=[lo, hi], grid_x=xs, grid_ratio=r, grid_min=min(re_), grid_max=max(re_), grid_geomean=gm(r),
               x_at_min=xe[re_.index(min(re_))], x_at_max=xe[re_.index(max(re_))],
               targets={str(t): (interp(fb, t) / interp(fa, t) if lo <= t <= hi else None) for t in TARGETS})
    # step rule, no interpolation: each a-frontier point vs the best b-frontier throughput at >= its rate
    st = []
    for x, y, c in fa:
        cand = [b[1] for b in fb if b[0] >= x]
        if cand:
            st.append({"conc_a": c, "x_a": x, "ratio": max(cand) / y})
    out["step"] = st
    if st:
        out["step_min"] = min(s["ratio"] for s in st)
        out["step_max"] = max(s["ratio"] for s in st)
    return out


def peak(k, per_acc=None):
    pts = curve_pts(k, per_acc)
    return max(pts, key=lambda t: t[1])


# ------------------------------------------------------------------ rated power (Tier 3 component sum, as interactivity unit)
rules = open(RULES).read()
of = re.search(r"overhead_fraction = (0\.\d+)\s+liquid.*?= (0\.\d+)\s+air", rules, re.S)
F_LIQ, F_AIR = float(of.group(1)), float(of.group(2))


def power_file(k):
    return os.path.join(TREE, k[0], k[1], k[2], "results", k[3], "system_power.json")


def power_signature(k):
    sp = jload(power_file(k))
    sig = {"cooling": sp.get("cooling"), "node_sets": []}
    for ns in sp["node_sets"]:
        c = ns.get("components") or {}
        su = c.get("scale_up_network") or {}
        sig["node_sets"].append({
            "nodes": ns.get("nodes_provisioned"), "method": ns.get("power_method"),
            "cpu": [(c.get("cpu") or {}).get("count_per_node"), ((c.get("cpu") or {}).get("tdp_per_unit") or {}).get("value_w")],
            "acc": [(c.get("accelerator") or {}).get("count_per_node"), ((c.get("accelerator") or {}).get("tdp_per_unit") or {}).get("value_w")],
            "scale_up": [su.get("method"), su.get("aggregate_bandwidth_tbps"), (su.get("energy_per_bit_pj") or {}).get("value_pj")],
            "published_kw": (ns.get("published_power") or {}).get("value_kw")})
    return sig


def rated_kw_component_sum(k):
    sig = power_signature(k)
    f = F_LIQ if sig["cooling"] == "liquid" else F_AIR
    tot = 0.0
    for ns in sig["node_sets"]:
        if ns["method"] != "component_sum":
            return None
        cpu = ns["cpu"][0] * ns["cpu"][1]
        acc = ns["acc"][0] * ns["acc"][1]
        su = ns["scale_up"][1] * 8 * ns["scale_up"][2] if ns["scale_up"][0] == "bandwidth_estimate" else 0.0
        tot += (cpu + acc + su) * ns["nodes"] * (1 + f)
    return tot / 1000


# ------------------------------------------------------------------ cohort dates (assumed schedule rule)
def cohort_date(label):
    y, m, c = re.match(r"(\d{4})-(\d{2})-(C[01])", label).groups()
    d = dt.date(int(y), int(m), 1)
    while d.weekday() != 2:           # Wednesday
        d += dt.timedelta(days=1)
    return d + dt.timedelta(days=14 if c == "C1" else 0)


put("cohort_dates", {c: cohort_date(c).isoformat() for c in COHORTS}, "assumed",
    formula="C0 = first Wednesday, C1 = third Wednesday of the cohort month (cohort schedule as Section IV-D reads the rules)")


def run_window(k):
    ts = sorted(p["started"] for p in CURVES[k] if p["started"] is not None)
    if not ts:
        return None
    med = ts[len(ts) // 2] if len(ts) % 2 else ts[len(ts) // 2 - 1] + (ts[len(ts) // 2] - ts[len(ts) // 2 - 1]) / 2
    return {"first": ts[0].isoformat(), "last": ts[-1].isoformat(), "median": med.isoformat(), "n": len(ts), "_med": med}


# ------------------------------------------------------------------ 3. same-hardware families
def hw_key(k):
    p = CURVES[k][0]
    return (k[1], p["model"], p["acc_model"], p["acc_mem"], p["acc_per_node"], p["nodes"], p["host_cpu"])


fam = {}
for k in CURVES:
    fam.setdefault(hw_key(k), []).append(k)
FAMS = {hk: v for hk, v in fam.items() if len(v) > 1}
put("same_hardware_families_found", [{"submitter": ANON[hk[0]], "model": hk[1], "hardware": hw_label(CURVES[v[0]][0]),
                                      "curves": len(v), "cohorts": sorted({x[0] for x in v})} for hk, v in sorted(FAMS.items())],
    "count", formula="curves sharing submitter, model, accelerator model, accelerator memory, accelerators per node, node count, host processor")


def stack_label(k):
    """Short neutral stack description from the published serving_framework / system name (no product names)."""
    p = CURVES[k][0]
    fw = p["fw"] or ""
    m = re.search(r"v?(\d+\.\d+\.\d+)", fw)
    ver = m.group(1) if m else None
    sysn = k[3]
    if "stock" in sysn.lower() or "no patches" in fw.lower():
        return "stock framework build, no patches"
    if "sparseMLA" in sysn:
        return "+ MoE and sparse-attention kernels"
    if "MoE_kernels" in sysn:
        return "+ MoE kernels"
    if "custom patch" in fw:
        return "framework %s + custom patch" % ver
    return "framework %s" % ver


def settings_diff(ka, kb):
    """Declared settings that differ between two curves, per shared concurrency."""
    A = {p["conc"]: p for p in CURVES[ka]}
    B = {p["conc"]: p for p in CURVES[kb]}
    fields = ["fw", "cfg", "spec_k", "precision", "dataset_path", "n_traj", "sampling", "seeds", "acc_model", "acc_mem"]
    diff = {}
    for c in sorted(set(A) & set(B)):
        for f in fields:
            if A[c][f] != B[c][f]:
                diff.setdefault(f, []).append(c)
    return diff


COSMETIC = {"port", "host", "docker_args", "gpus", "replica", "served-model-name", "PYTHONUNBUFFERED", "ROCR_VISIBLE_DEVICES",
            "AITER_TRITON_LOG_LEVEL", "disable-uvicorn-access-log", "VLLM_ENGINE_READY_TIMEOUT_S", "name", "model_label", "tag",
            "bench_size", "scenario", "target_concurrency", "bench_mode", "patch_num", "profile", "no_flag", "repro",
            "cudagraph-metrics", "/models/DeepSeek-V4.1-Flash", "OMP_NUM_THREADS", "SAFETENSORS_FAST_GPU"}


def server_flags(pdir):
    """Flattened server launch settings of one point from server_configs/server_config_resolved.yaml (either the
    vllm_config.{env,fixed_params} layout or the replicas[0].{env,vllm_args,image} layout); cosmetic keys dropped."""
    p = os.path.join(pdir, "server_configs", "server_config_resolved.yaml")
    if not os.path.exists(p):
        return None
    y = yload(p) or {}
    flat = {}
    if "vllm_config" in y:
        vc = y["vllm_config"] or {}
        for sec in ("env", "fixed_params"):
            for k, v in (vc.get(sec) or {}).items():
                flat[k] = json.dumps(v, sort_keys=True)
        if (y.get("launch") or {}).get("vllm_pin"):
            flat["vllm_pin"] = str(y["launch"]["vllm_pin"])
    elif "replicas" in y:
        r0 = (y["replicas"] or [{}])[0]
        for sec in ("env", "vllm_args"):
            for k, v in (r0.get(sec) or {}).items():
                flat[k] = json.dumps(v, sort_keys=True)
        flat["image"] = str(r0.get("image"))
    return {k: v for k, v in flat.items() if k not in COSMETIC}


def flag_diff(ka, kb):
    A = {p["conc"]: server_flags(p["pdir"]) for p in CURVES[ka]}
    B = {p["conc"]: server_flags(p["pdir"]) for p in CURVES[kb]}
    out = {}
    for c in sorted(set(A) & set(B)):
        if A[c] is None or B[c] is None:
            continue
        for f in sorted(set(A[c]) | set(B[c])):
            if A[c].get(f) != B[c].get(f):
                out.setdefault(f, []).append(c)
    return out


def warmup_requests(k):
    out = set()
    for p in CURVES[k]:
        py = os.path.join(p["pdir"], "point.yaml")
        w = (yload(py) or {}).get("warmup") if os.path.exists(py) else None
        out.add((w or {}).get("requests_issued"))
    return sorted(out, key=lambda v: (v is None, v))


PAIRS = {}
FAMILY_OUT = []
for hk, ks in sorted(FAMS.items()):
    ks = sorted(ks, key=lambda k: run_window(k)["_med"])
    base = ks[0]
    fam_out = {"submitter": ANON[hk[0]], "model": hk[1], "hardware": hw_label(CURVES[base][0]),
               "accelerators": (CURVES[base][0]["acc_per_node"] or 0) * (CURVES[base][0]["nodes"] or 0),
               "order_rule": "median client start time of the curve's points", "curves": []}
    for k in ks:
        rw = run_window(k)
        pk = peak(k)
        eng = sorted({engaged_from_cfg(p) for p in CURVES[k]}, key=lambda v: (v is None, v))
        fam_out["curves"].append({
            "id": curve_id(k), "cohort": k[0], "stack": stack_label(k), "points": len(CURVES[k]),
            "concurrencies": [p["conc"] for p in CURVES[k]],
            "serving_framework": CURVES[k][0]["fw"],
            "layouts": sorted({str(p["cfg"]) for p in CURVES[k]}),
            "drafter_lengths": sorted({p["spec_k"] for p in CURVES[k] if p["spec_k"] is not None}),
            "engaged_accelerators": eng,
            "hosts": sorted({p["host"] for p in CURVES[k] if p["host"]}),
            "run_first": rw["first"], "run_last": rw["last"], "run_median": rw["median"],
            "target_cohorts": sorted({str(p["target_cohort"]) for p in CURVES[k]}),
            "peak_tps": pk[1], "peak_conc": pk[2], "peak_e2e": pk[0],
            "max_e2e": max(p["e2e"] for p in CURVES[k]),
            "inline_accuracy_min": min(p["acc_inline"] for p in CURVES[k] if p["acc_inline"] is not None),
            "inline_accuracy_max": max(p["acc_inline"] for p in CURVES[k] if p["acc_inline"] is not None),
            "swe_bench_scores": sorted({p["acc_swe"] for p in CURVES[k] if p["acc_swe"] is not None}),
            "osl_mean_min": min(p["osl_mean"] for p in CURVES[k]), "osl_mean_max": max(p["osl_mean"] for p in CURVES[k]),
            "failed_samples": sum(p["n_failed"] or 0 for p in CURVES[k]),
            "official_dataset_sha_in_package": package_has_official_sha(k),
            "rated_kw": rated_kw_component_sum(k),
            "points_xy": [[p["e2e"], p["tps"], p["conc"]] for p in CURVES[k]],
        })
    sigs = {json.dumps(power_signature(k), sort_keys=True) for k in ks}
    fam_out["rated_power_identical"] = len(sigs) == 1
    for k in ks[1:]:
        A = {p["conc"]: p for p in CURVES[base]}
        B = {p["conc"]: p for p in CURVES[k]}
        shared = sorted(set(A) & set(B))
        per_c = [{"conc": c, "tps_ratio": B[c]["tps"] / A[c]["tps"], "e2e_ratio": B[c]["e2e"] / A[c]["e2e"],
                  "same_layout": A[c]["cfg"] == B[c]["cfg"]} for c in shared]
        m = matched(base, k)
        pa, pb = peak(base), peak(k)
        rwa, rwb = run_window(base), run_window(k)
        pid = "%s -> %s" % (curve_id(base), curve_id(k))
        PAIRS[pid] = {
            "family": "%s | %s | %s" % (ANON[hk[0]], hw_label(CURVES[base][0]), hk[1]),
            "baseline": curve_id(base), "later": curve_id(k),
            "baseline_stack": stack_label(base), "later_stack": stack_label(k),
            "peak_ratio": pb[1] / pa[1],
            "shared_concurrencies": shared,
            "per_concurrency": per_c,
            "points_dominating": sum(1 for r in per_c if r["tps_ratio"] >= 1 and r["e2e_ratio"] >= 1),
            "conc_tps_ratio_min": min(r["tps_ratio"] for r in per_c), "conc_tps_ratio_max": max(r["tps_ratio"] for r in per_c),
            "conc_e2e_ratio_min": min(r["e2e_ratio"] for r in per_c), "conc_e2e_ratio_max": max(r["e2e_ratio"] for r in per_c),
            "matched_e2e": {kk: vv for kk, vv in m.items() if kk not in ("frontier_a", "frontier_b")},
            "settings_differing_at_shared_conc": settings_diff(base, k),
            "server_flags_differing_at_shared_conc": flag_diff(base, k),
            "warmup_requests": [warmup_requests(base), warmup_requests(k)],
            "trajectories_issued": [sorted({p["n_traj"] for p in CURVES[base]}), sorted({p["n_traj"] for p in CURVES[k]})],
            "run_gap_days_median": (rwb["_med"] - rwa["_med"]).total_seconds() / 86400.0,
            "cohort_gap_days": (cohort_date(k[0]) - cohort_date(base[0])).days,
            "same_cohort": k[0] == base[0],
            "rated_power_identical": len({json.dumps(power_signature(x), sort_keys=True) for x in (base, k)}) == 1,
        }
    FAMILY_OUT.append(fam_out)

put("families", FAMILY_OUT, "measured+derived",
    formula="per curve: peak = max tps; max_e2e = max e2e_avg_interactivity; accuracy and output length as published",
    note="tps, e2e, accuracy, output length are measured (published); ratios, peaks, run medians derived")
put("pairs", PAIRS, "derived",
    formula="peak_ratio = max tps(later)/max tps(baseline); matched_e2e grid = 64 log-spaced E2E rates over the shared "
            "frontier range, T(x) by log-log linear interpolation between frontier points; step = best later frontier "
            "throughput at E2E >= a baseline frontier point's, over that point's throughput")

# ------------------------------------------------------------------ headline keys for the write-up
def fam_by(hw):
    for f in FAMILY_OUT:
        if f["hardware"] == hw:
            return f
    raise KeyError(hw)


def pair_by(hw, later_stack):
    for pid, v in PAIRS.items():
        if hw in v["family"] and v["later_stack"] == later_stack:
            return v
    raise KeyError((hw, later_stack))


H3 = "HBM3 eight-accelerator server"
H3E = "HBM3e eight-accelerator server"
f3, f3e = fam_by(H3), fam_by(H3E)
assert len(f3["curves"]) == 3 and len(f3e["curves"]) == 3, (len(f3["curves"]), len(f3e["curves"]))
put("hbm3_family_cohorts", sorted({c["cohort"] for c in f3["curves"]}), "metadata")
put("hbm3e_family_cohorts", sorted({c["cohort"] for c in f3e["curves"]}), "metadata")
put("family_submitters", sorted({f3["submitter"], f3e["submitter"]}), "metadata")
put("hbm3_hosts", sorted({h for c in f3["curves"] for h in c["hosts"]}), "metadata")
put("hbm3e_hosts", sorted({h for c in f3e["curves"] for h in c["hosts"]}), "metadata")

p3_moe = pair_by(H3, "+ MoE kernels")
p3_all = pair_by(H3, "+ MoE and sparse-attention kernels")
s3e = [c["stack"] for c in f3e["curves"]]
p3e_v = pair_by(H3E, s3e[1])
p3e_opt = pair_by(H3E, s3e[2])
put("hbm3e_stack_order", s3e, "metadata")
put("hbm3_stack_order", [c["stack"] for c in f3["curves"]], "metadata")

for name, pr in (("hbm3_moe", p3_moe), ("hbm3_all", p3_all), ("hbm3e_upgrade", p3e_v), ("hbm3e_opt", p3e_opt)):
    me = pr["matched_e2e"]
    put(name + "_peak_ratio", pr["peak_ratio"], "derived")
    put(name + "_matched_geomean", me["grid_geomean"], "derived")
    put(name + "_matched_min", me["grid_min"], "derived")
    put(name + "_matched_max", me["grid_max"], "derived")
    put(name + "_matched_range", me["shared_range"], "derived")
    put(name + "_step_min", me["step_min"], "derived")
    put(name + "_step_max", me["step_max"], "derived")
    put(name + "_dominating_points", [pr["points_dominating"], len(pr["shared_concurrencies"])], "count")
    put(name + "_conc_e2e_ratio_min", pr["conc_e2e_ratio_min"], "derived")
    put(name + "_conc_e2e_ratio_max", pr["conc_e2e_ratio_max"], "derived")
    put(name + "_run_gap_days", pr["run_gap_days_median"], "derived")
    put(name + "_cohort_gap_days", pr["cohort_gap_days"], "derived")
    put(name + "_settings_differing", sorted(pr["settings_differing_at_shared_conc"]), "metadata")
    put(name + "_server_flags_differing", sorted(pr["server_flags_differing_at_shared_conc"]), "metadata")

put("hbm3_baseline_peak_tps", f3["curves"][0]["peak_tps"], "measured")
put("hbm3_best_peak_tps", f3["curves"][2]["peak_tps"], "measured")
put("hbm3e_baseline_peak_tps", f3e["curves"][0]["peak_tps"], "measured")
put("hbm3e_best_peak_tps", f3e["curves"][2]["peak_tps"], "measured")
put("hbm3_run_first", f3["curves"][0]["run_first"], "measured")
put("hbm3_run_last", max(c["run_last"] for c in f3["curves"]), "measured")
put("hbm3_run_span_days", (dt.datetime.fromisoformat(max(c["run_last"] for c in f3["curves"]))
                           - dt.datetime.fromisoformat(f3["curves"][0]["run_first"])).total_seconds() / 86400.0, "derived")
put("hbm3e_baseline_run_median", f3e["curves"][0]["run_median"], "measured")
put("hbm3e_later_run_median", f3e["curves"][1]["run_median"], "measured")
put("rated_power_identical_within_families", [f3["rated_power_identical"], f3e["rated_power_identical"]], "derived",
    note="identical cooling, node count, component counts and TDPs, scale-up estimate: the provisioned rating is the same, "
         "so throughput per provisioned kilowatt moves by the same ratios")
put("hbm3_rated_kw", f3["curves"][0]["rated_kw"], "derived")
put("hbm3e_rated_kw", f3e["curves"][0]["rated_kw"], "derived")

acc_all = [c for f in (f3, f3e) for c in f["curves"]]
put("family_inline_accuracy_min", min(c["inline_accuracy_min"] for c in acc_all), "measured")
put("family_inline_accuracy_max", max(c["inline_accuracy_max"] for c in acc_all), "measured")
put("family_osl_mean_min", min(c["osl_mean_min"] for c in acc_all), "measured")
put("family_osl_mean_max", max(c["osl_mean_max"] for c in acc_all), "measured")
put("family_failed_samples", sum(c["failed_samples"] for c in acc_all), "measured")
put("family_official_sha_all", all(c["official_dataset_sha_in_package"] for c in acc_all), "derived")

# cross-server: best HBM3 stack vs first HBM3e curve, and later HBM3e vs best HBM3 (same submitter, model, dataset)
x1 = matched([k for k in CURVES if curve_id(k) == f3e["curves"][0]["id"]][0],
             [k for k in CURVES if curve_id(k) == f3["curves"][2]["id"]][0])
x0 = matched([k for k in CURVES if curve_id(k) == f3e["curves"][0]["id"]][0],
             [k for k in CURVES if curve_id(k) == f3["curves"][0]["id"]][0])
x2 = matched([k for k in CURVES if curve_id(k) == f3["curves"][2]["id"]][0],
             [k for k in CURVES if curve_id(k) == f3e["curves"][2]["id"]][0])
put("cross_hbm3stock_over_hbm3efirst", {k: x0[k] for k in ("grid_min", "grid_max", "grid_geomean", "shared_range")}, "derived")
put("cross_hbm3best_over_hbm3efirst", {k: x1[k] for k in ("grid_min", "grid_max", "grid_geomean", "shared_range")}, "derived")
put("cross_hbm3elast_over_hbm3best", {k: x2[k] for k in ("grid_min", "grid_max", "grid_geomean", "shared_range")}, "derived")

# ------------------------------------------------------------------ 5. same-stack control pairs
def fw_norm(s):
    return re.sub(r"\s*\(.*\)\s*$", "", s or "").strip()


ctrl = {}
ks = sorted(CURVES)
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        pa, pb = CURVES[a][0], CURVES[b][0]
        if a[1] == b[1] or pa["model"] != pb["model"] or pa["acc_model"] != pb["acc_model"]:
            continue
        if (pa["acc_per_node"] or 0) * (pa["nodes"] or 0) != (pb["acc_per_node"] or 0) * (pb["nodes"] or 0):
            continue
        if fw_norm(pa["fw"]) != fw_norm(pb["fw"]):
            continue
        sha_ok = package_has_official_sha(a) and package_has_official_sha(b)
        m = matched(a, b)
        ctrl["%s  vs  %s" % (curve_id(a), curve_id(b))] = {
            "serving_framework": fw_norm(pa["fw"]), "official_sha_both": sha_ok,
            "max_fold": max(m["grid_max"], 1 / m["grid_min"]) if m["shared_range"] else None,
            "geomean_fold": math.exp(abs(math.log(m["grid_geomean"]))) if m["shared_range"] else None,
            "shared_range": m["shared_range"], "peak_ratio": peak(b)[1] / peak(a)[1]}
put("control_pairs", ctrl, "derived",
    formula="different submitters, same model, accelerator model and count, same serving_framework string with any trailing "
            "parenthetical removed; fold = max(R, 1/R) of the log-log interpolated ratio over the shared E2E range")
ok = [v for v in ctrl.values() if v["official_sha_both"] and v["max_fold"] is not None]
put("control_pairs_used", len(ok), "count", note="pairs where both packages carry the official dataset SHA-256")
put("control_pairs_found", len(ctrl), "count")
put("control_max_fold", max(v["max_fold"] for v in ok), "derived")
put("control_geomean_fold_max", max(v["geomean_fold"] for v in ok), "derived")

# ------------------------------------------------------------------ 6. same submitter/model/accelerator, different count
def engaged_nvidia_src(k, p):
    """Engaged accelerators of one point from the package's per-point launch config (SLURM_NODES x per node)."""
    cfgs = glob.glob(os.path.join(TREE, k[0], k[1], k[2], "src", "*", "configs", "*", "point_%d" % p["conc"], "*_config.yaml"))
    if len(cfgs) != 1:
        return None
    v = yload(cfgs[0]).get("variables") or {}
    if "SLURM_NODES" not in v:
        return None
    return int(v["SLURM_NODES"]["value"]) * int(p["acc_per_node"])


scale = {}
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        pa, pb = CURVES[a][0], CURVES[b][0]
        if a[1] != b[1] or pa["model"] != pb["model"] or pa["acc_model"] != pb["acc_model"]:
            continue
        na = (pa["acc_per_node"] or 0) * (pa["nodes"] or 0)
        nb = (pb["acc_per_node"] or 0) * (pb["nodes"] or 0)
        if na == nb:
            continue
        ea = {p["conc"]: (engaged_nvidia_src(a, p) or na) for p in CURVES[a]}
        eb = {p["conc"]: (engaged_nvidia_src(b, p) or nb) for p in CURVES[b]}
        src_a = sum(1 for p in CURVES[a] if engaged_nvidia_src(a, p))
        src_b = sum(1 for p in CURVES[b] if engaged_nvidia_src(b, p))
        m = matched(a, b, per_acc_a=lambda p: ea[p["conc"]], per_acc_b=lambda p: eb[p["conc"]])
        scale["%s  vs  %s" % (curve_id(a), curve_id(b))] = {
            "accelerators_provisioned": [na, nb], "engaged_a": sorted(set(ea.values())), "engaged_b": sorted(set(eb.values())),
            "serving_framework": [pa["fw"], pb["fw"]],
            "peak_per_engaged_ratio": peak(b, lambda p: eb[p["conc"]])[1] / peak(a, lambda p: ea[p["conc"]])[1],
            "matched_per_engaged": {kk: m.get(kk) for kk in ("grid_min", "grid_max", "grid_geomean", "shared_range", "targets")},
            "cohorts": [a[0], b[0]],
            "engaged_from_launch_config_points": [src_a, src_b],
            "engaged_rule": "SLURM_NODES x accelerators per node from src/*/configs/*/point_<c>/*_config.yaml; else provisioned"}
put("scale_changed_pairs", scale, "derived",
    note="software, deployment and scale change together; reported per engaged accelerator and kept out of the software claim")

# ------------------------------------------------------------------ figure series
FIG = {"families": []}
for f in (f3, f3e):
    FIG["families"].append({"hardware": f["hardware"], "submitter": f["submitter"],
                            "curves": [{"stack": c["stack"], "cohort": c["cohort"], "run_median": c["run_median"][:10],
                                        "points": c["points_xy"]} for c in f["curves"]]})
FIG["ratios"] = []
for f, prs in ((f3, (p3_moe, p3_all)), (f3e, (p3e_v, p3e_opt))):
    for pr in prs:
        me = pr["matched_e2e"]
        FIG["ratios"].append({"hardware": f["hardware"], "later_stack": pr["later_stack"], "cohort": pr["later"].split(" | ")[3],
                              "x": me["grid_x"], "ratio": me["grid_ratio"],
                              "step": [[s["x_a"], s["ratio"]] for s in me["step"]]})
put("fig_series", FIG, "derived", note="what plot.py draws; it computes nothing")

def v(k):
    return RES[k]["value"]


_stepmins = {n: v(n + "_step_min") for n in ("hbm3_moe", "hbm3_all", "hbm3e_upgrade", "hbm3e_opt")}
_ctrl = v("control_max_fold")
put("matched_min_over_later_curves", min(v(n + "_matched_min") for n in _stepmins), "derived",
    note="smallest matched-rate gain of the four later curves (extrema over the grid and frontier breakpoints)")
_below = {}
for _pid, _pr in PAIRS.items():
    for _s in _pr["matched_e2e"]["step"]:
        if _s["ratio"] <= _ctrl:
            _below.setdefault(_pr["later_stack"], []).append(round(_s["ratio"], 4))
_gridmins_below = [n for n in _stepmins if v(n + "_matched_min") <= _ctrl]
put("step_ratios_within_control_spread", _below, "derived",
    note="measured-point step ratios at or below the same-stack control fold, by later stack")
put("matched_grid_mins_within_control_spread", _gridmins_below, "derived")
put("family_counts", dict(families=len(v("same_hardware_families_found")),
                         curves=sum(f["curves"] for f in v("same_hardware_families_found"))), "count")
put("step_min_range", [min(_stepmins.values()), max(_stepmins.values())], "derived",
    note="lowest and highest of the four pairs' smallest step ratio")
put("step_ratio_counts", dict(within_control=sum(len(x) for x in _below.values()),
                              total=sum(len(pr["matched_e2e"]["step"]) for pr in PAIRS.values())), "derived")
put("hbm3e_upgrade_flag_diff_points",
    len(p3e_v["server_flags_differing_at_shared_conc"].get("gpu-memory-utilization", [])), "derived",
    note="shared concurrencies at which the newer HBM3e release's server flags also change the memory reservation")
put("hbm3e_opt_k_change_first_conc", min(p3e_opt["settings_differing_at_shared_conc"]["spec_k"]), "derived")

# ------------------------------------------------------------------ manifest
inputs = sorted({os.path.relpath(os.path.join(p["pdir"], f), ROOT) for p in POINTS
                 for f in ("result_summary.json", "system_desc.json") })
manifest = {
    "script": os.path.relpath(__file__, ROOT), "script_sha256": sha256(__file__),
    "python": sys.version.split()[0], "numpy": np.__version__,
    "command": "python -I artifact/analyses/software/analysis.py",
    "inputs_n": len(inputs),
    "inputs_sha256_of_sorted_hashes": hashlib.sha256("".join(sha256(os.path.join(ROOT, f)) for f in inputs).encode()).hexdigest(),
    "readme_sha256": sha256(README), "rules_sha256": sha256(RULES),
}
with open(OUT, "w") as f:
    json.dump({"manifest": manifest, "results": RES}, f, indent=1, default=str)
print("wrote", OUT, len(RES), "keys")

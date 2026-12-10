#!/usr/bin/env python3
"""Section 5b unit: units of work, context, memory tiers, power, and concentration in Endpoints v1.0.

Reads only data/raw (read-only) and writes results.json next to this script.

E3  Two models (a 35B MoE and a larger MoE) served on the same 4-accelerator node with the same
    dataset file: tokens/s and turns/s at matched concurrency, SWE-bench score from the
    submitter's harness, and output tokens per turn.
E4  How many multi-turn (tool-call) points measure input length, and the measured range.
E6  Host-DRAM KV tier reserved in the declared worker configurations of the largest MoE.
E7  Rated (not measured) power: methods, the same tray rated two ways, per-point power files.
E8  Accelerator-vendor concentration and cross-submitter curve pairs at matched concurrency.
OBS What the v1.0 record still cannot observe (counts that support the closing list).
FIG Per-point series for Fig. 7.

One scoring path: every point uses the same throughput (output_sequence_lengths.total / duration),
the same turn rate (result_summary qps = completed samples / duration, checked below), and the
same output tokens per turn (output_sequence_lengths.avg). Hand-written content: the curve choices
for E3 and Fig. 7 (fixed by the authors' plan, section 3 E3 and section 4 Fig. 7), the concurrency
window 32-512 (the memo's matched range), the regexes, and the neutral display labels.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import glob
import hashlib
import json
import os
import platform
import re
import statistics as st
from datetime import datetime, timezone

import pandas as pd
import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
V10 = RAW + "endpoints/endpoints_results_v1.0/"
INPUTS = {
    "endpoints_v1.0_public": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "endpoints_v1.0_system_power": "endpoints/endpoints_v1.0_system_power.json",
    "endpoints_rules": "endpoints/endpoints_policies_endpoints_rules.md",
    "agentic_readme": "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
}

# Curve choices fixed by MEMO.md (E3, Fig. 7) before this script ran.
E3_CURVES = {
    # (submitter, model) -> v1.0 curve key cohort|submitter|package
    ("NVIDIA", "qwen3_6-35b-a3b"): "2026-11-C0|NVIDIA|1.0.0.qwen3_6-35b-a3b.agentic_coding.1",
    ("NVIDIA", "deepseek-v4_1-flash"): "2026-11-C0|NVIDIA|1.0.0.deepseek-v4_1-flash.mlperf_agentic_inference_dataset.1",
    ("Google", "qwen3_6-35b-a3b"): "2026-11-C0|Google|1.0.0.qwen3_6-35b-a3b.mlperf_agentic_inference_dataset.1",
    ("Google", "deepseek-v4_1-flash"): "2026-11-C0|Google|1.0.0.deepseek-v4_1-flash.mlperf_agentic_inference_dataset.2",
}
E3_PRIMARY_SUB = "NVIDIA"  # the memo's matched-concurrency ratios use this submitter's two curves
CONC_LO, CONC_HI = 32, 512
ANON_EXPECTED = {"NVIDIA": "Sub-A", "Google": "Sub-C", "Intel": "Sub-D", "Krai": "Sub-B", "org": "Sub-E", "Azure": "Sub-F"}

FILES_READ = []


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return json.load(f)


def yload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return yaml.safe_load(f)


def tread(p):
    FILES_READ.append(p)
    with open(p, errors="ignore") as f:
        return f.read()


R = {}


def put(key, value, kind, **kw):
    assert key not in R, key
    R[key] = dict(value=value, kind=kind, **kw)


def spearman(x, y):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den


# ---------------------------------------------------------------- Part A: v1.0 points from the tree
P = []
for f in sorted(glob.glob(V10 + "*/*/*/results/*/*/*/result_summary.json")):
    rel = os.path.relpath(f, V10).split("/")
    cohort, sub, pkg, system, model, point = rel[0], rel[1], rel[2], rel[4], rel[5], rel[6]
    d = os.path.dirname(f)
    rs = jload(f)
    py = yload(os.path.join(d, "point.yaml"))
    acc = jload(os.path.join(d, "accuracy_results.json")) if os.path.exists(os.path.join(d, "accuracy_results.json")) else None
    cfg = yload(os.path.join(d, "config.yaml")) if os.path.exists(os.path.join(d, "config.yaml")) else None
    osl = rs.get("output_sequence_lengths") or {}
    isl = rs.get("input_sequence_lengths") or {}
    dur_s = rs["duration_ns"] / 1e9
    P.append(dict(
        curve=f"{cohort}|{sub}|{pkg}", cohort=cohort, sub=sub, pkg=pkg, system=system, model=model, point=point,
        pdir=d, conc=py.get("concurrency"), py=py, acc=acc, cfg=cfg, dur_s=dur_s,
        tok_s=osl.get("total") / dur_s if osl.get("total") else None, tps_rep=rs.get("tps"),
        qps=rs.get("qps"), n_completed=rs.get("n_samples_completed"),
        osl_avg=osl.get("avg"), osl_total=osl.get("total"), isl_avg=isl.get("avg"),
        tool_calls=(rs.get("finish_reason_counts") or {}).get("tool_calls", 0) or 0,
        rs_path=os.path.relpath(f, RAW)))
curves = sorted({p["curve"] for p in P})
put("n_points_v10", len(P), "count", source="endpoints_results_v1.0/*/*/*/results/*/*/*/result_summary.json")
put("n_curves_v10", len(curves), "count", note="curve = (cohort, submitter, package)")

# throughput path checks
err_tps = max(abs(p["tok_s"] - p["tps_rep"]) / p["tps_rep"] for p in P if p["tps_rep"])
put("check_reported_vs_derived_tps_max_rel_err", err_tps, "derived", N=len(P),
    note="result_summary 'tps' vs output_sequence_lengths.total / duration")
err_qps = max(abs(p["n_completed"] / p["dur_s"] - p["qps"]) / p["qps"] for p in P if p["qps"])
put("check_qps_equals_completed_over_duration_max_rel_err", err_qps, "derived", N=len(P),
    note="result_summary qps vs n_samples_completed / duration; qps is the completed-sample (turn) rate")
err_tpt = max(abs(p["osl_total"] / p["n_completed"] - p["osl_avg"]) / p["osl_avg"] for p in P
              if p["osl_avg"] and p["n_completed"])
put("check_osl_avg_equals_total_over_completed_max_rel_err", err_tpt, "derived", N=len(P),
    note="output_sequence_lengths.avg vs total / n_samples_completed; tokens/s = turns/s x tokens/turn")

# public CSV for curve metadata
csv = pd.read_csv(RAW + INPUTS["endpoints_v1.0_public"])
csv["curve"] = csv.cohort + "|" + csv.submitter + "|" + csv.submission_package
assert set(csv.curve) == set(curves), "CSV and tree disagree on curves"
cmeta = csv.groupby("curve").agg(sub=("submitter", "first"), model=("model", "first"),
                                 acc=("accelerator_model", "first"), ta=("total_accelerators", "first"),
                                 cohort=("cohort", "first"), n=("point", "size"))
sc = cmeta.groupby("sub").agg(nc=("cohort", "size"), fc=("cohort", "min"))
order = sorted(sc.index, key=lambda s: (-sc.loc[s, "nc"], sc.loc[s, "fc"], s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
assert ANON == ANON_EXPECTED, ANON
put("submitter_anonymization", ANON, "metadata",
    note="audit only; the paper prints Sub-X. Rule: most curves first, then earliest cohort, then name "
         "(same rule as analysis/endpoints and analysis/findings-curves)")

# model labels from raw README text (no hand-typed sizes)
readme = tread(RAW + INPUTS["agentic_readme"])
mrows = {}
for line in readme.splitlines():
    m = re.match(r"\|\s*(Kimi K3|Qwen3\.6-35B-A3B|DeepSeek-V4\.1-Flash)\s*\|\s*([^|]+)\|\s*([^|]+)\|", line)
    if m:
        mrows[m.group(1)] = m.group(3).strip()


def param_b(s):
    m = re.match(r"([\d.]+)\s*([BT])", s)
    return float(m.group(1)) * (1000 if m.group(2) == "T" else 1)


qw, ds = mrows["Qwen3.6-35B-A3B"], mrows["DeepSeek-V4.1-Flash"]
LABEL = {"qwen3_6-35b-a3b": "%dB MoE (%dB active)" % (param_b(qw), param_b(qw.split("/")[1].strip())),
         "deepseek-v4_1-flash": "%dB MoE" % param_b(ds),
         "kimi-k3": "largest MoE"}
put("model_labels", LABEL, "metadata", source=INPUTS["agentic_readme"] + " Supported Models table",
    note="raw strings: %r; the largest model's size is not printed (memo section 5)" %
         {"Qwen3.6-35B-A3B": qw, "DeepSeek-V4.1-Flash": ds})

# ---------------------------------------------------------------- Part B: E3 unit of work
byc = collections.defaultdict(list)
for p in P:
    byc[p["curve"]].append(p)
for k in E3_CURVES.values():
    assert k in byc, k
    byc[k].sort(key=lambda p: p["conc"])

# same node: same accelerator string, 4 accelerators, 1 node used at every point
e3_meta = {}
for (s, m), k in E3_CURVES.items():
    nu = set()
    for p in byc[k]:
        n = p["py"].get("nodes_used")
        nu.add(sum(x.get("nodes", 0) for x in n) if isinstance(n, list) else n)
    e3_meta[ANON[s] + "|" + LABEL[m]] = dict(accelerator=cmeta.loc[k, "acc"], total_accelerators=float(cmeta.loc[k, "ta"]),
                                              nodes_used=sorted(map(str, nu)), n_points=len(byc[k]),
                                              concurrencies=[p["conc"] for p in byc[k]])
assert len({v["accelerator"] for v in e3_meta.values()}) == 1
assert {v["total_accelerators"] for v in e3_meta.values()} == {4.0}
put("e3_curves", e3_meta, "metadata", note="accelerator string is audit-only; paper says 'the same 4-accelerator node'. "
    "nodes_used 'None' means point.yaml omits the field (Sub-C); see e3_rated_power_declared for its node count")

# dataset identity: SHA-256 declared by each package
sha_re = re.compile(r"[0-9a-f]{64}")
ds_sha = {}
k = E3_CURVES[("NVIDIA", "qwen3_6-35b-a3b")]
dep = glob.glob(V10 + k.replace("|", "/") + "/src/*/configs/dependencies.json")
assert len(dep) == 1
ds_sha["Sub-A|" + LABEL["qwen3_6-35b-a3b"]] = dict(sha256=jload(dep[0])["variables"]["DATASET_SHA256"]["value"],
                                                   file=os.path.relpath(dep[0], RAW), field="DATASET_SHA256")
k = E3_CURVES[("NVIDIA", "deepseek-v4_1-flash")]
dm = V10 + k.replace("|", "/") + "/docs/dataset.md"
mm = re.search(r"Its SHA-256 must be `([0-9a-f]{64})`", tread(dm))
ds_sha["Sub-A|" + LABEL["deepseek-v4_1-flash"]] = dict(sha256=mm.group(1), file=os.path.relpath(dm, RAW),
                                                       field="'Its SHA-256 must be'")
for m in ("qwen3_6-35b-a3b", "deepseek-v4_1-flash"):
    k = E3_CURVES[("Google", m)]
    hs = set()
    for p in byc[k]:
        txt = str(p["py"].get("dataset_name", "")) + " " + str(p["py"].get("dataset", ""))
        hs |= set(sha_re.findall(txt))
    if not hs:  # fall back to any 64-hex in point.yaml next to the word sha256
        for p in byc[k]:
            hs |= set(re.findall(r"sha256\s+([0-9a-f]{64})", tread(os.path.join(p["pdir"], "point.yaml"))))
    assert len(hs) == 1, (k, hs)
    ds_sha["Sub-C|" + LABEL[m]] = dict(sha256=hs.pop(), file="point.yaml of each point", field="dataset_name text")
put("e3_dataset_sha256_by_curve", ds_sha, "metadata")

# declared serving recipe of each E3 curve (point.yaml and config.yaml); same model != same recipe
recipe = {}
for (s_, m), k in E3_CURVES.items():
    seen = set()
    for p in byc[k]:
        sd = p["py"].get("speculative_decoding") or {}
        sp = sd.get("params") or sd.get("vllm_speculative_config") or {}
        ctk = ((p["cfg"] or {}).get("model_params") or {}).get("chat_template_kwargs") or {}
        seen.add(json.dumps(dict(model_precision=p["py"].get("model_precision"),
                                 spec_method=(sp.get("method") or sd.get("method")),
                                 spec_num_tokens=sp.get("num_speculative_tokens"),
                                 chat_template_kwargs=ctk), sort_keys=True))
    assert len(seen) == 1, (k, seen)
    recipe[ANON[s_] + "|" + LABEL[m]] = json.loads(seen.pop())
put("e3_declared_recipe", recipe, "metadata",
    source="point.yaml model_precision and speculative_decoding; config.yaml model_params.chat_template_kwargs",
    note="declared, constant across every point of each curve. The two models differ in recipe as well as weights: "
         "precision, speculative-decoding method and draft length, and the larger model's chat template asks for "
         "thinking with maximum reasoning effort")
put("e3_larger_model_reasoning_max_all_subs",
    all(v["chat_template_kwargs"].get("reasoning_effort") == "max" and v["chat_template_kwargs"].get("thinking") is True
        for kk, v in recipe.items() if kk.endswith(LABEL["deepseek-v4_1-flash"])), "derived",
    note="every E3 curve of the 552B MoE declares chat_template_kwargs thinking: true, reasoning_effort: max; "
         "the 35B curves declare only preserve_thinking: true")
put("e3_same_dataset_file", len({v["sha256"] for v in ds_sha.values()}) == 1, "derived",
    N=len(ds_sha), note="all four E3 curves declare the same dataset SHA-256")

# rated power of the E3 node per submitter
e3_power = {}
for (s, m), k in E3_CURVES.items():
    spf = glob.glob(os.path.join(os.path.dirname(byc[k][0]["pdir"]).rsplit("/", 1)[0], "system_power.json"))
    assert len(spf) == 1, spf
    sp = jload(spf[0])
    e3_power[ANON[s] + "|" + LABEL[m]] = dict(power_method=sp["node_sets"][0]["power_method"],
                                               provisioned_power_kw=sp.get("provisioned_power_kw"),
                                               accelerators_in_descriptor=sum(
                                                   ns["components"]["accelerator"]["count_per_node"] * ns["nodes_provisioned"]
                                                   for ns in sp["node_sets"]),
                                               total_accelerators_public_csv=float(cmeta.loc[k, "ta"]),
                                               nodes_provisioned=sum(ns.get("nodes_provisioned", 0)
                                                                     for ns in sp["node_sets"]),
                                               file=os.path.relpath(spf[0], RAW))
put("e3_rated_power_declared", e3_power, "rated",
    note="provisioned_power_kw is null where the submitter left the rating to the rule (component sum); see E7. "
         "nodes_provisioned and accelerators_in_descriptor (accelerator count_per_node x nodes_provisioned) come from "
         "the same system_power.json; with total_accelerators from the public CSV they carry the single-node "
         "evidence for Sub-C, whose point.yaml files omit nodes_used")

# matched-concurrency ratios, model Q (35B) over model D, per submitter
QM, DM = "qwen3_6-35b-a3b", "deepseek-v4_1-flash"
ratios = {}
for s in ("NVIDIA", "Google"):
    q = {p["conc"]: p for p in byc[E3_CURVES[(s, QM)]]}
    d = {p["conc"]: p for p in byc[E3_CURVES[(s, DM)]]}
    common = sorted(c for c in set(q) & set(d) if CONC_LO <= c <= CONC_HI)
    ratios[ANON[s]] = dict(
        concurrency=common,
        tok_ratio=[q[c]["tok_s"] / d[c]["tok_s"] for c in common],
        turn_ratio=[q[c]["qps"] / d[c]["qps"] for c in common])
A = ratios[ANON[E3_PRIMARY_SUB]]
put("e3_matched_concurrency", A["concurrency"], "count", N=len(A["concurrency"]),
    filters="Sub-A curves of both models, concurrencies present on both, 32-512")
put("e3_tok_ratio_range", [min(A["tok_ratio"]), max(A["tok_ratio"])], "derived", N=len(A["tok_ratio"]),
    note="tokens/s of the 35B MoE over the larger MoE at matched concurrency, Sub-A; tokens/s = output tokens / duration")
put("e3_tok_ratio_max_abs_dev", max(abs(r - 1) for r in A["tok_ratio"]), "derived", N=len(A["tok_ratio"]),
    note="largest |ratio - 1|; prose 'within about 11 percent'")
put("e3_turn_ratio_range", [min(A["turn_ratio"]), max(A["turn_ratio"])], "derived", N=len(A["turn_ratio"]),
    note="turns/s (result_summary qps, measured) ratio, 35B MoE over larger MoE, Sub-A")
put("e3_ratios_by_submitter", ratios, "derived",
    note="Sub-C repeats the comparison on its own two curves as a check; same pass rule")
B = ratios["Sub-C"]
put("e3_subC_tok_ratio_range", [min(B["tok_ratio"]), max(B["tok_ratio"])], "derived", N=len(B["tok_ratio"]))
put("e3_subC_turn_ratio_range", [min(B["turn_ratio"]), max(B["turn_ratio"])], "derived", N=len(B["turn_ratio"]))
put("e3_tok_ratio_range_both_subs", [min(A["tok_ratio"] + B["tok_ratio"]), max(A["tok_ratio"] + B["tok_ratio"])],
    "derived", N=len(A["tok_ratio"]) + len(B["tok_ratio"]),
    note="each submitter's own pair at matched concurrency, both submitters together")
put("e3_turn_ratio_range_both_subs", [min(A["turn_ratio"] + B["turn_ratio"]), max(A["turn_ratio"] + B["turn_ratio"])],
    "derived", N=len(A["turn_ratio"]) + len(B["turn_ratio"]))
put("e3_matched_points_35B_ahead", dict(
    tok_s=sum(r > 1 for r in A["tok_ratio"] + B["tok_ratio"]),
    turn_s=sum(r > 1 for r in A["turn_ratio"] + B["turn_ratio"]),
    n=len(A["tok_ratio"]) + len(B["tok_ratio"])), "derived",
    note="matched points (both submitters, 32-512) where the 35B MoE's rate exceeds the 552B MoE's (ratio > 1)")
_tok_pts = [(sub, c, r) for sub, d in ratios.items() for c, r in zip(d["concurrency"], d["tok_ratio"])]
_leads = [r - 1 for _, _, r in _tok_pts if r > 1]
put("e3_tok_lead_margin", dict(n=len(_leads), min=min(_leads), median=st.median(_leads), max=max(_leads)), "derived",
    note="tokens/s lead of the 35B MoE (ratio - 1) at the matched points where ratio > 1, both submitters, 32-512")
put("e3_tok_trail_points", [dict(sub=sub, concurrency=c, tok_ratio=r) for sub, c, r in _tok_pts if r <= 1], "derived",
    note="matched points where the 35B MoE's tokens/s does not exceed the 552B MoE's")

# SWE-bench and inline scores, pooled over both submitters' curves of each model
swe = collections.defaultdict(list)
swe_meta = collections.Counter()
swe_dur = collections.Counter()
for (s, m), k in E3_CURVES.items():
    for p in byc[k]:
        for sc_ in (p["acc"] or {}).get("accuracy_scores") or []:
            if sc_["dataset_name"] == "swe_bench":
                swe[m].append(dict(sub=ANON[s], conc=p["conc"], score=sc_["score"]))
                swe_meta["unit_samples=%s" % sc_.get("unit_samples")] += 1
                rc = sc_.get("response_counts") or {}
                swe_meta["response_counts.scored=%s" % rc.get("scored")] += 1
                swe_meta["num_repeats=%s" % sc_.get("num_repeats")] += 1
                swe_dur["duration_s=%s" % sc_.get("duration_s")] += 1
swe_sum = {}
for m in (QM, DM):
    v = [x["score"] for x in swe[m]]
    swe_sum[LABEL[m]] = dict(n=len(v), median=st.median(v), min=min(v), max=max(v),
                             n_points_scored_of_curve_points=f"{len(v)} of {sum(len(byc[E3_CURVES[(s, m)]]) for s in ('NVIDIA', 'Google'))}",
                             concurrencies_scored=sorted({x["conc"] for x in swe[m]}),
                             points=swe[m])
put("e3_swebench", swe_sum, "submitter-reported",
    filters="both submitters' curves pooled (Sub-A and Sub-C), every point that carries a swe_bench score",
    note="submitter-reported score from the submitter's SWE-bench harness on the first 200 pinned SWE-bench "
         "Verified tasks (agentic README); no per-task receipts (response_counts.scored=0, duration_s=0.0), "
         "so not an independent label and not recomputable. Only some points per curve carry a score.")
put("e3_swebench_record_fields", dict(swe_meta), "count",
    note="the raw accuracy record holds the score only; response_counts.scored is 0 and duration_s is 0.0, so no "
         "per-task outcomes are in data/raw and the score cannot be recomputed here (submitter-reported)")
put("e3_swebench_duration_field", dict(swe_dur), "count",
    note="duration_s of each swe_bench accuracy entry; 0.0 means the record holds no timed scoring run "
         "(submitter-reported score, no per-task receipts)")
put("e3_swebench_median_gap", swe_sum[LABEL[DM]]["median"] - swe_sum[LABEL[QM]]["median"], "derived (from submitter-reported scores)",
    note="larger MoE median minus 35B MoE median, pooled; in score points x100")
rm = re.search(r"first 200 pinned SWE-bench Verified tasks", readme)
put("e3_swebench_task_scope_in_readme", bool(rm), "metadata", source=INPUTS["agentic_readme"])

# output tokens per turn: mean per point (osl.avg), then median across points, pooled
tpt = {}
for m in (QM, DM):
    pts = [p for (s, mm_), k in E3_CURVES.items() if mm_ == m for p in byc[k]]
    tpt[LABEL[m]] = dict(n_points=len(pts), median_of_point_means=st.median(p["osl_avg"] for p in pts),
                         min_point_mean=min(p["osl_avg"] for p in pts), max_point_mean=max(p["osl_avg"] for p in pts),
                         by_submitter={ANON[s]: st.median(p["osl_avg"] for p in byc[E3_CURVES[(s, m)]])
                                       for s in ("NVIDIA", "Google")},
                         points_above_1000=sorted([ANON[s], p["conc"], p["osl_avg"]]
                                                  for (s, mm_), k in E3_CURVES.items() if mm_ == m
                                                  for p in byc[k] if p["osl_avg"] > 1000),
                         range_excluding_c2048=[min(p["osl_avg"] for p in pts if p["conc"] != 2048),
                                                max(p["osl_avg"] for p in pts if p["conc"] != 2048)],
                         concurrencies=sorted({p["conc"] for p in pts}))
put("e3_output_tokens_per_turn", tpt, "measured",
    filters="all points of both submitters' curves (9 + 9 per model)",
    note="mean output tokens per completed turn at each point (output_sequence_lengths.avg), then the median "
         "across points. Never call it a median output length. The 552B per-point range is wider than the 35B "
         "range because of its c=2048 points (only the 552B curves reach 2048); see points_above_1000 and "
         "range_excluding_c2048.")
put("e3_tokens_per_turn_ratio", tpt[LABEL[DM]]["median_of_point_means"] / tpt[LABEL[QM]]["median_of_point_means"],
    "derived", note="larger MoE over 35B MoE")

# ---------------------------------------------------------------- Part C: E4 input length
ag = [p for p in P if p["tool_calls"] > 0]
put("e4_multiturn_points", len(ag), "count", filters="v1.0 points with finish_reason_counts.tool_calls > 0")
put("e4_multiturn_curves", len({p["curve"] for p in ag}), "count")
mi = collections.Counter(str(((p["cfg"] or {}).get("settings") or {}).get("metrics_isl")) for p in ag)
put("e4_metrics_isl_setting", dict(mi), "count", N=len(ag), source="config.yaml settings.metrics_isl per point")
meas = [p for p in ag if p["isl_avg"]]
put("e4_points_with_input_length", len(meas), "count", N=len(ag),
    filters="result_summary input_sequence_lengths.avg present and > 0")
put("e4_points_without_input_length", len(ag) - len(meas), "count", N=len(ag))
mc = sorted({p["curve"] for p in meas})
put("e4_curves_with_input_length", len(mc), "count")
def _curve_label(c):
    """Sub-label | model | cohort | package: one key per curve (a submitter can have two packages per model)."""
    return "|".join([ANON[cmeta.loc[c, "sub"]], LABEL.get(cmeta.loc[c, "model"], cmeta.loc[c, "model"]),
                     cmeta.loc[c, "cohort"][5:], c.split("|")[-1]])


per = {}
for c in mc:
    pts = sorted([p for p in meas if p["curve"] == c], key=lambda p: p["conc"])
    per[_curve_label(c)] = dict(
        accelerator_string_audit_only=None if pd.isna(cmeta.loc[c, "acc"]) else cmeta.loc[c, "acc"],
        total_accelerators=None if pd.isna(cmeta.loc[c, "ta"]) else float(cmeta.loc[c, "ta"]),
        n=len(pts), concurrency=[p["conc"] for p in pts], isl_mean=[p["isl_avg"] for p in pts],
        spearman_conc_vs_isl_mean=spearman([p["conc"] for p in pts], [p["isl_avg"] for p in pts]))
for c in mc:
    pts = sorted([p for p in meas if p["curve"] == c], key=lambda p: p["conc"])
    per[_curve_label(c)].update(
        osl_mean=[p["osl_avg"] for p in pts], isl_over_osl=[p["isl_avg"] / p["osl_avg"] for p in pts])
assert len(per) == len(mc)
put("e4_input_length_by_curve", per, "measured",
    note="isl_mean / osl_mean = mean input / output tokens per turn at each point (measured); Spearman and "
         "isl_over_osl are derived")
put("e4_output_per_turn_range_measuring_points", [min(p["osl_avg"] for p in meas), max(p["osl_avg"] for p in meas)],
    "measured", N=len(meas), note="mean output tokens per turn on the same points that measure input length")
put("e4_input_over_output_range", [min(p["isl_avg"] / p["osl_avg"] for p in meas),
                                   max(p["isl_avg"] / p["osl_avg"] for p in meas)], "derived", N=len(meas),
    note="per point, mean input tokens per turn over mean output tokens per turn, same point")
allm = [p["isl_avg"] for p in meas]
put("e4_input_length_range", [min(allm), max(allm)], "measured", N=len(allm),
    note="range of per-point mean input tokens per turn over the points that measure it")
ag_csv = csv[csv.tool_calls_count.fillna(0) > 0]
put("e4_check_csv_input_tokens_zero", int((ag_csv.input_tokens_mean.fillna(0) == 0).sum()), "count", N=len(ag_csv),
    note="public CSV input_tokens_mean is 0.0 where not measured; 0.0 means not measured, not zero tokens")
flag = [c for c in {p["curve"] for p in ag} if not pd.isna(cmeta.loc[c, "ta"]) and cmeta.loc[c, "ta"] >= 4
        and str(cmeta.loc[c, "acc"]).split()[0] == "NVIDIA" and "H200" not in str(cmeta.loc[c, "acc"])]
put("e4_curves_288GB_trays_with_input_length", sum(c in mc for c in flag), "count", N=len(flag),
    note="multi-turn curves on the 288 GB accelerator trays (GB300 and Rubin strings, audit only) that measure input length")

# ---------------------------------------------------------------- Part D: E6 host-DRAM KV tier
cfg_files = sorted(f for f in glob.glob(V10 + "**/configs/*/point_*.yaml", recursive=True) if "kimi-k3" in f)
groups = collections.defaultdict(list)
host_vals = collections.defaultdict(set)
for f in cfg_files:
    doc = yload(f)
    parts = []
    gib = []
    for a in doc.get("artifacts") or []:
        nm = str(a.get("name", ""))
        if "PREFILL_CONFIG" in nm or "DECODE_CONFIG" in nm:
            ct = str(a.get("content", ""))
            parts.append(ct)
            gib += [int(x) / 2 ** 30 for x in re.findall(r"host_cache_size:\s*(\d+)", ct)]
    key = hashlib.sha256("||".join(parts).encode()).hexdigest()
    groups[key].append(os.path.relpath(f, V10))
    host_vals[key] |= set(gib)
nz = [k for k in groups if any(v > 0 for v in host_vals[k])]
put("e6_kimi_config_files", len(cfg_files), "count", source="endpoints_results_v1.0/**/configs/*/point_*.yaml (largest MoE)")
put("e6_distinct_worker_configs", len(groups), "count",
    note="distinct by SHA-256 of the concatenated PREFILL_CONFIG and DECODE_CONFIG artifact contents; "
         "files are copied across packages, so files overcount configurations")
put("e6_distinct_configs_with_host_kv", len(nz), "count", N=len(groups),
    note="host_cache_size > 0 in the prefill or decode worker config")
put("e6_host_kv_gib_values", sorted({round(v, 1) for k in groups for v in host_vals[k] if v > 0}), "declared",
    note="host_cache_size bytes / 2^30")
put("e6_kimi_published_points", sum(1 for p in P if p["model"] == "kimi-k3"), "count",
    note="configs do not map one-to-one onto published points")

# ---------------------------------------------------------------- Part E: E7 rated power
rules = tread(RAW + INPUTS["endpoints_rules"])
of = re.search(r"overhead_fraction = (0\.\d+)\s+liquid.*?= (0\.\d+)\s+air", rules, re.S)
F_LIQ, F_AIR = float(of.group(1)), float(of.group(2))
d3 = dict((k_, int(v.replace(",", ""))) for k_, v in re.findall(r"\| NVIDIA (GB300|B300|B200|GB200) \| ([\d,]+) W \|", rules))
arm = int(re.search(r"\| \*\*ARM\*\* \| ≤ 128 \| \*\*(\d+) W\*\*", rules).group(1))
put("e7_rule_constants", {"overhead_liquid": F_LIQ, "overhead_air": F_AIR, "accel_default_W": d3, "arm_le128_W": arm},
    "declared", source="rules s4.5.2 and Appendix D", note="rule-declared constants parsed from the rules text")
put("e7_air_over_liquid_factor", (1 + F_AIR) / (1 + F_LIQ), "derived")
put("e7_power_section_tentative",
    "TENTATIVE" in rules[rules.index("### 4.5"):][:400] if "### 4.5" in rules else None, "metadata",
    note="quote section 4.5 as the v1.0 draft rule")


def rated_kw(sp):
    f = F_LIQ if sp["cooling"] == "liquid" else F_AIR
    tot = 0.0
    for ns in sp["node_sets"]:
        n = ns["nodes_provisioned"]
        if ns["power_method"] == "node_scaling":
            tot += ns["published_power"]["value_kw"] * 1000 * n / ns["nodes_in_published_rack"]
            continue
        c = ns["components"]

        def comp(x, kind):
            t = x.get("tdp_per_unit")
            if t and t.get("value_w") is not None:
                return float(t["value_w"])
            mdl = x.get("model", "")
            if kind == "cpu" and ("Grace" in mdl or "Arm" in mdl or "ARM" in mdl):
                return float(arm)
            for k_ in sorted(d3, key=len, reverse=True):
                if kind == "acc" and k_ in mdl:
                    return float(d3[k_])
            raise ValueError(mdl)
        cpu = c["cpu"]["count_per_node"] * comp(c["cpu"], "cpu")
        acc = c["accelerator"]["count_per_node"] * (comp(c["accelerator"], "acc") if c["accelerator"]["count_per_node"] else 0.0)
        su = c.get("scale_up_network") or {}
        suw = su["aggregate_bandwidth_tbps"] * 8 * su["energy_per_bit_pj"]["value_pj"] if su.get("method") == "bandwidth_estimate" else 0.0
        tot += (cpu + acc + suw) * n * (1 + f)
    return tot / 1000


SPJ = jload(RAW + INPUTS["endpoints_v1.0_system_power"])
meth = collections.Counter()
rows = []
for e in SPJ:
    s = e["system_power"]
    ms = sorted({ns["power_method"] for ns in s["node_sets"]})
    for x in ms:
        meth[x] += 1
    acc_n = sum(ns["components"]["accelerator"]["count_per_node"] * ns["nodes_provisioned"] for ns in s["node_sets"])
    rows.append(dict(sub=e["path"].split("/")[1], sid=s["system_desc_id"], method="+".join(ms),
                     nodes=sum(ns["nodes_provisioned"] for ns in s["node_sets"]), accelerators=acc_n,
                     kw=rated_kw(s), stated=s.get("provisioned_power_kw"), cooling=s["cooling"],
                     scale_out=(s.get("scale_out") or {}).get("present")))
put("e7_descriptor_files", len(SPJ), "count")
put("e7_distinct_systems", len({r["sid"] for r in rows}), "count", note="distinct system_desc_id")
put("e7_power_methods", dict(meth), "count", N=len(SPJ))
put("e7_measured_descriptors", sum(1 for e in SPJ if any("measur" in str(ns.get("power_method", "")).lower()
                                                          for ns in e["system_power"]["node_sets"])), "count", N=len(SPJ))
for r in rows:
    if r["stated"] is not None:
        assert abs(r["kw"] - r["stated"]) < 0.01, r
put("e7_check_rule_matches_stated_kw", sum(r["stated"] is not None for r in rows), "count", N=len(rows),
    note="descriptors that state provisioned_power_kw; the rule recomputation matches each to 0.01 kW")
tray = [r for r in rows if r["nodes"] == 1 and r["accelerators"] == 4 and "GB300" in r["sid"]]
cs = sorted({round(r["kw"], 4) for r in tray if r["method"] == "component_sum"})
nsx = sorted({round(r["kw"], 4) for r in tray if r["method"] == "node_scaling"})
assert len(cs) == 1 and len(nsx) == 1, (cs, nsx)
put("e7_same_tray", dict(system_desc_ids=sorted({r["sid"] for r in tray}),
                         component_sum_kw=cs[0], node_scaling_kw=nsx[0],
                         component_sum_by=sorted({ANON[r["sub"]] for r in tray if r["method"] == "component_sum"}),
                         node_scaling_by=sorted({ANON[r["sub"]] for r in tray if r["method"] == "node_scaling"}),
                         n_descriptors=len(tray)), "rated",
    note="one 4-accelerator tray (1 node), same system_desc_id, rated by two rule paths")
put("e7_same_tray_ratio_minus_1", cs[0] / nsx[0] - 1, "derived", note="component sum over node scaling, minus 1")
big = sorted(rows, key=lambda r: -r["kw"])
put("e7_largest_ratings", [dict(sub=ANON[r["sub"]], accelerators=r["accelerators"], kw=r["kw"], method=r["method"],
                                rubin=("VR-" in r["sid"] or "Rubin" in r["sid"])) for r in big[:4]], "rated",
    note="'rubin' flag audit only")
pp = [f for f in glob.glob(V10 + "*/*/*/results/*/*/*/*") if "power" in os.path.basename(f).lower()]
put("e7_per_point_power_files", len(pp), "count", N=len(P), note="files with 'power' in the name inside point directories")
put("e7_results_level_power_files", len(glob.glob(V10 + "*/*/*/results/*/system_power.json")), "count")
# rules s4.5.3: point_power_kw = provisioned power x (Y/N), Y = point.yaml nodes_used (omitted -> Y = N)
rules_y_over_n = bool(re.search(r"point_power_kw = provisioned_power_kw × \(Y / N\)", rules))
nu_curve = {}
for c in curves:
    vals = set()
    for p in byc[c]:
        n = p["py"].get("nodes_used")
        vals.add(sum(x["nodes"] for x in n) if n else None)
    nu_curve[c] = vals
vary = {ANON[cmeta.loc[c, "sub"]] + "|" + c.split("|")[2]: sorted(v) for c, v in nu_curve.items() if len(v) > 1}
put("e7_rule_point_power_scales_with_nodes_used", rules_y_over_n, "metadata",
    source=INPUTS["endpoints_rules"] + " s4.5.3", note="point_power_kw = provisioned_power_kw x (Y/N)")
put("e7_curves_with_varying_nodes_used", vary, "count", N=len(curves),
    note="curves whose point.yaml nodes_used total takes more than one value; on these the s4.5.3 denominator "
         "changes in whole-node steps between points. Labels: Sub-X|package")
put("e7_n_curves_with_varying_nodes_used", len(vary), "count", N=len(curves))
put("e7_varying_nodes_used_models", sorted({LABEL.get(byc[c][0]["model"], byc[c][0]["model"])
                                            for c, v in nu_curve.items() if len(v) > 1}), "metadata")

# ---------------------------------------------------------------- Part F: E8 concentration and pairs
vend = cmeta.acc.apply(lambda a: "none (CPU only)" if pd.isna(a) else str(a).split()[0])
put("e8_curves_by_accelerator_vendor_string", vend.value_counts().to_dict(), "count", N=len(cmeta),
    note="rule: first word of accelerator_model in the public CSV; NaN = CPU-only system. Vendor name is audit only")
put("e8_curves_top_vendor", int(vend.value_counts().iloc[0]), "count", N=len(cmeta))
put("e8_submitters", int(cmeta["sub"].nunique()), "count")
put("e8_curves_top_submitter", dict(sub=ANON[cmeta["sub"].value_counts().idxmax()],
                                    curves=int(cmeta["sub"].value_counts().max())), "count", N=len(cmeta),
    note="same rule as analysis/endpoints corpus_concentration.curves_top_submitter")
LOOPBACK_RE = re.compile(r"//(127(?:\.\d{1,3}){3}|localhost|\[::1\])(?:[:/]|$)")  # host in 127.0.0.0/8, localhost, or ::1
lb = 0
lb_pts = []
for p in P:
    eps = ((p["cfg"] or {}).get("endpoint_config") or {}).get("endpoints") or []
    is_lb = bool(eps) and all(LOOPBACK_RE.search(str(e)) for e in eps)
    lb += is_lb
    if is_lb:
        lb_pts.append(p)
put("obs_loopback_points", lb, "count", N=len(P),
    filters="config.yaml endpoint_config.endpoints all name a host in 127.0.0.0/8, localhost or ::1 "
            "(same rule as analysis/endpoints endpoint_url_kinds_points.loopback)")
csv_nodes = csv.groupby("curve")["nodes"].first()
lb_multi = [p for p in lb_pts if float(csv_nodes[p["curve"]]) > 1]
put("obs_loopback_multinode_points", len(lb_multi), "count", N=lb,
    filters="loopback points (obs_loopback_points rule) whose curve has public-CSV nodes > 1",
    note="loopback shows only that the load client and the serving front end share a host; on these points the "
         "serving system spans several nodes, so inter-node traffic occurs inside the measurement")
put("obs_loopback_multinode_curves",
    sorted({"%s|%s|nodes=%s" % (ANON[p["sub"]], p["pkg"], csv_nodes[p["curve"]]) for p in lb_multi}), "metadata",
    note="audit only (package names carry model names)")
cm = cmeta.reset_index()
cm["k"] = list(zip(cm.model, cm.acc, cm.ta))
pairs = []
allgap = []
for kk, g in cm.groupby("k"):
    if g["sub"].nunique() < 2:
        continue
    assert len(g) == 2, g
    a, b = g.iloc[0], g.iloc[1]
    A_ = {p["conc"]: p["tok_s"] for p in byc[a.curve]}
    B_ = {p["conc"]: p["tok_s"] for p in byc[b.curve]}
    common = sorted(set(A_) & set(B_))
    gaps = [abs(A_[c] - B_[c]) / min(A_[c], B_[c]) for c in common]
    allgap += gaps

    def src_hashes(curve):
        root = V10 + curve.replace("|", "/") + "/src"
        H = set()
        for d, _dirs, files in os.walk(root):  # os.walk includes dotfiles and dot-directories
            for name in files:
                f = os.path.join(d, name)
                if os.path.isfile(f):
                    FILES_READ.append(f)
                    H.add(sha256(f))
        return H
    ha, hb = src_hashes(a.curve), src_hashes(b.curve)
    pairs.append(dict(model=LABEL.get(a.model, a.model), total_accelerators=float(a.ta),
                      subs=sorted([ANON[a["sub"]], ANON[b["sub"]]]), n_matched=len(common),
                      median_gap=st.median(gaps), max_gap=max(gaps),
                      distinct_src_contents=[len(ha), len(hb)], shared_src_contents=len(ha & hb),
                      subs_in_src_order=[ANON[a["sub"]], ANON[b["sub"]]]))
put("e8_pairs", pairs, "derived",
    filters="curves with the same model, accelerator string, and total accelerators, different submitters",
    note="gap = |a-b| / min(a,b) of tokens/s at matched concurrency; shared_src = distinct src file contents "
         "(SHA-256) present in both packages, every regular file under src/ including dotfiles (os.walk); "
         "distinct_src_contents is listed in subs_in_src_order")
put("e8_n_pairs", len(pairs), "count")
put("e8_pooled_gap", dict(n=len(allgap), median=st.median(allgap), max=max(allgap)), "derived")
put("e8_pairs_include_subA", all("Sub-A" in p["subs"] for p in pairs), "derived")
put("e3_tok_leads_above_e8_max_gap", dict(n=sum(x > max(allgap) for x in _leads), of=len(_leads)), "derived",
    note="35B MoE tokens/s leads (e3_tok_lead_margin) larger than the largest paired-submitter gap (e8_pooled_gap.max)")

# ---------------------------------------------------------------- Part G: what v1.0 cannot observe
dup = sum(len(v) - len({p["conc"] for p in v}) for v in byc.values())
put("obs_repeated_points", dup, "count", N=len(P), note="points sharing (curve, concurrency); 0 = one run per point")
put("obs_max_total_accelerators", float(cmeta.ta.max()), "count", note="largest system under test in v1.0 (public CSV)")
put("obs_scale_out_present", sum(1 for r in rows if r["scale_out"]), "count", N=len(rows),
    note="system_power descriptors with scale_out.present true")

# ---------------------------------------------------------------- Part H: Fig. 7 series
fig = {"curves": [], "swe": {}}
for (s, m), k in E3_CURVES.items():
    fig["curves"].append(dict(sub=ANON[s], model=m, label=LABEL[m],
                              points=[dict(concurrency=p["conc"], tok_s=p["tok_s"], turn_s=p["qps"])
                                      for p in byc[k] if CONC_LO <= p["conc"] <= CONC_HI]))
for m in (QM, DM):
    fig["swe"][m] = dict(label=LABEL[m], **{x: swe_sum[LABEL[m]][x] for x in ("n", "median", "min", "max")},
                         scores=[x["score"] for x in swe[m]])
put("fig7_series", fig, "measured",
    note="tok_s derived (output tokens / duration), turn_s measured (qps), SWE-bench measured by the submitter harness; "
         "points with concurrency 32-512 only")

# ---------------------------------------------------------------- manifest
listing = "\n".join(sorted(set(os.path.relpath(f, RAW) for f in FILES_READ)))
man = dict(
    script=os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), script_sha256=sha256(os.path.abspath(__file__)),
    code_git_sha=None, code_git_note="folder is not a git repository; script_sha256 identifies the code",
    command="/usr/local/bin/python3 analysis.py", run_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    python=platform.python_version(), pyyaml=yaml.__version__, pandas=pd.__version__, platform=platform.platform(),
    seeds="none (deterministic counts and ratios; no sampling)",
    inputs={k: dict(path=v, sha256=sha256(RAW + v)) for k, v in INPUTS.items()},
    point_trees=dict(paths=["endpoints/endpoints_results_v1.0/"], files_read=len(set(FILES_READ)),
                     files_read_listing_sha256=hashlib.sha256(listing.encode()).hexdigest()))
json.dump(dict(manifest=man, results=R), open(OUT, "w"), indent=1, default=str)
for k_, v in R.items():
    if k_ in ("fig7_series", "e3_swebench", "e3_ratios_by_submitter", "e6_kimi_config_files"):
        continue
    print(k_, "=", json.dumps(v["value"], default=str)[:300])

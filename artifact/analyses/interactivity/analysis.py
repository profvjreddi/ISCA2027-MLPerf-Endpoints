#!/usr/bin/env python3
"""Endpoints Model view unit: system_tps vs e2e_avg_interactivity (rules s4.2 agentic chart).

Reads only data/raw (read-only) for every outcome value and writes results.json next to this
script. Pre-registration: PREREG.md (its SHA-256 goes into results.json `prereg_sha256`).

Part A. Points: one row per CSV row of mlperf_endpoints_v1.0_public.csv; outcome values from
        the point's result_summary.json (tps, e2e_avg_interactivity, tpot, ttft, latency).
Part B. Curves, frontiers, interpolation at the pre-registered targets (one scoring path).
Part C. Test 1: Acc-1 vs Acc-2 pairs (same submitter, model, dataset label).
Part D. Test 2: cross-submitter overlays and the dataset-identity check (D1..D4) plus the
        shared-recipe numbers (container digests, identical src files).
Part E. Test 3: prefill-overhead ratio Q, Q90, and the TTFT share S.
Part F. Test 4: fraction of peak kept. Test 5: model ratios per accelerator; ceilings.
Part G. Data freeze (git blob SHA-1 of every local file vs the snapshot tree listings) and the
        rule-file lines used.
Part H. Figure series (what the Fig. 7 plot.py draws; it computes nothing).

Hand-written content: the targets, the 1.15 agreement band, the H-thresholds (all copied from
PREREG.md), the single-turn dataset names (as in analysis/endpoints), regexes. No outcome number
is typed here. Labels (Sub-X, Acc-k, model labels) follow analysis/endpoints: the Sub-X rule and
accelerator classes are re-derived from raw and asserted equal to that unit's results.json; the
model labels are read from it (metadata).
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import glob
import hashlib
import json
import math
import os
import platform
import re
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

ROOT = (_PAPER_ROOT + "/")
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
EP = "endpoints/"
TREE = EP + "endpoints_results_v1.0/"
INPUTS = {
    "csv_v1.0": EP + "mlperf_endpoints_v1.0_public.csv",
    "rules": EP + "endpoints_policies_endpoints_rules.md",
    "agentic_readme": EP + "agentic_specs/endpoints_10_Agentic_Inference_README.md",
    "tree_C0": EP + "endpoints_results_2026_11_C0_tree.json",
    "tree_C1": EP + "endpoints_results_2026_11_C1_tree.json",
    "tree_12C0": EP + "endpoints_results_2026_12_C0_tree.json",
    "raw_manifest": "raw_manifest.json",
}
UPSTREAM = ROOT + "artifact/analyses/endpoints/results.json"
PREREG = os.path.join(HERE, "PREREG.md")
SINGLE_TURN_DATASETS = {"deepseek_r1_eval", "mlperf_gpt_oss_performance"}
# ---- pre-registered constants (PREREG.md s2-s7) ----
TARGETS = [10, 25, 50, 100, 200]
GRID_N = 64
H1_MARGIN = 1.10
H1S_PEAK = (1.6, 2.0)
H1S_R200 = (2.6, 3.2)
H2_BAND = 1.15
H3_552_MAX = 0.80
H3_CTRL_MIN = 0.85
H3S_552 = (0.35, 0.80)
H3S_CTRL = (0.85, 1.05)
H5A_RATIO = 10.0
H5B_RANGE = (15.0, 25.0)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(path):
    data = open(path, "rb").read()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


R = {}


def put(key, value, kind, formula=None, source=None, n=None, note=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if formula:
        e["formula"] = formula
    if source:
        e["source"] = source
    if note:
        e["note"] = note
    R[key] = e


def jload(p):
    with open(p) as f:
        return json.load(f)


def yload(p):
    with open(p) as f:
        return yaml.safe_load(f)


RS_SRC = "result_summary.json per point (path from CSV source_path)"

# ---------------------------------------------------------------- Part A: points
d = pd.read_csv(RAW + INPUTS["csv_v1.0"])
d["pdir"] = d.source_path.map(lambda s: os.path.dirname(RAW + s))
d["agentic"] = ~d.dataset.isin(SINGLE_TURN_DATASETS)
CURVE = ["release", "cohort", "submitter", "submission_package", "system", "model"]

rows = []
for _, p in d.iterrows():
    rs = jload(os.path.join(p.pdir, "result_summary.json"))
    cfg = yload(os.path.join(p.pdir, "config.yaml"))
    py = yload(os.path.join(p.pdir, "point.yaml"))
    sd = jload(os.path.join(p.pdir, "system_desc.json"))
    ds0 = cfg["datasets"][0]
    ai = ds0.get("agentic_inference") or {}
    nu = py.get("nodes_used")
    nt = (sd.get("node_types") or [{}])[0]
    a0 = (nt.get("accelerator_info") or [{}])[0] if nt.get("accelerator_info") else {}
    rows.append(dict(
        **{k: p[k] for k in CURVE}, dataset_csv=p.dataset, agentic=bool(p.agentic), pdir=p.pdir,
        concurrency=int(p.concurrency), nodes=int(p.nodes),
        total_acc=(0 if pd.isna(p.total_accelerators) else int(p.total_accelerators)),
        acc_per_node=(0 if pd.isna(p.accelerators_per_node) else int(p.accelerators_per_node)),
        nodes_used=(sum(x["nodes"] for x in nu) if nu else None),
        csv_tps=float(p.system_tps),
        tps=float(rs["tps"]), x=float(rs["e2e_avg_interactivity"]),
        tpot_med_ns=float(rs["tpot"]["median"]), tpot_p90_ns=float(rs["tpot"]["percentiles"]["90.0"]),
        ttft_total_ns=float(rs["ttft"]["total"]), latency_total_ns=float(rs["latency"]["total"]),
        osl_total=float(rs["output_sequence_lengths"]["total"]),
        tpot_min_ns=float(rs["tpot"]["min"]),
        ttft_p99_ns=float(rs["ttft"]["percentiles"]["99.0"]),  # tail at the peak point
        # share of the issued turns that fall in the timed window (multi-turn points; None if absent)
        window_share=((rs["n_samples_completed"] / (rs.get("output_sequence_lengths_full_run") or {})["n_turns_counted"])
                      if (rs.get("output_sequence_lengths_full_run") or {}).get("n_turns_counted") else None),
        ds_name=ds0.get("name"), ds_path=str(ds0.get("path")), n_traj=ai.get("num_trajectories_to_issue"),
        flags=json.dumps({k: ai.get(k) for k in ["enable_salt", "inject_tool_delay",
                                                 "stop_issuing_on_first_user_complete", "turn_timeout_s"]},
                         sort_keys=True),
        sampling=json.dumps({k: (cfg.get("model_params") or {}).get(k) for k in
                             ["temperature", "top_p", "top_k", "max_new_tokens", "min_new_tokens",
                              "presence_penalty", "repetition_penalty", "chat_template_kwargs"]}, sort_keys=True),
        point_ds_name=str(py.get("dataset_name")), point_dataset=str(py.get("dataset")),
        acc_mem=a0.get("accelerator_memory_capacity"), acc_memtype=a0.get("accelerator_memory_type"),
        acc_ic=a0.get("accelerator_interconnect"),
        containers=json.dumps(sorted({str(n.get("container_link")) for n in (sd.get("node_types") or [])})),
    ))
P = pd.DataFrame(rows)
put("n_points", int(len(P)), "count", source=INPUTS["csv_v1.0"])
put("n_points_with_e2e_interactivity_and_tps", int((P.x.notna() & P.tps.notna()).sum()), "count",
    n=int(len(P)), source=RS_SRC)
put("csv_tps_vs_summary_max_abs_rel_diff", float(((P.csv_tps - P.tps).abs() / P.tps).max()), "derived",
    formula="max over points |CSV system_tps - result_summary tps| / tps", n=int(len(P)))
put("tpot_min_negative_points", int((P.tpot_min_ns < 0).sum()), "count", n=int(len(P)),
    note="points whose tpot.min is negative in result_summary.json (median and p90 are used, not min)")

# v0.7: does any result file carry the field?
v07 = [f for f in glob.glob(RAW + EP + "endpoints_results_v0.7/**/*.json", recursive=True)]
v07_rs = [f for f in v07 if os.path.basename(f) in ("results_summary.json", "results.json")]
put("v07_files_with_e2e_interactivity", {"result_files_scanned": len(v07_rs),
                                         "with_field": sum("e2e_avg_interactivity" in open(f).read() for f in v07_rs),
                                         "any_json_with_field": sum("e2e_avg_interactivity" in open(f).read() for f in v07)},
    "count", source=EP + "endpoints_results_v0.7/**/results_summary.json, results.json")

# ---------------------------------------------------------------- labels (re-derived + asserted)
UP = jload(UPSTREAM)["results"]
cur = P.drop_duplicates(["cohort", "submission_package", "system"])
sc = cur.groupby("submitter").agg(nc=("cohort", "size"), fc=("cohort", "min"))
order = sorted(sc.index, key=lambda s: (-sc.loc[s, "nc"], sc.loc[s, "fc"], s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
assert ANON == UP["submitter_anonymization"]["value"], "Sub-X rule differs from analysis/endpoints"
MODEL_LABEL = UP["model_labels"]["value"]


def acc_class(r):
    if not r.acc_per_node or r.acc_mem is None:
        return "CPU"
    dm = re.search(r"NVL(\d+)", str(r.acc_ic))
    return "%s %s, %d per %s" % (r.acc_mem.replace(" ", "~"), r.acc_memtype, r.acc_per_node,
                                 "tray, %s-way domain" % dm.group(1) if dm else "server")


P["acc_long"] = P.apply(acc_class, axis=1)
# classes that differ only in stated capacity are merged in analysis/endpoints (capacity printed as a range)
_merged = UP["accel_classes_merged_on_capacity"]["value"]


def _merge_cap(c):
    m = re.match(r"^([\d.]+)~GB (.*)$", c)
    if m and m.group(2) in _merged:
        return "%g--%g~GB %s" % (min(_merged[m.group(2)]), max(_merged[m.group(2)]), m.group(2))
    return c


P["acc_long"] = P.acc_long.map(_merge_cap)
# Acc-k codes as in analysis/endpoints/plot.py (first appearance in Table 2 row order)
ACC_CODE = {}
for r in UP["table2_rows"]["value"]:
    c = r["accel_class"]
    if c.startswith("CPU"):
        continue
    if c not in ACC_CODE:
        ACC_CODE[c] = "Acc-%d" % (1 + len(ACC_CODE))
ACC_CODE["CPU"] = "CPU"
P["acc"] = P.acc_long.map(ACC_CODE)
assert P.acc.notna().all(), "accelerator class not in Table 2"
assert ACC_CODE.get("288~GB HBM3e, 4 per tray, 72-way domain") == "Acc-1"
assert ACC_CODE.get("288~GB HBM4, 4 per tray, 72-way domain") == "Acc-2"
assert ACC_CODE.get("141~GB HBM3e, 8 per server") == "Acc-3"
P["sub"] = P.submitter.map(ANON)
P["model_label"] = P.model.map(MODEL_LABEL)
put("label_maps", {"accelerator_codes": {v: k for k, v in ACC_CODE.items() if v != "CPU"},
                   "model_labels_used": sorted(set(MODEL_LABEL.values()))}, "metadata",
    source="analysis/endpoints/results.json (submitter_anonymization re-derived and asserted; table2_rows accel_class; model_labels)")

# ---------------------------------------------------------------- rated power (Tier 3, as Table 2)
rules = open(RAW + INPUTS["rules"]).read()
of = re.search(r"overhead_fraction = (0\.\d+)\s+liquid.*?= (0\.\d+)\s+air", rules, re.S)
F_LIQ, F_AIR = float(of.group(1)), float(of.group(2))
d3 = dict((k, int(v.replace(",", ""))) for k, v in re.findall(r"\| NVIDIA (GB300|B300|B200|GB200) \| ([\d,]+) W \|", rules))
ARM = int(re.search(r"\| \*\*ARM\*\* \| ≤ 128 \| \*\*(\d+) W\*\*", rules).group(1))


def rated_kw(sp):
    """Tier-3 rule (rules s4.5.2, s4.5.2.1, Appendix D); same arithmetic as analysis/endpoints."""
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
                return float(ARM)
            for k in sorted(d3, key=len, reverse=True):
                if kind == "acc" and k in mdl:
                    return float(d3[k])
            raise ValueError("no TDP for " + mdl)
        cpu = c["cpu"]["count_per_node"] * comp(c["cpu"], "cpu")
        acc = c["accelerator"]["count_per_node"] * (comp(c["accelerator"], "acc") if c["accelerator"]["count_per_node"] else 0.0)
        su = c.get("scale_up_network") or {}
        suw = su["aggregate_bandwidth_tbps"] * 8 * su["energy_per_bit_pj"]["value_pj"] if su.get("method") == "bandwidth_estimate" else 0.0
        tot += (cpu + acc + suw) * n * (1 + f)
    return tot / 1000, len(sp["node_sets"]), sum(ns["nodes_provisioned"] for ns in sp["node_sets"])


up_kw = {(r["cohort"], r["package"]): r["rated_kw"] for r in UP["table2_rows"]["value"]}

# ---------------------------------------------------------------- Part B: curves, frontiers
TGT_GRID = TARGETS


def frontier(pts):
    """pts: list of (x, y, idx). Non-dominated set sorted by x ascending."""
    keep = []
    for i, (x, y, k) in enumerate(pts):
        dom = any((x2 >= x and y2 >= y and (x2 > x or y2 > y)) for j, (x2, y2, _) in enumerate(pts) if j != i)
        if not dom:
            keep.append((x, y, k))
    return sorted(keep)


def interp(fr, xs):
    """Log-log linear interpolation on frontier fr (sorted by x); NA outside [min x, max x]."""
    fx = np.array([a[0] for a in fr])
    fy = np.array([a[1] for a in fr])
    out = []
    for xq in xs:
        if xq < fx.min() or xq > fx.max():
            out.append(None)
            continue
        if len(fx) == 1:
            out.append(float(fy[0]))
            continue
        out.append(float(np.exp(np.interp(np.log(xq), np.log(fx), np.log(fy)))))
    return out


def bracket(fr, xq):
    """The frontier points interp() uses at xq: [(idx, weight)], one point when xq is a frontier x (or the
    frontier has one point), else the two neighbors with their log-log weights. None outside the range."""
    fx = [a[0] for a in fr]
    if xq < min(fx) or xq > max(fx):
        return None
    for a in fr:
        if a[0] == xq:
            return [(a[2], 1.0)]
    for a, b in zip(fr, fr[1:]):
        if a[0] < xq < b[0]:
            w = (math.log(xq) - math.log(a[0])) / (math.log(b[0]) - math.log(a[0]))
            return [(a[2], 1.0 - w), (b[2], w)]
    return None


def step(fr, xs):
    """Measured operating point: largest y among frontier points with x >= xq; NA outside range."""
    fx = [a[0] for a in fr]
    out = []
    for xq in xs:
        if xq < min(fx) or xq > max(fx):
            out.append(None)
            continue
        out.append(float(max(a[1] for a in fr if a[0] >= xq)))
    return out


C = []
dup_key = collections.Counter((g.iloc[0]["sub"], g.iloc[0].acc, g.iloc[0].model_label, g.iloc[0].cohort)
                              for _, g in P.groupby(CURVE, sort=True))
for key, g in P.groupby(CURVE, sort=True):
    g = g.sort_values("concurrency")
    a = g.iloc[0]
    sp = jload(os.path.join(os.path.dirname(os.path.dirname(a.pdir)), "system_power.json"))
    kw, n_sets, n_prov = rated_kw(sp)
    ukw = up_kw[(a.cohort, a.submission_package)]
    assert abs(round(kw, 2) - ukw) < 1e-9, ("rated kW recompute differs from analysis/endpoints", kw, ukw)
    pts = [(float(r.x), float(r.tps), int(i)) for i, r in g.iterrows()]
    fr = frontier(pts)
    frx = {k for _, _, k in fr}
    # cohort as YY-MM style tag (11-C0, 11-C1, 12-C0); the package number is added where one submitter has several
    # curves of one model and accelerator class in one cohort (cohort 2026-12-C0)
    cid = "%s | %s | %s | %s" % (a["sub"], a.acc, a.model_label, a.cohort[5:])
    if dup_key[(a["sub"], a.acc, a.model_label, a.cohort)] > 1:
        cid += " | pkg " + a.submission_package.split(".")[-1]
    points = []
    for i, r in g.iterrows():
        tpot_ms = r.tpot_med_ns / 1e6
        points.append(dict(
            concurrency=int(r.concurrency), x=float(r.x), tps=float(r.tps), frontier=bool(i in frx),
            Q=float(r.x / (1000.0 / tpot_ms)), Q90=float(r.x / (1000.0 / (r.tpot_p90_ns / 1e6))),
            decode_rate_median=float(1000.0 / tpot_ms),
            S=float(r.ttft_total_ns / r.latency_total_ns),
            client_rate=float(r.osl_total / (r.latency_total_ns / 1e9)),
            D=float((r.tpot_med_ns / 1e9) * r.osl_total / ((r.latency_total_ns - r.ttft_total_ns) / 1e9)),
            nodes_used=(None if r.nodes_used is None or (isinstance(r.nodes_used, float) and math.isnan(r.nodes_used)) else int(r.nodes_used)),
            window_share=(None if r.window_share is None or (isinstance(r.window_share, float) and math.isnan(r.window_share))
                          else float(r.window_share)),
        ))
    C.append(dict(
        id=cid, sub=a["sub"], acc=a.acc, model_label=a.model_label, model=a.model, cohort=a.cohort,
        agentic=bool(a.agentic), ds_label=a.ds_name, trays=int(g.nodes.max()), accelerators=int(g.total_acc.max()),
        acc_per_tray=int(a.acc_per_node), rated_kw=kw, rated_node_sets=n_sets, rated_trays=n_prov,
        n_points=int(len(g)), n_dominated=int(len(g) - len(fr)), points=points,
        frontier=[[x, y] for x, y, _ in fr],
        peak=float(g.tps.max()), x_min=float(min(x for x, _, _ in fr)), x_max=float(max(x for x, _, _ in fr)),
        T_interp={str(t): v for t, v in zip(TARGETS, interp(fr, TARGETS))},
        T_step={str(t): v for t, v in zip(TARGETS, step(fr, TARGETS))},
        _fr=fr, _raw=dict(submitter=a.submitter, package=a.submission_package, system=a.system, pdir0=a.pdir),
    ))
CID = {c["id"]: c for c in C}
assert len(CID) == len(C) == len(UP["table2_rows"]["value"]), len(C)  # one curve per Table 2 row
MT = [c for c in C if c["agentic"]]
put("n_curves", len(C), "count", formula="group by " + ", ".join(CURVE))
put("n_multiturn_curves", len(MT), "count")
put("n_multiturn_points", sum(c["n_points"] for c in MT), "count")
# P99 time to first token at each multi-turn curve's peak-throughput point
_pk = []
for _k, _g in P[P.agentic].groupby(CURVE):
    _r = _g.loc[_g.tps.idxmax()]
    _pk.append((float(_r.ttft_p99_ns) / 1e9, "|".join(str(x) for x in _k), int(_r.concurrency)))
_pk.sort()
_v = [x[0] for x in _pk]
put("mt_peak_ttft_p99_s", {"min": _v[0], "median": float(pd.Series(_v).median()), "max": _v[-1],
                           "per_curve_sorted": [{"curve": c, "peak_concurrency": cc, "ttft_p99_s": t} for t, c, cc in _pk]},
    "derived", n=len(_pk),
    formula="per multi-turn curve: result_summary ttft.percentiles['99.0'] at the point of highest tps, in seconds",
    source="result_summary.json of each point (via " + INPUTS["csv_v1.0"] + " source_path)")
put("dominated_points", {c["id"]: c["n_dominated"] for c in C}, "count",
    formula="points of a curve dominated by another point of the same curve (x>= and y>=, one strict)")
put("targets_tok_s_user", TARGETS, "declared", source="PREREG.md s2")
# wording support. The top of the pre-set per-user target grid (the "fastest" target a pair can share) and
# the name of the interpolation rule every T_interp, R_interp and overlay value uses.
put("targets_top_tok_s_user", max(TARGETS), "declared", source="PREREG.md s2", formula="max(targets_tok_s_user)")
put("interpolation_rule", {"name": "log-log linear interpolation",
                           "definition": "T(x*) = exp(interp(log x*, log x_frontier, log y_frontier)) between the two "
                                         "frontier points that bracket x*; NA outside the frontier's x range",
                           "secondary": "step: largest measured y among frontier points with x >= x* (T_step)"},
    "declared", source="PREREG.md s2")


def ratio(a, b):
    return None if a is None or b is None else a / b


per_curve = {}
for c in C:
    per_curve[c["id"]] = dict(
        model=c["model_label"], acc=c["acc"], sub=c["sub"], cohort=c["cohort"][5:], agentic=c["agentic"],
        points=c["n_points"], trays=c["trays"], accelerators=c["accelerators"], rated_kw=round(c["rated_kw"], 4),
        peak_tps=c["peak"], x_range=[c["x_min"], c["x_max"]],
        T_interp=c["T_interp"], T_step=c["T_step"],
        frac_peak_interp={t: ratio(v, c["peak"]) for t, v in c["T_interp"].items()},
        frac_peak_step={t: ratio(v, c["peak"]) for t, v in c["T_step"].items()},
    )
put("per_curve", per_curve, "measured",
    formula="peak = max tps; T_interp(x*) = exp(interp(log x*, log x_frontier, log y_frontier)), NA outside frontier x range; "
            "T_step(x*) = max y over frontier points with x >= x*, same NA rule; frac_peak = T/peak (derived)",
    source=RS_SRC, note="T and peak are measured tps or log-log interpolations between measured points; frac_peak is derived")
put("interactivity_ceiling", {c["id"]: c["x_max"] for c in C}, "measured",
    formula="max e2e_avg_interactivity over the curve's frontier (= max over all points)", source=RS_SRC)


# ---------------------------------------------------------------- Part C: generational pairs
def find(sub, acc, model_label, label=None):
    m = [c for c in MT if c["sub"] == sub and c["acc"] == acc and c["model_label"] == model_label
         and (label is None or c["ds_label"] == label)]
    return m


gens = []
for sub in sorted({c["sub"] for c in MT}):
    for model in sorted({c["model"] for c in MT}):
        for label in sorted({c["ds_label"] for c in MT}):
            a1 = [c for c in MT if c["sub"] == sub and c["model"] == model and c["ds_label"] == label and c["acc"] == "Acc-1"]
            a2 = [c for c in MT if c["sub"] == sub and c["model"] == model and c["ds_label"] == label and c["acc"] == "Acc-2"]
            # a generation pair holds scale fixed: when a submitter has several curves of one class, keep the
            # pair with equal accelerator counts (cohort 2026-12-C0 adds a 24-accelerator HBM4 curve)
            if len(a1) > 1 or len(a2) > 1:
                a1, a2 = ([x for x in a1 if any(x["accelerators"] == y["accelerators"] for y in a2)],
                          [y for y in a2 if any(x["accelerators"] == y["accelerators"] for x in a1)])
            if a1 and a2:
                assert len(a1) == 1 and len(a2) == 1
                gens.append((a1[0], a2[0]))
assert len(gens) == 3 and all(a["sub"] == "Sub-A" for a, _ in gens), [(a["id"], b["id"]) for a, b in gens]
GNAME = {"35B MoE (3B active)": "G1", "552B MoE": "G2", "largest MoE": "G3"}


def shared_grid(c1, c2):
    lo, hi = max(c1["x_min"], c2["x_min"]), min(c1["x_max"], c2["x_max"])
    if lo > hi:
        return None, None, None
    xs = [float(v) for v in np.clip(np.exp(np.linspace(math.log(lo), math.log(hi), GRID_N)), lo, hi)]
    return xs, lo, hi


def pair_stats(c1, c2):
    """Ratio c2/c1 on the shared range and at the targets (primary and step)."""
    xs, lo, hi = shared_grid(c1, c2)
    out = dict(shared_range=[lo, hi])
    out["R_interp"] = {str(t): ratio(c2["T_interp"][str(t)], c1["T_interp"][str(t)]) for t in TARGETS}
    out["R_step"] = {str(t): ratio(c2["T_step"][str(t)], c1["T_step"][str(t)]) for t in TARGETS}
    if xs:
        r = np.array(interp(c2["_fr"], xs)) / np.array(interp(c1["_fr"], xs))
        out["grid"] = dict(min=float(r.min()), max=float(r.max()), geomean=float(np.exp(np.log(r).mean())),
                           x_at_min=float(xs[int(r.argmin())]), x_at_max=float(xs[int(r.argmax())]))
        out["grid_series"] = [[float(x), float(v)] for x, v in zip(xs, r)]
        # log y of each frontier is piecewise linear in log x, so log R is piecewise
        # linear between the union of the two frontiers' vertices and its extremes over the shared range lie at a
        # vertex (or at the range ends). Evaluate R at those vertices as well as on the grid; "sup" holds the
        # extremes over grid and vertices, with the curve and concurrency of the vertex where each falls.
        conc = {id(c): {p["x"]: p["concurrency"] for p in c["points"] if p["frontier"]} for c in (c1, c2)}
        vx = sorted({(x, "a") for x, _, _ in c1["_fr"] if lo <= x <= hi} | {(x, "b") for x, _, _ in c2["_fr"] if lo <= x <= hi})
        rv = np.array(interp(c2["_fr"], [x for x, _ in vx])) / np.array(interp(c1["_fr"], [x for x, _ in vx]))
        cand = [(float(v), float(x), "grid", None, None) for x, v in zip(xs, r)]
        cand += [(float(v), float(x), "vertex", (c1 if w == "a" else c2)["id"], conc[id(c1 if w == "a" else c2)][x])
                 for (x, w), v in zip(vx, rv)]
        mx, mn = max(cand), min(cand)
        out["sup"] = dict(min=mn[0], max=mx[0], x_at_min=mn[1], x_at_max=mx[1], min_at=mn[2], max_at=mx[2],
                          min_vertex_curve=mn[3], min_vertex_concurrency=mn[4],
                          max_vertex_curve=mx[3], max_vertex_concurrency=mx[4], vertices=len(vx))
    out["peak_ratio"] = c2["peak"] / c1["peak"]
    return out


gen_out = {}
for c1, c2 in gens:
    g = GNAME[c1["model_label"]]
    s = pair_stats(c1, c2)
    kwr = c2["rated_kw"] / c1["rated_kw"]
    s["acc1_curve"], s["acc2_curve"] = c1["id"], c2["id"]
    s["dataset_label"] = c1["ds_label"]
    s["rated_kw"] = [c1["rated_kw"], c2["rated_kw"]]
    s["kw_ratio"] = kwr
    s["accelerators"] = [c1["accelerators"], c2["accelerators"]]
    s["per_kw_peak_ratio"] = s["peak_ratio"] / kwr
    s["per_kw_R_interp"] = {t: (None if v is None else v / kwr) for t, v in s["R_interp"].items()}
    if "grid" in s:
        s["per_kw_grid"] = {k: (v / kwr if k in ("min", "max", "geomean") else v) for k, v in s["grid"].items()}
    # largest target inside the shared range
    inside = [t for t in TARGETS if s["R_interp"][str(t)] is not None]
    tmax = max(inside) if inside else None
    s["largest_shared_target"] = tmax
    s["H1_R_over_P"] = (s["R_interp"][str(tmax)] / s["peak_ratio"]) if tmax else None
    s["H1_holds"] = bool(tmax and s["H1_R_over_P"] > H1_MARGIN)
    s["H1scratch_peak_in_band"] = H1S_PEAK[0] <= s["peak_ratio"] <= H1S_PEAK[1]
    # the measured points R at the largest shared target interpolates
    # between, with each point's timed-window turn share; and the share at each curve's peak.
    if tmax:
        br = {}
        for side, c in (("acc1", c1), ("acc2", c2)):
            pts_by_x = {p["x"]: p for p in c["points"]}
            fx = {k: x for x, _, k in c["_fr"]}
            br[side] = [{"concurrency": pts_by_x[fx[k]]["concurrency"], "weight": w,
                         "window_share": pts_by_x[fx[k]]["window_share"]} for k, w in bracket(c["_fr"], float(tmax))]
        s["bracketing_points_at_largest_shared_target"] = br
        pk = {side: max(c["points"], key=lambda p: p["tps"]) for side, c in (("acc1", c1), ("acc2", c2))}
        s["peak_points"] = {side: {"concurrency": p["concurrency"], "window_share": p["window_share"]} for side, p in pk.items()}
    # sensitivity: rules 4.5.3 per-point normalization (nodes_used / provisioned trays)
    sens = None
    if any(p["nodes_used"] is not None and p["nodes_used"] != c["trays"] for c in (c1, c2) for p in c["points"]):
        def perkw_frontier(c):
            pts = [(p["x"], p["tps"] / (c["rated_kw"] * (p["nodes_used"] or c["trays"]) / c["rated_trays"]), i)
                   for i, p in enumerate(c["points"])]
            return frontier(pts)
        f1, f2 = perkw_frontier(c1), perkw_frontier(c2)
        sens = {"R_interp_per_point_kw": {str(t): ratio(b, a) for t, a, b in zip(TARGETS, interp(f1, TARGETS), interp(f2, TARGETS))},
                "peak_ratio_per_point_kw": max(y for _, y, _ in f2) / max(y for _, y, _ in f1)}
    s["sensitivity_rules_4_5_3"] = sens
    gen_out[g] = s
g1 = gen_out["G1"]
put("gen_pairs", {k: {kk: vv for kk, vv in v.items() if kk != "grid_series"} for k, v in gen_out.items()}, "derived",
    formula="R(x*) = T_Acc-2(x*)/T_Acc-1(x*); grid = 64 log-spaced x in the shared frontier range, primary interpolation; "
            "peak_ratio = peak_Acc-2/peak_Acc-1; per_kw = ratio / (rated_kw_Acc-2/rated_kw_Acc-1) with Table 2 provisioned ratings; "
            "H1 holds when R(largest shared target)/peak_ratio > %.2f" % H1_MARGIN,
    source=RS_SRC + "; results/<system>/system_power.json (Tier 3)",
    note="G1 and G2 compare a C0 curve with a C1 curve; software stacks may differ. Rated kW is a provisioned rating, not measured power.")
put("H1_margin", H1_MARGIN, "prereg", note="pre-registered threshold (PREREG.md): H1 holds when R at the largest shared target exceeds H1_margin times the ratio of peaks")
put("H1_summary", {k: {"holds": v["H1_holds"], "peak_ratio": v["peak_ratio"],
                       "largest_shared_target": v["largest_shared_target"],
                       "R_at_largest_shared_target": (v["R_interp"][str(v["largest_shared_target"])] if v["largest_shared_target"] else None),
                       "R_over_P": v["H1_R_over_P"]} for k, v in gen_out.items()}, "derived")
put("H1_scratch", {"peak_ratios_in_[1.6,2.0]": {k: v["H1scratch_peak_in_band"] for k, v in gen_out.items()},
                   "G1_R200": g1["R_interp"]["200"],
                   "G1_R200_in_[2.6,3.2]": (None if g1["R_interp"]["200"] is None else H1S_R200[0] <= g1["R_interp"]["200"] <= H1S_R200[1])},
    "derived")


# for artifact/numbers. The paper prints ranges over the three system-generation pairs ("1.83 to 1.88",
# "2.8 to 4.7") and over each model's curves ("0.83 to 0.98"); these keys store those minima and maxima so each
# printed bound is read from one stored value. No new computation: every value is a min or max of keys above.
def _lo_hi(vals):
    vals = [v for v in vals if v is not None]
    return {"min": min(vals), "max": max(vals), "n": len(vals)} if vals else None


def _per_point_kw_R(v):
    # R per rated kW at the largest shared target, with each point's rating scaled by the nodes it engages
    # (rules 4.5.3); where no point engages fewer nodes than provisioned, that equals per_kw_R_interp
    t = str(v["largest_shared_target"])
    sens = v["sensitivity_rules_4_5_3"]
    return sens["R_interp_per_point_kw"][t] if sens else v["per_kw_R_interp"][t]


def _per_point_kw_peak(v):
    sens = v["sensitivity_rules_4_5_3"]
    return sens["peak_ratio_per_point_kw"] if sens else v["per_kw_peak_ratio"]


put("gen_pairs_range", {
    "peak_ratio": _lo_hi([v["peak_ratio"] for v in gen_out.values()]),
    "R_at_largest_shared_target": _lo_hi([v["R_interp"][str(v["largest_shared_target"])] for v in gen_out.values()
                                          if v["largest_shared_target"]]),
    # measured points only, best throughput at the target or faster
    "R_step_at_largest_shared_target": _lo_hi([v["R_step"][str(v["largest_shared_target"])] for v in gen_out.values()
                                               if v["largest_shared_target"]]),
    "kw_ratio": _lo_hi([v["kw_ratio"] for v in gen_out.values()]),
    # timed-window turn share over the points the fast-rate ratios interpolate between (both curves, all pairs)
    "window_share_bracketing_points": _lo_hi([b_["window_share"] for v in gen_out.values() if v["largest_shared_target"]
                                              for side in ("acc1", "acc2")
                                              for b_ in v["bracketing_points_at_largest_shared_target"][side]]),
    "window_share_peak_points": _lo_hi([p_["window_share"] for v in gen_out.values() for p_ in v["peak_points"].values()]),
    "per_point_kw_peak_ratio": _lo_hi([_per_point_kw_peak(v) for v in gen_out.values()]),
    "per_point_kw_R_at_largest_shared_target": _lo_hi([_per_point_kw_R(v) for v in gen_out.values()
                                                       if v["largest_shared_target"]]),
}, "derived", formula="min and max over gen_pairs G1..G3 of the named field; per_point_kw_* use "
                      "sensitivity_rules_4_5_3 where present, else the provisioned per_kw value")
put("frac_peak_range_by_model", {
    str(t): {m: {"interp": _lo_hi([per_curve[c["id"]]["frac_peak_interp"][str(t)] for c in MT if c["model_label"] == m]),
                 "step": _lo_hi([per_curve[c["id"]]["frac_peak_step"][str(t)] for c in MT if c["model_label"] == m])}
             for m in sorted({c["model_label"] for c in MT})}
    for t in TARGETS}, "derived",
    formula="per target and model label: min and max of per_curve frac_peak_interp / frac_peak_step over the multi-turn "
            "curves that reach the target (curves outside their frontier range are NA and left out; n counts the rest)")

# ---------------------------------------------------------------- Part D: dataset identity
readme = open(RAW + INPUTS["agentic_readme"]).read()
OFFICIAL_SHA = re.search(r"dataset SHA-256 is\s*`([0-9a-f]{64})`", readme).group(1)
DS_SIZE = int(re.search(r"official dataset\s+contains (\d+) trajectories", readme).group(1))
put("official_dataset", {"sha256": OFFICIAL_SHA, "trajectories": DS_SIZE}, "declared",
    source=INPUTS["agentic_readme"] + " (Dataset; Dataset Size)")
TEXT_EXT = (".md", ".yaml", ".yml", ".json", ".sh", ".py", ".txt", ".adoc", ".toml", ".cfg", ".ini", ".env")


def pkg_root(c):
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(c["_raw"]["pdir0"]))))


def pkg_files(c):
    root = pkg_root(c)
    out = {}
    for f in sorted(glob.glob(root + "/**/*", recursive=True)):
        if os.path.isfile(f):
            out[os.path.relpath(f, root)] = f
    return out


spec_yaml = {"qwen3_6-35b-a3b": "qwen_agentic_benchmark.yaml", "deepseek-v4_1-flash": "dsv4_agentic_benchmark.yaml",
             "kimi-k3": "kimi_agentic_benchmark.yaml"}
ident = {}
srcsha = {}
for c in MT:
    files = pkg_files(c)
    hits = [rel for rel, f in files.items() if f.endswith(TEXT_EXT) and OFFICIAL_SHA in open(f, errors="ignore").read()]
    g = P[(P.submission_package == c["_raw"]["package"]) & (P.system == c["_raw"]["system"]) & (P.cohort == c["cohort"])]
    bases = sorted({os.path.basename(s) for s in g.ds_path})
    bound = sorted({b for b in bases for s in g.point_ds_name if b in s and OFFICIAL_SHA in s})
    ntr = [None if n is None or (isinstance(n, float) and math.isnan(n)) else float(n) for n in g.n_traj.tolist()]
    traj_ok = all(n is not None and n.is_integer() and n > 0 and int(n) % DS_SIZE == 0 for n in ntr)
    samp = sorted(set(g.sampling))
    flg = sorted(set(g["flags"]))
    spec = yload(RAW + EP + "agentic_specs/" + spec_yaml[c["model"]])
    smp = spec.get("model_params") or {}
    spec_samp = {k: smp.get(k) for k in ["temperature", "top_p", "top_k", "max_new_tokens", "presence_penalty", "repetition_penalty"]}
    cur_samp = json.loads(samp[0])
    spec_diff = {k: [spec_samp[k], cur_samp.get(k)] for k in spec_samp if spec_samp[k] is not None and spec_samp[k] != cur_samp.get(k)}
    dmd = [f for rel, f in files.items() if rel == "docs/dataset.md"]
    ident[c["id"]] = dict(
        D1_official_sha_files=len(hits), D1=bool(hits),
        D1_where=sorted({("point.yaml" if h.endswith("point.yaml") else "docs/dataset.md" if h.endswith("dataset.md")
                          else "src/" if h.startswith("src/") else h.split("/")[0]) for h in hits}),
        D2_path_basenames=bases, D2_basename_bound_to_sha_in_point_yaml=bound,
        D3=traj_ok, D3_trajectories=sorted({int(n) for n in ntr if n is not None}), D3_missing=sum(n is None for n in ntr),
        D4_sampling=samp, D4_flags=flg, D4_values_unique_within_curve=(len(samp) == 1 and len(flg) == 1),
        spec_yaml_sampling_differences=spec_diff,
        dataset_label_config=sorted(set(g.ds_name)), dataset_label_point_yaml=sorted(set(g.point_dataset)),
        dataset_label_csv=sorted(set(g.dataset_csv)), package_label=c["_raw"]["package"].split(".")[-2],
        docs_dataset_md_sha256=(sha256(dmd[0]) if dmd else None),
        containers=sorted({x for s in g.containers for x in json.loads(s)}),
    )
    srcsha[c["id"]] = {sha256(f) for rel, f in files.items() if rel.startswith("src/")}
put("dataset_identity_per_curve", ident, "metadata",
    formula="D1 official SHA-256 (parsed from README) appears in a package text file; D2 config path basename and point.yaml binding; "
            "D3 every num_trajectories_to_issue a positive multiple of %d; D4 sampling and agentic flags" % DS_SIZE,
    note="the dataset file is not in data/raw; identity is declared by the submitter, not verified by hashing the file. "
         "Container strings may name products: audit use only, not for print")
# for artifact/numbers. Sec. V-D prints "11 of the 12 multi-turn curves carry the official dataset hash".
put("official_dataset_hash_curves", sum(bool(v["D1"]) for v in ident.values()), "count", n=len(ident),
    formula="multi-turn curves whose package carries the official dataset SHA-256 (D1 of dataset_identity_per_curve)")


def overlay_verdict(ca, cb):
    ia, ib = ident[ca["id"]], ident[cb["id"]]
    fails = []
    if not ia["D1"]:
        fails.append("D1 (%s declares no official SHA-256)" % ca["id"])
    if not ib["D1"]:
        fails.append("D1 (%s declares no official SHA-256)" % cb["id"])
    if not (ia["D3"] and ib["D3"]):
        fails.append("D3")
    if not (ia["D4_values_unique_within_curve"] and ib["D4_values_unique_within_curve"]
            and ia["D4_sampling"] == ib["D4_sampling"] and ia["D4_flags"] == ib["D4_flags"]):
        fails.append("D4")
    return ("shared (declared)" if not fails else "not established"), fails


overlays = {}
for model in sorted({c["model_label"] for c in MT}):
    for acc in sorted({c["acc"] for c in MT}):
        grp = sorted([c for c in MT if c["model_label"] == model and c["acc"] == acc], key=lambda c: c["id"])
        subs = {c["sub"] for c in grp}
        if len(subs) < 2:
            continue
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                ca, cb = grp[i], grp[j]
                if ca["sub"] == cb["sub"]:
                    continue
                v, fails = overlay_verdict(ca, cb)
                s = pair_stats(ca, cb)
                inband = [abs(math.log(r)) <= math.log(H2_BAND) for r in s["R_interp"].values() if r is not None]
                grid_ok = ("grid" in s and s["grid"]["max"] <= H2_BAND and s["grid"]["min"] >= 1 / H2_BAND)
                ua, ub = srcsha[ca["id"]], srcsha[cb["id"]]
                ka = {m for s_ in ident[ca["id"]]["containers"] for m in re.findall(r"sha256:([0-9a-f]{64})", s_)}
                kb = {m for s_ in ident[cb["id"]]["containers"] for m in re.findall(r"sha256:([0-9a-f]{64})", s_)}
                overlays["%s  vs  %s" % (ca["id"], cb["id"])] = dict(
                    model=model, acc=acc, dataset_verdict=v, dataset_fails=fails,
                    labels=[ca["ds_label"], cb["ds_label"]],
                    R_interp_b_over_a=s["R_interp"], R_step_b_over_a=s["R_step"],
                    grid=s.get("grid"), shared_range=s["shared_range"], peak_ratio=s["peak_ratio"],
                    sup=s.get("sup"),
                    max_fold_difference=(max(s["sup"]["max"], 1 / s["sup"]["min"]) if "sup" in s else None),
                    max_fold_difference_at=((("max" if s["sup"]["max"] >= 1 / s["sup"]["min"] else "min"))
                                            if "sup" in s else None),
                    max_fold_difference_grid=(max(s["grid"]["max"], 1 / s["grid"]["min"]) if "grid" in s else None),
                    within_band_all_targets=bool(inband) and all(inband), within_band_grid=bool(grid_ok),
                    H2_holds=(v == "shared (declared)" and bool(inband) and all(inband) and bool(grid_ok)),
                    shared_recipe=dict(src_files=[len(ua), len(ub)], identical_src_files=len(ua & ub),
                                       jaccard=(len(ua & ub) / len(ua | ub) if ua | ub else None),
                                       container_digests=[len(ka), len(kb)], identical_container_digests=len(ka & kb)),
                )
put("overlays", overlays, "derived",
    formula="R = T_b/T_a at targets and on the 64-point shared grid; max_fold_difference = max(R, 1/R) over the grid and the "
            "frontier vertices of both curves in the shared range (sup), max_fold_difference_grid over the grid only; "
            "H2 (pre-registered, unchanged) holds when dataset verdict is shared and every R in "
            "[1/%.2f, %.2f]; shared_recipe: identical src/ files by SHA-256, Jaccard over distinct file contents, and whether "
            "any serving container sha256 digest is identical" % (H2_BAND, H2_BAND),
    source=RS_SRC + "; config.yaml, point.yaml, system_desc.json, src/ of each package")

# ---------------------------------------------------------------- Part E: prefill-overhead ratio
q_curve = {}
for c in C:
    Q = np.array([p["Q"] for p in c["points"]])
    Q90 = np.array([p["Q90"] for p in c["points"]])
    S_ = np.array([p["S"] for p in c["points"]])
    q_curve[c["id"]] = dict(model=c["model_label"], acc=c["acc"], agentic=c["agentic"],
                            Q=[float(Q.min()), float(np.median(Q)), float(Q.max())],
                            Q90=[float(Q90.min()), float(np.median(Q90)), float(Q90.max())],
                            S=[float(S_.min()), float(np.median(S_)), float(S_.max())])
put("prefill_ratio_per_curve", q_curve, "derived",
    formula="Q = e2e_avg_interactivity / (1000 / (tpot.median/1e6)); Q90 uses tpot.percentiles.90.0; "
            "S = ttft.total / latency.total; each as [min, median, max] over the curve's points",
    source=RS_SRC)


def spearman(a, b):
    ra = pd.Series(a).rank().values
    rb = pd.Series(b).rank().values
    return float(np.corrcoef(ra, rb)[0, 1])


allmt = [p for c in MT for p in c["points"]]
put("Q90_above_1_points", int(sum(p["Q90"] > 1 for c in C for p in c["points"])), "count", n=sum(c["n_points"] for c in C),
    formula="points with e2e_avg_interactivity > 1000 / (tpot p90 ms), i.e. tps_per_user below the whole-turn rate")
put("Q_vs_S_spearman_multiturn", spearman([p["Q"] for p in allmt], [p["S"] for p in allmt]), "derived",
    n=len(allmt), formula="Spearman rank correlation of Q with S over all multi-turn points")
q552 = [v for k, v in q_curve.items() if v["agentic"] and v["model"] == "552B MoE"]
ctrl = [v for k, v in q_curve.items() if (not v["agentic"]) or (v["model"].startswith("35B") and v["acc"] != "CPU")]
cpu35 = [v for k, v in q_curve.items() if v["acc"] == "CPU"]
h3 = all(v["Q"][1] < H3_552_MAX for v in q552) and all(v["Q"][1] >= H3_CTRL_MIN for v in ctrl)
put("H3", {"holds": bool(h3),
           "552B_multiturn_median_Q": {k: v["Q"][1] for k, v in q_curve.items() if v in q552},
           "control_median_Q": {k: v["Q"][1] for k, v in q_curve.items() if v in ctrl},
           "cpu_35B_Q": cpu35[0]["Q"] if cpu35 else None,
           "552B_Q_range_all_points": [min(v["Q"][0] for v in q552), max(v["Q"][2] for v in q552)],
           "control_Q_range_all_points": [min(v["Q"][0] for v in ctrl), max(v["Q"][2] for v in ctrl)],
           "scratch_552B_range_in_[0.35,0.80]": (H3S_552[0] <= min(v["Q"][0] for v in q552) and max(v["Q"][2] for v in q552) <= H3S_552[1]),
           "scratch_control_range_in_[0.85,1.05]": (H3S_CTRL[0] <= min(v["Q"][0] for v in ctrl) and max(v["Q"][2] for v in ctrl) <= H3S_CTRL[1])},
    "derived", formula="holds when every 552B multi-turn curve has median Q < %.2f and every control curve (single-turn; 35B multi-turn on "
                       "accelerators) has median Q >= %.2f" % (H3_552_MAX, H3_CTRL_MIN))
put("H3_counts", {"curves_552B": len(q552),
                  "curves_552B_below_max": int(sum(v["Q"][1] < H3_552_MAX for v in q552)),
                  "q_max_552B": H3_552_MAX,
                  "q_min_controls": H3_CTRL_MIN,
                  "controls_hold": bool(all(v["Q"][1] >= H3_CTRL_MIN for v in ctrl))},
    "count", note="counts behind H3 for the prose (2026-12-05 audit, finding H15); the thresholds are the PREREG constants")
# ---- post-hoc (NOT pre-registered; added after seeing H3 and the S values): decomposition Q = (1 - S) x D
allp = [p for c in C for p in c["points"]]
put("x_vs_client_token_rate_max_abs_rel_diff", float(max(abs(p["x"] - p["client_rate"]) / p["x"] for p in allp)), "derived",
    n=len(allp), formula="max over points |e2e_avg_interactivity - output_sequence_lengths.total / (latency.total/1e9)| / e2e_avg_interactivity",
    note="post-hoc check: whether the published scalar equals total output tokens over total client-observed turn latency")
put("Q_decomposition_post_hoc", {c["id"]: dict(model=c["model_label"], acc=c["acc"], agentic=c["agentic"],
                                               one_minus_S=[float(np.min([1 - p["S"] for p in c["points"]])), float(np.median([1 - p["S"] for p in c["points"]])), float(np.max([1 - p["S"] for p in c["points"]]))],
                                               D=[float(np.min([p["D"] for p in c["points"]])), float(np.median([p["D"] for p in c["points"]])), float(np.max([p["D"] for p in c["points"]]))],
                                               identity_max_abs_err=float(max(abs(p["Q"] - (1 - p["S"]) * p["D"] * (p["x"] / p["client_rate"])) for p in c["points"])))
                                     for c in C}, "derived",
    formula="D = (tpot.median/1e9) x output_sequence_lengths.total / ((latency.total - ttft.total)/1e9), i.e. median per-response TPOT over "
            "token-weighted post-first-token time per token; Q = (1 - S) x D x (x / client token rate); [min, median, max] per curve",
    note="POST-HOC, not pre-registered. Separates the time-before-first-token share (1 - S) from the decode-side gap D")


# ---------------------------------------------------------------- Part F: model ratios, ceilings
PREREG_COHORTS = ("2026-11-C0", "2026-11-C1")
model_sets = {}
for sub, acc in [("Sub-A", "Acc-1"), ("Sub-A", "Acc-2"), ("Sub-C", "Acc-1")]:
    # H5a was registered on 2026-11-24 over cohorts 2026-11-C0 and 2026-11-C1 (PREREG.md), where each (submitter,
    # platform) has one curve per model; later cohorts add a second Sub-A HBM4 curve of one model (24 accelerators),
    # so this test keeps the registered cohorts
    grp = {}
    for c in MT:
        if c["sub"] == sub and c["acc"] == acc and c["cohort"] in PREREG_COHORTS:
            assert c["model_label"] not in grp, (sub, acc, c["id"])
            grp[c["model_label"]] = c
    res = {}
    for ma in sorted(grp):
        for mb in sorted(grp):
            if ma >= mb:
                continue
            ca, cb = grp[ma], grp[mb]
            ta = {t: (None if v is None else v / ca["accelerators"]) for t, v in ca["T_interp"].items()}
            tb = {t: (None if v is None else v / cb["accelerators"]) for t, v in cb["T_interp"].items()}
            r = {t: (None if ta[t] is None or tb[t] is None else max(ta[t], tb[t]) / min(ta[t], tb[t])) for t in ta}
            hi = {t: (None if ta[t] is None or tb[t] is None else (ma if ta[t] > tb[t] else mb)) for t in ta}
            sens = None
            if any(p["nodes_used"] for c in (ca, cb) for p in c["points"]):
                def eng_frontier(c):
                    return frontier([(p["x"], p["tps"] / ((p["nodes_used"] or c["trays"]) * c["acc_per_tray"]), i)
                                     for i, p in enumerate(c["points"])])
                fa, fb = eng_frontier(ca), eng_frontier(cb)
                ia_, ib_ = interp(fa, TARGETS), interp(fb, TARGETS)
                sens = {str(t): (None if x is None or y is None else max(x, y) / min(x, y)) for t, x, y in zip(TARGETS, ia_, ib_)}
            res["%s : %s" % (ma, mb)] = dict(per_acc_ratio_higher_over_lower=r, higher=hi, accelerators=[ca["accelerators"], cb["accelerators"]],
                                             sensitivity_per_engaged_accelerator=sens)
    model_sets["%s %s" % (sub, acc)] = res
allr = [v for s in model_sets.values() for pr in s.values() for v in pr["per_acc_ratio_higher_over_lower"].values() if v is not None]
put("model_ratios_per_accelerator", model_sets, "derived",
    formula="T_interp(x*) / provisioned accelerators (CSV total_accelerators) per curve; ratio = higher/lower; sensitivity divides by "
            "nodes_used x accelerators per tray where declared")
put("H5a", {"holds": bool(allr and max(allr) > H5A_RATIO), "max_ratio_any_set_any_target": (max(allr) if allr else None),
            "n_ratios": len(allr)}, "derived")
cpu = [c for c in MT if c["acc"] == "CPU"]
acc35 = [c for c in MT if c["acc"] != "CPU" and c["model"] == (cpu[0]["model"] if cpu else None)]
h5b = None
if cpu:
    h5b = dict(cpu_ceiling=cpu[0]["x_max"], min_accel_ceiling_same_model=min(c["x_max"] for c in acc35),
               holds=bool(cpu[0]["x_max"] < min(c["x_max"] for c in acc35) and H5B_RANGE[0] <= cpu[0]["x_max"] <= H5B_RANGE[1]))
put("H5b", h5b, "measured", formula="CPU frontier max x vs the minimum frontier max x over accelerator curves of the same model")

# ---------------------------------------------------------------- Part G: data freeze, rule lines
freeze = {}
for coh, tk in [("2026-11-C0", "tree_C0"), ("2026-11-C1", "tree_C1"), ("2026-12-C0", "tree_12C0")]:
    t = jload(RAW + INPUTS[tk])
    blobs = {e["path"]: e["sha"] for e in t["tree"] if e["type"] == "blob"}
    base = RAW + TREE + coh + "/"
    local = {}
    for f in glob.glob(base + "**/*", recursive=True, include_hidden=True):
        if os.path.isfile(f):
            local[os.path.relpath(f, base)] = f
    match = sum(1 for rel, f in local.items() if rel in blobs and blobs[rel] == git_blob_sha1(f))
    mism = sorted(rel for rel, f in local.items() if rel in blobs and blobs[rel] != git_blob_sha1(f))
    lonly = sorted(rel for rel in local if rel not in blobs)
    tonly = sorted(rel for rel in blobs if rel not in local)
    # result_summary files of the cohort's points specifically
    rsp = [os.path.relpath(os.path.join(p, "result_summary.json"), base) for p in P[P.cohort == coh].pdir]
    rs_match = sum(1 for rel in rsp if rel in blobs and blobs[rel] == git_blob_sha1(base + rel))
    freeze[coh] = dict(tree_sha=t["sha"], truncated=t.get("truncated"), local_files=len(local), tree_blobs=len(blobs),
                       blob_sha1_match=match, mismatch=len(mism), local_only=len(lonly), tree_only=len(tonly),
                       tree_only_by_basename=dict(collections.Counter(
                           (os.path.basename(x) if not x.endswith(".log") else "*.log") for x in tonly).most_common()),
                       result_summary_points=len(rsp), result_summary_match=rs_match)
rm = jload(RAW + INPUTS["raw_manifest"])
put("data_freeze", {"cohorts": freeze, "raw_manifest_pinned_upstream": {k: v for k, v in rm["pinned_upstream_commits"].items()
                                                                          if k.startswith("endpoints")},
                    "note": "raw_manifest calls these values pinned_upstream_commits; each equals the root tree SHA returned by the "
                            "trees API, so they identify the tree content. The commit SHA that points at each tree is not in data/raw."},
    "metadata", formula="git blob SHA-1 = sha1('blob <len>\\0' + bytes) of each local file vs the tree listing entry",
    source=INPUTS["tree_C0"] + ", " + INPUTS["tree_C1"] + ", " + INPUTS["tree_12C0"])
rl = rules.splitlines()
ln_e2e = [i + 1 for i, l in enumerate(rl) if l.startswith("| E2E Average Interactivity |")]
ln_chart = [i + 1 for i, l in enumerate(rl) if l.startswith("| **Agentic Pareto curve")]
ln_tpu = [i + 1 for i, l in enumerate(rl) if l.startswith("| TPS per User |")]
put("rule_lines", {"e2e_avg_interactivity_definition": ln_e2e, "agentic_publication_chart": ln_chart,
                   "tps_per_user_definition": ln_tpu, "rules_sha256": sha256(RAW + INPUTS["rules"]),
                   "s4_2_marked_tentative": "TENTATIVE" in rules[rules.index("### 4.2 Derived"):][:300]},
    "metadata", source=INPUTS["rules"])

# ---------------------------------------------------------------- Part H: figure series
fig = []
for c in sorted(MT, key=lambda c: (c["model_label"], c["acc"], c["sub"], c["cohort"])):
    fig.append(dict(id=c["id"], sub=c["sub"], acc=c["acc"], model=c["model_label"], cohort=c["cohort"][5:],
                    ds_label=c["ds_label"], accelerators=c["accelerators"], rated_kw=c["rated_kw"],
                    points=[dict(x=p["x"], tps=p["tps"], frontier=p["frontier"], c=p["concurrency"], Q=p["Q"]) for p in c["points"]],
                    frontier=c["frontier"]))
_drawn = [x for x in fig if x["acc"] != "CPU"]  # the curves Fig. 6a to c draws (multi-turn, accelerator)
put("dominated_points_drawn", {"points": sum(1 for x in _drawn for q in x["points"] if not q["frontier"]),
                               "curves": sum(1 for x in _drawn if any(not q["frontier"] for q in x["points"])),
                               "curves_drawn": len(_drawn), "curves_multiturn": len(fig)}, "count",
    formula="dominated (non-frontier) points among the curves drawn in Fig. 6a to c; the CPU curve is not drawn")
put("fig_series", fig, "measured", source=RS_SRC,
    note="per multi-turn curve: every point (x = e2e_avg_interactivity, tps = result_summary tps), frontier flag, concurrency, Q")
put("fig_gen_ratio_series", {k: dict(series=v.get("grid_series"), acc1=v["acc1_curve"], acc2=v["acc2_curve"],
                                     peak_ratio=v["peak_ratio"], kw_ratio=v["kw_ratio"]) for k, v in gen_out.items()},
    "derived", formula="R(x) on the 64-point shared grid (primary interpolation)")

# audit-only raw identifiers (never for print)
put("audit_curve_raw_ids", {c["id"]: c["_raw"] | {"pdir0": os.path.relpath(c["_raw"]["pdir0"], RAW), "package_root": os.path.relpath(pkg_root(c), RAW)} for c in C}, "metadata",  # paths stored relative to data/raw so results do not depend on the checkout location
    note="AUDIT ONLY: raw submitter, package, system strings name vendors and products; never print")

# ---------------------------------------------------------------- manifest
import matplotlib  # noqa: E402  (version record only)
man = {
    "script": os.path.relpath(__file__, ROOT), "script_sha256": sha256(__file__),
    "command": "/usr/local/bin/python3 analysis.py", "cwd": os.path.relpath(HERE, ROOT),
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": sys.version.split()[0], "platform": platform.platform(),
    "numpy": np.__version__, "pandas": pd.__version__, "pyyaml": yaml.__version__, "matplotlib": matplotlib.__version__,
    "inputs_sha256": {k: sha256(RAW + v) for k, v in INPUTS.items()},
    "upstream_labels_sha256": sha256(UPSTREAM),
    "point_files_sha256_of_sorted_listing": hashlib.sha256("\n".join(
        "%s %s" % (os.path.relpath(os.path.join(p, f), RAW), sha256(os.path.join(p, f)))
        for p in sorted(P.pdir) for f in ("result_summary.json", "config.yaml", "point.yaml", "system_desc.json")).encode()).hexdigest(),
    "prereg_sha256": sha256(PREREG), "seeds": "none (nothing sampled)",
}
R["prereg_sha256"] = {"value": man["prereg_sha256"], "kind": "metadata", "source": "analysis/interactivity/PREREG.md"}
with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=1, sort_keys=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("wrote", OUT, len(R), "keys")

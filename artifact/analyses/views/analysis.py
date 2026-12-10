#!/usr/bin/env python3
"""Unit views: the Section V reading of the Endpoints v1.0 multi-turn curves per provisioned kilowatt.

Every v1.0 multi-turn load point is read from its own files under
data/raw/endpoints/endpoints_results_v1.0/<cohort>/<submitter>/<package>/results/<system>/<model>/r<C>/:
result_summary.json (tps, e2e_avg_interactivity, ttft percentiles), point.yaml (concurrency, nodes_used,
runtime_settings.load_pattern) and, once per curve, results/<system>/system_power.json (nodes_provisioned).
The curve's Tier-3 rating (rated_kw, the Table II value, rack scaling or component sum) comes from
artifact/analyses/endpoints/results.json table2_rows, which recomputes it from the same system_power.json.

Per-point rating (rules s4.5.3): point_kw = rated_kw x Y / N, with N the provisioned nodes and Y the nodes the
point declares in point.yaml nodes_used (Y = N when it declares none). Throughput per kW = tps / point_kw.
Step frontier at a required E2E interactivity x*: the best value among a curve's points whose
e2e_avg_interactivity >= x*; no interpolation. Peak = the best value over all of a curve's points.
The per-user targets are the preset targets of artifact/analyses/interactivity (PREREG.md s2).

Submitter folder names are resolved through endpoints submitter_anonymization and never written here.
No outcome number is typed in this file. Kinds: measured (tps, interactivity, TTFT), rated (kW), derived (ratios).
"""
import glob
import hashlib
import itertools
import json
import os
import pathlib
import platform
from datetime import datetime, timezone

import yaml

ROOT = str(pathlib.Path(__file__).resolve().parents[3]) + "/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
BASE = ROOT + "data/raw/endpoints/endpoints_results_v1.0/"
R, READ, RAW_HASHES = {}, [], []


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(rel):
    READ.append(rel)
    return json.load(open(ROOT + rel))["results"]


def raw(p, kind="json"):
    RAW_HASHES.append(sha256(p))
    return json.load(open(p)) if kind == "json" else yaml.safe_load(open(p))


def put(key, value, kind, n=None, filt=None, note=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if filt:
        e["filter"] = filt
    if note:
        e["note"] = note
    R[key] = e


E = load("artifact/analyses/endpoints/results.json")
I = load("artifact/analyses/interactivity/results.json")
ANON = E["submitter_anonymization"]["value"]
RAWSUB = {v: k for k, v in ANON.items()}
DN = E["display_names"]["value"]
MPUB = {m: v["public_name"] for m, v in DN["models"].items()}
ASHORT = {c: v["short"] for c, v in DN["accelerator_classes"].items()}
TARGETS = I["targets_tok_s_user"]["value"]

# ---------------------------------------------------------------- points of every multi-turn curve
C = []
for r in E["table2_rows"]["value"]:
    if r["workload"] != "multi-turn tool use":
        continue
    pdirs = sorted(glob.glob(BASE + "%s/%s/%s/results/*/*/r*/" % (r["cohort"], RAWSUB[r["sub"]], r["package"])))
    assert len(pdirs) == r["points"], (r["package"], len(pdirs))
    spf = glob.glob(os.path.dirname(os.path.dirname(pdirs[0].rstrip("/"))) + "/system_power.json")  # results/<system>/
    assert len(spf) == 1, spf
    sp = raw(spf[0])
    n_prov = sum(ns["nodes_provisioned"] for ns in sp["node_sets"])
    assert n_prov == r["trays"], (r["package"], n_prov, r["trays"])
    acc_per_tray = r["accelerators"] // r["trays"] if r["trays"] else 0
    pts, sw, prec = [], set(), set()
    for d in pdirs:
        rs, py = raw(d + "result_summary.json"), raw(d + "point.yaml", "yaml")
        sd = raw(d + "system_desc.json")
        sw.add(sd.get("serving_framework"))
        prec.add(str(py.get("model_precision")))
        nu = py.get("nodes_used")
        y = sum(x["nodes"] for x in nu) if nu else n_prov
        kw = r["rated_kw"] * y / n_prov
        assert (py.get("runtime_settings") or {}).get("load_pattern") == "agentic_inference"
        pts.append(dict(conc=int(py["concurrency"]), x=float(rs["e2e_avg_interactivity"]), tps=float(rs["tps"]),
                        trays_engaged=y, acc_engaged=y * acc_per_tray, point_kw=kw, tps_per_kw=float(rs["tps"]) / kw,
                        ttft_p90_s=rs["ttft"]["percentiles"]["90.0"] / 1e9))
    pts.sort(key=lambda p: p["conc"])
    cid = "%s | %s | %s | %d acc | %s" % (r["sub"], MPUB[r["model"]], ASHORT[r["accel_class"]], r["accelerators"],
                                         r["cohort"][5:])
    C.append(dict(id=cid, sub=r["sub"], model=MPUB[r["model"]], cls=ASHORT[r["accel_class"]],
                  form=("server" if "server" in ASHORT[r["accel_class"]] else "tray"),
                  cpu=(r["accelerators"] == 0), accelerators=r["accelerators"], trays=r["trays"],
                  rated_kw=r["rated_kw"], rating_path=r["power_method"], cohort=r["cohort"][5:], serving_framework=sorted(sw),
                  precision=sorted(prec), points=pts))
# one submitter can publish several packages of one model on one platform in one cohort: those curves add a package
# tag (release prefix and trailing index of the package name, e.g. "1.0.1-2")
_n = {}
for c in C:
    _n[c["id"]] = _n.get(c["id"], 0) + 1
for c, r in zip(C, [r for r in E["table2_rows"]["value"] if r["workload"] == "multi-turn tool use"]):
    if _n[c["id"]] > 1:
        c["id"] += " | pkg %s-%s" % (r["package"][:5], r["package"].rsplit(".", 1)[1])
assert len({c["id"] for c in C}) == len(C), sorted(c["id"] for c in C)
put("curves", [{k: v for k, v in c.items() if k != "points"} for c in C], "metadata", n=len(C),
    filt="v1.0 curves whose table2_rows workload is multi-turn tool use")
_acc = sorted(c["accelerators"] for c in C if not c["cpu"])
put("accelerator_range", {"min": _acc[0], "max": _acc[-1], "cpu_curves": sum(c["cpu"] for c in C)}, "metadata",
    n=len(C), note="provisioned accelerators across the multi-turn curves that run on accelerators")
put("points", {c["id"]: c["points"] for c in C}, "measured", n=sum(len(c["points"]) for c in C),
    note="tps, x (e2e_avg_interactivity) and ttft_p90_s measured; point_kw rated (rules s4.5.3); tps_per_kw derived")


def peak(c, col):
    return max(p[col] for p in c["points"])


def step(c, xstar, col="tps_per_kw"):
    v = [p[col] for p in c["points"] if p["x"] >= xstar]
    return max(v) if v else None


# ---------------------------------------------------------------- A1: spread of peaks across a model's curves
spread = {}
for m in sorted({c["model"] for c in C}):
    cm = [c for c in C if c["model"] == m]
    raw_pk = [peak(c, "tps") for c in cm]
    kw_pk = [peak(c, "tps_per_kw") for c in cm]
    spread[m] = dict(curves=len(cm), accelerators=sorted({c["accelerators"] for c in cm}),
                     raw_max_over_min=max(raw_pk) / min(raw_pk),
                     per_kw_max_over_min=max(kw_pk) / min(kw_pk))
put("peak_spread_by_model", spread, "derived",
    note="max over min across a model's curves of each curve's peak (best point), raw tps and tps per point kW")

# ---------------------------------------------------------------- A2: pairs whose order at peak changes per kW
pairs, flips = 0, []
for a, b in itertools.combinations(C, 2):
    if a["model"] != b["model"]:
        continue
    pairs += 1
    r_raw = peak(a, "tps") / peak(b, "tps")
    r_kw = peak(a, "tps_per_kw") / peak(b, "tps_per_kw")
    if (r_raw > 1) != (r_kw > 1):
        flips.append(dict(pair=[a["id"], b["id"]], raw_ratio=r_raw, per_kw_ratio=r_kw,
                          same_class_and_accelerators=(a["cls"] == b["cls"] and a["accelerators"] == b["accelerators"]),
                          same_rating_path=(a["rating_path"].split(",")[0] == b["rating_path"].split(",")[0])))
put("peak_order_changes_per_kw", len(flips), "derived", n=pairs, note="same-model curve pairs whose order by peak "
    "throughput differs from their order by peak throughput per point kW",
    filt="all same-model pairs of multi-turn curves")
put("peak_order_changes_rows", flips, "derived")
put("peak_order_changes_same_hw_other_rating_path",
    sum(f["same_class_and_accelerators"] and not f["same_rating_path"] for f in flips), "derived", n=len(flips),
    note="order changes between curves of one accelerator class and count whose ratings take different Tier-3 paths "
         "(rack scaling vs component sum)")
put("peak_order_changes_max_raw_gap", max(max(f["raw_ratio"], 1 / f["raw_ratio"]) for f in flips) - 1 if flips else None,
    "derived", note="largest raw-peak gap among the pairs that change order, as a fraction")

# ---------------------------------------------------------------- A3: fastest E2E interactivity by form
acc_c = [c for c in C if not c["cpu"]]
fast = {}
for m in sorted({c["model"] for c in acc_c}):
    fast[m] = {}
    for f in ("server", "tray"):
        v = sorted(peak(c, "x") for c in acc_c if c["model"] == m and c["form"] == f)
        if v:
            fast[m][f] = {"min": v[0], "max": v[-1], "curves": len(v),
                          "submitters": sorted({c["sub"] for c in acc_c if c["model"] == m and c["form"] == f}),
                          "accelerators": sorted({c["accelerators"] for c in acc_c if c["model"] == m and c["form"] == f})}
put("max_interactivity_by_form", fast, "measured",
    note="per curve, the fastest e2e_avg_interactivity among its points; server = eight accelerators per server, "
         "tray = four-accelerator trays in a 72-way scale-up domain; range across a model's curves")

# ---------------------------------------------------------------- A4: best tray deployment over best server, per kW
lead = {}
for m in sorted({c["model"] for c in acc_c}):
    srv = [c for c in acc_c if c["model"] == m and c["form"] == "server"]
    tr = [c for c in acc_c if c["model"] == m and c["form"] == "tray"]
    if not srv or not tr:
        continue
    row = {"peak": max(peak(c, "tps_per_kw") for c in tr) / max(peak(c, "tps_per_kw") for c in srv)}
    for t in TARGETS:
        bs = [v for v in (step(c, t) for c in srv) if v is not None]
        bt = [v for v in (step(c, t) for c in tr) if v is not None]
        row[str(t)] = (max(bt) / max(bs)) if bs and bt else None
        row["servers_reaching_%d" % t] = len(bs)
    row["server_curves"], row["tray_curves"] = len(srv), len(tr)
    lead[m] = row
same_mem = {}
for m in sorted({c["model"] for c in acc_c}):
    for mem in sorted({c["cls"].split()[0] for c in acc_c if c["model"] == m}):
        srv = [c for c in acc_c if c["model"] == m and c["form"] == "server" and c["cls"].split()[0] == mem]
        tr = [c for c in acc_c if c["model"] == m and c["form"] == "tray" and c["cls"].split()[0] == mem]
        if not srv or not tr:
            continue
        row = {"peak": max(peak(c, "tps_per_kw") for c in tr) / max(peak(c, "tps_per_kw") for c in srv),
               "server_curves": len(srv), "tray_curves": len(tr),
               "tray_accelerators": sorted({c["accelerators"] for c in tr}),
               "server_accelerators": sorted({c["accelerators"] for c in srv})}
        for t in TARGETS:
            bs = [v for v in (step(c, t) for c in srv) if v is not None]
            bt = [v for v in (step(c, t) for c in tr) if v is not None]
            row[str(t)] = (max(bt) / max(bs)) if bs and bt else None
            row["servers_reaching_%d" % t] = len(bs)
        same_mem["%s | %s" % (m, mem)] = row
put("best_tray_over_best_server_same_memory_per_kw", same_mem, "derived",
    note="as best_tray_over_best_server_per_kw, restricted to tray and server curves of one memory type")
put("best_tray_over_best_server_per_kw", lead, "derived",
    note="best tray curve over best server curve of one model, throughput per point kW, at peak and on the step "
         "frontier at each preset E2E interactivity; None where no server curve reaches the target")

# ---------------------------------------------------------------- worked pair: one submitter, platform, model
wp = [c for c in C if c["sub"] == "Sub-A" and c["model"] == MPUB["deepseek-v4_1-flash"] and "HBM4" in c["cls"]]
assert len(wp) == 2, [c["id"] for c in wp]
small, large = sorted(wp, key=lambda c: c["accelerators"])
ratios = {"peak": peak(large, "tps_per_kw") / peak(small, "tps_per_kw")}
for t in TARGETS:
    a, b = step(large, t), step(small, t)
    ratios[str(t)] = (a / b) if a and b else None
def frontier_point(c, t):
    v = [p for p in c["points"] if p["x"] >= t]
    p = max(v, key=lambda p: p["tps_per_kw"]) if v else None
    return None if p is None else dict(conc=p["conc"], acc_engaged=p["acc_engaged"], x=p["x"],
                                       sessions_per_accelerator=p["conc"] / p["acc_engaged"])


fp = {side: {str(t): frontier_point(c, t) for t in TARGETS} for side, c in (("small", small), ("large", large))}
put("worked_pair_frontier_points", fp, "measured",
    note="the point each side of the worked pair's step frontier rests on at each preset target: concurrency "
         "(sessions in flight), accelerators engaged, and their ratio")
put("worked_pair", dict(small=small["id"], large=large["id"], small_accelerators=small["accelerators"],
                        large_accelerators=large["accelerators"],
                        large_acc_engaged=sorted({p["acc_engaged"] for p in large["points"]}),
                        small_max_x=peak(small, "x"), large_max_x=peak(large, "x"),
                        same_serving_framework=(small["serving_framework"] == large["serving_framework"]),
                        precision=[small["precision"], large["precision"]],
                        large_over_small_per_kw=ratios), "derived",
    note="Sub-A, DeepSeek-V4.1-Flash, HBM4 trays: larger over smaller deployment, throughput per point kW, at peak "
         "and on the step frontier at each preset E2E interactivity")


def joint(c, xstar, ttft_s):
    v = [p for p in c["points"] if p["x"] >= xstar and p["ttft_p90_s"] <= ttft_s]
    return max(v, key=lambda p: p["tps_per_kw"]) if v else None


WP_X, WP_TTFT = TARGETS[-1], 0.2   # illustrative joint target of the worked example
js, jl = joint(small, WP_X, WP_TTFT), joint(large, WP_X, WP_TTFT)
put("worked_pair_joint", dict(x_min=WP_X, ttft_p90_max_s=WP_TTFT,
                              small_point=dict(conc=js["conc"], tps_per_kw=js["tps_per_kw"], ttft_p90_s=js["ttft_p90_s"]),
                              large_point=dict(conc=jl["conc"], tps_per_kw=jl["tps_per_kw"], ttft_p90_s=jl["ttft_p90_s"]),
                              small_over_large=js["tps_per_kw"] / jl["tps_per_kw"],
                              large_over_small_without_ttft=ratios[str(WP_X)]), "derived",
    note="best point per kW meeting both e2e_avg_interactivity >= x_min and TTFT P90 <= ttft_p90_max_s; "
         "the TTFT bound is illustrative")

man = {"script": os.path.relpath(os.path.abspath(__file__), ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
       "command": "python3 analysis.py", "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
       "python": platform.python_version(), "inputs": {p: sha256(ROOT + p) for p in sorted(set(READ))},
       "raw_files": len(RAW_HASHES), "raw_files_sha256_digest": hashlib.sha256("".join(RAW_HASHES).encode()).hexdigest()}
json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
print("wrote", OUT, len(R), "keys")

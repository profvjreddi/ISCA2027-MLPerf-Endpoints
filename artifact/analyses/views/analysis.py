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

# ---------------------------------------------------------------- points of every v1.0 curve
CALL = []
for r in E["table2_rows"]["value"]:
    multi = r["workload"] == "multi-turn tool use"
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
        kw = r["rated_kw_unrounded"] * y / n_prov   # unrounded; Table II prints rated_kw to 0.01 kW
        lp = (py.get("runtime_settings") or {}).get("load_pattern")
        assert lp == ("agentic_inference" if multi else lp) and lp in ("agentic_inference", "concurrency", "max_throughput")
        pts.append(dict(conc=int(py["concurrency"]), x=float(rs.get("e2e_avg_interactivity") or 0), tps=float(rs["tps"]),
                        offline=(lp == "max_throughput"),
                        trays_engaged=y, acc_engaged=y * acc_per_tray, point_kw=kw, tps_per_kw=float(rs["tps"]) / kw,
                        ttft_p90_s=rs["ttft"]["percentiles"]["90.0"] / 1e9))
    pts.sort(key=lambda p: p["conc"])
    cid = "%s | %s | %s | %d acc | %s" % (r["sub"], MPUB[r["model"]], ASHORT[r["accel_class"]], r["accelerators"],
                                         r["cohort"][5:])
    CALL.append(dict(id=cid, multi=multi, sub=r["sub"], model=MPUB[r["model"]], cls=ASHORT[r["accel_class"]],
                  form=("server" if "server" in ASHORT[r["accel_class"]] else "tray"),
                  cpu=(r["accelerators"] == 0), accelerators=r["accelerators"], trays=r["trays"],
                  rated_kw=r["rated_kw"], rating_path=r["power_method"], cohort=r["cohort"][5:], serving_framework=sorted(sw),
                  precision=sorted(prec), points=pts))
# one submitter can publish several packages of one model on one platform in one cohort: those curves add a package
# tag (release prefix and trailing index of the package name, e.g. "1.0.1-2")
_n = {}
for c in CALL:
    _n[c["id"]] = _n.get(c["id"], 0) + 1
for c, r in zip(CALL, E["table2_rows"]["value"]):
    if _n[c["id"]] > 1:
        c["id"] += " | pkg %s-%s" % (r["package"][:5], r["package"].rsplit(".", 1)[1])
assert len({c["id"] for c in CALL}) == len(CALL), sorted(c["id"] for c in CALL)
C = [c for c in CALL if c["multi"]]   # Section V-A reads the multi-turn curves
put("curves_single_turn", [{k: v for k, v in c.items() if k != "points"} for c in CALL if not c["multi"]], "metadata",
    n=len(CALL) - len(C), filt="v1.0 curves whose table2_rows workload is single-turn")
put("points_single_turn", {c["id"]: c["points"] for c in CALL if not c["multi"]}, "measured",
    note="offline = load_pattern max_throughput (the dedicated Offline run); TTFT does not apply to it (rules)")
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
assert js["conc"] == jl["conc"], "the joint-target points no longer share a concurrency; revise the opening sentence"
put("worked_pair_joint", dict(x_min=WP_X, ttft_p90_max_s=WP_TTFT,
                              small_point=dict(conc=js["conc"], tps_per_kw=js["tps_per_kw"], ttft_p90_s=js["ttft_p90_s"]),
                              large_point=dict(conc=jl["conc"], tps_per_kw=jl["tps_per_kw"], ttft_p90_s=jl["ttft_p90_s"]),
                              small_over_large=js["tps_per_kw"] / jl["tps_per_kw"],
                              large_over_small_without_ttft=ratios[str(WP_X)]), "derived",
    note="best point per kW meeting both e2e_avg_interactivity >= x_min and TTFT P90 <= ttft_p90_max_s; "
         "the TTFT bound is illustrative")

# ---------------------------------------------------------------- Section V-B: time-to-first-token bounds
# TTFT does not apply to a dedicated Offline run (rules), so Offline points never enter a TTFT statistic.
def timed(c):
    return [p for p in c["points"] if not p["offline"]]


def best_ttft(c, b, col="tps_per_kw", xmin=None):
    v = [p[col] for p in timed(c) if p["ttft_p90_s"] <= b and (xmin is None or p["x"] >= xmin)]
    return max(v) if v else None


QUALIFY_S = [0.5, 1, 2]                       # bounds at which qualifying curves are counted (illustrative)
GRID_S = [0.2, 0.5, 1, 2, 5, 10, float("inf")]  # bounds at which pair leaders are compared (illustrative)
NEAR_TIE = 0.10                                 # a switch is a near tie if the curves are this close at either bound
fl = sorted((min(p["ttft_p90_s"] for p in timed(c)), c["id"]) for c in CALL)
put("ttft_floor", dict(min_s=fl[0][0], max_s=fl[-1][0], min_curve=fl[0][1], max_curve=fl[-1][1], curves=len(fl),
                       meeting={str(b): sum(v <= b for v, _ in fl) for b in QUALIFY_S},
                       offline_points_excluded=sum(p["offline"] for c in CALL for p in c["points"])), "measured",
    note="per curve, the lowest TTFT P90 among its submitted points (Offline excluded); counts of curves whose "
         "lowest TTFT P90 is at or below each bound")

def leader_rows(grid, near=NEAR_TIE):
  rows, changed = [], 0
  for a, b in itertools.combinations(CALL, 2):
    if a["model"] != b["model"]:
        continue
    seq = []
    for g in grid:
        va, vb = best_ttft(a, g), best_ttft(b, g)
        if va and vb:
            seq.append(dict(bound_s=(None if g == float("inf") else g), leader=(a["id"] if va > vb else b["id"]),
                            ratio=max(va, vb) / min(va, vb)))
    sw_ = [(seq[i], seq[i + 1]) for i in range(len(seq) - 1) if seq[i]["leader"] != seq[i + 1]["leader"]]
    changed += bool(sw_)
    rows.append(dict(pair=[a["id"], b["id"]], bounds_compared=len(seq), switches=len(sw_),
                     switches_near_tie=sum(min(x["ratio"], y["ratio"]) < 1 + near for x, y in sw_),
                     switch_bounds=[[x["bound_s"], y["bound_s"]] for x, y in sw_],
                     max_ratio_at_switch=[max(x["ratio"], y["ratio"]) for x, y in sw_]))
  return rows, changed


rows, changed = leader_rows(GRID_S)
put("ttft_bounds_s", dict(qualify=QUALIFY_S, leader_grid=[g for g in GRID_S if g != float("inf")],
                          leader_grid_includes_no_bound=True, near_tie_fraction=NEAR_TIE,
                          worked_pair=[0.2, 0.5, 1, 2]), "parameter",
    note="illustrative bounds chosen by us; the rules set no TTFT bound")
sens = {}
for name, grid in (("from_1s", [1, 2, 5, 10, float("inf")]), ("from_0.5s", [0.5, 1, 2, 5, 10, float("inf")]),
                   ("doubling_0.25s", [0.25, 0.5, 1, 2, 4, 8, 16, float("inf")])):
    rr, ch = leader_rows(grid)
    sens[name] = dict(changed=ch, switches=sum(r["switches"] for r in rr),
                      near_tie=sum(r["switches_near_tie"] for r in rr))
NEAR_CUTS = (0.05, 0.10, 0.15, 0.20)
sens_near = {str(f): sum(r["switches_near_tie"] for r in leader_rows(GRID_S, f)[0]) for f in NEAR_CUTS}
put("ttft_near_tie_cutoffs", list(NEAR_CUTS), "parameter", note="closeness fractions tried for the near-tie count")
put("ttft_near_tie_sensitivity", sens_near, "derived", n=sum(r["switches"] for r in rows),
    note="switches counted as near ties under other closeness fractions, on the paper's bound grid")
put("ttft_leader_grid_sensitivity", sens, "derived", n=len(rows),
    note="ttft_leader_changes recomputed under other bound grids")
put("ttft_leader_changes", changed, "derived", n=len(rows),
    filt="same-model pairs of v1.0 curves, leader by best throughput per point kW among points with TTFT P90 at or "
         "below each bound in GRID_S where both curves qualify", note="GRID_S = 0.2, 0.5, 1, 2, 5, 10 s and no bound")
put("ttft_leader_change_rows", [r for r in rows if r["switches"]], "derived")
put("ttft_leader_switches", dict(total=sum(r["switches"] for r in rows),
                                 near_tie=sum(r["switches_near_tie"] for r in rows),
                                 not_near_tie=sum(r["switches"] - r["switches_near_tie"] for r in rows),
                                 pairs_with_a_not_near_tie_switch=sum(r["switches"] > r["switches_near_tie"] for r in rows)),
    "derived",
    note="near tie: the two curves within 10 percent at one of the two bounds around the switch")


def gaps(c):
    t = sorted(p["ttft_p90_s"] for p in timed(c))
    i = max(range(len(t) - 1), key=lambda k: t[k + 1] / t[k])
    return dict(low_s=t[i], high_s=t[i + 1])


kp = [c for c in C if c["sub"] == "Sub-A" and c["model"] == MPUB["kimi-k3"]]
k4 = [c for c in kp if "HBM4" in c["cls"]][0]
k3 = [c for c in kp if "HBM3e" in c["cls"]][0]
assert k4["accelerators"] == k3["accelerators"]
put("kimi_pair_ttft", dict(hbm4=k4["id"], hbm3e=k3["id"],
                           ratio_by_bound={("none" if g == float("inf") else str(g)):
                                           (best_ttft(k4, g) / best_ttft(k3, g)) if best_ttft(k4, g) and best_ttft(k3, g) else None
                                           for g in GRID_S},
                           hbm3e_over_hbm4_by_bound={("none" if g == float("inf") else str(g)):
                                                     (best_ttft(k3, g) / best_ttft(k4, g)) if best_ttft(k4, g) and best_ttft(k3, g) else None
                                                     for g in GRID_S},
                           ttft_floor_s={"hbm4": min(p["ttft_p90_s"] for p in timed(k4)),
                                         "hbm3e": min(p["ttft_p90_s"] for p in timed(k3))},
                           hbm4_largest_ttft_gap=gaps(k4)), "derived",
    note="Sub-A Kimi K3, HBM4 over HBM3e trays with equal accelerators, best throughput per point kW under each TTFT "
         "P90 bound; the largest gap between consecutive submitted TTFT P90 values of the HBM4 curve")

ds = [c for c in acc_c if c["model"] == MPUB["deepseek-v4_1-flash"]]
srv_ = [c for c in ds if c["form"] == "server"]
tr_ = [c for c in ds if c["form"] == "tray"]
tvs = {}
for g in GRID_S:
    bs = [v for v in (best_ttft(c, g) for c in srv_) if v]
    bt = [v for v in (best_ttft(c, g) for c in tr_) if v]
    tvs["none" if g == float("inf") else str(g)] = dict(ratio=(max(bt) / max(bs)) if bs and bt else None,
                                                         servers=len(bs), trays=len(bt))
put("ds_tray_over_server_ttft", tvs, "derived",
    note="DeepSeek-V4.1-Flash, best tray curve over best server curve, throughput per point kW under each TTFT P90 bound")

wpb = {}
for g in [0.2, 0.5, 1, 2, float("inf")]:
    a_, b_ = best_ttft(large, g), best_ttft(small, g)
    wpb["none" if g == float("inf") else str(g)] = (a_ / b_) if a_ and b_ else None
def ttft_point(c, b):
    v = [p for p in timed(c) if p["ttft_p90_s"] <= b]
    p = max(v, key=lambda p: p["tps_per_kw"]) if v else None
    return None if p is None else dict(conc=p["conc"], acc_engaged=p["acc_engaged"], ttft_p90_s=p["ttft_p90_s"],
                                       sessions_per_accelerator=p["conc"] / p["acc_engaged"])


put("worked_pair_ttft_points", {side: {str(g): ttft_point(c, g) for g in [0.2, 0.5, 1, 2]}
                                for side, c in (("small", small), ("large", large))}, "measured",
    note="the point each side's best throughput per point kW rests on under each TTFT P90 bound")
put("worked_pair_ttft", dict(large_over_small=wpb, small_over_large={k: (1 / v if v else None) for k, v in wpb.items()}, small_ttft_floor_s=min(p["ttft_p90_s"] for p in small["points"]),
                             large_ttft_floor_s=min(p["ttft_p90_s"] for p in large["points"]),
                             joint_large_acc_engaged=jl["acc_engaged"], joint_small_acc_engaged=js["acc_engaged"],
                             joint_large_x=jl["x"], joint_small_x=js["x"]), "derived",
    note="worked pair, larger over smaller per point kW under TTFT P90 bounds alone; accelerators engaged and E2E "
         "interactivity at the two points of the joint target")

man = {"script": os.path.relpath(os.path.abspath(__file__), ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
       "command": "python3 analysis.py", "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
       "python": platform.python_version(), "inputs": {p: sha256(ROOT + p) for p in sorted(set(READ))},
       "raw_files": len(RAW_HASHES), "raw_files_sha256_digest": hashlib.sha256("".join(RAW_HASHES).encode()).hexdigest()}
json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
print("wrote", OUT, len(R), "keys")

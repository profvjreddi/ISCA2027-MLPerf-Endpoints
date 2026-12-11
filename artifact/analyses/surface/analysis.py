#!/usr/bin/env python3
"""Unit surface: where the Endpoints systems run, and how the four published dimensions of a load point
(concurrency, system throughput, per-user rate, P90 time to first token) relate along and across curves.

Part A (deployment). Reads data/raw/endpoints/mlperf_endpoints_all_versions.csv (v0.7 and v1.0). A curve is a
(release, cohort, submitter, system, model) group, as in artifact/analyses/corpus (ep_curves_total). Each curve
is classed as cloud-hosted (the system under test is rented cloud infrastructure) or on-premises by the authors'
rule in CLOUD below: the submitter is a cloud service provider, or the system name names a cloud instance type.
The evidence string for each match is checked against the raw files where the raw files carry it.

Part B (surface). Reads data/raw/endpoints/mlperf_endpoints_v1.0_public.csv and, for each point, the
result_summary.json it names: tps, e2e_avg_interactivity, ttft percentile 90.0 (the rules' primary TTFT
percentile in v1.0), concurrency. A curve is a (release, cohort, submitter, submission_package, system, model)
group, as in artifact/analyses/interactivity. The frontier and log-log interpolation at the preset per-user
targets reproduce interactivity/analysis.py (asserted against its results.json); P90 TTFT at a target is
interpolated in log-log space with the same two frontier points and weights that interpolate throughput.

Part C (range). For each v1.0 curve: concurrency span, load points and the concurrency regions they declare, peak
throughput, throughput at the lowest concurrency, and peak throughput per provisioned kilowatt with each point's
rating scaled by the trays it declares in point.yaml (nodes_used), as in interactivity/analysis.py.

Part D (service-level bound). For each v1.0 curve, the highest throughput per provisioned kilowatt (per-point
rating as in Part C) among its load points whose P90 TTFT is within a bound, at the bounds in TTFT_BOUNDS_S and
with no bound; the generation pairs are compared at the paper's bound TTFT_BOUND_PRINTED_S. Measured points only,
no interpolation. The bound is an illustrative service level, not a rule. Also counts, from crossings/results.json,
the cross-submitter pairs on the same accelerator class and count, and how many of them cross.

Standard library plus PyYAML (for point.yaml). No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
import csv
import yaml
import hashlib
import itertools
import json
import math
import os
import platform
import re
import statistics
import pathlib as _pathlib
from collections import defaultdict
from datetime import datetime, timezone

_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])
ROOT = _PAPER_ROOT + "/"
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
EP = "endpoints/"
SRC_ALL = EP + "mlperf_endpoints_all_versions.csv"
SRC_V10 = EP + "mlperf_endpoints_v1.0_public.csv"
CORPUS = ROOT + "artifact/analyses/corpus/results.json"
INTER = ROOT + "artifact/analyses/interactivity/results.json"
SINGLE_TURN_DATASETS = {"deepseek_r1_eval", "mlperf_gpt_oss_performance"}  # as in interactivity/analysis.py
TARGETS = [10, 25, 50, 100, 200]  # as in interactivity/analysis.py (PREREG.md s2)
TTFT_WORSE = 1.10  # a comparison counts the throughput leader as slower to first token at >= 10% higher P90 TTFT
TTFT_BOUNDS_S = [0.5, 1.0, 1.5, 3.0]  # illustrative P90 TTFT service levels (Part D)
TTFT_BOUND_PRINTED_S = 1.5  # the bound the paper prints (Part D)
TTFT_DROP = 1.10   # a curve counts as non-monotone when P90 TTFT falls by >= 10% from one load point to the next

# Authors' classification of cloud-hosted curves (Part A). Each rule: (field, regex, evidence).
#   submitter: the submitting organization is a cloud service provider renting the system it measured.
#   system: the system name is a cloud instance type.
CLOUD = [
    ("submitter", r"^CoreWeave$", "submitter is a GPU cloud provider"),
    ("submitter", r"^Google$", "submitter is a cloud provider; system descriptions name its cloud instances "
                               "(A4X-MAX in v0.7, availability_url cloud.google.com in v1.0)"),
    ("system", r"^Azure ND ", "system name is a cloud virtual-machine instance type"),
    ("submitter", r"^Azure$", "submitter is a cloud provider; its system description names a cloud virtual-machine "
                              "size (ND MI300X-v5)"),
]
R = {}
READ = []
ART = []


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def put(key, value, kind, filt=None, n=None, note=None, source=None, formula=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if filt:
        e["filter"] = filt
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


def write():
    man = {"script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
           "script_sha256": sha256(os.path.abspath(__file__)),
           "code_git_note": "script_sha256 identifies the code",
           "command": "/usr/local/bin/python3 analysis.py",
           "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "python": platform.python_version(),
           "inputs": {"data/raw/" + p: sha256(RAW + p) for p in sorted(set(READ))},
           "artifact_inputs": {os.path.relpath(p, _PAPER_ROOT): sha256(p) for p in sorted(set(ART))}}
    json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
    print("wrote", OUT, len(R), "keys")


# ================================================================ Part A: deployment
READ.append(SRC_ALL)
with open(RAW + SRC_ALL, newline="") as f:
    allrows = list(csv.DictReader(f))
# A v1.0 curve is one submission package, as in corpus: the combined file has no package column, so v1.0 rows take
# it from the per-point v1.0 file, aligned by position and checked field by field (artifact/analyses/corpus).
with open(RAW + SRC_V10, newline="") as f:
    _v10rows = list(csv.DictReader(f))
_i10 = [i for i, r in enumerate(allrows) if r["release"] == "v1.0"]
assert len(_i10) == len(_v10rows)
for i, q in zip(_i10, _v10rows):
    for k in ("cohort", "submitter", "system", "model", "point", "concurrency"):
        assert allrows[i][k] == q[k], (k, allrows[i][k], q[k])
    allrows[i]["package"] = q["submission_package"]
ACURVE = ("release", "cohort", "submitter", "system", "model")
acurves = defaultdict(int)
for r in allrows:
    acurves[tuple(r[k] for k in ACURVE) + (r.get("package", ""),)] += 1
ART.append(CORPUS)
corpus = jload(CORPUS)["results"]
assert len(acurves) == corpus["ep_curves_total"]["value"], (len(acurves), corpus["ep_curves_total"]["value"])
assert len(allrows) == corpus["ep_points_total"]["value"]


def classify(sub, system):
    for field, rx, ev in CLOUD:
        if re.search(rx, sub if field == "submitter" else system):
            return "cloud", ev
    return "on_prem", None


audit, by_kind = [], defaultdict(lambda: {"curves": 0, "points": 0, "submitters": set(),
                                          "by_release": defaultdict(int)})
for (rel, coh, sub, system, model, _pkg), npts in sorted(acurves.items()):
    kind, ev = classify(sub, system)
    k = by_kind[kind]
    k["curves"] += 1
    k["points"] += npts
    k["submitters"].add(sub)
    k["by_release"][rel] += 1
    audit.append({"release": rel, "cohort": coh, "submitter": sub, "system": system, "model": model,
                  "points": npts, "deployment": kind, "evidence": ev})
# evidence present in the raw files where the rule cites them
_g07 = [os.path.join(dp, fn) for dp, _, fns in os.walk(RAW + EP + "endpoints_results_v0.7/Google") for fn in fns
        if fn == "system_desc.json"]
assert _g07 and all("A4X-MAX" in open(p).read() for p in _g07)
_g10 = [os.path.join(dp, fn) for dp, _, fns in os.walk(RAW + EP + "endpoints_results_v1.0") for fn in fns
        if fn == "system_desc.json" and "/Google/" in dp]
assert _g10 and all("cloud.google.com" in open(p).read() for p in _g10)
put("deployment_curves", {k: v["curves"] for k, v in sorted(by_kind.items())}, "count", source=SRC_ALL,
    filt="curve = (release, cohort, submitter, system, model); cloud = authors' rule CLOUD in analysis.py",
    n=len(acurves))
put("deployment_points", {k: v["points"] for k, v in sorted(by_kind.items())}, "count", source=SRC_ALL,
    n=len(allrows))
put("deployment_submitters", {k: len(v["submitters"]) for k, v in sorted(by_kind.items())}, "count",
    source=SRC_ALL, n=len({r["submitter"] for r in allrows}),
    note="'org' is the anonymous submitter label in the raw data; a submitter can appear in both classes")
put("deployment_curves_by_release", {k: dict(sorted(v["by_release"].items())) for k, v in sorted(by_kind.items())},
    "count", source=SRC_ALL)
put("deployment_curves_by_release_total", dict(sorted(defaultdict(int, {
    rel: sum(1 for c in acurves if c[0] == rel) for rel in {c[0] for c in acurves}}).items())), "count",
    source=SRC_ALL)
put("audit_deployment_per_curve", audit, "metadata",
    note="audit only; raw submitter and system names are not printed in the paper")

# Deployment of the two curves in each cross-submitter overlay pair of the interactivity unit (Sub-X labels are
# mapped back through endpoints/results.json submitter_anonymization).
ENDP = ROOT + "artifact/analyses/endpoints/results.json"
ART.append(ENDP)
anon = {v: k for k, v in jload(ENDP)["results"]["submitter_anonymization"]["value"].items()}
_ov = jload(INTER)["results"]["overlays"]["value"]
_v10sys = defaultdict(set)
for c in acurves:
    if c[0] == "v1.0":
        _v10sys[c[2]].add(classify(c[2], c[3])[0])
ovdep = {}
for name in _ov:
    subs = [s.strip().split(" | ")[0] for s in name.split("  vs  ")]
    kinds = []
    for s in subs:
        ks = _v10sys[anon[s]]
        assert len(ks) == 1, (s, ks)
        kinds.append(next(iter(ks)))
    ovdep[name] = kinds
put("overlay_pairs_deployment", ovdep, "metadata",
    note="deployment class of each curve in interactivity overlays (same platform, different submitters)")
put("overlay_pairs_cloud_vs_on_prem", sum(1 for v in ovdep.values() if sorted(v) == ["cloud", "on_prem"]), "count",
    n=len(ovdep))

# ================================================================ Part B: surface (v1.0)
READ.append(SRC_V10)
with open(RAW + SRC_V10, newline="") as f:
    v10 = list(csv.DictReader(f))
BCURVE = ("release", "cohort", "submitter", "submission_package", "system", "model")
curves = defaultdict(list)
multiturn = {}
for r in v10:
    rs_path = os.path.join(os.path.dirname(r["source_path"]), "result_summary.json")
    READ.append(rs_path)
    rs = jload(RAW + rs_path)
    k = tuple(r[c] for c in BCURVE)
    py_path = os.path.join(os.path.dirname(r["source_path"]), "point.yaml")
    READ.append(py_path)
    with open(RAW + py_path) as f:
        _py = yaml.safe_load(f) or {}
    nu = _py.get("nodes_used")
    offline = (_py.get("runtime_settings") or {}).get("load_pattern") == "max_throughput"
    curves[k].append({"c": int(r["concurrency"]), "tps": float(rs["tps"]), "x": float(rs["e2e_avg_interactivity"]),
                      "ttft90_s": float(rs["ttft"]["percentiles"]["90.0"]) / 1e9, "region": r["region"],
                      "nodes_used": sum(x["nodes"] for x in nu) if nu else None,
                      "offline": offline})
    multiturn[k] = r["dataset"] not in SINGLE_TURN_DATASETS
for ps in curves.values():
    ps.sort(key=lambda p: p["c"])


def frontier(ps):
    keep = [p for i, p in enumerate(ps)
            if not any(q["x"] >= p["x"] and q["tps"] >= p["tps"] and (q["x"] > p["x"] or q["tps"] > p["tps"])
                       for j, q in enumerate(ps) if j != i)]
    return sorted(keep, key=lambda p: p["x"])


def at(fr, xq, key):
    """Log-log interpolation of key at per-user rate xq between the bracketing frontier points; None outside."""
    if xq < fr[0]["x"] or xq > fr[-1]["x"]:
        return None
    for p in fr:
        if p["x"] == xq:
            return p[key]
    for a, b in zip(fr, fr[1:]):
        if a["x"] < xq < b["x"]:
            w = (math.log(xq) - math.log(a["x"])) / (math.log(b["x"]) - math.log(a["x"]))
            return math.exp((1 - w) * math.log(a[key]) + w * math.log(b[key]))
    return None


# assert the frontier and interpolation reproduce the interactivity unit
ART.append(INTER)
inter = jload(INTER)["results"]
pc = inter["per_curve"]["value"]
by_peak = {}
for cid, v in pc.items():
    by_peak[round(v["peak_tps"], 6)] = cid
cid_of = {}
for k, ps in curves.items():
    cid = by_peak[round(max(p["tps"] for p in ps), 6)]
    cid_of[k] = cid
    fr = frontier(ps)
    for t in TARGETS:
        mine, theirs = at(fr, t, "tps"), pc[cid]["T_interp"][str(t)]
        assert (mine is None) == (theirs is None), (cid, t, mine, theirs)
        assert mine is None or abs(mine / theirs - 1) < 1e-9, (cid, t, mine, theirs)
assert len(set(cid_of.values())) == len(curves)

MT = [k for k in curves if multiturn[k]]
# A dedicated Offline run (load_pattern max_throughput) queues the whole dataset at once: it has no fixed concurrency
# and no comparable first-token latency, so the fixed-load analyses below (B1-B3, C, D) use fixed-concurrency points.
fixed = {k: [p for p in ps if not p["offline"]] for k, ps in curves.items()}
put("offline_points_set_aside", sum(len(ps) - len(fixed[k]) for k, ps in curves.items()), "count",
    filt="point.yaml runtime_settings.load_pattern == max_throughput; excluded from B1-B3, C, D")
put("n_curves", len(curves), "count", source=SRC_V10)
put("n_multiturn_curves", len(MT), "count", source=SRC_V10, filt="dataset not in single-turn datasets")

# B1. P90 TTFT at each multi-turn curve's peak-throughput point and at its lowest-concurrency point
pk = sorted(max(fixed[k], key=lambda p: p["tps"])["ttft90_s"] for k in MT)
lo = sorted(fixed[k][0]["ttft90_s"] for k in MT)
put("mt_peak_ttft_p90_s", {"min": pk[0], "median": statistics.median(pk), "max": pk[-1]}, "measured", n=len(pk),
    source="result_summary.json ttft.percentiles['90.0']", formula="over multi-turn curves, at the point of max tps")
put("mt_lowest_conc_ttft_p90_s", {"min": lo[0], "median": statistics.median(lo), "max": lo[-1]}, "measured",
    n=len(lo), source="result_summary.json ttft.percentiles['90.0']",
    formula="over multi-turn curves, at the point of lowest concurrency")

# B2. curves on which P90 TTFT falls as concurrency rises
nonmono = {}
for k, ps in fixed.items():
    drops = [ps[i]["ttft90_s"] / ps[i + 1]["ttft90_s"] for i in range(len(ps) - 1)]
    nonmono[cid_of[k]] = max(drops)
put("ttft_thresholds", dict(worse=TTFT_WORSE, drop=TTFT_DROP), "parameter",
    note="authors' closeness factors: leader slower to first token, and a fall in P90 TTFT between adjacent load points")
put("curves_ttft_falls_with_load", sum(1 for v in nonmono.values() if v >= TTFT_DROP), "count", n=len(curves),
    filt="some pair of consecutive load points (by concurrency) where P90 TTFT at the higher concurrency is at "
         "least %.2f times lower" % TTFT_DROP)
put("mt_curves_ttft_falls_with_load", sum(1 for k in MT if nonmono[cid_of[k]] >= TTFT_DROP), "count", n=len(MT))
put("ttft_largest_fall_per_curve", dict(sorted(nonmono.items())), "derived",
    formula="max over consecutive points of ttft90(C_i) / ttft90(C_i+1)")

# B3. same-model multi-turn curve pairs at shared preset per-user targets
comps = []
bym = defaultdict(list)
for k in MT:
    bym[k[5]].append(k)
for model, ks in sorted(bym.items()):
    for a, b in itertools.combinations(sorted(ks), 2):
        fa, fb = frontier(fixed[a]), frontier(fixed[b])
        for t in TARGETS:
            ta, tb = at(fa, t, "tps"), at(fb, t, "tps")
            if ta is None or tb is None:
                continue
            ea, eb = at(fa, t, "ttft90_s"), at(fb, t, "ttft90_s")
            lead, other = (a, b) if ta >= tb else (b, a)
            tl, to = (ta, tb) if lead == a else (tb, ta)
            el, eo = (ea, eb) if lead == a else (eb, ea)
            comps.append({"model": cid_of[a].split(" | ")[2], "target": t, "leader": cid_of[lead],
                          "other": cid_of[other], "tps_ratio": tl / to, "ttft90_ratio": el / eo})
worse = [c for c in comps if c["ttft90_ratio"] >= TTFT_WORSE]
put("pair_comparisons", len(comps), "count",
    filt="same model, multi-turn, each pair of curves, each preset target inside both frontiers")
put("pair_comparisons_curve_pairs", len({(c["leader"], c["other"]) for c in comps} |
                                        {(c["other"], c["leader"]) for c in comps}) // 2, "count")
put("pair_leader_slower_ttft", len(worse), "count", n=len(comps),
    filt="the curve with more interpolated throughput has interpolated P90 TTFT >= %.2f times the other's"
         % TTFT_WORSE)
put("pair_leader_slower_ttft_max_ratio", max(c["ttft90_ratio"] for c in worse) if worse else None, "derived")
put("pair_comparisons_detail", comps, "derived")

# B4. the three generation pairs of the interactivity unit at each preset target
gp = inter["gen_pairs"]["value"]
inv = {v: k for k, v in cid_of.items()}
gen = {}
for g in ("G1", "G2", "G3"):
    k1, k2 = inv[gp[g]["acc1_curve"]], inv[gp[g]["acc2_curve"]]
    f1, f2 = frontier(curves[k1]), frontier(curves[k2])
    row = {}
    for t in TARGETS:
        t1, t2 = at(f1, t, "tps"), at(f2, t, "tps")
        if t1 is None or t2 is None:
            continue
        assert abs((t2 / t1) / gp[g]["R_interp"][str(t)] - 1) < 1e-9
        row[str(t)] = {"tps_ratio": t2 / t1, "ttft90_ratio": at(f2, t, "ttft90_s") / at(f1, t, "ttft90_s"),
                       "ttft90_s_older": at(f1, t, "ttft90_s"), "ttft90_s_newer": at(f2, t, "ttft90_s")}
    gen[g] = row
put("gen_pairs_ttft", gen, "derived",
    formula="newer (Acc-2) over older (Acc-1), interpolated on each frontier at the preset targets; tps_ratio "
            "asserted equal to interactivity gen_pairs R_interp")
_r = [v["ttft90_ratio"] for g in gen.values() for v in g.values()]
put("gen_pairs_ttft_ratio_range", {"min": min(_r), "max": max(_r)}, "derived", n=len(_r))
put("gen_pairs_targets_newer_slower_ttft", sum(1 for x in _r if x >= TTFT_WORSE), "count", n=len(_r),
    filt="newer platform's interpolated P90 TTFT >= %.2f times the older one's" % TTFT_WORSE)

# ================================================================ Part C: range (v1.0)
REGIONS = ("low_latency", "low_concurrency", "med_concurrency", "high_concurrency")
rng = {}
for k, ps in fixed.items():
    cid = cid_of[k]
    v = pc[cid]
    trays = v["trays"]
    kw_pt = [v["rated_kw"] * (p["nodes_used"] or trays) / trays for p in ps]
    pk = max(ps, key=lambda p: p["tps"])
    rng[cid] = {"cmin": ps[0]["c"], "cmax": ps[-1]["c"], "points": len(ps),
                "regions_covered": sum(1 for g in REGIONS if any(p["region"] == g for p in ps)),
                "peak_tps": pk["tps"], "low_tps": ps[0]["tps"], "tps_span": pk["tps"] / ps[0]["tps"],
                "rated_kw": v["rated_kw"], "accelerators": v["accelerators"], "multiturn": multiturn[k],
                "peak_tps_per_kw": max(p["tps"] / kw for p, kw in zip(ps, kw_pt))}
put("range_per_curve", dict(sorted(rng.items())), "derived",
    formula="tps_span = peak tps / tps at lowest concurrency; peak_tps_per_kw = max over points of tps / "
            "(curve rated kW x nodes_used / provisioned trays), nodes_used = provisioned trays when undeclared")
put("range_regions_all_four", sum(1 for v in rng.values() if v["regions_covered"] == len(REGIONS)), "count",
    n=len(rng), filt="curves with at least one point in each of the four concurrency regions (CSV region field)")
_cpu = [c for c, v in rng.items() if v["accelerators"] == 0]
assert len(_cpu) == 1, _cpu
cpu = rng[_cpu[0]]
acc = {c: v for c, v in rng.items() if v["accelerators"] > 0}
_pk = sorted(v["peak_tps"] for v in rng.values())
_span = sorted(v["tps_span"] for v in rng.values())
_cs = sorted(v["cmax"] / v["cmin"] for v in rng.values())
put("range_summary", {
    "peak_tps_min": _pk[0], "peak_tps_max": _pk[-1], "peak_tps_max_over_min": _pk[-1] / _pk[0],
    "rated_kw_min": min(v["rated_kw"] for v in rng.values()), "rated_kw_max": max(v["rated_kw"] for v in rng.values()),
    "tps_span_min": _span[0], "tps_span_median": statistics.median(_span), "tps_span_max": _span[-1],
    "conc_span_min": _cs[0], "conc_span_max": _cs[-1],
    "points_min": min(v["points"] for v in rng.values()), "points_max": max(v["points"] for v in rng.values()),
    "accelerators_max": max(v["accelerators"] for v in rng.values()),
    "peak_tps_max_curve": max(rng, key=lambda c: rng[c]["peak_tps"]),
}, "derived", n=len(rng), formula="conc_span = cmax / cmin per curve")
# the CPU curve against the accelerator curves of the same model
cpu_model = _cpu[0].split(" | ")[2]
same = {c: v for c, v in acc.items() if c.split(" | ")[2] == cpu_model}
cpu_k = [k for k in curves if cid_of[k] == _cpu[0]][0]
cpu_xmax = max(p["x"] for p in fixed[cpu_k])
same_xmin = min(p["x"] for k in fixed if cid_of[k] in same for p in fixed[k])
put("cpu_vs_same_model", {
    "model": cpu_model, "accelerator_curves": len(same),
    "cpu_peak_tps": cpu["peak_tps"], "cpu_rated_kw": cpu["rated_kw"], "cpu_peak_tps_per_kw": cpu["peak_tps_per_kw"],
    "peak_ratio_min": min(v["peak_tps"] for v in same.values()) / cpu["peak_tps"],
    "peak_ratio_max": max(v["peak_tps"] for v in same.values()) / cpu["peak_tps"],
    "per_kw_ratio_min": min(v["peak_tps_per_kw"] for v in same.values()) / cpu["peak_tps_per_kw"],
    "per_kw_ratio_max": max(v["peak_tps_per_kw"] for v in same.values()) / cpu["peak_tps_per_kw"],
    "cpu_max_per_user_rate": cpu_xmax, "accelerator_min_per_user_rate": same_xmin,
}, "derived", n=len(same) + 1,
    formula="accelerator curve value / CPU curve value, peak throughput and peak throughput per point-scaled rated kW")

# ================================================================ Part D: service-level bound (v1.0)
sla = {}
for k, ps in fixed.items():
    cid = cid_of[k]
    v = pc[cid]
    trays = v["trays"]
    pts = [(p["ttft90_s"], p["tps"] / (v["rated_kw"] * (p["nodes_used"] or trays) / trays)) for p in ps]
    row = {}
    for b in TTFT_BOUNDS_S + [None]:
        q = [y for t, y in pts if b is None or t <= b]
        row["none" if b is None else str(b)] = max(q) if q else None
    sla[cid] = row
put("perkw_under_ttft_bound", dict(sorted(sla.items())), "derived",
    formula="max over load points with ttft90 <= bound of tps / (rated kW x nodes_used / provisioned trays); "
            "None when no point meets the bound; measured points only")
put("ttft_bound_printed_s", TTFT_BOUND_PRINTED_S, "declared", note="illustrative service level chosen by the authors")
bk = str(TTFT_BOUND_PRINTED_S)
gsla = {}
for g in ("G2", "G3"):
    c1, c2 = gp[g]["acc1_curve"], gp[g]["acc2_curve"]
    gsla[g] = {"older_bound": sla[c1][bk], "newer_bound": sla[c2][bk],
               "ratio_bound": sla[c2][bk] / sla[c1][bk], "older_none": sla[c1]["none"], "newer_none": sla[c2]["none"],
               "ratio_none": sla[c2]["none"] / sla[c1]["none"]}
put("gen_pairs_perkw_bound", gsla, "derived", formula="newer (Acc-2) over older (Acc-1) at the printed bound and unbounded")
CROSS = ROOT + "artifact/analyses/crossings/results.json"
ART.append(CROSS)
xp = jload(CROSS)["results"]["pairs"]["value"]
ss = [p for p in xp if p["same_accelerator_class"] and p["accelerators"][0] == p["accelerators"][1]]
put("crossings_same_class_size", {"pairs": len(ss), "crossing": sum(1 for p in ss if p["crosses"])}, "count",
    n=len(xp), filt="crossings pairs on the same accelerator class and accelerator count")
write()

#!/usr/bin/env python3
"""Unit pools_inuse: how many of a curve's provisioned accelerators each load point
puts to work, and how that compares with the provisioned power rating.

Reads artifact/analyses/findings-curves/results.json (fig6b_series: the Fig. 7 curve, per point the
declared partition 'prefill AxB | decode CxD', trays in use, system throughput, provisioned
accelerators), artifact/analyses/endpoints/results.json (table2_rows: accelerators per tray and rated
kW of that curve; nodes_used_declared_points, nodes_used_below_provisioned_points,
curves_nodes_used_varies over all v1.0 points). Accelerators in pools = sum of pools x accelerators per
pool. Checks that pools equal trays in use x accelerators per tray on every point.
No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
import re
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])
import hashlib, json, os, platform
from datetime import datetime, timezone
ROOT = _PAPER_ROOT + "/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
R = {}
READ = []


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(rel):
    READ.append(rel)
    return json.load(open(ROOT + rel))


def put(key, value, kind, filt=None, n=None, note=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if filt:
        e["filter"] = filt
    if note:
        e["note"] = note
    R[key] = e


def write():
    man = {"script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
           "script_sha256": sha256(os.path.abspath(__file__)),
           "code_git_note": "script_sha256 identifies the code",
           "command": "/usr/local/bin/python3 analysis.py",
           "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "python": platform.python_version(),
           "inputs": {p: sha256(ROOT + p) for p in sorted(set(READ))}}
    json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
    print("wrote", OUT, len(R), "keys")

FC = load("artifact/analyses/findings-curves/results.json")["results"]
E = load("artifact/analyses/endpoints/results.json")["results"]
B = FC["fig6b_series"]["value"]
_, cohort, _, pkg = B["curve"].split("|")
row = [r for r in E["table2_rows"]["value"] if r["cohort"] == cohort and r["package"] == pkg]
assert len(row) == 1
row = row[0]
per_tray = row["accelerators"] // row["trays"]
prov = B["accelerators_provisioned"]
assert prov == row["accelerators"]
pts = []
for p in B["points"]:
    inpool = sum(int(a) * int(b) for a, b in re.findall(r"(\d+)x(\d+)", p["partition"]))
    assert inpool == p["nodes_used"] * per_tray, (p["concurrency"], inpool, p["nodes_used"])
    pts.append({"concurrency": p["concurrency"], "accelerators_in_pools": inpool, "trays_in_use": p["nodes_used"],
                "system_tps": p["sys_tps"]})
put("fig7_curve_points", pts, "derived", n=len(pts), filt="Fig. 7 curve (findings-curves fig6b_series)",
    note="accelerators_in_pools = sum of pools x accelerators per pool; equals trays_in_use x %d on every point" % per_tray)
put("fig7_provisioned_accelerators", prov, "count")
put("fig7_rated_kw", row["rated_kw"], "metadata", note="provisioned rating of the curve, endpoints table2_rows")
below = [q for q in pts if q["accelerators_in_pools"] < prov]
put("fig7_points_below_provisioned", len(below), "count", n=len(pts))
put("fig7_min_in_pools", min(q["accelerators_in_pools"] for q in pts), "count")
top3 = sorted(pts, key=lambda q: -q["system_tps"])[:3]
put("fig7_top3_throughput_points_in_pools", [q["accelerators_in_pools"] for q in top3], "count",
    note="accelerators in pools at the three highest-throughput points")
for k in ["nodes_used_declared_points", "nodes_used_below_provisioned_points", "curves_nodes_used_varies"]:
    put("all_v10_" + k, E[k]["value"], "count", n=E[k].get("N"), note="copied from endpoints/results.json " + k)
write()

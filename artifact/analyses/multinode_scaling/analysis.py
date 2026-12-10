#!/usr/bin/env python3
"""Unit multinode_scaling: did multi-node MLPerf Inference results deliver more per accelerator than the same
submitter's single-node results on the same accelerator?

Reads data/raw/inference/mlperf_inference_all_14_rounds_public.csv.gz. Closed datacenter rows only
(division == 'closed' and track == 'datacenter' exactly, as in lesson3), with at least one accelerator and a
numeric result, in the Offline, Server and Interactive scenarios. Rows flagged `inferred` (derived by the submitter
from another scenario) are left out of the primary series and kept in a sensitivity series (keys prefixed
`withinf_`).

For each pairing key (release, organization, accelerator, canonical_model, scenario, unit), the single-node
reference is the best result per accelerator among rows with nodes == 1. Every multi-node row (nodes > 1) whose
key has a single-node reference is paired with it, and its ratio is (result / total_accelerators) divided by that
reference. A ratio near 1 means the multi-node system delivered what its accelerators deliver in one node, which
is what replicating a single-node deployment across nodes (data parallelism) would give.

Standard library only, so the unit runs under any Python 3. No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
import csv
import gzip
import hashlib
import json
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
SRC = "inference/mlperf_inference_all_14_rounds_public.csv.gz"
SCENARIOS = ("offline", "server", "interactive")
# Tray products report each compute tray as a node (lesson3 uses the same pattern).
TRAY = re.compile(r"GB200|GB300|VR200", re.I)
FILT = ("division=='closed' and track=='datacenter' (exact); total_accelerators >= 1; numeric result; "
        "scenario in offline/server/interactive")
R = {}
READ = []


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def put(key, value, kind, filt=None, n=None, note=None, source=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if filt:
        e["filter"] = filt
    if source:
        e["source"] = source
    if note:
        e["note"] = note
    R[key] = e


def num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


def pct(xs, q):
    """Linear-interpolation percentile, the numpy.percentile default."""
    xs = sorted(xs)
    if len(xs) == 1:
        return xs[0]
    k = (len(xs) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def write():
    man = {"script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
           "script_sha256": sha256(os.path.abspath(__file__)),
           "code_git_note": "script_sha256 identifies the code",
           "command": "/usr/local/bin/python3 analysis.py",
           "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "python": platform.python_version(),
           "inputs": {"data/raw/" + p: sha256(RAW + p) for p in sorted(set(READ))}}
    json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
    print("wrote", OUT, len(R), "keys")


READ.append(SRC)
rows = []
with gzip.open(RAW + SRC, "rt", newline="") as f:
    for r in csv.DictReader(f):
        if r["division"] != "closed" or r["track"] != "datacenter" or r["scenario"] not in SCENARIOS:
            continue
        nodes, ta, res = num(r["nodes"]), num(r["total_accelerators"]), num(r["result"])
        if not nodes or not ta or ta < 1 or not res or res <= 0:
            continue
        rows.append({"release": r["release"], "org": r["organization"], "acc": r["accelerator"],
                     "model": r["canonical_model"], "scenario": r["scenario"], "unit": r["unit"],
                     "system": r["system_name"], "nodes": int(nodes), "ta": int(ta), "per_acc": res / ta,
                     "inferred": r["inferred"] == "True",
                     "tray": bool(TRAY.search(r["accelerator"] or "") or TRAY.search(r["system_name"] or ""))})


def series(tag, keep_inferred):
    rs = [r for r in rows if keep_inferred or not r["inferred"]]
    key = lambda r: (r["release"], r["org"], r["acc"], r["model"], r["scenario"], r["unit"])
    best_single = defaultdict(float)
    for r in rs:
        if r["nodes"] == 1:
            best_single[key(r)] = max(best_single[key(r)], r["per_acc"])
    multi = [r for r in rs if r["nodes"] > 1]
    pairs = []
    for r in multi:
        ref = best_single.get(key(r))
        if ref:
            pairs.append(dict(release=r["release"], organization=r["org"], accelerator=r["acc"], model=r["model"],
                              scenario=r["scenario"], nodes=r["nodes"], total_accelerators=r["ta"],
                              tray=r["tray"], ratio=r["per_acc"] / ref))
    filt = FILT + ("" if keep_inferred else "; rows flagged inferred left out")
    put(tag + "multinode_rows", len(multi), "count", filt=filt + "; nodes > 1", source=SRC)
    put(tag + "pairs_n", len(pairs), "count", n=len(multi), source=SRC,
        filt="multi-node rows whose (release, organization, accelerator, canonical_model, scenario, unit) also has a "
             "single-node row")
    if not pairs:
        return
    rat = [p["ratio"] for p in pairs]
    put(tag + "ratio_summary", {"median": statistics.median(rat), "q25": pct(rat, 25), "q75": pct(rat, 75),
                                "min": min(rat), "max": max(rat)}, "derived", n=len(rat),
        note="ratio = multi-node result per accelerator / best single-node result per accelerator, same key")
    put(tag + "within_10pct", sum(1 for x in rat if 0.9 <= x <= 1.1), "count", n=len(rat),
        filt="0.9 <= ratio <= 1.1")
    put(tag + "above_1_10", sum(1 for x in rat if x > 1.1), "count", n=len(rat), filt="ratio > 1.1")
    put(tag + "submitters", len({p["organization"] for p in pairs}), "count", n=len(pairs))
    by = {}
    for lab, sel in (("tray", True), ("network_linked", False)):
        sub = [p["ratio"] for p in pairs if p["tray"] == sel]
        by[lab] = {"n": len(sub), "median": statistics.median(sub) if sub else None}
    put(tag + "ratio_by_system_kind", by, "derived",
        note="tray = accelerator or system name matches GB200|GB300|VR200 (nodes count compute trays), as in lesson3")
    bym = defaultdict(list)
    for p in pairs:
        bym[p["model"]].append(p["ratio"])
    put(tag + "ratio_by_model", {m: {"n": len(v), "median": statistics.median(v)} for m, v in sorted(bym.items())},
        "derived")
    put(tag + "pairs", sorted(pairs, key=lambda p: (p["release"], p["organization"], p["model"], p["scenario"])),
        "derived", n=len(pairs))


series("", keep_inferred=False)
series("withinf_", keep_inferred=True)
write()

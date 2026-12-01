#!/usr/bin/env python3
"""Unit curve_cost: how much timed machine time one Endpoints v1.0 curve takes.

Reads, for every v1.0 curve in artifact/analyses/endpoints/results.json (table2_rows: cohort,
anonymized submitter, package, accelerators), the per-point result_summary.json files under
data/raw/endpoints/endpoints_results_v1.0/<cohort>/<submitter>/<package>/results/*/*/r*/, and sums
duration_ns, the timed window of each performance point. The submitter folder name is resolved
through endpoints submitter_anonymization and never written to results.json (the manifest records
the count and a digest of the raw files' sha256, not their paths). Accelerator-hours = timed hours x
provisioned accelerators (CPU curve: 0 accelerators, reported separately).
This is a lower bound on machine time: drain turns, warm-up, the four SWE-bench accuracy runs per
multi-turn curve, and setup are not counted. No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
import glob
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
           "inputs": {p: sha256(ROOT + p) for p in sorted(set(READ))},
           "raw_result_summaries": RAW_DIGEST}
    json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1)
    print("wrote", OUT, len(R), "keys")

E = load("artifact/analyses/endpoints/results.json")["results"]
rows = E["table2_rows"]["value"]
anon = E["submitter_anonymization"]["value"]
DN = E["display_names"]["value"]
ACLS = DN["accelerator_classes"]
RAW_HASHES = []
BASE = ROOT + "data/raw/endpoints/endpoints_results_v1.0/"
curves = []
for r in rows:
    raw_sub = [k for k, v in anon.items() if v == r["sub"]]
    assert len(raw_sub) == 1
    fs = sorted(glob.glob(BASE + "%s/%s/%s/results/*/*/r*/result_summary.json" % (r["cohort"], raw_sub[0], r["package"])))
    assert len(fs) == r["points"], (r["package"], len(fs), r["points"])
    # Raw paths carry submitter folder and system names, so the manifest records only their digests
    # (artifact/analyses/curve_cost/inputs.json, written from the file trace, lists the paths).
    RAW_HASHES.extend(sha256(f) for f in fs)
    ns = [json.load(open(f))["duration_ns"] for f in fs]
    h = sum(ns) / 1e9 / 3600
    curves.append({"sub": r["sub"], "cohort": r["cohort"][-2:], "model": DN["models"][r["model"]]["public_name"],
                   "workload": r["workload"], "accelerator_class": ACLS[r["accel_class"]]["short"],
                   "accelerators": r["accelerators"], "points": len(fs),
                   "timed_hours": h, "accelerator_hours": h * r["accelerators"],
                   "longest_point_hours": max(ns) / 1e9 / 3600})
RAW_DIGEST = {"files": len(RAW_HASHES),
              "sha256_of_sorted_file_sha256": hashlib.sha256("\n".join(sorted(RAW_HASHES)).encode()).hexdigest(),
              "note": "result_summary.json files read; paths are in inputs.json"}
put("curves", curves, "derived", filt="v1.0 curves (endpoints table2_rows); sum of result_summary duration_ns per curve",
    n=len(curves), note="lower bound: drain, warm-up, accuracy runs and setup excluded")
acc = [c for c in curves if c["accelerators"] > 0]
hs = sorted(c["timed_hours"] for c in curves)
put("timed_hours_range", [hs[0], hs[-1]], "derived", n=len(curves))
put("timed_hours_median", float(sorted(hs)[len(hs) // 2] if len(hs) % 2 else (hs[len(hs) // 2 - 1] + hs[len(hs) // 2]) / 2), "derived", n=len(curves))
put("timed_hours_total", sum(hs), "derived", n=len(curves))
ah = sorted(c["accelerator_hours"] for c in acc)
put("accelerator_hours_range", [ah[0], ah[-1]], "derived", n=len(acc), filt="accelerator curves only")
put("accelerator_hours_total", sum(ah), "derived", n=len(acc))
write()

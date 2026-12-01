#!/usr/bin/env python3
"""Unit crossings: do v1.0 multi-turn curves of different submitters on the same
model cross, so that their rank depends on the required per-user rate?

Reads artifact/analyses/interactivity/results.json (fig_series: each curve's measured frontier,
whole-turn per-user rate x and system throughput y; CPU curves excluded) and
artifact/analyses/endpoints/results.json (display_names, model_labels: public model names).
Method: each curve is the official step frontier, f(x) = max throughput over frontier points with
per-user rate >= x (no interpolation). For every pair of curves on the same model from different
submitters, on the shared per-user range [max of minima, min of maxima], evaluate d(x) = f_a(x) - f_b(x)
at every frontier rate of either curve inside the range. The pair crosses if d takes both signs.
Reports the relative gap d/f_b at its extremes, the rates where the sign flips, and whether the two
curves use the same accelerator class and system size. No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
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

I = load("artifact/analyses/interactivity/results.json")["results"]
E = load("artifact/analyses/endpoints/results.json")["results"]
DN = E["display_names"]["value"]
L2ID = {v: k for k, v in E["model_labels"]["value"].items()}
SER = [s for s in I["fig_series"]["value"] if s["acc"] != "CPU"]


def stepf(fr):
    fr = sorted(fr)
    return lambda x: max([y for xi, y in fr if xi >= x], default=None)


pairs = []
for m in sorted({s["model"] for s in SER}):
    ss = sorted([s for s in SER if s["model"] == m], key=lambda s: s["id"])
    for i in range(len(ss)):
        for j in range(i + 1, len(ss)):
            a, b = ss[i], ss[j]
            if a["sub"] == b["sub"]:
                continue
            lo = max(min(p[0] for p in a["frontier"]), min(p[0] for p in b["frontier"]))
            hi = min(max(p[0] for p in a["frontier"]), max(p[0] for p in b["frontier"]))
            rec = {"model": DN["models"][L2ID[m]]["public_name"], "a": a["id"], "b": b["id"],
                   "same_accelerator_class": a["acc"] == b["acc"],
                   "accelerators": [a["accelerators"], b["accelerators"]],
                   "shared_range": [lo, hi] if lo < hi else None}
            if lo >= hi:
                rec.update(crosses=False, note="no shared per-user range")
                pairs.append(rec)
                continue
            fa, fb = stepf(a["frontier"]), stepf(b["frontier"])
            grid = sorted({p[0] for p in a["frontier"] + b["frontier"] if lo <= p[0] <= hi})
            d = [(x, fa(x), fb(x)) for x in grid]
            rel = [(x, ya / yb - 1.0) for x, ya, yb in d]
            flips = [x1 for (x0, r0), (x1, r1) in zip(rel, rel[1:]) if r0 * r1 < 0]
            rec.update(crosses=bool(flips), flip_rates=flips, n_grid=len(grid),
                       rel_gap_min=min(r for _, r in rel), rel_gap_max=max(r for _, r in rel),
                       a_leads_at_low_rate=rel[0][1] > 0, a_leads_at_high_rate=rel[-1][1] > 0)
            pairs.append(rec)
put("pairs", pairs, "derived",
    filt="v1.0 multi-turn accelerator curves (interactivity fig_series, CPU excluded); pairs on the same model from different submitters",
    n=len(pairs), note="rel_gap = f_a/f_b - 1 on the shared range; a and b are curve ids 'Sub | Acc | model label | cohort'")
cr = [p for p in pairs if p["crosses"]]
put("n_pairs", len(pairs), "count")
put("n_pairs_crossing", len(cr), "count", n=len(pairs))
put("n_pairs_crossing_same_accelerator_class", sum(p["same_accelerator_class"] for p in cr), "count", n=len(cr))
put("n_pairs_crossing_same_class_and_size",
    sum(p["same_accelerator_class"] and p["accelerators"][0] == p["accelerators"][1] for p in cr), "count", n=len(cr))
put("crossing_models", sorted({p["model"] for p in cr}), "derived")
write()

#!/usr/bin/env python3
"""Corpus range unit: breadth of the MLPerf record across seven lanes (Fig. fig_corpus_range).

Reads only data/raw (read-only) and analysis/hwclass/hwclass_map.csv (constructed class map). Writes results.json next
to this script. No outcome number is typed by hand. results.json holds no vendor or product names.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import csv
import hashlib
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(_PAPER_ROOT, "artifact", "common"))
from inference_rows import load_inference  # noqa: E402

ROOT = (_PAPER_ROOT + "/")
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
MAP_IN = ROOT + "artifact/analyses/hwclass/hwclass_map.csv"
CORPUS_RES = ROOT + "artifact/analyses/corpus/results.json"
HWCLASS_RES = ROOT + "artifact/analyses/hwclass/results.json"

INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "training": "training/mlperf_training_all_versions.csv",
    "hpc": "hpc/mlperf_hpc_all_versions.csv",
    "storage": "storage/mlperf_storage_all_versions.csv",
    "mobile": "mobile/mlperf_mobile_public.csv",
    "tiny": "tiny/mlperf_tiny_public.csv",
}
LANES = ["inference_dc", "inference_edge", "training", "hpc", "storage", "mobile", "tiny"]
CLASSES = ["GPU", "ASIC", "FPGA", "NPU/DSP", "CPU-only", "microcontroller", "other/unknown"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None, formula=None, field_kinds=None):
    rec = {"value": value, "kind": kind}
    for k, v in (("field_kinds", field_kinds), ("formula", formula), ("N", n), ("filter", filt), ("source", source),
                 ("note", note)):
        if v is not None:
            rec[k] = v
    R[key] = rec


# ------------------------------------------------------------------ normalizers (copied from analysis/hwclass)
def norm_org(s):
    if s is None or pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


MISSING = {"", "na", "n/a", "none", "null", "nan", "-", "--", "0"}


def clean_str(x):
    if x is None or pd.isna(x):
        return None
    x = str(x).strip()
    return None if x.lower() in MISSING else x


def norm_l1(x):
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", "").replace("(tm)", "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", x) or None


# ------------------------------------------------------------------ load (same universe as hwclass / corpus)
# Same Inference rows as corpus (v0.5 from the Tableau export): artifact/common/inference_rows.py
d, _v05 = load_inference(RAW)

t = pd.read_csv(RAW + INPUTS["training"], low_memory=False)
tab = t[t.source.str.startswith("mlcommons")].copy()
hp = t[~t.source.str.startswith("mlcommons")].copy()
HPCA_TRN = [(r"ssd", "ssd_resnet34"), (r"mask", "maskrcnn"), (r"mini", "minigo"), (r"resnet", "resnet50"),
            (r"nmt", "gnmt"), (r"transformer", "transformer"), (r"ncf", "ncf")]


def hmap(b):
    b = str(b).lower()
    for pat, v in HPCA_TRN:
        if re.search(pat, b):
            return v
    return b


hp["canonical_benchmark"] = hp["canonical_benchmark"].map(hmap)
_k = lambda df: list(zip(df["round"], df["public_id"].astype(str), df["canonical_benchmark"],
                         df["minutes"].astype(float).round(3)))
_tk = set(_k(tab))
T = pd.concat([tab, hp[[k not in _tk for k in _k(hp)]]], ignore_index=True)
T = T[T.submitter.map(norm_org) != "reference"]

h = pd.read_csv(RAW + INPUTS["hpc"])
h["scaling_mode"] = h.units.fillna("").astype(str).str.lower().map(lambda u: "strong" if "minute" in u else "weak")

s = pd.read_csv(RAW + INPUTS["storage"])

mo = pd.read_csv(RAW + INPUTS["mobile"])
ti = pd.read_csv(RAW + INPUTS["tiny"])
ti = ti[~(ti.Division.str.lower().eq("closed") & ti.Organization.astype(str).str.contains("reference", case=False))]
mo = mo[~(mo.Division.str.lower().eq("closed") & mo.Organization.astype(str).str.contains("reference", case=False))]

closed = {
    "inference": d[d.division == "closed"],
    "training": T[T.division == "closed"],
    "hpc": h[h.division == "closed"],
    "storage": s[s.division == "closed"],
    "mobile": mo[mo.Division.str.lower() == "closed"],
    "tiny": ti[ti.Division.str.lower() == "closed"],
}
alldiv = {"inference": d, "training": T, "hpc": h, "storage": s, "mobile": mo, "tiny": ti}


def lane_frames(src):
    inf = src["inference"]
    return {
        "inference_dc": ("inference", inf[inf.track == "datacenter"]),
        "inference_edge": ("inference", inf[inf.track.astype(str).str.contains("edge")]),
        "training": ("training", src["training"]),
        "hpc": ("hpc", src["hpc"]),
        "storage": ("storage", src["storage"]),
        "mobile": ("mobile", src["mobile"]),
        "tiny": ("tiny", src["tiny"]),
    }


L = lane_frames(closed)
LA = lane_frames(alldiv)

RESULT_KEYS = {  # corpus RESULT_KEYS
    "inference": ["release", "track", "public_id", "system_name", "model_raw", "scenario", "accuracy"],
    "training": ["round", "public_id", "system", "canonical_benchmark"],
    "hpc": ["round", "public_id", "system", "benchmark", "scaling_mode"],
    "storage": ["round", "public_id", "system", "workload_category", "workload", "num_hosts",
                "simulated_accelerator", "num_accelerators"],
    "mobile": ["version", "Public ID", "SystemName", "Model", "Scenario"],
    "tiny": ["version", "Public ID", "SystemName", "Model"],
}
ROUND_COL = {"inference": "release", "training": "round", "hpc": "round", "storage": "round", "mobile": "version",
             "tiny": "version"}
SYS_COL = {"inference": "system_name", "training": "system", "hpc": "system", "storage": "system",
           "mobile": "SystemName", "tiny": "SystemName"}
PID_COL = {"inference": "public_id", "training": "public_id", "hpc": "public_id", "storage": "public_id",
           "mobile": "Public ID", "tiny": "Public ID"}
ACC_COL = {"inference": "accelerator", "training": "accelerator", "hpc": "accelerator",
           "mobile": "accelerator_model_name", "tiny": "accelerator_model_name"}
CPU_COL = {"inference": "host_cpu", "training": "host_processor", "hpc": "host_processor",
           "mobile": "host_processor_model_name", "tiny": "host_processor_model_name"}

# ------------------------------------------------------------------ dimension 1: results per lane
res = {ln: int(fr.drop_duplicates(RESULT_KEYS[su]).shape[0]) for ln, (su, fr) in L.items()}
res_all = {ln: int(fr.drop_duplicates(RESULT_KEYS[su]).shape[0]) for ln, (su, fr) in LA.items()}
put("results_closed", res, "count",
    filt="Closed division, reference implementations excluded, distinct corpus RESULT_KEYS; Inference dc = track "
         "'datacenter', edge = track contains 'edge'", source="inference, training (deduplicated), hpc, storage, mobile, tiny")
put("results_all_divisions", res_all, "count", filt="all divisions, same keys", note="sensitivity; not plotted")

with open(CORPUS_RES) as f:
    _c = json.load(f)["results"]["results_by_suite_division"]["value"]
_cmap = {"inference_dc": "inference_closed_dc", "inference_edge": "inference_closed_edge", "training": "training_closed",
         "hpc": "hpc_closed", "storage": "storage_closed", "mobile": "mobile_closed", "tiny": "tiny_closed"}
put("check_results_vs_corpus", {ln: {"this_unit": res[ln], "corpus": _c[_cmap[ln]], "equal": res[ln] == _c[_cmap[ln]]}
                                for ln in LANES}, "derived",
    formula="results_closed[lane] == analysis/corpus results_by_suite_division[lane_closed]")

# ------------------------------------------------------------------ dimension 2: accelerators per system
def acc_count(su, fr):
    if su == "inference":
        return pd.to_numeric(fr.total_accelerators, errors="coerce")
    if su == "training":
        return pd.to_numeric(fr.accelerator_count, errors="coerce").fillna(
            pd.to_numeric(fr.accelerators_per_node, errors="coerce").where(fr.nodes.isna()))
    if su == "hpc":
        return pd.to_numeric(fr.accelerators_per_node, errors="coerce")
    if su in ("mobile", "tiny"):
        return pd.to_numeric(fr["Total Accelerators"], errors="coerce")
    raise ValueError(su)


STO_JOIN = ["round", "public_id", "system", "workload_category", "workload", "num_hosts"]


def storage_counts(fr):
    """One row per Storage result key with its simulated-accelerator count (v3.0 column, else the metric row)."""
    sim = fr[fr.units.astype(str) == "# Simulated Accelerators"]
    simmap = {}
    conflicts = 0
    for k, v in zip(map(tuple, sim[STO_JOIN].astype(str).values.tolist()), pd.to_numeric(sim.result, errors="coerce")):
        if k in simmap and simmap[k] != v:
            conflicts += 1
        simmap[k] = v
    u = fr.drop_duplicates(RESULT_KEYS["storage"]).copy()
    na = pd.to_numeric(u.num_accelerators, errors="coerce")
    from_row = pd.Series([simmap.get(k, np.nan) for k in map(tuple, u[STO_JOIN].astype(str).values.tolist())],
                         index=u.index)
    u["_n"] = na.where(na.notna(), from_row)
    u["_src"] = np.where(na.notna(), "num_accelerators", np.where(from_row.notna(), "metric_row", "none"))
    return u, conflicts


def q(x):
    x = np.asarray(sorted(x), dtype=float)
    return {"N_entries": int(len(x)), "min": float(x.min()), "p25": float(np.percentile(x, 25)),
            "median": float(np.percentile(x, 50)), "p75": float(np.percentile(x, 75)), "max": float(x.max())}


def acc_summary(lanes):
    out, extra = {}, {}
    for ln, (su, fr) in lanes.items():
        if su == "storage":
            u, conf = storage_counts(fr)
            ent = u[u._n > 0][["round", "public_id", "system", "_n"]].astype(str).drop_duplicates()
            vals = pd.to_numeric(ent._n)
            out[ln] = q(vals)
            out[ln]["results_missing_or_zero"] = int((~(u._n > 0)).sum())
            out[ln]["N_results"] = int(len(u))
            extra[ln] = {"source_of_count": {k: int(v) for k, v in u._src.value_counts().items()},
                         "join_conflicts": conf,
                         "training_workload_only": q(pd.to_numeric(
                             u[(u._n > 0) & (u.workload_category == "training")]
                             [["round", "public_id", "system", "_n"]].astype(str).drop_duplicates()._n))}
            continue
        n = acc_count(su, fr)
        f2 = fr.assign(_n=n.values)
        ent = f2[f2._n > 0][[ROUND_COL[su], PID_COL[su], SYS_COL[su], "_n"]].astype(str).drop_duplicates()
        vals = pd.to_numeric(ent._n)
        out[ln] = q(vals)
        u = f2.drop_duplicates(RESULT_KEYS[su])
        out[ln]["results_missing_or_zero"] = int((~(u._n > 0)).sum())
        out[ln]["N_results"] = int(len(u))
        if su in ("mobile", "tiny"):
            extra[ln] = {"rows": int(len(fr)), "rows_equal_1": int((n == 1).sum()),
                         "fixed_at_1": bool((n == 1).all())}
    return out, extra


acc, acc_extra = acc_summary(L)
acc_all, _ = acc_summary(LA)
put("accelerators_per_system_closed", acc, "derived",
    formula="quantiles (numpy.percentile, linear) over distinct (round, public_id, system, count) entries with count > 0",
    filt="Closed division; inference total_accelerators; training accelerator_count, else accelerators_per_node on rows "
         "with no nodes value; hpc accelerators_per_node (system total); storage simulated accelerators (v3.0 "
         "num_accelerators, else the '# Simulated Accelerators' metric row); mobile and tiny 'Total Accelerators'",
    note="storage counts simulated load generators, not hardware; mobile and tiny are fixed at 1 (see fixed_one_check)")
put("accelerators_per_system_all_divisions", acc_all, "derived", note="sensitivity; not plotted",
    formula="as accelerators_per_system_closed, all divisions")
put("fixed_one_check", {k: v for k, v in acc_extra.items() if k in ("mobile", "tiny")}, "count",
    filt="Closed rows, 'Total Accelerators' column")
put("storage_count_sources", acc_extra["storage"], "count",
    note="training_workload_only is a sensitivity restricting Storage to the training workload category")
with open(CORPUS_RES) as f:
    _cs = json.load(f)["results"]["div_accelerators_per_system"]["value"]["storage_simulated_accelerators"]
put("check_storage_vs_corpus", {"corpus_num_accelerators_only_all_divisions": _cs,
                                "this_unit_all_divisions": {"min": acc_all["storage"]["min"],
                                                            "max": acc_all["storage"]["max"]}}, "derived",
    formula="corpus uses num_accelerators (v3.0 only); this unit adds the v0.5-v2.0 '# Simulated Accelerators' rows")
_mx = {ln: acc[ln]["max"] for ln in LANES if ln not in ("mobile", "tiny", "storage")}
_mn = {ln: acc[ln]["min"] for ln in LANES if ln not in ("mobile", "tiny", "storage")}
put("accelerator_span_closed_hardware_lanes", {
    "min": min(_mn.values()), "max": max(_mx.values()),
    "decades": float(np.log10(max(_mx.values()) / min(_mn.values())))}, "derived",
    formula="max over inference_dc, inference_edge, training, hpc of max / min over the same lanes; decades = log10 ratio",
    note="storage (simulated) and the fixed-at-1 mobile and tiny lanes excluded")
put("results_span_closed", {"min": min(res.values()), "max": max(res.values()),
                            "decades": float(np.log10(max(res.values()) / min(res.values())))}, "derived",
    formula="max and min of results_closed over the seven lanes; decades = log10(max/min)")

# ------------------------------------------------------------------ dimension 3: classes present
MAP = {}
with open(MAP_IN) as f:
    for r in csv.DictReader(f):
        MAP[(r["field"], r["string"])] = r["class"]


def classify(su, fr):
    acc_s = [clean_str(x) for x in fr[ACC_COL[su]].tolist()]
    cpu_s = [clean_str(x) for x in fr[CPU_COL[su]].tolist()]
    cls, unmatched = [], 0
    for a_, c_ in zip(acc_s, cpu_s):
        if a_ is not None:
            k = ("accelerator", norm_l1(a_))
        elif c_ is not None:
            k = ("host", norm_l1(c_))
        else:
            cls.append("other/unknown")
            continue
        if k in MAP:
            cls.append(MAP[k])
        else:
            cls.append("other/unknown")
            unmatched += 1
    return cls, unmatched


pc, unm = {}, {}
for ln, (su, fr) in L.items():
    if su == "storage":
        continue
    cls, u = classify(su, fr)
    unm[ln] = u
    rr = fr.assign(_class=cls).drop_duplicates(RESULT_KEYS[su])
    vc = rr._class.value_counts()
    pc[ln] = {c: int(vc.get(c, 0)) for c in CLASSES}
put("results_per_class_closed", pc, "count", n={ln: sum(v.values()) for ln, v in pc.items()},
    filt="Closed; class of each result key's first row from analysis/hwclass/hwclass_map.csv (constructed)",
    note="storage omitted: it simulates accelerators and records no hardware class")
put("class_map_unmatched", unm, "count", note="rows whose (field, norm_l1 string) is not in the hwclass map")
put("classes_present_closed", {ln: [c for c in CLASSES if c != "other/unknown" and v[c] > 0] for ln, v in pc.items()},
    "count", filt="class with at least one Closed result; other/unknown not counted as a class")
union = sorted({c for ln, v in pc.items() for c in CLASSES if c != "other/unknown" and v[c] > 0}, key=CLASSES.index)
put("classes_union_closed", {"classes": union, "n": len(union),
                             "n_known_classes_in_map": len(CLASSES) - 1}, "count")
small = [{"lane": ln, "class": c, "results": v[c]} for ln, v in pc.items() for c in CLASSES
         if c != "other/unknown" and 0 < v[c] < 10]
put("small_cells", small, "count", note="lane-class cells with 1 to 9 Closed results; quote as counts, not shares")
put("lanes_per_class_closed", {c: sum(1 for v in pc.values() if v[c] > 0) for c in CLASSES if c != "other/unknown"},
    "count", note="of the six lanes with hardware classes (storage excluded)")

with open(HWCLASS_RES) as f:
    _h = json.load(f)["results"]["results_per_class_per_suite_closed"]["value"]
_hmap = {"inference_dc": "inference_closed_datacenter", "inference_edge": "inference_closed_edge",
         "training": "training", "hpc": "hpc", "mobile": "mobile", "tiny": "tiny"}
put("check_classes_vs_hwclass", {ln: (pc[ln] == _h[_hmap[ln]]) for ln in pc}, "derived",
    formula="results_per_class_closed[lane] == analysis/hwclass results_per_class_per_suite_closed[lane]")

sc = closed["storage"].drop_duplicates(RESULT_KEYS["storage"])
put("storage_simulated_type_recorded", {"results_with_type": int(sc.simulated_accelerator.notna().sum()),
                                        "N_results": int(len(sc))}, "count",
    note="type of the simulated accelerator, recorded for v0.5-v2.0 only; not mapped to a class")

BIN_EDGES = [1, 10, 100, 1000]
put("glyph_size_bins", {"edges": BIN_EDGES, "labels": ["1-9", "10-99", "100-999", ">=1000"]}, "constructed",
    note="plot encoding of results_per_class_closed into four dot sizes")

# ------------------------------------------------------------------ manifest
man = {
    "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
    "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
    "inputs": {k: {"path": "data/raw/" + v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "derived_inputs": {p.replace(ROOT, ""): sha256(p) for p in (MAP_IN, CORPUS_RES, HWCLASS_RES)},
}
with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=2)
print("wrote", OUT)

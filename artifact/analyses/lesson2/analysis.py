#!/usr/bin/env python3
"""Lesson 2 unit (Section 3, Fig. 3): bytes, not peak compute, moved LLM serving results.

Part A. A paired-accelerator comparison. Two accelerators whose rated dense FP16/BF16
throughput and rated TDP are equal but whose HBM bandwidth differs (rated spec CSV), compared
per accelerator in the same round, model and scenario of MLPerf Inference closed datacenter
on single-node systems. Reported two ways: best-vs-best and same-submitter.

Part B. Lowest named weight precision per closed datacenter row, v5.0 to v6.1, from the
official per-round exports, plus proof that no earlier round in the raw exports carries a
precision value, plus an accuracy-floor check of the 4-bit rows on the one LLM workload whose
v6.1 rules offer only the 99.9% target.

Reads only files under data/raw (read-only). Writes results.json next to this script.
Hand-written content is limited to: accelerator name strings, model-name aliases, workload
class membership, the precision-token regexes, and the vendor-name rule used for one
sensitivity count. Every number is computed from a raw file.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
INPUTS = {
    "inference_public": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_tableau": "inference/mlperf_inference_all_14_rounds_tableau.csv.gz",
    "specs": "hardware_specs/epoch_nvidia_sxm_specs.csv",
    "v5.0": "inference/inference_v5.0_summary_results.json",
    "v5.1": "inference/inference_v5.1_summary_results.json",
    "v6.0": "inference/inference_v6.0_summary_results.json",
    "v6.1": "inference/inference_v6.1.csv",
    "rules": "inference/inference_policies_inference_rules.adoc",
    "workload_matrix": "hardware_specs/master_workload_pruning_matrix.csv",
}
DAYS_PER_MONTH = 365.25 / 12  # 30.4375, same convention as the Lesson 1 unit

# Exact strings as they appear in the raw files.
ACC_LO = "NVIDIA H100-SXM-80GB"     # results file, lower-bandwidth part
ACC_HI = "NVIDIA H200-SXM-141GB"    # results file, higher-bandwidth part
SPEC_LO = "NVIDIA H100 SXM5 80GB"   # spec CSV row
SPEC_HI = "NVIDIA H200 SXM"         # spec CSV row
NEUTRAL = {"lo": "Acc-80", "hi": "Acc-141"}  # labels for the paper (capacity in GB)

CLASS_OF = {
    "llama2-70b": "large_llm", "llama2-70b-interactive": "large_llm",
    "llama3.1-405b": "large_llm", "mixtral-8x7b": "large_llm",
    "gptj": "small_llm", "llama3.1-8b": "small_llm",
}
OTHER_LLM = {"gpt-oss-120b", "deepseek-r1", "qwen3-vl-235b-a22b"}
CLASS_LABEL = {
    "large_llm": "Large LLMs (8x7B MoE, 70B, 405B dense)",
    "small_llm": "Small LLMs (GPT-J, 8B dense)",
    "non_llm": "Non-LLM (vision, BERT, DLRM, 3D U-Net, SDXL)",
}
# For counting distinct (round, model) pairs, the interactive variant of the 70B dense model is
# the same model (same weights, tighter latency bound), so it folds into its parent.
MODEL_FAMILY = {"llama2-70b-interactive": "llama2-70b"}
SCEN = ["offline", "server", "interactive"]
ROUNDS_PREC = ["v5.0", "v5.1", "v6.0", "v6.1"]
PREC_ORDER = ["4-bit", "8-bit", "16-bit", "32-bit", "unstated"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix (same rule as corpus unit)."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None):
    def conv(v):
        if isinstance(v, (np.integer,)):
            return int(v)
        if isinstance(v, (np.floating,)):
            return float(v)
        if isinstance(v, (np.bool_,)):
            return bool(v)
        if isinstance(v, dict):
            return {str(k): conv(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)):
            return [conv(x) for x in v]
        return v
    rec = {"value": conv(value), "kind": kind}
    if n is not None:
        rec["n"] = int(n)
    if filt:
        rec["filter"] = filt
    if source:
        rec["source"] = source
    if note:
        rec["note"] = note
    R[key] = rec


def summ(x):
    x = np.asarray(x, dtype=float)
    return {"n": int(len(x)), "median": float(np.median(x)), "min": float(x.min()),
            "max": float(x.max())}


# ===================================================================== manifest
manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": None,
    "code_git_note": "folder is not a git repository; script_sha256 identifies the code",
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    "python": platform.python_version(),
    "pandas": pd.__version__,
    "numpy": np.__version__,
    "platform": platform.platform(),
    "seeds": "none (deterministic counts and order statistics; no sampling)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
}

# ===================================================================== Part A: rated specs
spec = pd.read_csv(RAW + INPUTS["specs"]).set_index("hardware_name")
lo, hi = spec.loc[SPEC_LO], spec.loc[SPEC_HI]
cap_lo = int(re.search(r"(\d+)GB", ACC_LO).group(1))
cap_hi = int(re.search(r"(\d+)GB", ACC_HI).group(1))
src_spec = INPUTS["specs"]
put("rated_fp16_tflops_lo", float(lo.dense_tensor_fp16_bf16_tflops), "rated", source=src_spec)
put("rated_fp16_tflops_hi", float(hi.dense_tensor_fp16_bf16_tflops), "rated", source=src_spec)
put("rated_flops_ratio", float(hi.dense_tensor_fp16_bf16_tflops / lo.dense_tensor_fp16_bf16_tflops),
    "derived", source=src_spec, note="hi/lo dense FP16/BF16 tensor TFLOPS")
put("rated_tdp_ratio", float(hi.rated_tdp_w / lo.rated_tdp_w), "derived", source=src_spec)
put("rated_bw_tb_s_lo", float(lo.memory_bandwidth_tb_s), "rated", source=src_spec)
put("rated_bw_tb_s_hi", float(hi.memory_bandwidth_tb_s), "rated", source=src_spec)
put("rated_bw_ratio", float(hi.memory_bandwidth_tb_s / lo.memory_bandwidth_tb_s), "derived",
    source=src_spec)
put("capacity_gb_lo", cap_lo, "rated", source=INPUTS["inference_public"],
    note="parsed from the accelerator string in the results file")
put("capacity_gb_hi", cap_hi, "rated", source=INPUTS["inference_public"],
    note="parsed from the accelerator string in the results file")
put("capacity_ratio", cap_hi / cap_lo, "derived", source=INPUTS["inference_public"])
put("neutral_labels", NEUTRAL, "label",
    note="names for the paper; the raw strings are %r and %r" % (ACC_LO, ACC_HI))

# ===================================================================== Part A: results
pub = pd.read_csv(RAW + INPUTS["inference_public"], low_memory=False)
for c in ["nodes", "total_accelerators", "result"]:
    pub[c] = pd.to_numeric(pub[c], errors="coerce")
FILT_A = ("division=='closed' and track=='datacenter' and nodes==1 and total_accelerators>0 and "
          "result not null and scenario in {offline, server, interactive} and accelerator in "
          "{%r, %r}; model suffixes -99/-99.0/-99.9 collapsed; cells are (release, model, scenario, "
          "unit)" % (ACC_LO, ACC_HI))
x = pub[(pub.division == "closed") & (pub.track == "datacenter") & (pub.nodes == 1)
        & (pub.total_accelerators > 0) & pub.result.notna() & pub.scenario.isin(SCEN)
        & pub.accelerator.isin([ACC_LO, ACC_HI])].copy()


def canon(m):
    m = re.sub(r"-99(\.0|\.9)?$", "", str(m))
    return {"3d-u-net": "3d-unet", "resnet50": "resnet"}.get(m, m)


x["m"] = x.canonical_model.map(canon)
x["pa"] = x.result / x.total_accelerators
x["org"] = x.organization.map(norm_org)
x["inf"] = x.inferred.astype(str).str.lower() == "true"
x["cls"] = [CLASS_OF.get(m, "other_llm" if m in OTHER_LLM else "non_llm") for m in x.m]
put("pair_rows_in_filter", len(x), "count", filt=FILT_A, source=INPUTS["inference_public"])
put("pair_rows_by_accelerator", {NEUTRAL["lo"]: int((x.accelerator == ACC_LO).sum()),
                                 NEUTRAL["hi"]: int((x.accelerator == ACC_HI).sum())},
    "count", filt=FILT_A, source=INPUTS["inference_public"])


def pair_cells(df, by_org):
    keys = ["release", "m", "scenario", "unit"] + (["org"] if by_org else [])
    rows = []
    for k, g in df.groupby(keys):
        a = g[g.accelerator == ACC_LO]
        b = g[g.accelerator == ACC_HI]
        if a.empty or b.empty:
            continue
        rec = dict(zip(keys, k))
        rec.update(n_lo=len(a), n_hi=len(b), ratio=float(b.pa.max() / a.pa.max()),
                   cls=g.cls.iloc[0], any_inferred=bool(g.inf.any()))
        rows.append(rec)
    return pd.DataFrame(rows)


def n_release_model(d):
    """Distinct (release, model) pairs with interactive variants folded into the parent model."""
    return int(len({(r, MODEL_FAMILY.get(m, m)) for r, m in zip(d.release, d.m)}))


bvb = pair_cells(x, by_org=False)
ss = pair_cells(x, by_org=True)
# Rows behind the plotted cells: rows of either part whose (release, model, scenario, unit) cell
# holds both parts. pair_rows_in_filter counts every row in the filter, over every release.
CELL = ["release", "m", "scenario", "unit"]
_cells = set(map(tuple, bvb[CELL].itertuples(index=False, name=None)))
x["in_cell"] = [tuple(t) in _cells for t in x[CELL].itertuples(index=False, name=None)]
put("pair_rows_in_compared_cells", int(x.in_cell.sum()), "count", n=len(_cells),
    filt=FILT_A + "; only rows in a cell where both parts appear", source=INPUTS["inference_public"],
    note="rows of either part behind the best-vs-best cells; n = number of such cells")
put("pair_rows_by_release", {r: int((x.release == r).sum()) for r in sorted(x.release.unique())},
    "count", filt=FILT_A, source=INPUTS["inference_public"])
put("pair_rows_in_compared_releases", int(x.release.isin(set(bvb.release)).sum()), "count",
    filt=FILT_A + "; releases that hold at least one compared cell", source=INPUTS["inference_public"])
# Mixed-unit check: a (release, model, scenario) with more than one unit among the rows
mixed = x.groupby(["release", "m", "scenario"]).unit.nunique()
mixed = [list(k) for k, v in mixed.items() if v > 1]
put("cells_with_mixed_units", mixed, "count", filt=FILT_A, source=INPUTS["inference_public"],
    note="grouping by unit keeps the ratio within one unit; the minority unit is dropped when only "
         "one accelerator reports it")

for name, df in [("bvb", bvb), ("ss", ss)]:
    for cl in ["large_llm", "small_llm", "non_llm", "other_llm"]:
        d = df[df.cls == cl]
        if d.empty:
            put(f"{name}_{cl}", {"n": 0}, "derived", filt=FILT_A, source=INPUTS["inference_public"])
            continue
        s = summ(d.ratio)
        s["n_release_model"] = n_release_model(d)
        s["n_release_model_unfolded"] = int(d[["release", "m"]].drop_duplicates().shape[0])
        s["n_above_bw_ratio"] = int((d.ratio > R["rated_bw_ratio"]["value"]).sum())
        s["n_below_1"] = int((d.ratio < 1).sum())
        if name == "ss":
            s["n_submitters"] = int(d.org.nunique())
        put(f"{name}_{cl}", s, "derived", n=s["n"], filt=FILT_A, source=INPUTS["inference_public"],
            note=("best per-accelerator throughput of %s over %s in the same cell" % (NEUTRAL["hi"], NEUTRAL["lo"]))
            + ("; same normalized organization on both sides" if name == "ss" else "; best across all submitters"))
# Sensitivity: drop cells that contain any inferred row
for name, df in [("bvb", bvb), ("ss", ss)]:
    for cl in ["large_llm", "small_llm", "non_llm"]:
        d = df[(df.cls == cl) & ~df.any_inferred]
        sv = summ(d.ratio) if len(d) else {"n": 0}
        if len(d):
            sv["n_release_model"] = n_release_model(d)
        put(f"sens_noinferred_{name}_{cl}", sv, "derived",
            filt=FILT_A + "; cells with any inferred row dropped", source=INPUTS["inference_public"],
            note="cells dropped: %d" % int(((df.cls == cl) & df.any_inferred).sum()))
put("model_family_fold", MODEL_FAMILY, "label",
    note="n_release_model counts distinct (release, model) pairs after this fold; "
         "n_release_model_unfolded counts the interactive variant as its own model")
put("pair_rows_inferred", int(x.inf.sum()), "count", filt=FILT_A, source=INPUTS["inference_public"])

# Revision checks.
# (1) Scenario split: Offline has no latency bound, Server does. Same cells as bvb/ss, split by scenario.
for name, df in [("bvb", bvb), ("ss", ss)]:
    for cl in ["large_llm", "small_llm", "non_llm"]:
        out = {}
        for sc in SCEN:
            d = df[(df.cls == cl) & (df.scenario == sc)]
            if len(d):
                out[sc] = summ(d.ratio)
        put(f"scen_{name}_{cl}", out, "derived", filt=FILT_A, source=INPUTS["inference_public"],
            note="same cells as %s_%s, split by scenario" % (name, cl))
# (2) Matched-cell comparison of best-vs-best and same-submitter. A cell is (release, model, scenario,
# unit). Same-submitter cells with several submitters are summarized by their median, so each matched
# cell contributes one best-vs-best and one same-submitter value.
for cl in ["large_llm", "small_llm", "non_llm"]:
    b = bvb[bvb.cls == cl].set_index(CELL).ratio
    s = ss[ss.cls == cl].groupby(CELL).ratio.median()
    common = b.index.intersection(s.index)
    if len(common) == 0:
        put(f"matched_{cl}", {"n": 0}, "derived", filt=FILT_A, source=INPUTS["inference_public"])
        continue
    bb, sm = b.loc[common].values, s.loc[common].values
    # Per cell: is best-vs-best below every, above every, or between the same-submitter ratios?
    sall = ss[ss.cls == cl].groupby(CELL).ratio
    lt_all = gt_all = mixed = 0
    ss_per_cell = []
    for c in common:
        vals = sall.get_group(c).values
        ss_per_cell.append(int(len(vals)))
        if (b.loc[c] < vals).all():
            lt_all += 1
        elif (b.loc[c] > vals).all():
            gt_all += 1
        else:
            mixed += 1
    put(f"matched_{cl}_vs_all_ss", {"n_cells": int(len(common)), "n_bvb_below_all_ss": lt_all,
                                     "n_bvb_above_all_ss": gt_all, "n_mixed": mixed,
                                     "n_cells_with_2plus_ss": int(sum(k >= 2 for k in ss_per_cell)),
                                     "ss_per_cell_max": int(max(ss_per_cell)), "ss_per_cell": ss_per_cell},
        "derived", n=len(common), filt=FILT_A + "; cells present in both sets; best-vs-best compared with "
        "every same-submitter ratio in the cell", source=INPUTS["inference_public"])
    put(f"matched_{cl}", {"n_cells": int(len(common)),
                          "n_bvb_only": int(len(b.index.difference(s.index))),
                          "n_ss_only": int(len(s.index.difference(b.index))),
                          "bvb_median": float(np.median(bb)), "ss_median": float(np.median(sm)),
                          "median_bvb_minus_ss": float(np.median(bb - sm)),
                          "n_bvb_above_ss": int((bb > sm).sum()), "n_bvb_below_ss": int((bb < sm).sum()),
                          "n_equal": int((bb == sm).sum())},
        "derived", n=len(common), filt=FILT_A + "; cells present in both best-vs-best and same-submitter "
        "sets; same-submitter value = median across submitters in the cell", source=INPUTS["inference_public"])
# (3) For best-vs-best cells, whether the best row on each part came from the same (normalized)
# organization. Organization names are not printed.
def best_org_same(df):
    rows = []
    for k, g in df.groupby(CELL):
        a, b2 = g[g.accelerator == ACC_LO], g[g.accelerator == ACC_HI]
        if a.empty or b2.empty:
            continue
        oa, ob = a.loc[a.pa.idxmax(), "org"], b2.loc[b2.pa.idxmax(), "org"]
        orgs_lo, orgs_hi = set(a.org), set(b2.org)
        rows.append(dict(zip(CELL, k), cls=g.cls.iloc[0], ratio=float(b2.pa.max() / a.pa.max()),
                         same_best_org=bool(oa == ob), n_shared_orgs=len(orgs_lo & orgs_hi)))
    return pd.DataFrame(rows)


bo = best_org_same(x)
for cl in ["large_llm", "small_llm", "non_llm"]:
    d = bo[bo.cls == cl]
    put(f"bvb_best_org_{cl}", {"n": int(len(d)), "n_same_best_org": int(d.same_best_org.sum()),
                               "n_no_shared_submitter": int((d.n_shared_orgs == 0).sum())},
        "count", n=len(d), filt=FILT_A, source=INPUTS["inference_public"],
        note="same_best_org: the best row on each part comes from one normalized organization; "
             "no_shared_submitter: no organization ran both parts in the cell")
hi_small = bo[bo.cls == "small_llm"]
put("bvb_small_llm_cells_org",
    [{"release": r.release, "model": r.m, "scenario": r.scenario, "ratio": r.ratio,
      "same_best_org": r.same_best_org, "n_shared_orgs": int(r.n_shared_orgs)} for r in hi_small.itertuples()],
    "derived", n=len(hi_small), filt=FILT_A + "; all small_llm best-vs-best cells",
    source=INPUTS["inference_public"])

# Points for the strip plot (neutral model labels: size and type from the model name)
# The GPT-J parameter count comes from the workload matrix (Reference_Model 'GPT-J 6B', Model_Params_B).
wm = pd.read_csv(RAW + INPUTS["workload_matrix"])
gptj_b = wm[wm.Reference_Model.astype(str).str.match(r"GPT-J\b")].Model_Params_B.astype(float).unique()
assert len(gptj_b) == 1, gptj_b
put("gptj_params_b", float(gptj_b[0]), "rated", source=INPUTS["workload_matrix"],
    note="Model_Params_B for Reference_Model 'GPT-J 6B'")
MODEL_LABEL = {"llama2-70b": "70B dense", "llama2-70b-interactive": "70B dense, interactive",
               "llama3.1-405b": "405B dense", "mixtral-8x7b": "8x7B MoE",
               "gptj": "%gB dense" % gptj_b[0], "llama3.1-8b": "8B dense"}

# Short size labels for the Fig. 3a x-tick lines, one documented map (hand-written from the model
# names; GPT-J size from the workload matrix). Order within a class is the order printed.
SIZE_LABEL = {"mixtral-8x7b": "8x7B MoE", "llama2-70b": "70B", "llama3.1-405b": "405B",
              "gptj": "%gB" % gptj_b[0], "llama3.1-8b": "8B"}
CLASS_TICK_ORDER = {"large_llm": ["mixtral-8x7b", "llama2-70b", "llama3.1-405b"],
                    "small_llm": ["gptj", "llama3.1-8b"]}
for cl, ms in CLASS_TICK_ORDER.items():
    present = {MODEL_FAMILY.get(m, m) for m in bvb[bvb.cls == cl].m} | {MODEL_FAMILY.get(m, m) for m in ss[ss.cls == cl].m}
    assert present == set(ms), (cl, present)
put("class_tick_models", {cl: ", ".join(SIZE_LABEL[m] for m in ms) for cl, ms in CLASS_TICK_ORDER.items()},
    "label", source=INPUTS["workload_matrix"],
    note="size labels from model names (hand-written map SIZE_LABEL in analysis.py); GPT-J size from "
         "gptj_params_b; the script asserts the listed models are exactly those in the compared cells")


def pts(df):
    out = []
    for r in df.sort_values(["cls", "m", "release", "scenario"]).itertuples():
        rec = {"release": r.release, "model": r.m, "model_label": MODEL_LABEL.get(r.m, r.m),
               "scenario": r.scenario, "unit": r.unit, "cls": r.cls, "ratio": r.ratio,
               "n_lo": r.n_lo, "n_hi": r.n_hi, "any_inferred": r.any_inferred}
        if "org" in df.columns:
            rec["org_key"] = r.org
        out.append(rec)
    return out


put("points_bvb", pts(bvb), "derived", n=len(bvb), filt=FILT_A, source=INPUTS["inference_public"])
put("points_ss", pts(ss), "derived", n=len(ss), filt=FILT_A, source=INPUTS["inference_public"],
    note="org_key is the normalized organization name; do not print it in the paper")
put("class_labels", CLASS_LABEL, "label")
put("pair_releases", sorted(set(bvb.release)), "label", filt=FILT_A)

# ===================================================================== Part B: precision
frames = []
for v in ["v5.0", "v5.1", "v6.0"]:
    d = pd.DataFrame(json.load(open(RAW + INPUTS[v])))
    d = d[(d.Category == "closed") & (d.Suite == "datacenter")]
    frames.append(pd.DataFrame(dict(release=v, wdt=d.weight_data_types.astype(str), acc=d.Accelerator.astype(str),
                                    org=d.Submitter.astype(str), model=d.Model.astype(str),
                                    inferred=d.inferred.astype(str), acc_str=d.Accuracy.astype(str),
                                    unit=d.Performance_Units.astype(str))))
d = pd.read_csv(RAW + INPUTS["v6.1"], dtype=str)
d = d[(d.Division == "closed") & (d.SystemType == "datacenter")]
frames.append(pd.DataFrame(dict(release="v6.1", wdt=d.weight_data_types.astype(str),
                                acc=d.accelerator_model_name.astype(str), org=d.Organization.astype(str),
                                model=d.Model.astype(str), inferred=d.inferred.astype(str),
                                acc_str=d.Accuracy.astype(str), unit=d.Units.astype(str))))
P = pd.concat(frames, ignore_index=True)
P["inf"] = P.inferred.str.lower().isin(["1", "true"])
FILT_B = ("per-round official export, Category/Division=='closed' and Suite/SystemType=='datacenter' "
          "(exact; the 12 v5.0 rows tagged 'datacenter,edge' are excluded); all result rows")
SRC_B = "inference/inference_v5.0|v5.1|v6.0_summary_results.json; inference/inference_v6.1.csv"


def prec_class(s):
    s = s.lower().strip()
    if s in ("nan", "none", "dummy", ""):
        return "unstated"
    if re.search(r"fp4|int4|uint4|nvfp4|mxfp4", s):
        return "4-bit"
    if re.search(r"fp6|mxfp6", s):
        return "6-bit"
    if re.search(r"fp8|int8|f8|u8|e4m3", s):
        return "8-bit"
    if re.search(r"fp16|bf16|bfloat16", s):
        return "16-bit"
    if re.search(r"fp32|f32", s):
        return "32-bit"
    return "other"


def n_named(s):
    s = s.lower()
    hits = [bool(re.search(p, s)) for p in [r"fp4|int4|nvfp4|mxfp4", r"fp6", r"fp8|int8|e4m3",
                                            r"fp16|bf16|bfloat16", r"fp32"]]
    return sum(hits)


P["cls"] = P.wdt.map(prec_class)
P["mixed"] = P.wdt.map(n_named) > 1
put("prec_classes_seen", sorted(P.cls.unique()), "label", filt=FILT_B, source=SRC_B)
ct = pd.crosstab(P.release, P.cls).reindex(ROUNDS_PREC)
counts = {r: {c: int(ct.loc[r].get(c, 0)) for c in ct.columns} for r in ROUNDS_PREC}
totals = {r: int(ct.loc[r].sum()) for r in ROUNDS_PREC}
shares = {r: {c: 100.0 * counts[r][c] / totals[r] for c in counts[r]} for r in ROUNDS_PREC}
put("prec_counts", counts, "count", n=len(P), filt=FILT_B, source=SRC_B,
    note="class = lowest bit width named in weight_data_types; 'unstated' = empty or 'Dummy'")
put("prec_totals", totals, "count", n=len(P), filt=FILT_B, source=SRC_B)
put("prec_shares_pct", shares, "derived", n=len(P), filt=FILT_B, source=SRC_B)
put("fp4_share_first_pct", shares["v5.0"]["4-bit"], "derived", n=totals["v5.0"], filt=FILT_B, source=SRC_B)
put("fp4_share_last_pct", shares["v6.1"]["4-bit"], "derived", n=totals["v6.1"], filt=FILT_B, source=SRC_B)
put("prec_N_total", len(P), "count", filt=FILT_B, source=SRC_B)
put("prec_rounds", len(ROUNDS_PREC), "count", note="v5.0, v5.1, v6.0, v6.1")
mixed4 = {r: int(((P.release == r) & (P.cls == "4-bit") & P.mixed).sum()) for r in ROUNDS_PREC}
put("fp4_mixed_string_rows", mixed4, "count", filt=FILT_B, source=SRC_B,
    note="rows whose weight_data_types names 4-bit plus a wider format; counted as 4-bit")
int4 = {r: int(((P.release == r) & P.wdt.str.lower().str.contains(r"int4|uint4")).sum()) for r in ROUNDS_PREC}
put("int4_rows", int4, "count", filt=FILT_B, source=SRC_B, note="4-bit integer formats (INT4/UINT4)")
put("wdt_distinct_strings", {r: int(P[P.release == r].wdt.nunique()) for r in ROUNDS_PREC}, "count",
    filt=FILT_B, source=SRC_B, note="distinct raw weight_data_types strings per round (free text)")
put("wdt_rows_mentioning_kv", {r: int(((P.release == r) & P.wdt.str.contains("kv", case=False)).sum())
                                for r in ROUNDS_PREC}, "count", filt=FILT_B, source=SRC_B,
    note="weight_data_types strings that also describe the KV cache format")
subs_raw = {r: {"with_4bit": int(P[(P.release == r) & (P.cls == "4-bit")].org.nunique()),
                "total": int(P[P.release == r].org.nunique())} for r in ROUNDS_PREC}
put("submitters_with_4bit_rawnames", subs_raw, "count", filt=FILT_B, source=SRC_B,
    note="raw organization strings, no normalization (sensitivity)")

# Sensitivity: drop inferred rows
Q = P[~P.inf]
sens = {r: {"k4": int(((Q.release == r) & (Q.cls == "4-bit")).sum()), "n": int((Q.release == r).sum())}
        for r in ROUNDS_PREC}
for r in sens:
    sens[r]["pct"] = 100.0 * sens[r]["k4"] / sens[r]["n"]
put("sens_noinferred_fp4", sens, "derived", n=len(Q), filt=FILT_B + "; inferred rows dropped",
    source=SRC_B)
put("prec_inferred_rows", {r: int(((P.release == r) & P.inf).sum()) for r in ROUNDS_PREC}, "count",
    filt=FILT_B, source=SRC_B)

# Submitters with any 4-bit row (normalized organization names)
P["orgn"] = P.org.map(norm_org)
subs = {}
for r in ROUNDS_PREC:
    g = P[P.release == r]
    subs[r] = {"with_4bit": int(g[g.cls == "4-bit"].orgn.nunique()), "total": int(g.orgn.nunique())}
put("submitters_with_4bit", subs, "count", filt=FILT_B, source=SRC_B,
    note="normalized organization names (lowercase, alphanumerics, one corporate suffix stripped)")

# Elapsed time between the first and last round with precision data
dates = pub.groupby("release").release_date.first()
d0, d1 = pd.Timestamp(dates["v5.0"]), pd.Timestamp(dates["v6.1"])
put("prec_span_days", int((d1 - d0).days), "derived", source=INPUTS["inference_public"],
    note="release_date v6.1 minus v5.0: %s to %s" % (d0.date(), d1.date()))
put("prec_span_months", (d1 - d0).days / DAYS_PER_MONTH, "derived", source=INPUTS["inference_public"],
    note="days / 30.4375")

# Second-vendor check (vendor rule on accelerator strings; for internal use, neutral labels in print)
is_b = P.acc.str.contains(r"AMD|Instinct|MI3\d\d", case=False, regex=True)
is_a = P.acc.str.contains(r"NVIDIA", case=False)
het = is_a & is_b
vb = {}
for r in ROUNDS_PREC:
    g = P[(P.release == r) & is_b & ~het]
    vb[r] = {"k4": int((g.cls == "4-bit").sum()), "n": int(len(g))}
put("vendorB_fp4", vb, "count", filt=FILT_B + "; accelerator string matches AMD|Instinct|MI3xx, "
    "rows naming both vendors dropped", source=SRC_B,
    note="heterogeneous rows dropped: %d" % int(het.sum()))

# Rounds with no precision field: rows per round in the 14-round tableau master with a non-empty
# weight_data_types, and closed-datacenter row counts for the hatched bars.
tab = pd.read_csv(RAW + INPUTS["inference_tableau"], low_memory=False)
order = list(dates.sort_values().index)
early = [r for r in order if r not in ROUNDS_PREC]
filled = {r: int(tab[(tab.release == r)].weight_data_types.notna().sum()) for r in order}
rows_tab = {r: int((tab.release == r).sum()) for r in order}
put("tableau_weight_dtype_nonempty_by_round", filled, "count", source=INPUTS["inference_tableau"],
    note="rows per round with a non-empty weight_data_types; total rows per round in tableau_rows_by_round")
put("tableau_rows_by_round", rows_tab, "count", source=INPUTS["inference_tableau"])
put("early_rounds_without_precision",
    [r for r in early if filled[r] == 0], "label", source=INPUTS["inference_tableau"],
    note="rounds whose tableau rows carry no weight_data_types; v5.0 is absent from the tableau "
         "precision column but present in its own summary_results.json")
cdc = pub[(pub.division == "closed") & (pub.track == "datacenter")]
put("cdc_rows_by_round", {r: int((cdc.release == r).sum()) for r in order}, "count",
    filt="division=='closed' and track=='datacenter'", source=INPUTS["inference_public"])
put("round_order", order, "label", source=INPUTS["inference_public"])

# Accuracy floor check, v6.1, the 70B dense LLM (rules list only the 99.9% target)
rules = open(RAW + INPUTS["rules"]).read()
mrow = re.search(r"\|Llama2-70b \|[^\n]*?99\.9% of FP32 \(rouge1=([\d.]+), rouge2=([\d.]+), "
                 r"rougeL=([\d.]+)\)[^\n]*?tokens_per_sample=([\d.]+)", rules)
ref = dict(rouge1=float(mrow.group(1)), rouge2=float(mrow.group(2)), rougeL=float(mrow.group(3)),
           tps=float(mrow.group(4)))
floor = {k: 0.999 * ref[k] for k in ["rouge1", "rouge2", "rougeL"]}
floor["tps"] = 0.9 * ref["tps"]
L = P[(P.release == "v6.1") & P.model.str.startswith("llama2-70b")].copy()


def grab(s, key):
    m = re.search(key + r":\s*([\d.]+)", s)
    return float(m.group(1)) if m else np.nan


L["rouge1"] = L.acc_str.map(lambda s: grab(s, "ROUGE1"))
L["rouge2"] = L.acc_str.map(lambda s: grab(s, "ROUGE2"))
L["rougeL"] = L.acc_str.map(lambda s: grab(s, "ROUGEL"))
L["tps"] = L.acc_str.map(lambda s: grab(s, "TOKENS_PER_SAMPLE"))
L["pass"] = ((L.rouge1 >= floor["rouge1"]) & (L.rouge2 >= floor["rouge2"]) & (L.rougeL >= floor["rougeL"])
             & (L.tps > floor["tps"]))
L4 = L[L.cls == "4-bit"]
put("acc70b_v61_models", sorted(L.model.unique()), "label", filt=FILT_B + "; v6.1; Model startswith llama2-70b",
    source=INPUTS["v6.1"])
put("acc70b_v61_rows", len(L), "count", filt=FILT_B + "; v6.1; Model startswith llama2-70b", source=INPUTS["v6.1"])
put("acc70b_v61_4bit_rows", len(L4), "count", filt=FILT_B + "; v6.1; Model startswith llama2-70b",
    source=INPUTS["v6.1"])
put("acc70b_v61_4bit_pass_floor", int(L4["pass"].sum()), "count", n=len(L4),
    filt="4-bit rows; ROUGE-1/2/L >= 0.999 x reference and tokens/sample > 0.9 x reference",
    source=INPUTS["v6.1"] + "; " + INPUTS["rules"])
put("acc70b_ref", ref, "rated", source=INPUTS["rules"], note="reference accuracy from the rules table")
put("acc70b_floor", floor, "derived", source=INPUTS["rules"])
put("acc70b_v61_4bit_min_rouge1", float(L4.rouge1.min()), "measured", n=len(L4), source=INPUTS["v6.1"])
put("acc70b_v61_4bit_min_margin_rouge1_pct", float(100 * (L4.rouge1.min() / floor["rouge1"] - 1)), "derived",
    n=len(L4), source=INPUTS["v6.1"], note="lowest ROUGE-1 among 4-bit rows relative to the 99.9% floor")
put("acc70b_v61_4bit_min_margin_rouge1_points", float(L4.rouge1.min() - floor["rouge1"]), "derived",
    n=len(L4), source=INPUTS["v6.1"], note="lowest ROUGE-1 among 4-bit rows minus the 99.9% floor, in ROUGE-1 points")
put("acc70b_v61_4bit_min_rouge1_pct_of_ref", float(100 * L4.rouge1.min() / ref["rouge1"]), "derived",
    n=len(L4), source=INPUTS["v6.1"] + "; " + INPUTS["rules"],
    note="lowest ROUGE-1 among 4-bit rows as a percentage of the reference ROUGE-1")
put("acc70b_v61_4bit_unparsed", int(L4[["rouge1", "rouge2", "rougeL", "tps"]].isna().any(axis=1).sum()),
    "count", source=INPUTS["v6.1"])

# Accuracy targets per datacenter model in the v6.1 rules table, and where the 4-bit rows sit.
# Only the datacenter table (the block after 'The Datacenter suite includes') is parsed.
dc_block = rules.split("The Datacenter suite includes", 1)[1].split("|===", 2)[1]
TARGETS = {}
for line in dc_block.splitlines():
    cols = [c.strip() for c in line.split("|")]
    if len(cols) < 7 or cols[3] in ("", "Model"):
        continue
    q = cols[6]
    has999, has99 = "99.9%" in q, bool(re.search(r"99%", q))
    TARGETS[cols[3].lower()] = "both" if (has999 and has99) else ("99.9 only" if has999 else
                                                                    ("99 only" if has99 else "other"))
put("rules_v61_dc_accuracy_targets", TARGETS, "label", source=INPUTS["rules"],
    note="per datacenter model: which quality targets the v6.1 rules table lists (99% and/or 99.9% "
         "of the reference)")
# for artifact/numbers. The same table cells as numbers (quality targets in percent of the reference,
# from the "99%" / "99.9%" tokens), so Sec. III-B prints Llama 2 70B's sole target from a stored number.
TARGETS_PCT = {}
for line in dc_block.splitlines():
    cols = [c.strip() for c in line.split("|")]
    if len(cols) < 7 or cols[3] in ("", "Model"):
        continue
    TARGETS_PCT[cols[3].lower()] = sorted({float(x) for x in re.findall(r"\b(99(?:\.9)?)%", cols[6])})
assert all(("99.9 only" == TARGETS[m]) == (TARGETS_PCT[m] == [99.9]) for m in TARGETS)
put("rules_v61_dc_accuracy_targets_pct", TARGETS_PCT, "label", source=INPUTS["rules"],
    note="per datacenter model: the quality targets (percent of reference) in the v6.1 rules table; "
         "same cells as rules_v61_dc_accuracy_targets")


# The v6.1 export spells some models differently from the rules table.
MODEL_ALIASES = {"llama3_1-8b": "llama3.1-8b", "dlrm-v3": "dlrmv3", "e2e-rag-db": "e2e-rag",
                 "e2e-rag-qna": "e2e-rag"}


def base_model(m):
    m = re.sub(r"-99(\.0|\.9)?$", "", m.lower())
    m = re.sub(r"-interactive$", "", m)
    return MODEL_ALIASES.get(m, m)


P["base"] = P.model.map(base_model)
P["target_v61"] = P.base.map(lambda m: TARGETS.get(m, "not in v6.1 datacenter table"))
f4 = P[P.cls == "4-bit"]
put("fp4_rows_by_model", {r: {m: int(n) for m, n in f4[f4.release == r].model.value_counts().sort_index().items()}
                          for r in ROUNDS_PREC}, "count", filt=FILT_B + "; 4-bit rows", source=SRC_B,
    note="raw Model strings; the -99 / -99.9 suffix names the accuracy target the row was submitted under")
f61 = f4[f4.release == "v6.1"]
put("fp4_rows_v61_by_target", {k: int(v) for k, v in f61.target_v61.value_counts().sort_index().items()},
    "count", n=len(f61), filt=FILT_B + "; v6.1; 4-bit rows; target from rules_v61_dc_accuracy_targets",
    source=INPUTS["v6.1"] + "; " + INPUTS["rules"])
# All v6.1 rows by target class, and the 4-bit share within each class. Model aliases are mapped
# before the target lookup (llama3_1-8b -> llama3.1-8b).
p61 = P[P.release == "v6.1"]
tot61 = p61.target_v61.value_counts().sort_index()
f4t61 = f61.target_v61.value_counts()
put("rows_v61_by_target", {k: int(v) for k, v in tot61.items()}, "count", n=len(p61),
    filt=FILT_B + "; v6.1; all rows; target from rules_v61_dc_accuracy_targets after alias mapping",
    source=INPUTS["v6.1"] + "; " + INPUTS["rules"])
put("fp4_share_v61_by_target_pct", {k: float(100 * f4t61.get(k, 0) / v) for k, v in tot61.items()}, "derived",
    n=len(p61), filt=FILT_B + "; v6.1; 4-bit rows / all rows within each target class",
    source=INPUTS["v6.1"] + "; " + INPUTS["rules"],
    note="row counts per class differ mainly because models differ in how many rows they have")
put("v61_aliases_mapped", {a: int((P[P.release == "v6.1"].model.str.lower().map(
    lambda m: re.sub(r"-interactive$", "", re.sub(r"-99(\.0|\.9)?$", "", m))) == a).sum())
    for a in MODEL_ALIASES}, "count", filt=FILT_B + "; v6.1; rows whose base model string is an alias",
    source=INPUTS["v6.1"])
put("fp4_rows_llama2_70b_99_v50_v61", int((f4.model.str.lower().str.match(r"llama2-70b(-interactive)?-99$")).sum()),
    "count", filt=FILT_B + "; 4-bit rows; Model llama2-70b-99 or llama2-70b-interactive-99", source=SRC_B,
    note="70B rows submitted under the 99% target, v5.0 to v6.1")
put("fp4_rows_llama2_70b_99_by_round",
    {r: int(((f4.release == r) & f4.model.str.lower().str.match(r"llama2-70b(-interactive)?-99$")).sum())
     for r in ROUNDS_PREC}, "count", filt=FILT_B + "; 4-bit rows", source=SRC_B)

# Endpoints v1.0: what a submitted system description and serving configuration record.
EP_DIR = "endpoints/endpoints_results_v1.0"
ep_files = []
for root, _, files in os.walk(RAW + EP_DIR):
    for fn in files:
        if fn in ("system_desc.json", "serving_config.json"):
            ep_files.append(os.path.join(root, fn))
ep_files.sort()
h = hashlib.sha256()
for f in ep_files:
    h.update(os.path.relpath(f, RAW).encode())
    h.update(sha256(f).encode())
manifest["inputs"]["endpoints_v1.0_desc_and_config"] = {
    "path": EP_DIR + "/**/{system_desc,serving_config}.json", "n_files": len(ep_files),
    "sha256_of_sorted_path_and_file_hashes": h.hexdigest()}
sd = [f for f in ep_files if f.endswith("system_desc.json")]
wd, ep_sub = [], []
for f in sd:
    j = json.load(open(f))
    w = (j.get("weights") or {}).get("weight_dtype")
    if w in (None, ""):
        w = j.get("model_precision")      # the other field some descriptions use for the same thing
    wd.append("<none>" if w in (None, "") else str(w))
    ep_sub.append("/".join(os.path.relpath(f, RAW + EP_DIR).split(os.sep)[:3]))  # <round>/<submitter>/<submission>
wd = pd.Series(wd)
none_stated = wd.str.lower().isin(["<none>", "unspecified"])
put("ep_v10_system_desc_files", len(sd), "count", source=EP_DIR + "/**/system_desc.json",
    note="one system description per submitted point")
put("ep_v10_weight_precision_values", {k: int(v) for k, v in wd.value_counts().sort_index().items()}, "count",
    n=len(sd), source=EP_DIR + "/**/system_desc.json",
    note="weights.weight_dtype, else model_precision; raw strings (free text); <none> = neither present")
put("ep_v10_weight_precision_distinct", int(wd[wd != "<none>"].nunique()), "count", n=len(sd),
    source=EP_DIR + "/**/system_desc.json")
put("ep_v10_desc_no_precision", int(none_stated.sum()), "count", n=len(sd),
    source=EP_DIR + "/**/system_desc.json", note="neither field present, or the value 'unspecified'")
subs_ep = pd.DataFrame(dict(sub=ep_sub, none=none_stated.values))
put("ep_v10_submissions", int(subs_ep["sub"].nunique()), "count", source=EP_DIR + "/**/system_desc.json",
    note="distinct <round>/<submitter>/<submission> directories holding a system description")
put("ep_v10_submissions_no_precision", int(subs_ep.groupby("sub")["none"].all().sum()), "count",
    n=int(subs_ep["sub"].nunique()), source=EP_DIR + "/**/system_desc.json",
    note="submissions none of whose system descriptions state a weight precision")
sc = [f for f in ep_files if f.endswith("serving_config.json")]
kv_cpu, kv_off, gpu0 = [], 0, 0
for f in sc:
    j = json.load(open(f))
    flat = {}
    for sect in j.values():
        if isinstance(sect, dict):
            flat.update(sect)
    if any(k.startswith("CPU_KV_CACHE_") and flat[k] not in (None, "") for k in flat):
        kv_cpu.append(f)
        gpu0 += int(str(flat.get("HOST_GPU_COUNT")) == "0")
    kv_off += int(flat.get("VLLM_KV_OFFLOADING_SIZE_GIB") not in (None, ""))
put("ep_v10_serving_config_files", len(sc), "count", source=EP_DIR + "/**/serving_config.json")
put("ep_v10_cpu_kv_cache_configs", {"n_files": len(kv_cpu),
                                    "n_submissions": len({"/".join(os.path.relpath(f, RAW + EP_DIR).split(os.sep)[:3])
                                                          for f in kv_cpu}),
                                    "n_with_host_gpu_count_0": gpu0,
                                    "n_with_kv_offloading_size_set": kv_off},
    "count", source=EP_DIR + "/**/serving_config.json",
    note="serving configurations with a non-empty CPU_KV_CACHE_* setting; HOST_GPU_COUNT 0 means the "
         "host has no accelerator, so the CPU KV cache is the only KV store, not a tier behind HBM")

json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1)
print("wrote", OUT, "keys:", len(R))
for k in ["rated_flops_ratio", "rated_tdp_ratio", "rated_bw_ratio", "capacity_ratio"]:
    print(k, round(R[k]["value"], 4))
for k in R:
    if k.startswith(("bvb_", "ss_", "sens_")):
        print(k, R[k]["value"])
for k in ["prec_counts", "prec_totals", "fp4_mixed_string_rows", "submitters_with_4bit", "prec_span_months",
          "vendorB_fp4", "tableau_weight_dtype_nonempty_by_round", "cells_with_mixed_units",
          "acc70b_v61_rows", "acc70b_v61_4bit_rows", "acc70b_v61_4bit_pass_floor", "acc70b_floor",
          "acc70b_v61_4bit_min_rouge1", "acc70b_v61_4bit_min_margin_rouge1_pct", "acc70b_v61_4bit_unparsed",
          "prec_inferred_rows", "pair_rows_inferred"]:
    print(k, R[k]["value"])
print({r: round(R["prec_shares_pct"]["value"][r]["4-bit"], 1) for r in ROUNDS_PREC})

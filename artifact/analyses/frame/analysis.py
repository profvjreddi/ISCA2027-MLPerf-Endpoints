#!/usr/bin/env python3
"""Frame unit (Abstract, Section 1 Introduction, Section 6 Conclusion).

Recomputes, from data/raw only, every number that the abstract, introduction, and conclusion
state. The recomputation is written independently of the producing units' scripts: it uses
its own code paths (often a different raw file for the same quantity, e.g. the Endpoints
public CSVs instead of the per-point result_summary.json files) so that agreement with the
producing unit is a second, independent route to the same number. This script never reads
analysis/<unit>/results.json.

Reads only files under data/raw (read-only). Writes results.json next to this script.
No outcome number is typed by hand. Rule constants (thresholds, bounds, bin edges) are
either parsed from the raw rule documents or stated below as definitions.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import glob
import hashlib
import json
import os
import platform
import re
import statistics as st
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import scipy
import yaml
from scipy.stats import fisher_exact

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")

INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_rules": "inference/inference_policies_inference_rules.adoc",
    "inf_v50": "inference/inference_v5.0_summary_results.json",
    "inf_v51": "inference/inference_v5.1_summary_results.json",
    "inf_v60": "inference/inference_v6.0_summary_results.json",
    "inf_v61": "inference/inference_v6.1.csv",
    "specs": "hardware_specs/epoch_nvidia_sxm_specs.csv",
    "training": "training/mlperf_training_all_versions.csv",
    "endpoints_all": "endpoints/mlperf_endpoints_all_versions.csv",
    "endpoints_v07": "endpoints/mlperf_endpoints_v0.7_public.csv",
    "endpoints_v10": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "endpoints_power": "endpoints/endpoints_v1.0_system_power.json",
    "endpoints_rules": "endpoints/endpoints_policies_endpoints_rules.md",
}
V10_TREE = "endpoints/endpoints_results_v1.0/"

# ----------------------------------------------------------------------------- definitions
# These are definitions of the analysis, not outcomes.
ACC_LO = "NVIDIA H100-SXM-80GB"      # results-file string, smaller-memory part (audit only)
ACC_HI = "NVIDIA H200-SXM-141GB"     # results-file string, larger-memory part (audit only)
SPEC_LO = "NVIDIA H100 SXM5 80GB"    # spec-CSV row (audit only)
SPEC_HI = "NVIDIA H200 SXM"          # spec-CSV row (audit only)
LARGE_LLM = {"llama2-70b", "llama2-70b-interactive", "llama3.1-405b", "mixtral-8x7b"}
SMALL_LLM = {"gptj", "llama3.1-8b"}
OTHER_LLM = {"gpt-oss-120b", "deepseek-r1", "qwen3-vl-235b-a22b"}
BIN_SERVER = 8          # accelerators in one standard server
DAYS_PER_MONTH = 365.25 / 12
SINGLE_TURN_DATASETS = {"deepseek_r1_eval", "mlperf_gpt_oss_performance"}
E3_CONC = (32, 512)     # matched-concurrency window used by the findings-work unit
OUTLIER_THR = 0.01      # Server/Offline throughput ratio below which a pair is a likely unit error

# Inference closed-datacenter family map (canonical_model -> family). Same partition as the
# lesson1 unit, written here as a definition so this script does not import that unit.
INF_FAMILY = [
    (r"^(resnet-50-v1\.5|resnet50|resnet|closed-model:-resnet-50-v1\.5)$", "resnet50"),
    (r"^(ssd-w/-resnet-34|ssd-large)$", "ssd-resnet34"),
    (r"^bert", "bert"), (r"^3d-u", "3d-unet"), (r"^dlrm-99", "dlrm-v1"), (r"^dlrm-v2", "dlrm-v2"),
    (r"^dlrm-v3", "dlrm-v3"), (r"^rnn-t$", "rnnt"), (r"^retinanet$", "retinanet"), (r"^gptj", "gptj"),
    (r"^llama2-70b", "llama2-70b"), (r"^stable-diffusion-xl$", "sdxl"), (r"^mixtral", "mixtral-8x7b"),
    (r"^llama3\.1-405b$", "llama3.1-405b"), (r"^llama3\.1-8b", "llama3.1-8b"), (r"^rgat$", "rgat"),
    (r"^deepseek-r1$", "deepseek-r1"), (r"^whisper$", "whisper"), (r"^gpt-oss-120b$", "gpt-oss-120b"),
    (r"^(vlm|qwen3-vl-235b-a22b)$", "qwen3-vl-235b"), (r"^(text-to-video|wan-2\.2-t2v-a14b)$", "wan2.2-t2v"),
    (r"^end-to-end", "e2e-pipeline"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


def inf_family(m):
    if pd.isna(m):
        return None
    for pat, fam in INF_FAMILY:
        if re.search(pat, m):
            return fam
    return None


def conv(v):
    if isinstance(v, dict):
        return {str(k): conv(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [conv(x) for x in v]
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None, used_in=None):
    assert key not in R, key
    rec = {"value": conv(value), "kind": kind}
    if n is not None:
        rec["n"] = conv(n)
    if filt:
        rec["filter"] = filt
    if source:
        rec["source"] = source
    if note:
        rec["note"] = note
    if used_in:
        rec["used_in"] = used_in
    R[key] = rec


manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": None,
    "code_git_note": "folder is not a git repository; script_sha256 identifies the code",
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    "python": sys.version.split()[0],
    "pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__,
    "platform": platform.platform(),
    "seeds": "none (deterministic counts, order statistics, Fisher exact test; no sampling)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "input_trees": {"endpoints_v1.0_points": V10_TREE + "*/*/*/results/*/*/*/{config.yaml,system_desc.json,accuracy_results.json}"},
}

# ============================================================================ A. Corpus
SRC_I = INPUTS["inference"]
pub = pd.read_csv(RAW + SRC_I, low_memory=False)
for c in ["nodes", "total_accelerators", "result", "power_result"]:
    pub[c] = pd.to_numeric(pub[c], errors="coerce")
pub["org"] = pub.organization.map(norm_org)
pub["hp"] = pub.has_power.astype(str) == "True"
dates = pub.groupby("release").release_date.first().sort_values()
rounds_all = list(dates.index)
put("inf_rounds", len(rounds_all), "count", source=SRC_I, used_in="intro")
put("inf_first_last", {"first": rounds_all[0], "first_date": dates.iloc[0],
                       "last": rounds_all[-1], "last_date": dates.iloc[-1]}, "count", source=SRC_I,
    used_in="abstract, intro")
put("inf_rows_all", len(pub), "count", source=SRC_I)
put("inf_rows_closed", int((pub.division == "closed").sum()), "count", filt="division=='closed'", source=SRC_I)
FILT_CDC = "division=='closed' and track=='datacenter' (exact; the 12 v5.0 'datacenter,edge' rows excluded)"
cdc = pub[(pub.division == "closed") & (pub.track == "datacenter")].copy()
cdc_rounds = [r for r in rounds_all if (cdc.release == r).any()]
put("cdc_rows", len(cdc), "count", filt=FILT_CDC, source=SRC_I, used_in="intro, conclusion")
put("cdc_rounds", {"n": len(cdc_rounds), "first": cdc_rounds[0], "last": cdc_rounds[-1]}, "count",
    filt=FILT_CDC, source=SRC_I, used_in="intro")
put("cdc_inferred_rows", int((cdc.inferred.astype(str) == "True").sum()), "count", filt=FILT_CDC + " and inferred",
    source=SRC_I, used_in="conclusion")
put("closed_orgs_distinct", {"normalized": int(pub[pub.division == "closed"].org.nunique()),
                             "cdc_normalized": int(cdc.org.nunique()),
                             "cdc_raw_string": int(cdc.organization.nunique())},
    "count", filt="division=='closed'; normalized = lowercase, alphanumerics only, one corporate suffix stripped",
    source=SRC_I, used_in="conclusion")
cdc_subs = cdc.groupby("release").org.nunique()
put("cdc_submitters_first_last", {"first_round": cdc_rounds[0], "first": int(cdc_subs[cdc_rounds[0]]),
                                  "last_round": cdc_rounds[-1], "last": int(cdc_subs[cdc_rounds[-1]])},
    "count", filt=FILT_CDC + "; normalized organization", source=SRC_I)

trn = pd.read_csv(RAW + INPUTS["training"], low_memory=False)
tdate_col = "release_date" if "release_date" in trn.columns else None
if tdate_col:
    td = pd.to_datetime(trn[tdate_col], errors="coerce").dropna()
    put("trn_first_last_date", {"first": str(td.min().date()), "last": str(td.max().date())}, "count",
        source=INPUTS["training"], used_in="intro")

suites = {
    "Training": "training/mlperf_training_all_versions.csv",
    "Inference": SRC_I,
    "HPC": "hpc/mlperf_hpc_all_versions.csv",
    "Storage": "storage/mlperf_storage_all_versions.csv",
    "Mobile": "mobile/mlperf_mobile_public.csv",
    "Tiny": "tiny/mlperf_tiny_public.csv",
    "Automotive": "automotive_and_algoperf/mlperf_automotive_v0.5.csv",
    "AlgoPerf": "automotive_and_algoperf/mlperf_algoperf_v0.5.csv",
    "Client": "client/mlperf_client_releases_v0.5_v2.0.json",
    "Endpoints": INPUTS["endpoints_all"],
}
present = [s for s, p in suites.items() if os.path.exists(RAW + p)]
put("n_suites", len(present), "count", note="suites with a results or release file under data/raw: " + ", ".join(present),
    used_in="intro")

# ============================================================================ B. Lesson 1
cdc["family"] = cdc.canonical_model.map(inf_family)
assert cdc.family.notna().all(), cdc[cdc.family.isna()].canonical_model.unique()
sub = (cdc.groupby(["family", "release"]).org.nunique().unstack().reindex(columns=cdc_rounds).fillna(0).astype(int))
final_round = cdc_rounds[-1]
lc = []
for f in sub.index:
    pres = [r for r in cdc_rounds if sub.loc[f, r] > 0]
    e, x = pres[0], pres[-1]
    lc.append(dict(family=f, entry=e, exit=x, peak=int(sub.loc[f].max()), final=int(sub.loc[f, x]),
                   retired=x != final_round))
L = pd.DataFrame(lc)
L["fop"] = L.final / L.peak
ret = L[L.retired]
put("l1_families", len(L), "count", filt=FILT_CDC + "; family map INF_FAMILY", source=SRC_I)
put("l1_retired", len(ret), "count", n=len(L), filt="families absent from " + final_round, source=SRC_I,
    used_in="intro")
put("l1_retired_final_ge10", int((ret.final >= 10).sum()), "count", n=len(ret),
    filt="retired families with >= 10 distinct submitters in their final round", source=SRC_I,
    used_in="abstract, intro")
put("l1_retired_median_final_over_peak", float(np.median(ret.fop)), "derived", n=len(ret), source=SRC_I)

per = cdc.drop_duplicates(["release", "org", "family"]).groupby(["release", "org"]).size()
cov = {}
for r in cdc_rounds:
    offered = int((sub[r] > 0).sum())
    cov[r] = float((per.loc[r] / offered).mean())
i50 = cdc_rounds.index("v5.0")
pre = [cov[r] for r in cdc_rounds[: i50 + 1]]
put("l1_coverage_through_v5_0", {"min": min(pre), "max": max(pre)}, "derived", n=i50 + 1,
    filt=FILT_CDC + "; mean over submitters of (families run / families offered), rounds v0.7..v5.0",
    source=SRC_I, used_in="intro")
put("l1_coverage_after_v5_0", {r: cov[r] for r in cdc_rounds[i50 + 1:]}, "derived", source=SRC_I, used_in="intro")

# 24-month survival by entry era (censoring threat)
ddates = pd.to_datetime(dates)
fin_date = ddates[final_round]
rows = []
for _, r in L.iterrows():
    due = ddates[r.entry] + pd.Timedelta(days=24 * DAYS_PER_MONTH)
    if fin_date < due:
        continue
    chk = [x for x in cdc_rounds if ddates[x] >= due][0]
    rows.append(dict(year=ddates[r.entry].year, alive=bool(sub.loc[r.family, chk] > 0)))
S = pd.DataFrame(rows)
early, late = S[S.year <= 2022], S[S.year > 2022]
tab = [[int(early.alive.sum()), int((~early.alive).sum())], [int(late.alive.sum()), int((~late.alive).sum())]]
put("l1_surv24", {"early_alive": tab[0][0], "early_n": len(early), "late_alive": tab[1][0], "late_n": len(late),
                  "fisher_p_two_sided": float(fisher_exact(tab)[1])}, "derived", n=len(S),
    filt="families with >= 24 months of follow-up before the final round; alive = present in the first round "
         "dated >= entry + 24 x 30.4375 days; early = entry year <= 2022", source=SRC_I, used_in="conclusion")

# ============================================================================ C. Lesson 2
spec = pd.read_csv(RAW + INPUTS["specs"])
lo, hi = spec[spec.hardware_name == SPEC_LO].iloc[0], spec[spec.hardware_name == SPEC_HI].iloc[0]
put("l2_rated_ratios", {"compute": hi.dense_tensor_fp16_bf16_tflops / lo.dense_tensor_fp16_bf16_tflops,
                        "tdp": hi.rated_tdp_w / lo.rated_tdp_w,
                        "bandwidth": hi.memory_bandwidth_tb_s / lo.memory_bandwidth_tb_s,
                        "capacity": int(re.search(r"(\d+)GB", ACC_HI).group(1))
                        / int(re.search(r"(\d+)GB", ACC_LO).group(1))},
    "rated", source=INPUTS["specs"] + "; capacity parsed from the accelerator strings in " + INPUTS["inference"],
    note="larger-memory part over smaller-memory part", used_in="abstract, intro")
x = cdc[(cdc.nodes == 1) & (cdc.total_accelerators > 0) & cdc.result.notna()
        & cdc.scenario.isin(["offline", "server", "interactive"]) & cdc.accelerator.isin([ACC_LO, ACC_HI])].copy()
x["m"] = x.canonical_model.map(lambda m: {"3d-u-net": "3d-unet", "resnet50": "resnet"}.get(
    re.sub(r"-99(\.0|\.9)?$", "", str(m)), re.sub(r"-99(\.0|\.9)?$", "", str(m))))
x["pa"] = x.result / x.total_accelerators
x["cls"] = ["large" if m in LARGE_LLM else "small" if m in SMALL_LLM else "other_llm" if m in OTHER_LLM else "non_llm"
            for m in x.m]


def ratios(df, by_org):
    keys = ["release", "m", "scenario", "unit"] + (["org"] if by_org else [])
    out = []
    for k, g in df.groupby(keys):
        a, b = g[g.accelerator == ACC_LO], g[g.accelerator == ACC_HI]
        if len(a) and len(b):
            out.append((g.cls.iloc[0], float(b.pa.max() / a.pa.max())))
    return out


bvb, ss = ratios(x, False), ratios(x, True)
FILT_L2 = (FILT_CDC + "; nodes==1; total_accelerators>0; scenario in offline/server/interactive; the two "
           "accelerator strings; -99/-99.0/-99.9 suffixes collapsed; cell = (release, model, scenario, unit)")
for nm, rr in (("bvb", bvb), ("ss", ss)):
    for cl in ("large", "non_llm", "small"):
        v = [r for c, r in rr if c == cl]
        put(f"l2_{nm}_{cl}", {"n": len(v), "median": float(np.median(v))}, "derived", n=len(v), filt=FILT_L2,
            source=SRC_I, note=("best per-accelerator throughput on each part" if nm == "bvb"
                                else "same normalized submitter on both parts"),
            used_in="abstract, intro" if cl in ("large", "non_llm") else None)

# 4-bit share, per-round official exports
FOURBIT = re.compile(r"fp4|int4|uint4|nvfp4|mxfp4", re.I)
prec = {}
for v, key in (("v5.0", "inf_v50"), ("v5.1", "inf_v51"), ("v6.0", "inf_v60")):
    d = pd.DataFrame(json.load(open(RAW + INPUTS[key])))
    d = d[(d.Category == "closed") & (d.Suite == "datacenter")]
    w = d.weight_data_types.astype(str)
    prec[v] = (int(w.str.contains(FOURBIT).sum()), len(d))
d = pd.read_csv(RAW + INPUTS["inf_v61"], dtype=str)
d = d[(d.Division == "closed") & (d.SystemType == "datacenter")]
prec["v6.1"] = (int(d.weight_data_types.astype(str).str.contains(FOURBIT).sum()), len(d))
put("l2_4bit_share", {r: {"k": k, "n": n, "pct": 100.0 * k / n} for r, (k, n) in prec.items()}, "count",
    n=sum(n for _, n in prec.values()),
    filt="per-round official exports, closed datacenter, all result rows; 4-bit = weight_data_types names "
         "fp4/int4/uint4/nvfp4/mxfp4 (the lowest named width is then 4-bit)",
    source="inference/inference_v5.0|v5.1|v6.0_summary_results.json; inference/inference_v6.1.csv",
    used_in="abstract, intro")
put("l2_4bit_rounds", len(prec), "count", note="v5.0, v5.1, v6.0, v6.1", used_in="intro")

# ============================================================================ D. Lesson 3
early = cdc[cdc.release.isin(cdc_rounds[: cdc_rounds.index("v4.0") + 1])]
put("l3_single_node_through_v4_0", {"rows": len(early), "single_node": int((early.nodes == 1).sum())}, "count",
    filt=FILT_CDC + "; releases v0.7..v4.0", source=SRC_I, used_in="abstract, intro")
has = cdc[cdc.total_accelerators > 0]
sysdf = has.groupby(["release", "organization", "system_name"]).total_accelerators.max().reset_index()
med = {r: float(sysdf[sysdf.release == r].total_accelerators.median()) for r in cdc_rounds}
mx = {r: float(sysdf[sysdf.release == r].total_accelerators.max()) for r in cdc_rounds}
put("l3_system_median_range", {"min": min(med.values()), "max": max(med.values()),
                               "last4": [med[r] for r in cdc_rounds[-4:]]}, "derived",
    filt=FILT_CDC + "; distinct (release, organization, system_name); total_accelerators max per key; "
         "systems with 0 accelerators dropped", source=SRC_I, used_in="intro")
put("l3_system_max", {"through_v4_0": max(mx[r] for r in cdc_rounds[: cdc_rounds.index("v4.0") + 1]),
                      "last_round": cdc_rounds[-1], "last": mx[cdc_rounds[-1]]}, "derived", source=SRC_I,
    used_in="abstract, intro")
v61 = cdc[cdc.release == cdc_rounds[-1]]
put("l3_multinode_share_last", {"multi": int((v61.nodes > 1).sum()), "rows": len(v61),
                                "share": float((v61.nodes > 1).mean())}, "count", filt=FILT_CDC + "; nodes > 1",
    source=SRC_I)

# ============================================================================ E. Lesson 4
pw_share = {r: 100.0 * cdc[cdc.release == r].hp.mean() for r in cdc_rounds}
pk = max(pw_share, key=pw_share.get)
put("l4_power_share_pct", {"peak_round": pk, "peak": pw_share[pk],
                           "last_two": {r: pw_share[r] for r in cdc_rounds[-2:]}}, "count",
    n=len(cdc), filt=FILT_CDC + "; has_power", source=SRC_I, used_in="abstract, intro")
po = {r: int(cdc[(cdc.release == r) & cdc.hp].org.nunique()) for r in cdc_rounds}
put("l4_power_orgs", {"peak": max(po.values()), "last_two": {r: po[r] for r in cdc_rounds[-2:]}}, "count",
    filt=FILT_CDC + "; has_power; normalized organization", source=SRC_I, used_in="intro")
put("l4_power_rows_multinode_any_division", int((pub.hp & (pub.nodes > 1)).sum()), "count",
    n=int(pub.hp.sum()), filt="all divisions and tracks; has_power and nodes > 1", source=SRC_I, used_in="intro")
mp = cdc[cdc.hp]
put("l4_metered_max", {"accelerators": float(mp.total_accelerators.max()), "nodes": float(mp.nodes.max())},
    "count", filt=FILT_CDC + "; has_power", source=SRC_I, used_in="intro")
dd = pub[(pub.division == "closed") & pub.hp & (pub.power_unit == "watts")
         & pub.scenario.str.lower().isin(["server", "offline"])].copy()
dd["sc"] = dd.scenario.str.lower()
key = ["release", "organization", "system_name", "public_id", "canonical_model"]
dd = dd[~dd.duplicated(key + ["sc"], keep=False)]
j = (dd[dd.sc == "server"].set_index(key)[["result", "power_result"]]
     .join(dd[dd.sc == "offline"].set_index(key)[["result", "power_result"]], rsuffix="_off", how="inner")
     .reset_index())
j = j.drop_duplicates(["release", "organization", "system_name", "result", "power_result",
                       "result_off", "power_result_off"])
j["thr"], j["pw"] = j.result / j.result_off, j.power_result / j.power_result_off
jp = j[j.thr >= OUTLIER_THR]
put("l4_server_offline", {"n": len(jp), "thr_median": float(jp.thr.median()), "pw_median": float(jp.pw.median()),
                          "dropped_outliers": int((j.thr < OUTLIER_THR).sum())}, "derived", n=len(jp),
    filt="division=='closed', has_power, watts, Server and Offline on the same (release, organization, "
         "system_name, public_id, canonical_model); repeated key rows dropped; -99/-99.9 twins (identical four "
         f"measured values) kept once; throughput ratio >= {OUTLIER_THR}",
    source=SRC_I, note="ratios of measured values", used_in="abstract, intro")

# ============================================================================ F. Endpoints corpus
ea = pd.read_csv(RAW + INPUTS["endpoints_all"])
e7 = pd.read_csv(RAW + INPUTS["endpoints_v07"])
e10 = pd.read_csv(RAW + INPUTS["endpoints_v10"])
e10["curve"] = e10.cohort + "|" + e10.submitter + "|" + e10.submission_package
e7["curve"] = e7.submitter + "|" + e7.system + "|" + e7.model
put("ep_all", {"points": len(ea), "releases": sorted(ea.release.unique())}, "count", source=INPUTS["endpoints_all"])
put("ep_v07", {"points": len(e7), "curves": int(e7.curve.nunique())}, "count", source=INPUTS["endpoints_v07"],
    note="curve = (submitter, system, model)")
put("ep_v10", {"points": len(e10), "curves": int(e10.curve.nunique()), "submitters": int(e10.submitter.nunique()),
               "cohorts": sorted(e10.cohort.unique())}, "count", source=INPUTS["endpoints_v10"],
    note="curve = (cohort, submitter, submission_package); submitter field as published", used_in="abstract, intro")
put("ep_total", {"points": len(e7) + len(e10), "curves": int(e7.curve.nunique() + e10.curve.nunique())}, "count",
    note="v0.7 + v1.0", used_in="abstract, intro")
mt = e10[e10.tool_calls_count.fillna(0) > 0]
mt_ds = e10[~e10.dataset.isin(SINGLE_TURN_DATASETS)]
put("ep_multiturn_points", {"by_tool_calls": len(mt), "by_dataset": len(mt_ds), "curves": int(mt.curve.nunique())},
    "count", n=len(e10), filt="tool_calls_count > 0 (cross-check: dataset not single-turn)",
    source=INPUTS["endpoints_v10"], used_in="intro")
isl = mt[mt.input_tokens_mean.fillna(0) > 0]
put("ep_isl_measured", {"points": len(isl), "of": len(mt), "curves": int(isl.curve.nunique()),
                        "of_curves": int(mt.curve.nunique()),
                        "mean_min": float(isl.input_tokens_mean.min()), "mean_max": float(isl.input_tokens_mean.max())},
    "measured", filt="multi-turn points with input_tokens_mean > 0 (0.0 means the counter was off)",
    source=INPUTS["endpoints_v10"], used_in="intro, conclusion")
mtray = e10[e10.nodes > 1]
put("ep_multitray_points", {"points": len(mtray), "max_total_accelerators": float(mtray.total_accelerators.max())},
    "count", n=len(e10), filt="nodes > 1 (a node is one accelerator tray)", source=INPUTS["endpoints_v10"],
    used_in="intro")

# per-point declarations from the v1.0 tree (config.yaml, system_desc.json, accuracy_results.json)
pts = {}
for rs in sorted(glob.glob(RAW + V10_TREE + "*/*/*/results/*/*/*/result_summary.json")):
    d_ = os.path.dirname(rs)
    rel = os.path.relpath(rs, RAW)
    sd = json.load(open(os.path.join(d_, "system_desc.json"))) if os.path.exists(os.path.join(d_, "system_desc.json")) else {}
    cfg = yaml.safe_load(open(os.path.join(d_, "config.yaml"))) if os.path.exists(os.path.join(d_, "config.yaml")) else {}
    eps = ((cfg or {}).get("endpoint_config") or {}).get("endpoints") or []
    eps = eps if isinstance(eps, list) else [eps]
    loop = bool(eps) and all(re.search(r"//(127(?:\.\d{1,3}){3}|localhost|\[::1\])(?:[:/]|$)", str(u)) for u in eps)
    acc = json.load(open(os.path.join(d_, "accuracy_results.json"))) if os.path.exists(os.path.join(d_, "accuracy_results.json")) else {}
    swe_e = [s_ for s_ in (acc.get("accuracy_scores") or []) if s_.get("dataset_name") == "swe_bench"]
    swe = [s_["score"] for s_ in swe_e]
    pts[rel] = dict(disagg=sd.get("disaggregated"), loop=loop, swe=swe[0] if swe else None,
                    swe_n=swe_e[0].get("unit_samples") if swe_e else None)
src_col = e10.source_path.map(lambda p: p if p in pts else None)
assert src_col.notna().all(), "public CSV source_path does not match the tree"
e10["disagg"] = [pts[p]["disagg"] for p in e10.source_path]
e10["loop"] = [pts[p]["loop"] for p in e10.source_path]
e10["swe"] = [pts[p]["swe"] for p in e10.source_path]
e10["swe_n"] = [pts[p]["swe_n"] for p in e10.source_path]
mtray = e10[e10.nodes > 1]
put("ep_multitray_disaggregated", {"multitray_disaggregated": int((mtray.disagg == True).sum()),
                                   "multitray": len(mtray),
                                   "singletray_disaggregated": int((e10[e10.nodes <= 1].disagg == True).sum()),
                                   "singletray": int((e10.nodes <= 1).sum())},
    "count", filt="system_desc.json 'disaggregated' per point", source=V10_TREE, used_in="intro")
put("ep_loopback_points", int(e10.loop.sum()), "count", n=len(e10),
    filt="config.yaml endpoint_config.endpoints host is in 127.0.0.0/8, localhost or ::1", source=V10_TREE, used_in="conclusion")

# ============================================================================ G. E1, a latency bound picks one point
rules = open(RAW + INPUTS["inference_rules"]).read().splitlines()
B = {}
for ln in rules:
    m = re.search(r"Server: TTFT/TPOT: (\d+) ms/(\d+) ms\. Interactive: TTFT/TPOT: (\d+) ms/(\d+) ms", ln)
    for tag, k in (("|DeepSeek-r1 |", "deepseek-r1"), ("|GPT-OSS-120B |", "gpt-oss-120b")):
        if m and tag in ln and k not in B:
            B[k] = {"Server": (int(m[1]), int(m[2])), "Interactive": (int(m[3]), int(m[4]))}
assert set(B) == {"deepseek-r1", "gpt-oss-120b"}
put("e1_bounds_ms", B, "rule", source=INPUTS["inference_rules"], note="p99 TTFT / p99 TPOT")


def fam(m):
    m = str(m).lower()
    return "deepseek-r1" if ("deepseek-r1" in m or "deepseek_r1" in m) else ("gpt-oss-120b" if "gpt-oss" in m else None)


def v07_acc(cfg):
    m = re.match(r"\s*(\d+)x", str(cfg))
    per = re.search(r"\((\d+) GPU/node\)", str(cfg))
    return int(m.group(1)) * (int(per.group(1)) if per else 1) if m else None


curves = []
acc_by_curve = {}
for rel, df in (("v0.7", e7), ("v1.0", e10)):
    for c, g in df.groupby("curve"):
        f = fam(g.model.iloc[0])
        if f:
            curves.append((rel, c, f, g.sort_values("concurrency")))
            acc_by_curve[c] = (v07_acc(g.node_config.iloc[0]) if rel == "v0.7" else float(g.total_accelerators.iloc[0]))
fail = {"ttft_only": 0, "tpot_only": 0, "both": 0}
fail_fam = {f_: {"ttft_only": 0, "tpot_only": 0, "both": 0} for f_ in B}
npts_fam = {f_: 0 for f_ in B}
ncurves_fam = {f_: 0 for f_ in B}
fr = {"deepseek-r1": [], "gpt-oss-120b": []}
npts = 0
for rel, c, f, g in curves:
    b = B[f]["Server"]
    npts += len(g)
    npts_fam[f] += len(g)
    ncurves_fam[f] += 1
    ok = g[(g.ttft_p99_ms <= b[0]) & (g.tpot_p99_ms <= b[1])]
    fr[f].append(float(ok.system_tps.max() / g.system_tps.max()) if len(ok) else None)
    bad = g[~((g.ttft_p99_ms <= b[0]) & (g.tpot_p99_ms <= b[1]))]
    for _, p in bad.iterrows():
        ft, fp = p.ttft_p99_ms > b[0], p.tpot_p99_ms > b[1]
        kind_ = "both" if ft and fp else "ttft_only" if ft else "tpot_only"
        fail[kind_] += 1
        fail_fam[f][kind_] += 1
ds = [v for v in fr["deepseek-r1"] if v is not None]
ds_acc = [acc_by_curve[c] for rel, c, f, g in curves if f == "deepseek-r1"]
put("e1_deepseek_curve_accelerators", {"min": min(ds_acc), "max": max(ds_acc), "curves": len(ds_acc)}, "count",
    filt="v0.7: node_config leading count, times the '(N GPU/node)' factor where stated; v1.0: total_accelerators",
    source=INPUTS["endpoints_v07"] + "; " + INPUTS["endpoints_v10"], used_in="intro")
put("e1_server_frac_of_peak", {"deepseek_curves": len(fr["deepseek-r1"]), "deepseek_min": min(ds), "deepseek_max": max(ds),
                               "gptoss_values": sorted(v for v in fr["gpt-oss-120b"] if v is not None)},
    "derived", n=npts, filt="v0.7 + v1.0 curves of the two models that carry Inference bounds; best point meeting "
    "both Server p99 bounds over the curve's maximum system_tps (public CSVs)",
    source=INPUTS["endpoints_v07"] + "; " + INPUTS["endpoints_v10"], used_in="abstract, intro")
put("e1_server_fail_breakdown", dict(fail, n_points=npts, n_curves=len(curves)), "derived", n=sum(fail.values()),
    filt="pooled over the v0.7 + v1.0 curves of both models that carry Inference bounds (deepseek-r1, Server "
         "2000/80 ms; gpt-oss-120b, Server 3000/80 ms), each point tested against its own model's Server p99 bounds; "
         "n = failing points, n_points = all points on those curves",
    source=INPUTS["endpoints_v07"] + "; " + INPUTS["endpoints_v10"],
    note="not cited in prose; the intro cites e1_server_fail_breakdown_reasoning")
put("e1_server_fail_breakdown_reasoning", dict(fail_fam["deepseek-r1"], n_points=npts_fam["deepseek-r1"],
                                                n_curves=ncurves_fam["deepseek-r1"]), "derived",
    n=sum(fail_fam["deepseek-r1"].values()),
    filt="v0.7 + v1.0 curves of the reasoning MoE (deepseek-r1) only, Server p99 bounds 2000/80 ms; "
         "n = failing points, n_points = all points on those curves",
    source=INPUTS["endpoints_v07"] + "; " + INPUTS["endpoints_v10"], used_in="intro")
put("e1_server_fail_breakdown_120b", dict(fail_fam["gpt-oss-120b"], n_points=npts_fam["gpt-oss-120b"],
                                          n_curves=ncurves_fam["gpt-oss-120b"]), "derived",
    n=sum(fail_fam["gpt-oss-120b"].values()),
    filt="v0.7 + v1.0 curves of the 120B MoE (gpt-oss-120b) only, Server p99 bounds 3000/80 ms",
    source=INPUTS["endpoints_v07"] + "; " + INPUTS["endpoints_v10"])

# ============================================================================ H. E2 speculative decoding (declared)
spec_n = 0
for rel in e10.source_path:
    py = yaml.safe_load(open(os.path.join(RAW, os.path.dirname(rel), "point.yaml"))) or {}
    sp = py.get("speculative_decoding")
    spec_n += int(isinstance(sp, dict) and bool(sp))
put("e2_spec_points", spec_n, "count", n=len(e10), filt="point.yaml speculative_decoding is a non-empty mapping",
    source=V10_TREE, note="declared configuration, not measured")

# ============================================================================ I. E3 unit of work
QM, DM = "qwen3_6-35b-a3b", "deepseek-v4_1-flash"
e10["acc_key"] = e10.accelerator_model.fillna("CPU only")
groups = []
for (s_, a_, t_), g in e10.groupby(["submitter", "acc_key", "total_accelerators"]):
    q, d_ = g[g.model == QM], g[g.model == DM]
    if q.curve.nunique() == 1 and d_.curve.nunique() == 1:
        groups.append(dict(sub=s_, acc=a_, ta=t_, q=q, d=d_))
shared_acc = {a for a in {g_["acc"] for g_ in groups} if sum(g_["acc"] == a for g_ in groups) > 1}


def e3_ratios(gs):
    tok, turn = [], []
    for g_ in gs:
        qi, di = g_["q"].set_index("concurrency"), g_["d"].set_index("concurrency")
        for c in sorted(set(qi.index) & set(di.index)):
            if E3_CONC[0] <= c <= E3_CONC[1]:
                tok.append(qi.loc[c, "system_tps"] / di.loc[c, "system_tps"])
                turn.append(qi.loc[c, "qps"] / di.loc[c, "qps"])
    return {"pairs_of_curves": len(gs), "submitters": len({g_["sub"] for g_ in gs}), "n": len(tok),
            "tok_min": min(tok), "tok_max": max(tok), "turn_min": min(turn), "turn_max": max(turn)}


prim = [g_ for g_ in groups if g_["acc"] in shared_acc]
assert len(shared_acc) == 1
put("e3_ratios", e3_ratios(prim) | {"total_accelerators": sorted({float(g_["ta"]) for g_ in prim})},
    "derived", filt=f"(submitter, accelerator string, total accelerators) groups holding exactly one curve of each "
    f"of the two models, on the accelerator string that more than one submitter ran; matched concurrency "
    f"{E3_CONC[0]}-{E3_CONC[1]}; smaller model over larger model; system_tps (output tokens / duration) and qps "
    "(completed turns / duration)", source=INPUTS["endpoints_v10"], note="ratios of measured rates",
    used_in="abstract, intro")
put("sens_e3_ratios_all_groups", e3_ratios(groups), "derived",
    filt="as e3_ratios, every qualifying group including a single-submitter tray of another accelerator",
    source=INPUTS["endpoints_v10"])
e3_curves = [g_[k].curve.iloc[0] for g_ in prim for k in ("q", "d")]
e3 = e10[e10.curve.isin(e3_curves)]
otpt = {m: float(np.median(e3[e3.model == m].output_tokens_mean.dropna())) for m in (QM, DM)}
put("e3_output_tokens_per_turn_median", {"small_moe": otpt[QM], "large_moe": otpt[DM],
                                         "n_points": {m: int((e3.model == m).sum()) for m in (QM, DM)}}, "measured",
    filt="points of the paired curves above; median over points of the per-point mean output tokens per turn",
    source=INPUTS["endpoints_v10"], used_in="intro")
swe = {m: [float(v) for v in e3[e3.model == m].swe if pd.notna(v)] for m in (QM, DM)}
put("e3_swebench_median", {"small_moe": {"n": len(swe[QM]), "median": st.median(swe[QM])},
                           "large_moe": {"n": len(swe[DM]), "median": st.median(swe[DM])},
                           "unit_samples_distinct": sorted({int(v) for v in e3.swe_n if pd.notna(v)})},
    "submitter-reported", filt="points of the paired curves above that carry a swe_bench entry in "
    "accuracy_results.json (submitters pooled)", source=V10_TREE,
    note="score field only; no per-task outcomes in data/raw", used_in="intro")

readme = open(RAW + "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md").read()
msz = {}
for name, key in (("Qwen3.6-35B-A3B", "small_moe"), ("DeepSeek-V4.1-Flash", "large_moe")):
    row = re.search(r"\|\s*" + re.escape(name) + r"\s*\|[^|]*\|\s*([^|]+)\|", readme).group(1)
    msz[key] = {"total_b": int(re.search(r"(\d+)B", row).group(1)), "readme_cell": row.strip()}
put("e3_model_sizes", msz, "metadata", source="endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
    note="total parameters in billions from the README model table; the largest suite model's size is not printed",
    used_in="intro")

# ============================================================================ J. E7 rated power
SP = json.load(open(RAW + INPUTS["endpoints_power"]))
meth = {}
measured = 0
for e in SP:
    sp = e["system_power"]
    for ns in sp["node_sets"]:
        meth[ns["power_method"]] = meth.get(ns["power_method"], 0) + 1
    measured += int(any(ns["power_method"] not in ("component_sum", "node_scaling") for ns in sp["node_sets"]))
put("e7_descriptors", {"files": len(SP), "methods": meth, "measured_method": measured}, "count",
    note="measured_method = descriptors with a node set whose power_method is neither of the two Tier 3 rated methods",
    source=INPUTS["endpoints_power"], used_in="intro, conclusion")
rtxt = open(RAW + INPUTS["endpoints_rules"]).read()
m_l = re.search(r"overhead_fraction\s*=\s*([\d.]+)\s+liquid", rtxt)
m_a = re.search(r"=\s*([\d.]+)\s+air-cooled systems", rtxt)
liq, air = float(m_l.group(1)), float(m_a.group(1))
put("e7_overheads", {"liquid": liq, "air": air}, "rule", source=INPUTS["endpoints_rules"],
    note="parsed from the 'overhead_fraction = 0.30 liquid ... = 0.50 air' block of the rules")
put("e7_air_over_liquid", (1 + air) / (1 + liq), "derived", source=INPUTS["endpoints_rules"],
    note="factor on a component-sum rating from declaring air instead of liquid cooling", used_in="conclusion")
same = {}
for e in SP:
    sp = e["system_power"]
    if len(sp["node_sets"]) != 1 or sp["node_sets"][0]["nodes_provisioned"] != 1:
        continue
    ns = sp["node_sets"][0]
    comp = ns.get("components") or {}
    if ns["power_method"] == "node_scaling" and sp.get("provisioned_power_kw"):
        same.setdefault(sp["system_desc_id"], {})["node_scaling_kw"] = sp["provisioned_power_kw"]
    if ns["power_method"] == "component_sum":
        notes_tdp = {k: int(v.replace(",", "")) for k, v in re.findall(r"D\.\d+ (\S+) ([\d,]+) W", sp.get("notes", ""))}

        def tdp_w(part):
            t = (comp.get(part) or {}).get("tdp_per_unit")
            if isinstance(t, dict) and t.get("value_w") is not None:
                return t["value_w"]
            name = str((comp.get(part) or {}).get("model", ""))
            hits = [v for k, v in notes_tdp.items() if k in name]
            return hits[0] if len(hits) == 1 else None
        cpu_w, acc_w = tdp_w("cpu"), tdp_w("accelerator")
        su = comp.get("scale_up_network") or {}
        su_w = su.get("aggregate_bandwidth_tbps", 0) * 1e12 * 8 * su.get("energy_per_bit_pj", {}).get("value_pj", 0) * 1e-12
        if cpu_w is not None and acc_w is not None and sp.get("system_desc_id"):
            it = comp["cpu"]["count_per_node"] * cpu_w + comp["accelerator"]["count_per_node"] * acc_w + su_w
            same.setdefault(sp["system_desc_id"], {})["component_sum_kw"] = it * (1 + (liq if sp["cooling"] == "liquid" else air)) / 1000
both = {k: v for k, v in same.items() if len(v) == 2}
assert len(both) == 1, same
(k_, v_), = both.items()
put("e7_same_tray", {"component_sum_kw": v_["component_sum_kw"], "node_scaling_kw": v_["node_scaling_kw"],
                     "ratio_minus_1": v_["component_sum_kw"] / v_["node_scaling_kw"] - 1}, "rated",
    filt="the one single-tray system_desc_id rated by both methods; component sum = (CPU TDP x count + "
         "accelerator TDP x count + scale-up bandwidth x 8 x pJ/bit) x (1 + cooling overhead); TDPs read from "
         "the descriptor notes (Appendix D defaults)", source=INPUTS["endpoints_power"], used_in="intro")

# ============================================================================ K. E8 concentration and pairs
cm = e10.groupby("curve").agg(sub=("submitter", "first"), model=("model", "first"),
                              acc=("accelerator_model", "first"), ta=("total_accelerators", "first"))
vend = cm.acc.map(lambda a: "CPU only" if pd.isna(a) else str(a).split()[0])
vc = vend.value_counts()
put("e8_curves_top_vendor", {"top": int(vc.iloc[0]), "curves": len(cm), "cpu_only": int((vend == "CPU only").sum())},
    "count", filt="first word of accelerator_model per curve; vendor names withheld", source=INPUTS["endpoints_v10"],
    used_in="abstract, intro, conclusion")
gaps, npairs, pair_subs = [], 0, []
for kk, g in cm.reset_index().groupby(["model", "acc", "ta"]):
    if g["sub"].nunique() < 2:
        continue
    npairs += 1
    pair_subs.append(set(g["sub"]))
    a, b = (e10[e10.curve == c].set_index("concurrency").system_tps for c in g.curve.iloc[:2])
    for c in sorted(set(a.index) & set(b.index)):
        gaps.append(abs(a[c] - b[c]) / min(a[c], b[c]))
common_sub = set.intersection(*pair_subs) if pair_subs else set()
put("e8_pairs", {"pairs": npairs, "matched_points": len(gaps), "median_gap": st.median(gaps),
                 "one_submitter_in_every_pair": len(common_sub) == 1}, "derived",
    filt="curves with the same model, accelerator string, and total accelerators from different submitters; gap = "
         "|a-b|/min(a,b) of system_tps at matched concurrency", source=INPUTS["endpoints_v10"],
    used_in="conclusion")
# shared source files: SHA-256 of every regular file under each package's src/ directory
def src_digests(curve_id):
    coh, sub, pkg = curve_id.split("|")
    root = os.path.join(RAW, V10_TREE, coh, sub, pkg, "src")
    out = set()
    for dp, _, fns in os.walk(root):
        for fn in fns:
            fp = os.path.join(dp, fn)
            if os.path.isfile(fp) and not os.path.islink(fp):
                out.add(sha256(fp))
    return out


shared_src = []
for kk, g in cm.reset_index().groupby(["model", "acc", "ta"]):
    if g["sub"].nunique() < 2:
        continue
    assert len(g) == 2, kk
    ca, cb = g.curve.iloc[0], g.curve.iloc[1]
    da, db = src_digests(ca), src_digests(cb)
    shared_src.append({"model": kk[0], "a": ca, "b": cb, "a_files": len(da), "b_files": len(db),
                       "shared_files": len(da & db)})
put("e8_pairs_shared_src", {"pairs": shared_src, "shared_counts": [p["shared_files"] for p in shared_src],
                            "every_pair_shares": all(p["shared_files"] > 0 for p in shared_src)}, "count",
    filt="the cross-submitter pairs of e8_pairs; distinct SHA-256 digests of regular files under each package's "
         "src/ directory, intersected per pair (counts are distinct digests)",
    source=V10_TREE + "<cohort>/<submitter>/<submission_package>/src/", used_in="conclusion")
rep = int(e10.duplicated(["curve", "concurrency"]).sum())
put("ep_repeated_points", rep, "count", n=len(e10), filt="points sharing (curve, concurrency)",
    note="0 means every point is one run", used_in="conclusion")

# ============================================================================ write
json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1, sort_keys=False)
print("wrote", OUT, len(R), "keys")

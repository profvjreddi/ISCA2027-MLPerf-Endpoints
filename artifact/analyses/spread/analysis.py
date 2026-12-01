#!/usr/bin/env python3
"""Spread unit: how far apart are different organizations' results on the same hardware in Closed datacenter
Inference?

Reads only data/raw (read-only). Writes results.json (counts and statistics only; no vendor, chip or submitter
name) and groups_internal.csv (internal working file with names; not for the paper) next to this script.
No outcome number is typed by hand. Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import itertools
import json
import math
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
OUT_INTERNAL = os.path.join(HERE, "groups_internal.csv")
SRC = "inference/mlperf_inference_all_14_rounds_public.csv.gz"
SEED = 20261123
N_BOOT = 4000


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ------------------------------------------------ normalizers copied verbatim from analysis/corpus/analysis.py
# (copied, not imported: importing that script would run it and rewrite its results.json)
def norm_org(s):
    if pd.isna(s):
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
    x = x.lower().replace("(r)", "").replace("(tm)", "")
    x = x.encode("ascii", "ignore").decode()
    x = re.sub(r"[^a-z0-9]", "", x)
    return x or None


ACC_STRIP_WORDS = {"virtualized", "sxm", "sxm2", "sxm3", "sxm4", "sxm5", "pcie", "pci", "nvl", "hhhl", "fhfl", "cts",
                   "hbm3", "hbm3e", "hbm", "dlc", "mig", "gpu", "server", "edition", "tensor", "core", "superchip",
                   "accelerator", "ai", "processor", "graphics", "power", "cap",
                   "nvidia", "tesla", "amd", "instinct", "intel", "qualcomm", "google", "xilinx", "arm", "habana",
                   "huawei", "graphcore", "samsung", "furiosaai", "moffett", "untetherai", "sapeon", "neuchips",
                   "centaur", "syntiant", "silicon", "labs", "maxsun", "ms"}


def acc_l2(x):
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", " ").replace("(tm)", " ").encode("ascii", "ignore").decode()
    x = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", x)
    x = re.sub(r"[-_/,;:+&]", " ", x)
    x = re.sub(r"\b\d+(\.\d+)?\s*(gb|g|gib|w|mhz|ghz|v)\b", " ", x)
    toks = [t_ for t_ in re.split(r"\s+", x) if t_ and t_ not in ACC_STRIP_WORDS]
    out = re.sub(r"[^a-z0-9]", "", "".join(toks))
    return out or None


def cpu_l2(x):
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", " ").replace("(tm)", " ").encode("ascii", "ignore").decode()
    x = re.sub(r"\([^)]*\)", " ", x)
    x = re.sub(r"@.*$", " ", x)
    x = re.sub(r"\b\d+(\.\d+)?\s*(mhz|ghz)\b", " ", x)
    x = re.sub(r"\b\d+\s*-?\s*cores?\b", " ", x)
    x = re.sub(r"\b(processor|cpu|cpus)\b", " ", x)
    out = re.sub(r"[^a-z0-9]", "", x)
    return out or None


def sw_l2(x):
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().encode("ascii", "ignore").decode()
    toks = {re.sub(r"[^a-z0-9]", "", t_) for t_ in re.split(r"[\s;,+/|()\-_:=]+", x)
            if t_ and not re.fullmatch(r"v?[\d.]+[a-z]?", t_)}
    toks.discard("")
    return "|".join(sorted(toks)) or None


# Joint-partner submitter strings in Closed Inference (same list as JOINT in analysis/corpus/analysis.py),
# normalized with norm_org.
JOINT_RAW = ["Broadcom_Supermicro", "Dell_AMD", "Dell_Broadcom", "Dell_MangoBoost", "Intel_VMware", "Lambda_SIT",
             "RedHat_Intel", "RedHat_Supermicro", "Supermicro_MangoBoost", "Supermicro_RedHat", "Xilinx/Mipsology"]
JOINT = {norm_org(x) for x in JOINT_RAW}
# partners of each joint string, normalized the same way (e.g. "Dell_AMD" -> {"dell", "amd"}); constructed
JOINT_PARTS = {norm_org(x): {norm_org(p) for p in re.split(r"[_/]", x)} for x in JOINT_RAW}
TIE_RTOL = 1e-9


# ------------------------------------------------ constructed mappings of this unit
def bench_key(cm):
    """Benchmark identity within a round: canonical_model with spelling aliases folded. Accuracy targets
    (99 vs 99.9) and the interactive variant stay separate benchmarks because their rules differ."""
    s = str(cm).lower()
    s = re.sub(r"-99\.0$", "-99", s)
    s = s.replace("3d-u-net", "3d-unet")
    s = {"resnet": "resnet50", "wan-2.2-t2v-a14b": "text-to-video", "qwen3-vl-235b-a22b": "vlm"}.get(s, s)
    return s


# Accelerator vendor from the accelerator string (constructed; internal only, never printed to results.json).
# The value is the norm_org() spelling of the vendor's own submitter name, so "vendor submitted" is an exact
# string match on the normalized organization.
VENDOR_RX = [
    (r"nvidia|\btesla\b|quadro", "nvidia"),
    (r"\bamd\b|instinct|\bmi3\d\d", "amd"),
    (r"qualcomm|cloud ai 100", "qualcomm"),
    (r"intel|habana|gaudi", "intel"),
    (r"\btpu\b", "google"),
    (r"xilinx", "xilinx"),
    (r"neuchips|recaccel", "neuchips"),
    (r"sapeon", "sapeon"),
    (r"untether", "untetherai"),
    (r"br104|biren", "biren"),
    (r"inferentia", "amazon"),
]


def acc_vendor(a):
    s = str(a).lower()
    for rx, v in VENDOR_RX:
        if re.search(rx, s):
            return v
    return None


def to_int(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return int(v) if v == v and v > 0 and v == int(v) else None


R = {}


KINDS = {"measured", "derived", "constructed"}
CI_VENDOR = ["VENDOR_RX (constructed accelerator-string-to-vendor regex map in analysis.py)"]
CI_JOINT = ["JOINT_RAW (constructed list of 11 joint-partner submitter strings, from analysis/corpus)"]


def put(key, value, kind, n=None, filt=None, note=None, formula=None, field_kinds=None, constructed_inputs=None):
    assert kind in KINDS, kind
    rec = {"value": value, "kind": kind}
    if constructed_inputs:
        rec["rests_on_constructed_inputs"] = list(constructed_inputs)
    if n is not None:
        rec["N"] = n
    if filt:
        rec["filter"] = filt
    if formula:
        rec["formula"] = formula
    if field_kinds:
        rec["field_kinds"] = field_kinds
    if note:
        rec["note"] = note
    rec["source"] = SRC
    R[key] = rec


def rp(p):
    """p-values to 3 significant digits (r4 would print small p-values as 0.0)."""
    return None if p is None else float(f"{p:.3g}")


def r4(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(float(x), 4)


# ================================================================ LOAD AND FILTER
d = pd.read_csv(RAW + SRC, low_memory=False)
RESULT_KEYS = ["release", "track", "public_id", "system_name", "model_raw", "scenario", "accuracy"]
cdc = d[(d.division == "closed") & (d.track == "datacenter")].copy()
n_cdc = len(cdc)
cdc = cdc.drop_duplicates(RESULT_KEYS)
n_cdc_dedup = len(cdc)
cdc["org"] = cdc["organization"].map(norm_org)
cdc["acc1"] = [norm_l1(x) for x in cdc["accelerator"].tolist()]
cdc["acc2"] = [acc_l2(x) for x in cdc["accelerator"].tolist()]
cdc["nacc"] = [to_int(x) for x in cdc["accelerators_per_node"].tolist()]
cdc["cpu"] = [cpu_l2(x) for x in cdc["host_cpu"].tolist()]
cdc["ncpu"] = [to_int(x) for x in cdc["host_processors_per_node"].tolist()]
cdc["sw"] = [sw_l2(x) for x in cdc["software"].tolist()]
cdc["bench"] = cdc["canonical_model"].map(bench_key)
cdc["vendor"] = cdc["accelerator"].map(acc_vendor)
cdc["inferred_b"] = cdc["inferred"].astype(str).str.lower().isin(["true", "1"])
cdc["power_b"] = cdc["has_power"].astype(str).str.lower().isin(["true", "1"])
cdc["lower_better"] = cdc["unit"].astype(str).str.startswith("latency")

steps = {"closed_dc_rows": n_cdc, "after_result_key_dedup": n_cdc_dedup}
s1 = cdc[cdc.nodes == 1]
steps["nodes_eq_1"] = len(s1)
s2 = s1[s1.acc1.notna() & s1.nacc.notna()]
steps["accelerator_and_count_present"] = len(s2)
s3 = s2[s2.result.notna() & (s2.result > 0)]
steps["result_positive"] = len(s3)
base = s3[~s3.inferred_b]
steps["not_inferred"] = len(base)
put("filter_steps", steps, "derived",
    filt="division=='closed' & track=='datacenter'; dedup on corpus RESULT_KEYS; nodes==1; accelerator string and "
         "a positive integer accelerators_per_node present (CPU-only rows drop here); result>0; inferred==False",
    note="rows remaining after each successive filter")
put("vendor_unmapped_rows", int(base.vendor.isna().sum()), "derived", n=len(base),
    note="rows in the analysis universe whose accelerator string matched no vendor pattern")

GROUP = ["release", "bench", "scenario", "unit", "acc1", "nacc"]


def org_best(frame, keys):
    """One value per (group, org): the org's best result (max throughput, min latency) and that row's fields."""
    f = frame.copy()
    f["score"] = np.where(f.lower_better, -f.result, f.result)
    f = f.sort_values("score", ascending=False)
    best = f.drop_duplicates(keys + ["org"])
    nrows = frame.groupby(keys + ["org"]).size().rename("org_rows").reset_index()
    return best.merge(nrows, on=keys + ["org"])


def group_stats(best, keys):
    rows = []
    for gk, g in best.groupby(keys, sort=False):
        k = len(g)
        if k < 2:
            continue
        v = g.result.to_numpy(dtype=float)
        lb = bool(g.lower_better.iloc[0])
        score = -v if lb else v
        order = np.argsort(-score, kind="stable")
        orgs_l = list(g.org)
        # Tie rule: orgs whose score equals the best within rtol=1e-9 share the lead. A shared lead is reported
        # three ways (untied only, ties as lead, fractional credit 1/|tied set|). Ranks are competition ranks:
        # 1 + number of orgs strictly better, so tied orgs share the better rank.
        top = np.isclose(score, score.max(), rtol=TIE_RTOL, atol=0.0)
        n_top = int(top.sum())
        leader_org = g.org.iloc[order[0]]  # internal file only; arbitrary within a tie
        vend = g.vendor.iloc[0]
        vendor_in = vend is not None and vend in set(orgs_l)
        vi = orgs_l.index(vend) if vendor_in else None
        is_vj = [(o == vend) or (o in JOINT and vend is not None and vend in o) for o in orgs_l]
        vendor_joint_in = vend is not None and any(is_vj)
        v_top = bool(top[vi]) if vendor_in else False
        vj_top = sum(1 for i in range(k) if is_vj[i] and top[i])
        best_v = v[order[0]]
        rec = dict(zip(keys, gk if isinstance(gk, tuple) else (gk,)))
        rec.update({
            "k": k, "ratio": float(v.max() / v.min()),
            "cv": float(np.std(v, ddof=1) / np.mean(v)),
            "max_over_median": float((v.max() / np.median(v)) if not lb else (np.median(v) / v.min())),
            "lower_better": lb, "leader_org": leader_org, "n_tied_top": n_top, "vendor": vend,
            "vendor_in": vendor_in, "vendor_joint_in": vendor_joint_in,
            "vendor_leads_any": vendor_in and v_top,
            "vendor_leads_untied": vendor_in and v_top and n_top == 1,
            "vendor_tied_lead": vendor_in and v_top and n_top >= 2,
            "vendor_lead_credit": (1.0 / n_top) if (vendor_in and v_top) else 0.0,
            "vendor_joint_leads_any": vendor_joint_in and vj_top > 0,
            "vendor_joint_lead_credit": (vj_top / n_top) if vendor_joint_in else 0.0,
            "vendor_rank": (1 + int(((score > score[vi]) & ~np.isclose(score, score[vi], rtol=TIE_RTOL, atol=0.0)).sum())
                            if vendor_in else None),
            "joint_with_partner": any(o in JOINT_PARTS and any(p in set(orgs_l) for p in JOINT_PARTS[o])
                                      for o in orgs_l),
            "vendor_over_best": (float(best_v / v[list(g.org).index(vend)]) if not lb
                                 else float(v[list(g.org).index(vend)] / best_v)) if vendor_in else None,
            "n_cpu": int(g.cpu.nunique(dropna=False)), "cpu_missing": int(g.cpu.isna().sum()),
            "n_sw": int(g.sw.nunique(dropna=False)),
            "orgs": "|".join(g.org.iloc[order]), "values": "|".join(f"{x:.6g}" for x in v[order]),
            "cpus": "|".join(str(x) for x in g.cpu.iloc[order]),
        })
        rows.append(rec)
    return pd.DataFrame(rows)


def q(x, p):
    return r4(np.quantile(np.asarray(x, dtype=float), p)) if len(x) else None


def summary(G):
    if len(G) == 0:
        return {"groups": 0}
    return {
        "groups": int(len(G)),
        "groups_k_ge3": int((G.k >= 3).sum()),
        "ratio_median": q(G.ratio, 0.5), "ratio_q25": q(G.ratio, 0.25), "ratio_q75": q(G.ratio, 0.75),
        "ratio_q90": q(G.ratio, 0.9), "ratio_max": r4(G.ratio.max()),
        "cv_median": q(G.cv, 0.5), "cv_q25": q(G.cv, 0.25), "cv_q75": q(G.cv, 0.75),
        "share_ratio_gt_1.10": r4((G.ratio > 1.10).mean()), "share_ratio_gt_1.25": r4((G.ratio > 1.25).mean()),
        "share_ratio_gt_1.50": r4((G.ratio > 1.50).mean()), "share_ratio_gt_2.00": r4((G.ratio > 2.00).mean()),
    }


def cluster_boot_median(G, col, cluster_cols, rng):
    """95% percentile interval of the median of G[col], resampling hardware clusters with replacement."""
    if len(G) < 2:
        return None
    cl = G.groupby(cluster_cols).indices
    idx = list(cl.values())
    vals = G[col].to_numpy(dtype=float)
    meds = []
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(idx), len(idx))
        sample = np.concatenate([vals[idx[i]] for i in pick])
        meds.append(np.median(sample))
    return {"lo": r4(np.quantile(meds, 0.025)), "hi": r4(np.quantile(meds, 0.975)), "clusters": len(idx),
            "reps": N_BOOT, "seed": SEED}


def poisson_binomial_pmf(ps):
    dist = np.zeros(len(ps) + 1)
    dist[0] = 1.0
    for p in ps:
        dist[1:] = dist[1:] * (1 - p) + dist[:-1] * p
        dist[0] *= (1 - p)
    return dist


def poisson_binomial_lower(ps, obs):
    """Exact P(X <= obs) for X = sum of independent Bernoulli(p_i)."""
    return float(poisson_binomial_pmf(ps)[: int(obs) + 1].sum())


def sign_test_two_sided(a, b):
    """Exact two-sided sign test for a 'above' vs b 'below' (ties excluded beforehand)."""
    n_ = a + b
    if n_ == 0:
        return None
    lo = min(a, b)
    p = sum(math.comb(n_, i) for i in range(0, lo + 1)) / 2 ** n_
    return min(1.0, 2 * p)


def vendor_block(V):
    """Vendor lead counts under the three tie rules, the expectation under random order, and lower-tail
    Poisson-binomial p-values (groups treated as independent; indicative only)."""
    ps = (1.0 / V.k).tolist()
    untied = int(V.vendor_leads_untied.sum())
    anyl = int(V.vendor_leads_any.sum())
    return {"groups": int(len(V)), "leads_untied_only": untied,
            "groups_vendor_in_tied_lead": int(V.vendor_tied_lead.sum()),
            "leads_ties_as_lead": anyl, "leads_fractional_credit": r4(V.vendor_lead_credit.sum()),
            "expected_if_random": r4(sum(ps)),
            "p_lower_le_untied_if_random": rp(poisson_binomial_lower(ps, untied)) if len(V) else None,
            "p_lower_le_ties_as_lead_if_random": rp(poisson_binomial_lower(ps, anyl)) if len(V) else None}


def cluster_vote(V, credit_col):
    """One vote per (release, accelerator, count) cluster: is the vendor's lead credit in the cluster above or
    below the cluster's own expectation (sum of 1/k over its vendor-present groups)?"""
    c = V.groupby(["release", "acc1", "nacc"]).agg(obs=(credit_col, "sum"), exp=("k", lambda s: float((1.0 / s).sum())))
    above = int((c.obs > c.exp + 1e-9).sum())
    below = int((c.obs < c.exp - 1e-9).sum())
    return {"clusters": int(len(c)), "above_expected": above, "below_expected": below,
            "equal": int(len(c) - above - below), "sign_test_p_two_sided": rp(sign_test_two_sided(above, below))}


rng = np.random.default_rng(SEED)
FILT_MAIN = ("Closed datacenter Inference, nodes==1, inferred rows excluded; group = (release, benchmark incl. "
             "accuracy target and interactive variant, scenario, unit, accelerator string normalized at level 1, "
             "accelerators per node); one value per normalized organization = its best result in the group; "
             "groups with >=2 organizations")

# ================================================================ MAIN ANALYSIS
best = org_best(base, GROUP)
G = group_stats(best, GROUP)
all_groups = best.groupby(GROUP).size()
put("groups_total", int(len(all_groups)), "derived", n=len(base),
    filt="all (release, benchmark, scenario, unit, accelerator, count) groups in the universe, any number of orgs")
put("groups_by_n_orgs", {str(k): int(v) for k, v in all_groups.value_counts().sort_index().items()}, "derived",
    note="number of groups by how many distinct normalized organizations they hold")
put("groups_k_ge2", int((all_groups >= 2).sum()), "derived", filt=FILT_MAIN)
put("groups_k_ge3", int((all_groups >= 3).sum()), "derived", filt=FILT_MAIN.replace(">=2", ">=3"))
put("rows_in_k_ge2_groups", int(best.merge(G[GROUP], on=GROUP).org_rows.sum()), "derived",
    note="analysis-universe rows that fall in a group with >=2 organizations (before taking each org's best)")
put("hardware_configs_k_ge2", int(G.groupby(["release", "acc1", "nacc"]).ngroups), "derived",
    note="distinct (release, accelerator, count) clusters among the >=2-org groups; used as bootstrap clusters")
put("distinct_orgs_k_ge2", int(len(set("|".join(G.orgs).split("|")))), "derived",
    note="distinct normalized organizations appearing in at least one >=2-org group")
put("distinct_accelerators_k_ge2", int(G.acc1.nunique()), "derived")

S = summary(G)
put("spread_all", S, "derived", n=int(len(G)), filt=FILT_MAIN,
    formula="ratio = max/min of the org-best values in a group; cv = sample std (ddof=1) / mean of org-best values; "
            "quantiles by numpy linear interpolation; share_* = fraction of groups above the threshold")
put("spread_all_ratio_median_ci95", cluster_boot_median(G, "ratio", ["release", "acc1", "nacc"], rng), "derived",
    n=int(len(G)), formula="cluster bootstrap over (release, accelerator, count), percentile interval of the median")
put("spread_all_cv_median_ci95", cluster_boot_median(G, "cv", ["release", "acc1", "nacc"], rng), "derived",
    n=int(len(G)))
G3 = G[G.k >= 3]
put("spread_k_ge3", summary(G3), "derived", n=int(len(G3)), filt=FILT_MAIN.replace(">=2", ">=3"))
put("spread_k_ge3_ratio_median_ci95", cluster_boot_median(G3, "ratio", ["release", "acc1", "nacc"], rng),
    "derived", n=int(len(G3)))
put("spread_k_ge3_max_over_median", {"median": q(G3.max_over_median, 0.5), "q75": q(G3.max_over_median, 0.75)},
    "derived", n=int(len(G3)),
    formula="best org-best value / median org-best value (inverted for latency); a top-outlier check")
G2 = G[G.k == 2]
put("spread_k_eq2", summary(G2), "derived", n=int(len(G2)))

put("spread_by_scenario", {sc: summary(g) for sc, g in G.groupby("scenario")}, "derived", n=int(len(G)),
    filt=FILT_MAIN, note="scenario as in the raw scenario column; single_stream rows are latency (lower is better)")
put("spread_by_round", {r: {"groups": int(len(g)), "ratio_median": q(g.ratio, 0.5), "cv_median": q(g.cv, 0.5)}
                        for r, g in G.groupby("release")}, "derived", n=int(len(G)), filt=FILT_MAIN)
llm = G.unit.eq("tokens/s")
put("spread_by_unit_family", {"tokens_per_s": summary(G[llm]), "other_units": summary(G[~llm])}, "derived",
    n=int(len(G)), note="tokens/s groups are the LLM-style benchmarks; the rest report samples/s, queries/s or latency")


# ---------------------------------------------------------------- Server vs Offline, size of the gap
def excess_ratio(Ga, Gb):
    ma, mb = np.median(Ga.ratio), np.median(Gb.ratio)
    return float((ma - 1) / (mb - 1)) if mb > 1 else None


def excess_ratio_boot(Gx, rng):
    """Cluster bootstrap of (median Server ratio - 1) / (median Offline ratio - 1), resampling (release,
    accelerator, count) clusters of the Server and Offline groups together."""
    Gx = Gx[Gx.scenario.isin(["server", "offline"])]
    idx = list(Gx.groupby(["release", "acc1", "nacc"]).indices.values())
    rat = Gx.ratio.to_numpy(dtype=float)
    srv = Gx.scenario.eq("server").to_numpy()
    out = []
    for _ in range(N_BOOT):
        pick = np.concatenate([idx[i] for i in rng.integers(0, len(idx), len(idx))])
        a, b = rat[pick][srv[pick]], rat[pick][~srv[pick]]
        if len(a) and len(b) and np.median(b) > 1:
            out.append((np.median(a) - 1) / (np.median(b) - 1))
    return {"point": r4(excess_ratio(Gx[srv], Gx[~srv])), "lo": r4(np.quantile(out, 0.025)),
            "hi": r4(np.quantile(out, 0.975)), "clusters": len(idx), "reps": N_BOOT, "valid_reps": len(out),
            "server_groups": int(srv.sum()), "offline_groups": int((~srv).sum())}


put("server_over_offline_excess", {"k_ge2": excess_ratio_boot(G, rng), "k_eq2_only": excess_ratio_boot(G2, rng)},
    "derived", n=int(G.scenario.isin(["server", "offline"]).sum()), filt=FILT_MAIN + "; Server and Offline only",
    formula="(median Server ratio - 1) / (median Offline ratio - 1); 95% cluster-bootstrap percentile interval",
    note="k_eq2_only removes any difference in organizations per group between the scenarios")

# ---------------------------------------------------------------- ties and possible republication
put("ties_and_possible_republication", {
    "groups_ratio_exactly_1": int((G.ratio == 1.0).sum()),
    "groups_ratio_below_1.001": int((G.ratio < 1.001).sum()),
    "groups_with_tied_leader": int((G.n_tied_top >= 2).sum()),
    "groups_joint_string_with_own_partner": int(G.joint_with_partner.sum())}, "derived", n=int(len(G)),
    filt=FILT_MAIN, constructed_inputs=CI_JOINT,
    note="a ratio of exactly 1 or below 1.001 is consistent with one result published under more than one "
         "organization; a joint-partner string next to one of its own partners counts one company twice. "
         "tied leader = two or more orgs equal to the group best within rtol 1e-9")
put("sens_drop_ratio_below_1001", summary(G[G.ratio >= 1.001]), "derived", n=int((G.ratio >= 1.001).sum()),
    filt=FILT_MAIN + "; groups with ratio < 1.001 (possible republication) removed")
_go = best.groupby(GROUP).org.agg(lambda s: set(s)).rename("grp_orgs").reset_index()
_bb = best.merge(_go, on=GROUP)
_dropj = np.array([(o in JOINT_PARTS) and bool(JOINT_PARTS[o] & s) for o, s in zip(_bb.org, _bb.grp_orgs)])
G_jp = group_stats(_bb[~_dropj].drop(columns="grp_orgs"), GROUP)
put("sens_drop_joint_when_partner_present", {**summary(G_jp), "org_best_rows_removed": int(_dropj.sum())},
    "derived", n=int(len(G_jp)),
    filt=FILT_MAIN + "; in a group where a joint-partner string sits next to one of its own partners, the joint "
                     "string's org-best row is removed before computing the spread",
    constructed_inputs=CI_JOINT)

# ---------------------------------------------------------------- vendor leadership
V = G[G.vendor_in]
put("vendor_present_groups", {"groups_with_vendor": int(len(V)), "groups_without_vendor": int((~G.vendor_in).sum()),
                              "groups_vendor_unmapped": int(G.vendor.isna().sum())}, "derived", n=int(len(G)),
    filt=FILT_MAIN + "; vendor submitted = a normalized organization equals the accelerator vendor's normalized "
                     "name (vendor taken from the accelerator string by a regex map in analysis.py)",
    constructed_inputs=CI_VENDOR)
TIE_RULE = ("tie rule: orgs equal to the group best within rtol 1e-9 share the lead. leads_untied_only counts groups "
            "where the vendor alone is best; leads_ties_as_lead also counts groups where the vendor is among tied "
            "leaders; leads_fractional_credit gives 1/(number tied) for a shared lead, which has the same expectation "
            "as an untied lead under random order. Ranks are competition ranks (1 + orgs strictly better), so tied "
            "orgs share the better rank")
VB = vendor_block(V)
VB.update({
    "rank_counts_competition": {str(int(k)): int(v) for k, v in V.vendor_rank.value_counts().sort_index().items()},
    "best_over_vendor_median_when_not_leading": q(V[~V.vendor_leads_any].vendor_over_best, 0.5),
    "best_over_vendor_q75_when_not_leading": q(V[~V.vendor_leads_any].vendor_over_best, 0.75),
    "distinct_vendors": int(V.vendor.nunique()),
    "groups_by_vendor_count_sorted": sorted([int(x) for x in V.vendor.value_counts().tolist()], reverse=True)})
put("vendor_leads", VB, "derived", n=int(len(V)), filt="groups with >=2 orgs in which the accelerator vendor itself "
                                                         "submitted", constructed_inputs=CI_VENDOR,
    formula="expected_if_random = sum over groups of 1/k; p_lower = exact Poisson-binomial P(X <= observed) for the "
            "untied and ties-as-lead counts, treating groups as independent (they are not: groups share systems "
            "across benchmarks, scenarios and accuracy targets, so these p-values are indicative only; see "
            "vendor_leads_cluster_vote); best_over_vendor = leader value / vendor value (inverted for latency). "
            + TIE_RULE,
    note="vendor counts are listed without names, largest first")
vob = V.vendor_over_best
put("vendor_proximity_to_leader", {
    "within_1pct": int((vob <= 1.01).sum()), "within_3pct": int((vob <= 1.03).sum()),
    "within_5pct": int((vob <= 1.05).sum()), "more_than_10pct_behind": int((vob > 1.10).sum()),
    "leader_over_vendor_median_all": q(vob, 0.5)}, "derived", n=int(len(V)), constructed_inputs=CI_VENDOR,
    formula="leader value / vendor value (inverted for latency); 1.0 when the vendor leads or ties the lead",
    note="counts of vendor-present groups (>=2 orgs) by how close the vendor's own best result is to the group best")
vc = V.vendor.value_counts()
top_v = vc.index[0]
Vt, Vo = V[V.vendor == top_v], V[V.vendor != top_v]


def _nclus(x):
    return int(x.groupby(["release", "acc1", "nacc"]).ngroups)


put("vendor_leads_split_largest_vs_rest", {
    "largest_vendor": {**vendor_block(Vt), "median_k": q(Vt.k, 0.5), "clusters": _nclus(Vt)},
    "other_vendors_combined": {**vendor_block(Vo), "vendors": int(Vo.vendor.nunique()), "median_k": q(Vo.k, 0.5),
                               "clusters": _nclus(Vo),
                               "p_upper_ge_ties_as_lead_if_random": rp(
                                   float(poisson_binomial_pmf((1.0 / Vo.k).tolist())[int(Vo.vendor_leads_any.sum()):].sum())),
                               "cluster_vote_fractional_credit": cluster_vote(Vo, "vendor_lead_credit")}},
    "derived", n=int(len(V)), constructed_inputs=CI_VENDOR,
    note="the largest vendor is the one with the most vendor-present groups; no name is written. " + TIE_RULE)
V3 = V[V.k >= 3]
put("vendor_leads_k_ge3", vendor_block(V3), "derived", n=int(len(V3)), constructed_inputs=CI_VENDOR,
    note="groups treated as independent; indicative only. " + TIE_RULE)
put("vendor_leads_cluster_vote", {
    "all_vendors_fractional_credit": cluster_vote(V, "vendor_lead_credit"),
    "all_vendors_ties_as_lead": cluster_vote(V, "vendor_leads_any"),
    "largest_vendor_fractional_credit": cluster_vote(Vt, "vendor_lead_credit"),
    "largest_vendor_ties_as_lead": cluster_vote(Vt, "vendor_leads_any")}, "derived", n=_nclus(V),
    constructed_inputs=CI_VENDOR,
    formula="per (release, accelerator, count) cluster: vendor lead credit summed over the cluster's vendor-present "
            "groups vs the cluster's own expectation (sum of 1/k); exact two-sided sign test on above vs below, "
            "equal clusters excluded",
    note="one vote per hardware cluster; this is the test that respects the dependence among groups")
VJ = G[G.vendor_joint_in]
put("sens_vendor_leads_joint_counts_as_vendor", {
    "groups": int(len(VJ)), "leads_ties_as_lead": int(VJ.vendor_joint_leads_any.sum()),
    "leads_fractional_credit": r4(VJ.vendor_joint_lead_credit.sum()), "expected_if_random": r4((1.0 / VJ.k).sum())},
    "derived", n=int(len(VJ)), constructed_inputs=CI_VENDOR + CI_JOINT,
    note="a joint-partner string that contains the vendor's name also counts as the vendor (the expectation still "
         "gives the vendor one slot of k, so it is slightly low when vendor and joint string are both present)")
put("spread_vendor_present_vs_absent", {"vendor_present": summary(V), "vendor_absent": summary(G[~G.vendor_in])},
    "derived", n=int(len(G)), constructed_inputs=CI_VENDOR)
nonv = best[best.org != best.vendor]
Gn = group_stats(nonv, GROUP)
put("spread_excluding_vendor_org", summary(Gn), "derived", n=int(len(Gn)), constructed_inputs=CI_VENDOR,
    filt=FILT_MAIN + "; the accelerator vendor's own rows removed before grouping")

# ---------------------------------------------------------------- host CPU control
put("cpu_field_missing_rows", int(base.cpu.isna().sum()), "derived", n=len(base), note="host_cpu after cpu_l2 cleaning")
GROUP_CPU = GROUP + ["cpu", "ncpu"]
bc = base[base.cpu.notna() & base.ncpu.notna()]
best_c = org_best(bc, GROUP_CPU)
Gc = group_stats(best_c, GROUP_CPU)
put("spread_cpu_matched", summary(Gc), "derived", n=int(len(Gc)),
    filt=FILT_MAIN + "; group key also includes host CPU (cpu_l2 normalization) and host processors per node",
    note="descriptive only. A CPU-matched group is a subset of a main group's organizations, and max/min over a "
         "subset can never exceed max/min over the full set, so this median is not comparable with spread_all. "
         "See cpu_matched_subset_null for the size-controlled comparison")
put("spread_cpu_matched_ratio_median_ci95", cluster_boot_median(Gc, "ratio", ["release", "acc1", "nacc"], rng),
    "derived", n=int(len(Gc)))
put("cpu_matched_vs_main_k2_only", {"cpu_matched_k2": summary(Gc[Gc.k == 2]), "main_k2": summary(G2)}, "derived",
    n=int((Gc.k == 2).sum() + len(G2)), note="both sets restricted to two-organization groups")
put("spread_by_cpu_homogeneity", {
    "org_best_rows_share_one_cpu": summary(G[G.n_cpu == 1]), "org_best_rows_mixed_cpu": summary(G[G.n_cpu > 1]),
    "k2_one_cpu": summary(G[(G.n_cpu == 1) & (G.k == 2)]), "k2_mixed_cpu": summary(G[(G.n_cpu > 1) & (G.k == 2)])},
    "derived", n=int(len(G)),
    note="splits the main groups by whether the org-best rows report one host CPU or several. The all-k split is "
         "confounded by k (one-CPU groups are mostly k=2); the k2 split holds k fixed. Some one-CPU pairs may be one "
         "system published under two organizations (see ties_and_possible_republication), so even the k2 split is "
         "weak evidence")

# size-controlled null: is a CPU-matched org subset less spread than a random org subset of the same size?
_vals = {}
for gk, g in best.groupby(GROUP, sort=False):
    if len(g) >= 2:
        _vals[gk] = dict(zip(g.org, g.result.astype(float)))
_null_rng = np.random.default_rng(SEED + 1)
MAX_COMBS = 3000


def subset_null(allv, m):
    n_ = len(allv)
    if math.comb(n_, m) <= MAX_COMBS:
        combs = itertools.combinations(range(n_), m)
    else:
        combs = (tuple(_null_rng.choice(n_, m, replace=False)) for _ in range(MAX_COMBS))
    return float(np.mean([allv[list(c)].max() / allv[list(c)].min() for c in combs]))


_rows = []
for _, r in Gc.iterrows():
    gk = tuple(r[c] for c in GROUP)
    vd = _vals.get(gk)
    if vd is None:
        continue
    sub = [o for o in r.orgs.split("|") if o in vd]
    if len(sub) < 2:
        continue
    allv = np.array(list(vd.values()))
    sv = np.array([vd[o] for o in sub])
    _rows.append({"gk": gk, "cpu_ratio": float(r.ratio), "sub_ratio": float(sv.max() / sv.min()),
                  "null": subset_null(allv, len(sub)), "m": len(sub), "k": len(allv)})
CN = pd.DataFrame(_rows)


def null_summary(T):
    prop = T[T.m < T.k]
    return {"subsets": int(len(T)), "main_groups": int(len({x for x in T.gk})),
            "median_matched_subset_ratio": q(T.sub_ratio, 0.5), "median_random_same_size_ratio": q(T.null, 0.5),
            "subsets_equal_to_whole_group": int((T.m == T.k).sum()),
            "proper_subsets_below_null": int((prop.sub_ratio < prop.null - 1e-12).sum()),
            "proper_subsets_above_null": int((prop.sub_ratio > prop.null + 1e-12).sum()),
            "sign_test_p_two_sided_proper": rp(sign_test_two_sided(int((prop.sub_ratio < prop.null - 1e-12).sum()),
                                                                   int((prop.sub_ratio > prop.null + 1e-12).sum())))}


_maxsub = CN.sort_values("cpu_ratio", ascending=False).drop_duplicates("gk")
put("cpu_matched_subset_null", {"one_subset_per_group_largest_cpu_ratio": null_summary(_maxsub),
                                "every_cpu_matched_subset": null_summary(CN)}, "derived", n=int(len(CN)),
    filt=FILT_MAIN + "; CPU-matched subgroups (>=2 orgs) mapped back to their main group",
    formula="matched subset ratio = max/min of the main group's org-best values over the orgs in the CPU-matched "
            "subgroup; null = mean max/min over all same-size org subsets of that main group (or "
            f"{MAX_COMBS} random subsets when there are more, seed {SEED + 1}). Below/above counts and the sign "
            "test use proper subsets only (a subset equal to the whole group equals its null by definition)",
    note="the first variant keeps one subgroup per main group (the one with the largest ratio on CPU-matched "
         "values); the second uses every CPU-matched subgroup")
put("spread_by_software_homogeneity", {"org_best_rows_same_software_tokens": summary(G[G.n_sw == 1]),
                                       "org_best_rows_different_software_tokens": summary(G[G.n_sw > 1])},
    "derived", n=int(len(G)), note="software string compared after sw_l2 (version tokens dropped)")


# ---------------------------------------------------------------- within-organization baseline
def within_org(frame):
    wg = frame.groupby(GROUP + ["org"]).agg(n=("result", "size"), mx=("result", "max"), mn=("result", "min"))
    wg = wg[wg.n >= 2]
    return {"org_groups_with_ge2_rows": int(len(wg)), "ratio_median": q(wg.mx / wg.mn, 0.5),
            "ratio_q25": q(wg.mx / wg.mn, 0.25), "ratio_q75": q(wg.mx / wg.mn, 0.75)}


put("within_org_spread", {"all_rows": within_org(base), "power_rows_removed": within_org(base[~base.power_b])},
    "derived", n=int(len(base)),
    note="same org, same group, two or more rows (different systems, power runs or submissions): max/min across "
         "that org's rows. power_rows_removed drops has_power rows first, which run under power limits; it is the "
         "cleaner baseline for spread without a change of submitter. Compare with spread_all.ratio_median "
         "(between organizations)")


# ---------------------------------------------------------------- sensitivities
def sens(frame, group=GROUP):
    b = org_best(frame, group)
    g = group_stats(b, group)
    out = summary(g)
    vv = g[g.vendor_in] if len(g) else g
    if len(vv):
        out["vendor_groups"] = int(len(vv))
        out["vendor_leads_untied_only"] = int(vv.vendor_leads_untied.sum())
        out["vendor_leads_ties_as_lead"] = int(vv.vendor_leads_any.sum())
        out["vendor_leads_fractional_credit"] = r4(vv.vendor_lead_credit.sum())
        out["vendor_expected_if_random"] = r4((1.0 / vv.k).sum())
    return out


SENS_NOTE = "vendor_* fields rest on the constructed vendor map; spread fields do not"
put("sens_include_inferred", sens(s3), "derived", filt="as main but inferred rows kept", note=SENS_NOTE,
    constructed_inputs=CI_VENDOR)
put("sens_exclude_power_rows", sens(base[~base.power_b]), "derived", filt="as main but has_power rows removed",
    note=SENS_NOTE, constructed_inputs=CI_VENDOR)
put("sens_available_only", sens(base[base.availability.isin(["available", "available cloud"])]), "derived",
    filt="as main but preview and rdi rows removed", note=SENS_NOTE, constructed_inputs=CI_VENDOR)
put("sens_drop_joint_orgs", sens(base[~base.org.isin(JOINT)]), "derived",
    filt="as main but rows of the 11 joint-partner submitter strings removed", note=SENS_NOTE,
    constructed_inputs=CI_VENDOR + CI_JOINT)
b2 = base[base.acc2.notna()]
put("sens_accelerator_level2", sens(b2, ["release", "bench", "scenario", "unit", "acc2", "nacc"]), "derived",
    filt="as main but accelerator normalized at level 2 (form factor, memory size, wattage dropped), which merges "
         "SKU variants that are not identical hardware; an upper-bound grouping", note=SENS_NOTE,
    constructed_inputs=CI_VENDOR)
# accuracy-target duplicates: a submitter often reports one run under both the 99 and 99.9 targets, so the two
# groups repeat the same values. Keep the 99.9 group only when no 99 group exists for the same family, scenario,
# unit and hardware.
fam = base.bench.str.replace(r"-99(\.9)?$", "", regex=True)
hi_acc = base.bench.str.endswith("-99.9")
gkey = pd.Series(list(zip(base.release, fam, base.scenario, base.unit, base.acc1, base.nacc)), index=base.index)
has_lo = set(gkey[base.bench.str.endswith("-99")])
drop = hi_acc & gkey.isin(has_lo)
put("sens_one_accuracy_target", sens(base[~drop]), "derived", n=int((~drop).sum()),
    filt="as main but a 99.9-target row is dropped when a 99-target row exists for the same release, family, "
         "scenario, unit, accelerator and count (removes groups that repeat the same runs)", note=SENS_NOTE,
    constructed_inputs=CI_VENDOR)
put("sens_any_node_count", sens(cdc[cdc.acc1.notna() & cdc.nacc.notna() & (cdc.result > 0) & ~cdc.inferred_b],
                                GROUP + ["nodes"]), "derived", filt="as main but any node count, with nodes in the key",
    note=SENS_NOTE, constructed_inputs=CI_VENDOR)

# ================================================================ INTERNAL FILE (names allowed; not for the paper)
G.sort_values(["release", "acc1", "nacc", "bench", "scenario"]).to_csv(OUT_INTERNAL, index=False)

manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
    "command": "/usr/local/bin/python3 analysis.py", "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": sys.version.split()[0], "pandas": pd.__version__, "numpy": np.__version__,
    "platform": platform.platform(), "inputs": {"inference": {"path": SRC, "sha256": sha256(RAW + SRC)}},
    "seed": SEED, "bootstrap_reps": N_BOOT, "code_repo": "not a git repository; script hash recorded instead",
}
json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1, default=str)
for k, v in R.items():
    print(f"{k}: {json.dumps(v['value'], default=str)[:600]}")
print("wrote", OUT)

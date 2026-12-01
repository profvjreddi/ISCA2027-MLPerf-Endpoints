#!/usr/bin/env python3
"""Lesson 3 unit (Section 3, Fig. 4): MLPerf Inference measured one server while serving moved to racks.

Part A. System scale of MLPerf Inference closed datacenter rows, v0.7 to v6.1: rows per node
count, rows binned by total accelerators, median and maximum accelerators per distinct system,
and which organizations account for the systems above eight accelerators.
Part B. Decomposition of multi-node rows into tray-based rack systems inside one 72-accelerator
coherent domain versus everything else, so the multi-node share is never read as scale alone.
Part C. MLPerf Training closed rows: share of rows above eight accelerators per round, using the
per-era field that holds the system total (accelerators_per_node before v4.0, accelerator_count
from v4.0), the largest system per round, and the nodes > 1 share from v4.0.
Part D. Supporting aside only: per-accelerator throughput retention of the 671B-class MoE
reasoning model (deepseek-r1) on multi-node rows, NIC-linked versus inside one rack domain.
Part E. Sensitivity: Parts A and B without rows flagged `inferred`.

Reads only files under data/raw (read-only). Writes results.json next to this script.
Hand-written content is limited to: the tray-based accelerator token list (GB200, GB300, VR200),
the bin edges (8, 72), the model name for Part D, and the per-era Training field switch at v4.0.
Every number is computed from a raw file.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import json
import os
import platform
import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
INPUTS = {
    "inference_public": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "training": "training/mlperf_training_all_versions.csv",
}
SRC_I = INPUTS["inference_public"]
SRC_T = INPUTS["training"]
INF_ROUNDS = ["v0.7", "v1.0", "v1.1", "v2.0", "v2.1", "v3.0", "v3.1", "v4.0", "v4.1", "v5.0",
              "v5.1", "v6.0", "v6.1"]
EARLY = INF_ROUNDS[: INF_ROUNDS.index("v4.0") + 1]
TRN_ROUNDS = ["v0.5", "v0.6", "v0.7", "v1.0", "v1.1", "v2.0", "v2.1", "v3.0", "v3.1", "v4.0",
              "v4.1", "v5.0", "v5.1", "v6.0", "v6.1"]
TRN_TOTAL_FIELD_SWITCH = "v4.0"  # accelerator_count is populated from this round on
TRAY_RE = re.compile(r"GB200|GB300|VR200", re.I)  # rack products whose "node" is a compute tray
BIN_SMALL, BIN_RACK = 8, 72
BINS = ["le8", "9to72", "gt72"]
MOE_MODEL = "deepseek-r1"
FILT_CDC = "division=='closed' and track=='datacenter' (exact; the 12 v5.0 'datacenter,edge' rows are excluded)"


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


def conv(v):
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return None if np.isnan(v) else float(v)
    if isinstance(v, float) and np.isnan(v):
        return None
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, dict):
        return {str(k): conv(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [conv(x) for x in v]
    return v


def put(key, value, kind, n=None, filt=None, source=None, note=None):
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

# ===================================================================== load inference
pub = pd.read_csv(RAW + SRC_I, low_memory=False)
for c in ["nodes", "accelerators_per_node", "total_accelerators", "result"]:
    pub[c] = pd.to_numeric(pub[c], errors="coerce")
cdc_all = pub[(pub.division == "closed") & (pub.track == "datacenter")].copy()
cdc_all["acc"] = cdc_all.accelerator.fillna("").astype(str)
cdc_all["org"] = cdc_all.organization.map(norm_org)
cdc_all["is_inferred"] = cdc_all.inferred.astype(str) == "True"
cdc_all["tray"] = cdc_all.acc.str.contains(TRAY_RE) | cdc_all.system_name.fillna("").str.contains(TRAY_RE)
date_of = cdc_all.groupby("release").release_date.first().to_dict()
put("inf_release_dates", {r: date_of[r] for r in INF_ROUNDS}, "metadata", source=SRC_I)

# consistency check: total_accelerators == nodes * accelerators_per_node wherever all three exist
ok = cdc_all.dropna(subset=["nodes", "accelerators_per_node", "total_accelerators"])
put("inf_total_eq_nodes_x_apn_share",
    float((ok.total_accelerators == ok.nodes * ok.accelerators_per_node).mean()), "count",
    n=len(ok), filt=FILT_CDC + " and nodes, accelerators_per_node, total_accelerators all present",
    source=SRC_I, note="1.0 means total_accelerators is always the system total")


def part_a_b(cdc, tag):
    """Parts A and B on a given closed datacenter frame. tag='' primary, 'noinf_' sensitivity."""
    out = {}
    rows = {r: int((cdc.release == r).sum()) for r in INF_ROUNDS}
    put(tag + "cdc_rows_by_round", rows, "count", n=sum(rows.values()), filt=FILT_CDC, source=SRC_I)

    # ---- node counts
    early = cdc[cdc.release.isin(EARLY)]
    put(tag + "early_rows_v07_v40", len(early), "count", filt=FILT_CDC + " and release v0.7..v4.0",
        source=SRC_I)
    put(tag + "early_rows_single_node", int((early.nodes == 1).sum()), "count", n=len(early),
        filt="nodes == 1", source=SRC_I)
    put(tag + "early_rows_nodes_missing", int(early.nodes.isna().sum()), "count", n=len(early),
        source=SRC_I)
    put(tag + "early_rows_multi_node", int((early.nodes > 1).sum()), "count", n=len(early),
        source=SRC_I)
    mn = {}
    for r in INF_ROUNDS:
        g = cdc[cdc.release == r]
        k = int((g.nodes > 1).sum())
        mn[r] = {"multi": k, "rows": len(g), "share": k / len(g) if len(g) else None}
    put(tag + "multinode_rows_by_round", mn, "count", filt=FILT_CDC + "; multi = nodes > 1; share = multi/rows (all rows, CPU-only included)",
        source=SRC_I)

    # ---- Part B: what a multi-node row is
    m = cdc[cdc.nodes > 1].copy()
    m["cls"] = np.where(m.tray & (m.total_accelerators <= BIN_RACK),
                        np.where(m.total_accelerators == BIN_RACK, "tray_full_rack72", "tray_partial_rack"),
                        np.where(m.tray, "tray_multi_rack", "other_multi_node"))
    dec = {}
    for r in INF_ROUNDS:
        g = m[m.release == r]
        if g.empty:
            continue
        d = {c: int((g.cls == c).sum()) for c in ["tray_full_rack72", "tray_partial_rack", "tray_multi_rack", "other_multi_node"]}
        d["multi"] = len(g)
        d["tray_partial_rack_sizes"] = {str(int(k)): int(v) for k, v in g[g.cls == "tray_partial_rack"].total_accelerators.value_counts().sort_index().items()}
        d["two_tray_8acc"] = int(((g.cls == "tray_partial_rack") & (g.total_accelerators == 8)).sum())
        d["other_multi_node_sizes"] = {str(int(k)): int(v) for k, v in g[g.cls == "other_multi_node"].total_accelerators.value_counts().sort_index().items()}
        d["tray_multi_rack_sizes"] = {str(int(k)): int(v) for k, v in g[g.cls == "tray_multi_rack"].total_accelerators.value_counts().sort_index().items()}
        dec[r] = d
    put(tag + "multinode_decomposition", dec, "count",
        filt=FILT_CDC + " and nodes > 1; tray = accelerator or system_name matches GB200|GB300|VR200; "
        "tray_full_rack72: tray and total==72; tray_partial_rack: tray and total<72; tray_multi_rack: tray and total>72; "
        "other_multi_node: not tray", source=SRC_I,
        note="for tray products the nodes field counts compute trays, so a 72-accelerator rack reports 18 nodes")
    tr = m[m.tray]
    put(tag + "tray_rows_apn_values", {str(int(k)): int(v) for k, v in tr.accelerators_per_node.value_counts().items()},
        "count", n=len(tr), filt="multi-node tray rows", source=SRC_I,
        note="accelerators per node on tray products; 4 means a node is one 4-accelerator tray")
    fr = tr[tr.total_accelerators == BIN_RACK]
    put(tag + "tray_full_rack_nodes_values", {str(int(k)): int(v) for k, v in fr.nodes.value_counts().items()},
        "count", n=len(fr), filt="multi-node tray rows with total_accelerators == 72", source=SRC_I,
        note="nodes reported by a full 72-accelerator tray rack; {value: rows}")

    # ---- Part A: bins over rows with at least one accelerator
    has = cdc[cdc.total_accelerators >= 1]
    cpu = {r: int(((cdc.release == r) & ~(cdc.total_accelerators >= 1)).sum()) for r in INF_ROUNDS}
    put(tag + "cpu_only_rows_by_round", cpu, "count", n=sum(cpu.values()),
        filt=FILT_CDC + " and (total_accelerators missing or 0)", source=SRC_I,
        note="every such row also has an empty accelerator field; these are host-CPU-only systems")
    bins = {}
    for r in INF_ROUNDS:
        g = has[has.release == r]
        ta = g.total_accelerators
        c = {"le8": int((ta <= BIN_SMALL).sum()),
             "9to72": int(((ta > BIN_SMALL) & (ta <= BIN_RACK)).sum()),
             "gt72": int((ta > BIN_RACK).sum())}
        n = len(g)
        bins[r] = {"n": n, **c, **{"share_" + k: c[k] / n for k in BINS}}
    put(tag + "row_bins_by_round", bins, "count",
        filt=FILT_CDC + " and total_accelerators >= 1; bins on total_accelerators: <=8, 9..72, >72",
        source=SRC_I, note="shares are of rows with at least one accelerator in that round")

    # ---- Part A: distinct systems
    sysdf = (has.groupby(["release", "organization", "system_name"])
             .agg(ta=("total_accelerators", "max"), org=("org", "first"), nodes=("nodes", "max"),
                  tray=("tray", "any")).reset_index())
    # hardware configurations: rows that share (organization, accelerator, nodes, total_accelerators)
    # are one machine, even when the submitter gave them different system_names per model or software
    hwdf = (has.groupby(["release", "organization", "acc", "nodes", "total_accelerators"], dropna=False)
            .agg(org=("org", "first")).reset_index())
    # sensitivity key: total_accelerators added to the system key, so same-named entries of different
    # sizes count separately
    sysdf_t = (has.groupby(["release", "organization", "system_name", "total_accelerators"])
               .agg(org=("org", "first")).reset_index().rename(columns={"total_accelerators": "ta"}))
    sy = {}
    syt = {}
    for r in INF_ROUNDS:
        g = sysdf[sysdf.release == r]
        big = g[g.ta > BIN_SMALL]
        huge = g[g.ta > BIN_RACK]
        orgs_acc = has[has.release == r].org.nunique()
        orgs_all = cdc[cdc.release == r].org.nunique()
        top = big.org.value_counts()
        hw = hwdf[hwdf.release == r]
        hw_huge = hw[hw.total_accelerators > BIN_RACK]
        sy[r] = {"systems": len(g), "median": float(g.ta.median()), "max": float(g.ta.max()),
                 "p90": float(g.ta.quantile(0.9)),
                 "systems_gt8": len(big), "orgs_gt8": int(big.org.nunique()),
                 "orgs_with_accel_systems": int(orgs_acc),
                 "orgs_all_rows": int(orgs_all),
                 "top_org_gt8_systems": int(top.iloc[0]) if len(top) else 0,
                 "system_entries_gt72": len(huge), "orgs_gt72": int(huge.org.nunique()),
                 "hw_configs_gt72": len(hw_huge), "hw_orgs_gt72": int(hw_huge.org.nunique()),
                 "max_holder_orgs": int(g[g.ta == g.ta.max()].org.nunique())}
        gt = sysdf_t[sysdf_t.release == r]
        syt[r] = {"systems": len(gt), "median": float(gt.ta.median()), "max": float(gt.ta.max()),
                  "systems_gt8": int((gt.ta > BIN_SMALL).sum()), "systems_gt72": int((gt.ta > BIN_RACK).sum())}
    # ---- Part A: the same bins over distinct systems (Fig. 4a counts systems, not results)
    def _bins(ta):
        n = len(ta)
        c = {"le8": int((ta <= BIN_SMALL).sum()),
             "9to72": int(((ta > BIN_SMALL) & (ta <= BIN_RACK)).sum()),
             "gt72": int((ta > BIN_RACK).sum())}
        return {"n": n, **c, **{"share_" + k: (c[k] / n if n else None) for k in BINS}}
    put(tag + "system_bins_by_round", {r: _bins(sysdf[sysdf.release == r].ta) for r in INF_ROUNDS}, "count",
        filt=FILT_CDC + " and total_accelerators >= 1; a system is a distinct (release, organization, system_name) "
        "sized by the max total_accelerators over its results; bins <=8, 9..72, >72",
        source=SRC_I, note="same system key as systems_by_round (Fig. 4b); one count per system, however many "
        "models and scenarios it ran")
    put(tag + "system_bins_by_round_hwkey", {r: _bins(hwdf[hwdf.release == r].total_accelerators) for r in INF_ROUNDS},
        "count", filt=FILT_CDC + " and total_accelerators >= 1; a system is a distinct (release, organization, "
        "accelerator string, nodes, total_accelerators)", source=SRC_I,
        note="sensitivity of the system key for system_bins_by_round")
    put(tag + "systems_by_round", sy, "derived",
        filt=FILT_CDC + " and total_accelerators >= 1; a system entry is a distinct (release, organization, system_name); "
        "its size is the max total_accelerators over its rows; organizations normalized. "
        "orgs_with_accel_systems = organizations with at least one row with total_accelerators >= 1 in the round; "
        "orgs_all_rows = organizations with any closed datacenter row in the round, CPU-only included. "
        "hw_configs_gt72 = distinct (organization, accelerator string, nodes, total_accelerators) above 72 accelerators",
        source=SRC_I,
        note="CPU-only systems (0 or missing accelerators) are dropped before the median. A system entry is a name, "
        "not a machine: in v6.1 two of the four entries above 72 are the same 64-node cluster under two system_names "
        "that differ only by model and software (see hw_configs_gt72). The key also merges same-named entries of "
        "different sizes (one organization's 72- and 288-accelerator rack entries in v6.0 and v6.1); "
        "see systems_by_round_total_in_key")
    put(tag + "systems_by_round_total_in_key", syt, "derived",
        filt=FILT_CDC + " and total_accelerators >= 1; system key (release, organization, system_name, total_accelerators)",
        source=SRC_I, note="sensitivity of the system key; compare with systems_by_round")
    diff = {}
    for r in INF_ROUNDS:
        for k_main, k_t in [("median", "median"), ("max", "max"), ("systems", "systems"),
                            ("systems_gt8", "systems_gt8"), ("system_entries_gt72", "systems_gt72")]:
            if sy[r][k_main] != syt[r][k_t]:
                diff.setdefault(r, {})[k_t] = [sy[r][k_main], syt[r][k_t]]
    put(tag + "system_key_sensitivity_changes", diff, "derived",
        filt="rounds and fields where adding total_accelerators to the system key changes the value; [primary, total_in_key]",
        source=SRC_I)
    gt72_rows = has[has.total_accelerators > BIN_RACK]
    det = {}
    for r in INF_ROUNDS:
        g = gt72_rows[gt72_rows.release == r]
        if g.empty:
            continue
        det[r] = [{"org": o, "system_name": s, "nodes": int(nd), "total": int(t), "rows": int(len(x))}
                  for (o, s, nd, t), x in g.groupby(["org", "system_name", "nodes", "total_accelerators"])]
    put(tag + "gt72_system_entries_detail", det, "count", filt=FILT_CDC + " and total_accelerators > 72",
        source=SRC_I, note="audit only; raw names must not reach the paper")
    rows_gt8 = has[has.total_accelerators > BIN_SMALL]
    conc = {}
    for r in INF_ROUNDS:
        g = rows_gt8[rows_gt8.release == r]
        if g.empty:
            continue
        vc = g.org.value_counts()
        conc[r] = {"rows_gt8": len(g), "orgs": int(len(vc)), "top1_rows": int(vc.iloc[0]),
                   "top3_rows": int(vc.iloc[:3].sum()), "top3_share": float(vc.iloc[:3].sum() / len(g))}
    put(tag + "rows_gt8_org_concentration", conc, "count",
        filt=FILT_CDC + " and total_accelerators > 8; organizations normalized", source=SRC_I)
    return sysdf


sysdf = part_a_b(cdc_all, "")
# headline: median stays 8 from v5.0 on; first round the max exceeds one rack
sy = R["systems_by_round"]["value"]
put("median_system_values", [sy[r]["median"] for r in INF_ROUNDS], "derived",
    filt="see systems_by_round", source=SRC_I, note="order v0.7..v6.1")
put("max_system_values", [sy[r]["max"] for r in INF_ROUNDS], "derived",
    filt="see systems_by_round", source=SRC_I, note="order v0.7..v6.1")
bn = R["row_bins_by_round"]["value"]
put("fig4_n_ranges", {
    "inference_rows_with_accel_per_round": [min(bn[r]["n"] for r in INF_ROUNDS), max(bn[r]["n"] for r in INF_ROUNDS)],
    "inference_system_entries_per_round": [min(sy[r]["systems"] for r in INF_ROUNDS), max(sy[r]["systems"] for r in INF_ROUNDS)],
}, "count", filt="panel (a) bars: row_bins_by_round n (rows with total_accelerators >= 1, CPU-only rows excluded); "
    "panel (b): systems_by_round systems (distinct release, organization, system_name); [min, max] over v0.7..v6.1",
    source=SRC_I, note="for the Fig. 4 caption; bins count total accelerators, not nodes")
put("max_system_early_v07_v40",max(sy[r]["max"] for r in EARLY), "derived",
    filt="largest distinct system, v0.7..v4.0", source=SRC_I)
put("median_system_range_v07_v61", [min(sy[r]["median"] for r in INF_ROUNDS), max(sy[r]["median"] for r in INF_ROUNDS)],
    "derived", source=SRC_I)
mn = R["multinode_rows_by_round"]["value"]
put("first_multinode_round", next(r for r in INF_ROUNDS if mn[r]["multi"] > 0), "count", source=SRC_I)
# what the early >8 tail was: single servers with many accelerator cards
e8 = cdc_all[cdc_all.release.isin(EARLY) & (cdc_all.total_accelerators > BIN_SMALL)]
put("early_gt8_rows", len(e8), "count", filt=FILT_CDC + " and release v0.7..v4.0 and total_accelerators > 8",
    source=SRC_I)
put("early_gt8_rows_single_node", int((e8.nodes == 1).sum()), "count", n=len(e8), source=SRC_I)
put("early_gt8_max_total_by_round", {r: float(e8[e8.release == r].total_accelerators.max()) for r in EARLY},
    "count", filt=FILT_CDC + " and total_accelerators > 8; largest single-node row per round, v0.7..v4.0", source=SRC_I)
put("early_gt8_rows_by_round", {r: int((e8.release == r).sum()) for r in EARLY}, "count",
    filt=FILT_CDC + " and total_accelerators > 8", source=SRC_I)
early_acc = cdc_all[cdc_all.release.isin(EARLY) & (cdc_all.total_accelerators >= 1)]
put("early_rows_with_accel_v07_v40", len(early_acc), "count",
    filt=FILT_CDC + " and release v0.7..v4.0 and total_accelerators >= 1 (the Fig. 4a bar rows in those rounds)",
    source=SRC_I)
put("early_rows_with_accel_single_node", int((early_acc.nodes == 1).sum()), "count", n=len(early_acc), source=SRC_I)
es = sysdf[sysdf.release.isin(EARLY)]
put("early_systems_v07_v40", len(es), "count",
    filt=FILT_CDC + " and release v0.7..v4.0 and total_accelerators >= 1; distinct (release, organization, system_name)",
    source=SRC_I)
put("early_systems_single_node", int((es.nodes == 1).sum()), "count", n=len(es), source=SRC_I,
    note="a system counts as single-node when the largest nodes value over its results is 1")
lr = INF_ROUNDS[-1]
ms = sysdf[(sysdf.release == lr) & (sysdf.nodes > 1)]
in_rack = ms.tray & (ms.ta <= BIN_RACK)
put("multinode_systems_last_round", {"round": lr, "systems": len(ms), "tray_within_one_rack": int(in_rack.sum()),
                                     "other": int((~in_rack).sum())}, "count",
    filt=FILT_CDC + " and total_accelerators >= 1; systems (release, organization, system_name) whose max nodes > 1; "
    "tray_within_one_rack = tray product (GB200|GB300|VR200) with at most 72 accelerators", source=SRC_I,
    note="system-level counterpart of multinode_decomposition")
put("early_gt8_max_accelerators_per_node", float(e8.accelerators_per_node.max()), "count", n=len(e8), source=SRC_I)
put("early_gt8_accelerator_strings", {k: int(v) for k, v in e8.accelerator.value_counts().items()}, "count",
    n=len(e8), source=SRC_I, note="raw strings for audit only; vendor names must not reach the paper")
mx = cdc_all[cdc_all.release == INF_ROUNDS[-1]]
mx = mx[mx.total_accelerators == mx.total_accelerators.max()]
put("max_system_last_round_nodes", sorted({int(x) for x in mx.nodes}), "count", n=len(mx), source=SRC_I)
put("max_system_last_round_is_tray", bool(mx.tray.any()), "count", n=len(mx), source=SRC_I,
    note="False means the largest v6.1 system is a NIC-linked cluster of 8-accelerator servers")
put("max_system_last_round_apn", sorted({int(x) for x in mx.accelerators_per_node}), "count", n=len(mx), source=SRC_I)

# ===================================================================== Part E: sensitivity
noinf = cdc_all[~cdc_all.is_inferred]
put("inferred_rows_by_round", {r: int(((cdc_all.release == r) & cdc_all.is_inferred).sum()) for r in INF_ROUNDS},
    "count", n=int(cdc_all.is_inferred.sum()), filt=FILT_CDC + " and inferred == True", source=SRC_I,
    note="rows the submitter derived from another scenario; included in the primary series")
part_a_b(noinf, "noinf_")
ba, bb = R["row_bins_by_round"]["value"], R["noinf_row_bins_by_round"]["value"]
moves = [(abs(100 * (ba[r]["share_" + k] - bb[r]["share_" + k])), r, k) for r in INF_ROUNDS for k in BINS]
mv = max(moves)
put("noinf_max_bar_share_move_pts", {"pts": mv[0], "round": mv[1], "bin": mv[2]}, "derived",
    filt="max over rounds and bins of |share(primary) - share(no inferred rows)| in Fig. 4a, percentage points",
    source=SRC_I)
sa, sn = R["systems_by_round"]["value"], R["noinf_systems_by_round"]["value"]
put("noinf_median_max_changed_rounds",
    [r for r in INF_ROUNDS if (sa[r]["median"], sa[r]["max"]) != (sn[r]["median"], sn[r]["max"])], "derived",
    filt="rounds where median or max system size differs without inferred rows", source=SRC_I)

# ===================================================================== Part C: Training
trn = pd.read_csv(RAW + SRC_T, low_memory=False)
trn = trn[(trn.source == "mlcommons_tableau_master_2026_11") & (trn.division.str.lower() == "closed")].copy()
for c in ["nodes", "accelerators_per_node", "accelerator_count"]:
    trn[c] = pd.to_numeric(trn[c], errors="coerce")
FILT_T = "source=='mlcommons_tableau_master_2026_11' and division=='closed'"
put("trn_closed_rows", len(trn), "count", filt=FILT_T, source=SRC_T)
early_mask = trn["round"].map(TRN_ROUNDS.index) < TRN_ROUNDS.index(TRN_TOTAL_FIELD_SWITCH)
trn["sys_total"] = np.where(early_mask, trn.accelerators_per_node, trn.accelerator_count)
trn["field"] = np.where(early_mask, "accelerators_per_node", "accelerator_count")
tdates = trn.groupby("round").release_date.first().to_dict()
tr = {}
for r in TRN_ROUNDS:
    g = trn[trn["round"] == r]
    v = g.sys_total.dropna()
    tr[r] = {"date": tdates.get(r), "rows": len(g), "rows_with_total": len(v),
             "field": g.field.iloc[0] if len(g) else None,
             "gt8": int((v > BIN_SMALL).sum()),
             "share_gt8": float((v > BIN_SMALL).mean()) if len(v) else None,
             "max": float(v.max()) if len(v) else None,
             "median": float(v.median()) if len(v) else None}
# drop CPU-only systems (system total 0), matching the Inference series and the Fig. 4 caption
trs = trn.dropna(subset=["sys_total"])
trs = trs[trs.sys_total > 0].groupby(["round", "submitter", "system"]).sys_total.max().reset_index()
trsys = {}
for r in TRN_ROUNDS:
    v = trs[trs["round"] == r].sys_total
    trsys[r] = {"date": tdates.get(r), "systems": len(v), "gt8": int((v > BIN_SMALL).sum()),
                "share_gt8": float((v > BIN_SMALL).mean()) if len(v) else None}
put("trn_systems_by_round", trsys, "count",
    filt=FILT_T + "; a system is a distinct (round, submitter, system) with a positive system total (CPU-only excluded), sized by "
    "its max system total; share_gt8 = systems above 8 accelerators / systems", source=SRC_T,
    note="Fig. 4a Training line; v0.5 has no accelerator field")
put("trn_by_round", tr, "count", filt=FILT_T + "; system total = accelerators_per_node before v4.0, accelerator_count from v4.0; "
    "share_gt8 = rows with total > 8 / rows with the field present",
    source=SRC_T, note="v0.5 has no accelerator fields at all, so it has no value")
# evidence that pre-v4.0 accelerators_per_node is a system total
late = trn[~early_mask & trn.accelerator_count.notna()]
put("trn_v40plus_acc_eq_nodes_x_apn_share", float((late.accelerators_per_node * late.nodes == late.accelerator_count).mean()),
    "count", n=len(late), filt=FILT_T + " and round >= v4.0", source=SRC_T,
    note="1.0 confirms accelerator_count is the system total from v4.0")
put("trn_pre_v40_nodes_present", int(trn[early_mask].nodes.notna().sum()), "count", n=int(early_mask.sum()),
    source=SRC_T, note="the nodes field is empty before v4.0")
pre = trn[early_mask].copy()
pre["n_tok"] = pd.to_numeric(pre.system.fillna("").str.extract(r"_n(\d+)(?:_|$)")[0], errors="coerce")
pk = pre.dropna(subset=["n_tok", "accelerators_per_node"])
put("trn_pre_v40_named_node_rows_apn_gt_node_token", int((pk.accelerators_per_node > pk.n_tok).sum()), "count",
    n=len(pk), filt="pre-v4.0 rows whose system name carries an _n<k> node-count token",
    source=SRC_T, note="accelerators_per_node exceeds the node count in the system name, so it holds the system total")
put("trn_pre_v40_named_node_rows_apn_eq_8x_token", int((pk.accelerators_per_node == 8 * pk.n_tok).sum()), "count",
    n=len(pk), source=SRC_T)
nd = {}
for r in TRN_ROUNDS[TRN_ROUNDS.index("v4.0"):]:
    g = trn[trn["round"] == r]
    nd[r] = {"rows": len(g), "multi": int((g.nodes > 1).sum()), "share": float((g.nodes > 1).mean())}
put("trn_nodes_gt1_by_round_v40plus", nd, "count", n=sum(v["rows"] for v in nd.values()),
    filt=FILT_T + " and round >= v4.0; multi = nodes > 1", source=SRC_T)
tw = [tr[r]["rows_with_total"] for r in TRN_ROUNDS if tr[r]["share_gt8"] is not None]
put("fig4_trn_n_range", [min(tw), max(tw)], "count",
    filt="trn_by_round rows_with_total over plotted rounds (v0.6..v6.1; v0.5 has no accelerator field)",
    source=SRC_T, note="for the Fig. 4 caption: Training line uses rows where the system-total field is present")
pre_rounds = TRN_ROUNDS[: TRN_ROUNDS.index(TRN_TOTAL_FIELD_SWITCH)]
put("trn_max_pre_v40", max(tr[r]["max"] for r in pre_rounds if tr[r]["max"] is not None), "count",
    filt="largest system total over v0.6..v3.1", source=SRC_T)

# ===================================================================== Part D: retention aside
d = cdc_all[cdc_all.total_accelerators.notna() & cdc_all.result.notna() & cdc_all.scenario.isin(["offline", "server"])].copy()
d = d[~d.acc.str.contains(r"\+| and |\(x", regex=True)]  # drop mixed-accelerator systems
d["pa"] = d.result / d.total_accelerators
d["m"] = d.canonical_model.astype(str).str.replace(r"-99(\.0|\.9)?$", "", regex=True)
d["topo"] = np.where(d.nodes <= 1, "single", np.where(d.tray & (d.total_accelerators <= BIN_RACK), "rack", "nic"))
rows = []
for (rel, mdl, sc, chip), g in d.groupby(["release", "m", "scenario", "accelerator"]):
    multi = g[(g.nodes > 1) & (g.total_accelerators > BIN_SMALL)]
    base = g[g.total_accelerators <= BIN_SMALL]
    if multi.empty or base.empty:
        continue
    b = base.loc[base.pa.idxmax()]
    for _, r in multi.iterrows():
        sb = base[base.organization == r.organization]
        rows.append(dict(release=rel, m=mdl, scenario=sc, chip=chip, org=r.organization, system=r.system_name,
                         topo=r.topo, n=int(r.total_accelerators), pa=r.pa, ret=r.pa / b.pa,
                         base_same_org=b.organization == r.organization,
                         ret_same_org=(r.pa / sb.pa.max()) if len(sb) else np.nan))
ret = pd.DataFrame(rows).drop_duplicates(["release", "m", "scenario", "chip", "org", "n", "pa"])
ds = ret[ret.m == MOE_MODEL]
rs = {}
for (tp, sc), g in ds.groupby(["topo", "scenario"]):
    so = g.ret_same_org.dropna()
    rs[f"{tp}_{sc}"] = {"cells": len(g),
                        "systems_org_name": int(g[["org", "system"]].drop_duplicates().shape[0]),
                        "systems_release_org_name": int(g[["release", "org", "system"]].drop_duplicates().shape[0]),
                        "median": float(g.ret.median()), "min": float(g.ret.min()), "max": float(g.ret.max()),
                        "sizes": sorted({int(x) for x in g.n}),
                        "size_cells": {str(k): int(v) for k, v in g.n.value_counts().sort_index().items()},
                        "size_systems_org_name": {str(int(k)): int(gg[["org", "system"]].drop_duplicates().shape[0])
                                                  for k, gg in g.groupby("n")},
                        "size_systems_release_org_name": {str(int(k)): int(gg[["release", "org", "system"]].drop_duplicates().shape[0])
                                                          for k, gg in g.groupby("n")},
                        "size_releases": {str(int(k)): sorted(gg.release.unique().tolist()) for k, gg in g.groupby("n")},
                        "baseline_other_org_cells": int((~g.base_same_org).sum()),
                        "same_org_cells": len(so), "same_org_median": float(so.median()) if len(so) else None}
put("moe_retention", rs, "derived",
    filt=FILT_CDC + f"; model {MOE_MODEL} (accuracy suffix stripped); scenarios offline, server; single-accelerator-type systems; "
    "retention = per-accelerator throughput of a multi-node row with >8 accelerators / best per-accelerator throughput "
    "among rows with <=8 accelerators in the same release, model, scenario and accelerator string; "
    "rack = tray product with <=72 accelerators (one coherent domain); nic = every other multi-node row. "
    "systems_org_name counts distinct (organization, system_name) across releases, so a same-named system in two "
    "rounds counts once; systems_release_org_name uses the unit-wide key (release, organization, system_name); "
    "size_cells / size_systems_org_name / size_systems_release_org_name / size_releases break each class down by system total accelerators",
    source=SRC_I,
    note="supporting aside only; the baseline usually comes from another submitter, and the 8-accelerator baseline on tray products is itself two trays")

# ===================================================================== write
json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1)
print("wrote", OUT, len(R), "keys")

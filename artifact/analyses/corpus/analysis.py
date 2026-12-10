#!/usr/bin/env python3
"""Corpus unit (Section 2, Fig. 1, Table 1): recompute every corpus number from data/raw.

Reads only files under data/raw (read-only). Writes results.json next to this script.
No outcome number is typed by hand: every value below is computed from a raw file.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
from datetime import date, datetime, timezone

import pandas as pd

sys.path.insert(0, os.path.join(_PAPER_ROOT, "artifact", "common"))
from inference_rows import load_inference  # noqa: E402

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")

INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_v05_tableau": "inference/inference_v0.5_tableau.csv",
    "training": "training/mlperf_training_all_versions.csv",
    "hpc": "hpc/mlperf_hpc_all_versions.csv",
    "storage": "storage/mlperf_storage_all_versions.csv",
    "mobile": "mobile/mlperf_mobile_public.csv",
    "tiny": "tiny/mlperf_tiny_public.csv",
    "tiny_v12_github": "tiny/tiny_v1.2_summary.csv",
    "master_tableau": "tableau_extracts/mlcommons_master_all_suites_v2026_11.csv.gz",
    "automotive": "automotive_and_algoperf/mlperf_automotive_v0.5.csv",
    "algoperf": "automotive_and_algoperf/mlperf_algoperf_v0.5.csv",
    "endpoints": "endpoints/mlperf_endpoints_all_versions.csv",
    "endpoints_v10_points": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "client": "client/mlperf_client_releases_v0.5_v2.0.json",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- normalizers
def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix (same rule as historian)."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


INF_FAMILY = [  # canonical_model regex -> family; aliases observed in the raw file
    (r"^(resnet-50-v1\.5|resnet50|resnet|closed-model:-resnet-50-v1\.5)$", "resnet50"),
    (r"^(mobilenet-v1|closed-model:-mobilenet-v1)$", "mobilenet-v1"),
    (r"^(ssd-w/-mobilenet-v1|ssd-small|closed-model:-ssd-w/-mobilenet-v1)$", "ssd-mobilenet"),
    (r"^(ssd-w/-resnet-34|ssd-large|closed-model:-ssd-w/-resnet-34)$", "ssd-resnet34"),
    (r"^(nmt|closed-model:-nmt)$", "gnmt"),
    (r"^bert", "bert"),
    (r"^3d-u", "3d-unet"),
    (r"^dlrm-99", "dlrm-v1"),
    (r"^dlrm-v2", "dlrm-v2"),
    (r"^dlrm-v3", "dlrm-v3"),
    (r"^rnn-t$", "rnnt"),
    (r"^retinanet$", "retinanet"),
    (r"^gptj", "gptj-6b"),
    (r"^llama2-70b", "llama2-70b"),
    (r"^stable-diffusion-xl$", "sdxl"),
    (r"^mixtral", "mixtral-8x7b"),
    (r"^llama3\.1-405b$", "llama3.1-405b"),
    (r"^llama3\.1-8b", "llama3.1-8b"),
    (r"^rgat$", "rgat"),
    (r"^pointpainting$", "pointpainting"),
    (r"^deepseek-r1$", "deepseek-r1"),
    (r"^whisper$", "whisper"),
    (r"^gpt-oss-120b$", "gpt-oss-120b"),
    (r"^(vlm|qwen3-vl-235b-a22b)$", "vlm"),
    (r"^(text-to-video|wan-2\.2-t2v-a14b)$", "text-to-video"),
    (r"^yolo", "yolo"),
    (r"^agentic-edge$", "edge-function-calling"),
    (r"^end-to-end", "retrieval-pipeline"),
]


def inf_family(m):
    if pd.isna(m):
        return None
    for pat, fam in INF_FAMILY:
        if re.search(pat, str(m)):
            return fam
    return None


# Training: hpca2025 export spellings -> tableau canonical. "ssd" is tested BEFORE "resnet"
# because the SSD benchmark string contains "resnet" (memo fix; historian bug).
HPCA_TRN = [(r"ssd", "ssd_resnet34"), (r"mask", "maskrcnn"), (r"mini", "minigo"), (r"resnet", "resnet50"),
            (r"nmt", "gnmt"), (r"transformer", "transformer"), (r"ncf", "ncf")]
TRN_FAMILY = {"bert_1": "bert", "bert_large": "bert", "stable_diffusion_v2": "stable_diffusion"}


def ep_family(m):
    s = str(m).lower().replace("_", "-")
    s = re.sub(r"-torch-fp4$", "", s)
    s = re.sub(r"-instruct$", "", s)
    s = s.replace("llama-3-1-8b", "llama3.1-8b").replace("v4-1", "v4.1").replace("qwen3-6", "qwen3.6")
    return s


def iso(d):
    return None if d is None or pd.isna(d) else pd.Timestamp(d).date().isoformat()


R = {}  # results


def put(key, value, kind, n=None, filt=None, source=None, note=None, field_kinds=None, formula=None):
    """kind labels the record: count (rows or distinct names counted in raw), derived (computed from counts,
    e.g. a ratio), declared (a value a raw file states: a date, a round label, a scenario name), constructed
    (placement or mapping made by this script), statement (text quoted from a raw file). field_kinds labels
    fields of a mixed record whose kind differs from or refines the record kind; "*.x" means field x of every
    entry. formula states how a derived field is computed."""
    rec = {"value": value, "kind": kind}
    if field_kinds:
        rec["field_kinds"] = field_kinds
    if formula:
        rec["formula"] = formula
    if n is not None:
        rec["N"] = n
    if filt:
        rec["filter"] = filt
    if source:
        rec["source"] = source
    if note:
        rec["note"] = note
    R[key] = rec


# ================================================================ INFERENCE
# v0.5 comes from the MLCommons Tableau export, not the normalized public file: see
# artifact/common/inference_rows.py (shared with suites_state, which cross-checks these counts).
d, V05_REPLACEMENT = load_inference(RAW)

d["release_date"] = pd.to_datetime(d["release_date"])
d["org"] = d["organization"].map(norm_org)
d["family"] = d["canonical_model"].map(inf_family)
d["pw"] = d["has_power"].astype(str).str.lower().isin(["true", "1"])
INF_ROUNDS = list(d.groupby("release")["release_date"].first().sort_values().index)
INF_DATES = {r: iso(d.loc[d.release == r, "release_date"].iloc[0]) for r in INF_ROUNDS}
src_inf = INPUTS["inference"]

closed = d[d.division == "closed"]
cdc = closed[closed.track == "datacenter"]
ced = closed[closed.track.str.contains("edge")]  # includes the rows tagged "datacenter,edge"
dual = closed[closed.track == "datacenter,edge"]

put("inf_rounds", len(INF_ROUNDS), "count", source=src_inf)
put("inf_round_list", INF_ROUNDS, "declared", source=src_inf)
put("inf_round_dates", INF_DATES, "declared", source=src_inf, note="release_date column")
put("inf_rows_all", int(len(d)), "count", source=src_inf)
put("inf_rows_closed", int(len(closed)), "count", filt="division==closed", source=src_inf)
put("inf_rows_closed_dc", int(len(cdc)), "count", filt="division==closed & track=='datacenter'", source=src_inf)
put("inf_rows_closed_edge", int(len(ced)), "count", filt="division==closed & track contains 'edge'", source=src_inf)
put("inf_rows_closed_dual_track", {"rows": int(len(dual)), "rounds": sorted(dual.release.unique().tolist())},
    "count", filt="division==closed & track=='datacenter,edge'", source=src_inf,
    note="assigned to the edge lane so that datacenter + edge partition the closed rows")
put("inf_rows_by_division", {k: int(v) for k, v in d.division.value_counts().items()}, "count", source=src_inf)
put("inf_rows_inferred", int(d.inferred.astype(str).str.lower().isin(["true", "1"]).sum()), "count",
    source=src_inf, note="rows the submitter derived from another scenario (rules allow edge inference)")

per_round = lambda g: {r: int(g.get(r, 0)) for r in INF_ROUNDS}
put("inf_closed_submitters_by_round", per_round(closed.groupby("release").org.nunique()), "count",
    filt="division==closed, all tracks, normalized org", source=src_inf)
put("inf_closed_dc_submitters_by_round", per_round(cdc.groupby("release").org.nunique()), "count",
    filt="division==closed & track=='datacenter', normalized org", source=src_inf)
put("inf_closed_edge_submitters_by_round", per_round(ced.groupby("release").org.nunique()), "count",
    filt="division==closed & track contains 'edge', normalized org", source=src_inf)
put("inf_closed_dc_rows_by_round", per_round(cdc.groupby("release").size()), "count", source=src_inf)
put("inf_closed_edge_rows_by_round", per_round(ced.groupby("release").size()), "count", source=src_inf)
put("inf_closed_dc_families_by_round", per_round(cdc.groupby("release").family.nunique()), "count",
    source=src_inf, note="family = INF_FAMILY regex map on canonical_model")

# sensitivity: drop rows marked inferred
ni = d[~d.inferred.astype(str).str.lower().isin(["true", "1"])]
nic = ni[ni.division == "closed"]
put("sens_inf_closed_dc_submitters_by_round_no_inferred",
    per_round(nic[nic.track == "datacenter"].groupby("release").org.nunique()), "count", source=src_inf)
put("sens_inf_closed_edge_submitters_by_round_no_inferred",
    per_round(nic[nic.track.str.contains("edge")].groupby("release").org.nunique()), "count", source=src_inf)

# distinct organizations
nround = closed.groupby("org").release.nunique()
put("inf_closed_orgs_distinct", int(nround.size), "count", source=src_inf, filt="normalized org, closed, all tracks",
    note="distinct submitter names; joint-partner strings count as their own names (see sens_inf_joint_*)")
put("inf_closed_orgs_one_round", {"n": int((nround == 1).sum()), "share": round(float((nround == 1).mean()), 3)},
    "derived", source=src_inf, field_kinds={"n": "count", "share": "derived"},
    formula="share = n / inf_closed_orgs_distinct, rounded to 3 places")
put("inf_closed_dc_orgs_distinct", {"normalized": int(cdc.org.nunique()), "raw_string": int(cdc.organization.nunique())},
    "count", source=src_inf)
put("inf_closed_edge_orgs_distinct", int(ced.org.nunique()), "count", source=src_inf)

# Joint-partner submitter strings. The raw file records some submissions under a string that joins two
# partner organizations (e.g. "Dell_AMD"). The default count treats each such string as its own
# organization. This list is the authors' classification of raw strings (it excludes single-company names
# that merely contain an underscore, e.g. "Quanta_Cloud_Technology"); no raw column marks joint submissions.
JOINT = {"Broadcom_Supermicro": ["Broadcom", "Supermicro"], "Dell_AMD": ["Dell", "AMD"],
         "Dell_Broadcom": ["Dell", "Broadcom"], "Dell_MangoBoost": ["Dell", "MangoBoost"],
         "Intel_VMware": ["Intel", "VMware"], "Lambda_SIT": ["Lambda", "SIT"], "RedHat_Intel": ["RedHat", "Intel"],
         "RedHat_Supermicro": ["RedHat", "Supermicro"], "Supermicro_MangoBoost": ["Supermicro", "MangoBoost"],
         "Supermicro_RedHat": ["Supermicro", "RedHat"], "Xilinx/Mipsology": ["Xilinx", "Mipsology"]}
joint_present = sorted(set(closed.organization.dropna()) & set(JOINT))
put("inf_closed_joint_submitter_strings", {"n": len(joint_present), "strings": joint_present}, "count",
    source=src_inf, filt="division==closed, raw organization string in the authors' joint-partner list",
    note="counted as distinct organizations in the default series; see sens_inf_joint_*")


def joint_series(frame, mode):
    rows = []
    for rel, o in zip(frame.release, frame.organization):
        if o in JOINT:
            if mode == "split":
                rows += [(rel, norm_org(x)) for x in JOINT[o]]
        else:
            rows.append((rel, norm_org(o)))
    return pd.DataFrame(rows, columns=["release", "org"]).dropna()


for mode in ("drop", "split"):
    jc = joint_series(closed, mode)
    jn = jc.groupby("org").release.nunique()
    put(f"sens_inf_joint_{mode}_closed_orgs",
        {"distinct": int(jn.size), "one_round": int((jn == 1).sum()), "one_round_share": round(float((jn == 1).mean()), 3)},
        "derived", source=src_inf, field_kinds={"distinct": "count", "one_round": "count", "one_round_share": "derived"},
        formula="one_round_share = one_round / distinct, rounded to 3 places",
        filt=f"division==closed, all tracks; joint-partner strings {'removed' if mode == 'drop' else 'credited to each partner'}")
    jd = joint_series(cdc, mode)
    put(f"sens_inf_joint_{mode}_closed_dc_submitters_by_round", per_round(jd.groupby("release").org.nunique()), "count",
        source=src_inf, filt=f"division==closed & track=='datacenter'; joint strings {mode}")

# families
put("inf_families_all", int(d.family.nunique()), "count", source=src_inf,
    note=f"{int(d.family.isna().sum())} rows have canonical_model outside the family map")
put("inf_families_closed_dc", int(cdc.family.nunique()), "count", source=src_inf)
put("inf_families_closed_edge", int(ced.family.nunique()), "count", source=src_inf)
# The two v6.1 end-to-end retrieval benchmarks (end-to-end-question-answering, end-to-end-vector-database)
# map to one family ("retrieval-pipeline"). Counts without that merge:
unm = d.family.where(~d.canonical_model.astype(str).str.startswith("end-to-end"), d.canonical_model)
put("sens_inf_families_rag_unmerged",
    {"all": int(unm.nunique()), "closed_dc": int(unm[cdc.index].nunique()),
     "closed_dc_last_round": {"round": INF_ROUNDS[-1], "merged": int(cdc[cdc.release == INF_ROUNDS[-1]].family.nunique()),
                              "unmerged": int(unm[cdc[cdc.release == INF_ROUNDS[-1]].index].nunique())},
     "end_to_end_models": sorted(d.canonical_model[d.canonical_model.astype(str).str.startswith("end-to-end")].unique().tolist())},
    "count", source=src_inf, note="default counts merge the end-to-end retrieval benchmarks into one family")

# automation concentration (name-based; no row is labeled automated)
AUTO = ["krai", "ctuning", "gateoverflow", "dividiti"]
auto = d[(d.division == "open") & d.org.isin(AUTO)]
put("inf_open_bulk4_rows", {"rows": int(len(auto)), "of": int(len(d)), "share": round(len(auto) / len(d), 3)},
    "derived", field_kinds={"rows": "count", "of": "count", "share": "derived"},
    formula="share = rows / of, rounded to 3 places", filt="division==open & normalized org in a four-name list (see METHOD)", source=src_inf,
    note="name-based choice; the raw data labels no row as automated")
top = d[d.division == "open"].groupby(["release", "org"]).size()
topr = {}
for r in INF_ROUNDS:
    if r in top.index.get_level_values(0):
        s = top.loc[r]
        topr[r] = {"rows": int(s.max()), "of": int((d.release == r).sum()), "share": round(float(s.max() / (d.release == r).sum()), 3)}
put("inf_open_top_org_share_by_round", topr, "derived", source=src_inf,
    field_kinds={"*.rows": "count", "*.of": "count", "*.share": "derived"},
    formula="share = rows / of per round, rounded to 3 places",
    note="largest single open-division organization's rows / all rows in the round (org not named in paper)")

# v0.5 completeness
put("inf_v05_public_rows", {"rows": V05_REPLACEMENT["public_rows"], "tracks": V05_REPLACEMENT["public_tracks"],
                            "scenarios": V05_REPLACEMENT["public_scenarios"]}, "count", source=src_inf,
    note="the normalized public file's v0.5 rows, replaced in every count by the Tableau rows (inf_v05_replacement)")
put("inf_v05_tableau_rows", V05_REPLACEMENT["tableau_rows"], "count", source=INPUTS["inference_v05_tableau"])
put("inf_v05_replacement", V05_REPLACEMENT, "count", source=INPUTS["inference_v05_tableau"],
    field_kinds={"public_scenarios": "declared"},
    note="v0.5 rows used in every Inference count: the Tableau export minus rows whose model label is an "
         "accuracy metric (Top-1, mAP, BLEU)")

# scenarios and divisions by round (feature ticks)
put("inf_scenarios_by_round", {r: sorted(d[d.release == r].scenario.dropna().unique().tolist()) for r in INF_ROUNDS},
    "declared", source=src_inf)
net = sorted(d[d.division == "network"].release.unique().tolist(), key=INF_ROUNDS.index)
put("feat_network_division_rounds", net, "declared", source=src_inf, filt="division=='network'")
# Network division precedent (Section 4): what it drew, counted from the raw rows
nd = d[d.division == "network"]
nd_cdc_same_rounds = d[(d.division == "closed") & (d.track == "datacenter") & d.release.isin(net)]
put("network_division_summary", {
    "rows": int(len(nd)),
    "rows_by_round": {r: int((nd.release == r).sum()) for r in net},
    "organizations": int(nd.organization.nunique()),
    "organizations_normalized": int(nd.org.nunique()),
    "systems_distinct_org_name": int(nd[["organization", "system_name"]].drop_duplicates().shape[0]),
    "models": sorted(nd.canonical_model.astype(str).unique().tolist()),
    "model_families": sorted({re.sub(r"-99(\.0|\.9)?$", "", str(m)) for m in nd.canonical_model}),
    "scenarios": sorted(nd.scenario.dropna().unique().tolist()),
    "tracks": sorted(nd.track.dropna().unique().tolist()),
    "nodes_values": sorted(int(x) for x in nd.nodes.dropna().unique()),
    "rows_with_power": int(nd.has_power.fillna(False).astype(bool).sum()),
    "closed_dc_rows_same_rounds": int(len(nd_cdc_same_rounds)),
    "share_of_closed_dc_same_rounds": round(float(len(nd) / len(nd_cdc_same_rounds)), 4),
}, "count", source=src_inf, filt="division=='network' (all rows); closed_dc_rows_same_rounds = division=='closed' and "
    "track=='datacenter' in the same rounds",
    field_kinds={"share_of_closed_dc_same_rounds": "derived", "models": "declared", "model_families": "declared",
                 "scenarios": "declared", "tracks": "declared", "nodes_values": "declared"},
    formula="share = rows / closed_dc_rows_same_rounds",
    note="model_families strips the -99/-99.9 accuracy suffix")
inter = sorted(d[d.scenario == "interactive"].release.unique().tolist(), key=INF_ROUNDS.index)
put("feat_interactive_scenario_first", {"round": inter[0], "date": INF_DATES[inter[0]], "rounds": inter}, "declared",
    source=src_inf, filt="scenario=='interactive'")
inter_name = sorted(d[d.canonical_model.astype(str).str.contains("interactive")].release.unique().tolist(),
                    key=INF_ROUNDS.index)
put("feat_interactive_in_model_name_rounds", inter_name, "declared", source=src_inf)

pw_dc = cdc[cdc.pw]
pw_rounds = sorted(pw_dc.release.unique().tolist(), key=INF_ROUNDS.index)
put("feat_inf_power_closed_dc", {"first": pw_rounds[0], "first_date": INF_DATES[pw_rounds[0]],
                                 "last": pw_rounds[-1], "last_date": INF_DATES[pw_rounds[-1]],
                                 "rows_total": int(len(pw_dc)), "of": int(len(cdc)),
                                 "rounds_with_power": len(pw_rounds), "rounds": pw_rounds},
    "count", source=src_inf, filt="closed datacenter & has_power",
    field_kinds={"first": "declared", "first_date": "declared", "last": "declared", "last_date": "declared",
                 "rows_total": "count", "of": "count", "rounds_with_power": "count", "rounds": "declared"})
put("feat_inf_power_closed_dc_orgs_by_round", per_round(pw_dc.groupby("release").org.nunique()), "count", source=src_inf)

nodes = pd.to_numeric(cdc.nodes, errors="coerce")
mn = cdc[nodes > 1]
mn_rounds = sorted(mn.release.unique().tolist(), key=INF_ROUNDS.index)
pre = cdc[cdc.release.map(INF_ROUNDS.index) < INF_ROUNDS.index(mn_rounds[0])]
put("feat_inf_multinode_closed_dc", {"first": mn_rounds[0], "first_date": INF_DATES[mn_rounds[0]],
                                     "single_node_rows_before": int((pd.to_numeric(pre.nodes, errors='coerce') == 1).sum()),
                                     "rows_before": int(len(pre)),
                                     "multinode_rows_by_round": per_round(mn.groupby("release").size())},
    "count", source=src_inf, filt="closed datacenter & nodes>1",
    field_kinds={"first": "declared", "first_date": "declared", "single_node_rows_before": "count",
                 "rows_before": "count", "multinode_rows_by_round": "count"},
    note="'node' is the submitter's unit; for tray-based racks a node is one compute tray")

_dn = pd.to_numeric(d.nodes, errors="coerce")
_mn_all = d[_dn > 1]
put("feat_inf_multinode_all_divisions_first", {
    "first": sorted(_mn_all.release.unique().tolist(), key=INF_ROUNDS.index)[0],
    "rows_by_round_division": {f"{r}|{dv}": int(c) for (r, dv), c in _mn_all.groupby(["release", "division"]).size().items()}},
    "count", source=src_inf, filt="all rows & nodes>1",
    field_kinds={"first": "declared", "rows_by_round_division": "count"},
    note="scopes the 'first multi-node' claim: the first Closed datacenter round differs from the first round in the whole file")

# ================================================================ TRAINING
t = pd.read_csv(RAW + INPUTS["training"], low_memory=False)
t["release_date"] = pd.to_datetime(t["release_date"])
tab = t[t.source.str.startswith("mlcommons")].copy()
hp = t[~t.source.str.startswith("mlcommons")].copy()


def hmap(b):
    b = str(b).lower()
    for pat, v in HPCA_TRN:
        if re.search(pat, b):
            return v
    return b


hp["canonical_benchmark"] = hp["canonical_benchmark"].map(hmap)
key = lambda df: list(zip(df["round"], df["public_id"].astype(str), df["canonical_benchmark"],
                          df["minutes"].astype(float).round(3)))
tabkeys = set(key(tab))
extra = hp[[k not in tabkeys for k in key(hp)]]
T = pd.concat([tab, extra], ignore_index=True)
T["org"] = T["submitter"].map(norm_org)
T["family"] = T["canonical_benchmark"].map(lambda b: TRN_FAMILY.get(b, b))
TRN_ROUNDS = list(T.groupby("round")["release_date"].first().sort_values().index)
TRN_DATES = {r: iso(T.loc[T["round"] == r, "release_date"].iloc[0]) for r in TRN_ROUNDS}
src_t = INPUTS["training"]
Tc = T[(T.division == "closed") & (T.org != "reference")]

put("trn_raw_rows", {"tableau": int(len(tab)), "hpca2025_export": int(len(hp))}, "count", source=src_t)
put("trn_hpca_rows_not_in_tableau", int(len(extra)), "count", source=src_t,
    note="match key (round, public_id, mapped benchmark, minutes rounded to 3 dp)")
put("trn_rows_dedup", int(len(T)), "count", source=src_t)
put("trn_duplicate_rows_removed", int(len(hp) - len(extra)), "derived", source=src_t,
    formula="trn_raw_rows.hpca2025_export - trn_hpca_rows_not_in_tableau")
put("trn_rounds", len(TRN_ROUNDS), "count", source=src_t)
put("trn_round_dates", TRN_DATES, "declared", source=src_t)
put("trn_rows_closed", int((T.division == "closed").sum()), "count", source=src_t)
put("trn_rows_closed_excl_reference", int(len(Tc)), "count", source=src_t,
    note="Closed rows minus the Reference rows (trn_reference_rows); trn_rows_closed includes them")
put("trn_closed_submitters_by_round", {r: int(Tc[Tc["round"] == r].org.nunique()) for r in TRN_ROUNDS}, "count",
    source=src_t, filt="division==closed, normalized org, 'Reference' excluded")
put("trn_reference_rows", {r: int(((T["round"] == r) & (T.org == "reference")).sum()) for r in TRN_ROUNDS
                           if ((T["round"] == r) & (T.org == "reference")).any()}, "count", source=src_t)
put("trn_closed_orgs_distinct", int(Tc.org.nunique()), "count", source=src_t)
put("trn_submitters_by_round_all_divisions_incl_reference", {r: int(T[T["round"] == r].org.nunique()) for r in TRN_ROUNDS},
    "count", source=src_t, note="comparison only; Fig. 1 uses closed, Reference excluded")
# Joint-partner submitter strings in Closed Training (authors' classification, as for Inference JOINT).
# No raw column marks joint submissions. Single companies are not in this list (QCT and Quanta Cloud
# Technology stay as two names under the spelling rule).
TRN_JOINT = ["Azure+NVIDIA", "Azure-HazyResearch", "CoreWeave + IBM + NVIDIA", "Intel-HabanaLabs",
             "NVIDIA+CoreWeave", "PCL & PKU", "RedHat-Supermicro", "Supermicro-RedHat", "Supermicro_Cisco",
             "Supermicro_MangoBoost"]
trn_joint_present = sorted(set(Tc.submitter.dropna()) & set(TRN_JOINT))
put("trn_closed_joint_submitter_strings", {"n": len(trn_joint_present), "strings": trn_joint_present}, "count",
    source=src_t, filt="division==closed, Reference excluded, raw submitter string in the authors' joint-partner list",
    note="counted as distinct submitter names in the default series")
Tcj = Tc[~Tc.submitter.isin(TRN_JOINT)]
put("sens_trn_joint_drop", {"distinct": int(Tcj.org.nunique()),
                            "by_round": {r: int(Tcj[Tcj["round"] == r].org.nunique()) for r in TRN_ROUNDS}},
    "count", source=src_t, filt="division==closed, Reference excluded, joint-partner strings removed")
put("trn_families", int(T.family.nunique()), "count", source=src_t)
put("trn_families_closed", int(Tc.family.nunique()), "count", source=src_t)
put("trn_first_round_benchmarks", {"round": TRN_ROUNDS[0],
                                   "n": int(T[T["round"] == TRN_ROUNDS[0]].family.nunique()),
                                   "families": sorted(T[T["round"] == TRN_ROUNDS[0]].family.unique().tolist())},
    "count", source=src_t, filt="first Training round, all divisions, deduplicated rows",
    note="Training began as a suite of several benchmarks, not one")
trp = T[T.has_power.astype(str).str.lower().isin(["true", "1"])]
put("feat_trn_power_rounds", {"rounds": sorted(trp["round"].unique().tolist(), key=TRN_ROUNDS.index),
                              "dates": {r: TRN_DATES[r] for r in trp["round"].unique()},
                              "rows_raw": int(len(trp)), "orgs": int(trp.org.nunique())},
    "count", source=src_t, filt="has_power true (rows before dedup of duplicate power rows)",
    field_kinds={"rounds": "declared", "dates": "declared", "rows_raw": "count", "orgs": "count"})

# ================================================================ HPC
h = pd.read_csv(RAW + INPUTS["hpc"])
h["org"] = h.submitter.map(norm_org)
HPC_ROUNDS = list(h.groupby("round").release_date.first().sort_values().index)
hc = h[h.division == "closed"]
put("hpc_round_dates", {r: h[h["round"] == r].release_date.iloc[0] for r in HPC_ROUNDS}, "declared", source=INPUTS["hpc"])
put("hpc_rows", int(len(h)), "count", source=INPUTS["hpc"])
put("hpc_rows_closed", int(len(hc)), "count", source=INPUTS["hpc"])
put("hpc_closed_submitters_by_round", {r: int(hc[hc["round"] == r].org.nunique()) for r in HPC_ROUNDS}, "count",
    source=INPUTS["hpc"], note="'Fujitsu+RIKEN' is one joint submitter string")
put("hpc_closed_orgs_distinct", int(hc.org.nunique()), "count", source=INPUTS["hpc"])
put("hpc_benchmarks", int(h.benchmark.nunique()), "count", source=INPUTS["hpc"])

# ================================================================ STORAGE
s = pd.read_csv(RAW + INPUTS["storage"])
s["org"] = s.submitter.map(norm_org)
STO_ROUNDS = list(s.groupby("round").release_date.first().sort_values().index)
sc = s[s.division == "closed"]
put("sto_round_dates", {r: s[s["round"] == r].release_date.iloc[0] for r in STO_ROUNDS}, "declared", source=INPUTS["storage"])
put("sto_rows", int(len(s)), "count", source=INPUTS["storage"],
    note="v0.5-v2.0 from Tableau (metric rows), v3.0 from results repo; not comparable across rounds")
put("sto_rows_closed", int(len(sc)), "count", source=INPUTS["storage"])
put("sto_closed_submitters_by_round", {r: int(sc[sc["round"] == r].org.nunique()) for r in STO_ROUNDS}, "count",
    source=INPUTS["storage"])
put("sto_closed_orgs_distinct", int(sc.org.nunique()), "count", source=INPUTS["storage"])
put("sto_submitters_by_round_all_divisions", {r: int(s[s["round"] == r].org.nunique()) for r in STO_ROUNDS}, "count",
    source=INPUTS["storage"], note="comparison only; memo series")
put("sto_orgs_distinct_all_divisions", int(s.org.nunique()), "count", source=INPUTS["storage"])

# ================================================================ MOBILE / TINY (Tableau exports, partial dates)
def tableau_suite(path, label):
    m = pd.read_csv(RAW + path)
    m["org"] = m.Organization.map(norm_org)
    vers = sorted(m.version.unique(), key=lambda v: [int(x) for x in v.lstrip("v").split(".")])
    # Reference implementations are excluded from Closed submitter counts in every suite (Training drops
    # "Reference"; Tiny v0.5 has "Harvard (Reference)"). Rows are kept in the row totals.
    mc_all = m[m.Division.str.lower() == "closed"]
    is_ref = mc_all.Organization.astype(str).str.contains("reference", case=False)
    mc = mc_all[~is_ref]
    put(f"{label}_reference_rows_closed", {v: int(((mc_all.version == v) & is_ref).sum()) for v in vers
                                           if ((mc_all.version == v) & is_ref).any()}, "count", source=path,
        note="Closed rows whose Organization names a reference implementation; excluded from submitter counts")
    dates = {}
    for v in vers:
        pdv = m[m.version == v]["Publish Date"].dropna().unique().tolist()
        dates[v] = sorted(pdv)[0] if pdv else None
    put(f"{label}_rounds", vers, "declared", source=path)
    put(f"{label}_round_dates", dates, "declared", source=path, note="Publish Date column; null = not in raw")
    put(f"{label}_rows", int(len(m)), "count", source=path)
    put(f"{label}_rows_closed", int(len(mc)), "count", source=path)
    put(f"{label}_closed_submitters_by_round", {v: int(mc[mc.version == v].org.nunique()) for v in vers}, "count", source=path)
    put(f"{label}_closed_orgs_distinct", int(mc.org.nunique()), "count", source=path)
    return m, vers


mo, MOB_ROUNDS = tableau_suite(INPUTS["mobile"], "mob")
ti, TINY_ROUNDS = tableau_suite(INPUTS["tiny"], "tiny")

# ---- self-audit of the HPC and Tiny lanes against other raw files
mt = pd.read_csv(RAW + INPUTS["master_tableau"], low_memory=False)
mt["org"] = mt.Organization.map(norm_org)
audit = {}
for bench, frame, rcol, rounds in [("HPC", h, "round", HPC_ROUNDS), ("Tiny", ti, "version", TINY_ROUNDS),
                                    ("Mobile", mo, "version", MOB_ROUNDS)]:
    mm = mt[mt.Benchmark == bench]
    rows_ok = all(int((mm.version == r).sum()) == int((frame[rcol] == r).sum()) for r in rounds)
    mmc = mm[mm.Division.astype(str).str.lower() == "closed"]
    fc = frame[frame.division == "closed"] if "division" in frame else frame[frame.Division.str.lower() == "closed"]
    subs_ok = all(int(mmc[mmc.version == r].org.nunique()) == int(fc[fc[rcol] == r].org.nunique()) for r in rounds)
    audit[bench] = {"rows_per_round_match_master": rows_ok, "closed_submitters_per_round_match_master": subs_ok}
# HPC per-round files
import glob
per = {os.path.basename(f).split("_")[1].rsplit(".", 1)[0]: len(pd.read_csv(f)) for f in glob.glob(RAW + "hpc/per_round/*.csv")}
audit["HPC"]["rows_per_round_match_per_round_files"] = all(per.get(r) == int((h["round"] == r).sum()) for r in HPC_ROUNDS)
# Tiny v1.2 against the GitHub results-repo summary (independent of Tableau)
gh = pd.read_csv(RAW + INPUTS["tiny_v12_github"])
gh_orgs = set(gh[gh.Division.str.lower() == "closed"].Organization.map(norm_org))
tb_orgs = set(ti[(ti.version == "v1.2") & (ti.Division.str.lower() == "closed")].org)
audit["Tiny"]["v1.2_closed_orgs_github_vs_tableau"] = {"github": len(gh_orgs), "tableau": len(tb_orgs),
                                                        "symmetric_difference": sorted(gh_orgs ^ tb_orgs)}
put("audit_lane_sources", audit, "count", source="master_tableau, hpc/per_round, tiny/tiny_v1.2_summary.csv",
    note="consistency between raw files; master Tableau shares the Tableau origin of the suite CSVs")

# ================================================================ AUTOMOTIVE / ALGOPERF (table only)
a = pd.read_csv(RAW + INPUTS["automotive"])
a["org"] = a.Submitter.map(norm_org)
put("auto_rows", int(len(a)), "count", source=INPUTS["automotive"])
put("auto_rows_closed", int((a.Category.str.lower() == "closed").sum()), "count", source=INPUTS["automotive"])
put("auto_closed_orgs", int(a[a.Category.str.lower() == "closed"].org.nunique()), "count", source=INPUTS["automotive"])
put("auto_models", int(a.Model.nunique()), "count", source=INPUTS["automotive"])
ap = pd.read_csv(RAW + INPUTS["algoperf"])
put("algoperf_rows", int(len(ap)), "count", source=INPUTS["algoperf"], note="rows = algorithm submissions")

# ================================================================ ENDPOINTS
e = pd.read_csv(RAW + INPUTS["endpoints"])
e["fam"] = e.model.map(ep_family)
src_e = INPUTS["endpoints"]
# A v1.0 curve is one submission package, as in every other unit. The combined file has no package column, so the
# package comes from the per-point v1.0 file; in cohort 2026-12-C0 one submitter ran two packages under one system
# name. v0.7 has no packages: its curve key stays (cohort, submitter, system, model).
# Two packages can share (cohort, submitter, system, model, point), so rows are aligned by position:
# artifact/repro/build_endpoints_index.py writes the v1.0 rows of both files in one order, checked here.
_v10 = pd.read_csv(RAW + INPUTS["endpoints_v10_points"])
_e10 = e.index[e.release == "v1.0"]
assert len(_e10) == len(_v10)
for _c in ("cohort", "submitter", "system", "model", "point", "concurrency", "system_tps"):
    assert (e.loc[_e10, _c].to_numpy() == _v10[_c].to_numpy()).all(), _c
e["package"] = ""
e.loc[_e10, "package"] = _v10.submission_package.to_numpy()
EP_CURVE = ["cohort", "submitter", "system", "model", "package"]
ep = {}
for rel, g in e.groupby("release"):
    ep[rel] = {"points": int(len(g)), "curves": int(g.groupby(EP_CURVE).ngroups),
               "submitters": int(g.submitter.nunique()), "models": int(g.fam.nunique()),
               "cohort_labels": sorted(g.cohort.unique().tolist())}
put("ep_by_release", ep, "count", source=src_e, note="curve = (cohort, submitter, system, model, v1.0 package); 'org' is one anonymous submitter")
put("ep_model_map", {str(k): v for k, v in sorted(set(zip(e.model, e.fam)))}, "count", source=src_e)
put("ep_points_total", int(len(e)), "count", source=src_e)
put("ep_curves_total", int(e.groupby(["release"] + EP_CURVE).ngroups), "count", source=src_e)
put("ep_submitters_distinct", int(e.submitter.nunique()), "count", source=src_e)
put("ep_models_distinct", int(e.fam.nunique()), "count", source=src_e, note="model strings normalized (case, _/-, -instruct, -torch-fp4)")
# how the per-release model counts combine (3 in v0.7 + 5 in v1.0 is not 8 distinct models)
_fam_by_rel = {rel: set(g.fam) for rel, g in e.groupby("release")}
_both = sorted(set.intersection(*_fam_by_rel.values()))
put("ep_models_across_releases",
    {"by_release": {rel: len(v) for rel, v in sorted(_fam_by_rel.items())}, "in_every_release": len(_both),
     "distinct": len(set.union(*_fam_by_rel.values())), "in_every_release_names": _both},
    "count", source=src_e, note="same normalization as ep_models_distinct (ep_family); names are audit only, the paper "
    "prints counts; the v0.7 'deepseek_r1-torch-fp4' folder names model DeepSeek-R1 in its system_desc.json")
assert R["ep_models_across_releases"]["value"]["distinct"] == R["ep_models_distinct"]["value"]
put("ep_points_incomplete", {"n": int((~e.complete.astype(str).str.lower().isin(["true", "1"])).sum()), "of": int(len(e))},
    "count", source=src_e, filt="complete == False", note="kept in all Endpoints counts")
# Submitter overlap between Endpoints and Closed datacenter Inference (support for the authors' reading of
# Endpoints as a branch of datacenter Inference; the raw data records no lineage).
ep_names = sorted(set(e.submitter.map(norm_org).dropna()))
cdc_names = set(cdc.org.dropna())
put("ep_submitters_in_closed_dc_inference",
    {"n": int(sum(x in cdc_names for x in ep_names)), "of": len(ep_names),
     "not_found": [x for x in ep_names if x not in cdc_names]},
    "count", source=f"{src_e}; {src_inf}",
    filt="normalized Endpoints submitter name present among normalized Closed datacenter Inference names (any round)",
    note="the one name not found is the anonymous 'org' submitter, which cannot be matched")
put("ep_power_method_points", {k: int(v) for k, v in e.power_method.value_counts(dropna=False).items()}, "count", source=src_e)


def cohort_label_date(lbl):
    y, m = lbl.split("-")[:2]
    return date(int(y), int(m), 15).isoformat()


put("ep_plot_dates", {rel: cohort_label_date(v["cohort_labels"][0]) for rel, v in ep.items()}, "constructed",
    source=src_e, note="15th of the month named in the cohort label; labels are not release dates")

# ================================================================ CLIENT
cl = json.load(open(RAW + INPUTS["client"]))
rels = sorted(((r["tag_name"], r["published_at"][:10]) for r in cl["releases"]), key=lambda x: x[1])
put("client_releases", [{"tag": a_, "date": b_} for a_, b_ in rels], "declared", source=INPUTS["client"])
put("client_distribution_model", cl.get("distribution_model"), "statement", source=INPUTS["client"],
    note="statement in the release file, not a measurement")

# ================================================================ PUBLISH DATES (Fig. 1 placement)
# the release_date columns of the Training, HPC and Storage files were typed into
# the harvest script, not read from result files. Fig. 1 now dates a round by MLCommons' own "Publish Date" in the
# master Tableau extract where that extract has one; other rounds keep their file date for placement but are drawn
# as undated (ring), matching the legend "no date in result files".
_mt = pd.read_csv(RAW + INPUTS["master_tableau"], low_memory=False)
TAB_PUBLISH = {}
for (_b, _v), _s in _mt.groupby(["Benchmark", "version"])["Publish Date"]:
    _d = sorted(set(_s.dropna().astype(str)))
    if _d:
        TAB_PUBLISH[(_b, _v)] = _d[0]
put("tableau_publish_dates", {f"{b} {v}": d_ for (b, v), d_ in sorted(TAB_PUBLISH.items())}, "declared",
    source=INPUTS["master_tableau"], note="earliest Publish Date per Benchmark and version")


def lane_date(bench, rnd, file_date):
    d_ = TAB_PUBLISH.get((bench, rnd))
    return (d_, True) if d_ else (file_date, False)


def earliest_log_date(folder):
    """Earliest ISO date in any directory name under folder (MLPerf log folders are named by run timestamp)."""
    import re as _re
    found = []
    for _root, _dirs, _files in os.walk(folder):
        for _dn in _dirs:
            m_ = _re.match(r"(20\d\d-[01]\d-[0-3]\d)T", _dn)
            if m_:
                found.append(m_.group(1))
    return min(found) if found else None


# ================================================================ PLOT PLACEMENT for undated rounds
def place(rounds, dates):
    """Dated rounds keep their date. Undated rounds are placed by version order: linear interpolation
    between dated neighbours, or extrapolation by the median (statistics.median, mean of the two middle
    values for an even count) per-step gap of the dated rounds."""
    idx = {r: i for i, r in enumerate(rounds)}
    known = [(idx[r], pd.Timestamp(dates[r])) for r in rounds if dates.get(r)]
    gaps = [(b[1] - a_[1]).days / (b[0] - a_[0]) for a_, b in zip(known, known[1:])]
    step = statistics.median(gaps) if gaps else 182
    out = {}
    for r in rounds:
        i = idx[r]
        if dates.get(r):
            out[r] = {"date": dates[r], "dated": True}
            continue
        lo = [k for k in known if k[0] < i]
        hi = [k for k in known if k[0] > i]
        if lo and hi:
            (i0, d0), (i1, d1) = lo[-1], hi[0]
            dd = d0 + (d1 - d0) * ((i - i0) / (i1 - i0))
        elif lo:
            i0, d0 = lo[-1]
            dd = d0 + pd.Timedelta(days=step * (i - i0))
        else:
            i1, d1 = hi[0]
            dd = d1 - pd.Timedelta(days=step * (i1 - i))
        out[r] = {"date": dd.date().isoformat(), "dated": False}
    return out, step


mob_place, mob_step = place(MOB_ROUNDS, R["mob_round_dates"]["value"])
# an undated round cannot precede its own run logs; Mobile v6.0 extrapolated to 2025-07 while its logs
# are dated 2026-04, so an undated round is placed no earlier than its earliest log folder date.
MOB_LOG_FLOOR = {}
for _r in MOB_ROUNDS:
    _f = os.path.join(RAW, "mobile", f"mobile_results_{_r}")
    _ld = earliest_log_date(_f) if os.path.isdir(_f) else None
    if _ld:
        MOB_LOG_FLOOR[_r] = _ld
        if not mob_place[_r]["dated"] and mob_place[_r]["date"] < _ld:
            mob_place[_r] = {"date": _ld, "dated": False, "placed_by": "earliest log folder date (lower bound)"}
put("mobile_log_floor_dates", MOB_LOG_FLOOR, "declared", source="data/raw/mobile/mobile_results_<round>/ log folder names")
tiny_place, tiny_step = place(TINY_ROUNDS, R["tiny_round_dates"]["value"])
put("plot_mobile_positions", mob_place, "constructed", source=INPUTS["mobile"],
    note=f"undated rounds placed by version order; median step {mob_step:.0f} days")
put("plot_tiny_positions", tiny_place, "constructed", source=INPUTS["tiny"],
    note=f"undated rounds placed by version order; median step {tiny_step:.0f} days")

# ================================================================ RESULT COUNTS (Fig. 1 dot area, Section 2 corpus size)
# A "result" is one system measured on one benchmark (and scenario, where the suite has scenarios) under one
# submission ID in one round. The raw files split some results across several rows (Storage Tableau metric
# rows, HPC weak-scaling metric rows, Tiny latency and energy rows, Mobile throughput and latency rows,
# Inference v3.1 rows listed once with and once without power), so results are counted as distinct keys,
# not rows. Closed results exclude reference implementations, as the submitter counts do. Open results are
# counted with the same key so that the two divisions are comparable.
RESULT_KEYS = {
    "inference": ["release", "track", "public_id", "system_name", "model_raw", "scenario", "accuracy"],
    "training": ["round", "public_id", "system", "canonical_benchmark"],
    "hpc": ["round", "public_id", "system", "benchmark", "scaling_mode"],
    "storage": ["round", "public_id", "system", "workload_category", "workload", "num_hosts",
                "simulated_accelerator", "num_accelerators"],
    "mobile": ["version", "Public ID", "SystemName", "Model", "Scenario"],
    "tiny": ["version", "Public ID", "SystemName", "Model"],
}


def n_results(frame, keys, by):
    """Distinct result keys per value of column `by` (NaN key fields compare equal)."""
    u = frame.drop_duplicates(keys)
    return {k: int(v) for k, v in u.groupby(by).size().items()}


# scaling mode is a property of a result, not of a row. A weak-scaling result carries
# instances, instance scale, throughput, and a derived "Time (minutes)" row; labeling rows by unit counted that time
# row as a second (strong) result. A result group is weak if any of its rows carries a weak-scaling unit.
_WEAK_UNITS = ("instance", "throughput")
_grp = ["round", "public_id", "system", "benchmark"]
_weak = h.units.fillna("").astype(str).str.lower().map(lambda u_: any(w in u_ for w in _WEAK_UNITS))
h["scaling_mode"] = _weak.groupby([h[c] for c in _grp]).transform("any").map({True: "weak", False: "strong"})

# carried-over HPC results. Some HPC results reappear in a later round under a new
# public ID with the same metric values as a result published earlier. Rule: a result (round, public_id, system,
# benchmark) is a carry-over if an earlier round (by release date) holds a result from the same submitter
# (normalized) or the same system name whose metric values, as a multiset rounded to 2 decimals (the precision
# the earlier rounds publish; v3.0 publishes more digits), are identical. Units are not compared (v3.0 labels
# strong-scaling times "Time (minutes)" where earlier rounds write "Minutes", and one v1.0 Open row has none).
# The benchmark label is not required to match; matches whose label differs are listed and counted separately.
# Carry-overs are left out of every result count below (Fig. 1 dot area, results_by_suite_division, corpus total);
# row counts, submitter counts and the diversity (div_*) universe keep all published rows.
_HPC_RK = {r_: i_ for i_, r_ in enumerate(HPC_ROUNDS)}
_hres = []
for _k, _g in h.groupby(_grp, sort=False):
    _hres.append({"round": _k[0], "public_id": _k[1], "system": _k[2], "benchmark": _k[3],
                  "org": _g.org.iloc[0], "submitter": _g.submitter.iloc[0], "division": _g.division.iloc[0],
                  "values": tuple(sorted(round(float(v_), 2) for v_ in _g.result)), "rk": _HPC_RK[_k[0]]})
_carry = []
for _r in _hres:
    _m = [p for p in _hres if p["rk"] < _r["rk"] and p["values"] == _r["values"]
          and (p["org"] == _r["org"] or p["system"] == _r["system"])]
    if _m:
        _p = min(_m, key=lambda p: p["rk"])
        _carry.append({"round": _r["round"], "public_id": _r["public_id"], "division": _r["division"],
                       "submitter": _r["submitter"], "system": _r["system"], "benchmark": _r["benchmark"],
                       "values": list(_r["values"]), "first_round": _p["round"], "first_public_id": _p["public_id"],
                       "first_submitter": _p["submitter"], "first_benchmark": _p["benchmark"],
                       "matched_on": "submitter" if _p["org"] == _r["org"] else "system"})
_carry_keys = {(c["round"], c["public_id"], c["system"], c["benchmark"]) for c in _carry}
h["carryover"] = [k_ in _carry_keys for k_ in zip(h["round"], h["public_id"], h["system"], h["benchmark"])]
_cc = lambda div, r_: sum(1 for c in _carry if c["division"] == div and c["round"] == r_)
put("hpc_carryover_results", {
    "total": len(_carry),
    "closed": sum(c["division"] == "closed" for c in _carry),
    "open": sum(c["division"] == "open" for c in _carry),
    "closed_by_round": {r_: _cc("closed", r_) for r_ in HPC_ROUNDS},
    "open_by_round": {r_: _cc("open", r_) for r_ in HPC_ROUNDS},
    "benchmark_label_differs": sum(c["benchmark"] != c["first_benchmark"] for c in _carry),
    "rows": int(h["carryover"].sum()),
    "list": _carry}, "count", source=INPUTS["hpc"],
    filt="result (round, public_id, system, benchmark) whose metric values (multiset, rounded to 2 decimals) equal "
         "those of a result in an earlier round from the same normalized submitter or the same system name",
    note="left out of closed_results_by_lane_round, all_results_by_lane_round, results_by_suite_division and "
         "corpus_results_total; hpc_rows, hpc_rows_closed, hpc_closed_submitters_by_round and div_* keep all rows")
h_new = h[~h["carryover"]]
hc_new = h_new[h_new.division == "closed"]
R["hpc_carryover_results"]["value"]["closed_submitters_by_round_excl_carryover"] = {
    r_: int(hc_new[hc_new["round"] == r_].org.nunique()) for r_ in HPC_ROUNDS}
R["hpc_carryover_results"]["field_kinds"] = {"closed_submitters_by_round_excl_carryover": "count"}
ref_mob = mo.Organization.astype(str).str.contains("reference", case=False)
ref_tiny = ti.Organization.astype(str).str.contains("reference", case=False)
mo_c = mo[(mo.Division.str.lower() == "closed") & ~ref_mob]
ti_c = ti[(ti.Division.str.lower() == "closed") & ~ref_tiny]
fill = lambda dct, rounds: {r: int(dct.get(r, 0)) for r in rounds}
crr = {
    "inference_dc": fill(n_results(cdc, RESULT_KEYS["inference"], "release"), INF_ROUNDS),
    "inference_edge": fill(n_results(ced, RESULT_KEYS["inference"], "release"), INF_ROUNDS),
    "inference_all_tracks": fill(n_results(closed, RESULT_KEYS["inference"], "release"), INF_ROUNDS),
    "training": fill(n_results(Tc, RESULT_KEYS["training"], "round"), TRN_ROUNDS),
    "hpc": fill(n_results(hc_new, RESULT_KEYS["hpc"], "round"), HPC_ROUNDS),
    "storage": fill(n_results(sc, RESULT_KEYS["storage"], "round"), STO_ROUNDS),
    "mobile": fill(n_results(mo_c, RESULT_KEYS["mobile"], "version"), MOB_ROUNDS),
    "tiny": fill(n_results(ti_c, RESULT_KEYS["tiny"], "version"), TINY_ROUNDS),
    "endpoints": {rel: v["curves"] for rel, v in ep.items()},
}
put("closed_results_by_lane_round", crr, "count",
    n={k: int(sum(v.values())) for k, v in crr.items()},
    filt="Closed division, reference implementations excluded; distinct RESULT_KEYS per suite (see METHOD.md); "
         "HPC carry-over results (hpc_carryover_results) left out; Inference lanes by track as for submitters (dual-tagged rows in edge); Endpoints = curves (no division field)",
    source="inference, training (deduplicated), hpc, storage, mobile, tiny, endpoints",
    note="Fig. 1 dot area. inference_all_tracks is used only for the v0.5 trunk node. Endpoints counts every "
         "curve because the file has no division field")
# All-division results per lane and round (Fig. 1 dot area in rounds 3 to 30; Closed counts). Same RESULT_KEYS; each division is
# counted separately and summed, with the same row rules as results_by_suite_division (Closed excludes reference
# implementations; Open and Network keep all rows), so each lane's total equals the sum of its suite-division
# totals. Inference lanes split by track as for Closed (Network rows are all track=='datacenter').
def _all_div(frames, keys, by, rounds):
    tot = {r: 0 for r in rounds}
    for fr in frames:
        for k_, v_ in n_results(fr, keys, by).items():
            if k_ in tot:
                tot[k_] += int(v_)
    return tot


_inf_on = d[d.division.isin(["open", "network"])]
_inf_dc_frames = [cdc] + [_inf_on[(_inf_on.division == dv) & (_inf_on.track == "datacenter")] for dv in ("open", "network")]
_inf_ed_frames = [ced] + [_inf_on[(_inf_on.division == dv) & _inf_on.track.str.contains("edge")] for dv in ("open", "network")]
_inf_any_frames = [closed] + [_inf_on[_inf_on.division == dv] for dv in ("open", "network")]
arr = {
    "inference_dc": _all_div(_inf_dc_frames, RESULT_KEYS["inference"], "release", INF_ROUNDS),
    "inference_edge": _all_div(_inf_ed_frames, RESULT_KEYS["inference"], "release", INF_ROUNDS),
    "inference_all_tracks": _all_div(_inf_any_frames, RESULT_KEYS["inference"], "release", INF_ROUNDS),
    "training": _all_div([Tc, T[T.division == "open"]], RESULT_KEYS["training"], "round", TRN_ROUNDS),
    "hpc": _all_div([hc_new, h_new[h_new.division == "open"]], RESULT_KEYS["hpc"], "round", HPC_ROUNDS),
    "storage": _all_div([sc, s[s.division == "open"]], RESULT_KEYS["storage"], "round", STO_ROUNDS),
    "mobile": _all_div([mo_c, mo[mo.Division.str.lower() == "open"]], RESULT_KEYS["mobile"], "version", MOB_ROUNDS),
    "tiny": _all_div([ti_c, ti[ti.Division.str.lower() == "open"]], RESULT_KEYS["tiny"], "version", TINY_ROUNDS),
    "endpoints": {rel: v["curves"] for rel, v in ep.items()},
}
assert sum(arr["inference_dc"].values()) + sum(arr["inference_edge"].values()) == sum(arr["inference_all_tracks"].values())
put("all_results_by_lane_round", arr, "count",
    n={k: int(sum(v.values())) for k, v in arr.items()},
    filt="all divisions (Closed + Open + Network), each counted with distinct RESULT_KEYS and summed; HPC carry-over "
         "results left out; Closed excludes reference implementations, Open and Network keep all rows (as results_by_suite_division); Inference lanes by "
         "track (dual-tagged rows in edge); Endpoints = curves (no division field)",
    source="inference, training (deduplicated), hpc, storage, mobile, tiny, endpoints",
    note="Not plotted (Fig. 1 dot area = closed_results_by_lane_round). inference_all_tracks is used only for the v0.5 trunk node. Inference edge "
         "Open counts are dominated by the four bulk Open names (inf_open_bulk4_rows)")
put("closed_rows_by_lane_round", {
    "inference_dc": R["inf_closed_dc_rows_by_round"]["value"], "inference_edge": R["inf_closed_edge_rows_by_round"]["value"],
    "training": {r: int((Tc["round"] == r).sum()) for r in TRN_ROUNDS},
    "hpc": {r: int((hc["round"] == r).sum()) for r in HPC_ROUNDS},
    "storage": {r: int((sc["round"] == r).sum()) for r in STO_ROUNDS},
    "mobile": {r: int((mo_c.version == r).sum()) for r in MOB_ROUNDS},
    "tiny": {r: int((ti_c.version == r).sum()) for r in TINY_ROUNDS}}, "count",
    filt="Closed rows, reference implementations excluded", note="comparison with closed_results_by_lane_round only")

# Corpus size per suite and division, same result keys (Section 2 text). Inference Open is reported with and
# without the four bulk Open names (inf_open_bulk4_rows) because those names supply most Open rows.
open_inf = d[d.division == "open"]
res_tot = lambda frame, keys: int(len(frame.drop_duplicates(keys)))
put("results_by_suite_division", {
    "inference_closed_dc": res_tot(cdc, RESULT_KEYS["inference"]),
    "inference_closed_edge": res_tot(ced, RESULT_KEYS["inference"]),
    "inference_closed": res_tot(closed, RESULT_KEYS["inference"]),
    "inference_open": res_tot(open_inf, RESULT_KEYS["inference"]),
    "inference_open_excl_bulk4": res_tot(open_inf[~open_inf.org.isin(AUTO)], RESULT_KEYS["inference"]),
    "inference_network": res_tot(d[d.division == "network"], RESULT_KEYS["inference"]),
    "training_closed": res_tot(Tc, RESULT_KEYS["training"]),
    "training_open": res_tot(T[T.division == "open"], RESULT_KEYS["training"]),
    "hpc_closed": res_tot(hc_new, RESULT_KEYS["hpc"]),
    "hpc_open": res_tot(h_new[h_new.division == "open"], RESULT_KEYS["hpc"]),
    "storage_closed": res_tot(sc, RESULT_KEYS["storage"]),
    "storage_open": res_tot(s[s.division == "open"], RESULT_KEYS["storage"]),
    "mobile_closed": res_tot(mo_c, RESULT_KEYS["mobile"]),
    "mobile_open": res_tot(mo[mo.Division.str.lower() == "open"], RESULT_KEYS["mobile"]),
    "tiny_closed": res_tot(ti_c, RESULT_KEYS["tiny"]),
    "tiny_open": res_tot(ti[ti.Division.str.lower() == "open"], RESULT_KEYS["tiny"]),
    "endpoints_curves_all": int(R["ep_curves_total"]["value"]),
    "endpoints_load_points_all": int(R["ep_points_total"]["value"]),
}, "count", source="inference, training (deduplicated), hpc, storage, mobile, tiny, endpoints",
    filt="distinct RESULT_KEYS per suite; Closed excludes reference implementations; Open and Network keep all rows; "
         "HPC carry-over results (hpc_carryover_results) left out in both divisions",
    note="Endpoints has no division field (curves and load points over all submitters); Automotive (auto_rows) and "
         "AlgoPerf (algoperf_rows) are row counts, Client has no central results")

# Whole-corpus size (Introduction). Sum of the per-suite result counts above, plus Automotive and AlgoPerf rows.
# Endpoints curves/points are excluded (different unit); Client publishes no central results.
_sd = R["results_by_suite_division"]["value"]
_parts = [k for k in _sd if not k.startswith("endpoints") and k not in ("inference_closed", "inference_open_excl_bulk4")]
put("corpus_results_total", {
    "all_divisions": int(sum(_sd[k] for k in _parts) + R["auto_rows"]["value"] + R["algoperf_rows"]["value"]),
    "closed_only": int(sum(_sd[k] for k in _parts if k.endswith("_closed") or k.endswith("_closed_dc") or k.endswith("_closed_edge"))
                       + R["auto_rows_closed"]["value"]),
    "parts": _parts}, "derived", formula="sum of results_by_suite_division parts (+ auto_rows + algoperf_rows for all_divisions; "
                                         "+ auto_rows_closed for closed_only, audit fix 2026-11-23: Automotive Closed rows were "
                                         "in all_divisions but missing from closed_only; AlgoPerf has no division)",
    note="Endpoints curves and points not added (different unit); Client has no central results")

# ================================================================ FIGURE SERIES (one dict per lane)
lanes = {
    "training": [{"round": r, "date": lane_date("Training", r, TRN_DATES[r])[0], "dated": lane_date("Training", r, TRN_DATES[r])[1],
                  "closed_submitters": R["trn_closed_submitters_by_round"]["value"][r],
                  "closed_results": crr["training"][r], "all_results": arr["training"][r]} for r in TRN_ROUNDS],
    "storage": [{"round": r, "date": lane_date("Storage", r, R["sto_round_dates"]["value"][r])[0],
                 "dated": lane_date("Storage", r, R["sto_round_dates"]["value"][r])[1],
                 "closed_submitters": R["sto_closed_submitters_by_round"]["value"][r],
                 "closed_results": crr["storage"][r], "all_results": arr["storage"][r]} for r in STO_ROUNDS],
    "hpc": [{"round": r, "date": lane_date("HPC", r, R["hpc_round_dates"]["value"][r])[0],
             "dated": lane_date("HPC", r, R["hpc_round_dates"]["value"][r])[1],
             "closed_submitters": R["hpc_closed_submitters_by_round"]["value"][r],
             "closed_results": crr["hpc"][r], "all_results": arr["hpc"][r]} for r in HPC_ROUNDS],
    "endpoints": [{"round": rel, "date": R["ep_plot_dates"]["value"][rel], "dated": False, "label_date": True,
                   "closed_submitters": v["submitters"], "closed_results": crr["endpoints"][rel], "all_results": arr["endpoints"][rel]} for rel, v in ep.items()],
    "inference_trunk_v05": [{"round": "v0.5", "date": INF_DATES["v0.5"], "dated": True,
                             "closed_submitters": R["inf_closed_submitters_by_round"]["value"]["v0.5"],
                             "closed_results": crr["inference_all_tracks"]["v0.5"], "all_results": arr["inference_all_tracks"]["v0.5"]}],
    "inference_dc": [{"round": r, "date": INF_DATES[r], "dated": True,
                      "closed_submitters": R["inf_closed_dc_submitters_by_round"]["value"][r],
                      "closed_results": crr["inference_dc"][r], "all_results": arr["inference_dc"][r]}
                     for r in INF_ROUNDS if R["inf_closed_dc_submitters_by_round"]["value"][r] > 0],
    "inference_edge": [{"round": r, "date": INF_DATES[r], "dated": True,
                        "closed_submitters": R["inf_closed_edge_submitters_by_round"]["value"][r],
                        "closed_results": crr["inference_edge"][r], "all_results": arr["inference_edge"][r]}
                       for r in INF_ROUNDS if r != "v0.5"],
    "mobile": [{"round": r, **mob_place[r], "closed_submitters": R["mob_closed_submitters_by_round"]["value"][r],
               "closed_results": crr["mobile"][r], "all_results": arr["mobile"][r]}
               for r in MOB_ROUNDS],
    "tiny": [{"round": r, **tiny_place[r], "closed_submitters": R["tiny_closed_submitters_by_round"]["value"][r],
             "closed_results": crr["tiny"][r], "all_results": arr["tiny"][r]}
             for r in TINY_ROUNDS],
    "client": [{"round": x["tag"], "date": x["date"], "dated": True} for x in R["client_releases"]["value"]],
}
put("fig1_lanes", lanes, "count",
    note="dot area = closed_results (distinct Closed results in that round, closed_results_by_lane_round; Endpoints: "
         "all curves, it has no division field); Training, HPC and Storage dates = master Tableau Publish Date where "
         "present (dated), else file date drawn as undated; all_results and closed_submitters kept for other scripts; "
         "Inference v0.5 is drawn as one trunk node because its public rows are incomplete and edge-only")

# ================================================================ SUMMARY SCALARS used in prose
put("suites_in_corpus", ["Training", "Inference", "HPC", "Storage", "Mobile", "Tiny", "Automotive", "AlgoPerf",
                         "Client", "Endpoints"], "count", note="suites with a raw file under data/raw")
put("n_suites", len(R["suites_in_corpus"]["value"]), "count")
span = lambda a_, b_: round((pd.Timestamp(b_) - pd.Timestamp(a_)).days / 365.25, 2)
put("span_years_training", span(TRN_DATES[TRN_ROUNDS[0]], TRN_DATES[TRN_ROUNDS[-1]]), "derived",
    note="first to last Training release_date, days/365.25")
put("span_years_inference", span(INF_DATES[INF_ROUNDS[0]], INF_DATES[INF_ROUNDS[-1]]), "derived")
dcs = R["inf_closed_dc_submitters_by_round"]["value"]
edg = R["inf_closed_edge_submitters_by_round"]["value"]
ecr = R["inf_closed_edge_rows_by_round"]["value"]
peak_edge_r = max(INF_ROUNDS, key=lambda r: (ecr[r], -INF_ROUNDS.index(r)))
put("edge_contraction", {"peak_rows_round": peak_edge_r, "peak_rows": ecr[peak_edge_r], "peak_submitters": edg[peak_edge_r],
                         "last_round": INF_ROUNDS[-1], "last_rows": ecr[INF_ROUNDS[-1]], "last_submitters": edg[INF_ROUNDS[-1]],
                         "max_submitters": max(edg.values())},
    "count", source=src_inf, filt="closed, track contains edge")
dc_r = [r for r in INF_ROUNDS if dcs[r] > 0]
put("dc_growth", {"first_round": dc_r[0], "first": dcs[dc_r[0]], "last_round": dc_r[-1], "last": dcs[dc_r[-1]],
                  "max": max(dcs.values())}, "count", source=src_inf)
trs = R["trn_closed_submitters_by_round"]["value"]
put("trn_growth", {"first": trs[TRN_ROUNDS[0]], "last": trs[TRN_ROUNDS[-1]], "max": max(trs.values())}, "count", source=src_t)
sts = R["sto_closed_submitters_by_round"]["value"]
put("sto_growth", {"first": sts[STO_ROUNDS[0]], "max": max(sts.values()), "last": sts[STO_ROUNDS[-1]]}, "count")

# ================================================================ DIVERSITY (Section 2, added 2026-11-23)
# Breadth of the record: organizations, systems, hardware, software, workloads, span. The universe is the
# rows behind corpus_results_total (all divisions; Training deduplicated; Closed reference implementations
# excluded), suite by suite. Endpoints is reported on its own and in *_incl_endpoints fields only, because
# corpus_results_total leaves it out. Every count is of distinct strings after a stated normalization; see
# METHOD.md "Diversity". No vendor or product name is written to results.json by this block.
DIV_SUITES = ["inference", "training", "hpc", "storage", "mobile", "tiny", "automotive", "algoperf"]
U = {  # suite -> rows in the corpus universe
    "inference": d,
    "training": T[T.org != "reference"],
    "hpc": h,
    "storage": s,
    "mobile": mo,
    "tiny": ti[~(ti.Division.str.lower().eq("closed") & ref_tiny)],
    "automotive": a,
    "algoperf": ap,
}
ORG_COL = {"inference": "organization", "training": "submitter", "hpc": "submitter", "storage": "submitter",
           "mobile": "Organization", "tiny": "Organization", "automotive": "Submitter", "algoperf": "Organizations"}
SYS_COL = {"inference": "system_name", "training": "system", "hpc": "system", "storage": "system",
           "mobile": "SystemName", "tiny": "SystemName", "automotive": "System"}
ACC_COL = {"inference": "accelerator", "training": "accelerator", "hpc": "accelerator",
           "mobile": "accelerator_model_name", "tiny": "accelerator_model_name", "automotive": "Accelerator"}
CPU_COL = {"inference": "host_cpu", "training": "host_processor", "hpc": "host_processor",
           "mobile": "host_processor_model_name", "tiny": "host_processor_model_name", "automotive": "Processor"}
SW_COL = {"inference": "software", "training": "framework", "hpc": "framework", "mobile": "Software",
          "tiny": "Software", "automotive": "Software", "algoperf": "Framework"}
MISSING = {"", "na", "n/a", "none", "null", "nan", "-", "--", "0"}


def clean_str(x):
    """Raw string with surrounding whitespace removed; placeholders become None."""
    if x is None or pd.isna(x):
        return None
    x = str(x).strip()
    return None if x.lower() in MISSING else x


def norm_l1(x):
    """Level-1 name normalization: lowercase, drop (r)/(tm) marks and non-ASCII bytes, keep letters and digits."""
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().replace("(r)", "").replace("(tm)", "")
    x = x.encode("ascii", "ignore").decode()
    x = re.sub(r"[^a-z0-9]", "", x)
    return x or None


# Level-2 accelerator normalization (sensitivity, constructed): also drop parenthetical/bracketed text,
# memory sizes, wattages, clock rates, form-factor and packaging words, and company or line words, so that
# SKU variants of one part collapse. Company words are in code only; nothing here is printed.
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
    """Level-2 host-processor normalization (sensitivity): drop marks, parentheticals, '@ clock' tails, clock
    rates, core-count phrases and the words processor/cpu."""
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
    """Level-2 software normalization (sensitivity): split on whitespace and ; , + / | ( ) - _ : = and drop every
    version token (a token that is digits and dots, optionally after a leading v, e.g. 2.4, v1.15.0, 12), then the
    sorted set of remaining tokens, letters and digits only. Names that contain digits (e.g. a library named with a
    digit inside) are kept. Audit fix 2026-11-23: the first rule dropped any token with a digit, which deleted whole
    names such as 'tensorflow-1.15.0'."""
    x = clean_str(x)
    if x is None:
        return None
    x = x.lower().encode("ascii", "ignore").decode()
    toks = {re.sub(r"[^a-z0-9]", "", t_) for t_ in re.split(r"[\s;,+/|()\-_:=]+", x)
            if t_ and not re.fullmatch(r"v?[\d.]+[a-z]?", t_)}
    toks.discard("")
    return "|".join(sorted(toks)) or None


def distinct(series, fn):
    """Distinct non-missing values of fn over the raw values (plain loop: Series.map can turn None into NaN)."""
    return {v for v in (fn(x) for x in series.tolist()) if v is not None}


src_div = "inference, training (deduplicated), hpc, storage, mobile, tiny, automotive, algoperf (+ endpoints where stated)"

# ---- organizations
# Joint-submission strings across all suites and divisions: the existing Inference (JOINT) and Training
# (TRN_JOINT) lists plus the strings below, which appear outside Closed Inference/Training. Authors'
# classification of raw strings; no raw column marks joint submissions. Each counts as its own name by default.
DIV_JOINT_EXTRA = {"AMD_MangoBoost": ["AMD", "MangoBoost"], "Fujitsu+RIKEN": ["Fujitsu", "RIKEN"],
                   "HPE+LBNL": ["HPE", "LBNL"], "hls4ml-FINN": ["hls4ml", "FINN"],
                   "YunyiZhao_ShufanYang": ["YunyiZhao", "ShufanYang"],
                   "Meta AI (FAIR), Samsung AI": ["Meta AI (FAIR)", "Samsung AI"],
                   "Max Planck Institute for Intelligent Systems, ELLIS Institute Tübingen":
                       ["Max Planck Institute for Intelligent Systems", "ELLIS Institute Tübingen"],
                   "Mila - Quebec AI Institute, Concordia University": ["Mila - Quebec AI Institute", "Concordia University"],
                   "UT Austin, UCLA, Google": ["UT Austin", "UCLA", "Google"]}
TRN_JOINT_SPLIT = {"Azure+NVIDIA": ["Azure", "NVIDIA"], "Azure-HazyResearch": ["Azure", "HazyResearch"],
                   "CoreWeave + IBM + NVIDIA": ["CoreWeave", "IBM", "NVIDIA"], "Intel-HabanaLabs": ["Intel", "Habana Labs"],
                   "NVIDIA+CoreWeave": ["NVIDIA", "CoreWeave"], "PCL & PKU": ["PCL", "PKU"],
                   "RedHat-Supermicro": ["RedHat", "Supermicro"], "Supermicro-RedHat": ["Supermicro", "RedHat"],
                   "Supermicro_Cisco": ["Supermicro", "Cisco"], "Supermicro_MangoBoost": ["Supermicro", "MangoBoost"]}
ALL_JOINT = {**JOINT, **TRN_JOINT_SPLIT, **DIV_JOINT_EXTRA}
org_raw, org_norm, org_suites = {}, {}, {}
for su in DIV_SUITES:
    col = U[su][ORG_COL[su]]
    org_raw[su] = distinct(col, clean_str)  # audit fix 2026-11-23: .map turned None into NaN and counted it
    org_norm[su] = {norm_org(v) for v in org_raw[su]}
    for o in org_norm[su]:
        org_suites.setdefault(o, set()).add(su)
ep_org_raw = distinct(e.submitter, clean_str)
ep_org_norm = {norm_org(v) for v in ep_org_raw}
all_raw = set().union(*org_raw.values())
all_norm = set().union(*org_norm.values())
joint_in_corpus = sorted(all_raw & set(ALL_JOINT))


def orgs_under(mode):
    out = set()
    for v in all_raw:
        if v in ALL_JOINT:
            if mode == "split":
                out |= {norm_org(p) for p in ALL_JOINT[v]}
        else:
            out.add(norm_org(v))
    return out


nsuites = {o: len(ss) for o, ss in org_suites.items()}
put("div_orgs", {
    "overall_raw_distinct": len(all_raw),
    "overall_normalized": len(all_norm),
    "overall_normalized_incl_endpoints": len(all_norm | ep_org_norm),
    "by_suite_raw_distinct": {su: len(org_raw[su]) for su in DIV_SUITES},
    "by_suite_normalized": {su: len(org_norm[su]) for su in DIV_SUITES},
    "endpoints_raw_distinct": len(ep_org_raw), "endpoints_normalized": len(ep_org_norm),
    "endpoints_not_in_other_suites": len(ep_org_norm - all_norm),
    "in_2_or_more_suites": int(sum(1 for v in nsuites.values() if v >= 2)),
    "in_3_or_more_suites": int(sum(1 for v in nsuites.values() if v >= 3)),
    "max_suites_one_org": int(max(nsuites.values())),
    "algoperf_rows_without_organization": int(ap.Organizations.isna().sum()),
}, "count", source=src_div,
    filt="rows behind corpus_results_total (all divisions; Training deduplicated; Closed 'Reference' and 'Harvard (Reference)' "
         "rows excluded); organization column per suite in METHOD.md; norm_org spelling rule",
    note="distinct submitter names, not companies: joint-submission strings count as their own names; renamed or "
         "differently named units of one firm stay separate; AlgoPerf 'Organizations' strings list co-authoring "
         "institutions; the anonymous Endpoints 'org' counts as one name")
put("div_orgs_joint", {
    "joint_strings_in_corpus": len(joint_in_corpus),
    "overall_normalized_joint_dropped": len(orgs_under("drop")),
    "overall_normalized_joint_split": len(orgs_under("split")),
}, "count", source=src_div,
    filt="raw organization strings in the authors' joint list (JOINT, TRN_JOINT, DIV_JOINT_EXTRA in analysis.py)",
    note="sensitivity for div_orgs.overall_normalized: drop removes joint strings; split credits each partner")

# ---- systems
sys_names, sys_pairs = {}, {}
for su, col in SYS_COL.items():
    f = U[su]
    sys_names[su] = distinct(f[col], norm_l1)
    sys_pairs[su] = {(norm_org(o), norm_l1(x)) for o, x in zip(f[ORG_COL[su]], f[col])
                     if clean_str(o) is not None and norm_l1(x) is not None}
ep_sys = distinct(e.system, norm_l1)
ep_pairs = {(norm_org(o), norm_l1(x)) for o, x in zip(e.submitter, e.system)}
all_pairs = set().union(*sys_pairs.values())
put("div_systems", {
    "overall_names": len(set().union(*sys_names.values())),
    "overall_org_name_pairs": len(all_pairs),
    "overall_org_name_pairs_incl_endpoints": len(all_pairs | ep_pairs),
    "by_suite_names": {su: len(v) for su, v in sys_names.items()},
    "by_suite_org_name_pairs": {su: len(v) for su, v in sys_pairs.items()},
    "endpoints_names": len(ep_sys), "endpoints_org_name_pairs": len(ep_pairs),
    "pairs_in_2_or_more_suites": int(sum(1 for p in all_pairs if sum(p in v for v in sys_pairs.values()) >= 2)),
}, "count", source=src_div, filt="system-name column per suite (METHOD.md); norm_l1 on the name, norm_org on the submitter",
    note="a system is a submitter-declared configuration name; names often encode node count, accelerator count or "
         "software version, so one machine can appear under several names. AlgoPerf has no system field")

# ---- hardware: accelerator and host-processor strings
acc1, acc2, accrows = {}, {}, {}
for su, col in ACC_COL.items():
    f = U[su]
    acc1[su] = distinct(f[col], norm_l1)
    acc2[su] = distinct(f[col], acc_l2)
    accrows[su] = {"with_accelerator_string": int(f[col].map(norm_l1).notna().sum()), "rows": int(len(f))}
put("div_accelerators", {
    "overall_l1": len(set().union(*acc1.values())),
    "overall_l2": len(set().union(*acc2.values())),
    "overall_l1_excl_mobile_tiny": len(set().union(*(acc1[k] for k in acc1 if k not in ("mobile", "tiny")))),
    "overall_l2_excl_mobile_tiny": len(set().union(*(acc2[k] for k in acc2 if k not in ("mobile", "tiny")))),
    "by_suite_l1": {su: len(v) for su, v in acc1.items()},
    "by_suite_l2": {su: len(v) for su, v in acc2.items()},
    "row_coverage": accrows,
}, "count", source=src_div,
    filt="accelerator-name column per suite (METHOD.md); l1 = norm_l1 (case, marks, punctuation); l2 = acc_l2 (also drops "
         "memory size, wattage, clock, form factor, partition annotations and company words)",
    note="distinct accelerator name strings, not distinct chips: l1 keeps SKU, memory and partition variants apart (upper "
         "bound); l2 merges most of them. Strings for mixed systems count as their own string. Rows without a string "
         "(CPU-only or not recorded; the two cannot be told apart) are not counted. Mobile strings are often unit lists "
         "('NPU; CPU; GPU'); Storage's simulated accelerator is not hardware and is excluded")

cpu1, cpu2 = {}, {}
for su, col in CPU_COL.items():
    cpu1[su] = distinct(U[su][col], norm_l1)
    cpu2[su] = distinct(U[su][col], cpu_l2)
put("div_host_processors", {
    "overall_l1": len(set().union(*cpu1.values())), "overall_l2": len(set().union(*cpu2.values())),
    "by_suite_l1": {su: len(v) for su, v in cpu1.items()}, "by_suite_l2": {su: len(v) for su, v in cpu2.items()},
}, "count", source=src_div, filt="host-processor column per suite (METHOD.md); l1 = norm_l1; l2 = cpu_l2",
    note="distinct host-processor name strings; l1 is an upper bound (clock and spelling variants stay apart). Mobile and "
         "Tiny name the SoC or microcontroller here. Storage has no host-processor field")

# Accelerators per system. Field per suite (see METHOD.md). 0 or missing means no accelerator was declared.
acc_n = {
    "inference": pd.to_numeric(d.total_accelerators, errors="coerce"),
    "training_accelerator_count": pd.to_numeric(U["training"].accelerator_count, errors="coerce"),
    "training_with_fallback": pd.to_numeric(U["training"].accelerator_count, errors="coerce").fillna(
        pd.to_numeric(U["training"].accelerators_per_node, errors="coerce").where(U["training"].nodes.isna())),
    "hpc": pd.to_numeric(h.accelerators_per_node, errors="coerce"),
    "automotive": pd.to_numeric(a["a#"], errors="coerce"),
}
rng = {k: {"min": int(v[v > 0].min()), "max": int(v[v > 0].max()), "rows_gt0": int((v > 0).sum()),
           "rows_zero": int((v == 0).sum()), "rows_missing": int(v.isna().sum())} for k, v in acc_n.items()}
_ov = pd.concat([acc_n[k] for k in ("inference", "training_with_fallback", "hpc", "automotive")])
put("div_accelerators_per_system", {
    "overall_min": int(_ov[_ov > 0].min()), "overall_max": int(_ov[_ov > 0].max()),
    "by_suite": rng,
    "storage_simulated_accelerators": {"min": int(s.num_accelerators[s.num_accelerators > 0].min()),
                                       "max": int(s.num_accelerators.max())},
}, "count", source=src_div,
    filt="inference total_accelerators; training accelerator_count, falling back to accelerators_per_node only on rows with "
         "no nodes value (older rounds store the system total there); hpc accelerators_per_node (holds the system total; "
         "e.g. a system named n512 on 8-GPU nodes lists 4096); automotive a#; values > 0",
    note="Mobile and Tiny list Total Accelerators = 1 on every row, including Tiny rows that name no accelerator, so they "
         "are left out of the range. Storage counts simulated accelerators (load generators), reported separately")

# Accelerator vendors, as a count only (constructed attribution). A string is credited to a vendor when it
# contains the vendor's company name, or a product-line word that co-occurs with that company name in some
# accelerator string of this corpus (checked below, so a product word is never mapped from outside knowledge).
# Strings with neither stay unattributed, so the count is a lower bound. Names are in code only.
VENDOR_NAMES = {"nvidia": r"\bnvidia\b", "amd": r"\bamd\b", "intel": r"\bintel\b", "habana": r"\bhabana\b",
                "qualcomm": r"\bqualcomm\b", "google": r"\bgoogle\b", "arm": r"\barm\b", "xilinx": r"\bxilinx\b",
                "graphcore": r"\bgraphcore\b", "furiosa": r"\bfuriosaai\b", "huawei": r"\bhuawei\b",
                "samsung": r"\bsamsung\b", "syntiant": r"\bsyntiant\b", "siliconlabs": r"\bsilicon labs\b",
                "neuchips": r"\bneuchips\b", "centaur": r"\bcentaur\b", "moffett": r"\bmoffett\b",
                "untether": r"\buntetherai\b", "sapeon": r"\bsapeon\b", "hailo": r"\bhailo"}
VENDOR_LINES = {"nvidia": ["tesla", "geforce", "quadro", "titan", "jetson", "xavier", "orin", "a100", "h100", "t4", "v100",
                           "gb200", "gb300", "gh200"],
                "amd": ["instinct", "radeon"], "intel": ["gaudi", "arc", "nervana", "iris", "xe"], "habana": ["gaudi", "goya"],
                "qualcomm": ["hexagon", "adreno", "kryo", "cloud ai 100", "sensing hub"], "google": ["tpu\\w*", "coral"],
                "arm": ["mali", "ethos"], "xilinx": ["alveo", "zynq", "xc7z\\w*", "vck5000", "artix"],
                "graphcore": ["ipu"], "furiosa": ["warboy", "renegade"], "huawei": ["ascend\\w*", "davinci"],
                "neuchips": ["recaccel"], "siliconlabs": ["mvp"]}
OWNER_MERGE = {"habana": "intel", "xilinx": "amd"}  # acquisitions, for the merged count only
_acc_strings = set()
for su, col in ACC_COL.items():
    _acc_strings |= {clean_str(v).lower().encode("ascii", "ignore").decode() for v in U[su][col] if clean_str(v)}
admitted, rejected = {}, []
for ven, lines in VENDOR_LINES.items():
    for ln in lines:
        pat = rf"\b{ln}\b"
        if any(re.search(pat, x_) and re.search(VENDOR_NAMES[ven], x_) for x_ in _acc_strings):
            admitted.setdefault(ven, []).append(pat)
        else:
            rejected.append(f"{ven}:{ln}")


def vendors_of(x_):
    v_ = {ven for ven, p in VENDOR_NAMES.items() if re.search(p, x_)}
    v_ |= {ven for ven, pats in admitted.items() if any(re.search(p, x_) for p in pats)}
    return v_


_vmap = {x_: vendors_of(x_) for x_ in _acc_strings}
_vend = set().union(*_vmap.values())
_un = [x_ for x_, v_ in _vmap.items() if not v_]
_vend_dc = set().union(*(vendors_of(clean_str(v).lower().encode("ascii", "ignore").decode())
                         for su in ("inference", "training", "hpc", "automotive")
                         for v in U[su][ACC_COL[su]] if clean_str(v)))
put("div_accelerator_vendors", {
    "vendors_as_named": len(_vend),
    "vendors_owner_merged": len({OWNER_MERGE.get(v_, v_) for v_ in _vend}),
    "vendors_inference_training_hpc_automotive": len(_vend_dc),
    "accelerator_strings": len(_acc_strings),
    "strings_unattributed": len(_un),
    "strings_multi_vendor": int(sum(1 for v_ in _vmap.values() if len(v_) > 1)),
    "product_words_rejected_no_cooccurrence": len(rejected),
}, "constructed", source=src_div,
    field_kinds={"vendors_as_named": "count", "vendors_owner_merged": "count",
                 "vendors_inference_training_hpc_automotive": "count", "accelerator_strings": "count",
                 "strings_unattributed": "count", "strings_multi_vendor": "count",
                 "product_words_rejected_no_cooccurrence": "count"},
    filt="distinct accelerator strings (lowercased, ASCII) of all suites in ACC_COL; attribution by VENDOR_NAMES and by "
         "VENDOR_LINES words admitted only when they co-occur with the company name in some string",
    note="lower bound: unattributed strings (generic unit lists, part numbers, brands never written with a company name) "
         "add no vendor. vendors_owner_merged folds two acquired companies into their acquirers. Vendor names are not "
         "recorded here by design (the paper prints no vendor names)")

# ---- software
sw1, sw2 = {}, {}
for su, col in SW_COL.items():
    sw1[su] = distinct(U[su][col], norm_l1)
    sw2[su] = distinct(U[su][col], sw_l2)
put("div_software", {
    "overall_l1": len(set().union(*sw1.values())), "overall_l2": len(set().union(*sw2.values())),
    "by_suite_l1": {su: len(v) for su, v in sw1.items()}, "by_suite_l2": {su: len(v) for su, v in sw2.items()},
}, "count", source=src_div,
    filt="software column per suite (METHOD.md); l1 = norm_l1 (each version-specific stack string); l2 = sw_l2 (version "
         "tokens dropped, token order ignored)",
    note="distinct software-stack strings, not distinct frameworks: a string names a stack (framework, runtime, compiler, "
         "library versions), written freely by the submitter. Storage has no software field")

# ---- workloads (benchmark models) per suite
def wl_norm(x):
    x = clean_str(x)
    if x is None:
        return None
    x = re.sub(r"\([^)]*\)", "", x.lower())
    x = re.sub(r"-?instruct$", "", x.strip())
    x = re.sub(r"[^a-z0-9]", "", x)
    return {"3dunet": "unet3d"}.get(x, x) or None


MOB_ALIAS = {"mobilenetedge": "mobilenetedgetpu", "mobiledetssd": "mobiledets", "edsrf32b5": "edsr",
             "stablediffusion15": "stablediffusion"}
_algo_cols = list(ap.columns)
_algo_wl = [c for c in _algo_cols[_algo_cols.index("Benchmark Score") + 1:] if not re.fullmatch(r"[\d.]+", c)]
wl = {
    "inference": {x for x in d.family.dropna()},
    "training": {x for x in U["training"].family.dropna()},
    "hpc": distinct(h.benchmark, wl_norm),
    "storage": {(c, wl_norm(w)) for c, w in zip(s.workload_category, s.workload)},
    "mobile": {MOB_ALIAS.get(x, x) for x in distinct(mo["Model MLC"], wl_norm)},
    "tiny": distinct(ti["Model MLC"], wl_norm),
    "automotive": distinct(a.Model, wl_norm),
    "algoperf": set(_algo_wl),
}
ep_wl = set(e.fam)
_union = set()
for su, v in wl.items():
    _union |= {wl_norm(x[1] if isinstance(x, tuple) else x) for x in v}
put("div_workloads", {
    "by_suite": {su: len(v) for su, v in wl.items()},
    "endpoints": len(ep_wl),
    "sum_over_suites": int(sum(len(v) for v in wl.values())),
    "sum_over_suites_incl_endpoints": int(sum(len(v) for v in wl.values()) + len(ep_wl)),
    "cross_suite_distinct_names": len(_union),
    "algoperf_datasets": len({c.split()[0] for c in _algo_wl}),
}, "count", source=src_div,
    filt="inference INF_FAMILY families; training families (TRN_FAMILY); hpc benchmark; storage (workload_category, "
         "workload); mobile Model MLC with MOB_ALIAS; tiny Model MLC; automotive Model; algoperf workload columns; "
         "endpoints ep_family",
    note="cross_suite_distinct_names merges only names identical after wl_norm (one alias, 3dunet = unet3d), so the same "
         "model under different spellings in two suites counts twice: an upper bound. algoperf counts 14 workload "
         "columns (base workloads and their variants); algoperf_datasets groups them by first word")

# ---- span
dated = []
for su, rd in [("training", TRN_DATES), ("inference", INF_DATES), ("hpc", R["hpc_round_dates"]["value"]),
               ("storage", R["sto_round_dates"]["value"]), ("mobile", R["mob_round_dates"]["value"]),
               ("tiny", R["tiny_round_dates"]["value"])]:
    dated += [(str(dt), su, r) for r, dt in rd.items() if dt]
dated.sort()
rounds_by_suite = {"training": len(TRN_ROUNDS), "inference": len(INF_ROUNDS), "hpc": len(HPC_ROUNDS),
                   "storage": len(STO_ROUNDS), "mobile": len(MOB_ROUNDS), "tiny": len(TINY_ROUNDS),
                   "automotive": int(a.version.nunique()), "algoperf": 1}
put("div_span", {
    "first_date": dated[0][0], "first_suite": dated[0][1], "first_round": dated[0][2],
    "last_date": dated[-1][0], "last_suite": dated[-1][1], "last_round": dated[-1][2],
    "span_years": span(dated[0][0], dated[-1][0]),
    "rounds_by_suite": rounds_by_suite,
    "rounds_total": int(sum(rounds_by_suite.values())),
    "rounds_total_incl_endpoints": int(sum(rounds_by_suite.values()) + len(ep)),
    "dated_rounds": len(dated),
    "client_releases": len(R["client_releases"]["value"]),
}, "count", source=src_div,
    field_kinds={"first_date": "declared", "first_suite": "declared", "first_round": "declared", "last_date": "declared",
                 "last_suite": "declared", "last_round": "declared", "span_years": "derived", "rounds_by_suite": "count",
                 "rounds_total": "count", "rounds_total_incl_endpoints": "count", "dated_rounds": "count",
                 "client_releases": "count"},
    formula="span_years = (last_date - first_date).days / 365.25, rounded to 2 places",
    filt="dates: release_date (training, inference, hpc, storage), Publish Date (mobile 4 of 11, tiny 5 of 7 rounds); "
         "AlgoPerf is one round with no date in its file; Endpoints rounds carry cohort labels, not dates",
    note="Client releases are software releases, not result rounds, and are not in rounds_total")

# ================================================================ MANIFEST
try:
    py = subprocess.run(["/usr/local/bin/python3", "--version"], capture_output=True, text=True).stdout.strip()
except Exception:
    py = sys.version
manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": py, "pandas": pd.__version__, "platform": platform.platform(),
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "code_repo": "not a git repository; script hash recorded instead",
}
json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1, default=str)
for k, v in R.items():
    if k in ("fig1_lanes", "inf_scenarios_by_round", "plot_mobile_positions", "plot_tiny_positions"):
        continue
    print(f"{k}: {json.dumps(v['value'], default=str)[:300]}")
print("wrote", OUT)

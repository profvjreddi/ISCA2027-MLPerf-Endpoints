#!/usr/bin/env python3
"""Unit session_workload: the multi-turn session workload Endpoints v1.0 replays, the untimed-drain
share per curve, and the network path of the points that are not loopback.

Reads only data/raw (read-only) and writes results.json next to this script.

Part A. Points: the 137 v1.0 points in the public CSV, with result_summary.json, config.yaml and
        point.yaml from each point directory (same loader shape as analysis/endpoints Part B).
Part B. Drain share per point and per curve: turns completed outside the timed window over all
        turns the full run counted, (full_run.n_turns_counted - n_samples_completed) / full_run.
        Reproduces analysis/endpoints fig5_label_checks.krai_r1024_drain_share first.
Part C. Workload: what data/raw states about the recorded session dataset. The dataset JSONL is an
        external download (docs/dataset.md in the packages) and is NOT in data/raw, so per-session
        statistics that need the file are recorded as "not stated in source".
Part D. Network path of the non-loopback points: host address vs templated URL, with the same
        classification rule as analysis/endpoints (endpoint_url_kinds_points).
Part E. Direction of the drain bias (PREREG_drain_bias.md): whole-run throughput (full-run output tokens
        over the whole-run duration) vs published tps; whether any field allows a whole-run interactivity.

Hand-written content: the loopback address set, the URL-kind rule and the submitter anonymization
order (all copied from analysis/endpoints and asserted against its results.json), the rack rule
(accelerators >= 64, analysis/rack_bound), the dataset SHA prefix searched for (from
analysis/findings-work METHOD), and regexes. No outcome number is typed in this file.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import glob
import hashlib
import ipaddress
import json
import os
import platform
import re
import statistics
from datetime import datetime, timezone
from urllib.parse import urlparse

import pandas as pd
import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
ANALYSIS = os.path.dirname(HERE)
OUT = os.path.join(HERE, "results.json")
TREE = "endpoints/endpoints_results_v1.0/"
INPUTS = {
    "endpoints_v1.0_public": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "endpoints_rules": "endpoints/endpoints_policies_endpoints_rules.md",
    "agentic_readme": "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
}
SINGLE_TURN_DATASETS = {"deepseek_r1_eval", "mlperf_gpt_oss_performance"}  # analysis/endpoints
LOOPBACK_RE = re.compile(r"//(127(?:\.\d{1,3}){3}|localhost|\[::1\])(?:[:/]|$)")  # host in 127.0.0.0/8, localhost, or ::1  # as analysis/endpoints
RACK_MIN_ACC = 64                                                           # analysis/rack_bound
DATASET_SHA_PREFIX = "1beb24c8"                                             # analysis/findings-work E3
FILES_READ = []
R = {}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def put(key, value, kind, n=None, filt=None, source=None, note=None):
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


def yload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return yaml.safe_load(f)


def jload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return json.load(f)


def q(xs, p):
    """Nearest-rank-free linear quantile (pandas default) of a list."""
    return float(pd.Series(xs).quantile(p))


# ---------------------------------------------------------------- Part A: points
d = pd.read_csv(RAW + INPUTS["endpoints_v1.0_public"])
FILES_READ.append(RAW + INPUTS["endpoints_v1.0_public"])
d["pdir"] = d.source_path.map(lambda s: os.path.dirname(RAW + s))
d["agentic"] = ~d.dataset.isin(SINGLE_TURN_DATASETS)
CURVE = ["cohort", "submission_package", "system"]

sc = d.drop_duplicates(CURVE).groupby("submitter").agg(nc=("cohort", "size"), fc=("cohort", "min"))
order = sorted(sc.index, key=lambda s: (-sc.loc[s, "nc"], sc.loc[s, "fc"], s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}

rows = []
for _, p in d.iterrows():
    pd_ = p.pdir
    rs = jload(pd_ + "/result_summary.json")
    cy = yload(pd_ + "/config.yaml") if os.path.exists(pd_ + "/config.yaml") else {}
    ai, ds_path = {}, None
    for dsx in cy.get("datasets", []) or []:
        if dsx.get("type") == "performance":
            ds_path = dsx.get("path")
        if dsx.get("agentic_inference"):
            ai = dsx["agentic_inference"]
    eps = (cy.get("endpoint_config") or {}).get("endpoints") or []
    if all(LOOPBACK_RE.search(str(e)) for e in eps) and eps:
        ep_kind = "loopback"
    elif eps and all("${{" in e for e in eps):
        ep_kind = "templated (address set at launch)"
    elif eps:
        ep_kind = "host address"
    else:
        ep_kind = "none"
    host_class = None
    if ep_kind == "host address":
        cls = set()
        for e in eps:
            h = urlparse(e).hostname
            try:
                ip = ipaddress.ip_address(h)
                cls.add("private IPv4 (RFC 1918)" if ip.is_private else "public IP")
            except ValueError:
                cls.add("hostname")
        host_class = "+".join(sorted(cls))
    fr = rs.get("output_sequence_lengths_full_run") or {}
    frl = fr.get("output_sequence_lengths") or {}
    isl = rs.get("input_sequence_lengths") or {}
    rows.append(dict(
        cohort=p.cohort, pkg=p.submission_package, system=p.system, sub=ANON[p.submitter], model=p.model,
        point=p.point, c=int(p.concurrency), agentic=bool(p.agentic), nodes=int(p.nodes),
        total_acc=(None if pd.isna(p.total_accelerators) else int(p.total_accelerators)),
        done=int(rs["n_samples_completed"]), issued=int(rs["n_samples_issued"]),
        full=fr.get("n_turns_counted"), full_partial=fr.get("partial"),
        full_missing=fr.get("n_missing"), full_errors=fr.get("n_errors"),
        osl_full_median=frl.get("median"), osl_full_p90=(frl.get("percentiles") or {}).get("90.0"),
        osl_full_avg=frl.get("avg"),
        isl_avg=isl.get("avg"), isl_median=isl.get("median"), isl_p90=(isl.get("percentiles") or {}).get("90.0"),
        isl_p10=(isl.get("percentiles") or {}).get("10.0"), isl_min=isl.get("min"), isl_max=isl.get("max"),
        n_traj=ai.get("num_trajectories_to_issue"), tool_delay=ai.get("inject_tool_delay"),
        salt=ai.get("enable_salt"), stop_on_first=ai.get("stop_issuing_on_first_user_complete"),
        ds_basename=(os.path.basename(str(ds_path)) if ds_path else None),
        ep_kind=ep_kind, host_class=host_class, n_endpoints=len(eps),
    ))
P = pd.DataFrame(rows)
P["curve"] = P.cohort + "|" + P["sub"] + "|" + P.pkg + "|" + P.system
put("n_points", int(len(P)), "count", source=INPUTS["endpoints_v1.0_public"])
put("n_curves", int(P.curve.nunique()), "count")
A = P[P.agentic].copy()
S = P[~P.agentic].copy()
put("n_multiturn_points", int(len(A)), "count", filt="dataset not in " + str(sorted(SINGLE_TURN_DATASETS)))
put("n_multiturn_curves", int(A.curve.nunique()), "count")

# cross-check against analysis/endpoints (same rules)
EP = json.load(open(os.path.join(ANALYSIS, "endpoints/results.json")))["results"]
assert P.ep_kind.value_counts().to_dict() == EP["endpoint_url_kinds_points"]["value"], "URL-kind rule drift"

# ---------------------------------------------------------------- Part B: drain share
assert P.full.notna().all(), "every point carries output_sequence_lengths_full_run.n_turns_counted"
P["drain_turns"] = P.full - P.done
P["drain_share"] = P.drain_turns / P.full
A = P[P.agentic].copy()
S = P[~P.agentic].copy()

# B0: reproduce the printed single-server point first (Fig. 5b, sec4 line "20.5%")
kr = glob.glob(RAW + TREE + "2026-11-C1/Krai/*/results/*/deepseek-v4_1-flash/r1024")
assert len(kr) == 1
krow = P[(P.pkg.str.contains("deepseek-v4_1-flash")) & (P.cohort == "2026-11-C1") & (P.c == 1024)
         & P.system.str.contains("XD670")]
assert len(krow) == 1
k = krow.iloc[0]
put("repro_single_server_c1024", {
    "curve_sub": k["sub"], "concurrency": int(k.c), "total_accelerators": k.total_acc, "nodes": int(k.nodes),
    "timed_turns": int(k.done), "full_run_turns": int(k.full), "drain_turns": int(k.drain_turns),
    "drain_share": float(k.drain_share),
    "matches_endpoints_fig5_label_checks": abs(float(k.drain_share) - EP["fig5_label_checks"]["value"]["krai_r1024_drain_share"]) < 1e-12,
}, "measured", note="counts measured (result_summary.json); share derived. Paper prints 20.5%")
assert R["repro_single_server_c1024"]["value"]["matches_endpoints_fig5_label_checks"]

# B1: single-turn points: is there a drain at all?
put("single_turn_drain_turns", {"n_points": int(len(S)), "n_points_full_eq_timed": int((S.drain_turns == 0).sum()),
                                "min": int(S.drain_turns.min()), "max": int(S.drain_turns.max())},
    "measured", note="single-turn points have no trajectory tail; full-run count equals timed count except "
                     "where the full-run tokenizer pass counted fewer turns (negative drain)")

# B2: per curve
model_label = {"qwen3_6-35b-a3b": "35B MoE (3B active)", "deepseek-v4_1-flash": "552B MoE",
               "kimi-k3": "largest MoE", "deepseek-r1": "671B MoE, reasoning", "gpt-oss-120b": "120B MoE"}
# labels must agree with analysis/endpoints model_labels
for m, lab in model_label.items():
    assert EP["model_labels"]["value"][m] == lab, (m, EP["model_labels"]["value"][m])
per_curve = []
for cid, G in P.groupby("curve"):
    G = G.sort_values("c")
    rho = float(G.c.corr(G.drain_share, method="spearman")) if G.agentic.iloc[0] else None
    per_curve.append(dict(
        curve=cid, sub=G["sub"].iloc[0], model=model_label[G.model.iloc[0]], multi_turn=bool(G.agentic.iloc[0]),
        total_accelerators=(None if pd.isna(G.total_acc.iloc[0]) else int(G.total_acc.iloc[0])), nodes=int(G.nodes.iloc[0]),
        rack_scale=bool((0 if pd.isna(G.total_acc.iloc[0]) else G.total_acc.iloc[0]) >= RACK_MIN_ACC), multi_node=bool(G.nodes.iloc[0] > 1),
        n_points=int(len(G)), c_range=[int(G.c.min()), int(G.c.max())],
        drain_min=float(G.drain_share.min()), drain_median=float(G.drain_share.median()),
        drain_max=float(G.drain_share.max()), c_at_max=int(G.loc[G.drain_share.idxmax(), "c"]),
        drain_at_highest_c=float(G.drain_share.iloc[-1]),
        pooled_drain_share=float(G.drain_turns.sum() / G.full.sum()),
        spearman_c_vs_drain=rho,
        points=[[int(c), round(float(s), 6)] for c, s in zip(G.c, G.drain_share)],
    ))
put("drain_per_curve", per_curve, "derived",
    note="share = (full_run.n_turns_counted - n_samples_completed) / full_run.n_turns_counted; both counts measured. "
         "Numerator = turns ISSUED after STOP_PERFORMANCE_TRACKING (README Tail Management: turns issued before "
         "the event stay in the window even if they finish later)")
# accuracy scorer's declared per-pass unit (corroborates 20,403 independently of the turn counter)
_units = []
for _, r in P[P.agentic].iterrows():
    pdir_ = d.loc[(d.submission_package == r.pkg) & (d.system == r.system) & (d.point == r.point), "pdir"].iloc[0]
    fp = pdir_ + "/accuracy_results.json"
    if os.path.exists(fp):
        perf = [a for a in jload(fp).get("accuracy_scores", []) if a.get("dataset_type") == "performance"]
        if perf:
            _units.append(perf[0].get("unit_samples"))
put("accuracy_unit_samples", {"values": sorted(set(_units)), "n_points": len(_units)}, "declared",
    source="accuracy_results.json accuracy_scores[performance].unit_samples")
# output length cap: share of windowed turns whose finish reason is 'length'
_cap = []
for _, r in P[P.agentic].iterrows():
    pdir_ = d.loc[(d.submission_package == r.pkg) & (d.system == r.system) & (d.point == r.point), "pdir"].iloc[0]
    fr_ = json.load(open(pdir_ + "/result_summary.json")).get("finish_reason_counts") or {}
    tot = sum(v for v in fr_.values() if isinstance(v, int))
    if tot:
        _cap.append(fr_.get("length", 0) / tot)
put("windowed_turns_ending_at_length_cap", {"n_points": len(_cap), "min": min(_cap), "median": statistics.median(_cap),
                                            "max": max(_cap)}, "derived",
    note="finish_reason_counts.length / all finish reasons, timed window; max_new_tokens 8192 on these points, so "
         "output percentiles are censored at the cap")

rack = [r for r in per_curve if r["rack_scale"]]
put("rack_curves_v1", {"n": len(rack), "multi_turn": sum(r["multi_turn"] for r in rack),
                       "drain_max": max(r["drain_max"] for r in rack),
                       "drain_min": min(r["drain_min"] for r in rack)}, "derived",
    filt=f"total accelerators >= {RACK_MIN_ACC} (analysis/rack_bound rule)",
    note="every v1.0 rack-scale curve is single-turn; drain is a multi-turn mechanism")
mn = [r for r in per_curve if r["multi_turn"] and r["multi_node"]]
put("multinode_multiturn_curves_drain", {
    "n_curves": len(mn), "n_points": sum(r["n_points"] for r in mn),
    "accelerators": sorted({r["total_accelerators"] for r in mn}), "nodes": sorted({r["nodes"] for r in mn}),
    "per_curve_range": [[r["sub"], r["total_accelerators"], r["nodes"], r["drain_min"], r["drain_max"], r["c_at_max"], r["c_range"][1]] for r in mn],
    "per_curve_range_columns": ["sub", "accelerators", "nodes", "drain_min", "drain_max", "c_at_max", "c_highest"],
    "max_at_highest_c": int(sum(r["c_at_max"] == r["c_range"][1] for r in mn)),
    "overall_min": min(r["drain_min"] for r in mn), "overall_max": max(r["drain_max"] for r in mn),
    "per_curve_max_range": [min(r["drain_max"] for r in mn), max(r["drain_max"] for r in mn)],
    "points_ge_0p20": int(sum(sum(s >= 0.20 for _, s in r["points"]) for r in mn)),
}, "derived", filt="multi-turn curves with CSV nodes > 1 (all on the largest MoE)")
mt = [r for r in per_curve if r["multi_turn"]]
put("multiturn_drain_summary", {
    "n_curves": len(mt), "n_points": int(len(A)),
    "point_min": float(A.drain_share.min()), "point_median": float(A.drain_share.median()),
    "point_max": float(A.drain_share.max()),
    "points_ge_0p20": int((A.drain_share >= 0.20).sum()),
    "points_ge_0p40": int((A.drain_share >= 0.40).sum()),
    "curves_max_ge_0p20": int(sum(r["drain_max"] >= 0.20 for r in mt)),
    "curves_spearman_positive": int(sum((r["spearman_c_vs_drain"] or 0) > 0 for r in mt)),
    "spearman_range": [min(r["spearman_c_vs_drain"] for r in mt), max(r["spearman_c_vs_drain"] for r in mt)],
    "single_server_c1024_rank_among_points": int((A.drain_share > float(k.drain_share)).sum()) + 1,
}, "derived")

# ---------------------------------------------------------------- Part C: workload
readme = open(RAW + INPUTS["agentic_readme"]).read()
rules = open(RAW + INPUTS["endpoints_rules"]).read()
m = re.search(r"official dataset\s+contains (\d+) trajectories", readme)
N_TRAJ = int(m.group(1))
put("dataset_trajectories", N_TRAJ, "declared", source=INPUTS["agentic_readme"] + " (Dataset Size)")
put("dataset_file_in_raw", bool(glob.glob(RAW + "**/*agentic*dataset*.jsonl", recursive=True)
                                 or glob.glob(RAW + "**/agentic_combined*.jsonl", recursive=True)), "count",
    note="the JSONL is an external download named in packages' docs/dataset.md; absent from data/raw")
# dataset file named by each multi-turn point's config and SHA declarations per curve
put("multiturn_dataset_basenames", A.ds_basename.fillna("none").value_counts().to_dict(), "count", n=int(len(A)),
    note="config.yaml datasets[type=performance].path basename; templated paths keep the template text")
sha_curves = {}
for cid, G in A.groupby("curve"):
    root = RAW + TREE + G.cohort.iloc[0] + "/" + [s for s in os.listdir(RAW + TREE + G.cohort.iloc[0])
                                                  if os.path.isdir(RAW + TREE + G.cohort.iloc[0] + "/" + s + "/" + G.pkg.iloc[0])][0] \
        + "/" + G.pkg.iloc[0]
    hit = False
    for dp, _, fs in os.walk(root):
        for f in fs:
            fp = os.path.join(dp, f)
            if os.path.getsize(fp) > 5_000_000:
                continue
            try:
                if DATASET_SHA_PREFIX in open(fp, errors="ignore").read():
                    hit = True
                    break
            except OSError:
                pass
        if hit:
            break
    sha_curves[cid] = hit
put("multiturn_curves_declaring_dataset_sha", {"n": sum(sha_curves.values()), "of": len(sha_curves),
                                               "per_curve": sha_curves}, "declared",
    note="package text contains the SHA-256 prefix " + DATASET_SHA_PREFIX + " anywhere (docs, src, point.yaml)")

# turns per dataset pass: full-run turns / (trajectories issued / 613)
A["passes"] = A.n_traj / N_TRAJ
assert (A.passes == A.passes.round()).all(), "num_trajectories_to_issue is a multiple of the dataset size"
A["turns_per_pass"] = A.full / A.passes
one = A[A.n_traj == N_TRAJ]
tpp_mode = int(one.full.mode().iloc[0])
put("turns_per_pass", {
    "single_pass_points": int(len(one)), "single_pass_full_run_turns_mode": tpp_mode,
    "single_pass_points_equal_mode": int((one.full == tpp_mode).sum()),
    "all_points_turns_per_pass_min": float(A.turns_per_pass.min()),
    "all_points_turns_per_pass_max": float(A.turns_per_pass.max()),
    "all_points_within_0p01pct_of_mode": int(((A.turns_per_pass - tpp_mode).abs() / tpp_mode < 1e-4).sum()),
    "n_points": int(len(A)),
}, "measured", note="full_run.n_turns_counted counts completed assistant turns; one dataset pass = 613 trajectories")
put("curves_with_single_pass_turn_count", {
    "n": int(A[(A.turns_per_pass - tpp_mode).abs() / tpp_mode < 1e-4].curve.nunique()), "of": int(A.curve.nunique()),
    "curves_without_sha_declaration_consistent": int(sum(
        1 for cid, hit in sha_curves.items() if not hit
        and ((A[A.curve == cid].turns_per_pass - tpp_mode).abs() / tpp_mode < 1e-4).all()))}, "derived",
    note="every multi-turn curve counts the same assistant turns per 613-trajectory pass, consistent with one "
         "dataset file across curves (a count match, not a hash match)")
put("mean_assistant_turns_per_session", tpp_mode / N_TRAJ, "derived",
    note="single-pass full-run turn count / 613 trajectories. Per-session distribution (median, p10, p90) "
         "is not stated in source: no per-trajectory turn counts are in data/raw")
put("passes_issued_per_point", {"min": int(A.passes.min()), "median": float(A.passes.median()),
                                "max": int(A.passes.max())}, "declared", n=int(len(A)),
    note="config.yaml agentic_inference.num_trajectories_to_issue / 613")

# output tokens per turn (generated by the served model, full run = all turns incl. drain)
osl = {}
for mdl, G in A.groupby("model"):
    osl[model_label[mdl]] = {
        "n_points": int(len(G)),
        "median_of_point_medians": float(G.osl_full_median.median()),
        "point_median_range": [float(G.osl_full_median.min()), float(G.osl_full_median.max())],
        "median_of_point_p90": float(G.osl_full_p90.median()),
        "point_p90_range": [float(G.osl_full_p90.min()), float(G.osl_full_p90.max())],
        "median_of_point_means": float(G.osl_full_avg.median()),
    }
put("output_tokens_per_turn_full_run", osl, "measured",
    note="result_summary output_sequence_lengths_full_run (all turns, drain included); generated tokens, so "
         "they describe model plus recipe, not the recorded dataset. Per-point median and p90 are the "
         "summary's own percentiles; the cross-point statistic is a median of those")

# input tokens per turn: only where measured (metrics_isl true), windowed turns only
I = A[A.isl_avg.notna() & (A.isl_avg > 0)]
isl = {}
for mdl, G in I.groupby("model"):
    isl[model_label[mdl]] = {
        "n_points": int(len(G)), "n_curves": int(G.curve.nunique()),
        "median_of_point_medians": float(G.isl_median.median()),
        "point_median_range": [float(G.isl_median.min()), float(G.isl_median.max())],
        "median_of_point_p90": float(G.isl_p90.median()),
        "point_p90_range": [float(G.isl_p90.min()), float(G.isl_p90.max())],
        "point_p10_range": [float(G.isl_p10.min()), float(G.isl_p10.max())],
        "min_turn": float(G.isl_min.min()), "max_turn": float(G.isl_max.max()),
    }
put("input_tokens_per_turn_windowed", {"n_points": int(len(I)), "of": int(len(A)),
                                       "n_curves": int(I.curve.nunique()), "by_model": isl}, "measured",
    note="result_summary input_sequence_lengths: client-tokenized, timed-window turns only (drain excluded). "
         "Each turn's input includes the prior conversation, so this is context length at the turn")
put("tool_delay_injected_points", {"true": int((A.tool_delay == True).sum()), "n": int(len(A))}, "declared",  # noqa: E712
    note="config.yaml inject_tool_delay; the per-row delay_seconds values live in the dataset file. "
         "Tool-delay distribution: not stated in source")
put("salt_enabled_points", {"true": int((A.salt == True).sum()), "n": int(len(A))}, "declared")  # noqa: E712
put("system_prompt_only_shared_prefix_rule",
    bool(re.search(r"only prefix two queries can share is the system prompt", rules)), "declared",
    source=INPUTS["endpoints_rules"],
    note="rule text; the system prompt's token share of input is not stated in source")
NOT_STATED = ["sessions: turns per session median, p10, p90 (only the mean is derivable)",
              "tool-delay distribution (delay_seconds values)",
              "share of input tokens that is the shared system prompt",
              "growth of context across turns within a session",
              "input length on 103 of 119 multi-turn points (metrics_isl false)"]
put("not_stated_in_source", NOT_STATED, "metadata",
    note="each needs the dataset JSONL or per-turn logs (events.jsonl), neither of which is in data/raw")
put("windowed_vs_full_output_mean_drift", {
    "ratio_full_over_windowed_mean_range": None}, "derived")
# windowed output mean vs full-run output mean on each multi-turn point (direction of drain bias)
wo = []
for _, r in A.iterrows():
    rs = json.load(open(d.loc[(d.submission_package == r.pkg) & (d.system == r.system) & (d.point == r.point), "pdir"].iloc[0]
                        + "/result_summary.json"))
    wo.append(r.osl_full_avg / rs["output_sequence_lengths"]["avg"])
A["full_over_windowed_osl"] = wo
R["windowed_vs_full_output_mean_drift"]["value"] = {
    "ratio_full_over_windowed_mean_range": [float(min(wo)), float(max(wo))],
    "points_full_gt_windowed": int(sum(x > 1 for x in wo)), "n": len(wo),
    "spearman_vs_drain_share": float(A.full_over_windowed_osl.corr(A.drain_share, method="spearman")),
}
R["windowed_vs_full_output_mean_drift"]["note"] = ("ratio > 1 means drained turns generate more tokens per turn "
                                                    "than timed turns; output side only, input not measured over the full run")

# ---------------------------------------------------------------- Part D: network path, non-loopback
NL = P[P.ep_kind != "loopback"]
put("nonloopback_points", int(len(NL)), "count", n=int(len(P)))
assert len(NL) == int(len(P)) - EP["endpoint_url_kinds_points"]["value"]["loopback"]
put("nonloopback_split_points", NL.ep_kind.value_counts().to_dict(), "count", n=int(len(NL)),
    filt="config.yaml endpoint_config.endpoints; rule as analysis/endpoints")
put("nonloopback_split_curves", NL.drop_duplicates(["curve", "ep_kind"]).ep_kind.value_counts().to_dict(), "count",
    n=int(NL.curve.nunique()))
H = NL[NL.ep_kind == "host address"]
put("host_address_classes_points", H.host_class.value_counts().to_dict(), "count", n=int(len(H)),
    note="private = Python ipaddress is_private (RFC 1918 etc.); addresses themselves not printed")
put("nonloopback_by_multiturn", {k_: NL[NL.agentic == (k_ == "multi-turn")].ep_kind.value_counts().to_dict()
                                 for k_ in ("multi-turn", "single-turn")}, "count", n=int(len(NL)))
put("nonloopback_by_nodes", {f"nodes={n}": G.ep_kind.value_counts().to_dict() for n, G in NL.groupby("nodes")},
    "count", n=int(len(NL)))
put("nonloopback_by_sub", {s: G.ep_kind.value_counts().to_dict() for s, G in NL.groupby("sub")}, "count",
    n=int(len(NL)), note="anonymized submitter labels, audit only")
# The address is templated, but every templated package declares where the client
# ran in docs/software_disclosure.md, section "Client and server (rules s2.1.1)". Parse it per point.
def _placement(pdir, conc):
    pk = pdir.split("/results/")[0]
    fp = pk + "/docs/software_disclosure.md"
    if not os.path.exists(fp):
        return "not stated in source"
    FILES_READ.append(fp)
    sec = open(fp).read().split("## Client and server")
    if len(sec) < 2:
        return "not stated in source"
    sec = sec[1].split("\n## ")[0]
    sents = re.split(r"(?<=\.)\s+", sec.replace("\n", " "))
    lab = "same node (declared)" if "Each point is one single-node job" in sec else None
    for s_ in sents:
        cs = {int(x) for x in re.findall(r"\bC(\d+)\b", s_)}
        rng = re.search(r"From C(\d+) to C(\d+)", s_)
        in_rng = bool(rng) and int(rng.group(1)) <= conc <= int(rng.group(2))
        if (conc in cs or in_rng) and re.search(r"second (GB300 )?node", s_):
            lab = "second node (declared)"
        elif conc in cs and "ran on the server node" in s_:
            lab = "same node (declared)"
    # Table form (cohort 2026-12-C0): "The Dynamo frontend runs on node N" and a table whose first column lists
    # the points (C16, C32, ...) and whose "Client node" column gives the client's node in the allocation.
    fe = re.search(r"frontend\s+runs on node (\d+)", sec.replace("\n", " "))
    hdr = [ln for ln in sec.splitlines() if ln.startswith("|") and "Client node" in ln]
    if lab is None and fe and len(hdr) == 1:
        cols = [c.strip() for c in hdr[0].strip("|").split("|")]
        ci = cols.index("Client node")
        for ln in sec.splitlines():
            cells = [c.strip() for c in ln.strip("|").split("|")]
            if len(cells) != len(cols) or not re.fullmatch(r"\d+", cells[ci]):
                continue
            if conc in {int(x) for x in re.findall(r"\bC(\d+)\b", cells[0])}:
                lab = ("same node (declared)" if int(cells[ci]) == int(fe.group(1))
                       else "second node (declared)")
    return lab or "not stated in source"


T = NL[NL.ep_kind == "templated (address set at launch)"]
tpl = collections.Counter()
tpl_by_pkg = collections.defaultdict(collections.Counter)
for _, r in T.iterrows():
    pdir_ = d.loc[(d.submission_package == r.pkg) & (d.system == r.system) & (d.point == r.point), "pdir"].iloc[0]
    lab = _placement(pdir_, int(r.c))
    tpl[lab] += 1
    tpl_by_pkg[r.cohort + "|" + r.pkg][lab] += 1
put("templated_declared_client_placement", dict(tpl), "declared", n=int(len(T)),
    source="each templated package's docs/software_disclosure.md, 'Client and server (rules s2.1.1)'",
    note="same node = client on the server node via the host "
         "network stack, no switch hops; second node = client on another node of the same job/rack over the "
         "cluster network. Declared text, not measured.")
put("templated_declared_client_placement_by_package", {k_: dict(v) for k_, v in tpl_by_pkg.items()}, "declared")
assert sum(tpl.values()) == len(T) and "not stated in source" not in tpl, tpl

# ---------------------------------------------------------------- Part E: direction of the drain bias
# Pre-registered in PREREG_drain_bias.md (sha256 in drain_bias_prereg_sha256). One code path for every point.
PREREG_E = os.path.join(HERE, "PREREG_drain_bias.md")
WHOLE_RUN_LATENCY_TOKENS = ("latency", "ttft", "tpot")


def _keys(o, p=""):
    if isinstance(o, dict):
        for k_, v in o.items():
            yield p + "." + k_
            yield from _keys(v, p + "." + k_)


E = []
fields_found = collections.Counter()
for _, r in d[d.agentic].iterrows():
    pdir_ = r.pdir
    rs = jload(pdir_ + "/result_summary.json")
    frb = rs["output_sequence_lengths_full_run"]
    acc = jload(pdir_ + "/accuracy_results.json")
    perf = [a for a in acc["accuracy_scores"] if a.get("dataset_name") == "performance"]
    assert len(perf) == 1, pdir_
    snap_p = pdir_ + "/metrics/final_snapshot.json"
    snap = {}
    if os.path.exists(snap_p):
        sj = jload(snap_p)
        snap = {m["name"]: m for m in sj["metrics"]}
        for nm in snap:
            fields_found["final_snapshot:" + nm] += 1
    # E2 search: any whole-run latency field in the result summary's full-run block or the accuracy file
    wr_lat = [k_ for k_ in list(_keys(frb)) + list(_keys(acc))
              if any(t in k_.split(".")[-1].lower() for t in WHOLE_RUN_LATENCY_TOKENS)]
    snap_series = [nm for nm, m in snap.items() if m.get("type") == "series"]
    E.append(dict(
        pkg=r.submission_package, system=r.system, point=r.point, c=int(r.concurrency),
        tps=float(rs["tps"]), osl_timed=float(rs["output_sequence_lengths"]["total"]),
        dur_timed_s=float(rs["duration_ns"]) / 1e9,
        osl_full=float(frb["output_sequence_lengths"]["total"]), turns_full=int(frb["n_turns_counted"]),
        dur_full_acc_s=float(perf[0]["duration_s"]),
        dur_full_snap_s=(float(snap["total_duration_ns"]["value"]) / 1e9 if "total_duration_ns" in snap else None),
        dur_tracked_snap_s=(float(snap["tracked_duration_ns"]["value"]) / 1e9 if "tracked_duration_ns" in snap else None),
        has_legacy_window=("legacy_loadgen_window_duration_ns" in snap),
        whole_run_latency_fields=wr_lat,
        snapshot_series_counts={nm: int(snap[nm]["count"]) for nm in snap_series},
        timed_turns=int(rs["n_samples_completed"]),
    ))
EB = pd.DataFrame(E)
EB = EB.merge(P[P.agentic][["pkg", "system", "point", "drain_share"]], on=["pkg", "system", "point"], how="left")
assert EB.drain_share.notna().all() and len(EB) == len(A)
# P1: timed tps = timed tokens / timed duration
p1 = float(((EB.osl_timed / EB.dur_timed_s - EB.tps).abs() / EB.tps).max())
# P2: accuracy duration = snapshot total duration; timed duration = snapshot tracked duration
both = EB[EB.dur_full_snap_s.notna()]
p2_full = float((both.dur_full_acc_s - both.dur_full_snap_s).abs().max())
p2_tracked = float((both.dur_timed_s - both.dur_tracked_snap_s).abs().max())
P2_OK = p2_full < 0.01 and p2_tracked < 0.01
# P3
p3 = bool(((EB.dur_full_acc_s >= EB.dur_timed_s) & (EB.osl_full >= EB.osl_timed)).all())
put("drain_bias_preconditions", {
    "P1_tps_eq_timed_tokens_over_timed_duration_max_rel_diff": p1, "P1_holds": p1 < 1e-6,
    "P2_points_with_snapshot": int(len(both)), "P2_max_abs_diff_accuracy_vs_snapshot_total_duration_s": p2_full,
    "P2_max_abs_diff_timed_vs_snapshot_tracked_duration_s": p2_tracked, "P2_holds": P2_OK,
    "P3_whole_run_duration_and_tokens_ge_timed": p3, "n_points": int(len(EB))},
    "derived", source="result_summary.json; accuracy_results.json (performance duration_s); metrics/final_snapshot.json",
    note="PREREG_drain_bias.md preconditions; P2 decides whether the 119-point accuracy duration is used")
assert p1 < 1e-6 and p3, "drain-bias precondition failed"
EU = EB if P2_OK else EB[EB.dur_full_snap_s.notna()]
dur_full = EU.dur_full_acc_s if P2_OK else EU.dur_full_snap_s
EU = EU.assign(W=(EU.osl_full / dur_full) / EU.tps, drain_time_share=1 - EU.dur_timed_s / dur_full)
put("drain_bias_throughput", {
    "n_points": int(len(EU)), "duration_source": ("accuracy_results.json performance duration_s" if P2_OK
                                                  else "final_snapshot.json total_duration_ns"),
    "points_W_below_1": int((EU.W < 1).sum()), "points_W_at_or_above_1": int((EU.W >= 1).sum()),
    "W_min": float(EU.W.min()), "W_median": float(EU.W.median()), "W_max": float(EU.W.max()),
    "H_E1_holds": bool((EU.W < 1).all()),
    "spearman_W_vs_drain_share": float(EU.W.corr(EU.drain_share, method="spearman")),
    "spearman_W_vs_concurrency": float(EU.W.corr(EU.c, method="spearman")),
    "untimed_time_share_min": float(EU.drain_time_share.min()),
    "untimed_time_share_median": float(EU.drain_time_share.median()),
    "untimed_time_share_max": float(EU.drain_time_share.max()),
    "W_at_repro_single_server_c1024": float(EU[(EU.pkg.str.contains("deepseek-v4_1-flash")) & (EU.c == 1024)
                                               & EU.system.str.contains("XD670")].W.iloc[0])},
    "derived", filt="W = (full-run output tokens / whole-run duration) / published tps; untimed time share = "
                    "1 - timed duration / whole-run duration",
    source="result_summary.json output_sequence_lengths_full_run.output_sequence_lengths.total, tps, duration_ns; "
           "accuracy_results.json performance duration_s",
    note="tokens and durations measured; W derived. Whole-run = timed window plus the untimed drain.")
put("drain_bias_interactivity", {
    "points_with_any_whole_run_latency_field": int(sum(bool(x) for x in EB.whole_run_latency_fields)),
    "whole_run_latency_fields_seen": sorted({f for x in EB.whole_run_latency_fields for f in x}),
    "snapshot_sample_latency_count_equals_timed_turns": int(sum(
        s.get("sample_latency_ns") == t for s, t in zip(EB.snapshot_series_counts, EB.timed_turns) if s)),
    "snapshot_sample_latency_count_below_full_run_turns": int(sum(
        s.get("sample_latency_ns", 0) < f for s, f in zip(EB.snapshot_series_counts, EB.turns_full) if s)),
    "points_with_snapshot": int(sum(bool(s) for s in EB.snapshot_series_counts)),
    "verdict": None},
    "metadata", note="E2: a whole-run interactivity needs summed turn latency over drain turns; this key records "
                     "whether any published field carries it (verdict set below)")
_e2 = R["drain_bias_interactivity"]["value"]
_e2["verdict"] = ("not established: no published field carries turn latency for drain turns; the final_snapshot "
                  "series cover the timed turns only" if _e2["points_with_any_whole_run_latency_field"] == 0
                  else "whole-run latency field present; see whole_run_latency_fields_seen")
put("drain_bias_window_inside_run", {
    "points_with_legacy_window_duration": int(EB.has_legacy_window.sum()),
    "steady_state_null_points": int(sum(jload(p + "/result_summary.json").get("steady_state") is None for p in d.pdir)),
    "n_points": int(len(d)),
    "verdict": "not established: no steady-state block and no time series; the legacy window gives a duration "
               "without the tokens or latencies inside it"},
    "metadata", note="E3 in PREREG_drain_bias.md")
put("drain_bias_prereg_sha256", sha256(PREREG_E), "metadata", source="analysis/session_workload/PREREG_drain_bias.md")

# ---------------------------------------------------------------- manifest
listing ="\n".join(sorted(set(os.path.relpath(f, RAW) for f in FILES_READ)))
man = dict(
    script=os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), script_sha256=sha256(os.path.abspath(__file__)),
    code_git_sha=None, code_git_note="folder is not a git repository; script_sha256 identifies the code",
    command="/usr/local/bin/python3 analysis.py", run_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    python=platform.python_version(), pyyaml=yaml.__version__, pandas=pd.__version__, platform=platform.platform(),
    seeds="none (deterministic counts and ratios; no sampling)",
    inputs={k_: dict(path=v, sha256=sha256(RAW + v)) for k_, v in INPUTS.items()},
    cross_checked_against={"analysis/endpoints/results.json": sha256(os.path.join(ANALYSIS, "endpoints/results.json"))},
    point_trees=dict(paths=[TREE], files_read=len(set(FILES_READ)),
                     files_read_listing_sha256=hashlib.sha256(listing.encode()).hexdigest()))
json.dump(dict(manifest=man, results=R), open(OUT, "w"), indent=1, default=str)
for k_, v in R.items():
    if k_ in ("drain_per_curve",):
        continue
    print(k_, "=", json.dumps(v["value"], default=str)[:400])
print("\nper-curve drain:")
for r in per_curve:
    print(f"  {r['sub']:6s} {r['model']:22s} acc={r['total_accelerators']} nodes={r['nodes']:2d} mt={r['multi_turn']!s:5s} "
          f"n={r['n_points']:2d} c={r['c_range']} drain {r['drain_min']:.3f}-{r['drain_max']:.3f} (max at c={r['c_at_max']}) "
          f"rho={r['spearman_c_vs_drain']}")

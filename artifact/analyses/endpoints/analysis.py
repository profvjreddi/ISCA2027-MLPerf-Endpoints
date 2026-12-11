#!/usr/bin/env python3
"""Section 4 unit: MLPerf Endpoints as the benchmark the four lessons call for (Table 2).

Reads only data/raw (read-only) and writes results.json next to this script.

Part A. Corpus: the 14 Endpoints v1.0 curves (137 points) in the public CSV, grouped by
        (cohort, submission package, system). One Table 2 row per curve.
Part B. Per-point declarations read from each point directory named by the CSV source_path:
        point.yaml (speculative decoding, nodes_used, model link, region), config.yaml
        (routing header, salt, tool delay, metrics_isl, endpoint URL), system_desc.json
        (disaggregation, accelerator memory and interconnect), accuracy_results.json
        (inline and SWE-bench / legacy accuracy), result_summary.json (steady_state block).
Part C. Rated power: each curve's results/<system>/system_power.json recomputed with the
        Tier-3 rule of the rules document (s4.5.2, s4.5.2.1, Appendix D), checked against the
        provisioned_power_kw the file states. Nothing here is measured.
Part D. Host-DRAM KV tier: host_cache_size declared in submitted source configs per curve.
Part E. Rule facts used in prose (minimum points, durations, accuracy-run counts, thresholds),
        parsed from the rules document and the agentic README, plus the timing / accuracy checks
        that apply them to the published points.
Part F. Checks of the labels and numbers drawn on figures/fig05_endpoints_architecture/fig5_endpoints_architecture
        (panel a only; the r1024 values of the cut panel b stay as keys).
Part G. Design-dimension cell (division, client scenario, status, workload type) of every point of both releases.
Part H. Metric clocks: which client record each published per-point metric is computed from,
        and the steady-state setting per workload type.

Hand-written content: the anonymization order rule, the dataset-name test for agentic vs
single-turn, the loopback address set, the regexes, and the default-TDP table copied from the
rules' Appendix D (re-parsed below and asserted). Every number is computed.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import glob
import hashlib
import json
import math
import os
import platform
import re
from datetime import datetime, timezone

import pandas as pd
import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
TREE = "endpoints/endpoints_results_v1.0/"
INPUTS = {
    "endpoints_v1.0_public": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "endpoints_v0.7_public": "endpoints/mlperf_endpoints_v0.7_public.csv",  # Part G only
    "endpoints_v1.0_system_power": "endpoints/endpoints_v1.0_system_power.json",
    "endpoints_rules": "endpoints/endpoints_policies_endpoints_rules.md",
    "agentic_readme": "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
    "workload_matrix": "hardware_specs/master_workload_pruning_matrix.csv",
}
SINGLE_TURN_DATASETS = {"deepseek_r1_eval", "mlperf_gpt_oss_performance"}
LOOPBACK_RE = re.compile(r"//(127(?:\.\d{1,3}){3}|localhost|\[::1\])(?:[:/]|$)")  # host in 127.0.0.0/8, localhost, or ::1
HEX40 = re.compile(r"\b[0-9a-f]{40}\b")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


R = {}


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
    with open(p) as f:
        return yaml.safe_load(f)


def jload(p):
    with open(p) as f:
        return json.load(f)


# ---------------------------------------------------------------- Part A: corpus
d = pd.read_csv(RAW + INPUTS["endpoints_v1.0_public"])
d["pdir"] = d.source_path.map(lambda s: os.path.dirname(RAW + s))
d["agentic"] = ~d.dataset.isin(SINGLE_TURN_DATASETS)
CURVE = ["cohort", "submission_package", "system"]
curves = d.groupby(CURVE, sort=True)
put("n_points", int(len(d)), "count", source=INPUTS["endpoints_v1.0_public"])
put("n_curves", int(curves.ngroups), "count", filt="group by (cohort, submission_package, system)")
put("points_by_cohort", d.cohort.value_counts().sort_index().to_dict(), "count")
put("curves_by_cohort", d.drop_duplicates(CURVE).cohort.value_counts().sort_index().to_dict(), "count")
put("n_submitters", int(d.submitter.nunique()), "count",
    note="submitter field as published; 'org' is the anonymous submitter label in the raw data")
put("models", sorted(d.model.unique().tolist()), "metadata")
put("n_models", int(d.model.nunique()), "count")
put("n_agentic_points", int(d.agentic.sum()), "count",
    filt="dataset not in " + str(sorted(SINGLE_TURN_DATASETS)))
put("n_single_turn_points", int((~d.agentic).sum()), "count")
put("n_agentic_curves", int(d[d.agentic].drop_duplicates(CURVE).shape[0]), "count")
put("divisions", d.division.value_counts().to_dict(), "count")
put("availability", d.availability.value_counts().to_dict(), "count")

# Anonymize submitters: order by (curves desc, first cohort, raw name) -> Sub-A, Sub-C, ...
sc = d.drop_duplicates(CURVE).groupby("submitter").agg(nc=("cohort", "size"), fc=("cohort", "min"))
order = sorted(sc.index, key=lambda s: (-sc.loc[s, "nc"], sc.loc[s, "fc"], s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
put("submitter_anonymization", ANON, "metadata",
    note="audit only; the paper prints the Sub-X labels. Order rule: most curves first, then earliest cohort, then name")
put("curves_by_anon_submitter", {ANON[s]: int(sc.loc[s, "nc"]) for s in order}, "count")

# Model size/type labels from raw text (no hand-typed sizes)
readme = open(RAW + INPUTS["agentic_readme"]).read()
model_rows = {}
for line in readme.splitlines():
    m = re.match(r"\|\s*(Kimi K3|Qwen3\.6-35B-A3B|DeepSeek-V4\.1-Flash)\s*\|\s*([^|]+)\|\s*([^|]+)\|", line)
    if m:
        model_rows[m.group(1)] = {"architecture": m.group(2).strip(), "parameters": m.group(3).strip()}
wm = pd.read_csv(RAW + INPUTS["workload_matrix"])
for wl in ["Endpoints Serving: DeepSeek-R1 671B", "Endpoints Serving: GPT-OSS-120B"]:
    r = wm[wm.Workload == wl].iloc[0]
    model_rows[wl] = {"reference_model": r.Reference_Model, "model_size": r.Model_Size}
put("model_size_sources", model_rows, "metadata",
    source=INPUTS["agentic_readme"] + " (Supported Models table); " + INPUTS["workload_matrix"])


def param_total(s):
    m = re.match(r"([\d.]+)\s*([BT])", s)
    return None if not m else float(m.group(1)) * (1000 if m.group(2) == "T" else 1)


qw = model_rows["Qwen3.6-35B-A3B"]["parameters"]
ds = model_rows["DeepSeek-V4.1-Flash"]["parameters"]
r1 = model_rows["Endpoints Serving: DeepSeek-R1 671B"]["model_size"]
go = model_rows["Endpoints Serving: GPT-OSS-120B"]["model_size"]
MODEL_LABEL = {
    "deepseek-r1": "%dB MoE, reasoning" % param_total(r1),
    "gpt-oss-120b": "%dB MoE" % param_total(go),
    "qwen3_6-35b-a3b": "%dB MoE (%dB active)" % (param_total(qw), param_total(qw.split("/")[1].strip())),
    "deepseek-v4_1-flash": "%dB MoE" % param_total(ds),
    "kimi-k3": "largest MoE",
}
put("model_labels", MODEL_LABEL, "metadata",
    note="Kimi size is printed in the agentic README (%s) but the authors' plan and the task bar it; "
         "the label stays 'largest MoE' pending an author decision" % model_rows["Kimi K3"]["parameters"])
put("kimi_largest_by_readme", param_total(model_rows["Kimi K3"]["parameters"]) >
    max(param_total(qw), param_total(ds), param_total(r1), param_total(go)), "derived",
    note="checks that the unnamed model is in fact the largest by total parameters in raw text")

# ---------------------------------------------------------------- Part B: per-point declarations
rows = []
for _, p in d.iterrows():
    pd_ = p.pdir
    py = yload(pd_ + "/point.yaml")
    cy = yload(pd_ + "/config.yaml") if os.path.exists(pd_ + "/config.yaml") else {}
    sd = jload(pd_ + "/system_desc.json")
    rs = jload(pd_ + "/result_summary.json")
    acc = jload(pd_ + "/accuracy_results.json") if os.path.exists(pd_ + "/accuracy_results.json") else {}
    ai = {}
    for dsx in cy.get("datasets", []) or []:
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
    nu = py.get("nodes_used")
    nodes_used = sum(x["nodes"] for x in nu) if nu else None
    acc_info = (sd.get("node_types") or [{}])[0].get("accelerator_info") or [{}]
    a0 = acc_info[0] if acc_info else {}
    scores = acc.get("accuracy_scores", [])
    inline = [s["score"] for s in scores if s.get("dataset_type") == "performance"]
    swe = [s["score"] for s in scores if s.get("dataset_name") == "swe_bench"]
    legacy_acc = [s for s in scores if s.get("dataset_type") == "accuracy" and s.get("dataset_name") != "swe_bench"]
    link = str(py.get("link_to_model") or "")
    rows.append(dict(
        cohort=p.cohort, pkg=p.submission_package, system=p.system, submitter=p.submitter, model=p.model,
        point=p.point, concurrency=int(p.concurrency), region=py.get("region"), agentic=bool(p.agentic),
        offline=((py.get("runtime_settings") or {}).get("load_pattern") == "max_throughput"),
        nodes=int(p.nodes), acc_per_node=(None if pd.isna(p.accelerators_per_node) else int(p.accelerators_per_node)),
        total_acc=(None if pd.isna(p.total_accelerators) else int(p.total_accelerators)),
        spec=bool(py.get("speculative_decoding")), nodes_used=nodes_used,
        model_precision=(None if py.get("model_precision") in (None, "") else str(py.get("model_precision"))),
        disagg=bool(sd.get("disaggregated")), disagg_raw=sd.get("disaggregated"), acc_mem=a0.get("accelerator_memory_capacity"),
        acc_memtype=a0.get("accelerator_memory_type"), acc_ic=a0.get("accelerator_interconnect"),
        host_proc=(sd.get("node_types") or [{}])[0].get("host_processor_model_name"),
        routing_headers=ai.get("routing_headers"), salt=ai.get("enable_salt"),
        tool_delay=ai.get("inject_tool_delay"), stop_on_first=ai.get("stop_issuing_on_first_user_complete"),
        metrics_isl=(cy.get("settings") or {}).get("metrics_isl"), ep_kind=ep_kind,
        link_rev=(HEX40.search(link).group(0) if HEX40.search(link) else None), link=link,
        inline=(inline[0] if inline else None), swe=swe, n_legacy_acc=len(legacy_acc),
        steady_state_rs=rs.get("steady_state"), steady_state_py=py.get("steady_state"),
        duration_s=float(p.duration_s), input_tokens_mean=float(p.input_tokens_mean),
        target_cohort=py.get("target_cohort"), seed_set=py.get("seed_set"),
        git_sha=rs.get("git_sha"),
        weight_dtype=(sd.get("weights") or {}).get("weight_dtype") if isinstance(sd.get("weights"), dict) else None,
        n_completed=rs.get("n_samples_completed"),
        n_turns_full=(rs.get("output_sequence_lengths_full_run") or {}).get("n_turns_counted"),
    ))
P = pd.DataFrame(rows)
CURVE_P = ["cohort", "pkg", "system"]  # CURVE with the P column names
A = P[P.agentic]
NA = int(len(A))
put("agentic_routing_header_points", int(A.routing_headers.map(lambda x: bool(x)).sum()), "count", n=NA,
    filt="config.yaml datasets[].agentic_inference.routing_headers non-empty")
put("agentic_routing_header_names", dict(collections.Counter(
    h for x in A.routing_headers if x for h in x)), "count", n=NA)
put("agentic_salt_points", int((A.salt == True).sum()), "count", n=NA)  # noqa: E712
put("agentic_tool_delay_points", int((A.tool_delay == True).sum()), "count", n=NA)  # noqa: E712
put("agentic_stop_on_first_false_points", int((A.stop_on_first == False).sum()), "count", n=NA)  # noqa: E712
isl_on = A[A.metrics_isl == True]  # noqa: E712
put("agentic_isl_measured_points", int(len(isl_on)), "count", n=NA, filt="config.yaml settings.metrics_isl == true")
put("agentic_isl_measured_curves", int(isl_on.drop_duplicates(["pkg", "system"]).shape[0]), "count",
    n=int(A.drop_duplicates(["pkg", "system"]).shape[0]))
put("agentic_isl_csv_nonzero_points", int((A.input_tokens_mean > 0).sum()), "count", n=NA,
    note="cross-check: public CSV input_tokens_mean > 0 (0.0 means not measured)")
put("agentic_isl_mean_range_tokens",
    [round(float(isl_on.input_tokens_mean.min()), 1), round(float(isl_on.input_tokens_mean.max()), 1)],
    "measured", n=int(len(isl_on)), note="client-tokenized mean input length per turn, per point")

put("endpoint_url_kinds_points", P.ep_kind.value_counts().to_dict(), "count", n=int(len(P)),
    filt="config.yaml endpoint_config.endpoints; loopback = host in 127.0.0.0/8, localhost or ::1")
put("endpoint_url_kinds_curves", P.drop_duplicates(["pkg", "system", "ep_kind"]).ep_kind.value_counts().to_dict(),
    "count", n=int(curves.ngroups))

# speculative decoding
put("spec_points", int(P.spec.sum()), "count", n=int(len(P)), filt="point.yaml speculative_decoding non-null")
sc_curve = P.groupby(["pkg", "system"]).spec.any()
put("spec_curves", int(sc_curve.sum()), "count", n=int(len(sc_curve)))

# disaggregation, trays, scale-up domain
multi = P[P.nodes > 1]
put("multitray_points", int(len(multi)), "count", n=int(len(P)), filt="CSV nodes > 1 (node = accelerator tray)")
put("multitray_disaggregated", int(multi.disagg.sum()), "count", n=int(len(multi)))
single = P[P.nodes == 1]
put("singletray_points", int(len(single)), "count", n=int(len(P)))
put("singletray_disaggregated", int(single.disagg.sum()), "count", n=int(len(single)))
dom = multi.acc_ic.fillna("").str.extract(r"NVL(\d+)")[0].astype(float)
put("multitray_scaleup_domain_sizes", sorted(set(int(x) for x in dom.dropna())), "count", n=int(len(multi)),
    filt="accelerator_interconnect in system_desc.json, digits after 'NVL'")
put("multitray_within_one_domain", int(((multi.total_acc <= dom) & dom.notna()).sum()), "count", n=int(len(multi)),
    filt="total accelerators <= scale-up domain size")
put("multitray_max_accelerators", int(multi.total_acc.max()), "count")
# which points state the two cluster declarations at all (system_desc.json)
accp = P[P.total_acc.notna() & (P.total_acc > 0)]
put("accelerator_points", int(len(accp)), "count", n=int(len(P)), filt="CSV total_accelerators > 0")
put("points_disaggregated_field_stated", int(P.disagg_raw.notna().sum()), "count", n=int(len(P)),
    filt="system_desc.json disaggregated is not null")
put("accelerator_points_disaggregated_field_stated", int(accp.disagg_raw.notna().sum()), "count", n=int(len(accp)))
put("accelerator_points_interconnect_stated", int(accp.acc_ic.map(lambda x: bool(x)).sum()), "count",
    n=int(len(accp)), filt="system_desc.json accelerator_interconnect non-empty")
put("accelerator_points_interconnect_names_domain", int(accp.acc_ic.fillna("").str.contains(r"NVL\d+").sum()),
    "count", n=int(len(accp)), filt="accelerator_interconnect text contains a domain size (NVL<digits>)")
put("non_accelerator_points", int(len(P) - len(accp)), "count", n=int(len(P)))
# per-point declared engagement
nu = P[P.nodes_used.notna()]
put("nodes_used_declared_points", int(len(nu)), "count", n=int(len(P)))
put("nodes_used_below_provisioned_points", int((nu.nodes_used < nu.nodes).sum()), "count", n=int(len(nu)))
vary = nu.groupby(["pkg", "system"]).nodes_used.nunique()
put("curves_nodes_used_varies", int((vary > 1).sum()), "count", n=int(len(vary)))

# rolling cohorts, pinned checkpoints
put("target_cohorts_declared", P.target_cohort.value_counts().to_dict(), "count", n=int(len(P)),
    note="target_cohort in point.yaml; labels, not release dates")
put("seed_sets", P.seed_set.value_counts().to_dict(), "count", n=int(len(P)))
# curves whose points name 2026-10-C1 as their target cohort
_tc = P.groupby(CURVE_P).target_cohort.agg(lambda x: "2026-10-C1" in set(x))
put("curves_target_cohort_2026_10_c1", int(_tc.sum()), "count", n=int(len(_tc)),
    filt="v1.0 curves with at least one point whose point.yaml target_cohort is 2026-10-C1",
    note="target_cohort is the cohort a point was prepared for; the published cohort is the folder (2026-11-C0/C1)")

# the client commit field. Rules s2.1.1: "The client logs the commit SHA used for the run".
put("result_summary_git_sha_null_points", int(P.git_sha.isna().sum()), "count", n=int(len(P)),
    filt="result_summary.json git_sha is null or absent",
    note="by submitter (Sub-X labels): " + json.dumps({ANON[k]: int(v) for k, v in
                                                     sorted(P[P.git_sha.isna()].submitter.value_counts().items())}))
put("result_summary_git_sha_distinct", int(P.git_sha.dropna().nunique()), "count", n=int(P.git_sha.notna().sum()),
    filt="distinct non-null git_sha values")

# weight precision in the system description, the field Inference reads.
_wd_none = P.weight_dtype.map(lambda v: v is None or (isinstance(v, float) and math.isnan(v))
                              or str(v).strip().lower() in ("", "unspecified"))
_wd = pd.DataFrame({"k": list(zip(*[P[c] for c in CURVE_P])), "none": _wd_none.values,
                    "null": P.weight_dtype.map(lambda v: v is None or (isinstance(v, float) and math.isnan(v))).values})
_wd_c = _wd.groupby("k").agg(none=("none", "all"), null=("null", "all"))
put("sysdesc_weight_dtype_unnamed_curves", int(_wd_c.none.sum()), "count", n=int(len(_wd_c)),
    filt="curves none of whose points' system_desc.json weights.weight_dtype names a precision (null, empty, or "
         "'unspecified')",
    note="null on %d curves, 'unspecified' on %d" % (int(_wd_c.null.sum()), int((_wd_c.none & ~_wd_c.null).sum())))

# share of issued turns inside the timed window, multi-turn points.
_ws = (A.n_completed / A.n_turns_full).where(A.n_turns_full.notna() & (A.n_turns_full > 0))
put("timed_window_turn_share", {"min": float(_ws.min()), "median": float(_ws.median()), "max": float(_ws.max()),
                                "points_with_share": int(_ws.notna().sum())}, "measured", n=NA,
    filt="multi-turn points; n_samples_completed / output_sequence_lengths_full_run.n_turns_counted in result_summary.json",
    note="the timed window ends when the first simulated user finishes; turns issued after it are not in the "
         "published metrics")
approved = set(re.findall(r"\(`([0-9a-f]{40})`", readme))
put("approved_agentic_checkpoint_revisions", len(approved), "count", source=INPUTS["agentic_readme"])
put("points_with_pinned_revision", int(P.link_rev.notna().sum()), "count", n=int(len(P)),
    filt="point.yaml link_to_model contains a 40-hex commit")
put("agentic_points_revision_in_approved_list", int(A.link_rev.isin(approved).sum()), "count", n=NA)
put("agentic_points_no_revision_in_link", int(A.link_rev.isna().sum()), "count", n=NA)

# timing: steady-state block present?
put("points_with_steady_state_block", int(P.steady_state_rs.map(lambda x: x is not None).sum() +
                                         0), "count", n=int(len(P)),
    filt="result_summary.json steady_state not null")
_ss = P[P.steady_state_rs.map(lambda x: isinstance(x, dict) and x.get("found") is True)]
put("single_turn_points_steady_state_found", int((~_ss.agentic).sum()), "count", n=int((~P.agentic).sum()),
    filt="single-turn points whose result_summary.json steady_state has found: true (a detected window published "
         "beside the whole-run statistics)")
put("single_turn_curves_steady_state_found", int(_ss[~_ss.agentic].groupby(["cohort", "pkg", "system"]).ngroups), "count",
    filt="curves of single_turn_points_steady_state_found")
put("result_summary_files_per_point", sorted(set(len(glob.glob(x + "/result_summary.json")) for x in d.pdir)), "count",
    n=int(len(d)), note="each point directory holds one run summary; no repeat runs are published")
put("points_with_steady_state_in_point_yaml", int(P.steady_state_py.map(lambda x: x is not None).sum()),
    "count", n=int(len(P)))

# ---------------------------------------------------------------- Part E: rules facts
rules = open(RAW + INPUTS["endpoints_rules"]).read()
m = re.search(r"\*MLPerf Endpoints Rules Task Force — (Version [^—]+)— (\d{4}-\d{2}-\d{2})\*", rules)
put("rules_version", {"version": m.group(1).strip(), "date": m.group(2)}, "metadata", source=INPUTS["endpoints_rules"])
m = re.search(r"\*\*v1\.0\*\* submission round opens on[\s>]+\*\*(\d{4}-\d{2}-\d{2})\*\*", rules)
put("rules_v1_open_date", m.group(1), "metadata")
m = re.search(r"minimum of \*\*(\d+) measurement points\*\*.*?Agentic benchmarks require \*\*(\d+) points\*\*", rules, re.S)
put("min_points", {"single_turn": int(m.group(1)), "agentic": int(m.group(2))}, "declared", source="rules s5.3")
dur = {}
for sec, lab in [("For Legacy LLM (non-agentic) benchmarks:", "single_turn"), ("For all Agentic benchmarks:", "agentic")]:
    blk = rules.split(sec)[1][:600]
    lo = int(re.search(r"\| 1–32 \(inclusive\) \| (\d+) seconds", blk).group(1))
    hi = int(re.search(r"\| Greater than 32 \| (\d+) seconds", blk).group(1))
    dur[lab] = {"c_le_32_s": lo, "c_gt_32_s": hi}
put("min_duration_rule_s", dur, "declared", source="rules s6.2 (marked example values, subject to ratification)")
m = re.search(r"\| Non-agentic \| \*\*(\d+)\*\*.*?\| Agentic \| \*\*(\d+)\*\*", rules, re.S)
put("accuracy_runs_required", {"single_turn": int(m.group(1)), "agentic": int(m.group(2))}, "declared", source="rules s4.3")
# every numbered heading; marker counted when TENTATIVE appears before the next heading,
# within 400 characters of the heading
heads = [(mm.start(), mm.group(1)) for mm in re.finditer(r"^#{2,6} ([\d.]*\d)\.?\s", rules, re.M)]
tent = []
for i, (pos, num) in enumerate(heads):
    nxt = heads[i + 1][0] if i + 1 < len(heads) else len(rules)
    if "TENTATIVE" in rules[pos:min(nxt, pos + 400)]:
        tent.append(num)
put("rules_sections_marked_tentative", sorted(tent, key=lambda s: [int(x) for x in s.split(".")]),
    "metadata", n=len(heads), note="all numbered headings scanned; list is complete, not a subset")
put("rules_sections_marked_tentative_count", len(tent), "count", n=len(heads))
put("rules_s6_work_in_progress", "WORK IN PROGRESS" in rules[rules.index("## 6. Run Requirements"):][:300], "metadata")
put("rules_s2_9_8_tolerance_wip", "WIP" in rules[rules.index("#### 2.9.8 Accuracy Gate"):][:200], "metadata")
# overhead fractions and Appendix D defaults, parsed
of = re.search(r"overhead_fraction = (0\.\d+)\s+liquid.*?= (0\.\d+)\s+air", rules, re.S)
F_LIQ, F_AIR = float(of.group(1)), float(of.group(2))
put("overhead_fraction", {"liquid": F_LIQ, "air": F_AIR}, "declared", source="rules s4.5.2 Power Model")
put("overhead_percent", {"liquid": round(100 * F_LIQ), "air": round(100 * F_AIR)}, "derived",
    note="overhead_fraction x 100 rounded to a whole percent, as printed in the Table I key")
put("air_over_liquid_rating_factor", (1 + F_AIR) / (1 + F_LIQ), "derived",
    note="identical components rated air vs liquid; ratio of (1+f)")
d3 = dict((k, int(v.replace(",", ""))) for k, v in re.findall(r"\| NVIDIA (GB300|B300|B200|GB200) \| ([\d,]+) W \|", rules))
arm = int(re.search(r"\| \*\*ARM\*\* \| ≤ 128 \| \*\*(\d+) W\*\*", rules).group(1))
pj = float(re.search(r"\*\*NVLink-based\*\* \| \*\*([\d.]+) pJ/bit\*\*", rules).group(1))
put("appendix_d_defaults_used", {"accelerator_W": d3, "arm_le128_W": arm, "nvlink_pJ_per_bit": pj}, "declared")

# agentic thresholds (README) and inline gate check
thr = {}
for metric in ["Inline accuracy", "SWE-bench accuracy"]:
    line = [l for l in readme.splitlines() if l.startswith("| " + metric)][0]
    vals = re.findall(r">= ([\d.]+)%", line)
    thr[metric] = dict(zip(["kimi-k3", "qwen3_6-35b-a3b", "deepseek-v4_1-flash"], [float(v) / 100 for v in vals]))
put("agentic_thresholds", thr, "declared", source=INPUTS["agentic_readme"] + " Accuracy table")
A = P[P.agentic].copy()
A["inline_thr"] = A.model.map(thr["Inline accuracy"])
put("agentic_points_with_inline_score", int(A.inline.notna().sum()), "count", n=int(len(A)))
put("agentic_points_inline_meets_threshold", int((A.inline >= A.inline_thr).sum()), "count", n=int(len(A)))
put("agentic_inline_margin_min", float((A.inline - A.inline_thr).min()), "derived", n=int(len(A)),
    note="smallest (inline score - threshold), fraction units")
swe_curve = A.groupby(["pkg", "system", "model"]).swe.sum()
sw = []
for (pkg, sysn, model), v in swe_curve.items():
    sw.append(dict(pkg=pkg, system=sysn, model=model, n_runs=len(v), mean=(sum(v) / len(v) if v else None),
                   threshold=thr["SWE-bench accuracy"][model]))
sw = pd.DataFrame(sw)
put("agentic_curves_swe_runs", sw.n_runs.value_counts().to_dict(), "count", n=int(len(sw)),
    filt="swe_bench entries in accuracy_results.json across a curve's points")
put("agentic_curves_swe_mean_meets_threshold", int((sw["mean"] >= sw.threshold).sum()), "count", n=int(len(sw)))
put("swe_tasks_per_run", sorted(set(int(s["unit_samples"]) for pdir in d[d.agentic].pdir for s in
                                    jload(pdir + "/accuracy_results.json")["accuracy_scores"]
                                    if s.get("dataset_name") == "swe_bench")), "count")
st = P[~P.agentic]
put("single_turn_points_with_accuracy_run", int((st.n_legacy_acc > 0).sum()), "count", n=int(len(st)))
put("single_turn_accuracy_points_per_curve", st[st.n_legacy_acc > 0].groupby(["pkg"]).size().to_dict(), "count")

# duration rule applied to published points (whole-run duration from CSV)
def need(r):
    k = dur["agentic" if r.agentic else "single_turn"]
    return k["c_le_32_s"] if r.concurrency <= 32 else k["c_gt_32_s"]


P["min_dur"] = P.apply(need, axis=1)
put("points_meeting_min_duration", int((P.duration_s >= P.min_dur).sum()), "derived", n=int(len(P)),
    note="CSV duration_s (timed window) against the s6.2 example minimums; s6.2 is marked work in progress")
put("points_below_min_duration_by_curve",
    {ANON[s] + "|" + k: int(v) for (s, k), v in
     P[P.duration_s < P.min_dur].groupby(["submitter", "pkg"]).size().items()}, "count")
put("points_per_curve_range", [int(P.groupby(["pkg", "system"]).size().min()),
                               int(P.groupby(["pkg", "system"]).size().max())], "count")
cminc = P.groupby(["pkg", "system"]).concurrency.min()
put("min_concurrency_per_curve", {"min": int(cminc.min()), "max": int(cminc.max()),
                                  "curves_with_concurrency_1": int((cminc == 1).sum())},
    "count", n=int(len(cminc)), note="lowest concurrency point of each curve; range across curves")
put("regions_declared", P.region.value_counts().to_dict(), "count", n=int(len(P)))

# ---------------------------------------------------------------- Part C: rated power
def rated_kw(sp):
    """Tier-3 rule, rules s4.5.2 and s4.5.2.1. Returns (kw, method_label)."""
    f = F_LIQ if sp["cooling"] == "liquid" else F_AIR
    tot = 0.0
    labs = []
    for ns in sp["node_sets"]:
        n = ns["nodes_provisioned"]
        if ns["power_method"] == "node_scaling":
            tot += ns["published_power"]["value_kw"] * 1000 * n / ns["nodes_in_published_rack"]
            labs.append("rack scaling")
            continue
        c = ns["components"]
        srcs = []

        def comp(x, kind):
            t = x.get("tdp_per_unit")
            if t and t.get("value_w") is not None:
                srcs.append(t.get("source_type"))
                return float(t["value_w"])
            mdl = x.get("model", "")
            if kind == "cpu" and ("Grace" in mdl or "Arm" in mdl or "ARM" in mdl):
                srcs.append("mlc_default")
                return float(arm)
            for k in sorted(d3, key=len, reverse=True):
                if kind == "acc" and k in mdl:
                    srcs.append("mlc_default")
                    return float(d3[k])
            raise ValueError("no TDP for " + mdl)
        cpu = c["cpu"]["count_per_node"] * comp(c["cpu"], "cpu")
        acc = c["accelerator"]["count_per_node"] * (comp(c["accelerator"], "acc") if c["accelerator"]["count_per_node"] else 0.0)
        su = c.get("scale_up_network") or {}
        suw = su["aggregate_bandwidth_tbps"] * 8 * su["energy_per_bit_pj"]["value_pj"] if su.get("method") == "bandwidth_estimate" else 0.0
        tot += (cpu + acc + suw) * n * (1 + f)
        labs.append("component sum, " + ("default TDPs" if all(s == "mlc_default" for s in srcs)
                                          else "submitter-cited TDPs" if "mlc_default" not in srcs
                                          else "mixed cited/default TDPs"))
    return tot / 1000, "; ".join(sorted(set(labs)))


table = []
for (coh, pkg, sysn), g in curves:
    pdirs = g.pdir.tolist()
    spf = glob.glob(os.path.join(os.path.dirname(os.path.dirname(pdirs[0])), "system_power.json"))
    assert len(spf) == 1, spf
    sp = jload(spf[0])
    kw_raw, meth = rated_kw(sp)
    kw = round(kw_raw, 2)
    stated = sp.get("provisioned_power_kw")
    pp = P[(P.pkg == pkg) & (P.system == sysn)]
    sub = g.submitter.iloc[0]
    a = pp.iloc[0]
    if a.acc_per_node in (None, 0) or pd.isna(a.acc_per_node) or a.acc_mem is None:
        acls = "CPU only (%s)" % ("2 sockets" if "2S" in sysn else "host")
    else:
        dm = re.search(r"NVL(\d+)", str(a.acc_ic))
        acls = "%s %s, %d per %s" % (a.acc_mem.replace(" ", "~"), a.acc_memtype, a.acc_per_node,
                                     "tray, %s-way domain" % dm.group(1) if dm else "server")
    ns = pp.nodes_used.dropna()
    table.append(dict(
        cohort=coh, submitter_raw=sub, sub=ANON[sub], package=pkg, model=g.model.iloc[0],
        model_label=MODEL_LABEL[g.model.iloc[0]], workload=("multi-turn tool use" if a.agentic else "single-turn"),
        accel_class=acls, accel_model_raw=(g.accelerator_model.fillna("").iloc[0]), trays=int(g.nodes.max()), accelerators=(0 if pd.isna(g.total_accelerators.max()) else int(g.total_accelerators.max())),
        trays_used_range=([int(ns.min()), int(ns.max())] if len(ns) else None),
        disagg_points=int(pp.disagg.sum()), spec_points=int(pp.spec.sum()), points=int(len(g)),
        cmin=int(pp[~pp.offline].concurrency.min()), cmax=int(pp[~pp.offline].concurrency.max()),
        offline_points=int(pp.offline.sum()),  # load_pattern max_throughput: issues the whole dataset, so its
        # "concurrency" (6,396 = dataset size) is not a concurrency level and stays out of cmin and cmax
        isl_points=int((pp.metrics_isl == True).sum()) if a.agentic else None,  # noqa: E712
        power_method=meth, cooling=sp["cooling"], rated_kw=kw, rated_kw_unrounded=kw_raw, stated_kw=stated,
        mlc_estimated_tag=sp.get("mlc_estimated_power"),
        rated_kw_per_tray=round(kw_raw / g.nodes.max(), 3),
        rack_trays=(sp["node_sets"][0]["nodes_in_published_rack"] if meth == "rack scaling" and len(sp["node_sets"]) == 1 else None),
        rack_kw=(sp["node_sets"][0]["published_power"]["value_kw"] if meth == "rack scaling" and len(sp["node_sets"]) == 1 else None),
        host_kv_tier=None,
    ))
T = pd.DataFrame(table)
# One class per (memory type, accelerators per node, domain). Submitters can state the capacity of one accelerator
# differently (cohort 2026-12-C0: 192 GB on bare-metal servers, 191 GB on a virtualized instance of the same
# accelerator), so classes that differ only in the stated capacity merge, and the capacity prints as a range.
_cap_re = re.compile(r"^([\d.]+)~GB (.*)$")
_caps = {}
for _c in T.accel_class:
    _m = _cap_re.match(_c)
    if _m:
        _caps.setdefault(_m.group(2), set()).add(float(_m.group(1)))


def _merged_class(c):
    m = _cap_re.match(c)
    if not m or len(_caps[m.group(2)]) == 1:
        return c
    lo, hi = min(_caps[m.group(2)]), max(_caps[m.group(2)])
    return "%g--%g~GB %s" % (lo, hi, m.group(2))


# merge only variants of one accelerator: the raw model names of a merged class agree in all but their last word
# (e.g. a bare-metal and a virtual-function listing of the same part)
_capkey = T.accel_class.map(lambda c: _cap_re.match(c).group(2) if _cap_re.match(c) else None)
for _k, _v in _caps.items():
    if len(_v) > 1:
        _names = set(T.accel_model_raw[_capkey == _k])
        assert all(" " in n for n in _names) and len({n.rsplit(" ", 1)[0] for n in _names}) == 1, (_k, _names)
T["accel_class"] = T.accel_class.map(_merged_class)
T = T.drop(columns="accel_model_raw")  # used only by the guard above
put("accel_classes_merged_on_capacity", {k: sorted(v) for k, v in _caps.items() if len(v) > 1}, "metadata",
    note="classes equal in memory type, accelerators per node and domain, differing only in stated capacity (GB)")
# Ledger row 1: each curve covers one model, so no curve compares models; models carry 1 or 4 curves
put("models_per_curve", sorted({int(g.model.nunique()) for _, g in curves}), "count", n=int(len(T)),
    note="distinct models on one curve, over all curves")
put("curves_per_model", {k: int(v) for k, v in T.model_label.value_counts().sort_index().items()}, "count",
    n=int(len(T)))
put("rated_kw_recompute_mismatch", int(((T.stated_kw.notna()) & ((T.stated_kw - T.rated_kw).abs() > 0.011)).sum()),
    "count", n=int(T.stated_kw.notna().sum()), note="descriptors stating provisioned_power_kw that differ from the rule recompute")
put("power_methods_by_curve", T.power_method.value_counts().to_dict(), "count", n=int(len(T)))
put("measured_power_curves", 0 if not any("measured" in m for m in T.power_method) else None, "count", n=int(len(T)),
    note="no system_power.json carries a measured value; no per-point power file exists")
per_point_power_files = glob.glob(RAW + TREE + "**/r*/*power*", recursive=True)
put("per_point_power_files", len(per_point_power_files), "count", filt="files matching *power* inside point dirs")
put("rated_kw_range", [float(T.rated_kw.min()), float(T.rated_kw.max())], "rated", n=int(len(T)))
put("curves_without_stated_kw", int(T.stated_kw.isna().sum()), "count", n=int(len(T)),
    note="descriptor leaves provisioned_power_kw empty; value here is the rule recompute")
# for artifact/numbers. Sec. IV-E prints both counts ("stated by the submitter for 7 curves and computed
# from the declared components for the other 7"); this stores the stated count so each printed number is one value.
put("curves_with_stated_kw", int(T.stated_kw.notna().sum()), "count", n=int(len(T)),
    note="descriptor states provisioned_power_kw; complement of curves_without_stated_kw")
_rs = T.power_method == "rack scaling"
put("curves_rating_by_path", {"rack_scaling": int(_rs.sum()), "component_sum": int((~_rs).sum()),
                              "component_sum_total_stated": int((~_rs & T.stated_kw.notna()).sum())}, "count",
    n=int(len(T)), note="rating path per curve (system_power.json power_method); component_sum_total_stated = component-sum "
                        "curves whose descriptor also states the summed provisioned_power_kw")
tray = T[T.accel_class.str.contains("HBM3e, 4 per tray")]
cs = sorted(set(tray[tray.power_method.str.startswith("component")].rated_kw_per_tray))
ns_ = sorted(set(tray[tray.power_method == "rack scaling"].rated_kw_per_tray))
put("same_tray_rated_kw", {"component_sum": cs, "rack_scaling": ns_}, "rated",
    note="288 GB HBM3e 4-accelerator tray, per tray")
# ratio for the pair the prose names: default-TDP component-sum tray over rack-scaling tray,
# both per-tray values unrounded
dflt = tray[tray.power_method == "component sum, default TDPs"]
rs = tray[tray.power_method == "rack scaling"]
dflt_kw = sorted(set((dflt.rated_kw_unrounded / dflt.trays).round(4)))
rs_kw = sorted(set((rs.rated_kw_unrounded / rs.trays).round(4)))
assert len(dflt_kw) == 1 and len(rs_kw) == 1, (dflt_kw, rs_kw)
put("same_tray_component_over_rack_scaling", dflt_kw[0] / rs_kw[0], "derived",
    note="component sum with default TDPs (%.4f kW/tray) over rack scaling (%.4f kW/tray)" % (dflt_kw[0], rs_kw[0]))
put("same_tray_pair_kw", {"component_sum_default_tdp": dflt_kw[0], "rack_scaling": rs_kw[0]}, "rated")
iA = T[T.accel_class.str.contains("HBM4")].rated_kw.idxmax()
iB = T[T.accel_class.str.contains("HBM3e, 4 per tray")].rated_kw.idxmax()
put("largest_rated", {"hbm4_48acc_kw": float(T.rated_kw[iA]), "hbm3e_72acc_kw": float(T.rated_kw[iB]),
                      "hbm4_acc": int(T.accelerators[iA]), "hbm3e_acc": int(T.accelerators[iB]),
                      "hbm4_method": T.power_method[iA], "hbm3e_method": T.power_method[iB],
                      "hbm4_trays": int(T.trays[iA]), "hbm4_rack_trays": int(T.rack_trays[iA]),
                      "hbm4_rack_kw": float(T.rack_kw[iA]), "hbm3e_trays": int(T.trays[iB])}, "rated",
    note="the two ratings come from different Tier-3 methods; not a like-for-like hardware comparison. "
         "The HBM4 rating is rack scaling of hbm4_trays out of an hbm4_rack_trays-tray rack rated hbm4_rack_kw, "
         "so the 48-accelerator system is part of a rack, not a full rack")
# per-point denominator (s4.5.3): curves whose point_power_kw varies with nodes_used
put("curves_point_power_varies", int(sum(1 for r in table if r["trays_used_range"] and r["trays_used_range"][0] != r["trays_used_range"][1])),
    "count", n=int(len(T)), note="rules s4.5.3 point_power_kw = provisioned x (Y/N); varies only where nodes_used varies")

# ---------------------------------------------------------------- Part D: host-DRAM KV tier
hk = []
for (coh, pkg, sysn), g in curves:
    pk_root = g.pdir.iloc[0].split("/results/")[0]  # .../<pkg>
    assert os.path.basename(pk_root) == pkg, pk_root
    vals = []
    distinct = {}
    for f in glob.glob(pk_root + "/src/**/*", recursive=True):
        if os.path.isfile(f) and f.endswith((".yaml", ".yml", ".json", ".sh", ".py")):
            try:
                raw = open(f, "rb").read()
            except OSError:
                continue
            fv = [int(v) for v in re.findall(r"host_cache_size:\s*(\d+)", raw.decode("utf-8", "ignore"))]
            vals += fv
            if fv:
                distinct[hashlib.sha256(raw).hexdigest()] = max(fv)
    hk.append(dict(pkg=pkg, system=sysn, n_settings=len(vals), n_distinct_files=len(distinct),
                   n_distinct_files_positive=sum(1 for v in distinct.values() if v > 0),
                   gib_positive=sorted(set(round(v / 2 ** 30, 1) for v in vals if v > 0)),
                   any_positive=any(v > 0 for v in vals), any_zero=any(v == 0 for v in vals)))
    T.loc[(T.package == pkg), "host_kv_tier"] = "yes" if any(v > 0 for v in vals) else "none declared"
HK = pd.DataFrame(hk)
put("curves_declaring_host_kv_tier", int(HK.any_positive.sum()), "count", n=int(len(HK)),
    filt="host_cache_size > 0 in any submitted src config of the curve's package")
put("host_kv_tier_gib_values", sorted(set(x for v in HK.gib_positive for x in v)), "count")
put("host_kv_tier_models", sorted(set(T[T.host_kv_tier == "yes"].model)), "metadata")
put("host_kv_distinct_config_files", {"with_setting": int(HK.n_distinct_files.sum()),
                                     "with_positive_tier": int(HK.n_distinct_files_positive.sum())}, "count",
    filt="distinct file contents (SHA-256) under each package's src/ that set host_cache_size; positive = max setting > 0")
put("curves_with_host_kv_zero_settings_too", int((HK.any_positive & HK.any_zero).sum()), "count", n=int(HK.any_positive.sum()),
    note="configs do not map one-to-one to published points")

# concentration (stated neutrally)
acc_cls = T.accel_class.value_counts().to_dict()
put("curves_by_accelerator_class", acc_cls, "count", n=int(len(T)))
dom72 = T.accel_class.str.contains("72-way domain")
put("corpus_concentration", {
    "curves_on_72way_domain_accelerators": int(dom72.sum()),
    "distinct_72way_domain_accelerator_classes": int(T[dom72].accel_class.nunique()),
    "curves_cpu_only": int(T.accel_class.str.startswith("CPU").sum()),
    "curves_other_accelerator": int((~dom72 & ~T.accel_class.str.startswith("CPU")).sum()),
    "curves_top_submitter": int(T["sub"].value_counts().max()),
    "top_submitter": str(T["sub"].value_counts().idxmax()),
    "n_curves": int(len(T)),
}, "count", n=int(len(T)), note="accelerator class as in Table 2 (Acc-1, Acc-2 are the two 72-way-domain classes); submitter anonymized")

# ---------------------------------------------------------------- Part F: Fig. 5 label checks
fig_checks = {}
fig_checks["two_week_cohort_in_raw"] = any(
    re.search(r"two[- ]week|biweekly|every two weeks|14 days", open(RAW + p).read(), re.I)
    for p in [INPUTS["endpoints_rules"], INPUTS["agentic_readme"], "endpoints/endpoints_repo_README.md"])
fig_checks["max_points_per_curve"] = int(P.groupby(["pkg", "system"]).size().max())
fig_checks["min_points_rule_agentic"] = R["min_points"]["value"]["agentic"]
kr = glob.glob(RAW + TREE + "2026-11-C1/Krai/*/results/*/deepseek-v4_1-flash/r1024")[0]
krs = jload(kr + "/result_summary.json")
kra = jload(kr + "/accuracy_results.json")["accuracy_scores"][0]
fig_checks["krai_r1024_timed_h"] = krs["duration_ns"] / 3.6e12
fig_checks["krai_r1024_timed_turns"] = krs["n_samples_completed"]
fig_checks["krai_r1024_full_turns"] = krs["output_sequence_lengths_full_run"]["n_turns_counted"]
fig_checks["krai_r1024_full_h"] = kra["duration_s"] / 3600
fig_checks["krai_r1024_inline_score"] = kra["score"]
fig_checks["krai_r1024_drain_turns"] = fig_checks["krai_r1024_full_turns"] - fig_checks["krai_r1024_timed_turns"]
fig_checks["krai_r1024_drain_share"] = fig_checks["krai_r1024_drain_turns"] / fig_checks["krai_r1024_full_turns"]
fig_checks["krai_r1024_endpoint_kind"] = P[(P.submitter == "Krai") & (P.concurrency == 1024)].ep_kind.iloc[0]
fig_checks["session_header_names"] = R["agentic_routing_header_names"]["value"]
# declared configuration of the drawn point (caption: "eight-accelerator server", "concurrency of 1,024";
# axis label "8-acc. HBM3e server, C=1,024"); read from the point's own point.yaml and system_desc.json
kpy = yload(kr + "/point.yaml")
ksd = jload(kr + "/system_desc.json")
k_nodes = sum(int(nt["number_of_nodes"]) for nt in ksd["node_types"])
k_acc = sum(int(nt["number_of_nodes"]) * sum(int(a["accelerators_per_node"]) for a in nt["accelerator_info"])
            for nt in ksd["node_types"])
k_mem = sorted({a["accelerator_memory_type"] for nt in ksd["node_types"] for a in nt["accelerator_info"]})
fig_checks["krai_r1024_concurrency"] = int(kpy["concurrency"])
fig_checks["krai_r1024_total_accelerators"] = k_acc
fig_checks["krai_r1024_nodes"] = k_nodes
fig_checks["krai_r1024_accelerator_memory_type"] = k_mem
# the seconds printed on panel (b): timed window and post-stop drain
fig_checks["krai_r1024_timed_s"] = krs["duration_ns"] / 1e9
fig_checks["krai_r1024_full_s"] = kra["duration_s"]
fig_checks["krai_r1024_drain_s"] = kra["duration_s"] - krs["duration_ns"] / 1e9
_svg =open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "figures", "fig05_endpoints_architecture", "fig5_endpoints_architecture.svg")).read()
fig_checks["svg_mentions_two_week"] = bool(re.search(r"two[- ]week", _svg, re.I))
fig_checks["svg_points_label"] = "%d\u2013%d points per curve" % (R["points_per_curve_range"]["value"][0], R["points_per_curve_range"]["value"][1])
# the figure stacks Inference (a) over Endpoints (b) and draws no number, so the points-per-curve label
# must be absent; the panel labels below must be present, with no en or em dash.
fig_checks["svg_points_label_absent_variant_c"] = fig_checks["svg_points_label"] not in _svg
import xml.etree.ElementTree as _ET
_svg_txt = "".join(_ET.fromstring(_svg).itertext())
_vc = ["MLPerf Inference", "MLPerf Endpoints", "one server (SUT)", "LoadGen (DRAM)", "timer here", "model on",
       "accelerators", "client + network +", "untimed", "timed path (in-host only)", "load client", "HTTP turns",
       "streamed", "service (SUT)", "router", "workers", "KV cache", "tiers",
       "timed path (client, network, router, workers, KV cache)"]
fig_checks["svg_variant_c_labels"] = _vc
fig_checks["svg_variant_c_labels_present"] = {k: (k in _svg_txt) for k in _vc}
fig_checks["svg_no_en_or_em_dash"] = ("\u2013" not in _svg_txt) and ("\u2014" not in _svg_txt)
assert all(fig_checks["svg_variant_c_labels_present"].values()), fig_checks["svg_variant_c_labels_present"]
assert fig_checks["svg_points_label_absent_variant_c"] and fig_checks["svg_no_en_or_em_dash"]
# labels the figure script prints, rebuilt from the keys above and searched for in the SVG text.
# panel (b) now labels the timed window and the drain in hours and states the drain
# share and the accuracy as text, so the check rebuilds those strings (was seconds, "15,519.7 s)").
_lab = {
    "axis": "%d-acc. %s server, C=%s" % (k_acc, k_mem[0], format(fig_checks["krai_r1024_concurrency"], ",")),
    "timed_h": "Timed window, %s h" % format(fig_checks["krai_r1024_timed_s"] / 3600, ".2f"),
    "drain_h": "%s h" % format(fig_checks["krai_r1024_drain_s"] / 3600, ".2f"),
    "drain_share": "%s%% of all turns" % format(100 * fig_checks["krai_r1024_drain_share"], ".1f"),
    "inline_acc": "timed and untimed, %s%%" % format(100 * fig_checks["krai_r1024_inline_score"], ".1f"),
}
fig_checks["svg_r1024_labels"] = _lab
# panel (b) is cut, so these labels must no longer be drawn (was: each one present)
fig_checks["svg_r1024_labels_absent_panel_b_cut"] = {k: v not in _svg for k, v in _lab.items()}
put("fig5_label_checks", fig_checks, "derived", source="figures/fig5_endpoints_architecture.{svg,png} labels vs raw",
    note="krai_r1024_concurrency (point.yaml), krai_r1024_total_accelerators, krai_r1024_nodes and "
    "krai_r1024_accelerator_memory_type (system_desc.json) are declared, not measured; timed/full/drain "
    "seconds are measured durations and their difference")

# ---------------------------------------------------------------- Table 2 rows
T = T.sort_values(["sub", "cohort", "model", "accel_class"]).reset_index(drop=True)
put("table2_rows", T.drop(columns=["submitter_raw"]).to_dict(orient="records"), "mixed",
    n=int(len(T)), note="rated_kw is rated (Tier-3 rule); points/flags are counts of published declarations")
# Highest concurrency per curve at the two ends of system size (Sec. IV-B): the CPU-only curve, and the curve
# with the largest highest concurrency, with its accelerator count (replaces row-index keys into table2_rows).
_cpu = T[T.accel_class.str.startswith("CPU")]
assert len(_cpu) == 1, len(_cpu)
_top = T.loc[T.cmax.idxmax()]
assert (T.cmax == _top.cmax).sum() == 1
put("cmax_range_per_curve", {"cpu_only_cmax": int(_cpu.cmax.iloc[0]), "max_cmax": int(_top.cmax),
                             "max_cmax_accelerators": int(_top.accelerators)}, "measured",
    note="cmax is the highest concurrency among a curve's published concurrency-pattern points (table2_rows cmax); Offline points excluded")
put("table2_submitter_raw_for_audit", dict(zip(T.package + "|" + T.cohort, T.submitter_raw)), "metadata",
    note="audit only; never printed")

# ---------------------------------------------------------------- public model names, hardware descriptors
#: name the models by their public names and describe hardware by technology, never by vendor or
# product. Model names are read from the raw text: the multi-turn README's Supported Models table (row names) and
# the workload matrix (reference model / workload strings). The short form is the display name in Table I and
# Figs. 6 and 7 (constructed: the public name with the size suffix dropped where the README row adds one).
R1_NAME = model_rows["Endpoints Serving: DeepSeek-R1 671B"]["reference_model"].split(" (")[0]
GO_NAME = "Endpoints Serving: GPT-OSS-120B".split(": ")[1]
MODEL_PUBLIC = {
    "qwen3_6-35b-a3b": ("Qwen3.6-35B-A3B", "Qwen3.6", "README Supported Models row 'Qwen3.6-35B-A3B'"),
    "deepseek-v4_1-flash": ("DeepSeek-V4.1-Flash", "DeepSeek-V4.1", "README Supported Models row 'DeepSeek-V4.1-Flash'"),
    "kimi-k3": ("Kimi K3", "Kimi K3", "README Supported Models row 'Kimi K3'"),
    "deepseek-r1": (R1_NAME, R1_NAME, "workload matrix Reference_Model 'DeepSeek-R1 (671B MoE)'"),
    "gpt-oss-120b": (GO_NAME, "GPT-OSS", "workload matrix Workload 'Endpoints Serving: GPT-OSS-120B'"),
}
assert set(MODEL_PUBLIC) == set(MODEL_LABEL) == set(T.model), (set(MODEL_PUBLIC), set(T.model))
for mid, (pub, short, _) in MODEL_PUBLIC.items():
    assert pub in model_rows or any(pub in str(v) or pub in k for k, v in model_rows.items()), (mid, pub)
    # the raw id is the public name lowercased with '.' written '_' (and the README's 'Kimi K3' as kimi-k3)
    assert re.sub(r"[^a-z0-9]", "", mid.replace("_", "")) == re.sub(r"[^a-z0-9]", "", pub.lower().replace(".", "")), (mid, pub)
    assert re.sub(r"[^a-z0-9]", "", short.lower().replace(".", "")) in re.sub(r"[^a-z0-9]", "", pub.lower().replace(".", "")), (short, pub)
# Hardware descriptors by technology. 'GPU' is used only if every curve of the class says GPU somewhere in its
# point system_desc.json files (checked below); 'rack-scale' only for the classes whose interconnect names a
# 72-way domain; 'two-socket CPU server' for the class with no accelerator and 2 sockets.
gpu_mention = {}
for (coh, pkg, sysn), g in curves:
    txt = [open(os.path.join(pd_, "system_desc.json")).read() for pd_ in g.pdir.tolist()
           if os.path.isfile(os.path.join(pd_, "system_desc.json"))]
    row = T[(T.cohort == coh) & (T.package == pkg)]
    assert len(row) == 1, (coh, pkg)
    cls = row.accel_class.iloc[0]
    gpu_mention.setdefault(cls, []).append(bool(txt) and all("GPU" in t for t in txt))
ACCEL_DESC = {}
for cls, flags in gpu_mention.items():
    if cls.startswith("CPU"):
        assert "2 sockets" in cls and not any(flags), (cls, flags)
        ACCEL_DESC[cls] = ("two-socket CPU server", "CPU server")
        continue
    assert all(flags), ("not every curve of the class says GPU", cls, flags)
    mem = re.search(r"(HBM\w+)", cls).group(1)
    if "72-way domain" in cls:
        ACCEL_DESC[cls] = ("%s rack-scale GPU tray" % mem, "%s tray" % mem)
    else:
        n = int(re.search(r"(\d+) per server", cls).group(1))
        words = {8: "eight"}
        ACCEL_DESC[cls] = ("%s-GPU %s server" % (words.get(n, str(n)), mem), "%s server" % mem)
assert len({v[1] for v in ACCEL_DESC.values()}) == len(ACCEL_DESC), ACCEL_DESC
# Paper labels: platforms named by form and a letter, with no memory type (coauthor meeting, 2026-12-10). Within
# each form, letters follow memory generation (HBM3, HBM3e, HBM4), so Tray B is the newer tray generation.
_GEN = {"HBM3": 0, "HBM3e": 1, "HBM4": 2}
PAPER_LABEL = {}
for _form, _word in (("72-way domain", "Tray"), ("per server", "Server")):
    _cls = sorted((c for c in ACCEL_DESC if _form in c), key=lambda c: _GEN[re.search(r"(HBM\w+)", c).group(1)])
    for _i, _c in enumerate(_cls):
        PAPER_LABEL[_c] = "%s %s" % (_word, chr(ord("A") + _i))
for _c in ACCEL_DESC:
    PAPER_LABEL.setdefault(_c, "CPU server")
assert len(set(PAPER_LABEL.values())) == len(PAPER_LABEL), PAPER_LABEL
put("display_names", {
    "models": {m: {"public_name": p, "short": s, "label_before_round15": MODEL_LABEL[m], "source": src}
               for m, (p, s, src) in MODEL_PUBLIC.items()},
    "accelerator_classes": {c: {"descriptor": d, "short": s, "paper_label": PAPER_LABEL[c],
                                "curves_with_gpu_in_every_system_desc": int(sum(gpu_mention[c])),
                                "curves": len(gpu_mention[c])}
                            for c, (d, s) in ACCEL_DESC.items()},
}, "metadata", n=int(len(T)),
    note="public model names from raw text; hardware by technology "
         "(memory type, packaging, domain), no vendor or product names; Acc-k codes stay as internal keys")

# ---------------------------------------------------------------- memory-use fields (must-fix pass 2026-11-21)
# Does any per-point result file carry a field that reports memory use? Walk every key path of the per-point
# result_summary.json and final_snapshot.json files (src/ excluded) and of the public v1.0 CSV header, and count
# key names containing "mem" or "hbm" or "dram" or "kv" (case-insensitive).
def _keypaths(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _keypaths(v, p + "." + str(k))
    elif isinstance(x, list):
        for v in x:
            yield from _keypaths(v, p + "[]")
    else:
        yield p


_mem_re = re.compile(r"mem|hbm|dram|kv", re.I)
_files = sorted(f for f in glob.glob(RAW + TREE + "**/*", recursive=True)
                if os.path.basename(f) in ("result_summary.json", "final_snapshot.json") and "/src/" not in f)
_hits, _paths = collections.Counter(), set()
for f in _files:
    for kp in _keypaths(json.load(open(f))):
        leafs = [seg for seg in re.split(r"[.\[\]]+", kp) if seg]
        _paths.add(kp)
        if any(_mem_re.search(seg) for seg in leafs):
            _hits[kp] += 1
_csv_cols = pd.read_csv(RAW + "endpoints/mlperf_endpoints_v1.0_public.csv", nrows=0).columns.tolist()
put("point_memory_use_fields", {
    "files_scanned": len(_files),
    "distinct_key_paths": len(_paths),
    "key_paths_matching": sorted(_hits),
    "csv_columns_matching": [c for c in _csv_cols if _mem_re.search(c)],
}, "count", filt="per-point result_summary.json and final_snapshot.json outside src/; public v1.0 CSV header; "
   "match = key segment contains mem, hbm, dram or kv (case-insensitive)",
    note="an empty match list means no per-point measured field reports memory or KV-cache use")

# ---------------------------------------------------------------- Part G: design-dimension cell of every point
# Which (division, client scenario, publication status, workload type) cell each published point of both
# releases occupies, read from the per-point files, never from the release name. The v0.7 points are found
# through the public v0.7 CSV source_url (path after the pinned commit); the v1.0 points through source_path.
# Workload type comes from the point's declared load pattern (point.yaml runtime_settings.load_pattern):
# agentic_inference = multi-turn session replay, concurrency = single-turn requests.
V07_TREE = "endpoints/endpoints_results_v0.7/"
v07 = pd.read_csv(RAW + INPUTS["endpoints_v0.7_public"])
# max_throughput is the load pattern of a dedicated Offline run (rules s5.7), part of a single-turn curve
LOAD_TYPE = {"agentic_inference": "multi-turn", "concurrency": "single-turn", "max_throughput": "single-turn"}
SCEN_KEYS = ("scenario", "client_scenario", "deployment_scenario")


def _v07_dirs(url):
    rel = url.split("/endpoints_results_v0.7/")[1].split("/", 1)[1]  # drop the pinned commit
    rdir = RAW + V07_TREE + os.path.dirname(rel)                       # .../results/point_N
    return rdir, os.path.join(os.path.dirname(os.path.dirname(rdir)), "points", os.path.basename(rdir) + ".yaml")


def _scen(sd):
    vals = [sd[k] for k in SCEN_KEYS if sd.get(k) not in (None, "")]
    return vals[0] if vals else "not recorded"


g_rows = []
for _, r in v07.iterrows():
    rdir, pyaml = _v07_dirs(r.source_url)
    sd, py = jload(rdir + "/system_desc.json"), yload(pyaml) or {}
    g_rows.append(dict(release="v0.7", curve=(r.submitter, r.system, r.model), division=sd.get("division"),
                       status=sd.get("system_availability_status"), scenario=_scen(sd),
                       load=(py.get("runtime_settings") or {}).get("load_pattern")))
for _, r in d.iterrows():
    sd, py = jload(r.pdir + "/system_desc.json"), yload(r.pdir + "/point.yaml") or {}
    g_rows.append(dict(release="v1.0", curve=tuple(r[c] for c in CURVE), division=sd.get("division"),
                       status=sd.get("system_availability_status"), scenario=_scen(sd),
                       load=(py.get("runtime_settings") or {}).get("load_pattern")))
G = pd.DataFrame(g_rows)
G["workload"] = G.load.map(LOAD_TYPE)
assert G.workload.notna().all(), "every point declares a known load pattern"
# the v1.0 load-pattern split must equal the dataset-name split used everywhere else in this unit
assert int((G[G.release == "v1.0"].workload == "multi-turn").sum()) == R["n_agentic_points"]["value"]
GV = {rel: g for rel, g in G.groupby("release")}
put("point_division_by_release", {rel: g.division.value_counts().to_dict() for rel, g in GV.items()}, "declared",
    source="system_desc.json division of every published point (v0.7 via the v0.7 CSV source_url; v1.0 via source_path)")
put("point_status_by_release", {rel: g.status.value_counts().to_dict() for rel, g in GV.items()}, "declared",
    source="system_desc.json system_availability_status of every published point")
put("point_client_scenario_by_release", {rel: g.scenario.value_counts().to_dict() for rel, g in GV.items()},
    "declared", filt="system_desc.json fields " + ", ".join(SCEN_KEYS) + "; 'not recorded' when none is present",
    note="no per-point file names Client over Network; v1.0 opens Client on Prem only by design (Submitter's Guide, "
         "artifact/sources/SUBMITTERS_GUIDE_NOTES.md item 1), so the v1.0 scenario is the guide's, not a field")
# The rules' system_desc.json field table (section 8.2) has no client-scenario field: list every field it names.
_rules = open(RAW + INPUTS["endpoints_rules"]).read()
_s82 = _rules[_rules.index("### 8.2 System Description"):_rules.index("### 8.3 ")]
_s82_fields = sorted(set(re.findall(r"^\| `([a-z_]+)` \|", _s82, re.M)))
put("rules_system_desc_fields_scenario", {"n_fields": len(_s82_fields),
                                          "scenario_fields": [f for f in _s82_fields if "scenario" in f or "client" in f]},
    "declared", source=INPUTS["endpoints_rules"] + " section 8.2 field table",
    note="an empty scenario_fields list means the v1.0 system description defines no client-scenario field")
put("point_workload_type_by_release", {rel: g.workload.value_counts().to_dict() for rel, g in GV.items()}, "declared",
    filt="point.yaml runtime_settings.load_pattern: agentic_inference -> multi-turn, concurrency -> single-turn")
put("curve_workload_type_by_release",
    {rel: g.drop_duplicates("curve").workload.value_counts().to_dict() for rel, g in GV.items()}, "count",
    note="curve = (submitter, system, model) in v0.7 and (cohort, submission_package, system) in v1.0; "
         "every curve has one load pattern")
assert all(g.groupby(g.curve.map(str)).workload.nunique().max() == 1 for g in GV.values())
put("dimension_cells", {rel: {"%s|%s|%s" % (dv, sc, st): {"curves": int(gg.curve.map(str).nunique()), "points": int(len(gg))}
                              for (dv, sc, st), gg in g.groupby(["division", "scenario", "status"])}
                        for rel, g in GV.items()}, "count",
    note="cell key = division|client scenario as recorded|publication status")
_v07_marker = re.compile(r"agentic|multi[_-]turn|e2e_avg_interactivity|x-session-id", re.I)
_v07_files = sorted(f for f in glob.glob(RAW + V07_TREE + "**/*", recursive=True)
                    if os.path.isfile(f) and f.endswith((".json", ".yaml", ".yml")) and "/src/" not in f)
put("v07_files_with_multiturn_marker", {"n": sum(bool(_v07_marker.search(open(f, errors="ignore").read())) for f in _v07_files),
                                        "of": len(_v07_files)}, "count",
    filt="v0.7 .json/.yaml files outside src/ containing agentic, multi_turn, e2e_avg_interactivity or X-Session-ID")

# ---------------------------------------------------------------- Part H: metric clocks
# Which record each published per-point metric is computed from. result_summary.json is written by the
# reference client (inference_endpoint; its Metrics Collector records sample latency, TTFT, TPOT per
# endpoints_repo_README.md "Architecture"). Rules s4.1 (line ~1291) define the turn time of
# e2e_avg_interactivity server-side; these keys test what the published value is computed from.
_rel = lambda a, b: abs(a - b) <= 1e-9 * max(abs(a), abs(b), 1e-30)  # noqa: E731
_e2e_ok = _tps_ok = 0
for pdir_ in d.pdir:
    _rs = jload(pdir_ + "/result_summary.json")
    _osl = _rs["output_sequence_lengths"]["total"]
    if _rel(_rs["e2e_avg_interactivity"], _osl / (_rs["latency"]["total"] / 1e9)):
        _e2e_ok += 1
    if _rel(_rs["tps"], _osl / (_rs["duration_ns"] / 1e9)):
        _tps_ok += 1
put("e2e_interactivity_equals_osl_over_client_latency_points", _e2e_ok, "count", n=int(len(d)),
    filt="result_summary e2e_avg_interactivity == output_sequence_lengths.total / (latency.total / 1e9), rel tol 1e-9",
    note="the published per-user rate is total output tokens over the summed per-sample latency the client records")
put("tps_equals_osl_over_client_duration_points", _tps_ok, "count", n=int(len(d)),
    filt="result_summary tps == output_sequence_lengths.total / (duration_ns / 1e9), rel tol 1e-9")
_snap_n = _snap_ok = 0
for pdir_ in d.pdir:
    for snap in glob.glob(pdir_ + "/metrics/final_snapshot.json"):
        _m = {x["name"]: x for x in jload(snap)["metrics"]}
        _rs = jload(pdir_ + "/result_summary.json")
        _snap_n += 1
        if (_rel(_m["sample_latency_ns"]["total"], _rs["latency"]["total"])
                and _m["tracked_duration_ns"]["value"] == _rs["duration_ns"]
                and _rel(_m["osl"]["total"], _rs["output_sequence_lengths"]["total"])):
            _snap_ok += 1
put("client_snapshot_matches_summary_points", {"match": _snap_ok, "points_with_snapshot": _snap_n}, "count",
    n=int(len(d)), filt="metrics/final_snapshot.json sample_latency_ns.total, tracked_duration_ns, osl.total equal the result_summary values",
    note="final_snapshot.json is the client's metrics-collector state; present for only some points")
_ss_setting = [((yload(x + "/config.yaml") or {}).get("settings") or {}).get("steady_state") for x in d.pdir]
P["ss_setting_disabled"] = [isinstance(s, dict) and s.get("enabled") is False for s in _ss_setting]
P["ss_setting_absent"] = [s is None for s in _ss_setting]
put("agentic_points_steady_state_disabled", int(P[P.agentic].ss_setting_disabled.sum()), "count", n=NA,
    filt="config.yaml settings.steady_state == {enabled: false}, multi-turn points")
put("single_turn_points_steady_state_setting_absent", int(P[~P.agentic].ss_setting_absent.sum()), "count",
    n=int((~P.agentic).sum()), filt="config.yaml has no settings.steady_state key, single-turn points")

# point.yaml model_precision (rules s8.3: every point's YAML specifies it). Contrast with lesson2
# ep_v10_submissions_no_precision, which reads system_desc.json only.
_mp = P.model_precision.fillna("<absent>")
_mp_none = _mp.str.lower().isin(["<absent>", "unspecified"])
put("point_yaml_model_precision_values", {k: int(v) for k, v in _mp.value_counts().sort_index().items()}, "count",
    n=int(len(P)), filt="point.yaml model_precision, raw strings", note="free text; case variants kept apart")
put("point_yaml_model_precision_distinct", int(_mp[~_mp_none].nunique()), "count", n=int(len(P)),
    filt="distinct raw strings other than absent/unspecified")
put("point_yaml_precision_unstated_points", int(_mp_none.sum()), "count", n=int(len(P)),
    filt="point.yaml model_precision absent, empty, or 'unspecified'")
_pk = pd.DataFrame(dict(pk=P.cohort + "/" + P.pkg + "/" + P.system, none=_mp_none.values))
put("point_yaml_precision_unstated_curves", int(_pk.groupby("pk")["none"].all().sum()), "count",
    n=int(_pk.pk.nunique()), filt="curves (cohort, package, system) none of whose points state model_precision")

# ---------------------------------------------------------------- write
man = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT), "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": None, "code_git_note": "folder is not a git repository; script_sha256 identifies the code",
    "command": "/usr/local/bin/python3 analysis.py", "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": platform.python_version(), "pandas": pd.__version__, "pyyaml": yaml.__version__,
    "platform": platform.platform(), "seeds": "none (deterministic counts and rule arithmetic; no sampling)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "point_tree": {"path": TREE, "files_read": int(len(P)) * 5,
                   "tree_listing_sha256": hashlib.sha256("\n".join(sorted(
                       os.path.relpath(f, RAW) for f in glob.glob(RAW + TREE + "**/*", recursive=True)
                       if os.path.isfile(f))).encode()).hexdigest()},
}


def conv(v):
    if isinstance(v, dict):
        return {str(k): conv(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [conv(x) for x in v]
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": conv(R)}, f, indent=1)
print("wrote", OUT, "keys:", len(R))

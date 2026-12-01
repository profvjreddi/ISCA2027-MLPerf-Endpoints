#!/usr/bin/env python3
"""Unit rules_changelog: MLPerf Endpoints v0.7 -> v1.0 rule changelog, read from rule text.

Reads only data/raw (read-only) and writes results.json next to this script.

Part A. Locate each candidate change in the rules document by regular expression and record
        file:line for the v1.0 text and for any sentence in which that document itself describes
        the v0.7 rule. No v0.7 rules document is present in data/raw (checked below by listing
        every rules-like file), so a v0.7 location is either a retrospective sentence inside the
        v1.0 document or "not stated in source".
Part B. Corroborate each row with tallies over the published v0.7 and v1.0 artifacts (CSV
        columns, file counts, declared fields). These are counts of published files, not rules.
Part C. Questions (a)-(d): governing rules version, reconfiguration between points, accuracy
        thresholds, rationale for the per-session / per-query tag. All parsed from text.

Hand-written content: the regexes and the row labels. Every number is parsed or counted.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import glob
import hashlib
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone

import pandas as pd
import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
RULES = "endpoints/endpoints_policies_endpoints_rules.md"
README = "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md"
V07_README = "endpoints/endpoints_results_v0.7/README.md"
CSV07 = "endpoints/mlperf_endpoints_v0.7_public.csv"
CSV10 = "endpoints/mlperf_endpoints_v1.0_public.csv"
TREE07 = "endpoints/endpoints_results_v0.7/"
TREE10 = "endpoints/endpoints_results_v1.0/"
INPUTS = {"rules": RULES, "agentic_readme": README, "v07_results_readme": V07_README,
          "csv_v0.7": CSV07, "csv_v1.0": CSV10, "raw_manifest": "raw_manifest.json"}

R = {}


def put(key, value, kind, n=None, source=None, note=None):
    assert kind in ("rule_text", "count", "metadata", "derived"), kind
    d = {"value": value, "kind": kind}
    if n is not None:
        d["N"] = n
    if source:
        d["source"] = source
    if note:
        d["note"] = note
    R[key] = d


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def lines_of(rel):
    with open(RAW + rel, encoding="utf-8") as f:
        return f.read().split("\n")


RL = lines_of(RULES)
AL = lines_of(README)


def find(lines, rel, pattern, expect_min=1, expect_max=None, flags=re.I):
    """Return [(lineno, text)] for lines matching pattern; assert count bounds."""
    rx = re.compile(pattern, flags)
    hits = [(i + 1, l.strip()) for i, l in enumerate(lines) if rx.search(l)]
    assert len(hits) >= expect_min, (rel, pattern, len(hits))
    if expect_max is not None:
        assert len(hits) <= expect_max, (rel, pattern, len(hits), hits[:5])
    return hits


def loc(lines, rel, pattern, **kw):
    hits = find(lines, rel, pattern, **kw)
    return [{"loc": f"{rel}:{n}", "text": t[:240]} for n, t in hits]


def rloc(pattern, **kw):
    return loc(RL, RULES, pattern, **kw)


def aloc(pattern, **kw):
    return loc(AL, README, pattern, **kw)


# ---------------------------------------------------------------- Part A0: which rule docs exist
rule_like = sorted(p.replace(RAW, "") for p in glob.glob(RAW + "**/*", recursive=True)
                   if os.path.isfile(p) and re.search(r"rule|polic", os.path.basename(p), re.I))
endpoint_rule_docs = [p for p in rule_like if p.startswith("endpoints/")]
put("rules_like_files_in_raw", rule_like, "metadata",
    note="every file under data/raw whose basename contains 'rule' or 'polic'")
put("endpoints_rule_documents", endpoint_rule_docs, "count", n=len(endpoint_rule_docs))
v07_doc_present = any(re.search(r"0\.7|v07", p) for p in endpoint_rule_docs)
put("v07_rules_document_present", v07_doc_present, "metadata",
    note="False means no v0.7 rules text exists in data/raw; v0.7 locations below are "
         "retrospective sentences inside the v1.0 draft, or 'not stated in source'")
put("v07_mentions_in_rules", rloc(r"v0\.7"), "rule_text",
    note="every line of the v1.0 draft that names v0.7")

# ---------------------------------------------------------------- Part A: changelog rows
NOT = "not stated in source"
rows = []


def row(key, label, v07, v10, desc, explicit_change, corroboration_keys):
    rows.append({"key": key, "change": label, "v0.7_text": v07 if v07 else NOT,
                 "v1.0_text": v10, "description": desc,
                 "rules_text_states_a_change": explicit_change,
                 "corroboration_keys": corroboration_keys})


row("ttft_percentile", "Reported TTFT percentile P95 -> P90",
    rloc(r"historical v0\.7 rules used \*\*P95\*\*", expect_max=1),
    rloc(r"\| Time to First Token \(P90\)", expect_max=1)
    + rloc(r"These v1\.0 rules use \*\*P90\*\*", expect_max=1)
    + rloc(r"^\| TPS per User \| `tps_per_user`", expect_max=1),
    "Primary TTFT metric and publication plot move from P95 (v0.7) to P90; per-user speed is "
    "1000 / TPOT P90.", True, ["csv_v07_latency_columns", "csv_v10_latency_columns"])

row("steady_state", "Steady-state reporting window",
    rloc(r"^Until v0\.7, a point's metrics", expect_max=1)
    + rloc(r"\(the pre-1\.0 basis\)", expect_max=1),
    rloc(r"^### 4\.4 Reporting Basis", expect_max=1)
    + rloc(r"For 1\.0 and beyond, the \*\*official result is instead computed over the detected",
           expect_max=1),
    "Official per-point metrics move from the whole post-TEST_STARTED run (v0.7) to a detected "
    "steady-state window on issue time; whole-run metrics become supplementary and the fallback.",
    True, ["v10_points_with_steady_state_block"])

row("power_tiers", "Provisioned-power normalization (Tier 3)",
    None,
    rloc(r"This section introduces power-based\s*$", expect_max=1)
    + rloc(r"^\| \*\*Tier 3\*\*", expect_max=1)
    + rloc(r"^\*\*Why Tier 3 first\.\*\*", expect_max=1),
    "v1.0 introduces throughput per provisioned kW for Standardized submissions, starting at "
    "Tier 3 (component-rating sum plus margin); Tier 2 is a target and Tier 1 undefined. "
    "Section marked tentative pending ratification.",
    True, ["system_power_files", "csv_v07_power_boundary"])

row("per_point_nodes", "Per-point node declaration (nodes_used)",
    None,
    rloc(r"^\*\*Normalization is per measurement point\.\*\*", expect_max=1)
    + rloc(r"^\*\*Declaring the node count\.\*\*", expect_max=1)
    + rloc(r"^\| `nodes_used` \| \*\*Optional\.\*\*", expect_max=1),
    "Each point may declare the whole nodes it engages; the power denominator scales by that node "
    "fraction, and an undeclared point is charged full provisioned power.",
    False, ["nodes_used_declared"])

row("rolling_cohorts", "Rolling dated cohorts",
    rloc(r"submitter feedback from the v0\.7 round \(which closed on", expect_max=1),
    rloc(r"\*\*2026-10-12\*\*, after which rolling submission begins", expect_max=1)
    + rloc(r"^\| `cohort-number` \|", expect_max=1)
    + rloc(r"^\| \*\*Seed-set validity\*\*", expect_max=1),
    "v0.7 was one round with a close date; v1.0 opens on a date after which submission is rolling, "
    "with a cohort number in every result ID and seed sets and drafter approvals tied to cohorts.",
    True, ["cohort_dirs", "result_id_prefixes_v10"])

row("offline_point", "Offline point added; minimum point count",
    None,
    rloc(r"The Offline point is newly introduced for", expect_max=1)
    + rloc(r"must include a minimum of \*\*8 measurement points\*\*", expect_max=1)
    + rloc(r"Agentic benchmarks require \*\*7 points\*\*", expect_max=1),
    "v1.0 adds a mandatory Offline point for single-turn benchmarks (minimum 8 = 1+3+3+1); "
    "multi-turn curves need 7 (1+3+3). The v0.7 minimum is not stated in the source.",
    True, ["points_per_curve"])

row("swe_bench", "SWE-bench accuracy runs and inline accuracy (multi-turn)",
    None,
    rloc(r"benchmarks, this is the SWE-bench evaluation", expect_max=1)
    + rloc(r"^\| Agentic \| \*\*4\*\*", expect_max=1)
    + rloc(r"^For agentic benchmarks, the mean-of-`N` gate applies", expect_max=1),
    "Multi-turn curves run one SWE-bench evaluation per concurrency region (N = 4) gated on the "
    "mean, and every point carries an inline accuracy score gated per point. The v0.7 rule text is "
    "not available; v0.7 published no multi-turn curve.",
    False, ["accuracy_results_files", "v07_datasets"])

row("salt", "Salting requirements (warmup; agentic performance runs)",
    rloc(r"For v0\.7, the inference client may use performance dataset during warmup", expect_max=1)
    + rloc(r"The salting flag is not enabled by default", expect_max=1),
    rloc(r"If the inference client uses benchmark performance dataset, then \*salting must be enabled\*",
         expect_max=1)
    + rloc(r"Agentic benchmarks use benchmark-specific random salting", expect_max=1)
    + rloc(r"^\s*>?\s*\*\*`\[TENTATIVE.*\]`\*\* This section \*\*intentionally diverges from",
           expect_max=1),
    "The v0.7 note requires salting when warmup uses performance data and says the client flag is "
    "off by default (a client default, not a rule); v1.0 states the same warmup requirement (:2399) "
    "and adds that agentic salting MUST be enabled for submissions. The text does not state that "
    "the rule changed; the v0.7 rule on performance-run salting is not stated in source.",
    False, ["salt_declared"])

row("drafter_list", "Approved speculative-decoding drafter list",
    None, rloc(r"^\*\*v1\.0 change\.\*\* Speculative decoding", expect_max=1),
    "Speculative decoding is governed by a curated, per-benchmark approved-drafter list instead "
    "of one fixed drafter; drafter configuration may vary per point.", True, [])

put("changelog_rows", rows, "rule_text", n=len(rows))

# ---------------------------------------------------------------- Part B: corroboration
c07 = pd.read_csv(RAW + CSV07)
c10 = pd.read_csv(RAW + CSV10)
lat = re.compile(r"^(ttft|tpot)_p\d+_ms$")
put("csv_v07_latency_columns", sorted(c for c in c07.columns if lat.match(c)), "metadata",
    source=CSV07)
put("csv_v10_latency_columns", sorted(c for c in c10.columns if lat.match(c)), "metadata",
    source=CSV10, note="the public CSV carries p50/p95/p99; p90 lives in result_summary percentiles")
put("csv_v07_power_boundary", c07.power_boundary.astype(str).value_counts().to_dict(), "count",
    n=len(c07), source=CSV07)

ss_n, ss_tot = 0, 0
p90_present = 0
for p in sorted(glob.glob(RAW + TREE10 + "**/result_summary.json", recursive=True)):
    d = json.load(open(p))
    ss_tot += 1
    if d.get("steady_state") not in (None, {}, []):
        ss_n += 1
    pct = (d.get("ttft") or {}).get("percentiles") or {}
    if any(float(k) == 90.0 for k in pct):
        p90_present += 1
put("v10_points_with_steady_state_block", ss_n, "count", n=ss_tot,
    note="result_summary.json 'steady_state' present and non-empty")
put("v10_points_with_ttft_p90_in_summary", p90_present, "count", n=ss_tot)

# the client-side steady-state setting in each v1.0 point config
ss_cfg = collections.Counter()
for p in sorted(glob.glob(RAW + TREE10 + "**/config.yaml", recursive=True)):
    d = yaml.safe_load(open(p)) or {}
    v = (d.get("settings") or {}).get("steady_state", "absent")
    ss_cfg[json.dumps(v, sort_keys=True)] += 1
put("v10_config_steady_state_setting", dict(ss_cfg), "count", n=sum(ss_cfg.values()),
    note="settings.steady_state in each v1.0 config.yaml; '\"absent\"' = key not present")


def count_files(tree, name):
    return len([p for p in glob.glob(RAW + tree + "**/" + name, recursive=True)])


put("system_power_files", {"v0.7": count_files(TREE07, "system_power.json"),
                           "v1.0": count_files(TREE10, "system_power.json")}, "count")
put("accuracy_results_files", {"v0.7": count_files(TREE07, "accuracy_results.json"),
                               "v1.0": count_files(TREE10, "accuracy_results.json")}, "count")

nu, nu_tot = 0, 0
for p in sorted(glob.glob(RAW + TREE10 + "**/point.yaml", recursive=True)):
    d = yaml.safe_load(open(p)) or {}
    nu_tot += 1
    if d.get("nodes_used"):
        nu += 1
nu07 = 0
v07_points = sorted(glob.glob(RAW + TREE07 + "**/point*.yaml", recursive=True))
for p in v07_points:
    d = yaml.safe_load(open(p)) or {}
    if d.get("nodes_used"):
        nu07 += 1
put("nodes_used_declared", {"v1.0": [nu, nu_tot], "v0.7": [nu07, len(v07_points)]}, "count",
    note="[points declaring nodes_used, point YAMLs present]")

put("cohort_dirs", {"v1.0": sorted(os.path.basename(p) for p in glob.glob(RAW + TREE10 + "*")
                                   if os.path.isdir(p))}, "metadata")
put("result_id_prefixes_v10",
    dict(collections.Counter(".".join(s.split(".")[:3]) for s in
                             c10.drop_duplicates(["cohort", "submission_package"]).submission_package)),
    "count", n=int(c10.drop_duplicates(["cohort", "submission_package"]).shape[0]),
    note="<major>.<minor>.<cohort> of each v1.0 submission package (rules s8.5)")

g07 = c07.groupby(["submitter", "system", "model"]).size()
g10 = c10.groupby(["cohort", "submission_package", "system"]).size()
put("points_per_curve", {"v0.7": {"curves": int(len(g07)), "min": int(g07.min()), "max": int(g07.max())},
                         "v1.0": {"curves": int(len(g10)), "min": int(g10.min()), "max": int(g10.max())}},
    "count", note="published practice, not the v0.7 rule")
put("v07_datasets", sorted(set(
    str((yaml.safe_load(open(p)) or {}).get("dataset")) for p in v07_points)), "metadata",
    note="dataset field of v0.7 point YAMLs (only packages that ship point YAMLs)")
put("v07_models", sorted(c07.model.unique().tolist()), "metadata")

salt07 = 0
cfg07 = sorted(glob.glob(RAW + TREE07 + "**/config.yaml", recursive=True))
for p in cfg07:
    d = yaml.safe_load(open(p)) or {}
    if ((d.get("settings") or {}).get("warmup") or {}).get("salt") is True:
        salt07 += 1
salt10, cfg10_ag = 0, 0
for p in sorted(glob.glob(RAW + TREE10 + "**/config.yaml", recursive=True)):
    d = yaml.safe_load(open(p)) or {}
    for ds in d.get("datasets") or []:
        ai = ds.get("agentic_inference") if isinstance(ds, dict) else None
        if isinstance(ai, dict):
            cfg10_ag += 1
            if ai.get("enable_salt") is True:
                salt10 += 1
            break
put("salt_declared", {"v0.7_warmup_salt_true": [salt07, len(cfg07)],
                      "v1.0_agentic_enable_salt_true": [salt10, cfg10_ag]}, "count")

# ---------------------------------------------------------------- Part C(a): governing version
hdr = find(RL, RULES, r"Version 1\.0 Draft", expect_max=1)[0]
m = re.search(r"(Version [\d.]+ Draft)\s*\W+\s*(\d{4}-\d{2}-\d{2})", hdr[1])
put("rules_header", {"version": m.group(1), "date": m.group(2), "loc": f"{RULES}:{hdr[0]}"},
    "rule_text")
dates = sorted(set(re.findall(r"\b(20\d\d-\d\d-\d\d)\b", "\n".join(RL))))
put("rules_dates_mentioned", dates, "metadata")
put("rules_body_dates_after_header", [d for d in dates if d > m.group(2)], "derived",
    note="dates in the body later than the header date: the header date is not the revision date")
put("rules_stability_note", rloc(r"tentative\* until the \*\*v1\.0\*\* submission round opens on")
    + rloc(r"\*\*2026-10-12\*\*, after which rolling submission begins"), "rule_text")
put("rules_tentative_markers", len(find(RL, RULES, r"\[TENTATIVE")), "count")
put("rules_doc_commit_sha", NOT, "metadata",
    note="no 40-hex commit of endpoints_policies appears in the rules file; raw_manifest gives "
         "only a local source path and SHA-256")
man_raw = json.load(open(RAW + "raw_manifest.json"))
entry = None


def walk(x):
    global entry
    if isinstance(x, dict):
        if x.get("relative_path") == RULES:
            entry = x
        for v in x.values():
            walk(v)
    elif isinstance(x, list):
        for v in x:
            walk(v)


walk(man_raw)
put("rules_file_provenance", {"sha256_manifest": entry["sha256"], "sha256_now": sha256(RAW + RULES),
                              "source": "local copy (path withheld)",
                              "source_is_url": entry["source"].startswith("http")}, "metadata")
v07r = lines_of(V07_README)
put("policies_repo_link", loc(v07r, V07_README, r"github\.com/mlcommons/endpoints_policies"),
    "rule_text")
put("readme_rules_link", aloc(r"endpoints_policies/blob/main/endpoints_rules\.md"), "rule_text")
sub_refs = []
for p in sorted(glob.glob(RAW + TREE10 + "**/*.md", recursive=True)):
    for i, l in enumerate(open(p, encoding="utf-8", errors="replace").read().split("\n")):
        for sha in re.findall(r"endpoints_policies/blob/([0-9a-f]{40})", l):
            sub_refs.append(sha)
put("submission_docs_policies_commits", dict(collections.Counter(sub_refs)), "count",
    note="endpoints_policies commits cited inside submitted docs; a submitter reference, not a "
         "statement by the rules of which revision governs")
put("result_id_major_minor", rloc(r"^\| `major-version` \|") + rloc(r"^\| `minor-version` \|"),
    "rule_text")

# ---------------------------------------------------------------- Part C(b): reconfiguration
put("reconfig_drafter_config_varies",
    rloc(r"Different \*\*configurations\*\* of the same drafter")
    + rloc(r"including disabling speculation entirely at some points"), "rule_text")
put("reconfig_parallelism_per_point", rloc(r"A_replica\s+= accelerators required by one replica"),
    "rule_text", note="TP x PP x EP 'at that point': parallelism is a per-point quantity")
put("reconfig_consistency_check", rloc(r"^\| \*\*Configuration consistency\*\*"), "rule_text",
    note="automated check: same model, endpoint configuration, software stack, seed set across "
         "points; action 'Flag inconsistencies' (not reject)")
put("reconfig_accuracy_same_config", rloc(r"Accuracy and performance runs MUST use the same\s*$")
    + rloc(r"^server endpoint configuration, model weights, and software stack"), "rule_text")
put("reconfig_warmup_per_point", rloc(r"must not exceed 24\s*$") + rloc(r"^hours, per measurement point")
    + rloc(r"Warmup events — all requests issued before"), "rule_text")
put("reconfig_warmup_disclosure", rloc(r"CUDA graph capture, engine loading"), "rule_text")
rc = find(RL, RULES, r"reconfigur|re-configur|redeploy|restart", expect_min=0)
put("reconfig_word_hits_in_rules", len(rc), "count",
    note="0 means the rules never mention reconfiguration, redeploy, or restart time")
put("reconfig_word_hits_in_readme", len(find(AL, README, r"reconfigur|redeploy|restart", expect_min=0)),
    "count")

# ---------------------------------------------------------------- Part C(c): thresholds
thr = {}
hdr_i = find(AL, README, r"^\| Metric\s+\| Kimi K3", expect_max=1)[0][0] - 1
cols = [c.strip() for c in AL[hdr_i].strip("|").split("|")][1:]
for l in AL[hdr_i + 2: hdr_i + 5]:
    cells = [c.strip() for c in l.strip().strip("|").split("|")]
    thr[cells[0]] = {}
    for col, cell in zip(cols, cells[1:]):
        mm = re.match(r"`>= ([\d.]+)%` \(`([\d.]+)%`\)", cell)
        if mm:
            thr[cells[0]][col] = {"threshold_pct": float(mm.group(1)), "reference_pct": float(mm.group(2)),
                                  "threshold_over_reference": round(float(mm.group(1)) / float(mm.group(2)), 4)}
put("accuracy_thresholds", {k: v for k, v in thr.items() if v}, "rule_text",
    source=f"{README}:{hdr_i + 1}", note="models named here for audit; paper guidance uses ranges")
inl = [v["threshold_pct"] for v in thr["Inline accuracy"].values()]
swe = [v["threshold_pct"] for v in thr["SWE-bench accuracy"].values()]
put("inline_threshold_range_pct", [min(inl), max(inl)], "derived")
put("swe_threshold_range_pct", [min(swe), max(swe)], "derived")
put("swe_num_instances", int(re.search(r"must be set to `(\d+)`",
                                       "\n".join(AL)).group(1)), "rule_text",
    source=aloc(r"num_instances` must be set to")[0]["loc"])
put("threshold_location_in_rules", rloc(r"model-specific inline threshold defined by the"), "rule_text",
    note="the rules defer threshold values to the reference implementation; no value in the rules")
put("rules_threshold_values_present", NOT, "metadata",
    note="no inline or SWE-bench percentage threshold appears in the rules document")

# ---------------------------------------------------------------- Part C(d): session tag rationale
put("session_word_hits_in_rules", len(find(RL, RULES, r"session", expect_min=0)), "count")
put("session_header_readme", aloc(r"X-Session-ID: <conversation_id>") +
    aloc(r"so a router can keep a conversation on the same backend"), "rule_text",
    note="the header carries the conversation id (not random); stated purpose: routing")
put("salt_rationale_rules", rloc(r"salt guarantees that the only prefix two queries can share")
    + rloc(r"makes the salt sequence reproducible across runs")
    + rloc(r"would lose uniqueness across"), "rule_text")
put("salt_entropy_rule", rloc(r"carry at least 64 bits of entropy per query"), "rule_text")
put("agentic_salt_readme", aloc(r"deterministic `\[salt: \.\.\.\]` marker") +
    aloc(r"four hex characters") + aloc(r"Fully allowed within a trajectory") +
    aloc(r"Disallowed across multiple iterations of dataset"), "rule_text")
mt = re.search(r"Each salt is\s+(\w+) hex characters", " ".join(AL))
words = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "eight": 8, "sixteen": 16}
nhex = words[mt.group(1)]
put("agentic_salt_bits", nhex * 4, "derived",
    note="hex characters x 4 bits; compare with the 64-bit per-query floor of rules s2.9.5.1; the rules' agentic note "
         "(rules line 926) says agentic benchmarks use benchmark-specific salting; whether the 64-bit floor applies to it is not stated in source")

# ---------------------------------------------------------------- Part D: review, accuracy, client, power
# rule-text receipts. Statements of the
# rules, not process history. The companion endpoints_submission_rules.md that defines the Endpoints review
# process is not in data/raw (see submission_rules_companion_present).
INF_RULES = "inference/inference_policies_inference_rules.adoc"
IL = lines_of(INF_RULES)
INPUTS["inference_rules"] = INF_RULES
put("submission_rules_companion_present",
    any(p.endswith("endpoints_submission_rules.md") for p in rule_like), "metadata",
    note="False: the Endpoints submission/review process file is referenced (rules s1) but absent")
put("rules_companion_submission_process", rloc(r"Submission, review, and publication process: \[endpoints_submission_rules",
                                               expect_max=1), "rule_text")
put("rules_inherit_general_submission", rloc(r"General MLPerf submission rules \(inherited where not overridden\)",
                                             expect_max=1), "rule_text")
put("review_committee_client_commit", rloc(r"accessible to the MLCommons review committee", expect_max=1),
    "rule_text")
put("review_mlc_peer_reproduction", rloc(r"^- \*\*By Any 3rd Party \(MLC Peer\):\*\*", expect_max=1), "rule_text")
put("review_methodology_objection", rloc(r"Methodology objection"), "rule_text",
    note="every line naming a Methodology objection during peer review")
put("review_overrides_fixed", rloc(r"^Override declarations are fixed once peer review starts", expect_max=1),
    "rule_text")
put("review_manual_cross_submission", rloc(r"^- Cross-submission consistency for the same hardware platform",
                                           expect_max=1), "rule_text")
put("inference_submitters_nominate_audit",
    loc(IL, INF_RULES, r"submitters can nominate systems for audit", expect_max=1), "rule_text",
    note="Inference rules; Endpoints inherits the general MLPerf submission rules (rules_inherit_general_submission)")
put("accuracy_inline_every_agentic_point", rloc(r"^\| \*\*Agentic inline accuracy\*\*", expect_max=1),
    "rule_text", note="multi-turn (agentic) points only; reject if below threshold")
put("accuracy_run_count", rloc(r"^\| \*\*Accuracy run count\*\*", expect_max=1), "rule_text",
    note="single-turn 5 and agentic 4 separate accuracy validation results")
put("accuracy_validation_mean", rloc(r"^\| \*\*Accuracy validation\*\*", expect_max=1), "rule_text")
put("client_on_prem_definition", rloc(r"^#### 2\.1\.1 Client on Prem", expect_max=1)
    + rloc(r"accessible to the MLCommons review committee", expect_max=1), "rule_text")
put("client_over_network_definition", rloc(r"^#### 2\.1\.2 Client over Network", expect_max=1)
    + rloc(r"an endpoint accessed over the public Internet", expect_max=1)
    + rloc(r"All timing measurements include public Internet network latency", expect_max=1), "rule_text")
put("power_rationale_rules", rloc(r"^\*\*Goal\.\*\* MLPerf Endpoints will transition", expect_max=1)
    + rloc(r"^measured power as an additional normalization option\.$", expect_max=1)
    + rloc(r"good proxy for \*\*total cost of ownership\*\*", expect_max=1)
    + rloc(r"measured-power approach saw very limited uptake", expect_max=1)
    + rloc(r"^\*\*Why Tier 3 first\.\*\*", expect_max=1), "rule_text")

# ---------------------------------------------------------------- manifest
man = {
    "script": os.path.relpath(__file__, HERE),
    "script_sha256": sha256(__file__),
    "code_git_sha": NOT, "code_git_note": "project directory is not a git repository",
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": sys.version.split()[0], "pandas": pd.__version__, "pyyaml": yaml.__version__,
    "platform": platform.platform(), "seeds": "none (nothing sampled)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
}
with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=1, ensure_ascii=False)
print("wrote", OUT, len(R), "keys")

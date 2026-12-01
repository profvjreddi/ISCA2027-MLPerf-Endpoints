#!/usr/bin/env python3
"""Generations unit (Section II, generations table): one record per workload generation for every cell of the
compact generations table.

Pre-registration: PREREG.md (SHA-256 asserted below). Reads data/raw (read-only) and the audited results.json of
lesson1, lesson2, halflife, endpoints, and corpus (read, never recomputed here; this unit recomputes from raw only
what no unit holds). Writes results.json next to this script. No outcome number is typed by hand; the only
hand-written content is the generation year ranges (author-approved definitions), family prefix rules on raw
model strings, short descriptive cell texts, and the quoted source words each descriptive text must be found with.
results.json holds no organization or system names.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])
import hashlib
import json
import os
import platform
import re
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = _PAPER_ROOT + "/"
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
PREREG = os.path.join(HERE, "PREREG.md")
PREREG_SHA256 = "fa6e9a5519acc04daef060cbb5188c4b7f5a42086871e6b8bd668e01feca9f0e"
INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "endpoints_v10": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "inference_rules": "inference/inference_policies_inference_rules.adoc",
    "endpoints_rules": "endpoints/endpoints_policies_endpoints_rules.md",
    "endpoints_readme": "endpoints/endpoints_repo_README.md",
    "multiturn_readme": "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
    "edge_example_readme": "endpoints/agentic_specs/endpoints_11_Edge_Agentic_Example_README.md",
    "inference_readme": "inference/inference_README.md",
    "prec_v5.0": "inference/inference_v5.0_summary_results.json",
    "prec_v5.1": "inference/inference_v5.1_summary_results.json",
    "prec_v6.0": "inference/inference_v6.0_summary_results.json",
    "prec_v6.1": "inference/inference_v6.1.csv",
}
UNITS = ["lesson1", "lesson2", "halflife", "endpoints", "corpus", "suites_state"]

# Author-approved generation definitions (PREREG.md); rules, not outcomes.
GEN_YEARS = {"gen1": (2019, 2022), "gen2": (2023, 2025)}
INF_2026_YEAR = 2026
GEN_NAMES = {"gen1": "Gen I Predictive", "gen2": "Gen II Generative", "gen3": "Gen III Stateful"}
ACC_THRESHOLD = 72
TOP_K = 3


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


assert sha256(PREREG) == PREREG_SHA256, "PREREG.md changed after registration"

R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None, formula=None):
    rec = {"value": value, "kind": kind}
    for k, v in (("formula", formula), ("N", n), ("filter", filt), ("source", source), ("note", note)):
        if v is not None:
            rec[k] = v
    R[key] = rec


def res(unit):
    return json.load(open(ROOT + "artifact/analyses/%s/results.json" % unit))["results"]


U = {u: res(u) for u in UNITS}
V = lambda u, k: U[u][k]["value"]  # noqa: E731


def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix (the corpus and lesson1 rule)."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


# Own family rules: prefixes of the lowercased raw model_raw string (first match wins). Used for the row-count
# sensitivity and to cross-check lesson1 submitters_matrix cell by cell.
PREFIX = [("gptj", "gptj"), ("llama2-70b", "llama2-70b"), ("mixtral", "mixtral-8x7b"),
          ("llama3.1-405b", "llama3.1-405b"), ("llama3_1-405b", "llama3.1-405b"),
          ("llama3.1-8b", "llama3.1-8b"), ("llama3_1-8b", "llama3.1-8b"), ("deepseek-r1", "deepseek-r1"),
          ("gpt-oss", "gpt-oss-120b"), ("qwen3-vl", "qwen3-vl-235b"), ("wan-2.2", "wan2.2-t2v"),
          ("resnet", "resnet50"), ("ssd-large", "ssd-resnet34"), ("bert", "bert"), ("3d-unet", "3d-unet"),
          ("dlrm-v2", "dlrm-v2"), ("dlrm-v3", "dlrm-v3"), ("dlrm", "dlrm-v1"), ("rnn", "rnnt"),
          ("retinanet", "retinanet"), ("stable-diffusion", "sdxl"), ("rgat", "rgat"), ("whisper", "whisper"),
          ("e2e-rag-qna", "e2e-rag-qna"), ("e2e-rag-db", "e2e-rag-db")]


def family(m):
    m = str(m).lower()
    for p, f in PREFIX:
        if m.startswith(p):
            return f
    raise SystemExit("unmapped model_raw: " + m)


def prec_class(s):
    """Lowest bit width named in a weight-precision text (lesson2 rule; 'unspecified' and absent = unstated)."""
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return "unstated"
    s = str(s).lower().strip()
    if s in ("nan", "none", "dummy", "", "unspecified", "<absent>"):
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


BITS = {"4-bit": 4, "6-bit": 6, "8-bit": 8, "16-bit": 16, "32-bit": 32}


def dominant(counts):
    total = sum(counts.values())
    top = max(counts.values())
    cls = sorted(c for c, v in counts.items() if v == top)
    return {"classes": cls, "count": int(top), "total": int(total), "share_pct": 100.0 * top / total,
            "counts": {k: int(v) for k, v in sorted(counts.items())}}


# ============================================================ Inference rows and generation assignment
d = pd.read_csv(RAW + INPUTS["inference"], low_memory=False)
d["total_accelerators"] = pd.to_numeric(d.total_accelerators, errors="coerce")
c = d[(d.division == "closed") & (d.track == "datacenter")].copy()
c["year"] = pd.to_datetime(c.release_date).dt.year
c["fam"] = c.model_raw.map(family)
c["org"] = c.organization.map(norm_org)
c["inf"] = c.inferred.astype(str).str.lower().isin(["1", "true"])
round_dates = c.groupby("release").release_date.first().sort_values()
rounds = list(round_dates.index)
assert rounds == V("lesson1", "inf_rounds"), (rounds, V("lesson1", "inf_rounds"))
all_dates = V("corpus", "inf_round_dates")


def gen_of_year(y):
    for g, (a, b) in GEN_YEARS.items():
        if a <= y <= b:
            return g
    return "inference_2026" if y == INF_2026_YEAR else None


c["gen"] = c.year.map(gen_of_year)
assert c.gen.notna().all()
gen_rounds = {g: [r for r in rounds if gen_of_year(int(round_dates[r][:4])) == g]
              for g in ("gen1", "gen2", "inference_2026")}
gen_rounds_all = {g: [r for r, dt in all_dates.items() if dt and gen_of_year(int(dt[:4])) == g]
                  for g in ("gen1", "gen2", "inference_2026")}
put("gen_definitions", {"gen1": {"name": GEN_NAMES["gen1"], "years": list(GEN_YEARS["gen1"]),
                                 "rule": "Inference rounds dated 2019 through 2022"},
                        "gen2": {"name": GEN_NAMES["gen2"], "years": list(GEN_YEARS["gen2"]),
                                 "rule": "Inference rounds dated 2023 through 2025"},
                        "gen3": {"name": GEN_NAMES["gen3"], "years_from": 2026,
                                 "rule": "Endpoints v1.0 multi-turn curves"},
                        "inference_2026": {"rule": "Inference rounds dated 2026, beside Endpoints; in no generation"}},
    "definition", note="author-approved generation names and year ranges (PREREG.md); not derived from data")
put("gen_rounds", {g: {"closed_dc_rounds": gen_rounds[g], "all_rounds": gen_rounds_all[g],
                       "first_date": all_dates[gen_rounds_all[g][0]], "last_date": all_dates[gen_rounds_all[g][-1]],
                       "first_closed_dc_date": round_dates[gen_rounds[g][0]],
                       "last_closed_dc_date": round_dates[gen_rounds[g][-1]]}
                   for g in gen_rounds}, "derived",
    source="inference release_date (raw) and corpus inf_round_dates",
    note="v0.5 (2019) has no Closed datacenter row, so Gen I Closed datacenter rows start at v0.7")
put("closed_dc_rows_by_gen", {g: int((c.gen == g).sum()) for g in gen_rounds}, "count",
    filt="division=='closed' & track=='datacenter' (exact)")
assert sum(R["closed_dc_rows_by_gen"]["value"].values()) == V("corpus", "inf_rows_closed_dc")

# ============================================================ cross-check own family rules against lesson1
M = c.groupby(["fam", "release"]).org.nunique().unstack(fill_value=0).reindex(columns=rounds, fill_value=0)
LM = V("lesson1", "submitters_matrix")
assert set(M.index) == set(LM), (set(M.index) ^ set(LM))
diff = [(f, r) for f in LM for r in rounds if int(M.loc[f, r]) != LM[f][r]]
put("crosscheck_submitters_matrix_cells", {"cells": len(LM) * len(rounds), "mismatches": len(diff)}, "check",
    note="own model_raw prefix rules + org normalization vs lesson1 submitters_matrix")
assert not diff, diff[:5]

# ============================================================ representative workloads
names = V("lesson1", "family_public_names")
labels = V("lesson1", "family_labels")


def top_families(score):
    ranked = sorted(((v, f) for f, v in score.items() if v > 0), key=lambda t: (-t[0], t[1]))
    third = ranked[TOP_K - 1][0]
    keep = [(v, f) for v, f in ranked if v >= third]
    return [{"family": f, "public_name": names[f], "class_label": labels[f], "score": int(v)} for v, f in keep], \
        len(keep) > TOP_K


rep, rep_rows = {}, {}
for g in ("gen1", "gen2", "inference_2026"):
    sr = {f: sum(LM[f][r] for r in gen_rounds[g]) for f in LM}
    top, tie = top_families(sr)
    rep[g] = {"ranking": "submitter-rounds (lesson1 submitters_matrix)", "families": top, "tie_at_third": tie}
    rc = c[c.gen == g].fam.value_counts().to_dict()
    top_r, tie_r = top_families(rc)
    rep_rows[g] = {"families": top_r, "tie_at_third": tie_r,
                   "same_set_as_primary": {x["family"] for x in top_r} == {x["family"] for x in top}}

# ============================================================ Gen III: Endpoints v1.0 curves
e = pd.read_csv(RAW + INPUTS["endpoints_v10"])
e["total_accelerators"] = pd.to_numeric(e.total_accelerators, errors="coerce")
t2 = {(r["cohort"], r["package"]): r for r in V("endpoints", "table2_rows")}
e["workload"] = [t2[(a, b)]["workload"] for a, b in zip(e.cohort, e.submission_package)]
e["multi"] = e.workload.str.startswith("multi-turn")
# raw-only rule must agree: single-turn packages are the two legacy datasets
raw_single = e.dataset.isin(["deepseek_r1_eval", "mlperf_gpt_oss_performance"])
assert (raw_single == ~e.multi).all(), "endpoints table2_rows workload disagrees with raw dataset names"
assert len(e) == V("endpoints", "n_points")
curve_keys = ["cohort", "submission_package", "system"]
cur = e.groupby(curve_keys).agg(acc_max=("total_accelerators", "max"), multi=("multi", "first"),
                                model=("model", "first"),
                                prec=("model_precision", lambda s: sorted({prec_class(x) for x in s})),
                                points=("point", "size")).reset_index()
assert len(cur) == V("endpoints", "n_curves")
mt = cur[cur.multi]
assert len(mt) == V("endpoints", "n_agentic_curves")
dn = V("endpoints", "display_names")["models"]
mcount = mt.model.value_counts()
mt_models = sorted(mcount.index, key=lambda m: (-mcount[m], m))
third = mcount[mt_models[min(TOP_K, len(mt_models)) - 1]]
rep["gen3"] = {"ranking": "multi-turn curves per model (endpoints v1.0)",
               "families": [{"family": m, "public_name": dn[m]["public_name"], "score": int(mcount[m])}
                            for m in mt_models if mcount[m] >= third],
               "tie_at_third": int((mcount >= third).sum()) > TOP_K}
put("representative_workloads", rep, "derived",
    note="top three by submitter-rounds in the generation's Closed datacenter rounds (Gen III: by curves); "
         "families tied with the third are listed")
put("sens_representative_by_rows", rep_rows, "derived", note="ranking by Closed datacenter row count, own rules")
# Added after the first run (METHOD.md, deviations): the pre-registered ranking puts three Gen I families on top
# of the Gen II rounds, so the families that ENTERED in each generation are ranked the same way.
life = V("lesson1", "lifecycle")
rep_new = {}
for g in ("gen1", "gen2", "inference_2026"):
    sr = {f: sum(LM[f][r] for r in gen_rounds[g]) for f in LM if life[f]["entry"] in gen_rounds[g]}
    top, tie = top_families(sr)
    rep_new[g] = {"ranking": "submitter-rounds among families whose entry round is in the generation",
                  "entering_families": len(sr), "families": top, "tie_at_third": tie}
put("representative_new_workloads", rep_new, "derived", source="lesson1 submitters_matrix, lifecycle.entry",
    note="added after the run: the pre-registered ranking (representative_workloads) is kept and printed too")


def ge72(sub):
    k = int((sub.total_accelerators >= ACC_THRESHOLD).sum())
    return {"k": k, "n": int(len(sub)), "pct": 100.0 * k / len(sub)}


put("ge72_share", {g: ge72(c[c.gen == g]) for g in ("gen1", "gen2", "inference_2026")}, "derived",
    filt="Closed datacenter rows; numerator total_accelerators >= 72; denominator all rows (0 or missing < 72)",
    formula="k / n * 100")
put("sens_ge72_positive_acc", {g: ge72(c[(c.gen == g) & (c.total_accelerators > 0)])
                               for g in ("gen1", "gen2", "inference_2026")}, "derived",
    filt="denominator restricted to total_accelerators > 0")
put("sens_ge72_no_inferred", {g: ge72(c[(c.gen == g) & ~c.inf]) for g in ("gen1", "gen2", "inference_2026")},
    "derived", filt="rows flagged inferred excluded")
put("missing_or_zero_accelerator_rows", {g: int(((c.gen == g) & ~(c.total_accelerators > 0)).sum())
                                         for g in ("gen1", "gen2", "inference_2026")}, "count")


def ge72_curves(sub):
    k = int((sub.acc_max >= ACC_THRESHOLD).sum())
    return {"k": k, "n": int(len(sub)), "pct": 100.0 * k / len(sub),
            "max_accelerators": float(np.nanmax(sub.acc_max.values))}


put("gen3_ge72_curves", ge72_curves(mt), "derived",
    filt="Endpoints v1.0 multi-turn curves; curve counts when max total_accelerators over its points >= 72")
put("sens_gen3_ge72_all_v10_curves", ge72_curves(cur), "derived", filt="all 14 v1.0 curves")
mp = e[e.multi]
put("sens_gen3_ge72_points", {"k": int((mp.total_accelerators >= ACC_THRESHOLD).sum()), "n": int(len(mp)),
                              "pct": 100.0 * (mp.total_accelerators >= ACC_THRESHOLD).sum() / len(mp)}, "derived",
    filt="multi-turn points")
dom72 = [r for r in V("endpoints", "table2_rows") if r["workload"].startswith("multi-turn")]
k72 = sum("72-way domain" in r["accel_class"] for r in dom72)
put("gen3_curves_on_72way_domain_hardware", {"k": int(k72), "n": len(dom72), "pct": 100.0 * k72 / len(dom72)},
    "derived", source="endpoints table2_rows accel_class",
    note="added after the run (METHOD.md, deviations): multi-turn curves whose accelerator class names a 72-way "
         "scale-up domain, whatever number of accelerators the curve used")

# ============================================================ precision
pc = V("lesson2", "prec_counts")
early = V("lesson2", "early_rounds_without_precision")
gen1_no = [r for r in gen_rounds["gen1"] if r in early]
assert gen1_no == gen_rounds["gen1"], "a Gen I round records precision; the PREREG rule would change"
prec = {"gen1": {"recorded": False, "rounds_without_precision": gen1_no}}
for g in ("gen2", "inference_2026"):
    rec = [r for r in gen_rounds[g] if r in pc]
    tot = {}
    for r in rec:
        for k, v in pc[r].items():
            tot[k] = tot.get(k, 0) + v
    prec[g] = dict(dominant(tot), recorded=True, rounds_recorded=rec,
                   rounds_without_precision=[r for r in gen_rounds[g] if r not in pc],
                   rows_recorded=int(sum(tot.values())))
assert prec["gen2"]["rounds_without_precision"] == [r for r in gen_rounds["gen2"] if r in early]


def lowest(classes):
    stated = [x for x in classes if x in BITS]
    return min(stated, key=BITS.get) if stated else "unstated"


mt_cls = mt.prec.map(lowest).value_counts().to_dict()
prec["gen3"] = dict(dominant(mt_cls), recorded=True, unit="curve")
put("dominant_lowest_weight_precision", prec, "derived",
    source="lesson2 prec_counts (Inference rows); endpoints v1.0 public CSV model_precision (Gen III curves)",
    note="class = lowest bit width named; share = rows (curves for Gen III) of the most common class over all, "
         "unstated in the denominator")
all_cls = cur.prec.map(lowest).value_counts().to_dict()
pt_cls = mp.model_precision.map(prec_class).value_counts().to_dict()
put("sens_gen3_precision", {"all_v10_curves": dominant(all_cls), "multi_turn_points": dominant(pt_cls)}, "derived")

# ============================================================ turnover and SPEC CPU contrast
s24 = V("lesson1", "inf_surv24_table")
turn = {"gen1": {"alive": s24["entry<=2022"]["alive"], "followed": s24["entry<=2022"]["alive"] + s24["entry<=2022"]["gone"]},
        "gen2": {"alive": s24["entry>=2023"]["alive"], "followed": s24["entry>=2023"]["alive"] + s24["entry>=2023"]["gone"]},
        "fisher_p": V("lesson1", "inf_surv24_fisher_p"),
        "gen3": {"measurable": False,
                 "reason": "no Endpoints model has 24 months of results (corpus ep_plot_dates)",
                 "endpoints_cohort_dates": V("corpus", "ep_plot_dates")}}
put("turnover_24_months", turn, "derived", source="lesson1 inf_surv24_table, inf_surv24_fisher_p",
    note="families followed 24 months after entry and still measured; the entry-year split (<=2022, >=2023) is "
         "the Gen I / Gen II year split")
hl = U["halflife"]
spec = {"snapshot_first": hl["spec_summary"]["value"]["snapshot_labels"][0],
        "snapshot_last": hl["spec_summary"]["value"]["snapshot_labels"][-1],
        "snapshots": hl["headline"]["value"]["spec"]["snapshots"],
        "workloads": hl["headline"]["value"]["spec"]["workloads"],
        "halflife_years": hl["halflife_years"]["value"]["spec"],
        "inf_datacenter_halflife_years": hl["halflife_years"]["value"]["inf_datacenter"]}
put("spec_contrast", spec, "derived", source="halflife spec_summary, headline.spec, halflife_years")

# ============================================================ descriptive cells with sources
TEXT = {k: open(RAW + v, encoding="utf-8").read().splitlines() for k, v in INPUTS.items()
        if k not in ("inference", "endpoints_v10") and not k.startswith("prec_")}


def cite(doc, quote):
    hits = [i + 1 for i, ln in enumerate(TEXT[doc]) if quote in ln]
    assert hits, (doc, quote)
    return {"file": "data/raw/" + INPUTS[doc], "line": hits[0], "quote": quote}


DESC = {
    "unit_of_work": {
        "gen1": ("one query of samples, such as an image or a sentence",
                 [cite("inference_rules", "A _sample_ is the unit on which inference is run. E.g., an image, or a sentence."),
                  cite("inference_rules", "A _query_ is a set of N samples that are issued to an inference system")]),
        "gen2": ("one sequence for LLMs, with first-token and mean per-token latency limits in the Server and Interactive scenarios from Llama 2 70B on (GPT-J kept a whole-query limit); a prompt, or a prompt pair for video, for diffusion",
                 [cite("inference_rules", "|Llama2-70b\t            |one sequence"),
                  cite("inference_rules", "|a pair of positive and negative prompts"),
                  cite("inference_rules", "which measures the average interval between all the tokens generated"),
                  cite("inference_rules", "TTFT/TPOT: 2000 ms/200 ms. Interactive category: TTFT/TPOT: 450 ms/40 ms"),
                  # GPT-J whole-query limit: artifact/sources/inference_timing/mlperf_v4.0_mlperf.conf line 58
                  # (gptj.Server.target_latency = 20000); outside data/raw, so not a cite() quote
                  cite("inference_rules", "time to first token (TTFT) which measures the latency of the first token")]),
        "gen3": ("one turn of a multi-turn conversation",
                 [cite("multiturn_readme", "endpoint. The client preserves conversation order, sends one in-flight turn per"),
                  cite("multiturn_readme", "Rows for each `conversation_id` must be")]),
    },
    "state": {
        "gen1": ("none kept across queries",
                 [cite("inference_rules", "Caching of any other queries, query parameters, or intermediate results is")]),
        "gen2": ("KV cache within one LLM query only",
                 [cite("inference_rules", "where it does not apply across queries")]),
        "gen3": ("conversation context reused across turns",
                 [cite("multiturn_readme", "1. Fully allowed within a trajectory."),
                  cite("endpoints_rules", "**Endpoints-specific delta — cross-query KV reuse:** Sharing KV cache state across independent"),
                  cite("multiturn_readme", "so a router can keep a conversation on the same backend.")]),
    },
    "harness": {
        "gen1": ("LoadGen issues queries from a trace held in DRAM",
                 [cite("inference_rules", "The LoadGen is provided in C++ with Python bindings and must be used by all"),
                  cite("inference_rules", "* The trace generated by LoadGen must be stored in the DRAM")]),
        "gen2": ("LoadGen issues queries from a trace held in DRAM",
                 [cite("inference_rules", "The LoadGen is provided in C++ with Python bindings and must be used by all"),
                  cite("inference_rules", "* The trace generated by LoadGen must be stored in the DRAM")]),
        "gen3": ("reference HTTP client, streaming responses",
                 [cite("endpoints_rules", "- The client must use the MLPerf Endpoints reference client"),
                  cite("endpoints_readme", "Multi-process HTTP workers"),
                  cite("endpoints_rules", "- Fixed-concurrency performance runs must use streaming responses")]),
    },
}
put("descriptive_cells", {row: {g: {"text": t, "sources": s} for g, (t, s) in cells.items()}
                          for row, cells in DESC.items()}, "descriptive",
    note="short descriptions of the benchmark definitions; each quote is checked present at the stated line of "
         "the rules or README as published in data/raw (latest versions; earlier rule versions are not in data/raw)")
nd = V("corpus", "network_division_summary")
put("network_division_note", {"rounds": sorted(nd["rows_by_round"]), "rows": nd["rows"]}, "derived",
    source="corpus network_division_summary", note="LoadGen over a network ran in a separate Network division")

# ============================================================ weight footprint check (row omitted unless sourced)
size_re = re.compile(r"\b\d+(?:\.\d+)?\s?(?:GB|GiB|TB)\b")
hits = []
for doc in ("inference_readme", "endpoints_readme", "multiturn_readme", "edge_example_readme"):
    for i, ln in enumerate(TEXT[doc]):
        if size_re.search(ln):
            hits.append({"file": "data/raw/" + INPUTS[doc], "line": i + 1})
models_in_results = set(e.model.str.lower()) | set(c.model_raw.str.lower())
edge_model = "qwen3.6-27b"
put("weight_footprint_check", {"size_statements": hits,
                               "only_model_with_size": edge_model,
                               "that_model_in_results": edge_model in models_in_results,
                               "row_included": False}, "check",
    note="the only weight size stated in data/raw READMEs is for an edge example model that has no result; "
         "parameter counts are not footprints, so the footprint row is omitted (PREREG cell rule)")
assert all("Edge_Agentic" in h["file"] for h in hits) and edge_model not in models_in_results

# ============================================================ by workload type
# The paper now names a generation by its workload TYPE and an era by TIME (suites_state METHOD.md). The keys below
# repeat the table's measurable cells per type, with Closed datacenter Inference rows typed by family. The type of
# each family comes from suites_state entrants_by_suite (every generative or stateful Inference benchmark with its
# type); a family not listed there is predictive. Era bands of the Inference rounds come from suites_state
# era_boundaries (start dates derived from the data). No type is assigned in this file.
TYPES = ["predictive", "generative", "stateful"]
TYPE_NAMES = {"predictive": "Gen I Predictive", "generative": "Gen II Generative",
              "stateful": "Gen III Stateful agentic"}
ENT_INF = V("suites_state", "entrants_by_suite")["inference"]
TYPE_OF = {f: "predictive" for f in LM}
for x in ENT_INF:
    if x["benchmark"] in TYPE_OF:
        TYPE_OF[x["benchmark"]] = x["type"]
assert all(TYPE_OF[f] == "generative" for f in V("lesson1", "llm_families"))
c["type"] = c.fam.map(TYPE_OF)
assert c.type.notna().all()
EB = V("suites_state", "era_boundaries")
ERA_START = {"predictive": None, "generative": EB["generative_era_start"]["date"],
             "stateful": EB["stateful_era_start"]["date"]}


def era_of(date):
    d10 = str(date)[:10]
    if d10 >= ERA_START["stateful"]:
        return "stateful"
    if d10 >= ERA_START["generative"]:
        return "generative"
    return "predictive"


era_rounds = {t: [r for r in rounds if era_of(round_dates[r]) == t] for t in TYPES}
era_rounds_all = {t: [r for r, dt in all_dates.items() if dt and era_of(dt) == t] for t in TYPES}
first_entry = {t: min((life[f]["entry"] for f in LM if TYPE_OF[f] == t), key=rounds.index) for t in TYPES}
put("type_definitions", {"names": TYPE_NAMES, "family_type": TYPE_OF,
                         "rule": "generation = workload type (suites_state PREREG); era = time, from the first "
                                 "round a type entered (suites_state era_boundaries)"},
    "definition", source="suites_state entrants_by_suite (inference), era_boundaries",
    note="Gen III is stateful agentic serving; the Endpoints rules call multi-turn workloads agentic benchmarks")
put("era_rounds", {t: {"closed_dc_rounds": era_rounds[t], "all_rounds": era_rounds_all[t],
                       "start_date": ERA_START[t] or all_dates[era_rounds_all[t][0]],
                       "first_inference_entry_round": first_entry[t],
                       "first_inference_entry_date": round_dates[first_entry[t]][:10]} for t in TYPES},
    "derived", source="suites_state era_boundaries; inference release_date; lesson1 lifecycle.entry",
    note="an Inference round belongs to the latest era whose start date is on or before its release date; the "
         "stateful era starts with Storage v3.0, so Inference v6.1 is the first stateful-era Inference round")
put("closed_dc_rows_by_type", {t: int((c.type == t).sum()) for t in TYPES}, "count",
    filt="division=='closed' & track=='datacenter' (exact); type by family")
put("closed_dc_rows_by_type_and_era", {t: {e: int(((c.type == t) & (c.release.isin(era_rounds[e]))).sum())
                                           for e in TYPES} for t in TYPES}, "count",
    note="rows of each type (outer key) in the rounds of each era (inner key); predictive rows continue in later eras")
assert sum(R["closed_dc_rows_by_type"]["value"].values()) == V("corpus", "inf_rows_closed_dc")

rep_t = {}
for t in TYPES:
    sr = {f: sum(LM[f].values()) for f in LM if TYPE_OF[f] == t}
    if len(sr) < TOP_K:
        rep_t[t] = {"families": [{"family": f, "public_name": names[f], "class_label": labels[f],
                                  "score": int(v)} for f, v in sorted(sr.items(), key=lambda kv: (-kv[1], kv[0]))],
                    "tie_at_third": False, "families_of_type": len(sr)}
        continue
    top, tie = top_families(sr)
    rep_t[t] = {"families": top, "tie_at_third": tie, "families_of_type": len(sr)}
put("representative_by_type", rep_t, "derived", source="lesson1 submitters_matrix (all Closed datacenter rounds)",
    note="top three families of each type by submitter-rounds over every round; fewer when the type has fewer")

put("ge72_by_type", {t: ge72(c[c.type == t]) for t in TYPES}, "derived",
    filt="Closed datacenter rows of the type, all rounds; numerator total_accelerators >= 72", formula="k / n * 100")
put("ge72_by_type_and_era", {t: {e: ge72(c[(c.type == t) & c.release.isin(era_rounds[e])])
                                 for e in TYPES if ((c.type == t) & c.release.isin(era_rounds[e])).any()}
                             for t in TYPES}, "derived",
    filt="Closed datacenter rows of the type (outer key) in the rounds of each era (inner key)", formula="k / n * 100")
put("sens_ge72_by_type_positive_acc", {t: ge72(c[(c.type == t) & (c.total_accelerators > 0)]) for t in TYPES},
    "derived", filt="denominator restricted to total_accelerators > 0")

# precision per type: the lesson2 per-round official exports (v5.0 to v6.1), typed by this unit's family rules
pf = []
for rel in ("v5.0", "v5.1", "v6.0"):
    x = pd.DataFrame(json.load(open(RAW + INPUTS["prec_" + rel])))
    x = x[(x.Category == "closed") & (x.Suite == "datacenter")]
    pf.append(pd.DataFrame(dict(release=rel, wdt=x.weight_data_types.astype(str), model=x.Model.astype(str))))
x = pd.read_csv(RAW + INPUTS["prec_v6.1"], dtype=str)
x = x[(x.Division == "closed") & (x.SystemType == "datacenter")]
pf.append(pd.DataFrame(dict(release="v6.1", wdt=x.weight_data_types.astype(str), model=x.Model.astype(str))))
PF = pd.concat(pf, ignore_index=True)
PF["fam"] = PF.model.str.replace("_", ".", regex=False).map(family)
PF["type"] = PF.fam.map(TYPE_OF)
PF["cls"] = PF.wdt.map(prec_class)
assert PF.type.notna().all()
for rel in pc:
    assert int((PF.release == rel).sum()) == sum(pc[rel].values()), rel
    assert PF[PF.release == rel].cls.value_counts().to_dict() == {k: v for k, v in pc[rel].items() if v}, rel
prec_t = {}
for t in TYPES:
    sub = PF[PF.type == t]
    vc = sub.cls.value_counts().to_dict()
    prec_t[t] = dict(dominant(vc), rounds_recorded=sorted(sub.release.unique()),
                     share_pct_by_class={k: 100.0 * v / len(sub) for k, v in sorted(vc.items())},
                     by_round={r: dominant(g.cls.value_counts().to_dict()) for r, g in sub.groupby("release")})
put("precision_by_type", prec_t, "derived",
    source="inference/inference_v5.0|v5.1|v6.0_summary_results.json; inference/inference_v6.1.csv",
    filt="Category/Division=='closed' and Suite/SystemType=='datacenter'; class per lesson2 rule; per-round class "
         "counts asserted equal to lesson2 prec_counts",
    note="v5.0 to v6.1 only (earlier rounds record no precision); unstated in the denominator")

s24f = V("lesson1", "inf_surv24_families")
turn_t = {}
for t in TYPES:
    fs = [f for f in s24f if TYPE_OF[f] == t]
    turn_t[t] = {"alive": sum(bool(s24f[f]["alive"]) for f in fs), "followed": len(fs), "families": fs}
from scipy.stats import fisher_exact  # noqa: E402
a, b = turn_t["predictive"], turn_t["generative"]
p_t = float(fisher_exact([[a["alive"], a["followed"] - a["alive"]], [b["alive"], b["followed"] - b["alive"]]])[1])
put("turnover_24_months_by_type", dict(turn_t, fisher_p_predictive_vs_generative=p_t,
                                       stateful_note="no stateful family has 24 months of results"),
    "derived", source="lesson1 inf_surv24_families", formula="two-sided Fisher exact test on alive/gone counts",
    note="families followed 24 months after entry and still measured, split by type instead of entry year; exit dated "
         "at the family's last round. kept as the last-round sensitivity of turnover_24_months_by_type_in_force")
assert turn_t["stateful"]["followed"] == 0
# the same split under the half-life headline's exit convention (a workload counts as
# measured until the round after its last result; lesson1 inf_surv24_families_in_force). This is the headline; the
# last-round dating above (turnover_24_months_by_type) is kept as the named sensitivity sensitivity_last_round_exit.
s24i = V("lesson1", "inf_surv24_families_in_force")
assert set(s24i) == set(s24f)
turn_i = {}
for t in TYPES:
    fs = [f for f in s24i if TYPE_OF[f] == t]
    turn_i[t] = {"alive": sum(bool(s24i[f]["alive"]) for f in fs), "followed": len(fs), "families": fs}
ai_, bi_ = turn_i["predictive"], turn_i["generative"]
p_i = float(fisher_exact([[ai_["alive"], ai_["followed"] - ai_["alive"]], [bi_["alive"], bi_["followed"] - bi_["alive"]]])[1])
put("turnover_24_months_by_type_in_force",
    dict(turn_i, fisher_p_predictive_vs_generative=p_i,
         exit_convention="measured until the round after the last result (half-life headline, in_force)",
         sensitivity_last_round_exit={t: {k: turn_t[t][k] for k in ("alive", "followed")} for t in TYPES} | {
             "fisher_p_predictive_vs_generative": p_t, "key": "turnover_24_months_by_type"},
         stateful_note="no stateful family has 24 months of results"),
    "derived", source="lesson1 inf_surv24_families_in_force", formula="two-sided Fisher exact test on alive/gone counts",
    note="headline convention for Table I and the text; turnover_24_months_by_type is the last-round "
         "sensitivity")
assert turn_i["stateful"]["followed"] == 0

# ============================================================ manifest
def git(*a):
    try:
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


man = {
    "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "prereg": "artifact/analyses/generations/PREREG.md", "prereg_sha256": PREREG_SHA256,
    "code_sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
    "command": "cd artifact/analyses/generations && /usr/local/bin/python3 analysis.py",
    "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
    "platform": platform.platform(),
    "inputs": {k: {"path": "data/raw/" + v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "derived_inputs": {"artifact/analyses/%s/results.json" % u: sha256(ROOT + "artifact/analyses/%s/results.json" % u)
                       for u in UNITS},
}


def jsonable(x):
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return str(x)


with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=1, default=jsonable)
for k in R:
    print(k, "=", json.dumps(R[k]["value"], default=jsonable)[:300])
print("wrote", OUT)

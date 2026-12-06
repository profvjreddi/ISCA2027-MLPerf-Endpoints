#!/usr/bin/env python3
"""Suites and state per request (Section II-A, generations table): (Q1) how much one request carries per
workload generation, in quantities the benchmark definitions state; (Q2) the round in which generative and
stateful workloads entered each MLPerf suite (Inference, Training, Storage, Endpoints) and their Closed result
counts per round.

Pre-registration: PREREG.md (SHA-256 asserted below). Reads data/raw (read-only) and the audited results.json of
corpus, lesson1, endpoints, session_workload and findings-work (read, never recomputed here). Writes results.json
next to this script. No outcome number is typed by hand: every stated value is parsed from a quoted line of a
data/raw file (file and line recorded, presence asserted) or copied from an audited key. The hand-written content
is the workload type of each benchmark (PREREG rule), regex rules on raw names, and the quoted anchor words.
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
import sys
from datetime import datetime, timezone

import pandas as pd

sys.path.insert(0, os.path.join(_PAPER_ROOT, "artifact", "common"))
from inference_rows import load_inference  # noqa: E402

ROOT = _PAPER_ROOT + "/"
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
PREREG = os.path.join(HERE, "PREREG.md")
PREREG_SHA256 = "66004062168caecd3351a2d4c3c822cc7156a34d95348877194863fafda239a9"
INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_v05_tableau": "inference/inference_v0.5_tableau.csv",
    "inference_rules": "inference/inference_policies_inference_rules.adoc",
    "inference_readme": "inference/inference_README.md",
    "training": "training/mlperf_training_all_versions.csv",
    "training_post_readme": "training/training_llm_post_training_README.md",
    "storage": "storage/mlperf_storage_all_versions.csv",
    "storage_kv_readme": "storage/storage_kv_cache_benchmark_README.md",
    "storage_vdb_readme": "storage/storage_vdb_benchmark_README.md",
    "edge_agentic_readme": "endpoints/agentic_specs/endpoints_11_Edge_Agentic_Example_README.md",
}
UNITS = ["corpus", "lesson1", "endpoints", "session_workload", "findings-work"]
TYPES = ["predictive", "generative", "stateful"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


assert sha256(PREREG) == PREREG_SHA256, "PREREG.md changed after registration"
R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None):
    rec = {"value": value, "kind": kind}
    for k, v in (("N", n), ("filter", filt), ("source", source), ("note", note)):
        if v is not None:
            rec[k] = v
    R[key] = rec


def res(unit):
    return json.load(open(ROOT + "artifact/analyses/%s/results.json" % unit))["results"]


U = {u: res(u) for u in UNITS}
V = lambda u, k: U[u][k]["value"]  # noqa: E731
LINES = {k: open(RAW + v, encoding="utf-8").read().split("\n") for k, v in INPUTS.items() if v.endswith((".md", ".adoc"))}


def quote(doc, anchor, start=0, stop=None):
    """First line (1-based) at or after `start` whose text contains `anchor`; returns (line_no, text)."""
    for i, ln in enumerate(LINES[doc][start:stop], start + 1):
        if anchor in ln:
            return i, ln
    raise SystemExit("anchor not found in %s: %r" % (INPUTS[doc], anchor))


def cite(doc, line_no, anchor):
    return {"file": "data/raw/" + INPUTS[doc], "line": line_no, "quote": anchor}


def norm_org(s):
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


# ============================================================ workload types (PREREG rule)
# Inference families: corpus INF_FAMILY regexes on canonical_model (same family names as corpus/lesson1 where they
# exist), then the type of each family.
INF_FAMILY = [
    (r"^(resnet-50-v1\.5|resnet50|resnet|closed-model:-resnet-50-v1\.5)$", "resnet50"),
    (r"^(mobilenet-v1|closed-model:-mobilenet-v1)$", "mobilenet-v1"),
    (r"^(ssd-w/-mobilenet-v1|ssd-small|closed-model:-ssd-w/-mobilenet-v1)$", "ssd-mobilenet"),
    (r"^(ssd-w/-resnet-34|ssd-large|closed-model:-ssd-w/-resnet-34)$", "ssd-resnet34"), (r"^(nmt|closed-model:-nmt)$", "gnmt"),
    (r"^bert", "bert"), (r"^3d-u", "3d-unet"), (r"^dlrm-99", "dlrm-v1"), (r"^dlrm-v2", "dlrm-v2"),
    (r"^dlrm-v3", "dlrm-v3"), (r"^rnn-t$", "rnnt"), (r"^retinanet$", "retinanet"), (r"^gptj", "gptj"),
    (r"^llama2-70b", "llama2-70b"), (r"^stable-diffusion-xl$", "sdxl"), (r"^mixtral", "mixtral-8x7b"),
    (r"^llama3\.1-405b$", "llama3.1-405b"), (r"^llama3\.1-8b", "llama3.1-8b"), (r"^rgat$", "rgat"),
    (r"^pointpainting$", "pointpainting"), (r"^deepseek-r1$", "deepseek-r1"), (r"^whisper$", "whisper"),
    (r"^gpt-oss-120b$", "gpt-oss-120b"), (r"^(vlm|qwen3-vl-235b-a22b)$", "qwen3-vl-235b"),
    (r"^(text-to-video|wan-2\.2-t2v-a14b)$", "wan2.2-t2v"), (r"^yolo", "yolo"),
    (r"^agentic-edge$", "agentic-edge"), (r"^end-to-end-question", "e2e-rag-qna"),
    (r"^end-to-end-vector", "e2e-rag-db"),
]
LLM = set(V("lesson1", "llm_families"))  # decoder-only text LLM families (lesson1 names, as here)
INF_TYPE_HAND = {"qwen3-vl-235b": "generative", "sdxl": "generative", "wan2.2-t2v": "generative",
                 "agentic-edge": "stateful", "e2e-rag-qna": "stateful", "e2e-rag-db": "stateful"}


def inf_family(m):
    for pat, fam in INF_FAMILY:
        if re.search(pat, str(m)):
            return fam
    raise SystemExit("unmapped canonical_model: %r" % m)


def inf_type(fam, sens=()):
    if fam in INF_TYPE_HAND:
        t = INF_TYPE_HAND[fam]
        if t == "stateful" and (("s4" in sens and fam.startswith("e2e")) or ("s5" in sens and fam == "agentic-edge")):
            return "generative"
        return t
    if fam in LLM:
        return "generative"
    if ("s1" in sens and fam == "whisper") or ("s2" in sens and fam == "gnmt") or ("s3" in sens and fam == "dlrm-v3"):
        return "generative"
    return "predictive"


TRN_TYPE = {  # canonical_benchmark (Tableau master export) -> type
    "gpt3_175b": "generative", "stable_diffusion_v2": "generative", "stable_diffusion": "generative",
    "llama2_70b_lora": "generative", "llama31_405b": "generative", "flux1": "generative", "llama31_8b": "generative",
    "gpt_oss_20b": "generative", "deepseek_v3_671b": "generative", "qwen3_5_397b_grpo": "stateful",
}
TRN_FAMILY = {"bert_1": "bert", "bert_large": "bert", "stable_diffusion_v2": "stable_diffusion",
              "resnet_50_v1_5": "resnet50", "ssd_w_resnet_34": "ssd_resnet34", "mini_go": "minigo",
              "mask_r_cnn": "maskrcnn"}


def trn_type(b, sens=()):
    if b in TRN_TYPE:
        return TRN_TYPE[b]
    if "s2" in sens and b in ("gnmt", "transformer"):
        return "generative"
    if "s3" in sens and b == "dlrm_v4_hstu":
        return "generative"
    return "predictive"


STO_TYPE = {"training": "predictive", "checkpointing": "generative", "kv_cache": "stateful",
            "vector_database": "stateful"}

# ============================================================ data
# Same rows as corpus (v0.5 from the Tableau export): artifact/common/inference_rows.py
d, _v05 = load_inference(RAW)
closed = d[d.division == "closed"].copy()
closed["family"] = closed.canonical_model.map(inf_family)
INF_KEY = ["release", "track", "public_id", "system_name", "model_raw", "scenario", "accuracy"]
INF_ROUNDS = list(closed.groupby("release").release_date.first().sort_values().index)
INF_DATES = {r: str(closed[closed.release == r].release_date.iloc[0])[:10] for r in INF_ROUNDS}

t = pd.read_csv(RAW + INPUTS["training"])
tab = t[t.source.str.startswith("mlcommons")].copy()
assert V("corpus", "trn_hpca_rows_not_in_tableau") == 0  # the historical export adds no unmatched row
tab["org"] = tab.submitter.map(norm_org)
Tc = tab[(tab.division == "closed") & (tab.org != "reference")].copy()
TRN_KEY = ["round", "public_id", "system", "canonical_benchmark"]
TRN_ROUNDS = list(tab.groupby("round").release_date.first().sort_values().index)
TRN_DATES = {r: str(tab[tab["round"] == r].release_date.iloc[0])[:10] for r in TRN_ROUNDS}

s = pd.read_csv(RAW + INPUTS["storage"])
sc = s[s.division == "closed"].copy()
STO_KEY = ["round", "public_id", "system", "workload_category", "workload", "num_hosts", "simulated_accelerator",
           "num_accelerators"]
STO_ROUNDS = list(s.groupby("round").release_date.first().sort_values().index)
STO_DATES = {r: str(s[s["round"] == r].release_date.iloc[0])[:10] for r in STO_ROUNDS}
assert set(sc.workload_category) <= set(STO_TYPE), set(sc.workload_category)


def counts(frame, keys, rnd, typer, rounds):
    u = frame.drop_duplicates(keys).copy()
    u["type"] = typer(u)
    out = {}
    for r in rounds:
        g = u[u[rnd] == r]
        out[r] = {ty: int((g["type"] == ty).sum()) for ty in TYPES}
    return out


def inf_counts(frame, sens=()):
    return counts(frame, INF_KEY, "release", lambda u: u.family.map(lambda f: inf_type(f, sens)), INF_ROUNDS)


def trn_counts(sens=()):
    return counts(Tc, TRN_KEY, "round", lambda u: u.canonical_benchmark.map(lambda b: trn_type(b, sens)), TRN_ROUNDS)


def sto_counts():
    return counts(sc, STO_KEY, "round", lambda u: u.workload_category.map(STO_TYPE), STO_ROUNDS)


cdc = closed[closed.track == "datacenter"]
C = {"inference_all_tracks": inf_counts(closed), "inference_dc": inf_counts(cdc), "training": trn_counts(),
     "storage": sto_counts()}

# Endpoints: curves per release from audited keys (no division field; a curve is one result).
ep = V("corpus", "ep_by_release")
assert V("endpoints", "v07_files_with_multiturn_marker")["n"] == 0
n_mt = V("session_workload", "n_multiturn_curves")
assert ep["v1.0"]["curves"] >= n_mt
C["endpoints"] = {"v0.7": {"predictive": 0, "generative": ep["v0.7"]["curves"], "stateful": 0},
                  "v1.0": {"predictive": 0, "generative": ep["v1.0"]["curves"] - n_mt, "stateful": n_mt}}
EP_DATES = {r: ep[r]["cohort_labels"][0][:7] for r in ep}

# Cross-check: per-type counts sum to corpus closed_results_by_lane_round for every suite and round.
crr = V("corpus", "closed_results_by_lane_round")
for lane in C:
    for r, cell in C[lane].items():
        assert sum(cell.values()) == crr[lane][r], (lane, r, cell, crr[lane][r])
put("closed_results_by_type", C, "count",
    filt="Closed division, reference implementations excluded; distinct corpus RESULT_KEYS per suite; Inference "
         "all tracks and datacenter only; Endpoints curves (v1.0 split by session_workload n_multiturn_curves)",
    source="inference, training (Tableau master export), storage; corpus ep_by_release",
    note="per round, the three types sum to corpus closed_results_by_lane_round (asserted)")
put("round_dates", {"inference": INF_DATES, "training": TRN_DATES, "storage": STO_DATES, "endpoints_cohort": EP_DATES},
    "declared", source="release_date columns; Endpoints cohort labels (corpus ep_by_release)")


# ============================================================ entry rounds per suite and type
def first_round(cnt, rounds, ty):
    for r in rounds:
        if cnt[r][ty] > 0:
            return r
    return None


def entrants(frame, keys, rnd, fam_of, typer, rounds):
    """Benchmarks of each non-predictive type with their first round and Closed results in that round."""
    u = frame.drop_duplicates(keys).copy()
    u["fam"] = fam_of(u)
    u["type"] = typer(u)
    out = []
    for fam, g in u[u["type"] != "predictive"].groupby("fam"):
        first = min(g[rnd], key=rounds.index)
        out.append({"benchmark": fam, "type": g["type"].iloc[0], "entry_round": first,
                    "results_in_entry_round": int((g[rnd] == first).sum()), "results_all_rounds": int(len(g)),
                    "last_round": max(g[rnd], key=rounds.index)})
    return sorted(out, key=lambda e: (rounds.index(e["entry_round"]), e["benchmark"]))


ENT = {
    "inference": entrants(closed, INF_KEY, "release", lambda u: u.family, lambda u: u.family.map(inf_type), INF_ROUNDS),
    "training": entrants(Tc, TRN_KEY, "round", lambda u: u.canonical_benchmark.map(lambda b: TRN_FAMILY.get(b, b)),
                         lambda u: u.canonical_benchmark.map(trn_type), TRN_ROUNDS),
    "storage": entrants(sc, STO_KEY, "round", lambda u: u.workload_category + ":" + u.workload.str.lower(),
                        lambda u: u.workload_category.map(STO_TYPE), STO_ROUNDS),
}
PUB_INF = V("lesson1", "family_public_names")
PUB_EXTRA = {"agentic-edge": "Qwen3.6-27B agentic edge"}  # lesson1 has no row for this edge-only family
TRN_PUBLIC = {"gpt3_175b": "GPT-3 175B", "stable_diffusion": "Stable Diffusion", "llama2_70b_lora": "Llama 2 70B LoRA",
              "llama31_405b": "Llama 3.1 405B", "flux1": "FLUX.1", "llama31_8b": "Llama 3.1 8B",
              "deepseek_v3_671b": "DeepSeek-V3 671B", "gpt_oss_20b": "GPT-OSS-20B",
              "qwen3_5_397b_grpo": "Qwen3.5-397B GRPO post-training"}
for e in ENT["inference"]:
    e["public_name"] = PUB_INF.get(e["benchmark"], PUB_EXTRA.get(e["benchmark"]))
    assert e["public_name"], e
for e in ENT["training"]:
    e["public_name"] = TRN_PUBLIC[e["benchmark"]]
put("inference_public_names", {**PUB_INF, **PUB_EXTRA}, "declared", source="lesson1 family_public_names",
    note="copied for the table script; agentic-edge named from the Inference README model row")
put("entrants_by_suite", ENT, "derived",
    filt="Closed, as closed_results_by_type; Inference all tracks; predictive benchmarks omitted",
    source="inference, training, storage",
    note="Storage benchmark = category:workload as spelled in the round (v2.0 and v3.0 spell the Llama 3 sizes "
         "differently)")

SUITE_ROUNDS = {"inference": (INF_ROUNDS, INF_DATES), "training": (TRN_ROUNDS, TRN_DATES),
                "storage": (STO_ROUNDS, STO_DATES)}
first = {}
for suite, lane in (("inference", "inference_all_tracks"), ("training", "training"), ("storage", "storage")):
    rounds, dates = SUITE_ROUNDS[suite]
    first[suite] = {}
    for ty in ("generative", "stateful"):
        r = first_round(C[lane], rounds, ty)
        first[suite][ty] = None if r is None else {
            "round": r, "date": dates[r], "results_in_round": C[lane][r][ty],
            "benchmarks": [e["benchmark"] for e in ENT[suite] if e["entry_round"] == r and e["type"] == ty]}
first["endpoints"] = {"generative": {"round": "v0.7", "date": EP_DATES["v0.7"], "results_in_round": C["endpoints"]["v0.7"]["generative"]},
                      "stateful": {"round": "v1.0", "date": EP_DATES["v1.0"], "results_in_round": n_mt}}
put("first_entry_by_suite", first, "derived", source="closed_results_by_type, entrants_by_suite",
    note="Endpoints dates are cohort months (corpus ep_by_release); Endpoints v0.7 has no multi-turn file "
         "(endpoints v07_files_with_multiturn_marker)")

# Inference datacenter-only entry rounds (the lane of lesson1), cross-checked with lesson1.
dc_first_gen = first_round(C["inference_dc"], INF_ROUNDS, "generative")
lf = V("lesson1", "llm_first_entry")
assert dc_first_gen == lf["round"] and INF_DATES[dc_first_gen] == lf["date"], (dc_first_gen, lf)
lc = V("lesson1", "lifecycle")
for e in ENT["inference"]:
    if e["benchmark"] in lc and e["benchmark"] not in ("agentic-edge",):
        dc_rows = cdc[cdc.family == e["benchmark"]]
        if len(dc_rows):
            assert min(dc_rows.release, key=INF_ROUNDS.index) == lc[e["benchmark"]]["entry"], e["benchmark"]
tl = V("lesson1", "trn_lifecycle")
for e in ENT["training"]:
    if e["benchmark"] in tl:
        assert e["entry_round"] == tl[e["benchmark"]]["entry"], (e, tl[e["benchmark"]])

# ============================================================ era boundaries (PREREG rule)
gen_start = {"round": lf["round"], "date": lf["date"], "suite": "inference",
             "benchmarks": first["inference"]["generative"]["benchmarks"]}
assert first["inference"]["generative"]["round"] == lf["round"]
st = []
for suite in ("inference", "training", "storage", "endpoints"):
    f = first[suite]["stateful"]
    if f is not None:
        st.append({"suite": suite, "round": f["round"], "date": f["date"], "results_in_round": f["results_in_round"]})
st.sort(key=lambda x: x["date"])
put("era_boundaries", {
    "generative_era_start": gen_start,
    "stateful_era_start": st[0],
    "stateful_entries_by_suite": st,
    "suites_with_stateful_workload": len(st),
    "stateful_entry_years": sorted({x["date"][:4] for x in st}),
    "first_generative_by_suite": {k: (first[k]["generative"] or {}).get("round") for k in first},
    "first_generative_dates_by_suite": {k: (first[k]["generative"] or {}).get("date") for k in first},
}, "derived", source="first_entry_by_suite; lesson1 llm_first_entry",
    note="generative era: first Inference round with a Closed LLM result; stateful era: earliest round in any "
         "suite with a Closed stateful result (Endpoints: first multi-turn release)")

# Predictive workloads continue in later eras: predictive Closed results per round after each era start.
pred_after = {}
for lane, rounds, dates in (("inference_all_tracks", INF_ROUNDS, INF_DATES), ("training", TRN_ROUNDS, TRN_DATES)):
    gen_r = [r for r in rounds if dates[r] >= gen_start["date"]]
    pred_after[lane] = {"rounds_from_generative_era": gen_r,
                        "predictive_results": {r: C[lane][r]["predictive"] for r in gen_r},
                        "predictive_share_pct": {r: 100.0 * C[lane][r]["predictive"] / sum(C[lane][r].values())
                                                 for r in gen_r}}
put("predictive_after_generative_era", pred_after, "derived", source="closed_results_by_type",
    note="rounds dated on or after the generative era start")

# ============================================================ sensitivities
sens = {}
for tag in ("s1", "s2", "s3", "s4", "s5"):
    ci = inf_counts(closed, (tag,))
    ct = trn_counts((tag,))
    sens[tag] = {
        "inference_first_generative": first_round(ci, INF_ROUNDS, "generative"),
        "inference_first_stateful": first_round(ci, INF_ROUNDS, "stateful"),
        "training_first_generative": first_round(ct, TRN_ROUNDS, "generative"),
        "training_first_stateful": first_round(ct, TRN_ROUNDS, "stateful"),
    }
    base = {"inference_first_generative": first["inference"]["generative"]["round"],
            "inference_first_stateful": first["inference"]["stateful"]["round"],
            "training_first_generative": first["training"]["generative"]["round"],
            "training_first_stateful": first["training"]["stateful"]["round"]}
    sens[tag]["changed"] = sorted(k for k in base if sens[tag][k] != base[k])
# the paper classes speech recognition by task (predictive) and states the alternative in which Whisper,
# which decodes its transcript token by token, counts as generative (rule s1).
_c1 = inf_counts(closed, ("s1",))
sens["s1"]["predictive_share_pct"] = {r: 100.0 * _c1[r]["predictive"] / sum(_c1[r].values())
                                      for r in pred_after["inference_all_tracks"]["rounds_from_generative_era"]}
c45 = inf_counts(closed, ("s4", "s5"))
sens["s4_and_s5"] = {"inference_first_stateful": first_round(c45, INF_ROUNDS, "stateful")}
put("sens_type_rules", sens, "derived",
    note="s1 Whisper generative; s2 translation (Inference NMT, Training GNMT and Transformer) generative; s3 "
         "DLRM v3 and DLRM-v4 HSTU generative; s4 RAG not stateful; s5 agentic edge not stateful")

# ============================================================ Q1: state per request
# Predictive and generative: Inference rules appendix "Datacenter Bandwidth Requirements", ingress table.
i0, _ = quote("inference_rules", "=== Ingress Bandwidth")
i1, _ = quote("inference_rules", "=== Egress Bandwidth", i0)
RULE_MODEL = {"Resnet50-v1.5": "resnet50", "Retinanet": "retinanet", "3D UNET": "3d-unet", "BERT": "bert",
              "Llama3.1-8B": "llama3.1-8b", "Llama2-70b": "llama2-70b", "Llama3.1-405B": "llama3.1-405b",
              "Mixtral-8x7B": "mixtral-8x7b", "DeepSeek-r1": "deepseek-r1", "GPT-OSS-120B": "gpt-oss-120b",
              "QWen3-VL-235B-A22B": "qwen3-vl-235b", "DLRMv3": "dlrm-v3", "WAN-2.2-T2V-A14B": "wan2.2-t2v",
              "RGAT": "rgat", "E2E-RAG": "e2e-rag"}


def numeric_size(cell):
    c = re.sub(r"footnote:\w*\[[^\]]*\]", "", cell).strip().strip("_").strip()
    if c.lower() == "negligible":
        return None, None
    if "dtype_size" in c:
        prod = 1
        for f in c.replace("*dtype_size", "").split("*"):
            prod *= int(f)
        return prod, "values (times the data type size in bytes)"
    return int(c), "bytes"


ingress = {}
for ln in range(i0 + 1, i1):
    row = LINES["inference_rules"][ln - 1]
    if not row.startswith("|") or row.startswith("|==") or row.startswith("|Area"):
        continue
    cells = [x.strip() for x in row.strip("|").split("|")]
    model = cells[1]
    num, unit = numeric_size(cells[4])
    fam = RULE_MODEL[model]
    ty = inf_type(fam) if fam != "e2e-rag" else "stateful"
    msl = re.search(r"max_seq_len=(\d+)", cells[2])
    dims = re.search(r"\((\d+)x(\d+)\)", cells[2])
    ingress[fam] = {"model_in_rules": model, "dataset": cells[2], "input_size": num, "unit": unit,
                    "max_seq_len_tokens": int(msl.group(1)) if msl else None,
                    "image_pixels": [int(dims.group(1)), int(dims.group(2))] if dims else None,
                    "type": ty, "source": cite("inference_rules", ln, cells[4])}
assert len(ingress) == len(RULE_MODEL)
for fam, v in ingress.items():  # entry round from this unit's Inference entrants or the lifecycle
    v["inference_entry_round"] = next((e["entry_round"] for e in ENT["inference"] if e["benchmark"] == fam),
                                      lc.get(fam, {}).get("entry"))

# max_new_tokens table and reference generation lengths.
mnt = {}
NAME2FAM = {"Llama3.1-8B": "llama3.1-8b", "Llama2-70b": "llama2-70b", "Llama3.1-405B": "llama3.1-405b",
            "Mixtral-8x7B": "mixtral-8x7b", "DeepSeek": "deepseek-r1", "GPT-OSS-120B": "gpt-oss-120b"}
for ln, row in enumerate(LINES["inference_rules"], 1):
    m = re.match(r"^\|[^|]*\(([^)]+)\)\s*\|(max_new_tokens[^|]*)\|\s*(\d+)\s*\|", row)
    if m:
        fam = NAME2FAM[m.group(1).strip()]
        mnt.setdefault(fam, []).append({"setting": m.group(2).strip(), "tokens": int(m.group(3)),
                                        "source": cite("inference_rules", ln, row.split("|")[2].strip() + " |" + m.group(3))})
ref_len = {}
for ln, row in enumerate(LINES["inference_rules"], 1):
    m = re.search(r"\|(Llama2-70b|Llama3\.1-405B|Mixtral-8x7B) \|.*tokens_per_sample=([\d.]+)", row)
    if m:
        fam = NAME2FAM[m.group(1)]
        ref_len.setdefault(fam, {"tokens_per_sample": float(m.group(2)),
                                 "source": cite("inference_rules", ln, "tokens_per_sample=" + m.group(2))})

pred_inputs = {f: v for f, v in ingress.items() if v["type"] == "predictive" and v["input_size"] is not None}
gen_llm = {f: v for f, v in ingress.items() if f in LLM}
put("state_predictive", {
    "inference_input_per_sample": pred_inputs,
    "input_values_min": min(pred_inputs.items(), key=lambda kv: kv[1]["input_size"] if kv[1]["unit"].startswith("values") else 1e30)[0],
    "kept_between_requests": "none",
}, "declared", source=INPUTS["inference_rules"],
    note="numeric input size per sample from the ingress table; values multiply by a data type size the table "
         "leaves open, so bytes are not stated (DLRM v3 is stated in bytes)")

# Storage v0.5 workload labels: bytes per training sample (a second source on a different quantity).
sto_labels = {}
for w in sorted(s[s["round"] == "v0.5"].workload.unique()):
    m = re.match(r"^(.*) \(([\d.]+) (KB|MB)/sample\)$", w)
    if m:
        sto_labels[m.group(1)] = {"size": float(m.group(2)), "unit": m.group(3) + " per sample", "label": w}
assert len(sto_labels) == 2
put("storage_v05_sample_sizes", sto_labels, "declared", source=INPUTS["storage"],
    note="Storage v0.5 workload labels; bytes per training sample of the emulated dataset, not an Inference query")

put("state_generative", {
    "llm_max_input_tokens": {f: {"max_input_tokens": v["input_size"], "inference_entry_round": v["inference_entry_round"],
                                 "dataset": v["dataset"], "source": v["source"]} for f, v in gen_llm.items()},
    "llm_max_new_tokens": mnt,
    "llm_reference_tokens_per_sample": ref_len,
    "max_input_tokens_range": [min(v["input_size"] for v in gen_llm.values()), max(v["input_size"] for v in gen_llm.values())],
    "first_llm_with_input_size": min(gen_llm, key=lambda f: INF_ROUNDS.index(gen_llm[f]["inference_entry_round"])),
    "kept_between_requests": "none (KV cache within one request only)",
}, "declared", source=INPUTS["inference_rules"],
    note="ingress max_seq_len per sample (tokens) and max_new_tokens; both are caps, not means. GPT-J is not in the "
         "ingress table, so the first LLM listed there is the earliest-entered one that is")

# Stateful: Endpoints multi-turn sessions (audited keys) and stated caps outside Endpoints.
itw = V("session_workload", "input_tokens_per_turn_windowed")
otf = V("session_workload", "output_tokens_per_turn_full_run")
ln_turns, _ = quote("training_post_readme", "| Maximum agent turns |")
ln_ctx, _ = quote("training_post_readme", "| Benchmark context length |")
ln_mt, _ = quote("training_post_readme", "multi-turn software-engineering rollouts")
turns_trn = int(re.search(r"\|\s*([\d,]+)\s*\|\s*$", LINES["training_post_readme"][ln_turns - 1]).group(1).replace(",", ""))
ctx_trn = int(re.search(r"\|\s*([\d,]+)\s*\|\s*$", LINES["training_post_readme"][ln_ctx - 1]).group(1).replace(",", ""))
ln_edge, edge_row = quote("edge_agentic_readme", "| performance |")
ec = [x.strip() for x in edge_row.strip().strip("|").split("|")]
edge_peak = re.match(r"~([\d.]+)K", ec[4])
ln_replay, _ = quote("edge_agentic_readme", "replays recorded multi-turn agentic-coding")
ln_inf_edge, _ = quote("inference_readme", "recorded agentic-coding replay (performance)")
ln_kv, _ = quote("storage_kv_readme", "This cache grows with conversation length")
ln_kv_users = [quote("storage_kv_readme", "'num-users':", ln)[0] for ln in
               [quote("storage_kv_readme", "%d: {" % k)[0] for k in (1, 2, 3)]]
kv_users = [int(re.search(r"(\d+)", LINES["storage_kv_readme"][x - 1]).group(1)) for x in ln_kv_users]
EPN = {v["label_before_round15"]: v["public_name"] for v in V("endpoints", "display_names")["models"].values()}
assert set(itw["by_model"]) <= set(EPN) and set(otf) <= set(EPN)
put("endpoints_model_public_names", {k: EPN[k] for k in sorted(set(itw["by_model"]) | set(otf))}, "declared",
    source="endpoints display_names", note="maps the session_workload model labels to public model names")
put("state_stateful", {
    "endpoints_sessions": {
        "assistant_turns_per_session_mean": V("session_workload", "mean_assistant_turns_per_session"),
        "context_tokens_at_turn_median_of_point_medians": {m: v["median_of_point_medians"] for m, v in itw["by_model"].items()},
        "context_tokens_per_turn_point_mean_range": V("endpoints", "agentic_isl_mean_range_tokens"),
        "context_tokens_single_turn_range": [min(v["min_turn"] for v in itw["by_model"].values()),
                                             max(v["max_turn"] for v in itw["by_model"].values())],
        "input_over_output_per_turn_range": V("findings-work", "e4_input_over_output_range"),
        "output_tokens_per_turn_median_of_point_medians": {m: v["median_of_point_medians"] for m, v in otf.items()},
        "curves_measuring_context": itw["n_curves"], "points_measuring_context": itw["n_points"],
        "multiturn_curves": n_mt,
        "keys": ["session_workload mean_assistant_turns_per_session", "session_workload input_tokens_per_turn_windowed",
                 "session_workload output_tokens_per_turn_full_run", "endpoints agentic_isl_mean_range_tokens",
                 "findings-work e4_input_over_output_range"],
    },
    "context_over_gen2_max_input": {
        m: {"over_llama2_70b_max_input": v["median_of_point_medians"] / ingress["llama2-70b"]["input_size"],
            "over_largest_llm_max_input": v["median_of_point_medians"] / max(x["input_size"] for x in gen_llm.values())}
        for m, v in itw["by_model"].items()},
    "training_multiturn_rollout": {"max_agent_turns": turns_trn, "benchmark_context_tokens": ctx_trn,
                                   "sources": [cite("training_post_readme", ln_turns, "Maximum agent turns"),
                                               cite("training_post_readme", ln_ctx, "Benchmark context length"),
                                               cite("training_post_readme", ln_mt, "multi-turn software-engineering rollouts")]},
    "edge_agentic_replay": {"conversations": int(ec[2]), "generated_turns": int(ec[3]),
                            "peak_input_tokens_k": float(edge_peak.group(1)) if edge_peak else None,
                            "sources": [cite("edge_agentic_readme", ln_edge, edge_row.strip()),
                                        cite("edge_agentic_readme", ln_replay, "replays recorded multi-turn agentic-coding"),
                                        cite("inference_readme", ln_inf_edge, "recorded agentic-coding replay (performance)")],
                            "note": "the Inference v6.1 agentic edge row names a recorded agentic-coding replay; the "
                                    "Endpoints edge example README describes that replay. That they are the same "
                                    "replay is assumed from the matching description"},
    "storage_kv_cache": {"users_per_workload": kv_users,
                         "sources": [cite("storage_kv_readme", ln_kv, "This cache grows with conversation length")]
                         + [cite("storage_kv_readme", x, "'num-users':") for x in ln_kv_users]},
    "kept_between_requests": "conversation context across turns",
}, "measured/declared", note="Endpoints values are measured (copied from audited keys: 2 of 12 multi-turn curves "
                              "record context length); the rest are stated caps or settings in data/raw READMEs")

# Context growth inside Inference: max input and output caps of LLMs by entry round.
growth = []
for f in sorted(gen_llm, key=lambda f: INF_ROUNDS.index(gen_llm[f]["inference_entry_round"])):
    outs = [x["tokens"] for x in mnt.get(f, []) if "accuracy" not in x["setting"]]
    growth.append({"benchmark": f, "entry_round": gen_llm[f]["inference_entry_round"],
                   "max_input_tokens": gen_llm[f]["input_size"], "max_new_tokens": max(outs) if outs else None})
put("inference_llm_caps_by_entry", growth, "declared", source=INPUTS["inference_rules"],
    note="max_new_tokens in performance mode where the rules give two settings (GPT-OSS-120B)")

# Not stated anywhere in data/raw (recorded, not estimated).
put("not_stated", {
    "kv_cache_bytes_per_request": "no file states KV bytes per token for a benchmark model with its precision",
    "gen1_input_bytes": "the ingress table gives values times a data type size it leaves open",
    "gpt_j_max_input_tokens": "GPT-J is not in the current rules ingress table (retired before the rules version in data/raw)",
    "endpoints_context_on_10_of_12_curves": "input length is not reported on 103 of 119 multi-turn points (findings-work e4)",
    "endpoints_context_growth_within_session": "per-trajectory files are not in data/raw (session_workload METHOD)",
}, "check")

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
    "prereg": "artifact/analyses/suites_state/PREREG.md", "prereg_sha256": PREREG_SHA256,
    "code_sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain")),
    "command": "cd artifact/analyses/suites_state && /usr/local/bin/python3 analysis.py",
    "python": platform.python_version(), "pandas": pd.__version__, "platform": platform.platform(),
    "inputs": {k: {"path": "data/raw/" + v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "derived_inputs": {"artifact/analyses/%s/results.json" % u: sha256(ROOT + "artifact/analyses/%s/results.json" % u)
                       for u in UNITS},
}
with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=1, default=str)
for k in R:
    print(k, "=", json.dumps(R[k]["value"], default=str)[:400])
print("wrote", OUT)

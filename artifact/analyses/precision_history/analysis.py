#!/usr/bin/env python3
"""Unit precision_history: the weight precision Closed datacenter MLPerf Inference submissions declared, v0.5 to v5.1,
read from the results repositories rather than the public exports (which carry no precision before v5.0).

Reads data/raw/inference/results_repos_precision/<round>.tar.gz (byte copies from the MLCommons
inference_results_<round> repositories; see SOURCE.json there and artifact/repro/fetch_results_repos_precision.sh).
Population: every closed/<org>/results/<system>/<benchmark>/<scenario>/performance/run_1/mlperf_log_summary.txt whose
system description closed/<org>/systems/<system>.json has system_type exactly "datacenter" (as lesson2 Part B; the
'datacenter,edge' systems are a sensitivity series), in a datacenter scenario (Offline, Server, Interactive). Precision: weight_data_types of the matching measurement JSON.
Class: the lowest bit width the free text names, tested 4, 6, 8, 16, 32 bits in that order, the lesson2 rule widened
for the older free text ("float8", "half", "float", "8-bit"). Text saying the weights are unchanged ("No change.")
is its own class, since the reference weights it points to are not named.

Cross-checks, asserted: v5.0 and v5.1 class counts equal lesson2's (official exports); the v4.1 evidence README
quantizes to FP8 a model whose measurement JSON declares fp16 (why the pre-v5.0 field is not plotted).
Reads artifact/analyses/lesson2/results.json and data/raw/inference/mlperf_inference_all_14_rounds_tableau.csv.gz.
Standard library only. No outcome number is typed here.
Run: /usr/local/bin/python3 analysis.py
"""
import csv
import gzip
import hashlib
import json
import os
import pathlib as _pathlib
import platform
import re
import tarfile
from collections import Counter, defaultdict
from datetime import datetime, timezone

_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])
ROOT = _PAPER_ROOT + "/"
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
SUB = "inference/results_repos_precision/"
ROUNDS = ["v0.5", "v0.7", "v1.0", "v1.1", "v2.0", "v2.1", "v3.0", "v3.1", "v4.0", "v4.1", "v5.0", "v5.1"]
EARLY = ["v0.7", "v1.0", "v1.1", "v2.0", "v2.1", "v3.0", "v3.1", "v4.0", "v4.1"]  # repo field only, no export
OFFICIAL = ["v5.0", "v5.1"]                                                        # also in the official exports
TABLEAU = "inference/mlperf_inference_all_14_rounds_tableau.csv.gz"
EVIDENCE = SUB + "evidence/v4.1_NVIDIA_code_llama2-70b_tensorrt_README.md"
L2 = os.path.join(ROOT, "artifact/analyses/lesson2/results.json")
CLASSES = [
    ("4-bit", r"fp4|int4|uint4|nvfp4|mxfp4|(?<!\d)4[- ]?bit"),
    ("6-bit", r"fp6|mxfp6|(?<!\d)6[- ]?bit"),
    ("8-bit", r"int8|uint8|fp8|float8|mxfp8|e4m3|e5m2|\bi8\b|\bu8\b|\bf8\b|(?<!\d)8[- ]?bit"),
    ("16-bit", r"fp16|bf16|bfloat16|float16|\bhalf\b|(?<!\d)16[- ]?bit|\bint16\b"),
    ("32-bit", r"fp32|float32|\bf32\b|(?<!\d)32[- ]?bit|\bfloat\b|\bsingle\b|\bint32\b"),
]
UNCHANGED = r"no change|unchanged|same as (the )?reference"
FILT = ("closed results with a performance run_1 summary whose systems/<system>.json has system_type exactly "
        "'datacenter', in the Offline, Server, or Interactive scenario")
R = {}
READ = []


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def put(key, value, kind, filt=None, n=None, note=None, source=None):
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


def klass(text):
    t = (text or "").strip().lower()
    if not t or t in ("dummy", "n/a", "na", "none", "-"):
        return "unstated"
    for name, pat in CLASSES:
        if re.search(pat, t):
            return name
    if re.search(UNCHANGED, t):
        return "unchanged"
    return "unclassified"


def scan(rnd):
    """Rows of one round: one per performance summary with a system description."""
    rel = SUB + rnd + ".tar.gz"
    READ.append(rel)
    files = {}
    with tarfile.open(RAW + rel, "r:gz") as tf:
        for m in tf.getmembers():
            if m.isfile():
                files[m.name] = tf.extractfile(m).read()
    systems, meas, rows = {}, {}, []
    for name, data in files.items():
        p = name.split("/")
        if len(p) == 5 and p[3] == "systems" and p[4].endswith(".json"):
            try:
                systems[(p[2], p[4][:-5])] = json.loads(data.decode("utf-8", "replace"))
            except ValueError:
                systems[(p[2], p[4][:-5])] = {}
        elif len(p) == 8 and p[3] == "measurements" and p[7].endswith(".json"):
            meas[(p[2], p[4], p[5], p[6])] = json.loads(data.decode("utf-8", "replace"))
    for name, data in files.items():
        p = name.split("/")
        if p[-1] != "mlperf_log_summary.txt" or p[3] != "results":
            continue
        org, system, bench, scen = p[2], p[4], p[5], p[6]
        sd = systems.get((org, system), {})
        stype = str(sd.get("system_type", "")).strip().lower().replace(" ", "") if isinstance(sd, dict) else ""
        m = meas.get((org, system, bench, scen))
        wdt = str(m["weight_data_types"]) if m else None
        rows.append({"org": org, "system": system, "benchmark": bench, "scenario": scen, "system_type": stype,
                     "valid": b"Result is : VALID" in data, "wdt": wdt,
                     "class": klass(wdt) if wdt is not None else "no-measurement-json",
                     "transform": str(m.get("weight_transformations", "")) if m else ""})
    return rows


def shares(rows):
    c = Counter(r["class"] for r in rows)
    n = len(rows)
    return dict(c), ({k: 100.0 * v / n for k, v in c.items()} if n else {}), n


def write():
    man = {"script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
           "script_sha256": sha256(os.path.abspath(__file__)),
           "code_git_note": "script_sha256 identifies the code",
           "command": "/usr/local/bin/python3 analysis.py",
           "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "python": platform.python_version(),
           "inputs": {"data/raw/" + p: sha256(RAW + p) for p in sorted(set(READ))}}
    json.dump({"manifest": man, "results": R}, open(OUT, "w"), indent=1, sort_keys=False)
    print("wrote", OUT, len(R), "keys")


READ.append(SUB + "SOURCE.json")
with open(RAW + SUB + "SOURCE.json") as fh:
    SOURCE = json.load(fh)
by_round = {r: scan(r) for r in ROUNDS}
DC_SCEN = {"offline", "server", "interactive"}
dc = {r: [x for x in rows if x["system_type"] == "datacenter" and x["scenario"].lower() in DC_SCEN]
      for r, rows in by_round.items()}
dce = {r: [x for x in rows if set(x["system_type"].split(",")) >= {"datacenter"} and x["scenario"].lower() in DC_SCEN]
       for r, rows in by_round.items()}
put("edge_scenario_rows_dropped", {r: sum(1 for x in rows if x["system_type"] == "datacenter"
                                          and x["scenario"].lower() not in DC_SCEN) for r, rows in by_round.items()},
    "count", note="SingleStream or MultiStream summaries under a datacenter-typed system, left out")

counts, pcts, totals = {}, {}, {}
for r in ROUNDS:
    counts[r], pcts[r], totals[r] = shares(dc[r])
put("repo_commits", {r: SOURCE["upstream"][r]["commit"] for r in ROUNDS}, "label", source=SUB + "SOURCE.json")
put("system_type_values", {r: dict(Counter(x["system_type"] for x in by_round[r])) for r in ROUNDS}, "count",
    note="rows per system_type value per round, all summaries with a system description")
put("prec_hist_totals", totals, "count", filt=FILT)
put("prec_hist_counts", counts, "count", filt=FILT)
put("prec_hist_shares_pct", pcts, "derived", filt=FILT)
put("rounds_without_datacenter_rows", [r for r in ROUNDS if totals[r] == 0], "label", filt=FILT,
    note="v0.5 predates the datacenter and edge categories")
put("invalid_summaries_in_population", sum(1 for r in ROUNDS for x in dc[r] if not x["valid"]), "count", filt=FILT)
put("rows_without_measurement_json", {r: counts[r].get("no-measurement-json", 0) for r in ROUNDS}, "count", filt=FILT)
put("unclassified_or_unchanged_strings",
    {r: dict(Counter(x["wdt"] for x in dc[r] if x["class"] in ("unclassified", "unchanged"))) for r in ROUNDS},
    "label", filt=FILT)

# Cross-check 1: the rounds that also have official exports must give the same class counts as lesson2.
READ_L2 = json.load(open(L2))["results"]
l2c = READ_L2["prec_counts"]["value"]
nz = lambda d: {k: v for k, v in d.items() if v}
for r in OFFICIAL:
    assert nz(counts[r]) == nz(l2c[r]), (r, counts[r], l2c[r])
put("matches_official_exports", {r: {"repo_counts": counts[r], "export_counts": l2c[r], "equal": True}
                                 for r in OFFICIAL}, "count", source="artifact/analyses/lesson2/results.json",
    note="asserted equal; same population and class rule as lesson2 Part B")

# Cross-check 2: coverage against the published table (non-power Closed datacenter rows per round).
READ.append(TABLEAU)
tab = Counter()
with gzip.open(RAW + TABLEAU, "rt", newline="") as fh:
    for row in csv.DictReader(fh):
        if row["division"] == "closed" and row["track"] == "datacenter" and "watt" not in (row["units"] or "").lower():
            tab[row["release"]] += 1
put("coverage_vs_published_table", {r: {"repo": totals[r], "table_nonpower": tab[r],
                                        "pct": (100.0 * totals[r] / tab[r]) if tab[r] else None} for r in ROUNDS},
    "derived", source=TABLEAU, note="table rows: division closed, track datacenter, units not Watts")
put("table_gap_recovered_by_datacenter_edge",
    {r: {"gap": tab[r] - totals[r], "added_by_widening": len(dce[r]) - totals[r]} for r in ROUNDS if tab[r] > totals[r]},
    "count", source=TABLEAU, note="rounds where the repository count falls short of the published table")
put("sensitivity_with_datacenter_edge", {r: {"N": len(dce[r]), "shares_pct": shares(dce[r])[1]} for r in ROUNDS},
    "derived", note="population widened to system_type values that include datacenter")

# The early-round summary the paper may print: declared 32-bit (plus 'No change.' from an fp32-or-other reference)
# was rare in every round from v0.7 to v4.1, and 8-bit or narrower held most results.
wide = {r: pcts[r].get("32-bit", 0.0) + pcts[r].get("unchanged", 0.0) for r in EARLY}
w32 = max(wide, key=wide.get)
put("early_max_32bit_or_unchanged_pct", wide[w32], "derived", filt=FILT + "; rounds v0.7-v4.1",
    note=f"max over rounds of (32-bit + 'No change.') share; reached in {w32}")
put("early_max_32bit_or_unchanged_round", w32, "label")
put("early_max_32bit_pct", max(pcts[r].get("32-bit", 0.0) for r in EARLY), "derived", filt=FILT + "; v0.7-v4.1")
low8 = {r: pcts[r].get("8-bit", 0.0) + pcts[r].get("6-bit", 0.0) + pcts[r].get("4-bit", 0.0) for r in EARLY}
m8 = min(low8, key=low8.get)
put("early_min_8bit_or_narrower_pct", low8[m8], "derived", filt=FILT + "; rounds v0.7-v4.1",
    note=f"min over rounds of the share declaring 8 bits or fewer; reached in {m8}")
put("early_min_8bit_or_narrower_round", m8, "label")
put("first_dc_round_8bit_pct", pcts["v0.7"].get("8-bit", 0.0), "derived", filt=FILT + "; v0.7")

# Where the declared 16-bit share came from, by benchmark (the strict-accuracy variants and the LLMs).
b16 = defaultdict(dict)
for r in EARLY:
    for b, c in sorted(Counter(x["benchmark"] for x in dc[r] if x["class"] == "16-bit").items()):
        b16[r][b] = c
put("early_16bit_rows_by_benchmark", dict(b16), "count", filt=FILT)

put("early_4bit_transformations", {r: dict(Counter(x["transform"] for x in dc[r] if x["class"] == "4-bit"))
                                   for r in EARLY if any(x["class"] == "4-bit" for x in dc[r])}, "label", filt=FILT,
    note="the first 4-bit rows describe quantizing a 32-bit model, so a declared width says nothing about the "
         "width a later submission started from")
# Why the pre-v5.0 field is not plotted: it can name the starting weights rather than the precision that ran.
READ.append(EVIDENCE)
ev = open(RAW + EVIDENCE, encoding="utf-8").read()
assert "--qformat fp8" in ev
nv = [x for x in dc["v4.1"] if x["org"] == "NVIDIA" and x["benchmark"].startswith("llama2-70b")]
nv_fp16 = [x for x in nv if x["class"] == "16-bit"]
assert nv and len(nv_fp16) == len(nv)
put("v41_llama2_declared_fp16_but_readme_fp8", {"nvidia_llama2_rows_v41": len(nv), "declared_16bit": len(nv_fp16),
                                                 "readme_has_qformat_fp8": True,
                                                 "transformations_seen": sorted({x["transform"] for x in nv})},
    "count", source=EVIDENCE,
    note="one submitter's v4.1 Llama 2 70B rows all declare fp16 weights while its code README quantizes to FP8")
q = {r: {"16_or_32_bit_rows": sum(1 for x in dc[r] if x["class"] in ("16-bit", "32-bit")),
         "of_which_transformations_name_quantization": sum(1 for x in dc[r] if x["class"] in ("16-bit", "32-bit")
                                                           and "quantiz" in x["transform"].lower())}
     for r in ROUNDS}
put("wide_rows_with_quantization_transform", q, "count", filt=FILT,
    note="16- or 32-bit rows whose weight_transformations names quantization; the declared type may be the "
         "starting weights")
put("use_in_paper", "Not plotted. Fig. 3b keeps v5.0 onward, where the field matches the official exports. "
    "The paper states only what was declared: the peak share declaring 32 bits or unchanged weights, and the lowest "
    "share declaring 8 bits or fewer, over v0.7 to v4.1. It draws no conclusion about what ran or about the width "
    "later submissions started from.", "label")
write()

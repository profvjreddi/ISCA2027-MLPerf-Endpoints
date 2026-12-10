#!/usr/bin/env python3
"""Unit precision_history: the weight precision Closed datacenter MLPerf Inference submissions declared, v0.5 to v5.1,
read from the results repositories rather than the public exports (which carry no precision before v5.0).

Reads data/raw/inference/results_repos_precision/<round>.tar.gz (byte copies from the MLCommons
inference_results_<round> repositories; see SOURCE.json there and artifact/repro/fetch_results_repos_precision.sh).
Population: every closed/<org>/results/<system>/<benchmark>/<scenario>/performance/run_1/mlperf_log_summary.txt whose
system description closed/<org>/systems/<system>.json has system_type exactly "datacenter" (dc, as lesson2 Part B)
or includes it (dce, closer to the published table's track == datacenter rows), in a datacenter scenario (Offline,
Server, Interactive). The early-round bounds the paper prints hold under both. Precision: weight_data_types of the matching measurement JSON.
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
N = r"(?!\d)"   # a width is never read out of a longer number (fp64 is not fp6, 16-bit is not 6-bit)
CLASSES = [
    ("4-bit", r"(?:nv|mx)?fp4" + N + r"|u?int4" + N + r"|(?<!\d)4[- ]?bit"),
    ("6-bit", r"(?:mx)?fp6" + N + r"|u?int6" + N + r"|(?<!\d)6[- ]?bit"),
    ("8-bit", r"u?int ?8" + N + r"|(?:mx)?fp8" + N + r"|(?<!b)float[- ]?8" + N + r"|e4m3|e5m2|\b[iuf]8\b|(?<!\d)8[- ]?bit"),
    ("16-bit", r"fp ?16" + N + r"|bf ?16" + N + r"|b?float[- ]?16" + N + r"|\bhalf\b|(?<!\d)16[- ]?bit|u?int ?16" + N),
    ("32-bit", r"fp ?32" + N + r"|float[- ]?32" + N + r"|\bf32\b|(?<!\d)32[- ]?bit|\bfloat\b(?![- ]?\d)|\bsingle\b|u?int ?32" + N),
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
    if not t or t in ("dummy", "n/a", "na", "none", "-", "nan", "unspecified"):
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
    note="class counts per round asserted equal (not a row-by-row join); same population and class rule as lesson2 Part B")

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
_g = [(tab[r] - totals[r], len(dce[r]) - totals[r]) for r in ROUNDS if tab[r] > totals[r]]
put("table_gap_recovered_pooled", {"gap": sum(a for a, _ in _g), "added_by_widening": sum(b for _, b in _g),
                                   "pct": 100.0 * sum(b for _, b in _g) / sum(a for a, _ in _g)}, "derived",
    source=TABLEAU, note="summed over the rounds where the repository count falls short")
put("dce_vs_table", {r: {"dce": len(dce[r]), "table_nonpower": tab[r]} for r in ROUNDS}, "count", source=TABLEAU)
put("sensitivity_with_datacenter_edge", {r: {"N": len(dce[r]), "shares_pct": shares(dce[r])[1]} for r in ROUNDS},
    "derived", note="population widened to system_type values that include datacenter")

# The early-round statements the paper prints. They must hold under both populations: dc (system_type exactly
# 'datacenter', the lesson2 rule, which matches the official exports for v5.0 and v5.1) and dce (system types that
# include 'datacenter', closer in most rounds to the published table's track == datacenter rows; see dce_vs_table).
def wide_pct(rows):
    c, n = Counter(x["class"] for x in rows), len(rows)
    return 100.0 * (c["32-bit"] + c["unchanged"]) / n


def narrow_pct(rows):
    c, n = Counter(x["class"] for x in rows), len(rows)
    return 100.0 * (c["8-bit"] + c["6-bit"] + c["4-bit"]) / n


POPS = {"dc": dc, "dce": dce}
per = {name: {r: {"wide_pct": wide_pct(pop[r]), "narrow_pct": narrow_pct(pop[r]), "N": len(pop[r])} for r in EARLY}
       for name, pop in POPS.items()}
put("early_by_population", per, "derived",
    note="wide = 32-bit as lowest declared width or 'No change.'; narrow = 8 bits or fewer; rounds v0.7-v4.1")
hi = max(((v["wide_pct"], name, r) for name, d in per.items() for r, v in d.items()))
lo = min(((v["narrow_pct"], name, r) for name, d in per.items() for r, v in d.items()))
put("early_max_wide_both_pct", hi[0], "derived", filt="both populations, rounds v0.7-v4.1",
    note=f"highest share declaring 32-bit or unchanged weights; reached in {hi[2]} under {hi[1]}")
put("early_min_narrow_both_pct", lo[0], "derived", filt="both populations, rounds v0.7-v4.1",
    note=f"lowest share declaring 8 bits or fewer; reached in {lo[2]} under {lo[1]}")
put("early_max_wide_both_where", {"round": hi[2], "population": hi[1]}, "label")
put("early_min_narrow_both_where", {"round": lo[2], "population": lo[1]}, "label")
put("early_max_32bit_only_both_pct", max(100.0 * Counter(x["class"] for x in pop[r])["32-bit"] / len(pop[r])
                                         for pop in POPS.values() for r in EARLY), "derived",
    filt="both populations, rounds v0.7-v4.1")
put("first_dc_round_8bit_pct", pcts["v0.7"].get("8-bit", 0.0), "derived", filt=FILT + "; v0.7")

# What the free text says, per round and class, so every class assignment can be read (early rounds, both pops).
put("weight_strings_by_class", {r: {c: dict(Counter(x["wdt"] for x in dce[r] if x["class"] == c))
                                    for c in sorted({x["class"] for x in dce[r]})} for r in EARLY}, "label",
    filt="dce population, rounds v0.7-v4.1")
WIDTHS = [name for name, _ in CLASSES]
put("multi_width_strings", {r: dict(Counter(x["wdt"] for x in dce[r]
                                            if sum(bool(re.search(pat, (x["wdt"] or "").lower())) for _, pat in CLASSES) > 1))
                            for r in EARLY}, "label", filt="dce population, rounds v0.7-v4.1",
    note="strings naming more than one width; the class is the lowest named")

# Where the declared 16-bit share came from, by benchmark (the strict-accuracy variants and the LLMs).
b16 = defaultdict(dict)
for r in EARLY:
    for b, c in sorted(Counter(x["benchmark"] for x in dc[r] if x["class"] == "16-bit").items()):
        b16[r][b] = c
put("early_16bit_rows_by_benchmark", dict(b16), "count", filt=FILT)
put("early_4bit_transformations", {r: dict(Counter(x["transform"] for x in dce[r] if x["class"] == "4-bit"))
                                   for r in EARLY if any(x["class"] == "4-bit" for x in dce[r])}, "label",
    filt="dce population",
    note="the first 4-bit rows describe quantizing a 32-bit model, so a declared width says nothing about the "
         "width a later submission started from")

# Systems in one organization whose names differ only in case (they collide in a checkout on a case-insensitive
# file system, which is why the fetch reads git objects).
cv = {}
for r in ROUNDS:
    names = defaultdict(set)
    for x in by_round[r]:
        names[(x["org"], x["system"].lower())].add((x["system"], x["system_type"]))
    groups = [sorted(v) for v in names.values() if len({n for n, _ in v}) > 1]
    if groups:
        cv[r] = groups
put("case_variant_systems", cv, "label", note="[system name, system_type] per case-variant group")

# Why the pre-v5.0 field is not plotted: it can name the starting weights rather than the weights that were served.
READ.append(EVIDENCE)
ev = open(RAW + EVIDENCE, encoding="utf-8").read()
assert "--qformat fp8" in ev
nv = [x for x in dc["v4.1"] if x["org"] == "NVIDIA" and x["benchmark"].startswith("llama2-70b")]
assert nv and all(x["class"] == "16-bit" for x in nv)
put("v41_llama2_declared_fp16_but_readme_fp8", {"rows": len(nv), "weight_data_types_seen": sorted({x["wdt"] for x in nv}),
                                                 "weight_transformations_seen": sorted({x["transform"] for x in nv}),
                                                 "readme_has_qformat_fp8": True},
    "label", source=EVIDENCE,
    note="one submitter's v4.1 Llama 2 70B rows all declare 16-bit weights while its code README quantizes to FP8")
QUANT = re.compile(r"(?<!no )(?<!un)quantiz")
q = {r: {"16_or_32_bit_rows": sum(1 for x in dce[r] if x["class"] in ("16-bit", "32-bit")),
         "of_which_transformations_name_quantization": sum(1 for x in dce[r] if x["class"] in ("16-bit", "32-bit")
                                                           and QUANT.search(x["transform"].lower()))}
     for r in EARLY}
qa = sum(v["16_or_32_bit_rows"] for v in q.values())
qb = sum(v["of_which_transformations_name_quantization"] for v in q.values())
put("wide_rows_with_quantization_transform", q, "count", filt="dce population, rounds v0.7-v4.1",
    note="16- or 32-bit rows whose weight_transformations names quantization (not 'no quantization')")
put("wide_rows_quantization_pooled_pct", 100.0 * qb / qa, "derived", n=qa, filt="dce population, rounds v0.7-v4.1")
put("wide_rows_quantization_min_round_pct",
    min(100.0 * v["of_which_transformations_name_quantization"] / v["16_or_32_bit_rows"]
        for v in q.values() if v["16_or_32_bit_rows"]), "derived", filt="dce population, rounds v0.7-v4.1")
put("use_in_paper", "Not plotted. Fig. 3b keeps v5.0 onward, where the field matches the official exports' class "
    "counts. The paper states only bounds on what was declared over v0.7 to v4.1 that hold under both populations, "
    "rounded outward: at most early_max_wide_both_pct declaring 32-bit or unchanged weights, at least "
    "early_min_narrow_both_pct declaring 8 bits or fewer. It draws no conclusion about what ran or about the width "
    "later submissions started from.", "label")
write()

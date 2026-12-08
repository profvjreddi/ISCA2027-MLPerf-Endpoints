#!/usr/bin/env python3
"""Section 5a unit: what an Endpoints load curve shows that one operating point hides.

Reads only data/raw (read-only) and writes results.json next to this script.

E1  Apply the MLPerf Inference p99 TTFT/TPOT bounds (Server, Interactive) to every Endpoints
    single-turn curve on the two models that have Inference bounds (DeepSeek-R1, gpt-oss-120b),
    v0.7 and v1.0. Report, per curve, the best passing point as a fraction of the curve's peak
    system throughput. This is an analogy: Endpoints drives closed-loop concurrency on its own
    datasets, Inference Server drives Poisson arrivals.
E2  Declared per-point configuration (partitioning, drafter length, nodes in use) along each
    curve, and whether sharp p99 TTFT drops between adjacent load points coincide with a
    declared configuration change. Everything in E2 is declared by the submitter, not measured.
E5  v1.0 points that span more than one accelerator tray: disaggregated or not, and whether
    they fit inside one scale-up domain.
FIG Per-point series for Fig. 6 (panel a: three curves; panel b: one rack-scale curve's
    declared configuration strips with throughput).

One scoring path: every curve uses the same throughput (output tokens total / run duration),
the same per-user speed (1000 / p90 TPOT in ms), and the same pass rule (p99 TTFT <= bound and
p99 TPOT <= bound, inclusive). Hand-written content: the regexes, the drop threshold (0.75,
taken from the producer script s03 and fixed before this run), the curve choices for the
figure (fixed by the authors' plan, section 4), and the neutral display labels.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import csv
import glob
import hashlib
import json
import os
import platform
import re
import sys
from datetime import datetime, timezone

import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
V07 = RAW + "endpoints/endpoints_results_v0.7/"
V10 = RAW + "endpoints/endpoints_results_v1.0/"
INPUTS = {
    "inference_rules": "inference/inference_policies_inference_rules.adoc",
    "endpoints_v1.0_public": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "workload_matrix": "hardware_specs/master_workload_pruning_matrix.csv",
    "agentic_readme": "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md",
}
DROP_FACTOR = 0.75  # a "sharp drop": p99 TTFT at the next-higher load < 0.75 x the current value

# Figure curve choices, fixed by MEMO.md section 4 (Fig. 6) before this script ran.
FIG_A_CURVES = [
    "v1.0|2026-11-C0|Google|1.0.0.deepseek-r1.deepseek_r1_eval.1",
    "v0.7|NVIDIA|GB300-NVL72_GB300-288GB_aarch64x72_TRT|deepseek-r1",
    "v0.7|NVIDIA|GB300-NVL72_GB300-288GB_aarch64x72_TRT|gpt-oss-120b",
]
FIG_B_CURVE = "v1.0|2026-11-C0|NVIDIA|1.0.0.kimi-k3.agentic_combined.2"
# Submitter labels used in the paper (same rule as analysis/endpoints: most curves first,
# then earliest cohort, then name). Recomputed below and asserted.
ANON_EXPECTED = {"NVIDIA": "Sub-A", "Google": "Sub-B", "Intel": "Sub-C", "Krai": "Sub-D", "org": "Sub-E"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


FILES_READ = []


def jload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return json.load(f)


def yload(p):
    FILES_READ.append(p)
    with open(p) as f:
        return yaml.safe_load(f) or {}


def pct_ms(block, p):
    v = ((block or {}).get("percentiles") or {}).get(p)
    return None if v is None else v / 1e6


def metrics(rs):
    """One measurement path for both releases (raw result summary, ns -> ms)."""
    dur_s = rs["duration_ns"] / 1e9
    osl_total = rs["output_sequence_lengths"]["total"]
    m = {
        "duration_s": dur_s,
        "osl_total": osl_total,
        "sys_tps": osl_total / dur_s,
        "tps_reported": rs.get("tps"),
        "ttft_p90_ms": pct_ms(rs.get("ttft"), "90.0"),
        "ttft_p99_ms": pct_ms(rs.get("ttft"), "99.0"),
        "tpot_p90_ms": pct_ms(rs.get("tpot"), "90.0"),
        "tpot_p99_ms": pct_ms(rs.get("tpot"), "99.0"),
        "n_completed": rs.get("n_samples_completed"),
    }
    m["user_tps"] = 1000.0 / m["tpot_p90_ms"]
    return m


def norm(s):
    return re.sub(r"\s+", "", str(s))


# --------------------------------------------------------------------------------------
# Load every point, both releases
# --------------------------------------------------------------------------------------
points = []

for rs_path in sorted(glob.glob(V07 + "*/*/*/results/*/results_summary.json")):
    rel = os.path.relpath(rs_path, V07).split("/")
    sub, system, model, pdir = rel[0], rel[1], rel[2], rel[4]
    base = os.path.join(V07, sub, system, model)
    py_path = os.path.join(base, "points", pdir + ".yaml")
    py = yload(py_path) if os.path.exists(py_path) else {}
    sdp = os.path.join(os.path.dirname(rs_path), "system_desc.json")
    sd = jload(sdp) if os.path.exists(sdp) else {}
    conc = py.get("concurrency")
    if conc is None:
        conc = int(re.match(r"point_(\d+)", pdir).group(1))
    par = py.get("parallelism") or {}
    gt = par.get("gen_type")
    partition = drafter = None
    if gt:
        mt = re.search(r"-mtp(\d+)$", gt)
        drafter = int(mt.group(1)) if mt else None  # no -mtpN suffix: drafter not declared
        mode = re.sub(r"-mtp\d+$", "", gt)
        partition = (f"prefill {par.get('num_ctx_workers')}x{par.get('gpus_per_ctx')} | "
                     f"decode {par.get('num_gen_workers')}x{par.get('gpus_per_gen')} {mode}")
    acc = par.get("total_gpus")
    if acc is None:
        msz = re.match(r"(\d+)x", str(sd.get("system_size") or ""))
        acc = int(msz.group(1)) if msz else None
    p = {"release": "v0.7", "curve": f"v0.7|{sub}|{system}|{model}", "submitter": sub,
         "model": model, "concurrency": int(conc), "partition": partition,
         "partition_source": "points/<p>.yaml parallelism" if partition else None,
         "drafter_len": drafter, "nodes_used": None, "accelerators": acc,
         "dataset": py.get("dataset"), "src": os.path.relpath(rs_path, RAW)}
    p.update(metrics(jload(rs_path)))
    points.append(p)


DRAFT_KEYS = ("max_draft_len", "num_speculative_tokens", "speculative_num_steps", "num_nextn_predict_layers",
              "num_draft_tokens")


def find_draft(o):
    """Drafter length: first integer under a known key, searched depth-first through the block."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in DRAFT_KEYS and isinstance(v, int) and not isinstance(v, bool):
                return v
        for v in o.values():
            r = find_draft(v)
            if r is not None:
                return r
    if isinstance(o, list):
        for v in o:
            r = find_draft(v)
            if r is not None:
                return r
    return None


def kimi_summary_partition(s):
    """'P prefill workers[/ranks] x a GPUs, D decode workers x b GPUs' (NVIDIA / org wording)."""
    m1 = re.search(r"(\d+) prefill workers?(?:/ranks)? x (\d+) GPUs?", s)
    m2 = re.search(r"(\d+) decode workers? x (\d+) GPUs?", s)
    if m1 and m2:
        return f"prefill {m1.group(1)}x{m1.group(2)} | decode {m2.group(1)}x{m2.group(2)}"
    return None


def google_readme_tables(pkg):
    """Per-point topology rows from the Google packages' src/*/README.md tables."""
    out = {}
    for rd in glob.glob(os.path.join(pkg, "src", "*", "README.md")):
        FILES_READ.append(rd)
        lines = open(rd).read().splitlines()
        header = None
        for ln in lines:
            if not ln.startswith("|"):
                header = None
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if header is None:
                header = [c.lower() for c in cells]
                continue
            if set(ln.replace("|", "").strip()) <= set("-: "):
                continue
            m = re.match(r"^C?(\d+)$", cells[0])
            if not m:
                continue
            row = dict(zip(header, cells))
            c = int(m.group(1))
            if "ctx" in row and "gen" in row:  # DeepSeek-R1 table
                out[c] = f"prefill {norm(row['ctx'])} | decode {norm(row['gen'])}"
            elif "prefill (ctx)" in row and "decode (gen)" in row:  # Kimi table
                pre = re.sub(r",\s*n\d+.*$", "", row["prefill (ctx)"])
                dec = re.sub(r",\s*DSpark \d+", "", row["decode (gen)"])
                dec = re.sub(r",\s*n\d+.*$", "", dec)
                out[c] = f"prefill {norm(pre)} | decode {norm(dec)}"
            elif "workers × tp (dp/ep)" in row:
                out[c] = norm(row["workers × tp (dp/ep)"])
            elif "workers × tp" in row:
                out[c] = norm(row["workers × tp"])
    return out


def google_recipe_partition(pkg):
    """Per-point worker counts from the Google gpt-oss recipe YAMLs (18nodes/point_<C>/*.yaml)."""
    out = {}
    for y in glob.glob(os.path.join(pkg, "src", "*", "*nodes", "point_*", "*.yaml")):
        c = int(re.search(r"point_(\d+)", y).group(1))
        v = (yload(y).get("variables") or {})
        keys = ("NUM_CTX_SERVERS", "GPUS_PER_CTX_RANK", "NUM_GEN_SERVERS", "GPUS_PER_GEN_RANK")
        if all(k in v for k in keys):
            g = {k: v[k]["value"] for k in keys}
            out[c] = (f"prefill {g['NUM_CTX_SERVERS']}x{g['GPUS_PER_CTX_RANK']} | "
                      f"decode {g['NUM_GEN_SERVERS']}x{g['GPUS_PER_GEN_RANK']}")
    return out


g_cache = {}
for rs_path in sorted(glob.glob(V10 + "*/*/*/results/*/*/*/result_summary.json")):
    rel = os.path.relpath(rs_path, V10).split("/")
    cohort, sub, pkg = rel[0], rel[1], rel[2]
    d = os.path.dirname(rs_path)
    py = yload(os.path.join(d, "point.yaml"))
    sd = jload(os.path.join(d, "system_desc.json"))
    conc = int(py["concurrency"])
    sp = py.get("speculative_decoding")
    drafter = find_draft(sp) if (isinstance(sp, dict) and sp) else None
    nu = py.get("nodes_used")
    nodes_used = sum(x.get("nodes", 0) for x in nu) if isinstance(nu, list) else None
    cs = sd.get("config_summary")
    partition, psrc = None, None
    if isinstance(cs, str) and cs:
        partition = kimi_summary_partition(cs) or cs.split(";")[0].strip()
        psrc = "system_desc.json config_summary"
    elif isinstance(cs, dict):
        partition = json.dumps(cs, sort_keys=True)
        psrc = "system_desc.json config_summary (object)"
    if partition is None and sub == "Google":
        pk = os.path.join(V10, cohort, sub, pkg)
        if pk not in g_cache:
            t = google_readme_tables(pk)
            t_src = "src/*/README.md per-point table"
            if not t:
                t = google_recipe_partition(pk)
                t_src = "src/*/<n>nodes/point_<C>/*.yaml recipe variables"
            g_cache[pk] = (t, t_src)
        t, t_src = g_cache[pk]
        if conc in t:
            partition, psrc = t[conc], t_src
    acc = sum((a.get("accelerators_per_node") or 0) * (nt.get("number_of_nodes") or 0)
              for nt in sd.get("node_types") or [] for a in nt.get("accelerator_info") or [])
    p = {"release": "v1.0", "curve": f"v1.0|{cohort}|{sub}|{pkg}", "submitter": sub,
         "model": py.get("model_name"), "concurrency": conc, "partition": partition,
         "partition_source": psrc, "drafter_len": drafter,
         "spec_declared": bool(isinstance(sp, dict) and sp), "nodes_used": nodes_used,
         "nodes_provisioned": sum((nt.get("number_of_nodes") or 0) for nt in sd.get("node_types") or []),
         "accelerators": acc or None, "dataset": py.get("dataset_name") or py.get("dataset"),
         "disaggregated": sd.get("disaggregated"),
         "interconnect": ";".join(str(a.get("accelerator_interconnect")) for nt in sd.get("node_types") or []
                                  for a in nt.get("accelerator_info") or []),
         "hbm": ";".join(f"{a.get('accelerator_memory_capacity')} {a.get('accelerator_memory_type')}"
                         for nt in sd.get("node_types") or [] for a in nt.get("accelerator_info") or []),
         "src": os.path.relpath(rs_path, RAW)}
    p.update(metrics(jload(rs_path)))
    points.append(p)

v07 = [p for p in points if p["release"] == "v0.7"]
v10 = [p for p in points if p["release"] == "v1.0"]
curves = {}
for p in points:
    curves.setdefault(p["curve"], []).append(p)
for c in curves.values():
    c.sort(key=lambda p: p["concurrency"])

# Cross-check v1.0 against the public CSV: same points, same throughput.
csv_rows = list(csv.DictReader(open(RAW + INPUTS["endpoints_v1.0_public"])))
assert len(csv_rows) == len(v10), (len(csv_rows), len(v10))
by_src = {p["src"]: p for p in v10}
tps_rel_err = []
for r in csv_rows:
    p = by_src[r["source_path"]]
    tps_rel_err.append(abs(float(r["system_tps"]) - p["sys_tps"]) / p["sys_tps"])
    assert int(r["concurrency"]) == p["concurrency"]
rep_err = [abs(p["tps_reported"] - p["sys_tps"]) / p["sys_tps"] for p in v10 if p["tps_reported"]]

R = {}


def put(key, value, kind, **kw):
    R[key] = {"value": value, "kind": kind, **kw}


put("n_points_v07", len(v07), "count", source="endpoints_results_v0.7/*/*/*/results/*/results_summary.json")
put("n_points_v10", len(v10), "count", source="endpoints_results_v1.0/*/*/*/results/*/*/*/result_summary.json")
put("n_curves_v07", len({p["curve"] for p in v07}), "count")
put("n_curves_v10", len({p["curve"] for p in v10}), "count")
put("check_csv_vs_tree_tps_max_rel_err", max(tps_rel_err), "derived", N=len(tps_rel_err),
    note="public CSV system_tps vs output_sequence_lengths.total / duration from the point tree")
put("check_reported_vs_derived_tps_max_rel_err", max(rep_err), "derived", N=len(rep_err),
    note="v1.0 result_summary 'tps' vs total output tokens / duration; v0.7 summaries carry no tps field")

# --------------------------------------------------------------------------------------
# E1: Inference bounds on Endpoints curves
# --------------------------------------------------------------------------------------
rules_lines = open(RAW + INPUTS["inference_rules"]).read().splitlines()
B = {}
for i, ln in enumerate(rules_lines, 1):
    for name, key in (("|DeepSeek-r1 |", "deepseek-r1"), ("|GPT-OSS-120B |", "gpt-oss-120b")):
        m = re.search(r"Server: TTFT/TPOT: (\d+) ms/(\d+) ms\. Interactive: TTFT/TPOT: (\d+) ms/(\d+) ms", ln)
        if name in ln and m and key not in B:
            B[key] = {"rules_line": i, "Server": [int(m[1]), int(m[2])], "Interactive": [int(m[3]), int(m[4])]}
assert set(B) == {"deepseek-r1", "gpt-oss-120b"}
put("inference_bounds_ms", B, "rule", source=INPUTS["inference_rules"],
    note="p99 TTFT / p99 TPOT in ms; Inference uses Poisson arrivals, Endpoints closed-loop concurrency")


def model_family(m):
    m = m.lower()
    if "deepseek-r1" in m or "deepseek_r1" in m:
        return "deepseek-r1"
    if "gpt-oss" in m:
        return "gpt-oss-120b"
    return None


def passes(p, b):
    return p["ttft_p99_ms"] <= b[0] and p["tpot_p99_ms"] <= b[1]


e1 = []
nest_violations = 0
fail_server = {"ttft_only": 0, "tpot_only": 0, "both": 0}
fail_by_curve = []  # per-curve split of the same Server failures (reviewer fix 2026-11-21)
for cid, P in sorted(curves.items()):
    fam = model_family(P[0]["model"])
    if fam is None:
        continue
    b = B[fam]
    peak = max(P, key=lambda p: p["sys_tps"])
    row = {"curve": cid, "release": P[0]["release"], "submitter": P[0]["submitter"], "model": fam,
           "accelerators": P[0]["accelerators"], "n_points": len(P),
           "c_min": P[0]["concurrency"], "c_max": P[-1]["concurrency"],
           "peak_c": peak["concurrency"], "peak_tps": peak["sys_tps"]}
    for scen in ("Server", "Interactive"):
        ok = [p for p in P if passes(p, b[scen])]
        row[f"{scen}_n_pass"] = len(ok)
        if ok:
            best = max(ok, key=lambda p: p["sys_tps"])
            row[f"{scen}_best_c"] = best["concurrency"]
            row[f"{scen}_frac_of_peak"] = best["sys_tps"] / peak["sys_tps"]
        else:
            row[f"{scen}_best_c"] = row[f"{scen}_frac_of_peak"] = None
    fc = {"curve": cid, "release": P[0]["release"], "model": fam, "accelerators": P[0]["accelerators"],
          "ttft_only": 0, "tpot_only": 0, "both": 0}
    for p in P:
        s_ok, i_ok = passes(p, b["Server"]), passes(p, b["Interactive"])
        nest_violations += int(i_ok and not s_ok)
        p["slo_class"] = "Interactive" if i_ok else ("Server" if s_ok else "neither")
        if not s_ok:
            ft = p["ttft_p99_ms"] > b["Server"][0]
            fp = p["tpot_p99_ms"] > b["Server"][1]
            cls = "both" if ft and fp else ("ttft_only" if ft else "tpot_only")
            fail_server[cls] += 1
            fc[cls] += 1
    fail_by_curve.append(fc)
    e1.append(row)

assert nest_violations == 0  # every Interactive-passing point also passes Server
put("e1_curves", e1, "derived", N=len(e1),
    filter="v0.7 + v1.0 curves whose model has Inference bounds (DeepSeek-R1, gpt-oss-120b)",
    note="frac_of_peak = best passing point's sys_tps / the curve's max sys_tps")
put("e1_interactive_implies_server", True, "derived", N=sum(r["n_points"] for r in e1),
    note="checked per point: no point passes Interactive while failing Server")
put("e1_n_points", sum(r["n_points"] for r in e1), "count")
both = [r for r in e1 if r["Server_n_pass"] and r["Interactive_n_pass"]]
put("e1_curves_passing_both", len(both), "count", N=len(e1))
put("e1_same_point_both_bounds", sum(r["Server_best_c"] == r["Interactive_best_c"] for r in both),
    "derived", N=len(both))
put("e1_server_fail_breakdown", fail_server, "derived", N=sum(fail_server.values()),
    note="points failing Server, by which p99 bound they exceed")
_rack = [f for f in fail_by_curve if (f["accelerators"] or 0) >= 64]
_small = [f for f in fail_by_curve if (f["accelerators"] or 0) < 64]
_sum = lambda fs: {k: sum(f[k] for f in fs) for k in ("ttft_only", "tpot_only", "both")}
put("e1_server_fail_by_curve", fail_by_curve, "derived", N=sum(f["ttft_only"] + f["tpot_only"] + f["both"] for f in fail_by_curve),
    rack_curves=_sum(_rack), N_rack_curves=len(_rack), small_curves=_sum(_small), N_small_curves=len(_small),
    filter="same points as e1_server_fail_breakdown, split by curve; rack = >= 64 accelerators",
    note="a Server failure means a p99 bound is exceeded: the slowest 1% of first tokens (TTFT) or of "
         "per-token gaps (TPOT) is above the bound, not every request")
# On curves where both bounds select the same point: does the next published (higher-concurrency)
# point fail even the Server bound, and how large is the concurrency step to it?
gap_rows = []
for r in both:
    if r["Server_best_c"] != r["Interactive_best_c"]:
        continue
    P = curves[r["curve"]]
    i = [p["concurrency"] for p in P].index(r["Server_best_c"])
    nxt = P[i + 1] if i + 1 < len(P) else None
    gap_rows.append({"curve": r["curve"], "best_c": r["Server_best_c"],
                     "next_c": nxt["concurrency"] if nxt else None,
                     "next_fails_server": (not passes(nxt, B[r["model"]]["Server"])) if nxt else None,
                     "next_c_over_best_c": (nxt["concurrency"] / r["Server_best_c"]) if nxt else None})
put("e1_same_point_next_fails_server", sum(bool(g["next_fails_server"]) for g in gap_rows), "derived",
    N=len(gap_rows), rows=gap_rows,
    min_next_c_over_best_c=min(g["next_c_over_best_c"] for g in gap_rows if g["next_c_over_best_c"]),
    filter="curves where the Server and Interactive bounds select the same point (e1_same_point_both_bounds)",
    note="next published point = the next-higher concurrency on the curve; fails Server = p99 TTFT or p99 TPOT "
         "above the Server bound. This is an observation about the published grid, not a test of why.")
dsr1 = [r for r in e1 if r["model"] == "deepseek-r1"]
gpt_rack = [r for r in e1 if r["model"] == "gpt-oss-120b" and (r["accelerators"] or 0) >= 64]
gpt_small = [r for r in e1 if r["model"] == "gpt-oss-120b" and (r["accelerators"] or 0) < 64]
put("e1_dsr1_server_frac_range", [min(r["Server_frac_of_peak"] for r in dsr1), max(r["Server_frac_of_peak"] for r in dsr1)],
    "derived", N=len(dsr1), filter="DeepSeek-R1 curves (all rack-scale, 68 to 72 accelerators)")
put("e1_dsr1_accelerators", sorted({r["accelerators"] for r in dsr1}), "count", N=len(dsr1))
put("e1_gptoss_rack_server_frac_range", [min(r["Server_frac_of_peak"] for r in gpt_rack), max(r["Server_frac_of_peak"] for r in gpt_rack)],
    "derived", N=len(gpt_rack), filter="gpt-oss-120b curves on >= 64 accelerators")
put("e1_gptoss_small_server_frac", [r["Server_frac_of_peak"] for r in gpt_small], "derived", N=len(gpt_small),
    filter="gpt-oss-120b curves on < 64 accelerators", accelerators=[r["accelerators"] for r in gpt_small],
    interactive_n_pass=[r["Interactive_n_pass"] for r in gpt_small])
put("e1_server_frac_all", sorted(r["Server_frac_of_peak"] for r in e1), "derived", N=len(e1))

# --------------------------------------------------------------------------------------
# E2: declared configuration along each curve
# --------------------------------------------------------------------------------------
spec_pts = sum(p["spec_declared"] for p in v10)
spec_curves = len({p["curve"] for p in v10 if p["spec_declared"]})
put("e2_spec_points_v10", spec_pts, "count", N=len(v10), filter="point.yaml speculative_decoding is a non-empty mapping")
put("e2_spec_curves_v10", spec_curves, "count", N=len({p['curve'] for p in v10}))

lohi = {}
for rel in ("v0.7", "v1.0"):
    rows = []
    for cid, P in sorted(curves.items()):
        if P[0]["release"] != rel:
            continue
        lo, hi = P[0], P[-1]
        declared = lo["partition"] is not None and hi["partition"] is not None
        rows.append({"curve": cid, "declared": declared,
                     "partition_lo": lo["partition"], "partition_hi": hi["partition"],
                     "differs": (lo["partition"] != hi["partition"]) if declared else None,
                     "source": lo["partition_source"],
                     "n_distinct_partitions": len({p["partition"] for p in P if p["partition"] is not None}),
                     "drafter_lengths": sorted({p["drafter_len"] for p in P if p["drafter_len"] is not None})})
    lohi[rel] = rows
    dec = [r for r in rows if r["declared"]]
    put(f"e2_partition_lo_hi_differs_{rel.replace('.', '')}", sum(r["differs"] for r in dec), "count",
        N=len(dec), filter=f"{rel} curves whose lowest- and highest-load points both declare partitioning",
        n_curves_total=len(rows))
put("e2_partition_lo_hi_table", lohi, "count", note="declared configuration, not measured")
draft_var = [r["curve"] for r in lohi["v1.0"] if len(r["drafter_lengths"]) > 1]

# Prefill pool size at the lowest and highest load point of each curve that declares a prefill pool at both
# ends (issue #5): accelerators = workers x accelerators per worker, parsed from the declared partition string
# ("prefill 4x1", "prefill 1×8GPU...", "prefill 4×DEP2"). Declared configuration, not measured.
def _prefill_acc(part):
    m = re.search(r"prefill\s+(\d+)\s*[x×]\s*(?:DEP)?(\d+)", str(part))
    return int(m.group(1)) * int(m.group(2)) if m else None
pre_rows = []
for rel in ("v0.7", "v1.0"):
    for r in lohi[rel]:
        a, b = _prefill_acc(r["partition_lo"]), _prefill_acc(r["partition_hi"])
        if r["declared"] and a is not None and b is not None:
            pre_rows.append({"release": rel, "curve": r["curve"], "prefill_acc_lo": a, "prefill_acc_hi": b})
kimi_pre = [r for r in pre_rows if r["release"] == "v1.0" and "kimi-k3" in r["curve"]]
assert len({(r["prefill_acc_lo"], r["prefill_acc_hi"]) for r in kimi_pre}) == 1, kimi_pre
gpt_pre = [r for r in pre_rows if "gpt-oss-120b" in r["curve"]]
assert sum(r["prefill_acc_hi"] < r["prefill_acc_lo"] for r in pre_rows) == 0, "text says prefill never shrank"
put("e2_prefill_lo_hi", {"n": len(pre_rows),
                         "grew": sum(r["prefill_acc_hi"] > r["prefill_acc_lo"] for r in pre_rows),
                         "shrank": sum(r["prefill_acc_hi"] < r["prefill_acc_lo"] for r in pre_rows),
                         "kimi_v10_curves": len(kimi_pre), "kimi_lo": kimi_pre[0]["prefill_acc_lo"],
                         "kimi_hi": kimi_pre[0]["prefill_acc_hi"],
                         "gptoss_hi": sorted({r["prefill_acc_hi"] for r in gpt_pre}),
                         "gptoss_lo": sorted({r["prefill_acc_lo"] for r in gpt_pre}),
                         "rows": pre_rows}, "count",
    note="declared prefill accelerators (workers x accelerators per worker) at the lowest- and highest-concurrency "
         "point of each curve declaring a prefill pool at both ends, v0.7 and v1.0")

# Decode layout at the two ends of the v1.0 DeepSeek-R1 curve (issue #5): same decode accelerators, different
# worker count and size. Parsed from the declared partition strings ("decode 1×DEP64", "decode 4×DEP16").
def _decode(part):
    m = re.search(r"decode\s+(\d+)\s*[x×]\s*(?:DEP)?(\d+)", str(part))
    return (int(m.group(1)), int(m.group(2))) if m else None
_ds = [cid for cid, P in curves.items() if P[0]["release"] == "v1.0" and "deepseek-r1" in cid]
assert len(_ds) == 1, _ds
_P = curves[_ds[0]]
(_wl, _sl), (_wh, _sh) = _decode(_P[0]["partition"]), _decode(_P[-1]["partition"])
assert _wl * _sl == _wh * _sh and (_wl, _sl) != (_wh, _sh)
assert _wl == 1, "V-C text says one decode worker at the lowest load"
put("e2_dsr1_decode_lo_hi", {"curve": _ds[0], "decode_accelerators": _wl * _sl,
                             "lo_concurrency": _P[0]["concurrency"], "lo_workers": _wl, "lo_worker_size": _sl,
                             "hi_concurrency": _P[-1]["concurrency"], "hi_workers": _wh, "hi_worker_size": _sh},
    "count", note="declared decode partition at the lowest- and highest-concurrency points of the v1.0 DeepSeek-R1 curve")

# Drafter length at the lowest and highest load point, on v1.0 curves whose every point declares one
# (point.yaml is authoritative, as for e2_drafter_len_varies_v10).
dr_rows = []
for cid, P in sorted(curves.items()):
    if P[0]["release"] != "v1.0" or any(p["drafter_len"] is None for p in P):
        continue
    dr_rows.append({"curve": cid, "drafter_lo": P[0]["drafter_len"], "drafter_hi": P[-1]["drafter_len"]})
assert sum(r["drafter_hi"] > r["drafter_lo"] for r in dr_rows) == 0, "text says no curve drafts more at its highest load"
put("e2_drafter_lo_hi_v10", {"n": len(dr_rows),
                             "shorter_at_hi": sum(r["drafter_hi"] < r["drafter_lo"] for r in dr_rows),
                             "longer_at_hi": sum(r["drafter_hi"] > r["drafter_lo"] for r in dr_rows),
                             "rows": dr_rows}, "count",
    note="declared drafter length at the lowest- and highest-concurrency point of each v1.0 curve that declares "
         "one at every point")

# Cross-check point.yaml drafter lengths against the two other declarations in the Sub-B
# packages: the per-point README table ("DSpark N" in the decode column) and the per-point
# serving recipes (max_draft_len in src/*/configs/*/point_<C>.yaml and src/**/point_<C>/*.yaml).
DRAFT_TXT = re.compile(r"(?:DSpark|MTP|Eagle)\s*(\d+)", re.I)


def readme_drafter(pkg):
    out = {}
    for rd in glob.glob(os.path.join(pkg, "src", "*", "README.md")):
        FILES_READ.append(rd)
        for ln in open(rd).read().splitlines():
            if not ln.startswith("|"):
                continue
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            m = re.match(r"^C(\d+)$", cells[0])
            if not m:
                continue
            ds = {int(x) for c in cells[1:] for x in DRAFT_TXT.findall(c)}
            if len(ds) == 1:
                out[int(m.group(1))] = ds.pop()
    return out


def recipe_drafter(pkg, c):
    vals, files = set(), []
    pats = [os.path.join(pkg, "src", "*", "configs", "*", f"point_{c}.yaml"),
            os.path.join(pkg, "src", "**", f"point_{c}", "*.yaml")]
    for pat in pats:
        for y in glob.glob(pat, recursive=True):
            FILES_READ.append(y)
            got = {int(x) for x in re.findall(r"max_draft_len:\s*(\d+)", open(y).read())}
            if got:
                vals |= got
                files.append(os.path.relpath(y, RAW))
    return sorted(vals), sorted(files)


draft_conflicts = []
readme_override = {}  # (curve, concurrency) -> README drafter length where it disagrees with point.yaml
for cid, P in sorted(curves.items()):
    if P[0]["release"] != "v1.0" or P[0]["submitter"] != "Google":
        continue
    _, cohort, sub, pkg_name = cid.split("|")
    pk = os.path.join(V10, cohort, sub, pkg_name)
    rdr = readme_drafter(pk)
    for p in P:
        if p["drafter_len"] is None or p["concurrency"] not in rdr:
            continue
        if rdr[p["concurrency"]] != p["drafter_len"]:
            rv, rf = recipe_drafter(pk, p["concurrency"])
            draft_conflicts.append({"curve": cid, "concurrency": p["concurrency"],
                                    "point_yaml_max_draft_len": p["drafter_len"],
                                    "src_readme_table": rdr[p["concurrency"]],
                                    "recipe_max_draft_len_values": rv, "recipe_files": rf})
            readme_override[(cid, p["concurrency"])] = rdr[p["concurrency"]]
alt_draft_var = []
for cid, P in sorted(curves.items()):
    if P[0]["release"] != "v1.0":
        continue
    vals = {readme_override.get((cid, p["concurrency"]), p["drafter_len"]) for p in P if p["drafter_len"] is not None}
    if len(vals) > 1:
        alt_draft_var.append(cid)
recipe_agrees = all(c["recipe_max_draft_len_values"] == [c["point_yaml_max_draft_len"]] for c in draft_conflicts)
put("e2_drafter_declaration_conflicts", draft_conflicts, "metadata", N=len(draft_conflicts),
    note="Sub-B points where the src README per-point table and point.yaml declare different drafter lengths; "
         "recipe values are every max_draft_len found in that point's serving recipes")
put("e2_drafter_len_varies_v10", len(draft_var), "count", N=len(lohi["v1.0"]), curves=draft_var,
    if_readme_taken_over_point_yaml=len(alt_draft_var), curves_if_readme_taken=alt_draft_var,
    point_yaml_agrees_with_recipes=recipe_agrees,
    note=(f"point.yaml is treated as authoritative. On {len(draft_conflicts)} Sub-B point(s) the src README table "
          f"disagrees with point.yaml, and on every such point the per-point serving recipes "
          f"{'agree with point.yaml' if recipe_agrees else 'do NOT all agree with point.yaml'}; the README is a "
          f"hand-written summary table. If the README is taken over point.yaml, the drafter length varies on "
          f"{len(alt_draft_var)} of {len(lohi['v1.0'])} v1.0 curves instead of {len(draft_var)}."))

# Accelerator-partition denominator: a config_summary object whose standard parallel fields are
# all null (e.g. the CPU curve, which records only cpu_topology) declares no accelerator partitioning.
STD_PAR = ("disaggregated", "expert_parallel", "tensor_parallel", "pipeline_parallel", "data_parallel", "batch")


def accel_partition_declared(p):
    if p["partition"] is None:
        return False
    if p["partition_source"] == "system_desc.json config_summary (object)":
        cs = json.loads(p["partition"])
        return any(cs.get(k) is not None for k in STD_PAR)
    return True


acc_rows = [r for r in lohi["v1.0"] if r["declared"]
            and accel_partition_declared(curves[r["curve"]][0]) and accel_partition_declared(curves[r["curve"]][-1])]
non_acc = [r["curve"] for r in lohi["v1.0"] if r["declared"] and r not in acc_rows]
put("e2_partition_lo_hi_differs_v10_accelerator", sum(r["differs"] for r in acc_rows), "count", N=len(acc_rows),
    excluded_curves=non_acc,
    note="same as e2_partition_lo_hi_differs_v10 but excluding curves whose config_summary object has every standard "
         "parallel field null (the CPU curve declares only a cpu_topology block)")

# Cluster-run status of the Sub-B src documents that supply partitioning (README/recipe sources).
cluster_status = {}
for cid, P in sorted(curves.items()):
    src_ = {p["partition_source"] for p in P}
    if P[0]["release"] != "v1.0" or not (src_ & {"src/*/README.md per-point table",
                                                 "src/*/<n>nodes/point_<C>/*.yaml recipe variables"}):
        continue
    _, cohort, sub, pkg_name = cid.split("|")
    rows_ = []
    for rd in sorted(glob.glob(os.path.join(V10, cohort, sub, pkg_name, "src", "*", "README.md"))):
        txt = open(rd).read()
        title = next((ln.lstrip("# ").strip() for ln in txt.splitlines() if ln.startswith("# ")), None)
        cr = [ln.strip() for ln in txt.splitlines() if re.match(r"^\|\s*Cluster runs\s*\|", ln)]
        rows_.append({"readme": os.path.relpath(rd, RAW), "title": title, "cluster_runs_row": cr})
    cluster_status[cid] = {"partition_sources": sorted(s for s in src_ if s), "readmes": rows_}
put("e2_subB_src_cluster_run_status", cluster_status, "metadata",
    note="verbatim title and 'Cluster runs' table row of each Sub-B src README; these documents describe a GKE port "
         "of the submitter's recipe and do not show that the recipe produced the published points")

# Kimi-family alternation on the figure curve: count back-and-forth flips along load.
fb = curves[FIG_B_CURVE]


def flips(seq):
    s = [x for x in seq if x is not None]
    return sum(a != b for a, b in zip(s, s[1:]))


put("e2_figb_curve", {"curve": FIG_B_CURVE, "n_points": len(fb),
                      "nodes_used_values": sorted({p["nodes_used"] for p in fb}),
                      "nodes_used_changes": flips([p["nodes_used"] for p in fb]),
                      "drafter_values": sorted({p["drafter_len"] for p in fb}),
                      "drafter_changes": flips([p["drafter_len"] for p in fb]),
                      "partition_distinct": len({p["partition"] for p in fb}),
                      "partition_changes": flips([p["partition"] for p in fb]),
                      "nodes_provisioned": fb[0]["nodes_provisioned"],
                      "accelerators_provisioned": fb[0]["accelerators"],
                      "hbm": fb[0]["hbm"], "interconnect": fb[0]["interconnect"]},
    "count", note="declared per point in point.yaml (nodes_used, speculative_decoding) and system_desc.json (config_summary)")
# for artifact/numbers. Fig. 8 and Sec. V-C print "change 8 times in 12 steps"; a step is one move between
# neighboring load points of the e2_figb_curve curve, so steps = points - 1, stored here as its own number.
put("e2_figb_curve_steps", len(fb) - 1, "count", n=len(fb),
    formula="moves between neighboring load points of e2_figb_curve (n_points - 1)")


def cfg_key(p):
    """Full declared configuration of a point: partitioning, drafter length, nodes (trays) in use.
    None when partitioning or drafter length is undeclared; nodes_used is compared as declared (None on v0.7)."""
    if p["partition"] is None or p["drafter_len"] is None:
        return None
    return (p["partition"], p["drafter_len"], p["nodes_used"])


fb_steps = [{"c_from": a["concurrency"], "c_to": b["concurrency"],
             "same_config": cfg_key(a) is not None and cfg_key(a) == cfg_key(b)} for a, b in zip(fb, fb[1:])]
fb_rep = {}
for p in fb:
    fb_rep.setdefault(cfg_key(p), []).append(p["concurrency"])
put("e2_figb_steps_same_config", sum(s["same_config"] for s in fb_steps), "count", N=len(fb_steps),
    steps_changed=sum(not s["same_config"] for s in fb_steps),
    same_config_steps=[f"{s['c_from']}->{s['c_to']}" for s in fb_steps if s["same_config"]],
    repeated_configs_concurrencies=[v for k, v in fb_rep.items() if k is not None and len(v) > 1],
    filter="Fig. 6b curve, adjacent points (sorted by concurrency) whose prefill pool, decode pool, drafter length "
           "and trays in use are all declared and all equal")

rep_rows = []
for cid, P in sorted(curves.items()):
    groups = {}
    for p in P:
        k = cfg_key(p)
        if k is not None:
            groups.setdefault(k, []).append(p["concurrency"])
    reps = [v for v in groups.values() if len(v) > 1]
    rep_rows.append({"curve": cid, "declares_full_config": bool(groups), "repeated_at_concurrencies": reps,
                     "src_doc_partition": bool({p["partition_source"] for p in P} & {
                         "src/*/README.md per-point table", "src/*/<n>nodes/point_<C>/*.yaml recipe variables"})})
_SRC_DOC = {"src/*/README.md per-point table", "src/*/<n>nodes/point_<C>/*.yaml recipe variables"}
var_rows = []
for cid, P in sorted(curves.items()):
    vals = {f: {p[f] for p in P if p[f] is not None} for f in ("partition", "drafter_len", "nodes_used")}
    declared = {f for f, v in vals.items() if v}
    var_rows.append({"curve": cid, "declared_settings": sorted(declared),
                     "varying_settings": sorted(f for f, v in vals.items() if len(v) > 1),
                     "src_doc_partition": bool({p["partition_source"] for p in P} & _SRC_DOC),
                     "no_accel_partition": bool(declared) and not any(accel_partition_declared(p) for p in P)})
_decl = [r for r in var_rows if r["declared_settings"]]
_decl_x = [r for r in _decl if not r["src_doc_partition"]]
# the same count from the per-point files alone (point.yaml and system_desc.json).
# Unlike excluding_src_doc_partition, which drops a whole curve whose partitioning comes from a src README or
# recipe, this keeps the curve and ignores only those partition values, so its drafter length and nodes in use
# (from point.yaml) still count.
ppf_rows = []
for cid, P in sorted(curves.items()):
    vals = {f: {p[f] for p in P if p[f] is not None and not (f == "partition" and p["partition_source"] in _SRC_DOC)}
            for f in ("partition", "drafter_len", "nodes_used")}
    ppf_rows.append({"curve": cid, "declared_settings": sorted(f for f, v in vals.items() if v),
                     "varying_settings": sorted(f for f, v in vals.items() if len(v) > 1)})
_ppf = [r for r in ppf_rows if r["declared_settings"]]
# of the curves in excluding_src_doc_partition_and_no_accel_partition, those whose
# partitioning names a prefill/decode split ("prefill <workers>x<accelerators> | decode ..."), and how many of
# those change the split itself; the others give tensor/data/expert-parallel layouts.
_SPLIT_RE = re.compile(r"^(prefill \S+ \| decode \S+)")


def _splits(cid):
    return {m.group(1) for p in curves[cid] if p["partition"] for m in [_SPLIT_RE.match(p["partition"])] if m}


_acc_x = [r for r in _decl_x if not r["no_accel_partition"]]
_split_curves = [r["curve"] for r in _acc_x if _splits(r["curve"])]
put("e2_curves_declared_config_varies", sum(bool(r["varying_settings"]) for r in _decl), "count", N=len(_decl),
    N_curves=len(var_rows),
    constant_at_every_point=sum(not r["varying_settings"] for r in _decl),
    excluding_src_doc_partition={"value": sum(bool(r["varying_settings"]) for r in _decl_x), "N": len(_decl_x)},
    excluding_src_doc_partition_and_no_accel_partition={
        "value": sum(bool(r["varying_settings"]) for r in _decl_x if not r["no_accel_partition"]),
        "N": sum(not r["no_accel_partition"] for r in _decl_x),
        # how many of these change the accelerator split itself
        "partition_varies": sum("partition" in r["varying_settings"] for r in _decl_x if not r["no_accel_partition"]),
        "split_declared": len(_split_curves),
        "split_declared_varies": sum(len(_splits(c_)) > 1 for c_ in _split_curves),
        "split_declared_curves": _split_curves,
        "excluded_curves": [r["curve"] for r in _decl_x if r["no_accel_partition"]],
        "note": "also leaves out curves that declare no accelerator partitioning (the CPU curve: config_summary has "
                "every standard parallel field null and only a cpu_topology block)"},
    per_point_files_only={"value": sum(bool(r["varying_settings"]) for r in _ppf), "N": len(_ppf),
                          "rows": ppf_rows,
                          "note": "partition values sourced from src README tables or recipe YAMLs ignored; curves kept"},
    rows=var_rows,
    filter="curves declaring at least one per-point setting (partitioning, drafter length, nodes in use); "
           "varies = some declared setting takes more than one value along the curve",
    note="declared, not measured")
put("e2_curves_config_repeated", sum(bool(r["repeated_at_concurrencies"]) for r in rep_rows), "count",
    N=len(rep_rows), N_declaring_full_config=sum(r["declares_full_config"] for r in rep_rows),
    excluding_src_doc_partition={"value": sum(bool(r["repeated_at_concurrencies"]) for r in rep_rows
                                              if not r["src_doc_partition"]),
                                 "N": sum(not r["src_doc_partition"] for r in rep_rows)},
    rows=rep_rows,
    filter="curves on which one full declared configuration (partitioning, drafter length, trays in use where declared) "
           "appears at two or more concurrencies; points lacking a declared partitioning or drafter length are skipped",
    note="declared, not measured; shows the record does contain same-configuration points at different loads")

nu_decl = [p for p in v10 if p["nodes_used"] is not None]
put("e2_nodes_used_below_provisioned", sum(p["nodes_used"] < p["nodes_provisioned"] for p in nu_decl), "count",
    N=len(nu_decl), filter="v1.0 points declaring nodes_used")
nu_var = sorted({p["curve"] for p in nu_decl if len({q["nodes_used"] for q in curves[p["curve"]]}) > 1})
put("e2_curves_nodes_used_varies", len(nu_var), "count", N=len({p["curve"] for p in nu_decl}), curves=nu_var)

# Sharp p99 TTFT drops between adjacent load points vs declared configuration change.
drops = []
for cid, P in sorted(curves.items()):
    for a, b in zip(P, P[1:]):
        if b["ttft_p99_ms"] < DROP_FACTOR * a["ttft_p99_ms"]:
            part_decl = a["partition"] is not None and b["partition"] is not None
            part_chg = (a["partition"] != b["partition"]) if part_decl else None
            dr_chg = (a["drafter_len"] != b["drafter_len"]) if (a["drafter_len"] is not None and b["drafter_len"] is not None) else None
            nu_chg = (a["nodes_used"] != b["nodes_used"]) if (a["nodes_used"] is not None and b["nodes_used"] is not None) else None
            drops.append({"curve": cid, "c_from": a["concurrency"], "c_to": b["concurrency"],
                          "partition_source": sorted({s for s in (a["partition_source"], b["partition_source"]) if s}),
                          "ttft_p99_from_ms": a["ttft_p99_ms"], "ttft_p99_to_ms": b["ttft_p99_ms"],
                          "ratio": b["ttft_p99_ms"] / a["ttft_p99_ms"],
                          "partition_declared": part_decl, "partition_changed": part_chg,
                          "partition_from": a["partition"], "partition_to": b["partition"],
                          "drafter_changed": dr_chg, "nodes_used_changed": nu_chg,
                          "any_declared_change": bool(part_chg or dr_chg or nu_chg)})
decl = [d for d in drops if d["partition_declared"]]
put("e2_ttft_drops", drops, "derived", N=len(drops),
    filter=f"adjacent points on one curve (sorted by concurrency) with p99 TTFT(next) < {DROP_FACTOR} x p99 TTFT(current); all 24 curves")
put("e2_drops_total", len(drops), "count", N_curves_with_drop=len({d['curve'] for d in drops}), N_curves=len(curves))
put("e2_drops_partition_declared", len(decl), "count", N=len(drops))
SRC_DOC = {"src/*/README.md per-point table", "src/*/<n>nodes/point_<C>/*.yaml recipe variables"}
SRC_RECIPE = {"src/*/<n>nodes/point_<C>/*.yaml recipe variables"}
decl_no_recipe = [d for d in decl if not set(d["partition_source"]) & SRC_RECIPE]
decl_no_srcdoc = [d for d in decl if not set(d["partition_source"]) & SRC_DOC]
srcdoc_drops = [f"{d['curve']} {d['c_from']}->{d['c_to']}" for d in decl if set(d["partition_source"]) & SRC_DOC]
put("e2_drops_partition_changed", sum(d["partition_changed"] for d in decl), "count", N=len(decl),
    excluding_recipe_sourced={"value": sum(d["partition_changed"] for d in decl_no_recipe), "N": len(decl_no_recipe)},
    excluding_readme_or_recipe_sourced={"value": sum(d["partition_changed"] for d in decl_no_srcdoc),
                                        "N": len(decl_no_srcdoc)},
    drops_with_src_doc_partition=srcdoc_drops,
    excluding_only_changed_recipe_sourced={
        "value": sum(d["partition_changed"] for d in decl if not (set(d["partition_source"]) & SRC_RECIPE and d["partition_changed"])),
        "N": sum(1 for d in decl if not (set(d["partition_source"]) & SRC_RECIPE and d["partition_changed"])),
        "note": "the auditor's variant: drop only the recipe-sourced drop that coincides with a partition change"},
    note=("Sub-B partitioning (DeepSeek-R1 from a src README table, gpt-oss from per-point recipe variables) comes "
          "from documents describing a GKE port of the submitter's recipe. The gpt-oss README states that no cluster "
          "runs exist yet for v1.0.2 and the DeepSeek-R1 README says cluster runs are in progress "
          "(e2_subB_src_cluster_run_status), so these recipes are not shown to be the configuration that produced "
          "the published points. Excluding drops whose partitioning comes from recipe variables, or from a README "
          "table or recipe, gives the two alternative counts recorded here."))
put("e2_drops_any_declared_change", sum(d["any_declared_change"] for d in decl), "count", N=len(decl),
    note="partition, drafter length, or nodes in use differs between the two points")
unchg = [d for d in decl if not d["partition_changed"]]
put("e2_drops_partition_unchanged", len(unchg), "count", N=len(decl),
    no_declared_change_at_all=sum(not d["any_declared_change"] for d in unchg),
    excluding_readme_or_recipe_sourced={"value": sum(1 for d in unchg if not set(d["partition_source"]) & SRC_DOC),
                                        "N": len(decl_no_srcdoc)},
    drops=[f"{d['curve']} {d['c_from']}->{d['c_to']}" for d in unchg],
    note="drops with the same declared partitioning at both ends; no_declared_change_at_all also requires the same "
         "drafter length and nodes in use where declared. Each is one run per point with no variance estimate, and "
         "undeclared settings may differ, so these show only that the declared settings do not account for every "
         "drop; they do not show what caused it.")
put("e2_nodes_are_4acc_trays", sorted({p["accelerators"] // p["nodes_provisioned"] for p in v10
                                       if p["nodes_used"] is not None}), "count",
    N=sum(p["nodes_used"] is not None for p in v10),
    note="accelerators per provisioned node on every v1.0 point declaring nodes_used (system_desc.json node_types)")
fam_break = {}
for d in decl:
    f = model_family(curves[d["curve"]][0]["model"]) or "other"
    fb_ = fam_break.setdefault(f, {"declared_drops": 0, "partition_changed": 0})
    fb_["declared_drops"] += 1
    fb_["partition_changed"] += int(d["partition_changed"])
put("e2_drops_by_model", fam_break, "count", N=len(decl), note="model family 'other' = agentic models without Inference bounds")
put("e2_drops_undeclared_curves", sorted({d["curve"] for d in drops if not d["partition_declared"]}), "metadata")

# --------------------------------------------------------------------------------------
# E5: multi-tray points, disaggregation, scale-up domain (public CSV + system_desc.json)
# --------------------------------------------------------------------------------------
multi = [r for r in csv_rows if int(r["nodes"]) > 1]
single = [r for r in csv_rows if int(r["nodes"]) <= 1]
dis_multi = dom_ok = 0
dom_sizes = set()
for r in multi:
    p = by_src[r["source_path"]]
    dis_multi += p["disaggregated"] is True
    m = re.search(r"NVL(\d+)", p["interconnect"])
    if m:
        dom_sizes.add(int(m.group(1)))
        dom_ok += int(r["total_accelerators"]) <= int(m.group(1))
dis_single = sum(by_src[r["source_path"]]["disaggregated"] is True for r in single)
put("e5_multitray_points", len(multi), "count", N=len(csv_rows), filter="public CSV nodes > 1 (node = accelerator tray)")
put("e5_multitray_disaggregated", dis_multi, "count", N=len(multi), filter="system_desc.json disaggregated == true")
put("e5_multitray_within_one_domain", dom_ok, "count", N=len(multi),
    filter="CSV total_accelerators <= scale-up domain size parsed from system_desc accelerator_interconnect")
put("e5_scaleup_domain_sizes", sorted(dom_sizes), "count")
put("e5_singletray_points", len(single), "count", N=len(csv_rows))
put("e5_singletray_disaggregated", dis_single, "count", N=len(single))
put("e5_multitray_curves", len({by_src[r['source_path']]['curve'] for r in multi}), "count", N=len(curves) - len({p['curve'] for p in v07}))

# --------------------------------------------------------------------------------------
# Labels (neutral) and figure series
# --------------------------------------------------------------------------------------
wm = open(RAW + INPUTS["workload_matrix"]).read()
FILES_READ.append(RAW + INPUTS["workload_matrix"])
assert "DeepSeek-R1 (671B MoE)" in wm and "gpt-oss-120b (MoE),AIME" in wm and ",120B,120.0," in wm
readme = open(RAW + INPUTS["agentic_readme"]).read()
sizes = re.findall(r"^\|\s*([^|]+?)\s*\|[^|]*\|\s*([\d.]+)([TB]) (?:total|backbone)", readme, re.M)
tot = {n: float(v) * (1000 if u == "T" else 1) for n, v, u in sizes}
assert max(tot, key=tot.get) == "Kimi K3" and tot["Kimi K3"] > 671  # largest model in the suite
put("label_models", {"deepseek-r1": "671B MoE", "gpt-oss-120b": "120B MoE", "kimi-k3": "largest MoE in the suite"},
    "metadata", source=f"{INPUTS['workload_matrix']} (Model_Size); {INPUTS['agentic_readme']} (largest by total parameters)",
    note="Kimi parameter count deliberately not printed (memo section 5)")

subs = {}
for p in v10:
    subs.setdefault(p["submitter"], {"curves": set(), "cohorts": set()})
    subs[p["submitter"]]["curves"].add(p["curve"])
    subs[p["submitter"]]["cohorts"].add(p["curve"].split("|")[1])
order = sorted(subs, key=lambda s: (-len(subs[s]["curves"]), min(subs[s]["cohorts"]), s))
anon = {s: f"Sub-{chr(65 + i)}" for i, s in enumerate(order)}
assert anon == ANON_EXPECTED, anon
put("label_submitters", "Sub-A..Sub-E by curve count then cohort then name (matches analysis/endpoints)", "metadata")


def mem_label(cid):
    m = re.search(r"(\d+)GB", cid)
    return f"{m.group(1)} GB per accelerator" if m else None


fig_a = []
for cid in FIG_A_CURVES:
    P = curves[cid]
    r = next(x for x in e1 if x["curve"] == cid)
    fam = r["model"]
    fig_a.append({
        "curve": cid, "release": P[0]["release"], "model_label": R["label_models"]["value"][fam],
        "accelerators": P[0]["accelerators"], "memory_label": mem_label(cid) or P[0].get("hbm"),
        "server_bound_ms": B[fam]["Server"], "interactive_bound_ms": B[fam]["Interactive"],
        "server_best_c": r["Server_best_c"], "server_frac_of_peak": r["Server_frac_of_peak"],
        "interactive_best_c": r["Interactive_best_c"], "interactive_frac_of_peak": r["Interactive_frac_of_peak"],
        "peak_c": r["peak_c"],
        "server_best_user_tps": next(p["user_tps"] for p in P if p["concurrency"] == r["Server_best_c"]),
        "server_best_sys_tps": next(p["sys_tps"] for p in P if p["concurrency"] == r["Server_best_c"]),
        "points": [{"concurrency": p["concurrency"], "user_tps": p["user_tps"], "sys_tps": p["sys_tps"],
                    "ttft_p99_ms": p["ttft_p99_ms"], "tpot_p99_ms": p["tpot_p99_ms"], "slo_class": p["slo_class"]}
                   for p in P]})
put("fig6a_series", fig_a, "derived",
    note="x = 1000 / p90 TPOT (per-user tokens/s, measured percentile, derived rate); y = total output tokens / duration "
         "(system tokens/s, derived); marker = which Inference bound the point's p99 TTFT and p99 TPOT meet")

# How close the two 671B curves sit: at concurrencies both curves publish, relative gap in
# per-user speed and in system throughput (v1.0 vs v0.7, |a-b|/b).
c10, c07 = curves[FIG_A_CURVES[0]], curves[FIG_A_CURVES[1]]
m07 = {p["concurrency"]: p for p in c07}
shared = [(p, m07[p["concurrency"]]) for p in c10 if p["concurrency"] in m07]
put("fig6a_671b_overlap", {
    "shared_concurrencies": [a["concurrency"] for a, _ in shared],
    "user_tps_rel_gap": [abs(a["user_tps"] - b["user_tps"]) / b["user_tps"] for a, b in shared],
    "sys_tps_rel_gap": [abs(a["sys_tps"] - b["sys_tps"]) / b["sys_tps"] for a, b in shared],
    "max_user_tps_rel_gap": max(abs(a["user_tps"] - b["user_tps"]) / b["user_tps"] for a, b in shared),
    "max_sys_tps_rel_gap": max(abs(a["sys_tps"] - b["sys_tps"]) / b["sys_tps"] for a, b in shared),
    "max_sys_tps_rel_gap_rel_v10": max(abs(a["sys_tps"] - b["sys_tps"]) / a["sys_tps"] for a, b in shared),
    "max_sys_tps_rel_gap_either_denominator": max(abs(a["sys_tps"] - b["sys_tps"]) / min(a["sys_tps"], b["sys_tps"])
                                                  for a, b in shared),
    "selected_server_points_user_tps": [fig_a[0]["server_best_user_tps"], fig_a[1]["server_best_user_tps"]],
    "selected_server_points_sys_tps": [fig_a[0]["server_best_sys_tps"], fig_a[1]["server_best_sys_tps"]]},
    "derived", N=len(shared), note="v1.0 Sub-B 671B curve vs v0.7 671B curve on the 288 GB rack; max_*_rel_gap use "
    "the v0.7 value as denominator (|v1.0 - v0.7| / v0.7), max_sys_tps_rel_gap_rel_v10 uses v1.0, and "
    "max_sys_tps_rel_gap_either_denominator takes the smaller of the two values as denominator (the larger gap)")

# Grid dependence of the fraction of peak: the v0.7 671B curve's best Server point against a peak taken only
# over its points at or below the highest concurrency the v1.0 671B curve publishes.
_cmax10 = max(p["concurrency"] for p in c10)
_v07_best = next(p["sys_tps"] for p in c07 if p["concurrency"] == fig_a[1]["server_best_c"])
put("fig6a_v07_frac_if_peak_capped_at_v10_cmax",
    _v07_best / max(p["sys_tps"] for p in c07 if p["concurrency"] <= _cmax10), "derived",
    v10_cmax=_cmax10, v10_peak_c=fig_a[0]["peak_c"], v07_peak_c=fig_a[1]["peak_c"],
    v10_server_frac_of_peak=fig_a[0]["server_frac_of_peak"], v07_server_frac_of_peak=fig_a[1]["server_frac_of_peak"],
    note="v0.7 671B best Server sys_tps / max sys_tps over v0.7 points with concurrency <= the v1.0 curve's highest "
         "published concurrency")

put("fig6b_series", {
    "curve": FIG_B_CURVE, "submitter_label": anon[fb[0]["submitter"]], "model_label": R["label_models"]["value"]["kimi-k3"],
    "accelerators_provisioned": fb[0]["accelerators"], "hbm": fb[0]["hbm"],
    "points": [{"concurrency": p["concurrency"], "sys_tps": p["sys_tps"], "ttft_p99_ms": p["ttft_p99_ms"],
                "partition": p["partition"], "drafter_len": p["drafter_len"], "nodes_used": p["nodes_used"]}
               for p in fb]}, "derived",
    note="partition / drafter / nodes_used are declared; sys_tps derived from measured totals")

# --------------------------------------------------------------------------------------
manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": None,
    "code_git_note": "folder is not a git repository; script_sha256 identifies the code",
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": platform.python_version(),
    "pyyaml": yaml.__version__,
    "platform": platform.platform(),
    "seeds": "none (deterministic counts and ratios; no sampling)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
    "point_trees": {"paths": ["endpoints/endpoints_results_v0.7/", "endpoints/endpoints_results_v1.0/"],
                    "files_read": len(set(FILES_READ)),
                    "files_read_listing_sha256": hashlib.sha256(
                        "\n".join(sorted(os.path.relpath(f, RAW) for f in set(FILES_READ))).encode()).hexdigest()},
}
with open(OUT, "w") as f:
    json.dump({"manifest": manifest, "results": R}, f, indent=1, default=str)

# console summary
print("points v0.7/v1.0:", len(v07), len(v10), "| curves:", R["n_curves_v07"]["value"], R["n_curves_v10"]["value"])
for r in e1:
    print(f"  {r['curve'][:80]:80s} acc={r['accelerators']} n={r['n_points']} S={r['Server_frac_of_peak']} I={r['Interactive_frac_of_peak']} Sc={r['Server_best_c']} Ic={r['Interactive_best_c']}")
for k in ("e1_curves_passing_both", "e1_same_point_both_bounds", "e1_server_fail_breakdown", "e1_dsr1_server_frac_range",
          "e1_gptoss_rack_server_frac_range", "e1_gptoss_small_server_frac", "e2_spec_points_v10", "e2_spec_curves_v10",
          "e2_partition_lo_hi_differs_v07", "e2_partition_lo_hi_differs_v10", "e2_drafter_len_varies_v10",
          "e2_nodes_used_below_provisioned", "e2_curves_nodes_used_varies", "e2_drops_total", "e2_drops_partition_declared",
          "e2_drops_partition_changed", "e2_drops_any_declared_change", "e2_drops_partition_unchanged",
          "e2_curves_config_repeated", "e2_curves_declared_config_varies", "e1_server_fail_by_curve", "e2_figb_steps_same_config", "e1_same_point_next_fails_server", "e2_nodes_are_4acc_trays", "e5_multitray_points", "e5_multitray_disaggregated",
          "e5_multitray_within_one_domain", "e5_scaleup_domain_sizes", "e5_singletray_points", "e5_singletray_disaggregated",
          "check_csv_vs_tree_tps_max_rel_err", "check_reported_vs_derived_tps_max_rel_err"):
    v = R[k]
    print(f"{k}: {v['value']}  N={v.get('N')}")
print("figB:", R["e2_figb_curve"]["value"])
for d in drops:
    print(f"  drop {d['curve'][:70]:70s} {d['c_from']}->{d['c_to']} ratio={d['ratio']:.3f} declared={d['partition_declared']} part_chg={d['partition_changed']} any={d['any_declared_change']}")
for rel in ("v0.7", "v1.0"):
    for r in lohi[rel]:
        print(f"  lohi {r['curve'][:75]:75s} declared={r['declared']} differs={r['differs']} src={r['source']} drafters={r['drafter_lengths']}")

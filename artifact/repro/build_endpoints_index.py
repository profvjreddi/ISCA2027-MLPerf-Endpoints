#!/usr/bin/env python3
"""Rebuild the three Endpoints v1.0 index files from the pinned results tree.

The analysis units read three compiled files rather than walking the results tree:
  data/raw/endpoints/mlperf_endpoints_v1.0_public.csv     one row per v1.0 load point (42 columns)
  data/raw/endpoints/mlperf_endpoints_all_versions.csv    v0.7 rows, then the v1.0 rows in 25 columns
  data/raw/endpoints/endpoints_v1.0_system_power.json     one record per v1.0 curve: cohort, path, system_power
The first draft shipped them for cohorts 2026-11-C0 and 2026-11-C1 only, compiled outside the artifact.
This script derives every v1.0 field from the files under
data/raw/endpoints/endpoints_results_v1.0/<cohort>/ (result_summary.json, point.yaml, system_desc.json,
system_power.json), so a cohort added to the tree enters the index with the same rules.

Formatting follows the shipped files: floats rounded to a fixed number of decimals per column and printed
with Python's shortest repr; rows sorted by (cohort, submitter, package, concurrency); power records sorted
by path. The v0.7 rows of the combined file are copied unchanged (v0.7 has no tree in this form).

Modes
  (default) --check   rebuild in memory and compare with the files on disk; exit 1 on any difference.
  --write             rebuild and write the three files. Before writing, every row already on disk must be
                      reproduced exactly (byte for byte for the CSV lines, value for value for the JSON);
                      rows may only be added.

No outcome numbers are typed here: every value is read from the results tree.
"""
import csv
import glob
import io
import json
import os
import sys

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
EP = os.path.join(ROOT, "data", "raw", "endpoints")
TREE = os.path.join(EP, "endpoints_results_v1.0")
F_V10 = os.path.join(EP, "mlperf_endpoints_v1.0_public.csv")
F_ALL = os.path.join(EP, "mlperf_endpoints_all_versions.csv")
F_PWR = os.path.join(EP, "endpoints_v1.0_system_power.json")

V10_COLS = ["release", "cohort", "division", "submitter", "submission_package", "system", "shortened_system_name",
            "system_category", "availability", "serving_framework", "system_size", "nodes", "accelerators_per_node",
            "total_accelerators", "accelerator_model", "cooling", "power_method", "model", "model_precision",
            "dataset", "point", "region", "concurrency", "system_tps", "qps", "ttft_p50_ms", "ttft_p95_ms",
            "ttft_p99_ms", "tpot_p50_ms", "tpot_p95_ms", "tpot_p99_ms", "request_p95_ms", "completed_requests",
            "failed_requests", "duration_s", "input_tokens_mean", "output_tokens_mean", "output_tokens_total",
            "tool_calls_count", "result_state", "complete", "source_path"]
ALL_COLS = ["release", "cohort", "submitter", "system", "model", "model_precision", "dataset", "point", "concurrency",
            "system_tps", "qps", "ttft_p50_ms", "ttft_p95_ms", "ttft_p99_ms", "tpot_p50_ms", "tpot_p95_ms",
            "tpot_p99_ms", "request_p95_ms", "completed_requests", "failed_requests", "duration_s",
            "output_tokens_total", "power_method", "result_state", "complete"]
DECIMALS = {"system_tps": 4, "qps": 6, "ttft_p50_ms": 4, "ttft_p95_ms": 4, "ttft_p99_ms": 4, "tpot_p50_ms": 4,
            "tpot_p95_ms": 4, "tpot_p99_ms": 4, "request_p95_ms": 4, "duration_s": 4, "input_tokens_mean": 2,
            "output_tokens_mean": 2}


def jload(p):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def fmt(col, v):
    if v is None:
        return ""
    if col in DECIMALS:
        return repr(round(float(v), DECIMALS[col]))
    return str(v)


def build():
    rows, power = [], []
    for rs in glob.glob(os.path.join(TREE, "*", "*", "*", "results", "*", "*", "r*", "result_summary.json")):
        pdir = os.path.dirname(rs)
        coh, sub, pkg, _, sysdir, model, pt, _ = os.path.relpath(rs, TREE).split(os.sep)
        r = jload(rs)
        sd = jload(os.path.join(pdir, "system_desc.json"))
        with open(os.path.join(pdir, "point.yaml"), encoding="utf-8") as fh:
            py = yaml.safe_load(fh)
        sp = jload(os.path.join(TREE, coh, sub, pkg, "results", sysdir, "system_power.json"))
        nt = sd["node_types"]
        ai = nt[0]["accelerator_info"][0] if nt[0].get("accelerator_info") else {}
        nodes = sum(int(t["number_of_nodes"]) for t in nt)
        apn = ai.get("accelerators_per_node") or 0
        isl = r.get("input_sequence_lengths") or {}
        osl = r["output_sequence_lengths"]

        def pct(metric, q):
            return r[metric]["percentiles"][q] / 1e6

        row = {"release": "v1.0", "cohort": coh, "division": py.get("division"), "submitter": sub,
               "submission_package": pkg, "system": sd.get("system_name"),
               "shortened_system_name": sd.get("shortened_system_name"),
               "system_category": sd.get("system_category") or "",
               "availability": sd.get("system_availability_status"), "serving_framework": sd.get("serving_framework"),
               "system_size": sd.get("system_size"), "nodes": nodes, "accelerators_per_node": apn or "",
               "total_accelerators": (nodes * apn) or "", "accelerator_model": ai.get("accelerator_model_name") or "",
               "cooling": sp.get("cooling"), "power_method": sp["node_sets"][0].get("power_method"), "model": model,
               "model_precision": py.get("model_precision"), "dataset": py.get("dataset"), "point": pt,
               "region": py.get("region"), "concurrency": int(pt[1:]), "system_tps": r["tps"], "qps": r["qps"],
               "ttft_p50_ms": pct("ttft", "50.0"), "ttft_p95_ms": pct("ttft", "95.0"),
               "ttft_p99_ms": pct("ttft", "99.0"), "tpot_p50_ms": pct("tpot", "50.0"),
               "tpot_p95_ms": pct("tpot", "95.0"), "tpot_p99_ms": pct("tpot", "99.0"),
               "request_p95_ms": pct("latency", "95.0"), "completed_requests": r["n_samples_completed"],
               "failed_requests": r["n_samples_failed"], "duration_s": r["duration_ns"] / 1e9,
               "input_tokens_mean": (isl.get("avg") if isl else 0.0) or 0.0, "output_tokens_mean": osl["avg"],
               "output_tokens_total": osl["total"],
               "tool_calls_count": (r.get("finish_reason_counts") or {}).get("tool_calls"),
               "result_state": r["state"], "complete": r["complete"],
               "source_path": os.path.relpath(rs, os.path.dirname(EP))}
        rows.append({c: fmt(c, row[c]) for c in V10_COLS})
    rows.sort(key=lambda x: (x["cohort"], x["submitter"], x["submission_package"], int(x["concurrency"])))
    for f in glob.glob(os.path.join(TREE, "*", "*", "*", "results", "*", "system_power.json")):
        rel = os.path.relpath(f, TREE)
        power.append({"cohort": rel.split(os.sep)[0], "path": rel, "system_power": jload(f)})
    power.sort(key=lambda x: x["path"])
    return rows, power


def to_csv(cols, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r[c] for c in cols})
    return buf.getvalue()


def render():
    rows, power = build()
    v10 = to_csv(V10_COLS, rows)
    with open(F_ALL, encoding="utf-8", newline="") as fh:
        old_all = fh.read().splitlines(keepends=True)
    v07_lines = [ln for ln in old_all[1:] if ln.startswith("v0.7,")]
    all_txt = old_all[0] + "".join(v07_lines) + "".join(to_csv(ALL_COLS, rows).splitlines(keepends=True)[1:])
    pwr = json.dumps(power, indent=2) + "\n"
    return {F_V10: v10, F_ALL: all_txt, F_PWR: pwr}, rows, power


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    out, rows, power = render()
    for path, new in out.items():
        with open(path, encoding="utf-8", newline="") as fh:
            old = fh.read()
        if path.endswith(".json"):
            old_recs = {x["path"]: x for x in json.loads(old)}
            new_recs = {x["path"]: x for x in json.loads(new)}
            lost = [p for p in old_recs if new_recs.get(p) != old_recs[p]]
            added = len(set(new_recs) - set(old_recs))
        else:
            old_l, new_l = old.splitlines(), new.splitlines()
            lost = [ln for ln in old_l if ln not in set(new_l)]
            added = len(set(new_l) - set(old_l))
        name = os.path.relpath(path, ROOT)
        if mode == "--write":
            if lost:
                sys.exit("%s: %d existing rows would change, refusing to write; first: %s" % (name, len(lost), lost[0][:200]))
            with open(path, "w", encoding="utf-8", newline="") as fh:
                fh.write(new)
            print("%s: wrote, %d rows added, existing rows unchanged" % (name, added))
        else:
            same = old == new
            print("%s: %s" % (name, "matches the tree" if same else "DIFFERS (%d changed, %d missing)" % (len(lost), added)))
            if not same:
                sys.exit(1)
    cohorts = sorted({r["cohort"] for r in rows})
    print("v1.0 points %d, curves %d, cohorts %s" % (
        len(rows), len({(r["cohort"], r["submitter"], r["submission_package"]) for r in rows}), ", ".join(cohorts)))


if __name__ == "__main__":
    main()

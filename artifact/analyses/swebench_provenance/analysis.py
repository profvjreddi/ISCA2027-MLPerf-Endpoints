#!/usr/bin/env python3
"""SWE-bench provenance for the E3 curves (sec5b line ~57, Fig. 10c).

Reads only data/raw (read-only) and writes results.json next to this script.
Every source fact is located by regex at run time and stored with its path and line number,
so the quotes in METHOD.md can be regenerated. No outcome numbers are typed here: scores come
from accuracy_results.json, per-task outcomes from docs/swe_bench/*.json, thresholds from the
README table. Pre-registered tests: METHOD.md, "Pre-registration".
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import glob
import hashlib
import json
import os
import platform
import re
import statistics as st
import sys
from datetime import datetime, timezone

import numpy as np
import yaml

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
V10 = RAW + "endpoints/endpoints_results_v1.0/"
README = RAW + "endpoints/agentic_specs/endpoints_10_Agentic_Inference_README.md"
RULES = RAW + "endpoints/endpoints_policies_endpoints_rules.md"
EX_YAML = RAW + "endpoints/agentic_specs/dsv4_agentic_benchmark.yaml"
SEED, N_BOOT = 20261123, 10000

# Same curve choice as analysis/findings-work/analysis.py (E3_CURVES); anonymized as there.
E3_CURVES = {
    ("Sub-A", "35B"): "2026-11-C0/NVIDIA/1.0.0.qwen3_6-35b-a3b.agentic_coding.1",
    ("Sub-A", "552B"): "2026-11-C0/NVIDIA/1.0.0.deepseek-v4_1-flash.mlperf_agentic_inference_dataset.1",
    ("Sub-B", "35B"): "2026-11-C0/Google/1.0.0.qwen3_6-35b-a3b.mlperf_agentic_inference_dataset.1",
    ("Sub-B", "552B"): "2026-11-C0/Google/1.0.0.deepseek-v4_1-flash.mlperf_agentic_inference_dataset.2",
}
# README threshold-table column for each model label (column header text, matched by regex)
THRESH_COL = {"35B": r"Qwen3\.6-35B-A3B", "552B": r"DeepSeek-V4\.1-Flash"}

FILES_READ = set()
R = {}


def put(key, value, kind, **kw):
    assert key not in R, key
    R[key] = dict(value=value, kind=kind, **kw)


def rel(p):
    return os.path.relpath(p, RAW)


def jload(p):
    FILES_READ.add(p)
    with open(p) as f:
        return json.load(f)


def yload(p):
    FILES_READ.add(p)
    with open(p) as f:
        return yaml.safe_load(f)


def lines(p):
    FILES_READ.add(p)
    with open(p, errors="ignore") as f:
        return f.read().splitlines()


def find(p, pattern, first=True):
    """Return [{path, line, text}] for lines matching pattern (1-indexed line numbers)."""
    out = [dict(path=rel(p), line=i + 1, text=t.strip()) for i, t in enumerate(lines(p)) if re.search(pattern, t)]
    assert out, (p, pattern)
    return out[0] if first else out


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


# ------------------------------------------------------------------ per-point records
pts = []
for (sub, m), cdir in E3_CURVES.items():
    for acc_p in sorted(glob.glob(V10 + cdir + "/results/*/*/r*/accuracy_results.json")):
        d = os.path.dirname(acc_p)
        acc = jload(acc_p)
        py = yload(os.path.join(d, "point.yaml"))
        cfg = yload(os.path.join(d, "config.yaml"))
        swe = [s for s in acc.get("accuracy_scores", []) if s["dataset_name"] == "swe_bench"]
        inline = [s for s in acc.get("accuracy_scores", []) if s.get("dataset_type") == "performance"]
        swe_cfg = [x for x in cfg.get("datasets", []) if x.get("name") == "swe_bench"]
        extras = (swe_cfg[0].get("accuracy_config") or {}).get("extras", {}) if swe_cfg else {}
        assert len(swe) <= 1
        pts.append(dict(
            sub=sub, model=m, conc=py["concurrency"], region=py.get("region"),
            dataset_type_declared=py.get("dataset_type"), path=rel(acc_p),
            swe_score=swe[0]["score"] if swe else None,
            swe_fields={k: swe[0].get(k) for k in ("unit_samples", "total_samples", "num_repeats", "duration_s",
                                                  "complete", "response_counts")} if swe else None,
            inline_score=inline[0]["score"] if inline else None,
            cfg_swe_extras={k: extras.get(k) for k in ("subset", "split", "num_instances", "workers",
                                                     "max_eval_workers", "swebench_template")} if swe_cfg else None,
            cfg_target_concurrency=((cfg.get("settings") or {}).get("load_pattern") or {}).get("target_concurrency"),
            cfg_num_trajectories=[x.get("agentic_inference", {}).get("num_trajectories_to_issue")
                                  for x in cfg.get("datasets", []) if x.get("type") == "performance"],
        ))
pts.sort(key=lambda p: (p["sub"], p["model"], p["conc"]))
put("points", pts, "metadata (raw fields per point)", source="accuracy_results.json, point.yaml, config.yaml per point")

# ------------------------------------------------------------------ test 1: median reproduction
scored = [p for p in pts if p["swe_score"] is not None]
per_model = {}
for m in ("35B", "552B"):
    v = [p["swe_score"] for p in scored if p["model"] == m]
    per_model[m] = dict(n=len(v), median=st.median(v), min=min(v), max=max(v),
                        scores_sorted=sorted(v), n_points_on_curves=sum(1 for p in pts if p["model"] == m))
put("pooled_by_model", per_model, "submitter-reported (median derived)",
    note="both submitters pooled, every point carrying a swe_bench entry")
# Every v1.0 curve, not only the four E3 curves above: each run that carries a swe_bench score,
# grouped by the model directory in its path (2026-12-05 audit, finding H8).
_all = {}
for acc_p in sorted(glob.glob(V10 + "*/*/*/results/*/*/r*/accuracy_results.json")):
    _parts = os.path.relpath(acc_p, V10).split(os.sep)
    _cohort, _org, _pkg, _model = _parts[0], _parts[1], _parts[2], _parts[5]
    _swe = [s for s in jload(acc_p).get("accuracy_scores", []) if s["dataset_name"] == "swe_bench"]
    assert len(_swe) <= 1
    if _swe:
        _all.setdefault(_model, {}).setdefault((_cohort, _org, _pkg), []).append(_swe[0]["score"])
_all_out = {}
for _model, _curves in sorted(_all.items()):
    _v = [x for c in _curves.values() for x in c]
    _all_out[_model] = dict(n_runs=len(_v), n_curves=len(_curves), n_cohorts=len({k[0] for k in _curves}),
                           n_submitters=len({k[1] for k in _curves}), median=st.median(_v), min=min(_v), max=max(_v),
                           runs_per_curve=sorted({len(c) for c in _curves.values()}))
# The paper prints one run count and one curve count for all models; fail if they ever differ.
assert len({v["n_runs"] for v in _all_out.values()}) == 1 and len({v["n_curves"] for v in _all_out.values()}) == 1, _all_out
put("pooled_all_curves_by_model", _all_out, "submitter-reported (median derived)",
    note="every v1.0 run carrying a swe_bench score, all curves and cohorts pooled, keyed by the model directory")
# The same runs: recorded duration and the declared agent parallelism against the point's load
# (2026-12-06 review: the paper's sentence on parallelism and duration covers every pooled run).
_runs = []
for acc_p in sorted(glob.glob(V10 + "*/*/*/results/*/*/r*/accuracy_results.json")):
    _swe = [s for s in jload(acc_p).get("accuracy_scores", []) if s["dataset_name"] == "swe_bench"]
    if not _swe:
        continue
    _d = os.path.dirname(acc_p)
    _cfg = yload(os.path.join(_d, "config.yaml")) if os.path.exists(os.path.join(_d, "config.yaml")) else {}
    _sc = [x for x in (_cfg.get("datasets") or []) if x.get("name") == "swe_bench"]
    _ex = ((_sc[0].get("accuracy_config") or {}).get("extras") or {}) if _sc else {}
    _runs.append(dict(path=rel(acc_p), duration_s=_swe[0].get("duration_s"),
                      cfg_has_swe=bool(_sc), workers=_ex.get("workers"),
                      target_concurrency=((_cfg.get("settings") or {}).get("load_pattern") or {}).get("target_concurrency")))
put("all_runs_duration_and_workers", dict(
    n_runs=len(_runs),
    n_duration_zero=sum(1 for r in _runs if not r["duration_s"]),
    n_cfg_with_swe_block=sum(1 for r in _runs if r["cfg_has_swe"]),
    n_workers_set=sum(1 for r in _runs if r["workers"] is not None),
    n_workers_equal_target=sum(1 for r in _runs if r["workers"] is not None and r["workers"] == r["target_concurrency"]),
    runs=_runs), "metadata",
    note="every v1.0 run with a swe_bench score; workers from the point's config.yaml swe_bench extras (unset = defaults to target_concurrency)")

t1 = abs(per_model["552B"]["median"] - 0.975) < 1e-9 and round(per_model["35B"]["median"], 2) == 0.70
put("test1_median_reproduced", t1, "check", note="pre-registered: 552B median == 0.975, 35B median rounds to 0.70")

# ------------------------------------------------------------------ test 2: gate
rd = lines(README)
hdr_i = next(i for i, t in enumerate(rd) if re.match(r"\|\s*Metric\s*\|", t))
hdr = [c.strip() for c in rd[hdr_i].strip().strip("|").split("|")]
row_i = next(i for i in range(hdr_i, len(rd)) if re.match(r"\|\s*SWE-bench accuracy\s*\|", rd[i]))
row = [c.strip() for c in rd[row_i].strip().strip("|").split("|")]
thr = {}
for m, pat in THRESH_COL.items():
    j = next(k for k, h in enumerate(hdr) if re.search(pat, h))
    mm = re.match(r"`>=\s*([\d.]+)%`\s*\(`([\d.]+)%`\)", row[j])
    thr[m] = dict(threshold=float(mm.group(1)) / 100, reference_mean=float(mm.group(2)) / 100)
put("readme_swe_thresholds", thr, "metadata (parsed from README table)",
    source=dict(path=rel(README), header_line=hdr_i + 1, row_line=row_i + 1, row_text=rd[row_i].strip()))

gate = {}
for (sub, m) in E3_CURVES:
    c = [p for p in scored if p["sub"] == sub and p["model"] == m]
    v = [p["swe_score"] for p in c]
    mean = sum(v) / len(v)
    gate[f"{sub}|{m}"] = dict(
        n_scored=len(v), concurrencies=[p["conc"] for p in c], regions=[p["region"] for p in c],
        regions_distinct=len({p["region"] for p in c}) == len(c), scores=v, mean_of_N=mean,
        threshold=thr[m]["threshold"], passes=mean >= thr[m]["threshold"] - 1e-12,
        margin=mean - thr[m]["threshold"],
        single_runs_below_threshold=sum(1 for x in v if x < thr[m]["threshold"] - 1e-12),
        n_points_on_curve=sum(1 for p in pts if p["sub"] == sub and p["model"] == m))
put("gate_by_curve", gate, "derived (from submitter-reported scores and README thresholds)",
    note="rules section 4.3 mean-of-N over the four SWE-bench validation results")
put("test2_all_curves_pass_gate", all(g["passes"] for g in gate.values()), "check")
put("swe_entry_field_counts", {
    "duration_s_values": sorted({p["swe_fields"]["duration_s"] for p in scored}),
    "response_counts_values": sorted({json.dumps(p["swe_fields"]["response_counts"], sort_keys=True) for p in scored}),
    "unit_samples_values": sorted({p["swe_fields"]["unit_samples"] for p in scored}),
    "num_repeats_values": sorted({p["swe_fields"]["num_repeats"] for p in scored}),
    "n_scored": len(scored)}, "count")
put("config_swe_extras_scored_points", sorted({json.dumps(p["cfg_swe_extras"], sort_keys=True) for p in scored}),
    "metadata", note="swe_bench dataset extras declared in each scored point's config.yaml")
put("config_workers_vs_target_concurrency",
    [dict(sub=p["sub"], model=p["model"], conc=p["conc"], target_concurrency=p["cfg_target_concurrency"],
          swe_workers=(p["cfg_swe_extras"] or {}).get("workers")) for p in scored], "metadata",
    note="README: workers defaults to target_concurrency if unset; a set value overrides it")

# ------------------------------------------------------------------ test 3: per-task receipts
receipts = {}
ids_sets = {}
for (sub, m), cdir in E3_CURVES.items():
    for f in sorted(glob.glob(V10 + cdir + "/docs/swe_bench/c*_swe_bench_results.json")):
        conc = int(re.search(r"/c(\d+)_swe_bench_results\.json$", f).group(1))
        d = jload(f)
        acc_pt = [p for p in pts if p["sub"] == sub and p["model"] == m and p["conc"] == conc]
        rec_score = acc_pt[0]["swe_score"] if acc_pt else None
        frac = d["resolved_instances"] / d["total_instances"]
        sub_ids = d["submitted_ids"]
        receipts[f"{sub}|{m}|c{conc}"] = dict(
            path=rel(f), total=d["total_instances"], submitted=d["submitted_instances"],
            completed=d["completed_instances"], resolved=d["resolved_instances"],
            unresolved=d["unresolved_instances"], empty_patch=d["empty_patch_instances"], error=d["error_instances"],
            resolved_fraction=frac, accuracy_results_score=rec_score,
            matches_accuracy_results=(rec_score is not None and abs(frac - rec_score) < 1e-9),
            resolved_ids_len_ok=len(d["resolved_ids"]) == d["resolved_instances"],
            unresolved_ids=d["unresolved_ids"], n_unique_submitted=len(set(sub_ids)),
            submitted_sorted=sub_ids == sorted(sub_ids), first_id=sub_ids[0], last_id=sub_ids[-1],
            schema_version=d.get("schema_version"))
        ids_sets[f"{sub}|{m}|c{conc}"] = (tuple(sub_ids), set(d["resolved_ids"]))
put("receipt_files", receipts, "submitter-reported per-task outcome lists (instance IDs only)")
put("receipt_curves", sorted({k.rsplit("|", 1)[0] for k in receipts}), "metadata")
put("curves_without_receipts", sorted(f"{s}|{m}" for (s, m) in E3_CURVES if not any(k.startswith(f"{s}|{m}|") for k in receipts)),
    "metadata")
same_list = len({v[0] for v in ids_sets.values()}) == 1
put("receipt_same_ordered_id_list_all_files", same_list, "check")
_ids0 = next(iter(ids_sets.values()))[0] if ids_sets else ()
_repo = {}
for t in _ids0:
    r_ = t.split("__")[0] + "/" + t.split("__")[1].rsplit("-", 1)[0]
    _repo[r_] = _repo.get(r_, 0) + 1
put("receipt_task_repositories", _repo, "count",
    note="repository prefix of the 200 instance IDs (owner__repo-number); derived from the receipt ID list")
put("test3_receipts_match_scores", all(r["matches_accuracy_results"] and r["resolved_ids_len_ok"] for r in receipts.values()),
    "check")
put("receipt_scored_points_covered",
    {f"{s}|{m}": dict(scored_concs=gate[f"{s}|{m}"]["concurrencies"],
                      receipt_concs=sorted(int(k.rsplit("|c", 1)[1]) for k in receipts if k.startswith(f"{s}|{m}|")))
     for (s, m) in E3_CURVES}, "metadata")

# ------------------------------------------------------------------ tests 4, 5: bootstrap and agreement
rng = np.random.default_rng(SEED)
task_ids = list(next(iter(ids_sets.values()))[0]) if same_list and ids_sets else None
boot = {}
agree = {}
if task_ids:
    T = len(task_ids)
    mats = {}
    for curve in sorted({k.rsplit("|", 1)[0] for k in ids_sets}):
        ks = sorted(k for k in ids_sets if k.startswith(curve + "|"))
        mats[curve] = np.array([[1 if t in ids_sets[k][1] else 0 for t in task_ids] for k in ks])
        s = mats[curve].sum(axis=0)
        agree[curve] = dict(n_runs=len(ks), resolved_all_runs=int((s == len(ks)).sum()),
                            resolved_no_run=int((s == 0).sum()), mixed=int(((s > 0) & (s < len(ks))).sum()),
                            never_resolved_ids=[task_ids[i] for i in np.where(s == 0)[0]],
                            mixed_ids=[task_ids[i] for i in np.where((s > 0) & (s < len(ks)))[0]])
    draws = rng.integers(0, T, size=(N_BOOT, T))
    means = {c: mats[c][:, draws].mean(axis=2).mean(axis=0) for c in mats}  # (N_BOOT,) 4-run mean per replicate
    for c, v in means.items():
        m = c.split("|")[1]
        boot[c] = dict(point=float(mats[c].mean()), ci95=[float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))],
                       share_below_threshold=float((v < thr[m]["threshold"] - 1e-12).mean()))
    pairs = [(a, b) for a in mats for b in mats if a.split("|")[0] == b.split("|")[0] and a.endswith("552B") and b.endswith("35B")]
    for a, b in pairs:
        g = means[a] - means[b]
        boot[f"gap {a} - {b}"] = dict(point=float(mats[a].mean() - mats[b].mean()),
                                      ci95=[float(np.percentile(g, 2.5)), float(np.percentile(g, 97.5))])
put("bootstrap_task_level", boot, "derived (from submitter-reported per-task lists)",
    seed=SEED, reps=N_BOOT, note="tasks resampled jointly across all runs of all receipt curves; per-run resolution 1/200")
put("run_agreement", agree, "derived (from submitter-reported per-task lists)")

# ------------------------------------------------------------------ source facts (path + line)
A552 = V10 + E3_CURVES[("Sub-A", "552B")]
A35 = V10 + E3_CURVES[("Sub-A", "35B")]
B552 = V10 + E3_CURVES[("Sub-B", "552B")]
B35 = V10 + E3_CURVES[("Sub-B", "35B")]
facts = {
    # what "first 200 pinned" means
    "readme_first200_images": find(README, r"first 200 pinned SWE-bench Verified tasks"),
    "readme_pins_revision": find(README, r"pinning the SWE-bench Verified"),
    "readme_ordered_first200": find(README, r"ordered first 200 instance IDs"),
    "readme_num_instances_rule": find(README, r"num_instances` must be set to `200`"),
    "readme_swebench_pip_version": find(README, r'pip install "swebench=='),
    "example_yaml_subset": find(EX_YAML, r"subset:\s*verified"),
    "example_yaml_split": find(EX_YAML, r"split:\s*test"),
    "example_yaml_num_instances": find(EX_YAML, r"num_instances:\s*200"),
    "subB_dataset_revision": find(B552 + "/src/vllm-dynamo-gke/README.md", r"SWE-bench_Verified`\s*@"),
    "subA_552B_dataset_hf_id": find(A552 + "/docs/dataset.md", r'load_dataset\("princeton-nlp/SWE-bench_Verified"'),
    # harness / scaffold
    "readme_scorer_external_service": find(README, r"`SWEBenchScorer` submits the run to a"),
    "readme_service_owns_agent": find(README, r"native SWE-bench service\. The service host owns Docker, `mini-swe-agent`"),
    "readme_service_owns_harness": find(README, r"the `swebench` evaluation harness, and it drives requests"),
    "readme_qwen_template": find(README, r"Qwen3\.6-35B-A3B submissions must set"),
    "readme_template_omit": find(README, r"DeepSeek-V4\.1-Flash submissions must omit"),
    "subA_552B_endpoints_commit": find(A552 + "/src/deepseek-v4.1-flash/README.md", r"pin Endpoints commit"),
    "subA_35B_service_commit": find(A35 + "/src/qwen3.6-35b-a3b/README.md", r"d3c57f2eba127c819e5a8fd83101d9e5f4e15fce`, which executes"),
    "subA_35B_images": find(A35 + "/docs/software_disclosure.md", r"SWE-bench agent and evaluation"),
    "subB_552B_client_image": find(B552 + "/docs/README.md", r"MLCommons endpoints client"),
    # relation to the performance run
    "readme_framework_skips_endpoint_phase": find(README, r"The benchmark framework skips its built-in endpoint"),
    "readme_one_external_run": find(README, r"the scorer performs one external"),
    "readme_workers_default": find(README, r"If unset, it defaults to the load pattern's `target_concurrency`"),
    "readme_mode_both": find(README, r"# BOTH: agentic performance followed by SWE-bench"),
    "rules_one_run_per_region": find(RULES, r"\*\*Exactly one\*\* accuracy validation run is required"),
    "rules_same_stack": find(RULES, r"Accuracy and performance runs MUST use the same"),
    "rules_mean_of_N": find(RULES, r"\*\*Multi-turn \(mean-of-N\):\*\*"),
    "rules_concurrency_may_differ": find(RULES, r"Accuracy concurrency may differ"),
    "rules_unsalted_accuracy": find(RULES, r"\*\*Accuracy runs use the un-salted reference dataset\*\*"),
    "subA_552B_mode_table": find(A552 + "/src/deepseek-v4.1-flash/README.md", r"\| C16, C24, C128, C2048 \|"),
    "subA_35B_perf_then_swe": find(A35 + "/src/qwen3.6-35b-a3b/README.md", r"runs \*\*performance followed by SWE-bench\*\*"),
    "subA_35B_separate_node": find(A35 + "/docs/software_disclosure.md", r"At the accuracy points"),
    "subB_552B_mode_rows_both": find(B552 + "/src/vllm-dynamo-gke/README.md", r"\|\s*both\s*\|", first=False),
    # threshold
    "readme_mean_of_N": find(README, r"SWE-bench accuracy is evaluated using mean-of-N"),
    "readme_threshold_row": find(README, r"\|\s*SWE-bench accuracy\s*\|"),
    "subA_552B_checker_threshold": find(A552 + "/src/deepseek-v4.1-flash/README.md", r"SWE-bench Verified mean of at least"),
    "rules_accuracy_gate_wip": find(RULES, r"WIP — accuracy tolerance values"),
    # per-task logs
    "rules_point_file_must_include_swe": find(RULES, r"mandatory accuracy points, the same file MUST also include the SWE-bench"),
    "subA_552B_retain_run_logs": find(A552 + "/src/deepseek-v4.1-flash/README.md", r"Retain each run directory under `run_logs/`"),
    "subB_552B_swe_table_header": find(B552 + "/docs/README.md", r"## 4\. SWE-bench Verified accuracy"),
    "subB_552B_swe_mean": find(B552 + "/docs/README.md", r"4-band arithmetic mean"),
    "subB_35B_swe_mean": find(B35 + "/docs/README.md", r"4-band arithmetic mean"),
}
put("source_facts", facts, "metadata (located by regex at run time)")

# data/raw/client scan
client_hits = []
for f in sorted(glob.glob(RAW + "client/*")):
    if os.path.isfile(f):
        for h in [dict(path=rel(f), line=i + 1, text=t.strip()[:160]) for i, t in enumerate(lines(f))
                  if re.search(r"SWE-bench|swe_bench|swebench", t, re.I)]:
            client_hits.append(h)
put("client_swebench_hits", client_hits, "metadata",
    note="matches of SWE-bench / swe_bench / swebench in data/raw/client (SWE Agent prompt files are a different benchmark)")

# ------------------------------------------------------------------ manifest
R["_manifest"] = dict(
    script=rel(os.path.abspath(__file__)) if False else "analysis/swebench_provenance/analysis.py",
    script_sha256=sha256(os.path.abspath(__file__)), run_utc=datetime.now(timezone.utc).isoformat(),
    python=sys.version.split()[0], platform=platform.platform(), numpy=np.__version__, pyyaml=yaml.__version__,
    seed=SEED, bootstrap_reps=N_BOOT, git="not a git repository; script hash identifies the code",
    inputs={rel(p): sha256(p) for p in sorted(FILES_READ)})
with open(OUT, "w") as f:
    json.dump(R, f, indent=1, sort_keys=False, default=str)
print("wrote", OUT, "keys:", len(R))
for k in ("test1_median_reproduced", "test2_all_curves_pass_gate", "test3_receipts_match_scores",
          "receipt_same_ordered_id_list_all_files"):
    print(k, R[k]["value"])

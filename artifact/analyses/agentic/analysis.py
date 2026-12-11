#!/usr/bin/env python3
"""Unit agentic (Section V-E). Ported from the Section V agentic team draft (drafts/sec5/agentic).
Team agentic, Section V draft: what an agentic session does to the serving system.

Reads only data/raw/endpoints (read-only) and writes results.json next to this script.
Run: <venv>/bin/python -I analysis.py   (deterministic; nothing is sampled; no seeds)

What it does
  1. Walks every v1.0 load point in the three cohorts. One curve = (cohort, submitter folder,
     package, system, model). Anonymizes submitters by v1.0 curves per submitter folder over all
     cohorts (most curves, then earliest cohort, then name) as Sub-A, Sub-B, ...
  2. Keeps the multi-turn (agentic) points: point.yaml load_pattern agentic_inference, and checks
     that each has finish_reason_counts.tool_calls > 0.
  3. Per point, from result_summary.json (all measured): concurrency C, tps, e2e_avg_interactivity,
     timed turns n, timed duration, the sums of per-turn latency, TTFT and output tokens over the
     timed turns, TPOT median, finish-reason counts, the windowed input length (when the point
     measured it), and the full-run turn count and mean output length. Inline score from
     accuracy_results.json.
  4. Derived per point, from those sums (identities, no model):
       in-flight share  = sum(turn latency) / (C x timed duration)   [= tps / (C x E2E interactivity)]
       TTFT share of turn time = sum(TTFT) / sum(turn latency)
       user-time shares: generating = (sum latency - sum TTFT) / (C x duration),
                         awaiting first token = sum TTFT / (C x duration),
                         between turns = 1 - in-flight share
       between-turn time per turn = (C x duration - sum latency) / n
       E2E over per-token rate = E2E interactivity x median TPOT
       input over output = mean windowed input / mean windowed output per turn
  5. Accuracy: per point, inline score and full-run mean output length against the per-model
     thresholds parsed from the agentic README table; per curve, the mean of its SWE-bench entries
     (one per mandatory region) against the threshold.
  6. Dataset: whether each multi-turn package carries the official dataset SHA-256 (parsed from the
     README) in any text file, and full-run turns per dataset pass on every point.
  7. Host-memory KV tier: Kimi K3 worker configurations that set host_cache_size > 0 (method of
     artifact/analyses/findings-work E6, extended to all three cohorts).
  8. Submitter-reported prefix-cache hit rates quoted in package docs (regex; not recomputable here).

Hand-written content: the cohort list, the platform-class naming rule (memory type + form), the
model display names, the reference-curve rule for the figure. No outcome number is typed by hand.
"""
import collections
import glob
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "endpoints")
TREE = os.path.join(RAW, "endpoints_results_v1.0")
README = os.path.join(RAW, "agentic_specs", "endpoints_10_Agentic_Inference_README.md")
COHORTS = ["2026-11-C0", "2026-11-C1", "2026-12-C0"]
MODEL_NAMES = {"qwen3_6-35b-a3b": "Qwen3.6-35B-A3B", "deepseek-v4_1-flash": "DeepSeek-V4.1-Flash",
               "kimi-k3": "Kimi K3"}
MODEL_ORDER = ["qwen3_6-35b-a3b", "deepseek-v4_1-flash", "kimi-k3"]

R = {}
READ = set()


def put(key, value, kind, **kw):
    R[key] = dict(value=value, kind=kind, **kw)


def jload(path):
    READ.add(path)
    with open(path) as f:
        return json.load(f)


def yload(path):
    READ.add(path)
    with open(path) as f:
        return yaml.safe_load(f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def rank(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(xs):
        j = i
        while j + 1 < len(xs) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else None


def median(xs):
    s = sorted(xs)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def rng(xs):
    return [min(xs), max(xs)]


# ------------------------------------------------------------------ README: dataset size, SHA, thresholds
readme = open(README).read()
READ.add(README)
DS_SIZE = int(re.search(r"official dataset\s+contains (\d+) trajectories", readme).group(1))
OFFICIAL_SHA = re.search(r"dataset SHA-256 is\s*`([0-9a-f]{64})`", readme).group(1)
hdr = re.search(r"\|\s*Metric\s*\|(.+)\|\n", readme).group(1)
cols = [c.strip() for c in hdr.split("|")]
col_model = {}
for i, c in enumerate(cols):
    for mid, nm in MODEL_NAMES.items():
        if c == nm:
            col_model[i] = mid
assert len(col_model) == 3, cols


def row(label):
    line = re.search(r"\|\s*" + re.escape(label) + r"[^|]*\|(.+)\|\n", readme).group(1)
    return [c.strip() for c in line.split("|")]


TH = {m: {} for m in MODEL_ORDER}
for i, c in enumerate(row("Inline accuracy")):
    if i in col_model:
        TH[col_model[i]]["inline_min"] = float(re.search(r">=\s*([\d.]+)%", c).group(1)) / 100
for i, c in enumerate(row("OSL per-turn mean")):
    if i in col_model:
        lo, hi = re.search(r"`(\d+)-(\d+)`", c).groups()
        TH[col_model[i]]["osl_lo"], TH[col_model[i]]["osl_hi"] = int(lo), int(hi)
for i, c in enumerate(row("SWE-bench accuracy")):
    if i in col_model:
        TH[col_model[i]]["swe_min"] = float(re.search(r">=\s*([\d.]+)%", c).group(1)) / 100
put("dataset_trajectories", DS_SIZE, "declared", source="agentic README, Dataset Size")
put("official_dataset_sha256", OFFICIAL_SHA, "declared", source="agentic README, Dataset")
put("accuracy_thresholds", TH, "declared", source="agentic README, Accuracy table")


# ------------------------------------------------------------------ inventory of all v1.0 points
def platform_class(sd):
    accs = [a for n in (sd.get("node_types") or []) for a in (n.get("accelerator_info") or [])]
    if not accs:
        return "CPU server"
    mem = accs[0]["accelerator_memory_type"]
    per_node = int(accs[0]["accelerators_per_node"])
    if per_node == 8:
        return "%s eight-accelerator server" % mem
    return "%s tray platform" % mem


points = []
for coh in COHORTS:
    for f in sorted(glob.glob(os.path.join(TREE, coh, "*", "*", "results", "*", "*", "r*", "result_summary.json"))):
        rel = os.path.relpath(f, TREE).split(os.sep)
        _, sub, pkg, _, system, model, rdir = rel[:7]
        d = os.path.dirname(f)
        points.append(dict(cohort=coh, sub=sub, pkg=pkg, system=system, model=model, C=int(rdir[1:]), dir=d,
                           rs=jload(f), py=yload(os.path.join(d, "point.yaml")),
                           sd=jload(os.path.join(d, "system_desc.json"))))
curves = collections.OrderedDict()
for p in points:
    curves.setdefault((p["cohort"], p["sub"], p["pkg"], p["system"], p["model"]), []).append(p)
put("v10_points", len(points), "count")
put("v10_curves", len(curves), "count")

subc = collections.Counter(k[1] for k in curves)
first = {}
for k in curves:
    first[k[1]] = min(first.get(k[1], k[0]), k[0])
order = sorted(subc, key=lambda s: (-subc[s], COHORTS.index(first[s]), s))
ANON = {s: "Sub-" + chr(ord("A") + i) for i, s in enumerate(order)}
put("anonymization_curve_counts", {ANON[s]: subc[s] for s in order}, "count",
    note="v1.0 curves per submitter folder; mapping to folder names kept in NOTES.md only")


def clabel(k):
    return "%s | %s | %s | %s | %s" % (ANON[k[1]], MODEL_NAMES.get(k[4], k[4]), platform_class(curves[k][0]["sd"]), k[0], k[2])


_EPA = jload(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json"))["results"]["submitter_anonymization"]["value"]
assert {k: v for k, v in _EPA.items() if k in ANON} == ANON, "submitter labels differ from the endpoints unit"
put("anonymization_matches_endpoints", True, "check")

# ------------------------------------------------------------------ multi-turn points and per-point quantities
MT = []
for k, ps in curves.items():
    lp = {p["py"]["runtime_settings"]["load_pattern"] for p in ps}
    if lp != {"agentic_inference"}:
        assert "agentic_inference" not in lp
        continue
    for p in ps:
        rs = p["rs"]
        fr = rs["finish_reason_counts"]
        assert fr["tool_calls"] > 0
        n = rs["n_samples_completed"]
        dur = rs["duration_ns"] / 1e9
        lat = rs["latency"]["total"] / 1e9
        ttft = rs["ttft"]["total"] / 1e9
        osl_tot = rs["output_sequence_lengths"]["total"]
        C = p["C"]
        # identities checked, not assumed
        tps_chk = osl_tot / dur / rs["tps"] - 1
        e2e_chk = osl_tot / lat / rs["e2e_avg_interactivity"] - 1
        acc = jload(os.path.join(p["dir"], "accuracy_results.json"))["accuracy_scores"]
        inline = [a for a in acc if a["dataset_name"] == "performance"]
        swe = [a for a in acc if a["dataset_name"] != "performance"]
        assert len(inline) == 1
        frr = rs["output_sequence_lengths_full_run"]
        isl = rs.get("input_sequence_lengths") or {}
        isl_avg = isl.get("avg") if isl and (isl.get("avg") or 0) > 0 else None
        cfg = yload(os.path.join(p["dir"], "config.yaml"))
        perf = [ds for ds in cfg["datasets"] if ds.get("type") == "performance"]
        assert len(perf) == 1
        nt = perf[0]["agentic_inference"]["num_trajectories_to_issue"]
        assert perf[0]["agentic_inference"]["enable_salt"] is True
        assert perf[0]["agentic_inference"]["inject_tool_delay"] is True
        q = dict(curve=k, sub=ANON[k[1]], model=k[4], cls=platform_class(p["sd"]), cohort=k[0], C=C,
                 region=p["py"].get("region"),
                 tps=rs["tps"], e2e=rs["e2e_avg_interactivity"], n=n, dur=dur, lat=lat, ttft=ttft,
                 tps_identity_reldiff=tps_chk, e2e_identity_reldiff=e2e_chk,
                 tpot_med_s=rs["tpot"]["median"] / 1e9,
                 fr=fr, fr_total=sum(fr.values()),
                 osl_avg_win=rs["output_sequence_lengths"]["avg"],
                 osl_avg_full=frr["output_sequence_lengths"]["avg"], full_turns=frr["n_turns_counted"],
                 full_partial=frr["partial"], state=rs["state"],
                 isl_avg=isl_avg, isl_p50=(isl.get("percentiles") or {}).get("50.0") if isl_avg else None,
                 isl_p99=(isl.get("percentiles") or {}).get("99.0") if isl_avg else None,
                 isl_p1=(isl.get("percentiles") or {}).get("1.0") if isl_avg else None,
                 isl_max=isl.get("max") if isl_avg else None,
                 inline=inline[0]["score"], swe=[(a["dataset_name"], a["score"]) for a in swe],
                 passes=nt / DS_SIZE)
        q["inflight"] = lat / (C * dur)
        q["inflight_from_published"] = rs["tps"] / (C * rs["e2e_avg_interactivity"])
        q["ttft_share_turn"] = ttft / lat
        q["share_gen"] = (lat - ttft) / (C * dur)
        q["share_ttft"] = ttft / (C * dur)
        q["share_between"] = 1 - q["inflight"]
        q["between_s_per_turn"] = (C * dur - lat) / n
        q["lat_s_per_turn"] = lat / n
        q["e2e_over_tpot_rate"] = rs["e2e_avg_interactivity"] * q["tpot_med_s"]
        q["window_share"] = n / frr["n_turns_counted"]
        q["turns_per_pass"] = (frr["n_turns_counted"] + frr["n_empty"]) / q["passes"]   # n_turns_counted excludes empty replies
        q["in_over_out"] = isl_avg / q["osl_avg_win"] if isl_avg else None
        MT.append(q)

mt_curves = sorted({q["curve"] for q in MT}, key=lambda k: list(curves).index(k))
put("multiturn_points", len(MT), "count")
put("multiturn_curves", len(mt_curves), "count")
put("multiturn_curves_by_model", {MODEL_NAMES[m]: sum(1 for k in mt_curves if k[4] == m) for m in MODEL_ORDER}, "count")
put("multiturn_points_by_cohort", dict(collections.Counter(q["cohort"] for q in MT)), "count")
put("identity_max_abs_reldiff",
    {"tps_eq_osl_over_duration": max(abs(q["tps_identity_reldiff"]) for q in MT),
     "e2e_eq_osl_over_summed_latency": max(abs(q["e2e_identity_reldiff"]) for q in MT),
     "inflight_eq_tps_over_C_e2e": max(abs(q["inflight"] / q["inflight_from_published"] - 1) for q in MT)},
    "check", note="relative differences; the in-flight share is the same whichever way it is computed")

# ------------------------------------------------------------------ what a turn is
tool = [q["fr"]["tool_calls"] / q["fr_total"] for q in MT]
put("tool_call_turn_share", {"min": min(tool), "median": median(tool), "max": max(tool)}, "derived",
    note="share of timed turns whose finish reason is tool_calls (measured counts), over all multi-turn points")
put("fr_total_equals_timed_turns_points", sum(1 for q in MT if q["fr_total"] == q["n"]), "count", N=len(MT),
    note="points whose finish-reason counts sum exactly to n_samples_completed")
put("length_capped_turn_share_by_model",
    {MODEL_NAMES[m]: rng([q["fr"]["length"] / q["fr_total"] for q in MT if q["model"] == m]) for m in MODEL_ORDER},
    "derived", note="share of timed turns that stop at max_new_tokens (finish reason length)")

# ------------------------------------------------------------------ input vs output (where measured)
ISL = [q for q in MT if q["isl_avg"]]
isl_curves = sorted({q["curve"] for q in ISL}, key=lambda k: list(curves).index(k))
put("isl_points", len(ISL), "count", N=len(MT))
put("isl_curves", len(isl_curves), "count", N=len(mt_curves))
put("isl_curves_classes", sorted({q["cls"] for q in ISL}), "metadata")
put("isl_curves_models", sorted({MODEL_NAMES[q["model"]] for q in ISL}), "metadata")
put("isl_mean_per_turn_range", rng([q["isl_avg"] for q in ISL]), "measured", note="per-point mean input tokens per timed turn")
put("osl_mean_per_turn_range_isl_points", rng([q["osl_avg_win"] for q in ISL]), "measured")
put("input_over_output_range", rng([q["in_over_out"] for q in ISL]), "derived")
put("input_over_output_median", median([q["in_over_out"] for q in ISL]), "derived")
put("isl_p1_range", rng([q["isl_p1"] for q in ISL]), "measured", note="per-point 1st percentile of input tokens per turn")
put("isl_p99_range", rng([q["isl_p99"] for q in ISL]), "measured", note="per-point 99th percentile")
put("isl_max_over_points", max(q["isl_max"] for q in ISL), "measured")
# context grows within a session? indirect test: input length against the timed-window share of issued turns
rho_pool = spearman([q["window_share"] for q in ISL], [q["isl_avg"] for q in ISL])
per = {}
for k in isl_curves:
    qs = [q for q in ISL if q["curve"] == k]
    per[clabel(k)] = spearman([q["window_share"] for q in qs],
                                                                          [q["isl_avg"] for q in qs])
put("isl_vs_window_share_spearman_pooled", rho_pool, "derived")
put("isl_vs_window_share_spearman_per_curve", per, "derived")
put("isl_vs_window_share_spearman_range", rng([v for v in per.values() if v is not None]), "derived")
put("isl_vs_window_share_positive_curves", sum(1 for v in per.values() if v is not None and v > 0), "count", N=len(per))

# ------------------------------------------------------------------ where a simulated user's time goes
put("inflight_share_range", rng([q["inflight"] for q in MT]), "derived")
put("inflight_share_median", median([q["inflight"] for q in MT]), "derived")
lowest = {}
for k in mt_curves:
    lowest[k] = min((q for q in MT if q["curve"] == k), key=lambda q: q["C"])
put("lowest_C_points_between_s_per_turn_range", rng([q["between_s_per_turn"] for q in lowest.values()]), "derived",
    note="between-turn time per timed turn at each curve's lowest concurrency (includes the dataset tool delay, "
         "client overhead and the tail of the timed window)")
put("lowest_C_points_lat_s_per_turn_range", rng([q["lat_s_per_turn"] for q in lowest.values()]), "derived",
    note="mean turn latency at each curve's lowest concurrency")
put("lowest_C_points_inflight_range", rng([q["inflight"] for q in lowest.values()]), "derived")
put("between_s_per_turn_overall", {"min": min(q["between_s_per_turn"] for q in MT),
                                   "median": median([q["between_s_per_turn"] for q in MT]),
                                   "max": max(q["between_s_per_turn"] for q in MT)}, "derived")
# the gap per turn barely moves while turn latency moves a lot: dispersion over lowest-C points
lc_b = [q["between_s_per_turn"] for q in lowest.values()]
lc_l = [q["lat_s_per_turn"] for q in lowest.values()]
put("lowest_C_between_max_over_min", max(lc_b) / min(lc_b), "derived")
put("lowest_C_latency_max_over_min", max(lc_l) / min(lc_l), "derived")
by_cls = {}
for q in lowest.values():
    by_cls.setdefault("%s | %s" % (MODEL_NAMES[q["model"]], q["cls"]), []).append(q["inflight"])
put("lowest_C_inflight_by_model_class", {k: rng(v) for k, v in sorted(by_cls.items())}, "derived")
# extremes, named for the prose
lo_q = min(MT, key=lambda q: q["inflight"])
hi_q = max(MT, key=lambda q: q["inflight"])
put("inflight_min_point", {"sub": lo_q["sub"], "model": MODEL_NAMES[lo_q["model"]], "class": lo_q["cls"],
                           "C": lo_q["C"], "inflight": lo_q["inflight"], "turns_in_flight": lo_q["inflight"] * lo_q["C"]},
    "derived")
put("inflight_max_point", {"sub": hi_q["sub"], "model": MODEL_NAMES[hi_q["model"]], "class": hi_q["cls"],
                           "C": hi_q["C"], "inflight": hi_q["inflight"]}, "derived")
# TTFT share of turn time
put("ttft_share_turn_range", rng([q["ttft_share_turn"] for q in MT]), "derived")
put("ttft_share_turn_by_model", {MODEL_NAMES[m]: rng([q["ttft_share_turn"] for q in MT if q["model"] == m])
                                 for m in MODEL_ORDER}, "derived")
rho_c = {}
for k in mt_curves:
    qs = sorted((q for q in MT if q["curve"] == k), key=lambda q: q["C"])
    rho_c[k] = spearman([q["C"] for q in qs], [q["ttft_share_turn"] for q in qs])
put("ttft_share_vs_C_positive_curves", sum(1 for v in rho_c.values() if v is not None and v > 0), "count",
    N=len(rho_c))
put("ttft_share_vs_C_spearman_range", rng([v for v in rho_c.values() if v is not None]), "derived")
lowhigh = {}
for k in mt_curves:
    qs = sorted((q for q in MT if q["curve"] == k), key=lambda q: q["C"])
    lowhigh[clabel(k)] = \
        [qs[0]["ttft_share_turn"], qs[-1]["ttft_share_turn"]]
put("ttft_share_lowest_vs_highest_C", lowhigh, "derived")
hiC = {}
for k in mt_curves:
    qs = sorted((q for q in MT if q["curve"] == k), key=lambda q: q["C"])
    hiC.setdefault(k[4], []).append(qs[-1]["ttft_share_turn"])
put("ttft_share_highest_C_by_model", {MODEL_NAMES[m]: rng(hiC[m]) for m in MODEL_ORDER}, "derived",
    note="TTFT share of turn time at each curve's highest concurrency")
put("ttft_share_higher_at_highest_C_curves", sum(1 for v in lowhigh.values() if v[1] > v[0]), "count", N=len(lowhigh))
tmax = max(MT, key=lambda q: q["ttft_share_turn"])
put("ttft_share_max_point", {"sub": tmax["sub"], "model": MODEL_NAMES[tmax["model"]], "class": tmax["cls"],
                             "C": tmax["C"], "share": tmax["ttft_share_turn"]}, "derived")
# E2E interactivity against the per-token rate implied by median TPOT
qq = [q["e2e_over_tpot_rate"] for q in MT]
put("e2e_over_tpot_rate_range", rng(qq), "derived")
put("e2e_over_tpot_rate_median", median(qq), "derived")
put("e2e_below_tpot_rate_points", sum(1 for v in qq if v < 1), "count", N=len(qq))
put("e2e_over_tpot_rate_by_model", {MODEL_NAMES[m]: rng([q["e2e_over_tpot_rate"] for q in MT if q["model"] == m])
                                    for m in MODEL_ORDER}, "derived")
put("e2e_over_tpot_vs_ttft_share_spearman",
    spearman([q["ttft_share_turn"] for q in MT], qq), "derived")
# decomposition: E2E x TPOT_med = (1 - TTFT share of turn time) x (pooled decode rate x TPOT_med)
for q in MT:
    q["decode_pooled_over_tpot_rate"] = (q["e2e"] * q["lat"] / (q["lat"] - q["ttft"])) * q["tpot_med_s"]
    q["wall_over_tpot_rate"] = q["e2e_over_tpot_rate"] * q["inflight"]
put("decode_pooled_over_tpot_rate_range", rng([q["decode_pooled_over_tpot_rate"] for q in MT]), "derived",
    note="output tokens over summed (latency - TTFT), times median TPOT")
put("decode_pooled_over_tpot_rate_median", median([q["decode_pooled_over_tpot_rate"] for q in MT]), "derived")
put("one_minus_ttft_share_median", median([1 - q["ttft_share_turn"] for q in MT]), "derived")
put("wall_over_tpot_rate_range", rng([q["wall_over_tpot_rate"] for q in MT]), "derived",
    note="per-user wall-clock rate tps/C over the per-token rate 1/median TPOT")
put("wall_over_tpot_rate_median", median([q["wall_over_tpot_rate"] for q in MT]), "derived")
# per-user wall-clock rate vs E2E interactivity
put("per_user_wall_rate_over_e2e_range", rng([q["inflight"] for q in MT]), "derived",
    note="(tps / C) / E2E interactivity, identical to the in-flight share")

# ------------------------------------------------------------------ accuracy checks
inl_pass = [q for q in MT if q["inline"] >= TH[q["model"]]["inline_min"]]
osl_pass = [q for q in MT if TH[q["model"]]["osl_lo"] <= q["osl_avg_full"] <= TH[q["model"]]["osl_hi"]
            and not q["full_partial"] and q["full_turns"] > 0 and q["state"] == "complete"]
put("inline_pass_points", len(inl_pass), "count", N=len(MT))
mq = min(MT, key=lambda q: q["inline"] - TH[q["model"]]["inline_min"])
put("inline_margin_min_point", {"sub": mq["sub"], "model": MODEL_NAMES[mq["model"]], "class": mq["cls"], "C": mq["C"],
                                "score": mq["inline"], "threshold": TH[mq["model"]]["inline_min"]}, "derived")
put("inline_margin_min_pct_points", min(100 * (q["inline"] - TH[q["model"]]["inline_min"]) for q in MT), "derived",
    note="smallest inline score above its threshold, percentage points")
put("inline_score_by_model", {MODEL_NAMES[m]: rng([q["inline"] for q in MT if q["model"] == m]) for m in MODEL_ORDER},
    "measured")
put("osl_full_run_pass_points", len(osl_pass), "count", N=len(MT))
put("osl_full_run_by_model", {MODEL_NAMES[m]: rng([q["osl_avg_full"] for q in MT if q["model"] == m])
                              for m in MODEL_ORDER}, "measured")
swe_c = {}
for k in mt_curves:
    s = [sc for q in MT if q["curve"] == k for (_, sc) in q["swe"]]
    regs = sorted(q["region"] for q in MT if q["curve"] == k and q["swe"])
    swe_c[k] = dict(n=len(s), mean=sum(s) / len(s), regions=regs, thr=TH[k[4]]["swe_min"])
put("swe_entries_per_curve", sorted({v["n"] for v in swe_c.values()}), "count",
    note="SWE-bench entries per curve (submitter-reported scores in accuracy_results.json)")
put("swe_one_per_region_curves", sum(1 for v in swe_c.values() if len(set(v["regions"])) == 4 and v["n"] == 4),
    "count", N=len(swe_c))
put("swe_mean_pass_curves", sum(1 for v in swe_c.values() if v["mean"] >= v["thr"]), "count", N=len(swe_c))
put("swe_mean_by_model", {MODEL_NAMES[m]: rng([v["mean"] for k, v in swe_c.items() if k[4] == m]) for m in MODEL_ORDER},
    "submitter-reported")
put("all_three_checks_pass_points",
    sum(1 for q in MT if q in inl_pass and q in osl_pass and swe_c[q["curve"]]["mean"] >= swe_c[q["curve"]]["thr"]),
    "count", N=len(MT))

# ------------------------------------------------------------------ dataset identity
TEXT_EXT = (".md", ".yaml", ".yml", ".json", ".txt", ".py", ".sh", ".toml", ".cfg", ".conf", ".in", ".env")
d1 = {}
for k in mt_curves:
    pkg = os.path.join(TREE, k[0], k[1], k[2])
    hit = 0
    for dp, _, fs in os.walk(pkg):
        for fn in fs:
            if fn.endswith(TEXT_EXT) or fn == "Dockerfile":
                fp = os.path.join(dp, fn)
                try:
                    if OFFICIAL_SHA in open(fp, errors="ignore").read():
                        hit += 1
                        READ.add(fp)
                except OSError:
                    pass
    d1[k] = hit
put("official_sha_curves", sum(1 for v in d1.values() if v), "count", N=len(d1),
    note="multi-turn packages with the official dataset SHA-256 in at least one text file")
put("official_sha_missing_curves", [clabel(k) for k, v in d1.items() if not v],
    "metadata")
tpp = sorted({round(q["turns_per_pass"], 1) for q in MT})
put("turns_per_pass_values", tpp, "measured", note="full-run turns counted / dataset passes issued, per point")
put("turns_per_pass_range", [min(R["turns_per_pass_values"]["value"]), max(R["turns_per_pass_values"]["value"])], "derived")
assert R["turns_per_pass_range"]["value"][0] == R["turns_per_pass_range"]["value"][1], "turns per pass now differ across points; revise the Section V-E sentence"
put("turns_per_pass_points_exact", sum(1 for q in MT if abs(q["turns_per_pass"] - round(q["turns_per_pass"])) < 1e-9),
    "count", N=len(MT))
put("passes_range", rng([q["passes"] for q in MT]), "declared")

# ------------------------------------------------------------------ host-memory KV tier (Kimi K3), E6 method over all cohorts
cfg_files = sorted(f for f in glob.glob(os.path.join(TREE, "**", "configs", "*", "point_*.yaml"), recursive=True)
                   if "kimi-k3" in f)
groups = collections.defaultdict(list)
host_vals = collections.defaultdict(set)
for f in cfg_files:
    doc = yload(f)
    parts, gib = [], []
    for a in doc.get("artifacts") or []:
        nm = str(a.get("name", ""))
        if "PREFILL_CONFIG" in nm or "DECODE_CONFIG" in nm:
            ct = str(a.get("content", ""))
            parts.append(ct)
            gib += [int(x) / 2 ** 30 for x in re.findall(r"host_cache_size:\s*(\d+)", ct)]
    key = hashlib.sha256("||".join(parts).encode()).hexdigest()
    groups[key].append(f)
    host_vals[key] |= set(gib)
nz = [k for k in groups if any(v > 0 for v in host_vals[k])]
put("kimi_config_files", len(cfg_files), "count")
put("kimi_distinct_worker_configs", len(groups), "count")
put("kimi_configs_with_host_kv", len(nz), "declared", N=len(groups))
put("kimi_host_kv_gib_values", sorted({round(v, 1) for k in groups for v in host_vals[k] if v > 0}), "declared")
put("kimi_host_kv_gib_range", [min(R["kimi_host_kv_gib_values"]["value"]), max(R["kimi_host_kv_gib_values"]["value"])], "derived")

# ------------------------------------------------------------------ submitter-reported prefix-cache hit rates (docs)
hits = []
for f in sorted(glob.glob(os.path.join(TREE, "*", "*", "*", "docs", "*.md"))):
    txt = open(f, errors="ignore").read()
    for m in re.finditer(r"prefix-cache hit rate is a median of ([\d.]+)[^\d]+([\d.]+) %[^()]*\(([0-9a-f]+)\)"
                         r" and ([\d.]+)[^\d]+([\d.]+) %", txt):
        READ.add(f)
        rel = os.path.relpath(f, TREE).split(os.sep)
        hits.append(dict(cohort=rel[0], sub=ANON[rel[1]], package=rel[2], low=float(m.group(1)),
                         high=max(float(m.group(2)), float(m.group(5))), low2=float(m.group(4))))
put("submitter_reported_prefix_hit_pct",
    {"packages_quoting": len({h["package"] for h in hits}),
     "submitters": sorted({h["sub"] for h in hits}),
     "classes": sorted({platform_class(curves[k][0]["sd"]) for h in hits for k in curves
                        if k[0] == h["cohort"] and k[2] == h["package"]}),
     "models": sorted({MODEL_NAMES[k[4]] for h in hits for k in curves if k[0] == h["cohort"] and k[2] == h["package"]}),
     "median_range_pct": [min(min(h["low"], h["low2"]) for h in hits), max(h["high"] for h in hits)] if hits else None},
    "submitter-reported", note="from package docs (replica logs over 256 KiB were not copied); not recomputable here")

# ------------------------------------------------------------------ figure series
ref = {}
for m in MODEL_ORDER:
    cand = [k for k in mt_curves if k[4] == m and ANON[k[1]] == "Sub-A"
            and platform_class(curves[k][0]["sd"]) == "HBM4 tray platform"]
    cand.sort(key=lambda k: (-len(curves[k]), COHORTS.index(k[0]), k[2]))
    ref[m] = cand[0]
fig = {"models": [MODEL_NAMES[m] for m in MODEL_ORDER], "panels": []}
for m in MODEL_ORDER:
    rk = ref[m]
    rq = sorted((q for q in MT if q["curve"] == rk), key=lambda q: q["C"])
    others = []
    for k in mt_curves:
        if k[4] != m or k == rk:
            continue
        qs = sorted((q for q in MT if q["curve"] == k), key=lambda q: q["C"])
        others.append(dict(label="%s | %s" % (ANON[k[1]], qs[0]["cls"]), cls=qs[0]["cls"],
                           C=[q["C"] for q in qs], inflight=[q["inflight"] for q in qs]))
    fig["panels"].append(dict(model=MODEL_NAMES[m],
                              ref=dict(label="%s | %s | %s" % (ANON[rk[1]], rq[0]["cls"], rk[0]),
                                       C=[q["C"] for q in rq], gen=[q["share_gen"] for q in rq],
                                       ttft=[q["share_ttft"] for q in rq], between=[q["share_between"] for q in rq]),
                              others=others))
put("fig_series", fig, "derived")
put("fig_reference_rule", "per model, Sub-A's HBM4 tray multi-turn curve with the most points, then earliest cohort",
    "metadata")
refq = [q for q in MT if q["curve"] in ref.values()]
put("fig_ref_between_share_range", rng([q["share_between"] for q in refq]), "derived")
put("fig_ref_ttft_turn_share_by_model",
    {MODEL_NAMES[m]: rng([q["ttft_share_turn"] for q in refq if q["model"] == m]) for m in MODEL_ORDER}, "derived")
put("fig_ref_between_share_by_model",
    {MODEL_NAMES[m]: rng([q["share_between"] for q in refq if q["model"] == m]) for m in MODEL_ORDER}, "derived")
put("fig_ref_lowest_C_inflight_by_model",
    {MODEL_NAMES[m]: min((q for q in refq if q["model"] == m), key=lambda q: q["C"])["inflight"] for m in MODEL_ORDER},
    "derived")

# per-point table (audit)
put("points", [{k: (v if not isinstance(v, tuple) else list(v)) for k, v in q.items()
                if k not in ("curve", "fr")} | {"curve": "%s | %s | %s | %s" % (q["sub"], MODEL_NAMES[q["model"]],
                                                                               q["cls"], q["cohort"])}
               for q in MT], "table")

# ------------------------------------------------------------------ manifest
listing = "\n".join("%s %s" % (os.path.relpath(f, RAW), sha256(f)) for f in sorted(READ))
manifest = dict(script=os.path.relpath(__file__, ROOT), script_sha256=sha256(__file__),
                command="python -I %s" % os.path.relpath(__file__, ROOT),
                python=platform.python_version(), yaml=yaml.__version__,
                timestamp=datetime.now(timezone.utc).isoformat(), seeds="none (nothing sampled)",
                n_files_read=len(READ), files_read_sha256=hashlib.sha256(listing.encode()).hexdigest())
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(dict(manifest=manifest, anonymization_note="submitter folder names are not written here",
                   results=R), f, indent=1, sort_keys=False, default=str)
print("wrote results.json:", len(R), "keys;", len(MT), "multi-turn points on", len(mt_curves), "curves")

#!/usr/bin/env python3
"""Lesson 4 unit (Section 3, Fig. 5): metered power faded and never left one node or near-peak load.

Part A. Power coverage of MLPerf Inference closed datacenter rows by round (share of rows that
carry a power result; organizations that submitted power), plus the official v6.0 and v6.1
exports as a cross-check that power is absent in the last two rounds.
Part B. Scale of metering: largest closed datacenter system per round against the largest system
that carried power; multi-node power rows in any division; MLPerf Training power rows, their
deduplication, and the largest metered Training run.
Part C. Load window: Server versus Offline throughput ratio and wall-power ratio for the same
closed system, model and round (both rows metered). Accuracy-target twins (-99/-99.9 rows that
share one run) are removed; one unit-error outlier is identified by rule and excluded from the
plotted set. Per-era medians; an optional Theil-Sen slope is stored as kind 'modeled' only.
Part D. MaxQ versus MaxP: whether any configuration was metered in both forms.
Part E. Endpoints v1.0: power method of every system power descriptor, the largest system, the
number of load points per curve, and the absence of any per-point power field or file.

Reads only files under data/raw (read-only). Writes results.json next to this script.
Hand-written content is limited to: round order, the era boundary (2024), the outlier rule
(throughput ratio below 0.01), the 'MaxQ' system-name token, the -99/-99.9 twin rule, and
the 'interactive' model-name token used in a sensitivity count. Every number is computed.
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
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy.stats import theilslopes

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
INPUTS = {
    "inference_public": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_v6.0_summary": "inference/inference_v6.0_summary_results.json",
    "inference_v6.1_csv": "inference/inference_v6.1.csv",
    "training": "training/mlperf_training_all_versions.csv",
    "endpoints_v1.0_public": "endpoints/mlperf_endpoints_v1.0_public.csv",
    "endpoints_v1.0_system_power": "endpoints/endpoints_v1.0_system_power.json",
}
SRC_I = INPUTS["inference_public"]
SRC_T = INPUTS["training"]
SRC_E = INPUTS["endpoints_v1.0_public"]
SRC_EP = INPUTS["endpoints_v1.0_system_power"]
ROUNDS = ["v0.7", "v1.0", "v1.1", "v2.0", "v2.1", "v3.0", "v3.1", "v4.0", "v4.1", "v5.0",
          "v5.1", "v6.0", "v6.1"]
ERA_SPLIT_YEAR = 2024
OUTLIER_THR = 0.01
FILT_CDC = "division=='closed' and track=='datacenter' (exact; the 12 v5.0 'datacenter,edge' rows are excluded)"
TRN_SOURCE = "mlcommons_tableau_master_2026_11"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


R = {}


def conv(v):
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return None if np.isnan(v) else float(v)
    if isinstance(v, float) and np.isnan(v):
        return None
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, dict):
        return {str(k): conv(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [conv(x) for x in v]
    return v


def put(key, value, kind, n=None, filt=None, source=None, note=None):
    rec = {"value": conv(value), "kind": kind}
    if n is not None:
        rec["n"] = int(n)
    if filt:
        rec["filter"] = filt
    if source:
        rec["source"] = source
    if note:
        rec["note"] = note
    R[key] = rec


def r3(x):
    return float(round(float(x), 3))


manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": None,
    "code_git_note": "folder is not a git repository; script_sha256 identifies the code",
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    "python": platform.python_version(),
    "pandas": pd.__version__,
    "numpy": np.__version__,
    "platform": platform.platform(),
    "seeds": "none (deterministic counts, order statistics and Theil-Sen; no sampling)",
    "inputs": {k: {"path": v, "sha256": sha256(RAW + v)} for k, v in INPUTS.items()},
}

# ===================================================================== load inference
pub = pd.read_csv(RAW + SRC_I, low_memory=False)
pub["division"] = pub.division.str.lower()
pub["track"] = pub.track.str.lower()
pub["sc"] = pub.scenario.str.lower()
pub["hp"] = pub.has_power.astype(str) == "True"
for c in ["nodes", "total_accelerators", "result", "power_result"]:
    pub[c] = pd.to_numeric(pub[c], errors="coerce")
cdc = pub[(pub.division == "closed") & (pub.track == "datacenter")].copy()
assert set(cdc.release.unique()) == set(ROUNDS)
dates = {r: cdc[cdc.release == r].release_date.iloc[0] for r in ROUNDS}
put("inf_release_dates", dates, "metadata", source=SRC_I)

# ===================================================================== Part A: coverage
cov = {}
for r in ROUNDS:
    g = cdc[cdc.release == r]
    pw = g[g.hp]
    cov[r] = {"rows": len(g), "power_rows": len(pw), "share": len(pw) / len(g),
              "power_orgs": int(pw.organization.nunique()),
              "power_org_names": sorted(pw.organization.unique().tolist())}
put("cdc_power_by_round", cov, "count",
    filt=FILT_CDC + "; power row = has_power is True; share = power_rows/rows; power_orgs = distinct "
    "organization strings among power rows in the round (names as published)", source=SRC_I,
    note="power_org_names kept for audit; the paper names no organization")
put("cdc_power_share_pct_by_round", {r: round(100 * cov[r]["share"], 1) for r in ROUNDS}, "derived",
    filt=FILT_CDC, source=SRC_I)
put("cdc_power_orgs_by_round", {r: cov[r]["power_orgs"] for r in ROUNDS}, "count", filt=FILT_CDC,
    source=SRC_I, note="not monotonic; write 'fell from a peak of N to 0', never 'fewer each round'")
peak_r = max(ROUNDS, key=lambda r: cov[r]["share"])
put("cdc_power_share_peak", {"round": peak_r, "pct": round(100 * cov[peak_r]["share"], 1),
                             "date": dates[peak_r]}, "derived", filt=FILT_CDC, source=SRC_I)
peak_o = max(cov[r]["power_orgs"] for r in ROUNDS)
put("cdc_power_orgs_peak", {"value": peak_o, "rounds": [r for r in ROUNDS if cov[r]["power_orgs"] == peak_o]},
    "count", filt=FILT_CDC, source=SRC_I)
first_r = next(r for r in ROUNDS if cov[r]["power_rows"] > 0)
last_r = [r for r in ROUNDS if cov[r]["power_rows"] > 0][-1]
put("cdc_power_first_last_round", {"first": first_r, "first_date": dates[first_r], "last": last_r,
                                   "last_date": dates[last_r],
                                   "zero_after": [r for r in ROUNDS if ROUNDS.index(r) > ROUNDS.index(last_r)]},
    "count", filt=FILT_CDC, source=SRC_I)
plot_rounds = [r for r in ROUNDS if ROUNDS.index(r) >= ROUNDS.index(first_r)]
put("cdc_plotted_rounds", {"first": first_r, "last": plot_rounds[-1], "n_rounds": len(plot_rounds),
                           "rows": int(sum(cov[r]["rows"] for r in plot_rounds)),
                           "power_rows": int(sum(cov[r]["power_rows"] for r in plot_rounds)),
                           "omitted_rounds": [r for r in ROUNDS if r not in plot_rounds],
                           "omitted_rows": int(sum(cov[r]["rows"] for r in ROUNDS if r not in plot_rounds))},
    "count", filt=FILT_CDC + "; rounds drawn in Fig. 5a top = first round with a power row through the last "
    "round", source=SRC_I, note="cite this key, not the full-corpus 9,086/13, in the Fig. 5 caption")
put("cdc_power_total", {"power_rows": int(cdc.hp.sum()), "rows": len(cdc),
                        "pct": round(100 * cdc.hp.mean(), 1)}, "count", filt=FILT_CDC, source=SRC_I)
closed_any = pub[pub.division == "closed"]
co = {r: int(closed_any[(closed_any.release == r) & closed_any.hp].organization.nunique())
      for r in sorted(closed_any.release.unique(), key=lambda s: tuple(int(x) for x in s[1:].split(".")))}
put("closed_anytrack_power_orgs_by_round", co, "count",
    filt="division=='closed', any track; distinct organization strings among has_power rows", source=SRC_I)

# official exports for the last two rounds
j60 = pd.DataFrame(json.load(open(RAW + INPUTS["inference_v6.0_summary"])))
put("v60_official_power_rows", {"rows": len(j60), "has_power": int(j60.has_power.astype(bool).sum())},
    "count", source=INPUTS["inference_v6.0_summary"], filt="all rows in the official v6.0 summary file")
c61 = pd.read_csv(RAW + INPUTS["inference_v6.1_csv"], low_memory=False)
put("v61_official_power_rows", {"rows": len(c61),
                                "has_power": int((c61.has_power.astype(str) == "True").sum()),
                                "design_power_watts_nonempty": int(c61.design_power_watts.notna().sum())},
    "count", source=INPUTS["inference_v6.1_csv"], filt="all rows in the official v6.1 csv")

# ===================================================================== Part B: scale of metering
scale = {}
for r in ROUNDS:
    g = cdc[cdc.release == r]
    pw = g[g.hp]
    scale[r] = {"max_system_acc": g.total_accelerators.max(),
                "max_metered_acc": pw.total_accelerators.max() if len(pw) else None,
                "max_metered_nodes": pw.nodes.max() if len(pw) else None,
                "max_nodes": g.nodes.max()}
put("scale_by_round", scale, "count",
    filt=FILT_CDC + "; max_system_acc = largest total_accelerators among all rows of the round; "
    "max_metered_acc = largest total_accelerators among has_power rows", source=SRC_I,
    note="total_accelerators is the system total (checked in lesson3: equals nodes x accelerators_per_node "
    "in every row where all three exist)")
mm = [scale[r]["max_metered_acc"] for r in ROUNDS if scale[r]["max_metered_acc"] is not None]
put("max_metered_acc_range", [min(mm), max(mm)], "count",
    filt=FILT_CDC + "; rounds with at least one power row (" + first_r + " to " + last_r + ")", source=SRC_I)
pwr_cdc = cdc[cdc.hp]
put("cdc_metered_acc_counts",
    {str(int(k)): int(v) for k, v in pwr_cdc.total_accelerators.value_counts().sort_index().items()},
    "count", n=len(pwr_cdc), filt=FILT_CDC + "; has_power rows; rows per total_accelerators value",
    source=SRC_I, note="metered sizes span this whole range; max_metered_acc_range is the per-round "
    "MAXIMUM, never the size of every metered result")
put("max_metered_nodes_cdc", max(scale[r]["max_metered_nodes"] or 0 for r in ROUNDS), "count",
    filt=FILT_CDC + "; has_power rows", source=SRC_I)
allp = pub[pub.hp]
put("multinode_power_rows_any_division", int((allp.nodes > 1).sum()), "count", n=len(allp),
    filt="MLPerf Inference only; all divisions and tracks; has_power rows with nodes > 1", source=SRC_I,
    note=f"{int(allp.nodes.isna().sum())} power rows have no numeric nodes value. Inference only: Training "
    "metered multi-node runs (trn_max_metered), so never state this without the word Inference")
put("max_nodes_power_rows_any_division", allp.nodes.max(), "count", n=len(allp),
    filt="all divisions and tracks; has_power rows", source=SRC_I)
put("max_system_acc_v61", scale["v6.1"]["max_system_acc"], "count", filt=FILT_CDC + "; v6.1", source=SRC_I)

# Training
t = pd.read_csv(RAW + SRC_T, low_memory=False)
t = t[t.source == TRN_SOURCE].copy()
t["hp"] = t.has_power.astype(str).str.lower().isin(["true", "1"])
for c in ["nodes", "accelerator_count", "avg_power_watts", "energy_kj", "minutes"]:
    t[c] = pd.to_numeric(t[c], errors="coerce")
tp = t[t.hp]
tpu = tp.drop_duplicates(subset=["round", "submitter", "system", "canonical_benchmark", "avg_power_watts",
                                 "energy_kj", "minutes"])
put("trn_power_rows", {"raw": len(tp), "unique": len(tpu), "orgs": int(tpu.submitter.nunique()),
                       "rounds": sorted(tpu["round"].unique().tolist(),
                                        key=lambda s: tuple(int(x) for x in s[1:].split(".")))},
    "count", filt=f"source=='{TRN_SOURCE}'; has_power True; unique = drop rows identical in round, submitter, "
    "system, canonical_benchmark, avg_power_watts, energy_kj, minutes", source=SRC_T,
    note="'unique' counts records, not runs: one run metered at both the AC and the DC boundary is published "
    "under two system names (suffix -AC-Power / -DC-Power) and counts twice here; see trn_power_runs")
trn_ac_dc = tpu.assign(sysbase=tpu.system.str.replace(r"-(AC|DC)-Power$", "", regex=True))
trn_runs = trn_ac_dc.drop_duplicates(["round", "submitter", "sysbase", "canonical_benchmark", "minutes",
                                      "accelerator_count"])
put("trn_power_runs", {"runs": len(trn_runs), "records": len(tpu),
                       "systems_with_ac_dc_suffix": int(tpu.system.str.contains(r"-(AC|DC)-Power$").sum())},
    "count", n=len(tpu),
    filt="unique Training power records (trn_power_rows); system name with a trailing -AC-Power or -DC-Power "
    "removed; then drop records identical in round, submitter, system base name, canonical_benchmark, minutes, "
    "accelerator_count", source=SRC_T,
    note="a run = one timed result; its AC and DC power records are merged. Reproduces the audit's 19")
big =tpu[tpu.accelerator_count == tpu.accelerator_count.max()]
put("trn_max_metered", {"accelerators": big.accelerator_count.max(), "nodes": big.nodes.max(),
                        "round": big["round"].iloc[0], "date": big.release_date.iloc[0]},
    "count", filt="unique Training power rows; largest accelerator_count", source=SRC_T)
ac = big[big.system.str.contains("AC-Power")]
put("trn_max_metered_kw_ac", {b: round(w / 1000, 0) for b, w in zip(ac.canonical_benchmark, ac.avg_power_watts)},
    "measured", n=len(ac),
    filt="512-accelerator rows on the system whose name marks AC metering; avg_power_watts / 1000",
    source=SRC_T,
    note="the Training power rule lets interconnect power be estimated rather than metered "
    "(training/training_policies_power_measurement.adoc, 'Measure or Estimate Interconnects'); "
    "the same runs also appear under a DC-metered system name; never quote a median of the two benchmarks")
put("trn_metered_systems_in_max_round", int(big.system.nunique()), "count", source=SRC_T,
    note="AC- and DC-metered system names for the same runs")
rt = big["round"].iloc[0]
put("trn_max_system_in_round_of_max_metered", t[t["round"] == rt].accelerator_count.max(), "count",
    filt=f"source=='{TRN_SOURCE}'; round {rt}; all rows", source=SRC_T)

# ===================================================================== Part C: Server vs Offline
d = pub[(pub.division == "closed") & pub.hp & (pub.power_unit == "watts") & pub.sc.isin(["server", "offline"])].copy()
key = ["release", "organization", "system_name", "public_id", "canonical_model"]
dup = d.duplicated(key + ["sc"], keep=False)
n_dup = int(dup.sum())
d = d[~dup]
s = d[d.sc == "server"].set_index(key)
o = d[d.sc == "offline"].set_index(key)
j = s[["result", "power_result", "release_date", "track"]].join(
    o[["result", "power_result"]], rsuffix="_off", how="inner").reset_index()
n_pairs_raw = len(j)
j = j.drop_duplicates(subset=["release", "organization", "system_name", "result", "power_result",
                              "result_off", "power_result_off"])
n_twins = n_pairs_raw - len(j)
j["thr"] = j.result / j.result_off
j["pw"] = j.power_result / j.power_result_off
j["year"] = j.release_date.str[:4].astype(int)
j["era"] = np.where(j.year >= ERA_SPLIT_YEAR, "2024on", "2021to2023")
PF = ("division=='closed', has_power True, power_unit=='watts', scenario Server or Offline; pair key "
      "(release, organization, system_name, public_id, canonical_model); rows whose key+scenario repeats "
      "are dropped; pairs whose four measured values repeat within (release, organization, system_name) "
      "are -99/-99.9 accuracy-target twins of one run and kept once")
put("so_pairs_counts", {"dup_key_rows_dropped": n_dup, "pairs_before_twin_dedup": n_pairs_raw,
                        "twins_dropped": n_twins, "pairs": len(j),
                        "organizations": int(j.organization.nunique()),
                        "systems_org_name": int(j.groupby(["organization", "system_name"]).ngroups),
                        "tracks": j.track.value_counts().to_dict(),
                        "rounds": sorted(j.release.unique().tolist(),
                                         key=lambda s: tuple(int(x) for x in s[1:].split(".")))},
    "count", filt=PF, source=SRC_I)


def summ(x):
    return {"n": len(x), "thr_median": r3(x.thr.median()), "pw_median": r3(x.pw.median()),
            "thr_q25": r3(x.thr.quantile(.25)), "thr_q75": r3(x.thr.quantile(.75)),
            "pw_q25": r3(x.pw.quantile(.25)), "pw_q75": r3(x.pw.quantile(.75)),
            "thr_p10": r3(x.thr.quantile(.1)), "thr_p90": r3(x.thr.quantile(.9)),
            "pw_p10": r3(x.pw.quantile(.1)), "pw_p90": r3(x.pw.quantile(.9))}


put("so_all", summ(j), "derived", n=len(j), filt=PF, source=SRC_I,
    note="ratios = Server / Offline of published throughput (result) and published average wall power "
    "(power_result); both inputs measured, ratios derived")
out = j[j.thr < OUTLIER_THR]
put("so_outlier", [{"release": a.release, "organization": a.organization, "canonical_model": a.canonical_model,
                    "thr": float(a.thr), "pw": r3(a.pw)} for a in out.itertuples()],
    "derived", n=len(out), filt=f"pairs with throughput ratio < {OUTLIER_THR}", source=SRC_I,
    note="three orders of magnitude below every other pair while power ratio is ordinary; treated as a "
    "likely unit error (open question for the authors) and excluded from the plotted set")
jp = j[j.thr >= OUTLIER_THR].copy()
put("so_plot", summ(jp), "derived", n=len(jp), filt=PF + f"; throughput ratio >= {OUTLIER_THR}", source=SRC_I)
for era, g in jp.groupby("era"):
    put(f"so_era_{era}", summ(g) | {"organizations": int(g.organization.nunique())}, "derived", n=len(g),
        filt=PF + f"; throughput ratio >= {OUTLIER_THR}; release year " +
        (f">= {ERA_SPLIT_YEAR}" if era == "2024on" else f"< {ERA_SPLIT_YEAR}"), source=SRC_I)
put("so_share_thr_below", {"0.5": r3((jp.thr < 0.5).mean()), "0.75": r3((jp.thr < 0.75).mean()),
                           "n_below_0.5": int((jp.thr < 0.5).sum()), "n_below_0.75": int((jp.thr < 0.75).sum())},
    "derived", n=len(jp), filt=PF + f"; throughput ratio >= {OUTLIER_THR}", source=SRC_I)
put("so_min_thr_plot", r3(jp.thr.min()), "derived", n=len(jp), source=SRC_I)
put("so_share_pw_above_thr", r3((jp.pw > jp.thr).mean()), "derived", n=len(jp),
    filt="share of plotted pairs whose power ratio exceeds their throughput ratio", source=SRC_I,
    note="not 'power fell less than throughput': in so_pw_not_below_1 pairs power did not fall at all")
put("so_pw_not_below_1", {"n_pw_ge_1": int((jp.pw >= 1).sum()), "share": r3((jp.pw >= 1).mean())}, "derived",
    n=len(jp), filt="plotted pairs whose Server/Offline power ratio is at least 1", source=SRC_I)
lo = jp[jp.thr < 0.75]
put("so_low_load_pw_median", {"n": len(lo), "thr_median": r3(lo.thr.median()), "pw_median": r3(lo.pw.median())},
    "derived", n=len(lo), filt="plotted pairs with throughput ratio < 0.75", source=SRC_I)
put("so_points", [{"thr": float(a.thr), "pw": float(a.pw), "era": a.era, "release": a.release}
                  for a in jp.sort_values(["release", "thr"]).itertuples()],
    "derived", n=len(jp), filt=PF + f"; throughput ratio >= {OUTLIER_THR}", source=SRC_I,
    note="plotted values for Fig. 5b; names withheld")
# sensitivity: drop interactive-model rows (scenario-like labels inside model names)
ni = jp[~jp.canonical_model.str.contains("interactive", case=False, na=False)]
put("so_sens_no_interactive_models", summ(ni), "derived", n=len(ni), source=SRC_I,
    filt="plotted pairs without 'interactive' in canonical_model")
# modeled slope, not drawn
fits = {}
for lab, g in [("pooled_thr_ge_0.3", jp[jp.thr >= 0.3])] + [(e, g[g.thr >= 0.3]) for e, g in jp.groupby("era")]:
    ts = theilslopes(g.pw, g.thr)
    fits[lab] = {"n": len(g), "theil_sen_slope": r3(ts[0]), "ci95": [r3(ts[2]), r3(ts[3])],
                 "ols_slope": r3(np.polyfit(g.thr, g.pw, 1)[0])}
put("so_slope_power_on_throughput", fits, "modeled",
    filt="slope of power ratio on throughput ratio, pairs with throughput ratio >= 0.3", source=SRC_I,
    note="MODELED. Not drawn in Fig. 5b. A slope near 0 means power did not fall with Server load; the "
    "range of throughput ratios is narrow, so the slope is weakly identified")

# ===================================================================== Part D: MaxQ vs MaxP
x = pub[(pub.division == "closed") & (pub.track == "datacenter") & pub.sc.isin(["offline", "server"])].copy()
x["maxq"] = x.system_name.str.contains("maxq", case=False, na=False)
k = ["release", "organization", "accelerator", "total_accelerators", "canonical_model", "sc"]
q = x[x.maxq & x.hp].groupby(k).agg(q=("result", "max")).reset_index()
p = x[~x.maxq].groupby(k).agg(p=("result", "max"), p_has_power=("hp", "any")).reset_index()
mq = q.merge(p, on=k)
mq["ratio"] = mq.q / mq.p
mqd = mq.drop_duplicates(["release", "organization", "accelerator", "total_accelerators", "sc", "q", "p"])
put("maxq_pairs", {"pairs": len(mq), "nonmaxq_side_with_power": int(mq.p_has_power.sum()),
                   "pairs_dedup": len(mqd), "ratio_median_dedup": r3(mqd.ratio.median()),
                   "organizations": int(mqd.organization.nunique())},
    "derived", n=len(mqd),
    filt=FILT_CDC + "; Offline/Server; MaxQ = system_name contains 'MaxQ' and has_power; MaxP = best result "
    "of non-MaxQ rows with the same (release, organization, accelerator, total_accelerators, canonical_model, "
    "scenario); dedup drops pairs repeating (release, org, accelerator, total, scenario, MaxQ value, MaxP value)",
    source=SRC_I, note="unit = one MaxQ match key (its best metered MaxQ result), not one MaxQ row; "
    "nonmaxq_side_with_power = matched MaxP configurations that also carry power; the row-level reading is "
    "maxq_pairs_per_row")
# row-level reading: every metered MaxQ row matched to the best non-MaxQ row of its key (the audit's method)
xr = x.copy()
for c_ in ["accelerator", "canonical_model"]:
    xr[c_] = xr[c_].fillna("<NA>")
qr = xr[xr.maxq & xr.hp].dropna(subset=["result"])
br = (xr[~xr.maxq].dropna(subset=["result"]).sort_values("result", ascending=False)
      .drop_duplicates(k, keep="first")[k + ["result", "hp"]])
mr = qr[k + ["result"]].merge(br, on=k, suffixes=("_q", "_p"))
mr["ratio"] = mr.result_q / mr.result_p
mrd = mr.drop_duplicates(["release", "organization", "accelerator", "total_accelerators", "sc", "result_q",
                          "result_p"])
put("maxq_pairs_per_row", {"pairs": len(mr), "nonmaxq_side_with_power": int(mr.hp.sum()),
                           "pairs_dedup": len(mrd), "ratio_median_dedup": r3(mrd.ratio.median()),
                           "organizations": int(mrd.organization.nunique())},
    "derived", n=len(mrd),
    filt=FILT_CDC + "; Offline/Server; every metered MaxQ row (not one per key) matched to the best non-MaxQ "
    "row with the same (release, organization, accelerator, total_accelerators, canonical_model, scenario); "
    "missing accelerator/model strings kept as their own value; same dedup as maxq_pairs", source=SRC_I,
    note="the two readings differ in N only; the median and the zero metered non-MaxQ sides agree. The paper "
    "quotes no MaxQ pair count")
hk = ["release", "organization", "accelerator", "total_accelerators"]
hq = set(map(tuple, x[x.maxq & x.hp][hk].dropna().drop_duplicates().values.tolist()))
hn = set(map(tuple, x[~x.maxq & x.hp][hk].dropna().drop_duplicates().values.tolist()))
put("maxq_hw_keys_metered_both", {"maxq_metered_hw_keys": len(hq), "nonmaxq_metered_hw_keys": len(hn),
                                  "metered_in_both": len(hq & hn)}, "count",
    filt=FILT_CDC + "; Offline/Server; hardware key (release, organization, accelerator, total_accelerators); "
    "counts keys with a metered MaxQ-named row, a metered non-MaxQ row, and both", source=SRC_I)

# ===================================================================== Part E: Endpoints v1.0
sp = json.load(open(RAW + SRC_EP))
desc = []
for e in sp:
    s_ = e["system_power"]
    ns = s_["node_sets"]
    nacc = sum(n_["nodes_provisioned"] * ((n_.get("components") or {}).get("accelerator") or {}).get("count_per_node", 0)
               for n_ in ns)
    desc.append({"path": e["path"], "system": s_["system_desc_id"],
                 "methods": sorted({n_["power_method"] for n_ in ns}), "accelerators": nacc})
dd = pd.DataFrame(desc)
meth = pd.Series([m for ms in dd.methods for m in ms]).value_counts().to_dict()
put("ep_power_descriptors", {"files": len(dd), "distinct_systems": int(dd.system.nunique()), "methods": meth,
                             "measured": int(sum(v for m_, v in meth.items() if "measur" in m_))},
    "count", source=SRC_EP, filt="one entry per system_power.json in the v1.0 harvest")
mx = dd[dd.accelerators == dd.accelerators.max()]
put("ep_largest_system", {"accelerators": int(mx.accelerators.iloc[0]), "methods": sorted(set(sum(mx.methods, []))),
                          "descriptor_files": len(mx)},
    "rated", source=SRC_EP,
    filt="accelerators = sum over node sets of nodes_provisioned x accelerator count_per_node",
    note="power for this system is a provisioned (rated) value from the component-sum rule; nothing is metered")
ep = pd.read_csv(RAW + SRC_E)
cur = ep.groupby(["submission_package", "system"]).agg(points=("point", "size"),
                                                      cmin=("concurrency", "min"), cmax=("concurrency", "max"),
                                                      methods=("power_method", "nunique"))
put("ep_curves", {"curves": len(cur), "points": len(ep), "points_per_curve_min": int(cur.points.min()),
                  "points_per_curve_max": int(cur.points.max()),
                  "concurrency_span_min": r3((cur.cmax / cur.cmin).min()),
                  "concurrency_span_max": r3((cur.cmax / cur.cmin).max()),
                  "curves_with_one_power_method": int((cur.methods == 1).sum())},
    "count", source=SRC_E, filt="curve = (submission_package, system); span = max/min concurrency on a curve")
pcols = [c for c in ep.columns if re.search(r"pow|watt|energ|_kw", c, re.I)]
put("ep_point_power_columns", pcols, "count", source=SRC_E,
    note="the only power-related column is the method label; no per-point watts or energy field")
tree = RAW + "endpoints/endpoints_results_v1.0/"
pf = glob.glob(tree + "**/*power*", recursive=True)
in_point = [f for f in pf if re.search(r"/results/[^/]+/[^/]+/", f.replace(tree, ""))]
in_sys = [f for f in pf if re.search(r"/results/[^/]+/system_power\.json$", f)]
put("ep_power_files", {"power_files_total": len(pf), "system_level_under_results": len(in_sys),
                       "inside_point_directories": len(in_point)}, "count",
    source="endpoints/endpoints_results_v1.0/ (file tree)",
    filt="files whose name contains 'power'; point directories are results/<system>/<model>/<point>/",
    note="one extra file sits under src/ (a copy shipped with submission code)")
put("ep_cohort_month", sorted(ep.cohort.unique().tolist()), "metadata", source=SRC_E,
    note="Endpoints v1.0 cohorts carry a year-month only; Fig. 5a places the point at the first of that month")

json.dump({"manifest": manifest, "results": R}, open(OUT, "w"), indent=1)
print(json.dumps({k: v["value"] for k, v in R.items() if k not in ("so_points",)}, indent=1, default=str)[:12000])

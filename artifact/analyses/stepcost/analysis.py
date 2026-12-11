#!/usr/bin/env python3
"""Unit stepcost: a linear step-cost model of the Acc-2 over Acc-1 generation ratio (PREREG.md).

Reads data/raw (per-point result_summary.json, point.yaml, the public CSV) and two upstream
results: artifact/analyses/interactivity/results.json (pair membership, the measured ratio grid,
the frontiers) and the findings-curves loader prefix (declared configuration per point, executed
unchanged as partition_base does). Writes results.json next to this script.

Part A. Points of the six pair curves (G1, G2, G3; Acc-1 and Acc-2), with concurrency, median and
        p90 TPOT, e2e_avg_interactivity, tps, declared configuration.
Part B. Fits per curve: primary OLS TPOT_median = a + b C, and variants R1 (p90), R2 (log-log),
        R3 (modal declared configuration only), R4 (whole-turn ms per token, 1000/x).
Part C. Prediction test: R_model(x) = C_2(x)/C_1(x), C_i(x) = (1000/x - a_i)/b_i, against the
        interactivity unit's measured grid; MALE per pair; pass if MALE < ln 1.25.
        Secondary S1 (measured-point step ratios), S2 (decode-rate axis).
Part D. Decomposition R_model = F(x) * S, F = (1000/x - a_2)/(1000/x - a_1), S = b_1/b_2; D1.
Part E. Figure series for Fig. 7d (measured-point ratios; modeled line only under the PREREG rule).

Hand-written content: the threshold ln 1.25, the minimum of 3 points for R3, the grid size 64
(as the interactivity unit), the targets (read from the interactivity unit). No outcome number is
typed here. No vendor specification number is used.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import collections
import hashlib
import json
import re
import math
import os
import platform
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import yaml

ROOT = _PAPER_ROOT + "/"
RAW = ROOT + "data/raw/"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
PREREG = os.path.join(HERE, "PREREG.md")
CSV = "endpoints/mlperf_endpoints_v1.0_public.csv"
INTER = ROOT + "artifact/analyses/interactivity/results.json"
FC_SCRIPT = ROOT + "artifact/analyses/findings-curves/analysis.py"
# ---- pre-registered constants (PREREG.md s2, s3) ----
THRESH = math.log(1.25)
R3_MIN_POINTS = 3
GRID_N = 64
PAIRS = ["G1", "G2", "G3"]

R = {}


def put(key, value, kind, formula=None, source=None, n=None, note=None):
    e = {"value": value, "kind": kind}
    if n is not None:
        e["N"] = n
    if formula:
        e["formula"] = formula
    if source:
        e["source"] = source
    if note:
        e["note"] = note
    R[key] = e


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jload(p):
    with open(p) as f:
        return json.load(f)


# ---------------------------------------------------------------- upstream: pair membership
IR = jload(INTER)["results"]
GEN = IR["gen_pairs"]["value"]
RAWIDS = IR["audit_curve_raw_ids"]["value"]
SERIES = IR["fig_gen_ratio_series"]["value"]
FIGSER = {s["id"]: s for s in IR["fig_series"]["value"]}
TARGETS = IR["targets_tok_s_user"]["value"]

# declared configuration per point: findings-curves loader prefix, executed unchanged
_src = open(FC_SCRIPT).read()
_cut = _src.index("\nR = {}\n")
_prefix = _src[:_cut]
_ns = {"__file__": FC_SCRIPT, "__name__": "fc_prefix"}
exec(compile(_prefix, FC_SCRIPT + "#prefix", "exec"), _ns)
FC_CURVES = _ns["curves"]

# ---------------------------------------------------------------- Part A: points
csv = pd.read_csv(RAW + CSV)
pts = {}
curve_meta = {}
for g in PAIRS:
    for side in ("acc1_curve", "acc2_curve"):
        cid = GEN[g][side]
        rid = RAWIDS[cid]
        cohort = rid["pdir0"].split("/")[2]
        sel = csv[(csv.cohort == cohort) & (csv.submitter == rid["submitter"])
                  & (csv.submission_package == rid["package"]) & (csv.system == rid["system"])]
        assert len(sel) == FIGSER[cid]["points"].__len__(), (cid, len(sel))
        fc = {p["concurrency"]: p for p in FC_CURVES["v1.0|%s|%s|%s" % (cohort, rid["submitter"], rid["package"])]}
        rows = []
        for _, r in sel.iterrows():
            pdir = os.path.dirname(RAW + r.source_path)
            rs = jload(pdir + "/result_summary.json")
            py = yaml.safe_load(open(pdir + "/point.yaml"))
            assert int(py["concurrency"]) == int(r.concurrency)
            f = fc[int(r.concurrency)]
            rows.append(dict(C=int(r.concurrency), tpot_med=float(rs["tpot"]["median"]) / 1e6,
                             tpot_p90=float(rs["tpot"]["percentiles"]["90.0"]) / 1e6,
                             x=float(rs["e2e_avg_interactivity"]), tps=float(rs["tps"]),
                             cfg=json.dumps([f["partition"], f["drafter_len"], f["nodes_used"]])))
        df = pd.DataFrame(rows).sort_values("C").reset_index(drop=True)
        # cross-check against the interactivity unit's points
        fx = sorted((p["c"], p["x"], p["tps"]) for p in FIGSER[cid]["points"])
        assert all(abs(a[1] - b) < 1e-9 and abs(a[2] - c) < 1e-6 for a, b, c in zip(fx, df.x, df.tps)), cid
        pts[cid] = df
        curve_meta[cid] = dict(pair=g, side=side[:4], n_points=int(len(df)), concurrency=[int(c) for c in df.C],
                               n_declared_configs=int(df.cfg.nunique()))
# concurrencies where both curves of a pair declare the same
# [partition, drafter length, trays in use]; newer (acc2) over older (acc1) throughput at those points.
# compare a structured layout key, not the free-text description, since the two
# DeepSeek curves describe the same DEP4 layout in different words.
def _layout_key(desc):
    m = re.search(r"prefill \d+x\d+ \| decode \d+x\d+", desc)
    if m:
        return m.group(0)
    m = re.match(r"(DEP\d+|TP\d+ x DP\d+|TP\d+)", desc)
    assert m, desc
    return m.group(1)


def _cfg_key(cfg_json):
    part, drafter, trays = json.loads(cfg_json)
    assert part is not None and drafter is not None and trays is not None, cfg_json  # no match on missing fields
    return (_layout_key(part), drafter, trays)


_mc = {}
for g in PAIRS:
    a, b = pts[GEN[g]["acc1_curve"]], pts[GEN[g]["acc2_curve"]]
    A = {int(r.C): r for r in a.itertuples()}
    B = {int(r.C): r for r in b.itertuples()}
    m = sorted(c for c in set(A) & set(B) if _cfg_key(A[c].cfg) == _cfg_key(B[c].cfg))
    _mc[g] = {"concurrencies": m, "ratios": [float(B[c].tps / A[c].tps) for c in m],
              "matched_keys": [list(_cfg_key(A[c].cfg)) for c in m],
              "shared_concurrencies": len(set(A) & set(B))}
_all = [x for v in _mc.values() for x in v["ratios"]]
put("matched_config_ratios", {"by_pair": _mc, "n_points": len(_all),
                              "pairs_with_matches": sorted(g for g, v in _mc.items() if v["ratios"]),
                              "min": (min(_all) if _all else None), "max": (max(_all) if _all else None)},
    "derived", formula="acc2 tps / acc1 tps at each concurrency both curves ran with the same declared layout key (parallelism or prefill/decode pools), drafter length, and trays",
    source="points (result_summary.json tps; declared_config from the findings-curves loader)")
put("curves", curve_meta, "metadata", source="interactivity gen_pairs; public CSV; findings-curves loader prefix")
put("points", {cid: [dict(C=int(r.C), tpot_median_ms=r.tpot_med, tpot_p90_ms=r.tpot_p90, x=r.x, tps=r.tps,
                          declared_config=json.loads(r.cfg)) for r in df.itertuples()] for cid, df in pts.items()},
    "measured", source="result_summary.json (tpot.median, tpot.percentiles.90.0 in ns -> ms; e2e_avg_interactivity; tps); "
                       "declared_config = [partition, drafter length, trays in use] from the findings-curves loader")


# ---------------------------------------------------------------- Part B: fits (one code path)
def ols(xv, yv):
    X = np.column_stack([np.ones(len(xv)), xv])
    beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
    res = yv - X @ beta
    n = len(xv)
    ss_res = float(res @ res)
    ss_tot = float(((yv - yv.mean()) ** 2).sum())
    if n > 2:
        s2 = ss_res / (n - 2)
        cov = s2 * np.linalg.inv(X.T @ X)
        se = [float(math.sqrt(cov[0, 0])), float(math.sqrt(cov[1, 1]))]
    else:
        se = [None, None]
    return dict(a=float(beta[0]), b=float(beta[1]), se_a=se[0], se_b=se[1],
                r2=(1 - ss_res / ss_tot) if ss_tot > 0 else None, n=n,
                resid_min=float(res.min()), resid_max=float(res.max()))


def modal_subset(df):
    cnt = collections.Counter(df.cfg)
    top = max(cnt.values())
    cands = [c for c, k in cnt.items() if k == top]
    pick = cands[0] if len(cands) == 1 else df[df.cfg.isin(cands)].sort_values("C").cfg.iloc[0]
    return df[df.cfg == pick], pick


def fit(df, variant):
    """Returns a dict with a callable C_of_x (supportable concurrency at required rate x)."""
    if variant in ("primary", "R1_p90", "R4_wholeturn", "R3_config"):
        d = df
        info = {}
        if variant == "R3_config":
            d, pick = modal_subset(df)
            info = dict(modal_config=json.loads(pick), n_modal=int(len(d)))
            if len(d) < R3_MIN_POINTS:
                return dict(variant=variant, fitted=False, **info)
        y = {"primary": d.tpot_med, "R3_config": d.tpot_med, "R1_p90": d.tpot_p90,
             "R4_wholeturn": 1000.0 / d.x}[variant].to_numpy()
        f = ols(d.C.to_numpy(dtype=float), y)
        f.update(info, variant=variant, fitted=True, form="linear")
        return f
    if variant == "R2_log":
        f = ols(np.log(df.C.to_numpy(dtype=float)), np.log(df.tpot_med.to_numpy()))
        return dict(alpha=f["a"], beta=f["b"], se_alpha=f["se_a"], se_beta=f["se_b"], r2_log=f["r2"], n=f["n"],
                    variant=variant, fitted=True, form="power")
    raise ValueError(variant)


def C_of_x(f, x):
    if f["form"] == "linear":
        return (1000.0 / x - f["a"]) / f["b"]
    # power law: ln t = alpha + beta ln C  ->  C = (t / e^alpha)^(1/beta), t = 1000/x
    t = 1000.0 / x
    return (t / math.exp(f["alpha"])) ** (1.0 / f["beta"]) if t > 0 else float("nan")


VARIANTS = ["primary", "R1_p90", "R2_log", "R3_config", "R4_wholeturn"]
FITS = {v: {cid: fit(df, v) for cid, df in pts.items()} for v in VARIANTS}
put("fits", {v: {cid: {k: val for k, val in f.items()} for cid, f in FITS[v].items()} for v in VARIANTS}, "modeled",
    formula="OLS per curve. primary: TPOT_median_ms = a + b C (all points). R1: p90 TPOT. R2: ln TPOT_median = alpha + "
            "beta ln C. R3: primary on the points carrying the curve's most common declared configuration (>= 3 points). "
            "R4: 1000/e2e_avg_interactivity (whole-turn ms per output token) = a + b C",
    note="fitted model parameters, not measurements; a and b mix hardware and software")
ratios = {}
for v in ("primary", "R1_p90", "R3_config", "R4_wholeturn"):
    ratios[v] = {}
    for g in PAIRS:
        f1, f2 = FITS[v][GEN[g]["acc1_curve"]], FITS[v][GEN[g]["acc2_curve"]]
        if f1.get("fitted") and f2.get("fitted"):
            ratios[v][g] = dict(a1_over_a2=f1["a"] / f2["a"], b1_over_b2=f1["b"] / f2["b"],
                                r2=[f1["r2"], f2["r2"]], a=[f1["a"], f2["a"]], b=[f1["b"], f2["b"]])
        else:
            ratios[v][g] = None
put("fit_ratios", ratios, "modeled", formula="a1/a2 and b1/b2, Acc-1 over Acc-2 (above 1: Acc-2 lower)")
r2_primary = [f["r2"] for f in FITS["primary"].values()]
put("primary_r2_range", [min(r2_primary), max(r2_primary)], "modeled", n=len(r2_primary))
put("primary_floor_ratio_range", [min(ratios["primary"][g]["a1_over_a2"] for g in PAIRS),
                                  max(ratios["primary"][g]["a1_over_a2"] for g in PAIRS)], "modeled")
put("primary_slope_ratio_range", [min(ratios["primary"][g]["b1_over_b2"] for g in PAIRS),
                                  max(ratios["primary"][g]["b1_over_b2"] for g in PAIRS)], "modeled")


# ---------------------------------------------------------------- Part C: prediction test
def model_ratio(v, g, x):
    c1 = C_of_x(FITS[v][GEN[g]["acc1_curve"]], x)
    c2 = C_of_x(FITS[v][GEN[g]["acc2_curve"]], x)
    if not (c1 > 0 and c2 > 0) or any(map(math.isnan, (c1, c2))):
        return None
    return c2 / c1


def score(v, g, xs, rs):
    errs = []
    nonpos = 0
    for x, r in zip(xs, rs):
        m = model_ratio(v, g, x)
        if m is None:
            errs.append(float("inf"))
            nonpos += 1
        else:
            errs.append(abs(math.log(m) - math.log(r)))
    e = np.array(errs)
    male = float(np.median(e))
    return dict(MALE=male, max_abs_log_err=float(e.max()), share_within_ln1_25=float((e < THRESH).mean()),
                n=len(xs), n_model_nonpositive=nonpos, passes=bool(male < THRESH),
                model_over_measured_median=float(np.exp(np.median([math.log(model_ratio(v, g, x)) - math.log(r)
                                                                   for x, r in zip(xs, rs) if model_ratio(v, g, x)]))) if nonpos < len(xs) else None)


def frontier(points):
    keep = []
    for i, (x, y) in enumerate(points):
        if not any((x2 >= x and y2 >= y and (x2 > x or y2 > y)) for j, (x2, y2) in enumerate(points) if j != i):
            keep.append((x, y))
    return sorted(keep)


def interp(fr, xq):
    fx = np.array([a[0] for a in fr])
    fy = np.array([a[1] for a in fr])
    if xq < fx.min() or xq > fx.max():
        return None
    return float(np.exp(np.interp(math.log(xq), np.log(fx), np.log(fy))))


def step(fr, xq):
    if xq < fr[0][0] or xq > fr[-1][0]:
        return None
    return max(y for x, y in fr if x >= xq)


test = {}
for v in ("primary", "R1_p90", "R2_log", "R3_config", "R4_wholeturn"):
    test[v] = {}
    for g in PAIRS:
        if not (FITS[v][GEN[g]["acc1_curve"]].get("fitted") and FITS[v][GEN[g]["acc2_curve"]].get("fitted")):
            test[v][g] = None
            continue
        ser = SERIES[g]["series"]
        test[v][g] = score(v, g, [p[0] for p in ser], [p[1] for p in ser])
put("prediction_test", test, "modeled",
    formula="per pair: errors |ln R_model(x) - ln R(x)| over the interactivity unit's 64-point grid "
            "(fig_gen_ratio_series); MALE = median; pass if MALE < ln 1.25; R_model = C_2(x)/C_1(x); +inf where a "
            "modeled concurrency is <= 0",
    note="R(x) measured (log-log interpolation between measured points); R_model fitted")
put("primary_decision", {"passes_all_three": all(test["primary"][g]["passes"] for g in PAIRS),
                         "per_pair": {g: test["primary"][g]["passes"] for g in PAIRS},
                         "threshold_ln": THRESH}, "modeled")
put("threshold_fraction", 0.25, "declared", source="PREREG.md s3 (within 25%: MALE < ln 1.25)")
put("threshold_factor", 1 + R["threshold_fraction"]["value"], "derived", note="the PREREG tolerance as a factor, |ln(model/measured)| < ln(threshold_factor)")

# S1: measured-point ratios (step rule) at every frontier x of either curve in the shared range
s1, s1_series = {}, {}
for g in PAIRS:
    c1, c2 = GEN[g]["acc1_curve"], GEN[g]["acc2_curve"]
    f1 = frontier([(p["x"], p["tps"]) for p in FIGSER[c1]["points"]])
    f2 = frontier([(p["x"], p["tps"]) for p in FIGSER[c2]["points"]])
    lo, hi = max(f1[0][0], f2[0][0]), min(f1[-1][0], f2[-1][0])
    xs = sorted({x for x, _ in f1 + f2 if lo <= x <= hi})
    rr = [step(f2, x) / step(f1, x) for x in xs]
    which = ["Acc-1" if any(abs(x - a) < 1e-12 for a, _ in f1) else "Acc-2" for x in xs]
    s1_series[g] = [[x, r, w] for x, r, w in zip(xs, rr, which)]
    s1[g] = score("primary", g, xs, rr)
    s1[g]["R_step_min"], s1[g]["R_step_max"] = min(rr), max(rr)
put("S1_measured_point_ratios", s1, "derived",
    formula="R_step(x) = T_step,Acc-2(x) / T_step,Acc-1(x), T_step = best measured tps among frontier points with "
            "e2e_avg_interactivity >= x, at every frontier x of either curve in the shared range; scored against the "
            "primary model", note="ratios of measured points, no interpolation")

# S2: decode-rate axis (x = 1000 / median TPOT), same frontier and interpolation rules
s2 = {}
for g in PAIRS:
    c1, c2 = GEN[g]["acc1_curve"], GEN[g]["acc2_curve"]
    f1 = frontier([(1000.0 / r.tpot_med, r.tps) for r in pts[c1].itertuples()])
    f2 = frontier([(1000.0 / r.tpot_med, r.tps) for r in pts[c2].itertuples()])
    lo, hi = max(f1[0][0], f2[0][0]), min(f1[-1][0], f2[-1][0])
    if lo > hi:
        s2[g] = None
        continue
    xs = [float(v) for v in np.clip(np.exp(np.linspace(math.log(lo), math.log(hi), GRID_N)), lo, hi)]
    rr = [interp(f2, x) / interp(f1, x) for x in xs]
    s2[g] = score("primary", g, xs, rr)
    s2[g]["shared_decode_range"] = [lo, hi]
put("S2_decode_axis", s2, "derived",
    formula="measured R on the decode-rate axis (1000/median TPOT ms vs tps), frontier + log-log interpolation on a "
            "64-point log grid of the shared range; scored against the primary model")

# ---------------------------------------------------------------- Part D: decomposition
dec = {}
D1 = {}
for g in PAIRS:
    f1, f2 = FITS["primary"][GEN[g]["acc1_curve"]], FITS["primary"][GEN[g]["acc2_curve"]]
    S = f1["b"] / f2["b"]
    ser = SERIES[g]["series"]
    lo, hi = ser[0][0], ser[-1][0]
    xs_eval = {"grid_min": lo, "grid_max": hi}
    for t in TARGETS:
        if lo <= t <= hi:
            xs_eval["target_%d" % t] = float(t)
    lst = GEN[g]["largest_shared_target"]
    out = {}
    for name, x in xs_eval.items():
        u = 1000.0 / x
        if u - f1["a"] <= 0 or u - f2["a"] <= 0:
            out[name] = dict(x=x, defined=False)
            continue
        F = (u - f2["a"]) / (u - f1["a"])
        Rm = F * S
        out[name] = dict(x=x, defined=True, floor_factor=F, slope_factor=S, R_model=Rm,
                         floor_share=math.log(F) / math.log(Rm), slope_share=math.log(S) / math.log(Rm))
    dec[g] = out
    k = "target_%d" % lst
    D1[g] = dict(largest_shared_target=lst,
                 floor_share_at_largest_target=out[k].get("floor_share"),
                 floor_share_grid_min=out["grid_min"].get("floor_share"),
                 floor_share_grid_max=out["grid_max"].get("floor_share"),
                 holds=bool(out[k].get("defined") and out["grid_max"].get("defined") and out["grid_min"].get("defined")
                            and out[k]["floor_share"] > 0.5
                            and out["grid_max"]["floor_share"] > out["grid_min"]["floor_share"]),
                 undefined_at=[n for n, o in out.items() if not o.get("defined")],
                 claimable=bool(test["primary"][g]["passes"]))
put("decomposition", dec, "modeled",
    formula="R_model(x) = F(x) * S exactly; F = (1000/x - a_2)/(1000/x - a_1); S = b_1/b_2; "
            "floor share = ln F / ln R_model; slope share = ln S / ln R_model (primary fit)")
put("D1", D1, "modeled", note="D1 holds when the floor share at the largest shared target > 0.5 and the floor share at the "
                               "largest grid x exceeds that at the smallest; claimable only where the primary test passes")

# ---------------------------------------------------------------- Part E: figure series (Fig. 7d)
show_model = R["primary_decision"]["value"]["passes_all_three"]
fig = {}
for g in PAIRS:
    ser = SERIES[g]["series"]
    xs = [p[0] for p in ser]
    fig[g] = dict(measured_points=s1_series[g],
                  acc1_anchored_points=[[x, r] for x, r, w in s1_series[g] if w == "Acc-1"],
                  model_line=([[x, model_ratio("primary", g, x)] for x in xs] if show_model else None),
                  peak_ratio=GEN[g]["peak_ratio"])
put("fig7d_series", fig, "derived",
    note="measured_points: [x, R_step, curve whose frontier x it is]; acc1_anchored_points: the subset at Acc-1 frontier "
         "points (each measured Acc-1 point against the best measured Acc-2 point at the same or higher interactivity; "
         "drawn in Fig. 7d, PREREG amendment 1); model_line only when the primary test passes on "
         "all three pairs (PREREG s7); peak_ratio from interactivity gen_pairs")

# ---------------------------------------------------------------- manifest
man = {
    "script": os.path.relpath(__file__, ROOT), "script_sha256": sha256(__file__),
    "command": "/usr/local/bin/python3 analysis.py", "cwd": os.path.relpath(HERE, ROOT),
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": sys.version.split()[0], "platform": platform.platform(),
    "numpy": np.__version__, "pandas": pd.__version__, "pyyaml": yaml.__version__,
    "inputs_sha256": {"csv": sha256(RAW + CSV), "interactivity_results": sha256(INTER),
                      "findings_curves_prefix": hashlib.sha256(_prefix.encode()).hexdigest()},
    "prereg_sha256": sha256(PREREG), "seeds": "none (nothing sampled)",
}
R["prereg_sha256"] = {"value": man["prereg_sha256"], "kind": "metadata", "source": "analysis/stepcost/PREREG.md"}
with open(OUT, "w") as f:
    json.dump({"manifest": man, "results": R}, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("wrote", OUT, len(R), "keys")
for k in ("fit_ratios", "primary_r2_range", "primary_decision", "D1"):
    print(k, json.dumps(R[k]["value"], default=str)[:900])
for v in test:
    print("test", v, {g: (None if t is None else (round(t["MALE"], 3), t["passes"], round(t["share_within_ln1_25"], 2),
                                                 t["n_model_nonpositive"])) for g, t in test[v].items()})
print("S1", {g: (round(t["MALE"], 3), t["passes"]) for g, t in s1.items()})
print("S2", {g: (None if t is None else (round(t["MALE"], 3), t["passes"])) for g, t in s2.items()})

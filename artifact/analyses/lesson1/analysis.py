#!/usr/bin/env python3
"""Lesson 1 unit (Section 3, Fig. 2): model lifecycle and coverage in MLPerf Inference
closed datacenter, with a Training closed corroboration.

Reads only files under data/raw (read-only). Writes results.json next to this script.
Every value in results.json is computed here from a raw file; the only hand-written
content is name-normalization maps (string aliases observed in the raw files) and
display labels for model families.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import scipy
from scipy.stats import fisher_exact

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "training": "training/mlperf_training_all_versions.csv",
}
DAYS_PER_MONTH = 365.25 / 12  # 30.4375, mean Gregorian month
SURVIVAL_MONTHS = 24
ERA_SPLIT_YEAR = 2022  # entry year <= 2022 vs >= 2023 (memo Lesson 1 definition)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix (same rule as corpus unit)."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


# canonical_model regex -> family. Aliases observed in the closed datacenter rows.
# 'vlm' (v6.1) and 'qwen3-vl-235b-a22b' (v6.0) share model_raw 'qwen3-vl-235b-a22b';
# 'text-to-video' (v6.1) and 'wan-2.2-t2v-a14b' (v6.0) share model_raw 'wan-2.2-t2v-a14b'.
# The script checks both alias claims against model_raw below.
# The two v6.1 end-to-end benchmarks carry different model_raw strings (e2e-rag-qna,
# e2e-rag-db), so they are kept as two families, like any two benchmarks; checked below.
INF_FAMILY = [
    (r"^(resnet-50-v1\.5|resnet50|resnet|closed-model:-resnet-50-v1\.5)$", "resnet50"),
    (r"^(ssd-w/-resnet-34|ssd-large)$", "ssd-resnet34"),
    (r"^bert", "bert"),
    (r"^3d-u", "3d-unet"),
    (r"^dlrm-99", "dlrm-v1"),
    (r"^dlrm-v2", "dlrm-v2"),
    (r"^dlrm-v3", "dlrm-v3"),
    (r"^rnn-t$", "rnnt"),
    (r"^retinanet$", "retinanet"),
    (r"^gptj", "gptj"),
    (r"^llama2-70b", "llama2-70b"),
    (r"^stable-diffusion-xl$", "sdxl"),
    (r"^mixtral", "mixtral-8x7b"),
    (r"^llama3\.1-405b$", "llama3.1-405b"),
    (r"^llama3\.1-8b", "llama3.1-8b"),
    (r"^rgat$", "rgat"),
    (r"^deepseek-r1$", "deepseek-r1"),
    (r"^whisper$", "whisper"),
    (r"^gpt-oss-120b$", "gpt-oss-120b"),
    (r"^(vlm|qwen3-vl-235b-a22b)$", "qwen3-vl-235b"),
    (r"^(text-to-video|wan-2\.2-t2v-a14b)$", "wan2.2-t2v"),
    (r"^end-to-end-question-answering$", "e2e-rag-qna"),
    (r"^end-to-end-vector-database$", "e2e-rag-db"),
]

# Vendor-neutral display labels (STYLE_GUIDE Gate 5). A size token appears in a label only
# when that token is present in the family's raw model strings; checked below.
FAMILY_LABEL = {
    "resnet50": ("Image classifier", None),
    "ssd-resnet34": ("Object detector, large", None),
    "bert": ("Language encoder", None),
    "3d-unet": ("3D medical segmenter", None),
    "dlrm-v1": ("Recommender v1", None),
    "rnnt": ("Speech recognizer v1", None),
    "retinanet": ("Object detector", None),
    "dlrm-v2": ("Recommender v2", None),
    "gptj": ("Small LLM", None),
    "llama2-70b": ("70B LLM", "70b"),
    "sdxl": ("Text-to-image", None),
    "mixtral-8x7b": ("8x7B MoE LLM", "8x7b"),
    "llama3.1-405b": ("405B LLM", "405b"),
    "rgat": ("Graph network", None),
    "deepseek-r1": ("Reasoning LLM", None),
    "llama3.1-8b": ("8B LLM", "8b"),
    "whisper": ("Speech recognizer v2", None),
    "dlrm-v3": ("Recommender v3", None),
    "gpt-oss-120b": ("120B MoE LLM", "120b"),
    "qwen3-vl-235b": ("235B vision-language", "235b"),
    "wan2.2-t2v": ("Text-to-video", None),
    "e2e-rag-qna": ("Retrieval QA pipeline", None),
    "e2e-rag-db": ("Retrieval vector DB", None),
}

# Successor markers removed (revision 2026-11-21). The raw data carry no task field, so a
# 'same task' successor relation cannot be derived from data/raw; whether retirements were
# replacements is an open author question (memo Sec. 5, Q1). Fig. 2 draws no successor marks.

TRN_FAMILY = {"bert_1": "bert", "bert_large": "bert", "stable_diffusion_v2": "stable_diffusion"}


def inf_family(m):
    if pd.isna(m):
        return None
    for pat, fam in INF_FAMILY:
        if re.search(pat, m):
            return fam
    return None


R = {}


def put(key, value, kind, n=None, filt=None, source=None, note=None):
    if isinstance(value, (np.integer,)):
        value = int(value)
    if isinstance(value, (np.floating,)):
        value = float(value)
    rec = {"value": value, "kind": kind}
    if n is not None:
        rec["n"] = int(n)
    if filt:
        rec["filter"] = filt
    if source:
        rec["source"] = source
    if note:
        rec["note"] = note
    R[key] = rec


def lifecycle(df, rnd_col, date_col, fam_col, org_col):
    dates = df.groupby(rnd_col)[date_col].first().sort_values()
    rounds = list(dates.index)
    sub = (df.groupby([fam_col, rnd_col])[org_col].nunique().unstack()
           .reindex(columns=rounds).fillna(0).astype(int))
    final = rounds[-1]
    recs = []
    for f in sub.index:
        pres = [r for r in rounds if sub.loc[f, r] > 0]
        e, x = pres[0], pres[-1]
        peak = int(sub.loc[f].max())
        recs.append(dict(
            family=f, entry=e, exit=x, entry_date=dates[e], exit_date=dates[x],
            rounds_present=len(pres), gaps=(rounds.index(x) - rounds.index(e) + 1) - len(pres),
            retired=x != final, peak=peak, peak_round=sub.loc[f].idxmax(),
            final=int(sub.loc[f, x]), final_over_peak=sub.loc[f, x] / peak,
            span_months=(dates[x] - dates[e]).days / DAYS_PER_MONTH))
    L = pd.DataFrame(recs)
    L["order"] = [rounds.index(e) for e in L.entry]
    L = L.sort_values(["order", "family"]).reset_index(drop=True)
    return L, sub, dates, rounds


def survival(L, sub, dates, rounds, months, split_year, threshold="mean_month"):
    """Alive at 24 months = present in the first round dated >= entry + 24 months.
    Only families whose entry date is >= 24 months before the final round (full follow-up)."""
    final_date = dates[rounds[-1]]
    rows = []
    for _, r in L.iterrows():
        if threshold == "mean_month":
            due = r.entry_date + pd.Timedelta(days=months * DAYS_PER_MONTH)
        elif threshold == "calendar":
            due = r.entry_date + pd.DateOffset(months=months)
        else:  # 'days730'
            due = r.entry_date + pd.Timedelta(days=730)
        if final_date < due:
            continue
        check = [x for x in rounds if dates[x] >= due][0]
        alive = bool(sub.loc[r.family, check] > 0)
        rows.append(dict(family=r.family, entry=r.entry, entry_year=int(r.entry_date.year),
                         check_round=check, alive=alive))
    S = pd.DataFrame(rows)
    early = S[S.entry_year <= split_year]
    late = S[S.entry_year > split_year]
    table = [[int(early.alive.sum()), int((~early.alive).sum())],
             [int(late.alive.sum()), int((~late.alive).sum())]]
    p = float(fisher_exact(table, alternative="two-sided")[1])
    return S, table, p


def survival_in_force(L, sub, dates, rounds, months, threshold="mean_month"):
    """the 24-month test under the half-life headline's exit convention. A family
    counts as measured from its entry round until the round after its last result (halflife in_force convention;
    a family in the final round is still measured). Still measured at entry + 24 months = that exit date falls at
    or after the due date. Same eligibility as survival() (due date on or before the final round)."""
    final_date = dates[rounds[-1]]
    rows = []
    for _, r in L.iterrows():
        if threshold == "mean_month":
            due = r.entry_date + pd.Timedelta(days=months * DAYS_PER_MONTH)
        elif threshold == "calendar":
            due = r.entry_date + pd.DateOffset(months=months)
        else:  # 'days730'
            due = r.entry_date + pd.Timedelta(days=730)
        if final_date < due:
            continue
        present = [x for x in rounds if sub.loc[r.family, x] > 0]
        last = present[-1]
        exit_round = None if last == rounds[-1] else rounds[rounds.index(last) + 1]
        alive = exit_round is None or dates[exit_round] >= due
        rows.append(dict(family=r.family, entry=r.entry, last_round=last, exit_round=exit_round,
                         due=str(due.date()), alive=bool(alive)))
    return pd.DataFrame(rows)


# ============================================================== inputs and manifest
paths = {k: os.path.join(RAW, v) for k, v in INPUTS.items()}
try:
    git_sha = subprocess.run(["git", "-C", HERE, "rev-parse", "HEAD"], capture_output=True,
                             text=True).stdout.strip() or None
except Exception:
    git_sha = None
manifest = {
    "script": os.path.relpath(os.path.abspath(__file__), _PAPER_ROOT),
    "script_sha256": sha256(os.path.abspath(__file__)),
    "code_git_sha": git_sha,
    "code_git_note": "folder is not a git repository; script_sha256 identifies the code" if not git_sha else None,
    "command": "/usr/local/bin/python3 analysis.py",
    "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "python": sys.version.split()[0],
    "pandas": pd.__version__,
    "numpy": np.__version__,
    "scipy": scipy.__version__,
    "platform": platform.platform(),
    "seeds": "none (deterministic counts; no sampling)",
    "inputs": {k: {"path": INPUTS[k], "sha256": sha256(p)} for k, p in paths.items()},
}

# ============================================================== Inference closed datacenter
SRC_I = INPUTS["inference"]
d = pd.read_csv(paths["inference"], low_memory=False)
d["release_date"] = pd.to_datetime(d["release_date"])
d["family"] = d["canonical_model"].map(inf_family)
d["org"] = d["organization"].map(norm_org)
FILT_I = "division=='closed' and track=='datacenter' (excludes 12 v5.0 rows tagged 'datacenter,edge')"
cdc = d[(d.division == "closed") & (d.track == "datacenter")].copy()
put("inf_cdc_rows", len(cdc), "count", filt=FILT_I, source=SRC_I)
unmapped = cdc[cdc.family.isna()].canonical_model.unique().tolist()
assert not unmapped, f"unmapped canonical_model strings: {unmapped}"
put("inf_cdc_unmapped_rows", int(cdc.family.isna().sum()), "count", filt=FILT_I, source=SRC_I)
put("inf_cdc_inferred_rows", int((cdc.inferred == True).sum()), "count", filt=FILT_I + " and inferred==True",
    source=SRC_I, note="included in the primary analysis; see sens_excl_inferred. The column's origin is not documented in "
         "data/raw (README, manifests); the rules define 'inferred' only for edge scenario conversions, while "
         "these rows are all v6.0/v6.1 datacenter rows")

# alias checks against model_raw
raw_by_fam = cdc.groupby("family").apply(
    lambda g: sorted(set(g.canonical_model.astype(str).str.lower()) | set(g.model_raw.astype(str).str.lower())),
    include_groups=False).to_dict()
for fam_name, alias_a, alias_b in [("qwen3-vl-235b", "vlm", "qwen3-vl-235b-a22b"),
                                   ("wan2.2-t2v", "text-to-video", "wan-2.2-t2v-a14b")]:
    raws = set(cdc[cdc.canonical_model.isin([alias_a, alias_b])].model_raw.str.lower())
    assert len(raws) == 1, (fam_name, raws)
    put(f"alias_check_{fam_name}", {"canonical_models": [alias_b, alias_a], "shared_model_raw": sorted(raws)[0]},
        "constructed", filt=FILT_I, source=SRC_I,
        note="both canonical_model strings carry the same model_raw, so they are mapped to one family")
# split check: the two end-to-end benchmarks must carry disjoint model_raw strings
e2e_raw = {cm: sorted(set(cdc[cdc.canonical_model == cm].model_raw.astype(str).str.lower()))
           for cm in ["end-to-end-question-answering", "end-to-end-vector-database"]}
assert not (set(e2e_raw["end-to-end-question-answering"]) & set(e2e_raw["end-to-end-vector-database"])), e2e_raw
put("split_check_e2e", e2e_raw, "constructed", filt=FILT_I, source=SRC_I,
    note="the two canonical_model strings carry different model_raw strings, so they are two families")
for fam_name, (label, tok) in FAMILY_LABEL.items():
    if tok is not None:
        assert any(tok in s.replace("_", ".").replace("-", "") or tok in s for s in raw_by_fam[fam_name]), (fam_name, tok)

L, sub, dates, rounds = lifecycle(cdc, "release", "release_date", "family", "org")
assert set(L.family) == set(FAMILY_LABEL), set(L.family) ^ set(FAMILY_LABEL)
put("inf_rounds", rounds, "count", filt=FILT_I, source=SRC_I)
put("inf_round_dates", {r: str(dates[r].date()) for r in rounds}, "count", source=SRC_I)
put("inf_families", len(L), "count", filt=FILT_I, source=SRC_I)
put("submitters_matrix", {f: {r: int(sub.loc[f, r]) for r in rounds} for f in L.family}, "count",
    filt=FILT_I + "; cell = distinct normalized organizations with >=1 row of the family in the round",
    source=SRC_I)
put("family_order", list(L.family), "constructed", note="sorted by entry round, then family id")
put("family_labels", {f: FAMILY_LABEL[f][0] for f in L.family}, "constructed",
    note="vendor-neutral labels; size tokens checked against raw model strings")
put("families_with_gaps", list(L[L.gaps > 0].family), "count", filt=FILT_I, source=SRC_I)

lc = {}
for _, r in L.iterrows():
    lc[r.family] = dict(entry=r.entry, exit=r.exit, retired=bool(r.retired), peak=int(r.peak),
                        peak_round=r.peak_round, final=int(r.final),
                        final_over_peak=round(float(r.final_over_peak), 6),
                        span_months=round(float(r.span_months), 2))
put("lifecycle", lc, "derived", filt=FILT_I, source=SRC_I,
    note="retired = absent from the final round (v6.1); final = submitters in exit round; "
         "final_over_peak unrounded to 6 decimals")

ret = L[L.retired]
put("retired_n", len(ret), "count", n=len(L), filt=FILT_I + "; families absent from v6.1", source=SRC_I)
put("retired_families", list(ret.family), "count", filt=FILT_I, source=SRC_I)
med = float(np.median(ret.final_over_peak.values))
put("retired_median_final_over_peak", round(med, 3), "derived", n=len(ret), filt=FILT_I, source=SRC_I,
    note=f"median of unrounded per-family ratios; full precision {med:.6f}")
put("retired_median_final_submitters", float(ret.final.median()), "derived", n=len(ret), filt=FILT_I, source=SRC_I)
hi = ret[ret.final >= 10]
put("retired_final_ge10_n", len(hi), "count", n=len(ret), filt=FILT_I + "; final-round submitters >= 10",
    source=SRC_I)
put("retired_final_ge10_min", int(hi.final.min()), "count", n=len(hi), source=SRC_I)
put("retired_final_ge10_max", int(hi.final.max()), "count", n=len(hi), source=SRC_I)
put("retired_ge_half_peak_n", int((ret.final_over_peak >= 0.5).sum()), "count", n=len(ret), source=SRC_I)
atpeak = ret[ret.final == ret.peak]
put("retired_at_peak", {f: int(v) for f, v in zip(atpeak.family, atpeak.final)}, "count",
    n=len(ret), filt=FILT_I + "; final == peak", source=SRC_I)
put("retired_at_peak_n", len(atpeak), "count", n=len(ret), source=SRC_I)
rs = ret.sort_values("final_over_peak")
put("retired_final_over_peak_sorted", [[f, round(float(v), 6)] for f, v in zip(rs.family, rs.final_over_peak)],
    "derived", n=len(ret), filt=FILT_I + "; retired families, ascending final/peak", source=SRC_I)
lo = ret[ret.final < 10]
put("retired_exceptions", {f: {"label": FAMILY_LABEL[f][0], "final": int(fi), "peak": int(pk),
                               "final_over_peak": round(float(fp), 6)}
                           for f, fi, pk, fp in zip(lo.family, lo.final, lo.peak, lo.final_over_peak)},
    "count", n=len(ret), filt=FILT_I + "; final-round submitters < 10", source=SRC_I)

# coverage per round
pairs = cdc.drop_duplicates(["release", "org", "family"])
per = pairs.groupby(["release", "org"]).size()
cov = {}
for r in rounds:
    pr = per.loc[r]
    offered = int((sub[r] > 0).sum())
    cov[r] = dict(families_offered=offered, submitters=int(len(pr)),
                  mean_coverage_frac=round(float((pr / offered).mean()), 6),
                  median_families_per_submitter=float(pr.median()),
                  single_family_submitters=int((pr == 1).sum()),
                  max_submitters_one_family=int(sub[r].max()),
                  max_family=str(sub[r].idxmax()))
put("coverage_by_round", cov, "derived", filt=FILT_I, source=SRC_I,
    note="mean_coverage_frac = mean over submitters of (families with >=1 row / families offered)")
pre = [r for r in rounds if rounds.index(r) <= rounds.index("v5.0")]
post = [r for r in rounds if rounds.index(r) > rounds.index("v5.0")]

# Coverage cohort split: separate the change in mean coverage between consecutive rounds into
# (1) leavers: previous-round submitters absent this round, (2) within: the same returning submitters'
# coverage this round against last round, (3) entrants: submitters new this round relative to the previous
# round. Exact identity: mean_r - mean_p = leavers + within + entrants.
split = {}
for r in rounds[1:]:
    p = rounds[rounds.index(r) - 1]
    fr = per.loc[r] / int((sub[r] > 0).sum())
    fp = per.loc[p] / int((sub[p] > 0).sum())
    ret_orgs = sorted(set(fr.index) & set(fp.index))
    ent_orgs = sorted(set(fr.index) - set(fp.index))
    m_r, m_p = float(fr.mean()), float(fp.mean())
    m_ret_r, m_ret_p = float(fr.loc[ret_orgs].mean()), float(fp.loc[ret_orgs].mean())
    m_ent_r = float(fr.loc[ent_orgs].mean()) if ent_orgs else None
    earlier = set()
    for q in rounds[: rounds.index(p)]:
        earlier |= set(per.loc[q].index)
    ent_seen = sorted(set(ent_orgs) & earlier)
    split[r] = dict(prev_round=p, submitters=int(len(fr)), returning_n=len(ret_orgs), entrants_n=len(ent_orgs),
                    entrants=ent_orgs, entrants_seen_before_prev=ent_seen,
                    entrants_seen_before_prev_n=len(ent_seen),
                    leavers_n=int(len(set(fp.index) - set(fr.index))),
                    mean_cov=round(m_r, 6), mean_cov_prev=round(m_p, 6),
                    returning_mean_cov=round(m_ret_r, 6), returning_mean_cov_prev=round(m_ret_p, 6),
                    entrants_mean_cov=None if m_ent_r is None else round(m_ent_r, 6),
                    returning_median_families=float(per.loc[r].loc[ret_orgs].median()),
                    returning_median_families_prev=float(per.loc[p].loc[ret_orgs].median()),
                    entrants_median_families=float(per.loc[r].loc[ent_orgs].median()) if ent_orgs else None,
                    delta_total=round(m_r - m_p, 6), delta_leavers=round(m_ret_p - m_p, 6),
                    delta_within=round(m_ret_r - m_ret_p, 6), delta_entrants=round(m_r - m_ret_r, 6),
                    entrants_share_of_delta=round((m_r - m_ret_r) / (m_r - m_p), 6) if m_r != m_p else None,
                    within_share_of_delta=round((m_ret_r - m_ret_p) / (m_r - m_p), 6) if m_r != m_p else None)
    assert abs((m_ret_p - m_p) + (m_ret_r - m_ret_p) + (m_r - m_ret_r) - (m_r - m_p)) < 1e-12
put("coverage_cohort_split", split, "derived", filt=FILT_I,
    source=SRC_I, note="returning = submitter (normalized org) present in this round and the previous round; "
                       "entrants = normalized organizations absent from the previous round, not first-time "
                       "submitters; entrants_seen_before_prev = entrants with rows in any round before the "
                       "previous one; joint submissions count as their own organizations (no merge map); "
                       "delta_total = delta_leavers + delta_within + delta_entrants exactly")
put("coverage_mean_frac_min_through_v5_0", round(min(cov[r]["mean_coverage_frac"] for r in pre), 3), "derived",
    n=len(pre), filt=FILT_I + "; rounds v0.7..v5.0", source=SRC_I)
put("coverage_mean_frac_max_through_v5_0", round(max(cov[r]["mean_coverage_frac"] for r in pre), 3), "derived",
    n=len(pre), filt=FILT_I + "; rounds v0.7..v5.0", source=SRC_I)
put("coverage_mean_frac_after_v5_0", {r: round(cov[r]["mean_coverage_frac"], 3) for r in post}, "derived",
    filt=FILT_I + "; rounds v5.1..v6.1", source=SRC_I)
put("median_families_per_submitter_by_round", {r: cov[r]["median_families_per_submitter"] for r in rounds},
    "derived", filt=FILT_I, source=SRC_I)
put("single_family_submitters_after_v5_0", {r: cov[r]["single_family_submitters"] for r in post}, "count",
    filt=FILT_I, source=SRC_I)
put("submitters_by_round", {r: cov[r]["submitters"] for r in rounds}, "count", filt=FILT_I, source=SRC_I)
put("families_offered_by_round", {r: cov[r]["families_offered"] for r in rounds}, "count", filt=FILT_I,
    source=SRC_I)
# for artifact/numbers. Sec. III-A prints "from v5.1 on, the median submitter ran 3 of the 10 or more
# families offered"; this key stores the min and max over rounds v5.1..v6.1 so each printed bound is one stored value.
put("after_v5_0_ranges", {
    "median_families_per_submitter": {"min": min(cov[r]["median_families_per_submitter"] for r in post),
                                      "max": max(cov[r]["median_families_per_submitter"] for r in post)},
    "families_offered": {"min": min(cov[r]["families_offered"] for r in post),
                         "max": max(cov[r]["families_offered"] for r in post)},
}, "derived", n=len(post), filt=FILT_I + "; rounds v5.1..v6.1", source=SRC_I)
put("max_submitters_one_family_by_round", {r: [cov[r]["max_submitters_one_family"], cov[r]["max_family"]]
                                           for r in rounds}, "count", filt=FILT_I, source=SRC_I,
    note="max_family is pandas idxmax, the first family in matrix order on a tie; "
         "ties are listed in max_submitters_families_by_round")

# ---- when LLMs entered datacenter Inference and when one led it.
# LLM_FAMILIES is a constructed classification (the raw files carry no model-type field): the
# decoder-only text-generation language models among the 23 families. BERT (an encoder) and the
# vision-language model are left out; sens_llm_incl_vlm shows the two results do not change if the
# vision-language model is counted.
LLM_FAMILIES = ["gptj", "llama2-70b", "mixtral-8x7b", "llama3.1-405b", "deepseek-r1", "llama3.1-8b",
                "gpt-oss-120b"]
assert set(LLM_FAMILIES) <= set(L.family), set(LLM_FAMILIES) - set(L.family)
put("llm_families", LLM_FAMILIES, "constructed",
    note="decoder-only text-generation LLM families (author classification; no type field in data/raw); "
         "excludes bert (encoder) and qwen3-vl-235b (vision-language)")
ties = {r: sorted(f for f in sub.index if sub.loc[f, r] == sub[r].max()) for r in rounds}
put("max_submitters_families_by_round", {r: [int(sub[r].max()), ties[r]] for r in rounds}, "count",
    filt=FILT_I, source=SRC_I, note="every family at the round's maximum (tie-aware)")
# ChatGPT public release: an external date, cited (OpenAI announcement page), not read from data/raw.
CHATGPT_RELEASE = "2022-11-30"
put("chatgpt_release_date", CHATGPT_RELEASE, "cited",
    source="OpenAI, 'Introducing ChatGPT', openai.com/index/chatgpt, 2022-11-30 (bib entry, not data/raw)")
rdate = {r: pd.Timestamp(dates[r]) for r in rounds}
t_gpt = pd.Timestamp(CHATGPT_RELEASE)


def _months(a, b):
    return round(float((b - a).days) / DAYS_PER_MONTH, 2)


def _llm_milestones(llm_set):
    entry_r = min((lc[f]["entry"] for f in llm_set), key=rounds.index)
    first_fams = sorted(f for f in llm_set if lc[f]["entry"] == entry_r)
    # first round whose maximum is held by LLM families only (no tie with a non-LLM family)
    lead_r = next(r for r in rounds if all(f in llm_set for f in ties[r]))
    lead_since = all(all(f in llm_set for f in ties[r]) for r in rounds[rounds.index(lead_r):])
    return entry_r, first_fams, lead_r, lead_since


entry_r, first_fams, lead_r, lead_since = _llm_milestones(LLM_FAMILIES)
rounds_between = [r for r in rounds if t_gpt < rdate[r] < rdate[entry_r]]
put("llm_first_entry", {"round": entry_r, "date": str(rdate[entry_r].date()), "families": first_fams,
                        "submitters_in_entry_round": {f: int(sub.loc[f, entry_r]) for f in first_fams},
                        "months_after_chatgpt": _months(t_gpt, rdate[entry_r]),
                        "rounds_after_chatgpt_before_entry": rounds_between,
                        "round_number_after_chatgpt": len(rounds_between) + 1},
    "derived", filt=FILT_I, source=SRC_I,
    note="round dates from release_date; months = days / 30.4375 from chatgpt_release_date (cited)")
lead_fams = ties[lead_r]
put("llm_first_most_submitted", {"round": lead_r, "date": str(rdate[lead_r].date()), "families": lead_fams,
                                 "submitters": int(sub[lead_r].max()),
                                 "runner_up": sorted(((int(sub.loc[f, lead_r]), f) for f in sub.index
                                                      if f not in lead_fams), reverse=True)[0],
                                 "months_after_chatgpt": _months(t_gpt, rdate[lead_r]),
                                 "months_after_llm_first_entry": _months(rdate[entry_r], rdate[lead_r]),
                                 "llm_led_every_round_since": bool(lead_since),
                                 "leaders_since": {r: ties[r] for r in rounds[rounds.index(lead_r):]}},
    "derived", filt=FILT_I, source=SRC_I,
    note="first round in which LLM families alone hold the most distinct Closed datacenter submitters")
e2, f2, l2, s2 = _llm_milestones(LLM_FAMILIES + ["qwen3-vl-235b"])
put("sens_llm_incl_vlm", {"first_entry_round": e2, "first_most_submitted_round": l2, "led_every_round_since": s2,
                          "unchanged": bool(e2 == entry_r and l2 == lead_r and s2 == lead_since)},
    "derived", filt=FILT_I, source=SRC_I, note="same milestones with the vision-language family counted as an LLM")

# public model names for the lifeline figure. Every word of a name (split
# on spaces and hyphens, lowercased, non-alphanumerics dropped) must occur in the family's raw
# canonical_model or model_raw strings; checked below.
FAMILY_NAME = {
    "resnet50": "ResNet-50", "ssd-resnet34": "SSD-Large", "bert": "BERT", "3d-unet": "3D-UNet",
    "dlrm-v1": "DLRM", "rnnt": "RNN-T", "retinanet": "RetinaNet", "dlrm-v2": "DLRM v2", "gptj": "GPT-J",
    "llama2-70b": "Llama 2 70B", "sdxl": "Stable Diffusion XL", "mixtral-8x7b": "Mixtral 8x7B",
    "llama3.1-405b": "Llama 3.1 405B", "rgat": "R-GAT", "deepseek-r1": "DeepSeek-R1",
    "llama3.1-8b": "Llama 3.1 8B", "whisper": "Whisper", "dlrm-v3": "DLRM v3", "gpt-oss-120b": "GPT-OSS-120B",
    "qwen3-vl-235b": "Qwen3-VL-235B", "wan2.2-t2v": "Wan 2.2", "e2e-rag-qna": "E2E RAG QnA",
    "e2e-rag-db": "E2E RAG vector DB",
}
assert set(FAMILY_NAME) == set(FAMILY_LABEL)
name_check = {}
for fam_name, nm in FAMILY_NAME.items():
    blob = " ".join(re.sub(r"[^a-z0-9]", "", s) for s in raw_by_fam[fam_name])
    toks = [re.sub(r"[^a-z0-9]", "", t.lower()) for t in re.split(r"[ \-]", nm)]
    missing = [t for t in toks if t and t not in blob]
    assert not missing, (fam_name, nm, missing)
    name_check[fam_name] = {"name": nm, "raw_strings": raw_by_fam[fam_name]}
put("family_public_names", {f: FAMILY_NAME[f] for f in L.family}, "constructed",
    note="public model names; every word checked against the family's raw strings (family_public_names_check)")
put("family_public_names_check", name_check, "constructed", source=SRC_I)

# 24-month survival
S, tab, p = survival(L, sub, dates, rounds, SURVIVAL_MONTHS, ERA_SPLIT_YEAR)
put("inf_surv24_table", {"entry<=2022": {"alive": tab[0][0], "gone": tab[0][1]},
                         "entry>=2023": {"alive": tab[1][0], "gone": tab[1][1]}}, "derived",
    n=len(S), filt=FILT_I + "; families with entry date >= 24 months before v6.1",
    source=SRC_I, note="alive = present in the first round dated >= entry + 24 mean months (730.5 days)")
put("inf_surv24_families", {r.family: {"entry": r.entry, "check_round": r.check_round, "alive": bool(r.alive)}
                            for _, r in S.iterrows()}, "derived", source=SRC_I)
put("inf_surv24_fisher_p", round(p, 3), "derived", n=len(S),
    note=f"Fisher exact, two-sided, 2x2 alive/gone by era; full precision {p:.6f}")
sens_conv = {}
for conv in ["calendar", "days730"]:
    _, t2, p2 = survival(L, sub, dates, rounds, SURVIVAL_MONTHS, ERA_SPLIT_YEAR, threshold=conv)
    sens_conv[conv] = {"table": t2, "p": round(p2, 3)}
put("sens_surv24_month_convention", sens_conv, "derived",
    note="same test with calendar-month and 730-day thresholds")
# the half-life headline's exit convention (measured until the round after the last result)
S_if = survival_in_force(L, sub, dates, rounds, SURVIVAL_MONTHS)
assert list(S_if.family) == list(S.family)
put("inf_surv24_families_in_force",
    {r.family: {"entry": r.entry, "last_round": r.last_round,
                "exit_round": (r.exit_round if isinstance(r.exit_round, str) else None), "due": r.due,
                "alive": bool(r.alive)} for _, r in S_if.iterrows()}, "derived", source=SRC_I,
    filt=FILT_I + "; families with entry date >= 24 months before v6.1",
    note="alive = the round after the family's last result (its exit, halflife in_force convention) is dated on or "
         "after entry + 24 mean months (730.5 days), or the family is in the final round; inf_surv24_families (present "
         "in the first round dated on or after the due date) dates the exit at the last round instead")
put("sens_surv24_in_force_month_convention",
    {conv: {f: bool(a_) for f, a_ in zip(S_c.family, S_c.alive)}
     for conv in ["calendar", "days730"] for S_c in [survival_in_force(L, sub, dates, rounds, SURVIVAL_MONTHS, conv)]},
    "derived", note="inf_surv24_families_in_force alive flags with calendar-month and 730-day due dates")

# Sensitivity: exclude inferred rows
cdc_ni = cdc[cdc.inferred != True]
L2, sub2, dates2, rounds2 = lifecycle(cdc_ni, "release", "release_date", "family", "org")
ret2 = L2[L2.retired]
pairs2 = cdc_ni.drop_duplicates(["release", "org", "family"])
per2 = pairs2.groupby(["release", "org"]).size()
cov2_full = {r: float((per2.loc[r] / int((sub2[r] > 0).sum())).mean()) for r in rounds2}
cov2 = {r: round(v, 3) for r, v in cov2_full.items()}
cov_full = {r: float((per.loc[r] / int((sub[r] > 0).sum())).mean()) for r in rounds}
cov_delta = {r: abs(cov_full[r] - cov2_full[r]) for r in post}
max_delta_round = max(cov_delta, key=cov_delta.get)
S2, tab2, p2 = survival(L2, sub2, dates2, rounds2, SURVIVAL_MONTHS, ERA_SPLIT_YEAR)
changed = {f: {r: [int(sub.loc[f, r]), int(sub2.loc[f, r])] for r in rounds if sub.loc[f, r] != sub2.loc[f, r]}
           for f in L.family}
put("sens_excl_inferred", {
    "rows": len(cdc_ni),
    "retired_n": len(ret2),
    "retired_median_final_over_peak": round(float(np.median(ret2.final_over_peak.values)), 3),
    "retired_final_ge10_n": int((ret2.final >= 10).sum()),
    "mean_coverage_frac_after_v5_0": {r: cov2[r] for r in post},
    "abs_cov_change_after_v5_0_full": {r: cov_delta[r] for r in post},
    "max_abs_cov_change_after_v5_0": round(cov_delta[max_delta_round], 3),
    "max_abs_cov_change_after_v5_0_full": cov_delta[max_delta_round],
    "max_abs_cov_change_after_v5_0_round": max_delta_round,
    "median_families_per_submitter_after_v5_0": {r: float(per2.loc[r].median()) for r in post},
    "surv24_table": tab2, "surv24_p": round(p2, 3),
    "cells_changed_[with,without]": {f: v for f, v in changed.items() if v},
}, "derived", filt=FILT_I + " and inferred!=True", source=SRC_I)

# Sensitivity: do not alias the v6.0 -> v6.1 relabels
cdc_na = cdc.copy()
cdc_na.loc[cdc_na.canonical_model.isin(["vlm", "text-to-video"]), "family"] = \
    cdc_na.canonical_model + "-v6.1label"
L3, _, _, _ = lifecycle(cdc_na, "release", "release_date", "family", "org")
r3 = L3[L3.retired]
put("sens_no_alias", {"retired_n": len(r3),
                      "retired_median_final_over_peak": round(float(np.median(r3.final_over_peak.values)), 3),
                      "retired_final_ge10_n": int((r3.final >= 10).sum())}, "derived",
    note="if the v6.1 'vlm' and 'text-to-video' labels were treated as new families")

# ============================================================== Training closed
SRC_T = INPUTS["training"]
t = pd.read_csv(paths["training"], low_memory=False)
t["release_date"] = pd.to_datetime(t["release_date"])
tab_rows = t[t.source == "mlcommons_tableau_master_2026_11"].copy()
hp = t[t.source != "mlcommons_tableau_master_2026_11"].copy()


def hmap(b):
    b = str(b).lower()
    for pat, v in [("ssd", "ssd_resnet34"), ("mask", "maskrcnn"), ("mini", "minigo"), ("resnet", "resnet50")]:
        if pat in b:
            return v
    return b


tab_rows["cb"] = tab_rows.canonical_benchmark
hp["cb"] = hp.canonical_benchmark.map(hmap)
key = lambda df: list(zip(df["round"], df.public_id.astype(str), df.cb, df.minutes.astype(float).round(3)))
tkeys = set(key(tab_rows))
hp_extra = hp[[k not in tkeys for k in key(hp)]]
T = pd.concat([tab_rows, hp_extra], ignore_index=True)
T["family"] = T.cb.map(lambda b: TRN_FAMILY.get(b, b))
T["org"] = T.submitter.map(norm_org)
FILT_T = ("division=='closed'; rows = tableau master export plus historical-export rows not matched "
          "on (round, public_id, benchmark, minutes)")
put("trn_rows_dedup", len(T), "count", filt="all divisions; dedup as in filter", source=SRC_T)
put("trn_hist_rows_unmatched", len(hp_extra), "count", n=len(hp), source=SRC_T)
tc = T[T.division == "closed"]
put("trn_closed_rows", len(tc), "count", filt=FILT_T, source=SRC_T)
LT, subT, datesT, roundsT = lifecycle(tc, "round", "release_date", "family", "org")
retT = LT[LT.retired]
put("trn_families", len(LT), "count", filt=FILT_T, source=SRC_T)
put("trn_retired_n", len(retT), "count", n=len(LT), filt=FILT_T + "; families absent from v6.1", source=SRC_T)
put("trn_retired_ge_half_peak_n", int((retT.final_over_peak >= 0.5).sum()), "count", n=len(retT), source=SRC_T)
put("trn_retired_min_final_over_peak", round(float(retT.final_over_peak.min()), 3), "derived", n=len(retT),
    source=SRC_T)
mt = float(np.median(retT.final_over_peak.values))
put("trn_retired_median_final_over_peak", round(mt, 3), "derived", n=len(retT), filt=FILT_T, source=SRC_T,
    note=f"median of unrounded ratios; full precision {mt:.6f}")
put("trn_lifecycle", {r.family: dict(entry=r.entry, exit=r.exit, retired=bool(r.retired), peak=int(r.peak),
                                     final=int(r.final), final_over_peak=round(float(r.final_over_peak), 6))
                      for _, r in LT.iterrows()}, "derived", filt=FILT_T, source=SRC_T)
ST, tabT, pT = survival(LT, subT, datesT, roundsT, SURVIVAL_MONTHS, ERA_SPLIT_YEAR)
put("trn_surv24_table", {"entry<=2022": {"alive": tabT[0][0], "gone": tabT[0][1]},
                         "entry>=2023": {"alive": tabT[1][0], "gone": tabT[1][1]}}, "derived",
    n=len(ST), filt=FILT_T + "; families with entry >= 24 months before v6.1", source=SRC_T)
put("trn_surv24_fisher_p", round(pT, 3), "derived", n=len(ST), note=f"full precision {pT:.6f}")
tcx = tc[tc.org != "reference"]
LTx, _, _, _ = lifecycle(tcx, "round", "release_date", "family", "org")
rx = LTx[LTx.retired]
put("sens_trn_excl_reference", {"retired_n": len(rx),
                                "retired_ge_half_peak_n": int((rx.final_over_peak >= 0.5).sum()),
                                "retired_median_final_over_peak": round(float(np.median(rx.final_over_peak.values)), 3)},
    "derived", filt=FILT_T + " and submitter != Reference", source=SRC_T)

out = {"manifest": manifest, "results": R}
with open(OUT, "w") as f:
    json.dump(out, f, indent=1, default=str)
print("results.json sha256 =", sha256(OUT))

# console summary
for k in ["inf_cdc_rows", "inf_families", "retired_n", "retired_median_final_over_peak", "retired_final_ge10_n",
          "retired_final_ge10_min", "retired_final_ge10_max", "retired_at_peak", "retired_exceptions",
          "coverage_mean_frac_min_through_v5_0", "coverage_mean_frac_max_through_v5_0",
          "coverage_mean_frac_after_v5_0", "median_families_per_submitter_by_round",
          "single_family_submitters_after_v5_0", "inf_surv24_table", "inf_surv24_fisher_p",
          "sens_surv24_month_convention", "sens_excl_inferred", "sens_no_alias", "trn_closed_rows",
          "trn_retired_n", "trn_retired_ge_half_peak_n", "trn_retired_median_final_over_peak",
          "trn_surv24_table", "trn_surv24_fisher_p", "sens_trn_excl_reference"]:
    print(k, "=", json.dumps(R[k]["value"], default=str))

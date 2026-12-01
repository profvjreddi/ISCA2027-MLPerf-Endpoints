#!/usr/bin/env python3
"""Model half-life unit: the time after which half of the workloads a benchmark measures at a
given moment are no longer measured. Computed for MLPerf Inference (datacenter, edge, combined),
MLPerf Training, and SPEC CPU.

Reads only files under data/raw (read-only). Writes results.json (aggregates, counts only, no
vendor/model names) and internal_workloads.json (per-workload spells with names; internal).
Every value is computed here from a raw file. Hand-written content is limited to name-normalization
maps (string aliases observed in the raw files), copied from analysis/lesson1 and extended to edge.
Run: /usr/local/bin/python3 analysis.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

RAW = (_PAPER_ROOT + "/data/raw/")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results.json")
OUT_INTERNAL = os.path.join(HERE, "internal_workloads.json")
INPUTS = {
    "inference": "inference/mlperf_inference_all_14_rounds_public.csv.gz",
    "inference_readme": "inference/inference_README.md",
    "training": "training/mlperf_training_all_versions.csv",
    "spec_cpu": "spec_cpu/spec_cpu_suites_1989_2026.json",
}
DAYS_PER_MONTH = 365.25 / 12  # 30.4375, mean Gregorian month (same as lesson1)
# bootstrap replicates, was 2,000. The half-life takes discrete values (breakpoints), so a
# percentile can sit on the boundary between two of them; ci_mc_check reports, for each interval end, how far the
# bootstrap CDF on either side lies from 2.5% (97.5%) in Monte Carlo standard errors. N_BOOT puts the printed MLPerf
# Inference interval at least 3 standard errors from both boundaries; the two monthly classic suites (TPC, SPEC family)
# cost about 40 times more per replicate and use N_BOOT_MONTHLY.
N_BOOT = 1_000_000
N_BOOT_MONTHLY = 200_000
DRAW_CHUNK = 20_000  # replicates drawn per call to the generator (fixed, so the draws do not depend on batching)
SEED = 20261123
BAND_REPS = 20000  # replicates whose S curves give the figure band (snapshot_avg_ci95_lo/hi); intervals use all
BOOT_SELFCHECK = 200  # replicates recomputed by the per-replicate functions as a check on the batched path
# "S <= 0.5" is tested as S <= 0.5 + 1e-9. S is a mean of fractions (or a KM product), and an exact tie
# at one half can land on either side of 0.5 depending on summation order; the tolerance makes a tie count as a
# crossing, as the estimator defines it, in every code path.
HALF = 0.5 + 1e-9
GRID_STEP = 1.0  # months, for the figure series


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def norm_org(s):
    """Lowercase, drop non-alphanumerics, strip one corporate suffix (same rule as lesson1/corpus)."""
    if pd.isna(s):
        return None
    s = re.sub(r"[^a-z0-9]", "", str(s).lower())
    for suf in ["incorporated", "inc", "corporation", "corp", "ltd", "limited", "llc", "coltd", "co"]:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)]
            break
    return s


# lesson1 INF_FAMILY (datacenter) plus edge-only aliases observed in closed edge rows.
INF_FAMILY = [
    (r"^(resnet-50-v1\.5|resnet50|resnet|closed-model:-resnet-50-v1\.5)$", "resnet50"),
    (r"^(ssd-w/-resnet-34|ssd-large)$", "ssd-resnet34"),
    (r"^(ssd-w/-mobilenet-v1|ssd-small)$", "ssd-mobilenet"),          # edge only
    (r"^mobilenet-v1$", "mobilenet-v1"),                               # edge (v0.5) only
    (r"^nmt$", "gnmt"),                                                # edge (v0.5) only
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
    (r"^llama3\.1-8b", "llama3.1-8b"),                                 # includes llama3.1-8b-edge
    (r"^rgat$", "rgat"),
    (r"^deepseek-r1$", "deepseek-r1"),
    (r"^whisper$", "whisper"),
    (r"^gpt-oss-120b$", "gpt-oss-120b"),
    (r"^(vlm|qwen3-vl-235b-a22b)$", "qwen3-vl-235b"),
    (r"^(text-to-video|wan-2\.2-t2v-a14b)$", "wan2.2-t2v"),
    (r"^end-to-end-question-answering$", "e2e-rag-qna"),
    (r"^end-to-end-vector-database$", "e2e-rag-db"),
    (r"^pointpainting$", "pointpainting"),                             # edge only
    (r"^yolo-(95|99)$", "yolo"),                                       # edge only
    (r"^agentic-edge$", "agentic-edge"),                               # edge only
]

# README model-table names -> family ids (string aliases; used only for the offered-list sensitivity)
README_FAMILY = [
    (r"^resnet50-v1\.5$", ["resnet50"]), (r"^mobilenet-v1$", ["mobilenet-v1"]),
    (r"^ssd-mobilenet", ["ssd-mobilenet"]), (r"^ssd-resnet34", ["ssd-resnet34"]), (r"^gnmt$", ["gnmt"]),
    (r"^bert$", ["bert"]), (r"^dlrm$", ["dlrm-v1"]), (r"^dlrm-v2$", ["dlrm-v2"]), (r"^dlrm-v3$", ["dlrm-v3"]),
    (r"^3d-unet$", ["3d-unet"]), (r"^rnnt$", ["rnnt"]), (r"^retinanet", ["retinanet"]), (r"^gpt-j$", ["gptj"]),
    (r"^stable-diffusion-xl$", ["sdxl"]), (r"^llama2-70b$", ["llama2-70b"]), (r"^mixtral-8x7b$", ["mixtral-8x7b"]),
    (r"^llama3\.1-405b$", ["llama3.1-405b"]), (r"^rgat$", ["rgat"]), (r"^pointpainting$", ["pointpainting"]),
    (r"^llama3\.1-8b$", ["llama3.1-8b"]), (r"^deepseek-r1$", ["deepseek-r1"]), (r"^whisper$", ["whisper"]),
    (r"^gpt.oss$", ["gpt-oss-120b"]), (r"^vlm", ["qwen3-vl-235b"]), (r"^wan2\.2", ["wan2.2-t2v"]),
    (r"^yolo", ["yolo"]), (r"^qwen3\.6-27b$", ["agentic-edge"]), (r"^e2e-rag", ["e2e-rag-qna", "e2e-rag-db"]),
]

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


def r6(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 6)


# ============================================================== core estimators
def build(presence, dates):
    """presence: dict workload -> set of snapshot indices; dates: list of month offsets (sorted).
    Returns the in-force residual matrix and spells.
    Convention (primary, 'in force'): a snapshot's workload set is in force from its date until the
    next snapshot, so a workload whose spell ends at snapshot b leaves at date[b+1].
    Alternative ('last measured'): it leaves at date[b]."""
    K = len(dates) - 1
    names = sorted(presence)
    spells = []
    for w in names:
        idx = sorted(presence[w])
        start = idx[0]
        for a, b in zip(idx, idx[1:] + [None]):
            if b is None or b != a + 1:
                spells.append((w, start, a))
                if b is not None:
                    start = b
    return names, spells, K


def residual_matrices(names, spells, dates, K, conv="in_force", bridge_gaps=False, censor_final_exit=False):
    """Rmat[w, k] = residual time from snapshot k until the workload leaves (months), +inf if it is still
    in the final snapshot (right-censored), nan if the workload is not in snapshot k.
    Also returns per-spell entry lifetimes (L, event)."""
    widx = {w: i for i, w in enumerate(names)}
    Rm = np.full((len(names), K + 1), np.nan)
    life = []  # (w index, lifetime, event)
    sp = spells
    if bridge_gaps:
        first = {}
        last = {}
        for w, a, b in spells:
            first[w] = min(first.get(w, a), a)
            last[w] = max(last.get(w, b), b)
        sp = [(w, first[w], last[w]) for w in first]
    for w, a, b in sp:
        i = widx[w]
        if b == K:
            exit_t, event = np.inf, False
        elif censor_final_exit and b == K - 1:
            exit_t, event = np.inf, False
        else:
            exit_t = dates[b + 1] if conv == "in_force" else dates[b]
            event = True
        for k in range(a, b + 1):
            Rm[i, k] = exit_t - dates[k]
        life.append((i, (exit_t - dates[a]) if event else (dates[K] - dates[a]), event))
    H = np.array([dates[K] - dates[k] for k in range(K + 1)])
    return Rm, H, life


def snapshot_curve(Rm, H, points, weighting="snapshot"):
    """S(t) = mean over snapshots k with H_k > t of the fraction of workloads in k with residual > t.
    Only fully followed snapshots contribute at t (no censoring within a contributing snapshot)."""
    # Vectorized; same integer counts as the former per-column
    # loop fr[k] = (n_k - searchsorted(sorted column k, points, side="right")) / n_k. Values and points are mapped
    # to integer ranks in one sorted pool, so a single searchsorted over (column, rank) keys counts, for every
    # column k and point t, the workloads with residual <= t; inf (censored) ranks above every finite point.
    K1 = Rm.shape[1]
    pts = np.asarray(points, float)
    P = len(pts)
    S = np.full(P, np.nan)
    nsnap = np.zeros(P, dtype=int)
    nobs = np.zeros(P, dtype=int)
    valid_t = ~np.isnan(Rm.T)
    n_k = valid_t.sum(axis=1)
    vals = Rm.T[valid_t]  # column by column
    pool = np.unique(np.concatenate([vals, pts]))
    M = len(pool) + 1
    key = np.repeat(np.arange(K1), n_k) * M + np.searchsorted(pool, vals)
    key.sort()
    q = np.arange(K1)[:, None] * M + np.searchsorted(pool, pts)[None, :]
    le = np.searchsorted(key, q.ravel(), side="right").reshape(K1, P) - (np.cumsum(n_k) - n_k)[:, None]
    fr = np.full((K1, P), np.nan)
    nz = n_k > 0
    fr[nz] = (n_k[nz, None] - le[nz]) / n_k[nz, None]
    wt = n_k.astype(float)
    # ok[k, j] = snapshot k contributes at points[j].
    ok = (H[:, None] > np.asarray(points, float)[None, :]) & ~np.isnan(fr)
    cnt = ok.sum(axis=0)
    has = cnt > 0
    fr0 = np.where(ok, fr, 0.0)
    if weighting == "snapshot":
        S[has] = fr0.sum(axis=0)[has] / cnt[has]
    else:
        w = np.where(ok, wt[:, None], 0.0)
        S[has] = (fr0 * w).sum(axis=0)[has] / w.sum(axis=0)[has]
    nsnap[:] = cnt
    nobs[:] = (np.where(ok, wt[:, None], 0.0).sum(axis=0)).astype(int)
    return S, nsnap, nobs


def half_from_curve(points, S):
    """Smallest point with S <= 0.5 (S right-continuous, evaluated at all breakpoints). None if never."""
    ok = np.where(~np.isnan(S) & (S <= HALF))[0]
    return float(points[ok[0]]) if len(ok) else None


def half_last_crossing(points, S):
    """First point after which S stays <= 0.5 for every later evaluated point (S is not monotone because
    the set of contributing snapshots changes with t). None if S ends above 0.5."""
    v = ~np.isnan(S)
    p, s_ = points[v], S[v]
    if not len(s_) or s_[-1] > HALF:
        return None
    above = np.where(s_ > HALF)[0]
    return float(p[above[-1] + 1]) if len(above) else float(p[0])


def breakpoints(Rm, H):
    v = Rm[~np.isnan(Rm)]
    v = v[np.isfinite(v)]
    return np.unique(np.concatenate([[0.0], v, H]))


HALF_CHUNK = 64  # breakpoints evaluated per step in snapshot_half


def snapshot_half(Rm, H, weighting="snapshot"):
    """First breakpoint with S <= 0.5. Evaluates S over the ascending breakpoints in chunks and stops at the
    chunk holding the first crossing; S at each point is computed exactly as over the full set."""
    pts = breakpoints(Rm, H)
    nmax = float(H.max())
    for c0 in range(0, len(pts), HALF_CHUNK):
        sub = pts[c0:c0 + HALF_CHUNK]
        S, nsnap, _ = snapshot_curve(Rm, H, sub, weighting)
        h = half_from_curve(sub, S)
        if h is not None:
            return h, nmax, int(nsnap[sub == h][0])
    return None, nmax, None


def km(times, events):
    """Kaplan-Meier. Returns event times, survival after each, at-risk counts; and the median
    (smallest t with S(t) <= 0.5, None if not reached)."""
    times = np.asarray(times, float)
    events = np.asarray(events, bool)
    ut = np.unique(times[events])
    S, s, out_n, out_d = [], 1.0, [], []
    for t in ut:
        n = int((times >= t).sum())
        d = int(((times == t) & events).sum())
        s *= 1 - d / n
        S.append(s)
        out_n.append(n)
        out_d.append(d)
    S = np.array(S)
    med = None
    hit = np.where(S <= HALF)[0]
    if len(hit):
        med = float(ut[hit[0]])
    return ut, S, np.array(out_n), np.array(out_d), med


def pooled_residual(Rm, H):
    ii, kk = np.where(~np.isnan(Rm))
    r = Rm[ii, kk]
    ev = np.isfinite(r)
    t = np.where(ev, r, H[kk])
    return t, ev, ii


def km_at(ut, S, grid):
    idx = np.searchsorted(ut, grid, side="right") - 1
    return np.where(idx >= 0, S[np.clip(idx, 0, None)] if len(S) else 1.0, 1.0)


def ci_mc_check(bs, ci, z=3.0):
    """For each end of a percentile interval from a discrete bootstrap distribution: the share of replicates below
    the end and at or below it, and whether 2.5% (97.5%) lies more than z Monte Carlo standard errors inside that
    bracket, i.e. whether another run with a different seed would return the same end."""
    a = np.asarray(bs, float)
    n = len(a)
    out = {}
    for side, q, v in (("lower", 0.025, ci[0]), ("upper", 0.975, ci[1])):
        if v is None or not np.isfinite(v):
            out[side] = {"cdf_below": None, "cdf_at_or_below": None, "stable": None, "note": "not reached"}
            continue
        lo_, hi_ = float(np.mean(a < v)), float(np.mean(a <= v))
        se = math.sqrt(q * (1 - q) / n)
        out[side] = {"cdf_below": r6(lo_), "cdf_at_or_below": r6(hi_), "mc_se": r6(se),
                     "margin_se": [r6((q - lo_) / se), r6((hi_ - q) / se)],
                     "stable": bool(q - lo_ > z * se and hi_ - q > z * se)}
    return out


def pct(a, q):
    """Percentile with 'not reached' replicates counted as +inf (half-life beyond follow-up), so an
    upper bound that falls among them is reported as not reached (None) rather than silently truncated."""
    a = np.asarray([np.inf if x is None else x for x in a], float)
    v = float(np.percentile(a, q, method="lower"))
    return v


# ---------------------------------------------------------------- batched bootstrap
# The bootstrap went from 2,000 to 20,000 replicates. A replicate over workloads is a vector of
# multiplicities m (how often each workload was drawn), and every count the estimators use is linear in m: for a
# fixed set of points t, the number of workloads in snapshot k with residual > t, the number present in k, and the
# Kaplan-Meier at-risk and event counts at each event time. So each replicate is evaluated as a matrix product
# over precomputed per-workload counts instead of rebuilding the resampled matrix. Evaluating S on the full
# breakpoint set gives the same first crossing as on the replicate's own breakpoints (S is constant between a
# replicate's breakpoints: the contributing snapshots change only at H_k and the fractions only at residual
# values present in the replicate), and the KM factors at event times absent from a replicate are exactly 1.
BOOT_CELLS = 4_000_000  # array cells per batch (memory bound only; does not change values)


def suite_rng(name):
    """One RNG stream per suite, seeded from SEED and a stable hash of the suite name (first 8 hex digits of its
    SHA-256), so one suite's interval does not depend on how many draws the suites before it used."""
    return np.random.default_rng([SEED, int(hashlib.sha256(name.encode("utf-8")).hexdigest()[:8], 16)])


def multiplicities(picks, n):
    B = picks.shape[0]
    return np.bincount((picks + n * np.arange(B)[:, None]).ravel(), minlength=B * n).reshape(B, n).astype(float)


def _first_crossing(pts, S):
    """Per row of S (B x P): first point with S <= 0.5 (nan counts as not crossed); inf if none."""
    hit = ~np.isnan(S) & (S <= HALF)
    j = hit.argmax(axis=1)
    return np.where(hit.any(axis=1), pts[j], np.inf)


def _batched_S(Mw, G, V, Hok):
    """S for each replicate row of Mw (B x W). G (W, K1, P) residual > t indicators, V (W, K1) present,
    Hok (K1, P) H_k > t. Returns (B, P)."""
    B = Mw.shape[0]
    W, K1, P = G.shape
    C = (Mw @ G.reshape(W, K1 * P)).reshape(B, K1, P)
    n = Mw @ V
    ok = Hok[None, :, :] & (n > 0)[:, :, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        fr0 = np.where(ok, C / n[:, :, None], 0.0)
    cnt = ok.sum(axis=1)
    S = np.full((B, P), np.nan)
    has = cnt > 0
    S[has] = fr0.sum(axis=1)[has] / cnt[has]
    return S


def _km_tables(times, events, owner, W):
    """Per-owner at-risk (t >= u) and event (t == u, event) counts at each distinct event time u."""
    times = np.asarray(times, float)
    events = np.asarray(events, bool)
    U = np.unique(times[events])
    A = np.zeros((W, len(U)))
    D = np.zeros((W, len(U)))
    np.add.at(A, owner, (times[:, None] >= U[None, :]).astype(float))
    np.add.at(D, owner, ((times[:, None] == U[None, :]) & events[:, None]).astype(float))
    return U, A, D


def _batched_km_median(Mw, U, A, D):
    if not len(U):
        return np.full(Mw.shape[0], np.inf)
    n = Mw @ A
    d = Mw @ D
    with np.errstate(invalid="ignore", divide="ignore"):
        f = np.where(d > 0, 1 - d / n, 1.0)
    S = np.cumprod(f, axis=1)
    hit = S <= HALF
    return np.where(hit.any(axis=1), U[hit.argmax(axis=1)], np.inf)


def boot_workloads(Rm, H, life, grid, picks, band_reps):
    """Workload (row) bootstrap: per replicate the snapshot half-life, the pooled-residual KM median and the KM
    median lifetime from entry (not reached = inf); S on the figure grid for the first band_reps replicates.
    S is evaluated on the union of the breakpoints and the grid (the first crossing over the union equals the
    first crossing over the breakpoints, because S is constant between breakpoints). Replicates past band_reps
    evaluate the union in ascending chunks of HALF_CHUNK points and stop once every replicate of the batch has
    crossed; the S values are the same either way."""
    W, K1 = Rm.shape
    U = np.union1d(breakpoints(Rm, H), grid)
    gi = np.searchsorted(U, grid)
    V = (~np.isnan(Rm)).astype(float)
    with np.errstate(invalid="ignore"):
        G = (Rm[:, :, None] > U[None, None, :]).astype(float)
    Hok = H[:, None] > U[None, :]
    chunks = [(j0, min(j0 + HALF_CHUNK, len(U))) for j0 in range(0, len(U), HALF_CHUNK)]
    Gc = [np.ascontiguousarray(G[:, :, j0:j1]) for j0, j1 in chunks]
    t, ev, ii = pooled_residual(Rm, H)
    Up, Ap, Dp = _km_tables(t, ev, ii, W)
    Ue, Ae, De = _km_tables([l for _, l, _ in life], [e for _, _, e in life], np.array([i for i, _, _ in life]), W)
    nb = picks.shape[0]
    nband = min(band_reps, nb)
    hs, pool, entry, curves = np.empty(nb), np.empty(nb), np.empty(nb), np.empty((nband, len(grid)))
    step = max(1, int(BOOT_CELLS // max(1, K1 * len(U))))
    b0 = 0
    while b0 < nb:
        b1 = min(nb, b0 + step, nband) if b0 < nband else min(nb, b0 + step)
        Mw = multiplicities(picks[b0:b1], W)
        if b0 < nband:
            S = _batched_S(Mw, G, V, Hok)
            hs[b0:b1] = _first_crossing(U, S)
            curves[b0:b1] = S[:, gi]
        else:
            h_ = np.full(b1 - b0, np.inf)
            todo = np.ones(b1 - b0, bool)
            for (j0, j1), Gj in zip(chunks, Gc):
                idx = np.where(todo)[0]
                hj = _first_crossing(U[j0:j1], _batched_S(Mw[idx], Gj, V, Hok[:, j0:j1]))
                h_[idx] = hj
                todo[idx[np.isfinite(hj)]] = False
                if not todo.any():
                    break
            hs[b0:b1] = h_
        pool[b0:b1] = _batched_km_median(Mw, Up, Ap, Dp)
        entry[b0:b1] = _batched_km_median(Mw, Ue, Ae, De)
        b0 = b1
    return hs, pool, entry, curves


def boot_snapshots(Rm, H, picks):
    """Snapshot (column) bootstrap of the snapshot half-life: column fractions are fixed, a replicate reweights
    columns by their multiplicities."""
    K1 = Rm.shape[1]
    pts = breakpoints(Rm, H)
    valid = ~np.isnan(Rm)
    n_k = valid.sum(axis=0).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        C = (Rm[:, :, None] > pts[None, None, :]).sum(axis=0)
        fr = C / n_k[:, None]
    ok = (H[:, None] > pts[None, :]) & (n_k > 0)[:, None]
    fr0, okf = np.where(ok, fr, 0.0), ok.astype(float)
    out = np.empty(picks.shape[0])
    step = max(1, int(BOOT_CELLS // max(1, len(pts))))
    for b0 in range(0, picks.shape[0], step):
        Mk = multiplicities(picks[b0:b0 + step], K1)
        cnt = Mk @ okf
        with np.errstate(invalid="ignore", divide="ignore"):
            S = np.where(cnt > 0, (Mk @ fr0) / cnt, np.nan)
        out[b0:b0 + Mk.shape[0]] = _first_crossing(pts, S)
    return out


def analyse(name, presence, dates, snap_labels, source, filt, sens=True, n_boot=None):
    """Run all estimators for one suite. presence: workload -> set(snapshot idx). The bootstrap draws from
    suite_rng(name), so each suite has its own stream."""
    n_boot = N_BOOT if n_boot is None else n_boot
    names, spells, K = build(presence, dates)
    Rm, H, life = residual_matrices(names, spells, dates, K)
    out = {}
    n_events = int(sum(1 for _, _, e in life if e))
    n_cens = int(sum(1 for _, _, e in life if not e))
    out["snapshots"] = K + 1
    out["snapshot_labels"] = snap_labels
    out["span_months"] = r6(dates[K] - dates[0])
    out["workloads"] = len(names)
    out["spells"] = len(spells)
    out["workloads_with_gap"] = int(len(spells) - len(names))
    out["retirement_events"] = n_events
    out["censored_spells"] = n_cens
    out["workloads_per_snapshot"] = [int((~np.isnan(Rm[:, k])).sum()) for k in range(K + 1)]
    gaps = np.diff(dates)
    out["median_snapshot_spacing_months"] = r6(np.median(gaps))

    # primary: snapshot-averaged estimator, in-force convention
    h, hmax, nsnap_at = snapshot_half(Rm, H)
    out["halflife_snapshot_months"] = r6(h)
    out["halflife_snapshot_reached"] = h is not None
    out["max_followup_months"] = r6(hmax)
    out["snapshots_contributing_at_halflife"] = nsnap_at
    # S(t) is not monotone (contributing snapshots change with t): last crossing beside first crossing
    pts_all = breakpoints(Rm, H)
    S_all = snapshot_curve(Rm, H, pts_all)[0]
    out["halflife_snapshot_last_crossing_months"] = r6(half_last_crossing(pts_all, S_all))
    out["S_curve_upward_steps"] = int(sum(1 for a_, b_ in zip(S_all[:-1], S_all[1:])
                                          if np.isfinite(a_) and np.isfinite(b_) and b_ > a_ + 1e-12))
    # snapshots fully followed past the half-life
    # cross-check 1: KM over pooled residuals (all snapshots, censoring-aware)
    t, ev, _ = pooled_residual(Rm, H)
    ut, Sk, nk, dk, med_pool = km(t, ev)
    out["halflife_km_pooled_residual_months"] = r6(med_pool)
    out["pooled_residual_observations"] = int(len(t))
    out["pooled_residual_censored"] = int((~ev).sum())
    # cross-check 2: KM over lifetimes from entry (a different quantity: median workload lifetime)
    lt = np.array([l for _, l, _ in life])
    le = np.array([e for _, _, e in life])
    ute, Se, ne, de, med_entry = km(lt, le)
    out["median_lifetime_km_entry_months"] = r6(med_entry)

    # alternative convention: last measured
    Rm_lo, H_lo, life_lo = residual_matrices(names, spells, dates, K, conv="last_measured")
    h_lo, _, _ = snapshot_half(Rm_lo, H_lo)
    t_lo, ev_lo, _ = pooled_residual(Rm_lo, H_lo)
    out["halflife_snapshot_last_measured_months"] = r6(h_lo)
    out["halflife_km_pooled_residual_last_measured_months"] = r6(km(t_lo, ev_lo)[4])
    out["median_lifetime_km_entry_last_measured_months"] = r6(
        km([l for _, l, _ in life_lo], [e for _, _, e in life_lo])[4])
    out["halflife_snapshot_pooled_weighting_months"] = r6(snapshot_half(Rm, H, "pooled")[0])

    # bootstrap over workloads (clusters: all spells of a workload move together). own RNG streams per
    # suite (suite_rng: one child stream for workload draws, one for snapshot draws), n_boot replicates drawn in
    # chunks of DRAW_CHUNK, batched evaluation (boot_workloads, boot_snapshots); the per-replicate functions
    # recompute the first BOOT_SELFCHECK replicates and must agree exactly.
    rng_w, rng_s = suite_rng(name).spawn(2)
    W = len(names)
    life_by_w = {}
    for i, l, e in life:
        life_by_w.setdefault(i, []).append((l, e))
    grid = np.arange(0, hmax + 1e-9, GRID_STEP)
    parts, bs_s_parts = [], []
    for c0 in range(0, n_boot, DRAW_CHUNK):
        m_ = min(DRAW_CHUNK, n_boot - c0)
        pw = rng_w.integers(0, W, (m_, W))
        ps = rng_s.integers(0, K + 1, (m_, K + 1))
        parts.append(boot_workloads(Rm, H, life, grid, pw, max(0, min(BAND_REPS, n_boot) - c0)))
        bs_s_parts.append(boot_snapshots(Rm, H, ps))
        if c0 == 0:
            picks_w, picks_s = pw[:BOOT_SELFCHECK], ps[:BOOT_SELFCHECK]
    bs_snap, bs_pool, bs_entry = (np.concatenate([p_[j] for p_ in parts]) for j in range(3))
    curves = np.concatenate([p_[3] for p_ in parts if len(p_[3])])
    bs_s = np.concatenate(bs_s_parts)
    inf_ = lambda x: np.inf if x is None else x
    mism = {"snapshot": 0, "km_pooled": 0, "km_entry": 0, "grid_curve": 0, "snapshot_boot": 0}
    for r_ in range(min(BOOT_SELFCHECK, n_boot)):
        pick = picks_w[r_]
        Rb = Rm[pick]
        tb, eb, _ = pooled_residual(Rb, H)
        lb = [x for i in pick for x in life_by_w[i]]
        mism["snapshot"] += int(inf_(snapshot_half(Rb, H)[0]) != bs_snap[r_])
        mism["km_pooled"] += int(inf_(km(tb, eb)[4]) != bs_pool[r_])
        mism["km_entry"] += int(inf_(km([x[0] for x in lb], [x[1] for x in lb])[4]) != bs_entry[r_])
        mism["grid_curve"] += int(not np.allclose(snapshot_curve(Rb, H, grid)[0], curves[r_], rtol=0, atol=1e-12,
                                                  equal_nan=True))
        mism["snapshot_boot"] += int(inf_(snapshot_half(Rm[:, picks_s[r_]], H[picks_s[r_]])[0]) != bs_s[r_])
    assert not any(mism.values()), f"{name}: batched bootstrap differs from per-replicate functions: {mism}"
    bs_undef = int(np.isinf(bs_snap).sum())
    out["boot_unit"] = "workload"
    out["boot_n"] = n_boot
    out["boot_rng"] = ("numpy default_rng([SEED, int(sha256(suite name)[:8], 16)]).spawn(2): workload draws, "
                       "snapshot draws; one pair of streams per suite")
    out["boot_selfcheck_replicates"] = min(BOOT_SELFCHECK, n_boot)
    out["boot_band_replicates"] = min(BAND_REPS, n_boot)
    out["halflife_snapshot_ci95"] = [pct(bs_snap, 2.5), pct(bs_snap, 97.5)]
    out["halflife_snapshot_ci95_mc"] = ci_mc_check(bs_snap, out["halflife_snapshot_ci95"])
    out["halflife_snapshot_boot_undefined"] = bs_undef
    out["halflife_km_pooled_residual_ci95"] = [pct(bs_pool, 2.5), pct(bs_pool, 97.5)]
    out["halflife_km_pooled_residual_boot_undefined"] = int(np.isinf(bs_pool).sum())
    out["median_lifetime_km_entry_ci95"] = [pct(bs_entry, 2.5), pct(bs_entry, 97.5)]
    out["median_lifetime_km_entry_boot_undefined"] = int(np.isinf(bs_entry).sum())
    # bootstrap over snapshots (columns) for the snapshot estimator
    out["halflife_snapshot_ci95_snapshot_boot"] = [pct(bs_s, 2.5), pct(bs_s, 97.5)]
    out["halflife_snapshot_snapshot_boot_undefined"] = int(np.isinf(bs_s).sum())
    for k in ["halflife_snapshot_ci95", "halflife_km_pooled_residual_ci95", "median_lifetime_km_entry_ci95",
              "halflife_snapshot_ci95_snapshot_boot"]:
        out[k + "_upper_not_reached"] = bool(np.isinf(out[k][1]))
        out[k] = [r6(x) for x in out[k]]
    # which snapshots contribute at the primary half-life (fully followed at least that long)
    if h is not None:
        contrib = [snap_labels[k] for k in range(K + 1) if H[k] > h]
        out["snapshots_contributing_at_halflife_range"] = [contrib[0], contrib[-1]]
    # fraction still measured at fixed horizons (primary estimator)
    hz = np.array([12.0, 24.0, 36.0, 48.0, 60.0])
    S_h, ns_h, no_h = snapshot_curve(Rm, H, hz)
    out["frac_still_measured_at_months"] = {
        str(int(x)): {"frac": r6(s_), "snapshots": int(n_), "workload_obs": int(o_)}
        for x, s_, n_, o_ in zip(hz, S_h, ns_h, no_h) if n_ > 0}
    out["retirement_event_dates_distinct"] = int(len(set(
        round(float(dates[b + 1]), 6) for _, _, b in spells if b < K)))

    # figure series
    S_g, ns_g, no_g = snapshot_curve(Rm, H, grid)
    lo_band = np.nanpercentile(curves, 2.5, axis=0)
    hi_band = np.nanpercentile(curves, 97.5, axis=0)
    series = {
        "months": [r6(x) for x in grid],
        "snapshot_avg_frac_still_measured": [r6(x) for x in S_g],
        "snapshot_avg_ci95_lo": [r6(x) for x in lo_band],
        "snapshot_avg_ci95_hi": [r6(x) for x in hi_band],
        "snapshots_contributing": ns_g.tolist(),
        "workload_observations_contributing": no_g.tolist(),
        "km_pooled_residual": [r6(x) for x in km_at(ut, Sk, grid)],
        "km_pooled_at_risk": [int((t >= g).sum()) for g in grid],
        "km_entry": [r6(x) for x in km_at(ute, Se, grid)],
        "km_entry_at_risk": [int((lt >= g).sum()) for g in grid],
    }

    # sensitivities
    sens_out = {}
    if sens:
        for label, kw in [("bridge_gaps", dict(bridge_gaps=True)),
                          ("final_round_exits_censored", dict(censor_final_exit=True))]:
            Rs, Hs, ls = residual_matrices(names, spells, dates, K, **kw)
            ts, es, _ = pooled_residual(Rs, Hs)
            sens_out[label] = {
                "halflife_snapshot_months": r6(snapshot_half(Rs, Hs)[0]),
                "halflife_km_pooled_residual_months": r6(km(ts, es)[4]),
                "median_lifetime_km_entry_months": r6(km([l for _, l, _ in ls], [e for _, _, e in ls])[4]),
                "retirement_events": int(sum(1 for _, _, e in ls if e)),
            }
    out["sensitivity"] = sens_out
    internal = {"spells": [[w, snap_labels[a], snap_labels[b]] for w, a, b in spells]}
    return out, series, internal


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
    "platform": platform.platform(),
    "seeds": {"numpy_default_rng": SEED, "bootstrap_reps": N_BOOT, "bootstrap_reps_monthly_classic": N_BOOT_MONTHLY,
              "per_suite_stream": "default_rng([SEED, int(sha256(suite name)[:8], 16)]).spawn(2)"},
    "inputs": {k: {"path": INPUTS[k], "sha256": sha256(p)} for k, p in paths.items()},
}
SERIES = {}
INTERNAL = {}


def months_from(dates_ts, origin):
    return [(d - origin).days / DAYS_PER_MONTH for d in dates_ts]


def presence_from_df(df, rnd_col, date_col, fam_col, org_col=None, min_orgs=1):
    dates = df.groupby(rnd_col)[date_col].first().sort_values()
    rounds = list(dates.index)
    if org_col is not None and min_orgs > 1:
        g = df.groupby([fam_col, rnd_col])[org_col].nunique()
        g = g[g >= min_orgs]
        pairs = list(g.index)
    else:
        pairs = list(df[[fam_col, rnd_col]].drop_duplicates().itertuples(index=False, name=None))
    pres = {}
    for f, r in pairs:
        pres.setdefault(f, set()).add(rounds.index(r))
    dm = months_from(list(dates.values.astype("datetime64[ns]").astype("datetime64[D]").astype(object)),
                     dates.iloc[0].date())
    return pres, dm, rounds


def run_suite(key, df, rnd_col, date_col, fam_col, source, filt, org_col="org", sens=True, min_orgs=1):
    pres, dm, rounds = presence_from_df(df, rnd_col, date_col, fam_col, org_col, min_orgs)
    out, series, internal = analyse(key, pres, dm, rounds, source, filt, sens=sens)
    if sens and min_orgs == 1:
        pres2, dm2, rounds2 = presence_from_df(df, rnd_col, date_col, fam_col, org_col, 2)
        o2, _, _ = analyse(key + "_min2orgs", pres2, dm2, rounds2, source, filt, sens=False)
        out["sensitivity"]["min_2_orgs"] = {k: o2[k] for k in [
            "workloads", "retirement_events", "halflife_snapshot_months", "halflife_km_pooled_residual_months",
            "median_lifetime_km_entry_months"]}
    return out, series, internal


# ============================================================== MLPerf Inference
SRC_I = INPUTS["inference"]
d = pd.read_csv(paths["inference"], low_memory=False)
d["release_date"] = pd.to_datetime(d["release_date"])
d["family"] = d["canonical_model"].map(inf_family)
d["org"] = d["organization"].map(norm_org)
closed = d[d.division == "closed"].copy()
unm = closed[closed.family.isna()].canonical_model.unique().tolist()
assert not unm, unm
put("inf_closed_rows", len(closed), "count", filt="division=='closed', all tracks", source=SRC_I)

SUITES_INF = {
    "inf_datacenter": (closed[closed.track == "datacenter"],
                       "division=='closed' and track=='datacenter' (as lesson1; v0.7..v6.1)"),
    "inf_edge": (closed[(closed.track == "edge") & (closed.release != "v0.5")],
                 "division=='closed' and track=='edge', rounds v0.7..v6.1 (v0.5 predates the track split)"),
    "inf_combined": (closed, "division=='closed', any track (edge, datacenter, 'datacenter,edge'), v0.5..v6.1"),
}
RES = {}
for key, (df, filt) in SUITES_INF.items():
    o, s, i = run_suite(key, df, "release", "release_date", "family", SRC_I, filt)
    RES[key] = (o, filt, SRC_I)
    SERIES[key] = s
    INTERNAL[key] = i
# 3D-UNet dataset change sensitivity: the README lists BraTS 2019 for v0.7..v1.1 and KiTS19 from v2.0, so the
# primary family mixes two tasks. Here rounds up to v1.1 count as a separate workload.
BRATS_ROUNDS = ["v0.5", "v0.7", "v1.0", "v1.1"]
for key, (df, filt) in SUITES_INF.items():
    df2 = df.copy()
    df2["family"] = np.where((df2.family == "3d-unet") & df2.release.isin(BRATS_ROUNDS), "3d-unet-brats",
                             df2.family)
    pres3, dm3, _ = presence_from_df(df2, "release", "release_date", "family")
    n3, sp3, K3 = build(pres3, dm3)
    Rm3, H3, l3 = residual_matrices(n3, sp3, dm3, K3)
    t3, e3, _ = pooled_residual(Rm3, H3)
    RES[key][0]["sensitivity"]["split_3dunet_dataset"] = {
        "workloads": len(n3),
        "retirement_events": int(sum(1 for _, _, e in l3 if e)),
        "halflife_snapshot_months": r6(snapshot_half(Rm3, H3)[0]),
        "halflife_km_pooled_residual_months": r6(km(t3, e3)[4]),
        "median_lifetime_km_entry_months": r6(km([l for _, l, _ in l3], [e for _, _, e in l3])[4]),
        "note": "3D-UNet rounds v0.7..v1.1 (BraTS 2019 per data/raw/inference README) and v2.0 on (KiTS19) "
                "treated as two workloads"}
# check lesson1 parity: datacenter has 23 families, 13 rounds
assert RES["inf_datacenter"][0]["workloads"] == 23 and RES["inf_datacenter"][0]["snapshots"] == 13

# edge sensitivity: include v0.5 (track label 'edge' in the file for every v0.5 row)
o, _, _ = run_suite("inf_edge_with_v05", closed[closed.track == "edge"], "release", "release_date", "family",
                    SRC_I, "edge incl. v0.5", sens=False)
RES["inf_edge"][0]["sensitivity"]["include_v0_5"] = {k: o[k] for k in [
    "snapshots", "workloads", "retirement_events", "halflife_snapshot_months",
    "halflife_km_pooled_residual_months", "median_lifetime_km_entry_months"]}
# combined sensitivity: exclude v0.5
o, _, _ = run_suite("inf_combined_no_v05", closed[closed.release != "v0.5"], "release", "release_date", "family",
                    SRC_I, "combined, v0.7..v6.1", sens=False)
RES["inf_combined"][0]["sensitivity"]["exclude_v0_5"] = {k: o[k] for k in [
    "snapshots", "workloads", "retirement_events", "halflife_snapshot_months",
    "halflife_km_pooled_residual_months", "median_lifetime_km_entry_months"]}

# ---- offered-list check from the inference README (reference-implementation tables per version)
readme = open(paths["inference_readme"], encoding="utf-8").read().splitlines()
offered = {}  # version -> {family: set(categories) or {'?'}}
ver = None
for line in readme:
    m = re.match(r"^## MLPerf Inference (v[0-9.]+)", line)
    if m:
        ver = m.group(1)
        offered[ver] = {}
        continue
    if ver and line.startswith("| ") and not line.startswith("| model") and not line.startswith("| ----"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        mname = cells[0].lower()
        cat = cells[-1].lower() if ver not in ("v0.5", "v0.7") else "?"
        fams = None
        for pat, fs in README_FAMILY:
            if re.search(pat, mname):
                fams = fs
                break
        assert fams is not None, (ver, mname)
        for f in fams:
            offered[ver].setdefault(f, set()).update(c.strip() for c in cat.split(","))
rounds_c = RES["inf_combined"][0]["snapshot_labels"]
assert set(offered) == set(rounds_c), set(offered) ^ set(rounds_c)
# offered-list half-life (combined suite): presence = listed in the README table for that version
dates_c = closed.groupby("release").release_date.first().sort_values()
dm_c = months_from(list(dates_c.values.astype("datetime64[D]").astype(object)), dates_c.iloc[0].date())
pres_off = {}
for k, r in enumerate(rounds_c):
    for f in offered[r]:
        pres_off.setdefault(f, set()).add(k)
o_off, s_off, i_off = analyse("inf_combined_readme_offered", pres_off, dm_c, rounds_c, INPUTS["inference_readme"],
                              "README model tables", sens=False)
RES["inf_combined"][0]["sensitivity"]["readme_offered_list"] = {k: o_off[k] for k in [
    "workloads", "retirement_events", "halflife_snapshot_months", "halflife_snapshot_ci95",
    "halflife_km_pooled_residual_months", "median_lifetime_km_entry_months"]}
INTERNAL["inf_combined_readme_offered"] = i_off
# exits in the results that the README still lists for that category in the first-absent round
exit_check = {}
for key, cat in [("inf_datacenter", "datacenter"), ("inf_edge", "edge"), ("inf_combined", None)]:
    labels = RES[key][0]["snapshot_labels"]
    still, total, detail = 0, 0, []
    for w, a, b in INTERNAL[key]["spells"]:
        bi = labels.index(b)
        if bi == len(labels) - 1:
            continue
        nxt = labels[bi + 1]
        total += 1
        cats = offered[nxt].get(w)
        listed = cats is not None and (cat is None or cat in cats or "?" in cats)
        still += int(listed)
        detail.append([w, b, nxt, listed])
    exit_check[key] = {"exits": total, "exits_still_listed_in_readme_next_round": still}
    INTERNAL[key]["exit_readme_check"] = detail
put("inf_exits_still_listed_in_readme", exit_check, "derived", source=SRC_I + " + " + INPUTS["inference_readme"],
    note="an exit = a spell whose last round is not the final round; 'still listed' = the family appears in the "
         "README model table (with the matching category, from v1.0 on) for the round in which it is first absent. "
         "Such exits reflect no closed submission rather than removal from the suite.")

# ============================================================== MLPerf Training (lesson1 loader)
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
key_f = lambda df: list(zip(df["round"], df.public_id.astype(str), df.cb, df.minutes.astype(float).round(3)))
tkeys = set(key_f(tab_rows))
hp_extra = hp[[k not in tkeys for k in key_f(hp)]]
T = pd.concat([tab_rows, hp_extra], ignore_index=True)
T["family"] = T.cb.map(lambda b: TRN_FAMILY.get(b, b))
T["org"] = T.submitter.map(norm_org)
tc = T[T.division == "closed"]
FILT_T = ("division=='closed'; tableau master rows plus unmatched historical-export rows (lesson1 loader); "
          "two renamed language-encoder labels merged and two renamed text-to-image labels merged")
put("trn_closed_rows", len(tc), "count", filt=FILT_T, source=SRC_T)
o, s, i = run_suite("trn", tc, "round", "release_date", "family", SRC_T, FILT_T)
assert o["workloads"] == 24 and o["snapshots"] == 15
RES["trn"] = (o, FILT_T, SRC_T)
SERIES["trn"] = s
INTERNAL["trn"] = i

# ============================================================== SPEC CPU
SRC_S = INPUTS["spec_cpu"]
sp = json.load(open(paths["spec_cpu"]))
suites = sp["suites"]
labels_s = [x["suite"] for x in suites]
ym = [datetime.strptime(x["release_year_month"], "%Y-%m").date() for x in suites]
dm_s = months_from(ym, ym[0])
# integrity checks against the file's own carryover fields
carry_ok = []
for k in range(1, len(suites)):
    inter = sorted(set(suites[k]["distinct_applications"]) & set(suites[k - 1]["distinct_applications"]))
    carry_ok.append(inter == sorted(suites[k]["carried_over_from_previous_apps"])
                    and len(inter) == suites[k]["carried_over_from_previous_count"])
    assert len(suites[k]["distinct_applications"]) == suites[k]["distinct_application_count"]
put("spec_carryover_consistent", all(carry_ok), "constructed", n=len(carry_ok), source=SRC_S,
    note="intersection of consecutive distinct_applications lists equals the file's carried_over_from_previous_apps")
# month spacing consistency with file
spacing_file = [x["months_since_previous_release"] for x in suites[1:]]
spacing_ours = [round(b - a) for a, b in zip(dm_s, dm_s[1:])]
put("spec_spacing_matches_file", spacing_file == spacing_ours, "constructed", source=SRC_S,
    note=f"file months {spacing_file}; computed (rounded) {spacing_ours}")
pres_s = {}
for k, x in enumerate(suites):
    for a in x["distinct_applications"]:
        pres_s.setdefault(a, set()).add(k)
o, s, i = analyse("spec", pres_s, dm_s, labels_s, SRC_S, "distinct_applications per suite")
o["carry_forward_frac"] = {f"{labels_s[k]}->{labels_s[k+1]}": r6(len(set(suites[k]["distinct_applications"]) & set(
    suites[k + 1]["distinct_applications"])) / len(suites[k]["distinct_applications"])) for k in range(len(suites) - 1)}
o["inter_release_months"] = [r6(b - a) for a, b in zip(dm_s, dm_s[1:])]
o["last_measured_convention_note"] = (
    "not applicable to SPEC CPU: a suite stays in use until the next release replaces it, and more than half "
    "of each release's applications are dropped at the next release, so the last-measured value is 0 by "
    "construction; only the in-force convention is reported for SPEC")
RES["spec"] = (o, "distinct_applications per suite release (application-level membership as given in the file)",
               SRC_S)
SERIES["spec"] = s
INTERNAL["spec"] = i

# ============================================================== TPC and SPEC family-wide
# Curated lists, not results rows: every entry and exit month is quoted from a saved TPC or SPEC web page
# (artifact/sources/benchmark_renewal/: {tpc,spec}_workloads.json, pages/, SOURCES_fetch_log.md). These suites
# publish no dated membership snapshots, so snapshots are monthly from the first entry to CLASSIC_END: a workload
# is in force at a snapshot if entry <= snapshot < exit. The same estimator as above is applied. Workloads
# without a sourced entry month, or retired without a sourced exit month, are left out and listed.
CLASSIC_DIR = os.path.join(_PAPER_ROOT, "artifact", "sources", "benchmark_renewal")
CLASSIC_END = "2026-11"   # the corpus snapshot month (last MLPerf release in the corpus is 2026-11)
CLASSIC_SPEC_SCOPE = ("SPEC family-wide: SPEC benchmark products other than SPEC CPU (shown separately), the "
                      "embedded (EEMBC-derived) and graphics/workstation groups, and measurement tools")


def _mi(s):
    y_, m_ = map(int, s.split("-")[:2])
    return y_ * 12 + m_ - 1


for ckey, cfile, cname in [("tpc", "tpc_workloads.json", "TPC benchmarks"),
                           ("spec_family", "spec_workloads.json", CLASSIC_SPEC_SCOPE)]:
    cpath = os.path.join(CLASSIC_DIR, cfile)
    items = json.load(open(cpath))
    used, dropped = [], []
    for w_ in items:
        e_, x_ = w_.get("entry"), w_.get("exit")
        if not e_ or not re.fullmatch(r"\d{4}-\d{2}", e_):
            dropped.append({"name": w_["name"], "reason": "no sourced entry month"})
            continue
        if w_.get("status") != "current" and not x_:
            dropped.append({"name": w_["name"], "reason": "retired, no sourced exit month"})
            continue
        used.append((w_["name"], _mi(e_), _mi(x_) if x_ else None))
    t0_ = min(e_ for _, e_, _ in used)
    cdates = list(range(0, _mi(CLASSIC_END) - t0_ + 1))
    cpres = {}
    for n_, e_, x_ in used:
        ks_ = [k_ for k_ in cdates if t0_ + k_ >= e_ and (x_ is None or t0_ + k_ < x_)]
        if ks_:
            cpres[n_] = set(ks_)
    clabels = ["%04d-%02d" % divmod(t0_ + k_, 12) for k_ in cdates]
    clabels = ["%s-%02d" % (lab_.split("-")[0], int(lab_.split("-")[1]) + 1) for lab_ in clabels]
    o, s, i = analyse(ckey, cpres, [float(k_) for k_ in cdates], clabels, os.path.relpath(cpath, _PAPER_ROOT),
                      "workloads in force each month (curated entry/exit months)", sens=False, n_boot=N_BOOT_MONTHLY)
    o["workloads_listed"] = len(items)
    o["workloads_left_out"] = dropped
    o["workloads_left_out_n"] = len(dropped)
    o["scope"] = cname
    o["last_measured_convention_note"] = "not applicable: monthly snapshots from dated entry and exit months"
    RES[ckey] = (o, "monthly snapshots from curated entry/exit months (" + cname + ")",
                 os.path.relpath(cpath, _PAPER_ROOT))
    SERIES[ckey] = s
    INTERNAL[ckey] = i

# ============================================================== write results
KIND_NOTE = ("counts are kind=count; half-lives, curves and CIs are kind=derived. SPEC CPU membership lists are "
             "a curated file in data/raw (source_receipt: SPEC archive and Henning), not results rows, so SPEC "
             "values are derived from constructed input.")
for key, (o, filt, src) in RES.items():
    put(f"{key}_summary", o, "derived", n=o["workloads"], filt=filt, source=src,
        note="halflife_snapshot_months = primary (snapshot-averaged, in-force convention, fully followed snapshots "
             "only); km_pooled_residual = censoring-aware cross-check over all snapshots; "
             "median_lifetime_km_entry = median lifetime of a workload from entry (different quantity). "
             "halflife_snapshot_last_crossing_months = first t after which S(t) stays at or below 0.5 (S is not "
             "monotone because the contributing snapshots change with t); the primary is the first crossing. "
             "retirement_events = spells ending before the final snapshot. None = not reached within follow-up.")
put("survival_series", SERIES, "derived",
    note="for the figure: fraction of a snapshot's workloads still measured t months later (snapshot average, "
         "fully followed snapshots only) with workload-bootstrap 95% band, plus KM curves with at-risk counts. "
         "Grid step 1 month.")
put("kind_note", KIND_NOTE, "constructed")
put("headline", {k: {"halflife_months": RES[k][0]["halflife_snapshot_months"],
                     "ci95_workload_boot": RES[k][0]["halflife_snapshot_ci95"],
                     "bracket_last_measured_vs_in_force": None if k in ("spec", "tpc", "spec_family") else
                     [RES[k][0]["halflife_snapshot_last_measured_months"], RES[k][0]["halflife_snapshot_months"]],
                     "ci95_upper_not_reached": RES[k][0]["halflife_snapshot_ci95_upper_not_reached"],
                     "ci95_mc_check": RES[k][0]["halflife_snapshot_ci95_mc"],
                     "boot_n": RES[k][0]["boot_n"],
                     "halflife_last_crossing_months": RES[k][0]["halflife_snapshot_last_crossing_months"],
                     "km_pooled_residual_months": RES[k][0]["halflife_km_pooled_residual_months"],
                     "retirement_events": RES[k][0]["retirement_events"],
                     "workloads": RES[k][0]["workloads"],
                     "snapshots": RES[k][0]["snapshots"]} for k in RES}, "derived",
    note="copied from the *_summary records")
put("halflife_years", {k: (None if R["headline"]["value"][k]["halflife_months"] is None
                           else R["headline"]["value"][k]["halflife_months"] / 12.0) for k in RES}, "derived",
    note="headline.<suite>.halflife_months / 12, the years printed in the Fig. 2a half-life labels")

with open(OUT, "w") as f:
    json.dump({"manifest": manifest, "results": R}, f, indent=1, default=str)
with open(OUT_INTERNAL, "w") as f:
    json.dump({"note": "INTERNAL working file: contains workload names; not for the paper.",
               "script_sha256": manifest["script_sha256"], "suites": INTERNAL}, f, indent=1, default=str)
print("results.json sha256 =", sha256(OUT))
print(json.dumps(R["headline"]["value"], indent=1))
for k in RES:
    print(k, json.dumps({x: RES[k][0][x] for x in ["median_lifetime_km_entry_months", "median_lifetime_km_entry_ci95",
                                                   "halflife_km_pooled_residual_ci95",
                                                   "halflife_snapshot_ci95_snapshot_boot",
                                                   "halflife_snapshot_boot_undefined",
                                                   "snapshots_contributing_at_halflife", "max_followup_months",
                                                   "halflife_snapshot_pooled_weighting_months", "sensitivity"]}))
print(json.dumps(R["inf_exits_still_listed_in_readme"]["value"]))

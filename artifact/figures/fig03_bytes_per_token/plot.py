#!/usr/bin/env python3
"""Fig. 3 (Lesson 2): bytes per token.

(a) Same-round per-accelerator throughput ratio of two accelerators with equal rated compute and
    TDP but higher HBM bandwidth and capacity, by workload class; best-vs-best filled, same-submitter hollow.
(b) Lowest named weight precision of closed datacenter rows, v5.0 to v6.1, with hatched
    'not recorded' bars for earlier rounds that have closed datacenter rows, and an empty slot
    for any round with none (driven by cdc_rows_by_round).

Reads only artifact/analyses/lesson2/results.json (written by analysis.py). Writes
artifact/figures/fig03_bytes_per_token/fig3_bytes_per_token.{pdf,png}. No data value is typed here.
Run: /usr/local/bin/python3 plot.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:bytes")

S.ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

S.apply_isca_rcparams()
plt.rcParams["hatch.linewidth"] = 0.5
res = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson2", "results.json")))["results"]
bw = res["rated_bw_ratio"]["value"]
fl = res["rated_flops_ratio"]["value"]
cap = res["capacity_ratio"]["value"]
ticks = res["class_tick_models"]["value"]
pb, ps = res["points_bvb"]["value"], res["points_ss"]["value"]
classes = ["large_llm", "small_llm", "non_llm"]
xlab = {"large_llm": "Large LLMs\n" + ticks["large_llm"],
        "small_llm": "Small LLMs\n" + ticks["small_llm"],
        "non_llm": "Non-LLM\nworkloads"}
col = {"large_llm": S.VERMILION, "small_llm": S.BLUE, "non_llm": S.SLATE}

W, H = 7.0, 2.75
fig = plt.figure(figsize=(W, H))
axa = fig.add_axes([0.075, 0.22, 0.40, 0.60])
axb = fig.add_axes([0.575, 0.22, 0.405, 0.60])


def offsets(vals, width=0.2, dx_marker=0.042, dy_marker=0.017):
    """Deterministic collision-aware beeswarm. Points are placed in value order; each takes the
    first sideways slot (0, +1, -1, +2, ...) times dx_marker where it does not touch an already
    placed point. dx_marker and dy_marker are 85% of the dot diameter in data units for this axes
    size (s=9 dots, 2.8 in x 1.65 in axes over 3.15 x 0.75 data units), so dots may touch but no
    dot hides another. Horizontal position carries no data."""
    vals = np.asarray(vals)
    order = np.argsort(vals, kind="stable")
    off = np.zeros(len(vals))
    placed = []
    nmax = int(width / dx_marker)
    slots = [0] + [k * sgn for k in range(1, nmax + 1) for sgn in (1, -1)]
    for i in order:
        best = None
        for k in slots:
            ox = k * dx_marker
            if all(((ox - px) / dx_marker) ** 2 + ((vals[i] - py) / dy_marker) ** 2 >= 1.0 for px, py in placed):
                best = ox
                break
        if best is None:
            best = 0.0
        off[i] = best
        placed.append((best, vals[i]))
    return off


# ---------------- panel (a)
DX = 0.22
for xi, c in enumerate(classes):
    for pts, dx, filled in [(pb, -DX, True), (ps, DX, False)]:
        v = np.array([p["ratio"] for p in pts if p["cls"] == c])
        if len(v) == 0:
            continue
        o = offsets(v)
        # Filled dots get a thin white edge so touching dots in a tight cluster stay countable.
        axa.scatter(xi + dx + o, v, s=9, marker="o", lw=0.5 if filled else 0.8, zorder=5,
                    facecolor=col[c] if filled else S.WHITE, edgecolor=S.WHITE if filled else col[c])
        # Median drawn behind the dots and wider than the swarm (offsets stop at 0.168), so every dot
        # stays visible and the tick ends show past the cluster.
        S.draw_median_tick(axa, float(np.median(v)), xi + dx, orientation="vertical",
                           half_span=0.2, color=S.INK, lw=1.0, zorder=4)
        # n labels move just below the axis, so the rated-compute label at 1.00 has clear space
        axa.annotate(f"n={len(v)}", xy=(xi + dx, 0), xycoords=("data", "axes fraction"),
                     xytext=(0, -2), textcoords="offset points", ha="center", va="top",
                     fontsize=S.FONT_TICK, color=S.MUTED)
for yref, txt, xt, ha, va, dy in [(fl, f"spec compute ratio {fl:.2f}", -0.5, "left", "top", -0.006),
                                  (bw, f"spec bandwidth ratio {bw:.2f}", 2.55, "right", "bottom", 0.012)]:
    axa.axhline(yref, color=S.CONTEXT, lw=S.LW_REF, ls=(0, (4, 2)), zorder=1)
    S.halo_text(axa, xt, yref + dy, txt, ha=ha, va=va, fontsize=S.FONT_TICK, color=S.MUTED)
axa.set_xlim(-0.55, 2.6)
axa.set_ylim(0.90, 1.65)
axa.set_yticks([0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6])
axa.set_xticks(range(3))
axa.set_xticklabels([xlab[c] for c in classes])
axa.tick_params(axis="x", length=0, pad=12)  # room for the n row under the axis
# name the two small-LLM outliers (best-vs-best cells where no submitter ran both parts)
sm_out = sorted([p["ratio"] for p in pb if p["cls"] == "small_llm"])[-2:]
assert all(v > bw - 0.05 for v in sm_out), "the two labeled small-LLM cells are the high outliers"
xo = 1 - DX + 0.09
# the note points at the two cells it explains
_ty = max(sm_out) - 0.03  # above the bandwidth-ratio label
for _v in sm_out:
    axa.annotate("", xy=(1 - DX + 0.03, _v), xytext=(xo + 0.10, _ty), textcoords="data",
                 arrowprops=dict(arrowstyle="-", lw=0.5, color=S.BLUE, shrinkA=0, shrinkB=2), zorder=6)
S.halo_text(axa, xo + 0.11, _ty, "best results from\ndifferent submitters", ha="left", va="center",
            fontsize=S.FONT_TICK, color=S.BLUE, linespacing=1.0)
axa.set_ylabel("Per-accelerator throughput,\nlarger-memory / smaller part", labelpad=3)
S.style_axes(axa, grid_axis="y")
leg = [Line2D([], [], ls="", marker="o", ms=4, mfc=S.INK, mec=S.INK, label="Best vs. best"),
       Line2D([], [], ls="", marker="o", ms=4, mfc=S.WHITE, mec=S.INK, label="Within one submitter"),
       Line2D([], [], color=S.INK, lw=1.0, label="Median")]
axa.legend(handles=leg, loc="upper left", bbox_to_anchor=(0.0, 1.0), frameon=False, ncol=1,
           handlelength=1.2, handletextpad=0.4, borderaxespad=0.1, labelspacing=0.3)
S.add_panel_header(fig, axa, "a", f"Matched compute, HBM {bw:.2f}× bandwidth, {cap:.2f}× capacity", pad_in=0.36)

# ---------------- panel (b)
order = res["round_order"]["value"]
prec_rounds = list(res["prec_shares_pct"]["value"].keys())
shares = res["prec_shares_pct"]["value"]
totals = res["prec_totals"]["value"]
cdc = res["cdc_rows_by_round"]["value"]
early = res["early_rounds_without_precision"]["value"]
rounds = [r for r in order if r in early or r in prec_rounds]
empty = [r for r in rounds if cdc[r] == 0]          # rounds with no closed datacenter rows at all
# rounds with no Closed datacenter rows (v0.5) are dropped from the axis instead of drawn
# as an empty labeled slot; no data value changes
print("panel (b) drops rounds without Closed datacenter rows:", empty)
rounds = [r for r in rounds if r not in empty]
empty = []
hatched = [r for r in early if r in rounds]      # rows exist, precision not recorded (filter by drawn rounds)
# the nine all-"not recorded" rounds collapse into one hatched slot labeled with the first and
# last such round; the text needs only that early rounds carry no precision field. Their per-round N is
# no longer printed (no sum is formed); the slot's N row says how many rounds it stands for.
assert hatched == rounds[:len(hatched)], "the not-recorded rounds are the leading rounds"
EARLY_SLOT = f"{hatched[0]} to\n{hatched[-1]}"
n_hatched = len(hatched)
rounds = [EARLY_SLOT] + [r for r in rounds if r not in hatched]
hatched = [EARLY_SLOT]
P16, P32 = "#CFE0F1", S.INK                          # light 16-bit tint, near-black 32-bit
stack = [("4-bit", S.VERMILION, S.WHITE), ("8-bit", S.BLUE, S.WHITE), ("16-bit", S.WHITE, S.BLUE),
         ("32-bit", P32, S.WHITE), ("unstated", S.GRID, S.CONTEXT)]
# 4-bit and 8-bit fills are close in luma (printed below), so 8-bit also carries a dot hatch, in the
# bars and in the legend, to keep the main 4-bit vs 8-bit split readable in grayscale.
# 16-bit gets a horizontal-line texture in blue, so it no longer reads as a lighter 8-bit
HATCH = {"8-bit": "....", "16-bit": "------"}


def luma(hexc):
    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b


lum = {k: luma(c) for k, c, _ in stack}
print("grayscale luma:", {k: round(v, 3) for k, v in lum.items()},
      "| 16-bit minus 32-bit:", round(lum["16-bit"] - lum["32-bit"], 3),
      "| 4-bit minus 8-bit:", round(lum["4-bit"] - lum["8-bit"], 3), "(8-bit hatched", HATCH["8-bit"], ")")
xs = np.arange(len(rounds))
for xi, r in zip(xs, rounds):
    n_txt = f"{n_hatched} rounds" if r == EARLY_SLOT else f"{totals[r] if r in prec_rounds else cdc[r]}"
    axb.annotate(n_txt, xy=(xi, 0), xycoords=("data", "axes fraction"), xytext=(0, -20),
                 textcoords="offset points", ha="center", va="top", fontsize=S.FONT_TICK, color=S.MUTED)
    if r in empty:
        S.halo_text(axb, xi, 2, "no closed datacenter results", ha="center", va="bottom", rotation=90,
                    fontsize=S.FONT_TICK, color=S.MUTED)
        continue
    if r in hatched:
        axb.bar(xi, 100, width=0.72, facecolor=S.WHITE, edgecolor=S.CONTEXT, hatch="////", lw=0.5, zorder=2)
        continue
    base = 0.0
    for k, c, ec in stack:
        h = shares[r].get(k, 0.0)
        if h > 0:
            axb.bar(xi, h, bottom=base, width=0.72, color=c, edgecolor=ec, lw=0.4, zorder=3,
                    hatch=HATCH.get(k))
        base += h
    v4 = shares[r]["4-bit"]
    if v4 >= 20:
        axb.text(xi, v4 / 2, f"{v4:.1f}", ha="center", va="center", fontsize=S.FONT_TICK, color=S.WHITE,
                 fontweight="bold", rotation=90, zorder=5)
    else:
        # A short 4-bit segment is lower than the rotated label is tall, so the label would cross into
        # the 8-bit fill. It goes beside the bar instead, horizontal, in the 4-bit color on a white pad,
        # centered on the segment's midpoint.
        # the label sat left of the bar and read as the previous round's; it now sits on its
        # own bar, centered just above the short 4-bit segment.
        axb.text(xi, v4 + 2.0, f"{v4:.1f}", ha="center", va="bottom",
                 fontsize=S.FONT_TICK, color=S.VERMILION, fontweight="bold", zorder=5,
                 bbox=dict(facecolor=S.WHITE, edgecolor="none", pad=0.8))
S.halo_text(axb, 0, 50, "precision\nnot in\nexports", ha="center", va="center",
            fontsize=S.FONT_LABEL, color=S.MUTED, halo_lw=4, linespacing=1.0)
axb.annotate("N =", xy=(-0.5, 0), xycoords=("data", "axes fraction"), xytext=(-2, -20),
             textcoords="offset points", ha="right", va="top", fontsize=S.FONT_TICK, color=S.MUTED)
axb.set_xticks(xs)
axb.set_xticklabels(rounds)
axb.tick_params(axis="x", length=0, pad=2)
axb.set_xlim(-0.6, len(rounds) - 0.4)
axb.set_ylim(0, 100)
axb.set_yticks([0, 25, 50, 75, 100])
axb.set_ylabel("Closed datacenter results (%)", labelpad=3)
S.style_axes(axb, grid_axis=None)
handles = [Patch(facecolor=c, edgecolor=ec, lw=0.4, hatch=HATCH.get(k), label=k) for k, c, ec in stack]
handles.append(Patch(facecolor=S.WHITE, edgecolor=S.CONTEXT, hatch="////", lw=0.5, label="not in public exports"))  # absence from the exports, not proof the round never recorded it
axb.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False,
           handlelength=1.0, handletextpad=0.3, columnspacing=0.7, borderaxespad=0.1, labelspacing=0.25)
S.add_panel_header(fig, axb, "b", "Lowest named weight precision, 4-bit share in %", pad_in=0.36)

for ext in ("pdf", "png"):
    fig.savefig(os.path.join(HERE, f"fig3_bytes_per_token.{ext}"), dpi=300)
print("wrote artifact/figures/fig03_bytes_per_token/fig3_bytes_per_token.{pdf,png}")
PROV.write()

#!/usr/bin/env python3
"""Fig. 4 (Lesson 3): system scale by round.

(a) Stacked bars: share of distinct MLPerf Inference closed datacenter systems (with at least one
    accelerator) binned by total accelerators (<=8, 9-72, >72), one bar per round at its release date.
    Line: share of distinct MLPerf Training closed systems above eight accelerators, using the per-era
    system-total field. Each bar carries its round name and n (systems with at least one
    accelerator) at 7 pt, rotated below the axis so no label sits in the Training line's band.
    Bins read light, mid, dark in grayscale (>72 is drawn in INK).
(b) Median and maximum accelerators per distinct Inference system on a log2 axis (CPU-only
    systems dropped), with reference lines at 8 and 72. The script asserts that no line label
    covers a data marker in panel (b), and that no panel (a) text crosses a Training marker or
    line segment.

Reads only artifact/analyses/lesson3/results.json (written by analysis.py). Writes
artifact/figures/fig04_system_scale/fig4_system_scale.{pdf,png}. No data value is typed here; the reference lines at 8 and
72 are the bin edges, not data.
Run: /usr/local/bin/python3 plot.py
"""
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:scale")

S.ensure_deterministic_env()
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator  # noqa: E402

S.apply_isca_rcparams()
res = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson3", "results.json")))["results"]
dates = {k: date.fromisoformat(v) for k, v in res["inf_release_dates"]["value"].items()}
rounds = list(dates)
bins = res["system_bins_by_round"]["value"]  # one count per distinct system
sysr = res["systems_by_round"]["value"]
trn = res["trn_systems_by_round"]["value"]
early_acc_n = res["early_systems_v07_v40"]["value"]
early_acc_single = res["early_systems_single_node"]["value"]
last_early = [r for r in rounds if r <= "v4.0"][-1]

x = [mdates.date2num(dates[r]) for r in rounds]
W, H = 3.45, 4.52  # +0.17 in on top for the two-line bracket label (axes keep their inch positions)
fig = plt.figure(figsize=(W, H))
# axes placed in inches from the bottom so the panel heights match the earlier 3.75 in layout
axa = fig.add_axes([0.135, 2.70 / H, 0.835, 1.256 / H])
axb = fig.add_axes([0.135, 0.32 / H, 0.835, 1.125 / H], sharex=axa)

# ---------------- panel (a)
cols = {"le8": "#D5DBE1", "9to72": S.BLUE, "gt72": S.INK}  # light, mid, dark in grayscale
# units on every bin label, so blue reads as an accelerator count, not as multi-node
# "to" replaces the en dash in the bin label
labs = {"le8": "≤8 accel.", "9to72": "9 to 72 accel.", "gt72": ">72 accel."}
bw = 110
bottom = [0.0] * len(rounds)
for k in ["le8", "9to72", "gt72"]:
    h = [100 * bins[r]["share_" + k] for r in rounds]
    axa.bar(x, h, width=bw, bottom=bottom, color=cols[k], edgecolor=S.WHITE, lw=0.3, zorder=3,
            label=labs[k])
    bottom = [b + v for b, v in zip(bottom, h)]
tr_rounds = [r for r in trn if trn[r]["share_gt8"] is not None]
tx = [mdates.date2num(date.fromisoformat(trn[r]["date"])) for r in tr_rounds]
ty = [100 * trn[r]["share_gt8"] for r in tr_rounds]
axa.plot(tx, ty, color=S.TEAL, lw=1.2, marker="o", ms=2.6, mfc=S.WHITE, mec=S.TEAL, mew=0.8, zorder=6,  # not black, which marks >72 bars
         label="Training >8 accel.")
# name the first Training round at its marker; the axis is calendar time, so Training
# rounds sit at their own release dates and the first one falls left of the first Inference bar
lab_trn = S.halo_text(axa, tx[0] + 25, ty[0] - 30, f"Training\n{tr_rounds[0]}", color=S.TEAL, ha="center", va="top",
                      fontsize=S.FONT_TICK, linespacing=1.0)
S.style_axes(axa, grid_axis="y")
# faint year lines in both panels show that the bars sit on the calendar axis of panel (b)
for yr in range(2019, 2028):
    for _ax in (axa, axb):
        _ax.axvline(mdates.date2num(date(yr, 1, 1)), color=S.GRID, lw=S.LW_GRID, zorder=0)
axa.set_ylim(0, 100)
axa.set_ylabel("Share of systems (%)")
axa.yaxis.set_major_locator(FixedLocator([0, 25, 50, 75, 100]))
plt.setp(axa.get_xticklabels(), visible=False)
# per-round label: round name, then n = Inference systems with at least one accelerator (the bar
# denominator), so the prose's round references (v0.7, v4.0, v4.1, v6.1) can be read off the bars
# labels sit below the axis (data x, axes y), out of the Training line's band
import matplotlib.transforms as mtransforms  # noqa: E402
below = mtransforms.blended_transform_factory(axa.transData, axa.transAxes)
# n moves out of the rotated round labels into its own row, as in Fig. bytes (b)
round_labels = []
N_ROW_PT = -20  # offset of the n row below the round-name row (points; layout only)
for xi, r in zip(x, rounds):
    round_labels.append(axa.text(xi, -0.03, r, transform=below, rotation=90, ha="center", va="top",
                                 fontsize=S.FONT_TICK, color=S.INK, clip_on=False))
    round_labels.append(axa.annotate(f"{bins[r]['n']:,}", xy=(xi, -0.03), xycoords=below, xytext=(0, N_ROW_PT),
                                     textcoords="offset points", rotation=90, ha="center", va="top",
                                     fontsize=S.FONT_TICK, color=S.MUTED, annotation_clip=False))
round_labels.append(axa.annotate("n =", xy=(x[0] - bw, -0.03), xycoords=below, xytext=(0, N_ROW_PT),
                                 textcoords="offset points", ha="right", va="top", fontsize=S.FONT_TICK,
                                 color=S.MUTED, annotation_clip=False))
# bracket over the all-single-node era
x0 = mdates.date2num(dates[rounds[0]]) - bw / 2
x1 = mdates.date2num(dates[last_early]) + bw / 2
yb = 103.5
axa.plot([x0, x0, x1, x1], [yb - 2, yb, yb, yb - 2], color=S.SLATE, lw=S.LW_LEADER, clip_on=False, zorder=4)
assert early_acc_single == early_acc_n, "bracket claims every plotted system is single-node"
# the bracket says one node AND the largest such node, so the blue in v0.7 (single
# servers with 9 to 24 accelerators) does not read as a contradiction
early_max = res["max_system_early_v07_v40"]["value"]
assert early_max == res["early_gt8_max_accelerators_per_node"]["value"], "early max is a per-node count"
# the reviewer read blue (9 to 72 accelerators) under a "one node" bracket as a contradiction.
# The bracket now says what blue is in that era (one server holding 9 to early_max accelerators), and a
# second label right of the bracket marks where multi-node rows begin (first_multinode_round).
lbl = (f"{rounds[0]} to {last_early}: every system one node\n"
       f"(blue = one server, 9 to {early_max:g} accel.)")
lab_bracket = axa.text(x1, yb + 1.5, lbl, ha="right", va="bottom", fontsize=S.FONT_TICK, color=S.INK,
                       clip_on=False, linespacing=1.0)
fmr = res["first_multinode_round"]["value"]
xm = mdates.date2num(dates[fmr])
axa.plot([xm - bw / 2, xm - bw / 2], [0, yb], color=S.SLATE, lw=S.LW_LEADER, ls=(0, (2, 1.5)), clip_on=False,
         zorder=4)
lab_multi = axa.text(xm - bw / 2 + 45, yb + 1.5, f"multi-node\nfrom {fmr}", ha="left", va="bottom",
                     fontsize=S.FONT_TICK, color=S.INK, clip_on=False, linespacing=1.0)
leg = axa.legend(loc="upper left", bbox_to_anchor=(-0.13, -0.50), ncol=4, frameon=False,
                 handlelength=1.1, handletextpad=0.35, columnspacing=0.75, fontsize=S.FONT_TICK)
S.add_panel_header(fig, axa, "a", "Inference systems by size", pad_in=0.36)

# ---------------- panel (b)
med = [sysr[r]["median"] for r in rounds]
mxv = [sysr[r]["max"] for r in rounds]
xl = mdates.date2num(date(2019, 1, 20))
for yref, txt in [(8, "8-accel. server"), (72, "72-accel. rack")]:
    axb.axhline(yref, color=S.CONTEXT, lw=S.LW_REF, ls=(0, (3, 2)), zorder=1)
    S.halo_text(axb, xl, yref * 1.12, txt, color=S.MUTED, ha="left", va="bottom", fontsize=S.FONT_TICK)
axb.plot(x, mxv, color=S.VERMILION, lw=S.LW_DATA, marker="o", ms=3, zorder=5)
axb.plot(x, med, color=S.BLUE, lw=S.LW_DATA, marker="o", ms=3, zorder=5)
axb.set_yscale("log", base=2)
axb.set_ylim(2, 1024)
axb.yaxis.set_major_locator(FixedLocator([2, 8, 32, 72, 128, 512]))
axb.yaxis.set_minor_locator(NullLocator())
axb.set_yticklabels(["2", "8", "32", "72", "128", "512"])
S.style_axes(axb, grid_axis=None)
axb.set_ylabel("Accelerators per system")
# "largest system" sits in the empty band above the v0.7-v1.1 maxima and below the 72 line
i_lab = [rounds.index(r) for r in ["v0.7", "v1.0", "v1.1"]]
lab_largest = S.halo_text(axb, sum(x[i] for i in i_lab) / 3, max(mxv[i] for i in i_lab) * 1.45, "largest system",
                          color=S.VERMILION, ha="center", va="bottom")
lab_median = S.halo_text(axb, (x[5] + x[6]) / 2, med[5] / 1.3, "median system", color=S.BLUE, ha="center", va="top")
S.halo_text(axb, x[-1] - 30, mxv[-1] * 1.12, f"{rounds[-1]}, {mxv[-1]:g}", color=S.VERMILION, ha="right", va="bottom")
# name the rounds the text cites on panel (b) markers (first round, and the first multi-node round)
i41 = rounds.index(res["first_multinode_round"]["value"]) if "first_multinode_round" in res else None
S.halo_text(axb, x[0] - 40, med[0], rounds[0], color=S.MUTED, ha="right", va="center", fontsize=S.FONT_TICK)
if i41 is not None:
    S.halo_text(axb, x[i41], med[i41] * 0.80, rounds[i41], color=S.MUTED, ha="center", va="top",
                fontsize=S.FONT_TICK)
axb.xaxis.set_major_locator(mdates.YearLocator())
axb.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
axb.set_xlim(mdates.date2num(date(2019, 1, 1)), mdates.date2num(date(2027, 1, 31)))
S.add_panel_header(fig, axb, "b", "Inference system size, CPU-only dropped")

# overlap check: no label bbox may cover a data marker in panel (b)
fig.canvas.draw()
rend = fig.canvas.get_renderer()
ms_px = 3 / 72 * fig.dpi / 2  # marker radius in display pixels
pts = [axb.transData.transform((xi, yi)) for xi, yi in list(zip(x, mxv)) + list(zip(x, med))]
for name, t in [("largest system", lab_largest), ("median system", lab_median)]:
    bb = t.get_window_extent(rend)
    hits = [(px, py) for px, py in pts
            if bb.x0 - ms_px <= px <= bb.x1 + ms_px and bb.y0 - ms_px <= py <= bb.y1 + ms_px]
    print(f"overlap check {name!r}: {len(hits)} markers under label")
    assert not hits, name

# overlap check for panel (a): no text bbox may intersect a Training marker or line segment
import numpy as np  # noqa: E402
tpts = np.array([axa.transData.transform((xi, yi)) for xi, yi in zip(tx, ty)])
dense = np.vstack([np.linspace(tpts[i], tpts[i + 1], 200) for i in range(len(tpts) - 1)])
mr_px = 2.6 / 72 * fig.dpi / 2 + 0.8 / 72 * fig.dpi  # marker radius + edge
for name, t in [(f"round label {i}", t) for i, t in enumerate(round_labels)] + [("bracket", lab_bracket), ("multi-node label", lab_multi), ("Training label", lab_trn)]:
    bb = t.get_window_extent(rend)
    hit_line = ((dense[:, 0] >= bb.x0) & (dense[:, 0] <= bb.x1) & (dense[:, 1] >= bb.y0) & (dense[:, 1] <= bb.y1)).any()
    hit_mark = ((tpts[:, 0] >= bb.x0 - mr_px) & (tpts[:, 0] <= bb.x1 + mr_px)
                & (tpts[:, 1] >= bb.y0 - mr_px) & (tpts[:, 1] <= bb.y1 + mr_px)).any()
    assert not (hit_line or hit_mark), name
_bb1, _bb2 = lab_bracket.get_window_extent(rend), lab_multi.get_window_extent(rend)
assert _bb1.x1 < _bb2.x0, "bracket label overlaps the multi-node label"
print(f"overlap check panel (a): {len(round_labels) + 1} labels clear of the Training line and markers")
# legend must sit below the rotated round labels and above panel (b)'s header
lb = leg.get_window_extent(rend)
assert all(lb.y1 < t.get_window_extent(rend).y0 for t in round_labels), "legend overlaps round labels"

for ext in ["pdf", "png"]:
    fig.savefig(os.path.join(HERE, f"fig4_system_scale.{ext}"), dpi=300)
print("wrote artifact/figures/fig04_system_scale/fig4_system_scale.{pdf,png}")
PROV.write()

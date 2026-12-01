#!/usr/bin/env python3
"""Fig. 2, panel a: model lifecycle heatmap of Closed datacenter MLPerf Inference, full width.

A generation is a workload TYPE and an era is a span of TIME (suites_state METHOD.md). Rows are the Inference model
families, named by their public model names (lesson1 family_public_names) and grouped by workload type
(generations type_definitions: Gen I Predictive, Gen II Generative, Gen III Stateful agentic). Columns are the
Closed datacenter rounds (lesson1 inf_rounds), banded by era (generations era_rounds, whose start dates come from
suites_state era_boundaries: the first Closed LLM result opens the generative era, the first Closed stateful result
in any suite opens the stateful era). Predictive rows therefore run on into the generative and stateful eras.

Each cell prints the number of distinct Closed datacenter submitters of that family in that round (lesson1
submitters_matrix); the cell's shade encodes the same number. A vermilion bar just past a retired family's last
cell marks its exit round, and the number beside it is that family's final/peak submitters (lesson1
lifecycle.final_over_peak, printed with two decimals).

Layout (FLOW.md: heatmap full width, compact): two blocks side by side on one 7.0 in canvas, with the same round
columns and era bands. Left block: Gen I Predictive. Right block: Gen II Generative, then Gen III Stateful agentic.
Within a group, rows keep lesson1 family_order (entry round, then family id).

Reads only artifact/analyses/lesson1/results.json and artifact/analyses/generations/results.json; types no data
value. Display transforms: final/peak rounded to two decimals for printing; shade = count / max count.
Writes artifact/figures/fig02_lifecycle/fig_model_heatmap.{pdf,png}.
Run: /usr/local/bin/python3 plot_a_heatmap.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:lifecycle (a)")

S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

L1 = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson1", "results.json")))["results"]
GN = json.load(open(os.path.join(ROOT, "artifact", "analyses", "generations", "results.json")))["results"]
rounds = L1["inf_rounds"]["value"]
order = L1["family_order"]["value"]
names = L1["family_public_names"]["value"]
M = L1["submitters_matrix"]["value"]
life = L1["lifecycle"]["value"]
TD = GN["type_definitions"]["value"]
ftype = TD["family_type"]
tname = TD["names"]
era = GN["era_rounds"]["value"]
OUTSTEM = os.path.join(HERE, "fig_model_heatmap")

TYPES = ["predictive", "generative", "stateful"]
assert set(ftype) == set(order)
assert sum(len(era[t]["closed_dc_rounds"]) for t in TYPES) == len(rounds)
era_span = {}
j0 = 0
for t in TYPES:
    rs = era[t]["closed_dc_rounds"]
    assert rs == rounds[j0:j0 + len(rs)], t
    era_span[t] = (j0, j0 + len(rs))
    j0 += len(rs)
vmax = max(max(M[f].values()) for f in order)
nR = len(rounds)
BLOCKS = [["predictive"], ["generative", "stateful"]]

# Layout in inches (placement only).
W, H = 7.0, 2.2
LBL = 0.80          # row-label column of each block
GAP = 0.10          # between the two blocks
RPAD = 0.27         # right of each block's last column (exit bars and final/peak numbers)
T_IN, B_IN = 0.46, 0.20
HDR = 0.80          # height of a group header row, in row units
FS_CELL, FS_ROW, FS_COL, FS_ERA = 5.6, 6.0, 5.1, 5.4
BW = (W - GAP) / 2  # block width
units = max(sum(HDR + sum(1 for f in order if ftype[f] == t) for t in blk) for blk in BLOCKS)
row_in = (H - T_IN - B_IN) / units
fig = plt.figure(figsize=(W, H))
cmap = LinearSegmentedColormap.from_list("sub", ["#E3ECF6", S.BLUE, "#163A63"])
BAND = {"predictive": None, "generative": "#F2F4F7", "stateful": "#E6EAEF"}

for bi, blk in enumerate(BLOCKS):
    x_left = bi * (BW + GAP) + LBL
    ax_w = BW - LBL - RPAD
    ax = fig.add_axes([x_left / W, B_IN / H, ax_w / W, (units * row_in) / H])
    # era bands (background) and era labels above the round labels
    for t in TYPES:
        a, b = era_span[t]
        if BAND[t]:
            ax.add_patch(Rectangle((a, 0), b - a, units, facecolor=BAND[t], edgecolor="none", zorder=0))
        lab = t.capitalize() + " era"
        if b - a == 1:
            lab = t.capitalize() + "\nera"
        _t = ax.text((a + b) / 2, -1.55, lab, ha="center", va="center", fontsize=FS_ERA, color=S.SLATE,
                     clip_on=False, linespacing=0.95, zorder=3)
        # a white halo keeps the era label readable over the dotted era line
        import matplotlib.patheffects as _pe
        _t.set_path_effects([_pe.withStroke(linewidth=2.0, foreground="white")])
        if a > 0:
            ax.plot([a, a], [-2.2, units], color=S.SLATE, lw=0.5, ls=(0, (2, 1.5)), zorder=1, clip_on=False)
    y = 0.0
    ylabels = []
    for t in blk:
        fams = [f for f in order if ftype[f] == t]
        ax.text(-LBL / ax_w * nR + 0.05 * nR / ax_w, y + HDR * 0.58, tname[t], ha="left", va="center",
                fontsize=FS_ROW, fontweight="bold", color=S.INK, clip_on=False)
        ax.plot([-LBL / ax_w * nR, nR], [y + HDR, y + HDR], color=S.CONTEXT, lw=0.4, clip_on=False, zorder=1)
        y += HDR
        for f in fams:
            for j, r in enumerate(rounds):
                v = M[f][r]
                if v <= 0:
                    continue
                ax.add_patch(Rectangle((j, y), 1, 1, facecolor=cmap(v / vmax), edgecolor=S.WHITE, lw=0.5, zorder=2))
                ax.text(j + 0.5, y + 0.54, "%d" % v, ha="center", va="center", fontsize=FS_CELL,
                        color=S.WHITE if v / vmax > 0.42 else S.INK, zorder=3)
            lc = life[f]
            if lc["retired"]:
                jx = rounds.index(lc["exit"])
                ax.plot([jx + 1.1, jx + 1.1], [y + 0.08, y + 0.92], color=S.VERMILION, lw=1.6,
                        solid_capstyle="butt", zorder=4)
                S.halo_text(ax, jx + 1.22, y + 0.54, "%.2f" % lc["final_over_peak"], ha="left", va="center",
                            fontsize=FS_CELL, color=S.VERMILION, zorder=4, halo_lw=1.6)
            ylabels.append((y + 0.5, names[f]))
            y += 1
    ax.set_xlim(0, nR)
    ax.set_ylim(units, 0)
    ax.set_xticks([j + 0.5 for j in range(nR)])
    ax.set_xticklabels(rounds, fontsize=FS_COL)
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, pad=1.2, labelcolor=S.MUTED)
    ax.set_yticks([p for p, _ in ylabels])
    ax.set_yticklabels([s for _, s in ylabels], fontsize=FS_ROW)
    ax.tick_params(axis="y", length=0, pad=2)
    for sp in ax.spines.values():
        sp.set_visible(False)

fig.text(0.004, 0.012, "Cell: Closed datacenter submitters in that round. Red bar: last round of a retired "
         "family; number beside it: final/peak submitters. Shaded columns: generative and stateful eras.",
         ha="left", va="bottom", fontsize=5.4, color=S.MUTED)

fig.savefig(OUTSTEM + ".pdf", metadata={"CreationDate": None})
fig.savefig(OUTSTEM + ".png", dpi=300)
print("wrote", OUTSTEM + ".pdf", OUTSTEM + ".png")
PROV.write()

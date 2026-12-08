#!/usr/bin/env python3
"""Figure 7 (Sec. V-B, paper label fig:endpoints-config): the declared configuration changes from load point
to load point along one Endpoints v1.0 curve. Column width (3.21 in), with one evenly spaced column per load point.

(a) System throughput (thousands of tokens/s) per load point, markers only, since each point is a separately
declared configuration. Marker style encodes the accelerators in use (pools_inuse fig7_curve_points): hollow blue
square at the full provisioned count, filled vermilion circle at the smaller count. A bracket names the one step
where concurrency rises by one and the accelerators in use change.
(b) One row per distinct worker layout (prefill workers x accelerators per worker | decode workers x accelerators
per worker), grouped into a blue band (points on all provisioned accelerators) and a vermilion band (points on
fewer), each labeled with its accelerators, trays in use, and point count. A point keeps a gray link to its
neighbor when the layout repeats, and a dark vertical rule marks each layout change. A strip below gives the
drafter length, with a dark rule at each change. Concurrency labels the columns on two tiers.

Reads only results.json: findings-curves (fig6b_series, the drawn curve; e2_figb_curve, asserted to be the same
curve with the same distinct layouts and layout changes), pools_inuse (fig7_curve_points), and endpoints
(table2_rows, only to name the curve's accelerator class; display_names gives the printed model name and the
accelerator class by technology). Computes nothing new: throughput / 1e3 for the axis, the pool text parsed from
the stored partition string, the change test between neighbors, and counts of points and trays per band. The
script asserts that no panel (a) label touches a marker and that the concurrency tiers and axis title keep at
least 1 pt apart.
Writes artifact/figures/fig07_endpoints_config/fig_endpoints_config.{pdf,png}.
Run: /usr/local/bin/python3 plot.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:endpoints-config")

S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
from matplotlib.colors import to_rgb, to_rgba  # noqa: E402

FC = json.load(open(os.path.join(ROOT, "artifact", "analyses", "findings-curves", "results.json")))["results"]
EP = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"]
# accelerators in pools per point, from the audited pools_inuse unit
PU = json.load(open(os.path.join(ROOT, "artifact", "analyses", "pools_inuse", "results.json")))["results"]
PU_PTS = {q["concurrency"]: q["accelerators_in_pools"] for q in PU["fig7_curve_points"]["value"]}
Bv = FC["fig6b_series"]["value"]
CH = FC["e2_figb_curve"]["value"]
OUT = os.path.join(HERE, "fig_endpoints_config")
P = Bv["points"]
n = len(P)
assert Bv["curve"] == CH["curve"] and n == CH["n_points"], "drawn curve is the e2_figb_curve the text cites"

# Accelerator code of the drawn curve, by the shared rule (first appearance in endpoints table2_rows order)
rows = EP["table2_rows"]["value"]
acc_code = {}
for r in rows:
    c = r["accel_class"]
    if c.startswith("CPU"):
        acc_code[c] = "CPU"
    elif c not in acc_code:
        acc_code[c] = "Acc-%d" % (1 + sum(1 for v in acc_code.values() if v != "CPU"))
_, cohort, _, pkg = Bv["curve"].split("|")
row = [r for r in rows if r["cohort"] == cohort and r["package"] == pkg]
assert len(row) == 1 and row[0]["points"] == n and row[0]["accelerators"] == Bv["accelerators_provisioned"]
ACC = acc_code[row[0]["accel_class"]]  # internal code, kept for the audit trail
# print the model's public name and the accelerator class by technology
DN = EP["display_names"]["value"]
ACC_TXT = DN["accelerator_classes"][row[0]["accel_class"]]["short"]
MODEL_TXT = DN["models"][row[0]["model"]]["public_name"]
def pool(part, which):
    m = re.search(which + r" (\d+)x(\d+)", part)
    return f"{m.group(1)}×{m.group(2)}"



W, H = 3.21, 3.10
fig = plt.figure(figsize=(W, H))
xs = list(range(n))
throughput = [p["sys_tps"] / 1e3 for p in P]
prefill = [pool(p["partition"], "prefill") for p in P]
decode = [pool(p["partition"], "decode") for p in P]
draft = [str(p["drafter_len"]) for p in P]
trays = [p["nodes_used"] for p in P]
acc_used = [PU_PTS[p["concurrency"]] for p in P]
layouts = list(zip(prefill, decode))
worker_changes = [i for i in range(1, n) if layouts[i] != layouts[i - 1]]
# the two capacities in use: all provisioned accelerators (blue band) and the smaller count (vermilion band)
HI, LO = sorted(set(acc_used), reverse=True)
assert HI == Bv["accelerators_provisioned"], (HI, Bv["accelerators_provisioned"])
states_by_capacity = {HI: [], LO: []}
for layout, used in zip(layouts, acc_used):
    if layout not in states_by_capacity[used]:
        states_by_capacity[used].append(layout)
# rows: the blue band's layouts on top (rows 6 to 4), the vermilion band's below (rows 3 to 1); the band
# geometry is drawn for three layouts per band, so that is asserted
assert len(states_by_capacity[HI]) == 3 and len(states_by_capacity[LO]) == 3, states_by_capacity
assert len(set(layouts)) == CH["partition_distinct"]
state_y = {}
for row_index, layout in enumerate(states_by_capacity[HI]):
    state_y[layout] = 6 - row_index
for row_index, layout in enumerate(states_by_capacity[LO]):
    state_y[layout] = 3 - row_index
state_rows = [state_y[layout] for layout in layouts]
assert len(worker_changes) == CH["partition_changes"], (len(worker_changes), CH["partition_changes"])
# band membership carries trays and accelerators used, so each capacity must map to one tray count
TRAYS_AT = {a: sorted({t for t, u in zip(trays, acc_used) if u == a}) for a in (HI, LO)}
assert all(len(v) == 1 for v in TRAYS_AT.values()), TRAYS_AT
COUNT_AT = {a: sum(1 for u in acc_used if u == a) for a in (HI, LO)}
# the adjacent-concurrency pair (192, 193) is located from the data, not typed
pair = [k for k in range(n - 1) if P[k + 1]["concurrency"] - P[k]["concurrency"] == 1]
assert len(pair) == 1
K = pair[0]

AX_X, AX_W = 0.76, 2.28
COL_IN = AX_W / n
A_Y, A_H = 2.27, 0.60
B_Y, B_H = 0.68, 1.14
D_Y, D_H = 0.40, 0.17
CHANGE = S.INK  # a change of setting is a dark vertical rule in both b and the drafter strip
RUN_IN = "#C3CAD3"  # run-in stubs one step darker than the row guides (#D8DEE6), far lighter than links
labels_a = []

ax_a = fig.add_axes([AX_X / W, A_Y / H, AX_W / W, A_H / H])
S.style_axes(ax_a, grid_axis="y", hide_spines=("top", "right"))
ax_a.set_xlim(-0.5, n - 0.5)
ax_a.set_ylim(-1.2, 28.8)  # spine sits 1.2 below zero so the v=1.6 marker clears it
ax_a.set_yticks([0, 10, 20])
ax_a.set_ylabel("System tok/s\n(thousands)", labelpad=4)
ax_a.set_xticks(xs)
ax_a.tick_params(axis="x", length=0, labelbottom=False)
MS = 4.3
for i, (value, used) in enumerate(zip(throughput, acc_used)):
    ax_a.vlines(i, 0, value, color=S.GRID, lw=0.45, zorder=1)
    color, marker, face = ((S.BLUE, "s", S.WHITE) if used == HI else
                           (S.VERMILION, "o", S.VERMILION))
    ax_a.plot(i, value, marker=marker, ms=MS, mfc=face, mec=color,
              mew=1.0, ls="none", zorder=3, gid="source-throughput")
# bracket over the adjacent pair, anchored 3 pt above the higher of the two markers
top = max(throughput[K], throughput[K + 1])
br = mtransforms.offset_copy(ax_a.transData, fig=fig, x=0, y=MS / 2 + 3.0, units="points")
br_foot = mtransforms.offset_copy(ax_a.transData, fig=fig, x=0, y=MS / 2 + 1.2, units="points")
ax_a.plot([K, K + 1], [top, top], color=S.SLATE, lw=0.6, transform=br, solid_capstyle="butt")
for k in (K, K + 1):
    ax_a.annotate("", xy=(k, top), xycoords=br_foot, xytext=(k, top), textcoords=br,
                  arrowprops={"arrowstyle": "-", "color": S.SLATE, "lw": 0.6,
                              "shrinkA": 0, "shrinkB": 0})
lab = mtransforms.offset_copy(ax_a.transData, fig=fig, x=0, y=MS / 2 + 4.6, units="points")
labels_a.append(ax_a.text(K + 0.5, top, "%d to %d:\n%d to %d acc." % (
    P[K]["concurrency"], P[K + 1]["concurrency"], acc_used[K], acc_used[K + 1]),
    ha="center", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED, linespacing=1.05,
    transform=lab, bbox=dict(boxstyle="square,pad=0.12", facecolor=S.WHITE, edgecolor="none")))

ax_b = fig.add_axes([AX_X / W, B_Y / H, AX_W / W, B_H / H], sharex=ax_a)
for sp in ("top", "right", "left", "bottom"):
    ax_b.spines[sp].set_visible(False)
ax_b.set_ylim(0.45, 6.55)
ax_b.set_yticks([])
ax_b.set_xticks(xs)
ax_b.tick_params(axis="x", length=0, labelbottom=False)
ax_b.axhspan(3.55, 6.50, facecolor=to_rgba(S.BLUE, 0.055), zorder=0)
ax_b.axhspan(0.50, 3.45, facecolor=to_rgba(S.VERMILION, 0.055), zorder=0)
for y in range(1, 7):
    ax_b.axhline(y, color="#D8DEE6", lw=0.5, zorder=1)
for x in xs:
    ax_b.axvline(x, color=S.GRID, lw=0.35, zorder=1)
ax_b.axhline(3.5, color=S.CONTEXT, lw=0.7, ls=(0, (4, 2)), zorder=2)
# unchanged layout: a gray link on its row; changed layout: thin gray run-in and a dark vertical jump
for i in range(1, n):
    y0, y1 = state_rows[i - 1], state_rows[i]
    boundary = i - 0.5
    if y0 == y1:
        ax_b.plot([i - 1, i], [y0, y1], color=S.SLATE, lw=1.2,
                  solid_capstyle="butt", zorder=3)
    else:
        ax_b.plot([i - 1, boundary], [y0, y0], color=RUN_IN, lw=0.5,
                  solid_capstyle="butt", zorder=3)
        ax_b.plot([boundary, boundary], [y0, y1], color=CHANGE, lw=0.9,
                  solid_capstyle="butt", zorder=3)
        ax_b.plot([boundary, i], [y1, y1], color=RUN_IN, lw=0.5,
                  solid_capstyle="butt", zorder=3)
for layout, y in state_y.items():
    matching = [(i, used) for i, (candidate, used) in
                enumerate(zip(layouts, acc_used)) if candidate == layout]
    used = matching[0][1]
    color, marker, face = ((S.BLUE, "s", S.WHITE) if used == HI else
                           (S.VERMILION, "o", S.VERMILION))
    for i, _ in matching:
        ax_b.plot(i, y, marker=marker, ms=4.5, mfc=face, mec=color,
                  mew=1.0, ls="none", zorder=5)
# opaque band tints, used as halos so the row guides stop short of the capacity labels
tint = lambda c: tuple(1 - 0.055 * (1 - v) for v in to_rgb(c))
# capacity labels in the empty top-right of the blue band and bottom-left of the vermilion band, inset 3 pt
inset = lambda dx, dy: mtransforms.offset_copy(ax_b.transData, fig=fig, x=dx, y=dy, units="points")
ax_b.text(n - 0.5, 6.50, "%d acc. · %d trays\n%d of %d points" % (HI, TRAYS_AT[HI][0], COUNT_AT[HI], n),
          ha="right", va="top", fontsize=S.FONT_TICK, fontweight="bold",
          color=S.BLUE, linespacing=1.05, zorder=6, transform=inset(-2.5, -3.0),
          path_effects=S.white_halo(2.4, tint(S.BLUE)))
ax_b.text(-0.5, 0.50, "%d acc. · %d trays\n%d of %d points" % (LO, TRAYS_AT[LO][0], COUNT_AT[LO], n),
          ha="left", va="bottom", fontsize=S.FONT_TICK, fontweight="bold",
          color=S.VERMILION, linespacing=1.05, zorder=6, transform=inset(2.5, 3.0),
          path_effects=S.white_halo(2.4, tint(S.VERMILION)))

ax_d = fig.add_axes([AX_X / W, D_Y / H, AX_W / W, D_H / H], sharex=ax_a)
for sp in ("top", "right", "left", "bottom"):
    ax_d.spines[sp].set_visible(False)
ax_d.set_ylim(0, 1)
ax_d.set_yticks([])
ax_d.set_xticks([])
start = 0
while start < n:
    end = start
    while end + 1 < n and draft[end + 1] == draft[start]:
        end += 1
    ax_d.add_patch(plt.Rectangle((start - 0.47, 0.06), end - start + 0.94, 0.88,
                                 facecolor=S.GRID, edgecolor="none", zorder=1))
    ax_d.text((start + end) / 2, 0.50, draft[start], ha="center", va="center",
              fontsize=S.FONT_TICK, color=S.INK, zorder=3)
    if start > 0:
        ax_d.plot([start - 0.5, start - 0.5], [0.06, 0.94],
                  color=CHANGE, lw=1.0, zorder=4)
    start = end + 1

# Worker-layout labels: right-aligned Prefill, one column of pipes, left-aligned Decode
fig.canvas.draw()
PX, PIPE, DX = 0.34, 0.39, 0.44
for layout, y in state_y.items():
    yfig = ax_b.transData.transform((0, y))[1] / (H * fig.dpi)
    pf, de = layout
    fig.text(PX / W, yfig, pf, ha="right", va="center", fontsize=S.FONT_TICK, color=S.INK)
    fig.text(PIPE / W, yfig, "|", ha="center", va="center", fontsize=S.FONT_TICK, color=S.MUTED)
    fig.text(DX / W, yfig, de, ha="left", va="center", fontsize=S.FONT_TICK, color=S.INK)
hy = (B_Y + B_H + 0.035) / H
fig.text(PX / W, hy, "Prefill", ha="right", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED)
fig.text(PIPE / W, hy, "|", ha="center", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED)
fig.text(DX / W, hy, "Decode", ha="left", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED)
fig.text(0.62 / W, (D_Y + D_H / 2) / H, "Drafter", ha="right", va="center",
         fontsize=S.FONT_TICK, color=S.INK)

TA = A_Y + A_H + 0.06
fig.text(0.08 / W, TA / H, "a", fontsize=S.FONT_PANEL_LETTER,
         fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(0.24 / W, TA / H, "Throughput · %s · %s · %s" % (Bv["submitter_label"], ACC_TXT, MODEL_TXT),
         fontsize=S.FONT_PANEL_TITLE, fontweight="bold", color=S.INK, ha="left", va="bottom")
TB = B_Y + B_H + 0.20
fig.text(0.08 / W, TB / H, "b", fontsize=S.FONT_PANEL_LETTER,
         fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(0.24 / W, TB / H, "Worker layout: %d changes in %d steps" % (len(worker_changes), n - 1),
         fontsize=S.FONT_PANEL_TITLE, fontweight="bold", color=S.INK, ha="left", va="bottom")
# concurrency labels on two tiers; every label has a tick up to the drafter strip
strip_bottom = D_Y + 0.06 * D_H
conc_labels = []
for i, p in enumerate(P):
    xfig = (AX_X + (i + 0.5) * COL_IN) / W
    yc = 0.29 if i % 2 == 0 else 0.183  # lower tier up 0.013 in, clear of the axis title
    conc_labels.append(fig.text(xfig, yc / H, f"{p['concurrency']:,}", ha="center", va="center",
                                fontsize=S.FONT_TICK, color=S.MUTED))
    fig.add_artist(plt.Line2D([xfig, xfig], [(yc + 0.07) / H, (strip_bottom - 0.012) / H],
                              transform=fig.transFigure, color=S.CONTEXT, lw=0.45))
x_title = fig.text((AX_X + AX_W / 2) / W, 0.012 / H,
         "Concurrency (sessions), evenly spaced", ha="center", va="bottom",
         fontsize=S.FONT_AXIS_LABEL, color=S.INK)

# no label in panel a may come within 1 pt of a throughput marker
fig.canvas.draw()
rend = fig.canvas.get_renderer()
r = (MS / 2 + 1.0) * fig.dpi / 72
for t in labels_a:
    bb = t.get_window_extent(rend)
    for i, v in enumerate(throughput):
        px, py = ax_a.transData.transform((i, v))
        assert not (bb.x0 - r <= px <= bb.x1 + r and bb.y0 - r <= py <= bb.y1 + r), (t.get_text(), i)

# text boxes (ascent to descent) of the axis title and the two concurrency tiers keep >= 1 pt between them
gap_pt = lambda lo, hi: (hi.y0 - lo.y1) / fig.dpi * 72
tb = x_title.get_window_extent(rend)
lower = [t.get_window_extent(rend) for t in conc_labels[1::2]]
upper = [t.get_window_extent(rend) for t in conc_labels[0::2]]
g1 = min(gap_pt(tb, b) for b in lower)
g2 = min(gap_pt(a, b) for a in lower for b in upper)
print("gaps pt: title-lower %.2f, lower-upper %.2f" % (g1, g2))
assert g1 >= 1.0 and g2 >= 1.0, (g1, g2)
fig.savefig(OUT + ".pdf", metadata={"CreationDate": None})
fig.savefig(OUT + ".png", dpi=300)
print("wrote", OUT + ".pdf", OUT + ".png")
PROV.write()

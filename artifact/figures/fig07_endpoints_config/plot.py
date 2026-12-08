#!/usr/bin/env python3
"""Figure 7 (Sec. V-B, paper label fig:endpoints-config): the declared configuration changes from load point
to load point along one Endpoints v1.0 curve. Page width (6.78 in), with one evenly spaced column per load point.

(a) System throughput (thousands of tokens/s) per load point, markers only, since each point is a separately
declared configuration; the exact value is printed above each point. Marker style encodes the accelerators in
use (pools_inuse fig7_curve_points): hollow blue square at the full provisioned count, filled vermilion circle
at the smaller count, keyed with the tray count and number of points. A bracket names the one step where
concurrency rises by one and the accelerators in use change.
(b) A ledger with one row per declared setting (prefill pool, decode pool, drafter length, accelerators used
with trays in use) and one cell per load point. Prefill and decode cells read workers x accelerators per worker
(workers are ranks; one group may hold several). A cell whose value differs from the point to its left is set
in bold, with an ink rule at its left edge; the accelerators-used row is tinted by count. Concurrency labels the columns.

Reads only results.json: findings-curves (fig6b_series, the drawn curve; e2_figb_curve, asserted to be the same
curve), pools_inuse (fig7_curve_points), and endpoints (table2_rows, only to name the curve's accelerator
class; display_names gives the printed model name and the accelerator class by technology). Computes nothing
new: throughput / 1e3 for the axis, the pool cell text parsed from the stored partition string, and the change
test between neighbors. The script asserts that no panel (a) label touches a marker or another label.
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

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
from matplotlib.colors import to_rgba  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator  # noqa: E402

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


W, H = 6.78, 2.66
fig = plt.figure(figsize=(W, H))
xs = list(range(n))
throughput = [p["sys_tps"] / 1e3 for p in P]
concurrency = [p["concurrency"] for p in P]
prefill = [pool(p["partition"], "prefill") for p in P]
decode = [pool(p["partition"], "decode") for p in P]
draft = [str(p["drafter_len"]) for p in P]
trays = [p["nodes_used"] for p in P]
acc_used = [PU_PTS[p["concurrency"]] for p in P]
# trays and accelerators used move together on this curve, so one row carries both
assert len(set(zip(trays, acc_used))) == len(set(acc_used)) == 2
FULL, PART = max(acc_used), min(acc_used)
assert FULL == Bv["accelerators_provisioned"]
capacity = ["%d (%d)" % (a, t) for a, t in zip(acc_used, trays)]
layouts = list(zip(prefill, decode))
worker_changes = [i for i in range(1, n) if layouts[i] != layouts[i - 1]]
pair = [k for k in range(n - 1) if concurrency[k + 1] - concurrency[k] == 1]
assert len(pair) == 1
K = pair[0]

L, Wplot = 0.96, 5.72
xlim = (-0.5, n - 0.5)
A_Y, A_H = 1.60, 0.74
M_Y, M_H = 0.38, 0.92
CAP_FILL = {FULL: to_rgba(S.BLUE, 0.10), PART: to_rgba(S.VERMILION, 0.34)}  # distinct in grayscale
MS = 4.3
labels_a = []
# panel-a labels sit on a tight white pad so the y gridlines stop at the text
PAD = dict(boxstyle="square,pad=0.1", facecolor=S.WHITE, edgecolor="none")


def style_of(used):
    return (S.BLUE, "s", S.WHITE) if used == FULL else (S.VERMILION, "o", S.VERMILION)


ax_top = fig.add_axes([L / W, A_Y / H, Wplot / W, A_H / H])
S.style_axes(ax_top, grid_axis="y", hide_spines=("top", "right"))
ax_top.set_xlim(*xlim)
ax_top.set_ylim(0, 32.5)  # the axis top encloses the highest value label (asserted below)
ax_top.set_yticks([0, 10, 20])
ax_top.set_ylabel("System tok/s\n(thousands)", labelpad=4)
ax_top.set_xticks(xs)
ax_top.tick_params(axis="x", length=0, labelbottom=False)
above = lambda dy: mtransforms.offset_copy(ax_top.transData, fig=fig, x=0, y=dy, units="points")
for i, (value, used) in enumerate(zip(throughput, acc_used)):
    color, marker, face = style_of(used)
    ax_top.vlines(i, 0, value, color=S.GRID, lw=0.45, zorder=1)
    ax_top.plot(i, value, marker=marker, ms=MS, mfc=face, mec=color,
                mew=1.0, ls="none", zorder=3)
    # exact value above each point: the page width leaves room for every label
    labels_a.append(ax_top.text(i, value, "%.1f" % value, ha="center", va="bottom",
                                fontsize=S.FONT_TICK, color=S.INK, transform=above(MS / 2 + 1.6),
                                clip_on=False, bbox=PAD))
# the one step where concurrency rises by one: bracket and note above its two value labels
top = max(throughput[K], throughput[K + 1])
BR = MS / 2 + 1.6 + 9.5
for k in (K, K + 1):
    ax_top.annotate("", xy=(k, top), xycoords=above(BR - 1.8), xytext=(k, top), textcoords=above(BR),
                    arrowprops={"arrowstyle": "-", "color": S.SLATE, "lw": 0.6, "shrinkA": 0, "shrinkB": 0})
ax_top.plot([K, K + 1], [top, top], color=S.SLATE, lw=0.6, transform=above(BR), solid_capstyle="butt")
labels_a.append(ax_top.text(K + 0.5, top, "%d to %d: %d to %d acc." % (
    concurrency[K], concurrency[K + 1], acc_used[K], acc_used[K + 1]),
    ha="center", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED, transform=above(BR + 1.6),
    bbox=PAD))

# ledger rows: the worker pair, then drafter, then capacity, separated by gaps
ROWS = [("Prefill", prefill, 0.0), ("Decode", decode, 1.0), ("Drafter", draft, 2.32),
        ("Acc. used (trays)", capacity, 3.64)]
ax_mat = fig.add_axes([L / W, M_Y / H, Wplot / W, M_H / H], sharex=ax_top)
for sp in ("top", "right", "left", "bottom"):
    ax_mat.spines[sp].set_visible(False)
ax_mat.set_xlim(*xlim)
ax_mat.set_ylim(4.10, -0.46)
ax_mat.set_yticks([])
ax_mat.set_xticks(xs)
ax_mat.tick_params(axis="x", length=0, labelbottom=False)
HALF = 0.41
for name, values, y in ROWS:
    ax_mat.text(-0.58, y, name, ha="right", va="center",
                fontsize=S.FONT_TICK, color=S.INK, clip_on=False)
    for i, value in enumerate(values):
        changed = i > 0 and value != values[i - 1]
        # fill carries one meaning only. Rows 1-3 are plain gray (a change is the ink rule
        # plus bold text); the capacity row mirrors the markers in lightness as well as hue: 48 is a
        # pale blue (like the hollow square), 32 a deeper vermilion (like the filled circle).
        fill = CAP_FILL[acc_used[i]] if name.startswith("Acc.") else S.GRID
        ax_mat.add_patch(plt.Rectangle((i - 0.47, y - HALF), 0.94, 2 * HALF,
                                       facecolor=fill, edgecolor="none", zorder=1))
        ax_mat.text(i, y, value, ha="center", va="center", fontsize=S.FONT_TICK,
                    fontweight="bold" if changed else "normal", color=S.INK, zorder=3)
# change rules at column boundaries: one rule spans both worker rows per layout change
for i in worker_changes:
    ax_mat.plot([i - 0.5, i - 0.5], [0.0 - HALF, 1.0 + HALF], color=S.INK, lw=1.1,
                solid_capstyle="butt", zorder=4)
for name, values, y in ROWS[2:]:
    for i in range(1, n):
        if values[i] != values[i - 1]:
            ax_mat.plot([i - 0.5, i - 0.5], [y - HALF, y + HALF], color=S.INK, lw=1.1,
                        solid_capstyle="butt", zorder=4)

TA = A_Y + A_H + 0.13
fig.text(0.08 / W, TA / H, "a", fontsize=S.FONT_PANEL_LETTER, fontweight="bold",
         color=S.INK, ha="left", va="bottom")
title_a = fig.text(0.24 / W, TA / H, "Throughput at each load point · %s · %s · %s" % (
    Bv["submitter_label"], ACC_TXT, MODEL_TXT),
    fontsize=S.FONT_PANEL_TITLE, fontweight="bold", color=S.INK, ha="left", va="bottom")
key = [Line2D([0], [0], marker=style_of(a)[1], ms=MS, mfc=style_of(a)[2], mec=style_of(a)[0],
              mew=1.0, ls="none", label="%d acc. (%d trays): %d of %d points" % (a, t, acc_used.count(a), n))
       for a, t in ((FULL, trays[acc_used.index(FULL)]), (PART, trays[acc_used.index(PART)]))]
key_leg = fig.legend(handles=key, loc="lower right", bbox_to_anchor=((L + Wplot) / W, (TA - 0.005) / H),
           ncol=2, frameon=False, fontsize=S.FONT_TICK, handlelength=0.9, handletextpad=0.35,
           columnspacing=1.2, borderaxespad=0, borderpad=0)
TB = M_Y + M_H + 0.07
fig.text(0.08 / W, TB / H, "b", fontsize=S.FONT_PANEL_LETTER, fontweight="bold",
         color=S.INK, ha="left", va="bottom")
fig.text(0.24 / W, TB / H, "Declared configuration: worker layout changes %d times in %d steps" % (
    len(worker_changes), n - 1),
    fontsize=S.FONT_PANEL_TITLE, fontweight="bold", color=S.INK, ha="left", va="bottom")
for i, p in enumerate(P):
    xfig = (L + (i + 0.5) * Wplot / n) / W
    fig.text(xfig, 0.23 / H, f"{p['concurrency']:,}", ha="center", va="center",
             fontsize=S.FONT_TICK, color=S.MUTED)
    fig.add_artist(plt.Line2D([xfig, xfig], [0.285 / H, 0.315 / H],
                              transform=fig.transFigure, color=S.CONTEXT, lw=0.45))
fig.text((L + Wplot / 2) / W, 0.02 / H,
         "Concurrency (sessions), evenly spaced",
         ha="center", va="bottom", fontsize=S.FONT_AXIS_LABEL, color=S.INK)

# no panel-a label may come within 1 pt of any throughput marker, or of another label
fig.canvas.draw()
rend = fig.canvas.get_renderer()
r = (MS / 2 + 1.0) * fig.dpi / 72
boxes = [t.get_window_extent(rend) for t in labels_a]
for t, bb in zip(labels_a, boxes):
    for i, v in enumerate(throughput):
        px, py = ax_top.transData.transform((i, v))
        assert not (bb.x0 - r <= px <= bb.x1 + r and bb.y0 - r <= py <= bb.y1 + r), (t.get_text(), i)
for a in range(len(boxes)):
    for b in range(a + 1, len(boxes)):
        assert not boxes[a].overlaps(boxes[b]), (labels_a[a].get_text(), labels_a[b].get_text())

# every value label stays inside the axis height; the key clears the panel title
ax_top_px = ax_top.get_window_extent(rend)
for t, bb in zip(labels_a, boxes):
    assert bb.y1 <= ax_top_px.y1 + 0.5, t.get_text()
assert key_leg.get_window_extent(rend).x0 - title_a.get_window_extent(rend).x1 >= 6 * fig.dpi / 72
fig.savefig(OUT + ".pdf", metadata={"CreationDate": None})
fig.savefig(OUT + ".png", dpi=300)
print("wrote", OUT + ".pdf", OUT + ".png")
PROV.write()

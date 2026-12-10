#!/usr/bin/env python3
"""Fig. 3 (Section II-A): bytes per token.

(a) Same-round per-accelerator throughput ratio of two accelerators with equal rated compute and TDP but
    higher HBM bandwidth and capacity, by workload class (lesson2 points_bvb, points_ss, class_tick_models).
    One row per class, drawn as horizontal dot strips on a ratio axis: best-vs-best cells filled, same-submitter
    cells hollow, each lane with its median tick, and a Med./n column at the right. The spec-sheet compute and
    bandwidth ratios are drawn as rules and the capacity ratio is printed beside them (rated_flops_ratio,
    rated_bw_ratio, capacity_ratio). The two high small-LLM best-vs-best cells, where no submitter ran both
    parts, are labeled "different submitters".
(b) Lowest named weight precision of Closed datacenter rows per round as horizontal 100% bars
    (prec_shares_pct, prec_totals), with the leading rounds whose public exports carry no precision field
    collapsed into one dashed row (early_rounds_without_precision); rounds without Closed datacenter rows are
    dropped (round_order, cdc_rows_by_round).

Reads only artifact/analyses/lesson2/results.json (written by analysis.py). Every printed number is computed
from it; no data value is typed here. Writes artifact/figures/fig03_bytes_per_token/fig3_bytes_per_token.{pdf,png}.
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

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
S.ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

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

W, H = 6.43, 2.45
fig = plt.figure(figsize=(W, H))
AX_A = [0.168, 0.165, 0.332, 0.625]   # panel a strip (figure fraction)
AX_B = [0.742, 0.165, 0.233, 0.625]   # panel b bars; right edge 0.975 leaves "100" a clear margin
axa = fig.add_axes(AX_A)
axb = fig.add_axes(AX_B)
col_a = {"large_llm": S.VERMILION, "small_llm": S.SLATE, "non_llm": S.BLUE}
DOT_S = 11.0                           # dot area (pt^2)
XLIM_A = (0.95, 1.63)


ROW_PAD, LANE_GAP, ROW_GAP, REF_GAP = 2.0, 1.2, 4.0, 9.0   # layout (pt)


SWARM_FALLBACKS = []   # stays empty: slots are unbounded, so every dot gets a free position


def lane_offsets(vals, dx_marker, dy_marker, first_sign):
    """Collision-aware vertical offsets (in pt) for a horizontal value-axis swarm. Points are placed in value
    order; each takes the first slot (0, then +-1, +-2, ... starting on first_sign) where its center is at least
    one marker ellipse away from every placed dot. No slot cap, so no dot lands on another."""
    vals = np.asarray(vals)
    order = np.argsort(vals, kind="stable")
    off = np.zeros(len(vals))
    placed = []
    slots = [0] + [k * sgn for k in range(1, 200) for sgn in (first_sign, -first_sign)]
    for i in order:
        for k in slots:
            oy = k * dy_marker
            if all(((vals[i] - px) / dx_marker) ** 2 + ((oy - py) / dy_marker) ** 2 >= 1.0 for px, py in placed):
                break
        off[i] = oy
        placed.append((vals[i], oy))
    return off


# Panel (a) y axis is in points (y carries no data). x data units per point:
PT_X = (XLIM_A[1] - XLIM_A[0]) / (AX_A[2] * W * 72.0)
PT_Y = 1.0
DOT_D = DOT_S ** 0.5                   # marker diameter (pt)
AXH_PT = AX_A[3] * H * 72.0            # panel (a) axes height (pt)

# ---------------- panel (a)
plot_points, lane_off = {}, {}
for c in classes:
    for name, pts in (("bvb", pb), ("ss", ps)):
        v = np.array([p["ratio"] for p in pts if p["cls"] == c])
        plot_points[(name, c)] = v.copy()
        # filled lanes grow upward first, hollow lanes downward first, so the two lanes of a row meet less
        lane_off[(name, c)] = lane_offsets(v, 0.9 * DOT_D * PT_X, 0.62 * DOT_D, +1 if name == "bvb" else -1)
ext = {k: (float(o.min()) - DOT_D / 2, float(o.max()) + DOT_D / 2) for k, o in lane_off.items()}
# stack rows bottom-up from the measured extents: hollow lane, LANE_GAP, filled lane, ROW_GAP, next row


def stack_rows(row_pad, row_gap, ref_gap):
    lane_y, row_lo, row_hi = {}, {}, {}
    yb = row_pad
    for c in classes[::-1]:
        row_lo[c] = yb
        lane_y[("ss", c)] = yb - ext[("ss", c)][0]
        lane_y[("bvb", c)] = lane_y[("ss", c)] + ext[("ss", c)][1] + LANE_GAP - ext[("bvb", c)][0]
        row_hi[c] = lane_y[("bvb", c)] + ext[("bvb", c)][1]
        yb = row_hi[c] + row_gap
    return lane_y, row_lo, row_hi, row_hi[classes[0]] + ref_gap


lane_y, row_lo, row_hi, REF_Y = stack_rows(ROW_PAD, ROW_GAP, REF_GAP)
slack = AXH_PT - (REF_Y + 5.0)
if slack > 0:   # spread spare height evenly over the gaps between and around rows
    lane_y, row_lo, row_hi, REF_Y = stack_rows(ROW_PAD + slack / 6, ROW_GAP + slack / 3, REF_GAP + slack / 6)
row_y = {c: (lane_y[("ss", c)] + lane_y[("bvb", c)]) / 2 for c in classes}
assert REF_Y + 5.0 <= AXH_PT, f"panel (a) needs {REF_Y + 5.0:.1f} pt, axes has {AXH_PT:.1f} pt"
YLIM_A = (0.0, AXH_PT)
for c in classes:
    for name, filled in (("bvb", True), ("ss", False)):
        v = plot_points[(name, c)]
        axa.scatter(v, lane_y[(name, c)] + lane_off[(name, c)], s=DOT_S, marker="o", lw=0.45 if filled else 0.85,
                    zorder=5, facecolor=col_a[c] if filled else S.WHITE, edgecolor=S.WHITE if filled else col_a[c])
        # median tick spans this lane's own swarm, so it never reaches into the neighbouring lane
        m = float(np.median(v))
        axa.plot([m, m], [lane_y[(name, c)] + ext[(name, c)][0], lane_y[(name, c)] + ext[(name, c)][1]],
                 color=S.INK, lw=S.LW_TRUNK, solid_capstyle="butt", zorder=6)

axa.axvspan(fl, bw, facecolor=S.GRID, alpha=0.55, zorder=0)
# the small-LLM best-vs-best dot within one dot width of the bandwidth rule: the rule breaks around it
y_sm = lane_y[("bvb", "small_llm")]
near = [(x, y_sm + o) for x, o in zip(plot_points[("bvb", "small_llm")], lane_off[("bvb", "small_llm")])
        if abs(x - bw) < DOT_D * PT_X]
for xref in (fl, bw):
    # drawn behind the dots and lighter; gaps where a dot sits on the rule
    cuts = sorted([(yd - DOT_D / 2 - 1.2, yd + DOT_D / 2 + 1.2) for _, yd in near]) if xref == bw else []
    y_from = 0.0
    for c0, c1 in cuts + [(REF_Y - 6.0, None)]:
        axa.plot([xref, xref], [y_from, c0], color=S.CONTEXT, lw=S.LW_REF, ls=(0, (4, 2)), alpha=0.8, zorder=1)
        y_from = c1
for lo_c, hi_c in zip(classes[1:], classes[:-1]):
    axa.axhline((row_hi[lo_c] + row_lo[hi_c]) / 2, color=S.GRID, lw=0.5, zorder=0)
axa.set_xlim(*XLIM_A)
axa.set_ylim(*YLIM_A)
axa.set_xticks([1.0, 1.2, 1.4, 1.6])
axa.set_xticklabels(["1.0×", "1.2×", "1.4×", "1.6×"])
axa.set_yticks([row_y[c] for c in classes])
axa.set_yticklabels([xlab[c] for c in classes])
axa.tick_params(axis="x", length=0, pad=3)
axa.tick_params(axis="y", length=0, pad=4)
S.style_axes(axa, grid_axis="x", hide_spines=("top", "right", "left"))
axa.set_xlabel("Per-accelerator throughput ratio (larger-memory / smaller part)", labelpad=3)
# direct labels on the two spec-sheet rules (ratios from results.json)
S.halo_text(axa, fl + 4 * PT_X, REF_Y, f"{fl:.2f}× compute", ha="left", va="center", fontsize=S.FONT_TICK,
            color=S.MUTED, halo_lw=1.2)
S.halo_text(axa, bw + 4 * PT_X, REF_Y, f"{bw:.2f}× HBM BW", ha="left", va="center", fontsize=S.FONT_TICK,
            color=S.MUTED, halo_lw=1.2)
# the larger part also has more HBM capacity (capacity_ratio from results.json); a second line
# directly above the bandwidth label (below it the large-LLM dots leave no room); no rule drawn for it
S.halo_text(axa, bw + 4 * PT_X, REF_Y + 1.15 * S.FONT_TICK * PT_Y, f"{cap:.2f}× HBM capacity", ha="left",
            va="center", fontsize=S.FONT_TICK, color=S.MUTED, halo_lw=1.2, clip_on=False)
# the two high small-LLM best-vs-best cells: no submitter ran both parts there (checked against points_ss)
sm_hi = sorted([p for p in pb if p["cls"] == "small_llm"], key=lambda p: p["ratio"])[-2:]
assert all(p["ratio"] > bw - 0.05 for p in sm_hi), "the two noted small-LLM cells are the high outliers"
assert not any((q["release"], q["model"]) == (p["release"], p["model"]) for p in sm_hi for q in ps), \
    "a within-submitter pair exists for a noted cell"
x_note = max((sm_hi[0]["ratio"] + sm_hi[1]["ratio"]) / 2, bw + 0.085)
# two short lines under the pair, right of the 1.43x rule, with a 0.5 pt leader up to each of the two dots
y_note_top = y_sm - (DOT_D / 2 + 4.5)
t_note = S.halo_text(axa, x_note, y_note_top, "different\nsubmitters", ha="center", va="top",
                     fontsize=S.FONT_TICK, color=S.SLATE, halo_lw=1.2, linespacing=1.0)
_bb = t_note.get_window_extent(renderer=fig.canvas.get_renderer()).transformed(axa.transData.inverted())
half_w = (_bb.x1 - _bb.x0) / 2
_bvb_sm = list(zip(plot_points[("bvb", "small_llm")], lane_off[("bvb", "small_llm")]))
for p in sm_hi:
    xd, od = next((x, o) for x, o in _bvb_sm if x == p["ratio"])
    x_end = min(max(xd, x_note - 0.8 * half_w), x_note + 0.8 * half_w)   # leader foot on the note's top edge
    axa.plot([x_end, xd], [y_note_top + 0.8, y_sm + od - DOT_D / 2 - 0.8], color=S.SLATE, lw=0.5, zorder=4)

large_bvb = np.median(plot_points[("bvb", "large_llm")])
large_ss = np.median(plot_points[("ss", "large_llm")])
TITLE_Y = 0.925
fig.text(0.016, TITLE_Y, "a", fontsize=S.FONT_PANEL_LETTER, fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(0.041, TITLE_Y, f"Large LLMs: {large_bvb:.2f}× median on the larger-memory part", fontsize=S.FONT_PANEL_TITLE,
         fontweight="bold", color=S.INK, ha="left", va="bottom")
key_a = [Line2D([], [], ls="", marker="o", ms=4, mfc=S.INK, mec=S.INK, label="Best vs. best"),
         Line2D([], [], ls="", marker="o", ms=4, mfc=S.WHITE, mec=S.INK, label="Within one submitter"),
         Line2D([], [], ls="", marker="|", ms=7.5, mew=S.LW_TRUNK, color=S.INK, label="Median")]
fig.legend(handles=key_a, loc="lower left", bbox_to_anchor=(0.035, 0.825), ncol=3, frameon=False,
           fontsize=S.FONT_LABEL, columnspacing=0.9, handletextpad=0.35, handlelength=1.0)

table_transform = blended_transform_factory(fig.transFigure, axa.transData)
X_MED, X_N = 0.585, 0.622              # right edges of the Med. and n columns (figure fraction)
for xfig, label in [(X_MED, "Med."), (X_N, "n")]:
    axa.text(xfig, REF_Y, label, transform=table_transform, ha="right", va="center", fontsize=S.FONT_TICK,
             color=S.MUTED)
# each row's two medians take that row's lane color (the dots' color), with one weight per row
median_colors = {("large_llm", "bvb"): S.VERMILION, ("large_llm", "ss"): S.VERMILION,
                 ("small_llm", "bvb"): S.MUTED, ("small_llm", "ss"): S.MUTED,
                 ("non_llm", "bvb"): S.BLUE, ("non_llm", "ss"): S.BLUE}
_r = fig.canvas.get_renderer()
glyph_rows = []
for c in classes:
    for name in ("bvb", "ss"):
        v = plot_points[(name, c)]
        lane = lane_y[(name, c)]
        t = axa.text(X_MED, lane, f"{np.median(v):.2f}×", transform=table_transform, ha="right", va="center",
                     fontsize=S.FONT_TICK, color=median_colors[(c, name)],
                     fontweight="bold" if c == "large_llm" else "normal")
        glyph_rows.append((fig.transFigure.inverted().transform(t.get_window_extent(renderer=_r))[0][0], lane, name))
        axa.text(X_N, lane, f"{len(v)}", transform=table_transform, ha="right", va="center",
                 fontsize=S.FONT_TICK, color=S.MUTED)
# a filled or hollow glyph before each median, in one aligned column, states which comparison the row is
x_glyph = min(x for x, _, _ in glyph_rows) - 5.0 / (W * 72.0)
for _, lane, name in glyph_rows:
    axa.plot([x_glyph], [lane], transform=table_transform, ls="", marker="o", ms=3.4,
             mfc=S.INK if name == "bvb" else S.WHITE, mec=S.INK, mew=0.7, clip_on=False, zorder=6)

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
# not printed (no sum is formed); the slot's N row says how many rounds it stands for.
assert hatched == rounds[:len(hatched)], "the not-recorded rounds are the leading rounds"
EARLY_SLOT = f"{hatched[0]} to\n{hatched[-1]}"
n_hatched = len(hatched)
rounds = [EARLY_SLOT] + [r for r in rounds if r not in hatched]
hatched = [EARLY_SLOT]

precision_order = ["4-bit", "8-bit", "16-bit", "32-bit", "unstated"]
P8 = tuple(0.24 * np.asarray(to_rgb(S.BLUE)) + 0.76 * np.asarray(to_rgb(S.WHITE)))
# 16-bit is the light CONTEXT gray, so it does not match 4-bit's luminance in grayscale.
# Every segment carries an edge of the same width (its own color, or blue for 8-bit), so all bars are one height.
palette = {"4-bit": (S.VERMILION, S.VERMILION),
           "8-bit": (P8, S.BLUE),
           "16-bit": (S.CONTEXT, S.CONTEXT),
           "32-bit": (S.INK, S.INK),
           "unstated": (S.GRID, S.CONTEXT)}
SEG_LW = 0.6
BAR_H = 0.62
ys = [0.0] + [1.40 + i for i in range(len(prec_rounds))]   # extra gap after the aggregated early row
axb.set_xlim(0, 100)
axb.set_ylim(-0.50, ys[-1] + 0.50)
axb.set_xticks([0, 25, 50, 75, 100])
axb.set_xticklabels(["0", "25", "50", "75", "100"])
axb.tick_params(axis="x", length=0, pad=3)
axb.set_yticks([])
axb.invert_yaxis()
S.style_axes(axb, grid_axis="x", hide_spines=("top", "right", "left"))
axb.set_xlabel("Closed datacenter results (%)", labelpad=3)

# row labels: round and N on the first line; the 4-bit share (the number the text cites) in red below
lab_t = blended_transform_factory(axb.transAxes, axb.transData)
LX = -0.035
axb.text(LX, ys[0] - 0.20, f"{hatched[0].split(' to')[0]}–{hatched[0].splitlines()[-1]}", transform=lab_t,
         ha="right", va="center", fontsize=S.FONT_TICK, color=S.INK)
axb.text(LX, ys[0] + 0.22, f"{n_hatched} rounds", transform=lab_t, ha="right", va="center",
         fontsize=S.FONT_TICK, color=S.MUTED)
for y, r in zip(ys[1:], prec_rounds):
    axb.text(LX, y - 0.20, f"{r}  N={totals[r]}", transform=lab_t, ha="right", va="center",
             fontsize=S.FONT_TICK, color=S.INK)
    axb.text(LX, y + 0.22, f"4-bit {shares[r]['4-bit']:.1f}%", transform=lab_t, ha="right", va="center",
             fontsize=S.FONT_TICK, color=S.VERMILION, fontweight="bold" if r == prec_rounds[-1] else "normal")

axb.barh(ys[0], 100, height=BAR_H, facecolor=S.GRID, edgecolor=S.CONTEXT, lw=0.5, ls="--", zorder=2)
axb.text(50, ys[0], "precision not in public exports", ha="center", va="center", fontsize=S.FONT_TICK,
         color=S.MUTED, zorder=4)
plotted_shares = {}
for yi, r in zip(ys[1:], prec_rounds):
    base = 0.0
    for k in precision_order:
        h = float(shares[r].get(k, 0.0))
        plotted_shares[(r, k)] = h
        if h > 0:
            face, edge = palette[k]
            # 8-bit draws above its neighbours, so its blue edge is not hidden by the 16-bit segment
            axb.barh(yi, h, left=base, height=BAR_H, color=face, edgecolor=edge, lw=SEG_LW,
                     zorder=3.5 if k == "8-bit" else 3)
        base += h

fig.text(0.665, TITLE_Y, "b", fontsize=S.FONT_PANEL_LETTER, fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(0.690, TITLE_Y, f"4-bit rose from {shares[prec_rounds[0]]['4-bit']:.1f}% to "
         f"{shares[prec_rounds[-1]]['4-bit']:.1f}%", fontsize=S.FONT_PANEL_TITLE,
         fontweight="bold", color=S.INK, ha="left", va="bottom")
precision_handles = [Patch(facecolor=palette[k][0], edgecolor=palette[k][1], lw=SEG_LW, label=k)
                     for k in precision_order]
fig.legend(handles=precision_handles, loc="lower left", bbox_to_anchor=(0.665, 0.825), ncol=5, frameon=False,
           fontsize=S.FONT_TICK, handlelength=0.8, handletextpad=0.4, columnspacing=0.5)

for c in classes:
    for name, pts in (("bvb", pb), ("ss", ps)):
        expected = np.asarray([p["ratio"] for p in pts if p["cls"] == c])
        np.testing.assert_array_equal(plot_points[(name, c)], expected)
for r in prec_rounds:
    for k in precision_order:
        expected = np.asarray([float(shares[r].get(k, 0.0))])
        np.testing.assert_array_equal(np.asarray([plotted_shares[(r, k)]]), expected)
print(f"swarm fallbacks: {len(SWARM_FALLBACKS)}")
print("data check: six panel (a) point arrays and all recorded precision shares match results.json: PASS")

for ext in ("pdf", "png"):
    fig.savefig(os.path.join(HERE, f"fig3_bytes_per_token.{ext}"), dpi=300)
print("wrote artifact/figures/fig03_bytes_per_token/fig3_bytes_per_token.{pdf,png}")
PROV.write()

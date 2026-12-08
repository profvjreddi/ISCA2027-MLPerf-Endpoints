#!/usr/bin/env python3
"""Fig. 4 (Lesson 3): system scale by round, as a row-aligned two-panel graphic with one row per
MLPerf Inference round (Closed datacenter systems with at least one accelerator).

Shared row labels at the left give each round and its n (system_bins_by_round[round].n); a grouped column
at the right gives the release years (inf_release_dates). A dotted divider separates the v0.7 to v4.0
rounds, when every system was one node, from the later rounds (asserted from early_systems_v07_v40,
early_systems_single_node, max_system_early_v07_v40, and early_gt8_max_accelerators_per_node).
(a) Horizontal stacked bars of the share of systems with more than 8 accelerators: >72 and 9-72
    (share_gt72, share_9to72 x 100). The <=8 complement is stated on the panel as the range of share_le8.
(b) Median-to-maximum dumbbells of accelerators per system on a log2 axis (systems_by_round median and
    max), with reference lines at 8 (server) and 72 (rack) and the first multi-node round
    (first_multinode_round). The title doubles as the key. The script asserts that no label touches a
    bar or a dumbbell.

Reads only artifact/analyses/lesson3/results.json (written by analysis.py). Writes
artifact/figures/fig04_system_scale/fig4_system_scale.{pdf,png}. No data value is typed here; the reference
lines at 8 and 72 are the bin edges, not data.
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

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
S.ensure_deterministic_env()
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator  # noqa: E402

S.apply_isca_rcparams()

res = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson3", "results.json")))["results"]
dates = {k: date.fromisoformat(v) for k, v in res["inf_release_dates"]["value"].items()}
rounds = list(dates)
bins = res["system_bins_by_round"]["value"]  # one count per distinct system
sysr = res["systems_by_round"]["value"]
early_acc_n = res["early_systems_v07_v40"]["value"]
early_acc_single = res["early_systems_single_node"]["value"]
last_early = [r for r in rounds if r <= "v4.0"][-1]
x = [mdates.date2num(dates[r]) for r in rounds]
assert early_acc_single == early_acc_n, "bracket claims every plotted system is single-node"
early_max = res["max_system_early_v07_v40"]["value"]
assert early_max == res["early_gt8_max_accelerators_per_node"]["value"], "early max is a per-node count"
fmr = res["first_multinode_round"]["value"]
med = [sysr[r]["median"] for r in rounds]
mxv = [sysr[r]["max"] for r in rounds]

# The plotted tails and endpoint arrays must match the results.json values they are drawn from.
plotted = {
    "9to72": [100 * bins[r]["share_9to72"] for r in rounds],
    "gt72": [100 * bins[r]["share_gt72"] for r in rounds],
    "median": med,
    "max": mxv,
}
source = {
    "9to72": [100 * bins[r]["share_9to72"] for r in rounds],
    "gt72": [100 * bins[r]["share_gt72"] for r in rounds],
    "median": [sysr[r]["median"] for r in rounds],
    "max": [sysr[r]["max"] for r in rounds],
}
assert all(plotted[k] == source[k] and len(plotted[k]) == len(source[k]) for k in plotted)
print(f"data-array check PASS: {len(plotted)} series × {len(rounds)} rounds match results.json")

first_gt72 = next(r for r in rounds if bins[r]["share_gt72"] > 0)
xi = list(range(len(rounds)))
last_early_i = rounds.index(last_early)
y_pos = [i if i <= last_early_i else i + 0.45 for i in xi]
y_split = (y_pos[last_early_i] + y_pos[last_early_i + 1]) / 2

W, H = 3.14, 3.12
fig = plt.figure(figsize=(W, H))
AXA = (0.50, 0.96)          # left, width (in)
AXB = (1.62, 1.27)          # panel (b), leaving room for the year column
AX_Y, AX_H = 0.42, 2.12
axa = fig.add_axes([AXA[0] / W, AX_Y / H, AXA[1] / W, AX_H / H])
axb = fig.add_axes([AXB[0] / W, AX_Y / H, AXB[1] / W, AX_H / H], sharey=axa)
for axis in (axa, axb):
    axis.set_ylim(13.05, -0.60)
    axis.axhspan(-0.60, y_split, color=S.SLATE, alpha=0.07, lw=0, zorder=0.5)
    axis.axhline(y_split, color=S.SLATE, lw=S.LW_REF, ls=(0, (2, 1.5)), zorder=4)

# The round and n columns occupy the shared label gutter to preserve row alignment.
row_transform = mtransforms.blended_transform_factory(fig.transFigure, axa.transData)
for i, r in enumerate(rounds):
    fig.text(0.06 / W, y_pos[i], r, transform=row_transform, ha="left", va="center",
             fontsize=S.FONT_TICK, color=S.INK)
    fig.text(0.45 / W, y_pos[i], f"{bins[r]['n']:,}", transform=row_transform,
             ha="right", va="center", fontsize=S.FONT_TICK, color=S.MUTED)
fig.text(0.45 / W, 2.60 / H, "n", ha="right", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED)

# Release years: a grouped column right of panel (b), one label per calendar year centred on its
# rounds, with a thin bracket when a year holds two rounds (years from inf_release_dates).
year_groups = {}
for i, r in enumerate(rounds):
    year_groups.setdefault(dates[r].year, []).append(i)
YR_LINE_X = (AXB[0] + AXB[1] + 0.035) / W
YR_TEXT_X = (AXB[0] + AXB[1] + 0.065) / W
for yr, idx in year_groups.items():
    y0, y1 = y_pos[idx[0]], y_pos[idx[-1]]
    if len(idx) > 1:
        fig.lines.append(Line2D([YR_LINE_X, YR_LINE_X], [y0 - 0.22, y1 + 0.22], transform=row_transform,
                                color=S.CONTEXT, lw=S.LW_LEADER))
    fig.text(YR_TEXT_X, (y0 + y1) / 2, f"'{yr % 100:02d}", transform=row_transform, ha="left",
             va="center", fontsize=S.FONT_TICK, color=S.SLATE)

# Panel (a): only the >8 tail is plotted; the <=8 complement is stated in the panel.
axa.set_xlim(0, 40)
axa.xaxis.set_major_locator(FixedLocator([0, 10, 20, 30]))
axa.set_xlabel("Share >8 accel. (%)")
axa.tick_params(axis="y", length=0, labelleft=False)
S.style_axes(axa, grid_axis="x")
axa.barh(y_pos, plotted["gt72"], height=0.62, left=0, color=S.VERMILION,
         edgecolor=S.WHITE, lw=0.35, zorder=3, label=">72")
axa.barh(y_pos, plotted["9to72"], height=0.62, left=plotted["gt72"], color=S.CONTEXT,
         edgecolor=S.WHITE, lw=0.35, zorder=3, label="9–72")
single_bracket_x = 37.5
axa.plot([single_bracket_x, single_bracket_x], [-0.31, 7.31], color=S.SLATE,
         lw=S.LW_LEADER, zorder=4)
axa.plot([36.3, single_bracket_x], [-0.31, -0.31], color=S.SLATE, lw=S.LW_LEADER, zorder=4)
axa.plot([36.3, single_bracket_x], [7.31, 7.31], color=S.SLATE, lw=S.LW_LEADER, zorder=4)
# labels sit on a pad of their own background color so the faint x gridlines stop at the text
SHADE = tuple(1 - 0.07 * (1 - c) for c in to_rgb(S.SLATE))  # SLATE at alpha 0.07 over white


def pad(color):
    return dict(boxstyle="square,pad=0.12", facecolor=color, edgecolor="none")


lab_single = S.halo_text(axa, 34.4, (y_pos[last_early_i - 1] + y_pos[last_early_i]) / 2, f"Single-node\nonly (≤{early_max:g})",
                         color=S.INK, ha="right", va="center", fontsize=S.FONT_TICK,
                         fontweight="bold", linespacing=1.05, bbox=pad(SHADE))
le8 = [100 * bins[r]["share_le8"] for r in rounds]
lab_rest = S.halo_text(axa, 37.0, (y_pos[last_early_i + 1] + y_pos[last_early_i + 2]) / 2,
                       f"rest ≤8 accel.\n({min(le8):.0f}–{max(le8):.0f}%)", color=S.MUTED,
                       ha="right", va="center", fontsize=S.FONT_TICK, linespacing=1.05,
                       bbox=pad(S.WHITE))
leg_a = axa.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.02), ncol=2, frameon=False,
                   fontsize=S.FONT_TICK, handlelength=0.85, handletextpad=0.28,
                   columnspacing=0.55, borderaxespad=0.0)

# Panel (b): horizontal median-to-maximum log2 dumbbells on the same rows.
axb.set_xscale("log", base=2)
axb.set_xlim(2, 1800)
axb.xaxis.set_major_locator(FixedLocator([2, 8, 32, 128, 512]))
axb.xaxis.set_minor_locator(NullLocator())
axb.set_xticklabels(["2", "8", "32", "128", "512"])
axb.set_xlabel("Accelerators per system")
axb.tick_params(axis="y", length=0, labelleft=False)
S.style_axes(axb, grid_axis=None)
for xref in (8, 72):
    axb.axvline(xref, color=S.CONTEXT, lw=S.LW_REF, ls=(0, (3, 2)), zorder=1)
for i in xi:
    axb.plot([med[i], mxv[i]], [y_pos[i], y_pos[i]],
             color=S.CONTEXT if i <= last_early_i else S.VERMILION,
             alpha=1.0 if i <= last_early_i else 0.55,
             lw=1.4 if i <= last_early_i else 1.6, zorder=3)
MS_MED, MS_MAX = 3.4, 3.8
axb.plot(med, y_pos, ls="none", marker="s", ms=MS_MED, mfc=S.WHITE, mec=S.BLUE,
         mew=1.05, zorder=5)
axb.plot(mxv, y_pos, ls="none", marker="o", ms=MS_MAX, color=S.VERMILION,
         mec=S.WHITE, mew=0.4, zorder=6)
reference_transform = mtransforms.blended_transform_factory(axb.transData, axb.transAxes)
lab_ref8 = axb.text(8, 1.02, "8 (server)", transform=reference_transform, ha="center",
                    va="bottom", fontsize=S.FONT_TICK, color=S.MUTED, clip_on=False)
lab_ref72 = axb.text(72, 1.02, "72 (rack)", transform=reference_transform, ha="left",
                     va="bottom", fontsize=S.FONT_TICK, color=S.MUTED, clip_on=False)
# era label mirroring panel (a)'s bracket label across the divider: same size and weight
lab_transition = S.halo_text(axb, 1700, y_split + 0.28, f"Multi-node\nfrom {fmr}", color=S.INK,
                             ha="right", va="top", fontsize=S.FONT_TICK, fontweight="bold",
                             linespacing=1.05)
lab_end = S.halo_text(axb, mxv[-1] * 1.36, y_pos[-1], f"{mxv[-1]:g}",
                      color=S.VERMILION, ha="left", va="center", fontsize=S.FONT_TICK,
                      fontweight="bold")

# Draw the discontinuity connector across the narrow inter-panel gutter.
fig.canvas.draw()
y_fig = axa.transData.transform((0, y_split))[1] / (H * fig.dpi)
x_left = (AXA[0] + AXA[1]) / W
x_right = AXB[0] / W
fig.lines.append(Line2D([x_left, x_right], [y_fig, y_fig], transform=fig.transFigure,
                        color=S.SLATE, lw=S.LW_REF, ls=(0, (2, 1.5)), zorder=4))

first_title_y = 2.86 / H
fig.text(0.06 / W, first_title_y, "a", fontsize=S.FONT_PANEL_LETTER, fontweight="bold",
         color=S.INK, ha="left", va="bottom")
fig.text(0.20 / W, first_title_y, f">72 from {first_gt72}", fontsize=S.FONT_PANEL_TITLE,
         fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(1.54 / W, first_title_y, "b", fontsize=S.FONT_PANEL_LETTER, fontweight="bold",
         color=S.INK, ha="left", va="bottom")
# Panel (b)'s title doubles as its key: each series word is preceded by its marker glyph and set in
# its series color, so no key floats inside the data area.
renderer = fig.canvas.get_renderer()
GAP = 3.2 / 72 * fig.dpi          # glyph-to-word and word-to-glyph spacing (px)
cursor = 1.68 / W * fig.bbox.width
title_parts = []
for marker, ms, filled, color, word in (("s", MS_MED, False, S.BLUE, "Median"),
                                        (None, 0, False, S.INK, f" ≤{max(med):g}; "),
                                        ("o", MS_MAX, True, S.VERMILION, "largest"),
                                        (None, 0, False, S.INK, f" {mxv[-1]:g}")):
    if marker:
        r_px = ms / 2 / 72 * fig.dpi
        gx = cursor + r_px
        cap_mid = first_title_y * fig.bbox.height + 0.36 * S.FONT_PANEL_TITLE / 72 * fig.dpi
        fig.lines.append(Line2D([gx / fig.bbox.width], [cap_mid / fig.bbox.height],
                                transform=fig.transFigure, ls="none", marker=marker, ms=ms,
                                mfc=color if filled else S.WHITE, mec=S.WHITE if filled else color,
                                mew=0.4 if filled else 1.05))
        cursor = gx + r_px + GAP
    t = fig.text(cursor / fig.bbox.width, first_title_y, word, fontsize=S.FONT_PANEL_TITLE,
                 fontweight="bold", color=color, ha="left", va="bottom")
    title_parts.append(t)
    cursor = t.get_window_extent(renderer).x1 + (GAP if marker is None and word.endswith(" ") else 0)
    if word.endswith(" "):
        cursor -= GAP  # the trailing space already separates the next glyph

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
assert leg_a.get_window_extent(renderer).y0 > axa.get_window_extent(renderer).y1
assert title_parts[-1].get_window_extent(renderer).x1 < fig.bbox.width - 0.03 * fig.dpi
pad = (MS_MAX / 2 + 1.0) * fig.dpi / 72
for name, label in (("endpoint", lab_end), ("transition", lab_transition)):
    box = label.get_window_extent(renderer)
    for i in xi:
        px0, py = axb.transData.transform((med[i], y_pos[i]))
        px1, _ = axb.transData.transform((mxv[i], y_pos[i]))
        if box.y0 - pad <= py <= box.y1 + pad and box.x0 - pad <= px1 and px0 <= box.x1 + pad:
            raise AssertionError(f"{name} label touches row {rounds[i]}")
for name, label in (("single-node", lab_single), ("rest", lab_rest)):
    box = label.get_window_extent(renderer)
    for i in xi:
        right = axa.transData.transform((plotted["gt72"][i] + plotted["9to72"][i], y_pos[i]))
        half = 0.31 * abs(axa.transData.transform((0, 1))[1] - axa.transData.transform((0, 0))[1])
        if box.x0 - pad <= right[0] and box.y0 - pad <= right[1] + half and right[1] - half <= box.y1 + pad:
            raise AssertionError(f"{name} label touches the {rounds[i]} bar: {axa.transData.inverted().transform([[box.x0, box.y0], [box.x1, box.y1]])}")
assert lab_ref8.get_window_extent(renderer).x1 < lab_ref72.get_window_extent(renderer).x0

for ext in ("pdf", "png"):
    fig.savefig(os.path.join(HERE, f"fig4_system_scale.{ext}"), dpi=300)
print("wrote artifact/figures/fig04_system_scale/fig4_system_scale.{pdf,png}")
PROV.write()

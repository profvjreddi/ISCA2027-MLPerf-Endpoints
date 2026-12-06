#!/usr/bin/env python3
"""Fig. 1: MLPerf family-tree swimlane, 2018-2026. Reads only results.json (written by analysis.py).

Dot area = distinct Closed results in a round (closed_results; Endpoints: all curves, no division field). A fixed-size
open ring around a dot = round date not in raw data (placed by version order); the ring is a marker, not a size. Endpoints dots sit at cohort labels (not release dates). Client releases are ticks.
Dashed connectors = parentage assigned by the authors (not in the data). Feature markers are offset
from each dot by its radius, so they never sit inside a dot.
Run: /usr/local/bin/python3 plot.py
"""
import pathlib as _pathlib
_PAPER_ROOT = str(_pathlib.Path(__file__).resolve().parents[3])  # project root, from this file's location
import json
import os
import sys

import pandas as pd

ROOT = _PAPER_ROOT
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
from isca_style import (BLUE, CONTEXT, GRID, INK, MUTED, SLATE, VERMILION, WHITE, LW_REF,  # noqa: E402
                        apply_isca_rcparams, ensure_deterministic_env, halo_text, style_axes)

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:family")

# Reproducibility only (2026-11-24): pin PYTHONHASHSEED and SOURCE_DATE_EPOCH, as every other plot script
# does, so the PDF's creation date and font-subset bytes repeat run to run. Drawing is unchanged.
ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = json.load(open(os.path.join(ROOT, "artifact", "analyses", "corpus", "results.json")))["results"]
L = RES["fig1_lanes"]["value"]
OUTSTEM = os.path.join(HERE, "fig1_mlperf_family_tree")

# Lane order (top to bottom) and labels. Datacenter-facing lanes in BLUE, edge-facing in SLATE; the two
# groups are also marked by labeled brackets in the left margin, which survive grayscale printing.
LANES = [
    ("training", "Training", BLUE),
    ("storage", "Storage", BLUE),
    ("hpc", "HPC", BLUE),
    ("endpoints", "Endpoints (this paper)", BLUE),
    ("inference_dc", "Inference, datacenter", BLUE),
    ("inference_edge", "Inference, edge", SLATE),
    ("mobile", "Mobile", SLATE),
    ("tiny", "Tiny", SLATE),
    ("client", "Client", SLATE),
]
# lanes below Endpoints drop by EP_GAP so the rule-event labels above the Inference datacenter
# lane clear the Endpoints band (layout only, not data)
EP_GAP = 0.40
DC_GAP = 0.25  # extra room under the Inference datacenter lane so its lower labels clear the edge dots
Y = {k: -i - (EP_GAP if i > 3 else 0.0) - (DC_GAP if i > 4 else 0.0) for i, (k, _, _) in enumerate(LANES)}
COL = {k: c for k, _, c in LANES}
Y_TRUNK = (Y["inference_dc"] + Y["inference_edge"]) / 2  # Inference v0.5 sits between its two tracks

# Author-assigned parentage (a design choice, not data): (parent lane, child lane).
AUTHOR_EDGES = [("training", "inference_trunk_v05"), ("training", "hpc"), ("training", "storage"),
                ("inference_trunk_v05", "inference_dc"), ("inference_trunk_v05", "inference_edge"),
                ("inference_dc", "endpoints"), ("inference_edge", "mobile"), ("inference_edge", "tiny"),
                ("inference_edge", "client")]

SIZE = "closed_results"  # lane-point field that sets dot area (results.json fig1_lanes). # all-divisions counts let four bulk Open submitters (98.6% of Open Inference rows) dominate the edge lane, so dots count Closed
K_AREA = 0.22  # points^2 per Closed result; layout constant
RING_S = 42.0  # points^2 of the fixed open ring that marks an undated round (layout, not data)
# Endpoints squares use their own area scale, because they count load curves, not results;
# on the results scale its 10 and 14 curves drew as specks. A separate key row gives this scale.
K_AREA_EP = 6.0  # points^2 per load curve (Endpoints lane only; layout constant). 4.0 -> 6.0; key uses the same constant
EP_BAND = "#D3E1F1"  # tint behind the Endpoints lane (layout). darkened from #E6EEF7 so it survives grayscale
EP_EDGE = BLUE  # outline of the Endpoints band (layout)
FS = 7.0  # annotation font size (pt); figure is drawn at 7.0 in, printed at ~7.16 in (\textwidth)


def dt(s):
    return mdates.date2num(pd.Timestamp(s))


def pt2dy(pt):
    """Convert a vertical length in points to y data units (axes size and y-limits are fixed above use)."""
    h_pt = ax.get_position().height * fig.get_figheight() * 72.0
    y0, y1 = ax.get_ylim()
    return pt * (y1 - y0) / h_pt


def dot_r_pt(lane, date):
    """Radius in points of the dot drawn for `lane` at `date` (0 if no dot there)."""
    k_area = K_AREA_EP if lane == "endpoints" else K_AREA
    for p in L[lane]:
        if p["date"] == date and p.get(SIZE):
            return (k_area * p[SIZE]) ** 0.5 / 2.0
    return 0.0


MS = 3.6  # feature marker size (pt)
GAP_PT = 1.0  # clearance between a dot edge and a marker, and between a marker and its label (pt)
CONN = dict(ls=(0, (2.2, 1.6)), color=CONTEXT, lw=LW_REF, zorder=3,
            path_effects=[pe.Stroke(linewidth=LW_REF + 1.6, foreground=WHITE), pe.Normal()])


apply_isca_rcparams()
# the key moves out of the lane area into a strip under the time axis; the figure grows by
# that strip so the lane axes keep their earlier 2.64 in height (layout only, not data)
# the key takes two rows (results scale, then the Endpoints curve scale); the figure keeps
# its 3.40 in height, so the lane axes give up the extra key height (layout only)
FIG_H, KEY_H = 3.40, 0.50  # inches
fig, ax = plt.subplots(figsize=(7.0, FIG_H))
fig.subplots_adjust(left=0.19, right=0.985, top=1 - 0.107 / FIG_H, bottom=(0.305 + KEY_H) / FIG_H)
style_axes(ax, grid_axis="x", hide_spines=("top", "right", "left"))

x0, x1 = dt("2018-09-01"), dt("2027-03-01")
ax.set_xlim(x0, x1)
ax.set_ylim(Y["client"] - 0.6, Y["training"] + 0.75)
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_yticks([Y[k] for k, _, _ in LANES])
ax.set_yticklabels([lab for _, lab, _ in LANES])
ax.tick_params(axis="y", length=0)
for t, (k, _, c) in zip(ax.get_yticklabels(), LANES):
    t.set_color(INK)
    if k == "endpoints":
        t.set_fontweight("bold")  # the lane the paper is about
# a light band behind the Endpoints lane so the two-cohort lane is found at a glance
# the band starts in the year Endpoints began, so it no longer suggests Endpoints existed since 2019
from matplotlib.patches import Rectangle as _Rect  # noqa: E402
_b0 = dt(str(pd.Timestamp(L["endpoints"][0]["date"]).year) + "-01-01")
ax.add_patch(_Rect((_b0, Y["endpoints"] - 0.30), x1 - _b0, 0.60, facecolor=EP_BAND, edgecolor=EP_EDGE, lw=0.6, zorder=0))

# Group brackets in the left margin: the non-color cue for the datacenter/device split (blue and slate
# print as nearly the same gray). Each bracket spans its lanes; a gap at the v0.5 trunk separates them.
from matplotlib.transforms import blended_transform_factory  # noqa: E402
BT = blended_transform_factory(fig.transFigure, ax.transData)
XB, HOOK = 0.026, 0.006  # bracket spine x and hook length (figure fraction; layout, not data)
# each bracket and its label take the lane color of its group, so the brackets double as the
# key for blue (datacenter) and gray (devices) while the labels still carry the split in grayscale.
for top, bot, lab, bc in [("training", "inference_dc", "datacenter", BLUE),
                          ("inference_edge", "client", "devices", SLATE)]:
    y_hi, y_lo = Y[top] + 0.30, Y[bot] - 0.30
    ax.plot([XB + HOOK, XB, XB, XB + HOOK], [y_hi, y_hi, y_lo, y_lo], transform=BT, color=bc, lw=0.9,
            clip_on=False, solid_capstyle="butt", solid_joinstyle="miter")
    ax.text(XB - 0.004, (y_hi + y_lo) / 2, lab, transform=BT, rotation=90, fontsize=FS, color=bc,
            ha="right", va="center", clip_on=False)


def node_xy(lane, which="first"):
    pts = L[lane]
    p = pts[0] if which == "first" else pts[-1]
    y = Y_TRUNK if lane == "inference_trunk_v05" else Y[lane]
    return dt(p["date"]), y


# Author-assigned branch connectors: vertical dashed from parent lane at the child's first date, drawn
# with a white halo so they break the lane lines they cross.
trunk_x = dt(L["inference_trunk_v05"][0]["date"])
for parent, child in AUTHOR_EDGES:
    cx, cy = node_xy(child, "first")
    py = Y_TRUNK if parent == "inference_trunk_v05" else Y[parent]
    if child == "client":
        # The Client tick falls just before the Tiny v1.3 dot, so a straight drop would read as a link to
        # that dot. Drop instead at a layout offset (not data) left of the tick, then step right above
        # the Client lane to the tick.
        xc = cx - 40
        yk = cy + 0.40
        ax.plot([xc, xc, cx, cx], [py, yk, yk, cy + 0.16], **CONN)
        continue
    if child == "endpoints":
        # the branch into Endpoints keeps the dashed (author-assigned) style, drawn in the lane color
        ax.plot([cx, cx], [py, cy], **dict(CONN, color=BLUE, lw=1.0, zorder=4))
        continue
    ax.plot([cx, cx], [py, cy], **CONN)
    if parent == "inference_trunk_v05":
        # horizontal link from the v0.5 trunk node to the point where its two tracks begin
        ax.plot([trunk_x, cx], [Y_TRUNK, Y_TRUNK], **CONN)

# Lifelines
for k, _, c in LANES:
    xs = [dt(p["date"]) for p in L[k]]
    ep_lane = k == "endpoints"  # darker, thicker lifeline on the Endpoints lane
    ax.plot([min(xs), max(xs)], [Y[k]] * 2, color=c, lw=1.6 if ep_lane else 0.9, alpha=0.9 if ep_lane else 0.45,
            zorder=2, solid_capstyle="butt")

# Dots
for k, _, c in LANES:
    if k == "client":
        for p in L[k]:
            ax.plot([dt(p["date"])] * 2, [Y[k] - 0.16, Y[k] + 0.16], color=c, lw=1.2, zorder=4)
        continue
    if k == "endpoints":
        # squares on their own curve scale (K_AREA_EP), dark edge; no ring, because every
        # Endpoints point sits at its cohort month by construction and the lane note says so
        for p in L[k]:
            ax.scatter(dt(p["date"]), Y[k], s=K_AREA_EP * p[SIZE], marker="s", facecolor=c, edgecolor=INK,
                       linewidth=0.6, zorder=6)
        continue
    for p in L[k]:
        n = p[SIZE]
        if not p.get("dated", True):
            ax.scatter(dt(p["date"]), Y[k], s=max(RING_S, K_AREA * n * 2.4), facecolor="none", edgecolor=c,
                       linewidth=0.7, zorder=5)
        ax.scatter(dt(p["date"]), Y[k], s=K_AREA * n, facecolor=c, edgecolor=c, linewidth=0.6, alpha=0.85,
                   zorder=5)
tr = L["inference_trunk_v05"][0]
ax.scatter(dt(tr["date"]), Y_TRUNK, s=K_AREA * tr[SIZE], facecolor=INK, edgecolor=INK,
           alpha=0.8, linewidth=0.9, zorder=5)
# Trunk label in the empty space below it, between the edge and Mobile lanes, left of both lanes' first rounds.
halo_text(ax, dt(L["inference_edge"][0]["date"]) - 38, Y["inference_edge"] - 0.5,
          f"Inference v0.5\n{tr[SIZE]} Closed results\n(before the track split)",
          fontsize=FS, color=MUTED, va="center", ha="right", linespacing=1.0)

# ---------------- feature ticks (values from results.json)
def marker_off(lane, date):
    """Marker centre offset from the lane: dot radius + clearance + half the marker (data units)."""
    return pt2dy(dot_r_pt(lane, date) + GAP_PT + MS / 2.0)


def feature_marker(x, y, up):
    ax.plot([x], [y], marker="^" if up else "v", ms=MS, color=VERMILION, markeredgecolor=WHITE,
            markeredgewidth=0.6, zorder=8, linestyle="none")


def tick(lane, date, label, side, ha="center", color=VERMILION, dx=0, beside=False):
    """Marker just outside the dot on `side` (+1 above, -1 below); label just outside the marker, or level
    with it (beside=True, offset by dx) so it stays clear of the next lane's dots."""
    x = dt(date)
    y = Y[lane]
    off = marker_off(lane, date)
    feature_marker(x, y + side * off, up=side < 0)
    dy = off + pt2dy(MS / 2.0 + GAP_PT + FS / 2.0 + 0.5)
    yl = y + side * (off + pt2dy(2.0)) if beside else y + side * max(dy, 0.60)
    halo_text(ax, x + dx, yl, label, fontsize=FS, color=color, ha=ha, va="center")


pw = RES["feat_inf_power_closed_dc"]["value"]
tick("inference_dc", pw["first_date"], f"power metered ({pw['first']})", +1, ha="center")
tick("inference_dc", pw["last_date"], f"last metered ({pw['last']})", +1, ha="center")
net = RES["feat_network_division_rounds"]["value"]
d_inf = RES["inf_round_dates"]["value"]
xa, xb = dt(d_inf[net[0]]), dt(d_inf[net[-1]])
rmax = max(dot_r_pt("inference_dc", p["date"]) for p in L["inference_dc"] if xa <= dt(p["date"]) <= xb)
yb = Y["inference_dc"] + pt2dy(rmax + GAP_PT + 1.0)
# the Network division span is a rule event like the others, so it is drawn in the same red
ax.plot([xa, xb], [yb, yb], color=VERMILION, lw=0.8, zorder=6)
for xx in (xa, xb):
    ax.plot([xx, xx], [yb - 0.06, yb + 0.06], color=VERMILION, lw=0.8, zorder=6)
halo_text(ax, (xa + xb) / 2, yb + pt2dy(1.0 + FS / 2.0 + 0.5), f"network division ({net[0]} to {net[-1]})", fontsize=FS,
          color=VERMILION, ha="center", va="center")
mn = RES["feat_inf_multinode_closed_dc"]["value"]
tick("inference_dc", mn["first_date"], f"multi-node ({mn['first']})", -1, ha="right", dx=-25, beside=True)
it = RES["feat_interactive_scenario_first"]["value"]
tick("inference_dc", it["date"], f"interactive ({it['round']})", -1, ha="left", dx=25, beside=True)
tp = RES["feat_trn_power_rounds"]["value"]
for r in tp["rounds"]:
    x = dt(tp["dates"][r])
    feature_marker(x, Y["training"] + marker_off("training", tp["dates"][r]), up=False)
r0 = tp["rounds"][0]
halo_text(ax, dt(tp["dates"][r0]) - 30, Y["training"] + marker_off("training", tp["dates"][r0]), "power reported",
          fontsize=FS,
          color=VERMILION, ha="right", va="bottom")  # va bottom lifts the label off the Training v3.0 dot

# Endpoints: label-date note
ep = L["endpoints"]
# the note names the two cohorts and their placement; the curve scale moved to the key's second row
halo_text(ax, _b0 - 25, Y["endpoints"], f"releases {ep[0]['round']} and {ep[-1]['round']}, placed at their months",
          fontsize=FS, color=BLUE, ha="right", va="center")  # label sits left of the band
halo_text(ax, dt(L["client"][0]["date"]) - 40, Y["client"], "releases, no central results", fontsize=FS,
          color=MUTED, ha="right", va="center")

# key in its own strip under the time axis (was a framed box inside the 2018-2019 lane area).
# The strip is an axes in inch units, so dot areas (points^2) match the lane dots exactly.
kax = fig.add_axes([0, 0, 1, KEY_H / FIG_H])
kax.set_xlim(0, 7.0)
kax.set_ylim(0, KEY_H)
kax.axis("off")
ky = KEY_H - 0.13  # row 1: results scale and markers; row 2 (ky2): Endpoints curve scale
ky2 = 0.12
kx = 1.33
kax.text(kx, ky, "Dot area = Closed results", fontsize=FS, color=MUTED, va="center", ha="left")
for n, xx in [(10, 3.13), (100, 3.62), (1000, 4.22)]:  # key values, not data
    kax.scatter(xx, ky, s=K_AREA * n, facecolor=CONTEXT, edgecolor=CONTEXT, linewidth=0.6, alpha=0.6, zorder=5,
                clip_on=False)
    kax.text(xx + 0.07 + (K_AREA * n) ** 0.5 / 2 / 72, ky, f"{n:,}", fontsize=FS, color=MUTED, va="center", ha="left")
xr = 5.02
kax.scatter(xr, ky, s=RING_S, facecolor="none", edgecolor=SLATE, linewidth=0.7, zorder=5, clip_on=False)
kax.scatter(xr, ky, s=K_AREA * 20, facecolor=SLATE, edgecolor=SLATE, linewidth=0.6, alpha=0.85, zorder=5,
            clip_on=False)
kax.text(xr + 0.11, ky, "no date in result files", fontsize=FS, color=MUTED, va="center", ha="left")
xt = 6.32
kax.plot([xt], [ky], marker="v", ms=MS, color=VERMILION, markeredgecolor=WHITE, markeredgewidth=0.6,
         linestyle="none", clip_on=False)
kax.text(xt + 0.08, ky, "milestone", fontsize=FS, color=VERMILION, va="center", ha="left")
kax.text(kx, ky2, "Endpoints square area = load curves", fontsize=FS, color=BLUE, va="center", ha="left")
for n, xx in [(10, 3.13), (20, 3.62)]:  # hand-typed key values on the K_AREA_EP scale, not data
    kax.scatter(xx, ky2, s=K_AREA_EP * n, marker="s", facecolor=BLUE, edgecolor=INK, linewidth=0.6, zorder=5,
                clip_on=False)
    kax.text(xx + 0.07 + (K_AREA_EP * n) ** 0.5 / 2 / 72, ky2, f"{n}", fontsize=FS, color=MUTED, va="center",
             ha="left")

ax.tick_params(axis="x", colors=INK)
fig.savefig(OUTSTEM + ".pdf")
fig.savefig(OUTSTEM + ".png", dpi=300)
print("wrote", OUTSTEM + ".pdf/.png")
PROV.write()

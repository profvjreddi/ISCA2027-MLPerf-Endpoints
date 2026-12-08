#!/usr/bin/env python3
"""Fig. 1: MLPerf family-tree swimlane, 2018-2026. Reads only fig1_lanes from
artifact/analyses/corpus/results.json (written by analysis.py).

One lane per suite. Dot area = distinct Closed results in a round (closed_results), with each dot's
diameter floored at MIN_D so the smallest rounds stay visible (the key labels the floor). A hollow circle
= round date not in raw data (placed by version order), drawn at its count-scaled area. Endpoints releases
are fixed-size squares labeled with their load-curve counts. Client releases are ticks. Dashed
connectors = parentage assigned by the authors (not in the data). Feature markers are offset from each
dot by its radius plus a gap, so they never sit inside a dot. The figure is drawn at its 6.71 in print
width, so 7 pt text prints at 7 pt.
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

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.colors as mcolors  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.ticker import FixedLocator, NullFormatter  # noqa: E402
from matplotlib.transforms import blended_transform_factory  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RES = json.load(open(os.path.join(ROOT, "artifact", "analyses", "corpus", "results.json")))["results"]
L = RES["fig1_lanes"]["value"]
OUTSTEM = os.path.join(HERE, "fig1_mlperf_family_tree")

# Lane order (top to bottom). Client sits directly under Inference, edge, so its author-assigned
# branch drops straight down; the Mobile and Tiny branches pass the Client row years before its first tick.
LANES = [
    ("training", "Training", BLUE),
    ("storage", "Storage", BLUE),
    ("hpc", "HPC", BLUE),
    ("endpoints", "Endpoints (this paper)", BLUE),
    ("inference_dc", "Inference, datacenter", BLUE),
    ("inference_edge", "Inference, edge", SLATE),
    ("client", "Client", SLATE),
    ("mobile", "Mobile", SLATE),
    ("tiny", "Tiny", SLATE),
]
EP_GAP = 0.55   # extra room above Inference, datacenter for its milestone labels (layout)
DC_GAP = 0.40   # extra room between the two Inference tracks for the v0.5 trunk and its label (layout)
HE_GAP = 0.30   # extra room between HPC and Endpoints for the stacked Endpoints release labels (layout)
Y = {}
for i, (k, _, _) in enumerate(LANES):
    Y[k] = -i - (HE_GAP if i >= 3 else 0.0) - (EP_GAP if i >= 4 else 0.0) - (DC_GAP if i >= 5 else 0.0)
Y_TRUNK = (Y["inference_dc"] + Y["inference_edge"]) / 2

AUTHOR_EDGES = [("training", "inference_trunk_v05"), ("training", "hpc"), ("training", "storage"),
                ("inference_trunk_v05", "inference_dc"), ("inference_trunk_v05", "inference_edge"),
                ("inference_dc", "endpoints"), ("inference_edge", "mobile"), ("inference_edge", "tiny"),
                ("inference_edge", "client")]

SIZE = "closed_results"
K_AREA = 0.22  # points^2 per Closed result; layout constant
EP_S = 38.0    # points^2 of the fixed-size Endpoints square (layout; counts are printed beside it)
EP_BAND = "#D3E1F1"
FS = 7.0       # every label, at print size (figure is drawn at its 6.71 in print width)
MS = 3.6       # milestone marker size (pt)
MIN_D = 3.0    # floor on a dot's diameter (pt), so the smallest hollow rounds still show a hole (layout)
N_FLOOR = int(MIN_D ** 2 / K_AREA)  # largest count drawn at the floor (key label "<=N_FLOOR")
HOLLOW_LW = 0.6  # stroke of a hollow (undated) round (pt)
DOT_ALPHA = 0.85  # dots are opaque, filled with the lane color blended onto white at this weight
GAP_PT = 1.5   # clearance between a dot edge and a marker (pt)
FIG_W, FIG_H, KEY_H = 6.71, 3.22, 0.26  # inches


def dot_s(n):
    """Marker area (pt^2): proportional to the count, floored at MIN_D in diameter."""
    return max(K_AREA * n, MIN_D ** 2)


def flat(c, a=DOT_ALPHA):
    """The lane color blended onto white: opaque, so connectors behind a dot do not show through it."""
    r, g, b = mcolors.to_rgb(c)
    return (1 - a + a * r, 1 - a + a * g, 1 - a + a * b)


def dt(s):
    return mdates.date2num(pd.Timestamp(s))


def pt2dy(pt):
    h_pt = ax.get_position().height * fig.get_figheight() * 72.0
    y0, y1 = ax.get_ylim()
    return pt * (y1 - y0) / h_pt


def pt2dx(pt):
    w_pt = ax.get_position().width * fig.get_figwidth() * 72.0
    x0_, x1_ = ax.get_xlim()
    return pt * (x1_ - x0_) / w_pt


def dot_r_pt(lane, date):
    for p in L[lane]:
        if p["date"] == date and p.get(SIZE):
            return dot_s(p[SIZE]) ** 0.5 / 2.0
    return 0.0


CONN = dict(ls=(0, (2.2, 1.6)), color=CONTEXT, lw=LW_REF, zorder=3,
            path_effects=[pe.Stroke(linewidth=LW_REF + 1.6, foreground=WHITE), pe.Normal()])

apply_isca_rcparams()
fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
fig.subplots_adjust(left=0.197, right=0.985, top=1 - 0.06 / FIG_H, bottom=(0.25 + KEY_H) / FIG_H)
style_axes(ax, grid_axis="x", hide_spines=("top", "right", "left"))

x0, x1 = dt("2018-06-01"), dt("2027-01-01")  # the frame ends at the 2026/2027 boundary
ax.set_xlim(x0, x1)
ax.set_ylim(Y["tiny"] - 0.55, Y["training"] + 0.70)
# Year boundaries carry the gridlines; each year's label sits centered in its visible span, so the
# partial 2018 span is named and no empty 2027 tick is drawn.
bounds = [dt(f"{yr}-01-01") for yr in range(2019, 2027)]
ax.xaxis.set_major_locator(FixedLocator(bounds))
ax.xaxis.set_major_formatter(NullFormatter())
mids, labs = [], []
for yr in range(2018, 2027):
    a, b = max(dt(f"{yr}-01-01"), x0), min(dt(f"{yr + 1}-01-01"), x1)
    mids.append((a + b) / 2)
    labs.append(str(yr))
ax.xaxis.set_minor_locator(FixedLocator(mids))
ax.set_xticks(mids, minor=True)
ax.set_xticklabels(labs, minor=True)
ax.tick_params(axis="x", which="minor", length=0, labelsize=FS, colors=INK, pad=3)
ax.tick_params(axis="x", which="major", length=2.5, width=0.5, colors=INK)

ax.set_yticks([Y[k] for k, _, _ in LANES])
ax.set_yticklabels([lab for _, lab, _ in LANES])
ax.tick_params(axis="y", length=0, labelsize=FS)
for t, (k, _, c) in zip(ax.get_yticklabels(), LANES):
    t.set_color(INK)
    if k == "endpoints":
        t.set_fontweight("bold")

_b0 = dt(str(pd.Timestamp(L["endpoints"][0]["date"]).year) + "-01-01")
ax.add_patch(Rectangle((_b0, Y["endpoints"] - 0.30), x1 - _b0, 0.60, facecolor=EP_BAND, edgecolor=BLUE,
                       lw=0.6, zorder=0.5))

BT = blended_transform_factory(fig.transFigure, ax.transData)
XB, HOOK = 0.024, 0.006
for top, bot, lab, bc in [("training", "inference_dc", "datacenter", BLUE),
                          ("inference_edge", "tiny", "devices", SLATE)]:
    y_hi, y_lo = Y[top] + 0.30, Y[bot] - 0.30
    ax.plot([XB + HOOK, XB, XB, XB + HOOK], [y_hi, y_hi, y_lo, y_lo], transform=BT, color=bc, lw=0.9,
            clip_on=False, solid_capstyle="butt", solid_joinstyle="miter")
    ax.text(XB - 0.003, (y_hi + y_lo) / 2, lab, transform=BT, rotation=90, fontsize=FS, color=bc,
            ha="right", va="center", clip_on=False)


def node_xy(lane, which="first"):
    pts = L[lane]
    p = pts[0] if which == "first" else pts[-1]
    y = Y_TRUNK if lane == "inference_trunk_v05" else Y[lane]
    return dt(p["date"]), y


trunk_x = dt(L["inference_trunk_v05"][0]["date"])
for parent, child in AUTHOR_EDGES:
    cx, cy = node_xy(child, "first")
    py = Y_TRUNK if parent == "inference_trunk_v05" else Y[parent]
    if child == "client":
        ax.plot([cx, cx], [py, cy + 0.16], **CONN)  # straight drop to the first Client tick
        continue
    if child == "endpoints":
        # stops at the band's lower edge (its halo would otherwise notch the band outline)
        ax.plot([cx, cx], [py, cy - 0.30], **dict(CONN, color=BLUE, lw=1.0, zorder=4))
        continue
    ax.plot([cx, cx], [py, cy], **CONN)
    if parent == "inference_trunk_v05":
        ax.plot([trunk_x, cx], [Y_TRUNK, Y_TRUNK], **CONN)

for k, _, c in LANES:
    xs = [dt(p["date"]) for p in L[k]]
    ep_lane = k == "endpoints"
    ax.plot([min(xs), max(xs)], [Y[k]] * 2, color=c, lw=1.6 if ep_lane else 0.9, alpha=0.9 if ep_lane else 0.45,
            zorder=2, solid_capstyle="butt")

for k, _, c in LANES:
    if k == "client":
        for p in L[k]:
            ax.plot([dt(p["date"])] * 2, [Y[k] - 0.16, Y[k] + 0.16], color=c, lw=1.2, zorder=4)
        continue
    if k == "endpoints":
        for p in L[k]:
            ax.scatter(dt(p["date"]), Y[k], s=EP_S, marker="s", facecolor=c, edgecolor=INK, linewidth=0.6,
                       zorder=6)
        continue
    for p in L[k]:
        n = p[SIZE]
        if p.get("dated", True):
            ax.scatter(dt(p["date"]), Y[k], s=dot_s(n), facecolor=flat(c), edgecolor=c, linewidth=0.6,
                       zorder=5)
        else:  # true hollow circle at the count-scaled area: white fill, lane-colored stroke
            ax.scatter(dt(p["date"]), Y[k], s=dot_s(n), facecolor=WHITE, edgecolor=c, linewidth=HOLLOW_LW,
                       zorder=5)
tr = L["inference_trunk_v05"][0]
ax.scatter(dt(tr["date"]), Y_TRUNK, s=dot_s(tr[SIZE]), facecolor=MUTED, edgecolor=INK,
           linewidth=0.9, zorder=5)  # opaque, so the connectors do not show through the trunk dot
# the trunk label sits directly left of its own dot, between the two Inference lanes (both start in 2020)
halo_text(ax, dt(tr["date"]) - pt2dx(dot_r_pt("inference_trunk_v05", tr["date"]) + 3.0), Y_TRUNK,
          f"Inference {tr['round']}\n({tr[SIZE]} Closed)", fontsize=FS, color=MUTED, va="center", ha="right",
          linespacing=1.05)


def marker_off(lane, date):
    return pt2dy(dot_r_pt(lane, date) + GAP_PT + MS / 2.0)


def feature_marker(x, y, up):
    ax.plot([x], [y], marker="^" if up else "v", ms=MS, color=VERMILION, markeredgecolor=WHITE,
            markeredgewidth=0.6, zorder=8, linestyle="none")


def tick(lane, date, label, side, ha="center", color=VERMILION, dx=0, beside=False):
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
ax.plot([xa, xb], [yb, yb], color=VERMILION, lw=0.8, zorder=6)
for xx in (xa, xb):
    ax.plot([xx, xx], [yb - 0.06, yb + 0.06], color=VERMILION, lw=0.8, zorder=6)
halo_text(ax, (xa + xb) / 2, yb + pt2dy(1.5 + FS / 2.0 + 0.5), f"network division ({net[0]}–{net[-1]})",
          fontsize=FS, color=VERMILION, ha="center", va="center")
mn = RES["feat_inf_multinode_closed_dc"]["value"]
it = RES["feat_interactive_scenario_first"]["value"]
# the two lower milestones share one row under the lane, below the largest datacenter dot plus a gap, so
# each label clears the neighbouring dots it runs under (not only the dot it marks)
r_dc = max(dot_r_pt("inference_dc", p["date"]) for p in L["inference_dc"])
y_low = Y["inference_dc"] - pt2dy(r_dc + GAP_PT + FS / 2.0 + 0.5)
for date, lab, ha_, sgn in [(mn["first_date"], f"multi-node ({mn['first']})", "right", -1),
                            (it["date"], f"interactive ({it['round']})", "left", +1)]:
    feature_marker(dt(date), y_low, up=True)
    halo_text(ax, dt(date) + sgn * pt2dx(MS / 2.0 + 3.0), y_low, lab, fontsize=FS, color=VERMILION, ha=ha_,
              va="center")
tp = RES["feat_trn_power_rounds"]["value"]
for r in tp["rounds"]:
    x = dt(tp["dates"][r])
    feature_marker(x, Y["training"] + marker_off("training", tp["dates"][r]), up=False)
r0 = tp["rounds"][0]
# baseline at the marker centre: the descender and halo then clear the Training v3.1 dot below
halo_text(ax, dt(tp["dates"][r0]) - pt2dx(MS / 2.0 + 3.0),
          Y["training"] + marker_off("training", tp["dates"][r0]) + pt2dy(0.3),
          "power reported", fontsize=FS, color=VERMILION, ha="right", va="baseline")

# Endpoints: fixed-size squares, each labeled with its release and load-curve count (from results.json).
ep = L["endpoints"]
sq_half_pt = EP_S ** 0.5 / 2.0
band_top = Y["endpoints"] + 0.30
row1 = band_top + pt2dy(1.5 + FS / 2.0 + 1.0)
row2 = row1 + pt2dy(FS + 2.5)
for p, yrow in zip(ep, [row1, row2]):
    xr = dt(p["date"]) + pt2dx(sq_half_pt)
    halo_text(ax, xr, yrow, f"{p['round']} ({p[SIZE]})", fontsize=FS, color=BLUE, ha="right", va="center")
# leader from the upper label down to the band's top edge, above its square (it does not cross the band
# outline); the lower label ends directly above its own square
xl = dt(ep[-1]["date"])
ax.plot([xl, xl], [band_top + pt2dy(0.8), row2 - pt2dy(FS / 2.0 + 1.0)], color=BLUE,
        lw=0.5, zorder=5)
halo_text(ax, _b0 - pt2dx(4.0), Y["endpoints"], "load curves per release, placed by month",
          fontsize=FS, color=BLUE, ha="right", va="center")
halo_text(ax, dt(L["client"][0]["date"]) - pt2dx(5.0), Y["client"], "releases, no central results", fontsize=FS,
          color=MUTED, ha="right", va="center")

# one-row key in its own strip under the time axis (an axes in inch units so areas match the lanes)
kax = fig.add_axes([0, 0, 1, KEY_H / FIG_H])
kax.set_xlim(0, FIG_W)
kax.set_ylim(0, KEY_H)
kax.axis("off")
ky = KEY_H / 2.0
_r = fig.canvas.get_renderer()


def _tw(txt):
    """Width in inches of a key label as rendered (the key is laid out from measured widths)."""
    t = kax.text(0, -1, txt, fontsize=FS)
    w = t.get_window_extent(renderer=_r).width / fig.dpi
    t.remove()
    return w


GAP_ITEM, GAP_GLYPH = 0.20, 0.06  # inches between key items, and between a glyph and its label
KEY_N = (N_FLOOR, 100, 1000)  # key values, not data; the first is the floor size


def _key(x, draw):
    """Lay the one-row key out from x (inches); draw only when draw=True. Returns the row's right end."""
    def txt(xx, s, col):
        if draw:
            kax.text(xx, ky, s, fontsize=FS, color=col, va="center", ha="left")
        return xx + _tw(s)

    x = txt(x, "Dot area = Closed results", MUTED) + 0.12
    for n in KEY_N:
        d = dot_s(n) ** 0.5 / 72
        if draw:
            kax.scatter(x + d / 2, ky, s=dot_s(n), facecolor=flat(CONTEXT, 0.6), edgecolor=CONTEXT, linewidth=0.6,
                        zorder=5, clip_on=False)
        x = txt(x + d + 0.035, f"\u2264{n}" if n == N_FLOOR else f"{n:,}", MUTED) + (0.10 if n != KEY_N[-1] else GAP_ITEM)
    d = dot_s(100) ** 0.5 / 72
    if draw:
        kax.scatter(x + d / 2, ky, s=dot_s(100), facecolor=WHITE, edgecolor=SLATE, linewidth=HOLLOW_LW, zorder=5,
                    clip_on=False)
    x = txt(x + d + GAP_GLYPH, "no date in result files", MUTED) + GAP_ITEM
    d = EP_S ** 0.5 / 72
    if draw:
        kax.scatter(x + d / 2, ky, s=EP_S, marker="s", facecolor=BLUE, edgecolor=INK, linewidth=0.6, zorder=5,
                    clip_on=False)
    x = txt(x + d + GAP_GLYPH, "Endpoints release", MUTED) + GAP_ITEM
    if draw:
        for i, up in enumerate((False, True)):
            kax.plot([x + 0.025 + i * 0.07], [ky], marker="^" if up else "v", ms=MS, color=VERMILION,
                     markeredgecolor=WHITE, markeredgewidth=0.6, linestyle="none", clip_on=False)
    x = txt(x + 0.12 + GAP_GLYPH, "milestone", VERMILION) + GAP_ITEM
    if draw:
        kax.plot([x, x + 0.18], [ky, ky], **dict(CONN, path_effects=None))
    return txt(x + 0.18 + GAP_GLYPH, "lineage", MUTED)


row_w = _key(0.0, draw=False)
_key((FIG_W - row_w) / 2, draw=True)  # centered on the figure

fig.savefig(OUTSTEM + ".pdf")
fig.savefig(OUTSTEM + ".png", dpi=300)
print("wrote", OUTSTEM + ".pdf/.png")
PROV.write()

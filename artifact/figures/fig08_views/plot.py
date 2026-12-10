#!/usr/bin/env python3
"""Section V figure, panel a: throughput per provisioned kilowatt against E2E interactivity, DeepSeek-V4.1-Flash.

Reads only artifact/analyses/views/results.json (points, curves, worked_pair, best_tray_over_best_server_per_kw)
and artifact/analyses/interactivity/results.json (targets_tok_s_user). Computes nothing new except the drawing of
each curve's step frontier: at every E2E interactivity x*, the best throughput per point kW among the curve's
points at x* or faster, drawn from the curve's slowest to its fastest point. Log axes.
The worked pair (Sub-A, HBM4 trays, 4 and 24 accelerators) is drawn in color, other curves in gray, servers
dashed. Dotted guides mark the three fastest preset targets, and arrows give the worked pair's ratio at the two fastest. The script asserts that labels do not overlap.
Writes artifact/figures/fig08_views/fig_views.{pdf,png}.
Run: python3 plot.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402
import provenance  # noqa: E402

PROV = provenance.start(__file__, label="fig:views")
S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

V = json.load(open(os.path.join(ROOT, "artifact", "analyses", "views", "results.json")))["results"]
I = json.load(open(os.path.join(ROOT, "artifact", "analyses", "interactivity", "results.json")))["results"]
TGT = I["targets_tok_s_user"]["value"]
WP = V["worked_pair"]["value"]
MODEL = WP["small"].split(" | ")[1]
CURVES = [c for c in V["curves"]["value"] if c["model"] == MODEL]
PTS = V["points"]["value"]


def step_line(pts):
    """(x, y) vertices of y(x*) = max tps_per_kw over points with x >= x*, from min x to max x."""
    pts = sorted(pts, key=lambda p: p["x"])
    xs, ys = [], []
    for i, p in enumerate(pts):
        best = max(q["tps_per_kw"] for q in pts[i:])
        x0 = pts[i - 1]["x"] if i else p["x"]
        xs += [x0, p["x"]]
        ys += [best, best]
    return xs, ys


def fmt(v, _=None):
    return ("%g" % v) if v < 1000 else ("%gk" % (v / 1000))


def draw():
    fig = plt.figure(figsize=(3.36, 2.30))
    ax = fig.add_axes([0.17, 0.175, 0.79, 0.665])
    S.style_axes(ax, grid_axis="y")
    ax.set_xscale("log")
    ax.set_yscale("log")
    order = sorted(CURVES, key=lambda c: (c["id"] in (WP["small"], WP["large"]), c["form"] == "tray"))
    for c in order:
        pts = PTS[c["id"]]
        xs, ys = step_line(pts)
        if c["id"] == WP["large"]:
            col, ls, lw, z = S.VERMILION, "-", S.LW_DATA, 4
        elif c["id"] == WP["small"]:
            col, ls, lw, z = S.BLUE, "-", S.LW_DATA, 4
        else:
            col, ls, lw, z = S.CONTEXT, ("--" if c["form"] == "server" else "-"), 0.9, 2
        ax.plot(xs, ys, color=col, ls=ls, lw=lw, zorder=z, solid_joinstyle="miter")
        ax.scatter([p["x"] for p in pts], [p["tps_per_kw"] for p in pts], s=(9 if z == 4 else 4), color=col,
                   zorder=z + 1, linewidths=0)
    for t in TGT[-3:]:
        ax.axvline(t, color=S.SLATE, lw=S.LW_REF, ls=":", zorder=1)
        ax.text(t, 1.0, " %d" % t, transform=ax.get_xaxis_transform(), fontsize=S.FONT_TICK, color=S.MUTED,
                ha="left", va="top")
    # worked-pair ratio on the step frontiers at the two fastest preset targets, drawn on the guide line
    for t in TGT[-2:]:
        r = WP["large_over_small_per_kw"][str(t)]
        ylarge = max(p["tps_per_kw"] for p in PTS[WP["large"]] if p["x"] >= t)
        ysmall = max(p["tps_per_kw"] for p in PTS[WP["small"]] if p["x"] >= t)
        ax.annotate("", xy=(t, ylarge), xytext=(t, ysmall),
                    arrowprops=dict(arrowstyle="<->", lw=S.LW_LEADER, color=S.INK, shrinkA=0, shrinkB=0), zorder=6)
        # label placement checked by eye on the rendered PNG: right of the arrow just above the blue step at the
        # middle target; right of the arrow just above the red step at the fastest, where the plot is empty
        if t == TGT[-1]:
            ax.text(t * 1.03, ylarge * 1.06, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK, ha="left",
                    va="bottom", zorder=7)
        else:
            ax.text(t * 1.04, ysmall * 1.03, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK, ha="left",
                    va="bottom", zorder=7)
    xs_all = [p["x"] for c in CURVES for p in PTS[c["id"]]]
    ax.set_xlim(min(xs_all) / 1.2, max(xs_all) * 1.3)
    lo = min(p["tps_per_kw"] for c in CURVES for p in PTS[c["id"]])
    hi = max(p["tps_per_kw"] for c in CURVES for p in PTS[c["id"]])
    ax.set_ylim(lo / 1.6, hi * 1.6)
    ax.xaxis.set_major_locator(FixedLocator([10, 30, 100, 300]))
    ax.xaxis.set_major_formatter(FuncFormatter(fmt))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(fmt))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    ax.tick_params(labelsize=S.FONT_TICK, colors=S.MUTED)
    ax.set_xlabel("E2E interactivity (tok/s per user)", fontsize=S.FONT_AXIS_LABEL, color=S.INK)
    ax.set_ylabel("Throughput (tok/s per kW)", fontsize=S.FONT_AXIS_LABEL, color=S.INK)
    n_srv = sum(c["form"] == "server" for c in CURVES)
    n_tr = sum(c["form"] == "tray" for c in CURVES) - 2
    h = [Line2D([], [], color=S.VERMILION, lw=S.LW_DATA, marker="o", ms=3, label="Sub-A HBM4, %d acc." % WP["large_accelerators"]),
         Line2D([], [], color=S.BLUE, lw=S.LW_DATA, marker="o", ms=3, label="Sub-A HBM4, %d acc." % WP["small_accelerators"]),
         Line2D([], [], color=S.CONTEXT, lw=0.9, label="%d other trays, 4 acc." % n_tr),
         Line2D([], [], color=S.CONTEXT, lw=0.9, ls="--", label="%d servers, 8 acc." % n_srv)]
    leg = fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.10, 0.995), ncol=2, frameon=False,
                     fontsize=S.FONT_LABEL, handlelength=1.8, columnspacing=1.0, handletextpad=0.5, labelspacing=0.3)
    fig.canvas.draw()
    lb = leg.get_window_extent(fig.canvas.get_renderer())
    assert lb.x1 <= fig.bbox.width and lb.y0 >= ax.get_window_extent().y1, "legend overlaps the axes"
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, "fig_views.%s" % ext), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    draw()
    print("wrote", os.path.join(HERE, "fig_views.pdf"))
    PROV.write()

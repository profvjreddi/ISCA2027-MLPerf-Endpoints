#!/usr/bin/env python3
"""Section V figure (figure*, two panels).

(a) Throughput per provisioned kilowatt against E2E interactivity, DeepSeek-V4.1-Flash, log axes. Each curve is
    drawn as its step frontier: at every E2E interactivity x*, the best throughput per point kW among the curve's
    points at x* or faster. Dotted guides mark the three fastest preset targets; arrows give the worked pair's
    ratio at the two fastest.
(b) The same curves against a bound on TTFT P90: at every bound b, the best throughput per point kW among the
    curve's points with TTFT P90 at or below b. Arrows give the worked pair's ratio at 0.2 s and 1 s.
Platforms carry their paper labels (endpoints display_names paper_label, e.g. Tray B), not memory types.
Reads only artifact/analyses/views/results.json (points, curves, worked_pair, worked_pair_ttft),
artifact/analyses/interactivity/results.json (targets_tok_s_user, gen_pairs) and endpoints display_names.
Computes nothing new except the drawing of each step frontier. The script asserts that the legends sit above the
axes and that the arrows' ratios equal the results values.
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
EPR = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"]
TGT = I["targets_tok_s_user"]["value"]
GP = I["gen_pairs"]["value"]
WP = V["worked_pair"]["value"]
WPT = V["worked_pair_ttft"]["value"]
MODEL = WP["small"].split(" | ")[1]
CURVES = [c for c in V["curves"]["value"] if c["model"] == MODEL]
PTS = V["points"]["value"]
TTFT_ARROWS = [0.2, 1]
# gen_pairs groups -> public model names, through the interactivity curve labels and endpoints display_names
LABEL_TO_ID = {v: k for k, v in EPR["model_labels"]["value"].items()}
MSHORT = {k: v["short"] for k, v in EPR["display_names"]["value"]["models"].items()}
GEN_MODEL = {g: MSHORT[LABEL_TO_ID[v["acc1_curve"].split(" | ")[2]]] for g, v in GP.items()}
GEN_ORDER = sorted(GP, key=lambda g: max(r for r in GP[g]["R_interp"].values() if r is not None))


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


def ttft_step_line(pts):
    """(x, y) vertices of y(b) = max tps_per_kw over points with ttft_p90_s <= b, from min to max TTFT."""
    pts = sorted(pts, key=lambda p: p["ttft_p90_s"])
    xs, ys = [], []
    for i, p in enumerate(pts):
        best = max(q["tps_per_kw"] for q in pts[:i + 1])
        x1 = pts[i + 1]["ttft_p90_s"] if i + 1 < len(pts) else p["ttft_p90_s"]
        xs += [p["ttft_p90_s"], x1]
        ys += [best, best]
    return xs, ys


def best_under(pts, b):
    return max(p["tps_per_kw"] for p in pts if p["ttft_p90_s"] <= b)


def fmt(v, _=None):
    return ("%g" % v) if v < 1000 else ("%gk" % (v / 1000))


def style_curve(c):
    if c["id"] == WP["large"]:
        return S.VERMILION, "-", S.LW_DATA, 4
    if c["id"] == WP["small"]:
        return S.BLUE, "-", S.LW_DATA, 4
    return S.CONTEXT, ("--" if c["form"] == "server" else "-"), 0.9, 2


def log_ticks(ax, axis, ticks, formatter):
    a = ax.xaxis if axis == "x" else ax.yaxis
    a.set_major_locator(FixedLocator(ticks))
    a.set_major_formatter(FuncFormatter(formatter))
    a.set_minor_locator(NullLocator())


def draw():
    fig = plt.figure(figsize=(7.0, 2.55))
    W, B, H = 0.43, 0.155, 0.59
    axa = fig.add_axes([0.065, B, W, H])
    axb = fig.add_axes([0.065 + W + 0.035, B, W, H], sharey=axa)
    for ax in (axa, axb):
        S.style_axes(ax, grid_axis="y")
        ax.set_xscale("log")
        ax.set_yscale("log")
    order = sorted(CURVES, key=lambda c: (c["id"] in (WP["small"], WP["large"]), c["form"] == "tray"))

    # ---- (a) E2E interactivity
    for c in order:
        col, ls, lw, z = style_curve(c)
        pts = PTS[c["id"]]
        xs, ys = step_line(pts)
        axa.plot(xs, ys, color=col, ls=ls, lw=lw, zorder=z, solid_joinstyle="miter")
        axa.scatter([p["x"] for p in pts], [p["tps_per_kw"] for p in pts], s=(9 if z == 4 else 4), color=col,
                    zorder=z + 1, linewidths=0)
    for t in TGT[-3:]:
        axa.axvline(t, color=S.SLATE, lw=S.LW_REF, ls=":", zorder=1)
        axa.text(t, 0.015, " %d" % t, transform=axa.get_xaxis_transform(), fontsize=S.FONT_TICK, color=S.MUTED,
                 ha="left", va="bottom")
    for t in TGT[-2:]:
        r = WP["large_over_small_per_kw"][str(t)]
        ylarge = max(p["tps_per_kw"] for p in PTS[WP["large"]] if p["x"] >= t)
        ysmall = max(p["tps_per_kw"] for p in PTS[WP["small"]] if p["x"] >= t)
        assert abs(ylarge / ysmall - r) < 1e-9
        axa.annotate("", xy=(t, ylarge), xytext=(t, ysmall),
                     arrowprops=dict(arrowstyle="<->", lw=S.LW_LEADER, color=S.INK, shrinkA=0, shrinkB=0), zorder=6)
        # placement checked by eye on the rendered PNG: right of the arrow just above the blue step at the middle
        # target is left of the arrow just above the red step; the fastest is right of the arrow above the red step
        if t == TGT[-1]:
            axa.text(t * 1.03, ylarge * 1.06, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK, ha="left",
                     va="bottom", zorder=7)
        else:
            axa.text(t / 1.04, ylarge * 1.06, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK, ha="right",
                     va="bottom", zorder=7)
    xs_all = [p["x"] for c in CURVES for p in PTS[c["id"]]]
    axa.set_xlim(min(xs_all) / 1.2, max(xs_all) * 1.3)
    log_ticks(axa, "x", [10, 30, 100, 300], fmt)
    axa.set_xlabel("E2E interactivity (tok/s per user)", fontsize=S.FONT_AXIS_LABEL, color=S.INK)
    axa.set_ylabel("Throughput (tok/s per kW)", fontsize=S.FONT_AXIS_LABEL, color=S.INK)

    # ---- (b) bound on TTFT P90
    for c in order:
        col, ls, lw, z = style_curve(c)
        pts = PTS[c["id"]]
        xs, ys = ttft_step_line(pts)
        axb.plot(xs, ys, color=col, ls=ls, lw=lw, zorder=z, solid_joinstyle="miter")
        axb.scatter([p["ttft_p90_s"] for p in pts], [p["tps_per_kw"] for p in pts], s=(9 if z == 4 else 4),
                    color=col, zorder=z + 1, linewidths=0)
    for b in TTFT_ARROWS:
        axb.axvline(b, color=S.SLATE, lw=S.LW_REF, ls=":", zorder=1)
        axb.text(b, 0.015, " %g s" % b, transform=axb.get_xaxis_transform(), fontsize=S.FONT_TICK, color=S.MUTED,
                 ha="left", va="bottom")
        ylarge, ysmall = best_under(PTS[WP["large"]], b), best_under(PTS[WP["small"]], b)
        assert abs(ylarge / ysmall - WPT["large_over_small"][str(b)]) < 1e-9
        axb.annotate("", xy=(b, ylarge), xytext=(b, ysmall),
                     arrowprops=dict(arrowstyle="<->", lw=S.LW_LEADER, color=S.INK, shrinkA=0, shrinkB=0), zorder=6)
        r = max(ylarge, ysmall) / min(ylarge, ysmall)
        # placement checked by eye on the rendered PNG: beside the arrow's middle at 0.2 s; left of the 1 s guide
        # above the red step, clear of the gray tray lines and the red point at 2 s
        if ylarge < ysmall:
            axb.text(b * 1.06, (ylarge * ysmall) ** 0.5, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK,
                     ha="left", va="center", zorder=7)
        else:
            axb.text(b / 1.05, ylarge * 1.06, "%.2f$\\times$" % r, fontsize=S.FONT_LABEL, color=S.INK,
                     ha="right", va="bottom", zorder=7)
    ts = [p["ttft_p90_s"] for c in CURVES for p in PTS[c["id"]]]
    axb.set_xlim(min(ts) / 1.3, max(ts) * 1.3)
    log_ticks(axb, "x", [0.1, 0.3, 1, 3, 10, 30], lambda v, _: "%g" % v)
    axb.set_xlabel("Bound on TTFT P90 (s)", fontsize=S.FONT_AXIS_LABEL, color=S.INK)
    plt.setp(axb.get_yticklabels(), visible=False)
    lo = min(p["tps_per_kw"] for c in CURVES for p in PTS[c["id"]])
    hi = max(p["tps_per_kw"] for c in CURVES for p in PTS[c["id"]])
    axa.set_ylim(lo / 1.6, hi * 1.9)
    log_ticks(axa, "y", [100, 1000, 10000], fmt)
    for ax in (axa, axb):
        ax.tick_params(labelsize=S.FONT_TICK, colors=S.MUTED)

    # ---- headers and legends
    S.add_panel_header(fig, axa, "a", "E2E interactivity")
    S.add_panel_header(fig, axb, "b", "Time to first token")
    _cls = EPR["display_names"]["value"]["accelerator_classes"]
    wp_label = next(v["paper_label"] for v in _cls.values() if v["short"].startswith("HBM4"))  # the worked pair's platform
    n_srv = sum(c["form"] == "server" for c in CURVES)
    n_tr = sum(c["form"] == "tray" for c in CURVES) - 2
    h = [Line2D([], [], color=S.VERMILION, lw=S.LW_DATA, marker="o", ms=3, label="Sub-A %s, %d acc." % (wp_label, WP["large_accelerators"])),
         Line2D([], [], color=S.BLUE, lw=S.LW_DATA, marker="o", ms=3, label="Sub-A %s, %d acc." % (wp_label, WP["small_accelerators"])),
         Line2D([], [], color=S.CONTEXT, lw=0.9, label="%d other trays, 4 acc." % n_tr),
         Line2D([], [], color=S.CONTEXT, lw=0.9, ls="--", label="%d servers, 8 acc." % n_srv)]
    leg1 = fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=4, frameon=False,
                      fontsize=S.FONT_LABEL, handlelength=1.8, columnspacing=1.2, handletextpad=0.5, labelspacing=0.2)
    fig.canvas.draw()
    rd = fig.canvas.get_renderer()
    top = max(ax.get_window_extent().y1 for ax in (axa, axb))
    for lg in (leg1,):
        lb = lg.get_window_extent(rd)
        assert lb.x0 >= 0 and lb.x1 <= fig.bbox.width and lb.y0 >= top, "legend overlaps the axes"
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, "fig_views.%s" % ext), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    draw()
    print("wrote", os.path.join(HERE, "fig_views.pdf"))
    PROV.write()

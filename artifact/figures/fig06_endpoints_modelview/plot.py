#!/usr/bin/env python3
"""Fig. 6, the Endpoints model view. Reads only results.json (written by analysis.py); computes
nothing new except formatting (throughput / 1e3 for axis units, the step drawing of each curve's
frontier).

Top row, panels a to c: one small multiple per model (35B MoE, 552B MoE, largest MoE; full public names
from endpoints display_names), linear axes, the step frontier and every operating point of each non-CPU
curve (interactivity fig_series), the Sub-A HBM3e / HBM4 pair in color and the other submitters in gray,
with a dotted guide at the 100 tok/s preset target (targets_tok_s_user). Bottom row, panel d: under each
model, its pair's Sub-A newer / older throughput ratio at matched rate on the same x axis, interpolated at
the preset targets (gen_pairs R_interp) and measured at the step points (stepcost fig7d_series), with the
ratio of peaks drawn to the older part's highest rate and labeled at its end; the range beyond that rate
is shaded "HBM4 only". The script asserts that no label touches a plotted mark and that the top legend
fits the figure.
Writes artifact/figures/fig06_endpoints_modelview/fig_endpoints_modelview.{pdf,png}.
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
PROV = provenance.start(__file__, label="fig:endpoints-modelview")

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402
import matplotlib.transforms as mtransforms  # noqa: E402

R = json.load(open(os.path.join(ROOT, "artifact", "analyses", "interactivity", "results.json")))["results"]
# Interim: drawn from the two November cohorts only, as before cohort 2026-12-C0 entered the analysis. The
# Section V figure that replaces this one draws all three cohorts.
SER = [s for s in R["fig_series"]["value"] if s["cohort"] in ("11-C0", "11-C1")]
GEN = R["fig_gen_ratio_series"]["value"]
GP = R["gen_pairs"]["value"]
# panel d draws ratios of measured points only (step rule), from the stepcost unit
_SC = json.load(open(os.path.join(ROOT, "artifact", "analyses", "stepcost", "results.json")))["results"]
STEP = _SC["fig7d_series"]["value"]
# pair group -> model label, from the stepcost curve keys "Sub | Acc | model label | cohort"
PAIR_MODEL = {}
for _k, _v in _SC["curves"]["value"].items():
    PAIR_MODEL.setdefault(_v["pair"], set()).add(_k.split(" | ")[2])
assert all(len(v) == 1 for v in PAIR_MODEL.values()), PAIR_MODEL
PAIR_MODEL = {g: next(iter(v)) for g, v in PAIR_MODEL.items()}
TGT = R["targets_tok_s_user"]["value"]
# print models by public name and accelerators by technology. Internal keys stay
# the interactivity unit's model labels and Acc-k codes; the display text comes from endpoints display_names.
EPR = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"]
DN = EPR["display_names"]["value"]
LABEL_TO_ID = {v: k for k, v in EPR["model_labels"]["value"].items()}
ACC_CLASS = R["label_maps"]["value"]["accelerator_codes"]
CPU_CLASS = [c for c in DN["accelerator_classes"] if c.startswith("CPU")]
assert len(CPU_CLASS) == 1


def mname(label, full=True):
    return DN["models"][LABEL_TO_ID[label]]["public_name" if full else "short"]


def aname(code):
    cls = CPU_CLASS[0] if code == "CPU" else ACC_CLASS[code]
    return DN["accelerator_classes"][cls]["short"]


# ---------------------------------------------------------------- drawing helpers (load no data)
def apply_ticks(ax, axis, ticks, formatter=None):
    target = ax.xaxis if axis == "x" else ax.yaxis
    target.set_major_locator(FixedLocator(ticks))
    if formatter is not None:
        target.set_major_formatter(FuncFormatter(formatter))
    target.set_minor_locator(NullLocator())


def draw_frontier_panel(ax, model, *, series, accelerator, markers, style, step_xy,
                        xlim, ylim, xticks, yticks, xscale="linear", show_x=True):
    """Draw every non-CPU series and every point for one model, tagging source artists."""
    style.style_axes(ax, grid_axis="y")
    current = [s for s in series if s["model"] == model and s["acc"] != "CPU"]
    for s in sorted(current, key=lambda item: (item["acc"] == "Acc-2", item["sub"])):
        focus = s["sub"] == "Sub-A" and s["acc"] in ("Acc-1", "Acc-2")
        color = accelerator[s["acc"]]["color"] if focus else style.CONTEXT
        linestyle = accelerator[s["acc"]]["ls"]
        linewidth = 1.45 if focus else 0.9
        zorder = 3.0 if focus else 1.8
        xs, ys = step_xy(s["frontier"], 1e3)
        line, = ax.plot(xs, ys, color=color, ls=linestyle, lw=linewidth,
                        zorder=zorder, solid_joinstyle="miter")
        line.set_gid("source-frontier|%s|%s|%s" % (model, s["sub"], s["acc"]))

        px = [p["x"] for p in s["points"]]
        py = [p["tps"] / 1e3 for p in s["points"]]
        faces = [color if p["frontier"] else style.WHITE for p in s["points"]]
        edgewidth = 0.9 if focus else 0.75
        points = ax.scatter(px, py, s=18 if focus else 14, marker=markers[s["sub"]],
                            facecolors=faces, edgecolors=color, linewidths=edgewidth,
                            zorder=zorder + 1.0)
        points.set_gid("source-points|%s|%s|%s" % (model, s["sub"], s["acc"]))

    ax.set_xscale(xscale)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    apply_ticks(ax, "x", xticks,
                formatter=(lambda value, _: "%g" % value) if xscale == "log" else None)
    apply_ticks(ax, "y", yticks)
    if not show_x:
        ax.tick_params(axis="x", labelbottom=False, length=2.5)


def draw_ratio_panel(ax, group, *, pairs, step_series, style, xlim, ylim,
                     xticks, yticks, xscale="linear", peak_color=None,
                     ratio_color=None, model_line_style="-", model_marker="D",
                     measured_marker="o", measured_color=None,
                     peak_line_style=(0, (3.0, 1.6)), peak_linewidth=0.85,
                     peak_x_end=None,
                     add_rate_guide=False, point_size=3.6):
    """Draw the target-interpolated and measured step ratios from the source arrays."""
    style.style_axes(ax, grid_axis="y")
    target_data = [(float(t), value) for t, value in pairs[group]["R_interp"].items()
                   if value is not None]
    tx = [p[0] for p in target_data]
    ty = [p[1] for p in target_data]
    ratio_color = ratio_color or style.VERMILION
    peak_color = peak_color or style.BLUE
    line, = ax.plot(tx, ty, color=ratio_color, lw=1.35, ls=model_line_style,
                    marker=model_marker, ms=4.0, mfc=style.WHITE,
                    mec=ratio_color, mew=0.95, zorder=4.0)
    line.set_gid("source-interp|%s" % group)

    measured = step_series[group]["acc1_anchored_points"]
    mx = [p[0] for p in measured]
    my = [p[1] for p in measured]
    measured_color = measured_color or style.INK
    measured_line, = ax.plot(mx, my, ls="none", marker=measured_marker, ms=point_size,
                             mfc=measured_color, mec=style.WHITE, mew=0.45,
                             zorder=3.2)
    measured_line.set_gid("source-step-ratio|%s" % group)

    peak = step_series[group]["peak_ratio"]
    right = xlim[1] if peak_x_end is None else peak_x_end
    peak_line, = ax.plot([xlim[0], right], [peak, peak], color=peak_color,
                         lw=peak_linewidth, ls=peak_line_style, zorder=2.0)
    peak_line.set_gid("source-peak-ratio|%s" % group)
    parity, = ax.plot([xlim[0], xlim[1]], [1.0, 1.0], color=style.CONTEXT,
                      lw=style.LW_REF, ls="-", zorder=1.0)
    parity.set_gid("reference-parity")

    if add_rate_guide:
        guide = ax.axvline(100, color=style.SLATE, lw=0.65,
                           ls=(0, (1.2, 1.5)), zorder=1.2)
        guide.set_gid("reference-100-tok-s")

    ax.set_xscale(xscale)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    apply_ticks(ax, "x", xticks,
                formatter=(lambda value, _: "%g" % value) if xscale == "log" else None)
    apply_ticks(ax, "y", yticks, formatter=lambda value, _: "%g×" % value)


def frontier_legend(style, markers, accelerator, other_accs, aname):
    """Top legend: Sub-A pair, then one gray line per accelerator class the other submitters use (line
    style from the shared ACC map), then submitter glyphs, then the fill rule."""
    h = [
        # same dash pattern, phase shifted by 3.4 units so that, in a 1.9 em handle, one gap
        # falls on each side of the marker instead of under it (the pattern reads as dashed in the key)
        Line2D([0], [0], color=style.VERMILION, ls=(3.4, accelerator["Acc-2"]["ls"][1]), lw=1.45,
               marker="o", ms=4, mfc=style.VERMILION, mec=style.VERMILION, label="Sub-A HBM4"),
        Line2D([0], [0], color=style.BLUE, ls=accelerator["Acc-1"]["ls"], lw=1.45,
               marker="o", ms=4, mfc=style.BLUE, mec=style.BLUE, label="Sub-A HBM3e"),
    ]
    h += [Line2D([0], [0], color=style.CONTEXT, ls=accelerator[a]["ls"], lw=0.9,
                 label="others, " + aname(a)) for a in other_accs]
    h += [Line2D([0], [0], color=style.CONTEXT, marker=markers[u], ls="none", ms=4.5,
                 mfc=style.CONTEXT, label=u) for u in ("Sub-C", "Sub-B", "Sub-E")]
    h += [Line2D([0], [0], color=style.SLATE, marker="o", ls="none", ms=4.0,
                 mfc=style.WHITE, mew=0.9, label="hollow: dominated")]
    return h


def ratio_legend(style, point_size=3.3, target_label="interpolated at preset target"):
    """Key for the two ratio marks that are not direct-labeled in the panels. The glyphs use the plotted
    sizes and edges exactly (diamond ms 4.0 / mew 0.95 / lw 1.35 as in draw_ratio_panel; dot ms = point_size
    with the same 0.45 pt white edge)."""
    return [
        Line2D([0], [0], color=style.VERMILION, marker="D", ls="-", lw=1.35,
               ms=4.0, mfc=style.WHITE, mec=style.VERMILION, mew=0.95,
               label=target_label),
        Line2D([0], [0], color=style.INK, marker="o", ls="none", ms=point_size,
               mfc=style.INK, mec=style.WHITE, mew=0.45, label="measured step ratio"),
    ]


MODELS = ["35B MoE (3B active)", "552B MoE", "largest MoE"]
TITLE = {m: mname(m) for m in MODELS}
# accelerator -> hue and line dash (two channels, grayscale-safe); submitter -> marker
ACC = {"Acc-1": dict(color=S.BLUE, ls="-"), "Acc-2": dict(color=S.VERMILION, ls=(0, (4.0, 1.5))),
       "Acc-3": dict(color=S.TEAL, ls=(0, (4.0, 1.2, 1.0, 1.2))), "Acc-4": dict(color=S.CONTEXT, ls=(0, (1.6, 1.0))),
       "CPU": dict(color=S.SLATE, ls=(0, (3.0, 1.2, 0.8, 1.2)))}  # Acc-3 dash-dot; Acc-4 (HBM3 server, cohort 2026-12-C0) short dash in context gray
MK = {"Sub-A": "o", "Sub-C": "s", "Sub-D": "D", "Sub-B": "^", "Sub-E": "v", "Sub-F": "P"}
DOUBLE_W, SINGLE_W = 7.16, 3.5
XLAB = "Whole-turn per-user rate (tok/s)"  # names the quantity (E2E average interactivity)


def by_model(m):
    return [s for s in SER if s["model"] == m]


def step_xy(fr, scale=1.0):
    """Staircase of the measured operating points: at x, the best throughput among frontier points
    with interactivity >= x (rendering of the PREREG step rule)."""
    fr = sorted(fr)
    xs, ys = [], []
    for i, (x, y) in enumerate(fr):
        if i == 0:
            xs.append(x)
            ys.append(y / scale)
        else:
            xs += [fr[i - 1][0], x]
            ys += [y / scale, y / scale]
    return xs, ys


PRINT_W = 6.64
XLIMS = [(0, 1150), (0, 445), (0, 182)]
X_TICKS = [[0, 250, 500, 750, 1000], [0, 100, 200, 300, 400], [0, 50, 100, 150]]
Y_LIMS = [(0, 70), (0, 115), (0, 28)]
Y_TICKS = [[0, 20, 40, 60], [0, 50, 100], [0, 5, 10, 15, 20, 25]]
R_YLIM = (0.75, 6.1)
GUIDE = 100  # tok/s per user, the dotted guide the caption names
assert GUIDE in [int(t) for t in TGT]

# layout in inches (figure height is the sum of these rows)
H = 2.94
LEFT_IN, GAP_IN = 0.56, 0.40
W_IN = (PRINT_W - LEFT_IN - 0.10 - 2 * GAP_IN) / 3
LANE_Y, LANE_H = 0.40, 0.84
TOP_Y, TOP_H = 1.52, 0.98


def save(fig):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, "fig_endpoints_modelview.%s" % ext), dpi=200)
    plt.close(fig)


def offset(ax, dx_pt, dy_pt):
    return mtransforms.offset_copy(ax.transData, fig=ax.figure, x=dx_pt, y=dy_pt, units="points")


def draw():
    fig = plt.figure(figsize=(PRINT_W, H))
    x0s = [LEFT_IN + i * (W_IN + GAP_IN) for i in range(3)]
    top = [fig.add_axes([x / PRINT_W, TOP_Y / H, W_IN / PRINT_W, TOP_H / H]) for x in x0s]
    bottom = [fig.add_axes([x / PRINT_W, LANE_Y / H, W_IN / PRINT_W, LANE_H / H]) for x in x0s]
    labels = {"data": [], "text": []}

    for i, model in enumerate(MODELS):
        draw_frontier_panel(top[i], model, series=SER, accelerator=ACC, markers=MK,
                            style=S, step_xy=step_xy, xlim=XLIMS[i], ylim=Y_LIMS[i],
                            xticks=X_TICKS[i], yticks=Y_TICKS[i], show_x=False)
        S.add_panel_header(fig, top[i], "abc"[i], mname(model), pad_in=0.05, letter_gap_in=0.14)
        guide = top[i].axvline(GUIDE, color=S.SLATE, lw=0.65, ls=(0, (1.2, 1.5)), zorder=1.1)
        guide.set_gid("reference-100-tok-s")
        if i == 1:
            # one label for the guide, in the open space right of it above panel b's curves
            labels["text"].append((top[i], S.halo_text(top[i], GUIDE, 0.80 * Y_LIMS[i][1], "%d tok/s" % GUIDE,
                                                       fontsize=S.FONT_TICK, color=S.MUTED, ha="left",
                                                       va="center", transform=offset(top[i], 3, 0))))
        if i == 0:
            top[i].set_ylabel("Output (thousand tok/s)")

        group = "G%d" % (i + 1)
        sub_a_old = next(s for s in by_model(model)
                         if s["sub"] == "Sub-A" and s["acc"] == "Acc-1")
        ceiling = max(p[0] for p in sub_a_old["frontier"])
        draw_ratio_panel(bottom[i], group, pairs=GP, step_series=STEP, style=S,
                         xlim=XLIMS[i], ylim=R_YLIM, xticks=X_TICKS[i],
                         yticks=[1, 2, 3, 4, 5], peak_x_end=ceiling,
                         add_rate_guide=True, point_size=3.3)
        bottom[i].axvspan(ceiling, XLIMS[i][1], color=S.GRID, alpha=0.78, zorder=0.1)
        # Redraw the source curves above the HBM4-only range tint.
        for line in bottom[i].lines:
            if line.get_gid() and line.get_gid().startswith("source-"):
                line.set_zorder(line.get_zorder() + 0.4)
        labels["text"].append((bottom[i], S.halo_text(bottom[i], (ceiling + XLIMS[i][1]) / 2, R_YLIM[1] - 0.12,
                                                      "HBM4 only", fontsize=S.FONT_TICK, color=S.MUTED,
                                                      ha="center", va="top")))
        pk = STEP[group]["peak_ratio"]
        # line-end label: beyond the end of the dashed ratio-of-peaks line, on its height
        labels["text"].append((bottom[i], S.halo_text(bottom[i], ceiling, pk, "peak %.2f×" % pk,
                                                      fontsize=S.FONT_TICK, color=S.BLUE, ha="left",
                                                      va="center", transform=offset(bottom[i], 6.0, 0))))
        target_data = [(float(t), value) for t, value in GP[group]["R_interp"].items()
                       if value is not None]
        tx, ty = target_data[-1]
        # above the last interpolated target; shifted left when that target sits on the dotted guide
        on_guide = int(tx) == GUIDE
        lab = bottom[i].annotate("%.1f×" % ty, xy=(tx, ty), xytext=((-2.5, 4.5) if on_guide else (0, 5.0)),
                                 textcoords="offset points", ha="right" if on_guide else "center",
                                 va="bottom", fontsize=S.FONT_LABEL, fontweight="bold",
                                 color=S.VERMILION, path_effects=S.white_halo(1.5))
        labels["text"].append((bottom[i], lab))
        if i == 0:
            bottom[i].set_ylabel("HBM4 / HBM3e")
            # "parity" is keyed in the panel-d legend on the header row, not labeled in the lane

    fig.text((x0s[0] + x0s[-1] + W_IN) / 2 / PRINT_W, 0.04 / H, XLAB, ha="center", va="bottom",
             fontsize=S.FONT_AXIS_LABEL, color=S.INK)
    S.add_panel_header(fig, bottom[0], "d", "Sub-A newer / older throughput at matched rate",
                       pad_in=0.05, letter_gap_in=0.14)
    rl = ratio_legend(S) + [Line2D([0], [0], color=S.CONTEXT, ls="-", lw=S.LW_REF, label="parity")]
    fig.legend(handles=rl, loc="lower right",
               bbox_to_anchor=((x0s[-1] + W_IN) / PRINT_W, (LANE_Y + LANE_H + 0.045) / H), ncol=3,
               frameon=False, fontsize=S.FONT_LABEL, handlelength=1.4, handletextpad=0.3,
               columnspacing=1.0, borderaxespad=0, borderpad=0)
    other_accs = sorted({s["acc"] for s in SER if s["sub"] != "Sub-A" and s["acc"] != "CPU"})
    # long handles so the HBM4 dash pattern shows on both sides of its marker
    top_leg = fig.legend(handles=frontier_legend(S, MK, ACC, other_accs, aname), loc="upper center",
                         bbox_to_anchor=(0.5, 0.995), ncol=8, frameon=False,
                         fontsize=S.FONT_LABEL, handlelength=1.9, handletextpad=0.3,
                         columnspacing=0.45, borderaxespad=0)

    # no label may sit on a plotted mark: every label box is tested against the axes' data vertices
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    pad = 1.0 * fig.dpi / 72
    for ax, t in labels["text"]:
        bb = t.get_window_extent(rend)
        for art in ax.lines + ax.collections:
            gid = art.get_gid() or ""
            if not gid.startswith("source-"):
                continue
            if hasattr(art, "get_offsets") and not hasattr(art, "get_xydata"):
                pts = ax.transData.transform(art.get_offsets())
                r = 2.4 * fig.dpi / 72
            else:
                pts = ax.transData.transform(art.get_xydata())
                r = 2.2 * fig.dpi / 72
            for px, py in pts:
                if bb.x0 - r - pad <= px <= bb.x1 + r + pad and bb.y0 - r - pad <= py <= bb.y1 + r + pad:
                    raise AssertionError("label %r touches %s" % (t.get_text(), gid))
    lb = top_leg.get_window_extent(rend)
    assert lb.x0 >= 0.03 * fig.dpi and lb.x1 <= fig.bbox.width - 0.03 * fig.dpi, "top legend overruns"
    save(fig)


if __name__ == "__main__":
    draw()
    print("wrote", os.path.join(HERE, "fig_endpoints_modelview.pdf"))
    PROV.write()

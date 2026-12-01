#!/usr/bin/env python3
"""Fig. 6, the Endpoints model view. Reads only results.json (written by analysis.py); computes
nothing new except formatting (throughput / 1e3 for axis units, the step drawing of each curve's
frontier).

Three small multiples (35B, 552B, largest MoE), linear axes, step frontiers, all curves, plus a fourth
panel with the Acc-2/Acc-1 throughput ratio against required interactivity (three pairs).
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

S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402

R = json.load(open(os.path.join(ROOT, "artifact", "analyses", "interactivity", "results.json")))["results"]
SER = R["fig_series"]["value"]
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

MODELS = ["35B MoE (3B active)", "552B MoE", "largest MoE"]
TITLE = {m: mname(m) for m in MODELS}
# accelerator -> hue and line dash (two channels, grayscale-safe); submitter -> marker
ACC = {"Acc-1": dict(color=S.BLUE, ls="-"), "Acc-2": dict(color=S.VERMILION, ls=(0, (4.0, 1.5))),
       "Acc-3": dict(color=S.TEAL, ls=(0, (4.0, 1.2, 1.0, 1.2))), "CPU": dict(color=S.SLATE, ls=(0, (3.0, 1.2, 0.8, 1.2)))}  # Acc-3 dash-dot, so dotted means only the 100 tok/s guide
MK = {"Sub-A": "o", "Sub-B": "s", "Sub-C": "D", "Sub-D": "^", "Sub-E": "v"}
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


FOCUS_SUB = "Sub-A"   # the submitter whose two system generations Section V-B compares
FADE = "#B8C0C9"      # other submitters drawn in light gray so the compared pair stands out


def draw_curve(ax, s, yscale, step=True, ms=22, lw=1.1, z=3, alpha=1.0, fade=False):
    # marker area 11 -> 22 pt^2 and edge 0.6 -> 0.9 pt so Sub-E and hollow (dominated) points read at print size
    st = dict(ACC[s["acc"]])
    if fade:  # reader test found the Sub-A HBM3e line hidden under other submitters' blue lines
        st["color"] = FADE
        lw, z = 0.9, 2
    if step:
        xs, ys = step_xy(s["frontier"], yscale)
    else:
        xs = [p[0] for p in sorted(s["frontier"])]
        ys = [p[1] / yscale for p in sorted(s["frontier"])]
    ax.plot(xs, ys, color=st["color"], ls=st["ls"], lw=lw, zorder=z, alpha=alpha, solid_joinstyle="miter")
    for p in s["points"]:
        ax.scatter([p["x"]], [p["tps"] / yscale], s=ms, marker=MK[s["sub"]], zorder=z + 1, linewidths=0.9,
                   facecolors=(st["color"] if p["frontier"] else S.WHITE), edgecolors=st["color"], alpha=alpha)


def legend_handles(models_present, drop_cpu=False):
    keep = [s for s in SER if s["model"] in models_present and not (drop_cpu and s["acc"] == "CPU")]
    accs = sorted({s["acc"] for s in keep}, key=lambda a: (a == "CPU", a))
    subs = sorted({s["sub"] for s in keep})
    h = [Line2D([0], [0], color=ACC[a]["color"], ls=ACC[a]["ls"], lw=1.2, label="%s %s" % (FOCUS_SUB, aname(a)))
         for a in accs if any(s["sub"] == FOCUS_SUB and s["acc"] == a for s in keep)]
    h += [Line2D([0], [0], color=FADE, ls=ACC[a]["ls"], lw=1.0, label="others, " + aname(a))
          for a in accs if any(s["sub"] != FOCUS_SUB and s["acc"] == a for s in keep)]
    # Submitter glyphs are filled, as the frontier points they mostly mark are,
    # so a Sub-A entry cannot be read as a dominated point.
    # The fill rule is stated in words on a neutral glyph.
    h += [Line2D([0], [0], color=S.INK, marker=MK[u], ls="none", ms=4.6, mfc=S.INK, mew=0.9, label=u) for u in subs]
    h += [Line2D([0], [0], color=S.SLATE, marker="o", ls="none", ms=4.6, mfc=S.SLATE, mew=0.9, label="filled: frontier (a to c)"),
          Line2D([0], [0], color=S.SLATE, marker="o", ls="none", ms=4.6, mfc=S.WHITE, mew=0.9, label="hollow: dominated (a to c)"),
          Line2D([0], [0], color=S.SLATE, marker="o", ls="none", ms=4.0, mfc=S.SLATE, mew=0.7, label="measured ratio (d)"),
          Line2D([0], [0], color=S.SLATE, marker="D", ls="-", lw=0.7, ms=3.4, mfc=S.WHITE, mew=0.8, label="interpolated at target (d)"),
          Line2D([0], [0], color=S.SLATE, ls=(0, (3.0, 1.6)), lw=0.8, label="ratio of peaks (d)")]
    return h


def kfmt(v, _):
    return "%g" % v


def save(fig):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, "fig_endpoints_modelview.%s" % ext), dpi=200)
    plt.close(fig)


def log_ticks(ax, axis, ticks):
    a = ax.xaxis if axis == "x" else ax.yaxis
    a.set_major_locator(FixedLocator(ticks))
    a.set_major_formatter(FuncFormatter(kfmt))
    a.set_minor_locator(NullLocator())


def model_panel(ax, m, logx=False, per_kw=False):
    S.style_axes(ax, grid_axis="both")
    for s in sorted(by_model(m), key=lambda s: (s["acc"] == "Acc-2", s["sub"])):
        if s["acc"] == "CPU" and not (logx or per_kw):
            continue  # invisible at linear scale; stated in the panel note and the caption instead
        if per_kw:
            s = dict(s, frontier=[[x, y / s["rated_kw"]] for x, y in s["frontier"]],
                     points=[dict(p, tps=p["tps"] / s["rated_kw"]) for p in s["points"]])
            draw_curve(ax, s, 1.0)
        else:
            draw_curve(ax, s, 1e3, fade=(s["sub"] != FOCUS_SUB and not per_kw and not logx))
    ax.set_title(TITLE[m], loc="left", fontsize=S.FONT_PANEL_TITLE, pad=4)
    ax.set_xlabel(XLAB)
    if logx:
        ax.set_xscale("log")
    else:
        ax.set_xlim(left=0)
    if per_kw:
        ax.set_yscale("log")
    else:
        ax.set_ylim(bottom=0)


READ_AT = 100  # tok/s per user; the rate at which Section V-A reads the share of peak (a preset target)
assert READ_AT in TGT


def read_line(ax, first=False, yfrac=0.985):
    """vertical guide at the per-user rate the text reads, so the quoted shares can be found."""
    ax.axvline(READ_AT, color=S.MUTED, lw=0.7, ls=(0, (1.2, 1.4)), zorder=1)
    y1 = ax.get_ylim()[1]
    S.halo_text(ax, READ_AT, y1 * yfrac, " %d tok/s" % READ_AT if first else " %d" % READ_AT, fontsize=S.FONT_TICK,
                color=S.MUTED, ha="left", va="top")
PAIR_LABEL_AT = {"35B MoE (3B active)": (0.258, 0.265, "left", "\n"), "552B MoE": (0.165, 0.27, "right", "\n")}


def pair_labels(ax, m):
    """direct labels on the compared pair (Sub-A on the HBM3e tray and on the HBM4 tray)."""
    for s in by_model(m):
        if s["sub"] != FOCUS_SUB or s["acc"] not in ("Acc-1", "Acc-2"):
            continue
        x, y = max(sorted(s["frontier"]), key=lambda p: p[1])  # peak point
        lab = "%s %s" % (FOCUS_SUB, aname(s["acc"]).split()[0])
        dx = (ax.get_xlim()[1] - ax.get_xlim()[0]) * 0.03
        # in panels a and b the HBM3e label beside its peak sat across the HBM4 curve;
        # it moves to clear space under the HBM4 curve (placement only, in axes fractions)
        if s["acc"] == "Acc-1" and m in PAIR_LABEL_AT:
            fx, fy, ha, sep = PAIR_LABEL_AT[m]
            S.halo_text(ax, fx, fy, lab.replace(" ", sep, 1), ha=ha, va="center", fontsize=S.FONT_TICK, color=ACC[s["acc"]]["color"],
                        zorder=3.6, transform=ax.transAxes)
            continue
        # zorder 3.6 keeps the label halo under Sub-A's markers (zorder 4), so it no
        # longer erases filled frontier points (they read as hollow, i.e. dominated)
        S.halo_text(ax, x + dx, y / 1e3, lab, ha="left", va="center", fontsize=S.FONT_TICK, color=ACC[s["acc"]]["color"],
                    zorder=3.6)


def notes(ax, m, logx=False, per_kw=False):
    """In-panel notes that the legend cannot carry: system size where it differs; the CPU ceiling."""
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    if m == "largest MoE":
        acc = {s["sub"] + " " + s["acc"]: s["accelerators"] for s in by_model(m)}
        small = sorted(k for k, v in acc.items() if v == min(acc.values()))
        txt = "%s: %d acc.\nothers: %d acc." % (", ".join(k.split()[0] for k in small), min(acc.values()), max(acc.values()))
        xt = (x0 * (x1 / x0) ** 0.62) if logx else x0 + 0.55 * (x1 - x0)
        yt = (y0 * (y1 / y0) ** 0.80) if per_kw else y0 + 0.80 * (y1 - y0)
        S.halo_text(ax, xt, yt, txt, fontsize=S.FONT_LABEL, color=S.MUTED, ha="left", va="center")
    if m.startswith("35B"):
        cpu = [s for s in by_model(m) if s["acc"] == "CPU"]
        if cpu:
            xt, yt = max(cpu[0]["frontier"], key=lambda p: p[0])
            ycpu = (yt / cpu[0]["rated_kw"]) if per_kw else yt / 1e3
            if logx:
                S.halo_text(ax, xt * 1.25, ycpu, "CPU ceiling %d" % round(xt), fontsize=S.FONT_LABEL,
                            color=ACC["CPU"]["color"], ha="left", va="center")
            else:
                # right-aligned inside the axes on three lines (the two-line note ran into panel b)
                # the CPU curve is not drawn at linear scale; the note says so
                S.halo_text(ax, x0 + 0.98 * (x1 - x0), y0 + 0.80 * (y1 - y0),
                            "Not drawn: CPU server\n(Sub-C), at most\n%d tok/s per user" % round(xt),
                            fontsize=S.FONT_LABEL, color=S.MUTED, ha="right", va="center")


def ratio_panel(ax):
    """ratios of measured points only (stepcost fig7d_series.acc1_anchored_points): each measured
    Acc-1 frontier point against the best measured Acc-2 throughput at the same or higher interactivity
    (step rule, conservative for Acc-2). No interpolation and no connecting line.
    one encoding across the figure. Every pair here is Sub-A's, so every mark is Sub-A's circle
    (shape = submitter, as in panels a to c); the model is carried by fill color and an inline label, never
    by shape. The ratio-of-peaks band (1.83 to 1.88, too thin to see as a fill) is drawn as a dashed line
    pair with its own label."""
    S.style_axes(ax, grid_axis="both")
    # model -> fill hue, chosen outside the accelerator hues and the legend's neutral glyphs so no legend
    # entry maps onto a model; grayscale-distinct (dark, mid, light with a dark edge). Label text in a darker tone.
    TONE = {"G1": dict(mfc=S.INK, mec=S.INK, tc=S.INK),
            "G2": dict(mfc="#E0A93B", mec=S.INK, tc="#8A5A0B"),
            "G3": dict(mfc="#7B4FA0", mec="#7B4FA0", tc="#6A3F8E")}
    # group -> model of the pair (stepcost unit); label text is the model's short public name
    LAB = {"G1": (mname(PAIR_MODEL["G1"], False), 520, 4.95), "G2": (mname(PAIR_MODEL["G2"], False), 260, 1.58),
           "G3": (mname(PAIR_MODEL["G3"], False), 50, 5.0)}
    for g in ["G1", "G2", "G3"]:
        # the interpolated ratio at the preset per-user targets (the values Section V-B quotes),
        # hollow diamonds joined by a thin line; the value at the fastest target both curves reach is printed
        ri = GP[g]["R_interp"]
        pts = [(int(t), v) for t, v in ri.items() if v is not None]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=TONE[g]["tc"], lw=0.7, zorder=2.6,
                marker="D", ms=3.6, mfc=S.WHITE, mec=TONE[g]["tc"], mew=0.8)
        mp = STEP[g]["acc1_anchored_points"]
        ax.plot([p[0] for p in mp], [p[1] for p in mp], ls="none", ms=4.6, mew=0.7, zorder=3,
                marker=MK["Sub-A"], mfc=TONE[g]["mfc"], mec=TONE[g]["mec"])
        t, xt, yt = LAB[g]
        S.halo_text(ax, xt, yt, t, fontsize=S.FONT_LABEL, color=TONE[g]["tc"], ha="center", va="center")
    pk = [STEP[g]["peak_ratio"] for g in STEP]
    # one ratio-of-peaks line per pair, in that pair's model color
    for g in ["G1", "G2", "G3"]:
        ax.axhline(STEP[g]["peak_ratio"], color=TONE[g]["tc"], lw=0.8, ls=(0, (3.0, 1.6)), zorder=2, alpha=0.9)
    ax.axhline(1.0, color=S.CONTEXT, lw=S.LW_REF, ls="-", zorder=1)  # parity, solid, so "dotted" is unambiguous
    S.halo_text(ax, 17, 1.0, "parity", ha="left", va="bottom", fontsize=S.FONT_TICK, color=S.MUTED)
    # panel d's encodings are listed in the shared legend, marked (d)
    ax.set_xscale("log")
    ax.set_xlim(15, 700)
    log_ticks(ax, "x", [t for t in TGT if t >= 25] + [500])
    ax.set_ylim(0, 6.3)
    ax.set_xlabel(XLAB)  # same quantity and label as panels a to c; the caption says "required"
    # memory type names the two tray classes (both are rack-scale GPU trays; Table I notes)
    t2, t1 = aname("Acc-2").split()[0], aname("Acc-1").split()[0]
    assert aname("Acc-2").split()[1:] == aname("Acc-1").split()[1:] == ["tray"]
    # the pairs also differ in software (kernels, serving-stack branch, clocks), so the
    # panel names the system generations and keeps the memory type only as the tray identifier
    ax.set_ylabel("Newer / older platform throughput")
    ax.set_title("Newer / older, Sub-A", loc="left", fontsize=S.FONT_PANEL_TITLE, pad=4)


def letters(axes):
    for i, ax in enumerate(axes):
        ax.text(-0.03, 1.035, "abcd"[i], transform=ax.transAxes, fontsize=S.FONT_PANEL_LETTER, fontweight="bold",
                ha="right", va="bottom", color=S.INK)


def bottom_legend(fig, y=0.0, drop_cpu=False):
    fig.legend(handles=legend_handles(MODELS, drop_cpu=drop_cpu), loc="lower center", ncol=7, frameon=False, bbox_to_anchor=(0.5, y),
               handletextpad=0.25, columnspacing=0.9, handlelength=1.9, fontsize=S.FONT_LABEL)


def draw(with_ratio=True, logx=False, per_kw=False):
    n = 4 if with_ratio else 3
    fig = plt.figure(figsize=(DOUBLE_W, 2.55))
    left, gap = 0.068, 0.062
    w = (0.972 - left - gap * (n - 1)) / n  # right margin (audit: panel d title touched the page edge)
    axes = [fig.add_axes([left + i * (w + gap), 0.31, w, 0.58]) for i in range(n)]  # room for a two-row legend
    for ax, m in zip(axes, MODELS):
        model_panel(ax, m, logx=logx, per_kw=per_kw)
        if logx:
            lo = min(p[0] for s in by_model(m) for p in s["frontier"])
            hi = ax.get_xlim()[1]
            cand = [1, 10, 100, 1000] if hi / lo > 10 ** 2.5 else [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
            ticks = [t for t in cand if lo / 1.3 <= t <= hi]
            log_ticks(ax, "x", ticks)
        if per_kw:
            yl = ax.get_ylim()
            log_ticks(ax, "y", [t for t in [10, 20, 50, 100, 200, 500, 1000, 2000, 5000] if yl[0] <= t <= yl[1]])
        notes(ax, m, logx=logx, per_kw=per_kw)
        if with_ratio and not (logx or per_kw):
            read_line(ax, first=(m == MODELS[0]), yfrac=(0.62 if m == MODELS[2] else 0.10))  # c label clear of "Sub-A HBM4"
            pair_labels(ax, m)
    axes[0].set_ylabel("Output tok/s per rated kW" if per_kw else "System output tok/s (thousands)")
    if with_ratio:
        ratio_panel(axes[3])
    letters(axes)
    bottom_legend(fig, drop_cpu=not (logx or per_kw))
    save(fig)


if __name__ == "__main__":
    draw()
    print("wrote", os.path.join(HERE, "fig_endpoints_modelview.pdf"))
    PROV.write()

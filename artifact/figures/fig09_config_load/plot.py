#!/usr/bin/env python3
"""Section V-D figure (fig:endpoints-config), ported from the team config draft. Reads only
artifact/analyses/config_load/results.json; computes nothing except unit
formatting (throughput / 1e3) and the shading fraction k/n of each matrix cell.

(a) One curve (example_points): system throughput against E2E interactivity, both log scale, a thin gray line joining
    measured points in concurrency order. Marker color gives the decode attention technique the point declares, marker
    shape the accelerators it engages. Text labels name each contiguous run of one deployment (example_deployments).
(b) How often each declared setting takes more than one value along a curve, by deployment scale (change_matrix):
    cell text k/n, k curves that change the setting out of n that declare it; shading proportional to k/n.
Writes fig_config.pdf and fig_config.png next to this script. Run: <venv>/bin/python -I plot.py
"""
import json
import os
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
from matplotlib.colors import to_rgb  # noqa: E402
from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter  # noqa: E402

R = json.load(open(os.path.join(ROOT, "artifact", "analyses", "config_load", "results.json")))["results"]
EXC = R["example_curve"]["value"]
PTS = R["example_points"]["value"]
DEPS = R["example_deployments"]["value"]
MAT = R["change_matrix"]["value"]
# platform paper label (e.g. Tray A) from endpoints display_names: the unit's "<mem> tray platform" is short "<mem> tray"
_CLS = json.load(open(os.path.join(ROOT, "artifact", "analyses", "endpoints", "results.json")))["results"][
    "display_names"]["value"]["accelerator_classes"]
_short = EXC["platform"].replace(" tray platform", " tray").replace(" eight-accelerator server", " server")
PLAT = next(v["paper_label"] for v in _CLS.values() if v["short"] == _short)

W, H = 3.4, 3.6
fig = plt.figure(figsize=(W, H))
axA = fig.add_axes([0.155, 0.455, 0.82, 0.47])
axB = fig.add_axes([0.355, 0.03, 0.635, 0.215])

# ---------------------------------------------------------------- (a)
TECH_COLOR = {"context parallel x8": S.BLUE, "context parallel x16": S.TEAL, "attention data parallel x16": S.VERMILION}
techs = [q["groups"][1] for q in PTS]
for q in PTS:
    assert q["mode"] == "disaggregated"
xs = [q["e2e_interactivity"] for q in PTS]
ys = [q["tps"] / 1e3 for q in PTS]
axA.plot(xs, ys, color=S.CONTEXT, lw=0.7, zorder=2)
eng_vals = sorted({q["engaged"] for q in PTS})
assert len(eng_vals) == 2
MARK = {eng_vals[0]: "o", eng_vals[1]: "s"}
for q in PTS:
    dec = q["groups"][1]
    tech = (f"attention data parallel x{dec['acc']}" if dec["attn_dp"] else f"context parallel x{dec['cp']}")
    col = TECH_COLOR[tech]
    m = MARK[q["engaged"]]
    filled = q["engaged"] == eng_vals[0]
    axA.scatter([q["e2e_interactivity"]], [q["tps"] / 1e3], s=22 if m == "o" else 20, marker=m,
                facecolor=col if filled else "white", edgecolor=col, lw=1.0, zorder=4)

axA.set_xscale("log")
axA.set_yscale("log")
axA.set_xlim(13, 150)
axA.set_ylim(0.7, 20)
axA.xaxis.set_major_locator(FixedLocator([15, 20, 30, 50, 70, 100]))
axA.xaxis.set_minor_locator(NullLocator())
axA.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
axA.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10, 20]))
axA.yaxis.set_minor_locator(NullLocator())
axA.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
S.style_axes(axA, grid_axis="both")
axA.set_xlabel("E2E interactivity (tokens/s per user)", labelpad=1.5)
axA.set_ylabel("System throughput (k tokens/s)", labelpad=2)


def dep_text(d):
    p, dl = d["layout"].split(" | ")
    pw, pa = p[2:].split("x")
    dw, da = dl[2:].split("x")
    pre = f"prefill {pw}×{pa}"
    dec_t = d["decode"].replace(" x", " ×").replace("attention data parallel", "attn. data par.").replace(
        "context parallel", "context par.")
    return f"{pre}, decode {dw}×{da}\n{dec_t}"


# one label per decode technique, merging contiguous deployment runs that share it (formatting only)
groups = []
for d in DEPS:
    if groups and groups[-1]["decode"] == d["decode"]:
        g = groups[-1]
        g["c"][1] = d["concurrency"][1]
        g["layouts"].append(d["layout"])
    else:
        groups.append({"decode": d["decode"], "c": list(d["concurrency"]), "layouts": [d["layout"]]})


def rng(vals):
    vals = sorted(set(vals))
    if len(vals) == 1:
        return f"{vals[0]}"
    return f"{vals[0]} or {vals[1]}" if len(vals) == 2 else f"{vals[0]}\u2013{vals[-1]}"


def glabel(g):
    pw = [int(l.split(" | ")[0][2:].split("x")[0]) for l in g["layouts"]]
    pa = [int(l.split(" | ")[0][2:].split("x")[1]) for l in g["layouts"]]
    dw = [int(l.split(" | ")[1][2:].split("x")[0]) for l in g["layouts"]]
    da = [int(l.split(" | ")[1][2:].split("x")[1]) for l in g["layouts"]]
    tech = g["decode"].replace(" x", " \u00d7").replace("attention data parallel", "data parallel")
    return (f"C = {g['c'][0]}\u2013{g['c'][1]}: prefill {rng(pw)}\u00d7{rng(pa)}, decode {rng(dw)}\u00d7{rng(da)}\n"
            f"attention: {tech}")


assert [g["decode"] for g in groups] == list(TECH_COLOR), [g["decode"] for g in groups]
pos = {"context parallel x8": (14.0, 0.76, "left", "bottom"),
       "context parallel x16": (150.0, 4.1, "right", "top"),
       "attention data parallel x16": (14.0, 15.6, "left", "bottom")}
for g in groups:
    x, y, ha, va = pos[g["decode"]]
    S.halo_text(axA, x, y, glabel(g), ha=ha, va=va, fontsize=S.FONT_LABEL, color=TECH_COLOR[g["decode"]], linespacing=1.05)

# legend for marker shape (accelerators engaged)
hand = [axA.scatter([], [], marker=MARK[e], s=20, facecolor=(S.MUTED if e == eng_vals[0] else "white"),
                    edgecolor=S.MUTED, lw=1.0) for e in eng_vals]
leg = axA.legend(hand, [f"{e} accelerators" for e in eng_vals], loc="upper right", bbox_to_anchor=(1.0, 1.02),
                 frameon=False, fontsize=S.FONT_LABEL, handletextpad=0.2, borderaxespad=0.1, labelspacing=0.25)
for t in leg.get_texts():
    t.set_color(S.MUTED)
S.add_panel_header(fig, axA, "a", f"{EXC['anon']} {EXC['model']}, {PLAT}")

# ---------------------------------------------------------------- (b)
GROUPS = list(MAT.keys())
ROWLAB = {"more than 8 accelerators": "More than 8 accel.",
          "eight-accelerator server": "Eight-accel. server",
          "one 4-accelerator tray": "One 4-accel. tray",
          "CPU server": "CPU server"}
COLS = [("mode", "Disagg."), ("layout", "Worker\nlayout"), ("attn_shard", "Attn.\nsplit"), ("engaged", "Accels.\nused"),
        ("drafter", "Draft\nlength"), ("dec_batch", "Batch\nlimit")]
nR, nC = len(GROUPS), len(COLS)
base = to_rgb(S.BLUE)
for i, g in enumerate(GROUPS):
    for j, (k, _) in enumerate(COLS):
        v, n = MAT[g][k]["varies"], MAT[g][k]["declared"]
        if n == 0:
            axB.add_patch(plt.Rectangle((j, i), 1, 1, facecolor="white", edgecolor=S.GRID, lw=0.6))
            axB.text(j + 0.5, i + 0.5, "–", ha="center", va="center", fontsize=7, color=S.CONTEXT)
            continue
        f = v / n
        fc = tuple(1 - f * 0.85 * (1 - c) for c in base)
        axB.add_patch(plt.Rectangle((j, i), 1, 1, facecolor=fc, edgecolor="white", lw=1.0))
        axB.text(j + 0.5, i + 0.5, f"{v}/{n}", ha="center", va="center", fontsize=7,
                 color="white" if f > 0.6 else S.INK)
axB.set_xlim(0, nC)
axB.set_ylim(nR, 0)
axB.set_xticks([j + 0.5 for j in range(nC)])
axB.set_xticklabels([c for _, c in COLS], fontsize=S.FONT_LABEL, color=S.INK, linespacing=0.95)
axB.xaxis.tick_top()
axB.tick_params(axis="x", length=0, pad=1.5)
axB.set_yticks([i + 0.5 for i in range(nR)])
axB.set_yticklabels([f"{ROWLAB[g]} ({MAT[g]['n_curves']})" for g in GROUPS], fontsize=7, color=S.INK)
axB.tick_params(axis="y", length=0, pad=2)
for sp in axB.spines.values():
    sp.set_visible(False)
fig.text(0.02, 0.322, "b", fontsize=S.FONT_PANEL_LETTER, fontweight="bold", color=S.INK, ha="left", va="bottom")
fig.text(0.02 + 0.16 / W, 0.322, "Curves that change each setting with load", fontsize=S.FONT_PANEL_TITLE,
         fontweight="bold", color=S.INK, ha="left", va="bottom")

fig.savefig(os.path.join(HERE, "fig_config.pdf"))
fig.savefig(os.path.join(HERE, "fig_config.png"), dpi=200)
print("wrote fig_config.pdf, fig_config.png")
PROV.write()

#!/usr/bin/env python3
"""Figure 7 (Sec. V-B, paper label fig:endpoints-config): the declared configuration changes from load point
to load point along one Endpoints v1.0 curve. Column width.

this is panel (b) of the former Fig. 9,
redrawn as its own figure from the same results key. Top: system throughput (thousands of tokens/s) per load
point, markers only, since each point is a separately declared configuration. Bottom: one strip per declared
setting (prefill pool, decode pool, drafter length, trays in use), one cell per load point; a cell is tinted
when its value differs from the point to its left. Prefill and decode cells read workers x accelerators per worker (workers are ranks; one group may hold several).

Reads only results.json: findings-curves (fig6b_series, the drawn curve) and endpoints (table2_rows, only to
name the curve's accelerator class; display_names gives the printed model name and the
accelerator class by technology). Computes nothing new: throughput / 1e3 for the
axis, the pool cell text parsed from the stored partition string, and the change test between neighbors.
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

S.ensure_deterministic_env()
S.apply_isca_rcparams()
import matplotlib.pyplot as plt  # noqa: E402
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

W, H = 3.50, 2.86
fig = plt.figure(figsize=(W, H))
L, R_ = 0.50 / W, 0.03 / W  # left room for the strip names and the y label; right margin
axt = fig.add_axes([L, 1.86 / H, 1 - L - R_, 0.68 / H])
S.style_axes(axt, grid_axis="y")
xs = list(range(n))
axt.plot(xs, [p["sys_tps"] / 1e3 for p in P], color=S.VERMILION, ls="none", marker="o", ms=3.6, zorder=3)  # HBM4 red, as in Fig. 6
axt.set_ylabel("System tok/s\n(thousands)", labelpad=3)
axt.set_xlim(-0.5, n - 0.5)
axt.set_xticks(xs)
axt.tick_params(axis="x", length=0, labelbottom=False)
ymax = max(p["sys_tps"] for p in P) / 1e3
axt.set_ylim(0, ymax * 1.15)
axt.yaxis.set_major_locator(FixedLocator([0, 10, 20]))
S.halo_text(axt, -0.35, ymax * 1.13, f"{Bv['submitter_label']}, {ACC_TXT}, {MODEL_TXT},\n"
            f"{Bv['accelerators_provisioned']} acc. provisioned, {n} points", ha="left", va="top",
            fontsize=S.FONT_LABEL, color=S.MUTED, linespacing=1.05)

axs = fig.add_axes([L, 0.50 / H, 1 - L - R_, 1.28 / H], sharex=axt)
for sp in ("top", "right", "left", "bottom"):
    axs.spines[sp].set_visible(False)


def pool(part, which):
    m = re.search(which + r" (\d+)x(\d+)", part)
    return f"{m.group(1)}×{m.group(2)}"


strips = [
    ("Prefill", [pool(p["partition"], "prefill") for p in P]),
    ("Decode", [pool(p["partition"], "decode") for p in P]),
    ("Drafter", [str(p["drafter_len"]) for p in P]),
    ("Trays", [str(p["nodes_used"]) for p in P]),
    ("Acc. used", [str(PU_PTS[p["concurrency"]]) for p in P]),  # accelerators in pools of the provisioned total
]
CHG = "#E3A898"   # value differs from the previous load point
SAME = "#F1F3F5"
print("strip grayscale luma:", {k: round(sum(w * int(c[j:j + 2], 16) / 255 for w, j in
                                              ((0.299, 1), (0.587, 3), (0.114, 5))), 3)
                                for k, c in (("changed", CHG), ("same", SAME))})
for r, (name, vals) in enumerate(strips):
    y = len(strips) - 1 - r
    for i, v in enumerate(vals):
        changed = i > 0 and v != vals[i - 1]
        axs.add_patch(plt.Rectangle((i - 0.47, y - 0.42), 0.94, 0.84, facecolor=CHG if changed else SAME,
                                    edgecolor="none", zorder=1))
        axs.text(i, y, v, ha="center", va="center", fontsize=6.3, color=S.INK, zorder=2)
    axs.text(-0.58, y, name, ha="right", va="center", fontsize=S.FONT_LABEL, color=S.INK)
axs.set_ylim(-0.6, len(strips) - 0.4)
axs.set_yticks([])
axs.set_xticks(xs)
axs.set_xticklabels([f"{p['concurrency']:,}" for p in P], rotation=90, fontsize=S.FONT_TICK)
axs.tick_params(axis="x", length=0, pad=1.5)
axs.set_xlabel("Concurrency (sessions), evenly spaced, not to scale", labelpad=2)
S.add_panel_header(fig, axt, "", "Declared configuration changes with load", pad_in=0.10)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
fig.savefig(OUT + ".pdf", metadata={"CreationDate": None})
fig.savefig(OUT + ".png", dpi=300)
print("wrote", OUT + ".pdf", OUT + ".png")
PROV.write()

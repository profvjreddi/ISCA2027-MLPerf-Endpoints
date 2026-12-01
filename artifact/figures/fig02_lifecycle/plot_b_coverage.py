#!/usr/bin/env python3
"""Lesson 1 figure, panel b: suite coverage per round (full-width compact strip, two strips side by side).

Reads only artifact/analyses/lesson1/results.json (written by analysis.py); types no data value.
Series, all from coverage_by_round[round]:
  families_offered               gray bars, left strip (families axis)
  median_families_per_submitter  blue dots, left strip (same families axis)
  mean_coverage_frac             vermilion line, right strip, its own 0..1 axis (no twin axis)
Writes artifact/figures/fig02_lifecycle/fig_suite_coverage.{pdf,png}.
Run: /usr/local/bin/python3 plot_b_coverage.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:lifecycle (b)")

S.ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

S.apply_isca_rcparams()
res = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson1", "results.json")))["results"]
rounds = res["inf_rounds"]["value"]
cov = res["coverage_by_round"]["value"]
OUTSTEM = os.path.join(HERE, "fig_suite_coverage")

x = np.arange(len(rounds))
offered = [cov[r]["families_offered"] for r in rounds]
medfam = [cov[r]["median_families_per_submitter"] for r in rounds]
meancov = [cov[r]["mean_coverage_frac"] for r in rounds]

# full-width compact strip under the full-width heatmap (FLOW.md: heatmap full width). The two strips sit
# side by side, families on the left and mean coverage on the right, with one legend row above. Layout in inches
# (placement only, not data).
W, H = 4.62, 1.42  # narrower, panel (c) half-life sits to its right
B_IN, AX_H = 0.20, 0.90
LA, RA = 0.36, 2.66     # left edges of the two strips
AW = 1.92               # strip width
fig = plt.figure(figsize=(W, H))
axb = fig.add_axes([LA / W, B_IN / H, AW / W, AX_H / H])
axc = fig.add_axes([RA / W, B_IN / H, AW / W, AX_H / H])

# left strip: families
axb.bar(x, offered, width=0.62, color=S.CONTEXT, alpha=0.55, zorder=2)
axb.plot(x, medfam, "o", ms=3.6, color=S.BLUE, zorder=4)
axb.set_ylim(0, 12)
axb.set_yticks([0, 4, 8, 12])
axb.set_ylabel("Families", labelpad=3)
S.style_axes(axb, grid_axis="y")

# right strip: mean coverage fraction on its own 0..1 axis
axc.plot(x, meancov, "-", color=S.VERMILION, lw=S.LW_DATA, zorder=5)
axc.plot(x, meancov, "o", ms=2.4, color=S.VERMILION, zorder=5)
axc.set_ylim(0, 1)
axc.set_yticks([0, 0.5, 1.0])
axc.set_yticklabels(["0", "0.5", "1"])
axc.set_ylabel("Mean coverage", labelpad=3)
S.style_axes(axc, grid_axis="y")
for a_ in (axb, axc):
    a_.set_xlim(-0.6, len(rounds) - 0.4)
    a_.set_xticks(x)
    a_.set_xticklabels(list(rounds), fontsize=5.4, rotation=90, color=S.INK)  # larger, darker (reader test)
    a_.tick_params(axis="x", length=0, pad=2)

handles = [Patch(facecolor=S.CONTEXT, alpha=0.55, label="Families offered"),
           Line2D([0], [0], marker="o", ls="none", ms=3.6, color=S.BLUE, label="Median families per submitter"),
           Line2D([0], [0], color=S.VERMILION, lw=S.LW_DATA, marker="o", ms=2.4,
                  label="Mean coverage (right)")]
leg = fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(LA / W - 0.01, 1.0), frameon=False, ncol=3,
                 handlelength=2.0, borderaxespad=0.1, columnspacing=0.9, fontsize=S.FONT_LABEL)
for t in leg.get_texts():
    t.set_color(S.INK)

fig.savefig(OUTSTEM + ".pdf")
fig.savefig(OUTSTEM + ".png", dpi=300)
print("wrote", OUTSTEM + ".pdf", OUTSTEM + ".png")
PROV.write()

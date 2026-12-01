#!/usr/bin/env python3
"""Lesson 1 figure, panel c: model half-life as snapshot survival.

Share of a snapshot's workloads still measured against months after the snapshot, for MLPerf Inference
datacenter, MLPerf Training, and SPEC CPU, with the one-half line and each suite's half-life marked on it.
Reads only artifact/analyses/halflife/results.json (survival_series, headline adds the tpc and\nspec_family series, computed there from curated, quote-sourced lists in artifact/sources/benchmark_renewal/). Types no data value; the x
limit and label positions are layout. The half-life dot is placed at (halflife_months, 0.5); the half-life is
computed on a finer grid than the monthly series drawn, so a dot can sit slightly off the drawn step.
Writes artifact/figures/fig02_lifecycle/fig_halflife.{pdf,png}.
Run: /usr/local/bin/python3 plot_c_halflife.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:lifecycle (c)")

S.ensure_deterministic_env()
import matplotlib.pyplot as plt  # noqa: E402

S.apply_isca_rcparams()
H_ = json.load(open(os.path.join(ROOT, "artifact", "analyses", "halflife", "results.json")))["results"]
sv = H_["survival_series"]["value"]
hd = H_["headline"]["value"]
OUTSTEM = os.path.join(HERE, "fig_halflife")

W, H = 2.38, 1.42
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0.40 / W, 0.30 / H, 1.88 / W, 0.98 / H])
S.style_axes(ax, grid_axis="y")
# TPC and SPEC family-wide added (curated, quote-sourced entry/exit months; halflife analysis), on a log
# time axis so that 24 months and 220 months both read. MLPerf solid, classic benchmarks dashed. Half-life values
# are printed in the caption, not in the legend.
TPC_C, SPECF_C = "#8C6D46", "#9A7FB5"
DASH = (0, (3, 1.3))
SER = [("trn", "Training", S.TEAL, "-"), ("inf_datacenter", "Inference", S.BLUE, "-"),
       ("spec_family", "SPEC family", SPECF_C, DASH), ("spec", "SPEC CPU", S.SLATE, "-"),
       ("tpc", "TPC", TPC_C, DASH)]
XMIN, XMAX = 6, 300
for k, lab, c, ls in SER:
    s = sv[k]
    yk = "snapshot_avg_frac_still_measured"
    m = [x for x, y in zip(s["months"], s[yk]) if y is not None and XMIN <= x <= XMAX]
    y = [y for x, y in zip(s["months"], s[yk]) if y is not None and XMIN <= x <= XMAX]
    ax.step(m, y, where="post", color=c, lw=1.0 if ls == "-" else 0.9, ls=ls, label=lab)
    hl = hd[k]["halflife_months"]
    if hl is not None:
        dash = ls != "-"
        ax.plot([hl], [0.5], "o", color=c, ms=3.0, zorder=5, mfc=(S.WHITE if dash else c), mew=0.9)
ax.axhline(0.5, color=S.MUTED, ls=(0, (1.2, 1.4)), lw=0.7, zorder=1)
ax.set_xscale("log")
ax.set_xlim(XMIN, XMAX)
ax.set_xticks([6, 12, 24, 60, 120, 240])
ax.set_xticklabels(["6", "12", "24", "60", "120", "240"])
ax.minorticks_off()
ax.set_ylim(0, 1.5)  # headroom above 1 holds the legend
ax.set_yticks([0, 0.5, 1.0])
ax.set_yticklabels(["0", "0.5", "1"])
ax.tick_params(axis="x", labelsize=5.6)
ax.set_xlabel("Months after snapshot (log scale)", labelpad=1)
ax.set_ylabel("Still measured", labelpad=2)
ax.legend(loc="upper left", ncol=3, fontsize=S.FONT_TICK - 0.6, frameon=False, handlelength=1.1,
          columnspacing=0.5, handletextpad=0.25, borderaxespad=0.1, labelspacing=0.15)
fig.savefig(OUTSTEM + ".pdf")
fig.savefig(OUTSTEM + ".png", dpi=300)
print("wrote", OUTSTEM + ".pdf", OUTSTEM + ".png")
PROV.write()

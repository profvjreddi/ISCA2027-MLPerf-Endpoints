#!/usr/bin/env python3
"""Fig. 2: model lifecycle and model half-life, as one composite figure (panels a, b).

(a) Heatmap of Closed datacenter MLPerf Inference. Rows are the Inference model families, named by their
public model names (lesson1 family_public_names) and grouped by workload type (generations type_definitions:
family_type and the type names). Columns are the Closed datacenter rounds (lesson1 inf_rounds), banded by era
(generations era_rounds). Two blocks share one row scale: Gen I on the left, Gen II then Gen III on the right.
Each cell prints the number of distinct Closed datacenter submitters of that family in that round (lesson1
submitters_matrix), and the cell's shade encodes the same number (count / max count). A vermilion bar just past
a retired family's last cell marks its exit round, and the number beside it is the family's final/peak
submitters (lesson1 lifecycle.final_over_peak, two decimals). Gen III rows are unshaded before their era, and
families whose first round is the latest round get a framed cell, a dotted leader, and a "first round" bracket.
A strip under the heatmap, on its own month axis, marks each suite's first Gen III workload (suites_state
era_boundaries.stateful_entries_by_suite), each month's entries centered in their month bin.
(b) Snapshot survival on a log month axis (halflife survival_series), with each series' half-life marked on
the 0.5 line and printed in its legend entry (halflife headline.<series>.halflife_months). A suite-coverage panel
(lesson1 coverage_by_round) was removed after the 2026-12-09 author meeting; the paper states that result in text.

The Gen III type name, its era header, and the strip title all come from type_definitions.names; no label is
typed here. Reads only results.json files; types no data value.
Writes artifact/figures/fig02_lifecycle/fig_lifecycle.{pdf,png}.
Run: /usr/local/bin/python3 plot.py
"""
import calendar
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "artifact", "common"))
import isca_style as S  # noqa: E402

import provenance  # noqa: E402
PROV = provenance.start(__file__, label="fig:lifecycle and fig:halflife")

# Pin PYTHONHASHSEED and SOURCE_DATE_EPOCH so the PDF's creation date and font-subset bytes repeat run to run.
S.ensure_deterministic_env()
import matplotlib.patheffects as pe  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

S.apply_isca_rcparams()

L1 = json.load(open(os.path.join(ROOT, "artifact", "analyses", "lesson1", "results.json")))["results"]
GN = json.load(open(os.path.join(ROOT, "artifact", "analyses", "generations", "results.json")))["results"]
rounds = L1["inf_rounds"]["value"]
order = L1["family_order"]["value"]
names = L1["family_public_names"]["value"]
M = L1["submitters_matrix"]["value"]
life = L1["lifecycle"]["value"]
TD = GN["type_definitions"]["value"]
ftype = TD["family_type"]
tname = TD["names"]
era = GN["era_rounds"]["value"]
OUTSTEM = os.path.join(HERE, "fig_lifecycle")

TYPES = ["predictive", "generative", "stateful"]
assert set(ftype) == set(order)
assert sum(len(era[t]["closed_dc_rounds"]) for t in TYPES) == len(rounds)
era_span = {}
j0 = 0
for t in TYPES:
    rs = era[t]["closed_dc_rounds"]
    assert rs == rounds[j0:j0 + len(rs)], t
    era_span[t] = (j0, j0 + len(rs))
    j0 += len(rs)
vmax = max(max(M[f].values()) for f in order)
nR = len(rounds)
BLOCKS = [["predictive"], ["generative", "stateful"]]
rounds_a = rounds

# panel (b): snapshot survival and half-lives
H_ = json.load(open(os.path.join(ROOT, "artifact", "analyses", "halflife", "results.json")))["results"]
sv = H_["survival_series"]["value"]
hd = H_["headline"]["value"]

# Suite-level first Gen III entries for the strip under the heatmap.
SS = json.load(open(os.path.join(ROOT, "artifact", "analyses", "suites_state", "results.json")))["results"]
EB = SS["era_boundaries"]["value"]
entries = EB["stateful_entries_by_suite"]
assert len(entries) == EB["suites_with_stateful_workload"]

# ---------------------------------------------------------------- drawing helpers (load no data)
# (key, label, color, line style, half-life marker, line width). Inference is the heavier solid line and
# Training the lighter one, so the two MLPerf curves separate in grayscale as well as by hue.
SERIES = [
    ("trn", "Training", S.TEAL, "-", "^", 1.0),
    ("inf_datacenter", "Inference", S.BLUE, "-", "o", 1.8),
    ("spec_family", "SPEC family", S.SLATE, (0, (3.2, 1.2, 0.8, 1.2)), "o", 1.05),
    ("spec", "SPEC CPU", S.INK, (0, (5.0, 2.0)), "s", 1.05),
    ("tpc", "TPC", S.MUTED, (0, (1.3, 1.4)), "D", 1.05),
]
# The ramp's low end is a visible blue, so 1- and 2-submitter cells read against the era shading without an
# outline.
CMAP = LinearSegmentedColormap.from_list("lifecycle_submitters", ["#BDD3EC", S.BLUE, "#163A63"])
EXIT_GAP_PT = 1.0   # clear gap (pt) between a family's last cell and its exit bar, which sits outside the cell
EXIT_LW = 1.4       # exit bar width (pt)
FS = 7.0


def _panel_heading(fig, width, height, x, y, letter, title):
    if letter:
        fig.text(x / width, y / height, letter, fontsize=S.FONT_PANEL_LETTER, fontweight="bold", color=S.INK,
                 ha="left", va="bottom")
        x += 0.19
    fig.text(x / width, y / height, title, fontsize=S.FONT_PANEL_TITLE, fontweight="bold",
             color=S.INK, ha="left", va="bottom")


def _era_dividers(fig, ax, xs, groups, group_h, avoid_texts=(), avoid_boxes=(), pad=0.12):
    """Dashed era dividers over family rows only (never across a generation header row), with a gap in any
    row where a label or exit bar (avoid_boxes, data units) would otherwise touch the divider."""
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    boxes = list(avoid_boxes)
    for t in avoid_texts:
        bb = t.get_window_extent(renderer=r).transformed(inv)
        boxes.append((min(bb.x0, bb.x1), max(bb.x0, bb.x1), min(bb.y0, bb.y1), max(bb.y0, bb.y1)))
    for x in xs:
        for _, y0, y1 in groups:
            ys = np.arange(y0 + group_h, y1 - 1e-9, 1.0)
            seg_start = None
            for yr in list(ys) + [None]:
                blocked = yr is not None and any(bx0 - pad <= x <= bx1 + pad and by0 < yr + 1.0 and by1 > yr
                                                 for bx0, bx1, by0, by1 in boxes)
                if yr is not None and not blocked:
                    if seg_start is None:
                        seg_start = yr
                    continue
                if seg_start is not None:
                    end = y1 if yr is None else yr
                    ax.plot([x, x], [seg_start, end], color=S.SLATE, lw=0.6, ls=(0, (2.4, 1.6)), zorder=1)
                    seg_start = None


def _cells(ax, d, f, yc, block_rounds):
    values, vmax = d["M"], d["vmax"]
    for j, r in enumerate(block_rounds):
        v = values[f].get(r, 0)
        if v <= 0:
            continue
        ax.add_patch(Rectangle((j, yc - 0.5), 1, 1, facecolor=CMAP(v / vmax), edgecolor=S.WHITE, lw=0.55,
                               zorder=2))
        ax.text(j + 0.5, yc, str(v), ha="center", va="center", fontsize=FS,
                color=S.WHITE if v / vmax > 0.43 else S.INK, zorder=4)


def _cell_pt(ax, ncols):
    """Width of one matrix column, in points at print size."""
    return ax.get_position().width * ax.figure.get_figwidth() * 72.0 / ncols


def _exit_bar(ax, jx, yc, ncols, lw=EXIT_LW):
    """Exit bar just outside the right edge of the family's last cell, EXIT_GAP_PT clear of it. Returns the bar's
    x and its extent box (x0, x1, y0, y1) in data units."""
    cp = _cell_pt(ax, ncols)
    x = jx + 1.0 + (EXIT_GAP_PT + lw / 2.0) / cp
    ax.plot([x, x], [yc - 0.39, yc + 0.39], color=S.VERMILION, lw=lw, solid_capstyle="butt", zorder=5)
    return x, (x - lw / 2.0 / cp, x + lw / 2.0 / cp, yc - 0.5, yc + 0.5)


def _matrix_axes_style(ax, block_rounds, ylabels, yticks, total):
    ax.set_xlim(0, len(block_rounds))
    ax.set_ylim(total, 0)
    ax.set_xticks(np.arange(len(block_rounds)) + 0.5)
    ax.set_xticklabels(block_rounds, fontsize=FS, color=S.MUTED)
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", length=0, pad=1.5)
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=FS, color=S.INK)
    ax.tick_params(axis="y", length=0, pad=3.0)
    for sp in ax.spines.values():
        sp.set_visible(False)


def _survival_plot(ax, d, *, marker_size=3.5):
    """Panel b: survival curves with half-life markers on the 0.5 line. The half-life values sit in the
    legend entries (one per series), not as callouts among the crossing curves."""
    sv, hd = d["sv"], d["hd"]
    xmin, xmax = 6, 300
    ax.set_xscale("log")
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(0, 1.04)
    ax.set_xticks([6, 12, 24, 60, 120, 240])
    ax.set_xticklabels(["6", "12", "24", "60", "120", "240"], fontsize=FS)
    ax.set_yticks([0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1"], fontsize=FS)
    ax.minorticks_off()
    ax.set_xlabel("Months after snapshot (log)", fontsize=7.5, labelpad=2)
    ax.set_ylabel("Still\nmeasured", fontsize=7.5, labelpad=3, linespacing=1.0)
    S.style_axes(ax, grid_axis="y")
    ax.yaxis.grid(False)  # the 0.5 reference is the only guide; a grid line at 1 doubled the top spine
    # the 0.5 reference is a solid hairline, so it is not read as the dotted TPC curve
    ax.axhline(0.5, color=S.CONTEXT, lw=0.5, zorder=1)
    handles = []
    for k, lab, color, ls, marker, lw in SERIES:
        s = sv[k]
        yk = "snapshot_avg_frac_still_measured"
        m = [x for x, y in zip(s["months"], s[yk]) if y is not None and xmin <= x <= xmax]
        y = [y for x, y in zip(s["months"], s[yk]) if y is not None and xmin <= x <= xmax]
        ax.step(m, y, where="post", color=color, lw=lw, ls=ls, zorder=4 if k == "inf_datacenter" else 3)
        hl = hd[k]["halflife_months"]
        hollow = k in ("spec_family", "spec", "tpc")
        text = lab
        if hl is not None:
            # a white ring separates each marker from the other curves that cross the 0.5 line near it
            ax.plot([hl], [0.5], marker=marker, color=color, ms=marker_size, mfc=(S.WHITE if hollow else color),
                    mec=color, mew=0.8, linestyle="none", zorder=6,
                    path_effects=[pe.Stroke(linewidth=1.6, foreground=S.WHITE), pe.Normal()])
            text = f"{lab}, {round(hl):g} mo"
        handles.append(Line2D([0], [0], color=color, lw=min(lw, 1.6), ls=ls, marker=marker, ms=marker_size,
                              mfc=(S.WHITE if hollow else color), mec=color, mew=0.8, label=text))
    return handles


def _style_legend(leg):
    for t in leg.get_texts():
        t.set_color(S.INK)
        if t.get_text().startswith("Inference"):
            t.set_fontweight("bold")


def _retire_title(d):
    order, life = d["order"], d["life"]
    n_ret = sum(1 for f in order if life[f]["retired"])
    n_half = sum(1 for f in order if life[f]["retired"] and life[f]["final_over_peak"] >= 0.5)
    return n_ret, n_half


# ---------------------------------------------------------------- figure layout
# Short name of the stateful type (era header and strip title): its type name without the "Gen III " prefix.
assert tname["stateful"].startswith("Gen III ")
STATEFUL_SHORT = tname["stateful"][len("Gen III "):]
HMR_X0, HMR_W = 4.92, 1.64  # right block; leaves room for the "first round" bracket label at the right edge
HM_RIGHT = HMR_X0 + HMR_W
GH = 1.0    # group header row height (row units), Gen I and Gen II
GH3 = 1.3   # Gen III header row: taller, so the header's descenders clear the rule under it
ROW_IN = 1.56 / 14.0  # row height in inches


def group_h(typ):
    return GH3 if typ == "stateful" else GH


def block_rows(types):
    return sum(group_h(t) + sum(1 for f in order if ftype[f] == t) for t in types)


ROWS_TOTAL = max(block_rows(b) for b in BLOCKS)  # both blocks share one row scale


def era_label(typ):
    return STATEFUL_SHORT if typ == "stateful" else (
        tname[typ].replace("Gen I ", "").replace("Gen II ", "").replace("Gen III ", "") + " era")


def draw_panel_a(fig, W, H, hm_bot, hm_h, d):
    rounds, order, names, life, ftype = d["rounds"], d["order"], d["names"], d["life"], d["ftype"]
    era_span = d["era_span"]
    split = era_span["predictive"][1]
    right_rounds = rounds[split:]
    last = rounds[-1]
    hmL = fig.add_axes([0.68 / W, hm_bot / H, 3.22 / W, hm_h / H])
    hmR = fig.add_axes([HMR_X0 / W, hm_bot / H, HMR_W / W, hm_h / H])

    def background(ax, groups, total, col_offset, ncols):
        """Era shading. Generative-era columns are shaded only over rows of families that existed in that era
        (Gen I/II groups); the Gen III group stays white before its era, so its rows do not read as rounds of
        non-adoption. Shading stops at the block's last family row (the shared row scale leaves the shorter
        left block two empty rows, which must not read as missing families)."""
        xs = []
        y_end = groups[-1][2]
        y_gen_end = max((y1 for typ, _, y1 in groups if typ != "stateful"), default=0.0)
        has_iii = any(typ == "stateful" for typ, _, _ in groups)
        for typ in TYPES:
            a, b = era_span[typ]
            a, b = max(a - col_offset, 0), min(b - col_offset, ncols)
            if b <= a:
                continue
            if typ == "generative":
                h = y_gen_end if has_iii else y_end
                ax.add_patch(Rectangle((a, 0), b - a, h, facecolor=S.GRID, alpha=0.75, edgecolor="none", zorder=0))
            elif typ == "stateful":
                ax.add_patch(Rectangle((a, 0), b - a, y_end, facecolor=S.CONTEXT, alpha=0.17, edgecolor="none",
                                       zorder=0))
            if a > 0:
                xs.append(a)
        return xs

    def draw_block(ax, block_rounds, block_types, col_offset):
        y = 0.0
        row_y, groups = {}, []
        for typ in block_types:
            fams = [f for f in order if ftype[f] == typ]
            y0 = y
            y += group_h(typ)
            for f in fams:
                row_y[f] = y + 0.5
                y += 1.0
            groups.append((typ, y0, y))
        total = ROWS_TOTAL  # both blocks share one row scale
        assert y <= total
        ncols = len(block_rounds)
        div_x = background(ax, groups, total, col_offset, ncols)
        for typ, y0, _ in groups:  # group header text, centered in its own row height
            gh = group_h(typ)
            ax.text(0.012, y0 + (0.42 if gh == GH else 0.56), tname[typ], transform=ax.get_yaxis_transform(),
                    ha="left", va="center", fontsize=FS, fontweight="bold", color=S.INK, clip_on=False, zorder=6)
            ax.plot([-0.01, ncols], [y0 + gh, y0 + gh], color=S.CONTEXT, lw=0.45, clip_on=False, zorder=1)
        ratio_texts, exit_boxes = [], []
        cp = _cell_pt(ax, ncols)
        debut_rows = []
        for f in row_y:
            yc = row_y[f]
            _cells(ax, d, f, yc, block_rounds)
            first = next(r for r in rounds if d["M"][f].get(r, 0) > 0)
            if first == last:  # family debuted in the latest round: dotted leader + framed debut cell
                jl = block_rounds.index(last)
                ax.plot([0.08, jl - 0.12], [yc, yc], color=S.CONTEXT, lw=0.5, ls=(0, (0.6, 2.2)),
                        solid_capstyle="round", dash_capstyle="round", zorder=1)
                # frame inset 0.6 pt so the cell's white edge does not thin it
                rp = ax.get_position().height * ax.figure.get_figheight() * 72.0 / total
                ix, iy = 0.6 / cp, 0.6 / rp
                ax.add_patch(Rectangle((jl + ix, yc - 0.5 + iy), 1 - 2 * ix, 1 - 2 * iy, facecolor="none",
                                       edgecolor=S.INK, lw=0.9, zorder=5))
                debut_rows.append((jl, yc))
            lc = life[f]
            if lc["retired"]:
                jx = block_rounds.index(lc["exit"])
                xb, box = _exit_bar(ax, jx, yc, ncols)
                exit_boxes.append(box)
                ratio_texts.append(S.halo_text(ax, xb + (EXIT_LW / 2.0 + 1.2) / cp, yc,
                                               f"{lc['final_over_peak']:.2f}", ha="left", va="center",
                                               fontsize=FS, color=S.VERMILION,
                                               fontweight="bold" if lc["final_over_peak"] >= 0.5 else "normal",
                                               zorder=6, halo_lw=1.2))
        if debut_rows:  # one bracket right of the framed debut cells, labeled "first round" (no "debut" header)
            jl = debut_rows[0][0]
            assert jl == ncols - 1  # the debut column is the block's last, so the bracket sits in the margin
            y_top = min(yc for _, yc in debut_rows) - 0.5
            y_bot = max(yc for _, yc in debut_rows) + 0.5
            xr = ncols + 0.10
            ax.plot([xr, xr + 0.10, xr + 0.10, xr], [y_top + 0.12, y_top + 0.12, y_bot - 0.12, y_bot - 0.12],
                    color=S.INK, lw=0.6, clip_on=False, zorder=5, solid_joinstyle="miter")
            ax.text(xr + 0.22, (y_top + y_bot) / 2, "first\nround", ha="left", va="center", fontsize=FS,
                    color=S.INK, linespacing=1.0, clip_on=False, zorder=6)
        _matrix_axes_style(ax, block_rounds, [names[f] for f in row_y], [row_y[f] for f in row_y], total)
        _era_dividers(fig, ax, div_x, [g for g in groups if g[0] != "stateful"], GH, avoid_texts=ratio_texts,
                        avoid_boxes=exit_boxes)
        for typ in TYPES:
            a, b = era_span[typ]
            a, b = max(a - col_offset, 0), min(b - col_offset, ncols)
            if b <= a:
                continue
            ax.text((a + b) / 2, -1.85, era_label(typ), ha="center", va="center", fontsize=FS, color=S.SLATE,
                    clip_on=False)
        return total

    draw_block(hmL, rounds, ["predictive"], 0)
    draw_block(hmR, right_rounds, ["generative", "stateful"], split)
    n_ret, n_half = _retire_title(d)
    _panel_heading(fig, W, H, 0.04, H - 0.20, "",
                     f"{len(order)} families across three eras; {n_half} of {n_ret} retired with at least half "
                     f"their peak submitters")
    return hmL, hmR


def draw_strip(fig, W, H, y_bot, y_top, x0, x1):
    """Strip on its own month axis: one marker per suite at its first Gen III round. Month bins, not days:
    Endpoints' date has month precision, so each month's entries are centered in its bin as one block (a
    shared diamond column, labels left-aligned). Within a bin, suites stack in the order the results list
    them. The axes' y data unit is the figure inch, so the gaps below are physical."""
    years = sorted({e["date"][:4] for e in entries})
    assert len(years) == 1
    months = [int(e["date"][5:7]) for e in entries]
    m0, m1 = min(months), max(months)
    bins = list(range(m0, m1 + 1))
    ax = fig.add_axes([x0 / W, y_bot / H, (x1 - x0) / W, (y_top - y_bot) / H])
    ax.set_xlim(0, len(bins))
    ax.set_ylim(y_bot, y_top)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    per_bin = {m: [e for e in entries if int(e["date"][5:7]) == m] for m in bins}
    nstack = max(len(v) for v in per_bin.values())
    # vertical layout in inches, top down: label rows, then the axis rule, bin-edge ticks, month names
    PITCH = 0.112          # label row pitch (7 pt text, about 1.15 line spacing)
    y_row0 = y_top - 0.047  # center of the first label row
    rows_y = [y_row0 - i * PITCH for i in range(nstack)]
    y_axis = rows_y[-1] - 0.083  # leaves about 2.5 pt between a descender (the g of Training) and the rule
    y_tick = y_axis - 0.025
    y_mon = y_axis - 0.068
    assert y_mon - 0.05 > y_bot
    ax.plot([0, len(bins)], [y_axis, y_axis], color=S.SLATE, lw=0.5, zorder=1, clip_on=False)
    for k in range(len(bins) + 1):
        ax.plot([k, k], [y_axis, y_tick], color=S.SLATE, lw=0.5, zorder=1, clip_on=False)
    rend = fig.canvas.get_renderer()
    bw_in = (x1 - x0) / len(bins)
    gap_in = 0.075  # diamond center to label start
    for k, m in enumerate(bins):
        ax.text(k + 0.5, y_mon, calendar.month_abbr[m], ha="center", va="center", fontsize=FS, color=S.MUTED)
        es = per_bin[m]
        if not es:
            continue
        labels = [ax.text(0, rows_y[i], f"{e['suite'].capitalize()} {e['round']}", ha="left", va="center",
                          fontsize=FS, color=S.INK) for i, e in enumerate(es)]
        wmax = max(t.get_window_extent(rend).width for t in labels) / fig.dpi  # inches
        block = gap_in + wmax  # diamond center .. right end of the widest label
        xd = k + 0.5 - (block / 2.0) / bw_in  # diamond column, so the block is centered in the bin
        for i, t in enumerate(labels):
            ax.plot([xd], [rows_y[i]], marker="D", ms=3.6, color=S.INK, mec=S.WHITE, mew=0.4, zorder=3,
                    clip_on=False)
            t.set_x(xd + gap_in / bw_in)
    # strip title, left of its axis (two lines), centered on the label rows
    fig.text(0.23 / W, (sum(rows_y) / len(rows_y)) / H, f"First {STATEFUL_SHORT} workload\nby suite, {years[0]}",
             ha="left", va="center", fontsize=FS, fontweight="bold", color=S.INK, linespacing=1.15)
    return ax


def render_lifecycle(d):
    """Full-width figure: the family heatmap and, under it, the strip of first Gen III workloads by suite."""
    DY = 0.12
    RIB = 0.34  # height for the strip
    SHRINK = 0.20
    B = 1.59 - SHRINK  # the half-life panel that sat below the strip is now its own figure
    W, H = 7.0, 3.92 + DY + RIB - SHRINK - B
    fig = plt.figure(figsize=(W, H))
    hm_top = 1.80 + DY + RIB + 1.56 - SHRINK - B  # heatmap top
    hm_h = ROW_IN * ROWS_TOTAL
    hm_bot = hm_top - hm_h
    draw_panel_a(fig, W, H, hm_bot, hm_h, d)
    rule_y = hm_bot - 0.06
    rib_top = rule_y - 0.035
    rib_bot = 0.14
    draw_strip(fig, W, H, rib_bot, rib_top, x0=1.74, x1=HM_RIGHT)
    fig.add_artist(Line2D([0.23 / W, HM_RIGHT / W], [rule_y / H, rule_y / H], color=S.CONTEXT, lw=0.45))
    fig.savefig(OUTSTEM + ".pdf", metadata={"CreationDate": None})
    fig.savefig(OUTSTEM + ".png", dpi=300)
    plt.close(fig)
    print("wrote", OUTSTEM + ".pdf", OUTSTEM + ".png")


def render_halflife(d):
    """One-column figure: share of a snapshot's workloads still measured after a delay, with half-lives."""
    hd = d["hd"]
    W, H = 3.35, 2.25
    fig = plt.figure(figsize=(W, H))
    # title: Training and datacenter Inference half-lives in years, each rounded to the nearest half year
    _hl_yr = sorted(round(hd[k]["halflife_months"] / 12 * 2) / 2 for k in ("trn", "inf_datacenter"))
    _panel_heading(fig, W, H, 0.04, H - 0.20, "", f"MLPerf turns over in {_hl_yr[0]:g}\u2013{_hl_yr[1]:g} yr")
    ax_x0, ax_y0 = 0.52, 0.36
    axsurv = fig.add_axes([ax_x0 / W, ax_y0 / H, (W - ax_x0 - 0.10) / W, 1.08 / H])
    handles = _survival_plot(axsurv, d, marker_size=3.3)
    top = axsurv.twiny()
    top.set_xscale("log")
    top.set_xlim(6, 300)
    top.set_xticks([12, 24, 60, 120, 240])
    top.set_xticklabels(["1y", "2y", "5y", "10y", "20y"], fontsize=FS, color=S.MUTED)
    top.tick_params(axis="x", direction="out", length=1.8, width=0.5, pad=1, colors=S.MUTED)
    top.minorticks_off()
    for side in ("bottom", "left", "right"):
        top.spines[side].set_visible(False)
    top.spines["top"].set_visible(True)
    top.spines["top"].set_color(S.CONTEXT)
    top.spines["top"].set_linewidth(0.5)
    leg = fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.04 / W, (H - 0.28) / H),
                     ncol=2, frameon=False, fontsize=FS, handlelength=1.6, handletextpad=0.3,
                     borderaxespad=0.0, labelspacing=0.25, columnspacing=1.0)
    _style_legend(leg)
    stem = os.path.join(HERE, "fig_halflife")
    fig.savefig(stem + ".pdf", metadata={"CreationDate": None})
    fig.savefig(stem + ".png", dpi=300)
    plt.close(fig)
    print("wrote", stem + ".pdf", stem + ".png")


_d = ({
    "rounds": rounds_a, "order": order, "names": names, "M": M,
    "life": life, "ftype": ftype, "tname": tname,
    "era_span": era_span, "vmax": vmax,
    "sv": sv, "hd": hd,
})
render_lifecycle(_d)
render_halflife(_d)
PROV.write()

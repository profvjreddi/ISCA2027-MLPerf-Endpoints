#!/usr/bin/env python3
"""
Shared visual design system for ISCA 2027 figures (Phase A v5 overhaul).

Implements the cross-model visual specification (figures/VISUAL_DESIGN_SPEC.md):
- Semantic 3-hue + neutral gray palette (max 3 hues per panel)
- Pure Helvetica 1:1 print-scale typography (>= 7.0 pt everywhere)
- Left/bottom 0.6 pt spines, single-axis 0.35 pt gridlines, zero in-axisprose boxes
- Crisp 2.0 pt white stroke halos for direct labels and annotations
"""

import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt


# Semantic palette (exact hex values from Phase A visual spec)
INK = "#1F2933"        # Primary text, left/bottom 0.6 pt spines, median ticks
MUTED = "#52606D"      # Secondary text, axis tick labels
SLATE = "#6B7785"      # Group headers, 0.5 pt leader lines, secondary form-factor lanes
CONTEXT = "#9AA5B1"    # Historical/context points, 0.6 pt dashed reference lines
GRID = "#EAEEF2"       # Value-axis 0.35 pt gridlines (zorder=0)
BLUE = "#2B6CB0"       # Primary / baseline / compute / timed inner loop
VERMILION = "#C8553D"  # Bottleneck / wall / untimed / unmetered finding
TEAL = "#1F8A70"       # Coherent fabric / positive contrast (only when needed)
WHITE = "#FFFFFF"

STYLE_PALETTE = {
    "ink": INK,
    "muted": MUTED,
    "slate": SLATE,
    "context": CONTEXT,
    "grid": GRID,
    "blue": BLUE,
    "vermilion": VERMILION,
    "teal": TEAL,
    "white": WHITE,
}

# Typography sizes in points (1:1 print scale; all >= 7.0 pt)
FONT_PANEL_LETTER = 90 / 10  # 9.0 pt bold
FONT_PANEL_TITLE = 82 / 10   # 8.2 pt bold, sentence case
FONT_AXIS_LABEL = 75 / 10    # 7.5 pt regular (not bold)
FONT_TICK = 70 / 10          # 7.0 pt regular
FONT_LABEL = 70 / 10         # 7.0 pt regular (bold reserved for single headline number)

# Line weights in points
LW_SPINE = 6 / 10            # 0.6 pt
LW_TICK = 5 / 10             # 0.5 pt
LW_GRID = 35 / 100           # 0.35 pt
LW_REF = 6 / 10              # 0.6 pt dashed reference lines
LW_LEADER = 5 / 10           # 0.5 pt leader lines
LW_DATA = 16 / 10            # 1.6 pt primary data curves/stems
LW_TRUNK = 18 / 10           # 1.8 pt trunk lines / median ticks


def ensure_deterministic_env() -> None:
    """Pin hash seed and epoch so SVG/PDF font subsets reproduce byte-for-byte."""
    if os.environ.get("PYTHONHASHSEED") != "0":
        env = os.environ.copy()
        env["PYTHONHASHSEED"] = "0"
        env["SOURCE_DATE_EPOCH"] = "1700000000"
        env["TZ"] = "UTC"
        os.execve(sys.executable, [sys.executable] + sys.argv, env)
    os.environ["SOURCE_DATE_EPOCH"] = "1700000000"
    os.environ["TZ"] = "UTC"


def apply_isca_rcparams() -> None:
    """Configure Matplotlib rcParams for pure Helvetica 1:1 ISCA figures."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica"],
        "mathtext.fontset": "custom",
        "mathtext.rm": "Helvetica",
        "mathtext.sf": "Helvetica",
        "mathtext.it": "Helvetica:italic",
        "mathtext.bf": "Helvetica:bold",
        "font.size": FONT_LABEL,
        "axes.labelsize": FONT_AXIS_LABEL,
        "axes.labelweight": "normal",
        "axes.labelcolor": INK,
        "axes.titlesize": FONT_PANEL_TITLE,
        "axes.titleweight": "bold",
        "axes.titlecolor": INK,
        "xtick.labelsize": FONT_TICK,
        "ytick.labelsize": FONT_TICK,
        "legend.fontsize": FONT_LABEL,
        "axes.linewidth": LW_SPINE,
        "axes.edgecolor": INK,
        "xtick.major.width": LW_TICK,
        "ytick.major.width": LW_TICK,
        "xtick.major.size": 25 / 10,
        "ytick.major.size": 25 / 10,
        "xtick.color": INK,
        "ytick.color": INK,
        "xtick.labelcolor": MUTED,
        "ytick.labelcolor": INK,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "isca2027",
        "figure.facecolor": WHITE,
        "axes.facecolor": WHITE,
        "savefig.facecolor": WHITE,
    })


def white_halo(lw: float = 20 / 10, color: str = WHITE):
    """Return a crisp white text-stroke halo to replace bordered callout boxes."""
    return [pe.Stroke(linewidth=lw, foreground=color), pe.Normal()]


def halo_text(ax, x: float, y: float, text: str, *, halo_lw: float = 20 / 10, **kwargs):
    """Draw unboxed annotation text with a white halo underlay + searchable <text> foreground."""
    fg = dict(kwargs)
    fg.setdefault("fontsize", FONT_LABEL)
    fg.setdefault("color", INK)
    fg.setdefault("fontweight", "normal")
    fg.pop("path_effects", None)
    z = fg.pop("zorder", 6)
    if halo_lw and halo_lw > 0:
        bg = dict(fg)
        bg["color"] = WHITE
        bg["path_effects"] = [pe.Stroke(linewidth=halo_lw, foreground=WHITE)]
        bg["zorder"] = z - 1 / 100
        ax.text(x, y, text, **bg)
    fg["zorder"] = z
    return ax.text(x, y, text, **fg)


def style_axes(ax, *, grid_axis: str | None = "x", hide_spines=("top", "right")) -> None:
    """Apply left/bottom 0.6 pt spines and single-axis 0.35 pt value gridlines."""
    for sp in ("top", "right", "left", "bottom"):
        if sp in hide_spines:
            ax.spines[sp].set_visible(False)
        else:
            ax.spines[sp].set_visible(True)
            ax.spines[sp].set_linewidth(LW_SPINE)
            ax.spines[sp].set_edgecolor(INK)
    ax.grid(False)
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, color=GRID, lw=LW_GRID, zorder=0)
    ax.set_axisbelow(True)


def add_panel_header(
    fig,
    ax,
    letter: str,
    title: str,
    *,
    pad_in: float = 9 / 100,
    letter_gap_in: float = 16 / 100,
    align_ytick_labels: bool = False,
) -> None:
    """Place a 9.0 pt bold panel letter and 8.2 pt bold sentence-case title with >=0.10 in margin."""
    pos = ax.get_position()
    w_in, h_in = fig.get_size_inches()
    y_fig = pos.y1 + pad_in / h_in
    min_pad_fig = (10 / 100) / w_in

    if align_ytick_labels:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        fig_w_px = w_in * fig.dpi
        tick_x0s = [
            t.get_window_extent(renderer).x0 / fig_w_px
            for t in ax.get_yticklabels()
            if t.get_visible() and t.get_text().strip()
        ]
        x_letter = min(tick_x0s) if tick_x0s else pos.x0
    else:
        x_letter = pos.x0 - letter_gap_in / w_in

    if x_letter < min_pad_fig:
        x_letter = min_pad_fig
    x_title = x_letter + letter_gap_in / w_in

    if letter:
        fig.text(
            x_letter,
            y_fig,
            letter,
            fontsize=FONT_PANEL_LETTER,
            fontweight="bold",
            color=INK,
            ha="left",
            va="bottom",
        )
    fig.text(
        x_title,
        y_fig,
        title,
        fontsize=FONT_PANEL_TITLE,
        fontweight="bold",
        color=INK,
        ha="left",
        va="bottom",
    )


def draw_median_tick(
    ax,
    val: float,
    pos: float,
    *,
    orientation: str = "horizontal",
    half_span: float = 18 / 100,
    color: str = INK,
    lw: float = LW_TRUNK,
    zorder: int = 6,
) -> None:
    """Draw a crisp 1.8 pt median tick without box/bar clutter."""
    if orientation == "horizontal":
        ax.plot([val, val], [pos - half_span, pos + half_span], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)
    else:
        ax.plot([pos - half_span, pos + half_span], [val, val], color=color, lw=lw, solid_capstyle="butt", zorder=zorder)

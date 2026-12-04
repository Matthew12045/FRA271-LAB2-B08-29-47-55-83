#!/usr/bin/env python3
"""
Lab 2.2 Stepper Motor Schematic Diagrams (Group B08)
====================================================
Draws the 3 schematic diagrams of the Lab 2.2 report into stepper_data/report_b08/figures/
(17.0 cm wide, 2007 px at 300 dpi) in the look of Lab 2.1
(DCmotorlab/report generation scripts/lab21_diagrams.py): Helvetica, bold 9.5 pt panel
titles, 7.5-8.5 pt labels, the lab palette, no explanatory sentences inside the figure
(the Word caption and the text carry those).

  1. D4_Stepper_Architecture.png        rotor types & hardware / signal flow
  2. D5_Drive_Modes_Excitation.png      drive modes: phase currents & current vectors
  3. D6_Torque_Speed_PullIn_PullOut.png torque-speed envelope & ramp vs step command
"""

from __future__ import annotations

import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplcache_lab22_diag")

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Wedge
import numpy as np


# ---------------------------------------------------------------------------
# Paths & Lab 2.1 visual constants
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = REPO_ROOT / "stepper_data" / "report_b08" / "figures"

CM = 1.0 / 2.54
DPI = 300

INK    = "#0b0b0b"
INK2   = "#52514e"
MUTED  = "#898781"
GRID   = "#e1e0d9"
BAND   = "#f0efec"
SHADE  = "#e6e5e0"
BLUE   = "#2a78d6"
ORANGE = "#eb6834"
GREEN  = "#008300"
VIOLET = "#6250d6"

BLUE_TINT   = "#e6f0fc"
ORANGE_TINT = "#fdece5"

FS_TITLE = 9.5   # panel title (bold)
FS_SUB   = 8.0   # panel subtitle (grey)
FS_HEAD  = 8.5   # box / card heading (bold)
FS_BODY  = 7.5   # labels and box text
FS_TICK  = 8.0


def configure_rc() -> None:
    plt.rcParams.update({
        "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8.5,
        "axes.linewidth": 0.6,
        "axes.unicode_minus": True,
        "mathtext.fontset": "custom",
        "mathtext.rm": "Helvetica",
        "mathtext.it": "Helvetica:italic",
        "mathtext.bf": "Helvetica:bold",
        "savefig.facecolor": "white",
        "savefig.edgecolor": "white",
    })


def panel_header(ax: plt.Axes, main: str, sub: str | None = None, y: float = 1.0) -> None:
    """lab21_diagrams.py panel_title: bold 9.5 pt title + 8 pt #52514e subtitle above the axes."""
    ax.annotate(
        main, xy=(0.0, y), xycoords="axes fraction",
        xytext=(0, 15 if sub else 3), textcoords="offset points",
        fontsize=FS_TITLE, fontweight="bold", color=INK, ha="left", va="bottom",
        annotation_clip=False,
    )
    if sub:
        ax.annotate(
            sub, xy=(0.0, y), xycoords="axes fraction",
            xytext=(0, 3), textcoords="offset points",
            fontsize=FS_SUB, color=INK2, ha="left", va="bottom", annotation_clip=False,
        )


def style_open_axes(ax: plt.Axes, grid: bool = True) -> None:
    """Open axes matching lab21_diagrams.py: top/right hidden, #52514e spines & ticks."""
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(INK2)
    ax.spines["bottom"].set_color(INK2)
    ax.spines["left"].set_linewidth(0.6)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.tick_params(
        axis="both", which="both", direction="out", length=2.5, width=0.6,
        labelsize=FS_TICK, colors=INK2,
    )
    ax.xaxis.label.set_color(INK2)
    ax.yaxis.label.set_color(INK2)
    ax.set_axisbelow(True)
    if grid:
        ax.grid(True, color=GRID, linewidth=0.6, alpha=1.0)
    else:
        ax.grid(False)


def gear_polygon(cx: float, cy: float, r_root: float, r_tip: float, n_teeth: int,
                 phase_deg: float = 0.0, tooth_frac: float = 0.44) -> np.ndarray:
    """Generate clean gear/rotor tooth outline vertices."""
    pts = []
    step = 2.0 * math.pi / n_teeth
    half_t = step * tooth_frac * 0.5
    trans = step * 0.055
    p0 = math.radians(phase_deg)
    for k in range(n_teeth):
        a = p0 + k * step
        for ang, rad in (
            (a - half_t - trans, r_root),
            (a - half_t, r_tip),
            (a + half_t, r_tip),
            (a + half_t + trans, r_root),
        ):
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return np.asarray(pts)


def draw_stator_shell(ax: plt.Axes, cx: float, cy: float, r_outer: float, r_inner: float,
                      n_poles: int = 4, show_coils: bool = True,
                      pole_teeth: bool = False) -> None:
    """Draw outer stator yoke + inward salient poles + phase A/B coil indicators."""
    ax.add_patch(Circle((cx, cy), r_outer, facecolor=BAND, edgecolor=INK2, linewidth=0.72, zorder=1))
    ax.add_patch(Circle((cx, cy), r_inner, facecolor="white", edgecolor=INK2, linewidth=0.58, zorder=2))

    pole_len = r_inner * 0.27
    pole_w = r_inner * 0.24
    for i in range(n_poles):
        ang = i * (2.0 * math.pi / n_poles)
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa, ca
        r_base = r_inner + 0.015
        r_face = r_inner - pole_len
        hw = pole_w * 0.5
        corners = [
            (cx + r_base * ca - hw * tx, cy + r_base * sa - hw * ty),
            (cx + r_base * ca + hw * tx, cy + r_base * sa + hw * ty),
            (cx + r_face * ca + hw * tx, cy + r_face * sa + hw * ty),
            (cx + r_face * ca - hw * tx, cy + r_face * sa - hw * ty),
        ]
        ax.add_patch(Polygon(corners, closed=True, facecolor=BAND, edgecolor=INK2,
                             linewidth=0.62, zorder=3))
        if pole_teeth:
            for frac in (-0.55, 0.0, 0.55):
                px = cx + (r_face - 0.028) * ca + (frac * hw) * tx
                py = cy + (r_face - 0.028) * sa + (frac * hw) * ty
                ax.plot(
                    [cx + r_face * ca + (frac * hw) * tx, px],
                    [cy + r_face * sa + (frac * hw) * ty, py],
                    color=INK2, lw=0.72, zorder=4,
                )
        if show_coils:
            coil_c = BLUE if (i % 2 == 0) else ORANGE
            r_c1 = r_inner - pole_len * 0.18
            r_c2 = r_inner - pole_len * 0.65
            hw_c = hw * 1.28
            coil_poly = [
                (cx + r_c1 * ca - hw_c * tx, cy + r_c1 * sa - hw_c * ty),
                (cx + r_c1 * ca + hw_c * tx, cy + r_c1 * sa + hw_c * ty),
                (cx + r_c2 * ca + hw_c * tx, cy + r_c2 * sa + hw_c * ty),
                (cx + r_c2 * ca - hw_c * tx, cy + r_c2 * sa - hw_c * ty),
            ]
            ax.add_patch(Polygon(coil_poly, closed=True, facecolor=coil_c, alpha=0.22,
                                 edgecolor=coil_c, linewidth=0.58, zorder=4))


# ---------------------------------------------------------------------------
# Diagram D4: Stepper rotor types & hardware / signal flow
# ---------------------------------------------------------------------------
def build_d4() -> Path:
    W, H = 17.0, 6.6
    fig = plt.figure(figsize=(W * CM, H * CM), dpi=DPI, facecolor="white")
    # one axes over the whole figure, in centimetres (as lab21_diagrams.py D2/D3)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    x_l, x_r = 0.30, 16.70

    # ---- Panel (a): rotor types ----
    ax.text(x_l, H - 0.15, "(a) Stepper rotor types", fontsize=FS_TITLE, fontweight="bold",
            color=INK, ha="left", va="top")
    # phase-coil key on the title line
    for xk, col, lbl in [(13.55, BLUE, "Phase A"), (15.25, ORANGE, "Phase B")]:
        ax.add_patch(FancyBboxPatch((xk, H - 0.50), 0.26, 0.15, boxstyle="square,pad=0",
                                    facecolor=col, alpha=0.28, edgecolor=col, lw=0.6))
        ax.text(xk + 0.36, H - 0.425, lbl, fontsize=FS_BODY, color=INK2, ha="left", va="center")

    card_y0, card_h = 3.70, 2.18
    card_w, card_gap = 5.30, 0.25
    cards = [
        ("Variable reluctance (VR)", False, [
            "Toothed soft-iron rotor",
            "Reluctance torque only",
            "No detent torque",
            "Low torque, large step",
        ]),
        ("Permanent magnet (PM)", False, [
            "Radial N/S magnet rotor",
            "Detent torque when off",
            "More torque than VR",
            "Step 7.5°–15° typical",
        ]),
        ("Hybrid (used in the lab)", True, [
            "Axial magnet, toothed caps",
            "50 teeth, offset ½ pitch",
            "2-phase bipolar winding",
            "1.8°/step, 200 steps/rev",
        ]),
    ]
    r_out, r_in = 0.62, 0.51
    for k, (title, highlight, bullets) in enumerate(cards):
        x0 = x_l + k * (card_w + card_gap)
        ax.add_patch(FancyBboxPatch(
            (x0, card_y0), card_w, card_h,
            boxstyle="round,pad=0.0,rounding_size=0.13",
            facecolor="#f7faff" if highlight else "white",
            edgecolor=BLUE if highlight else GRID, linewidth=0.95 if highlight else 0.75, zorder=0,
        ))
        ax.text(x0 + 0.18, card_y0 + card_h - 0.14, title, fontsize=FS_HEAD, fontweight="bold",
                color=BLUE if highlight else INK, ha="left", va="top")
        for i, line in enumerate(bullets):
            last = highlight and i == len(bullets) - 1
            ax.text(x0 + 1.66, card_y0 + card_h - 0.66 - i * 0.355, "• " + line, fontsize=FS_BODY,
                    fontweight="bold" if last else "normal", color=INK if last else INK2,
                    ha="left", va="top")

        cx, cy = x0 + 0.82, card_y0 + 0.80
        if k == 0:   # VR: toothed soft-iron rotor, 6 poles
            draw_stator_shell(ax, cx, cy, r_outer=r_out, r_inner=r_in, n_poles=6, show_coils=True)
            vr_pts = gear_polygon(cx, cy, r_root=0.21, r_tip=0.315, n_teeth=4, phase_deg=15.0, tooth_frac=0.42)
            ax.add_patch(Polygon(vr_pts, closed=True, facecolor=SHADE, edgecolor=INK, linewidth=0.72, zorder=5))
            ax.add_patch(Circle((cx, cy), 0.075, facecolor="white", edgecolor=INK2, linewidth=0.6, zorder=6))
        elif k == 1:  # PM: radial N/S magnet rotor
            draw_stator_shell(ax, cx, cy, r_outer=r_out, r_inner=r_in, n_poles=4, show_coils=True)
            n_pm = 6
            for m in range(n_pm):
                a0 = m * 360.0 / n_pm
                a1 = (m + 1) * 360.0 / n_pm
                is_n = (m % 2 == 0)
                ec = ORANGE if is_n else BLUE
                ax.add_patch(Wedge((cx, cy), 0.315, a0, a1, facecolor=ORANGE_TINT if is_n else BLUE_TINT,
                                   edgecolor=ec, linewidth=0.62, zorder=5))
                am = math.radians(0.5 * (a0 + a1))
                ax.text(cx + 0.205 * math.cos(am), cy + 0.205 * math.sin(am), "N" if is_n else "S",
                        fontsize=5.8, fontweight="bold", color=ec, ha="center", va="center", zorder=6)
            ax.add_patch(Circle((cx, cy), 0.075, facecolor="white", edgecolor=INK2, linewidth=0.6, zorder=7))
        else:         # Hybrid: two offset toothed caps on an axial magnet
            draw_stator_shell(ax, cx, cy, r_outer=r_out, r_inner=r_in, n_poles=4,
                              show_coils=True, pole_teeth=True)
            hyb_s = gear_polygon(cx, cy, r_root=0.245, r_tip=0.325, n_teeth=12, phase_deg=15.0, tooth_frac=0.45)
            ax.add_patch(Polygon(hyb_s, closed=True, facecolor=BLUE_TINT, edgecolor=BLUE,
                                 linewidth=0.52, linestyle="--", zorder=5))
            hyb_n = gear_polygon(cx, cy, r_root=0.23, r_tip=0.315, n_teeth=12, phase_deg=0.0, tooth_frac=0.42)
            ax.add_patch(Polygon(hyb_n, closed=True, facecolor=ORANGE_TINT, edgecolor=ORANGE,
                                 linewidth=0.62, zorder=6))
            ax.add_patch(Circle((cx, cy), 0.13, facecolor="white", edgecolor=INK2, linewidth=0.58, zorder=7))

    # ---- Panel (b): hardware & signal flow ----
    y_b = 3.30
    ax.text(x_l, y_b, "(b) Hardware and signal flow", fontsize=FS_TITLE, fontweight="bold",
            color=INK, ha="left", va="top")
    ax.text(x_l, y_b - 0.46, "Open-loop step command; the encoder only records the motion",
            fontsize=FS_SUB, color=INK2, ha="left", va="top")

    by, bh = 0.98, 1.42

    def draw_block(x: float, w: float, title: str, lines: list[str], accent: str, fill: str) -> None:
        ax.add_patch(FancyBboxPatch(
            (x, by), w, bh, boxstyle="round,pad=0.0,rounding_size=0.11",
            facecolor=fill, edgecolor=accent, linewidth=0.9, zorder=2,
        ))
        ax.plot([x + 0.10, x + w - 0.10], [by + bh, by + bh], color=accent, lw=1.7,
                solid_capstyle="round", zorder=3)
        ax.text(x + w * 0.5, by + bh - 0.15, title, fontsize=FS_HEAD, fontweight="bold",
                color=INK, ha="center", va="top", zorder=4)
        for i, ln in enumerate(lines):
            ax.text(x + w * 0.5, by + bh - 0.62 - i * 0.34, ln, fontsize=FS_BODY,
                    color=INK2, ha="center", va="top", zorder=4)

    blocks = {
        "pc":  (x_l,   2.20, "Simulink (PC)",  ["1 kHz, Ts = 1 ms", "UART 2 Mbps"], INK2, BAND),
        "mcu": (4.10,  2.65, "NUCLEO-G474RE",  ["STEP timer: TIM20", "Encoder: TIM3"], BLUE, "#f7faff"),
        "drv": (8.70,  2.20, "DRV8825",        ["Bipolar chopper", "Full to 1/32"], ORANGE, "#fffaf7"),
        "mot": (11.90, 2.30, "Stepper motor",  ["Hybrid, 2-phase", "1.8°/step"], GREEN, "#f6fbf6"),
        "enc": (14.65, x_r - 14.65, "AMT103-V", ["Encoder", "8192 CPR"], VIOLET, "#f8f6fe"),
    }
    for x, w, title, lines, accent, fill in blocks.values():
        draw_block(x, w, title, lines, accent, fill)

    def arrow(x1: float, y1: float, x2: float, y2: float, color: str = INK, lw: float = 0.95) -> None:
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                            shrinkA=0, shrinkB=0, mutation_scale=8.0),
            zorder=5,
        )

    def right(key: str) -> float:
        return blocks[key][0] + blocks[key][1]

    ym = by + bh * 0.5
    # Simulink <-> NUCLEO (UART)
    x1, x2 = right("pc") + 0.06, blocks["mcu"][0] - 0.06
    arrow(x1, ym + 0.17, x2, ym + 0.17, color=INK)
    arrow(x2, ym - 0.17, x1, ym - 0.17, color=VIOLET)
    ax.text(0.5 * (x1 + x2), ym + 0.27, "Commands", fontsize=FS_BODY, color=INK, ha="center", va="bottom")
    ax.text(0.5 * (x1 + x2), ym - 0.27, "Logged data", fontsize=FS_BODY, color=VIOLET, ha="center", va="top")

    # NUCLEO -> DRV8825
    x1, x2 = right("mcu") + 0.06, blocks["drv"][0] - 0.06
    arrow(x1, ym, x2, ym, color=BLUE, lw=1.05)
    ax.text(0.5 * (x1 + x2), ym + 0.10, "STEP, DIR, EN", fontsize=FS_BODY, color=BLUE, ha="center", va="bottom")
    ax.text(0.5 * (x1 + x2), ym - 0.10, "M0–M2", fontsize=FS_BODY, color=INK2, ha="center", va="top")

    # DRV8825 -> motor phases
    x1, x2 = right("drv") + 0.06, blocks["mot"][0] - 0.06
    arrow(x1, ym, x2, ym, color=ORANGE, lw=1.05)
    ax.text(0.5 * (x1 + x2), ym + 0.10, "Phase\nA, B", fontsize=FS_BODY, color=ORANGE, ha="center",
            va="bottom", linespacing=1.1)

    # motor === encoder (same shaft)
    x1, x2 = right("mot") + 0.03, blocks["enc"][0] - 0.03
    ax.plot([x1, x2], [ym + 0.055, ym + 0.055], color=INK, lw=1.1, zorder=5)
    ax.plot([x1, x2], [ym - 0.055, ym - 0.055], color=INK, lw=1.1, zorder=5)

    # encoder A/B back to the NUCLEO, under the blocks
    fb_y = 0.42
    x_enc = blocks["enc"][0] + blocks["enc"][1] * 0.5
    x_mcu = blocks["mcu"][0] + blocks["mcu"][1] * 0.5
    ax.plot([x_enc, x_enc, x_mcu], [by, fb_y, fb_y], color=VIOLET, lw=1.0, zorder=4)
    arrow(x_mcu, fb_y, x_mcu, by - 0.02, color=VIOLET, lw=1.0)
    ax.text(0.5 * (x_enc + x_mcu), fb_y + 0.08, "Encoder A/B to TIM3", fontsize=FS_BODY,
            color=VIOLET, ha="center", va="bottom")

    out_path = OUT_DIR / "D4_Stepper_Architecture.png"
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# Diagram D5: Drive Modes Excitation (Wave, Full, Half, Microstep)
# ---------------------------------------------------------------------------
def build_d5() -> Path:
    h_cm = 6.8
    fig = plt.figure(figsize=(17.0 * CM, h_cm * CM), dpi=DPI, facecolor="white")
    h_pt = h_cm * CM * 72.0

    left_m = 0.056
    right_m = 0.012
    col_gap = 0.032
    col_w = (1.0 - left_m - right_m - 3.0 * col_gap) / 4.0

    # vertical bands (figure fractions)
    h_wave = 0.142
    y_ia_bot = 1.0 - (29.0 + 3.0) / h_pt - h_wave       # title + subtitle above I_A
    y_ib_bot = y_ia_bot - 0.016 - h_wave
    y_xlab = y_ib_bot - 0.105                             # shared x label under the I_B ticks
    y_vec_top = y_xlab - 0.035
    y_vec_bot = 0.115
    h_vec = y_vec_top - y_vec_bot

    modes = [
        {"key": "wave",  "title": "(a) Wave drive", "sub": "1 phase on (theory)"},
        {"key": "full",  "title": "(b) Full step",  "sub": "2 phases on, 1.8°"},
        {"key": "half",  "title": "(c) Half step",  "sub": "1 or 2 phases on, 0.9°"},
        {"key": "micro", "title": "(d) Microstep",  "sub": "Sine/cosine, to 1/32"},
    ]

    def step_xy(vals: list[float]) -> tuple[np.ndarray, np.ndarray]:
        n = len(vals)
        edges = np.linspace(0.0, 4.0, n + 1)
        xs = np.repeat(edges, 2)[1:-1]
        ys = np.repeat(vals, 2)
        return xs, ys

    for idx, m in enumerate(modes):
        x0 = left_m + idx * (col_w + col_gap)
        ax_ia = fig.add_axes([x0, y_ia_bot, col_w, h_wave])
        ax_ib = fig.add_axes([x0, y_ib_bot, col_w, h_wave])
        ax_v  = fig.add_axes([x0, y_vec_bot, col_w, h_vec])

        panel_header(ax_ia, m["title"], m["sub"])

        key = m["key"]
        if key == "wave":
            ia_vals = [1.0, 0.0, -1.0, 0.0]
            ib_vals = [0.0, 1.0,  0.0, -1.0]
            vecs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
        elif key == "full":
            ia_vals = [1.0, -1.0, -1.0,  1.0]
            ib_vals = [1.0,  1.0, -1.0, -1.0]
            vecs = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        elif key == "half":
            ia_vals = [1.0, 1.0, 0.0, -1.0, -1.0, -1.0,  0.0,  1.0]
            ib_vals = [0.0, 1.0, 1.0,  1.0,  0.0, -1.0, -1.0, -1.0]
            vecs = list(zip(ia_vals, ib_vals))
        else:
            n_st = 32
            th = (np.arange(n_st) + 0.5) * (2.0 * np.pi / n_st)
            ia_vals = np.cos(th).tolist()
            ib_vals = np.sin(th).tolist()
            th_v = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
            vecs = [(math.cos(t), math.sin(t)) for t in th_v]
        x_a, y_a = step_xy(ia_vals)
        x_b, y_b = step_xy(ib_vals)

        # I_A and I_B waveform tracks
        for ax_w, xw, yw, col, ylbl, show_x in [
            (ax_ia, x_a, y_a, BLUE,   r"$I_A$", False),
            (ax_ib, x_b, y_b, ORANGE, r"$I_B$", True),
        ]:
            style_open_axes(ax_w, grid=False)
            ax_w.set_xlim(0.0, 4.0)
            ax_w.set_ylim(-1.26, 1.26)
            ax_w.set_yticks([-1.0, 0.0, 1.0])
            if idx == 0:
                ax_w.set_yticklabels(["−1", "0", "+1"])
                ax_w.set_ylabel(ylbl, fontsize=8.5, fontweight="bold", color=col, labelpad=2)
            else:
                ax_w.set_yticklabels([])
            ax_w.set_xticks([0, 1, 2, 3, 4])
            if show_x:
                ax_w.set_xticklabels(["0", "1", "2", "3", "4"])
            else:
                ax_w.set_xticklabels([])
                ax_w.tick_params(axis="x", length=0)
                ax_w.spines["bottom"].set_visible(False)

            for gx in (1.0, 2.0, 3.0, 4.0):
                ax_w.axvline(gx, color=GRID, lw=0.55, zorder=1)
            ax_w.axhline(0.0, color=INK, lw=0.65, ls=(0, (4, 2)), alpha=0.55, zorder=2)

            ax_w.fill_between(xw, 0.0, yw, color=col, alpha=0.14, zorder=3)
            ax_w.plot(xw, yw, color=col, lw=1.15 if key == "micro" else 1.45, zorder=4)

            if key == "micro":
                x_s = np.linspace(0.0, 4.0, 200)
                y_s = np.cos(0.5 * np.pi * x_s) if col == BLUE else np.sin(0.5 * np.pi * x_s)
                ax_w.plot(x_s, y_s, color=INK, lw=0.6, ls=(0, (2, 2)), alpha=0.45, zorder=5)

        # current-space vector locus (I_A against I_B)
        ax_v.set_aspect("equal", adjustable="box")
        ax_v.set_xlim(-2.0, 2.0)
        ax_v.set_ylim(-1.55, 1.95)
        ax_v.axis("off")

        ax_v.plot([-1.52, 1.52], [0.0, 0.0], color=GRID, lw=0.75, zorder=1)
        ax_v.plot([0.0, 0.0], [-1.52, 1.52], color=GRID, lw=0.75, zorder=1)
        ax_v.text(1.60, 0.0, r"$I_A$", fontsize=FS_BODY, color=BLUE, ha="left", va="center")
        ax_v.text(0.0, 1.60, r"$I_B$", fontsize=FS_BODY, color=ORANGE, ha="center", va="bottom")

        # unit torque circle (r = I_max)
        ax_v.add_patch(Circle((0.0, 0.0), 1.0, facecolor=BAND if key == "micro" else "none",
                              edgecolor=MUTED, linewidth=0.7, linestyle=(0, (3, 2)),
                              alpha=0.85, zorder=2))

        if key == "full":
            ax_v.add_patch(Circle((0.0, 0.0), math.sqrt(2.0), facecolor="none",
                                  edgecolor=BLUE, linewidth=0.6, linestyle=":", alpha=0.55, zorder=2))
            ax_v.text(1.22, 1.24, r"√2 $I$", fontsize=FS_BODY,
                      color=BLUE, ha="left", va="center")
        elif key == "half":
            ax_v.text(1.12, 1.12, "45°e", fontsize=FS_BODY, fontweight="bold",
                      color=ORANGE, ha="left", va="center")
        elif key == "micro":
            ax_v.add_patch(Circle((0.0, 0.0), 1.0, facecolor="none",
                                  edgecolor=GREEN, linewidth=1.05, zorder=3))

        for vx, vy in vecs:
            if key == "micro":
                ax_v.plot([0.0, vx], [0.0, vy], color=GREEN, lw=0.68, alpha=0.62, zorder=4)
                ax_v.scatter([vx], [vy], s=5.5, color=GREEN, edgecolors="none", zorder=5)
            else:
                vcol = BLUE if key == "full" else (ORANGE if key == "half" else INK2)
                is_diag = (abs(vx) > 0.5 and abs(vy) > 0.5)
                if key == "half" and not is_diag:
                    vcol = INK2
                ax_v.annotate(
                    "", xy=(vx, vy), xytext=(0.0, 0.0),
                    arrowprops=dict(arrowstyle="-|>", color=vcol, lw=1.02,
                                    shrinkA=0, shrinkB=0, mutation_scale=6.8),
                    zorder=5,
                )

    # one x label for the four I_B tracks
    fig.text(
        left_m + 0.5 * (1.0 - left_m - right_m), y_xlab,
        "Full steps (4 full steps = 1 electrical cycle = 360°e)",
        fontsize=8.5, color=INK2, ha="center", va="center",
    )

    handles = [
        plt.Line2D([0], [0], color=BLUE, lw=1.5, label=r"Phase A current ($I_A$)"),
        plt.Line2D([0], [0], color=ORANGE, lw=1.5, label=r"Phase B current ($I_B$)"),
        plt.Line2D([0], [0], color=MUTED, lw=0.8, ls=(0, (3, 2)), label=r"Unit torque circle ($r = I_{\max}$)"),
    ]
    fig.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.52, 0.004), ncol=3,
        frameon=False, fontsize=8.0, handlelength=2.0, columnspacing=2.0,
    )

    out_path = OUT_DIR / "D5_Drive_Modes_Excitation.png"
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return out_path


# ---------------------------------------------------------------------------
# Diagram D6: Theoretical Torque-Speed (Pull-In / Pull-Out) & Ramp vs Step
# ---------------------------------------------------------------------------
def build_d6() -> Path:
    h_cm = 5.7
    fig = plt.figure(figsize=(17.0 * CM, h_cm * CM), dpi=DPI, facecolor="white")
    h_pt = h_cm * CM * 72.0
    bot = 0.165
    top = 1.0 - (15.0 + 2.0) / h_pt            # title only above the axes

    ax_a = fig.add_axes([0.082, bot, 0.505, top - bot])
    ax_b = fig.add_axes([0.700, bot, 0.288, top - bot])

    # ---- Panel (a): torque-speed characteristic (schematic) ----
    style_open_axes(ax_a, grid=False)
    panel_header(ax_a, "(a) Torque–speed characteristic")

    f = np.linspace(0.0, 10.0, 500)
    t_base = 0.88 / (1.0 + (f / 6.35) ** 3.1) - 0.055 * (f / 10.0)
    t_dip = 0.16 * np.exp(-0.5 * ((f - 3.35) / 0.42) ** 2)
    t_out = np.clip(t_base - t_dip, 0.0, None)
    zero_idx = np.where(t_out <= 0.0)[0]
    if len(zero_idx) > 0:
        t_out[zero_idx[0]:] = 0.0

    f_in_max = 3.85
    t_in = np.where(f <= f_in_max, 0.64 * (1.0 - (f / f_in_max) ** 1.45), 0.0)

    t_load = 0.24
    f_pi = float(f[np.argmin(np.abs(t_in[:200] - t_load))])
    mask_hi = f > 4.5
    f_po = float(f[mask_hi][np.argmin(np.abs(t_out[mask_hi] - t_load))])

    ax_a.fill_between(f, 0.0, t_in, where=(t_in > 0), color=BAND, alpha=1.0, zorder=1)
    ax_a.fill_between(f, t_in, t_out, where=(t_out > t_in), color=BLUE, alpha=0.12, zorder=1)

    ax_a.plot(f[t_out > 0.001], t_out[t_out > 0.001], color=BLUE, lw=1.75, zorder=4)
    ax_a.plot(f[f <= f_in_max], t_in[f <= f_in_max], color=ORANGE, lw=1.65, zorder=4)

    ax_a.axhline(t_load, color=INK, lw=1.0, ls=(0, (4, 2)), zorder=3)
    ax_a.text(9.9, t_load + 0.03, "Load torque", fontsize=FS_BODY, color=INK, ha="right", va="bottom")

    ax_a.plot([f_pi, f_pi], [0.0, t_load], color=ORANGE, lw=0.9, ls=":", zorder=3)
    ax_a.plot([f_po, f_po], [0.0, t_load], color=BLUE, lw=0.9, ls=":", zorder=3)
    ax_a.scatter([f_pi, f_po], [t_load, t_load], s=18, color=[ORANGE, BLUE], edgecolors="none", zorder=6)

    # T_accel = J alpha: margin between pull-out torque and the load
    x_marg = 4.38
    y_marg_top = float(np.interp(x_marg, f, t_out))
    ax_a.annotate(
        "", xy=(x_marg, y_marg_top - 0.015), xytext=(x_marg, t_load + 0.015),
        arrowprops=dict(arrowstyle="<->", color=GREEN, lw=1.15, shrinkA=0, shrinkB=0, mutation_scale=8.0),
        zorder=6,
    )
    # DejaVu math for this label: the Helvetica alpha reads as "a"
    ax_a.text(x_marg + 0.16, t_load + 0.15, r"$T_{\mathrm{accel}} = J\alpha$", math_fontfamily="dejavusans",
              fontsize=8.0, color=GREEN, ha="left", va="center")

    ax_a.text(1.30, 0.11, "Start/stop\nregion", fontsize=FS_BODY, fontweight="bold",
              color=INK2, ha="center", va="center", linespacing=1.15)
    ax_a.text(5.70, 0.11, "Slew region (ramp needed)", fontsize=FS_BODY, fontweight="bold",
              color=BLUE, ha="center", va="center")
    ax_a.text(8.35, 0.92, "Loss of step", fontsize=FS_BODY, style="italic",
              color=MUTED, ha="center", va="center")

    y_dip = float(np.interp(3.35, f, t_out))
    ax_a.annotate(
        "Resonance dip\n(~600 Hz)", xy=(3.35, y_dip + 0.02), xytext=(3.70, 0.98),
        fontsize=FS_BODY, color=INK, ha="center", va="center", linespacing=1.12,
        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, connectionstyle="arc3,rad=-0.16",
                        mutation_scale=7.0, shrinkA=2),
        zorder=6,
    )

    x_roll = 6.75
    y_roll = float(np.interp(x_roll, f, t_out))
    ax_a.annotate(
        "Back-EMF and\n" + r"$L\,di/dt$ roll-off", xy=(x_roll, y_roll + 0.015), xytext=(7.95, 0.62),
        fontsize=FS_BODY, color=INK2, ha="center", va="center", linespacing=1.15,
        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=0.8, connectionstyle="arc3,rad=-0.12",
                        mutation_scale=7.0, shrinkA=2),
        zorder=6,
    )

    ax_a.text(0.20, 0.915, "Pull-out", fontsize=8.0, fontweight="bold", color=BLUE, ha="left", va="bottom")
    ax_a.text(0.20, 0.66, "Pull-in", fontsize=8.0, fontweight="bold", color=ORANGE, ha="left", va="bottom")

    ax_a.set_xlim(0.0, 10.0)
    ax_a.set_ylim(0.0, 1.09)
    ax_a.set_xticks([0.0, f_pi, f_po])
    ax_a.set_xticklabels(["0", r"$f_{\mathrm{pull\text{-}in}}$", r"$f_{\mathrm{pull\text{-}out}}$"])
    ax_a.set_yticks([0.0, t_load, 0.88])
    ax_a.set_yticklabels(["0", r"$T_L$", r"$T_{\mathrm{hold}}$"])
    ax_a.set_xlabel(r"Step frequency, $f_{\mathrm{step}}$", fontsize=8.5, labelpad=2)
    ax_a.set_ylabel(r"Torque, $T$", fontsize=8.5, labelpad=3)

    # ---- Panel (b): linear ramp against a step command (schematic) ----
    style_open_axes(ax_b, grid=False)
    panel_header(ax_b, "(b) Ramp against step")

    f_in_lvl = 0.34
    f_out_lvl = 0.88
    f_tgt = 0.72

    ax_b.axhspan(0.0, f_in_lvl, color=BAND, alpha=1.0, zorder=1)
    ax_b.axhspan(f_in_lvl, f_out_lvl, color=BLUE, alpha=0.12, zorder=1)
    ax_b.axhline(f_in_lvl, color=ORANGE, lw=0.9, ls=":", zorder=2)
    ax_b.axhline(f_out_lvl, color=BLUE, lw=0.9, ls=":", zorder=2)

    # step command straight to f_target above f_pull-in -> stalls
    t_r0 = 0.16
    t_step = np.array([0.0, t_r0, t_r0, 0.42])
    f_step_cmd = np.array([0.0, 0.0, f_tgt, f_tgt])
    ax_b.plot(t_step, f_step_cmd, color=ORANGE, lw=1.55, ls=(0, (4, 2)), zorder=4)
    ax_b.scatter([t_r0], [f_tgt], marker="x", s=34, color=ORANGE, linewidths=1.5, zorder=6)
    ax_b.text(t_r0 + 0.05, f_tgt + 0.075, "Step: stalls", fontsize=FS_BODY, fontweight="bold",
              color=ORANGE, ha="left", va="center")

    # linear ramp f(t) = f0 + a t from f0 <= f_pull-in
    f0 = 0.21
    t_r1, t_end = 0.68, 0.96
    t_ramp = np.array([0.0, t_r0, t_r0, t_r1, t_end])
    f_ramp = np.array([0.0, 0.0, f0, f_tgt, f_tgt])
    ax_b.plot(t_ramp, f_ramp, color=BLUE, lw=1.75, zorder=5)
    ax_b.scatter([t_r0, t_r1], [f0, f_tgt], s=16, color=BLUE, edgecolors="none", zorder=6)
    ax_b.text(0.80, 0.50, "Ramp\n" + r"$f_0 + a\,t$", fontsize=FS_BODY, fontweight="bold",
              color=BLUE, ha="center", va="center", linespacing=1.15)
    ax_b.text(0.96, 0.15, "Start/stop", fontsize=FS_BODY, color=INK2, ha="right", va="center")

    ax_b.set_xlim(0.0, 1.0)
    ax_b.set_ylim(0.0, 1.09)
    ax_b.set_xticks([0.0, t_r0, t_r1])
    ax_b.set_xticklabels(["0", r"$t_0$", r"$t_1$"])
    ax_b.set_yticks([0.0, f0, f_in_lvl, f_tgt, f_out_lvl])
    ax_b.set_yticklabels(["0", r"$f_0$", r"$f_{\mathrm{pull\text{-}in}}$", r"$f_{\mathrm{target}}$",
                          r"$f_{\mathrm{pull\text{-}out}}$"])
    ax_b.set_xlabel(r"Time, $t$", fontsize=8.5, labelpad=2)
    ax_b.set_ylabel(r"Step frequency, $f(t)$", fontsize=8.5, labelpad=3)

    out_path = OUT_DIR / "D6_Torque_Speed_PullIn_PullOut.png"
    fig.savefig(out_path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return out_path


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    configure_rc()
    paths = [build_d4(), build_d5(), build_d6()]
    from PIL import Image
    for p in paths:
        with Image.open(p) as im:
            w, h = im.size
        print(f"OK  {p.name:40s}  {w} x {h} px  ({p.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Schematic figure of the Lab 2.3 (BLDC motor) report: theory that no screenshot can show.

    python3 "report generation scripts/lab23_diagrams.py" [output folder]

Writes (default folder: Figures/lab23_report):
    D1_six_step_and_foc.png   (a) ideal six-step drive of a three-phase BLDC motor: phase states in the
                              six sectors, trapezoidal back-EMF, zero crossings, 30° commutation delay.
The block diagrams of the firmware's six-step loop (draw_six_step_loop) and of FOC (draw_foc) are kept
for reuse but not drawn: the report describes both in text, equations and a table, to stay inside the
45-page limit of the three-lab report.

The measured waveforms are the oscilloscope screenshots themselves (Bocchi/); this figure only shows the
ideal case they are compared with. Same look as Scripts/lab_style.m and lab21_diagrams.py.
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

INK, INK2, MUTED, GRID, AXIS, BAND = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#f0efec"
BLUE, ORANGE, GREEN = "#2a78d6", "#eb6834", "#008300"
PHASE_C = {1: BLUE, 2: ORANGE, 3: GREEN}
SEG = {"H": INK2, "F": MUTED, "L": GRID}
CM = 1 / 2.54
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(os.path.dirname(HERE), "Figures", "lab23_report")
H = 0.9      # block height in the control diagrams

plt.rcParams.update({
    "font.family": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 8.5, "axes.linewidth": 0.6,
    "mathtext.fontset": "custom", "mathtext.rm": "Helvetica", "mathtext.it": "Helvetica:italic",
    "mathtext.bf": "Helvetica:bold",
})


def panel_title(ax, main, sub=None):
    ax.annotate(main, xy=(0, 1), xycoords="axes fraction", xytext=(0, 15 if sub else 3), textcoords="offset points",
                fontsize=9.5, fontweight="bold", color=INK, va="bottom", ha="left", annotation_clip=False)
    if sub:
        ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 3), textcoords="offset points",
                    fontsize=8, color=INK2, va="bottom", ha="left", annotation_clip=False)


def trapezoid(theta):
    """Ideal back-EMF of phase 1, unit amplitude: rising 0-60° (floating), +1 60-180°, falling 180-240°, -1 after."""
    t = np.mod(theta, 360)
    return np.select([t < 60, t < 180, t < 240], [(t - 30) / 30, 1.0, 1 - (t - 180) / 30], -1.0)


def draw_six_step(ax):
    states = {1: "FHHFLL", 2: "LLFHHF", 3: "HFLLFH"}
    lane = {1: 2, 2: 1, 3: 0}
    th = np.linspace(-20, 380, 1601)
    for ch in (1, 2, 3):
        off = lane[ch] * 3.3
        ax.axhline(off, color=AXIS, lw=0.5)
        ax.plot(th, off + trapezoid(th - 120 * (ch - 1)), color=PHASE_C[ch], lw=1.5)
        for k in range(6):
            s = states[ch][k]
            ax.add_patch(Rectangle((60 * k, off - 1.72), 60, 0.46, color=SEG[s], lw=0))
            ax.text(60 * k + 30, off - 1.49, s, ha="center", va="center", fontsize=6.3, color="w" if s != "L" else INK2)
        for z, fill in ((30 + 120 * (ch - 1), True), (210 + 120 * (ch - 1), False)):
            for zz in (z - 360, z, z + 360):
                if -20 <= zz <= 380:
                    ax.plot(zz, off, "o", ms=4.5, color=PHASE_C[ch], mfc=PHASE_C[ch] if fill else "w", mew=1.1, zorder=5)
        ax.text(-24, off, f"{ch}", ha="right", va="center", fontsize=9, fontweight="bold", color=PHASE_C[ch])
    for k in range(7):
        ax.axvline(60 * k, color=INK2, lw=0.6, ls=":")
    for k in range(6):
        ax.text(60 * k + 30, 8.75, f"{k + 1}", ha="center", va="center", fontsize=7.5, color=INK2)
    ax.text(-24, 8.75, "sector", ha="right", va="center", fontsize=7, color=INK2)
    ax.add_patch(FancyArrowPatch((30, 7.85), (60, 7.85), arrowstyle="-|>", mutation_scale=7, color=INK, lw=0.9))
    ax.text(45, 8.0, "30°", ha="center", va="bottom", fontsize=7, color=INK)
    ax.add_patch(FancyArrowPatch((30, 4.64), (150, 4.64), arrowstyle="<|-|>", mutation_scale=7, color=INK2, lw=0.8))
    ax.text(72, 4.42, "120°: phase 2 lags phase 1", ha="center", va="top", fontsize=7, color=INK2)
    ax.set_xlim(-32, 384)
    ax.set_ylim(-2.0, 9.1)
    ax.set_xticks(range(0, 361, 60))
    ax.set_yticks([])
    for s in ("left", "right", "top"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(axis="x", colors=INK2, labelsize=7.5, direction="out", length=2.5)
    ax.set_xlabel(r"Electrical angle $\theta_e = p\,\theta_m$ (deg)", fontsize=8)
    panel_title(ax, "Ideal six-step drive and trapezoidal back-EMF",
                "lines: back-EMF e1, e2, e3; bands: H bus (PWM), F floating, L ground; dots: zero crossings")


def box(ax, x, y, w, h, text, fc="white", ec=INK2, fs=7.0, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=0.8))
    ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=INK, fontweight="bold" if bold else "normal",
            linespacing=1.2)


def arrow(ax, pts, label=None, color=INK2, lx=None, ly=None, ha="center", va="bottom"):
    for a, b in zip(pts[:-2], pts[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, lw=0.9, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=7, color=color, lw=0.9,
                                 shrinkA=0, shrinkB=0))
    if label:
        if lx is None:
            (x0, y0), (x1, y1) = pts[0], pts[1]
            lx, ly = (x0 + x1) / 2, (y0 + y1) / 2 + 0.08
        ax.text(lx, ly, label, ha=ha, va=va, fontsize=6.8, color=INK2)


def draw_six_step_loop(ax):
    ax.set_xlim(0, 20); ax.set_ylim(0.2, 3.3); ax.axis("off")
    y1, y0 = 2.55, 0.85
    box(ax, 2.0, y1, 2.4, H, "speed PI\n1 kHz loop")
    box(ax, 6.3, y1, 3.4, H, "six-step logic\n(commutation table)")
    box(ax, 11.0, y1, 3.4, H, "3-phase inverter\nIHM08M1, 70 kHz")
    box(ax, 16.4, y1, 2.4, H, "A2212\nmotor", fc=BAND, bold=True)
    box(ax, 15.3, y0, 4.5, H, "phase-voltage divider\n+ ADC, 1 sample per PWM")
    box(ax, 9.8, y0, 3.8, H, "zero crossing, then\nwait 30° and commutate")
    box(ax, 2.6, y0, 3.6, H, "speed from step time\n" r"$n = 60/(6\,p\,\Delta t)$")
    arrow(ax, [(0.0, y1), (0.8, y1)], r"$n^*$")
    arrow(ax, [(3.2, y1), (4.6, y1)], "duty D")
    arrow(ax, [(8.0, y1), (9.3, y1)], "gates")
    arrow(ax, [(12.7, y1), (15.2, y1)], "phases 1-3")
    arrow(ax, [(17.6, y1), (18.8, y1), (18.8, y0), (17.55, y0)], "floating phase", lx=18.9, ly=1.7, ha="left", va="center")
    arrow(ax, [(13.05, y0), (11.7, y0)])
    arrow(ax, [(9.8, y0 + H / 2), (9.8, 1.75), (6.3, 1.75), (6.3, y1 - H / 2)], "next step", lx=8.05, ly=1.67, va="top")
    arrow(ax, [(7.9, y0), (4.4, y0)])
    arrow(ax, [(2.0, y0 + H / 2), (2.0, y1 - H / 2)], "measured n", lx=2.15, ly=1.7, ha="left", va="center")
    panel_title(ax, "(b) Six-step control with back-EMF sensing (sensorless)",
                "as in the BLDC Explorer firmware (STM32 MC SDK six-step): two phases conduct, the third floats")


def draw_foc(ax):
    ax.set_xlim(0, 20); ax.set_ylim(0.2, 3.3); ax.axis("off")
    y1, y0 = 2.55, 0.85
    box(ax, 1.9, y1, 2.2, H, "speed PI")
    box(ax, 5.7, y1, 3.0, H, "current PI\n" r"$i_d^* = 0$, $i_q^*$")
    box(ax, 9.5, y1, 2.3, H, "inverse\nPark")
    box(ax, 12.9, y1, 1.9, H, "SVPWM")
    box(ax, 16.8, y1, 2.6, H, "inverter +\nmotor", fc=BAND, bold=True)
    box(ax, 15.6, y0, 3.2, H, "Clarke\n" r"$i_a, i_b \to i_\alpha, i_\beta$")
    box(ax, 10.8, y0, 3.2, H, r"Park with $\theta_e$" "\n" r"$i_\alpha, i_\beta \to i_d, i_q$")
    box(ax, 4.6, y0, 3.8, H, "encoder or observer\n" r"angle $\theta_e$, speed $\omega$")
    arrow(ax, [(0.0, y1), (0.8, y1)], r"$n^*$")
    arrow(ax, [(3.0, y1), (4.2, y1)], r"$i_q^*$")
    arrow(ax, [(7.2, y1), (8.35, y1)], r"$v_d, v_q$")
    arrow(ax, [(10.65, y1), (11.95, y1)], r"$v_\alpha, v_\beta$")
    arrow(ax, [(13.85, y1), (15.5, y1)], "3 phases")
    arrow(ax, [(18.1, y1), (18.8, y1), (18.8, y0), (17.2, y0)], "phase currents", lx=18.9, ly=1.7, ha="left", va="center")
    arrow(ax, [(14.0, y0), (12.4, y0)])
    arrow(ax, [(10.8, y0 + H / 2), (10.8, 1.75), (5.7, 1.75), (5.7, y1 - H / 2)], r"$i_d, i_q$", lx=7.6, ly=1.8, va="bottom")
    arrow(ax, [(6.5, y0), (9.2, y0)], r"$\theta_e$")
    arrow(ax, [(6.2, y0 + H / 2), (6.2, 1.52), (9.3, 1.52), (9.3, y1 - H / 2)], r"$\theta_e$", lx=7.75, ly=1.47, va="top")
    arrow(ax, [(2.7, y0), (1.4, y0), (1.4, y1 - H / 2)], r"$\omega$", lx=1.25, ly=1.7, ha="right", va="center")
    panel_title(ax, "(b) Field-oriented control (FOC)",
                "sinusoidal currents in all three phases; the current vector is held at 90° to the rotor flux")


def main(out_dir=OUT_DIR):
    os.makedirs(out_dir, exist_ok=True)
    fig = plt.figure(figsize=(17 * CM, 6.9 * CM))
    draw_six_step(fig.add_subplot(1, 1, 1))
    path = os.path.join(out_dir, "D1_six_step_and_foc.png")
    fig.savefig(path, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("written", path)


if __name__ == "__main__":
    main(*sys.argv[1:])

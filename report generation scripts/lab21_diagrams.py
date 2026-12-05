#!/usr/bin/env python3
"""Schematic figures of the Lab 2.1 report that are drawn, not measured.

    python3 "report generation scripts/lab21_diagrams.py" [output folder]

Writes (default folder: Figures/lab21_report):
    D1_hbridge_drive_modes.png    H-bridge, and the bridge voltage in sign-magnitude and locked anti-phase
    D2_current_signal_chain.png   signal conditioning of the current reading, step by step
    D3_dc_motor_model.png         electrical and mechanical model of the brushed DC motor

Same look as Scripts/lab_style.m: 17 cm wide, 300 dpi, the lab palette.
"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

INK, INK2, MUTED, GRID, BAND = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#f0efec"
BLUE, ORANGE, GREEN = "#2a78d6", "#eb6834", "#008300"
CM = 1 / 2.54

plt.rcParams.update({
    "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 8.5,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Helvetica",
    "mathtext.it": "Helvetica:italic",
    "mathtext.bf": "Helvetica:bold",
    "axes.linewidth": 0.6,
})


def panel_title(ax, main, sub=None, y=1.0):
    """Bold title and grey subtitle, offset in points above the axes."""
    ax.annotate(main, xy=(0, y), xycoords="axes fraction", xytext=(0, 15 if sub else 3), textcoords="offset points",
                fontsize=9.5, fontweight="bold", color=INK, va="bottom", ha="left", annotation_clip=False)
    if sub:
        ax.annotate(sub, xy=(0, y), xycoords="axes fraction", xytext=(0, 3), textcoords="offset points",
                    fontsize=8, color=INK2, va="bottom", ha="left", annotation_clip=False)


def wire(ax, pts, color=INK, lw=1.1, **kw):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", **kw)


def switch(ax, x, y, name, side):
    """Vertical switch centred on (x, y), drawn open; label on `side` ('l' or 'r')."""
    h = 0.55
    wire(ax, [(x, y + h), (x, y + 0.22)])
    wire(ax, [(x, y - h), (x, y - 0.22)])
    wire(ax, [(x, y - 0.22), (x + (0.2 if side == "r" else -0.2), y + 0.2)], lw=1.4)
    for yy in (y + 0.22, y - 0.22):
        ax.add_patch(Circle((x, yy), 0.035, color=INK, zorder=5))
    dx = 0.3 if side == "r" else -0.3
    ax.text(x + dx, y, name, ha="left" if side == "r" else "right", va="center", fontsize=8.5, color=INK, fontweight="bold")


def fig_hbridge(out):
    fig = plt.figure(figsize=(17 * CM, 7.6 * CM))
    gs = fig.add_gridspec(2, 2, width_ratios=[0.82, 1.5], left=0.02, right=0.86, top=0.86, bottom=0.12, hspace=1.05, wspace=0.13)

    # ---- (a) the bridge
    ax = fig.add_subplot(gs[:, 0])
    ax.set_xlim(-0.4, 5.0); ax.set_ylim(-0.95, 4.6); ax.axis("off")
    panel_title(ax, "(a) H-bridge", "Four switches, the motor between A and B", y=1.0)
    top, bot, xa, xb = 4.0, 0.2, 1.0, 3.6
    wire(ax, [(0.2, top), (4.4, top)])
    wire(ax, [(0.2, bot), (4.4, bot)])
    ax.text(0.12, top, r"$+V_{dd}$", ha="right", va="center", fontsize=8.5, color=INK)
    ax.text(0.12, bot, "0 V", ha="right", va="center", fontsize=8.5, color=INK)
    for x, hi, lo, side in ((xa, "Q1", "Q2", "l"), (xb, "Q3", "Q4", "r")):
        wire(ax, [(x, top), (x, 3.65)]); switch(ax, x, 3.1, hi, side)
        wire(ax, [(x, 2.55), (x, 1.65)]); switch(ax, x, 1.1, lo, side)
        wire(ax, [(x, 0.55), (x, bot)])
        ax.add_patch(Circle((x, 2.1), 0.045, color=INK, zorder=5))
    wire(ax, [(xa, 2.1), (1.85, 2.1)]); wire(ax, [(2.75, 2.1), (xb, 2.1)])
    ax.add_patch(Circle((2.3, 2.1), 0.45, facecolor="white", edgecolor=INK, lw=1.2, zorder=4))
    ax.text(2.3, 2.1, "M", ha="center", va="center", fontsize=10, fontweight="bold", color=INK, zorder=6)
    ax.text(xa + 0.18, 2.32, "A", fontsize=8.5, color=INK2); ax.text(xb - 0.18, 2.32, "B", fontsize=8.5, color=INK2, ha="right")
    ax.add_patch(FancyArrowPatch((1.45, 1.55), (3.15, 1.55), arrowstyle="-|>", mutation_scale=8, color=BLUE, lw=1.1))
    ax.text(2.3, 1.38, r"forward, $v_{AB} > 0$", ha="center", va="top", fontsize=7.2, color=BLUE)
    ax.text(2.3, -0.5, "Never Q1 with Q2, or Q3 with Q4:\nthat shorts the supply, so a dead\ntime separates the two", ha="center", va="center", fontsize=7.2, color=INK2, linespacing=1.1)

    # ---- (b), (c) the bridge voltage in the two modes at the same command
    def wave(ax, lo, title, sub, on_txt, off_txt, frac, color, mean):
        ax.set_xlim(0, 4); ax.set_ylim(-1.45, 1.45)
        for s in ("top", "right"): ax.spines[s].set_visible(False)
        for s in ("left", "bottom"): ax.spines[s].set_color(INK2)
        ax.tick_params(colors=INK2, length=2.5, width=0.6, labelsize=8)
        ax.set_yticks([-1, 0, 1]); ax.set_yticklabels([r"$-V_{dd}$", "0", r"$+V_{dd}$"])
        ax.set_xticks([0, 1, 2, 3, 4]); ax.set_xticklabels(["0", "T", "2T", "3T", "4T"])
        ax.axhline(0, color=GRID, lw=0.8, zorder=0)
        xs, ys = [0], [lo]
        for k in range(4):
            xs += [k, k, k + frac, k + frac, k + 1]; ys += [lo, 1, 1, lo, lo]
        ax.fill_between(xs, ys, 0, color=color, alpha=0.14, lw=0)
        ax.plot(xs, ys, color=color, lw=1.4)
        ax.axhline(mean, color=INK, lw=1.0, ls=(0, (4, 2)))
        # the switches that conduct are written beside the two voltage levels, outside the waveform
        ax.text(4.05, mean, f"mean {mean:.1f} $V_{{dd}}$", va="center", ha="left", fontsize=7.5, color=INK, clip_on=False)
        ax.text(4.05, 1.0, on_txt, va="center", ha="left", fontsize=7.5, color=INK2, clip_on=False)
        ax.text(4.05, lo, off_txt, va="center", ha="left", fontsize=7.5, color=INK2, clip_on=False)
        panel_title(ax, title, sub, y=1.0)

    ax = fig.add_subplot(gs[0, 1])
    wave(ax, 0, "(b) Sign-magnitude, command +50 %", r"PWM pin: duty $D$ = 50 %. DIR pin: direction.  $\bar v_{AB} = \pm D\,V_{dd}$",
         "Q1+Q4 on", "Q2+Q4 on (brake)", 0.5, BLUE, 0.5)
    ax = fig.add_subplot(gs[1, 1])
    wave(ax, -1, "(c) Locked anti-phase, command +50 %", r"PWM signal on the DIR pin: $+V_{dd}$ for $D$ = 75 % of the period.  $\bar v_{AB} = (2D-1)\,V_{dd}$",
         "Q1+Q4 on", "Q2+Q3 on", 0.75, ORANGE, 0.5)
    ax.set_xlabel("Time (PWM periods)", color=INK2, fontsize=8.5)
    fig.savefig(os.path.join(out, "D1_hbridge_drive_modes.png"), dpi=300, facecolor="white")
    plt.close(fig)


def fig_chain(out):
    fig = plt.figure(figsize=(17 * CM, 4.0 * CM))
    ax = fig.add_axes([0.005, 0.02, 0.99, 0.96]); ax.set_xlim(0, 100); ax.set_ylim(0, 23); ax.axis("off")
    steps = [
        ("Motor\ncurrent", "in a wire through\nthe sensor hole", BAND),
        ("WCS1700\nHall sensor", r"$V_{out} = V_0 + N\,S\,I$", "white"),
        ("12-bit ADC\n(PA1), 1 kHz", "counts, 0 to 4095", "white"),
        ("1  Calibration", "counts to amps\nwith a fitted line", "white"),
        ("2  Zero offset", "idle reading of\nthe run removed", "white"),
        ("3  Filter", "low-pass, 10 Hz\n(Butterworth,\norder 2)", "white"),
        ("Current (A)", "mean and ripple\nof each step", BAND),
    ]
    n = len(steps); w = 12.2; gap = (100 - n * w) / (n - 1); y0, h = 5.0, 14.5
    for k, (head, body, face) in enumerate(steps):
        x = k * (w + gap)
        ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0,rounding_size=0.9", facecolor=face, edgecolor=INK2, lw=0.9))
        ax.text(x + w / 2, y0 + h - 1.3, head, ha="center", va="top", fontsize=8, fontweight="bold", color=INK, linespacing=1.15)
        ax.text(x + w / 2, y0 + 1.3, body, ha="center", va="bottom", fontsize=6.6, color=INK2, linespacing=1.2)
        if k < n - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.25, y0 + h / 2), (x + w + gap - 0.25, y0 + h / 2), arrowstyle="-|>",
                                         mutation_scale=7, color=INK2, lw=0.9))
    ax.text(0, 21.2, "On the board", fontsize=8, color=MUTED, va="center")
    ax.plot([0, 3 * w + 2 * gap], [19.9, 19.9], color=MUTED, lw=0.8)
    ax.text(3 * (w + gap), 21.2, "In Simulink and MATLAB (signal conditioning)", fontsize=8, color=MUTED, va="center")
    ax.plot([3 * (w + gap), 100], [19.9, 19.9], color=MUTED, lw=0.8)
    ax.text(50, 2.2, r"$I = (ADC - ADC_0)/k$;  $ADC_0$ and $k$ come from the calibration against a bench supply in constant-current mode",
            ha="center", va="center", fontsize=7.6, color=INK2)
    fig.savefig(os.path.join(out, "D2_current_signal_chain.png"), dpi=300, facecolor="white")
    plt.close(fig)


def fig_motor(out):
    fig = plt.figure(figsize=(17 * CM, 4.9 * CM))
    ax = fig.add_axes([0.01, 0.02, 0.98, 0.96]); ax.set_xlim(0, 17); ax.set_ylim(-0.45, 4.3); ax.axis("off")
    # electrical loop
    y1, y0 = 3.3, 0.7
    wire(ax, [(0.9, y1), (1.9, y1)])
    ax.add_patch(Rectangle((1.9, y1 - 0.2), 1.3, 0.4, facecolor="white", edgecolor=INK, lw=1.1)); ax.text(2.55, y1 + 0.33, "$R$", ha="center", va="bottom", fontsize=9)
    wire(ax, [(3.2, y1), (3.9, y1)])
    import numpy as np
    t = np.linspace(0, 1, 200)
    ax.plot(3.9 + 1.4 * t, y1 + 0.2 * np.abs(np.sin(4 * np.pi * t)), color=INK, lw=1.1); ax.text(4.6, y1 + 0.33, "$L$", ha="center", va="bottom", fontsize=9)
    wire(ax, [(5.3, y1), (6.3, y1), (6.3, 2.5)])
    ax.add_patch(Circle((6.3, 2.0), 0.5, facecolor="white", edgecolor=INK, lw=1.2)); ax.text(6.3, 2.0, "M", ha="center", va="center", fontweight="bold", fontsize=10)
    wire(ax, [(6.3, 1.5), (6.3, y0), (0.9, y0)])
    ax.add_patch(Circle((0.9, y1), 0.06, color=INK)); ax.add_patch(Circle((0.9, y0), 0.06, color=INK))
    ax.text(0.55, 2.0, "$v_{in}$", ha="center", va="center", fontsize=9.5)
    ax.text(0.9, y1 - 0.2, "+", ha="center", va="top", fontsize=8); ax.text(0.9, y0 + 0.16, "−", ha="center", va="bottom", fontsize=8)
    ax.add_patch(FancyArrowPatch((1.05, y1 + 0.42), (1.8, y1 + 0.42), arrowstyle="-|>", mutation_scale=7, color=BLUE, lw=1)); ax.text(1.42, y1 + 0.5, "$i$", ha="center", va="bottom", color=BLUE, fontsize=9)
    ax.text(7.0, 2.0, r"$v_{emf} = K_b\,\omega$", ha="left", va="center", fontsize=8.5, color=INK2)
    # mechanical side
    wire(ax, [(6.8, 2.0), (6.95, 2.0)], color=INK2)
    ax.add_patch(Rectangle((10.2, 1.45), 1.5, 1.1, facecolor=BAND, edgecolor=INK, lw=1.1)); ax.text(10.95, 2.0, "$J$", ha="center", va="center", fontsize=9.5)
    wire(ax, [(9.4, 2.0), (10.2, 2.0)], lw=2.2); wire(ax, [(11.7, 2.0), (12.6, 2.0)], lw=2.2)
    ax.add_patch(FancyArrowPatch((9.5, 2.75), (10.6, 2.75), arrowstyle="-|>", mutation_scale=7, color=BLUE, lw=1, connectionstyle="arc3,rad=-0.35"))
    ax.text(10.05, 3.2, r"$\tau_m = K_m\,i$,  $\omega$", ha="center", va="bottom", fontsize=8.5, color=BLUE)
    ax.add_patch(FancyArrowPatch((12.5, 2.75), (11.5, 2.75), arrowstyle="-|>", mutation_scale=7, color=ORANGE, lw=1, connectionstyle="arc3,rad=0.35"))
    ax.text(12.1, 3.2, r"$\tau_L + B\,\omega$", ha="center", va="bottom", fontsize=8.5, color=ORANGE)
    ax.text(3.6, -0.05, r"Electrical:  $L\,\dfrac{di}{dt} + R\,i + K_b\,\omega = v_{in}$", ha="center", va="center", fontsize=8.5, color=INK)
    ax.text(11.0, 0.35, r"Mechanical:  $J\,\dfrac{d\omega}{dt} + B\,\omega - K_m\,i = -\tau_L$", ha="center", va="center", fontsize=8.5, color=INK)
    ax.text(13.3, 2.0, "At steady state:\n" r"$\omega = -(\omega_{NL}/\tau_{ST})\,\tau_L + \omega_{NL}$" "\n" r"$i = ((i_{ST} - i_{NL})/\tau_{ST})\,\tau_L + i_{NL}$",
            ha="left", va="center", fontsize=8.2, color=INK2, linespacing=1.5)
    fig.savefig(os.path.join(out, "D3_dc_motor_model.png"), dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "Figures", "lab21_report")
    os.makedirs(out, exist_ok=True)
    fig_hbridge(out); fig_chain(out); fig_motor(out)
    print("Diagrams written to", os.path.abspath(out))

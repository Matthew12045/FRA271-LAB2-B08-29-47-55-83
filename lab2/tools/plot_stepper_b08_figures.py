#!/usr/bin/env python3
"""
Lab 2.2 Stepper Motor Figures (Group B08)
=========================================
Writes the six data figures of the Lab 2.2 report to stepper_data/report_b08/figures/
(2008 px wide = 17.0 cm at 300 dpi), drawn in the Lab 2.1 figure style
(DCmotorlab/Scripts/lab_style.m and "report generation scripts/lab21_diagrams.py"):

  - Helvetica, the lab_style.m sizes: 8.5 pt tick labels, 9.35 pt axis labels,
    9.5 pt bold left-aligned panel title "(a) ..." with an 8 pt grey subtitle that
    gives the conditions, 8 pt boxless legends, 7.5-8 pt notes
  - palette P (ink #0b0b0b, ink2 #52514e, muted #898781, grid #e1e0d9, band #f0efec,
    P.cat = #2a78d6 #eb6834 #008300 #6250d6 #eda100 #e34948)
  - open axes (no top/right spine), ticks out, solid pale grid, filled markers without
    an edge (4.5 pt), open white markers for the runs that stalled or were cut off
  - raw 1 kHz speed in thin grey under the 10 Hz low-pass speed and the dashed theory
  - no rubric codes, file names or result sentences inside the figures: the Word
    captions and the text carry those

Figures:
  1. Fig_S1_R4R5_FreqVsSpeed.png
  2. Fig_S2_R3_Modes_RawVsLPF_FFT.png
  3. Fig_S3_R6_PullIn_FullVsHalf.png
  4. Fig_S4_R8_LossStep_TimeSeries.png
  5. Fig_S5_R8_PullOut_vs_Accel.png
  6. Fig_S6_AppB_Diagnostics.png
"""

from __future__ import annotations

import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplcache_lab2")

import csv
import json
import math
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.font_manager import FontProperties
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.textpath import TextPath
import numpy as np
from scipy.signal import lfilter

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV_DIR = REPO_ROOT / "stepper_data" / "final_5trials" / "raw_csv"
B08_ROOT = REPO_ROOT / "stepper_data" / "report_b08"
JSON_PATH = B08_ROOT / "lab22_results.json"
TBL_DIR = B08_ROOT / "tables"
FIG_DIR = B08_ROOT / "figures"

FIG_W_PX = 2008
DPI = 300
FIG_W_IN = FIG_W_PX / DPI  # exact 2008 px at 300 dpi (17.001 cm)
CM = 1.0 / 2.54

LPF_B = np.array([0.000944691843840, 0.001889383687680, 0.000944691843840], dtype=np.float64)
LPF_A = np.array([1.0, -1.911197067426073, 0.914975834801434], dtype=np.float64)

# DCmotorlab/Scripts/lab_style.m palette P
INK    = "#0b0b0b"   # titles, legend text, theory / median lines
INK2   = "#52514e"   # spines, ticks, axis labels, subtitles, notes
MUTED  = "#898781"   # raw 1 kHz waveforms
GRID   = "#e1e0d9"
BAND   = "#f0efec"
SHADE  = "#e6e5e0"

BLUE   = "#2a78d6"
ORANGE = "#eb6834"
GREEN  = "#008300"
VIOLET = "#6250d6"
AMBER  = "#eda100"
RED    = "#e34948"

# P.cat(1:6) in order for DRV8825 Full -> 1/32
P_CAT        = [BLUE, ORANGE, GREEN, VIOLET, AMBER, RED]
MODE_MARKERS = ["o", "s", "^", "D", "v", "P"]
MODE_SHORT   = ["Full", "Half", "1/4", "1/8", "1/16", "1/32"]

# lab_style.m font sizes (pt)
FS_TICK  = 8.5
FS_LABEL = 9.35   # MATLAB axis label = 1.1 x 8.5
FS_TITLE = 9.5
FS_SUB   = 8.0
FS_LEG   = 8.0
FS_NOTE  = 8.0
FS_SMALL = 7.5    # value labels and short marks (st.vline size)

HEADER_PT = 29.0  # height of title + subtitle above an axes


# ---------------------------------------------------------------------------
# Styling & IO helpers (mirroring lab_style.m & lab21_diagrams.py)
# ---------------------------------------------------------------------------
def configure_rc() -> None:
    plt.rcParams.update({
        "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
        "mathtext.fontset": "custom",
        "mathtext.rm": "Helvetica",
        "mathtext.it": "Helvetica:italic",
        "mathtext.bf": "Helvetica:bold",
        "font.size": FS_TICK,
        "axes.titlesize": FS_TITLE,
        "axes.labelsize": FS_LABEL,
        "axes.labelcolor": INK2,
        "axes.edgecolor": INK2,
        "axes.linewidth": 0.6,
        "axes.facecolor": "#ffffff",
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.unicode_minus": True,
        "axes.labelpad": 3.0,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "grid.alpha": 1.0,
        "grid.linestyle": "-",
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.labelsize": FS_TICK,
        "ytick.labelsize": FS_TICK,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.pad": 2.5,
        "ytick.major.pad": 2.5,
        "legend.frameon": False,
        "legend.fontsize": FS_LEG,
        "legend.labelcolor": INK,
        "legend.handlelength": 2.0,
        "legend.handletextpad": 0.5,
        "legend.borderaxespad": 0.3,
        "legend.labelspacing": 0.35,
        "legend.columnspacing": 1.4,
        "figure.facecolor": "#ffffff",
        "savefig.facecolor": "#ffffff",
        "savefig.dpi": DPI,
    })


def new_fig(h_cm: float) -> plt.Figure:
    return plt.figure(figsize=(FIG_W_IN, h_cm * CM), dpi=DPI)


def add_ax(fig: plt.Figure, left: float, bottom: float, width: float, height: float) -> plt.Axes:
    """Axes placed in figure fractions (keeps the 2008 px width; no tight cropping)."""
    return fig.add_axes([left, bottom, width, height])


def style_ax(ax: plt.Axes, grid: bool = True, grid_axis: str = "both") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(INK2)
    ax.spines["bottom"].set_color(INK2)
    ax.spines["left"].set_linewidth(0.6)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.tick_params(top=False, right=False, direction="out", colors=INK2, length=3.0, width=0.6,
                   labelsize=FS_TICK)
    ax.set_axisbelow(True)
    if grid:
        ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.6, linestyle="-", alpha=1.0)
    else:
        ax.grid(False)


def panel_header(ax: plt.Axes, title: str, subtitle: str = "") -> None:
    """lab21_diagrams.py panel_title: bold title + grey subtitle, offset in points above the axes."""
    ax.annotate(
        title, xy=(0.0, 1.0), xycoords="axes fraction",
        xytext=(0, 15 if subtitle else 3), textcoords="offset points",
        ha="left", va="bottom", fontsize=FS_TITLE, fontweight="bold",
        color=INK, annotation_clip=False,
    )
    if subtitle:
        ax.annotate(
            subtitle, xy=(0.0, 1.0), xycoords="axes fraction",
            xytext=(0, 3), textcoords="offset points",
            ha="left", va="bottom", fontsize=FS_SUB, color=INK2, annotation_clip=False,
        )


def note(ax: plt.Axes, x: float, y: float, s: str, **kw) -> None:
    """lab_style.m st.note: 8 pt grey text."""
    kw.setdefault("fontsize", FS_NOTE)
    kw.setdefault("color", INK2)
    ax.text(x, y, s, **kw)


def short_freq(f: float) -> str:
    """lab_style.m shortFreq: 200, 800, 1k, 1.2k."""
    return f"{f / 1000:g}k" if f >= 1000 else f"{f:g}"


def text_width_pt(s: str, size: float, weight: str = "normal") -> float:
    fp = FontProperties(family=plt.rcParams["font.family"], size=size, weight=weight)
    return TextPath((0, 0), s, prop=fp).get_extents().width


def load_raw(stem: str) -> dict[str, np.ndarray]:
    p = RAW_CSV_DIR / f"{stem}.csv"
    with p.open("r", newline="") as fh:
        header = next(csv.reader(fh))
    arr = np.loadtxt(p, delimiter=",", skiprows=1, dtype=np.float64)
    d = {col: arr[:, i] for i, col in enumerate(header)}
    om = d["omega_rad_s"]
    sgn = 1.0 if float(np.mean(om)) >= 0.0 else -1.0
    d["rpm_signed"] = sgn * (om / (2.0 * math.pi)) * 60.0
    d["rpm_signed_lpf"] = lfilter(LPF_B, LPF_A, d["rpm_signed"])
    return d


def save_exact(fig: plt.Figure, filename: str) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = FIG_DIR / filename
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out


def top_of_axes(h_cm: float, header_pt: float = HEADER_PT, margin_pt: float = 2.0) -> float:
    """Figure fraction of the axes top so that a title + subtitle fits under the top edge."""
    return 1.0 - (header_pt + margin_pt) / (h_cm * CM * 72.0)


# ---------------------------------------------------------------------------
# Fig S1: Frequency vs Speed + Signed Ripple SD Heatmap
# ---------------------------------------------------------------------------
def make_fig_s1(R: dict[str, Any], show_stalled: bool = True,
                filename: str = "Fig_S1_R4R5_FreqVsSpeed.png") -> Path:
    """show_stalled=False leaves the Full-step stalled runs out of panel (a) (report version, 5 Dec 2026)."""
    h_cm = 8.8
    fig = new_fig(h_cm)
    top = top_of_axes(h_cm)
    bottom = 0.135
    ax1 = add_ax(fig, 0.083, bottom, 0.372, top - bottom)
    ax2 = add_ax(fig, 0.538, bottom, 0.362, top - bottom)

    cells = R["R4_R5"]["cells"]
    freqs = R["R4_R5"]["freqs_hz"]

    # --- Panel (a): signed RPM against STEP frequency (synced trials + open stalled markers)
    style_ax(ax1)
    for dm in range(1, 7):
        sub = [c for c in cells if c["drive_mode"] == dm]
        sub.sort(key=lambda c: c["freq_hz"])
        fx = np.array([c["freq_hz"] for c in sub], dtype=float)
        th = np.array([c["theory_rpm"] for c in sub], dtype=float)
        ym = np.array([c["sync_mean_rpm"] for c in sub], dtype=float)
        col = P_CAT[dm - 1]
        mkr = MODE_MARKERS[dm - 1]

        ax1.plot(fx, th, linestyle="--", color=col, linewidth=1.0, alpha=0.60, zorder=2)
        ax1.plot(
            fx, ym, linestyle="none", marker=mkr, color=col,
            markersize=4.5, markeredgewidth=0.0, zorder=4,
            label=MODE_SHORT[dm - 1],
        )

    # Full-step runs that stalled at 600 Hz: lab_style.m open markers
    if show_stalled:
        stall_cells = [c for c in cells if c["drive_mode"] == 1 and c["n_stall"] > 0]
        stall_fx = np.array([c["freq_hz"] for c in stall_cells], dtype=float)
        stall_y = np.array([c["stall_mean_rpm"] for c in stall_cells], dtype=float)
        ax1.plot(stall_fx, stall_y, linestyle=":", color=RED, linewidth=0.95, zorder=3)
        ax1.plot(
            stall_fx, stall_y, linestyle="none", marker="o",
            markersize=4.3, markerfacecolor="#ffffff", markeredgecolor=RED, markeredgewidth=1.2,
            zorder=5, label="Full, stalled runs",
        )

    ax1.set_xlim(120, 1680)
    ax1.set_ylim(-25, 515)
    ax1.set_yticks([0, 100, 200, 300, 400, 500])
    ax1.set_xticks(freqs)
    ax1.set_xticklabels([short_freq(f) for f in freqs])
    ax1.set_xlabel("STEP frequency (Hz)")
    ax1.set_ylabel("Signed speed (RPM)")
    panel_header(ax1, "(a) Speed against STEP frequency", "Mean of synchronised runs; dashed: theory")
    lg = ax1.legend(loc="upper left", ncol=1, title="Drive mode", alignment="left", handlelength=1.2)
    lg.get_title().set_color(INK2)
    lg.get_title().set_fontsize(FS_LEG)

    # --- Panel (b): signed speed ripple SD heatmap (6 modes x 8 freqs)
    rip_mat = np.zeros((6, len(freqs)), dtype=float)
    for dm in range(1, 7):
        for j, fq in enumerate(freqs):
            c = next(x for x in cells if x["drive_mode"] == dm and x["freq_hz"] == fq)
            rip_mat[dm - 1, j] = c["sync_ripple_sd_rpm"]

    cmap = LinearSegmentedColormap.from_list(
        "lab_warm", ["#f7f8fa", "#d9e6f6", "#fce2aa", "#ef9153", "#d8463e"]
    )
    im = ax2.imshow(rip_mat, aspect="auto", cmap=cmap, vmin=0.0, vmax=80.0, interpolation="nearest")

    ax2.set_xticks(np.arange(len(freqs)))
    ax2.set_xticklabels([short_freq(f) for f in freqs])
    ax2.set_yticks(np.arange(6))
    ax2.set_yticklabels(MODE_SHORT)
    ax2.set_xticks(np.arange(-0.5, len(freqs), 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, 6, 1), minor=True)
    ax2.grid(which="minor", color="#ffffff", linestyle="-", linewidth=1.2)
    ax2.grid(which="major", visible=False)
    ax2.tick_params(which="minor", bottom=False, left=False)
    ax2.tick_params(which="major", top=False, right=False, direction="out", colors=INK2,
                    length=3.0, width=0.6, labelsize=FS_TICK)
    for sp in ("top", "right", "left", "bottom"):
        ax2.spines[sp].set_visible(False)

    for i in range(6):
        for j in range(len(freqs)):
            val = rip_mat[i, j]
            txt_col = "#ffffff" if val >= 52.0 else INK
            ax2.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=FS_SMALL, color=txt_col)

    ax2.set_xlabel("STEP frequency (Hz)")
    panel_header(ax2, "(b) Speed ripple SD", "SD of the 1 kHz samples in each step")

    cax = fig.add_axes([0.913, bottom, 0.013, top - bottom])
    cb = fig.colorbar(im, cax=cax)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=FS_TICK, direction="out", length=2.5, width=0.6, colors=INK2, pad=2)
    cb.set_label("Ripple SD (RPM)", fontsize=FS_LABEL, color=INK2, labelpad=3)

    return save_exact(fig, filename)


# ---------------------------------------------------------------------------
# Fig S2: Six Drive Modes (Raw vs 10 Hz LPF) + Full 0-500 Hz FFT + Ripple Bar
# ---------------------------------------------------------------------------
def make_fig_s2(R: dict[str, Any]) -> Path:
    h_cm = 13.2
    fig = new_fig(h_cm)
    h_pt = h_cm * CM * 72.0
    top = top_of_axes(h_cm)
    # (a) on top, (b) and (c) below; heights in points
    bot_b = 30.0 / h_pt
    h_b = 112.0 / h_pt
    top_a_bottom = bot_b + h_b + (26.0 + 10.0 + HEADER_PT) / h_pt
    ax_top = add_ax(fig, 0.083, top_a_bottom, 0.902, top - top_a_bottom)
    ax_fft = add_ax(fig, 0.083, bot_b, 0.420, h_b)
    ax_bar = add_ax(fig, 0.600, bot_b, 0.385, h_b)

    d = load_raw("R3_allmodes_T1")
    t = d["time_s"]
    rpm_s = d["rpm_signed"]
    rpm_lpf = d["rpm_signed_lpf"]
    rpm_th = d["rpm_theory"]

    # --- Panel (a): Lab 2.1 F18 pattern — thin grey raw under the blue LPF and the dashed theory
    style_ax(ax_top)
    ax_top.plot(t, rpm_s, color=MUTED, linewidth=0.65, alpha=0.65, label="Raw (1 kHz)", zorder=2)
    ax_top.plot(t, rpm_lpf, color=BLUE, linewidth=1.5, label="10 Hz LPF", zorder=3)
    ax_top.plot(t, rpm_th, color=INK, linestyle=(0, (4, 2)), linewidth=1.0, label="Theory", zorder=4)

    # mode name above each 4 s block, just clear of the raw trace
    mode_centers = [3.5, 9.5, 15.5, 21.5, 27.5, 33.5]
    for xc, lbl in zip(mode_centers, MODE_SHORT):
        win = (t > xc - 1.5) & (t < xc + 1.5)
        y_top = float(np.max(rpm_s[win]))
        ax_top.text(xc, y_top + 6.0, lbl, ha="center", va="bottom", fontsize=FS_NOTE, color=INK)

    # the two short transients discussed in the text
    for t0, t1, lbl in [(1.5, 2.5, "Start-up peak"), (7.0, 8.0, "Enable (EN = 0) snap")]:
        win = (t > t0) & (t < t1)
        k = int(np.argmax(np.where(win, rpm_s, -np.inf)))
        note(ax_top, t[k] + 0.35, rpm_s[k], lbl, ha="left", va="center")

    ax_top.set_xlim(0.5, 37.5)
    ax_top.set_ylim(-22, 272)
    ax_top.set_xlabel("Time (s)")
    ax_top.set_ylabel("Signed speed (RPM)")
    panel_header(ax_top, "(a) Six drive modes at 400 Hz", "Trial 1; each mode runs 4 s, then 2 s with the driver off (EN = 1)")
    ax_top.legend(loc="upper right", ncol=3, bbox_to_anchor=(1.0, 1.02))

    # --- Panel (b): 0-500 Hz FFT of Full step at 400 Hz (trial 1)
    style_ax(ax_fft)
    msk = (np.round(d["step_id"]) == 1) & (d["is_steady"] > 0.5)
    sig_r = rpm_s[msk]
    sig_l = rpm_lpf[msk]
    n = len(sig_r)
    fv = np.fft.rfftfreq(n, d=0.001)
    p_raw = np.abs(np.fft.rfft(sig_r - np.mean(sig_r))) / n
    p_lpf = np.abs(np.fft.rfft(sig_l - np.mean(sig_l))) / n
    p_raw[1:-1] *= 2.0
    p_lpf[1:-1] *= 2.0

    ax_fft.plot(fv, p_raw, color=ORANGE, linewidth=1.0, label="Raw", zorder=3)
    ax_fft.plot(fv, p_lpf, color=BLUE, linewidth=1.4, label="10 Hz LPF", zorder=4)

    ft1 = R["R3"]["fft_full_400hz"]["trial1"]
    f400, a400 = ft1["Peak_fstep_Hz"], ft1["Peak_fstep_Amp_RPM"]
    f100, a100 = ft1["Peak_fstep_div4_Hz"], ft1["Peak_fstep_div4_Amp_RPM"]
    f85, a85 = ft1["Peak_Torsional_Hz"], ft1["Peak_Torsional_Amp_RPM"]

    # Lab 2.1 F16 convention: a marker above each named line, explained in the legend
    off = 1.2
    ax_fft.plot([f400], [a400 + off], linestyle="none", marker="v", ms=5.5, mfc=INK, mec=INK,
                zorder=6, label=r"$f_{\mathrm{step}}$ = 400 Hz")
    ax_fft.plot([f100], [a100 + off], linestyle="none", marker="v", ms=5.5, mfc="#ffffff", mec=INK,
                mew=0.9, zorder=6, label=r"$f_{\mathrm{step}}/4$ = 100 Hz")
    ax_fft.plot([f85], [a85 + off], linestyle="none", marker="^", ms=5.5, mfc=MUTED, mec="none",
                zorder=6, label=f"Torsional mode, {f85:.0f} Hz")

    ax_fft.set_xlim(0, 500)
    ax_fft.set_ylim(0, 25.0)
    ax_fft.set_xticks([0, 100, 200, 300, 400, 500])
    ax_fft.set_xlabel("Frequency (Hz)")
    ax_fft.set_ylabel("Amplitude (RPM)")
    panel_header(ax_fft, "(b) Spectrum, Full step at 400 Hz", "Steady part of trial 1, mean removed")
    ax_fft.legend(loc="upper left", bbox_to_anchor=(0.06, 1.0), ncol=1)

    # --- Panel (c): raw vs LPF ripple SD across all 6 modes (n = 5)
    style_ax(ax_bar, grid_axis="y")
    modes_r3 = R["R3"]["modes"]
    x = np.arange(6)
    w = 0.36
    raw_sd = [m["signed_raw_ripple_sd_rpm"] for m in modes_r3]
    lpf_sd = [m["signed_lpf_ripple_sd_rpm"] for m in modes_r3]
    reds = [m["ripple_reduction_pct"] for m in modes_r3]

    ax_bar.bar(x - w / 2, raw_sd, width=w, color=ORANGE, edgecolor="none", label="Raw", zorder=3)
    ax_bar.bar(x + w / 2, lpf_sd, width=w, color=BLUE, edgecolor="none", label="10 Hz LPF", zorder=3)

    for xi, rs, red in zip(x, raw_sd, reds):
        note(ax_bar, xi, rs + 0.5, f"−{red:.1f}%", ha="center", va="bottom", fontsize=FS_SMALL)

    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(MODE_SHORT)
    ax_bar.set_xlim(-0.55, 5.55)
    ax_bar.set_ylim(0, 20.0)
    ax_bar.set_xlabel("Drive mode")
    ax_bar.set_ylabel("Speed ripple SD (RPM)")
    panel_header(ax_bar, "(c) Ripple SD by drive mode", "Steady state, mean of 5 trials")
    ax_bar.legend(loc="upper right", bbox_to_anchor=(1.0, 1.02))

    return save_exact(fig, "Fig_S2_R3_Modes_RawVsLPF_FFT.png")


# ---------------------------------------------------------------------------
# Fig S3: Pull-In Comparison (Full vs Half, Signed % of Theory + Trial Limits)
# ---------------------------------------------------------------------------
def make_fig_s3(R: dict[str, Any]) -> Path:
    h_cm = 8.4
    fig = new_fig(h_cm)
    top = top_of_axes(h_cm)
    bottom = 0.135
    ax1 = add_ax(fig, 0.083, bottom, 0.505, top - bottom)
    ax2 = add_ax(fig, 0.700, bottom, 0.285, top - bottom)

    bm_full = R["R6"]["by_mode"]["Full"]
    bm_half = R["R6"]["by_mode"]["Half"]

    # --- Panel (a): signed % of theoretical speed against step frequency
    style_ax(ax1)
    ax1.axhline(100.0, color=INK, linestyle=(0, (4, 2)), linewidth=0.95, alpha=0.70, zorder=1)
    ax1.axhline(85.0, color=INK2, linestyle=":", linewidth=1.0, zorder=1)
    ax1.axhline(0.0, color=INK2, linestyle="-", linewidth=0.6, alpha=0.55, zorder=1)
    note(ax1, 2470, 87.5, "85 % stall threshold", ha="right", va="bottom", fontsize=FS_SMALL)

    for bm, col, mkr, dx, lbl in [
        (bm_full, BLUE, "o", -18, "Full step"),
        (bm_half, ORANGE, "s", +18, "Half step"),
    ]:
        steps = bm["per_freq_step_summary"]
        fx = np.array([s["freq_hz"] for s in steps], dtype=float)
        ym = np.array([s["signed_pct_mean"] for s in steps], dtype=float)
        for s in steps:
            ax1.scatter(
                np.full(len(s["signed_pct_trials"]), s["freq_hz"] + dx),
                s["signed_pct_trials"],
                s=14, color=col, marker=mkr, alpha=0.38, edgecolors="none", zorder=3,
            )
        ax1.plot(
            fx, ym, linestyle="-", marker=mkr, color=col,
            linewidth=1.4, markersize=4.5, markeredgewidth=0.0, zorder=4, label=lbl,
        )

    ax1.annotate(
        "Backward creep", xy=(800, -15.5), xytext=(1130, -19),
        fontsize=FS_NOTE, color=BLUE, ha="left", va="center",
        arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.75, shrinkA=1, shrinkB=4),
    )

    ax1.set_xlim(100, 2500)
    ax1.set_ylim(-32, 125)
    ax1.set_xticks([400, 800, 1200, 1600, 2000, 2400])
    ax1.set_xlabel("Step frequency commanded from rest (Hz)")
    ax1.set_ylabel("Signed speed (% of theory)")
    panel_header(ax1, "(a) Speed after a step from rest", "Faint points: 5 trials; line: mean")
    ax1.legend(loc="center right", bbox_to_anchor=(1.0, 0.56))

    # --- Panel (b): individual trial pull-in limits + mean +/- SD
    style_ax(ax2, grid_axis="y")
    rng_offsets = np.array([-0.20, -0.10, 0.0, 0.10, 0.20])
    for xpos, bm, col, mkr in [
        (0.0, bm_full, BLUE, "o"),
        (1.05, bm_half, ORANGE, "s"),
    ]:
        vals = np.array(bm["pullin_trials_hz"], dtype=float)
        mu = bm["pullin_mean_hz"]
        sd = bm["pullin_sd_hz"]

        ax2.scatter(
            xpos + rng_offsets, vals, s=26, color=col, marker=mkr,
            alpha=0.90, edgecolors="none", zorder=4,
        )
        ax2.errorbar(
            xpos + 0.33, mu, yerr=sd, fmt=mkr, color=INK, mfc=col, mec="none",
            markersize=5.6, elinewidth=0.9, capsize=3.0, zorder=5,
        )

    ax2.set_xlim(-0.42, 1.62)
    ax2.set_ylim(0, 1400)
    ax2.set_yticks([0, 400, 800, 1200])
    ax2.set_xticks([0.06, 1.11])
    ax2.set_xticklabels(["Full step\n(1.8°)", "Half step\n(0.9°)"])
    ax2.set_ylabel("Pull-in frequency (Hz)")
    panel_header(ax2, "(b) Pull-in frequency", "Points: 5 trials; bar: mean ± SD")

    return save_exact(fig, "Fig_S3_R6_PullIn_FullVsHalf.png")


# ---------------------------------------------------------------------------
# Fig S4: Representative Loss-Step Ramp Time Series (3 Regimes at 2000 Hz/s)
# ---------------------------------------------------------------------------
def make_fig_s4(R: dict[str, Any]) -> Path:
    h_cm = 11.6
    fig = new_fig(h_cm)
    h_pt = h_cm * CM * 72.0
    top = top_of_axes(h_cm)
    leg_pt = 34.0           # two legend rows under the panels
    xlab_pt = 27.0          # tick labels + "Time (s)"
    gap_pt = 9.0
    bot_b = (leg_pt + xlab_pt) / h_pt
    h_total = top - bot_b - gap_pt / h_pt
    h_b = h_total * 0.42
    h_t = h_total - h_b
    bot_t = bot_b + h_b + gap_pt / h_pt
    lefts = [0.085, 0.085 + 0.2517 + 0.060, 0.085 + 2 * 0.2517 + 0.060 + 0.085]
    w = 0.2517

    specs = [
        {"stem": "R8_accel2000_M1_Full_T3", "title": "(a) Full step", "sub": "Stalls at the TIM20 PSC change",
         "t_stall": 3.205, "col_main": BLUE, "ls_scale": 1000.0},
        {"stem": "R8_accel2000_M1_Full_T5", "title": "(b) Full step", "sub": "Physical pull-out",
         "t_stall": 3.976, "col_main": BLUE, "ls_scale": 1000.0},
        {"stem": "R8_accel2000_M2_Half_T1", "title": "(c) Half step", "sub": "Reaches 8000 Hz without a stall",
         "t_stall": None, "col_main": ORANGE, "ls_scale": 1.0},
    ]

    t_psc = 3.197
    for col_i, sp in enumerate(specs):
        d = load_raw(sp["stem"])
        t = d["time_s"]
        rpm_s = d["rpm_signed"]
        rpm_l = d["rpm_signed_lpf"]
        rpm_th = d["rpm_theory"]
        ls = d["lost_steps_full"] / sp["ls_scale"]

        ax_t = add_ax(fig, lefts[col_i], bot_t, w, h_t)
        ax_b = add_ax(fig, lefts[col_i], bot_b, w, h_b)
        ax_b.sharex(ax_t)

        style_ax(ax_t)
        style_ax(ax_b)

        # Lab 2.1 F18 pattern: thin grey raw under the 10 Hz LPF + dashed theory
        ax_t.plot(t, rpm_s, color=MUTED, linewidth=0.55, alpha=0.52, zorder=2)
        ax_t.plot(t, rpm_l, color=sp["col_main"], linewidth=1.45, zorder=3)
        ax_t.plot(t, rpm_th, color=INK, linestyle=(0, (4, 2)), linewidth=0.95, zorder=4)

        ax_t.axvline(t_psc, color=VIOLET, linestyle=":", linewidth=1.0, zorder=2)
        ax_b.axvline(t_psc, color=VIOLET, linestyle=":", linewidth=1.0, zorder=2)

        if sp["t_stall"] is not None:
            ax_t.axvline(sp["t_stall"], color=RED, linestyle="--", linewidth=1.0, zorder=4)
            ax_b.axvline(sp["t_stall"], color=RED, linestyle="--", linewidth=1.0, zorder=4)

        ax_t.set_xlim(1.3, 7.2)
        ax_t.set_ylim(-80, 1650)
        ax_t.set_yticks([0, 400, 800, 1200, 1600])
        plt.setp(ax_t.get_xticklabels(), visible=False)
        panel_header(ax_t, sp["title"], sp["sub"])

        ax_b.plot(t, ls, color=sp["col_main"], linewidth=1.1, zorder=3)
        ax_b.set_xlabel("Time (s)")
        ax_b.set_xticks([2, 3, 4, 5, 6, 7])
        if col_i == 0:
            ax_t.set_ylabel("Signed speed (RPM)")
            ax_b.set_ylim(-1.2, 23.5)
            ax_b.set_yticks([0, 10, 20])
            ax_b.set_ylabel("Lost steps (×10³)")
        elif col_i == 1:
            ax_b.set_ylim(-1.2, 23.5)
            ax_b.set_yticks([0, 10, 20])
        else:
            ax_b.set_ylim(-1.0, 14.2)
            ax_b.set_yticks([0, 5, 10])
            ax_b.set_ylabel("Lost steps")

    handles = [
        Line2D([0], [0], color=MUTED, lw=1.2, alpha=0.8, label="Raw (1 kHz)"),
        Line2D([0], [0], color=BLUE, lw=1.5, label="Full, 10 Hz LPF"),
        Line2D([0], [0], color=ORANGE, lw=1.5, label="Half, 10 Hz LPF"),
        Line2D([0], [0], color=INK, lw=1.0, ls=(0, (4, 2)), label="Theory"),
        Line2D([0], [0], color=VIOLET, lw=1.0, ls=":", label="TIM20 PSC 1→0 (2594 Hz)"),
        Line2D([0], [0], color=RED, lw=1.0, ls="--", label="Pull-out onset"),
    ]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.53, 0.004), ncol=3)

    return save_exact(fig, "Fig_S4_R8_LossStep_TimeSeries.png")


# ---------------------------------------------------------------------------
# Fig S5: Pull-Out Frequency & Shaft Speed vs Acceleration (All 40 + 10 Trials)
# ---------------------------------------------------------------------------
def make_fig_s5(R: dict[str, Any]) -> Path:
    h_cm = 10.0
    fig = new_fig(h_cm)
    h_pt = h_cm * CM * 72.0
    top = top_of_axes(h_cm)
    bottom = 66.0 / h_pt            # three lines of tick text + two legend rows
    ax_f = add_ax(fig, 0.088, bottom, 0.400, top - bottom)
    ax_r = add_ax(fig, 0.585, bottom, 0.400, top - bottom)

    style_ax(ax_f, grid_axis="y")
    style_ax(ax_r, grid_axis="y")

    cats = [500, 1000, 2000, 4000, "R6"]
    cat_labels = ["500\nHz/s", "1000\nHz/s", "2000\nHz/s", "4000\nHz/s", "Step\n(pull-in)"]
    x_base = np.arange(len(cats), dtype=float)

    ax_f.axhspan(560, 660, color=RED, alpha=0.08, zorder=0)
    ax_f.axhline(2594.0, color=VIOLET, linestyle=":", linewidth=1.0, zorder=1)
    ax_f.axhline(8000.0, color=INK2, linestyle="--", linewidth=1.0, zorder=1)

    ax_r.axhline(1200.0, color=INK2, linestyle="--", linewidth=1.0, zorder=1)
    ax_r.axhline(778.2, color=VIOLET, linestyle=":", linewidth=0.95, zorder=1)

    # lab_style.m markers: filled (edge none) for observed stalls; open white for right-censored >= 8000 Hz
    reg_style = {
        "resonance_600":   dict(facecolor=RED,    edgecolor="none", marker="^", s=30, linewidths=0.0),
        "psc_glitch_2594": dict(facecolor=VIOLET, edgecolor="none", marker="D", s=24, linewidths=0.0),
        "physical_full":   dict(facecolor=BLUE,   edgecolor="none", marker="o", s=28, linewidths=0.0),
        "physical_half":   dict(facecolor=ORANGE, edgecolor="none", marker="s", s=26, linewidths=0.0),
        "censored_8000":   dict(facecolor="#ffffff", edgecolor=GREEN, marker="^", s=30, linewidths=1.15),
    }

    cond_map = {(c["short"], c["accel_hz_s"]): c for c in R["R8"]["conditions"]}
    jit = np.array([-0.10, -0.05, 0.0, 0.05, 0.10])

    for ix, cat in enumerate(cats):
        for mode_short, dx_mode in [("Full", -0.19), ("Half", +0.19)]:
            xc = ix + dx_mode
            if cat == "R6":
                bm = R["R6"]["by_mode"][mode_short]
                f_vals = np.array(bm["pullin_trials_hz"], dtype=float)
                r_vals = np.array(bm["pullin_trials_rpm"], dtype=float)
                regs = ["physical_full" if mode_short == "Full" else "physical_half"] * 5
                n_cen = 0
            else:
                c = cond_map[(mode_short, cat)]
                f_vals = np.array(c["trial_freqs_hz"], dtype=float)
                r_vals = np.array(c["trial_rpms"], dtype=float)
                regs = [
                    ("physical_full" if mode_short == "Full" else "physical_half")
                    if rg == "physical_ceiling" else rg
                    for rg in c["trial_regimes"]
                ]
                n_cen = c["n_censored_8000"]

            q1_f, med_f, q3_f = np.percentile(f_vals, [25, 50, 75])
            q1_r, med_r, q3_r = np.percentile(r_vals, [25, 50, 75])

            bar_col = BLUE if mode_short == "Full" else ORANGE
            ax_f.plot([xc, xc], [q1_f, q3_f], color=bar_col, lw=2.2, alpha=0.40, solid_capstyle="round", zorder=2)
            ax_f.plot([xc - 0.11, xc + 0.11], [med_f, med_f], color=INK, lw=1.6, zorder=5)

            ax_r.plot([xc, xc], [q1_r, q3_r], color=bar_col, lw=2.2, alpha=0.40, solid_capstyle="round", zorder=2)
            ax_r.plot([xc - 0.11, xc + 0.11], [med_r, med_r], color=INK, lw=1.6, zorder=5)

            for k in range(5):
                st = reg_style[regs[k]]
                ax_f.scatter(xc + jit[k], f_vals[k], zorder=4, **st)
                ax_r.scatter(xc + jit[k], r_vals[k], zorder=4, **st)

            if n_cen > 0:
                note(ax_f, xc, 8330, f"{n_cen}/5", ha="center", va="bottom", color=GREEN)
                note(ax_r, xc, 1248, f"{n_cen}/5", ha="center", va="bottom", color=GREEN)

    for ax in (ax_f, ax_r):
        ax.set_xlim(-0.55, 4.55)
        # group names under F / H tick labels (Full left, Half right in every group)
        ax.set_xticks(x_base)
        ax.set_xticklabels(cat_labels)
        ax.tick_params(axis="x", which="major", length=0, pad=14)
        ax.set_xticks(np.ravel([[ix - 0.19, ix + 0.19] for ix in x_base]), minor=True)
        ax.set_xticklabels(["F", "H"] * len(cats), minor=True)
        ax.tick_params(axis="x", which="minor", length=2.5, width=0.6, colors=INK2, pad=2,
                       labelsize=FS_TICK)
        for k, tl in enumerate(ax.get_xticklabels(minor=True)):
            tl.set_color(BLUE if k % 2 == 0 else ORANGE)

    ax_f.set_ylim(-250, 9150)
    ax_f.set_yticks([0, 2000, 4000, 6000, 8000])
    ax_f.set_ylabel("Pull-out / pull-in frequency (Hz)")
    panel_header(ax_f, "(a) Frequency at loss of step", "F: Full step, H: Half step; 5 trials each")

    ax_r.set_ylim(-35, 1375)
    ax_r.set_yticks([0, 300, 600, 900, 1200])
    ax_r.set_ylabel("Shaft speed (RPM)")
    panel_header(ax_r, "(b) Shaft speed at loss of step", "Same 50 trials as (a)")

    def mk(marker, face, edge="none", ms=5.5, mew=0.0):
        return Line2D([0], [0], marker=marker, color="none", mfc=face, mec=edge, ms=ms, mew=mew)

    handles = [
        (Patch(facecolor=RED, alpha=0.08, edgecolor="none"), mk("^", RED, ms=5.8)),
        (Line2D([0], [0], color=VIOLET, lw=1.0, ls=":"), mk("D", VIOLET, ms=5.0)),
        mk("o", BLUE),
        mk("s", ORANGE, ms=5.2),
        (Line2D([0], [0], color=INK2, lw=1.0, ls="--"), mk("^", "#ffffff", GREEN, ms=5.6, mew=1.15)),
        Line2D([0], [0], color=INK, lw=1.6),
    ]
    labels = [
        "Resonance stall (~600 Hz)",
        "TIM20 PSC glitch (2594 Hz)",
        "Full, physical limit",
        "Half, physical limit",
        "Reached 8000 Hz, end of ramp",
        "Median; bar: IQR",
    ]
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.53, 0.004), ncol=3,
               handler_map={tuple: HandlerTuple(ndivide=None, pad=0.0)})

    return save_exact(fig, "Fig_S5_R8_PullOut_vs_Accel.png")


# ---------------------------------------------------------------------------
# Fig S6: Appendix B Diagnostics (Abs vs Signed + TIM20 2594 Hz + PA1 Drift)
# ---------------------------------------------------------------------------
def make_fig_s6(R: dict[str, Any]) -> Path:
    h_cm = 13.2
    fig = new_fig(h_cm)
    h_pt = h_cm * CM * 72.0
    top = top_of_axes(h_cm)
    bot_c = 28.0 / h_pt
    h_c = 112.0 / h_pt
    bot_ab = bot_c + h_c + (28.0 + 14.0 + HEADER_PT) / h_pt
    ax_a = add_ax(fig, 0.135, bot_ab, 0.320, top - bot_ab)
    ax_b = add_ax(fig, 0.560, bot_ab, 0.425, top - bot_ab)
    ax_c = add_ax(fig, 0.088, bot_c, 0.897, h_c)

    # --- Panel (a): |omega| rectification bias against signed omega
    style_ax(ax_a, grid_axis="x")
    sanity = R["appendix_b_abs_vs_signed_sanity"]
    pick_keys = [
        ("R4_R5", "Half (1/2)", 200, "Half, 200 Hz"),
        ("R4_R5", "1/4",        600, "1/4, 600 Hz"),
        ("R4_R5", "1/16",       200, "1/16, 200 Hz"),
        ("R3 (400 Hz)", "1/32", 400, "1/32, 400 Hz"),
        ("R4_R5", "Full (1)",   200, "Full, 200 Hz"),
        ("R3 (400 Hz)", "1/16", 400, "1/16, 400 Hz"),
        ("R4_R5", "Half (1/2)", 600, "Half, 600 Hz"),
    ]
    labels_a, abs_errs, sgn_errs = [], [], []
    for exp_k, mode_k, fq_k, lbl in pick_keys:
        row = next(r for r in sanity if r["Experiment"] == exp_k and r["Mode"] == mode_k and r["Freq_Hz"] == fq_k)
        labels_a.append(lbl)
        abs_errs.append(abs(row["Old_Abs_Error_Pct"]))
        sgn_errs.append(abs(row["Signed_Error_Pct"]))

    y_pos = np.arange(len(labels_a))
    h_bar = 0.36
    ax_a.barh(y_pos - h_bar / 2, abs_errs, height=h_bar, color=ORANGE, edgecolor="none", label="Abs(ω) (legacy)", zorder=3)
    ax_a.barh(y_pos + h_bar / 2, sgn_errs, height=h_bar, color=BLUE, edgecolor="none", label="Signed ω", zorder=3)

    # one value line per row: |omega| error (orange) then signed error (blue)
    for yi, ae, se in zip(y_pos, abs_errs, sgn_errs):
        s_abs = f"+{ae:.1f}%"
        ax_a.annotate(s_abs, xy=(ae, yi), xytext=(3, 0), textcoords="offset points",
                      va="center", ha="left", fontsize=FS_SMALL, color=ORANGE)
        dx = 3 + text_width_pt(s_abs, FS_SMALL) + 4
        ax_a.annotate(f"{se:.2f}%", xy=(ae, yi), xytext=(dx, 0), textcoords="offset points",
                      va="center", ha="left", fontsize=FS_SMALL, color=BLUE)

    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(labels_a)
    ax_a.invert_yaxis()
    ax_a.set_xlim(0, 60)
    ax_a.set_xticks([0, 20, 40, 60])
    ax_a.set_xlabel("Speed error against theory (%)")
    panel_header(ax_a, "(a) Abs(ω) against signed ω", "Size of the error of the mean speed")
    ax_a.legend(loc="lower right")

    # --- Panel (b): Half-step speed error through the STM32 TIM20 2594 Hz prescaler change
    style_ax(ax_b)
    dh = load_raw("R8_accel1000_M2_Half_T2")
    mr = (np.round(dh["step_id"]) == 1) & (dh["is_steady"] > 0.5) & (dh["f_echo_hz"] >= 400.0) & (dh["f_echo_hz"] <= 6200.0)
    fe = dh["f_echo_hz"][mr]
    err = dh["rpm_signed"][mr] - dh["rpm_theory"][mr]

    ax_b.plot(fe, err, color=BLUE, linewidth=0.65, alpha=0.88, zorder=3)
    ax_b.axhline(0.0, color=INK2, lw=0.6, alpha=0.55, zorder=1)

    # lab_style.m st.vline: dotted line with a short horizontal label at the top
    for f_psc, col_p, lbl in [(1297.0, AMBER, "PSC 2→1"), (2594.0, VIOLET, "PSC 1→0")]:
        ax_b.axvline(f_psc, color=col_p, linestyle=":", linewidth=1.0, zorder=2)
        note(ax_b, f_psc + 70, 121, lbl, ha="left", va="top", color=col_p, fontsize=FS_SMALL)
    ax_b.annotate(
        "780 RPM", xy=(5200, 32), xytext=(5200, 121),
        fontsize=FS_SMALL, color=INK2, ha="center", va="top",
        arrowprops=dict(arrowstyle="->", color=INK2, lw=0.7, shrinkA=1, shrinkB=1),
    )

    ax_b.set_xlim(400, 6350)
    ax_b.set_ylim(-124, 126)
    ax_b.set_xticks([1000, 2000, 3000, 4000, 5000, 6000])
    ax_b.set_xlabel("Echo STEP frequency (Hz)")
    ax_b.set_ylabel("Speed error (RPM)")
    panel_header(ax_b, "(b) Half step through 2594 Hz", "1000 Hz/s ramp; signed speed minus theory")

    # --- Panel (c): PA1 baseline across all 86 runs, EN = 0 against EN = 1
    style_ax(ax_c)
    with (TBL_DIR / "PA1_session_drift_b08.csv").open("r", newline="") as fh:
        drift_rows = list(csv.DictReader(fh))
    idx_x = np.array([int(r["Run_Index"]) for r in drift_rows], dtype=float)
    pa1_idle = np.array([float(r["PA1_Idle_EN1_Clean_Counts"]) for r in drift_rows], dtype=float)
    pa1_act = np.array([
        float(r["PA1_Active_EN0_Clean_Counts"]) if r["PA1_Active_EN0_Clean_Counts"] else np.nan
        for r in drift_rows
    ], dtype=float)

    ax_c.plot(idx_x, pa1_idle, color=BLUE, linewidth=1.4, marker="o", markersize=2.8,
              mew=0, label="Idle (EN = 1, driver off)", zorder=3)
    ax_c.plot(idx_x, pa1_act, color=ORANGE, linewidth=0.0, marker="s", markersize=2.6,
              mew=0, alpha=0.88, label="Running (EN = 0)", zorder=4)
    ax_c.axhline(R["R0"]["pa1_zero_counts"], color=INK, linestyle=(0, (4, 2)), linewidth=0.9, alpha=0.70,
                 label="Zero reference", zorder=2)

    for px in (6.5, 36.5, 46.5):
        ax_c.axvline(px, ymin=0.21, color=GRID, linestyle="--", linewidth=0.85, zorder=1)
    for xmid, plbl in [(3.5, "Modes"), (21.5, "Frequency sweep"), (41.5, "Pull-in"), (66.5, "Acceleration ramp")]:
        note(ax_c, xmid, 2144.6, plbl, ha="center", va="bottom")

    ax_c.set_xlim(0, 87)
    ax_c.set_ylim(2095.0, 2151.0)
    ax_c.set_yticks([2100, 2110, 2120, 2130, 2140])
    ax_c.set_xlabel("Run number (recording order)")
    ax_c.set_ylabel("PA1 ADC (counts)")
    panel_header(ax_c, "(c) PA1 current-sensor reading, all 86 runs", "Mean ADC count of each run")
    ax_c.legend(loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01))

    return save_exact(fig, "Fig_S6_AppB_Diagnostics.png")


def main() -> None:
    configure_rc()
    R = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    makers = [
        ("Fig_S1", make_fig_s1),
        ("Fig_S2", make_fig_s2),
        ("Fig_S3", make_fig_s3),
        ("Fig_S4", make_fig_s4),
        ("Fig_S5", make_fig_s5),
        ("Fig_S6", make_fig_s6),
    ]
    from PIL import Image
    print("=== Generating 6 Lab 2.2 B08 figures (17.0 cm @ 300 dpi = 2008 px, lab_style.m look) ===")
    for tag, fn in makers:
        out = fn(R)
        with Image.open(out) as im:
            w, h = im.size
        print(f"  {tag}: {out.name:36s} -> {w} x {h} px ({out.stat().st_size/1024:.1f} KB)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Lab 2.2, Experiment 1 figures split for the trial that moves Speed Ripple to the appendix.

Body figures keep only the speed panels; the ripple heat map becomes its own appendix figure.
The drawings are the ones of plot_stepper_b08_figures.py (same sizes in points), only the other
panels are taken out and the "(a)" / "(b)" prefixes dropped. Unit written "rpm" as in the report.

Writes into stepper_data/report_b08/figures/:
  Fig_S2_body_ModesAt400Hz.png     รูปที่ 19 (body): six modes at 400 Hz, raw / LPF / theory
  Fig_S1_body_FreqVsSpeed.png      รูปที่ 20 (body): speed against STEP frequency
  Fig_S1_app_RippleHeatmap.png     appendix: ripple SD heat map (was panel (b) of รูปที่ 20)
Made 5 Dec 2026.
"""
import json
from PIL import Image
import plot_stepper_b08_figures as P

P.configure_rc()
R = json.loads(P.JSON_PATH.read_text(encoding="utf-8"))
_save = P.save_exact
PT_PER_CM = 72.0 / 2.54


def _lower_units(fig):
    for ax in fig.axes:
        ax.set_ylabel(ax.get_ylabel().replace("(RPM)", "(rpm)"))


def _strip_prefix(ax):
    for t in ax.texts:
        s = t.get_text()
        if len(s) > 4 and s[0] == "(" and s[2] == ")" and s[3] == " ":
            t.set_text(s[4:])


def _resize_single(fig, ax, new_h_pt, left=0.083, width=0.902, bottom_pt=30.0, ax_h_pt=None):
    """Make the figure new_h_pt tall with ax as its only axes, sizes kept in points."""
    w_in = fig.get_size_inches()[0]
    fig.set_size_inches(w_in, new_h_pt / 72.0)
    if ax_h_pt is None:
        ax_h_pt = new_h_pt - bottom_pt - (P.HEADER_PT + 2.0)
    ax.set_position([left, bottom_pt / new_h_pt, width, ax_h_pt / new_h_pt])


# ---- รูปที่ 19 (body): panel (a) of Fig S2 alone, same axes height as in the three-panel figure
def _save_s2_body(fig, filename):
    ax_top, ax_fft, ax_bar = fig.axes[:3]
    h_pt_old = fig.get_size_inches()[1] * 72.0
    ax_h_pt = ax_top.get_position().height * h_pt_old
    ax_fft.remove()
    ax_bar.remove()
    _strip_prefix(ax_top)
    _lower_units(fig)
    _resize_single(fig, ax_top, 30.0 + ax_h_pt + P.HEADER_PT + 2.0, ax_h_pt=ax_h_pt)
    return _save(fig, "Fig_S2_body_ModesAt400Hz.png")


P.save_exact = _save_s2_body
print(P.make_fig_s2(R))


# ---- รูปที่ 20 (body): panel (a) of Fig S1 across the full width
def _save_s1_body(fig, filename):
    ax1, ax2, cax = fig.axes[:3]
    ax2.remove()
    cax.remove()
    _strip_prefix(ax1)
    _lower_units(fig)
    lg = ax1.get_legend()
    handles, labels = ax1.get_legend_handles_labels()
    lg.remove()
    lg = ax1.legend(handles, labels, loc="upper left", ncol=2, title="Drive mode", alignment="left",
                    handlelength=1.2, columnspacing=1.2)
    lg.get_title().set_color(P.INK2)
    lg.get_title().set_fontsize(P.FS_LEG)
    _resize_single(fig, ax1, 6.6 * PT_PER_CM)
    return _save(fig, "Fig_S1_body_FreqVsSpeed.png")


P.save_exact = _save_s1_body
print(P.make_fig_s1(R, show_stalled=False))


# ---- appendix: the ripple SD heat map of Fig S1 alone (right part of the figure, same size)
def _save_s1_heatmap(fig, filename):
    ax1, ax2, cax = fig.axes[:3]
    ax1.remove()
    _strip_prefix(ax2)
    _lower_units(fig)
    out = _save(fig, "Fig_S1_app_RippleHeatmap.png")
    with Image.open(out) as im:
        w, h = im.size
        im.crop((int(round(0.468 * w)), 0, w, h)).save(out)
    return out


P.save_exact = _save_s1_heatmap
print(P.make_fig_s1(R, show_stalled=False))

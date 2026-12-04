#!/usr/bin/env python3
"""Numbers of the Lab 2.3 (BLDC motor) report.

    python3 Scripts/lab23_bldc_scope.py        # screenshots -> Figures/lab23_report/lab23_scope.json
    python3 Scripts/lab23_report_data.py       # -> Figures/lab23_report/lab23_results.json

Reads lab23_scope.json (one record per screenshot) and groups the screenshots into captures:
the three screenshots <speed>_12, _13, _23 with the same repeat number show the same stopped
capture with the two cursors on a different pair of phases, so a set speed has 3 captures and
9 cursor readings. Every number in the report text comes from lab23_results.json.

The report shows the oscilloscope screenshots themselves wherever one screenshot can show the point
(Bocchi/*.png). This script draws only F01, the trends across set speeds that no single screenshot
shows (frequency, duty cycle and phase shift against speed), in the look of Scripts/lab_style.m.
"""
import json
import math
import os
import sys
from collections import OrderedDict

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG_DIR = os.path.join(ROOT, "Figures", "lab23_report")
SCOPE_JSON = os.path.join(FIG_DIR, "lab23_scope.json")

POLE_PAIRS = 7
F_PWM = 70000.0
PWM_PERIOD_US = 1e6 / F_PWM
SET_SPEEDS = [1800, 3600, 5400, 7200, 9000, -3600]
FORWARD_LAGS = ["12", "23", "31"]
REVERSE_LAGS = ["13", "32", "21"]

# ----------------------------------------------------------------------------- grouping and statistics

CHECKED_JSON = os.path.join(FIG_DIR, "lab23_readouts_checked.json")


def _us(s):
    import re
    m = re.match(r"(-?[\d.]+)\s*(ms|µs|us)", (s or "").replace(" ", ""))
    return float(m.group(1)) * (1000 if m.group(2) == "ms" else 1) if m else None


def load():
    """Screenshot records; the scope's +Duty, Period and ΔX readouts are taken from the checked
    transcription (two readers per image) where it exists, since OCR misread a few of them."""
    with open(SCOPE_JSON) as fh:
        recs = json.load(fh)["records"]
    if os.path.isfile(CHECKED_JSON):
        with open(CHECKED_JSON) as fh:
            chk = json.load(fh)["readouts"]
        for r in recs:
            c = chk.get(r["file"])
            if not c:
                continue
            ro = r["readouts"]
            ro["ocr_duty_pct"], ro["ocr_period_us"], ro["ocr_dx_us"] = ro["duty_pct"], ro["period_us"], ro["dx_us"]
            ro["duty_pct"] = [float(x.rstrip("%")) for x in c["duty"]]
            ro["period_us"] = [_us(x) for x in c["period"]]
            ro["dx_us"] = _us(c["dx"])
            ro["checked"] = True
    return recs


def captures(recs):
    caps = OrderedDict()
    for r in recs:
        caps.setdefault((r["speed_set_rpm"], r["repeat"]), []).append(r)
    return caps


def mean(x):
    x = [v for v in x if v is not None]
    return float(np.mean(x)) if x else None


def sd(x):
    x = [v for v in x if v is not None]
    return float(np.std(x, ddof=1)) if len(x) > 1 else None


def edges_us(r, ch, key):
    us_px = r["us_per_px"]
    return [r["readouts"]["t_centre_us"] + (33 + c - 383) * us_px for c in r["edges"][str(ch)][key]]


def shot_time(fn):
    """Time the scope saved the screenshot (EXIF DateTime of the PNG), 'YYYY:MM:DD HH:MM:SS'."""
    from PIL import Image
    try:
        ex = Image.open(os.path.join(ROOT, "Bocchi", fn)).getexif()
        return ex.get_ifd(0x8769).get(36867) or ex.get(306)      # DateTimeOriginal (Exif sub-IFD)
    except OSError:
        return None


def capture_summary(rs):
    """One capture = the screenshots of one stopped record (pairs 12, 13, 23)."""
    sp, rep = rs[0]["speed_set_rpm"], rs[0]["repeat"]
    times = sorted(t for t in (shot_time(r["file"]) for r in rs) if t)
    T = mean([r["period_us"] for r in rs])
    best = max(rs, key=lambda r: len(r["sectors"]))
    lags = {}
    for k in ("12", "23", "31", "13", "32", "21"):
        lags[k] = mean([mean(r["lag_deg"][k]) for r in rs if r["lag_deg"][k]])
    seq = FORWARD_LAGS if sp > 0 else REVERSE_LAGS
    rising = [q["deg"] for q in best["sectors"] if q["kind"] == "rising"]
    falling = [q["deg"] for q in best["sectors"] if q["kind"] == "falling"]
    # sector scatter after removing the mean of each (rising/falling, phase) group
    groups = {}
    for q in best["sectors"]:
        groups.setdefault((q["kind"], q["phase"]), []).append(q["deg"])
    resid = [x - np.mean(v) for v in groups.values() if len(v) > 1 for x in v]
    n_groups = sum(1 for v in groups.values() if len(v) > 1)      # one mean removed per group (degrees of freedom)
    ps = best["period_samples_us"]
    duty = []
    for r in rs:
        d, pp = r["readouts"]["duty_pct"], r["readouts"]["period_us"]
        if d and pp:
            duty += [d[i] for i in range(3) if abs(pp[i] - PWM_PERIOD_US) < 0.15]
    cursors = []
    for r in sorted(rs, key=lambda r: r["pair"]):
        c = r["cursor"]
        dx = r["readouts"]["dx_us"]
        ent = dict(pair=r["pair"], file=r["file"], dx_us=dx, from_phase=c["x2_phase"] if c else None,
                   to_phase=c["x1_phase"] if c else None, deg=dx / T * 360 if dx else None)   # T: period of the capture
        # the same lag from the traces, for the same two phases in the same order
        if ent["from_phase"] and ent["to_phase"]:
            k = f"{ent['from_phase']}{ent['to_phase']}"
            ent["trace_deg"] = mean(r["lag_deg"][k]) if r["lag_deg"][k] else None
        # the reading as the lag of the pair's second phase after its first (12: phase 2 after phase 1);
        # a cursor pair placed the other way round reads 360° minus that lag
        i_, j_ = int(r["pair"][0]), int(r["pair"][1])
        frm = ent["from_phase"] or (ent["to_phase"] and (i_ + j_ - ent["to_phase"])) or i_
        ent["pair_lag_deg"] = None if ent["deg"] is None else (ent["deg"] if frm == i_ else 360 - ent["deg"])
        ent["pair_lag_us"] = None if ent["pair_lag_deg"] is None else ent["pair_lag_deg"] / 360 * T
        ent["reversed_cursors"] = frm != i_
        cursors.append(ent)
    vb = [r["vbus_v"][str(ch)] for r in rs for ch in (1, 2) if r["vbus_v"][str(ch)]]
    return dict(
        speed_set=sp, repeat=rep, period_us=T, f_e=1e6 / T, speed=60e6 / (T * POLE_PAIRS),
        time=times[0] if times else None, phase_resid=resid, phase_groups=n_groups,
        rising_us=[d / 360 * T for d in rising], falling_us=[d / 360 * T for d in falling],
        low_deg=sum((r["seg_deg"]["low"] for r in rs[:1]), []), high_deg=best["seg_deg"]["high"],
        period_spread_pct=(100 * (max(ps) - min(ps)) / T) if len(ps) > 1 else None,
        period_spread_px=((max(ps) - min(ps)) / rs[0]["us_per_px"]) if len(ps) > 1 else None,
        period_se_pct=(100 * float(np.std(ps, ddof=1)) / np.sqrt(len(ps)) / T) if len(ps) > 1 else None,
        period_samples_us=best["period_samples_us"], tb_us=rs[0]["readouts"]["tb_us"], us_per_px=rs[0]["us_per_px"],
        lags=lags, seq_lags=[lags[k] for k in seq], seq=seq,
        rising=rising, falling=falling, sectors=[q["deg"] for q in best["sectors"]],
        duty=duty, cursors=cursors, vbus=vb, fall_vs_rise_us=best["fall_vs_rise_us"], best_file=best["file"],
    )


def stats(caps):
    C = [capture_summary(rs) for rs in caps.values()]
    order = sorted((c for c in C if c["time"]), key=lambda c: c["time"])
    for i, c in enumerate(order):
        c["order"] = i + 1
        c["previous_set"] = order[i - 1]["speed_set"] if i else None
    by = OrderedDict()
    for sp in SET_SPEEDS:
        cs = [c for c in C if c["speed_set"] == sp]
        sp_abs = abs(sp)
        speeds = [c["speed"] for c in cs]
        fe = [c["f_e"] for c in cs]
        rising = sum((c["rising"] for c in cs), [])
        falling = sum((c["falling"] for c in cs), [])
        sectors = sum((c["sectors"] for c in cs), [])
        lags_all = sum((c["seq_lags"] for c in cs), [])
        duty = sum((c["duty"] for c in cs), [])
        f_e_set = sp_abs * POLE_PAIRS / 60
        by[str(sp)] = dict(
            speed_set=sp, n_captures=len(cs),
            f_e_set=f_e_set, T_set_us=1e6 / f_e_set,
            T_mean_us=mean([c["period_us"] for c in cs]), T_sd_us=sd([c["period_us"] for c in cs]),
            f_e_mean=mean(fe), f_e_sd=sd(fe),
            speed_mean=mean(speeds), speed_sd=sd(speeds), speed_min=min(speeds), speed_max=max(speeds),
            speed_err_pct=100 * (mean(speeds) / sp_abs - 1),
            speed_err_pct_each=[100 * (s / sp_abs - 1) for s in speeds],
            lag_seq=cs[0]["seq"], lag_means=[mean([c["seq_lags"][i] for c in cs]) for i in range(3)],
            lag_sds=[sd([c["seq_lags"][i] for c in cs]) for i in range(3)],
            lag_all_mean=mean(lags_all), lag_all_sd=sd(lags_all), lag_all_min=min(lags_all), lag_all_max=max(lags_all),
            rising_mean=mean(rising), rising_sd=sd(rising), n_rising=len(rising),
            rising_us_mean=mean(sum((c["rising_us"] for c in cs), [])), rising_us_sd=sd(sum((c["rising_us"] for c in cs), [])),
            falling_us_mean=mean(sum((c["falling_us"] for c in cs), [])), falling_us_sd=sd(sum((c["falling_us"] for c in cs), [])),
            falling_mean=mean(falling), falling_sd=sd(falling), n_falling=len(falling),
            sector_sd=sd(sectors), n_sectors=len(sectors),
            jitter_sd=sd([x - mean(rising) for x in rising] + [x - mean(falling) for x in falling]),
            phase_jitter_sd=float(np.sqrt(sum(x * x for c in cs for x in c["phase_resid"])
                                          / (sum(len(c["phase_resid"]) for c in cs) - sum(c["phase_groups"] for c in cs)))),
            low_mean=mean(sum((c["low_deg"] for c in cs), [])), high_mean=mean(sum((c["high_deg"] for c in cs), [])),
            lag_range={k: [min(v), max(v)] for k in ("12", "23", "31", "13", "32", "21")
                       for v in [[c["lags"][k] for c in cs if c["lags"][k] is not None]] if v},
            pwm_deg=360 * f_e_set / F_PWM, pwm_deg_meas=360 * mean(fe) / F_PWM,
            px_deg=360 * cs[0]["us_per_px"] / mean([c["period_us"] for c in cs]),
            duty_median=float(np.median(duty)) if duty else None, duty_all=duty,
            duty_min=min(duty) if duty else None, duty_max=max(duty) if duty else None,
            cursor_deg=[cu["deg"] for c in cs for cu in c["cursors"]],
            cursor_pair_lag={pr: dict(mean=mean([cu["pair_lag_deg"] for c in cs for cu in c["cursors"] if cu["pair"] == pr]),
                                      sd=sd([cu["pair_lag_deg"] for c in cs for cu in c["cursors"] if cu["pair"] == pr]),
                                      dx_us=[cu["dx_us"] for c in cs for cu in c["cursors"] if cu["pair"] == pr],
                                      deg=[cu["pair_lag_deg"] for c in cs for cu in c["cursors"] if cu["pair"] == pr])
                             for pr in ("12", "13", "23")},
        )
    return C, by


def fits(C, by):
    """Straight line through the duty medians against measured speed, and the KV it implies."""
    fw = [by[str(s)] for s in SET_SPEEDS if s > 0]
    n = np.array([b["speed_mean"] for b in fw])
    d = np.array([b["duty_median"] for b in fw]) / 100
    slope, icpt = np.polyfit(n, d, 1)
    r2 = 1 - np.sum((d - (slope * n + icpt)) ** 2) / np.sum((d - d.mean()) ** 2)
    vb = [v for c in C for v in c["vbus"]]
    vbus = float(np.median(vb))
    kv = 1 / (slope * vbus)
    # rising - falling sector difference against 1/speed (zero-crossing threshold offset)
    lo = [by[str(s)] for s in (1800, 3600, 5400, 7200)]
    x = np.array([1 / b["speed_mean"] for b in lo])
    y = np.array([b["rising_mean"] - b["falling_mean"] for b in lo])
    b1, b0 = np.polyfit(x, y, 1)
    return dict(duty_slope_per_krpm=slope * 1000, duty_icpt=icpt, duty_r2=float(r2), vbus=vbus, vbus_min=min(vb), vbus_max=max(vb),
                kv=float(kv), v0=float(icpt * vbus),
                kv_range=[float(1 / (slope * max(vb))), float(1 / (slope * min(vb)))],
                kv_if_p={str(pp): float(kv * POLE_PAIRS / pp) for pp in (6, 8)},
                asym_b0=float(b0), asym_b1=float(b1))


# ----------------------------------------------------------------------------- figure: trends across speeds
INK, INK2, MUTED, GRID, BAND = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#f0efec"
BLUE, ORANGE, GREEN, VIOLET = "#2a78d6", "#eb6834", "#008300", "#6250d6"
PHASE_C = {1: BLUE, 2: ORANGE, 3: GREEN}
CM = 1 / 2.54
CAT = [1800, 3600, 5400, 7200, 9000, -3600]
CAT_LBL = ["1.8", "3.6", "5.4", "7.2", "9.0", "−3.6"]
plt.rcParams.update({
    "font.family": ["Helvetica", "Arial", "DejaVu Sans"], "font.size": 8.5, "axes.linewidth": 0.6,
    "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK,
    "xtick.direction": "out", "ytick.direction": "out", "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "legend.frameon": False, "legend.fontsize": 7.3,
    "mathtext.fontset": "custom", "mathtext.rm": "Helvetica", "mathtext.it": "Helvetica:italic",
})


def _style(ax):
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    ax.grid(True, color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=7.5)


def _title(ax, main, sub):
    ax.set_title(main + "\n", loc="left", fontsize=9.5, fontweight="bold", color=INK, pad=4)
    ax.annotate(sub, xy=(0, 1), xycoords="axes fraction", xytext=(0, 4), textcoords="offset points",
                fontsize=8, color=INK2, va="bottom", ha="left")


def fig_trends(C, by, F):
    fig = plt.figure(figsize=(17 * CM, 6.6 * CM))
    gs = fig.add_gridspec(1, 3, wspace=0.5)
    # (a) electrical frequency against set speed, with f_e = p n / 60
    ax = fig.add_subplot(gs[0, 0]); _style(ax)
    xx = np.linspace(0, 9500, 10)
    ax.plot(xx, xx * POLE_PAIRS / 60, color=INK2, lw=0.9, ls="--")
    for c in C:
        ax.plot(abs(c["speed_set"]), c["f_e"], "o", ms=4, color=VIOLET if c["speed_set"] < 0 else BLUE, mec="none")
    ax.set_xlabel("Set speed, magnitude (rpm)"); ax.set_ylabel(r"Frequency of phase voltage $f_e = 1/T$ (Hz)")
    ax.set_xlim(0, 9800); ax.set_ylim(0, 1250); ax.set_xticks([0, 3000, 6000, 9000])
    _title(ax, "(a) Frequency and speed", "3 captures per speed")
    h = [plt.Line2D([], [], color=INK2, ls="--", lw=0.9),
         plt.Line2D([], [], ls="none", marker="o", ms=4, color=BLUE, mec="none"),
         plt.Line2D([], [], ls="none", marker="o", ms=4, color=VIOLET, mec="none")]
    ax.legend(h, [r"$f_e = p\,n/60$, $p$ = 7", "forward", "reverse"], loc="upper left", handletextpad=0.3, borderaxespad=0.2)
    # (b) duty cycle against measured speed, straight line through the medians
    ax = fig.add_subplot(gs[0, 1]); _style(ax)
    for s in CAT:
        b = by[str(s)]
        ax.plot([b["speed_mean"]] * len(b["duty_all"]), b["duty_all"], "o", ms=3, color=MUTED, mec="none", alpha=0.6)
        ax.plot(b["speed_mean"], b["duty_median"], "o", ms=5, color=VIOLET if s < 0 else BLUE, mec="none")
    xx = np.linspace(0, 9200, 10)
    ax.plot(xx, 100 * (F["duty_slope_per_krpm"] / 1000 * xx + F["duty_icpt"]), color=ORANGE, lw=1.1)
    ax.set_xlabel("Speed from $f_e$ (rpm)"); ax.set_ylabel("PWM duty cycle (%)")
    ax.set_xlim(0, 9500); ax.set_ylim(0, 100); ax.set_xticks([0, 3000, 6000, 9000])
    _title(ax, "(b) Duty cycle", f"R² = {F['duty_r2']:.4f}, $K_V$ ≈ {round(F['kv'], -1):,.0f} rpm/V")
    h = [plt.Line2D([], [], color=ORANGE, lw=1.1), plt.Line2D([], [], ls="none", marker="o", ms=3, color=MUTED, mec="none"),
         plt.Line2D([], [], ls="none", marker="o", ms=5, color=BLUE, mec="none"),
         plt.Line2D([], [], ls="none", marker="o", ms=5, color=VIOLET, mec="none")]
    ax.legend(h, [f"fit {F['duty_slope_per_krpm'] * 100:.2f} %/krpm + {F['duty_icpt'] * 100:.1f} %", "scope +Duty readings",
                  "median, forward", "median, reverse"], loc="upper left", handletextpad=0.3, borderaxespad=0.2)
    # (c) shift between adjacent phases along the rotation, per capture
    ax = fig.add_subplot(gs[0, 2]); _style(ax)
    ax.set_xticks(range(len(CAT))); ax.set_xticklabels(CAT_LBL); ax.set_xlim(-0.6, len(CAT) - 0.4)
    ax.axvspan(len(CAT) - 1.5, len(CAT) - 0.4, color=BAND, lw=0, zorder=0)
    keys = [("12", "13"), ("23", "32"), ("31", "21")]
    cols = [PHASE_C[2], PHASE_C[3], PHASE_C[1]]
    for i, (ks, col) in enumerate(zip(keys, cols)):
        for c in C:
            k = ks[0] if c["speed_set"] > 0 else ks[1]
            ax.plot(CAT.index(c["speed_set"]) + (i - 1) * 0.2, c["lags"][k], "o", ms=3.8, color=col, mec="none")
    ax.axhline(120, color=INK2, lw=0.8, ls=":")
    ax.set_xlabel("Set speed (krpm), shaded = reverse"); ax.set_ylabel("Shift between adjacent phases (deg)")
    ax.set_ylim(104, 146)
    _title(ax, "(c) Phase shift", "from the edges, dotted = 120°")
    h = [plt.Line2D([], [], ls="none", marker="o", ms=4, color=c_, mec="none") for c_ in cols]
    ax.legend(h, ["1→2 (reverse 1→3)", "2→3 (reverse 3→2)", "3→1 (reverse 2→1)"], loc="upper left",
              handletextpad=0.2, borderaxespad=0.2)
    path = os.path.join(FIG_DIR, "F01_frequency_duty_phase_shift_against_speed.png")
    fig.savefig(path, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------- marked screenshots

def mark_screenshot(rec, out_name):
    """The screenshot itself, with the period T, the rising-slope time t_r and the falling-slope time t_f
    of phase 1 (CH1) marked at the commutation instants the program found. Returns the marked values."""
    from PIL import Image, ImageDraw, ImageFont
    S = 2                                                   # draw at twice the screen resolution
    im = Image.open(os.path.join(ROOT, "Bocchi", rec["file"])).convert("RGB")
    im = im.resize((im.width * S, im.height * S), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    try:
        fnt = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22 * S)
        sub = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 15 * S)
    except OSError:
        fnt = sub = ImageFont.load_default()
    tc, us_px, T = rec["readouts"]["t_centre_us"], rec["us_per_px"], rec["period_us"]
    x_of = lambda t: (383 + (t - tc) / us_px) * S
    rises = [rec["readouts"]["t_centre_us"] + (33 + c - 383) * us_px for c in rec["edges"]["1"]["rise"]]
    sec = rec["sectors"]
    pick = None
    for q in sec:
        if q["kind"] != "rising" or q["phase"] != 1:
            continue
        t0 = q["t_us"]
        fall = [r for r in sec if r["kind"] == "falling" and r["phase"] == 1 and t0 < r["t_us"] < t0 + T]
        if fall and x_of(t0 + T) < 712 * S:
            pick = (t0, q["deg"], fall[0]["t_us"], fall[0]["deg"])
            break
    if pick is None:
        raise RuntimeError("no complete period of phase 1 in " + rec["file"])
    t0, dr, tf0, df = pick
    tr1, tf1 = t0 + dr / 360 * T, tf0 + df / 360 * T
    W = (255, 255, 255)
    for t in (t0, tr1, tf0, tf1, t0 + T):                  # guides from the CH1 trace down to the marks
        x = x_of(t)
        for y in range(92 * S, 212 * S, 8 * S):
            d.line([(x, y), (x, y + 4 * S)], fill=W, width=S)

    def span(t_a, t_b, y, label, idx="", at=None):
        xa, xb = x_of(t_a), x_of(t_b)
        d.line([(xa, y), (xb, y)], fill=W, width=2 * S)
        for x, sgn in ((xa, 1), (xb, -1)):
            d.polygon([(x, y), (x + sgn * 7 * S, y - 4 * S), (x + sgn * 7 * S, y + 4 * S)], fill=W)
        w = d.textlength(label, font=fnt) + (d.textlength(idx, font=sub) if idx else 0)
        xc = (xa + xb) / 2 if at is None else x_of(at)
        d.text((xc - w / 2, y - 27 * S), label, font=fnt, fill=W)
        if idx:                                               # subscript
            d.text((xc - w / 2 + d.textlength(label, font=fnt), y - 17 * S), idx, font=sub, fill=W)
    span(t0, tr1, 172 * S, "t", "r")
    span(tf0, tf1, 172 * S, "t", "f")
    span(t0, t0 + T, 212 * S, "T", at=(tf1 + t0 + T) / 2)     # label over the low part, clear of the guides
    path = os.path.join(FIG_DIR, out_name)
    im.save(path)
    return dict(file=rec["file"], image=out_name, T_us=T, t_rise_us=dr / 360 * T, t_fall_us=df / 360 * T,
                t_rise_deg=dr, t_fall_deg=df)


def main():
    recs = load()
    caps = captures(recs)
    C, by = stats(caps)
    F = fits(C, by)
    figures = [os.path.basename(fig_trends(C, by, F))]
    marked = {fn: mark_screenshot(next(r for r in recs if r["file"] == fn), name)
              for fn, name in (("1800_12.png", "F02a_1800_12_marked.png"), ("9000_12_2.png", "F02b_9000_12_2_marked.png"))}
    # agreement of the hand-placed cursors with the traces
    dif = [cu["deg"] - cu["trace_deg"] for c in C for cu in c["cursors"] if cu.get("trace_deg") is not None and cu["deg"] is not None]
    low = [cu["deg"] - cu["trace_deg"] for c in C if abs(c["speed_set"]) <= 5400 for cu in c["cursors"]
           if cu.get("trace_deg") is not None and cu["deg"] is not None]
    fr = [abs(x) for c in C if abs(c["speed_set"]) <= 5400 for x in c["fall_vs_rise_us"]]
    out = dict(
        pole_pairs=POLE_PAIRS, f_pwm=F_PWM, n_screens=len(recs), n_captures=len(C),
        captures=C, by_speed=by, fits=F, figures=figures, marked=marked,
        cursor_vs_trace=dict(mean_deg=mean(dif), mean_abs_deg=mean([abs(x) for x in dif]), max_abs_deg=max(abs(x) for x in dif),
                             n=len(dif), low_mean_abs_deg=mean([abs(x) for x in low]), low_max_abs_deg=max(abs(x) for x in low)),
        fall_vs_rise=dict(median_abs_us=float(np.median(fr)), max_abs_us=float(max(fr)), n=len(fr)),

    )
    with open(os.path.join(FIG_DIR, "lab23_results.json"), "w") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    for s in SET_SPEEDS:
        b = by[str(s)]
        print(f"{s:6d}: n {b['speed_mean']:7.1f} ± {b['speed_sd']:5.1f} ({b['speed_err_pct']:+.2f}%)  f_e {b['f_e_mean']:6.1f}  "
              f"lags {[round(x, 1) for x in b['lag_means']]}  rise {b['rising_mean']:.1f}±{b['rising_sd']:.1f}  "
              f"fall {b['falling_mean']:.1f}±{b['falling_sd']:.1f}  jitter {b['jitter_sd']:.1f} pwm {b['pwm_deg_meas']:.2f} px {b['px_deg']:.2f}  duty {b['duty_median']}")
    print("fits", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in F.items()})
    print("cursor vs trace", out["cursor_vs_trace"], "fall vs rise", out["fall_vs_rise"])


if __name__ == "__main__":
    main()

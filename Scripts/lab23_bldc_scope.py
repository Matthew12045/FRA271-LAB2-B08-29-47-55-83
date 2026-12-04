#!/usr/bin/env python3
"""Read the Micsig oscilloscope screenshots of Lab 2.3 (BLDC motor) in the Bocchi folder.

    python3 Scripts/lab23_bldc_scope.py [Bocchi folder] [output json]

Each screenshot shows the three phase voltages of the A2212 motor (CH1, CH2, CH3) while the
BLDC_Explorer firmware drives it in six-step mode with back-EMF sensing. File names are
<set speed rpm>_<pair>[_<repeat>].png: the set speed in Motor Pilot (negative = reverse), the
pair of phases the two time cursors were placed on (12, 13, 23) and the repeat (none = 1).

From every screenshot this script takes
  * the readouts, by OCR (tesseract): time base, time at the screen centre, cursors X1, X2, ΔX,
    and the scope's automatic +Duty / Period measurements of each channel;
  * the three traces, by colour: per pixel column the highest and lowest point of each trace and
    whether the trace touches the bus-voltage level with a bright line;
and from the traces
  * the segments of every phase: conducting low (L, the phase tied to ground), floating (F, no
    switch closed: the back-EMF shows) and conducting high (H, the phase switched to the bus by PWM),
  * the rising edges (L -> F) of each phase, which are the commutation instants,
  * the electrical period, frequency, speed (p = 7 pole pairs) and the phase shifts.

Screen geometry (checked on the grid dots): plot area x 33..733, y 36..536, 50 px per division
in both directions (14 x 10 divisions); the time at x = 383 is the time shown at the top.
"""
import glob
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_DIR = os.path.join(ROOT, "Bocchi")
DEFAULT_OUT = os.path.join(ROOT, "Figures", "lab23_report", "lab23_scope.json")

X0, X1, Y0, Y1 = 33, 733, 36, 536          # plot area (px)
XC = 383                                   # screen centre column (time shown at the top)
PX_DIV = 50                                # px per division, both axes
POLE_PAIRS = 7                             # A2212 13T: 12 slots, 14 magnets (pmsm_motor_parameters.h)
PWM_US = 1e6 / 70000                       # PWM period of the firmware (drive_parameters.h)
VDIV = {1: 20.0, 2: 20.0, 3: 27.0}         # V/div shown on the screen for CH1..CH3 (10X probes)
BOX = (558, 678)                           # cursor readout box, covers the CH1 trace in these columns
RIGHT_EDGE = 712                           # trigger-level arrow on the right edge

OCR_BOXES = {
    "tc": (318, 14, 448, 36), "tb": (345, 556, 415, 582), "cur": (563, 86, 672, 160),
    "m1": (48, 494, 735, 513), "m2": (48, 512, 735, 532),
}


# ----------------------------------------------------------------------------- OCR of the readouts

def _ocr(im, box, psm, work):
    c = im.crop(box)
    c = c.resize((c.width * 4, c.height * 4), Image.LANCZOS)
    path = os.path.join(work, "ocr.png")
    ImageOps.invert(c.convert("L")).save(path)
    out = subprocess.run(["tesseract", path, "-", "--psm", psm], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True).stdout
    return out.replace("\n", " / ").strip()


def _time_us(num, unit):
    unit = unit.lower()
    if unit == "ms" or unit.startswith("m"):
        return float(num) * 1000.0
    if unit.startswith("m"):
        return float(num) * 1000.0
    return float(num)                       # us (OCR reads µs as us, uus, ps or ys)


_T = r"(-?\d+\.?\d*)\s*(ms|[uµpy]+s)"
_RE_FLAGS = re.I


def parse_readouts(raw):
    """Numbers from the OCR text; returns a dict (times in µs)."""
    d = {}
    m = re.search(r"(\d+\.?\d*)\s*ms", raw["tc"])
    d["t_centre_us"] = float(m.group(1)) * 1000 if m else None
    tb = re.sub(r"[^0-9a-z]", "", raw["tb"].lower())
    if "200" in tb:
        d["tb_us"] = 200.0
    elif "500" in tb:
        d["tb_us"] = 500.0
    elif tb.endswith("ms") and ("1" in tb or tb.startswith("i")):
        d["tb_us"] = 1000.0
    else:
        d["tb_us"] = None
    cur = raw["cur"]
    m1 = re.search(r"X1:\s*" + _T, cur, _RE_FLAGS)
    m2 = re.search(r"X2:\s*" + _T, cur, _RE_FLAGS)
    md = re.search(r"[AΔ]X:\s*" + _T, cur, _RE_FLAGS)
    d["x1_us"] = _time_us(*m1.groups()) if m1 else None
    d["x2_us"] = _time_us(*m2.groups()) if m2 else None
    d["dx_us"] = _time_us(*md.groups()) if md else None
    if d["dx_us"] is None and d["x1_us"] is not None and d["x2_us"] is not None:
        d["dx_us"] = round(d["x1_us"] - d["x2_us"], 3)
    if d["x2_us"] is None and d["x1_us"] is not None and d["dx_us"] is not None:
        d["x2_us"] = d["x1_us"] - d["dx_us"]          # X2 is the earlier cursor in every readable screenshot
        d["x2_from_dx"] = True
    # automatic measurements: line 1 = +Duty CH1, +Duty CH2, +Duty CH3, +Width CH1, +Width CH2
    #                         line 2 = +Width CH3, Period CH1, Period CH2, Period CH3
    duties = re.findall(r"(\d+\.\d+)\s*%", raw["m1"])
    periods = re.findall(r"(\d[\d ]*\.\d+)\s*[uµpy]+s", raw["m2"])
    d["duty_pct"] = [float(x) for x in duties[:3]] if len(duties) >= 3 else None
    per = [float(x.replace(" ", "")) for x in periods]
    d["period_us"] = per[-3:] if len(per) >= 3 else None
    return d


# ----------------------------------------------------------------------------- traces

def _masks(a):
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mx = np.maximum(np.maximum(R, G), B)
    return {
        1: (R > 45) & (G > 45) & (B < 0.45 * np.minimum(R, G)) & (np.abs(R - G) < 0.35 * mx),
        2: (G > 45) & (B > 45) & (R < 0.45 * np.minimum(G, B)),
        3: (R > 45) & (B > 45) & (G < 0.45 * np.minimum(R, B)),
    }


def _bright(a, ch):
    R, G, B = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    if ch == 1:
        return (R > 140) & (G > 140) & (B < 90)
    if ch == 2:
        return (G > 140) & (B > 140) & (R < 90)
    return (R > 140) & (B > 140) & (G < 90)


def _runs(flags):
    """[(value, start, end_exclusive)] of a boolean/int sequence."""
    out, i, n = [], 0, len(flags)
    while i < n:
        j = i
        while j < n and flags[j] == flags[i]:
            j += 1
        out.append((flags[i], i, j))
        i = j
    return out


def digitise(path, us_per_px):
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    M = _masks(a)
    anyc = M[1] | M[2] | M[3]
    xs = np.arange(X0, X1)
    n = len(xs)
    # cursor lines: trace colour in the empty bands between the channels
    cur = np.zeros(n, bool)
    for r0, r1 in ((165, 205), (290, 330)):
        cur |= anyc[r0:r1, X0:X1].sum(0) > 8
    w = max(1, int(math.ceil(PWM_US / us_per_px)))      # columns per PWM period
    chans = {}
    for ch, m in M.items():
        rows = m[Y0:Y1, X0:X1].sum(1)
        base = int(np.argmax(rows)) + Y0                   # ground level: the most-used row of the trace
        top = np.full(n, np.nan)
        bot = np.full(n, np.nan)
        band = m[base - 55:base + 4, X0:X1]
        for c in range(n):
            idx = np.where(band[:, c])[0]
            if len(idx):
                top[c] = 55 - idx.min()
                bot[c] = 55 - idx.max()
        unknown = cur | np.isnan(top) | (xs >= RIGHT_EDGE)
        if ch == 1:
            unknown |= (xs >= BOX[0]) & (xs <= BOX[1])
        low_level = np.nanmedian(top[top < 10])
        thr = low_level + (6 if ch != 3 else 5)
        # bus level: the row of the bright top line where the phase is switched to the bus
        br = _bright(a, ch)
        tops = []
        for c in range(n):
            if unknown[c] or top[c] < thr + 8:
                continue
            col = br[base - 55:base - 5, X0 + c]
            idx = np.where(col)[0]
            if len(idx):
                tops.append(55 - idx.min())
        vbus_px = float(np.bincount(np.array(tops, int)).argmax()) if tops else np.nan
        at_bus = np.zeros(n, bool)
        if not np.isnan(vbus_px):
            r = base - int(vbus_px)
            at_bus = br[r - 1:r + 2, X0:X1].any(0)
        # the trace also reaches ground in the same column: in the conducting-high segment the PWM
        # switches the phase between the bus and ground (the low-side switch is driven complementary),
        # while a floating phase sits at 1.5 e above ground in the off time
        at_gnd = np.nan_to_num(bot, nan=99) <= low_level + 2.5
        chans[ch] = dict(base=base, top=top, bot=bot, unknown=unknown, thr=thr, low_level=float(low_level),
                         vbus_px=vbus_px, at_bus=at_bus, at_gnd=at_gnd)
    return chans, cur, w


def segments(ch, w):
    """Segment the trace of one channel into L, F and H and find the edges (column units, float)."""
    top, unk, thr = ch["top"], ch["unknown"], ch["thr"]
    n = len(top)
    raw = np.where(unk, -1, (top >= thr).astype(int))       # -1 unknown, 0 low, 1 not low
    # LOW segments: runs of raw 0 at least w + 2 long (in the chopped segments a column can fall
    # entirely inside the PWM off time and read 0); unknown columns inside a run do not break it
    lowmask = np.zeros(n, bool)
    for v, s, e in _runs(list(raw)):
        if v == 0 and e - s >= w + 2:
            lowmask[s:e] = True
    # close gaps of unknown columns (cursor lines) between two LOW runs
    for v, s, e in _runs(list(raw)):
        if v == -1 and s > 0 and e < n and lowmask[s - 1] and lowmask[e] and e - s <= 4:
            lowmask[s:e] = True
    lab = np.where(lowmask, 0, 1)
    lab[unk & ~lowmask] = -1
    edges = {"rise": [], "fall": [], "hstart": [], "hend": [], "spans": []}
    runs = _runs(list(np.where(lowmask, 0, 1)))
    for k, (v, s, e) in enumerate(runs):
        if v != 1 or e - s < 8:
            continue
        # a not-low span; its ends are edges only if the neighbours are LOW and known
        left_ok = s > 0 and lowmask[s - 1] and not unk[s]
        right_ok = e < n and lowmask[e] and not unk[e - 1]
        gap_l = 0
        # a cursor line may sit exactly on the edge: then the edge is the middle of the unknown run
        if s > 0 and lowmask[s - 1] and unk[s]:
            j = s
            while j < e and unk[j]:
                j += 1
            if j - s <= 3:
                gap_l = (j - s) / 2.0
                left_ok = True
        rise = s - 0.5 + gap_l if left_ok else None
        fall = e - 0.5 if right_ok else None
        if rise is not None:
            edges["rise"].append(rise)
        if fall is not None:
            edges["fall"].append(fall)
        # conducting-high part: the bright line at the bus level, smoothed over a PWM period
        # conducting-high part: within one PWM period the trace touches both the bus level (bright
        # line) and ground; a floating phase touches the bus only near the ends of its window at high
        # duty, and then its off-time level (1.5 e) is far above ground
        k_ = max(1, w + 1)

        def smooth(x):
            x = x.astype(float)
            x[unk[s:e]] = np.nan
            return np.array([np.nanmax(x[max(0, i - k_ // 2):i + k_ // 2 + 1])
                             if not np.all(np.isnan(x[max(0, i - k_ // 2):i + k_ // 2 + 1])) else np.nan
                             for i in range(len(x))])
        sb, sg = smooth(ch["at_bus"][s:e]), smooth(ch["at_gnd"][s:e])
        if np.all(np.isnan(sb)):
            edges["spans"].append(dict(rise=rise, fall=fall, hstart=None, hend=None))
            continue
        hflag = [1 if (b == 1 and g == 1) else 0 for b, g in zip(sb, sg)]
        hr = [(s + a0, s + a1) for vv, a0, a1 in _runs(hflag) if vv == 1]
        hstart = hend = None
        if hr:
            h0, h1 = max(hr, key=lambda t: t[1] - t[0])
            if h1 - h0 >= 6:
                # the smoothing widens the run by k_//2 at each end
                hstart = h0 + k_ // 2 - 0.5 if h0 > s else None
                hend = h1 - k_ // 2 - 0.5 if h1 < e else None
                if hstart is not None and np.any(unk[max(s, int(h0) - 2):int(h0) + k_ + 1]):
                    hstart = None
                if hend is not None and np.any(unk[int(h1) - k_ - 1:min(e, int(h1) + 2)]):
                    hend = None
        edges["spans"].append(dict(rise=rise, fall=fall, hstart=hstart, hend=hend))
        if hstart is not None:
            edges["hstart"].append(hstart)
        if hend is not None:
            edges["hend"].append(hend)
    return edges


# ----------------------------------------------------------------------------- one screenshot

def parse_name(fn):
    m = re.fullmatch(r"(-?\d+)_(\d\d)(?:_(\d))?\.png", fn)
    if not m:
        return None
    return int(m.group(1)), m.group(2), int(m.group(3) or 1)


def analyse(path, work):
    fn = os.path.basename(path)
    speed, pair, rep = parse_name(fn)
    im = Image.open(path).convert("RGB")
    raw = {k: _ocr(im, b, "6" if k == "cur" else "7", work) for k, b in OCR_BOXES.items()}
    rd = parse_readouts(raw)
    if rd["tb_us"] is None:
        raise RuntimeError(f"{fn}: time base not read ({raw['tb']!r})")
    us_px = rd["tb_us"] / PX_DIV
    chans, cur, w = digitise(path, us_px)
    seg = {ch: segments(c, w) for ch, c in chans.items()}

    def t_of(col):            # column index (0 = x 33) -> time (µs) on the scope's time axis
        return rd["t_centre_us"] + (X0 + col - XC) * us_px

    # electrical period from rise-to-rise of the same phase
    periods = []
    for ch in (1, 2, 3):
        r = seg[ch]["rise"]
        periods += list(np.diff(r))
    periods = np.array(periods, float)
    T_px = float(np.median(periods)) if len(periods) else np.nan
    good = periods[np.abs(periods - T_px) < 0.1 * T_px] if len(periods) else periods
    T_px = float(np.mean(good)) if len(good) else np.nan

    # every rising edge of every phase: a commutation instant where that phase starts floating
    rises = sorted((x, ch) for ch in (1, 2, 3) for x in seg[ch]["rise"])
    # phase lag of phase j after phase i, in degrees (0..360), averaged over all edge pairs
    lag = {}
    for i in (1, 2, 3):
        for j in (1, 2, 3):
            if i == j:
                continue
            vals = []
            for ri in seg[i]["rise"]:
                nxt = [rj for rj in seg[j]["rise"] if rj > ri]
                if nxt and nxt[0] - ri < 1.05 * T_px:
                    vals.append((nxt[0] - ri) / T_px * 360.0)
            lag[f"{i}{j}"] = vals
    # segment lengths in degrees
    seglen = {"rising_float": [], "high": [], "falling_float": [], "low": [], "not_low": []}
    for ch in (1, 2, 3):
        for sp in seg[ch]["spans"]:
            if sp["rise"] is not None and sp["hstart"] is not None:
                seglen["rising_float"].append((sp["hstart"] - sp["rise"]) / T_px * 360)
            if sp["hstart"] is not None and sp["hend"] is not None:
                seglen["high"].append((sp["hend"] - sp["hstart"]) / T_px * 360)
            if sp["hend"] is not None and sp["fall"] is not None:
                seglen["falling_float"].append((sp["fall"] - sp["hend"]) / T_px * 360)
            if sp["rise"] is not None and sp["fall"] is not None:
                seglen["not_low"].append((sp["fall"] - sp["rise"]) / T_px * 360)
        fl, ri = seg[ch]["fall"], seg[ch]["rise"]
        for f in fl:
            nxt = [r for r in ri if r > f]
            if nxt and nxt[0] - f < 0.6 * T_px:
                seglen["low"].append((nxt[0] - f) / T_px * 360)

    # the six commutation instants of each period. A rising edge (L -> F) of one phase is one of
    # them. The other three are where one phase goes from floating to conducting high while another
    # leaves conducting high: the start of the bus line in the first phase comes a little early
    # (its floating voltage already runs up to the bus at high duty) and its end in the second phase
    # a little late (the floating voltage starts near the bus), so the instant is taken as the
    # middle of the two.
    tol = 0.09 * T_px
    hs = [(x, ch) for ch in (1, 2, 3) for x in seg[ch]["hstart"]]
    he = [(x, ch) for ch in (1, 2, 3) for x in seg[ch]["hend"]]
    hevents, used = [], set()
    for x, ch in hs:
        cand = [(abs(y - x), k, y, c2) for k, (y, c2) in enumerate(he) if c2 != ch and abs(y - x) < tol and k not in used]
        if cand:
            _, k, y, c2 = min(cand)
            used.add(k)
            hevents.append(dict(x=(x + y) / 2, kind="H", rising_phase_to_high=ch, phase_leaving_high=c2, spread=y - x))
    events = sorted([dict(x=x, kind="R", phase=ch) for x, ch in rises] + hevents, key=lambda e: e["x"])
    sectors = []
    for a_, b_ in zip(events, events[1:]):
        d = (b_["x"] - a_["x"]) / T_px * 360
        if not 30 < d < 90:          # an instant was not found between these two (cursor line, readout box)
            continue
        if a_["kind"] == "R" and b_["kind"] == "H" and b_["rising_phase_to_high"] == a_["phase"]:
            sectors.append(dict(kind="rising", phase=a_["phase"], deg=d, start=a_["x"]))
        elif (a_["kind"] == "H" and b_["kind"] == "R" and b_["phase"] != a_["phase_leaving_high"]
              and b_["phase"] != a_["rising_phase_to_high"]):
            sectors.append(dict(kind="falling", phase=a_["phase_leaving_high"], deg=d, start=a_["x"]))
    # every falling edge (F -> L) should coincide with a rising edge of another phase
    coincide = []
    for ch in (1, 2, 3):
        for f in seg[ch]["fall"]:
            near = [x - f for x, c in rises if c != ch and abs(x - f) < tol]
            if near:
                coincide.append(min(near, key=abs) * us_px)

    # cursors: which phase edge each cursor sits on
    cursor = None
    if rd["x1_us"] is not None and rd["x2_us"] is not None:
        c1 = XC + (rd["x1_us"] - rd["t_centre_us"]) / us_px - X0
        c2 = XC + (rd["x2_us"] - rd["t_centre_us"]) / us_px - X0

        def on_edge(c):
            best = None
            for x, ch in rises:
                if abs(x - c) <= 3.0 and (best is None or abs(x - c) < abs(best[0] - c)):
                    best = (x, ch)
            return best
        e1, e2 = on_edge(c1), on_edge(c2)
        cursor = dict(x1_col=c1, x2_col=c2, x1_phase=e1[1] if e1 else None, x2_phase=e2[1] if e2 else None,
                      dx_us=rd["dx_us"])

    vb = {ch: (chans[ch]["vbus_px"] - chans[ch]["low_level"]) * VDIV[ch] / PX_DIV if not np.isnan(chans[ch]["vbus_px"]) else None
          for ch in (1, 2, 3)}
    T_us = T_px * us_px
    rec = dict(
        file=fn, speed_set_rpm=speed, pair=pair, repeat=rep, ocr=raw, readouts=rd, us_per_px=us_px, pwm_cols=w,
        period_us=T_us, f_e_hz=1e6 / T_us if T_us == T_us else None,
        speed_rpm=60e6 / (T_us * POLE_PAIRS) if T_us == T_us else None,
        n_period_samples=int(len(good)), period_samples_us=[float(x * us_px) for x in good],
        lag_deg={k: [float(x) for x in v] for k, v in lag.items()},
        seg_deg={k: [float(x) for x in v] for k, v in seglen.items()},
        sectors=[dict(kind=q["kind"], phase=q["phase"], deg=float(q["deg"]), t_us=float(t_of(q["start"]))) for q in sectors],
        h_event_spread_us=[float(e["spread"] * us_px) for e in hevents],
        fall_vs_rise_us=[float(x) for x in coincide],
        vbus_v=vb, cursor=cursor,
        edges={str(ch): {k: [float(x) for x in seg[ch][k]] for k in ("rise", "fall", "hstart", "hend")} for ch in (1, 2, 3)},
        traces={str(ch): dict(
            t_us=[float(t_of(c)) for c in range(len(chans[ch]["top"]))],
            top_v=[None if (np.isnan(v) or chans[ch]["unknown"][c]) else float((v - chans[ch]["low_level"]) * VDIV[ch] / PX_DIV)
                   for c, v in enumerate(chans[ch]["top"])],
            bot_v=[None if (np.isnan(v) or chans[ch]["unknown"][c]) else float((v - chans[ch]["low_level"]) * VDIV[ch] / PX_DIV)
                   for c, v in enumerate(chans[ch]["bot"])],
            at_bus=[bool(x) for x in chans[ch]["at_bus"]],
        ) for ch in (1, 2, 3)},
    )
    return rec


def main(argv):
    src = argv[1] if len(argv) > 1 else DEFAULT_DIR
    out = argv[2] if len(argv) > 2 else DEFAULT_OUT
    files = sorted(glob.glob(os.path.join(src, "*.png")))
    files = [f for f in files if parse_name(os.path.basename(f))]
    work = tempfile.mkdtemp(prefix="lab23_ocr_")
    recs = []
    for f in files:
        r = analyse(f, work)
        recs.append(r)
        lg = r["lag_deg"]
        print(f"{r['file']:16s} tb {r['readouts']['tb_us']:6.0f} us  T {r['period_us']:8.1f} us ({r['n_period_samples']})  "
              f"n {r['speed_rpm']:7.0f} rpm  lag12 {np.mean(lg['12']) if lg['12'] else float('nan'):6.1f}  "
              f"lag13 {np.mean(lg['13']) if lg['13'] else float('nan'):6.1f}  cursor {r['cursor']['x2_phase'] if r['cursor'] else None}->"
              f"{r['cursor']['x1_phase'] if r['cursor'] else None} dx {r['readouts']['dx_us']}")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(dict(source=os.path.relpath(src, ROOT), pole_pairs=POLE_PAIRS, pwm_us=PWM_US, records=recs), fh)
    print("written", out)


if __name__ == "__main__":
    main(sys.argv)

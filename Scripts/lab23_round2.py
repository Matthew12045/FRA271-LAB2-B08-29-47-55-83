#!/usr/bin/env python3
"""Second round of Lab 2.3 (BLDC motor) oscilloscope screenshots: floating periods measured with cursors.

    python3 Scripts/lab23_round2.py [Bocchi folder] [output json]

The screenshots of 27 Nov 2026 are named <set speed rpm>_<phase>_<kind>[_<repeat>].png (Bocchi folder):
the two time cursors sit on one phase (1, 2, 3 = CH1, CH2, CH3) and span
    R  its rising floating period  (edge Low -> Floating up to the start of conducting High),
    F  its falling floating period (end of conducting High down to the edge Floating -> Low),
    P  one electrical period (6,000 rpm only),
with three repeats of every reading (none = 1). Set speeds 3,000 and 6,000 rpm, forward.

For every screenshot this script takes the readouts by OCR (time base, time at the screen centre,
X1, X2, ΔX, ΔY) and compares them with the transcription read from the images
(lab23_round2_readouts_checked.json); it then digitises the three traces, splits every phase into
Low, Floating and High and finds
  * the electrical period T from the Low -> Floating edges of the same phase,
  * the rising and falling floating periods of every phase from its own edges, to compare with
    the cursors,
  * which edges the two cursors sit on.
Screenshots that show the same stopped record (same edges at the same scope times) form one capture.
Output: Figures/lab23_report/lab23_round2.json; every round-2 number of the report comes from it.

The screen layout differs from the first round (traces twice as tall, the channel menu open over
the top right corner, a taller cursor box when the voltage cursors are on), so the traces are read
by digitise2() below; the screen geometry is the same (50 px per division, plot area x 33..733,
y 36..536, the time shown at the top is the time at x = 383). Low is found as in the first round
(the trace stays at ground for longer than a PWM period). At this vertical scale the two levels a
floating phase switches between show as two bright lines between ground and the bus (PWM on:
V_dc/2 + 1.5 e, PWM off: 1.5 e), while a phase conducting High has its bright lines only at the bus
and at ground and reaches the bus in every PWM period. So a column is Floating when a bright line
lies between 25 % and 85 % of the bus level or the trace stays below 88 % of the bus level over a
PWM period, and High when the trace is not Low and neither holds.
"""
import glob
import json
import os
import re
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lab23_bldc_scope as S  # noqa: E402

DEFAULT_DIR = os.path.join(ROOT, "Bocchi")
FIG_DIR = os.path.join(ROOT, "Figures", "lab23_report")
DEFAULT_OUT = os.path.join(FIG_DIR, "lab23_round2.json")
CHECKED_JSON = os.path.join(FIG_DIR, "lab23_round2_readouts_checked.json")

X0, X1, Y0, Y1, XC, PX_DIV = S.X0, S.X1, S.Y0, S.Y1, S.XC, S.PX_DIV
POLE_PAIRS, PWM_US = S.POLE_PAIRS, S.PWM_US
H_BAND = 100                               # rows above the ground level searched for a trace
BASE_WIN = {1: (95, 175), 2: (270, 300), 3: (435, 465)}     # rows where the ground level of CH1..CH3 lies
MENU_X, MENU_Y = 488, 64                   # the channel menu covers x >= 488, y < 64
BOX = (556, 680)                           # columns of the cursor readout box
BOX_Y = (84, 162)                          # its rows; down to 232 when the voltage cursors are on
EMPTY_BANDS = ((172, 200), (305, 372))     # rows with no trace: only cursor lines show there
STRONG = {1: (0, 1), 2: (1, 2), 3: (0, 2)}  # the two colour components of each trace (yellow, cyan, magenta)
MID_ZONE = (0.25, 0.85)                    # fraction of the bus level searched for the floating levels
MID_BRIGHT = 85                            # a bright line there (0..255); the fill between the PWM levels is below 70
TOP_FLOAT = 0.88                           # a floating phase stays below this fraction of the bus level (except near High)
TAG_ROWS = (56, 80)                        # rows of the X1 tag
LOW_ZONE = 0.22                            # under the tag: the PWM-off level of a floating phase, up to this fraction of the bus
OCR_BOXES = {"tc": (318, 14, 448, 36), "tb": (345, 556, 415, 582), "cur": (563, 86, 672, 232)}
NAME_RE = re.compile(r"(\d+)_([123])_([RFP])(?:_(\d))?\.png")
KIND = {"R": "rising", "F": "falling", "P": "period"}


def parse_name(fn):
    m = NAME_RE.fullmatch(fn)
    return (int(m.group(1)), int(m.group(2)), m.group(3), int(m.group(4) or 1)) if m else None


# ----------------------------------------------------------------------------- readouts

_NUM = r"(-?\d+\.?\d*)\s*(ms|[uµpy]+s|ps|mV|V)"


def _us(text):
    """'1.930ms' / '450.0µs' / '0ps' -> µs (OCR reads µ as u, p or y)."""
    m = re.fullmatch(r"\s*(-?\d+\.?\d*)\s*(ms|\S*s)\s*", text or "")
    if not m:
        return None
    v = float(m.group(1))
    if v == 0:
        return 0.0
    return v * 1000.0 if m.group(2) == "ms" else v


def _volt(text):
    m = re.fullmatch(r"\s*(-?\d+\.?\d*)\s*(mV|V)\s*", text or "")
    return None if not m else float(m.group(1)) * (0.001 if m.group(2) == "mV" else 1.0)


def ocr_readouts(im, work):
    raw = {k: S._ocr(im, b, "6" if k == "cur" else "7", work) for k, b in OCR_BOXES.items()}
    d = {}
    m = re.search(r"(-?\d+\.?\d*)\s*(ms|\S*s)", raw["tc"].replace("O", "0"))
    d["t_centre_us"] = _us(m.group(0)) if m else None
    tb = re.sub(r"[^0-9a-z]", "", raw["tb"].lower())
    d["tb_us"] = 200.0 if "200" in tb else 500.0 if "500" in tb else None
    cur = raw["cur"]
    for key, pat in (("x1_us", r"X1:\s*"), ("x2_us", r"X2:\s*"), ("dx_us", r"[AΔ4]X:\s*")):
        m = re.search(pat + r"(-?\d+\.?\d*\s*(?:ms|[uµpy]+s|ps))", cur, re.I)
        d[key] = _us(m.group(1)) if m else None
    m = re.search(r"[AΔ4]Y:\s*(-?\d+\.?\d*\s*m?V)", cur)
    d["dy_v"] = _volt(m.group(1)) if m else None
    d["y_cursors"] = bool(re.search(r"Y\s*1\s*:", cur))
    return raw, d


def checked_readouts(fn, chk):
    c = chk.get(fn)
    if not c:
        return None
    return dict(t_centre_us=_us(c["centre_time"]), tb_us=_us(c["timebase"]), x1_us=_us(c["x1"]), x2_us=_us(c["x2"]),
                dx_us=_us(c["dx"]), dy_v=_volt(c.get("dy")), y_cursors=bool(c.get("dy")))


# ----------------------------------------------------------------------------- traces

def digitise2(path, us_per_px, x1_col, y_cursors):
    a = np.array(Image.open(path).convert("RGB")).astype(int)
    M = S._masks(a)
    for m in M.values():
        m[:MENU_Y, MENU_X:] = False                         # channel menu
        if x1_col is not None:                              # the X1 tag (a hexagon) at the top of its cursor line
            c = int(round(X0 + x1_col))
            for r in range(TAG_ROWS[0], TAG_ROWS[1] + 1):
                hw = min(7, r - TAG_ROWS[0] + 1, TAG_ROWS[1] - r + 1)
                m[r, max(0, c - hw):c + hw + 1] = False
    base = {ch: int(np.argmax(m[BASE_WIN[ch][0]:BASE_WIN[ch][1], X0:X1].sum(1))) + BASE_WIN[ch][0] for ch, m in M.items()}
    y_rows = []
    if y_cursors:
        # horizontal voltage cursors: lines in a trace colour that also cross the columns where that
        # trace lies at ground (nothing just above its ground level)
        for ch, m in M.items():
            b = base[ch]
            quiet = ~m[b - 14:b - 6, X0:X1].any(0)
            if quiet.sum() < 40:
                continue
            for r in range(max(b - H_BAND, Y0 + 1), b - 14):
                if m[r, X0:X1][quiet].sum() > 0.3 * quiet.sum():
                    m[r, :] = False
                    y_rows.append(int(r))
    anyc = M[1] | M[2] | M[3]
    xs = np.arange(X0, X1)
    n = len(xs)
    cur = np.zeros(n, bool)
    for r0, r1 in EMPTY_BANDS:
        cur |= anyc[r0:r1, X0:X1].sum(0) > 8
    w = max(1, int(np.ceil(PWM_US / us_per_px)))
    box_y1 = 232 if y_cursors else BOX_Y[1]
    chans = {}
    for ch, m in M.items():
        b = base[ch]
        r_top = max(b - H_BAND, Y0 + 1)                     # not into the header above the plot area
        hb = b - r_top
        band = m[r_top:b + 4, X0:X1]
        top = np.full(n, np.nan)
        for c in range(n):
            idx = np.where(band[:, c])[0]
            if len(idx):
                top[c] = hb - idx.min()
        unknown = cur | np.isnan(top) | (xs >= S.RIGHT_EDGE)
        in_box = (xs >= BOX[0]) & (xs <= BOX[1])
        boxed = np.zeros(n, bool)
        if BOX_Y[0] < b + 4 <= box_y1 + 4:                  # the cursor box covers this trace down to its ground level
            unknown |= in_box
        elif r_top < box_y1 < b:                            # or only its upper part: read what shows below the box
            for c in np.where(in_box)[0]:
                idx = np.where(m[box_y1 + 2:b + 4, X0 + c])[0]
                top[c] = (b - (box_y1 + 2) - idx.min()) if len(idx) else np.nan
            unknown |= in_box & np.isnan(top)
            boxed = in_box
        if any(r_top <= r < b for r in y_rows):             # tags at both ends of a voltage cursor in this trace's colour
            unknown |= (xs < X0 + 52) | (xs >= X0 + 610)
        low_level = np.nanmedian(top[top < 10])
        thr = low_level + (6 if ch != 3 else 5)
        # intensity of the trace colour; the bus level is the row above ground with the most bright pixels
        inten = np.minimum(a[:, :, STRONG[ch][0]], a[:, :, STRONG[ch][1]]) * m
        if boxed.any():
            inten[:box_y1 + 2, X0 + BOX[0] - X0:X0 + BOX[1] - X0 + 1] = 0
        rows = (inten[r_top:b - 25, X0:X1][:, ~(unknown | boxed)] > 90).sum(1)
        bus_px = float(b - (int(np.argmax(rows)) + r_top))
        z0, z1 = b - int(MID_ZONE[1] * bus_px), b - int(MID_ZONE[0] * bus_px)
        mid = inten[z0:z1, X0:X1].max(0)
        # where the channel menu hides the bus level the height of the trace cannot be judged
        hidden = ((xs >= MENU_X) if b - bus_px - 1 < MENU_Y else np.zeros(n, bool)) | boxed
        # under the X1 tag (blanked above) the height of the trace cannot be judged either, and the tag may
        # cover the upper bright line: there the lower one (PWM off, 1.5 e above ground) is looked for too
        tag = (np.abs(xs - X0 - x1_col) <= 8) if x1_col is not None else np.zeros(n, bool)
        if tag.any() and r_top <= TAG_ROWS[1]:
            lz = inten[b - int(LOW_ZONE * bus_px):b - int(low_level) - 4, X0:X1].max(0)
            mid = np.where(tag, np.maximum(mid, lz), mid)
        else:
            tag = np.zeros(n, bool)
        chans[ch] = dict(base=b, top=top, unknown=unknown, thr=thr, low_level=float(low_level), bus_px=bus_px, mid=mid, hidden=hidden, tag=tag)
    return chans, cur, w, y_rows


def segments2(ch, w):
    """Low, Floating and High of one channel, in columns (float, edges lie between two columns).
    Low and its edges as in lab23_bldc_scope.segments; High is the longest part of a not-Low span
    that is not Floating (see the module text)."""
    top, unk, thr, mid = ch["top"], ch["unknown"], ch["thr"], ch["mid"]
    n = len(top)
    raw = np.where(unk, -1, (top >= thr).astype(int))
    lowmask = np.zeros(n, bool)
    for v, s, e in S._runs(list(raw)):
        if v == 0 and e - s >= w + 2:
            lowmask[s:e] = True
    for v, s, e in S._runs(list(raw)):
        if v == -1 and s > 0 and e < n and lowmask[s - 1] and lowmask[e] and e - s <= 4:
            lowmask[s:e] = True
    seg = {"rise": [], "fall": [], "hstart": [], "hend": [], "spans": []}
    for v, s, e in S._runs(list(np.where(lowmask, 0, 1))):
        if v != 1 or e - s < 8:
            continue
        # the edges of the span. A cursor line (unknown columns) may sit on an edge: the edge is then the
        # middle of those columns; or just outside it, with a few ground columns between the line and
        # the trace: the edge is then where the trace starts
        rise = fall = None
        if s > 0 and lowmask[s - 1]:
            i = s
            while i < e and unk[i]:
                i += 1
            k = i
            while k < e and raw[k] == 0:
                k += 1
            if i == s:
                rise = s - 0.5
            elif i - s <= 3:
                rise = k - 0.5 if k > i else s - 0.5 + (i - s) / 2.0
                s = k if k > i else s
        if e < n and lowmask[e]:
            i = e
            while i > s and unk[i - 1]:
                i -= 1
            k = i
            while k > s and raw[k - 1] == 0:
                k -= 1
            if i == e:
                fall = e - 0.5
            elif e - i <= 3:
                fall = k - 0.5 if k < i else e - 0.5 - (e - i) / 2.0
                e = k if k < i else e
        # floating columns: (a) a bright line between the PWM levels (dashed at the PWM period, so gaps
        # shorter than a period are closed), or (b) the trace does not reach the bus level within a PWM
        # period; an unknown column takes its neighbour's state
        m = e - s
        known = ~unk[s:e]
        fa = np.zeros(m, int)
        last = 1
        for i in range(m):
            if known[i]:
                last = int(mid[s + i] >= MID_BRIGHT)
            fa[i] = last
        runs = S._runs(list(fa))
        for k, (vv, a0, a1) in enumerate(runs):
            if vv == 0 and a1 - a0 <= max(1, w - 1) and 0 < k < len(runs) - 1:
                fa[a0:a1] = 1
        h = max(1, w // 2)
        tp = np.where(known, np.nan_to_num(top[s:e], nan=0.0), np.nan)
        fb = np.zeros(m, int)
        last = 0
        for i in range(m):
            win = tp[max(0, i - h):i + h + 1]
            if ch["hidden"][s + i] or ch["tag"][s + i]:
                last = 0
            elif known[i] and not np.all(np.isnan(win)):
                last = int(np.nanmax(win) < TOP_FLOAT * ch["bus_px"])
            fb[i] = last
        fl = fa | fb
        for _ in range(2):                                  # drop islands shorter than a PWM period
            runs = S._runs(list(fl))
            for k, (vv, a0, a1) in enumerate(runs):
                if a1 - a0 <= w and 0 < k < len(runs) - 1:
                    fl[a0:a1] = 1 - vv
        hr = [(a0, a1) for vv, a0, a1 in S._runs(list(fl)) if vv == 0]
        hstart = hend = None

        def edge(i, float_col):
            """Edge between columns i-1 and i of the span; unknown columns next to it (a cursor line on
            the edge) put it in their middle. None when more than 3 columns are unknown there, or when
            the height of the trace cannot be judged there (channel menu, cursor box) and the floating
            side has no bright line between the PWM levels."""
            a0 = i
            while a0 > 0 and not known[a0 - 1]:
                a0 -= 1
            a1 = i
            while a1 < m and not known[a1]:
                a1 += 1
            if a1 - a0 > 3:
                return None
            fc = min(max(float_col + (a0 - i if float_col < i else a1 - i), 0), m - 1)
            if (ch["hidden"][s + fc] or ch["tag"][s + fc]) and not fa[fc]:
                return None
            return s + (a0 + a1) / 2.0 - 0.5
        if hr:
            h0, h1 = max(hr, key=lambda t: t[1] - t[0])
            if h1 - h0 >= 12 * w:
                hstart = edge(h0, h0 - 1) if h0 > 0 else None
                hend = edge(h1, h1) if h1 < m else None
        seg["spans"].append(dict(rise=rise, fall=fall, hstart=hstart, hend=hend))
        for key, val in (("rise", rise), ("fall", fall), ("hstart", hstart), ("hend", hend)):
            if val is not None:
                seg[key].append(val)
    return seg


# ----------------------------------------------------------------------------- one screenshot

def analyse(path, work, chk):
    fn = os.path.basename(path)
    speed, phase, kind, rep = parse_name(fn)
    im = Image.open(path).convert("RGB")
    raw, ocr = ocr_readouts(im, work)
    rd = checked_readouts(fn, chk) or ocr
    mism = [k for k in ("t_centre_us", "tb_us", "x1_us", "x2_us", "dx_us") if ocr.get(k) is None or abs(ocr[k] - rd[k]) > 1e-6]
    us_px = rd["tb_us"] / PX_DIV

    def col_of(t):
        return XC + (t - rd["t_centre_us"]) / us_px - X0

    def t_of(col):
        return rd["t_centre_us"] + (X0 + col - XC) * us_px
    c1, c2 = col_of(rd["x1_us"]), col_of(rd["x2_us"])
    chans, cur, w, y_rows = digitise2(path, us_px, c1 if 0 <= c1 < X1 - X0 else None, rd["y_cursors"])
    seg = {ch: segments2(c, w) for ch, c in chans.items()}

    periods = np.array([d for ch in (1, 2, 3) for d in np.diff(seg[ch]["rise"])], float)
    T_px = float(np.median(periods)) if len(periods) else np.nan
    good = periods[np.abs(periods - T_px) < 0.1 * T_px] if len(periods) else periods
    T_px = float(np.mean(good)) if len(good) else np.nan
    T_us = T_px * us_px

    # floating periods of each phase on its own edges (what the cursors were placed on):
    # rising = edge Low -> Floating up to the start of High, falling = end of High up to the edge Floating -> Low
    own = []
    for ch in (1, 2, 3):
        for sp in seg[ch]["spans"]:
            if sp["rise"] is not None and sp["hstart"] is not None:
                own.append(dict(kind="rising", phase=ch, start=sp["rise"], end=sp["hstart"]))
            if sp["hend"] is not None and sp["fall"] is not None:
                own.append(dict(kind="falling", phase=ch, start=sp["hend"], end=sp["fall"]))
    # the same commutation instant seen on two phases: one phase starts High where another ends High,
    # and one phase returns to Low where another starts floating
    tol = 0.09 * T_px
    h_pair = [min((y - x for y in seg[c2_]["hend"]), key=abs) * us_px
              for ch in (1, 2, 3) for x in seg[ch]["hstart"] for c2_ in (1, 2, 3)
              if c2_ != ch and seg[c2_]["hend"] and min(abs(y - x) for y in seg[c2_]["hend"]) < tol]
    l_pair = [min((y - x for y in seg[c2_]["rise"]), key=abs) * us_px
              for ch in (1, 2, 3) for x in seg[ch]["fall"] for c2_ in (1, 2, 3)
              if c2_ != ch and seg[c2_]["rise"] and min(abs(y - x) for y in seg[c2_]["rise"]) < tol]
    lag = {}
    for i in (1, 2, 3):
        for j in (1, 2, 3):
            if i != j:
                vals = []
                for ri in seg[i]["rise"]:
                    nxt = [rj for rj in seg[j]["rise"] if rj > ri]
                    if nxt and nxt[0] - ri < 1.05 * T_px:
                        vals.append((nxt[0] - ri) / T_px * 360.0)
                lag[f"{i}{j}"] = vals

    # the cursors: the span of the named phase they sit on, as the program found it
    lo_c, hi_c = min(c1, c2), max(c1, c2)
    match = None
    if kind in "RF":
        cand = [o for o in own if o["phase"] == phase and o["kind"] == KIND[kind]]
        if cand:
            o = min(cand, key=lambda o: abs(o["start"] - lo_c) + abs(o["end"] - hi_c))
            if max(abs(o["start"] - lo_c), abs(o["end"] - hi_c)) < T_px / 12:          # within 30° of both edges
                match = dict(start_col=o["start"], end_col=o["end"], d_start_us=(lo_c - o["start"]) * us_px,
                             d_end_us=(hi_c - o["end"]) * us_px, trace_us=(o["end"] - o["start"]) * us_px)
    else:
        for key in ("rise", "fall", "hstart", "hend"):
            ed = seg[phase][key]
            pr = [(a_, b_) for a_, b_ in zip(ed, ed[1:]) if abs(a_ - lo_c) < 8 and abs(b_ - hi_c) < 8]
            if pr:
                match = dict(start_col=pr[0][0], end_col=pr[0][1], d_start_us=(lo_c - pr[0][0]) * us_px,
                             d_end_us=(hi_c - pr[0][1]) * us_px, trace_us=(pr[0][1] - pr[0][0]) * us_px, edge=key)
                break
    try:
        when = Image.open(path).getexif().get_ifd(0x8769).get(36867)        # DateTimeOriginal
    except Exception:
        when = None
    return dict(
        file=fn, speed_set_rpm=speed, phase=phase, kind=kind, repeat=rep, time=when, ocr=raw, ocr_readouts=ocr,
        readouts=rd, ocr_mismatch=mism, us_per_px=us_px, pwm_cols=w, y_cursor_rows=y_rows,
        period_us=T_us, n_period_samples=int(len(good)), period_samples_us=[float(x * us_px) for x in good],
        speed_rpm=60e6 / (T_us * POLE_PAIRS) if T_us == T_us else None,
        base_rows={str(ch): chans[ch]["base"] for ch in (1, 2, 3)},
        bus_px={str(ch): float(chans[ch]["bus_px"] - chans[ch]["low_level"]) for ch in (1, 2, 3)},
        rise_t_us={str(ch): [float(t_of(x)) for x in seg[ch]["rise"]] for ch in (1, 2, 3)},
        edges={str(ch): {k: [float(x) for x in seg[ch][k]] for k in ("rise", "fall", "hstart", "hend")} for ch in (1, 2, 3)},
        own=[dict(kind=o["kind"], phase=o["phase"], us=float((o["end"] - o["start"]) * us_px), t_us=float(t_of(o["start"]))) for o in own],
        h_pair_us=[float(x) for x in h_pair], l_pair_us=[float(x) for x in l_pair],
        lag_deg={k: [float(x) for x in v] for k, v in lag.items()},
        cursor=dict(x1_col=float(c1), x2_col=float(c2), dx_us=rd["dx_us"], match=match),
    )


# ----------------------------------------------------------------------------- captures and statistics

def same_capture(a, b):
    """Two screenshots of one stopped record: same time base, and every Low -> Floating edge of one that
    lies inside the time window of the other is there too, at the same scope time (within 1.6 px)."""
    if a["speed_set_rpm"] != b["speed_set_rpm"] or a["us_per_px"] != b["us_per_px"]:
        return False
    us_px = a["us_per_px"]
    tol = 1.6 * us_px

    def window(r):                       # scope times of the columns where an edge can be found
        tc = r["readouts"]["t_centre_us"]
        return tc + (X0 + 12 - XC) * us_px, tc + (S.RIGHT_EDGE - 12 - XC) * us_px
    hit = tot = 0
    for p, q in ((a, b), (b, a)):
        lo, hi = window(q)
        for ch in "123":
            for t in p["rise_t_us"][ch]:
                if lo <= t <= hi:
                    tot += 1
                    hit += any(abs(t - u) <= tol for u in q["rise_t_us"][ch])
    return tot >= 4 and hit >= tot - 1


def mean(x):
    x = [v for v in x if v is not None]
    return float(np.mean(x)) if x else None


def sd(x):
    x = [v for v in x if v is not None]
    return float(np.std(x, ddof=1)) if len(x) > 1 else None


def uniq(items, tol):
    """Items (dicts with kind, phase, t_us, us) without the repeats of the same edge seen in another
    screenshot; the repeats are averaged."""
    out = []
    for q in sorted(items, key=lambda q: q["t_us"]):
        for o in out:
            if o["kind"] == q["kind"] and o["phase"] == q["phase"] and abs(o["t_us"] - q["t_us"]) <= tol:
                o["_us"].append(q["us"])
                break
        else:
            out.append(dict(q, _us=[q["us"]]))
    for o in out:
        o["us"] = float(np.mean(o.pop("_us")))
    return out


def summarise(recs):
    recs = sorted(recs, key=lambda r: r["time"] or "")
    caps = []
    for r in recs:
        for c in caps:
            if any(same_capture(r, q) for q in c):
                c.append(r)
                break
        else:
            caps.append([r])
    C = []
    for i, rs in enumerate(caps):
        us_px = rs[0]["us_per_px"]
        tol = 1.6 * us_px
        starts = uniq([dict(kind="rise", phase=int(ch), t_us=t, us=t) for r in rs for ch in "123" for t in r["rise_t_us"][ch]], tol)
        per = []
        for ch in (1, 2, 3):
            ts = sorted(q["us"] for q in starts if q["phase"] == ch)
            per += [b - a for a, b in zip(ts, ts[1:])]
        med = float(np.median(per))
        per = [p for p in per if abs(p - med) < 0.1 * med]
        T = float(np.mean(per))
        # shift of each phase after the one before it, from every pair of neighbouring edges
        ev = sorted((q["us"], q["phase"]) for q in starts)
        lag = {"12": [], "23": [], "31": []}
        for (t0, p0), (t1, p1) in zip(ev, ev[1:]):
            key = f"{p0}{p1}"
            if key in lag and t1 - t0 < 0.6 * T:
                lag[key].append((t1 - t0) / T * 360)
        own = uniq([q for r in rs for q in r["own"]], 3 * us_px)
        for r in rs:
            r["capture"] = i + 1
        C.append(dict(
            capture=i + 1, speed_set=rs[0]["speed_set_rpm"], files=[r["file"] for r in rs], time=rs[0]["time"], time_last=rs[-1]["time"],
            tb_us=rs[0]["readouts"]["tb_us"], us_per_px=us_px,
            t_first_us=min(q["us"] for q in starts), t_last_us=max(q["us"] for q in starts),
            period_us=T, n_periods=len(per), period_samples_us=per, period_sd_us=sd(per), period_min_us=min(per), period_max_us=max(per),
            f_e=1e6 / T, speed=60e6 / (T * POLE_PAIRS),
            lag_deg={k: mean(v) for k, v in lag.items()}, lag_all_deg=[x for v in lag.values() for x in v],
            own=own,
            rising_deg=[q["us"] / T * 360 for q in own if q["kind"] == "rising"],
            falling_deg=[q["us"] / T * 360 for q in own if q["kind"] == "falling"],
            h_pair_us=sorted({round(x, 3) for r in rs for x in r["h_pair_us"]}, key=abs),
            l_pair_us=sorted({round(x, 3) for r in rs for x in r["l_pair_us"]}, key=abs),
        ))
    capT = {c["capture"]: c["period_us"] for c in C}
    readings = []
    for r in recs:
        T = capT[r["capture"]]
        m = r["cursor"]["match"]
        us_px = r["us_per_px"]
        readings.append(dict(
            file=r["file"], speed_set=r["speed_set_rpm"], phase=r["phase"], kind=r["kind"], repeat=r["repeat"], time=r["time"],
            capture=r["capture"], T_us=T, dx_us=r["cursor"]["dx_us"], deg=r["cursor"]["dx_us"] / T * 360,
            trace_us=m["trace_us"] if m else None, trace_deg=(m["trace_us"] / T * 360) if m else None,
            d_start_us=m["d_start_us"] if m else None, d_end_us=m["d_end_us"] if m else None,
            # scope time of the start of the span the cursors sit on: readings with the same value sit on the same span
            span_t_us=(r["readouts"]["t_centre_us"] + (X0 + m["start_col"] - XC) * us_px) if m else None,
        ))
    by = {}
    for sp in sorted({r["speed_set_rpm"] for r in recs}):
        cs = [c for c in C if c["speed_set"] == sp]
        rd = [q for q in readings if q["speed_set"] == sp]
        per = [p for c in cs for p in c["period_samples_us"]]
        Tm = mean([c["period_us"] for c in cs])
        b = dict(speed_set=sp, n_captures=len(cs), n_screens=len(rd), time_first=min(q["time"] for q in rd), time_last=max(q["time"] for q in rd),
                 tb_us=cs[0]["tb_us"], f_e_set=sp * POLE_PAIRS / 60, T_set_us=60e6 / (sp * POLE_PAIRS),
                 T_mean_us=Tm, T_sd_us=sd(per), n_periods=len(per), T_min_us=min(per), T_max_us=max(per),
                 record_ms=(max(c["t_last_us"] for c in cs) - min(c["t_first_us"] for c in cs)) / 1000,
                 f_e_mean=1e6 / Tm, speed_mean=60e6 / (Tm * POLE_PAIRS), speed_err_pct=100 * (60e6 / (Tm * POLE_PAIRS) / sp - 1),
                 speed_min=60e6 / (max(per) * POLE_PAIRS), speed_max=60e6 / (min(per) * POLE_PAIRS),
                 px_deg=360 * cs[0]["us_per_px"] / Tm, px_us=cs[0]["us_per_px"],
                 lag_deg={k: mean([c["lag_deg"][k] for c in cs]) for k in ("12", "23", "31")},
                 lag_min=min(x for c in cs for x in c["lag_all_deg"]), lag_max=max(x for c in cs for x in c["lag_all_deg"]),
                 n_lag=sum(len(c["lag_all_deg"]) for c in cs))
        for kind, key in (("R", "rising"), ("F", "falling")):
            q = [x for x in rd if x["kind"] == kind]
            spans = {(x["phase"], round(x["span_t_us"] / (3 * b["px_us"]))) for x in q if x["span_t_us"] is not None}
            b[f"cursor_{key}"] = dict(
                n=len(q), n_spans=len(spans), us_mean=mean([x["dx_us"] for x in q]), us_sd=sd([x["dx_us"] for x in q]),
                us_min=min(x["dx_us"] for x in q), us_max=max(x["dx_us"] for x in q),
                deg_mean=mean([x["deg"] for x in q]), deg_sd=sd([x["deg"] for x in q]),
                deg_min=min(x["deg"] for x in q), deg_max=max(x["deg"] for x in q),
                by_phase={str(ph): dict(dx_us=[x["dx_us"] for x in sorted(q, key=lambda x: x["repeat"]) if x["phase"] == ph],
                                        trace_us=[x["trace_us"] for x in sorted(q, key=lambda x: x["repeat"]) if x["phase"] == ph],
                                        files=[x["file"] for x in sorted(q, key=lambda x: x["repeat"]) if x["phase"] == ph],
                                        us_mean=mean([x["dx_us"] for x in q if x["phase"] == ph]), us_sd=sd([x["dx_us"] for x in q if x["phase"] == ph]),
                                        deg_mean=mean([x["deg"] for x in q if x["phase"] == ph]), deg_sd=sd([x["deg"] for x in q if x["phase"] == ph]),
                                        trace_us_mean=mean([x["trace_us"] for x in q if x["phase"] == ph]),
                                        trace_deg_mean=mean([x["trace_deg"] for x in q if x["phase"] == ph]))
                          for ph in (1, 2, 3)})
            tr = [x for c in cs for x in c[f"{key}_deg"]]
            b[f"trace_{key}"] = dict(n=len(tr), deg_mean=mean(tr), deg_sd=sd(tr), deg_min=min(tr), deg_max=max(tr), us_mean=mean(tr) / 360 * Tm,
                                     us_sd=sd(tr) / 360 * Tm,
                                     by_phase={str(ph): mean([o["us"] / c["period_us"] * 360 for c in cs for o in c["own"]
                                                              if o["kind"] == key and o["phase"] == ph]) for ph in (1, 2, 3)})
        b["cursor_sum_deg"] = b["cursor_rising"]["deg_mean"] + b["cursor_falling"]["deg_mean"]
        b["cursor_asym_deg"] = b["cursor_rising"]["deg_mean"] - b["cursor_falling"]["deg_mean"]
        b["trace_sum_deg"] = b["trace_rising"]["deg_mean"] + b["trace_falling"]["deg_mean"]
        b["trace_asym_deg"] = b["trace_rising"]["deg_mean"] - b["trace_falling"]["deg_mean"]
        pq = sorted((x for x in rd if x["kind"] == "P"), key=lambda x: x["phase"])
        if pq:
            Tc = [x["dx_us"] for x in pq]
            b["cursor_period"] = dict(dx_us=Tc, us_mean=mean(Tc), us_sd=sd(Tc), f_e=1e6 / mean(Tc), f_e_each=[1e6 / t for t in Tc],
                                      speed=60e6 / (mean(Tc) * POLE_PAIRS),
                                      speed_err_pct=100 * (60e6 / (mean(Tc) * POLE_PAIRS) / sp - 1), speed_each=[60e6 / (t * POLE_PAIRS) for t in Tc],
                                      trace_us=[x["trace_us"] for x in pq], files=[x["file"] for x in pq], phases=[x["phase"] for x in pq])
        by[str(sp)] = b
    dif = [(q["dx_us"] - q["trace_us"], q) for q in readings if q["trace_us"] is not None and q["kind"] in "RF"]
    cvt = dict(n=len(dif), n_readings=sum(1 for q in readings if q["kind"] in "RF"),
               mean_us=mean([d for d, _ in dif]), mean_abs_us=mean([abs(d) for d, _ in dif]), max_abs_us=max(abs(d) for d, _ in dif),
               mean_deg=mean([d / q["T_us"] * 360 for d, q in dif]),
               mean_abs_deg=mean([abs(d) / q["T_us"] * 360 for d, q in dif]), max_abs_deg=max(abs(d) / q["T_us"] * 360 for d, q in dif),
               mean_abs_px=mean([abs(d) / by[str(q["speed_set"])]["px_us"] for d, q in dif]),
               max_abs_px=max(abs(d) / by[str(q["speed_set"])]["px_us"] for d, q in dif),
               n_within_2px=sum(1 for d, q in dif if abs(d) / by[str(q["speed_set"])]["px_us"] <= 2.01))
    hp = [abs(x) for c in C for x in c["h_pair_us"]]
    lp = [abs(x) for c in C for x in c["l_pair_us"]]
    return dict(pole_pairs=POLE_PAIRS, n_screens=len(recs), n_captures=len(C), date=(recs[0]["time"] or "")[:10],
                time_first=recs[0]["time"], time_last=recs[-1]["time"], captures=C, readings=readings, by_speed=by,
                cursor_vs_trace=cvt,
                h_pair=dict(n=len(hp), max_abs_us=max(hp), median_abs_us=float(np.median(hp))),
                l_pair=dict(n=len(lp), max_abs_us=max(lp), median_abs_us=float(np.median(lp))),
                ocr=dict(n=len(recs), n_all_match=sum(1 for r in recs if not r["ocr_mismatch"]),
                         mismatch={r["file"]: r["ocr_mismatch"] for r in recs if r["ocr_mismatch"]}))


def main(argv):
    src = argv[1] if len(argv) > 1 else DEFAULT_DIR
    out = argv[2] if len(argv) > 2 else DEFAULT_OUT
    files = sorted(f for f in glob.glob(os.path.join(src, "*.png")) if parse_name(os.path.basename(f)))
    chk = {}
    if os.path.isfile(CHECKED_JSON):
        with open(CHECKED_JSON, encoding="utf-8") as fh:
            chk = json.load(fh)["readouts"]
    work = tempfile.mkdtemp(prefix="lab23_ocr_")
    recs = []
    nan = float("nan")
    for f in files:
        r = analyse(f, work, chk)
        recs.append(r)
        m = r["cursor"]["match"]
        print(f"{r['file']:15s} T {r['period_us']:7.1f} us ({r['n_period_samples']})  dx {r['cursor']['dx_us']:7.1f}  "
              f"trace {m['trace_us'] if m else nan:7.1f}  d {m['d_start_us'] if m else nan:+6.1f} {m['d_end_us'] if m else nan:+6.1f}  "
              f"ocr {'ok' if not r['ocr_mismatch'] else r['ocr_mismatch']}")
    res = summarise(recs)
    res["source"] = os.path.relpath(src, ROOT)
    res["records"] = recs
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    for c in res["captures"]:
        print(f"capture {c['capture']} {c['speed_set']} rpm {c['time'][11:]}–{c['time_last'][11:]}  {len(c['files'])} screenshots  "
              f"T {c['period_us']:.1f} ± {c['period_sd_us']:.1f} us ({c['n_periods']} periods, {c['period_min_us']:.0f}–{c['period_max_us']:.0f})  "
              f"n {c['speed']:.0f} rpm  lags {[round(c['lag_deg'][k], 1) for k in ('12', '23', '31')]}")
    for s, b in res["by_speed"].items():
        cr, cf, tr, tf = b["cursor_rising"], b["cursor_falling"], b["trace_rising"], b["trace_falling"]
        print(f"{s}: n {b['speed_mean']:.0f} rpm ({b['speed_err_pct']:+.1f}%)  "
              f"cursor t_r {cr['us_mean']:.0f} ± {cr['us_sd']:.0f} us = {cr['deg_mean']:.1f} ± {cr['deg_sd']:.1f}° on {cr['n_spans']} periods, "
              f"t_f {cf['us_mean']:.0f} ± {cf['us_sd']:.0f} us = {cf['deg_mean']:.1f} ± {cf['deg_sd']:.1f}° on {cf['n_spans']}  |  "
              f"program t_r {tr['deg_mean']:.1f} ± {tr['deg_sd']:.1f}° ({tr['n']})  t_f {tf['deg_mean']:.1f} ± {tf['deg_sd']:.1f}° ({tf['n']})")
        if "cursor_period" in b:
            cp = b["cursor_period"]
            print(f"      period cursors {cp['dx_us']} us (program {cp['trace_us']}): n {[round(x) for x in cp['speed_each']]} rpm, mean {cp['speed']:.0f} ({cp['speed_err_pct']:+.1f}%)")
    print("cursor vs program", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in res["cursor_vs_trace"].items()})
    print("High edges of two phases", res["h_pair"], "Low edges", res["l_pair"])
    print("OCR", res["ocr"])
    print("written", out)


if __name__ == "__main__":
    main(sys.argv)

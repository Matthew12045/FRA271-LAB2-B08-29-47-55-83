#!/usr/bin/env python3
"""Build the Lab 2.1 (Brushed DC Motor) report, Lab2_1_DC_Motor_Report_B16.docx.

    python3 "report generation scripts/build_lab21_report.py" [--out FILE] [--author "..."]...

Python 3 standard library only. Inputs:
    Figures/lab21_report/*.png                figures (Scripts/lab21_report_data.m, lab21_diagrams.py)
    Figures/lab21_report/lab21_results.json   every measured number printed in the text
    report generation scripts/Report+Format.docx   the course template

Regenerate everything from the recordings:
    cd Scripts && matlab -batch "lab21_report_data"
    python3 "report generation scripts/lab21_diagrams.py"
    python3 "report generation scripts/build_lab21_report.py"

The text follows the template headings of every experiment (จุดประสงค์ ... อ้างอิง). Numbers are
formatted from the JSON, so the text stays in step with the figures. Only the recordings of
21 to 22 Nov ("round 2") are used; the one exception is the stall set of 18 Nov, the only stall
recording there is (user's decisions of 23 Nov). Figures and tables that do not
fit under the text above them change places with neighbouring text (lab21_layout.settle). The lab
manual caps the whole Lab 2 report (three actuators) at 45 pages without cover and appendix.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab21_docx import (Doc, blank, body, h_exp, h_lab, h_sec, p, plain, rich, run, write_docx)  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG_DIR = os.path.join(ROOT, "Figures", "lab21_report")


def sallen_key_numbers():
    """Simscape Sallen-Key circuit against the digital filter over the duty-step window of Fig 16
    (Scripts/sallen_key_check.m writes the JSON)."""
    with open(os.path.join(FIG_DIR, "sallen_key_check.json"), encoding="utf-8") as fh:
        d = json.load(fh)
    step = d["results"]["simscapeVsDigital"]["step"]
    return {"rms": step["rms"], "max": step["max"], "lag": d["results"]["lagMs"]}


def sallen_key_split():
    """Fig ก.3: drawing of the model above the comparison panels (compose_appendix_figures.py)."""
    from compose_appendix_figures import sallen_key_split as compose
    return os.path.basename(compose(FIG_DIR))
TEMPLATE = os.path.join(HERE, "Report+Format.docx")
OUT = os.path.join(ROOT, "Lab2_1_DC_Motor_Report_B16.docx")

AUTHORS = ["นาย/นางสาว xxx xxx 673405000xx"] * 3      # the template's placeholder lines; real names with --author

# Datasheet values used for comparison (sources in the reference lists).
DS = {
    "wcs_mv_per_a_33": 26.9, "wcs_v0_33": 1.732, "wcs_noise_mvpp": 7.5, "wcs_bw_khz": 23,
    "hg37_noload_rpm": 87, "hg37_noload_a": 0.075, "hg37_stall_nm": 0.98, "hg37_stall_a": 1.2,
    "stepper_theory_rpm": 120, "stepper_meas_rpm": 120.007, "stepper_sd_rpm": 0.007,   # Lab 2.2, full step 400 Hz, 5 trials
}
URL = {
    "wcs": "https://www.winson.com.tw/uploads/images/WCS1700.pdf",
    "wcs_an": "https://www.winson.com.tw/uploads/images/WCS%20Application%20note.pdf",
    "mdd20a": "https://www.cytron.io/p-20amp-6v-30v-dc-motor-driver-2-channels",
    "mdd10a": "https://www.farnell.com/datasheets/4726000.pdf",
    "amt": "https://www.sameskydevices.com/product/resource/amt10-v.pdf",
    "hg37": "https://www.nidec-components.com/e/catalog/dc-geared-motor/hg37.pdf",
}
REF = {
    "wcs": f"Winson Semiconductor Corp. WCS1700 Hall Effect Base Linear Current Sensor (Datasheet). {URL['wcs']}",
    "wcs_an": f"Winson Semiconductor Corp. WCS Series Current Sensor Application Note. {URL['wcs_an']}",
    "mdd20a": f"Cytron Technologies. MDD20A 20Amp 6V-30V DC Motor Driver 2 Channels (Product page). {URL['mdd20a']}",
    "mdd10a": f"Cytron Technologies. MDD10A Dual Channel 10A DC Motor Driver User's Manual (ไดรเวอร์ตระกูลเดียวกัน ใช้สัญญาณ PWM และ DIR แบบเดียวกัน). {URL['mdd10a']}",
    "amt": f"Same Sky (CUI Devices). AMT10-V Series Modular Incremental Encoder (Datasheet). {URL['amt']}",
    "hg37": f"Nidec Components. DC Geared Motor HG37 Series (Catalog). {URL['hg37']}",
    "lec11": "เอกสารประกอบการสอนรายวิชา FRA271 Lecture 11: Actuator 01 (2026)",
    "lec45": "เอกสารประกอบการสอนรายวิชา FRA271 Lecture 4: Signal Filtering และ Lecture 5: Filter Design (2026)",
    "repo": "คู่มือและไฟล์ FRA271 LAB 2. https://github.com/MINIFI2548/FRA271_LAB2_ACTUATOR_FRAB12",
}
G = 9.80665
NB = " "            # no-break space: keeps a short formula or a number and its unit on one line

# Order of appearance; the text refers to figures, tables and equations through these.
FIG_ORDER = ["chain", "cal", "model", "stall", "kt", "curve", "stduty", "speed", "current", "eff",
             "hb", "wave", "modes", "fft", "bode", "filt"]
FIG = {k: f"รูปที่ {i + 1}" for i, k in enumerate(FIG_ORDER)}
FIG.update({"sim": "รูปที่ ก.1", "sched": "รูปที่ ก.2", "sk": "รูปที่ ก.3"})
FIG.update({k: f"รูปที่ ข.{i + 1}" for i, k in enumerate(["rkb", "opt", "pwm", "msp", "mrip", "fftline", "rep", "rounds"])})
TAB = {k: f"ตารางที่ {i + 1}" for i, k in enumerate(["cal", "modes", "pros"])}
TAB.update({"exp": "ตารางที่ ก.1", "code": "ตารางที่ ก.2", "check": "ตารางที่ ข.1", "duty": "ตารางที่ ข.2", "motor": "ตารางที่ ข.3"})
EQ = {k: i + 1 for i, k in enumerate(["sens", "tk", "dyn", "ss", "ends", "lines", "power", "eta", "meas", "pwm", "vbar", "ripple",
                                      "fft", "hs", "diff"])}


def f(x, d=2):
    """Number with d decimals and a real minus sign."""
    s = f"{abs(x):.{d}f}"
    return ("−" if x < 0 and float(s) != 0 else "") + s


def thousands(x):
    return f"{x:,.0f}"


def rpm(w):
    return w * 60 / (2 * math.pi)


def gcm(t):
    """N·m to g·cm (1 N·m = 10197.16 g·cm), the torque unit of the Lecture 11 chart."""
    return t / 9.80665e-5


def load_results():
    with open(os.path.join(FIG_DIR, "lab21_results.json"), encoding="utf-8") as fh:
        return json.load(fh)


def noload_r2_current(freq, duty):
    """Median no-load current of round 2 at one PWM frequency and duty (A)."""
    with open(os.path.join(ROOT, "Figures", "round2", "noload_bipolar", "round2_noload_summary.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if float(row["freqHz"]) == freq and float(row["duty"]) == duty:
                return float(row["current"])
    raise KeyError((freq, duty))


def bipolar(mode, freq, duty, key):
    with open(os.path.join(ROOT, "Figures", "round2", "noload_bipolar", "round2_bipolar_summary.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["mode"] == mode and float(row["freqHz"]) == freq and float(row["duty"]) == duty:
                return float(row[key])
    raise KeyError((mode, freq, duty, key))


def rl_ripple(hz, duty, r, l, hi=12.0, lo=0.0, n=4000):
    """Standard deviation and RMS (A) of the periodic current of an R-L winding driven by a square wave:
    hi for the fraction `duty` of the PWM period and lo for the rest (Sign-Magnitude with brake: 12 V / 0;
    Locked Anti-Phase: +12 V / -12 V). The back-EMF is constant within a period, so it moves the mean only."""
    T, tau = 1.0 / hz, l / r
    a, b = math.exp(-duty * T / tau), math.exp(-(1 - duty) * T / tau)
    ih, il = hi / r, lo / r
    i1 = (il + (ih - ih * a - il) * b) / (1 - a * b)         # current at the start of the on-time
    i2 = ih + (i1 - ih) * a                                    # and at its end
    t = [(k + 0.5) * T / n for k in range(n)]
    i = [ih + (i1 - ih) * math.exp(-x / tau) if x < duty * T else il + (i2 - il) * math.exp(-(x - duty * T) / tau) for x in t]
    mean = sum(i) / n
    ms = sum(x * x for x in i) / n
    return math.sqrt(max(ms - mean * mean, 0.0)), math.sqrt(ms)


def r_squared(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    icpt = my - slope * mx
    return 1 - sum((b - (slope * a + icpt)) ** 2 for a, b in zip(x, y)) / sum((b - my) ** 2 for b in y)


def at(table, key, where, value):
    """table: dict of parallel lists; the entry of column `key` in the row where table[where] == value."""
    return table[key][table[where].index(value)]


# =============================================================================================
def build(doc, R, cover_p0, authors):
    def fig(key, name, title, width_in=6.0):
        label = doc.figure(name, title, width_in=width_in)
        assert label == FIG[key], (key, label, FIG[key])

    def tab(key, title, headers, rows, widths, aligns=None):
        label = doc.table(title, headers, rows, widths, aligns)
        assert label == TAB[key], (key, label, TAB[key])

    def eq(key, expr):
        assert doc.eq(expr) == EQ[key], key

    def refs(items):
        for t in items:
            doc.add(plain(t, jc="left"))

    cal2, cal_s = R["calibration"]["round2"], R["calibration"]["stall"]      # 21 Nov; 19 Nov (stall set only)
    n21 = R["calibration"]["nov21"]
    mv2 = cal2["mVperA"]
    v0_2 = cal2["adc0"] * 3.3 / 4095
    ds2 = 2 * DS["wcs_mv_per_a_33"]
    cal_diff = 100 * (cal2["countsPerA"] / cal_s["countsPerA"] - 1)
    m2 = R["model"]["round2"]
    st, kt = R["stall"], R["kt"]
    c2 = R["curve"]["round2"]
    o2, ocf = R["optimum"], R["optimumConstantFriction"]
    nl2, ln2 = R["noload"]["round2"], R["noload"]["line2"]
    sm2, lap2 = R["modes"]["sm2"], R["modes"]["lap2"]
    eff, rep, fl, fft = R["efficiency"], R["repeat"], R["filter"], R["fft"]["sm"]
    eb, sp100 = eff["byDuty"], R["noload"]["spread100"]
    el, mech, dsets = R["electrical"], R["mechanical"], R["dataSets"]
    bd, low = st["byDuty"], st["lowDutyGrams"]
    pmax = R["curve"]["pMax"]
    kb = m2["Kb"]
    arm = st["armMm"] / 1000
    grams_of = lambda tau: tau / (G * arm) * 1000          # scale reading that a torque gives (g)
    def filter_db(hz):
        """Designed gain of the digital low-pass filter at a frequency (dB)."""
        z = complex(math.cos(2 * math.pi * hz / 1000), -math.sin(2 * math.pi * hz / 1000))      # z^-1 at 1 kHz sampling
        num = fl["b"][0] + fl["b"][1] * z + fl["b"][2] * z * z
        den = fl["a"][0] + fl["a"][1] * z + fl["a"][2] * z * z
        return 20 * math.log10(abs(num / den))
    slope_th = 12 / (100 * m2["Kb"])
    dead_th = 100 * m2["R"] * at(nl2, "current", "duty", 50) / 12
    i_stall_cold = m2["stallCurrent12V"]
    p_stall = c2["iS"] ** 2 * st["R"]
    sp50 = [at(sm2, "speed50", "freqHz", x) for x in (50, 200, 500, 2000, 5000, 10000)]
    rip_cut = 100 * (1 - fl["filteredSD"] / fl["rawSD"])
    wv, spt = R["wave"], R["speedTorque"]
    b50, b100 = R["noload"]["byFreq50"], R["noload"]["byFreq100"]
    # the model of Lecture 11 with the measured constants: B from the no-load point (B w_NL = K_m i_NL)
    b_visc = kt["Kt"] * c2["iNL"] / c2["wNL"]
    den = lambda r: b_visc * r + kt["Kt"] * m2["Kb"]            # BR + K_m K_b
    slope_ideal = st["R"] / den(st["R"])                        # R / (BR + K_m K_b) with the resistance at stall, (rad/s)/(N m)
    w_nl_model = kt["Kt"] * 12 / den(m2["R"])                   # no-load speed at 12 V (rad/s)
    t_st_model = kt["Kt"] * 12 / st["R"]                        # stall torque at 12 V with the resistance at stall (N m)
    slope_pwm = kt["Kt"] * 0.12 / den(m2["R"])                  # no-load speed per 1 % duty (rad/s)
    sp = lambda hz, d: (spt["wNL"][spt["freqHz"].index(hz)][spt["duty"].index(d)]
                        / spt["tS"][spt["freqHz"].index(hz)][spt["duty"].index(d)])     # slope of the line at one PWM frequency and duty
    sp_hz = (200, 2000, 20000)
    assert spt["wNL"][spt["freqHz"].index(2000)][spt["duty"].index(20)] < 1.0, "the text says the motor does not turn at 2 kHz, 20 % duty"
    sp_list = lambda d: "{} {} และ {}".format(*[thousands(sp(hz, d)) for hz in sp_hz])
    ripple = lambda hz, lap=False: (2 if lap else 1) * 12 * 0.25 / (el["LmH"] / 1000 * hz)     # peak-to-peak current ripple at D = 50 % (A)

    def eta_at(freq, duty):
        """Peak efficiency of the characteristic at one PWM frequency and duty (%)."""
        return eff["eta"][eff["freqHz"].index(freq) * len(eff["duty"]) + eff["duty"].index(duty)]

    def eta_range(duty):
        """Lowest and highest of those over the PWM frequencies, as text with the frequency."""
        hz = lambda x: f"{x / 1000:g} kHz" if x >= 1000 else f"{x:g} Hz"
        v = [(eta_at(fr, duty), fr) for fr in eff["freqHz"]]
        return f"{f(min(v)[0], 1)}% ที่ {hz(min(v)[1])} ถึง {f(max(v)[0], 1)}% ที่ {hz(max(v)[1])}"
    def sd_rl(hz, duty):
        """Current ripple (SD, A) of Sign-Magnitude with brake from the R-L model (R and L of the report)."""
        return rl_ripple(hz, duty / 100, m2["R"], el["LmH"] / 1000)[0]

    def eta_rl(freq, duty):
        """Peak efficiency (%) when the input power also carries the ripple's copper loss R*sd^2:
        mean(v i) = D Vdd i_mean + R sd^2 (Eq. 3 averaged over a PWM period). Same straight-line
        characteristic as F10 (no-load point of this frequency and duty, stall current of this duty)."""
        i_nl = noload_r2_current(freq, duty)
        i_st = (st["at100"]["current"][st["at100"]["freqHz"].index(freq)] if duty == 100
                else at(bd, "current", "duty", duty))
        extra = m2["R"] * sd_rl(freq, duty) ** 2 / (duty / 100 * 12) if duty < 100 else 0.0   # as a current (A)
        xs = [k / 4000 for k in range(1, 4000)]
        peak = lambda e: max(x * (1 - x) / (i_nl + e + (i_st - i_nl) * x) for x in xs)
        return eta_at(freq, duty) * peak(extra) / peak(0.0)

    p_in_200 = 0.5 * 12 * math.sqrt(noload_r2_current(200, 50) * at(bd, "current", "duty", 50))   # D Vdd i at the peak, 200 Hz, 50 %
    drop20k = ([100 * (1 - at(b50, "speed2", "freqHz", 20000) / at(b50, "speed2", "freqHz", x)) for x in (200, 500, 1000, 2000, 5000, 10000)]
               + [100 * (1 - at(sm2, "speed50", "freqHz", 20000) / at(sm2, "speed50", "freqHz", x)) for x in (200, 500, 2000, 5000, 10000)])
    eff_spread = [hi - lo for d, lo, hi in zip(eb["duty"], eb["etaMin"], eb["etaMax"]) if d >= 30]
    run_i = [c for d, c in zip(nl2["duty"], nl2["current"]) if d >= 30]
    lap_vs_sm_100 = [100 * (a / b - 1) for a, b in zip(lap2["speed100"], sm2["speed100"])]
    ratio0 = [at(lap2, "currentRipple0", "freqHz", x) / at(sm2, "currentRipple50", "freqHz", x) for x in (5, 10, 50, 200, 500)]
    ratio50 = [at(lap2, "currentRipple50", "freqHz", x) / at(sm2, "currentRipple50", "freqHz", x) for x in (5, 10, 50, 200)]
    shaft_hz = [x for x in fft["shaft"] if x is not None]
    shaft_hi = [a for pw, a in zip(fft["pwm"], fft["shaftLine"]) if pw >= 50 and a is not None]
    zero_span = max(st["zeroByFreq"]["zeroCount"]) - min(st["zeroByFreq"]["zeroCount"])
    zero_span_a = zero_span / cal_s["countsPerA"]
    ax = lambda label: label.replace(".", ".‍")      # appendix label in running text: no line break after "ข."
    start = R["noload"]["start2"]
    assert sorted(set(start["duty"])) == [15, 20, 25], start

    def start_at(d):
        """PWM frequencies at which the motor starts to turn at duty d, as text."""
        k = [i for i, x in enumerate(start["duty"]) if x == d]
        fr = [start["freqHz"][i] for i in k]
        hz = lambda x: f"{x / 1000:g} kHz" if x >= 1000 else f"{x:g} Hz"
        if len(k) > 1 and k == list(range(k[0], k[-1] + 1)):
            if fr[-1] < 1000:
                return f"{fr[0]:g} – {fr[-1]:g} Hz"
            return f"{fr[0] / 1000:g} – {fr[-1] / 1000:g} kHz" if fr[0] >= 1000 else f"{hz(fr[0])} – {hz(fr[-1])}"
        return " และ ".join(hz(x) for x in fr)

    # ------------------------------------------------------------------ cover
    doc.add(cover_p0, blank())
    doc.add(p(run("LAB 2: Actuators (Lab 2.1: DC Motor)", bold=True), jc="left"))
    doc.add(p(run("Name", bold=True), before=240, jc="left"))
    for a in authors:
        doc.add(p(run(a), jc="left", num_id=Doc.BULLET))
    doc.add(p(run("Objectives", bold=True), before=240, jc="left"))
    for t in [
        "เพื่อศึกษาหลักการทำงานของ Brushed DC Motor สมการที่ใช้สร้าง Motor Characteristic Curve และวิธีวัดค่าคงที่ของมอเตอร์ ($R$, K_{b}, K_{m}) และ Stall Torque จากมอเตอร์บนชุดทดลอง MotorXplorer",
        "เพื่อแสดงขั้นตอน Signal Conditioning สำหรับการอ่านค่ากระแสไฟฟ้าจาก Hall Current Sensor WCS1700 และประเมินความแม่นยำของการวัด",
        "เพื่อวิเคราะห์ผลของ Duty Cycle และความถี่ PWM ต่อความเร็ว กระแสไฟฟ้า และประสิทธิภาพของมอเตอร์",
        "เพื่ออธิบายหลักการของ H-Bridge และเปรียบเทียบข้อดี-ข้อเสียของการขับแบบ Sign-Magnitude กับ Locked Anti-Phase ผ่าน Motor Driver Cytron MDD20A จากผลการทดลอง",
        "เพื่อวิเคราะห์สัญญาณความเร็วรอบด้วย FFT ออกแบบและสร้าง Low-Pass Filter และตรวจสอบผลของการกรองด้วย Bode Plot",
        "เพื่อออกแบบการทดลองตามหลักวิทยาศาสตร์ มีการทำซ้ำ และตรวจสอบผลกับทฤษฎีและ Datasheet ของอุปกรณ์",
    ]:
        doc.add(p(rich(t), num_id=Doc.BULLET))

    doc.add(h_lab("LAB 2.1: DC Motor", page_break=True))

    # ==========================================================================================
    # EXPERIMENT 1  signal conditioning of the current reading
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 1 Signal Conditioning สำหรับการอ่านค่ากระแสไฟฟ้าจาก WCS1700"))
    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่อหาความสัมพันธ์ระหว่างค่า ADC ที่ขา PA1 กับกระแสที่ไหลผ่าน Hall Current Sensor WCS1700 และสร้างสมการแปลงค่า ADC เป็นกระแส (A)",
        "เพื่อแสดงขั้นตอน Signal Conditioning ได้แก่ การ Calibrate การชดเชยค่าศูนย์ (Zero Offset) และการกรองสัญญาณรบกวน",
        "เพื่อประเมินความแม่นยำและความสามารถในการทำซ้ำของการวัดกระแส โดยเปรียบเทียบกับ Datasheet",
    ])
    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        f"ถ้า WCS1700 เป็น Hall Effect Current Sensor แบบเชิงเส้นตาม Datasheet ค่า ADC จะแปรผันตรงกับกระแส (R^{{2}} ≥ 0.999) ด้วยความไวประมาณ "
        f"{f(DS['wcs_mv_per_a_33'], 1)} mV/A ต่อการร้อยสายผ่านรู 1 ครั้งที่ไฟเลี้ยง 3.3 V และมีแรงดันที่กระแสศูนย์ประมาณ {f(DS['wcs_v0_33'], 2)} V "
        f"({thousands(DS['wcs_v0_33'] / 3.3 * 4095)} counts) ค่าศูนย์จะเลื่อนตามอุณหภูมิและเวลา จึงต้องวัดใหม่ในทุกการบันทึก"))
    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["กระแสที่ไหลผ่านเซนเซอร์ 0 – 6 A ครั้งละ 1 A (21 พ.ย. 2569)"]),
        ("ตัวแปรตาม:", ["ค่า ADC 12 บิตที่ขา PA1 (counts)"]),
        ("ตัวแปรควบคุม:", ["ไฟเลี้ยงเซนเซอร์ 3.3 V ตำแหน่งของสายที่ร้อยผ่านเซนเซอร์ อัตราการสุ่มตัวอย่าง 1 kHz และเวลาบันทึกจุดละ 10 วินาที"]),
    ])
    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        f"WCS1700 เป็น Hall Effect Current Sensor แบบ Open Loop กระแสในสายที่ร้อยผ่านรูของเซนเซอร์สร้างสนามแม่เหล็กซึ่ง Hall Element แปลงเป็นแรงดันขาออก "
        f"แล้ว ADC 12 บิต (อ้างอิง 3.3 V) แปลงเป็นค่า $ADC = kI + ADC_{{0}}$ ตามสมการที่ {EQ['sens']} เมื่อ V_{{0}} คือแรงดันที่กระแสศูนย์ (ประมาณครึ่งหนึ่งของไฟเลี้ยง) "
        f"$S$ คือความไวเมื่อร้อยสายผ่านรู 1 ครั้ง และ $N$ คือจำนวนครั้งที่ร้อยสายผ่านรู Datasheet ระบุ $S$ = {f(DS['wcs_mv_per_a_33'], 1)} mV/A และ V_{{0}} = {f(DS['wcs_v0_33'], 3)} V "
        "ที่ไฟเลี้ยง 3.3 V โดยความไวเปลี่ยนตามแรงดันไฟเลี้ยง (ประมาณ 0.8% ต่อ 10 mV) และอุณหภูมิ (ประมาณ −2% ต่อ 10 °C) จึงต้อง Calibrate กับชุดทดลองจริง "
        f"การทำ Signal Conditioning มี 3 ขั้นตอน ({FIG['chain']}) คือ (1) Calibration หา $k$ และ ADC_{{0}} ด้วย Least Squares (2) ชดเชยค่าศูนย์ด้วยค่าเฉลี่ยขณะมอเตอร์ยังไม่ทำงาน"
        "ของการบันทึกนั้น และ (3) ลด Ripple จาก PWM ด้วย Low-Pass Filter (การทดลองที่ 5) หรือเฉลี่ยตลอดช่วงที่เป็นจำนวนเต็มของคาบ PWM"))
    eq("sens", r"V_{out} = V_{0} + N S I \comma I = \frac{ADC − ADC_{0}}{k}")
    fig("chain", "D2_current_signal_chain.png", "ขั้นตอน Signal Conditioning สำหรับการอ่านค่ากระแสไฟฟ้าจาก WCS1700", 6.4)
    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        "ป้อนกระแสอ้างอิงด้วย DC Power Supply โดยลัดวงจรขั้วขาออกผ่านสายที่ร้อยผ่านรูของ WCS1700 ตั้งแรงดัน 3 V แล้วปรับ Current Limit ให้แหล่งจ่ายทำงานในโหมดกระแสคงที่ "
        "(Constant Current) และอ่านค่ากระแสจากหน้าจอของแหล่งจ่าย",
        "บันทึกค่า ADC ของขา PA1 จุดละ 10 วินาทีที่ 0 – 6 A ครั้งละ 1 A (21 พ.ย. ก่อนเริ่มเก็บข้อมูล) แล้ว Fit เส้นตรงด้วย Least Squares",
        "ในทุกการทดลองเว้น 2 วินาทีแรกไม่จ่ายไฟให้มอเตอร์ ใช้ค่าเฉลี่ยช่วง 0.5 – 1.9 วินาทีเป็นค่าศูนย์ของการบันทึกนั้น แล้วกรองด้วย Low-Pass Filter",
    ])
    doc.add(h_sec("ผลการทดลอง"))
    fig("cal", "F11_current_signal_conditioning.png",
        "ผลการ Calibrate และ Signal Conditioning ของกระแส (a) ค่า ADC เทียบกับกระแสอ้างอิง (b) ค่าคลาดเคลื่อนหลังแปลงค่า (c) การชดเชยค่าศูนย์และการกรอง", 5.0)
    doc.add(body(
        f"ค่า ADC เพิ่มเป็นเส้นตรงตามกระแส ({FIG['cal']}(a)) ได้ $ADC = {f(cal2['countsPerA'], 3)}I + {f(cal2['adc0'], 2)}$ "
        f"(R^{{2}} = {f(cal2['R2'], 5)}) ค่าคลาดเคลื่อนหลังแปลงค่ามี RMS {f(cal2['rmsmA'], 0)} mA สูงสุด {f(n21['maxResidualmA'], 0)} mA ({FIG['cal']}(b)) "
        f"และมีสัญญาณรบกวน {f(n21['sdCounts'], 2)} counts ({f(n21['sdmA'], 1)} mA) ค่าที่ได้เทียบกับ Datasheet แสดงใน{TAB['cal']} {FIG['cal']}(c) แสดงขั้นตอนที่ 2 และ 3 "
        f"ที่ความถี่ PWM 100 Hz เมื่อลบค่าศูนย์และกรองแล้วจะได้กระแสเฉลี่ยของแต่ละ Duty ({f(noload_r2_current(100, 5), 2)} A ที่ 5% และ {f(noload_r2_current(100, 10), 2)} A ที่ 10%)"))
    tab("cal", "ผลการ Calibrate ค่า ADC กับกระแสอ้างอิงจาก DC Power Supply เทียบกับ Datasheet ของ WCS1700",
        ["รายการ", "ค่าที่วัดได้ (21 พ.ย.)", "Datasheet ($N = 2$, 3.3 V)"],
        [["ความชัน $k$ (counts/A)", f(cal2["countsPerA"], 2), f(ds2 * 4095 / 3300, 1)],
         ["ความไว (mV/A)", f(mv2, 1), f(ds2, 1)],
         ["แรงดันที่กระแสศูนย์ (V)", f(v0_2, 3), f(DS["wcs_v0_33"], 3)],
         ["$R^{2}$ และค่าคลาดเคลื่อนสูงสุด", f"{f(cal2['R2'], 5)}, {f(n21['maxResidualmA'], 0)} mA", "–"]],
        [3400, 3100, 3246], ["left", "center", "center"])
    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        f"ค่า ADC ของ WCS1700 แปรผันตรงกับกระแสตามสมมติฐาน สมการแปลงค่าคือ $I = (ADC − {f(cal2['adc0'], 2)})/{f(cal2['countsPerA'], 3)}$ "
        f"ในช่วง 0 – 6 A ค่าเฉลี่ย 10 วินาทีเบี่ยงเบนจากเส้นตรงไม่เกิน {f(n21['maxResidualmA'], 0)} mA แต่ความแม่นยำของการวัดจริงขึ้นกับการชดเชยค่าศูนย์ของแต่ละการบันทึก "
        f"และความไม่แน่นอนของความชันประมาณ {f(cal_diff, 0)}%"))
    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"ความไวที่วัดได้ต่างจาก $2 ×{f(DS['wcs_mv_per_a_33'], 1)} = {f(ds2, 1)}${NB}mV/A เพียง +{f(100 * (mv2 / ds2 - 1), 1)}% "
        "จึงสอดคล้องกับการร้อยสายผ่านรู 2 ครั้ง ($N = 2$ ซึ่งอนุมานจากความไวที่วัดได้) ที่ไฟเลี้ยง 3.3 V การ Calibrate ก่อนหน้าเมื่อวันที่ 19 พ.ย. "
        f"(ใช้แปลงกระแสของชุด Stall ในการทดลองที่ 2 เท่านั้น) ให้ความชัน {f(cal_s['countsPerA'], 2)} counts/A ต่ำกว่า {f(cal_diff, 1)}% "
        "ความไวจึงเปลี่ยนได้ในระดับนี้ระหว่างวัน ซึ่งเป็นไปได้จากแรงดันไฟเลี้ยงและอุณหภูมิ จึงควร Calibrate ใกล้เวลาที่เก็บข้อมูล "
        f"ค่าที่กระแสศูนย์ไม่คงที่ (2,119{NB}–{NB}2,142 counts ระหว่างการบันทึก เทียบเท่า 0.3 A) และเลื่อนลงประมาณ 0.1 – 0.2 A หลังมีกระแสสูงไหลผ่าน "
        "การชดเชยค่าศูนย์ในทุกการบันทึกจึงจำเป็น ส่วนความแม่นยำสัมบูรณ์จำกัดด้วยค่ากระแสบนหน้าจอแหล่งจ่าย"))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "ควร Calibrate ก่อนเก็บข้อมูลทุกครั้ง บันทึกไฟล์ที่กระแส 0 A ทั้งก่อนและหลังแต่ละชุด และใช้ Multimeter ต่ออนุกรมเป็นค่าอ้างอิง",
    ])
    doc.add(h_sec("อ้างอิง"))
    refs([REF["wcs"], REF["wcs_an"]])

    # ==========================================================================================
    # EXPERIMENT 2  motor constants, stall torque, characteristic curves
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 2 ค่าคงที่ของมอเตอร์ Stall Torque และ Motor Characteristic Curve"))
    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่อวัดความต้านทานขดลวด $R$, Back-EMF Constant K_{b} และ Torque Constant K_{m} (N·m/A) ของ DC Motor บนชุดทดลอง",
        "เพื่อวัด Stall Torque ที่ Duty Cycle ต่าง ๆ และสร้าง Motor Characteristic Curve (Speed, Current, Power และ Efficiency เทียบกับ Torque) ที่ 12 V",
        "เพื่อหาจุดทำงานที่ให้ประสิทธิภาพสูงสุดที่ 12 V และอธิบายความสัมพันธ์ระหว่าง Speed กับ Torque ที่แรงดัน (PWM) ต่าง ๆ",
    ])
    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        "ถ้ามอเตอร์เป็นไปตามแบบจำลองในเอกสารประกอบการสอน กระแสขณะโรเตอร์หยุดนิ่งจะแปรผันตรงกับแรงดัน ($i_{ST} = v_{in}/R$) Back-EMF แปรผันตรงกับความเร็ว "
        "และ Stall Torque แปรผันตรงกับกระแส ($τ = K_{m}i$) โดย K_{m} (N·m/A) เท่ากับ K_{b} (V·s/rad) ตามหลักการอนุรักษ์พลังงาน ความเร็วและกระแสเป็นเส้นตรงของแรงบิดโหลด "
        "กำลังขาออกสูงสุดเท่ากับ $τ_{ST}ω_{NL}/4$ ที่ครึ่งหนึ่งของ Stall Torque และเมื่อลดแรงดันด้วย PWM เส้น Speed–Torque จะเลื่อนขนานลงตาม Duty Cycle "
        f"นอกจากนี้ถ้ามอเตอร์ตรงกับสเปกในคู่มือ (Nidec 12 V, 70 rpm ซึ่งตรงกับรุ่น HG37-060-AA-00) จะมี No-load Speed ประมาณ {DS['hg37_noload_rpm']} rpm และ Stall Current ประมาณ {f(DS['hg37_stall_a'], 1)} A"))
    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["Duty Cycle 5 – 100% ที่ความถี่ PWM 100 Hz – 20 kHz และสภาวะโหลด (No-load และ Stall)"]),
        ("ตัวแปรตาม:", ["ความเร็วเชิงมุม (rad/s) กระแส (A) และค่าที่อ่านจาก Digital Scale (g) ซึ่งแปลงเป็นแรงบิด (N·m)"]),
        ("ตัวแปรควบคุม:", ["แรงดันแหล่งจ่าย 12 V ไดรเวอร์ MDD20A โหมด Sign-Magnitude และอัตราการสุ่มตัวอย่าง 1 kHz",
                           f"ความยาวก้านวัดแรงบิด {f(st['armMm'], 1)} mm และเวลาคงค่า Duty ขั้นละ 8 วินาที (No-load) และ 5 วินาที (Stall)"]),
    ])
    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        "Brushed DC Motor ประกอบด้วยแม่เหล็กถาวร ขดลวดบนแกนเหล็ก (Armature) Commutator และแปรงถ่าน กระแส $i$ ในขดลวด $n$ รอบ ยาว $l$ ที่อยู่ในสนามแม่เหล็ก $B$ "
        "ทำให้เกิดแรง Lorentz ($F = iBln$) ซึ่งตั้งฉากกับกระแสและสนามแม่เหล็ก กระแสในขดลวดสองด้านสวนทางกัน แรงทั้งสองจึงเป็นแรงคู่ควบ "
        "แรงบิดที่รัศมี $r$ จึงเป็น $τ_{m} = (2rBln)i = K_{m}i$ โดย K_{m} คือ Motor-Torque Constant และ Commutator สลับทิศกระแสทุกครึ่งรอบ"
        "เพื่อให้แรงบิดมีทิศเดิม เมื่อขดลวดหมุน ตัวนำแต่ละเส้นเคลื่อนที่ตัดสนามแม่เหล็กด้วยความเร็ว $rω$ จึงเกิดแรงเคลื่อนเหนี่ยวนำ $Bl(rω)$ ตามกฎของ Faraday "
        "รวมตัวนำ $2n$ เส้นเป็น Back-EMF $v_{emf} = (2rBln)ω = K_{b}ω$ โดย K_{b} คือ Back-EMF Constant "
        f"(สมการที่ {EQ['tk']}) ซึ่งมีทิศต้านแรงดันที่ป้อนตามกฎของ Lenz K_{{m}} และ K_{{b}} จึงเป็นค่าเดียวกันในหน่วย SI "
        "สอดคล้องกับการอนุรักษ์พลังงานในกรณีอุดมคติ ($Vi = τω$) กระแสที่สภาวะคงตัวจึงเป็น $i = (v_{in} − K_{b}ω)/R$ ซึ่งสูงสุดขณะโรเตอร์หยุดนิ่ง "
        "เมื่อความเร็วเพิ่มขึ้น Back-EMF ทำให้กระแสและแรงบิดลดลง จนแรงบิดของมอเตอร์เท่ากับแรงบิดโหลดรวมกับแรงเสียดทาน ความเร็วจึงคงที่ และลดลงเมื่อโหลดเพิ่มขึ้น "
        "มอเตอร์จริงมีกำลังสูญเสีย "
        "(Copper Loss, Core Loss และ Mechanical Loss) ประสิทธิภาพจึงเป็น $η = τω/(Vi)$"))
    eq("tk", r"\tau_{m} = K_{m} i \comma v_{emf} = K_{b} \omega")
    fig("model", "D3_dc_motor_model.png", "วงจรสมมูลทางไฟฟ้าและแบบจำลองทางกลของ Brushed DC Motor", 5.0)
    doc.add(body(
        f"จากวงจรสมมูลของมอเตอร์ ({FIG['model']}) กฎแรงดันของ Kirchhoff และกฎของ Newton-Euler ให้แบบจำลองพลวัตตามสมการที่ {EQ['dyn']} เมื่อ $L$ และ $R$ คือความเหนี่ยวนำ"
        "และความต้านทานของขดลวด $J$ คือโมเมนต์ความเฉื่อยของโรเตอร์ $B$ คือค่าความหน่วง และ τ_{L} คือแรงบิดโหลด ที่สภาวะคงตัว ($di/dt = 0$ และ $dω/dt = 0$) "
        f"แทนสมการทางไฟฟ้าลงในสมการทางกลได้ความเร็วและกระแสเป็นเส้นตรงของแรงบิดโหลดตามสมการที่ {EQ['ss']} จุดปลายของเส้นคือสภาวะ No-load ($τ_{{L}} = 0$) "
        f"และ Stall ($ω = 0$) ตามสมการที่ {EQ['ends']} เส้นทั้งสองจึงเขียนด้วยค่าที่จุดปลายได้ตามสมการที่ {EQ['lines']} ซึ่งใช้สร้าง Characteristic Curve จากค่าที่วัดได้ "
        f"กำลังขาออก $P = τ_{{L}}ω$ เป็นพาราโบลาของแรงบิดโหลดที่มีค่าสูงสุดที่ $τ_{{L}} = τ_{{ST}}/2$ (สมการที่ {EQ['power']}) และประสิทธิภาพคืออัตราส่วนของกำลังขาออก"
        f"ต่อกำลังขาเข้า $v_{{in}}i$ (สมการที่ {EQ['eta']}) เมื่อควบคุมความเร็วด้วย PWM แรงดัน v_{{in}} ในสมการที่ {EQ['ends']} ลดลงตาม Duty ทั้ง ω_{{NL}} และ τ_{{ST}} "
        "จึงลดลงเป็นสัดส่วน เส้น Speed–Torque เลื่อนขนานลงด้วยความชันคงที่ $R/(BR + K_{m}K_{b})$ "
        f"ค่าคงที่ของมอเตอร์หาจากข้อมูลด้วยสมการที่ {EQ['meas']} ซึ่งจัดรูปจากสมการทางไฟฟ้าที่สภาวะคงตัวและสมการที่ {EQ['tk']} "
        "เมื่อ $m$ คือค่าที่อ่านจาก Digital Scale ซึ่งปลายก้านยาว $r$ กดอยู่ และ $g$ คือความเร่งโน้มถ่วง"))
    eq("dyn", r"L \frac{di}{dt} + R i + K_{b}\omega = v_{in} \comma J \frac{d\omega}{dt} + B\omega − K_{m} i = −\tau_{L}")
    eq("ss", r"\omega = −\paren{\frac{R}{BR + K_{m}K_{b}}} \tau_{L} + \frac{K_{m} v_{in}}{BR + K_{m}K_{b}} \comma i = \paren{\frac{K_{b}}{BR + K_{m}K_{b}}} \tau_{L} + \frac{B v_{in}}{BR + K_{m}K_{b}}")
    eq("ends", r"\omega_{NL} = \frac{K_{m} v_{in}}{BR + K_{m}K_{b}} \comma i_{NL} = \frac{B v_{in}}{BR + K_{m}K_{b}} \comma \tau_{ST} = \frac{K_{m} v_{in}}{R} \comma i_{ST} = \frac{v_{in}}{R}")
    eq("lines", r"\omega = −\frac{\omega_{NL}}{\tau_{ST}} \tau_{L} + \omega_{NL} \comma i = \paren{\frac{i_{ST} − i_{NL}}{\tau_{ST}}} \tau_{L} + i_{NL}")
    eq("power", r"P = \tau_{L}\omega = −\frac{\omega_{NL}}{\tau_{ST}} \tau_{L}^{2} + \omega_{NL}\tau_{L} \comma P_{max} = \frac{\tau_{ST}\omega_{NL}}{4}")
    eq("eta", r"\eta = \frac{P_{out}}{P_{in}} = \frac{−\frac{\omega_{NL}}{\tau_{ST}} \tau_{L}^{2} + \omega_{NL}\tau_{L}}{\paren{\frac{i_{ST} − i_{NL}}{\tau_{ST}}} \tau_{L} v_{in} + i_{NL} v_{in}}")
    eq("meas", r"R = \frac{v_{in}}{i_{ST}} \comma K_{b} = \frac{v_{in} − R i}{\omega} \comma K_{m} = \frac{\tau_{ST}}{i_{ST}} \comma \tau_{ST} = m g r")
    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        f"No-load: ใช้ Experiment Scheduler (Exp Mode 2; {ax(TAB['exp'])}) ป้อน Duty 5 – 40% ครั้งละ 5% และ 50 – 100% ครั้งละ 10% ขั้นละ 8 วินาที หาค่าเฉลี่ยในช่วง 4.4 วินาทีสุดท้ายของแต่ละขั้น "
        "ที่ความถี่ PWM 100 Hz – 20 kHz จำนวน 8 ค่า ความถี่ละ 5 ครั้ง (21 พ.ย. บันทึกในทิศหมุนกลับและรายงานเป็นขนาด)",
        f"Stall: ยึดก้านวัดแรงบิดกับเพลา ให้ปลายก้านกดบน Digital Scale ที่ระยะ {f(st['armMm'], 1)} mm จากศูนย์กลางเพลา "
        "ป้อน Duty 10 – 100% ครั้งละ 10% ที่ความถี่ PWM 200, 500 Hz, 2, 5 และ 20 kHz "
        f"บันทึกกระแสครั้งละ 5 วินาทีและอ่านค่า Digital Scale ในช่วงวินาทีที่ 1 – 2 จุดละ 3 ครั้ง รวม {st['nFiles']} ไฟล์ "
        "(18 พ.ย. ซึ่งเป็นชุด Stall ชุดเดียวที่มี บันทึกก่อนการปรับตั้งชุดทดลองและแปลงกระแสด้วยผล Calibrate ของวันที่ 19 พ.ย.)",
        f"คำนวณ $R$, K_{{b}} และ K_{{m}} ด้วยสมการที่ {EQ['meas']} แล้วสร้าง Characteristic Curve ที่ 12 V จากจุด No-load และจุด Stall ที่ Duty 100% โดยค่าศูนย์ของกระแสในชุด Stall "
        "หาจากจุดตัดแกนที่ Duty 0% ของเส้นตรงระหว่างค่า ADC กับ Duty เพราะชุดนี้ไม่มีการบันทึกขณะไม่จ่ายกระแส (ไฟล์ 2 ไฟล์ที่ตั้งชื่อว่า Duty 0% อ่านค่าได้เท่ากับไฟล์ Duty 10% "
        f"จึงนับเป็นการทำซ้ำของจุด 10%; {ax(TAB['check'])})",
    ])
    doc.add(h_sec("ผลการทดลอง"))
    doc.add(body(
        f"ขณะโรเตอร์หยุดนิ่ง (Duty 5 – 20%) กระแสแปรผันตรงกับแรงดันเฉลี่ย ได้ $R$ = {f(m2['R'], 2)} Ω ส่วน Back-EMF ($v_{{in}} − Ri$ เมื่อ $v_{{in}} = D·V_{{dd}}$) "
        f"แปรผันตรงกับความเร็ว ได้ K_{{b}} = {f(m2['Kb'], 4)} V·s/rad (R^{{2}} = {f(m2['R2'], 4)}, $n = {m2['nTurning']}$) ({ax(FIG['rkb'])})"))
    fig("stall", "F03_stall_torque_measurement.png",
        "การวัด Stall Torque (a) กระแสขณะ Stall และค่าที่อ่านจาก Digital Scale ที่ Duty ต่าง ๆ (b) Stall Torque และ (c) Stall Current เทียบกับ Duty Cycle", 5.2)
    fig("kt", "F02_torque_constant.png", "Stall Torque เทียบกับ Stall Current สำหรับหา K_{m} (a) ทุกความถี่ PWM และ (b) K_{m} ที่ Fit แยกตามความถี่ PWM", 5.3)
    doc.add(body(
        f"ที่ Duty 100% Digital Scale อ่านได้เฉลี่ย {f(at(bd, 'grams', 'duty', 100), 1)} g เทียบเท่า τ_{{ST}} = {f(c2['tS'], 3)} ± {f(c2['tSsd'], 3)} N·m "
        f"และ i_{{ST}} = {f(c2['iS'], 2)} ± {f(c2['iSsd'], 2)} A ($n = {c2['nStall']}$) ทั้งแรงบิดและกระแสเพิ่มเป็นเส้นตรงตาม Duty ({FIG['stall']}(b) และ (c)) โดยความชันของกระแสให้ $R$ = {f(st['R'], 2)} Ω ขณะ Stall "
        f"แต่ที่ Duty 10% ค่าที่อ่านจาก Scale ขึ้นกับความถี่ PWM คืออ่านได้ {f(low['g10'][0], 0)} g ที่ 200 Hz, {f(low['g10'][1], 0)} g ที่ 500 Hz และ 0 g ที่ 2 kHz ขึ้นไป "
        f"เมื่อ Fit เส้นตรงกับทุกจุดที่ Scale อ่านค่าได้ ($n = {kt['n']}$, {FIG['kt']}(a)) ได้ K_{{m}} = {f(kt['Kt'], 4)} ± {f(kt['ci'], 4)} N·m/A (ช่วงความเชื่อมั่น 95%) "
        f"จุดตัดแกน {f(kt['tau0'], 3)} N·m และ R^{{2}} = {f(kt['R2'], 4)} ส่วนการ Fit แยกตามความถี่ให้ค่า {f(min(kt['byFreq']), 3)} – {f(max(kt['byFreq']), 3)} N·m/A ({FIG['kt']}(b))"))
    fig("curve", "F04_motor_characteristic_curves_12V.png",
        "Motor Characteristic Curve ที่ 12 V (Duty 100% ซึ่งให้ประสิทธิภาพสูงสุด รวมทุกความถี่ PWM): Speed, Current, Output Power และ Efficiency เทียบกับ Torque โดยแต่ละปริมาณมีแกนตั้งของตัวเอง "
        "จุดเล็กที่ปลายเส้นคือจุด No-load และ Stall ที่วัดได้ เส้นคือแบบจำลองเส้นตรงผ่านสองจุดนี้ (Output Power และ Efficiency คำนวณจากเส้น) "
        f"จุดสีเขียวขอบดำคือประสิทธิภาพสูงสุด {f(o2['etaMaxPct'], 1)}% ที่ {thousands(gcm(o2['torqueNm']))} g·cm ({f(o2['torqueNm'], 3)} N·m), "
        f"{thousands(rpm(o2['speedRadS']))} rpm ({f(o2['speedRadS'], 0)} rad/s) และ {thousands(1000 * o2['currentA'])} mA", 6.0)
    doc.add(body(
        f"Characteristic Curve ที่ 12 V ({FIG['curve']}) สร้างจากจุด No-load (ω_{{NL}} = {f(c2['wNL'], 1)} rad/s หรือ {thousands(rpm(c2['wNL']))} rpm, "
        f"i_{{NL}}{NB}={NB}{f(c2['iNL'], 2)}{NB}A) กับจุด Stall ข้างต้น ได้กำลังขาออกสูงสุด {f(pmax, 1)} W ที่ครึ่งหนึ่งของ Stall Torque และประสิทธิภาพสูงสุด "
        f"{f(o2['etaMaxPct'], 1)}% (ช่วงความเชื่อมั่น 95%: {f(o2['etaLowPct'], 1)} – {f(o2['etaHighPct'], 1)}%) ที่แรงบิดโหลด {f(o2['torqueNm'], 3)} N·m ความเร็ว "
        f"{f(o2['speedRadS'], 0)} rad/s กระแส {f(o2['currentA'], 2)} A ซึ่งได้จากการหาค่าสูงสุดของสมการที่ {EQ['eta']} (ตรงกับ $i = \\sqrt{{i_{{NL}}i_{{ST}}}}$; {ax(FIG['opt'])}) "
        f"เมื่อแทนค่าคงที่ที่วัดได้ลงในสมการที่ {EQ['ends']} โดยหา $B$ จากจุด No-load ($Bω_{{NL}} = K_{{m}}i_{{NL}}$ ได้ $B = {f(b_visc * 1e4, 2)} × 10^{{−4}}${NB}N·m·s/rad) "
        f"ได้ ω_{{NL}} = {f(w_nl_model, 1)} rad/s และ τ_{{ST}} = {f(t_st_model, 3)} N·m (ใช้ $R$ ขณะ Stall) สอดคล้องกับค่าที่วัดได้ "
        "ประสิทธิภาพสูงสุดอยู่ที่แรงบิดประมาณครึ่งหนึ่งของแรงบิดที่ให้กำลังขาออกสูงสุด เพราะเมื่อโหลดหนักกำลังขาเข้าเพิ่มเร็วกว่ากำลังขาออก "
        f"ค่าที่วัดได้เทียบกับ Datasheet สรุปใน{ax(TAB['motor'])} (ภาคผนวก ข)"))
    fig("stduty", "F06_speed_torque_by_duty.png",
        "ความสัมพันธ์ระหว่าง Speed กับ Torque ที่แรงดันเฉลี่ย (Duty) ต่าง ๆ ที่ PWM (a) 200 Hz (b) 2 kHz และ (c) 20 kHz", 5.0)
    doc.add(body(
        f"เมื่อลด Duty ทั้ง No-load Speed และ Stall Torque ลดลง เส้น Speed–Torque จึงเลื่อนเข้าหาจุดกำเนิด ({FIG['stduty']}) โดย Stall Torque แปรผันตรงกับ Duty "
        f"({f(at(bd, 'torque', 'duty', 50), 3)} N·m ที่ 50% และ {f(at(bd, 'torque', 'duty', 100), 3)} N·m ที่ 100%) ส่วน No-load Speed เป็นเส้นตรงที่ตัดศูนย์ที่ Duty "
        f"{f(ln2['zeroDuty'], 1)}% ความชันของเส้น (ω_{{NL}}/τ_{{ST}}) ที่ Duty 100% เท่ากับ {sp_list(100)} (rad/s)/(N·m) ที่ PWM 200 Hz 2 kHz และ 20 kHz "
        f"เทียบกับ $R/(BR + K_{{m}}K_{{b}}) = {thousands(slope_ideal)}$ จากสมการที่ {EQ['ss']} (ใช้ $R$ ขณะ Stall) และเป็น {sp_list(40)} ที่ Duty 40% "
        "(ที่ 2 kHz มอเตอร์ยังไม่หมุนที่ Duty 20%)"))
    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        f"กระแสขณะหยุดนิ่ง Back-EMF และ Stall Torque เป็นเส้นตรงตามสมมติฐาน ได้ $R$ ≈ {f(m2['R'], 1)} Ω, K_{{b}} = {f(kb, 3)} V·s/rad และ K_{{m}} = {f(kt['Kt'], 4)} ± {f(kt['ci'], 4)} N·m/A "
        f"ซึ่งเท่ากับ K_{{b}} ภายใน {f(100 * abs(kt['Kt'] / kb - 1), 1)}% ที่ 12 V มี Stall Torque {f(c2['tS'], 3)} N·m และ Stall Current {f(c2['iS'], 2)} A "
        f"ประสิทธิภาพสูงสุดที่ 12 V อยู่ที่กระแส {f(o2['currentA'], 1)} A ความเร็ว {f(o2['speedRadS'], 0)} rad/s "
        f"({f(100 * o2['speedRadS'] / c2['wNL'], 0)}% ของ No-load Speed) และแรงบิดโหลด {f(ocf['torqueNm'], 3)} – {f(o2['torqueNm'], 3)} N·m "
        f"({f(100 * ocf['torqueNm'] / c2['tS'], 0)} – {f(100 * o2['torqueNm'] / c2['tS'], 0)}% ของ Stall Torque) มีค่า {f(ocf['etaMaxPct'], 0)} – {f(o2['etaMaxPct'], 0)}% "
        "ขึ้นกับแบบจำลองของแรงเสียดทาน เมื่อลด Duty เส้น Speed–Torque เลื่อนเข้าหาจุดกำเนิดแต่ไม่ขนานกัน ซึ่งขัดกับสมมติฐาน "
        f"(ความชัน {thousands(min(sp(hz, 40) for hz in sp_hz))} – {thousands(max(sp(hz, 40) for hz in sp_hz))} ที่ Duty 40% เทียบกับ "
        f"{thousands(min(sp(hz, 100) for hz in sp_hz))} – {thousands(max(sp(hz, 100) for hz in sp_hz))} (rad/s)/(N·m) ที่ 100%) "
        "ส่วนความเป็นเส้นตรงตามโหลดและ P_{max} ที่ $τ_{ST}/2$ ยังทดสอบไม่ได้ และมอเตอร์ไม่ตรงกับสเปกในคู่มือ"))
    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"K_{{m}} จากการ Fit รวมทุกความถี่ต่างจาก K_{{b}} เพียง {f(100 * abs(kt['Kt'] / kb - 1), 1)}% แต่เมื่อแยกความถี่ ความชันเพิ่มจาก {f(kt['byFreq'][0], 3)} ที่ 200 Hz "
        f"เป็น {f(kt['byFreq'][-1], 3)} N·m/A ที่ 20 kHz ซึ่งอธิบายได้ด้วยแรงเสียดทานสถิต (เป็นสมมติฐาน ยังไม่ได้ทดสอบแยก) ที่ความถี่ต่ำกระแสเป็นพัลส์ แรงบิดยอดดันก้านให้กด Scale "
        f"แล้วแรงเสียดทานสถิตยึดก้านไว้ ค่าที่อ่านจึงค้างสูงกว่าแรงบิดเฉลี่ย (ที่ Duty 10%, 200 Hz อ่านได้ {f(low['g10'][0], 0)} g ขณะที่ $K_{{m}}i$ เฉลี่ยเทียบเท่า "
        f"{f(grams_of(kt['Kt'] * low['i10'][0]), 0)} g) ส่วนที่ความถี่สูงกระแสเรียบ แรงเสียดทานสถิตรับแรงบิดบางส่วนไว้ (ที่ 10% อ่านได้ 0 g แม้มีกระแส {f(low['i10'][2], 2)} A) "
        f"ค่า K_{{b}} จากข้อมูล No-load ไม่ขึ้นกับแรงเสียดทานสถิตจึงน่าเชื่อถือกว่า (ควรใช้ K_{{m}} = K_{{b}} = {f(kb, 3)}) ส่วน Stall Current ต่ำกว่า "
        f"$i_{{ST}} = v_{{in}}/R$ = {f(i_stall_cold, 2)} A ที่คำนวณจาก $R$ ขณะขดลวดเย็นอยู่ {f(100 * (1 - c2['iS'] / i_stall_cold), 0)}% ส่วนหนึ่งเพราะกำลัง $i^{{2}}R$ ประมาณ {f(p_stall, 0)} W "
        f"ทำให้ขดลวดร้อนและความต้านทานเพิ่มขึ้น (กระแสลดลงเฉลี่ย {f(st['decay100'], 2)} A ภายใน 5 วินาที) และอาจมีแรงดันตกในแหล่งจ่ายและ Bridge ร่วมด้วย"))
    doc.add(body(
        f"แบบจำลองในสมการที่ {EQ['dyn']} มีแรงเสียดทานแบบหนืด ($Bω$) เท่านั้น แรงบิดที่เสียไปกับแรงเสียดทาน (K_{{m}}i_{{NL}} ≈ {f(kt['Kt'] * c2['iNL'], 3)} N·m ขณะ No-load) "
        f"จึงลดลงเป็นศูนย์ที่จุด Stall และเส้นตรงของสมการที่ {EQ['lines']} ให้ประสิทธิภาพสูงสุด {f(o2['etaMaxPct'], 1)}% ซึ่งเป็นขอบเขตบน ถ้าแรงเสียดทานคงที่ตลอดช่วงโหลด "
        f"($τ_{{L}} = K_{{m}}(i − i_{{NL}})$) ประสิทธิภาพสูงสุดจะเป็น {f(ocf['etaMaxPct'], 1)}% ที่กระแสและความเร็วเดียวกัน (เส้นประใน{ax(FIG['opt'])}) "
        "กระแส No-load ที่เกือบคงที่ตลอดช่วงความเร็ว (การทดลองที่ 3) บ่งชี้ว่าแรงเสียดทานของชุดทดลองใกล้เคียงค่าคงที่มากกว่าแบบหนืด ค่าจริงจึงน่าจะอยู่ใกล้ขอบเขตล่าง "
        "ซึ่งต้องวัดที่โหลดระหว่างกลางเพื่อยืนยัน "
        f"ความชันของเส้น Speed–Torque ที่ Duty 100% ต่างจาก $R/(BR + K_{{m}}K_{{b}})$ ไม่เกิน {f(100 * max(abs(sp(hz, 100) / slope_ideal - 1) for hz in sp_hz), 0)}% "
        "แต่ที่ Duty ต่ำ No-load Speed ต่ำกว่าที่สมการให้เพราะแรงเสียดทานที่เกือบคงที่ และ Stall Torque ที่อ่านได้ยังขึ้นกับความถี่ PWM เส้นจึงไม่ขนานกันเหมือนแบบจำลอง"))
    doc.add(body(
        f"ค่าที่วัดได้ไม่ตรงกับ Datasheet ของ Nidec HG37-060-AA-00 โดย No-load Speed สูงกว่า {f(rpm(c2['wNL']) / DS['hg37_noload_rpm'], 0)} เท่า และ Stall Current สูงกว่า "
        f"{f(c2['iS'] / DS['hg37_stall_a'], 0)} เท่า ขณะที่สเกลของความเร็ว กระแส และแรงบิดผ่านการตรวจสอบแล้ว ({ax(TAB['check'])}) มอเตอร์บนชุดทดลองจึงน่าจะเป็น DC Motor รุ่นอื่น"
        "ที่ต่อตรงกับเพลาโดยไม่ผ่านชุดเฟือง ข้อจำกัดของการทดลองคือ ชุด Stall บันทึกคนละวันและใช้ผล Calibrate คนละครั้งกับข้อมูล No-load "
        f"และค่าศูนย์ของกระแสในชุด Stall มาจากการประมาณนอกช่วง (แยกตามความถี่ต่างกันถึง {f(zero_span_a, 1)} A)"))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "ควรวัด Stall Torque ซ้ำในสภาพชุดทดลองปัจจุบัน โดยบันทึกไฟล์ที่ Duty 0% ก่อนและหลังทุกชุด จ่ายไฟช่วงสั้นและพักให้ขดลวดเย็นระหว่างจุด",
        "ควรวัดที่โหลดระหว่างกลางด้วย Brake หรือ Dynamometer และตรวจสอบรุ่นของมอเตอร์ที่ติดตั้งจริงเพื่อใช้ Datasheet ที่ถูกต้อง",
    ])
    doc.add(h_sec("อ้างอิง"))
    refs([REF["lec11"], REF["repo"], REF["hg37"]])

    # ==========================================================================================
    # EXPERIMENT 3  PWM frequency and duty cycle
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 3 ผลของ Duty Cycle และความถี่ PWM ต่อความเร็ว กระแสไฟฟ้า และประสิทธิภาพของมอเตอร์"))
    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่ออธิบายหลักการของ PWM และ Duty Cycle จากสัญญาณกระแสและความเร็วที่วัดได้จริง",
        "เพื่อหาความสัมพันธ์ระหว่างความถี่ PWM, Duty Cycle (0 – 100%) กับความเร็วและกระแสไฟฟ้าของมอเตอร์ขณะไม่มีโหลด",
        "เพื่อหาความสัมพันธ์ระหว่างความถี่ PWM, Duty Cycle กับประสิทธิภาพของมอเตอร์ และตรวจสอบการทำซ้ำ",
    ])
    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        f"จากสมการที่ {EQ['pwm']} แรงดันที่มอเตอร์ได้รับเท่ากับ D·V_{{dd}} ความเร็ว No-load จึงแปรผันตรงกับ Duty ด้วยความชัน $K_{{m}}V_{{dd}}/(100(K_{{m}}K_{{b}} + RB)) = "
        f"{f(slope_pwm, 2)}${NB}rad/s ต่อ Duty 1% ค่าเฉลี่ยของความเร็วและกระแสไม่ขึ้นกับความถี่ PWM เมื่อคาบ PWM สั้นกว่าค่าคงตัวเวลาของมอเตอร์ "
        "แต่ที่ความถี่ต่ำ Ripple และ Copper Loss จะเพิ่มขึ้น และประสิทธิภาพจะเพิ่มตาม Duty เพราะสัดส่วนของกำลังที่เสียไปกับแรงเสียดทานลดลง"))
    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["Duty Cycle 5 – 100% (No-load Steps) และ −100 ถึง +100% (Bipolar Sweep) ที่ความถี่ PWM 5 Hz – 20 kHz จำนวน 11 ค่า"]),
        ("ตัวแปรตาม:", ["ค่าเฉลี่ยและ Ripple (ส่วนเบี่ยงเบนมาตรฐานในช่วงสภาวะคงตัว) ของความเร็วและกระแส และประสิทธิภาพสูงสุด"]),
        ("ตัวแปรควบคุม:", ["แรงดันแหล่งจ่าย 12 V โหมด Sign-Magnitude ไม่มีโหลด อัตราการสุ่มตัวอย่าง 1 kHz และตารางเวลาของแต่ละขั้นเหมือนกันทุกความถี่"]),
    ])
    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        "PWM (Pulse Width Modulation) สลับการจ่ายแรงดัน V_{dd} ด้วยคาบคงที่ $T = T_{ON} + T_{OFF}$ เพื่อควบคุมความเร็ว (ความถี่ $f = 1/T$) Duty Cycle คือสัดส่วนของเวลา"
        f"ที่จ่ายแรงดันในหนึ่งคาบ แรงดันที่มอเตอร์ได้รับและความเร็ว No-load เป็นไปตามสมการที่ {EQ['pwm']} ขดลวดของมอเตอร์เป็นวงจร RL ที่มีค่าคงตัวเวลา $τ = L/R$ "
        f"(ประมาณ {f(el['tauMs'], 1)} ms จากการ Fit Ripple) ถ้าคาบ PWM ยาวกว่าค่านี้มาก "
        "กระแสจะขึ้นถึงค่าสูงสุดและลดถึงศูนย์ในทุกคาบ (Ripple มาก) แต่ถ้าคาบสั้นกว่ามาก ขดลวดจะเฉลี่ยกระแสให้เรียบ ส่วนทางกลมีค่าคงตัวเวลาที่ยาวกว่า ความเร็วจึงเรียบกว่ากระแส "
        "สำหรับ MDD20A ในโหมด Sign-Magnitude ช่วง T_{OFF} ไดรเวอร์ลัดวงจรขั้วมอเตอร์ (Brake) กระแสจึงไหลวนต่อเนื่อง"))
    eq("pwm", r"D = \frac{T_{ON}}{T_{ON} + T_{OFF}} \times 100% \comma v_{in} = D V_{dd} \comma \omega_{NL} = \frac{K_{m}}{K_{m}K_{b} + RB} v_{in}")
    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        "No-load Steps (Exp Mode 2) ตามขั้นตอนที่ 1 ของการทดลองที่ 2 ที่ความถี่ PWM 100 Hz – 20 kHz จำนวน 8 ค่า ความถี่ละ 5 ครั้ง",
        "Bipolar Sweep (Exp Mode 7): Duty −100 ถึง +100% ครั้งละ 10% ขั้นละ 3 วินาทีและพัก 1 วินาที ที่ความถี่ PWM 5, 10, 50, 200, 500 Hz, 2, 5, 10 และ 20 kHz ความถี่ละ 5 ครั้ง "
        "หาค่าเฉลี่ยและ Ripple ในช่วง 1.0 – 2.45 วินาทีของแต่ละขั้น",
        f"คำนวณประสิทธิภาพสูงสุดที่แต่ละ Duty และความถี่จากจุด No-load (21 พ.ย.) และจุด Stall (18 พ.ย.) ของ Duty และความถี่นั้น ด้วยสมการที่ {EQ['lines']} และ {EQ['eta']} "
        "โดยกำลังขาเข้าคือ $v_{in}i$ เมื่อ $v_{in} = D·V_{dd}$",
    ])
    doc.add(h_sec("ผลการทดลอง"))
    doc.add(body(
        f"{ax(FIG['pwm'])} (ภาคผนวก ข) แสดงหลักการของ PWM ที่ความถี่ 10 Hz ซึ่งต่ำพอให้เห็นการตอบสนองในแต่ละคาบ ช่วง T_{{ON}} กระแสพุ่งขึ้นและมอเตอร์เร่ง ช่วง T_{{OFF}} ไดรเวอร์ลัดวงจรมอเตอร์ "
        f"กระแสกลับทิศจาก Back-EMF และเบรกมอเตอร์ ความเร็วเฉลี่ยที่ Duty 50% เท่ากับ {f(at(sm2, 'speed50', 'freqHz', 10), 0)} rad/s ใกล้เคียงค่าที่ 2 kHz "
        f"({f(at(sm2, 'speed50', 'freqHz', 2000), 0)} rad/s) แม้รูปคลื่นจะต่างกันมาก"))
    fig("speed", "F08_speed_vs_duty_and_pwm_frequency.png",
        "ความเร็ว No-load เทียบกับ (a) Duty Cycle และ (b) ความถี่ PWM และ (c) Ripple ของความเร็วเทียบกับความถี่ PWM", 5.2)
    doc.add(body(
        f"ความเร็วเพิ่มเป็นเส้นตรงตาม Duty ตั้งแต่ 30% ขึ้นไป ({FIG['speed']}(a)) ด้วยความชัน {f(ln2['slope'], 2)} rad/s ต่อ 1% โดยเส้นตรงตัดศูนย์ที่ Duty "
        f"{f(ln2['zeroDuty'], 1)}% และได้ {f(at(nl2, 'speed', 'duty', 100), 1)} rad/s ที่ 100% มอเตอร์เริ่มหมุนที่ Duty 15% เมื่อความถี่ PWM {start_at(15)} "
        f"ที่ 20% เมื่อ {start_at(20)} และที่ 25% เมื่อ {start_at(25)} ที่ Duty 50% ความเร็วเฉลี่ยอยู่ในช่วง {f(min(sp50), 1)} – {f(max(sp50), 1)} rad/s ตลอดช่วง 50 Hz – 10 kHz "
        f"({FIG['speed']}(b)) ส่วนที่ 20 kHz ต่ำลงเป็น {f(at(sm2, 'speed50', 'freqHz', 20000), 1)} rad/s Ripple ของความเร็วลดจาก "
        f"{f(at(sm2, 'speedRipple50', 'freqHz', 5), 0)} rad/s ที่ 5 Hz เหลือ {f(at(sm2, 'speedRipple50', 'freqHz', 50), 0)} rad/s ที่ 50 Hz และคงที่ประมาณ "
        f"{f(at(sm2, 'speedRipple50', 'freqHz', 2000), 1)} rad/s ตั้งแต่ 500 Hz ขึ้นไป ({FIG['speed']}(c))"))
    fig("current", "F09_current_vs_duty_and_pwm_frequency.png",
        "กระแส No-load เทียบกับ (a) Duty Cycle และ (b) ความถี่ PWM และ (c) Ripple ของกระแสเทียบกับความถี่ PWM", 5.2)
    doc.add(body(
        f"กระแสเพิ่มตาม Duty ขณะโรเตอร์ยังหยุดนิ่ง ({f(at(nl2, 'current', 'duty', 5), 2)} A ที่ 5% และ {f(at(nl2, 'current', 'duty', 10), 2)} A ที่ 10%) แล้วลดลงเมื่อมอเตอร์เริ่มหมุน "
        f"และเกือบคงที่ที่ {f(min(run_i), 2)} – {f(max(run_i), 2)} A ตลอดช่วง Duty 30 – 100% ({FIG['current']}(a)) "
        f"กระแสเฉลี่ยไม่ขึ้นกับความถี่ตั้งแต่ 50 Hz ขึ้นไป แต่ Ripple ที่ Duty 50% สูงถึง {f(at(sm2, 'currentRipple50', 'freqHz', 50), 1)} A ที่ 50 Hz และ "
        f"{f(at(sm2, 'currentRipple50', 'freqHz', 200), 2)} A ที่ 200 Hz ซึ่งต่ำกว่าจริง เพราะค่ากระแสที่บอร์ดส่งมาเป็นค่าเฉลี่ยช่วงละประมาณ {f(el['windowMs'], 1)} ms "
        f"(Fit ใน{ax(TAB['check'])}) และสุ่มที่ 1 kHz Ripple ที่ 200 Hz จึงเหลือประมาณครึ่งหนึ่ง และที่ 2 kHz ขึ้นไปวัดไม่ได้ ({FIG['current']}(c)) "
        f"ค่าที่แต่ละ Duty สรุปใน{ax(TAB['duty'])} (ภาคผนวก ข) โดย SD ระหว่างการทำซ้ำ 5 ครั้งของ Bipolar Sweep เฉลี่ย {f(rep['speedSD'][0], 2)} rad/s และ {f(rep['currentSD'][0], 3)} A"))
    fig("eff", "F10_efficiency_vs_duty_and_pwm_frequency.png", "ประสิทธิภาพสูงสุดของมอเตอร์เทียบกับ (a) Duty Cycle และ (b) ความถี่ PWM", 5.1)
    er = lambda fr, d: f(eta_rl(fr, d), 1)
    er_span = lambda d: " – ".join(f(x, 1) for x in sorted((eta_rl(2000, d), eta_rl(5000, d))))
    for d in (30, 50, 70):          # the text: with the ripple's copper loss, lowest at 200 Hz and highest at 2 - 5 kHz
        v = {fr: eta_rl(fr, d) for fr in eff["freqHz"]}
        assert min(v, key=v.get) == 200 and max(v, key=v.get) in (2000, 5000), (d, v)
    doc.add(body(
        f"ประสิทธิภาพสูงสุดเพิ่มตาม Duty ({FIG['eff']}(a)) จนเป็น {f(at(eb, 'etaMean', 'duty', 100), 1)}% ที่ 100% "
        f"({f(at(eb, 'etaMin', 'duty', 100), 1)} – {f(at(eb, 'etaMax', 'duty', 100), 1)}% ระหว่างความถี่) "
        f"ที่ Duty 50% อยู่ในช่วง {eta_range(50)} ({FIG['eff']}(b)) ค่าในรูปไม่รวม Copper Loss จาก Ripple ของกระแส ($Rσ_{{i}}^{{2}}$) "
        f"เมื่อรวมด้วย σ_{{i}} จากแบบจำลอง RL ค่าที่ Duty 50% เป็น {er(200, 50)}% ที่ 200 Hz, {er(500, 50)}% ที่ 500 Hz, {er_span(50)}% ที่ 2 – 5 kHz "
        f"และ {er(20000, 50)}% ที่ 20 kHz (ที่ Duty 30%: {er(200, 30)}, {er(500, 30)}, {er_span(30)} และ {er(20000, 30)}%; "
        f"ที่ 70%: {er(200, 70)}, {er(500, 70)}, {er_span(70)} และ {er(20000, 70)}%)"))
    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        f"ความเร็ว No-load เป็นเส้นตรงกับ Duty ด้วยความชัน {f(ln2['slope'], 2)} rad/s ต่อ 1% หลังพ้น Dead Band ประมาณ {f(ln2['zeroDuty'], 0)}% "
        f"จึงไม่แปรผันตรง ซึ่งขัดกับสมมติฐาน (ความชันสูงกว่าสมการที่ {EQ['pwm']} ประมาณ {f(100 * (ln2['slope'] / slope_pwm - 1), 0)}%) "
        f"ส่วนกระแส No-load ขณะหมุนเกือบคงที่ประมาณ {f(at(nl2, 'current', 'duty', 50), 2)} A ความถี่ PWM ไม่เปลี่ยนค่าเฉลี่ยของความเร็วและกระแสในช่วง 50 Hz – 10 kHz ตามสมมติฐาน "
        "แต่กำหนดขนาดของ Ripple ซึ่งลดลงเมื่อความถี่สูงขึ้น ประสิทธิภาพเพิ่มตาม Duty ตามสมมติฐานจนสูงสุดประมาณ "
        f"{f(at(eb, 'etaMean', 'duty', 100), 0)}% ที่ Duty 100% และเมื่อรวม Copper Loss จาก Ripple (แบบจำลอง RL) ที่ Duty 30 – 70% ต่ำที่สุดที่ 200 Hz และสูงที่สุดที่ 2 – 5 kHz "
        "ความถี่ที่เหมาะกับมอเตอร์นี้จึงอยู่ในช่วง 2 – 10 kHz"))
    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"ความชันที่วัดได้ ({f(ln2['slope'], 2)} rad/s ต่อ 1%) สูงกว่าค่าจากสมการที่ {EQ['pwm']} ({f(slope_pwm, 2)}) และเส้นไม่ผ่านจุดกำเนิด เพราะแบบจำลองมีเฉพาะแรงเสียดทานแบบหนืด "
        f"ขณะที่แรงเสียดทานจริงเกือบคงที่ (กระแส No-load {f(min(run_i), 2)} – {f(max(run_i), 2)} A ตลอดช่วงความเร็ว) จึงเกิด Dead Band ประมาณ Ri_{{NL}}/V_{{dd}} = {f(dead_th, 1)}% "
        f"ใกล้เคียงจุดตัดศูนย์ที่วัดได้ {f(ln2['zeroDuty'], 1)}% และความชันเข้าใกล้ $V_{{dd}}/(100K_{{b}}) = {f(slope_th, 2)}$ แต่มอเตอร์เริ่มหมุนจริงที่ Duty สูงกว่านั้น"
        "เพราะแรงเสียดทานสถิตมากกว่าแรงเสียดทานขณะหมุน และที่ความถี่ PWM ต่ำ "
        "พัลส์ของกระแสมีค่ายอดสูงกว่าค่าเฉลี่ยจึงน่าจะชนะแรงเสียดทานสถิตได้ที่ Duty ต่ำกว่า ที่ 5 – 10 Hz คาบ PWM ยาวกว่าค่าคงตัวเวลาทางกลมาก มอเตอร์จึงเร่งและเบรกในทุกคาบ "
        f"ที่ 50 – 200 Hz ความเร็วเริ่มเรียบแต่คาบยังยาวกว่า $L/R$ กระแสจึงยังเป็นพัลส์ซึ่งเพิ่ม Copper Loss เมื่อความถี่สูงกว่านั้น สมการที่ {EQ['ripple']} ของการทดลองที่ 4 "
        f"($L$ ≈ {f(el['LmH'], 1)} mH จาก Fit ใน{ax(TAB['check'])}) "
        f"ให้ Ripple แบบ Peak-to-Peak ที่ Duty 50% ประมาณ {f(ripple(2000), 1)} A ที่ 2 kHz, {f(ripple(10000), 1)} A ที่ 10 kHz และ {f(ripple(20000), 2)} A ที่ 20 kHz "
        f"ส่วนที่ 20 kHz ความเร็วที่ Duty 50% ต่ำกว่าที่ 200 Hz – 10 kHz ประมาณ {f(min(drop20k), 0)} – {f(max(drop20k), 0)}% "
        f"ทั้งใน No-load Steps ({f(at(b50, 'speed2', 'freqHz', 20000), 1)} rad/s) และ Bipolar Sweep ({f(at(sm2, 'speed50', 'freqHz', 20000), 1)} rad/s) "
        f"แต่ที่ Duty 100% ซึ่งไม่มีการสวิตช์ได้ความเร็วเท่ากับความถี่อื่น ({f(at(b100, 'speed2', 'freqHz', 20000), 0)} rad/s) จึงน่าจะเกิดจากเวลาสวิตช์ของ Bridge "
        "ที่เป็นสัดส่วนมากขึ้นของคาบ 50 µs ทำให้แรงดันเฉลี่ยจริงต่ำกว่า D·V_{dd}"))
    doc.add(body(
        f"ค่าเฉลี่ยของ $v_{{in}}(t)i(t)$ ตลอดคาบ PWM (สมการที่ {EQ['dyn']}) เท่ากับ $D·V_{{dd}}\\bar{{i}} + Rσ_{{i}}^{{2}}$ แต่{FIG['eff']} ใช้เพียงพจน์แรก จึงสูงเกินจริงเมื่อ Ripple มาก "
        f"ที่ 200 Hz Duty 50% ($σ_{{i}}$ = {f(sd_rl(200, 50), 2)} A) พจน์หลังประมาณ {f(m2['R'] * sd_rl(200, 50) ** 2, 1)} W "
        f"เทียบกับพจน์แรก {f(p_in_200, 1)} W ที่จุดประสิทธิภาพสูงสุด "
        f"ส่วนตั้งแต่ 2 kHz ไม่เกิน {f(m2['R'] * sd_rl(2000, 50) ** 2, 2)} W ความต่างที่เหลือมาจาก Stall Torque ที่อ่านได้ที่ Duty ต่ำซึ่งขึ้นกับความถี่ "
        "(การทดลองที่ 2) และแรงดันเฉลี่ยที่ 20 kHz ที่ต่ำกว่า D·V_{dd} "
        f"ตลอดการบันทึก No-load {f(sp100['hours'], 1)} ชั่วโมง ความเร็วที่ Duty 100% อยู่ในช่วง {f(sp100['minSpeed'], 0)} – {f(sp100['maxSpeed'], 0)} rad/s "
        f"(ต่างกัน {f(100 * (sp100['maxSpeed'] / sp100['minSpeed'] - 1), 0)}%; {ax(TAB['check'])}) ความต่างระหว่างความถี่ที่เล็กกว่านี้จึงสรุปเป็นผลของความถี่ไม่ได้"))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "ควรสลับลำดับความถี่และอุ่นเครื่องให้ความเร็วคงที่ก่อนบันทึก เพื่อแยกผลของความถี่ออกจากการ Drift และควรวัดกำลังขาเข้าด้านแหล่งจ่ายโดยตรงแทนการประมาณด้วย $D·V_{dd}·i$",
    ])
    doc.add(h_sec("อ้างอิง"))
    refs([REF["lec11"], REF["mdd20a"]])

    # ==========================================================================================
    # EXPERIMENT 4  H-bridge: sign-magnitude against locked anti-phase
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 4 H-Bridge และการเปรียบเทียบการขับแบบ Sign-Magnitude กับ Locked Anti-Phase"))
    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่ออธิบายหลักการทำงานของ H-Bridge และการขับมอเตอร์ผ่าน Cytron MDD20A ในโหมด Sign-Magnitude (SM) และ Locked Anti-Phase (LAP)",
        "เพื่อเปรียบเทียบความเร็ว Ripple ของกระแส และ Dead Band ของทั้งสองโหมดที่ความถี่ PWM และ Duty Cycle ต่าง ๆ",
        "เพื่อวิเคราะห์ข้อดี-ข้อเสียของแต่ละโหมดจากผลการทดลอง",
    ])
    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        "ที่คำสั่ง $u$ เดียวกัน (แรงดันเฉลี่ย $u·V_{dd}$) ทั้งสองโหมดควรให้ความเร็วเฉลี่ยเท่ากัน แต่ LAP สลับแรงดันระหว่าง $+V_{dd}$ กับ $−V_{dd}$ จึงมี Ripple ของกระแสมากกว่า SM "
        "และมี Ripple สูงสุดที่คำสั่งศูนย์ ซึ่งทำให้มอเตอร์ร้อนแม้หยุดนิ่งเมื่อความถี่ PWM ต่ำ ในทางกลับกัน Ripple นี้ช่วยลด Dead Band จากแรงเสียดทาน (Coulomb) "
        "รอบคำสั่งศูนย์"))
    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["โหมดการขับ (SM และ LAP) คำสั่ง $u$ −100 ถึง +100% ครั้งละ 10% และความถี่ PWM 5 Hz – 20 kHz จำนวน 9 ค่า"]),
        ("ตัวแปรตาม:", ["ความเร็วเฉลี่ย Ripple ของกระแสและความเร็ว และ Dead Band (คำสั่งที่เส้นตรงของความเร็วตัดศูนย์)"]),
        ("ตัวแปรควบคุม:", ["แรงดันแหล่งจ่าย 12 V ไม่มีโหลด ตารางเวลาเดียวกัน (ขั้นละ 3 วินาที พัก 1 วินาที) อัตราการสุ่มตัวอย่าง 1 kHz และทำซ้ำ 5 ครั้ง"]),
    ])
    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        f"H-Bridge ประกอบด้วยสวิตช์ (MOSFET) 4 ตัวต่อเป็นรูปตัว H โดยมีมอเตอร์อยู่ตรงกลาง ({FIG['hb']}(a)) เมื่อ Q1 และ Q4 นำกระแส แรงดันคร่อมมอเตอร์เป็น $+V_{{dd}}$ "
        "เมื่อ Q3 และ Q2 นำกระแส แรงดันกลับขั้วและมอเตอร์หมุนกลับทิศ ถ้าสวิตช์บนและล่างของขาเดียวกันนำกระแสพร้อมกันจะลัดวงจรแหล่งจ่าย (Shoot-through) "
        "จึงต้องเว้น Dead Time ระหว่างการสลับสวิตช์ในขาเดียวกัน MDD20A เป็น NMOS H-Bridge ที่รับสัญญาณ PWM และ DIR โดย PWM = Low ทำให้ขาออกทั้งสองเป็น Low (Brake) "
        "ส่วน PWM = High จะขับไปข้างหน้าหรือถอยหลังตามระดับของ DIR"))
    doc.add(body(
        "ในโหมด Sign-Magnitude สัญญาณ PWM ต่อเข้าขา PWM เพื่อกำหนดขนาด และขา DIR กำหนดทิศทาง ช่วง T_{OFF} ขั้วมอเตอร์ทั้งสองต่อลงกราวด์ กระแสลดลงช้า (Slow Decay) "
        f"แรงดันคร่อมมอเตอร์จึงสลับระหว่าง V_{{dd}} กับ 0 ({FIG['hb']}(b)) ส่วนแบบ Asynchronous ช่วง T_{{OFF}} กระแสไหลวนผ่าน Body Diode (Fast Decay, Coast) "
        f"จึงสูญเสียมากกว่า ในโหมด Locked Anti-Phase ขา PWM ถูกตรึงเป็น High และป้อนสัญญาณ PWM เข้าขา DIR แทน "
        f"แรงดันคร่อมมอเตอร์จึงสลับระหว่าง $+V_{{dd}}$ กับ $−V_{{dd}}$ ({FIG['hb']}(c)) เมื่อ $D$ คือสัดส่วนของเวลาที่แรงดันเป็น $+V_{{dd}}$ ที่ $D$ = 50% แรงดันเฉลี่ยเป็นศูนย์ และเป็นไปตามสมการที่ {EQ['vbar']} "
        f"และเมื่อคาบ PWM สั้นกว่า $L/R$ มาก Ripple ของกระแส (Peak-to-Peak) ประมาณได้ด้วยสมการที่ {EQ['ripple']} ซึ่งของ LAP เป็น 2 เท่าของ SM และมีค่าสูงสุดที่คำสั่งศูนย์"))
    eq("vbar", r"\bar{v}_{SM} = \pm D V_{dd} \comma \bar{v}_{LAP} = \paren{2D − 1} V_{dd}")
    eq("ripple", r"\Delta i_{SM} \approx \frac{V_{dd} D \paren{1 − D}}{L f} \comma \Delta i_{LAP} \approx \frac{2 V_{dd} D \paren{1 − D}}{L f}")
    fig("hb", "D1_hbridge_drive_modes.png",
        "(a) วงจร H-Bridge และแรงดันคร่อมมอเตอร์ที่คำสั่ง +50% ในโหมด (b) Sign-Magnitude และ (c) Locked Anti-Phase", 6.0)
    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        "Sign-Magnitude: ต่อ PC7 (TIM8_CH2) เข้าขา PWM1 และ PC6 เข้าขา DIR1 ของ MDD20A ใช้ Exp Mode 7 ป้อนคำสั่ง −100 ถึง +100% ครั้งละ 10%",
        f"Locked Anti-Phase: สลับสายให้ PC7 (สัญญาณ PWM) เข้าขา DIR1 และ PC6 เข้าขา PWM1 (เป็น High ขณะขับ) ใช้ Exp Mode 17 ({ax(TAB['exp'])}) ซึ่งส่งสัญญาณ PWM ที่มี Duty $(50 − u/2)%$ เข้าขา DIR1 "
        "สัดส่วนของเวลาที่แรงดันคร่อมมอเตอร์เป็น $+V_{dd}$ จึงเท่ากับ $D = (50 + u/2)%$ "
        "และตั้งค่า Duty ของขั้นถัดไปไว้ล่วงหน้า (Pre-load) ขณะ Bridge ปิด เพื่อไม่ให้มอเตอร์กระชากตอนเริ่มขั้น",
        "ทดลองทั้งสองโหมดที่ความถี่ PWM เดียวกับการทดลองที่ 3 จำนวน 9 ค่า ความถี่ละ 5 ครั้ง (21 พ.ย.) และหา Dead Band จากจุดตัดศูนย์ของเส้นตรงที่ Fit กับความเร็วในช่วง $|u| ≥ 30%$",
    ])
    doc.add(h_sec("ผลการทดลอง"))
    fig("wave", "F12_hbridge_modes_measured_waveforms.png",
        "สัญญาณที่คำสั่ง +50% ความถี่ PWM 5 Hz ในโหมด Sign-Magnitude และ Locked Anti-Phase (a) แรงดันที่ป้อน (วาดจากคำสั่ง) (b) กระแสที่วัดได้ และ (c) ความเร็วที่วัดได้", 5.2)
    doc.add(body(
        f"{FIG['wave']} แสดงความต่างของทั้งสองโหมดที่ความถี่ 5 Hz ที่คำสั่ง +50% โหมด SM จ่าย +12 V เป็นเวลา 50% ของคาบแล้วลัดวงจรมอเตอร์ ส่วน LAP จ่าย +12 V เป็นเวลา 75% ของคาบ "
        f"แล้วกลับขั้วเป็น −12 V กระแส RMS ของ LAP ({f(wv['rmsLAP'], 2)} A) จึงสูงกว่า SM ({f(wv['rmsSM'], 2)} A) {f(wv['rmsLAP'] / wv['rmsSM'], 1)} เท่า "
        f"และมอเตอร์ถูกขับกลับทิศในทุกคาบ ทั้งที่ความเร็วเฉลี่ยในช่วงที่แสดงใกล้เคียงกัน ({f(wv['speedSM'], 0)} และ {f(wv['speedLAP'], 0)} rad/s)"))
    fig("modes", "F15_sm_vs_lap_dead_band_and_ripple.png", "เปรียบเทียบ (a) Dead Band และ (b) Ripple ของกระแส ของทั้งสองโหมดเทียบกับความถี่ PWM", 5.3)
    pair = lambda key, fr, d: f"{f(at(sm2, key, 'freqHz', fr), d)} / {f(at(lap2, key, 'freqHz', fr), d)}"
    freqs = (5, 50, 200, 2000, 20000)
    tab("modes", "เปรียบเทียบ Sign-Magnitude กับ Locked Anti-Phase จาก Bipolar Sweep (เฉลี่ยจากการทำซ้ำ 5 ครั้งและทั้งสองทิศ) แต่ละช่องคือค่าของ SM / LAP",
        ["รายการ", "5 Hz", "50 Hz", "200 Hz", "2 kHz", "20 kHz"],
        [["ความเร็วที่ ±100% (rad/s)"] + [pair("speed100", x, 0) for x in freqs],
         ["Dead Band (%)"] + [pair("zeroDuty", x, 1) for x in freqs],
         ["Ripple ของกระแสที่คำสั่งศูนย์ (A)"] + [pair("currentRipple0", x, 2) for x in freqs],
         ["Ripple ของกระแสที่ ±50% (A)"] + [pair("currentRipple50", x, 2) for x in freqs],
         ["Ripple ของความเร็วที่ ±50% (rad/s)"] + [pair("speedRipple50", x, 0) for x in freqs]],
        [3000, 1350, 1350, 1350, 1350, 1346], ["left"] + ["center"] * 5)
    doc.add(body(
        f"ที่ความถี่ 200 Hz – 5 kHz เส้นความเร็วของทั้งสองโหมดซ้อนทับกัน ({ax(FIG['msp'])} และ{TAB['modes']}) ที่ ±100% ซึ่งทั้งสองโหมดจ่ายแรงดันเต็มเหมือนกัน "
        f"ความเร็วยังต่างกัน {f(min(lap_vs_sm_100), 1)} ถึง +{f(max(lap_vs_sm_100), 1)}% ความต่างระหว่างโหมดขนาดนี้จึงเป็นผลของการ Drift ระหว่างการบันทึก "
        f"Dead Band ของ SM อยู่ที่ {f(at(sm2, 'zeroDuty', 'freqHz', 50), 0)} – {f(at(sm2, 'zeroDuty', 'freqHz', 20000), 0)}% ตั้งแต่ 50 Hz ขึ้นไป ขณะที่ LAP ไม่มี Dead Band ที่ 5 – 10 Hz "
        f"มีค่า {f(at(lap2, 'zeroDuty', 'freqHz', 50), 1)}% ที่ 50 Hz และเท่ากับ SM ตั้งแต่ 200 Hz ขึ้นไป ({FIG['modes']}(a)) "
        f"Ripple ของกระแสของ LAP ที่ ±50% สูงกว่า SM {f(min(ratio50), 1)} – {f(max(ratio50), 1)} เท่าที่ 5 – 200 Hz และที่คำสั่งศูนย์ LAP ยังมี Ripple "
        f"{f(at(lap2, 'currentRipple0', 'freqHz', 50), 1)} A ที่ 50 Hz และ {f(at(lap2, 'currentRipple0', 'freqHz', 200), 1)} A ที่ 200 Hz ขณะที่ SM ไม่มีกระแสที่คำสั่งศูนย์ "
        f"({FIG['modes']}(b) และ {ax(FIG['mrip'])}) ค่าเหล่านี้ต่ำกว่าจริงเพราะการเฉลี่ย {f(el['windowMs'], 1)} ms ของบอร์ด (เหลือราวครึ่งหนึ่งที่ 200 Hz และวัดไม่ได้ตั้งแต่ 2 kHz) "
        f"ที่ 20 kHz ความเร็วของ LAP ไม่สมมาตร โดยได้ +{f(bipolar('LAP', 20000, 50, 'mean_speed'), 0)} และ {f(bipolar('LAP', 20000, -50, 'mean_speed'), 0)} rad/s ที่คำสั่ง ±50% "
        f"(SM ได้ ±{f(bipolar('SM', 20000, 50, 'mean_speed'), 0)} rad/s) และมีกระแสค้าง {f(bipolar('LAP', 20000, 0, 'mean_current'), 2)} A ที่คำสั่งศูนย์"))
    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        "ทั้งสองโหมดให้ความเร็วเฉลี่ยเท่ากันที่คำสั่งเดียวกันตามสมมติฐานเมื่อความถี่ PWM อยู่ในช่วง 200 Hz – 5 kHz แต่ LAP มี Ripple ของกระแสมากกว่าและมีกระแสไหลแม้คำสั่งเป็นศูนย์ "
        "ซึ่งลดลงเมื่อความถี่ PWM สูงขึ้น ส่วนข้อได้เปรียบด้าน Dead Band ของ LAP ปรากฏเฉพาะที่ 5 – 50 Hz ซึ่งแลกมาด้วย Ripple ของกระแส 3 – 4 A "
        f"ข้อดี-ข้อเสียของแต่ละโหมดสรุปใน{TAB['pros']}"))
    # copper loss of LAP at zero command (+12 V / -12 V, half the period each) from the R-L model: the recorded
    # current is a ~3 ms average, so its SD understates the RMS current (about half at 200 Hz)
    p0_200 = rl_ripple(200, 0.5, m2["R"], el["LmH"] / 1000, 12.0, -12.0)[1] ** 2 * m2["R"]
    p0_50 = rl_ripple(50, 0.5, m2["R"], el["LmH"] / 1000, 12.0, -12.0)[1] ** 2 * m2["R"]
    tab("pros", "ข้อดี-ข้อเสียของการขับแบบ Sign-Magnitude และ Locked Anti-Phase ผ่าน MDD20A จากผลการทดลอง",
        ["ประเด็น", "Sign-Magnitude", "Locked Anti-Phase"],
        [["สัญญาณควบคุม", "2 เส้น (PWM และ DIR) ความละเอียดของ PWM เต็มช่วงในแต่ละทิศ", "PWM เส้นเดียว แต่ความละเอียดของ PWM ต่อทิศเหลือครึ่งหนึ่ง (โดยหลักการ)"],
         ["Ripple และความร้อน", "ต่ำกว่า และไม่มีกระแสที่คำสั่งศูนย์",
          f"สูงกว่า {f(min(ratio50), 1)} – {f(max(ratio50), 1)} เท่าที่ ±50% และที่คำสั่งศูนย์มี Copper Loss จากแบบจำลอง RL ($I_{{rms}}^{{2}}R$) ประมาณ {f(p0_200, 0)} W ที่ 200 Hz และ {f(p0_50, 0)} W ที่ 50 Hz"],
         ["Dead Band", f"{f(at(sm2, 'zeroDuty', 'freqHz', 50), 0)} – {f(at(sm2, 'zeroDuty', 'freqHz', 20000), 0)}% ตั้งแต่ 50 Hz ขึ้นไป",
          "เท่ากับ SM ตั้งแต่ 200 Hz ขึ้นไป ลดลงที่ 50 Hz และหายไปที่ 5 – 10 Hz ซึ่งความเร็วแกว่งมาก"],
         ["ความสมมาตรที่ 20 kHz", "สมมาตร", "ความเร็วสองทิศต่างกัน และมีกระแสค้างที่คำสั่งศูนย์"],
         ["การเบรกและแหล่งจ่าย", "ช่วง T_{OFF} เป็น Brake (Slow Decay)", f"กลับทิศได้ต่อเนื่อง แต่ที่ความถี่ต่ำกระแสยอดสูง ({f(wv['peakLAP'], 1)} A ที่ 5 Hz เทียบกับ Stall Current {f(c2['iS'], 1)} A) และแหล่งจ่ายตัดการทำงาน 1 ครั้งระหว่างการบันทึกที่ 5 Hz"]],
        [2300, 3500, 3946], ["left", "left", "left"])
    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"Ripple ของ LAP ที่มากกว่าเป็นไปตามสมการที่ {EQ['ripple']} เพราะแรงดันคร่อมขดลวดสลับด้วยช่วงกว้าง $2V_{{dd}}$ แทน V_{{dd}} อัตราส่วนที่วัดได้ระหว่าง LAP ที่คำสั่งศูนย์ "
        f"กับ SM ที่ ±50% อยู่ในช่วง {f(min(ratio0), 1)} – {f(max(ratio0), 1)} เท่าที่ 5 – 500 Hz ใกล้เคียงค่าทฤษฎี 2 เท่า แม้สมการนี้เป็นค่าประมาณสำหรับคาบที่สั้นกว่า $L/R$ "
        f"เมื่อใช้สมการเดียวกันที่ความถี่สูง ($L$ ≈ {f(el['LmH'], 1)} mH) LAP ที่คำสั่งศูนย์ยังมี Ripple ประมาณ {f(ripple(2000, True), 1)} A (Peak-to-Peak) ที่ 2 kHz "
        f"และ {f(ripple(20000, True), 1)} A ที่ 20 kHz กระแสขณะหยุดจึงลดลงตามความถี่แต่ไม่หมดไป ที่ 5 – 10 Hz โรเตอร์ของ LAP หมุนกลับทิศในทุกคาบ "
        "แรงเสียดทานแบบคงที่จึงสลับทิศและหักล้างกัน ความเร็วเฉลี่ยจึงเป็นเส้นตรงผ่านศูนย์ แต่เมื่อความถี่สูงจน Ripple เล็กลง แรงบิดเฉลี่ยของทั้งสองโหมดเท่ากัน Dead Band จึงเท่ากัน "
        "ความไม่สมมาตรของ LAP ที่ 20 kHz น่าจะเกิดจาก Dead Time และเวลาสวิตช์ของ Bridge ที่ทำให้ Duty จริงคลาดจากคำสั่ง ซึ่งใน LAP จะเลื่อนจุดศูนย์ของแรงดันเฉลี่ย "
        "SM จึงเหมาะกับการควบคุมความเร็วทั่วไปเพราะสูญเสียน้อยกว่าและไม่มีกระแสไหลขณะหยุด ส่วน LAP เหมาะกับงานที่ต้องควบคุมผ่านจุดศูนย์อย่างต่อเนื่องด้วยสัญญาณเส้นเดียว "
        "โดยต้องใช้ความถี่ PWM ประมาณ 2 – 10 kHz และแหล่งจ่ายที่รับกระแสย้อนกลับได้"))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "เมื่อใช้ LAP ควรใช้ความถี่ PWM 2 kHz ขึ้นไป และควรวัดอุณหภูมิของมอเตอร์หรือกระแสด้านแหล่งจ่ายเพื่อเปรียบเทียบกำลังสูญเสียของสองโหมดโดยตรง",
    ])
    doc.add(h_sec("อ้างอิง"))
    refs([REF["lec11"], REF["mdd20a"], REF["mdd10a"]])

    # ==========================================================================================
    # EXPERIMENT 5  FFT of the speed and the low-pass filter
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 5 การวิเคราะห์ความถี่ (FFT) ของความเร็วรอบ และ Low-Pass Filter สำหรับวัดความเร็วรอบ"))
    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่อวิเคราะห์องค์ประกอบความถี่ของสัญญาณความเร็วรอบมอเตอร์ด้วย FFT ที่ความถี่ PWM ต่าง ๆ",
        "เพื่อออกแบบและสร้าง Low-Pass Filter สำหรับการวัดความเร็วรอบจากผลของ FFT",
        "เพื่อแสดงผลของการกรองสัญญาณในโดเมนเวลา และวิเคราะห์ Bode Plot ของตัวกรอง",
    ])
    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        "สเปกตรัมของความเร็วจะมีเส้นที่ความถี่ PWM และฮาร์มอนิก ซึ่งมีขนาดลดลงประมาณ 20 dB/decade เมื่อความถี่ PWM สูงขึ้น เพราะความเฉื่อยของโรเตอร์เป็น Low-Pass Filter ทางกล "
        "และจะมีเส้นที่ความถี่การหมุนของเพลา ($ω/2π$) จากความไม่สมมาตรทางกล Low-Pass Filter อันดับ 2 ที่ f_{c} = 10 Hz จะลดทอนสัญญาณเหนือ f_{c} ด้วยความชัน 40 dB/decade "
        "(Gain ราว −28 dB ที่ 50 Hz และ −40 dB ที่ 100 Hz) แลกกับ Phase ล้าหลัง 90° ที่ f_{c}"))
    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["ความถี่ PWM 5 Hz – 20 kHz จำนวน 9 ค่า ที่ Duty 50% และการกรองสัญญาณ (ดิบ และหลังผ่าน Low-Pass Filter ที่ PWM 100 Hz)"]),
        ("ตัวแปรตาม:", ["ขนาดของสเปกตรัมความเร็ว (rad/s) Gain (dB) และ Phase (องศา) ของตัวกรอง และ Ripple ของความเร็วก่อนและหลังกรอง"]),
        ("ตัวแปรควบคุม:", ["แรงดัน 12 V ไม่มีโหลด โหมด Sign-Magnitude อัตราการสุ่มตัวอย่าง 1 kHz ช่วงสภาวะคงตัวของแต่ละขั้น Hann Window และเฉลี่ยจากการทำซ้ำ 5 ครั้ง"]),
    ])
    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        "FFT (Fast Fourier Transform) แปลงสัญญาณจากโดเมนเวลาเป็นโดเมนความถี่ ทำให้แยกสัญญาณที่ต้องการออกจากสัญญาณรบกวนและเลือกความถี่ตัดได้ "
        f"ขนาดขององค์ประกอบที่ความถี่ f_{{k}} หาได้จากสมการที่ {EQ['fft']} เมื่อ Y_{{k}} คือ FFT ของสัญญาณที่คูณ Window $w[n]$ แล้ว $N$ คือจำนวนตัวอย่าง และ f_{{s}} คืออัตราการสุ่มตัวอย่าง สัญญาณที่มีความถี่สูงกว่า $f_{{s}}/2$ "
        "จะปรากฏเป็นความถี่ต่ำปลอม (Aliasing) สัญญาณความเร็วซึ่งสุ่มที่ 1 kHz จึงวิเคราะห์ได้ถึง 500 Hz"))
    eq("fft", r"A_{k} = \frac{2 |Y_{k}|}{\sum w[n]} \comma f_{k} = \frac{k f_{s}}{N}")
    doc.add(body(
        "Low-Pass Filter อันดับ 1 แบบ RC มีความถี่ตัด $f_{c} = 1/(2πRC)$ ซึ่งที่ f_{c} Gain ลดลง 3 dB และ Phase ล้าหลัง 45° ส่วนเหนือ f_{c} Gain ลดลง 20 dB/decade "
        "ตัวกรองอันดับ 2 ลดลง 40 dB/decade จึงตัดสัญญาณได้คมกว่าโดยแลกกับ Phase ที่ล้าหลังมากขึ้น ตัวกรองอันดับ 2 แบบ Active (Sallen-Key) "
        f"ที่เลือกค่าให้เป็นแบบ Butterworth มีความถี่ตัดและ Transfer Function ตามสมการที่ {EQ['hs']} "
        f"เมื่อสร้างเป็นตัวกรองดิจิทัลด้วย Bilinear Transform ที่คาบการสุ่มตัวอย่าง 1 ms จะได้สมการผลต่างตามสมการที่ {EQ['diff']}"))
    eq("hs", r"H\paren{s} = \frac{\omega_{c}^{2}}{s^{2} + \sqrt{2}\omega_{c} s + \omega_{c}^{2}} \comma \omega_{c} = 2\pi f_{c} \comma f_{c} = \frac{1}{2\pi\sqrt{R_{1}R_{2}C_{1}C_{2}}}")
    eq("diff", r"y[n] = b_{0}x[n] + b_{1}x[n−1] + b_{2}x[n−2] − a_{1}y[n−1] − a_{2}y[n−2]")
    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        "นำสัญญาณความเร็วดิบ (ก่อนกรอง) ช่วงสภาวะคงตัวที่ Duty 50% (จาก Bipolar Sweep โหมด SM ที่ PWM 5 – 50 Hz และจาก No-load Steps "
        "ที่ 100 Hz – 20 kHz) มาคูณ Hann Window แล้วทำ FFT และเฉลี่ยขนาดจากการทำซ้ำ 5 ครั้ง การวิเคราะห์ FFT ทั้งหมดทำกับสัญญาณก่อนกรอง เพื่อใช้ออกแบบตัวกรอง",
        "เลือกความถี่ตัดจากสเปกตรัม โดยสัญญาณที่ต้องการคือการเปลี่ยนความเร็วช้า ๆ (ต่ำกว่า 5 Hz) ส่วนสัญญาณรบกวนคือเส้นจากการหมุนของเพลา "
        f"({f(fl['shaftHz'][0], 0)} – {f(fl['shaftHz'][1], 0)} Hz) และเส้นจาก PWM จึงเลือก f_{{c}} = 10 Hz อันดับ 2",
        "ออกแบบวงจร Sallen-Key ด้วย R_{1} = R_{2} = 11.3 kΩ, C_{1} = 1 µF และ C_{2} = 2 µF (f_{c} = 9.96 Hz, $Q = 0.707$) แล้วจำลองใน Simscape ด้วยสัญญาณความเร็วที่บันทึกจริง "
        f"({ax(FIG['sk'])}) เนื่องจากความเร็วคำนวณจากพัลส์ของ Encoder ภายในเฟิร์มแวร์ จึงสร้างตัวกรองที่ใช้งานจริงเป็นตัวกรองดิจิทัลที่สมมูลกันด้วยบล็อก Discrete Transfer Fcn "
        f"ในโมเดล Simulink (สัญญาณ Filtered speed) โดย $b$ = [{f(fl['b'][0], 6)}, {f(fl['b'][1], 6)}, {f(fl['b'][2], 6)}] และ $a$ = [1, {f(fl['a'][1], 4)}, {f(fl['a'][2], 4)}]",
        "ตรวจสอบตัวกรองที่สร้างในโดเมนเวลา โดยเปรียบเทียบสัญญาณ Filtered speed ที่บันทึกจากโมเดลกับผลของตัวกรองที่ออกแบบเมื่อป้อนสัญญาณดิบเดียวกัน "
        "และเปรียบเทียบ Ripple ของความเร็วก่อนและหลังกรอง",
    ])
    doc.add(h_sec("ผลการทดลอง"))
    fig("fft", "F16d_speed_fft_powers_of_ten_linear_amplitude.png", "สเปกตรัม (FFT) ของสัญญาณความเร็วดิบ (ก่อนกรอง) ที่ Duty 50% ที่ความถี่ PWM ต่าง ๆ (แกนความถี่เป็น Log แกนขนาดเป็นสเกลปกติ แยกสเกลในแต่ละรูปย่อย)", 5.2)
    doc.add(body(
        f"สเปกตรัมของความเร็ว ({FIG['fft']}) มีเส้นที่ความถี่ PWM และฮาร์มอนิกชัดเจนเมื่อความถี่ PWM ต่ำ โดยเส้นที่ความถี่ PWM มีขนาด {f(at(fft, 'pwmLine', 'pwm', 5), 0)} rad/s ที่ 5 Hz, "
        f"{f(at(fft, 'pwmLine', 'pwm', 50), 1)} rad/s ที่ 50 Hz และ {f(at(fft, 'pwmLine', 'pwm', 200), 1)} rad/s ที่ 200 Hz ซึ่งลดลงประมาณ {f(abs(R['fft']['slopeDb']), 0)} dB/decade ในช่วง 10 – 100 Hz "
        f"({ax(FIG['fftline'])} ในภาคผนวก ข) ที่ความถี่ PWM ตั้งแต่ 1 kHz ขึ้นไปไม่พบเส้นของ PWM เหลือเพียงเส้นที่ความถี่การหมุนของเพลา (ประมาณ {f(min(shaft_hz), 0)} – "
        f"{f(max(shaft_hz), 0)} Hz ที่ Duty 50%) ขนาด {f(min(shaft_hi), 1)} – {f(max(shaft_hi), 1)} rad/s ซึ่งเห็นได้เมื่อความถี่ PWM ตั้งแต่ 50 Hz ขึ้นไป"))
    fig("bode", "F17_lowpass_filter_bode.png", "Bode Plot ของ Low-Pass Filter อันดับ 1 และอันดับ 2 ที่ f_{c} = 10 Hz (a) Gain และ (b) Phase", 4.5)
    fig("filt", "F18_lowpass_filter_effect.png",
        "ผลของ Low-Pass Filter ต่อสัญญาณความเร็วที่ความถี่ PWM 100 Hz ในโดเมนเวลา (a) ช่วงเปลี่ยน Duty จาก 40% เป็น 50% และ (b) ช่วงสภาวะคงตัวที่ Duty 50% "
        "เทียบสัญญาณดิบ ผลของตัวกรองที่ออกแบบ และสัญญาณ Filtered speed จากโมเดล", 4.8)
    doc.add(body(
        f"Bode Plot ของตัวกรองที่ออกแบบ ({FIG['bode']}) มี Gain −3 dB และ Phase −90° ที่ 10 Hz และมี Gain {f(fl['dB50'], 1)} dB ที่ 50 Hz และ {f(fl['dB100'], 1)} dB ที่ 100 Hz "
        f"(ตัวกรองอันดับ 1 ได้เพียง −14 และ −20 dB) โดยมีเวลาหน่วงประมาณ {f(fl['delayMs'], 1)} ms เมื่อเทียบกับสเปกตรัมของสัญญาณดิบ เส้นของ PWM ที่ 100 Hz "
        f"({f(fl['lineRaw'], 1)} rad/s ในการบันทึกของ{FIG['filt']}) จึงถูกลดทอน {f(abs(fl['dB100']), 0)} dB ขณะที่เส้นจากการหมุนของเพลา (ประมาณ {f(min(shaft_hz), 0)} Hz) ถูกลดทอนเพียง "
        f"{f(abs(filter_db(min(shaft_hz))), 0)} dB เมื่อกรองสัญญาณความเร็วที่ความถี่ PWM 100 Hz ({FIG['filt']}) Ripple ลดจาก {f(fl['rawSD'], 1)} เหลือ {f(fl['filteredSD'], 2)} rad/s "
        f"({f(rip_cut, 0)}%) และสัญญาณ Filtered speed ที่บันทึกจากโมเดล Simulink ต่างจากผลของตัวกรองที่ออกแบบไม่เกิน {f(fl['modelMax'], 2)} rad/s (RMS {f(fl['modelRms'], 3)} rad/s) "
        f"ส่วนวงจร Sallen-Key ใน Simscape ต่างจากตัวกรองดิจิทัลไม่เกิน {f(sallen_key_numbers()['max'], 2)} rad/s ({ax(FIG['sk'])})"))
    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        f"สัญญาณความเร็วมีองค์ประกอบจาก PWM ที่ลดลงเมื่อความถี่ PWM สูงขึ้นตามสมมติฐาน และมีองค์ประกอบจากการหมุนของเพลาที่ไม่ขึ้นกับ PWM Low-Pass Filter แบบ Butterworth อันดับ 2 "
        f"ที่ f_{{c}} = 10 Hz ลดทอนได้ {f(abs(fl['dB50']), 0)} dB ที่ 50 Hz และ {f(abs(fl['dB100']), 0)} dB ที่ 100 Hz ตามที่ออกแบบ "
        f"และลด Ripple ของความเร็วที่ PWM 100 Hz ลง {f(rip_cut, 0)}% โดยแลกกับเวลาหน่วง {f(fl['delayMs'], 1)} ms ตัวกรองที่สร้างในโมเดลให้สัญญาณตรงกับตัวกรองที่ออกแบบ"
        f"ภายใน {f(fl['modelMax'], 2)} rad/s"))
    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"ขนาดของเส้น PWM ที่ลดลงตามความถี่เกิดจากส่วนทางกลของมอเตอร์ ซึ่งตอบสนองต่อ Ripple ของแรงบิดได้น้อยลงเมื่อความถี่สูงกว่าความถี่หักมุมทางกล (ประมาณ {f(mech['cornerHz'], 0)} Hz ซึ่งประมาณจากขนาดของเส้น PWM ที่ 5 – 200 Hz ใน{ax(FIG['fftline'])}) "
        f"เส้นจากการหมุนของเพลามีความถี่ตรงกับความเร็วของเพลา ({f(at(sm2, 'speed50', 'freqHz', 2000), 0)} rad/s เทียบเท่า {f(at(sm2, 'speed50', 'freqHz', 2000) / (2 * math.pi), 1)} Hz) "
        "จึงเป็นผลทางกลแบบหนึ่งครั้งต่อรอบ เช่น การเยื้องศูนย์ของ Coupling หรือ Encoder และเป็นตัวกำหนด Ripple ขั้นต่ำของความเร็ว (ประมาณ 3 rad/s) เมื่อความถี่ PWM สูงกว่า 500 Hz "
        f"ส่วนเส้นที่ 300 Hz ของ PWM 100 Hz ซึ่งใหญ่เท่าเส้นที่ 100 Hz ไม่น่าเป็นฮาร์มอนิกของ PWM (ต้องเล็กกว่ามากตามการลดลง {f(abs(R['fft']['slopeDb']), 0)} dB/decade) "
        "จึงน่าจะมาจากการวัดของ Encoder หรือการสั่นพ้องทางกล ซึ่งยังไม่ได้ตรวจสอบ "
        "ตัวกรองที่ f_{c} = 10 Hz ลดเส้นจาก PWM ตั้งแต่ 50 Hz ขึ้นไปได้มากกว่า 28 dB แต่ลดเส้นจากการหมุนของเพลา (ประมาณ 16 Hz) ได้เพียงประมาณ 9 dB และลด Ripple "
        f"ที่ PWM 5 – 10 Hz ซึ่งอยู่ใน Passband ไม่ได้ ส่วนที่ PWM 100 Hz หลังกรองเหลือ {f(fl['filteredSD'], 2)} rad/s ต่ำกว่า Ripple ขั้นต่ำของสัญญาณดิบ "
        "การลด f_{c} หรือเพิ่มอันดับ "
        "จะลดทอนได้มากขึ้นแต่เพิ่มเวลาหน่วงและ Phase Lag ซึ่งมีผลต่อเสถียรภาพเมื่อใช้ความเร็วนี้ในระบบควบคุมแบบป้อนกลับ ความเร็วคำนวณจากพัลส์ของ Encoder ภายในเฟิร์มแวร์ "
        "การกรองจึงทำได้เฉพาะแบบดิจิทัล และสัญญาณหลังกรองจากโมเดลที่ตรงกับตัวกรองที่ออกแบบแสดงว่าตัวกรองที่สร้างทำงานถูกต้อง"))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "ถ้านำความเร็วไปใช้ควบคุมแบบป้อนกลับ ควรเลือก f_{c} จาก Bandwidth ที่ต้องการและตรวจสอบ Phase Margin และอาจใช้ Notch Filter ที่ติดตามความถี่การหมุนเพื่อลดเส้นจากเพลา",
    ])
    doc.add(h_sec("อ้างอิง"))
    refs([REF["lec45"], REF["amt"]])

    # ==========================================================================================
    # APPENDIX A  program and control in each mode
    # ==========================================================================================
    doc.fig_n = doc.tab_n = 0
    doc.prefix = "ก."
    doc.add(h_lab("ภาคผนวก ก โปรแกรม Simulink และการควบคุมในแต่ละโหมด", page_break=True))
    doc.add(body(
        f"โมเดล MotorXploer_dcmotorlab.slx ({FIG['sim']}) พัฒนาต่อจาก MotorXploer.slx ของผู้สอน ทำงานแบบ Fixed-step 1 ms และสื่อสารกับเฟิร์มแวร์ motorxplorer.bin บน Nucleo STM32G474RE "
        "ผ่าน ST-Link Virtual COM Port ที่ 2,000,000 bps ด้วยบล็อก Host Serial ของ Waijung ส่วนที่เพิ่มขึ้นมี 3 ส่วน คือ (1) Experiment Scheduler ซึ่งเป็น MATLAB Function ที่รับเวลาจาก Clock "
        "และค่า Exp Mode แล้วสร้างคำสั่ง PWM Range (−65535 ถึง +65535) และ Motor Frequency ตามตารางเวลาของแต่ละการทดลอง พร้อมสัญญาณกำกับ Duty (%), step_id และ is_steady "
        f"(เป็น 1 ในช่วงสภาวะคงตัวที่ใช้หาค่าเฉลี่ย) (2) Current (ADC to A) ซึ่งแปลงค่า ADC ของ PA1 เป็นกระแสด้วยสมการที่ {EQ['sens']} และ (3) Low-Pass Filter แบบ Butterworth อันดับ 2 "
        "ความถี่ตัด 10 Hz สำหรับสัญญาณกระแสและความเร็ว สัญญาณทั้งหมดบันทึกด้วย Simulation Data Inspector แล้ว Export เป็นไฟล์ .mat การใช้ตารางเวลาเดียวกันทุกครั้งทำให้การทดลองซ้ำเหมือนกันทุกครั้ง "
        f"โปรแกรมวิเคราะห์ข้อมูลที่เขียนเพิ่มสรุปใน{TAB['code']}"))
    # two crops of App_simulink_model.png (App_simulink_model_scheduler.png, App_simulink_model_interface.png) stacked as
    # (a) and (b); the model's "Exp Mode guide" note is left out (Table ก.1 lists the schedules in use)
    fig("sim", "App_simulink_model_split.png",
        "โมเดล MotorXploer_dcmotorlab.slx (a) Experiment Scheduler (b) รับ-ส่งข้อมูล แปลงค่ากระแส และตัวกรอง", 6.6)
    doc.add(body(
        "โหมด Sign-Magnitude: ค่า PWM Range ที่มีเครื่องหมายถูกส่งให้เฟิร์มแวร์ ซึ่งใช้ขนาดเป็น Duty Cycle ของสัญญาณ PWM ที่ขา PC7 (TIM8_CH2 ต่อเข้าขา PWM1 ของ MDD20A) "
        "และใช้เครื่องหมายกำหนดระดับของขา PC6 (ต่อเข้าขา DIR1) ความถี่ PWM กำหนดด้วย Motor Frequency เมื่อจบการทดลอง StopFcn ของโมเดลจะส่ง PWM Range = 0 เพื่อหยุดมอเตอร์"))
    doc.add(body(
        "โหมด Locked Anti-Phase: สลับสายให้ PC7 ต่อเข้าขา DIR1 และ PC6 ต่อเข้าขา PWM1 แล้ว Scheduler แปลงคำสั่ง $u$ (−100 ถึง +100%) เป็น Duty ของสัญญาณ PWM ที่ขา DIR1 เท่ากับ $(50 − u/2)%$ (แรงดันคร่อมมอเตอร์เป็น $+V_{dd}$ เป็นเวลา $(50 + u/2)%$ ของคาบ) "
        "โดยส่งเป็นค่าลบเพื่อให้ PC6 เป็น High (เปิด Bridge) ก่อนเริ่มแต่ละขั้น Scheduler จะส่งค่าเดียวกันเป็นค่าบวก (PC6 เป็น Low, Bridge อยู่ในสถานะ Brake) "
        f"เพื่อ Pre-load ค่า Duty ให้ Timer ล่วงหน้าอย่างน้อย 2.5 คาบ PWM มอเตอร์จึงไม่กระชากด้วยค่า Duty ของขั้นก่อนหน้า ตารางเวลาของแต่ละ Exp Mode แสดงใน{TAB['exp']} และ{FIG['sched']} "
        f"วงจร Sallen-Key ที่ใช้จำลอง Low-Pass Filter แสดงใน{FIG['sk']}"))
    tab("exp", "Exp Mode ของ Experiment Scheduler ที่ใช้ในรายงาน",
        ["Exp Mode", "โหมดขับ", "ตารางเวลา", "ใช้ในการทดลองที่"],
        [["2 (และ −2)", "SM", "พัก 2 s แล้วป้อน Duty 5 – 40% ครั้งละ 5% และ 50 – 100% ครั้งละ 10% ขั้นละ 8 s (is_steady: 3.5 – 7.9 s ของแต่ละขั้น) ค่า −2 คือหมุนกลับทิศ", "2, 3, 5"],
         ["7", "SM", "คำสั่ง −100 ถึง +100% ครั้งละ 10% ขั้นละ 3 s แล้วพัก 1 s (StopTime 87 s)", "3, 4, 5"],
         ["17", "LAP", "เหมือน Exp Mode 7 แต่ส่ง Duty $(50 − u/2)%$ พร้อม Pre-load ก่อนทุกขั้น (สลับสาย PC6/PC7)", "4"],
         ["0 (Manual)", "SM", "กำหนด PWM Range และ Motor Frequency ด้วยมือ ใช้กับโมเดล Stall (บันทึก Filtered Current ครั้งละ 5 s) และการ Calibrate", "1, 2"]],
        [1500, 1100, 5446, 1700], ["center", "center", "left", "center"])
    fig("sched", "F22_experiment_schedules.png", "ตารางเวลาของคำสั่งที่ใช้ (a) No-load Steps (b) Bipolar Sweep แบบ Sign-Magnitude และ (c) แบบ Locked Anti-Phase", 6.2)
    sk = sallen_key_numbers()
    fig("sk", sallen_key_split(),
        "Low-Pass Filter แบบ Sallen-Key (R_{1} = R_{2} = 11.3 kΩ, C_{1} = 1 µF, C_{2} = 2 µF) (a) แบบจำลองใน Simscape เทียบกับตัวกรองดิจิทัลที่สมมูลกัน "
        "(b) ความเร็วดิบที่บันทึกจริงผ่านวงจรและตัวกรองดิจิทัลช่วงเปลี่ยน Duty จาก 40% เป็น 50% ที่ PWM 100 Hz และ (c) ผลต่าง ซึ่งมี "
        f"RMS {f(sk['rms'], 2)} rad/s สูงสุด {f(sk['max'], 2)} rad/s โดยวงจรช้ากว่า {f(sk['lag'], 1)} ms (ราว 0.5 ms มาจากการคงค่าแต่ละตัวอย่างไว้ 1 ms)", 6.6)
    tab("code", "โปรแกรมวิเคราะห์ข้อมูลที่เขียนเพิ่ม (โฟลเดอร์ Scripts และ report generation scripts)",
        ["ไฟล์", "หน้าที่"],
        [["current_calibration.m", "สมการแปลงค่า ADC เป็นกระแส (เลือกผล Calibrate ตามเวลาที่บันทึกไฟล์)"],
         ["read_noload_run.m, noload_steps.m", "อ่านไฟล์ No-load และหาค่าเฉลี่ยของความเร็วและกระแสในช่วง is_steady ของแต่ละขั้น โดยลบค่าศูนย์ของไฟล์นั้น"],
         ["stall_runs.m", "อ่านไฟล์ Stall แปลงค่าที่อ่านจาก Digital Scale เป็นแรงบิด และหาค่าศูนย์ของกระแสจากจุดตัดแกนที่ Duty 0%"],
         ["round2_figures.m", "อ่าน Bipolar Sweep ของทั้งสองโหมด หาค่าเฉลี่ย Ripple และ Dead Band ของแต่ละความถี่"],
         ["analyze_lap_sm.m", f"อ่านการกวาดความถี่ PWM ของ LAP (21 พ.ย.) และหาแอมพลิจูดของกระแสที่ความถี่ PWM สำหรับ Fit แบบจำลอง RL ของขดลวด ({ax(TAB['check'])})"],
         ["requirement_figures.m, lab21_report_data.m", "คำนวณค่าคงที่ของมอเตอร์ Characteristic Curve ประสิทธิภาพ FFT และ Bode Plot สร้างรูปทั้งหมด และส่งออกตัวเลขที่ใช้ในรายงาน"],
         ["sallen_key_check.m", "จำลองวงจร Sallen-Key ใน Simscape ด้วยความเร็วที่บันทึกจริง และเทียบกับตัวกรองดิจิทัล (รูปที่ ก.3)"],
         ["lab21_diagrams.py, build_lab21_report.py", "วาดแผนภาพประกอบ และประกอบรายงานจากรูปและตัวเลขที่ส่งออก"]],
        [3300, 6446], ["left", "left"])

    # ==========================================================================================
    # APPENDIX B  checks of the data, repetition, further figures
    # ==========================================================================================
    doc.fig_n = doc.tab_n = 0
    doc.prefix = "ข."
    doc.add(h_lab("ภาคผนวก ข การตรวจสอบความสมเหตุสมผลของข้อมูล การทำซ้ำ และรูปเพิ่มเติม", page_break=True))
    # the introduction is split around Table ข.1 so that the table (with its RL-model row) still fits on the page
    # under the headings and the first sentence
    doc.add(body(f"ก่อนวิเคราะห์ ได้ตรวจสอบข้อมูลที่บันทึกกับทฤษฎี Datasheet และการวัดอิสระอื่น ดัง{TAB['check']}"))
    tab("check", "การตรวจสอบความสมเหตุสมผลของข้อมูล",
        ["รายการ", "วิธีตรวจสอบ", "ผล"],
        [["สเกลของความเร็ว", "ขั้นที่เล็กที่สุดของค่าความเร็ว และเทียบกับ Stepper Motor บนเพลาและ Encoder เดียวกัน (Lab 2.2, Full Step 400 Hz)",
          f"${f(R['encoder']['stepRadS'], 3)}[ rad/s] = 2π/(8192 × 1[ ms])$ ตรงกับ AMT103-V 2048 PPR × 4 และวัดได้ {f(DS['stepper_meas_rpm'], 3)} ± {f(DS['stepper_sd_rpm'], 3)} rpm "
          f"จากทฤษฎี {DS['stepper_theory_rpm']} rpm"],
         ["สเกลของกระแส", "Calibrate กับ DC Power Supply ในโหมดกระแสคงที่ และเทียบกับ Datasheet",
          f"{f(mv2, 1)} mV/A เทียบกับ {f(ds2, 1)} mV/A ($N = 2$, 3.3 V) ส่วนผล Calibrate ของวันที่ 19 พ.ย. ซึ่งใช้กับชุด Stall ต่างกัน {f(cal_diff, 1)}%"],
         ["สเกลของแรงบิด", f"ค่าจาก Digital Scale × $g$ × {f(st['armMm'], 1)} mm และเทียบ K_{{m}} กับ K_{{b}} ซึ่งวัดจากข้อมูลคนละชุด",
          f"K_{{m}} = {f(kt['Kt'], 4)} ± {f(kt['ci'], 4)} N·m/A, K_{{b}} = {f(m2['Kb'], 4)} V·s/rad"],
         ["แบบจำลองทางไฟฟ้า", "$v_{in} − Ri = K_{b}ω$ ($v_{in} = D·V_{dd}$) ทุกขั้นที่มอเตอร์หมุน และ $Ri_{NL}/V_{dd}$ เทียบกับจุดตัดศูนย์ของความเร็ว",
          f"$R^{{2}}$ = {f(m2['R2'], 4)} ($n = {m2['nTurning']}$) และ {f(dead_th, 1)}% เทียบกับ {f(ln2['zeroDuty'], 1)}%"],
         ["แบบจำลอง RL\nของขดลวด",       # Scripts/lab21_report_data.m: LAP PWM-frequency sweep of 21 Nov, R-L pole x averaging window
          f"Fit แอมพลิจูดกระแสที่ความถี่ PWM จากการกวาดความถี่ของ LAP (21 พ.ย., {el['n']} จุด, 90 Hz – 8 kHz) ด้วยวงจร RL คูณการเฉลี่ยในบอร์ด",
          f"ความถี่หักมุม {el['cornerHz']:g} Hz ได้ $L$ = {f(el['LmH'], 2)} mH ($R$ จากการทดลองที่ 2), $L/R$ = {f(el['tauMs'], 2)} ms "
          f"และช่วงเฉลี่ย {f(el['windowMs'], 2)} ms คลาดเคลื่อน RMS {f(el['fitErrPct'], 0)}%"],
         ["การอนุรักษ์พลังงาน", "ประสิทธิภาพต้องต่ำกว่า 100% ทุกจุด และ K_{m} (ทางกล) ต้องไม่มากกว่า K_{b} (ทางไฟฟ้า) เกินความไม่แน่นอนของการวัด",
          f"ประสิทธิภาพสูงสุด {f(o2['etaMaxPct'], 1)}% ที่ {f(o2['currentA'], 2)} A; K_{{m}}/K_{{b}} = {f(kt['Kt'] / kb, 3)}"],
         ["ค่าศูนย์ของกระแสในชุด Stall",
          f"ไฟล์ที่ตั้งชื่อ Duty 0% จำนวน 2 ไฟล์อ่านได้ {f(st['namedZeroCount'], 1)} counts เท่ากับไฟล์ Duty 10% ที่ 20 kHz จึงนับเป็นการทำซ้ำของจุด 10%",
          f"ใช้จุดตัดแกนที่ Duty 0% = {f(st['zeroCount'], 1)} ± {f(st['zeroSE'], 1)} counts ซึ่งทำให้เส้น Stall Torque–กระแสผ่านจุดกำเนิด (จุดตัดแกน {f(kt['tau0'], 3)} N·m)"],
         ["ความคงที่ของ\nชุดทดลอง", f"ความเร็วที่ Duty 100% (ไม่มีการสวิตช์) ของการบันทึก No-load ทั้ง {sp100['n']} ครั้งตลอด {f(sp100['hours'], 1)} ชั่วโมง",
          f"{f(sp100['minSpeed'], 0)} – {f(sp100['maxSpeed'], 0)} rad/s (ครั้งแรก {f(sp100['firstSpeed'], 0)} สุดท้าย {f(sp100['lastSpeed'], 0)}) "
          f"จึงไม่สรุปผลของความถี่จากความต่างที่เล็กกว่า {f(100 * (sp100['maxSpeed'] / sp100['minSpeed'] - 1), 0)}%"],
         ["รุ่นของมอเตอร์", "เทียบกับ Datasheet ของ Nidec HG37-060-AA-00 ที่ตรงกับสเปกในคู่มือ",
          f"No-load Speed {thousands(rpm(c2['wNL']))} rpm เทียบกับ {DS['hg37_noload_rpm']} rpm จึงเป็น DC Motor ต่อตรง ไม่ใช่รุ่นที่มีชุดเฟือง"],
         ["การทำซ้ำ", "No-load และ Bipolar Sweep 5 ครั้งต่อจุด Stall 3 ครั้งต่อจุด และเทียบ No-load Steps กับ Bipolar Sweep ซึ่งบันทึกแยกกัน",
          f"SD ระหว่างการทำซ้ำ: ความเร็ว {f(min(rep['speedSD']), 1)} – {f(max(rep['speedSD']), 1)} rad/s กระแส {f(min(rep['currentSD']), 2)} – {f(max(rep['currentSD']), 2)} A "
          f"Stall Torque ที่ 100% {f(c2['tSsd'], 4)} N·m ({f(100 * c2['tSsd'] / c2['tS'], 1)}%) และความเร็วจากการบันทึกสองแบบต่างกัน "
          f"{f(dsets['devMin'], 1)} ถึง +{f(dsets['devMax'], 1)} rad/s ({FIG['rounds']})"]],
        [1900, 3900, 3946], ["left", "left", "left"])
    doc.add(body(
        f"{TAB['duty']} {TAB['motor']} และ{FIG['rkb']} ถึง {FIG['fftline']} "
        f"เป็นข้อมูลประกอบของการทดลองที่ 2 ถึง 5 {FIG['rep']} แสดงผลการทำซ้ำภายในแต่ละชุดข้อมูล และ{FIG['rounds']} เปรียบเทียบข้อมูล No-load จากการบันทึกสองแบบที่แยกกัน"))
    rows = []
    for d in (10, 20, 30, 50, 70, 100):
        k = nl2["duty"].index(d)
        rows.append([f"{d}", f(d * 0.12, 1), f"{f(nl2['speed'][k], 1)} ({f(nl2['speedMin'][k], 1)} – {f(nl2['speedMax'][k], 1)})",
                     f"{f(nl2['current'][k], 2)} ({f(nl2['currentMin'][k], 2)} – {f(nl2['currentMax'][k], 2)})", f(nl2["speedSD"][k], 2)])
    tab("duty", "ความเร็วและกระแส No-load ที่ Duty Cycle ต่าง ๆ (21 พ.ย.): ค่ามัธยฐานของความถี่ PWM 8 ค่า (ต่ำสุด – สูงสุดระหว่างความถี่) และ SD ระหว่างการทำซ้ำ 5 ครั้ง (การทดลองที่ 3)",
        ["Duty (%)", "แรงดันเฉลี่ย (V)", "ความเร็ว (rad/s)", "กระแส (A)", "SD ระหว่างการทำซ้ำ (rad/s)"],
        rows, [1100, 1500, 2700, 2500, 1946])
    tab("motor", "ค่าที่วัดได้ของมอเตอร์บนชุดทดลองที่ 12 V เทียบกับ Datasheet ของ Nidec HG37-060-AA-00 ซึ่งตรงกับค่าพิกัดในคู่มือ "
        "(12 V, 20 N·cm, 70 rpm; ค่าที่เพลาขาออกของชุดเฟือง; การทดลองที่ 2)",
        ["ปริมาณ", "ค่าที่วัดได้", "Datasheet"],
        [["No-load Speed", f"{f(c2['wNL'], 1)} rad/s ({thousands(rpm(c2['wNL']))} rpm)", f"{DS['hg37_noload_rpm']} rpm"],
         ["No-load Current (A)", f(c2["iNL"], 2), f(DS["hg37_noload_a"], 3)],
         ["Stall Torque (N·m), Stall Current (A)", f"{f(c2['tS'], 3)} ± {f(c2['tSsd'], 3)}, {f(c2['iS'], 2)} ± {f(c2['iSsd'], 2)} (ชุด Stall 18 พ.ย.)",
          f"{f(DS['hg37_stall_nm'], 2)}, {f(DS['hg37_stall_a'], 1)}"],
         ["$R$ (Ω), K_{b} (V·s/rad)",f"{f(m2['R'], 2)}, {f(m2['Kb'], 4)}", f"{f(12 / DS['hg37_stall_a'], 0)} (12 V / Stall Current), –"],
         ["K_{m} (N·m/A)", f"{f(kt['Kt'], 4)} ± {f(kt['ci'], 4)}", "–"],
         ["กำลังขาออกสูงสุด (W), ประสิทธิภาพสูงสุด (%)", f"{f(pmax, 1)}, {f(ocf['etaMaxPct'], 1)} – {f(o2['etaMaxPct'], 1)}",
          f"{f(DS['hg37_stall_nm'] * DS['hg37_noload_rpm'] * 2 * math.pi / 60 / 4, 1)} ($τ_{{ST}}ω_{{NL}}/4$), –"]],
        [3600, 3600, 2546], ["left", "center", "center"])
    fig("rkb", "F01_dc_motor_model_resistance_and_back_emf.png",
        "(a) กระแสขณะโรเตอร์หยุดนิ่งสำหรับหา $R$ และ (b) Back-EMF เทียบกับความเร็วสำหรับหา K_{b} (ข้อมูล No-load 21 พ.ย., การทดลองที่ 2)", 6.0)
    fig("opt", "F05_maximum_efficiency_12V.png", "จุดทำงานที่ให้ประสิทธิภาพสูงสุดที่ 12 V เทียบกับ (a) แรงบิดโหลด และ (b) ความเร็ว เส้นทึบ: เส้นตรงระหว่างจุดที่วัดได้ เส้นประ: กรณีแรงเสียดทานคงที่ (การทดลองที่ 2)", 6.0)
    fig("pwm", "F07_pwm_and_duty_cycle_principle.png",
        "หลักการของ PWM และ Duty Cycle ที่ความถี่ PWM 10 Hz (a) แรงดันที่ป้อน (วาดจากคำสั่ง) (b) กระแสที่วัดได้ และ (c) ความเร็วที่วัดได้ (การทดลองที่ 3)", 6.0)
    fig("msp", "F13_sm_vs_lap_speed.png", "ความเร็วเทียบกับคำสั่ง (Duty Cycle) ของ Sign-Magnitude และ Locked Anti-Phase ที่ความถี่ PWM 5 Hz – 20 kHz (การทดลองที่ 4)", 6.0)
    fig("mrip", "F14_sm_vs_lap_current_ripple.png", "Ripple ของกระแสเทียบกับคำสั่งของ Sign-Magnitude และ Locked Anti-Phase ที่ความถี่ PWM 5 Hz – 20 kHz (การทดลองที่ 4)", 6.0)
    fig("fftline", "F16c_pwm_line_against_pwm_frequency.png",
        "ขนาดของเส้นที่ความถี่ PWM ในสเปกตรัมของสัญญาณความเร็วดิบ เทียบกับความถี่ PWM ของทั้งสองโหมดการขับ (การทดลองที่ 5)", 4.2)
    fig("rep", "F19_repeatability_inside_each_set.png", "ส่วนเบี่ยงเบนมาตรฐานระหว่างการทำซ้ำ 5 ครั้งของ (a) ความเร็ว และ (b) กระแส ที่แต่ละความถี่ PWM", 6.0)
    fig("rounds", "F20_repeatability_between_round2_data_sets.png", "ความเร็วและกระแส No-load จาก No-load Steps เทียบกับ Bipolar Sweep ซึ่งบันทึกแยกกัน (21 พ.ย.)", 6.0)
    return doc


LEFTOVER = re.compile(r"TODO|TBD|XXX|xxx|\bnan\b|\bNaN\b|\bNone\b|\{[a-z_]+\}")


def self_check(path, doc):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        names = set(z.namelist())
    text = " ".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", xml))
    placeholder = "นาย/นางสาว xxx xxx"                  # student lines left as in the template
    if placeholder in text:
        print("  note: the cover still carries the template's student lines (use --author to fill them in)")
    bad = sorted(set(LEFTOVER.findall(text.replace(placeholder, ""))))
    rids = set(re.findall(r'r:embed="([^"]+)"', xml))
    missing = [m for _, _, m in doc.images if f"word/media/{m}" not in names]
    print(f"{os.path.basename(path)}: {len(text):,} characters of text, {len(doc.images)} figures, {len(re.findall('<w:tbl>', xml))} tables, "
          f"{len(re.findall('<m:oMath>', xml))} equations")
    if bad:
        print("  leftover markers in the text:", bad)
    if missing or not {f"rIdFig{i + 1}" for i in range(len(doc.images))} <= rids:
        print("  image problem:", missing)
    return not bad and not missing


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Lab 2.1 DC motor report (.docx).")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--template", default=TEMPLATE)
    ap.add_argument("--author", action="append", help='cover line, e.g. --author "นาย ก ข 68340500000" (repeatable)')
    ap.add_argument("--no-settle", action="store_true", help="leave every figure and table exactly where the text places it")
    ap.add_argument("--float-figures", action="store_true",
                    help="experimental, not checked in Word: body figures float to the top or bottom of their page")
    args = ap.parse_args(argv)
    R = load_results()
    def make(p0):
        doc = build(Doc(FIG_DIR, args.float_figures), R, p0, args.author or AUTHORS)
        if not args.no_settle:
            for note in doc.settle():
                print(note)
        return doc

    doc = write_docx(args.template, args.out, make)
    ok = self_check(args.out, doc)
    print("written:", args.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

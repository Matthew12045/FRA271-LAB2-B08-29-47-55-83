#!/usr/bin/env python3
"""Lab 2.3 (Brushless DC motor) body and appendix subsections of the Group B08 Lab 2 report.

Same WordprocessingML primitives and typography as Lab 2.1 and 2.2 (lab21_docx.py). Wherever one
screenshot can show the point, the figure is the oscilloscope screenshot itself (Bocchi folder,
unchanged, two per figure side by side). Drawn figures only for what no screenshot shows: the ideal
six-step / FOC diagram (lab23_diagrams.py) and the trends across speeds (Scripts/lab23_report_data.py). Every measured number is read from Figures/lab23_report/lab23_results.json
(Scripts/lab23_bldc_scope.py and Scripts/lab23_report_data.py), except the span between two Low
segments of a phase, which is read per screenshot from lab23_scope.json (seg_deg['not_low']), and
the second round of 27 Nov 2026 (floating periods measured with cursors at 3,000 and 6,000 rpm),
which is read from lab23_round2.json (Scripts/lab23_round2.py).

Figure, table and equation numbers continue from whatever the document already holds, so the same
code builds the standalone Lab 2.3 report (build_lab23_report.py) and the combined report
(build_lab2_report_B08.py).
"""
import json
import os
import re

from lab21_docx import (
    EMU_PER_IN,
    Head,
    make_table,
    PRINTABLE_W,
    body,
    caption_xml,
    h_exp,
    h_lab,
    h_sec,
    image_xml,
    p,
    plain,
    png_size,
    rich,
)
from lab21_layout import Unit

HERE = os.path.dirname(os.path.abspath(__file__))
DC_ROOT = os.path.dirname(HERE)
SHOT_DIR = os.path.join(DC_ROOT, "Bocchi")
FIG_DIR = os.path.join(DC_ROOT, "Figures", "lab23_report")
RESULTS = os.path.join(FIG_DIR, "lab23_results.json")
SCOPE = os.path.join(FIG_DIR, "lab23_scope.json")
ROUND2 = os.path.join(FIG_DIR, "lab23_round2.json")
SPEEDS = ["1800", "3600", "5400", "7200", "9000", "-3600"]
LOW_MIN_DEG = 90     # a Low segment shorter than this starts at the left edge of the screen (cut off), not used
# Dead time TIM1 really gets: SW_DEADTIME_NS = 850 is 289 counts at 170 MHz (> 255), so parameters_conversion.h
# encodes DEAD_TIME_COUNTS = 72 + 128 = 200 and main.c writes DeadTime = 200/2 = 100, i.e. DTG = 100 = 100/170 MHz
DEAD_TIME_S = 588e-9

# One line per entry (template: "อ้างอิง (ใส่แค่ Link)"). The Microchip links were checked to open; the
# st.com pages could not be checked from here, so the ST entries keep their titles.
REF23 = {
    "manual": "คู่มือปฏิบัติการรายวิชา FRA271 LAB 2: Actuators (2026)",
    "lec13": "เอกสารประกอบการสอนรายวิชา FRA271 Lecture 13: Actuator 03 (2026)",
    "um1996": "ST UM1996: Getting started with X-NUCLEO-IHM08M1 (User manual)",
    "an1946": "ST AN1946: Sensorless BLDC motor control and BEMF sampling methods with ST7MC",
    "an885": "Microchip AN885 (2003). https://ww1.microchip.com/downloads/en/AppNotes/00885a.pdf",
    "an1078": "Microchip AN1078 (2010). https://ww1.microchip.com/downloads/en/AppNotes/01078B.pdf",
    "repo": "FRA271 Lab 2 Starter Repository. https://github.com/MINIFI2548/FRA271_LAB2_ACTUATOR_FRAB12",
}


def appendix_refs(fw_table, first_app_b_fig, caps_table):
    """Labels of the Lab 2.3 appendix items the body refers to: the firmware table (appendix ก), the
    capture table, the table of the second round that follows it ("r2") and the three screenshot
    figures of appendix ข. build_lab23_app_a/b assert that they come out so. build_lab23_body adds
    the label of its waveform figure ("wave")."""
    pre, n = first_app_b_fig.rsplit(".", 1)
    n = int(n)
    tpre, tn = caps_table.rsplit(".", 1)
    return dict(fw=fw_table, caps=caps_table, r2=f"{tpre}.{int(tn) + 1}",
                pairs=f"{pre}.{n}", more=f"{pre}.{n + 1}", high=f"{pre}.{n + 2}")


def f(x, d=1):
    return f"{x:,.{d}f}"


def fsign(x, d=1):
    r = round(x, d)
    return ("+" if r > 0 else "−" if r < 0 else "") + f"{abs(r):,.{d}f}"


_NB = "\u00a0"


def nbsp(text):
    """Text for rich(): non-breaking spaces where a line break would split a phase label or a number
    from its unit, outside equations; inside $...$ equations [..] becomes upright text (units)."""
    parts = re.split(r"(\$[^$]+\$)", text)
    for k, part in enumerate(parts):
        if part.startswith("$") and part.endswith("$") and len(part) > 1:
            parts[k] = re.sub(r"\[([^\]]*)\]", r"\\text{\1}", part)
        else:
            part = re.sub(r"(?<![A-Za-z0-9])([A-Za-zα-ωΑ-Ω])_\{([^{}]*)\}", r"$\1_{\2}$", part)  # symbols -> equations
            part = re.sub(r"เฟส (\d)", "เฟส" + _NB + r"\1", part)
            parts[k] = re.sub(r"(\d) (rpm/V|rpm|ms|µs|Hz|kHz|V|นาที)(?![A-Za-z])", r"\1" + _NB + r"\2", part)
    return "".join(parts)


def tbody(text):
    return body(nbsp(text))


def rpm_txt(s):
    v = int(s)
    return ("−" if v < 0 else "") + f"{abs(v):,}"


def load_lab23_results(path=RESULTS):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_lab23_round2(path=ROUND2):
    """Second round (27 Nov 2026): floating periods and one period measured with the cursors at
    3,000 and 6,000 rpm, and the same spans as the program found them (Scripts/lab23_round2.py)."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def not_low_by_speed(path=SCOPE):
    """Mean span (°) from the edge where a phase leaves Low to the edge where it returns to Low
    (t_r + High + t_f), per set speed, over every screenshot. Both edges of each span were found on
    screen (lab23_bldc_scope.py seg_deg['not_low']), unlike the start of High, which the floating ramp
    reaches at high duty."""
    with open(path, encoding="utf-8") as fh:
        recs = json.load(fh)["records"]
    out = {}
    for s in SPEEDS:
        xs = [x for r in recs if str(r["speed_set_rpm"]) == s for x in r["seg_deg"]["not_low"]]
        out[s] = sum(xs) / len(xs)
    return out


def low_segments(C, s):
    """Low lengths (°) of the captures at set speed s, without the ones cut off at the screen edge."""
    return [x for c in C if str(c["speed_set"]) == s for x in c["low_deg"] if x >= LOW_MIN_DEG]


def shot(name):
    return os.path.join(SHOT_DIR, name)


# ----------------------------------------------------------------------------- screenshots, two per figure

def _pair_table(cells):
    w = PRINTABLE_W // 2
    tblpr = (f'<w:tblPr><w:tblW w:w="{2 * w}" w:type="dxa"/><w:jc w:val="center"/>'
             '<w:tblBorders><w:top w:val="nil"/><w:left w:val="nil"/><w:bottom w:val="nil"/><w:right w:val="nil"/>'
             '<w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders><w:tblLayout w:type="fixed"/>'
             '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="45" w:type="dxa"/>'
             '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="45" w:type="dxa"/></w:tblCellMar></w:tblPr>')
    grid = f'<w:tblGrid><w:gridCol w:w="{w}"/><w:gridCol w:w="{w}"/></w:tblGrid>'
    tcs = "".join(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr>{c}</w:tc>' for c in cells)
    return f"<w:tbl>{tblpr}{grid}<w:tr><w:trPr><w:cantSplit/></w:trPr>{tcs}</w:tr></w:tbl>"


def figure_pair(doc, items, title, width_in=2.85):
    """Two screenshots side by side, each with its own '(a) ...' line, and one numbered caption."""
    cells = []
    for path, sub in items:
        w, h = png_size(path)
        cx = int(width_in * EMU_PER_IN)
        cy = int(round(cx * h / w))
        idx = len(doc.images) + 1
        rid = f"rIdFig{idx}"
        doc.images.append((rid, path, f"lab21_fig{idx}.png"))
        cells.append(image_xml(rid, cx, cy, 300 + idx, os.path.basename(path), before=0)
                     + "".join(p(rich(nbsp(ln), sz=28), before=20 if i == 0 else 0, after=0, jc="center", keep_next=True)
                               for i, ln in enumerate(sub.split("\n"))))
    doc.fig_n += 1
    label = f"รูปที่ {doc.prefix}{doc.fig_n}"
    doc.add(Unit(_pair_table(cells) + caption_xml(label, nbsp(title), before=40, after=120)))
    return label


def _labels(doc, figs, tabs, eqs=()):
    F = {k: f"รูปที่ {doc.prefix}{doc.fig_n + i + 1}" for i, k in enumerate(figs)}
    T = {k: f"ตารางที่ {doc.prefix}{doc.tab_n + i + 1}" for i, k in enumerate(tabs)}
    E = {k: doc.eq_n + i + 1 for i, k in enumerate(eqs)}
    return F, T, E


# ----------------------------------------------------------------------------- body

def build_lab23_body(doc, R, refs):
    FIG, TAB, EQ = _labels(doc, ["theory", "wave", "dir", "trend"], ["cmp", "res"],
                           ["freq", "duty", "float", "park"])
    A = refs
    refs["wave"] = FIG["wave"]
    refs["eq_float"] = EQ["float"]

    def fig(key, items, title):
        assert figure_pair(doc, items, title) == FIG[key], key

    def fig1(key, name, title, width_in):
        assert doc.figure(os.path.join(FIG_DIR, name), nbsp(title), width_in=width_in) == FIG[key], key

    def tab(key, title, headers, rows, widths, aligns=None):
        assert doc.table(nbsp(title), [nbsp(h) for h in headers], [[nbsp(c) for c in r] for r in rows], widths, aligns) == TAB[key], key

    def eq(key, expr):
        assert doc.eq(expr) == EQ[key], key

    by, Fi, C = R["by_speed"], R["fits"], R["captures"]
    cvt, fvr = R["cursor_vs_trace"], R["fall_vs_rise"]
    b18, b36, b54, b72, b90, br = (by[s] for s in SPEEDS)
    cap = {(c["speed_set"], c["repeat"]): c for c in C}
    c18, c36, cr36 = cap[(1800, 1)], cap[(3600, 1)], cap[(-3600, 1)]
    cur18 = {cu["pair"]: cu for cu in c18["cursors"]}
    cur36 = {cu["pair"]: cu for cu in c36["cursors"]}
    curr = {cu["pair"]: cu for cu in cr36["cursors"]}
    fwd_lo = ("1800", "3600", "5400", "7200")
    err_lo = [by[s]["speed_err_pct"] for s in fwd_lo]
    bad3 = [s for s in SPEEDS if abs(by[s]["speed_err_pct"]) > 2]
    lag_lo = [x for s in ("1800", "3600", "5400") for k in ("12", "23", "31") for x in by[s]["lag_range"][k]]
    lag_rev = [x for k in ("13", "32", "21") for x in br["lag_range"][k]]
    lag72 = [x for k in ("12", "23", "31") for x in by["7200"]["lag_range"][k]]
    dev_hi = max(abs(x - 120) for s in ("7200", "9000") for k in ("12", "23", "31") for x in by[s]["lag_range"][k])
    rise_lo = [by[s]["rising_mean"] for s in SPEEDS if s != "9000"]
    fall_lo = [by[s]["falling_mean"] for s in SPEEDS if s != "9000"]
    low_all = [sum(v) / len(v) for s in SPEEDS for v in [low_segments(C, s)]]
    nl = not_low_by_speed()
    high_est = {s: nl[s] - by[s]["rising_mean"] - by[s]["falling_mean"] for s in SPEEDS}   # High = (t_r + High + t_f) − t_r − t_f
    high_lo = [high_est[s] for s in SPEEDS if s != "9000"]
    dt_pct = 100 * DEAD_TIME_S * R["f_pwm"]                 # programmed dead time as % of the PWM period (Table ก.6)

    def sd_pred(b):
        # once-per-PWM sampling: each edge late by U(0, 360 f_e/f_PWM); a Floating window is the difference
        # of two such delays, plus the pixel step of both edges
        return (2 * b["pwm_deg_meas"] ** 2 / 12 + 2 * b["px_deg"] ** 2 / 12) ** 0.5
    sd_pred18, sd_pred90 = sd_pred(b18), sd_pred(b90)
    assert all(0.4 < sd_pred(b) / b["phase_jitter_sd"] < 0.65 for b in (b18, b90)), "text says about half"
    n_app = 1 + sum(1 for x in doc.el if isinstance(x, Head) and re.search(r">LAB 2\.\d", x))
    refs["app_a"] = f"ภาคผนวก ก.{n_app}"       # one appendix subsection per lab, in lab order
    asym18 = b18["rising_mean"] - b18["falling_mean"]
    asym72 = b72["rising_mean"] - b72["falling_mean"]
    asym72_pred = asym18 * b18["speed_mean"] / b72["speed_mean"]
    duty90 = by["9000"]["duty_all"]
    order = sorted(C, key=lambda c: c["order"])
    up = [c for c in order if c["previous_set"] is not None and c["speed_set"] > 0 and c["previous_set"] > 0
          and c["speed_set"] > c["previous_set"]]
    up_neg = all(c["speed"] < c["speed_set"] for c in up)
    e90 = [100 * (c["speed"] / 9000 - 1) for c in order if c["speed_set"] == 9000]
    e18 = [100 * (c["speed"] / 1800 - 1) for c in order if c["speed_set"] == 1800]
    t0, t1 = order[0]["time"], order[-1]["time"]
    kv = round(Fi["kv"], -1)
    n18 = 60e6 / (7 * c18["period_us"])
    R2 = load_lab23_round2()
    r30, r60 = R2["by_speed"]["3000"], R2["by_speed"]["6000"]
    asym60 = r60["cursor_asym_deg"]                          # cursors, second round
    asym60_pred = asym18 * b18["speed_mean"] / r60["speed_mean"]

    doc.add(h_lab("LAB 2.3: Brushless DC Motor", page_break=True))
    doc.add(h_exp("การทดลองที่ 1 สัญญาณ 3 เฟสของ BLDC Motor ที่ขับแบบ 6-Step ด้วย Back EMF Sensing และความสัมพันธ์ระหว่างความถี่กับความเร็วรอบ"))

    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่ออธิบายสัญญาณ 3 เฟส, Hall Sensor เทียบกับ Back EMF Sensing และ 6-Step เทียบกับ FOC",
        "เพื่อวิเคราะห์สัญญาณ Trapezoidal, ช่วง Floating/Conducting, Zero Crossing, Phase Shift และลำดับเฟส",
        "เพื่อคำนวณความเร็วจากความถี่ของ BEMF และวิเคราะห์สาเหตุที่ผลต่างจากกรณีอุดมคติ",
    ])

    doc.add(h_sec("สมมติฐาน"))
    doc.numbered([nbsp(t) for t in [
        "ในหนึ่งคาบไฟฟ้า แต่ละเฟสต่อเข้าบัสด้วย PWM (High) 120° ต่อลงกราวด์ (Low) 120° และไม่ต่อกับสวิตช์ (Floating) 2 ช่วง ช่วงละ 60° "
        "ในช่วง Floating จะเห็น BEMF เป็นเส้นลาด และ Zero Crossing อยู่กลางช่วง",
        "สามเฟสเลื่อนกัน 120° ทางไฟฟ้า เมื่อหมุนเดินหน้าเฟสจะเรียงลำดับ 1, 2, 3 และเมื่อกลับทิศจะเรียง 1, 3, 2",
        "มอเตอร์มี 7 คู่ขั้ว ความถี่ของสัญญาณจึงเป็น $f_{e} = 7n/60$ และความเร็วที่คำนวณจาก f_{e} ต่างจากค่าที่ตั้งไม่เกิน 2% เพราะมีลูปควบคุมความเร็ว",
        "Duty Cycle เพิ่มเป็นเส้นตรงตามความเร็ว เพราะ $D·V_{dc}$ ต้องเท่ากับ BEMF ($K_{V} = 1,000[ rpm/V]$)",
    ]])

    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", [nbsp(t) for t in ["ความเร็วที่ตั้ง 1,800 – 9,000 rpm ทีละ 1,800, −3,600 (กลับทิศ), 3,000 และ 6,000 rpm"]]),
        ("ตัวแปรตาม:", [nbsp(t) for t in ["คาบ $T$, ความถี่ f_{e}, ความเร็ว, Phase Shift, ความยาวช่วง Conducting/Floating และ Duty Cycle"]]),
        ("ตัวแปรควบคุม:", [nbsp(t) for t in [f"A2212 1000KV ไม่มีโหลด, X-NUCLEO-IHM08M1, เฟิร์มแวร์ BLDC Explorer (PWM 70 kHz), $V_{{dc}} ≈ {f(Fi['vbus'])}[ V]$ "
                           "(ตั้ง 12 V ตัดที่ 10 V และ 14 V), Probe 10X และบันทึก 3 ครั้งต่อความเร็ว"]]),
    ])

    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(tbody(
        f"A2212 เป็นแบบ Outrunner ที่มี $p = 7$ คู่ขั้ว ({A['fw']}) ขดลวดสามเฟสห่างกัน 120° ทางไฟฟ้า "
        f"จึงเกิด Back EMF (BEMF) รูปเดียวกันที่เลื่อนกัน 120° และแปรตามความเร็ว ({FIG['theory']}) หนึ่งรอบทางกลเท่ากับ $p$ คาบไฟฟ้า ความเร็วจึงหาได้จากความถี่ของสัญญาณเฟส (สมการที่ {EQ['freq']}) "
        "รูปของ BEMF ขึ้นกับการต่อขดลวดของสเตเตอร์ BLDC ได้รูปสี่เหลี่ยมคางหมู (Trapezoidal) ที่แบนช่วงละ 120° และลาดช่วงละ 60° ซึ่งเหมาะกับ 6-Step "
        "ส่วน PMSM กระจายขดลวดรอบสเตเตอร์จึงได้รูปไซน์ซึ่งเหมาะกับ FOC (AN885)"
    ))
    eq("freq", r"\theta_{e} = p\theta_{m} \comma f_{e} = pn/60 \comma n = 60f_{e}/p = 60/(pT)")
    doc.add(tbody(
        f"6-Step แบ่งหนึ่งคาบเป็น 6 Sector ละ 60° ({FIG['theory']}) แต่ละ Sector มีเฟสหนึ่งต่อเข้าบัส V_{{dc}} ด้วย PWM (H), เฟสหนึ่งต่อลงกราวด์ (L) และเฟสที่สาม Floating (F) "
        "กระแสจาก H ไป L สร้างสนามของสเตเตอร์ที่เลื่อนทีละ 60° และนำหน้าแม่เหล็กโรเตอร์ 60° – 120° จึงดึงโรเตอร์ให้หมุนตาม "
        "กระแสไหลเฉพาะสองเฟสที่ BEMF อยู่ที่ยอดแบน แรงบิดในอุดมคติจึงคงที่ ($T_{m} = 2EI/ω_{m}$) และการไล่ Sector ย้อนลำดับทำให้หมุนกลับทิศ "
        f"ความเร็วคุมด้วย Duty Cycle $D$ เพราะ $D·V_{{dc}}$ ต้องเท่ากับ BEMF ระหว่างสาย $n/K_{{V}}$ รวมกับแรงดันตก $V_{{0}}$ (สมการที่ {EQ['duty']})"
    ))
    eq("duty", r"DV_{dc} \approx \frac{n}{K_{V}} + V_{0}")
    doc.add(tbody(
        f"ตำแหน่งโรเตอร์หาได้ 2 วิธี ({TAB['cmp']}) คือ Hall Sensor 3 ตัวห่างกัน 120° ที่เปลี่ยนสถานะตามขั้วแม่เหล็กโรเตอร์ บอก Sector ได้ตั้งแต่หยุดนิ่ง (A2212 ไม่มี Hall Sensor) "
        "และ Back EMF Sensing ที่วัดแรงดัน v_{F} ของเฟส Floating เทียบกราวด์ ซึ่งสัมพันธ์กับ BEMF e_{F} (เทียบจุดนิวทรัล) "
        f"ตามสมการที่ {EQ['float']} (ตัวคูณ $3/2$ เมื่อ $e_{{1}} + e_{{2}} + e_{{3}} = 0$) Zero Crossing จึงคือจุดที่ $v_{{F}}$ ข้าม $V_{{dc}}/2$ ในช่วง PWM ON หรือ 0 V ในช่วง OFF "
        "ซึ่งอยู่กลางช่วง Floating ตัวควบคุมจึงรอ 30° แล้ว Commutate (AN1946) แต่ต้องเริ่มหมุนแบบ Open Loop เพราะ BEMF เป็นศูนย์ขณะหยุดนิ่ง"
    ))
    eq("float", r"v_{F} = \frac{V_{dc}}{2} + \frac{3}{2}e_{F} \text{ (PWM ON)} \comma v_{F} = \frac{3}{2}e_{F} \text{ (PWM OFF)}")
    fig1("theory", "D1_six_step_and_foc.png",
         "การขับแบบ 6-Step ในอุดมคติ: สถานะของแต่ละเฟสใน 6 Sector (H, F, L), BEMF ที่เลื่อนกัน 120° และ Zero Crossing ก่อนการ Commutate 30°", 5.0)
    doc.add(tbody(
        f"FOC จ่ายกระแสไซน์ทั้งสามเฟส โดยแปลงกระแสเป็นแกน α-β (Clarke) และแกน $d$-$q$ ที่หมุนตามโรเตอร์ (Park, สมการที่ {EQ['park']}, λ_{{m}} คือฟลักซ์ของโรเตอร์) "
        "จึงต้องรู้มุม θ_{e} จาก Encoder หรือ Observer แล้ว PI สองตัวคุม $i_{d} = 0$ (กระแสตั้งฉากกับฟลักซ์) และ i_{q} ตามแรงบิด "
        "เอาต์พุต v_{d}, v_{q} แปลงกลับเป็น v_{α}, v_{β} (Inverse Park) ให้ SVPWM เลือกเวกเตอร์แรงดันของ Inverter "
        f"เป็นแรงดันไซน์สามเฟส (AN1078, {TAB['cmp']})"
    ))
    eq("park", r"i_{d} = i_{α}\text{cos}\theta_{e} + i_{β}\text{sin}\theta_{e} \comma i_{q} = −i_{α}\text{sin}\theta_{e} + i_{β}\text{cos}\theta_{e} \comma T_{m} = \frac{3}{2}pλ_{m}i_{q}")
    tab("cmp", "เปรียบเทียบ Hall Effect Sensor กับ Back EMF Sensing และข้อดี-ข้อเสียของ 6-Step กับ FOC",
        ["หัวข้อ", "Hall Effect Sensor", "Back EMF Sensing"],
        [["สัญญาณที่ใช้", "รหัส 3 บิต 6 สถานะจากเซนเซอร์ 3 ตัว", "Zero Crossing ของแรงดันเฟส Floating"],
         ["ขณะหยุดนิ่ง", "รู้ Sector ทันที เริ่มหมุนด้วยแรงบิดเต็ม", "ไม่มี BEMF ต้องเริ่มแบบ Open Loop"],
         ["ฮาร์ดแวร์", "เซนเซอร์และสายเพิ่ม ติดตั้งต้องแม่นยำ", "วงจรแบ่งแรงดันกับ ADC ราคาถูก ไวต่อ PWM"],
         ["<b>หัวข้อ</b>", "<b>6-Step (Trapezoidal)</b>", "<b>FOC (Sinusoidal)</b>"],
         ["กระแสเฟส", "ครั้งละ 2 เฟส เฟสละ 120° เป็นช่วงสี่เหลี่ยม", "ไซน์ทั้ง 3 เฟสพร้อมกัน"],
         ["ตำแหน่งที่ต้องรู้", "6 จุดต่อคาบ (Hall หรือ Zero Crossing)", "มุม θ_{e} ต่อเนื่อง (Encoder หรือ Observer)"],
         ["แรงบิด", "Torque Ripple ทุก 60° มีเสียงและการสั่น", "เรียบ เงียบ ควบคุมแรงบิดได้แม่นยำ"],
         ["การคำนวณ", "น้อย: ตาราง 6 สถานะกับ PI ความเร็ว", "มาก: Clarke, Park, PI 2 ตัว, SVPWM, วัดกระแส"],
         ["งานที่เหมาะ", "พัดลม ปั๊ม (Lecture 13)", "หุ่นยนต์ CNC (Lecture 13)"]],
        [1700, 3900, 4146],
        ["left", "left", "left"],
    )

    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([nbsp(t) for t in [
        "ต่อ Adapter 24 V ตามคู่มือ (Step-down บนบอร์ดลดเป็นบัส 12 V) อัปโหลดเฟิร์มแวร์ BLDC Explorer แล้ว Connect ผ่าน Motor Pilot ของ MC Workbench",
        "ต่อมอเตอร์และ Probe CH1 – CH3 กับเฟส 1 – 3 ตั้งความเร็ว (ค่าลบเมื่อกลับทิศ) แล้วกด Start",
        "ปรับฐานเวลาให้เห็น 2 – 3 คาบ กด Run/Stop วางเคอร์เซอร์ที่ขอบเริ่ม Floating ของคู่เฟส 1-2, 1-3, 2-3 แล้วบันทึกภาพ "
        "(24 พ.ย. 2569, 1,800 – 9,000 rpm 3 รอบ แล้ว −3,600 rpm 3 ครั้ง รวม 54 ภาพ)",
        "วัดซ้ำ 27 พ.ย. ที่ 3,000 และ 6,000 rpm: วางเคอร์เซอร์คร่อมช่วง Floating เฟสละ 3 ครั้ง",
        f"คำนวณ $[Phase Shift] = ΔX/T × 360°$ และความเร็วจากสมการที่ {EQ['freq']} โดยหา $T$ และความยาวแต่ละช่วงจากขอบบนภาพด้วยโปรแกรม ({A['app_a']})",
    ]])

    doc.add(h_sec("ผลการทดลอง"))
    doc.add(tbody(
        f"{FIG['wave']} แสดงการขับแบบ 6-Step ด้วย Back EMF Sensing จริง แต่ละเฟสแบ่งได้ 3 ช่วง: (1) Conducting High สลับระหว่าง $V_{{dc}} ≈ {f(Fi['vbus'])}[ V]$ "
        f"({f(Fi['vbus_min'])} – {f(Fi['vbus_max'])} V) กับ 0 V ตาม PWM (2) Conducting Low 0 V คงที่ และ (3) Floating เป็นเส้นลาดขึ้นหลัง Low (ขาขึ้น) "
        "และลาดลงหลัง High (ขาลง) คือด้านลาดของ BEMF (ยอดแบนไม่ปรากฏเพราะเฟสต่อกับบัสหรือกราวด์) "
        f"ที่ 1,800 rpm เส้นลาดเตี้ยและมีสัญญาณกระชากจากการสวิตช์ ส่วนที่ความเร็วสูงขึ้น ({A['more']} และ{FIG['wave']}(b)) "
        "เส้นลาดไล่จากใกล้ 0 V ถึงใกล้ V_{dc} และผ่าน $V_{dc}/2$ (Zero Crossing) บริเวณกลางช่วง Floating และเมื่อเริ่ม Floating หลัง Low จะมี Spike ถึง V_{dc} จาก Demagnetization"
    ))
    doc.add(tbody(
        f"ขอบที่เฟสหนึ่งเปลี่ยนจาก Low เป็น Floating ตรงกับขอบที่อีกเฟสเปลี่ยนจาก Floating เป็น Low (ต่างกันไม่เกิน {f(fvr['max_abs_us'], 0)} µs ทั้ง {fvr['n']} คู่ที่ $n ≤ 5,400[ rpm]$) "
        f"เวลาขาขึ้น t_{{r}} ยาวกว่าเวลาขาลง t_{{f}} ทุกความเร็วยกเว้น 9,000 rpm ({FIG['wave']}, {TAB['res']}) "
        f"และเคอร์เซอร์วัดซ้ำได้ {f(r30['cursor_rising']['deg_mean'])}°/{f(r30['cursor_falling']['deg_mean'])}° "
        f"และ {f(r60['cursor_rising']['deg_mean'])}°/{f(r60['cursor_falling']['deg_mean'])}° ที่ 3,000 และ 6,000 rpm ({A['r2']}) "
        f"ช่วง Low ยาวเฉลี่ย {f(min(low_all), 0)}° – {f(max(low_all), 0)}° และช่วงระหว่าง Low สองช่วง ($t_{{r}} + [High] + t_{{f}}$) ยาว {f(min(nl.values()), 0)}° – {f(max(nl.values()), 0)}° "
        f"จึงได้ High {f(min(high_lo), 0)}° – {f(max(high_lo), 0)}° ที่ $n ≤ 7,200[ rpm]$ "
        f"Phase Shift ใน{FIG['wave']}(a) คือ $ΔX/T × 360° = {f(cur18['12']['dx_us'] / 1000, 3)}/{f(c18['period_us'] / 1000, 3)} × 360° = {f(cur18['12']['pair_lag_deg'])}°$ "
        f"ส่วนคู่ 1-3 ได้ {f(cur18['13']['pair_lag_deg'])}° และคู่ 2-3 ได้ {f(cur18['23']['pair_lag_deg'])}° ({A['pairs']}) ลำดับเฟสเห็นได้จาก{FIG['dir']}: เมื่อเดินหน้า เฟส 2 เริ่ม Floating "
        f"หลังเฟส 1 อยู่ {f(cur36['12']['dx_us'], 0)} µs ({f(cur36['12']['pair_lag_deg'])}°) จึงเรียงลำดับ 1, 2, 3 ส่วนเมื่อตั้ง −3,600 rpm เฟส 2 กลับนำหน้าเฟส 1 อยู่ "
        f"{f(curr['12']['dx_us'], 0)} µs ({f(360 - curr['12']['pair_lag_deg'])}°) และเฟส 3 ตามหลังเฟส 1 อยู่ {f(curr['13']['pair_lag_deg'])}° ลำดับจึงเป็น 1, 3, 2 "
        "เพราะเมื่อหมุนกลับ แม่เหล็กโรเตอร์ผ่านขดลวด 1, 3, 2 ตามลำดับ ทำให้ BEMF และการ Commutate เรียงตามนั้น"
    ))
    mk = R["marked"]

    def mk_sub(key, head):
        m = mk[key]
        return f"{head}\n$T = {f(m['T_us'], 0)}[ µs]$, $t_{{r}} = {f(m['t_rise_us'], 0)}[ µs]$, $t_{{f}} = {f(m['t_fall_us'], 0)}[ µs]$"
    fig("wave", [(os.path.join(FIG_DIR, mk["1800_12.png"]["image"]), mk_sub("1800_12.png", "(a) 1,800 rpm, 1 ms/div, เคอร์เซอร์ที่คู่เฟส 1-2")),
                 (os.path.join(FIG_DIR, mk["9000_12_2.png"]["image"]), mk_sub("9000_12_2.png", "(b) 9,000 rpm, 200 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2"))],
        "แรงดันเฟส 1 – 3 ขณะขับแบบ 6-Step (CH1 เหลือง และ CH2 ฟ้า 20 V/div, CH3 ม่วง 27 V/div) เส้นประคือขอบของเฟส 1 ที่ใช้วัด $T$, t_{r} และ t_{f}")
    fig("dir", [(shot("3600_12.png"), "(a) +3,600 rpm (เดินหน้า), 500 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2"),
                (shot("-3600_12.png"), "(b) −3,600 rpm (ถอยหลัง), 500 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2")],
        "ลำดับเฟสเมื่อหมุนเดินหน้าและถอยหลังที่ 3,600 rpm (เดินหน้า เฟส 2 ตามหลังเฟส 1, ถอยหลัง เฟส 2 นำหน้าเฟส 1)")
    doc.add(tbody(
        f"เมื่อรวมทุกความเร็ว ({FIG['trend']}, {TAB['res']}) $f_{{e}} = 1/T$ เพิ่มตามความเร็วที่ตั้งตามเส้น $f_{{e}} = 7n/60$ เช่น การบันทึกของ{FIG['wave']}(a) มีคาบเฉลี่ย $T = {f(c18['period_us'] / 1000, 3)}[ ms]$ "
        f"ได้ $n = 60/(7 × {f(c18['period_us'] / 1000, 3)}[ ms]) = {f(n18, 0)}[ rpm]$ ค่าเฉลี่ยต่างจากค่าที่ตั้ง {fsign(min(err_lo))}% ถึง {fsign(max(err_lo))}% ที่ 1,800 – 7,200 rpm, "
        f"{fsign(br['speed_err_pct'])}% ที่ −3,600 rpm และ {fsign(b90['speed_err_pct'])}% ที่ 9,000 rpm ส่วน Duty Cycle เพิ่มเป็นเส้นตรง "
        f"$D = {f(Fi['duty_slope_per_krpm'] * 100, 2)}% × (n/1,000[ rpm]) + {f(Fi['duty_icpt'] * 100)}%$ ($R^{{2}} = {f(Fi['duty_r2'], 4)}$) เมื่อแทน $V_{{dc}} ≈ {f(Fi['vbus'])}[ V]$ ในสมการที่ {EQ['duty']} "
        f"ได้ $K_{{V}} ≈ {f(kv, 0)}[ rpm/V]$ ({f(round(Fi['kv_range'][0], -1), 0)} – {f(round(Fi['kv_range'][1], -1), 0)} ตาม $V_{{dc}}$ ที่อ่านได้) ใกล้ 1,000 KV ของ A2212 "
        f"(ถ้า $p = 6$ หรือ 8 จะได้ {f(round(Fi['kv_if_p']['6'], -1), 0)} หรือ {f(round(Fi['kv_if_p']['8'], -1), 0)} rpm/V จึงยืนยัน $p = 7$) "
        f"ส่วน Phase Shift ระหว่างเฟสที่ติดกันจากขอบ ({FIG['trend']}(c)) อยู่ใน {f(min(lag_lo))}° – {f(max(lag_lo))}° ที่ 1,800 – 5,400 rpm และ {f(min(lag_rev))}° – {f(max(lag_rev))}° ที่ −3,600 rpm "
        f"แต่ที่ 7,200 rpm เป็น {f(min(lag72), 0)}° – {f(max(lag72), 0)}° และที่ 9,000 rpm คู่ 1-2 เหลือ {f(b90['lag_range']['12'][0], 0)}° – {f(b90['lag_range']['12'][1], 0)}° และคู่ 2-3 เป็น {f(b90['lag_range']['23'][0], 0)}° – {f(b90['lag_range']['23'][1], 0)}° ทุกครั้ง"
    ))
    fig1("trend", "F01_frequency_duty_phase_shift_against_speed.png",
         "(a) f_{e} เทียบกับความเร็วที่ตั้ง (b) Duty Cycle เทียบกับความเร็ว และ (c) Phase Shift ระหว่างเฟสที่ติดกันจากขอบ ทุกครั้งที่บันทึก", 5.3)
    rows = []
    for s in SPEEDS:
        b = by[s]
        cp = b["cursor_pair_lag"]
        rows.append([
            rpm_txt(s),
            f"{f(b['T_mean_us'], 0)} ± {f(b['T_sd_us'], 0)}",
            f(b["f_e_mean"]),
            f"{f(b['speed_mean'], 0)} ± {f(b['speed_sd'], 0)}",
            fsign(b["speed_err_pct"]),
            f"{f(cp['12']['mean'])} / {f(cp['13']['mean'])} / {f(cp['23']['mean'])}",
            f"{f(b['rising_us_mean'], 0)} / {f(b['falling_us_mean'], 0)}\n({f(b['rising_mean'])}° / {f(b['falling_mean'])}°)",
            f(b["duty_median"], 1),
        ])
    tab("res", "ผลเฉลี่ย ± SD จากการบันทึก 3 ครั้งต่อความเร็ว ($p = 7$; Phase Shift จากเคอร์เซอร์คือมุมที่เฟสที่สองของคู่ตามหลังเฟสแรก; "
        "t_{r}, t_{f} คือช่วง Floating ขาขึ้น/ขาลง; Duty Cycle เป็นมัธยฐาน)",
        ["$n$ ที่ตั้ง\n(rpm)", "$T$ (µs)", "f_{e}\n(Hz)", "$n$ จาก f_{e}\n(rpm)", "คลาดเคลื่อน\n(%)", "Phase Shift (°)\n1-2 / 1-3 / 2-3", "t_{r} / t_{f} (µs)\n(มุมไฟฟ้า)", "Duty\n(%)"],
        rows,
        [950, 1400, 800, 1300, 1000, 2050, 1300, 946],
        ["center"] * 8,
    )

    doc.add(h_sec("สรุปผลการทดลอง"))
    bad_txt = " และ ".join(f"{rpm_txt(s)} rpm ({fsign(by[s]['speed_err_pct'])}%)" for s in bad3)
    bad_r2 = [fsign(b["speed_err_pct"]) + "%" for b in (r30, r60) if abs(b["speed_err_pct"]) > 2]
    if bad_r2:                                               # the repeat measurement misses the 2% of hypothesis 3 as well
        bad_txt = bad_txt.replace(" และ ", ", ") + f" และวัดซ้ำ ({', '.join(bad_r2)})"
    doc.add(tbody(
        f"สมมติฐานที่ 1 เป็นจริงบางส่วน: ทุกเฟสมี High และ Low ราว 120° (High หาได้ที่ $n ≤ 7,200[ rpm]$) และ Floating 2 ช่วงที่เห็นเส้นลาดของ BEMF ผ่าน $V_{{dc}}/2$ กลางช่วง "
        f"แต่ Floating ขาขึ้น/ขาลงยาว {f(min(rise_lo), 0)}° – {f(max(rise_lo), 0)}° / {f(min(fall_lo), 0)}° – {f(max(fall_lo), 0)}° ยกเว้นที่ 9,000 rpm "
        f"({f(b90['rising_mean'], 0)}° / {f(b90['falling_mean'], 0)}°) สมมติฐานที่ 2 เป็นจริงบางส่วน: ลำดับเฟสเป็น 1, 2, 3 เมื่อเดินหน้าและ 1, 3, 2 เมื่อกลับทิศ "
        f"และสามเฟสห่างกัน 120° ± 4° ที่ 1,800 – 5,400 rpm และ −3,600 rpm แต่เบี่ยงถึง {f(dev_hi, 0)}° ที่ 7,200 – 9,000 rpm "
        f"สมมติฐานที่ 3 เป็นจริงสำหรับค่าเฉลี่ยที่ 1,800 – 7,200 rpm แต่ไม่เป็นจริงที่ {bad_txt} และสมมติฐานที่ 4 เป็นจริง ($K_{{V}} ≈ {f(kv, 0)}[ rpm/V]$)"
    ))

    doc.add(h_sec("อภิปรายผล"))
    ratio = b90["speed_err_pct"] / b72["speed_err_pct"]
    doc.add(tbody(
        f"(1) t_{{r}} ยาวกว่า t_{{f}} {f(asym18)}° ที่ 1,800 rpm น่าจะเพราะเฟิร์มแวร์วัด BEMF ช่วง PWM OFF เทียบกับ 1% ของ $V_{{dc}}$ ($≈ {f(0.01 * Fi['vbus'], 2)}[ V]$) แทน 0 V "
        "Zero Crossing ขาขึ้นจึงพบช้าและขาลงพบเร็ว มุมที่คลาด (แรงดันหารด้วยความชันของ BEMF) จึงควรลดตาม $1/n$ "
        f"แต่ที่ 6,000 – 7,200 rpm ยังเหลือ {f(min(asym60, asym72))}° – {f(max(asym60, asym72))}° (คาด {f(min(asym60_pred, asym72_pred))}° – {f(max(asym60_pred, asym72_pred))}°) จึงมีสาเหตุอื่นร่วมด้วย ส่วนที่ 9,000 rpm "
        f"(Duty ที่สั่ง {f(min(duty90) + dt_pct, 0)}% – {f(max(duty90) + dt_pct, 0)}% รวม Dead Time) ความต่างหายไป "
        f"น่าจะเพราะเปลี่ยนไปวัดช่วง ON เทียบกับ $V_{{dc}}/2$ (เปิดเมื่อ Duty ที่สั่งเกิน 69.9% ปิดที่ 64.9%, {A['fw']}) "
        f"(2) ที่ความเร็วสูง Phase Shift และช่วง Floating กระจายมากขึ้น การอ่าน BEMF ครั้งเดียวต่อคาบ PWM ทำให้ Zero Crossing คลาดได้ถึง $360° f_{{e}}/f_{{PWM}}$ "
        f"({f(b18['pwm_deg_meas'])}° ที่ 1,800 rpm, {f(b90['pwm_deg_meas'])}° ที่ 9,000 rpm) ซึ่งคาด SD ของช่วง Floating หลังหักค่าเฉลี่ยรายเฟสที่เพิ่มจาก {f(b18['phase_jitter_sd'])}° เป็น {f(b90['phase_jitter_sd'])}° "
        f"ได้ราวครึ่ง ({f(sd_pred18)}° เป็น {f(sd_pred90)}°) ส่วนคู่ 1-2 สั้นและ 2-3 ยาวทุกครั้งที่ 9,000 rpm ({A['high']}) แสดงว่าแต่ละเฟสตรวจ Zero Crossing ช้าไม่เท่ากัน "
        f"(3) ความเร็วยังไม่เข้าที่: {'ทั้ง ' + str(len(up)) + ' ครั้งที่' if up_neg else 'เมื่อ'}เพิ่มความเร็ว ยังต่ำกว่าค่าที่ตั้ง "
        f"(9,000 rpm: {', '.join(fsign(x) + '%' for x in e90)}) และหลังลดจาก 9,000 เป็น 1,800 rpm ยังสูงกว่า ({', '.join(fsign(x) + '%' for x in e18[1:])}; {A['caps']}) "
        f"ลูปความเร็วจึงช้า (Integral Gain ต่ำ, {A['fw']}) แต่ที่ 9,000 rpm คลาดมากกว่า 7,200 rpm ราว {f(ratio, 0)} เท่าทั้งที่เพิ่มความเร็วและรอเท่ากัน "
        "จึงมีสาเหตุอื่นที่ไม่ใช่แรงดันไม่พอ ($D < 100%$) อาจเป็นการสลับวิธีวัด BEMF (ข้อ 1) "
        "(4) จากเส้นลาด ±30° รอบ Zero Crossing บอกไม่ได้ว่า BEMF เป็นสี่เหลี่ยมคางหมูหรือไซน์ ส่วน Torque Ripple ของ 6-Step มาจากการสลับกระแสทุก 60° "
        "และ BEMF ที่ไม่แบนตลอด 120° ที่นำกระแส ซึ่ง FOC ลดได้"
    ))

    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([nbsp(t) for t in [
        "ควรรอให้ความเร็วคงที่และจดความเร็วที่ Motor Pilot แสดงทุกครั้งที่บันทึก หยุดภาพใหม่เมื่อวัดซ้ำ ตั้งสเกลทั้งสามช่องเท่ากัน "
        "และบันทึกแรงดันเฟสขณะมอเตอร์หมุนฟรีหลังกด Stop เพื่อดูรูป BEMF ทั้งคาบ",
    ]])

    doc.add(h_sec("อ้างอิง"))
    for t in (REF23["lec13"], REF23["manual"], REF23["an885"], REF23["an1946"], REF23["an1078"], REF23["um1996"], REF23["repo"]):
        doc.add(plain(t, jc="left"))


# ----------------------------------------------------------------------------- appendix A: control program

FW_PARAMS = [
    ("POLE_PAIR_NUM", "7", "จำนวนคู่ขั้วของมอเตอร์ ใช้แปลงความถี่ไฟฟ้าเป็นความเร็ว (pmsm_motor_parameters.h)"),
    ("RS, LS", "0.1 Ω, 20 µH", "ความต้านทานและความเหนี่ยวนำต่อเฟสที่ตั้งใน MC Workbench"),
    ("MOTOR_VOLTAGE_CONSTANT", "0.8 Vrms/krpm", "ค่าคงที่ BEMF ระหว่างสาย (rms)"),
    ("PWM_FREQUENCY", "70,000 Hz", "ความถี่ PWM ของ Inverter (drive_parameters.h)"),
    ("DEFAULT_DRIVE_MODE", "VM", "Voltage Mode: เอาต์พุตของ PI ความเร็วคือ Duty Cycle โดยตรง"),
    ("SPEED_LOOP_FREQUENCY_HZ", "1,000 Hz", "อัตราการคำนวณ PI ความเร็ว"),
    ("PID_SPEED_KP / KI", "1443/16384, 1/16384", "อัตราขยายของ PI ความเร็ว (หน่วยความเร็ว 0.1 Hz) Integral Gain ต่ำมาก"),
    ("ZCD_RISING_TO_COMM, ZCD_FALLING_TO_COMM", "30°", "เวลารอจาก Zero Crossing ถึงการ Commutate"),
    ("BEMF_THRESHOLD_PWM_PERC", "50%", "ระดับเปรียบเทียบเมื่อวัด BEMF ในช่วง PWM ON ($V_{dc}/2$)"),
    ("BEMF_THRESHOLD_LOW_PERC", "1%", "ระดับเปรียบเทียบเมื่อวัด BEMF ในช่วง PWM OFF เมื่อสับด้านบน (ใกล้ 0 V)"),
    ("BEMF_PWM_ON_ENABLE_THRES_DPP", "716/1024 เปิด, 665/1024 ปิด", "เปลี่ยนไปวัด BEMF ในช่วง PWM ON เมื่อ Duty ที่สั่งเกิน 69.9% และกลับเมื่อต่ำกว่า 64.9%"),
    ("BEMF_AVERAGING_FIFO_DEPTH", "8", "จำนวนค่าเวลาของ Step (หนึ่ง Sector 60°) ที่เฉลี่ยเป็นความเร็ว"),
    ("SW_DEADTIME_NS", "850 ns", f"Dead Time ระหว่างสวิตช์บนและล่าง (ตั้ง 850{_NB}ns แต่ DTG = 100 จึงได้ {DEAD_TIME_S * 1e9:.0f}{_NB}ns, "
                                 "<dt_pct>% ของคาบ PWM) ทำให้ +Duty ที่วัดได้ต่ำกว่า Duty ที่สั่ง"),
    ("MIN_DEMAG_TIME, DEMAG_RUN_STEP_RATIO", "อย่างน้อย 2 คาบ PWM; 20% ของ Step เมื่อ $n < 4,932[ rpm]$", "เวลาที่ไม่อ่าน BEMF หลัง Commutate เพื่อรอ Demagnetization"),
    ("PHASE1 – PHASE3 (Rev-up)", "0.5 s 0.68 Vrms; 1 s ถึง 1,480 rpm 4.61 Vrms; 0.5 s", "การเริ่มหมุนแบบ Open Loop: Align, Ramp และคงความเร็วก่อนเปลี่ยนเป็น Sensorless"),
    ("NOMINAL_BUS_VOLTAGE_V, OV, UD", "12 V, 14 V, 10 V", "แรงดันบัสที่ตั้งไว้และขีดจำกัดแรงดันเกินและต่ำ"),
    ("MAX_APPLICATION_SPEED_RPM", "9,864 rpm", "ความเร็วสูงสุดที่ยอมให้ตั้ง"),
]


def build_lab23_app_a(doc, R, refs, heading="ก.3 ระบบควบคุม BLDC Motor (Lab 2.3)"):
    _, TAB, _ = _labels(doc, [], ["fw"])
    assert TAB["fw"] == refs["fw"], (TAB, refs)
    assert "app_a" not in refs or heading.split()[0] == refs["app_a"].split()[1], (heading, refs["app_a"])
    doc.add(h_exp(heading))
    doc.add(body(
        "Lab 2.3 ไม่ได้ใช้ Simulink แต่ใช้เฟิร์มแวร์ BLDC Explorer ที่สร้างจาก ST Motor Control Workbench (MCSDK 6.3.2 แบบ Six-Step) บน NUCLEO-G474RE ร่วมกับ X-NUCLEO-IHM08M1 "
        "ซึ่งเป็น Inverter 3 เฟส (MOSFET 6 ตัว) พร้อมวงจรแบ่งแรงดันสำหรับวัด BEMF ของแต่ละเฟส (UM1996) ค่าที่ตั้งไว้ในเฟิร์มแวร์ที่เกี่ยวกับการทดลองสรุปใน"
        f"{TAB['fw']} (อ่านจากไฟล์ drive_parameters.h, pmsm_motor_parameters.h และ power_stage_parameters.h ใน Repository ของรายวิชา)"
    ))
    doc.add(body(
        "การทำงานของเฟิร์มแวร์มี 3 ส่วน (1) การเริ่มหมุน: เมื่อกด Start ใน Motor Pilot เฟิร์มแวร์จ่ายแรงดันให้โรเตอร์หมุนไปอยู่ที่ตำแหน่งเริ่มต้น (Align) "
        "แล้วไล่ Sector ด้วยความถี่ที่เพิ่มขึ้นแบบ Open Loop จนถึง 1,480 rpm ซึ่ง BEMF ใหญ่พอให้ตรวจ Zero Crossing ได้ จึงเปลี่ยนเป็นการ Commutate จาก BEMF "
        "(2) การ Commutate: ในทุกคาบ PWM ตัว ADC อ่านแรงดันของเฟสที่ Floating หลังผ่านช่วง Demagnetization เมื่อพบ Zero Crossing จะตั้ง Timer ให้ Commutate หลังจากนั้น 30° "
        "โดยคำนวณเวลาจากความเร็วล่าสุด แล้วเปลี่ยนสถานะสวิตช์ตามตาราง 6 Sector ส่วนเมื่อความเร็วที่ตั้งเป็นลบ เฟิร์มแวร์ไล่ตารางย้อนลำดับ มอเตอร์จึงหมุนกลับทิศ "
        "(3) การควบคุมความเร็ว: ทุก 1 ms ตัวควบคุม PI เทียบความเร็วที่ตั้งจาก Motor Pilot กับความเร็วที่คำนวณจากเวลาของ Step (เฉลี่ย 8 ค่า) "
        "แล้วปรับ Duty Cycle ของ PWM (Voltage Mode) Motor Pilot สื่อสารกับบอร์ดผ่าน USB (Virtual COM Port) เพื่อตั้งความเร็ว สั่ง Start/Stop และอ่านสถานะ"
    ))
    doc.add(body(
        "โปรแกรมที่เขียนเพิ่มสำหรับวิเคราะห์ภาพหน้าจอมี 3 ไฟล์ (1) Scripts/lab23_bldc_scope.py อ่านค่าที่แสดงบนจอด้วย OCR (tesseract) ได้แก่ ฐานเวลา, เวลากลางจอ, X1, X2, ΔX และ +Duty/Period ของแต่ละช่อง "
        "แล้วแยกสัญญาณของแต่ละช่องจากสี (CH1 เหลือง, CH2 ฟ้า, CH3 ม่วง) หาจุดสูงสุด จุดต่ำสุด และความสว่างของเส้นในแต่ละคอลัมน์พิกเซล ใช้ตารางของจอซึ่งตรวจแล้วว่าเป็น 50 พิกเซลต่อช่อง "
        "ทั้งแกนนอนและแกนตั้ง แปลงพิกเซลเป็นเวลาและแรงดัน จากนั้นแบ่งแต่ละเฟสเป็นช่วง Low (แรงดันอยู่ที่ 0 V ต่อเนื่องนานกว่าหนึ่งคาบ PWM) ช่วง High (เส้นสว่างแตะระดับบัสและกราวด์ภายในหนึ่งคาบ PWM) "
        "และช่วง Floating (ส่วนที่เหลือ) หาขอบที่เฟสเริ่ม Floating ซึ่งเป็นจุด Commutate แล้วหาคาบ $T$ จากขอบของเฟสเดียวกัน และ Phase Shift จากขอบของเฟสต่างกัน "
        "คอลัมน์ที่เส้นเคอร์เซอร์หรือกล่องค่าเคอร์เซอร์บังสัญญาณจะไม่นำมาใช้ (2) Scripts/lab23_report_data.py รวมภาพ 3 ภาพที่เป็นการบันทึกเดียวกัน (คู่ 1-2, 1-3, 2-3) "
        "อ่านเวลาที่บันทึกจากข้อมูล EXIF ของภาพ คำนวณค่าเฉลี่ยต่อความเร็ว Fit เส้นตรงของ Duty Cycle วาดรูปแนวโน้มตามความเร็ว "
        "และเขียนผลลงไฟล์ lab23_results.json ซึ่งตัวเลขผลการทดลองของรอบแรกทุกค่าในรายงานอ่านจากไฟล์นี้ ส่วนรูปทฤษฎีวาดด้วย lab23_diagrams.py "
        "(3) Scripts/lab23_round2.py สำหรับภาพของการวัดซ้ำรอบที่ 2 (ชื่อไฟล์บอกความเร็ว เฟส และช่วงที่เคอร์เซอร์คร่อม: R ขาขึ้น, F ขาลง, P หนึ่งคาบ) "
        "อ่านฐานเวลา, เวลากลางจอ, X1, X2 และ ΔX ด้วย OCR แล้วเทียบกับค่าที่อ่านจากภาพโดยตรง หาช่วง Low และขอบแบบเดียวกับไฟล์แรก "
        "แต่แยกช่วง Floating กับ High ด้วยวิธีที่ใช้ได้เมื่อขยายแกนตั้ง คือเฟสที่ Floating สลับระหว่างสองระดับตาม PWM (สมการที่ "
        f"{refs.get('eq_float', '24')}) จึงเห็นเป็นเส้นสว่างสองเส้นระหว่างกราวด์กับบัส ส่วนเฟสที่ High มีเส้นสว่างเฉพาะที่ระดับบัสและกราวด์ "
        "คอลัมน์ที่มีเส้นสว่างอยู่ระหว่าง 25% – 85% ของระดับบัส หรือที่สัญญาณขึ้นไม่ถึง 88% ของระดับบัสภายในหนึ่งคาบ PWM จึงนับเป็น Floating "
        "จากนั้นหาช่วงที่เคอร์เซอร์ทั้งสองเส้นคร่อมเพื่อเทียบความยาวกับ ΔX และรวมภาพที่ขอบของทั้งสามเฟสอยู่ที่เวลาเดียวกันเป็นการบันทึกเดียวกัน "
        "ผลเขียนลงไฟล์ lab23_round2.json ซึ่งตัวเลขของรอบที่ 2 ทุกค่าในรายงานอ่านจากไฟล์นี้"
    ))
    # the table goes after the text that introduces it, as a fixed block (lab21_layout.settle would
    # otherwise move it in front of the text and leave the page under the heading empty)
    doc.tab_n += 1
    label = f"ตารางที่ {doc.prefix}{doc.tab_n}"
    assert label == TAB["fw"], (label, TAB)
    dt_txt = f(100 * DEAD_TIME_S * R["f_pwm"])
    fw_rows = [[nbsp(c.replace("<dt_pct>", dt_txt)) for c in r] for r in FW_PARAMS]
    doc.add(Head(make_table(["พารามิเตอร์", "ค่า", "ความหมาย"], fw_rows, [3200, 2500, 4046],
                            ["left", "center", "left"], keep_together=False)
                 + caption_xml(label, "ค่าที่ตั้งไว้ในเฟิร์มแวร์ BLDC Explorer ที่เกี่ยวข้องกับการทดลอง", before=40, after=100)))


# ----------------------------------------------------------------------------- appendix B: data checks

def build_lab23_app_b(doc, R, refs, heading="ข.3 ข้อมูลทุกการบันทึกและการตรวจสอบความสมเหตุสมผลของ Lab 2.3", ocr_check=None):
    FIG, TAB, _ = _labels(doc, ["pairs", "more", "high", "r2float", "r2period"], ["caps", "r2"])
    assert (all(FIG[k] == refs[k] for k in ("pairs", "more", "high")) and TAB["caps"] == refs["caps"]
            and TAB["r2"] == refs["r2"]), (FIG, TAB, refs)
    by, C, cvt, fvr = R["by_speed"], R["captures"], R["cursor_vs_trace"], R["fall_vs_rise"]
    doc.add(h_exp(heading))
    spr = [c["period_spread_pct"] for c in C if c["period_spread_pct"] is not None]
    spx = [c["period_spread_px"] for c in C if c["period_spread_px"] is not None]
    se = [c["period_se_pct"] for c in C if c["period_se_pct"] is not None]
    between = [100 * (by[s]["speed_max"] - by[s]["speed_min"]) / abs(int(s)) for s in SPEEDS]
    cap = {(c["speed_set"], c["repeat"]): c for c in C}
    c93 = cap[(9000, 3)]
    cu93 = {x["pair"]: x for x in c93["cursors"]}
    rev = [c["speed"] for c in sorted(C, key=lambda c: c["order"]) if c["speed_set"] == -3600]
    dmax = max(max(c["duty"]) - min(c["duty"]) for c in C if c["duty"])
    n_low = sum(len(c["low_deg"]) for c in C)
    n_cut = n_low - sum(len(low_segments(C, s)) for s in SPEEDS)
    txt = (
        f"ข้อมูลทุกครั้งที่บันทึกแสดงใน{TAB['caps']} ส่วนภาพ 3 ภาพของความเร็วและครั้งที่เดียวกัน (คู่ 1-2, 1-3, 2-3) เป็นการหยุดภาพครั้งเดียวกันแล้วย้ายเคอร์เซอร์ จึงมีคาบเท่ากัน "
        f"การตรวจสอบความสมเหตุสมผลมีดังนี้ (1) คาบแต่ละคาบภายในภาพเดียวกันต่างกัน {f(min(spx), 1)} – {f(max(spx), 1)} พิกเซล (ไม่เกิน {f(max(spr))}% ของคาบ) "
        f"แต่คาบเฉลี่ยของแต่ละภาพมีความคลาดเคลื่อนมาตรฐานไม่เกิน {f(max(se), 2)}% ขณะที่ระหว่างการบันทึกของความเร็วเดียวกันต่างกัน {f(min(between))}% – {f(max(between))}% ของค่าที่ตั้ง "
        "ความแปรปรวนระหว่างการบันทึกจึงมาจากความเร็วที่เปลี่ยนเป็นหลัก ซึ่งเวลาที่บันทึกแสดงว่าส่วนใหญ่ความเร็วยังเข้าหาค่าที่ตั้งจากความเร็วก่อนหน้า "
        f"ยกเว้นที่ −3,600 rpm ซึ่งแกว่ง ({', '.join(f(x, 0) for x in rev[:-1])} และ {f(rev[-1], 0)} rpm ตามลำดับเวลา) ทั้งที่ค่าที่ตั้งไม่เปลี่ยน "
        f"(2) $ΔX$ ที่อ่านจากเคอร์เซอร์ต่างจากระยะระหว่างขอบที่โปรแกรมหาได้บนภาพเดียวกันเฉลี่ย {f(cvt['mean_abs_deg'])}° สูงสุด {f(cvt['max_abs_deg'])}° ({cvt['n']} ค่า) "
        f"(3) ขอบที่เฟสหนึ่งกลับเป็น Low ตรงกับขอบที่อีกเฟสเริ่ม Floating ภายใน {f(fvr['max_abs_us'], 0)} µs ({fvr['n']} คู่ที่ $n ≤ 5,400[ rpm]$) "
        f"(4) Duty Cycle ที่ Oscilloscope วัดได้ใช้เฉพาะค่าที่วัดคาบได้ 14.29 ± 0.15 µs และใช้มัธยฐาน เพราะ +Duty ของสองช่องในภาพเดียวกันต่างกันได้ถึง {f(dmax)} จุด "
        "(5) เคอร์เซอร์ของบางภาพวางจากเฟสที่สองไปเฟสแรก (เช่น คู่ 1-2 ที่ −3,600 rpm ครั้งที่ 1 และ 3) จึงแปลงเป็น $360° − ΔX/T × 360°$ แล้วจึงเฉลี่ย"
    )
    k = 6
    if ocr_check:
        txt += " " + ocr_check        # item (6)
        k = 7
    b90 = by["9000"]
    early90 = [x for c in C if c["speed_set"] == 9000 for x in c["fall_vs_rise_us"]]
    early90 = sum(early90) / len(early90)          # > 0: the edge back to Low is found before the commutation
    assert early90 > 0, early90
    trf90 = b90["rising_mean"] + b90["falling_mean"]
    txt += (f" ({k}) ไม่นับช่วง Low {n_cut} จาก {n_low} ช่วงที่ขอบซ้ายของจอตัด (สั้นกว่า {LOW_MIN_DEG}°) "
            "และหา High จาก $t_{r} + [High] + t_{f}$ ซึ่งขอบทั้งสองอยู่ในจอ "
            "(ไม่วัด High ตรง ๆ เพราะเมื่อ Duty สูงเส้นลาดขึ้นถึงระดับบัสก่อนขอบเริ่ม High) "
            f"แต่ที่ 9,000 rpm ขอบที่กลับเป็น Low มาก่อนการ Commutate เฉลี่ย {f(early90, 0)} µs ({f(360 * early90 / b90['T_mean_us'])}°) "
            f"และ $t_{{r}} + t_{{f}}$ จากช่วง Floating {b90['n_rising'] + b90['n_falling']} ช่วงรวมได้ {f(trf90, 0)}° แทนที่จะเป็น 120° "
            "จึงไม่ใช้ High ที่ความเร็วนี้")
    txt += (f" ภาพของคู่ 1-3 และ 2-3 ที่ 1,800 rpm อยู่ใน{FIG['pairs']} ภาพที่ 5,400 และ 7,200 rpm อยู่ใน{FIG['more']} "
            f"และภาพที่ 9,000 rpm อยู่ใน{FIG['high']}")
    doc.add(tbody(txt))
    rows = []
    for c in sorted(C, key=lambda c: c["order"]):
        cu = {x["pair"]: x for x in c["cursors"]}
        tb = c["tb_us"]
        rows.append([
            c["time"][11:16] if c["time"] else "–", rpm_txt(c["speed_set"]), str(c["repeat"]), (f"{tb / 1000:g} ms" if tb >= 1000 else f"{tb:g} µs"),
            f(c["period_us"], 0), f"{f(c['speed'], 0)} ({fsign(100 * (c['speed'] / abs(c['speed_set']) - 1))}%)",
            " / ".join(f(cu[pr]["dx_us"], 0) for pr in ("12", "13", "23")),
            " / ".join(f(cu[pr]["pair_lag_deg"]) for pr in ("12", "13", "23")),
            " / ".join(f(x, 1) for x in sorted(set(c["duty"]))) if c["duty"] else "–",
        ])
    hdrs = ["เวลา", "$n$ ที่ตั้ง\n(rpm)", "ครั้ง\nที่", "ฐานเวลา\n(/div)", "$T$ (µs)", "$n$ (rpm)", "$ΔX$ (µs)\n1-2 / 1-3 / 2-3", "Phase Shift (°)\n1-2 / 1-3 / 2-3", "+Duty (%)"]
    widths, aligns = [700, 850, 500, 850, 750, 1450, 1650, 1700, 1296], ["center"] * 9
    # the table may start under the text and run onto the next page (rows stay whole, header repeats);
    # only its last row is kept with the caption
    loose = make_table(hdrs, rows, widths, aligns, keep_together=False)
    kept = make_table(hdrs, rows, widths, aligns, keep_together=True)
    doc.tab_n += 1
    label = f"ตารางที่ {doc.prefix}{doc.tab_n}"
    assert label == TAB["caps"], (label, TAB)
    doc.add(Unit(loose[:loose.rfind("<w:tr>")] + kept[kept.rfind("<w:tr>"):]
                 + caption_xml(label, nbsp("ข้อมูลทุกครั้งที่บันทึก (18 ครั้ง 54 ภาพ เรียงตามเวลาที่บันทึก 24 พ.ย. 2569): ฐานเวลา, คาบ, ความเร็วจาก f_{e} (คลาดเคลื่อนจากค่าที่ตั้ง), ΔX ของเคอร์เซอร์, "
                                       "Phase Shift ของคู่ 1-2 / 1-3 / 2-3 (มุมที่เฟสที่สองตามหลังเฟสแรก) และค่า +Duty ที่ใช้ได้"), before=40, after=100)))
    figure_pair(doc, [(shot("1800_13.png"), "(a) 1,800 rpm, 1 ms/div, เคอร์เซอร์ที่คู่เฟส 1-3"),
                      (shot("1800_23.png"), "(b) 1,800 rpm, 1 ms/div, เคอร์เซอร์ที่คู่เฟส 2-3")],
                f"การวัด Phase Shift ด้วยเคอร์เซอร์ของคู่เฟส 1-3 และ 2-3 ที่ 1,800 rpm (การบันทึกเดียวกับ{refs['wave']}(a))")
    figure_pair(doc, [(shot("5400_12.png"), "(a) 5,400 rpm, 500 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2"),
                      (shot("7200_12.png"), "(b) 7,200 rpm, 500 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2")],
                "ภาพหน้าจอที่ 5,400 และ 7,200 rpm (บันทึกครั้งที่ 1): เส้นลาดช่วง Floating สูงขึ้นตามความเร็วและผ่าน $V_{dc}/2$ บริเวณกลางช่วง")
    figure_pair(doc, [(shot("9000_12_3.png"), "(a) 9,000 rpm, 200 µs/div, เคอร์เซอร์ที่คู่เฟส 1-2"),
                      (shot("9000_23_3.png"), "(b) 9,000 rpm, 200 µs/div, เคอร์เซอร์ที่คู่เฟส 2-3")],
                f"Phase Shift ที่ 9,000 rpm (บันทึกครั้งที่ 3, $T = {f(c93['period_us'], 0)}[ µs]$): คู่ 1-2 ได้ $ΔX = {f(cu93['12']['dx_us'], 0)}[ µs]$ ({f(cu93['12']['pair_lag_deg'])}°) "
                f"แต่คู่ 2-3 ได้ $ΔX = {f(cu93['23']['dx_us'], 0)}[ µs]$ ({f(cu93['23']['pair_lag_deg'])}°) สองคู่จึงไม่เท่ากัน")
    build_lab23_round2(doc, R, refs, FIG, TAB)


def build_lab23_round2(doc, R, refs, FIG, TAB):
    """Appendix ข: the repeat measurement of 27 Nov 2026 (cursors across the floating periods at
    3,000 and 6,000 rpm): what was done, the checks, every reading (table) and four screenshots."""
    R2 = load_lab23_round2()
    by2, cvt, hp, ocr = R2["by_speed"], R2["cursor_vs_trace"], R2["h_pair"], R2["ocr"]
    r30, r60 = by2["3000"], by2["6000"]
    by1 = R["by_speed"]
    mid1 = ("3600", "5400", "7200")                          # first-round speeds around the two of the second round
    rise1 = [by1[s]["rising_mean"] for s in mid1]
    fall1 = [by1[s]["falling_mean"] for s in mid1]
    cp = r60["cursor_period"]
    assert all(b["n_captures"] == 1 for b in (r30, r60)), "text says one stopped record per speed"
    assert all(b[k]["n"] == 9 for b in (r30, r60) for k in ("cursor_rising", "cursor_falling")), "text says 9 readings"
    n_spans = sorted({b[k]["n_spans"] for b in (r30, r60) for k in ("cursor_rising", "cursor_falling")})
    assert len(n_spans) == 1, n_spans
    assert cvt["n"] == cvt["n_readings"], "text says the program found every span the cursors were on"
    assert all(b["speed_err_pct"] < 0 for b in (r30, r60)), "text says below the set speed"
    assert ocr["n_all_match"] == ocr["n"] == R2["n_screens"], "text says OCR agrees on every screenshot"
    t0, t1 = R2["time_first"][11:16], R2["time_last"][11:16]
    lag = [x for b in (r30, r60) for x in b["lag_deg"].values()]
    d_p = max(abs(a - b) for a, b in zip(cp["dx_us"], cp["trace_us"]))

    def pm(m, sd_, d=1):
        return f"{f(m, d)}° ± {f(sd_, d)}°"
    txt = (
        f"การวัดซ้ำรอบที่ 2 (27 พ.ย. 2569, {t0} – {t1}) ทำที่ 3,000 และ 6,000 rpm (เดินหน้า) โดยขยายแกนตั้งให้สัญญาณสูงขึ้นราวสองเท่า "
        "แล้ววางเคอร์เซอร์คร่อมช่วง Floating ขาขึ้น (จากขอบ Low เป็น Floating ถึงจุดเริ่ม High) และขาลง (จากจุดสิ้นสุด High ถึงขอบ Floating เป็น Low) "
        f"ของเฟส 1 – 3 เฟสละ 3 ครั้ง และคร่อมหนึ่งคาบของแต่ละเฟสที่ 6,000 rpm รวม {R2['n_screens']} ภาพ ({TAB['r2']}, {FIG['r2float']} และ{FIG['r2period']}) "
        f"วิเคราะห์ด้วย Scripts/lab23_round2.py ({refs.get('app_a', 'ภาคผนวก ก')}) ได้ผลดังนี้ "
        "(1) ภาพทุกภาพของความเร็วเดียวกันมีขอบของทั้งสามเฟสอยู่ที่เวลาเดียวกันบนแกนเวลาของ Oscilloscope จึงเป็นการหยุดภาพครั้งเดียวต่อความเร็ว "
        "แล้วเลื่อนจอและย้ายเคอร์เซอร์ การอ่าน 3 ครั้งของแต่ละเฟสจึงเป็นการวางเคอร์เซอร์ซ้ำบนคาบต่าง ๆ ของการบันทึกเดียวกัน "
        f"(9 ค่าต่อช่วงต่อความเร็ว อยู่บนช่วง Floating {n_spans[0]} ช่วงที่ต่างกัน) SD ใน{TAB['r2']} จึงรวมความคลาดเคลื่อนของการวางเคอร์เซอร์กับความต่างระหว่างคาบ "
        "แต่ไม่รวมความต่างระหว่างการบันทึกอย่างในรอบแรก "
        f"(2) คาบจากขอบของเฟสเดียวกันได้ $T = {f(r30['T_mean_us'], 0)} ± {f(r30['T_sd_us'], 0)}[ µs]$ ({r30['n_periods']} คาบ) และ "
        f"${f(r60['T_mean_us'], 0)} ± {f(r60['T_sd_us'], 0)}[ µs]$ ({r60['n_periods']} คาบ) หรือ $n = {f(r30['speed_mean'], 0)}[ rpm]$ ({fsign(r30['speed_err_pct'])}%) "
        f"และ {f(r60['speed_mean'], 0)} rpm ({fsign(r60['speed_err_pct'])}%) ต่ำกว่าค่าที่ตั้งเช่นเดียวกับทุกครั้งที่เพิ่มความเร็วในรอบแรก "
        f"ส่วนเคอร์เซอร์ที่คร่อมหนึ่งคาบของเฟส 1, 2 และ 3 ที่ 6,000 rpm อ่านได้ $1/ΔX = {f(cp['f_e_each'][0])}$, {f(cp['f_e_each'][1])} และ {f(cp['f_e_each'][2])} Hz "
        f"จึงได้ $n = 60 × {f(cp['f_e_each'][0])}/7 = {f(cp['speed_each'][0], 0)}[ rpm]$, {f(cp['speed_each'][1], 0)} และ {f(cp['speed_each'][2], 0)} rpm "
        f"โดย $ΔX$ ต่างจากคาบเดียวกันที่โปรแกรมหาได้ ({f(min(cp['trace_us']), 0)} – {f(max(cp['trace_us']), 0)} µs) ไม่เกิน {f(d_p, 0)} µs "
        f"(3) ช่วง Floating ขาขึ้น/ขาลงจากเคอร์เซอร์เฉลี่ย {pm(r30['cursor_rising']['deg_mean'], r30['cursor_rising']['deg_sd'])} / "
        f"{pm(r30['cursor_falling']['deg_mean'], r30['cursor_falling']['deg_sd'])} ที่ 3,000 rpm และ "
        f"{pm(r60['cursor_rising']['deg_mean'], r60['cursor_rising']['deg_sd'])} / {pm(r60['cursor_falling']['deg_mean'], r60['cursor_falling']['deg_sd'])} ที่ 6,000 rpm "
        f"ขาขึ้นจึงยาวกว่าขาลง {f(r30['cursor_asym_deg'])}° และ {f(r60['cursor_asym_deg'])}° และรวมกันได้ {f(r30['cursor_sum_deg'])}° และ {f(r60['cursor_sum_deg'])}° "
        f"สอดคล้องกับที่โปรแกรมหาได้ในรอบแรกที่ 3,600 – 7,200 rpm ({f(min(rise1), 0)}° – {f(max(rise1), 0)}° / {f(min(fall1), 0)}° – {f(max(fall1), 0)}°) "
        f"(4) โปรแกรมหาช่วงที่เคอร์เซอร์คร่อมได้ครบ {cvt['n']} ค่า ความยาวต่างจาก $ΔX$ เฉลี่ย {f(cvt['mean_abs_us'], 0)} µs ({f(cvt['mean_abs_px'])} พิกเซล) "
        f"สูงสุด {f(cvt['max_abs_us'], 0)} µs และเมื่อใช้ทุกช่วง Floating ที่เห็นในการบันทึก โปรแกรมได้ "
        f"{pm(r30['trace_rising']['deg_mean'], r30['trace_rising']['deg_sd'])} / {pm(r30['trace_falling']['deg_mean'], r30['trace_falling']['deg_sd'])} "
        f"({r30['trace_rising']['n']} และ {r30['trace_falling']['n']} ช่วง) ที่ 3,000 rpm และ "
        f"{pm(r60['trace_rising']['deg_mean'], r60['trace_rising']['deg_sd'])} / {pm(r60['trace_falling']['deg_mean'], r60['trace_falling']['deg_sd'])} "
        f"({r60['trace_rising']['n']} และ {r60['trace_falling']['n']} ช่วง) ที่ 6,000 rpm การวัดด้วยเคอร์เซอร์กับโปรแกรมจึงสอดคล้องกัน "
        f"(5) Phase Shift ระหว่างเฟสที่ติดกันจากขอบอยู่ใน {f(min(lag))}° – {f(max(lag))}° "
        f"(6) ขอบเริ่ม High ของเฟสหนึ่งตรงกับขอบสิ้นสุด High ของอีกเฟสภายใน {f(hp['max_abs_us'], 0)} µs ({hp['n']} คู่) "
        f"(7) ค่าบนจอที่อ่านด้วย OCR ตรงกับค่าที่อ่านจากภาพโดยตรงทั้ง {ocr['n']} ภาพ "
        "(8) ภาพรอบนี้ไม่แสดงสเกลแกนตั้งของแต่ละช่องเพราะเมนูเลือกช่องเปิดอยู่ จึงใช้เฉพาะค่าทางเวลา"
    )
    doc.add(tbody(txt))

    def us3(xs):
        return " / ".join(f(x, 0) for x in xs)
    rows = []
    for b in (r30, r60):
        T = b["T_mean_us"]
        for key, name in (("rising", "Floating ขาขึ้น"), ("falling", "Floating ขาลง")):
            cur, tr = b[f"cursor_{key}"], b[f"trace_{key}"]
            for ph in ("1", "2", "3"):
                q = cur["by_phase"][ph]
                rows.append([rpm_txt(b["speed_set"]), name, ph, us3(q["dx_us"]), f"{f(q['us_mean'], 0)} ± {f(q['us_sd'], 0)}",
                             f(q["deg_mean"]), us3(q["trace_us"])])
            rows.append([rpm_txt(b["speed_set"]), name, "<b>1 – 3</b>", f"<b>{cur['n']} ค่า</b>",
                         f"<b>{f(cur['us_mean'], 0)} ± {f(cur['us_sd'], 0)}</b>", f"<b>{f(cur['deg_mean'])} ± {f(cur['deg_sd'])}</b>",
                         f"<b>{f(tr['us_mean'], 0)} ± {f(tr['us_sd'], 0)} ({tr['n']} ช่วง)</b>"])
        if "cursor_period" in b:
            c = b["cursor_period"]
            rows.append([rpm_txt(b["speed_set"]), "หนึ่งคาบ", " / ".join(str(x) for x in c["phases"]), us3(c["dx_us"]),
                         f"{f(c['us_mean'], 0)} ± {f(c['us_sd'], 0)}", "360", us3(c["trace_us"])])
    label = doc.table(
        nbsp(f"การวัดช่วง Floating และคาบด้วยเคอร์เซอร์ในรอบที่ 2 (27 พ.ย. 2569, {R2['n_screens']} ภาพ จากการหยุดภาพครั้งเดียวต่อความเร็ว): $ΔX$ ของการวางเคอร์เซอร์ 3 ครั้งต่อเฟส, "
             f"ค่าเฉลี่ย ± SD, มุมไฟฟ้า $ΔX/T × 360°$ ($T = {f(r30['T_mean_us'], 0)}[ µs]$ และ ${f(r60['T_mean_us'], 0)}[ µs]$) และความยาวของช่วงเดียวกันที่โปรแกรมหาได้ "
             "(ในแถวเฟส 1 – 3 ช่องโปรแกรมคือค่าเฉลี่ย ± SD ของทุกช่วง Floating ที่เห็นในการบันทึก)"),
        [nbsp(h) for h in ["$n$ ที่ตั้ง\n(rpm)", "ช่วงที่วัด", "เฟส", "$ΔX$ ครั้งที่ 1 / 2 / 3\n(µs)", "เฉลี่ย ± SD\n(µs)", "มุมไฟฟ้า\n(°)", "โปรแกรม\n(µs)"]],
        [[nbsp(c) for c in r] for r in rows],
        [900, 1500, 800, 2000, 1350, 1250, 1946], ["center"] * 7)
    assert label == TAB["r2"], (label, TAB)

    rd = {q["file"]: q for q in R2["readings"]}

    def sub(fn, head, extra=""):
        q = rd[fn]
        dx = q["dx_us"]
        val = f"$ΔX = {f(dx / 1000, 3)}[ ms]$" if dx >= 1000 else f"$ΔX = {f(dx, 0)}[ µs]$"
        return f"{head}\n{val}{extra}"
    assert figure_pair(doc, [(shot("3000_1_R_3.png"), sub("3000_1_R_3.png", "(a) 3,000 rpm, 500 µs/div, Floating ขาขึ้นของเฟส 1")),
                             (shot("3000_1_F_3.png"), sub("3000_1_F_3.png", "(b) 3,000 rpm, 500 µs/div, Floating ขาลงของเฟส 1"))],
                       "การวัดช่วง Floating ด้วยเคอร์เซอร์ที่ 3,000 rpm (รอบที่ 2): ขาขึ้นเริ่มที่ขอบ Low เป็น Floating และจบที่จุดเริ่ม High "
                       "ส่วนขาลงเริ่มที่จุดสิ้นสุด High และจบที่ขอบ Floating เป็น Low เส้นสว่างสองเส้นในช่วง Floating คือระดับขณะ PWM ON และ OFF") == FIG["r2float"]
    assert figure_pair(doc, [(shot("6000_1_P.png"), sub("6000_1_P.png", "(a) 6,000 rpm, 200 µs/div, หนึ่งคาบของเฟส 1",
                                                        f", $1/ΔX = {f(cp['f_e_each'][0])}[ Hz]$")),
                             (shot("6000_1_R_2.png"), sub("6000_1_R_2.png", "(b) 6,000 rpm, 200 µs/div, Floating ขาขึ้นของเฟส 1"))],
                       "การวัดคาบและช่วง Floating ด้วยเคอร์เซอร์ที่ 6,000 rpm (รอบที่ 2): ความถี่ที่เคอร์เซอร์อ่านได้ใช้คำนวณความเร็วจากสมการ "
                       f"$n = 60f_{{e}}/p$ ได้ {f(cp['speed_each'][0], 0)} rpm") == FIG["r2period"]


def lab23_cover_objectives():
    return [
        "เพื่อศึกษาสัญญาณ 3 เฟส, Hall Sensor กับ Back EMF Sensing และ 6-Step เทียบกับ FOC ของ Brushless DC Motor และวิเคราะห์สัญญาณ Trapezoidal, Phase Shift, ลำดับเฟส และความเร็วจากความถี่ของ BEMF",
    ]

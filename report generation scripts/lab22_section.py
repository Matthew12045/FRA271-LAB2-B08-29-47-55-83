#!/usr/bin/env python3
"""Lab 2.2 (Stepper Motor) body and unified appendix subsections for the Group B08 report.

Uses the exact WordprocessingML primitives, typography (TH Sarabun New, <w:cs/>, thaiDistribute,
12 pt Cambria Math OMML, Unit captions below) and concise technical prose register of Lab 2.1.
Every measured number is read dynamically from stepper_data/report_b08/lab22_results.json.
"""
import csv
import json
import math
import os
import re

from lab21_docx import (
    Head,
    PRINTABLE_W,
    body,
    caption_xml,
    cell_jc,
    h_exp,
    h_lab,
    h_sec,
    p,
    plain,
    rich,
)

# Official course manual, lectures, TA BOM links and manufacturer datasheets (zero personal repos).
REF22 = {
    "manual": "คู่มือปฏิบัติการรายวิชา FRA271 LAB 2: Actuators (2026)",
    "lec6_12": "เอกสารประกอบการสอนรายวิชา FRA271 Lecture 6: Robotic Sensing และ Lecture 12: Actuator 02 (2026)",
    "lec11_12": "เอกสารประกอบการสอนรายวิชา FRA271 Lecture 11: Actuator 01 และ Lecture 12: Actuator 02 (2026)",
    "stepper_bom": "RS PRO. Hybrid Stepper Motor (Course BOM). https://tinyurl.com/yesjuxm9",
    "drv_ds": "Texas Instruments. DRV8825 Datasheet. https://www.ti.com/lit/ds/symlink/drv8825.pdf",
    "drv_bom": "Pololu. DRV8825 Carrier (BOM & FAQ). https://tinyurl.com/nhfjz6cv | https://www.pololu.com/product/2982/faqs",
    "nucleo_bom": "STMicroelectronics. NUCLEO-G474RE (BOM). https://tinyurl.com/yc2ybzkh",
    "amt": "Same Sky. AMT10-V Encoder (Datasheet & BOM). https://www.sameskydevices.com/product/resource/amt10-v.pdf | https://tinyurl.com/3djwhypt",
    "oriental": "Oriental Motor. Stepper Motor Basics. https://www.orientalmotor.com/stepper-motors/technology/stepper-motor-basics.html",
    "ti_an": "Texas Instruments. Stepper Drive Considerations (SLVA488A). https://www.ti.com/lit/an/slva488a/slva488a.pdf",
    "repo_course": "FRA271 Lab 2 Starter Repository. https://github.com/MINIFI2548/FRA271_LAB2_ACTUATOR_FRAB12",
}

# Labels continue after Lab 2.1's. The order of the keys below is the order in which the items are created;
# set_lab22_labels() numbers them from the counts of the Lab 2.1 items (the combined builder passes the real
# counts, so a figure added to Lab 2.1 renumbers Lab 2.2 by itself). fig()/tab()/eq() assert every label.
_FIG_BODY = ["arch", "modes_ex", "r3_fft", "r45_freq", "ts_curve", "r6f_jump", "r8f_views", "r8_ts", "r8_ramp"]
_FIG_APP_A = ["sim_step"]
_FIG_APP_B = ["r8f_half", "start_ts", "r8_accel", "diag_step"]          # diag_step stays last (Lab 2.3 follows it)
_TAB_BODY = ["drv_truth", "r3_modes", "r45_compact", "r7_pros", "r8f_matrix"]
_TAB_APP_A = ["pins_step", "exp_step", "code_step"]                      # code_step stays last
_TAB_APP_B = ["check_step", "r8_old", "r45_full48"]                      # r45_full48 stays last
_EQ_BODY = ["kinematics", "micro_i", "enc_res", "torque_rl", "ramp_accel", "lost_steps"]
FIG22, TAB22, EQ22 = {}, {}, {}
NBSP = " "


def set_lab22_labels(fig0=16, tab0=3, eq0=15, app_a_fig0=3, app_a_tab0=2, app_b_fig0=8, app_b_tab0=3):
    """Number Lab 2.2's items after the last Lab 2.1 item of each kind (defaults: รูปที่ 16, ตารางที่ 3,
    สมการ (15), รูปที่ ก.3, ตารางที่ ก.2, รูปที่ ข.8, ตารางที่ ข.3). The dicts are updated in place."""
    FIG22.clear(), TAB22.clear(), EQ22.clear()
    FIG22.update({k: f"รูปที่ {fig0 + i + 1}" for i, k in enumerate(_FIG_BODY)})
    FIG22.update({k: f"รูปที่ ก.{app_a_fig0 + i + 1}" for i, k in enumerate(_FIG_APP_A)})
    FIG22.update({k: f"รูปที่ ข.{app_b_fig0 + i + 1}" for i, k in enumerate(_FIG_APP_B)})
    TAB22.update({k: f"ตารางที่ {tab0 + i + 1}" for i, k in enumerate(_TAB_BODY)})
    TAB22.update({k: f"ตารางที่ ก.{app_a_tab0 + i + 1}" for i, k in enumerate(_TAB_APP_A)})
    TAB22.update({k: f"ตารางที่ ข.{app_b_tab0 + i + 1}" for i, k in enumerate(_TAB_APP_B)})
    EQ22.update({k: eq0 + i + 1 for i, k in enumerate(_EQ_BODY)})


set_lab22_labels()


def f(x, d=2):
    """Number with d decimals and a true Unicode minus sign."""
    s = f"{abs(x):.{d}f}"
    return ("−" if x < 0 and float(s) != 0 else "") + s


def fsign(x, d=2):
    """Signed number with explicit + or − sign."""
    s = f"{abs(x):.{d}f}"
    if float(s) == 0:
        return "0" if d == 0 else s
    return ("+" if x > 0 else "−") + s


def thousands(x, d=0):
    s = f"{abs(x):,.{d}f}"
    return ("−" if x < 0 and float(f"{abs(x):.{d}f}") != 0 else "") + s


def sci(x, d=2):
    """3.41 × 10^{−12} as an inline equation (no e-notation in the text)."""
    e = math.floor(math.log10(abs(x)))
    m = f(x / 10 ** e, d)
    return f"${m} × 10^{{{f(e, 0)}}}$"


def exact(x):
    """An exact theoretical value with no trailing zeros: 60, 7.5, 1.875 (thousands separated)."""
    return thousands(x, 3).rstrip("0").rstrip(".")


def load_lab22_results(lab2_root):
    path = os.path.join(lab2_root, "stepper_data", "report_b08", "lab22_results.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_lab22_sfr(lab2_root):
    """Start-from-rest runs of 27 Nov (R6F jumps, R8F fixed-speed ramps): tools/lab22_startfromrest_report.m."""
    path = os.path.join(lab2_root, "stepper_data", "report_b08", "lab22_startfromrest.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_lab22_gentleramp(lab2_root):
    """What the shaft does after a stall in the 20 Nov ramps (R8): tools/lab22_gentleramp_figure.m."""
    path = os.path.join(lab2_root, "stepper_data", "report_b08", "lab22_gentleramp.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _fisher_two_sided(a, b, c, d):
    """Two-sided Fisher exact p for the 2 x 2 table [[a, b], [c, d]] (small counts)."""
    n1, n2, k = a + b, c + d, a + c

    def pmf(x):
        return math.comb(n1, x) * math.comb(n2, k - x) / math.comb(n1 + n2, k)

    p0 = pmf(a)
    return sum(pmf(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pmf(x) <= p0 * (1 + 1e-9))


def _make_multipage_table(headers, rows, widths, aligns=None, sz=28, total=PRINTABLE_W):
    """Multi-page Word table at 14 pt: header repeats via tblHeader, rows break cleanly across pages,
    and only the last body row uses keepNext so the caption below stays attached."""
    widths = list(widths)
    s = sum(widths)
    if s != total:
        widths = [int(round(w * total / s)) for w in widths]
        widths[-1] += total - sum(widths)
    aligns = aligns or ["center"] * len(headers)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    tbl_pr = (
        '<w:tblPr><w:tblStyle w:val="TableGrid"/>'
        f'<w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:jc w:val="center"/>'
        '<w:tblCellMar><w:top w:w="18" w:type="dxa"/><w:left w:w="55" w:type="dxa"/>'
        '<w:bottom w:w="18" w:type="dxa"/><w:right w:w="55" w:type="dxa"/></w:tblCellMar></w:tblPr>'
    )

    def cell(text, w, al, bold=False, shade=None, keep_next=False):
        shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else ""
        ps = "".join(p(rich(ln, sz=sz, bold=bold), jc=cell_jc(al, ln), keep_next=keep_next) for ln in str(text).split("\n"))
        return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>{ps}</w:tc>'

    hdr = "".join(cell(h, w, "center", True, "E8EEF5", keep_next=True) for h, w in zip(headers, widths))
    trs = [f"<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>{hdr}</w:tr>"]
    n_rows = len(rows)
    for idx, r in enumerate(rows):
        kn = idx == n_rows - 1
        trs.append(
            "<w:tr><w:trPr><w:cantSplit/></w:trPr>"
            + "".join(cell(v, w, a, keep_next=kn) for v, w, a in zip(r, widths, aligns))
            + "</w:tr>"
        )
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"


def _r3_by_mode(S, m_val):
    return next(r for r in S["R3"]["modes"] if r["microstep_M"] == m_val)


def _r45_cell(S, m_val, hz):
    return next(c for c in S["R4_R5"]["cells"] if c["microstep_M"] == m_val and c["freq_hz"] == hz)


def _r45_ripple(S):
    """{M: {f_step: within-run ripple SD (rpm) of the synchronous trials}} from the unrounded R4/R5 cells."""
    out = {}
    for c in S["R4_R5"]["cells"]:
        out.setdefault(c["microstep_M"], {})[c["freq_hz"]] = c["sync_ripple_sd_rpm"]
    return dict(sorted(out.items()))


def _full_stalled_rows(lab2_root):
    """Rows of R4_R5_trials_b08.csv for the Full Step trials that lost step (Stalled = 1)."""
    path = os.path.join(lab2_root, "stepper_data", "report_b08", "tables", "R4_R5_trials_b08.csv")
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["Microstep_M"] == "1" and r["Stalled"] == "1"]
    return [{"Freq_Hz": int(float(r["Freq_Hz"])), "Signed_RPM": float(r["Signed_RPM"]),
             "Signed_Ripple_SD_RPM": float(r["Signed_Ripple_SD_RPM"])} for r in rows]


def _r8_cond(S, short, accel):
    return next(c for c in S["R8"]["conditions"] if c["short"] == short and c["accel_hz_s"] == accel)


# =============================================================================================
# MAIN BODY: LAB 2.2 STEPPER MOTOR (EXPERIMENTS 1 AND 2)
# =============================================================================================
def build_lab22_body(doc, S, lab2_root):
    fig_dir = os.path.join(lab2_root, "stepper_data", "report_b08", "figures")

    def fig(key, filename, title, width_in=5.1):
        path = os.path.join(fig_dir, filename)
        label = doc.figure(path, title, width_in=width_in)
        assert label == FIG22[key], (key, label, FIG22[key])

    def tab(key, title, headers, rows, widths, aligns=None, sz=28, keep_together=True):
        label = doc.table(title, headers, rows, widths, aligns, sz=sz, keep_together=keep_together)
        assert label == TAB22[key], (key, label, TAB22[key])

    def eq(key, expr):
        got = doc.eq(expr)
        assert got == EQ22[key], (key, got, EQ22[key])

    def refs(items):
        for t in items:
            doc.add(plain(t, jc="left"))

    # Verified quantities from lab22_results.json
    r0 = S["R0"]
    pa1_p = r0["pa1_dc_path_proof"]
    r3 = S["R3"]
    r3_modes = r3["modes"]
    r3_full = _r3_by_mode(S, 1)
    r3_16 = _r3_by_mode(S, 16)
    r3_32 = _r3_by_mode(S, 32)
    fft1 = r3["fft_full_400hz"]["trial1"]
    fftm = r3["fft_full_400hz"]["mean_5trials"]
    trans = r3["t1_transients"]

    r45_comp = S["R4_R5"]["compact_summary"]
    r45_cells = S["R4_R5"]["cells"]
    max_sync_err = max(abs(c["sync_error_pct"]) for c in r45_cells)
    full_400 = _r45_cell(S, 1, 400)
    full_1600 = _r45_cell(S, 1, 1600)
    half_200 = _r45_cell(S, 2, 200)
    qtr_600 = _r45_cell(S, 4, 600)

    r6_full = S["R6"]["by_mode"]["Full"]
    r6_half = S["R6"]["by_mode"]["Half"]
    r6_full_800 = next(x for x in r6_full["per_freq_step_summary"] if x["freq_hz"] == 800)
    r6_half_200 = next(x for x in r6_half["per_freq_step_summary"] if x["freq_hz"] == 200)
    r6_full_2400 = next(x for x in r6_full["per_freq_step_summary"] if x["freq_hz"] == 2400)
    creep_rpm = [pct / 100 * r6_full_2400["theory_rpm"] for pct in r6_full_2400["signed_pct_trials"]]
    assert r6_full_2400["n_stalled"] == len(creep_rpm) and min(creep_rpm) > 0

    r8 = S["R8"]
    r8_ft = r8["full_step_regime_totals"]
    r8_ht = r8["half_step_regime_totals"]
    psc_diag = r8["half_step_psc_diagnostic"]
    psc_sd_min = min(d["PSC1to0_2585_2660Hz_SD_RPM"] for d in psc_diag)
    psc_sd_max = max(d["PSC1to0_2585_2660Hz_SD_RPM"] for d in psc_diag)
    psc_err_min = min(d["PSC1to0_Max_Abs_Err_Mean_RPM"] for d in psc_diag)
    psc_err_max = max(d["PSC1to0_Max_Abs_Err_Peak_RPM"] for d in psc_diag)
    calm_sd_min = min(d["SameShaftRPM_5200Hz_780RPM_SD_RPM"] for d in psc_diag)
    calm_sd_max = max(d["SameShaftRPM_5200Hz_780RPM_SD_RPM"] for d in psc_diag)
    f4000 = _r8_cond(S, "Full", 4000)
    f2000 = _r8_cond(S, "Full", 2000)
    f1000 = _r8_cond(S, "Full", 1000)
    f500 = _r8_cond(S, "Full", 500)
    h4000 = _r8_cond(S, "Half", 4000)
    h2000 = _r8_cond(S, "Half", 2000)
    h1000 = _r8_cond(S, "Half", 1000)
    h500 = _r8_cond(S, "Half", 500)
    half_cens_peaks = [t["peak_lost_steps"] for t in r8["trials"] if t["short"] == "Half" and t["reached_ceiling"]]
    half_stall_peaks = [t["peak_lost_steps"] for t in r8["trials"] if t["short"] == "Half" and t["stalled"]]
    red_min = min(m["ripple_reduction_pct"] for m in r3_modes)
    red_max = max(m["ripple_reduction_pct"] for m in r3_modes)
    shift_max = max(abs(m["lpf_mean_shift_rpm"]) for m in r3_modes)
    max_trial_sd = max(c["sync_trial_sd_rpm"] for c in r45_cells)
    err_cap = math.ceil(max_sync_err * 100) / 100  # upper bound for "below x %" phrasing
    r3_max_err = max(abs(m["signed_raw_error_pct"]) for m in r3_modes)
    r3_trial_sd_max = max(m["signed_raw_trial_sd_rpm"] for m in r3_modes)
    tors_hz = [t["Peak_Torsional_Hz"] for t in r3["fft_full_400hz"]["trials"]]
    fft_ratio = fftm["fstep_400hz_amp_rpm"] / fftm["fstep_div4_100hz_amp_rpm"]
    neg_pcts = [r["Neg_Samples_Pct"] for r in S["appendix_b_abs_vs_signed_sanity"] if r["Neg_Samples_Pct"] > 0]

    # R4/R5 ripple from the unrounded cells (compact_summary is already rounded to 0.01 rpm)
    rip = _r45_ripple(S)
    rip600_coarse = [rip[m][600] for m in rip if m <= 4]
    rip600_fine = [rip[m][600] for m in rip if m >= 8]
    rip600_full, rip600_half, rip600_qtr = rip[1][600], rip[2][600], rip[4][600]
    strong200 = [r["Mode"].split(" ")[0] for r in r45_comp if rip[r["Microstep_M"]][200] > 30]
    neg200 = [_r45_cell(S, m_val, 200)["neg_samples_pct"] for m_val in (1, 2)]
    max_fine_rpm = max(c["theory_rpm"] for c in r45_cells if c["microstep_M"] >= 4)
    assert _r45_cell(S, 2, 1200)["n_stall"] == 0 and _r45_cell(S, 1, 600)["n_stall"] == 2
    # Full Step trials 1-2 after the loss of step (600-1,600 Hz): within-run ripple SD and signed mean
    full_stalled = _full_stalled_rows(lab2_root)
    stall_sd = [r["Signed_Ripple_SD_RPM"] for r in full_stalled]
    stall_800 = sorted((r["Signed_RPM"] for r in full_stalled if r["Freq_Hz"] == 800), reverse=True)
    # Ripple at the same shaft speed (60 rpm): Full@200, Half@400, 1/4@800, 1/8@1600 Hz
    eq60 = [_r45_cell(S, m_val, hz)["sync_ripple_sd_rpm"] for m_val, hz in ((1, 200), (2, 400), (4, 800), (8, 1600))]
    # Position amplitude of the 400 Hz velocity ripple vs one encoder count
    fft_deg = 6 * fftm["fstep_400hz_amp_rpm"] / (2 * math.pi * 400)
    count_deg = 360 / 8192

    # R8: angular acceleration of the 500 - 4,000 Hz/s ramps, and the shaft speed of the torque limit
    alpha_full = [2 * math.pi * a / (1 * 200) for a in (500, 1000, 2000, 4000)]
    ceil_rpm_lo = min(r8_ft["physical_ceiling_range_rpm"][0], r8_ht["physical_ceiling_range_rpm"][0])
    ceil_rpm_hi = max(r8_ft["physical_ceiling_range_rpm"][1], r8_ht["physical_ceiling_range_rpm"][1])

    doc.add(h_lab("LAB 2.2: Stepper Motor", page_break=True))

    # ==========================================================================================
    # EXPERIMENT 1: Drive Modes & Frequency-to-Speed Relationship (R1-R5, R7, R9-R14)
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 1 โหมดการขับ Stepper Motor และความสัมพันธ์ของความถี่สัญญาณขับกับความเร็วรอบ"))

    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่อศึกษาหลักการทำงานและประเภทของ Stepper Motor (VR, PM และ Hybrid) การพันขดลวดแบบ Unipolar และ Bipolar และหลักการขับในแต่ละโหมด (Wave, Full, Half และ Microstep)",
        "เพื่อทดสอบการขับมอเตอร์จริงด้วยไดรเวอร์ DRV8825 ครบทั้ง 6 โหมด (Full ถึง 1/32 Step) พร้อมวิเคราะห์สเปกตรัมของสัญญาณความเร็วด้วย FFT และผลของ Low-Pass Filter ที่ 10 Hz",
        "เพื่ออธิบายว่าเหตุใดความเร็วรอบจึงขึ้นกับความถี่พัลส์ f_{step} และตัวหาร Microstep $M$ พร้อมเปรียบเทียบข้อดีและข้อเสียของแต่ละโหมด",
    ])

    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        "(1) ขณะที่มอเตอร์หมุนแบบ Synchronous (โรเตอร์หมุนตามสนามแม่เหล็กได้ทุกพัลส์โดยไม่เกิด Loss Step) ความเร็วรอบ $n = 60f_{step}/(MN_{full})$ จะแปรผันตรงกับความถี่พัลส์ f_{step} "
        "และแปรผกผันกับตัวหาร Microstep $M$ เมื่อ N_{full} = 200 Step/รอบ (1.8°/Step) ความเร็วที่วัดได้จึงควรคลาดเคลื่อนจากทฤษฎีไม่เกินร้อยละ 1 "
        "(2) เมื่อใช้ Microstep ละเอียดขึ้นจาก Full Step ไปจนถึง 1/32 Step แต่ละ Step จะเล็กลง มอเตอร์จึงควรหมุนเรียบขึ้น Ripple ของความเร็วลดลง และเกิด Loss Step จาก Mid-band Resonance น้อยลง "
        "(3) Butterworth Low-Pass Filter (LPF) ที่ 10 Hz ควรลด Ripple ซึ่งมีความถี่สูงกว่า 10 Hz มาก (เช่น ที่ f_{step} = 400 Hz) ได้มากกว่าร้อยละ 90 โดยไม่เปลี่ยนค่าเฉลี่ยของความเร็ว"
    ))

    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", ["โหมดการขับ 6 โหมดที่ตั้งผ่านขา M0–M2 ของ DRV8825 ($M = 1, 2, 4, 8, 16, 32$) และความถี่พัลส์ f_{step} ทั้งแบบคงที่ 400 Hz และแบบขั้นบันได 200 – 1,600 Hz (ขั้นละ 200 Hz)"]),
        ("ตัวแปรตาม:", ["Signed Speed เฉลี่ย (rpm), ความคลาดเคลื่อนเทียบทฤษฎี (%), Ripple ของความเร็ว (SD) ก่อนและหลังกรอง 10 Hz และสเปกตรัม FFT ของความเร็ว (0 – 500 Hz)"]),
        ("ตัวแปรควบคุม:", ["Hybrid Stepper Motor 1.8° ไดรเวอร์ DRV8825 (ตั้ง Current Limit คงที่ตลอดการทดลอง) แหล่งจ่าย 24 V ไม่มีโหลดที่เพลา วัดความเร็วด้วย Encoder AMT103-V (8,192 Count/รอบ) ที่คาบการสุ่มตัวอย่าง T_{s} = 1 ms และทำซ้ำ 5 ครั้งต่อเงื่อนไข"]),
    ])

    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        "Stepper Motor เป็นมอเตอร์แบบ Synchronous ไร้แปรงถ่านที่หมุนทีละ Step ด้วยมุมคงที่ตามลำดับการจ่ายกระแสให้ขดลวดสเตเตอร์ โครงสร้างโรเตอร์แบ่งได้ 3 ประเภทหลัก "
        f"({FIG22['arch']}(a)) คือ (1) Variable Reluctance (VR) ใช้โรเตอร์เหล็กอ่อนที่มีฟันและไม่มีแม่เหล็กถาวร จึงไม่มีแรงบิดยึดขณะตัดไฟ (Detent Torque = 0) และมี Step Angle ค่อนข้างหยาบ "
        "(2) Permanent Magnet (PM) ใช้โรเตอร์แม่เหล็กถาวรที่มีขั้วตามแนวรัศมี จึงมี Detent Torque และแรงบิดสูงกว่าแบบ VR แต่ Step Angle ยังหยาบ (7.5° – 15°) "
        "และ (3) Hybrid ซึ่งรวมข้อดีของทั้งสองแบบ โดยมีแม่เหล็กถาวรวางตามแนวแกนประกบด้วยแกนเหล็กฟันเฟือง 2 ชุด ชุดละ 50 ซี่ ที่วางเยื้องกันครึ่งระยะฟัน "
        "ทำให้ได้ Step Angle ละเอียด 1.8° (N_{full} = 200 Step/รอบ) และแรงบิดสูง ซึ่งเป็นชนิดที่ใช้ในชุดทดลองนี้ (RS PRO Hybrid 2 เฟส) "
        "ในด้านการพันขดลวด แบบ Unipolar (5 – 6 สาย) ใช้ขดลวดครั้งละครึ่งขดจึงขับได้ง่าย ส่วนแบบ Bipolar (4 สาย) ใช้ขดลวดเต็มขดโดยกลับทิศกระแสด้วย H-Bridge สองชุด จึงให้แรงบิดสูงกว่าราวร้อยละ 30 – 40 "
        "Holding Torque คือแรงบิดสูงสุดที่มอเตอร์ต้านได้ขณะหยุดนิ่งและจ่ายกระแสพิกัด ส่วน Detent Torque คือแรงบิดยึดเล็กน้อยจากแม่เหล็กถาวรขณะไม่จ่ายไฟ "
        f"ความเร็วรอบแปรผันตรงกับ f_{{step}} เพราะทุกครั้งที่ขา STEP (PC8, TIM20 CH3) ได้รับ Rising Edge ของพัลส์ ไดรเวอร์จะเลื่อนทิศของสนามแม่เหล็กสเตเตอร์ไปหนึ่ง Microstep $θ_{{μ}} = θ_{{s}}/M$ "
        f"และโรเตอร์จะถูกดึงให้หมุนตามไปยังตำแหน่งสมดุลใหม่ หากแรงบิดเพียงพอ โรเตอร์จะตามสนามได้ทุกพัลส์ (หมุนแบบ Synchronous) มุมที่หมุนได้ต่อวินาทีจึงเท่ากับ $f_{{step}}θ_{{μ}}$ "
        f"ซึ่งให้ความเร็วรอบ $n$ และความเร็วเชิงมุม ω ตามสมการที่ {EQ22['kinematics']}"
    ))
    eq("kinematics", r"\theta_{s} = \frac{360°}{N_{full}} \comma \theta_{\mu} = \frac{\theta_{s}}{M} \comma n = \frac{60 f_{step}}{M N_{full}} \comma \omega = \frac{2\pi f_{step}}{M N_{full}}")
    fig("arch", "D4_Stepper_Architecture.png",
        "(a) โครงสร้างโรเตอร์ของ Stepper Motor ทั้ง 3 ประเภท และ (b) แผนผังการเชื่อมต่อระหว่าง Simulink, NUCLEO-G474RE, DRV8825 และ AMT103-V", 5.5)
    doc.add(body(
        f"หลักการขับแบ่งได้ 4 แบบ ({FIG22['modes_ex']} และ{TAB22['drv_truth']}) คือ (1) Wave Drive (1-phase-on) จ่ายกระแสทีละเฟส ใช้กำลังไฟต่ำ แต่ได้แรงบิดเพียง $1/\\sqrt{{2}}$ (ประมาณร้อยละ 71) ของ Full Step "
        "ซึ่ง DRV8825 ไม่รองรับ (M0–M2\u00a0=\u00a0000 คือ Full Step ที่จ่าย 2 เฟสเสมอ) จึงกล่าวถึงในเชิงทฤษฎีเท่านั้น "
        "(2) Full Step (2-phase-on) จ่ายกระแสพร้อมกันทั้ง 2 เฟส ในการขับแบบดั้งเดิมที่จ่ายกระแสพิกัดเต็มทุกเฟสจะได้แรงบิดสูงกว่าการจ่ายเฟสเดียว $\\sqrt{2}$ เท่า "
        "แต่ DRV8825 จ่ายกระแสเฟสละ 71% ในโหมดนี้ ขนาดเวกเตอร์กระแสจึงเท่ากับ 100% เท่ากับโหมด Microstep แต่ Step Angle 1.8° ซึ่งหยาบทำให้หมุนกระตุกและมี Ripple สูง "
        "(3) Half Step สลับระหว่างการจ่าย 1 เฟสกับ 2 เฟส รวม 8 สถานะต่อรอบไฟฟ้า ทำให้ Step Angle เหลือ 0.9° "
        f"และ (4) Microstepping (1/4 – 1/32 Step) ซึ่ง DRV8825 ควบคุมกระแสของทั้งสองเฟสให้เป็นรูปคลื่นไซน์และโคไซน์ตามสมการที่ {EQ22['micro_i']} "
        "โดยวัดกระแสผ่านตัวต้านทาน Shunt แล้วตัด-ต่อแรงดันที่จ่ายให้ขดลวด (Current Chopping; Lecture 12) เพื่อให้กระแสเท่ากับค่าอ้างอิงในแต่ละ Microstep "
        "เวกเตอร์ผลรวมของกระแสสองเฟสจึงมีขนาดคงที่ แต่หมุนทิศได้ละเอียดถึง 0.05625° ต่อ Step (โหมด 1/32) "
        "ในด้านการวัด ความเร็วรอบวัดด้วย Encoder AMT103-V ความละเอียด 2,048 PPR ซึ่งเมื่อถอดรหัสแบบ Quadrature ×4 (Lecture 6) ด้วย TIM3 (PA6/PA7) จะได้ 8,192 Count ต่อรอบ "
        "เนื่องจากความเร็วคำนวณจากจำนวน Count ที่เปลี่ยนไปในแต่ละคาบ T_{s} = 1 ms ค่าความเร็วที่วัดได้จึงเปลี่ยนได้ครั้งละหนึ่งขั้น (Quantization Step) "
        f"เท่ากับ Δω = {f(r3['encoder_quantum_rad_s'], 4)} rad/s หรือ {f(r3['encoder_quantum_rpm_at_1khz'], 4)} rpm ต่อ 1 Count ตามสมการที่ {EQ22['enc_res']} "
        "ซึ่งเป็นสาเหตุหนึ่งของ Ripple ในสัญญาณความเร็วดิบ"
    ))
    eq("micro_i", r"I_{A} = I_{max}\text{cos}\paren{\theta_{e}} \comma I_{B} = I_{max}\text{sin}\paren{\theta_{e}} \comma \sqrt{I_{A}^{2} + I_{B}^{2}} = I_{max}")
    eq("enc_res", r"\Delta\omega = \frac{2\pi}{N_{CPR} T_{s}} \comma \Delta n = \frac{60}{N_{CPR} T_{s}}")
    fig("modes_ex", "D5_Drive_Modes_Excitation.png",
        "รูปคลื่นกระแสเฟส A, B และเวกเตอร์สนามสเตเตอร์ในโหมด (a) Wave Drive (ทฤษฎี) (b) Full Step (c) Half Step และ (d) Microstepping", 5.1)
    tab("drv_truth", "Truth Table ของขา M0–M2 (PB15–PB13) ของ DRV8825 กับ Step Angle และจำนวน Step ต่อรอบ",
        ["โหมดการขับ", "M0, M1, M2", "$M$", "Step Angle (°)", "Step/รอบ", "สถานะบน DRV8825"],
        [
            ["Wave Drive (1-phase)", "–", "1", "1.8", "200", "ไม่รองรับ (ทฤษฎีเท่านั้น)"],
            ["Full Step (2-phase)", "0, 0, 0", "1", "1.8", "200", "รองรับ (Mode 1)"],
            ["Half Step", "1, 0, 0", "2", "0.9", "400", "รองรับ (Mode 2)"],
            ["1/4 Step", "0, 1, 0", "4", "0.45", "800", "รองรับ (Mode 3)"],
            ["1/8 Step", "1, 1, 0", "8", "0.225", "1,600", "รองรับ (Mode 4)"],
            ["1/16 Step", "0, 0, 1", "16", "0.1125", "3,200", "รองรับ (Mode 5)"],
            ["1/32 Step", "1, 0, 1", "32", "0.05625", "6,400", "รองรับ (Mode 6)"],
        ],
        [2100, 1250, 700, 1600, 1250, 2846],
        ["left", "center", "center", "center", "center", "left"],
    )

    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.add(body(
        "รหัส R3, R4/R5, R6 และ R8 ในรายงานนี้คือหัวข้อที่ 3, 4 – 5, 6 และ 8 ของเกณฑ์การประเมิน Lab 2.2 ในคู่มือ ส่วน Exp Mode คือโหมดของบล็อก Experiment Scheduler "
        f"ในโมเดล Simulink ({TAB22['exp_step']}) ทุกการทดลองต่อสายตามคู่มือ ตั้ง Current Limit ของ DRV8825 ไว้ก่อนเริ่ม และปิดไดรเวอร์ (EN = 1) ทุกครั้งที่ไม่ได้ขับเพื่อป้องกันความร้อน"
    ))
    doc.steps([
        "วัดค่า Baseline (Exp Mode 1) ขณะปิดไดรเวอร์ (EN = 1) และมอเตอร์หยุดนิ่งนาน 5 s เพื่อหาค่าศูนย์ของ ADC ที่ขา PA1 และ PA0 และยืนยันว่าความเร็วที่วัดได้เป็นศูนย์ "
        "พร้อมตรวจจากผังวงจรว่าเซนเซอร์กระแส WCS1700 (PA1) ต่ออยู่เฉพาะในวงจรของ DC Motor",
        "ขับมอเตอร์ทีละโหมดครบ 6 โหมดที่ f_{step} = 400 Hz (R3, Exp Mode 2) โหมดละ 4 s แล้วปิดไดรเวอร์ (EN\u00a0=\u00a01) พัก 2 s ก่อนเปลี่ยนโหมด ทำซ้ำ 5 ครั้ง "
        "จากนั้นนำความเร็ว ω ที่บันทึกทุก 1 ms มาคำนวณเป็น Signed Speed (ความเร็วที่คงเครื่องหมายบวก-ลบของทุกตัวอย่างไว้ ไม่แปลงเป็นค่าสัมบูรณ์ $|ω|$) "
        "กรองด้วย Butterworth Low-Pass อันดับ 2 ที่ f_{c} = 10 Hz และวิเคราะห์สเปกตรัมด้วย FFT (Hann Window) ตลอดย่าน 0 – 500 Hz ซึ่งเป็นความถี่สูงสุดที่วิเคราะห์ได้ (Nyquist) ของการสุ่ม 1 kHz",
        "เพิ่มความถี่ f_{step} แบบขั้นบันไดจาก 200 ถึง 1,600 Hz ขั้นละ 200 Hz (8 ระดับ ระดับละ 4 s เปลี่ยนระดับแบบ Ramp) ในทุกโหมด โหมดละ 5 ครั้ง (R4/R5, Exp Mode 3 รวม 30 ไฟล์) "
        "แล้วเฉลี่ยความเร็วเฉพาะช่วง Steady State 1.5 – 3.9 s ของแต่ละระดับ โดยแยกครั้งที่มอเตอร์หมุนตามคำสั่ง (Synchronous) ออกจากครั้งที่เกิด Loss Step "
        "เพื่อไม่ให้ครั้งที่มอเตอร์หยุดหมุนดึงค่าเฉลี่ยลง",
    ])

    doc.add(h_sec("ผลการทดลอง"))
    doc.add(body(
        f"ค่า Baseline ขณะปิดไดรเวอร์ ($N = {thousands(r0['n_samples'])}$ ตัวอย่าง) ได้ PA1 = {thousands(r0['pa1_zero_counts'], 2)} ± {f(r0['pa1_sd_counts'], 2)} counts, "
        f"PA0 = {thousands(r0['pa0_zero_counts'], 2)} ± {f(r0['pa0_sd_counts'], 2)} counts และ ω = 0.0000 rad/s จึงใช้เป็นค่าศูนย์ของการวัดได้ "
        f"ที่ f_{{step}} = 400 Hz ({FIG22['r3_fft']}(a) และ{TAB22['r3_modes']}) มอเตอร์หมุนตรงตามทฤษฎีทั้ง 6 โหมด ความเร็วลดลงตามตัวหาร Microstep $M$ "
        f"จาก {f(r3_full['signed_raw_mean_rpm'], 3)} rpm (Full Step) เหลือ {f(r3_32['signed_raw_mean_rpm'], 3)} rpm (1/32 Step) คลาดเคลื่อนจากทฤษฎีไม่เกิน {f(r3_max_err, 3)}% "
        f"และ SD ระหว่างการทำซ้ำ 5 ครั้งไม่เกิน {f(r3_trial_sd_max, 3)} rpm ทุกโหมด "
        f"Ripple ของความเร็วดิบ (SD ภายในแต่ละครั้ง) ลดลงจาก {f(r3_full['signed_raw_ripple_sd_rpm'], 2)} rpm ในโหมด Full เหลือ {f(r3_32['signed_raw_ripple_sd_rpm'], 2)} rpm ในโหมด 1/32 "
        f"และเมื่อกรองด้วย LPF 10 Hz Ripple ลดลงอีก {f(red_min, 1)} – {f(red_max, 1)}% โดยค่าเฉลี่ยเปลี่ยนไปไม่เกิน {f(shift_max, 3)} rpm ({FIG22['r3_fft']}(c)) "
        f"(ยอดชั่วขณะใน{FIG22['r3_fft']}(a) ขณะเริ่มขับเกิดจากโรเตอร์ถูกดึงเข้าหาขั้วแม่เหล็กเริ่มต้น)"
    ))
    doc.add(body(
        f"สเปกตรัม FFT ของโหมด Full Step ({FIG22['r3_fft']}(b)) มียอดใหญ่ที่สุดที่ f_{{step}} = 400 Hz ขนาด {f(fftm['fstep_400hz_amp_rpm'], 2)} rpm (เฉลี่ย 5 ครั้ง) "
        f"คิดเป็น {f(fftm['fstep_400hz_var_share_pct'], 1)}% ของความแปรปรวนของ Ripple ซึ่งเป็นการกระตุกตามจังหวะของ Step รองลงมาคือ $f_{{step}}/4$ = 100 Hz "
        f"({f(fftm['fstep_div4_100hz_amp_rpm'], 2)} rpm) ซึ่งเป็นความถี่ของรอบไฟฟ้า เพราะใน Full Step กระแสครบหนึ่งรอบไฟฟ้าทุก 4 Step "
        f"และยอดที่ ≈ {f(fft1['Peak_Torsional_Hz'], 0)} Hz ในครั้งที่ 1 (เฉลี่ย 5 ครั้ง {f(fftm['torsional_freq_hz'], 0)} Hz, {f(fftm['torsional_amp_rpm'], 2)} rpm) ซึ่งเป็น Torsional Resonance f_{{n}} หรือความถี่ธรรมชาติที่โรเตอร์แกว่งรอบตำแหน่งสมดุลคล้ายมวลติดสปริง"
    ))
    fig("r3_fft", "Fig_S2_R3_Modes_RawVsLPF_FFT.png",
        "ผลการขับจริงทั้ง 6 โหมดที่ f_{step} = 400 Hz (a) Signed Speed ก่อนกรอง (Raw) เทียบกับหลังกรองด้วย LPF 10 Hz และค่าทางทฤษฎี (การทดลองครั้งที่ 1) "
        "(b) สเปกตรัม FFT 0 – 500 Hz ของ Full Step และ (c) Ripple SD ที่ลดลงด้วย LPF ($n = 5$)", 5.55)
    r3_rows = [
        [
            m["mode"],
            f(m["theory_rpm"], 2 if m["microstep_M"] >= 16 else 1),
            f"{f(m['signed_raw_mean_rpm'], 3)} ± {f(m['signed_raw_trial_sd_rpm'], 3)}",
            fsign(m["signed_raw_error_pct"], 3),
            f(m["signed_raw_ripple_sd_rpm"], 2),
            f"{f(m['signed_lpf_mean_rpm'], 3)} ({f(m['signed_lpf_ripple_sd_rpm'], 2)})",
            f"−{f(m['ripple_reduction_pct'], 1)}%",
        ]
        for m in r3_modes
    ]
    tab("r3_modes", "ผลการขับทั้ง 6 โหมดที่ f_{step} = 400 Hz ($n = 5$) เปรียบเทียบ Signed Speed ก่อนกรอง (Raw) กับหลังกรองด้วย LPF 10 Hz "
        "(± คือ SD ระหว่างการทำซ้ำ ส่วน Ripple SD คือการแกว่งภายในแต่ละครั้ง หน่วย rpm)",
        ["โหมด", "ทฤษฎี\n(rpm)", "Raw เฉลี่ย ± SD\n(rpm)", "คลาด\n(%)", "Ripple SD\nRaw", "LPF เฉลี่ย\n(Ripple SD)", "Ripple\nลดลง"],
        r3_rows,
        [1200, 850, 2250, 1050, 1050, 2246, 1100],
        ["left", "center", "center", "center", "center", "center", "center"],
    )
    fig("r45_freq", "Fig_S1_R4R5_FreqVsSpeed.png",
        "ความสัมพันธ์ระหว่างความถี่กับความเร็วรอบทั้ง 6 โหมด (200 – 1,600 Hz, $n = 5$) (a) Signed Speed เทียบกับทฤษฎี "
        "(จุดโปร่งสีแดงคือ Full Step ครั้งที่ 1 – 2 ที่เกิด Loss Step) และ (b) Heatmap ของ Ripple SD", 5.55)
    doc.add(body(
        f"ตลอด 48 เงื่อนไขของการเพิ่มความถี่แบบขั้นบันได (6 โหมด × 8 ความถี่; {FIG22['r45_freq']} และ{TAB22['r45_compact']} ส่วนตารางเต็มอยู่ใน{TAB22['r45_full48']}) "
        f"ทุกครั้งที่มอเตอร์หมุนแบบ Synchronous มีความเร็วคลาดเคลื่อนจากทฤษฎีไม่เกิน {f(max_sync_err, 3)}% เช่น Full Step ที่ 400 Hz ได้ {f(full_400['sync_mean_rpm'], 3)} ± {f(full_400['sync_trial_sd_rpm'], 3)} rpm "
        "ซึ่งเป็นค่าเดียวกับที่ใช้ตรวจสเกลของ Encoder ใน Lab 2.1 (ตารางที่ ข.1) "
        "ข้อยกเว้นเดียวคือโหมด Full Step ซึ่งเกิด Loss Step ที่ 600 Hz ใน 2 จาก 5 ครั้ง (ครั้งที่ 1 และ 2) และเริ่มหมุนใหม่ไม่ได้ตลอดช่วง 600 – 1,600 Hz ที่เหลือ "
        "เพราะสูงกว่าความถี่ Pull-in "
        f"โรเตอร์จึงสั่นอยู่กับที่ (เฉลี่ยใกล้ 0 rpm, Ripple SD {f(min(stall_sd), 0)} – {f(max(stall_sd), 0)} rpm) ยกเว้นที่ 800 Hz ซึ่งถอยหลังช้า ๆ "
        f"({f(stall_800[0], 1)} และ {f(stall_800[1], 1)} rpm) ในทิศเดียวกับ Backward Creep ที่พบในการทดสอบ Step Input ชุดเดียวกัน (ภาคผนวก ข.2) "
        f"ขณะที่ครั้งที่ 3 – 5 ยังหมุนตรงตามทฤษฎีจนถึง 1,600 Hz ({f(full_1600['sync_mean_rpm'], 3)} rpm) "
        f"Heatmap ของ Ripple ใน{FIG22['r45_freq']}(b) แสดงว่าโหมด {' และ '.join(strong200)} สั่นแรงที่ 200 Hz "
        f"และโหมด Full, Half และ 1/4 สั่นแรงที่ 600 Hz (Ripple SD {f(min(rip600_coarse), 1)} – {f(max(rip600_coarse), 1)} rpm) เรียกต่อไปว่า Resonance ย่าน ~600 Hz (Mid-band Resonance ในสมมติฐาน) "
        f"ส่วนโหมด 1/8 – 1/32 มี Ripple ที่ 600 Hz เพียง {f(min(rip600_fine), 1)} – {f(max(rip600_fine), 1)} rpm และไม่เกิด Loss Step เลย "
        f"ข้อดีและข้อเสียของแต่ละโหมดสรุปไว้ใน{TAB22['r7_pros']}"
    ))
    r45_rows = [
        [
            row["Mode"],
            row["Speed_Range_RPM"],
            f"{f(row['Sync_Max_Abs_Error_Pct'], 3)}%",
            f(rip[row["Microstep_M"]][200], 1),
            f(rip[row["Microstep_M"]][600], 1),
            f(sum(rip[row["Microstep_M"]][hz] for hz in (1000, 1200, 1400, 1600)) / 4, 1),
            "Loss Step 2/5 ครั้ง (≥ 600 Hz)" if "2/5" in row["Stall_Summary"] else "ไม่เกิด Loss Step (5/5 ครั้ง)",
        ]
        for row in r45_comp
    ]
    tab("r45_compact", "สรุปการเพิ่มความถี่แบบขั้นบันได 200 – 1,600 Hz ทั้ง 6 โหมด ($n = 5$; ความคลาดเคลื่อนคิดเฉพาะครั้งที่ไม่เกิด Loss Step "
        f"Ripple SD หน่วย rpm โดยคอลัมน์ 1–1.6 kHz เป็นค่าเฉลี่ยช่วง 1,000 – 1,600 Hz; ครบ 48 เงื่อนไขใน{TAB22['r45_full48'].replace(' ', NBSP)})",
        ["โหมด", "ช่วงความเร็ว\n(rpm)", "คลาดสูงสุด", "Ripple SD\n200 Hz", "Ripple SD\n600 Hz", "Ripple SD\n1–1.6 kHz", "สถานะ Loss Step"],
        r45_rows,
        [1200, 1250, 1200, 1050, 1050, 1150, 2846],
        ["left", "center", "center", "center", "center", "center", "left"],
    )
    tab("r7_pros", "เปรียบเทียบข้อดี-ข้อเสียและการประยุกต์ใช้งานจริงของแต่ละโหมดการขับเคลื่อน",
        ["โหมด", "ข้อดีและจุดเด่น", "ข้อจำกัด", "งานที่เหมาะสม"],
        [
            ["Wave (1.8°)", "ใช้กำลังไฟต่ำที่สุด (จ่ายครั้งละ 1 เฟส)", "แรงบิดเพียง 70.7% ของ Full Step สั่นสูง และ DRV8825 ไม่รองรับ", "โหลดเบามากที่ต้องการประหยัดพลังงาน (ต้องใช้วงจรขับเฉพาะ)"],
            ["Full (1.8°)", "แรงบิดสูงในการขับแบบดั้งเดิม (บน DRV8825 เวกเตอร์กระแสเท่าโหมดอื่น) และใช้ความถี่พัลส์ต่ำที่สุดเมื่อเทียบที่ความเร็วรอบเท่ากัน",
             f"Ripple สูง ({f(rip600_full, 1)} rpm ที่ 600 Hz) และเกิด Loss Step ที่ Resonance 600 Hz ได้ (2 ใน 5 ครั้ง)", "งานที่ต้องการแรงบิดสูงที่ความเร็วปานกลาง นอกย่าน Resonance"],
            ["Half (0.9°)", "ละเอียดขึ้น 2 เท่า ผ่านย่าน 600 Hz ได้ครบ 5 ใน 5 ครั้ง และเร่งได้ถึงความเร็วสูง", "ต้องใช้ f_{step} สูงขึ้น 2 เท่า และยังหมุนกระตุกกว่าโหมด Microstep", "งานขับเคลื่อนทั่วไป เช่น สายพานลำเลียง"],
            ["Microstep\n(1/4–1/32)", f"หมุนนุ่มนวลที่สุด (ละเอียดถึง 0.05625°) ที่ความเร็วเพลาเท่ากัน 60 rpm ลด Ripple จาก {f(eq60[0], 1)} (Full) เหลือ {f(min(eq60[2:]), 1)} – {f(max(eq60[2:]), 1)} rpm (1/4 – 1/8)",
             "แรงบิดที่เพิ่มต่อ 1 Microstep เหลือ $T_{hold}\\text{sin}(90°/M)$ และต้องใช้ f_{step} สูงขึ้น $M$ เท่า", "เครื่องพิมพ์ 3 มิติ แขนกล กล้องติดตามวัตถุ CNC และงานที่ต้องการความละเอียดสูงและเสียงเงียบ"],
        ],
        [1450, 2750, 2900, 2646],
        ["left", "left", "left", "left"],
    )

    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        "ผลการทดลองสนับสนุนสมมติฐานข้อ 1 และข้อ 3 และสนับสนุนข้อ 2 เพียงบางส่วน "
        f"(1) ความเร็วรอบเป็นไปตามสมการที่ {EQ22['kinematics']} โดยคลาดเคลื่อนไม่เกิน {f(max_sync_err, 3)}% ในทุกเงื่อนไขที่ไม่เกิด Loss Step (ความเร็ว 1.875 – 480 rpm) "
        f"และทำซ้ำได้เที่ยงตรง (SD ระหว่างครั้งในการเพิ่มความถี่แบบขั้นบันไดไม่เกิน {f(max_trial_sd, 3)} rpm) "
        f"(2) ที่ 180 rpm Full Step เกิด Loss Step 2 ใน 5 ครั้ง แต่ Half Step (1,200 Hz) ไม่เกิดเลย ส่วนโหมด 1/4 – 1/32 ทดสอบได้ไม่เกิน {f(max_fine_rpm, 0)} rpm "
        f"จึงยังยืนยันเรื่อง Loss Step ที่ความเร็วเดียวกันไม่ได้ โหมด Half และ 1/4 ยังสั่นแรงที่ 600 Hz (Ripple {f(rip600_half, 1)} และ {f(rip600_qtr, 1)} rpm) "
        "การลด Resonance จึงเห็นชัดเมื่อใช้ Microstep ตั้งแต่ 1/8 ขึ้นไป และเมื่อเทียบที่ความเร็วเพลาเท่ากัน Ripple ลดลงจนถึงโหมด 1/4 – 1/8 แล้วถูกจำกัดด้วยความละเอียดของ Encoder "
        f"และ (3) LPF 10 Hz ลด Ripple ได้ {f(red_min, 1)} – {f(red_max, 1)}% โดยค่าเฉลี่ยเปลี่ยนไม่เกิน {f(shift_max, 3)} rpm"
    ))

    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        f"ความคลาดเคลื่อนที่ต่ำกว่า {f(err_cap, 2)}% แสดงว่าเมื่อมอเตอร์หมุนแบบ Synchronous ความเร็วเฉลี่ยถูกกำหนดโดยความถี่พัลส์จาก Crystal Oscillator ของ MCU โดยตรง "
        "ไม่ขึ้นกับแรงดันหรือโหลดเหมือน DC Motor ใน Lab 2.1 ส่วนยอด FFT ที่ 400 Hz ขนาด "
        f"{f(fftm['fstep_400hz_amp_rpm'], 1)} rpm คิดเป็นการแกว่งเชิงมุมเพียงประมาณ {f(fft_deg, 3)}° ซึ่งใกล้ความละเอียด 1 Count ของ Encoder ({f(count_deg, 3)}°) "
        "ขนาดของยอดนี้จึงรวมผลของ Quantization ไว้ด้วย ไม่ใช่การกระตุกของโรเตอร์ทั้งหมด "
        "ทั้งนี้ความเร็วทุกค่าในรายงานคำนวณจาก Signed Speed เพราะการเฉลี่ยค่าสัมบูรณ์ $|ω|$ ของโมเดลเดิมให้ค่าสูงเกินจริงเมื่อโรเตอร์แกว่งถอยหลังชั่วขณะ "
        f"(รายละเอียดในภาคผนวก ข.2 และ{FIG22['diag_step']}(a))"
    ))
    doc.add(body(
        "การเทียบ Ripple ที่ f_{step} เดียวกันยังไม่ใช่การเทียบที่เท่าเทียม เพราะความเร็วเพลาต่างกันถึง 32 เท่า และที่ความเร็วต่ำ Ripple ถูกจำกัดด้วย Quantization Step "
        f"{f(r3['encoder_quantum_rpm_at_1khz'], 2)} rpm/count เมื่อเทียบที่ความเร็วเพลาเท่ากัน 60 rpm ({TAB22['r45_full48']}) Ripple ลดลงจาก {f(eq60[0], 1)} rpm (Full) "
        f"เหลือ {f(eq60[1], 1)} rpm (Half) และ {f(eq60[2], 1)} rpm (1/4) แล้วคงที่ราว {f(eq60[3], 1)} rpm ที่ 1/8 แสดงว่า Microstepping ลดการกระตุกได้จริงจนถึงประมาณ 1/4 – 1/8 "
        "ส่วนความละเอียดที่สูงกว่านั้น Encoder ที่ 1 kHz แยกความต่างไม่ได้ ทั้งนี้การสั่นแรงที่ 600 Hz ผูกกับความถี่พัลส์ (Full, Half และ 1/4 ที่ 180, 90 และ 45 rpm) "
        f"และลดลงตาม $M$ ({f(rip600_full, 1)}, {f(rip600_half, 1)}, {f(rip600_qtr, 1)} และ {f(rip[8][600], 1)} rpm ที่ 1/8) จึงเป็น Resonance ของความถี่พัลส์ ไม่ใช่ของความเร็วเพลาเพียงอย่างเดียว "
        f"ส่วนการสั่นที่ 200 Hz (Full {f(rip[1][200], 1)}, Half {f(rip[2][200], 1)} rpm; ตัวอย่าง ω ติดลบ {f(min(neg200), 0)} – {f(max(neg200), 0)}%) "
        f"น่าจะเป็นการแกว่งที่ f_{{n}} ≈ {f(fftm['torsional_freq_hz'], 0)} Hz ({FIG22['r3_fft']}(b)) ซึ่งหน่วงไม่ทันภายในคาบ Step 5 ms "
        "นอกจากนี้ เมื่อมีโหลด แรงบิดที่เพิ่มขึ้นต่อ 1 Microstep มีเพียง $T_{hold}\\text{sin}(90°/M)$ (ประมาณ 4.9% ของ T_{hold} ที่ $M = 32$) "
        "ความละเอียดที่เพิ่มขึ้น $M$ เท่าจึงไม่ได้ทำให้ความแม่นยำของตำแหน่งจริงดีขึ้น $M$ เท่าเสมอไป"
    ))
    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        "ควรคำนวณค่าเฉลี่ยและกรอง LPF จาก Signed ω เสมอ เพื่อหลีกเลี่ยง Bias จากการแปลงเป็นค่าสัมบูรณ์เมื่อมอเตอร์หมุนช้าหรือแกว่งข้ามศูนย์",
        "ควรใช้โหมด 1/8 – 1/16 Microstep หรืออย่างน้อย Half Step เพื่อลดการสั่นและการเกิด Loss Step ในย่าน ~600 Hz",
        f"หากต้องการวัดกระแสเฟสของ Stepper ควรต่อเซนเซอร์กระแสอนุกรมกับสายเฟส เพราะ WCS1700 ที่ขา PA1 อยู่บนวงจรของ DC Motor ({TAB22['check_step']})",
    ])

    doc.add(h_sec("อ้างอิง"))
    refs([REF22["manual"], REF22["lec6_12"], REF22["stepper_bom"], REF22["drv_ds"], REF22["drv_bom"], REF22["nucleo_bom"], REF22["amt"]])

    # ==========================================================================================
    # EXPERIMENT 2: Loss step, start from rest and acceleration (27 Nov R6F/R8F runs; the 20 Nov ramp test R8
    # for the top-speed limit). Rewritten 27 Nov 2026; the old R6/R8 detail is in appendix ข.2.
    # ==========================================================================================
    doc.add(h_exp("การทดลองที่ 2 ปรากฏการณ์ Loss Step การเริ่มหมุนจากหยุดนิ่ง และผลของความเร่งต่อ Loss Step"))

    # 27 Nov start-from-rest runs (R6F jumps, R8F fixed-speed ramps): every number comes from lab22_startfromrest.json
    F = load_lab22_sfr(lab2_root)
    f6, h6 = F["R6F"]["full"], F["R6F"]["half"]
    f8t, h8t = F["R8F"]["full"]["targets"], F["R8F"]["half"]["targets"]
    accs = f8t[0]["accel_fullstep_hz_s"]                      # 4,000 ... 128,000 Hz/s, full-step equivalent
    assert [t["target_rpm"] for t in f8t] == [t["target_rpm"] for t in h8t] == [240, 300, 360]
    assert all(t["accel_fullstep_hz_s"] == accs for t in f8t + h8t) and accs[0] == 4000 and accs[-1] == 128000
    assert all(t["jump_n_lost"] == t["n_runs"] == 10 for t in f8t + h8t)
    lost_top_f = [t["mean_lost_pct"][len(accs) - 1] for t in f8t]    # at 128,000 Hz/s, by target speed
    lost_top_h = [t["mean_lost_pct"][len(accs) - 1] for t in h8t]
    n_top_f = [int(t["n_lost_ramps"][-1]) for t in f8t]
    n_top_h = [int(t["n_lost_ramps"][-1]) for t in h8t]
    assert lost_top_f == sorted(lost_top_f) and lost_top_h == sorted(lost_top_h)
    n_slow = sum(a <= 8000 for a in accs)                          # accelerations up to 8,000 Hz/s
    assert all(n == 0 for t in f8t + h8t for n in t["n_lost_ramps"][:n_slow])
    slow_lost_max = max(max(t["mean_lost_pct"][:n_slow]) for t in f8t + h8t)
    jump_lost = [t["mean_lost_pct"][-1] for t in f8t + h8t]
    half_clean = [a for k, a in enumerate(accs) if all(n == 0 for t in h8t for n in t["n_lost_ramps"][:k + 1])]
    a50_vals = [t["a50_interp_fullstep_hz_s"] for t in f8t + h8t if t["a50_interp_fullstep_hz_s"]]
    jump_acc = [t["jump_accel_fullstep_hz_s"] for t in f8t]
    full_mid = [(a, int(n)) for t in f8t for a, n in zip(accs, t["n_lost_ramps"]) if 8000 < a < accs[-1] and n > 0]
    assert full_mid and all(n == 0 for t in h8t for n in t["n_lost_ramps"][:accs.index(32000) + 1])
    c20 = {(c["mode"], int(c["freq_hz"])): c for c in F["compare_20nov"]}
    freq_ratio = h6["f50_hz"] / f6["f50_hz"]
    top_creep = [f6["mean_speed_rpm"][-1], h6["mean_speed_rpm"][-1]]          # stalled, but turning slowly, at the 720 rpm jump
    assert f6["speed_rpm"][-1] == h6["speed_rpm"][-1] == 720 and f6["n_started"][-1] == h6["n_started"][-1] == 0
    assert max(abs(v) for v in f6["mean_speed_rpm"][-6:-1] + h6["mean_speed_rpm"][-6:-1]) < 5      # the other never-start levels: near 0 rpm
    speed_ratio = F["R6F"]["half_over_full_f50_speed"]
    held_err = max(f6["held_speed_error_pct_max"], h6["held_speed_error_pct_max"])
    stall_lost = [min(f6["stalled_lost_pct_min_max"][0], h6["stalled_lost_pct_min_max"][0]),
                  max(f6["stalled_lost_pct_min_max"][1], h6["stalled_lost_pct_min_max"][1])]
    ramp_lo = min(r8_ft["physical_ceiling_range_hz"][0] / f6["f50_hz"], r8_ht["physical_ceiling_range_hz"][0] / h6["f50_hz"])
    ramp_hi = max(r8_ft["physical_ceiling_range_hz"][1] / f6["f50_hz"], 8000 / h6["f50_hz"])
    ramp_ms = [1000 * f8t[0]["target_fullstep_hz"] / accs[-1], 1000 * f8t[-1]["target_fullstep_hz"] / accs[-1]]
    assert f6["f_allpass_rpm"] == h6["f_allpass_rpm"]                          # same highest always-starts speed
    assert h6["f_none_rpm"] - h6["f_allpass_rpm"] > f6["f_none_rpm"] - f6["f_allpass_rpm"]   # Half: wider transition
    assert max(a["accel_hz_s"] for a in (f500, f1000, f2000, f4000)) <= accs[0]

    doc.add(h_sec("จุดประสงค์"))
    doc.numbered([
        "เพื่ออธิบายหลักการและเงื่อนไขที่ทำให้เกิด Loss Step รวมถึงความแตกต่างระหว่างความถี่ Pull-in (ย่าน Start/Stop) กับความถี่ Pull-out (ย่าน Slew)",
        "เพื่อหาความเร็วสูงสุดที่มอเตอร์เริ่มหมุนจากหยุดนิ่งได้เมื่อสั่งความถี่แบบ Step Input ในโหมด Full Step และ Half Step พร้อมตรวจสอบการทำซ้ำ 10 ครั้ง",
        "เพื่อวิเคราะห์ผลของความเร่งต่อ Loss Step ทั้งเมื่อความเร็วเป้าหมายคงที่และเปลี่ยนเฉพาะความเร่ง และต่อความถี่ที่เกิด Loss Step เมื่อเร่งแบบ Ramp จนถึงความเร็วสูง",
    ])

    doc.add(h_sec("สมมติฐาน"))
    doc.add(body(
        "สมมติฐานที่ 1 (การเริ่มหมุน): โหมด Half Step จะเริ่มหมุนจากหยุดนิ่งได้ที่ความถี่พัลส์สูงกว่า Full Step ประมาณ 2 เท่า แต่ที่ความเร็วรอบใกล้เคียงกัน "
        "เพราะขีดจำกัดขึ้นกับการเร่งโรเตอร์ให้ทันสนาม ไม่ใช่จำนวนพัลส์ต่อวินาที "
        "สมมติฐานที่ 2 (ความเร่ง): จากสมการสมดุลแรงบิด $T_{e}(f_{step}) ≥ T_{L} + J_{total}α$ เมื่อเร่งจากหยุดนิ่งไปยังความเร็วเป้าหมายเดียวกันด้วยความเร่งสูงขึ้น "
        "ต้องใช้แรงบิดไปเร่งความเฉื่อยมากขึ้น จึงสูญเสีย Step มากขึ้น และเพราะแรงบิดสูงสุดลดลงตามความเร็ว ความเร่งที่มอเตอร์ทนได้จึงควรลดลงเมื่อความเร็วเป้าหมายสูงขึ้น "
        "สมมติฐานที่ 3 (Pull-out): การเร่งแบบ Ramp ช้า ๆ จะทำให้หมุนได้ถึงความถี่สูงกว่าจุดเริ่มหมุนหลายเท่า จนถึงความเร็วที่แรงบิดไม่พอ "
        "ทั้งนี้การเร่งช้าเกินไปอาจทำให้โรเตอร์อยู่ในย่าน Mid-band Resonance นานจนเกิด Loss Step ได้เช่นกัน (Oriental Motor)"
    ))

    doc.add(h_sec("ตัวแปร"))
    doc.variables([
        ("ตัวแปรต้น:", [f"(1) ความถี่ของ Step Input จากหยุดนิ่ง 30 ระดับ (Full Step 100 – {thousands(f6['max_tested_hz'])} Hz โดยละเอียดขั้นละ 20 Hz ในช่วง 420 – 800 Hz "
                        "ส่วน Half Step ใช้ความถี่ 2 เท่าเพื่อให้ความเร็วเพลาเท่ากัน) "
                        f"(2) ความเร่งของการเร่งจากหยุดนิ่ง {len(accs)} ระดับ ({thousands(accs[0])} – {thousands(accs[-1])} Hz/s เทียบเท่า Full Step) และ Step Input "
                        "ที่ความเร็วเป้าหมาย 240, 300 และ 360 rpm "
                        "และ (3) อัตราเร่งของ Ramp เชิงเส้นจาก 200 Hz ถึง 8,000 Hz ที่ 500, 1,000, 2,000 และ 4,000 Hz/s ทั้งในโหมด Full Step และ Half Step"]),
        ("ตัวแปรตาม:", ["ความเร็วเพลาที่ทำได้จริง จำนวน Full Step ที่สูญเสียสะสม N_{lost} และสัดส่วนเทียบกับจำนวน Step ที่สั่ง ความถี่และความเร็วรอบที่เกิด Loss Step และสาเหตุ"]),
        ("ตัวแปรควบคุม:", ["Hybrid Stepper Motor 1.8° ไดรเวอร์ DRV8825 แหล่งจ่าย 24 V Current Limit คงที่ ไม่มีโหลด ปิดไดรเวอร์ (EN = 1) เพื่อรีเซ็ต N_{lost} ก่อนการขับทุกครั้ง "
                           "คาบสุ่มตัวอย่าง 1 ms การทดสอบจากหยุดนิ่งทำซ้ำ 10 ครั้งต่อเงื่อนไขโดยสลับลำดับเงื่อนไขแบบสุ่มในแต่ละครั้ง ส่วนการเร่งแบบ Ramp ถึง 8,000 Hz ทำซ้ำ 5 ครั้ง"]),
    ])

    doc.add(h_sec("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    doc.add(body(
        "Loss Step (หรือ Pole Slipping) คือการที่โรเตอร์หมุนตามสนามแม่เหล็กของสเตเตอร์ไม่ทัน เมื่อโรเตอร์ล้าหลังสนามเป็นมุมทางไฟฟ้า δ_{e} (50 เท่าของมุมเชิงกล) "
        "จะเกิดแรงบิดดึงกลับ $T_{e} = T_{max}\\text{sin}(δ_{e})$ "
        f"ตามสมการที่ {EQ22['torque_rl']} ตราบใดที่แรงบิดนี้มากพอสำหรับโหลด T_{{L}} แรงบิดที่ใช้เร่งความเฉื่อย J_{{total}}α และแรงเสียดทานหนืด $Bω$ โรเตอร์จะตามสนามได้ "
        "แรงบิดดึงกลับสูงสุดที่ δ_{e} = 90° (1 Full Step) เมื่อมุมล้าหลังเกินค่านี้ แรงบิดจะลดลงแม้โรเตอร์ล้าหลังมากขึ้น ระบบจึงไม่เสถียร "
        "และเมื่อเกิน 180° แรงบิดจะกลับทิศ โรเตอร์จึงตกไปยังตำแหน่งสมดุลถัดไปซึ่งห่างออกไป 360° ทางไฟฟ้า Pole Slipping หนึ่งครั้งจึงสูญเสีย 4 Full Step (7.2°) "
        f"แรงบิดสูงสุด T_{{max}} (เท่ากับ T_{{hold}} ขณะหยุดนิ่ง) ลดลงเมื่อความถี่สูงขึ้นด้วยสองสาเหตุ ซึ่งเห็นได้จากสมการแรงดันของขดลวดในสมการที่ {EQ22['torque_rl']} คือ "
        "(1) ความเหนี่ยวนำ $L$ จำกัดอัตราเพิ่มของกระแสไว้ที่ $di/dt = (v_{s} − Ri − e_{b})/L$ (Lecture 11) เมื่อคาบพัลส์สั้นลงจนกระแสกลับทิศไม่ทันภายในหนึ่ง Step กระแสเฉลี่ยจึงลดลง "
        "และ (2) Back-EMF e_{b} ซึ่งเพิ่มตามความเร็ว ω หักล้างแรงดันจากแหล่งจ่าย จึงเหลือแรงดันสำหรับขับกระแสน้อยลง"
    ))
    eq("torque_rl", r"T_{e} = T_{max}\paren{f_{step}}\text{sin}\paren{δ_{e}} \ge T_{L} + J_{total}α + B\omega \comma v_{s} = R i + L \frac{di}{dt} + e_{b}")
    doc.add(body(
        f"เส้นโค้งแรงบิด-ความเร็ว ({FIG22['ts_curve']}(a)) แบ่งการทำงานออกเป็นสองย่าน คือย่าน Start/Stop ใต้เส้น Pull-in ซึ่งมอเตอร์เริ่มหมุนหรือหยุดได้ทันทีที่ความถี่นั้นโดยไม่เกิด Loss Step "
        f"และย่าน Slew ระหว่างเส้น Pull-in กับเส้น Pull-out ซึ่งมอเตอร์หมุนต่อได้ก็ต่อเมื่อค่อย ๆ เร่งความถี่ขึ้นแบบ Ramp ({FIG22['ts_curve']}(b)) เท่านั้น "
        "บนเส้นโค้งยังมี Resonance Dip ที่แรงบิดลดลงในช่วงกลาง (~600 Hz) ซึ่งมอเตอร์มีโอกาสเกิด Loss Step สูง "
        f"สำหรับ Ramp เชิงเส้นตามสมการที่ {EQ22['ramp_accel']} ที่อัตราเร่ง $a$ (Hz/s) เท่ากัน Half Step ($M = 2$) มีความเร่งเชิงมุม α และแรงบิดที่ใช้เร่งความเฉื่อยเพียงครึ่งหนึ่งของ Full Step "
        "ส่วน Step Input เปลี่ยนคำสั่งจาก 0 เป็น f_{step} ภายในหนึ่งคาบสุ่มตัวอย่าง T_{s} = 1 ms ความเร่งของคำสั่งจึงเท่ากับ $a = f_{step}/T_{s}$ ซึ่งสูงกว่า Ramp หลายเท่า "
        f"Loss Step ในการทดลองนี้วัดเป็นจำนวน Full Step ที่สูญเสียสะสม N_{{lost}} ตามสมการที่ {EQ22['lost_steps']} ซึ่งเท่ากับจำนวน Step ที่สั่ง "
        "(คำนวณจากความถี่ f_{echo} ที่บอร์ดส่งกลับเพื่อยืนยันคำสั่งที่ได้รับ) ลบด้วยจำนวน Step ที่โรเตอร์หมุนได้จริงซึ่งวัดจาก Encoder"
    ))
    eq("ramp_accel", r"f\paren{t} = f_{0} + a t \comma α = \frac{d\omega}{dt} = \frac{2\pi a}{M N_{full}}")
    eq("lost_steps", r"N_{lost}\paren{t} = \frac{1}{M}\sum f_{echo}[k] T_{s} − \frac{N_{full}}{2\pi}\sum \omega[k] T_{s}")
    fig("ts_curve", "D6_Torque_Speed_PullIn_PullOut.png",
        "(a) เส้นโค้งแรงบิด-ความเร็วแสดงย่าน Start/Stop (ใต้เส้น Pull-in), ย่าน Slew (ระหว่างเส้น Pull-in กับ Pull-out), Resonance Dip ~600 Hz "
        "และแรงบิดที่ต้องเผื่อไว้เร่งความเฉื่อย $T_{accel} = Jα$ และ (b) การเร่งความถี่แบบ Ramp เทียบกับการสั่งความถี่แบบ Step Input", 5.5)

    def _by_accel(regime):
        """'4 ครั้งที่ 500 Hz/s และ 1 ครั้งที่ 1,000 Hz/s' for one Full-step regime."""
        parts = [f"{c['regime_counts'][regime]} ครั้งที่ {thousands(c['accel_hz_s'])} Hz/s"
                 for c in (f500, f1000, f2000, f4000) if c["regime_counts"][regime]]
        return ", ".join(parts[:-1]) + (" และ " if len(parts) > 1 else "") + parts[-1]

    doc.add(h_sec("ขั้นตอนการดำเนินงาน"))
    doc.steps([
        "ทดสอบการเริ่มหมุนจากหยุดนิ่งด้วย Step Input (R6F, Exp Mode 6): แต่ละระดับเริ่มจากปิดไดรเวอร์ (EN = 1) พัก 2 s ให้มอเตอร์หยุดและรีเซ็ต N_{lost} "
        "จากนั้นเปิดไดรเวอร์ที่ 0 Hz นาน 0.5 s เพื่อล็อกโรเตอร์ไว้ที่ตำแหน่ง Step แล้วสั่งความถี่เป้าหมายทันทีและคงไว้ 2.5 s "
        f"ทำครบ 30 ระดับโดยสลับลำดับแบบสุ่ม ทำซ้ำ 10 ครั้งทั้งโหมด Full และ Half (รวม {thousands(F['R6F']['validity']['n_slots'])} ระดับ)",
        "ทดสอบผลของความเร่งที่ความเร็วเป้าหมายคงที่ (R8F, Exp Mode 6): ใช้ลำดับพัก ล็อก และคงความถี่เช่นเดียวกับข้อ 1 "
        f"แต่เร่งจากหยุดนิ่งถึงความเร็วเป้าหมาย 240, 300 และ 360 rpm (Full Step {thousands(f8t[0]['target_hz'])}, {thousands(f8t[1]['target_hz'])} และ {thousands(f8t[2]['target_hz'])} Hz) "
        f"ด้วยความเร่งคงที่ {', '.join(thousands(a) for a in accs[:-1])} และ {thousands(accs[-1])} Hz/s เทียบเท่า Full Step และแบบ Step Input "
        f"ซึ่งมีความเร่งของคำสั่ง {thousands(min(jump_acc))} – {thousands(max(jump_acc))} Hz/s "
        "คำสั่งความถี่ขณะเร่งคือ $f\\paren{t} = \\text{max}\\paren{\\sqrt{\\frac{a}{2}} \\comma at}$ เพื่อให้คาบของ Step แรกเท่ากับของการเร่งคงที่จากหยุดนิ่ง "
        f"ทำซ้ำ 10 ครั้งทั้งสองโหมด (รวม {thousands(F['R8F']['validity']['n_slots'])} ระดับ)",
        "ทดสอบการเร่งแบบ Ramp จนถึงความเร็วสูง (R8, Exp Mode 5): เริ่มจากคงความถี่ไว้ที่ 200 Hz นาน 0.5 s ให้โรเตอร์​หมุน​ตามสนามได้ก่อน "
        "แล้วเพิ่มความถี่เชิงเส้นจนถึง 8,000 Hz ที่อัตราเร่ง 500, 1,000, 2,000 และ 4,000 Hz/s คงไว้ 1 s แล้วตั้ง EN = 1 ทำซ้ำเงื่อนไขละ 5 ครั้งทั้งสองโหมด (รวม 40 ไฟล์) "
        "ความถี่ที่เกิด Loss Step ของแต่ละครั้งคือ f_{echo} ณ จุดที่ความเร็วจริงเริ่มต่ำกว่าทฤษฎี ครั้งที่ไม่เกิด Loss Step จนถึง 8,000 Hz บันทึกเป็น ≥ 8,000 Hz "
        f"จากนั้นจำแนกสาเหตุตามความถี่ที่เกิด (เกณฑ์โดยละเอียดอยู่ในภาคผนวก ข.2 และ{TAB22['r8_old']})",
        "การตัดสินและการคำนวณ: ระดับใดที่ Signed Speed เฉลี่ยในช่วง 0.8 – 2.4 s หลังถึงความถี่เป้าหมายต่ำกว่าร้อยละ 85 ของทฤษฎี "
        "และ N_{lost} เฉลี่ยใน 0.2 s สุดท้ายของช่วงนั้น ≥ 4 Full Step (เท่ากับ Pole Slipping 1 ครั้ง) ถือว่าเกิด Loss Step "
        "ส่วนสัดส่วน Step ที่สูญเสียคือ N_{lost} หารด้วยจำนวน Step ที่สั่งจนถึงปลายช่วงเดียวกัน "
        "ระดับหนึ่งจะนำมาใช้ก็ต่อเมื่อ f_{echo} ตรงกับคำสั่งตลอดช่วงดังกล่าว กลับเป็น 0 ระหว่างล็อก และ Ramp ไปถึงบอร์ดตรงเวลา "
        f"(ใช้ได้ {thousands(F['R6F']['validity']['n_valid'])} จาก {thousands(F['R6F']['validity']['n_slots'])} ระดับของ R6F และครบ {thousands(F['R8F']['validity']['n_valid'])} ระดับของ R8F; {TAB22['check_step']})",
    ])

    doc.add(h_sec("ผลการทดลอง"))
    # Order and pinning (Head) follow the Word render of 27 Nov: text first, then each figure or table where the
    # page has room. settle() misjudges these pages by up to half a page, so nothing here is left for it to move.
    def pin(n=1):
        assert all(("<w:drawing>" in x or "<w:tbl>" in x) for x in doc.el[-n:])
        doc.el[-n:] = [Head(x) for x in doc.el[-n:]]

    doc.add(body(
        f"เมื่อสั่ง Step Input จากหยุดนิ่ง ({FIG22['r6f_jump']}) Full Step เริ่มหมุนได้ทุกครั้งจนถึง {thousands(f6['f_allpass_hz'])} Hz ({f(f6['f_allpass_rpm'], 0)} rpm) "
        f"เริ่มหมุนได้ครึ่งหนึ่งของจำนวนครั้งที่ {thousands(f6['f50_hz'])} Hz (ช่วงความเชื่อมั่น 95% {thousands(f6['f50_ci_lo_hz'])} – {thousands(f6['f50_ci_hi_hz'])} Hz; {f(f6['f50_rpm'], 0)} rpm) "
        f"และไม่เริ่มหมุนเลยตั้งแต่ {thousands(f6['f_none_hz'])} Hz ({f(f6['f_none_rpm'], 0)} rpm) "
        f"ส่วน Half Step เริ่มหมุนได้ทุกครั้งจนถึง {thousands(h6['f_allpass_hz'])} Hz ({f(h6['f_allpass_rpm'], 0)} rpm) ได้ครึ่งหนึ่งที่ {thousands(h6['f50_hz'])} Hz "
        f"({thousands(h6['f50_ci_lo_hz'])} – {thousands(h6['f50_ci_hi_hz'])} Hz; {f(h6['f50_rpm'], 0)} rpm) และไม่เริ่มหมุนเลยตั้งแต่ {thousands(h6['f_none_hz'])} Hz ({f(h6['f_none_rpm'], 0)} rpm) "
        f"Half Step จึงเริ่มหมุนได้ที่ความถี่พัลส์สูงกว่า {f(freq_ratio, 2)} เท่า แต่ที่ความเร็วเพลาสูงกว่าเพียง {f(speed_ratio, 2)} เท่า "
        f"ครั้งที่เริ่มหมุนได้มีความเร็วตรงกับที่สั่ง (คลาดเคลื่อนไม่เกิน {f(math.ceil(held_err * 10) / 10, 1)}%) และสูญเสีย Step ใกล้ 0% "
        f"ส่วนครั้งที่เกิด Loss Step โรเตอร์สั่นอยู่กับที่ ความเร็วเฉลี่ยใกล้ 0 rpm และสูญเสีย Step ร้อยละ {f(stall_lost[0], 0)} – {f(stall_lost[1], 0)} ของที่สั่ง "
        f"(ยกเว้นระดับสูงสุด 720 rpm ซึ่งเพลาหมุนช้า ๆ {f(min(top_creep), 0)} – {f(max(top_creep), 0)} rpm โดยไม่ตามสนาม; ภาคผนวก ข.2) "
        "ผลของแต่ละครั้งจึงเป็นแบบใดแบบหนึ่ง ค่าเฉลี่ยในช่วงเปลี่ยนผ่านจึงสะท้อนสัดส่วนของครั้งที่เริ่มหมุนได้ "
        f"ผลนี้สอดคล้องกับการทดสอบเดิมวันที่ 20 พ.ย. ($n = 5$) ซึ่ง Full Step ที่ 600 Hz เริ่มหมุนได้ {c20[('Full step', 600)]['old_started']} ใน {c20[('Full step', 600)]['old_runs']} ครั้ง "
        f"และไม่ได้เลยที่ 800 Hz ({TAB22['check_step']})"
    ))
    fig("r6f_jump", "Fig_S3_R6F_Jump_FullVsHalf.png",
        "ผลการสั่ง Step Input จากหยุดนิ่ง 30 ระดับ ($n = 10$) เทียบกับความเร่งของคำสั่ง $a = f_{step}/T_{s}$ (Hz/s เทียบเท่า Full Step; แสดงถึง $10^{6}$ Hz/s หรือ 300 rpm) "
        "(a) ความเร็วเพลาที่ทำได้จริง (แกนสีทางซ้ายคือค่าเดียวกันในหน่วยความถี่พัลส์ของ Full Step และ Half Step) เส้นประคือความเร็วที่สั่ง และ (b) สัดส่วน Step ที่สูญเสีย จุดจางคือแต่ละครั้ง เส้นคือค่าเฉลี่ย "
        "แถบสีคือช่วงความเชื่อมั่น 95% ของความเร็วที่เริ่มหมุนได้ครึ่งหนึ่งของจำนวนครั้ง", 5.2)
    pin()
    def _cell(t, k):
        n = t["jump_n_lost"] if k == len(accs) else t["n_lost_ramps"][k]
        return f"{f(t['mean_lost_pct'][k], 1)} ({int(n)})"

    tab("r8f_matrix", "สัดส่วน Step ที่สูญเสียเฉลี่ย (ร้อยละของ Step ที่สั่ง) เมื่อเร่งจากหยุดนิ่งถึงความเร็วเป้าหมายคงที่ด้วยความเร่งต่าง ๆ (R8F, $n = 10$) "
        "ในวงเล็บคือจำนวนครั้งจาก 10 ที่เกิด Loss Step ความเร่งมีหน่วย Hz/s เทียบเท่า Full Step (Half Step ใช้ค่า 2 เท่าในหน่วยของตัวเอง) "
        "และ Step Input มีความเร่งของคำสั่ง $f_{step}/T_{s}$",
        ["โหมด", "เป้าหมาย\n(rpm)"] + [thousands(a) for a in accs] + ["Step\nInput"],
        [[lbl, f(t["target_rpm"], 0)] + [_cell(t, k) for k in range(len(accs) + 1)]
         for lbl, ts in (("Full", f8t), ("Half", h8t)) for t in ts],
        [800, 1100] + [1121] * (len(accs) + 1),
        ["center"] * (len(accs) + 3),
    )
    pin()
    doc.add(body(
        f"ที่ความเร็วเป้าหมายคงที่ ({FIG22['r8f_views']} และ{TAB22['r8f_matrix']}) ผลขึ้นกับทั้งความเร่งและความเร็ว "
        f"เมื่อเร่งไม่เกิน {thousands(accs[n_slow - 1])} Hz/s มอเตอร์ถึงความเร็วเป้าหมายทุกครั้งในทั้งสองโหมดและทั้งสามความเร็ว (สูญเสีย Step ไม่เกิน {f(math.ceil(slow_lost_max * 10) / 10, 1)}%) "
        f"เมื่อความเร่งสูงขึ้น Full Step เริ่มเกิด Loss Step ในบางครั้ง และที่ {thousands(accs[-1])} Hz/s สูญเสีย Step เฉลี่ยร้อยละ {f(lost_top_f[0], 1)}, {f(lost_top_f[1], 1)} และ {f(lost_top_f[2], 1)} "
        f"ที่ 240, 300 และ 360 rpm ({n_top_f[0]}, {n_top_f[1]} และ {n_top_f[2]} จาก 10 ครั้ง) "
        f"ส่วน Half Step ไม่เกิด Loss Step เลยจนถึง {thousands(max(half_clean))} Hz/s แล้วสูญเสีย Step เพิ่มเป็นร้อยละ {f(lost_top_h[0], 1)}, {f(lost_top_h[1], 1)} และ {f(lost_top_h[2], 1)} "
        f"ที่ {thousands(accs[-1])} Hz/s ({n_top_h[0]}, {n_top_h[1]} และ {n_top_h[2]} จาก 10 ครั้ง) "
        f"ส่วน Step Input เกิด Loss Step ครบ 10 ครั้งในทุกเงื่อนไข (สูญเสียร้อยละ {f(min(jump_lost), 0)} – {f(max(jump_lost), 0)}) "
        "ทั้งที่ความเร็วเป้าหมายเดียวกันนี้ทำได้ทุกครั้งเมื่อเร่งช้าพอ "
        f"แผนที่ใน{FIG22['r8f_views']}(c) แสดงว่าบริเวณที่ไม่เกิด Loss Step อยู่ที่ความเร่งต่ำและความเร็วต่ำ และขอบเขตเลื่อนไปทางความเร่งต่ำลงเมื่อความเร็วสูงขึ้น "
        f"ผลของ Half Step ในรูปแบบเดียวกันอยู่ใน{FIG22['r8f_half']} และตัวอย่างสัญญาณเวลาของการเริ่มหมุนอยู่ใน{FIG22['start_ts']}"
    ))
    fig("r8f_views", "Fig_S5_R8F_ThreeViews_Full.png",
        "ผลของความเร่งต่อ Loss Step ที่ความเร็วเป้าหมายคงที่ของ Full Step (R8F, $n = 10$, แกนนอนเป็นสเกลลอการิทึม) (a) ความเร็วเพลาที่ทำได้จริง เส้นประคือความเร็วที่สั่ง "
        "(b) สัดส่วน Step ที่สูญเสีย และ (c) แผนที่ความเร็วเป้าหมายกับความเร่ง สีบอกว่าเกิด Loss Step ในบางครั้งหรือทุกครั้ง "
        f"วงกลมคือการเร่งถึงความเร็วนั้น รูปข้าวหลามตัดคือ Step Input (รวมผลจาก{FIG22['r6f_jump']})", 5.3)
    pin()
    doc.add(body(
        f"การเร่งแบบ Ramp ช้า ๆ จนถึงความเร็วสูง (R8) เปลี่ยนเฉพาะความเร็ว จึงใช้หาความเร็วที่มอเตอร์หลุดจากการหมุนตามสนาม ใน{FIG22['r8_ramp']}(a) และ (b) ความเร็วเพลาเพิ่มตามเส้นประของคำสั่งจนถึงจุดที่เกิด Loss Step "
        f"({FIG22['r8_ts']} แสดงตัวอย่างสัญญาณเวลา และ{TAB22['r8_old']} สรุปค่าทางสถิติ) ความถี่สูงสุดที่มอเตอร์ทำได้สูงกว่าจุดเริ่มหมุนจากหยุดนิ่ง "
        f"ประมาณ {f(ramp_lo, 1)} – {f(ramp_hi, 1)} เท่า แต่ Loss Step ของ Full Step ทั้ง 20 ครั้งแบ่งตามสาเหตุได้ 3 กลุ่ม "
        f"(1) เกิด Loss Step ในย่าน Resonance ราว {thousands(r8_ft['resonance_600_range_hz'][0])} – {thousands(r8_ft['resonance_600_range_hz'][1])} Hz จำนวน {r8_ft['resonance_600']} ครั้ง "
        f"({_by_accel('resonance_600')}) "
        f"(2) เกิด Glitch แล้ว Loss Step ที่ความถี่เกือบคงที่ {thousands(r8_ft['psc_glitch_2594_range_hz'][0])} – {thousands(r8_ft['psc_glitch_2594_range_hz'][1])} Hz จำนวน {r8_ft['psc_glitch_2594']} ครั้ง "
        f"ซึ่งเกิดได้ทุกอัตราเร่ง ({FIG22['r8_ts']}(a)) และมีสาเหตุจากเฟิร์มแวร์ "
        f"และ (3) เกิด Loss Step เพราะแรงบิดไม่พอที่ความเร็วสูง ซึ่งเป็นขีดจำกัดทางกายภาพของมอเตอร์ ที่ {thousands(r8_ft['physical_ceiling_range_hz'][0])} – {thousands(r8_ft['physical_ceiling_range_hz'][1])} Hz "
        f"({thousands(r8_ft['physical_ceiling_range_rpm'][0])} – {thousands(r8_ft['physical_ceiling_range_rpm'][1])} rpm) จำนวน {r8_ft['physical_ceiling']} ครั้ง "
        f"({_by_accel('physical_ceiling')}; {FIG22['r8_ts']}(b))"
    ))
    doc.add(body(
        f"สำหรับ Half Step มอเตอร์ผ่านทั้งย่าน 600 Hz และ 2,594 Hz ได้ทุกครั้ง โดย {r8_ht['censored_8000']} จาก 20 ครั้งเร่งถึง 8,000 Hz (1,200 rpm) โดยไม่เกิด Loss Step ({FIG22['r8_ts']}(c)) "
        f"ค่า N_{{lost}} สูงสุดของครั้งเหล่านี้มีเพียง {f(min(half_cens_peaks), 1)} – {f(max(half_cens_peaks), 1)} Step ซึ่งเกิดจากเวลาหน่วงของการสื่อสาร UART ประมาณ 1.5 ms "
        "ระหว่างคำสั่งกับความเร็วที่วัดได้ ไม่ใช่ Loss Step จริง "
        f"ส่วนอีก {r8_ht['physical_ceiling']} ครั้งเกิด Loss Step จากขีดจำกัดทางกายภาพที่ {thousands(r8_ht['physical_ceiling_range_hz'][0])} – {thousands(r8_ht['physical_ceiling_range_hz'][1])} Hz "
        f"({thousands(r8_ht['physical_ceiling_range_rpm'][0])} – {thousands(r8_ht['physical_ceiling_range_rpm'][1])} rpm) "
        f"เมื่อพิจารณาเป็นความเร็วเพลา ({FIG22['r8_ramp']}(c)) ขีดจำกัดทางกายภาพของทั้งสองโหมดจึงอยู่ในช่วงใกล้เคียงกัน ประมาณ {thousands(ceil_rpm_lo)} – {thousands(ceil_rpm_hi)} rpm "
        "ในทุกอัตราเร่งที่ทดสอบ แม้ความถี่พัลส์จะต่างกันเกือบ 2 เท่า"
    ))
    fig("r8_ts", "Fig_S4_R8_LossStep_TimeSeries.png",
        "สัญญาณเวลาที่อัตราเร่ง 2,000 Hz/s (บน: ความเร็ว, ล่าง: N_{lost}) (a) Full Step ครั้งที่ 3 เกิด Glitch ที่จุดเปลี่ยนค่า Prescaler ของ TIM20 (~2,600 Hz) "
        "(b) Full Step ครั้งที่ 5 เกิด Loss Step จากขีดจำกัดทางกายภาพที่ 4,140 Hz (1,242 rpm) และ (c) Half Step ครั้งที่ 1 เร่งถึง 8,000 Hz (1,200 rpm) โดยไม่เกิด Loss Step", 5.2)
    fig("r8_ramp", "Fig_S9_R8_GentleRamp_FullVsHalf.png",
        "การเร่งแบบ Ramp ช้า ๆ จาก 200 Hz ถึง 8,000 Hz ทั้ง 40 ครั้ง: ความเร็วเพลาเทียบกับเวลาหลังกรองด้วย LPF 10 Hz ของ (a) Full Step และ (b) Half Step "
        "(สีบอกอัตราเร่ง เส้นประคือความเร็วที่สั่ง แต่ละเส้นสิ้นสุดที่จุดที่เกิด Loss Step) และ (c) ความเร็วที่สั่ง ณ จุดที่เกิด Loss Step ของแต่ละครั้งเทียบกับอัตราเร่ง "
        "(F = Full Step, H = Half Step) รูปร่างของจุดบอกสาเหตุ", 5.3)
    pin(2)

    doc.add(h_sec("สรุปผลการทดลอง"))
    doc.add(body(
        f"ผลสนับสนุนสมมติฐานที่ 1: Half Step เริ่มหมุนจากหยุดนิ่งได้ครึ่งหนึ่งของจำนวนครั้งที่ {thousands(h6['f50_hz'])} Hz หรือ {f(freq_ratio, 2)} เท่าของ Full Step ({thousands(f6['f50_hz'])} Hz) "
        f"ที่ความเร็วเพลาใกล้เคียงกัน ({f(h6['f50_rpm'], 0)} เทียบกับ {f(f6['f50_rpm'], 0)} rpm) "
        f"ผลสนับสนุนสมมติฐานที่ 2: ที่ความเร็วเป้าหมายเดียวกัน สัดส่วน Step ที่สูญเสียเพิ่มจากไม่เกิน {f(math.ceil(slow_lost_max * 10) / 10, 1)}% เมื่อเร่งไม่เกิน {thousands(accs[n_slow - 1])} Hz/s "
        f"เป็นร้อยละ {f(min(jump_lost), 0)} – {f(max(jump_lost), 0)} เมื่อสั่งแบบ Step Input และที่ {thousands(accs[-1])} Hz/s สูญเสียมากขึ้นเมื่อความเร็วเป้าหมายสูงขึ้นในทั้งสองโหมด "
        f"ส่วนสมมติฐานที่ 3 ได้รับการสนับสนุนเพียงบางส่วน: การเร่งแบบ Ramp ทำให้หมุนได้ถึงความถี่สูงกว่าจุดเริ่มหมุน {f(ramp_lo, 1)} – {f(ramp_hi, 1)} เท่าจริง "
        f"จนถึงขีดจำกัดทางกายภาพที่ความเร็วเพลาใกล้เคียงกันในทั้งสองโหมด ประมาณ {thousands(ceil_rpm_lo)} – {thousands(ceil_rpm_hi)} rpm "
        "แต่ในช่วง 500 – 4,000 Hz/s ไม่พบว่าความถี่ที่เกิด Loss Step ลดลงเมื่ออัตราเร่งเพิ่มขึ้น "
        f"เพราะผลถูกบดบังด้วย Loss Step ที่ ~600 Hz เมื่อเร่งช้า ({f500['regime_counts']['resonance_600']} ใน 5 ครั้งที่ 500 Hz/s) "
        f"และ Glitch ที่ 2,594 Hz จากเฟิร์มแวร์ ({r8_ft['psc_glitch_2594']} จาก 20 ครั้งของ Full Step)"
    ))

    doc.add(h_sec("อภิปรายผล"))
    doc.add(body(
        "ความเร็วเพลา ณ จุดเริ่มหมุนที่ใกล้เคียงกันของทั้งสองโหมด "
        "สอดคล้องกับแนวคิดว่าขีดจำกัดการเริ่มหมุนจากหยุดนิ่งขึ้นกับว่าโรเตอร์เร่งจากศูนย์ให้ทันความเร็วของสนามได้หรือไม่ ซึ่งกำหนดโดยอัตราส่วนแรงบิดต่อความเฉื่อย $T_{\\text{pull-in}}/J$ "
        "ไม่ใช่จำนวนพัลส์ต่อวินาทีโดยตรง เมื่อ Half Step ใช้ Step Angle เพียงครึ่งหนึ่ง ความถี่ที่เริ่มหมุนได้ที่ความเร็วเท่ากันจึงสูงขึ้นประมาณ 2 เท่า "
        f"Half Step เริ่มหมุนได้ครึ่งหนึ่งที่ความเร็วสูงกว่า {f(speed_ratio, 2)} เท่าและมีช่วงเปลี่ยนผ่านกว้างกว่า แต่ความเร็วที่เริ่มหมุนได้ทุกครั้งเท่ากันที่ {f(f6['f_allpass_rpm'], 0)} rpm "
        "ข้อได้เปรียบของ Half Step จึงอยู่ที่โอกาสเริ่มหมุนในช่วงเปลี่ยนผ่าน ไม่ใช่ขีดจำกัดที่ใช้ออกแบบได้ "
        "ทั้งนี้ Full Step เริ่มเกิด Loss Step ใกล้ 600 Hz ซึ่งตรงกับย่าน Resonance พอดี จึงอาจมีผลจาก Resonance ร่วมด้วย"
    ))
    doc.add(body(
        "การทดสอบที่ความเร็วเป้าหมายคงที่แยกผลของความเร่งออกจากความเร็วได้ เพราะเปลี่ยนเฉพาะความเร่ง "
        f"การที่ Step Input เกิด Loss Step ทุกครั้งที่ 240 – 360 rpm แต่การเร่งไม่เกิน {thousands(accs[n_slow - 1])} Hz/s ไปยังความเร็วเดียวกันทำได้ทุกครั้ง "
        "แสดงว่า Loss Step ขณะเริ่มหมุนเกิดจากความเร่งที่ต้องการ ไม่ใช่จากความเร็วปลายทาง "
        f"สอดคล้องกับสมการที่ {EQ22['torque_rl']}: ความเร่งสูงต้องใช้แรงบิด J_{{total}}α มาก และเพราะ T_{{max}} ลดลงตามความถี่ ที่ความเร่งเดียวกันความเร็วเป้าหมายที่สูงกว่าจึงสูญเสีย Step มากกว่า "
        f"ความเร่งที่ทำให้สูญเสีย Step ครึ่งหนึ่งของจำนวนครั้งอยู่ในระดับ {thousands(round(min(a50_vals), -3))} – {thousands(round(max(a50_vals), -3))} Hz/s "
        f"(ประมาณค่าระหว่างระดับ {thousands(accs[-2])} กับ {thousands(accs[-1])} Hz/s จึงมีความไม่แน่นอนสูง) "
        f"ส่วน Loss Step ประปรายของ Full Step ที่ {thousands(min(a for a, _ in full_mid))} – {thousands(max(a for a, _ in full_mid))} Hz/s "
        f"(ไม่เกิน {max(n for _, n in full_mid)} ใน 10 ครั้ง และไม่เรียงตามความเร่ง) ไม่พบใน Half Step จนถึง 32,000 Hz/s จึงน่าจะเกี่ยวข้องกับ Resonance ย่าน ~600 Hz ที่ Ramp ต้องผ่าน มากกว่าขีดจำกัดของความเร่ง"
    ))
    doc.add(body(
        f"สำหรับการเร่งแบบ Ramp ถึงความเร็วสูง (R8) มอเตอร์หลุดจากการหมุนตามสนามที่ประมาณ {thousands(ceil_rpm_lo)} – {thousands(ceil_rpm_hi)} rpm ในทั้งสองโหมด "
        f"({FIG22['r8_ts']}(b) และ{FIG22['r8_ramp']}) ซึ่งเป็นขีดจำกัด Pull-out: เมื่อความเร็วสูงขึ้น กระแสมีเวลาเพิ่มในแต่ละ Step น้อยลงและ Back-EMF สูงขึ้น "
        f"แรงบิดสูงสุดจึงลดลงจนต่ำกว่าแรงบิดที่ต้องใช้ (สมการที่ {EQ22['torque_rl']}) ขีดจำกัดนี้อยู่ที่ความเร็วเพลาเดียวกันแม้ความถี่พัลส์ต่างกันเกือบ 2 เท่า เพราะขึ้นกับความถี่ทางไฟฟ้าซึ่งแปรตามความเร็วเพลา "
        f"อัตราเร่ง 500 – 4,000 Hz/s ของ R8 เทียบเป็นความเร่งเชิงมุมของ Full Step ได้เพียง α = {f(alpha_full[0], 1)} – {f(alpha_full[3], 1)} rad/s² (สมการที่ {EQ22['ramp_accel']}) "
        f"ซึ่งไม่เกินระดับต่ำสุดของการทดสอบที่ความเร็วคงที่ ({thousands(accs[0])} Hz/s) ที่ไม่พบ Loss Step เลย ความเร็วที่เกิด Loss Step จากขีดจำกัดนี้จึงไม่เปลี่ยนตามอัตราเร่ง ({FIG22['r8_ramp']}(c)) "
        f"ผลของอัตราเร่งที่เห็นใน R8 คือการเร่งช้า 500 Hz/s ทำให้มอเตอร์อยู่ในช่วง ±100 Hz รอบ Resonance 600 Hz นานถึง {f(200 / 500, 2)} s (เทียบกับ {f(200 / 2000, 2)} s ที่ 2,000 Hz/s) จนเกิด Loss Step บ่อยขึ้น "
        f"ส่วน Glitch ที่ 2,594 Hz เกิดเมื่อ TIM20 เปลี่ยนค่า Prescaler ไม่ใช่จากตัวมอเตอร์ (หลักฐานใน{TAB22['check_step']} และ{FIG22['diag_step']}(b))"
    ))
    doc.add(body(
        "ข้อจำกัดของผล: (1) เกณฑ์ตัดสินนับเฉพาะการหลุดจากการหมุนตามสนาม ไม่นับการสูญเสีย Step ชั่วขณะแล้วกลับมาหมุนตามได้ "
        f"(2) ที่ {thousands(accs[-1])} Hz/s การเร่งใช้เวลาเพียง {f(ramp_ms[0], 0)} – {f(ramp_ms[1], 0)} ms ซึ่งใกล้คาบส่งคำสั่ง 1 ms "
        "และ (3) การทดลองที่ 1 และ R8 บันทึกวันที่ 20 พ.ย. ก่อนการต่อสายชุดทดลองใหม่ ส่วนการทดสอบจากหยุดนิ่งบันทึกวันที่ 27 พ.ย. (รายละเอียดในภาคผนวก ข.2)"
    ))

    doc.add(h_sec("ข้อเสนอแนะ"))
    doc.dashes([
        f"ควรเร่งมอเตอร์จากหยุดนิ่งด้วยความเร่งไม่เกินประมาณ {thousands(accs[n_slow - 1])} Hz/s (เทียบเท่า Full Step) ซึ่งไม่พบ Loss Step ในทุกความเร็วที่ทดสอบ "
        f"และไม่ควรสั่ง Step Input เกิน {thousands(f6['f_allpass_hz'])} Hz (Full) หรือ {thousands(h6['f_allpass_hz'])} Hz (Half) ซึ่งเป็นค่าสูงสุดที่เริ่มหมุนได้ทุกครั้ง",
        "ควรแก้เฟิร์มแวร์ให้โหลดค่า PSC และ ARR ของ TIM20 พร้อมกัน (Preload ที่ Update Event) หรือใช้ Prescaler คงที่หรือ Timer 32 บิต เพื่อกำจัด Glitch ที่ 2,594 Hz",
        "ควรใช้ Half Step หรือ Microstep ร่วมกับโปรไฟล์ความเร็วแบบ S-Curve เพื่อผ่านย่าน Resonance ~600 Hz และเพิ่มความถี่สูงสุดของการทดสอบให้เกิน 8,000 Hz เพื่อวัด Pull-out ของ Half Step ได้ครบ",
        "ควรใช้ Encoder ตรวจจับ N_{lost} แบบ Closed-loop เพื่อชดเชย Step ที่สูญเสีย และนับการสูญเสีย Step ชั่วขณะแยกจากการหลุดจากการหมุนตามสนาม",
    ])

    doc.add(h_sec("อ้างอิง"))
    refs([REF22["manual"], REF22["lec11_12"], REF22["stepper_bom"], REF22["oriental"], REF22["repo_course"]])


# =============================================================================================
# UNIFIED APPENDIX A SUBSECTION: ก.2 STEPPER MOTOR CONTROL ARCHITECTURE (R14)
# =============================================================================================
# Crop boxes (px) in Simulink_MotorXploer_Stepper.png (4873 x 1895): Experiment Scheduler area, Stepper Kinematics & Loss Step area
SIM_SPLIT_BOXES = ((0, 727, 1523, 1886), (3391, 486, 4873, 1485))


def _sim_split_png(src, dst):
    """Figure ก.4: the two areas of the Simulink screenshot that carry the Lab 2.2 logic, each cropped at full width and
    stacked with labels (a) and (b), so the block text is about three times larger in print than in the whole-model view.
    Made with PIL from src when dst is missing or older; the screenshot itself is left unchanged."""
    if os.path.isfile(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return dst
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(src).convert("RGB")
    crops = [im.crop(b) for b in SIM_SPLIT_BOXES]
    band, gap = 44, 24
    out = Image.new("RGB", (max(c.width for c in crops), sum(c.height + band for c in crops) + gap * (len(crops) - 1)), "white")
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
    except OSError:
        font = ImageFont.load_default()
    draw, y = ImageDraw.Draw(out), 0
    for k, c in enumerate(crops):
        draw.text((4, y + 4), f"({'ab'[k]})", fill=(11, 11, 11), font=font)
        out.paste(c, (0, y + band))
        y += band + c.height + gap
    out.save(dst, dpi=(300, 300))
    return dst


def build_lab22_app_a(doc, S, lab2_root):
    sim_dir = os.path.join(lab2_root, "stepper_data", "report_final")
    sim_png = _sim_split_png(os.path.join(sim_dir, "Simulink_MotorXploer_Stepper.png"),
                             os.path.join(sim_dir, "Simulink_MotorXploer_Stepper_split.png"))

    def fig(key, path, title, width_in=6.4):
        label = doc.figure(path, title, width_in=width_in)
        assert label == FIG22[key], (key, label, FIG22[key])

    def tab(key, title, headers, rows, widths, aligns=None, sz=28):
        label = doc.table(title, headers, rows, widths, aligns, sz=sz)
        assert label == TAB22[key], (key, label, TAB22[key])

    doc.add(h_exp("ก.2 ระบบควบคุม Stepper Motor (Lab 2.2)"))
    doc.add(body(
        f"โมเดลหลัก MotorXploer_Stepper.slx ({FIG22['sim_step']}) พัฒนาต่อจาก MotorXploer.slx โดยใช้โครงสร้างเดียวกับ Lab 2.1 "
        "(Fixed-step Discrete ที่ T_{s} = 1 ms, Simulation Pacing 1:1 และสื่อสาร UART 2,000,000 bps 8N1 ผ่านบล็อก Waijung Host Serial กับเฟิร์มแวร์ motorxplorer.bin บน NUCLEO-G474RE) "
        "และเพิ่มบล็อก Experiment Scheduler ซึ่งสร้างคำสั่งความถี่ STEP (ชนิด single) และคำสั่ง M0, M1, M2, DIR, EN (ชนิด int16) ตามตารางเวลาของแต่ละการทดลอง "
        "แล้วส่งต่อไปยังส่วนส่งข้อมูลผ่าน Goto/From Tag "
        f"การเชื่อมต่อขาฮาร์ดแวร์สรุปใน{TAB22['pins_step']} และตารางเวลาของ Exp Mode 0 – 6 สรุปใน{TAB22['exp_step']}"
    ))
    fig("sim_step", sim_png,
        "ผังบล็อก Simulink ของโมเดล MotorXploer_Stepper.slx (a) Experiment Scheduler และ (b) Stepper Kinematics & Loss Step ซึ่งคำนวณความเร็วและ N_{lost} "
        f"(ส่วนรับ-ส่งข้อมูลกับ NUCLEO-G474RE มีโครงสร้างเดียวกับ Lab 2.1 และเพิ่มคำสั่งตาม{TAB22['pins_step']})", 4.4)
    tab("pins_step", "การเชื่อมต่อขาสัญญาณระหว่าง NUCLEO-G474RE กับ DRV8825, AMT103-V และพอร์ตอนุกรมสำหรับ Lab 2.2",
        ["อุปกรณ์", "ขาอุปกรณ์", "ขา STM32G474RE", "หน้าที่และชนิดข้อมูลใน Simulink"],
        [
            ["DRV8825", "STEP", "PC8 (TIM20 CH3)", "พัลส์ความถี่ขับ Stepper Frequency (single, 0 – 20,000 Hz)"],
            ["DRV8825", "M0, M1, M2", "PB15, PB14, PB13", f"เลือกโหมด Full ถึง 1/32 Step ตาม{TAB22['drv_truth']} (int16)"],
            ["DRV8825", "DIR / EN", "PB2 / PB1", "ทิศทางการหมุน (0/1) และเปิด-ปิดขับ Active-low: 0 = ขับ, 1 = ปิด (int16)"],
            ["AMT103-V", "A, B (5V, GND)", "PA7, PA6 (3V3, GND)", "Encoder Quadrature ×4 (TIM3, 8,192 CPR) แปลงเป็น Motor Angular Velocity (rad/s, single)"],
            ["WCS1700", "OUT", "PA1 (ADC1 IN2)", "ต่อเฉพาะเส้นทางกระแสของ DC Motor เท่านั้น (ไม่ใช่วัดกระแสเฟส Stepper)"],
            ["ST-Link VCP", "UART TX/RX", "PA2, PA3", "ไบนารี 2,000,000 bps (8N1), คาบสุ่ม 1 ms, ส่งคืน f_{echo} และ ω"],
        ],
        [1500, 1750, 2150, 4346],
        ["center", "center", "center", "left"],
    )
    tab("exp_step", "สรุป Exp Mode 0 – 6 ของ Experiment Scheduler ในชุดโมเดล Lab 2.2 (ทุกโหมดมี StopFcn ส่ง EN = 1 ซ้ำ 3 ครั้ง)",
        ["Exp Mode", "หัวข้อ / ไฟล์โมเดล", "ตารางเวลาและหลักการทำงาน"],
        [
            ["0", "Manual / R14_Control_PerMode.slx", "ส่งความถี่ โหมด M0–M2 ทิศทาง และ EN ด้วยมือ (ค่าเริ่มต้น EN = 1 เพื่อความปลอดภัย)"],
            ["1", "R0_Baseline_Calibration.slx", "ปิดขับ EN = 1, $f = 0[ Hz]$ นาน 5 s (ช่วง Steady State 0.5 – 5.0 s) เพื่อบันทึกค่า Baseline PA1, PA0 และ ω"],
            ["2", "R3_DriveModes_RealOp.slx", "วนครบ 6 โหมดที่ 400 Hz โหมดละ 4 s พัก EN = 1 นาน 2 s (ช่วง Steady State 1.2 – 3.9 s)"],
            ["3", "R4_R5_FreqVsSpeed.slx", "ขั้นบันได 200 – 1,600 Hz ขั้นละ 200 Hz ระดับละ 4 s เปลี่ยนระดับด้วย Ramp (ช่วง Steady State 1.5 – 3.9 s)"],
            ["4", "R6_LossStep_PullIn.slx", "Step Input จากหยุดนิ่ง 10 ระดับ (200 – 2,400 Hz) ขับ 2.5 s พัก EN = 1 นาน 1.5 s รีเซ็ต N_{lost}"],
            ["5", "R8_Accel_PullOut.slx", "คงที่ 200 Hz นาน 0.5 s แล้วเร่งเชิงเส้น $f = 200 + at$ ถึง 8,000 Hz คงไว้ 1 s แล้ว EN = 1"],
            ["6", "R6F_R8F_StartFromRest.slx", "รายการระดับสูงสุด 64 ระดับ แต่ละระดับพัก EN = 1 นาน 2 s ล็อกโรเตอร์ที่ 0 Hz (EN = 0) นาน 0.5 s "
             "แล้วสั่ง Step Input หรือเร่งคงที่ $f\\paren{t} = \\text{max}\\paren{\\sqrt{\\frac{a}{2}} \\comma at}$ ถึงความถี่เป้าหมาย คงไว้ 2.5 s (ช่วง Steady State 0.8 – 2.4 s หลังถึงเป้าหมาย)"],
        ],
        [1100, 2850, 5796],
        ["center", "left", "left"],
    )
    doc.add(body(
        f"หลักการควบคุมในแต่ละโหมดการขับมีขั้นตอนเดียวกัน Experiment Scheduler ตั้งค่า M0, M1, M2 ตาม{TAB22['drv_truth']} เพื่อเลือกโหมด (Full ถึง 1/32 Step) "
        "และตั้งความถี่ STEP ตามตารางเวลาของการทดลอง เฟิร์มแวร์สร้างพัลส์ความถี่นั้นที่ขา PC8 ด้วย TIM20 ตามความสัมพันธ์ $f = 170\\text{ MHz}/((\\text{PSC} + 1)(\\text{ARR} + 1))$ "
        "เมื่อ DRV8825 ได้รับ Rising Edge ของพัลส์แต่ละครั้ง วงจร Indexer ภายในจะเลื่อนไปยังค่าถัดไปในตารางกระแสของโหมดที่เลือก 1 Microstep "
        "แล้ววงจร Current Chopping จะควบคุมกระแสของแต่ละเฟสให้เท่ากับค่าในตารางนั้น โดยกระแสสูงสุดถูกจำกัดด้วย Current Limit ($I_{max} = V_{ref}/(5R_{sense})$; DRV8825 Datasheet) "
        "ดังนั้นการเปลี่ยนโหมดในโปรแกรมจึงเปลี่ยนเพียงขนาด Step ต่อพัลส์ ความเร็วรอบจึงลดลง $M$ เท่าที่ความถี่เดียวกัน ส่วน DIR กำหนดทิศการหมุน และ EN = 1 ปิดสะพานขับทั้งหมด "
        f"ในโมเดล บล็อก Stepper Kinematics & Loss Step คำนวณความเร็วทางทฤษฎี ความเร็วที่วัดได้ สัญญาณ LPF 10 Hz และ N_{{lost}} ตามสมการที่ {EQ22['lost_steps']} "
        f"โดยรีเซ็ต Integrator ทุกครั้งที่ EN = 1 (ส่วนคำนวณความเร็วใน{FIG22['sim_step']}(b) ยังผ่านบล็อกค่าสัมบูรณ์ $|u|$ ของโมเดลเดิม) "
        "ดังนั้นสคริปต์วิเคราะห์จึงนำข้อมูลดิบ 1 kHz ของทุกการบันทึกมาคำนวณ Signed Speed ใหม่ ตัวเลขทั้งหมดในรายงานมาจากการคำนวณนี้ และ"
        "ตัดสินการเกิด Loss Step ของการทดสอบจากหยุดนิ่งตามเกณฑ์ในขั้นตอนการดำเนินงานของการทดลองที่ 2 ส่วนจุดเริ่มเกิด Loss Step และสาเหตุของ R8 ใช้เกณฑ์ในภาคผนวก ข.2"
    ))
    doc.add(body(
        "เมื่อการจำลองสิ้นสุดหรือถูกกดหยุด Callback ชื่อ StopFcn จะส่งเฟรมคำสั่ง Stepper Freq = 0 Hz, M0 = M1 = M2 = 0 และ EN = 1 ซ้ำ 3 ครั้ง "
        f"เพื่อตัดกระแสขับทันทีและป้องกันความร้อนสะสมที่มอเตอร์และ DRV8825 ชุดสคริปต์อัตโนมัติและวิเคราะห์ข้อมูลสรุปใน{TAB22['code_step']}"
    ))
    tab("code_step", "โปรแกรมควบคุมการทดลอง วิเคราะห์ข้อมูล และสร้างรายงานของ Lab 2.2 (โฟลเดอร์หลักและ tools/)",
        ["ไฟล์", "หน้าที่"],
        [
            ["tools/build_stepper_suite.m", "สร้างชุดโมเดล Simulink ทั้ง 8 ไฟล์จาก MotorXploer.slx พร้อม Scheduler, LPF 10 Hz และ StopFcn"],
            ["run_stepper_labs.m", "รันการทดลองอัตโนมัติ 86 รอบของวันที่ 20 พ.ย. (R0, R3, R4/R5, R6, R8) และ 40 รอบของการทดสอบจากหยุดนิ่งวันที่ 27 พ.ย. "
             "(R6F, R8F; สลับลำดับระดับแบบสุ่มและตรวจ f_{echo} ทุกระดับ) แล้วบันทึก .mat และ CSV ดิบ 1 kHz"],
            ["slot_echo_check.m, stepper_logit_fit.m, analyze_stepper_labs.m",
             "ตรวจว่าคำสั่งที่บอร์ดได้รับในแต่ละระดับถูกต้อง ตัดสิน Loss Step ของ R6F และ R8F และประมาณความถี่ที่เริ่มหมุนได้ครึ่งหนึ่งของจำนวนครั้งด้วย Logistic Regression พร้อมช่วงความเชื่อมั่น 95%"],
            ["tools/reanalyze_stepper_b08.py", "ประมวลผลข้อมูลดิบ 1 kHz ของวันที่ 20 พ.ย. เป็น Signed Speed กรอง Butterworth 10 Hz คำนวณ FFT 0 – 500 Hz หาจุดที่เกิด Loss Step และจำแนกสาเหตุใน R8 แล้วบันทึกผลเป็น JSON/CSV"],
            ["tools/lab22_startfromrest_report.m, tools/lab22_gentleramp_figure.m",
             f"รวมผล R6F, R8F และ R8 เป็น JSON และสร้าง{FIG22['r6f_jump']}, {FIG22['r8f_views'].split()[-1]}, {FIG22['r8_ramp'].split()[-1]}, {FIG22['r8f_half'].split()[-1]} และ {FIG22['start_ts'].split()[-1]}"],
            ["tools/plot_stepper_b08_figures.py, tools/lab22_diagrams.py",
             f"สร้างกราฟผลการทดลอง ({FIG22['r3_fft']}, {FIG22['r45_freq'].split()[-1]}, {FIG22['r8_ts'].split()[-1]}, {FIG22['r8_accel'].split()[-1]} และ {FIG22['diag_step'].split()[-1]}) "
             f"และแผนภาพ ({FIG22['arch']}, {FIG22['modes_ex'].split()[-1]} และ {FIG22['ts_curve'].split()[-1]}) ในสไตล์เดียวกับ Lab 2.1 (กว้าง 17 cm, 300 dpi)"],
            ["lab22_section.py, build_lab2_report_B08.py", "ประกอบเนื้อหา Lab 2.1 – 2.3 เป็นรายงานกลุ่ม B08 ฉบับรวม พร้อมจัดตำแหน่งรูปและตารางอัตโนมัติ"],
        ],
        [3500, 6246],
        ["left", "left"],
    )


# =============================================================================================
# UNIFIED APPENDIX B SUBSECTION: ข.2 STEPPER DATA SANITY CHECKS, DIAGNOSTICS & FULL 48-ROW TABLE
# =============================================================================================
def build_lab22_app_b(doc, S, lab2_root):
    fig_dir = os.path.join(lab2_root, "stepper_data", "report_b08", "figures")

    def fig(key, filename, title, width_in=5.8):
        path = os.path.join(fig_dir, filename)
        label = doc.figure(path, title, width_in=width_in)
        assert label == FIG22[key], (key, label, FIG22[key])

    def tab(key, title, headers, rows, widths, aligns=None, sz=28, keep_together=True):
        label = doc.table(title, headers, rows, widths, aligns, sz=sz, keep_together=keep_together)
        assert label == TAB22[key], (key, label, TAB22[key])

    r0 = S["R0"]
    pa1_p = r0["pa1_dc_path_proof"]
    r3 = S["R3"]
    r45_cells = S["R4_R5"]["cells"]
    full_400 = _r45_cell(S, 1, 400)
    half_200 = _r45_cell(S, 2, 200)
    qtr_600 = _r45_cell(S, 4, 600)
    r3_32 = _r3_by_mode(S, 32)
    err_cap = math.ceil(max(abs(c["sync_error_pct"]) for c in r45_cells) * 100) / 100
    neg_pcts = [r["Neg_Samples_Pct"] for r in S["appendix_b_abs_vs_signed_sanity"] if r["Neg_Samples_Pct"] > 0]
    lpf_spec = S["metadata"]["lpf_spec"]

    # 20 Nov step-input test (R6) and ramp test (R8): moved here from the body on 27 Nov
    r6_full = S["R6"]["by_mode"]["Full"]
    r6_half = S["R6"]["by_mode"]["Half"]
    r6_full_800 = next(x for x in r6_full["per_freq_step_summary"] if x["freq_hz"] == 800)
    r6_full_2400 = next(x for x in r6_full["per_freq_step_summary"] if x["freq_hz"] == 2400)
    creep_rpm = [pct / 100 * r6_full_2400["theory_rpm"] for pct in r6_full_2400["signed_pct_trials"]]
    assert r6_full_2400["n_stalled"] == len(creep_rpm) and min(creep_rpm) > 0
    r8 = S["R8"]
    r8_ft = r8["full_step_regime_totals"]
    psc_diag = r8["half_step_psc_diagnostic"]
    psc_sd_min = min(d["PSC1to0_2585_2660Hz_SD_RPM"] for d in psc_diag)
    psc_sd_max = max(d["PSC1to0_2585_2660Hz_SD_RPM"] for d in psc_diag)
    psc_err_min = min(d["PSC1to0_Max_Abs_Err_Mean_RPM"] for d in psc_diag)
    psc_err_max = max(d["PSC1to0_Max_Abs_Err_Peak_RPM"] for d in psc_diag)
    psc_peak_hz = [d["PSC1to0_Peak_Freq_Median_Hz"] for d in psc_diag]
    calm_sd_min = min(d["SameShaftRPM_5200Hz_780RPM_SD_RPM"] for d in psc_diag)
    calm_sd_max = max(d["SameShaftRPM_5200Hz_780RPM_SD_RPM"] for d in psc_diag)
    f4000, f2000, f1000, f500 = (_r8_cond(S, "Full", a) for a in (4000, 2000, 1000, 500))
    h4000, h2000, h1000, h500 = (_r8_cond(S, "Half", a) for a in (4000, 2000, 1000, 500))
    alpha_full = [2 * math.pi * a / (1 * 200) for a in (500, 1000, 2000, 4000)]

    # 27 Nov start-from-rest runs and the after-stall behaviour of the 20 Nov ramps
    F = load_lab22_sfr(lab2_root)
    G = load_lab22_gentleramp(lab2_root)
    f6, h6 = F["R6F"]["full"], F["R6F"]["half"]
    f8, h8 = F["R8F"]["full"], F["R8F"]["half"]
    v6, v8, link, ex = F["R6F"]["validity"], F["R8F"]["validity"], F["link"], F["example"]
    accs = f8["targets"][0]["accel_fullstep_hz_s"]
    n_sfr = link["n_pi_runs"] + link["n_usb_runs"]
    held_err = max(f6["held_speed_error_pct_max"], h6["held_speed_error_pct_max"])

    def _bad(mode_th, items):
        out = []
        for t in items:
            m = re.fullmatch(r"trial (\d+) slot \d+ \((\d+) Hz\)", t)
            out.append(f"{mode_th} {thousands(int(m.group(2)))} Hz ครั้งที่ {m.group(1)}")
        return out

    bad6 = _bad("Full Step", f6["invalid_slots"]) + _bad("Half Step", h6["invalid_slots"])
    assert len(bad6) == v6["n_slots"] - v6["n_valid"] > 0 and v8["n_valid"] == v8["n_slots"]
    cmp_txt, cmp_p = [], []
    for c in F["compare_20nov"]:
        cmp_txt.append(f"{c['mode'].replace(' step', ' Step')} {thousands(c['freq_hz'])} Hz: {c['old_started']}/{c['old_runs']} เทียบกับ {c['new_started']}/{c['new_runs']}")
        cmp_p.append(_fisher_two_sided(c["old_started"], c["old_runs"] - c["old_started"], c["new_started"], c["new_runs"] - c["new_started"]))
    assert min(cmp_p) > 0.05, cmp_p
    never = [c for c in F["compare_20nov"] if c["new_started"] == 0]
    assert never and all(c["old_started"] == 0 for c in never)
    stop_now = [r for r in G["runs"] if not r["turning"]]
    assert len(stop_now) == G["n_stopped_at_once"] and all(r["mode"] == "Full" and r["regime"] == "physical_ceiling" for r in stop_now)
    assert G["half_n_turning"] == sum(r["mode"] == "Half" for r in G["runs"]) and G["full_end_rpm_max_abs"] < 1

    doc.add(h_exp("ข.2 การตรวจสอบความสมเหตุสมผลของข้อมูลและข้อมูลเพิ่มเติมของ Stepper Motor (Lab 2.2)"))
    doc.add(body(
        f"ผลการตรวจสอบความถูกต้องของข้อมูลดิบ 1 kHz ทั้ง 86 การบันทึกของวันที่ 20 พ.ย. และ {n_sfr} การบันทึกของการทดสอบจากหยุดนิ่งวันที่ 27 พ.ย. แสดงใน{TAB22['check_step']} และ{FIG22['diag_step']} "
        f"โดยใช้ตัวกรอง Butterworth อันดับ 2 ที่ f_{{c}} = 10 Hz (T_{{s}} = 1 ms) สัมประสิทธิ์ $b$ = [{f(lpf_spec['b'][0], 6)}, {f(lpf_spec['b'][1], 6)}, {f(lpf_spec['b'][2], 6)}] "
        f"และ $a$ = [1, {f(lpf_spec['a'][1], 4)}, {f(lpf_spec['a'][2], 4)}] ซึ่งให้ผลตรงกับบล็อก Simulink โดยต่างกันไม่เกิน {sci(r3['lpf_verify_max_abs_diff_vs_simulink'])} rpm "
        f"ส่วนข้อมูลผลการกวาดความถี่ครบทั้ง 48 เงื่อนไข (6 โหมด × 8 ความถี่) แสดงใน{TAB22['r45_full48']} "
        "หัวข้อนี้ยังรวบรวมข้อมูลที่ไม่ได้ใช้ตอบเกณฑ์การประเมินโดยตรงแต่จำเป็นต่อการตีความผล ได้แก่ การแก้ Bias ของความเร็วเฉลี่ย การทดสอบ Step Input ชุดวันที่ 20 พ.ย. (R6) "
        "เกณฑ์จำแนกสาเหตุของการเร่งแบบ Ramp (R8) Glitch ของ TIM20 และรายละเอียดของการทดสอบจากหยุดนิ่ง"
    ))
    tab("check_step", f"การตรวจสอบความสมเหตุสมผลของข้อมูลและการวินิจฉัยฮาร์ดแวร์-เฟิร์มแวร์ใน Lab 2.2 (86 การบันทึกวันที่ 20 พ.ย. และ {n_sfr} การบันทึกวันที่ 27 พ.ย.)",
        ["รายการ", "วิธีตรวจสอบ", "ผลที่ตรวจพบ"],
        [
            ["ค่า Baseline (EN = 1)", f"บันทึกขณะหยุดนิ่ง 0.5 – 5.0 s ($N = {thousands(r0['n_samples'])}$)",
             f"PA1 = {thousands(r0['pa1_zero_counts'], 2)} ± {f(r0['pa1_sd_counts'], 2)} counts, PA0 = {thousands(r0['pa0_zero_counts'], 2)} ± {f(r0['pa0_sd_counts'], 2)} counts, ω = 0.0000 rad/s"],
            ["สเกล Encoder และ\nความสอดคล้องกับ Lab 2.1", "ตรวจ Quantization Step ของ ω และเทียบ Full Step 400 Hz กับตารางที่ ข.1 ของ Lab 2.1",
             f"ขั้นต่ำ {f(r3['encoder_quantum_rad_s'], 5)} rad/s ({f(r3['encoder_quantum_rpm_at_1khz'], 4)} rpm/count ตรงกับ {thousands(r3['encoder_cpr_inferred'], 2)} CPR) "
             f"และ R4/R5 Full 400 Hz ได้ {f(full_400['sync_mean_rpm'], 3)} ± {f(full_400['sync_trial_sd_rpm'], 3)} rpm ตรงกับ Lab 2.1"],
            ["การแก้ Bias จาก $|ω|$ เป็น Signed ω", "เปรียบเทียบความเร็วจากค่าสัมบูรณ์ $|ω|$ ในโมเดลกับ Signed ω จากข้อมูลดิบชุดเดียวกัน",
             f"ขจัด Bias ด้านบวกที่ Half 200 Hz (จาก +{f(half_200['old_abs_error_pct'], 1)}% เหลือ {fsign(half_200['sync_error_pct'], 3)}%), 1/4 ที่ 600 Hz (จาก +{f(qtr_600['old_abs_error_pct'], 1)}% เหลือ {fsign(qtr_600['sync_error_pct'], 3)}%) "
             f"และ 1/32 ที่ 400 Hz (จาก +{f(r3_32['old_abs_error_pct'], 1)}% เหลือ {fsign(r3_32['signed_raw_error_pct'], 3)}%); {FIG22['diag_step']}(a)"],
            ["การยืนยันวงจรกระแส PA1", "เทียบค่า PA1 ขณะเปิดขับ (EN = 0) กับขณะปิดขับ (EN = 1) ภายในการบันทึกเดียวกัน ครบ 85 การบันทึก",
             f"ผลต่างเฉลี่ย {fsign(pa1_p['within_run_delta_clean_mean_counts'], 2)} counts ({fsign(pa1_p['within_run_delta_all_samples_mean_counts'], 2)} counts เมื่อรวมตัวอย่างแรกที่ $t = 0$ ซึ่งยังไม่ได้รับข้อมูลจาก UART) "
             f"และ Drift ของค่าศูนย์ {f(pa1_p['idle_pa1_drift_counts'], 1)} counts ({f(pa1_p['idle_pa1_drift_equiv_a'], 2)} A) ซึ่งไม่เปลี่ยนตามการเปิด-ปิดขับ จึงสรุปว่า PA1 อยู่บนวงจร DC Motor เท่านั้น "
             f"ไม่ได้วัดกระแสเฟสของ Stepper Motor; {FIG22['diag_step']}(c)"],
            ["ความถูกต้องของ LPF 10 Hz", "จำลอง Causal Butterworth 10 Hz จากสัญญาณดิบเทียบกับสัญญาณ LPF จาก Simulink",
             f"ผลต่างสูงสุด {sci(r3['lpf_verify_max_abs_diff_vs_simulink'])} rpm (ตรงกันเชิงตัวเลขทุกตัวอย่าง)"],
            ["Glitch จากการเปลี่ยนค่า\nPSC ของ TIM20\nที่ 2,594 Hz", f"เทียบความผันผวนของ Half Step ที่ f_{{echo}} ≈ 2,594 Hz ({thousands(r8['tim20_psc_1_to_0_exact_hz'] * 0.15)} rpm) กับที่ความเร็วเพลา 780 rpm (5,200 Hz)",
             f"SD เพิ่มเป็น {f(psc_sd_min, 1)} – {f(psc_sd_max, 1)} rpm ที่ 2,594 Hz ($170[ MHz]/65,536$) แต่นิ่งกว่ามาก ({f(calm_sd_min, 1)} – {f(calm_sd_max, 1)} rpm) ที่ 5,200 Hz จึงสอดคล้องกับ Glitch จากการเปลี่ยนค่า Prescaler ของเฟิร์มแวร์; {FIG22['diag_step']}(b)"],
            ["คำสั่งที่บอร์ดได้รับในการทดสอบจากหยุดนิ่ง", "ตรวจ f_{echo} ของทุกระดับ: ต้องตรงกับคำสั่งตลอดช่วง Steady State (ต่างไม่เกิน 1 Hz หรือ 2%) เป็น 0 Hz ระหว่างล็อกโรเตอร์ และ Ramp ต้องถึงเป้าหมายตรงเวลา",
             f"R6F ใช้ได้ {v6['n_valid']} จาก {v6['n_slots']} ระดับ (ตัดออก {' และ '.join(bad6)}) R8F ใช้ได้ครบ {v8['n_valid']} ระดับ "
             f"โดย Ramp ทั้ง {v8['n_ramp_slots']} ระดับใช้เวลาคลาดจากที่กำหนดไม่เกิน {f(v8['worst_ramp_time_error_ms'], 0)} ms"],
            ["การทำซ้ำข้ามวัน\n(20 พ.ย. และ 27 พ.ย.)", "เทียบจำนวนครั้งที่เริ่มหมุนได้จาก Step Input ที่ความถี่เดียวกัน ก่อนและหลังการถอดประกอบและต่อสายชุดทดลองใหม่",
             f"{'; '.join(cmp_txt)} ระดับที่ไม่เริ่มหมุนเลยตรงกันทั้งสองวัน และผลต่างของระดับอื่นไม่มีนัยสำคัญทางสถิติ (Fisher Exact Test, $p ≥ {f(math.floor(min(cmp_p) * 100) / 100, 2)}$)"],
            ["ทิศของ Encoder และ\nข้อมูลค้างจากการสื่อสาร", "ตรวจเครื่องหมายของ ω ดิบขณะหมุนตามสนาม และสัดส่วนเฟรมข้อมูลใหม่ในช่วง Steady State ของแต่ละระดับ",
             "หลังต่อสายใหม่ ω ดิบมีเครื่องหมายกลับ (หมุนไปข้างหน้าได้ค่าลบ) จึงกลับเครื่องหมายในขั้นวิเคราะห์โดยไม่แก้ข้อมูลดิบ "
             f"การบันทึก {link['n_pi_runs']} จาก {n_sfr} ครั้งสื่อสารผ่านเครือข่าย (Raspberry Pi) ซึ่งส่งข้อมูลเป็นช่วง ({v6['n_windows_below_90_pct_fresh']} ระดับมีเฟรมใหม่ต่ำกว่า 90% ต่ำสุด {f(v6['min_fresh_pct_in_a_steady_window'], 0)}%) "
             f"ความเร็วเฉลี่ยจึงคิดจากเฟรมใหม่เท่านั้น ครั้งที่หมุนตามได้มีความเร็วคลาดจากคำสั่งไม่เกิน {f(math.ceil(held_err * 10) / 10, 1)}%"],
        ],
        [2000, 3400, 4346],
        ["left", "left", "left"],
        keep_together=False,
    )
    doc.add(body(
        f"การแก้ Bias ของความเร็วเฉลี่ย ({FIG22['diag_step']}(a)): โมเดล Simulink เดิมแปลงความเร็วเป็นค่าสัมบูรณ์ $|ω|$ ก่อนหาค่าเฉลี่ย "
        f"แต่ที่ความเร็วต่ำหรือขณะสั่นแรง โรเตอร์แกว่งถอยหลังชั่วขณะ ทำให้ตัวอย่าง ω ร้อยละ {f(min(neg_pcts), 1)} – {f(max(neg_pcts), 1)} มีค่าเป็นลบ "
        "การใช้ $|ω|$ จะกลับค่าเหล่านี้เป็นบวก ค่าเฉลี่ยจึงสูงเกินจริงถึง "
        f"+{f(half_200['old_abs_error_pct'], 1)}% (Half ที่ 200 Hz) และ +{f(r3_32['old_abs_error_pct'], 1)}% (1/32 ที่ 400 Hz) "
        f"เมื่อใช้ Signed Speed ความคลาดเคลื่อนทุกเงื่อนไขจึงต่ำกว่า {f(err_cap, 2)}%"
    ))
    doc.add(body(
        "การทดสอบ Step Input ชุดวันที่ 20 พ.ย. (R6, Exp Mode 4) ใช้ 10 ระดับ (200 – 1,600 Hz ขั้นละ 200 Hz และ 2,000, 2,400 Hz) ขับระดับละ 2.5 s แล้วพัก EN = 1 นาน 1.5 s ทำซ้ำ 5 ครั้ง "
        "โดยไม่มีช่วงล็อกโรเตอร์ก่อนสั่ง "
        f"ความถี่สูงสุดที่เริ่มหมุนได้ก่อนเกิด Loss Step ครั้งแรกของ Full Step เฉลี่ย {f(r6_full['pullin_mean_hz'], 0)} ± {f(r6_full['pullin_sd_hz'], 0)} Hz "
        f"({f(r6_full['pullin_mean_rpm'], 0)} ± {f(r6_full['pullin_sd_rpm'], 0)} rpm) และของ Half Step เฉลี่ย {thousands(r6_half['pullin_mean_hz'])} ± {f(r6_half['pullin_sd_hz'], 0)} Hz "
        f"({f(r6_half['pullin_mean_rpm'], 0)} ± {f(r6_half['pullin_sd_rpm'], 0)} rpm) โดยมีความละเอียดเท่ากับระยะห่างของระดับ (200 Hz) การทดสอบวันที่ 27 พ.ย. จึงใช้ระดับห่างกัน 20 Hz และทำซ้ำ 10 ครั้ง "
        f"ชุดวันที่ 20 พ.ย. ยังพบว่า Full Step ที่ 800 Hz หมุนถอยหลังช้า ๆ (Backward Creep; เฉลี่ย {f(r6_full_800['signed_pct_mean'], 1)}% ของทฤษฎี หรือ {f(r6_full_800['signed_rpm_mean'], 1)} rpm) "
        f"และที่ {thousands(r6_full_2400['freq_hz'])} Hz หมุนไปข้างหน้าช้า ๆ {f(min(creep_rpm), 1)} – {f(max(creep_rpm), 1)} rpm ทั้ง {len(creep_rpm)} ครั้ง ซึ่งไม่ใช่การหมุนตามสนาม "
        "การหมุนถอยหลังน่าจะเกิดจาก Pole Slipping แบบเป็นจังหวะ (Subharmonic Pole Slipping) ซึ่งโรเตอร์ตกไปยังตำแหน่งสมดุลด้านหลังซ้ำ ๆ จึงเคลื่อนถอยหลังสุทธิ"
    ))
    doc.add(body(
        "สำหรับการเร่งแบบ Ramp (R8) ความถี่ที่เกิด Loss Step ของแต่ละครั้งหาจากตำแหน่งแรกที่ Moving Average ย้อนหลัง 80 ms ของความเร็วจริงต่ำกว่าร้อยละ 70 ของทฤษฎี "
        "แล้วย้อนเวลากลับไปยังจุดสุดท้ายที่ Moving Average 20 ms ยังไม่ต่ำกว่าร้อยละ 90 ของทฤษฎี เพื่อให้ได้ขณะที่เริ่มเกิด Loss Step จริง "
        f"(ต่างจากผลของสคริปต์ MATLAB เดิมไม่เกิน {f(r8['max_onset_diff_vs_old_matlab_hz'], 0)} Hz) "
        "สาเหตุจำแนกตามความถี่ที่เกิด ได้แก่ ต่ำกว่า 1,000 Hz = Resonance ย่าน ~600 Hz, 2,550 – 2,650 Hz = Glitch จากการเปลี่ยนค่า Prescaler ของเฟิร์มแวร์ และความถี่อื่น = ขีดจำกัดทางกายภาพ "
        f"แต่ละเงื่อนไขสรุปด้วยมัธยฐาน [Q1–Q3] และค่าต่ำสุด–สูงสุดแทนค่าเฉลี่ย ± SD เพราะผลบางเงื่อนไขแยกเป็นกลุ่มตามสาเหตุ ({TAB22['r8_old']} และ{FIG22['r8_accel']})"
    ))

    def _r8_row(mode_th, cond_lbl, med_hz, q1, q3, mn, mx, med_rpm, regimes_txt, is_cens=False):
        pref = "≥ " if is_cens else ""
        return [mode_th, cond_lbl, f"{pref}{thousands(med_hz)} [{thousands(q1)}–{thousands(q3)}]",
                f"{thousands(mn)}–{pref}{thousands(mx)}", f"{pref}{thousands(med_rpm)}", regimes_txt]

    def _pullin_txt(m):
        return f"เริ่มหมุนได้ (เฉลี่ย {thousands(m['pullin_mean_hz'])} ± {f(m['pullin_sd_hz'], 0)} Hz)"

    r8_rows = [_r8_row("Full", "Step (R6)", r6_full["pullin_median_hz"], r6_full["pullin_q1_hz"], r6_full["pullin_q3_hz"],
                       r6_full["pullin_min_hz"], r6_full["pullin_max_hz"], r6_full["pullin_median_hz"] * 0.3, _pullin_txt(r6_full))]
    for c in (f500, f1000, f2000, f4000):
        rc = c["regime_counts"]
        parts = []
        if rc["resonance_600"]:
            parts.append(f"Resonance {rc['resonance_600']}")
        if rc["psc_glitch_2594"]:
            parts.append(f"PSC Glitch {rc['psc_glitch_2594']}")
        if rc["physical_ceiling"]:
            parts.append(f"Physical {rc['physical_ceiling']}")
        r8_rows.append(_r8_row("Full", f"{thousands(c['accel_hz_s'])} Hz/s", c["median_hz"], c["q1_hz"], c["q3_hz"],
                               c["min_hz"], c["max_hz"], c["median_rpm"], ", ".join(parts)))
    r8_rows.append(_r8_row("Half", "Step (R6)", r6_half["pullin_median_hz"], r6_half["pullin_q1_hz"], r6_half["pullin_q3_hz"],
                           r6_half["pullin_min_hz"], r6_half["pullin_max_hz"], r6_half["pullin_median_hz"] * 0.15, _pullin_txt(r6_half)))
    for c in (h500, h1000, h2000, h4000):
        rc = c["regime_counts"]
        txt = f"No Loss Step {rc['censored_8000']}"
        if rc["physical_ceiling"]:
            txt += f", Physical {rc['physical_ceiling']}"
        r8_rows.append(_r8_row("Half", f"{thousands(c['accel_hz_s'])} Hz/s", c["median_hz"], c["q1_hz"], c["q3_hz"],
                               c["min_hz"], c["max_hz"], c["median_rpm"], txt, is_cens=(c["median_hz"] >= 8000)))
    tab("r8_old", "สรุปผลชุดวันที่ 20 พ.ย.: ความถี่สูงสุดที่เริ่มหมุนได้จาก Step Input (R6) และความถี่ที่เกิด Loss Step ขณะเร่งแบบ Ramp จากทุกสาเหตุ (R8, ทดสอบถึง 8,000 Hz) ($n = 5$) "
        "คอลัมน์สุดท้ายคือจำนวนครั้ง (จาก 5) ตามสาเหตุ: Resonance = Loss Step ในย่าน ~600 Hz, PSC Glitch = Glitch ที่ ~2,594 Hz จากเฟิร์มแวร์, "
        "Physical = แรงบิดไม่พอที่ความเร็วสูง และ No Loss Step = ไม่เกิด Loss Step จนถึง 8,000 Hz (รายงานเป็น ≥)",
        ["โหมด", "เงื่อนไข", "มัธยฐาน [Q1–Q3]\n(Hz)", "ต่ำสุด–สูงสุด\n(Hz)", "มัธยฐาน\n(rpm)", "สาเหตุ (จำนวนครั้ง)"],
        r8_rows,
        [700, 1250, 2300, 1700, 1250, 2546],
        ["center", "center", "center", "center", "center", "left"],
        keep_together=False,
    )
    doc.add(body(
        f"Glitch ที่ {thousands(r8_ft['psc_glitch_2594_range_hz'][0])} – {thousands(r8_ft['psc_glitch_2594_range_hz'][1])} Hz ใน {r8_ft['psc_glitch_2594']} จาก 20 ครั้งของ Full Step "
        "เกิดจากเฟิร์มแวร์ ไม่ใช่ตัวมอเตอร์ เพราะ TIM20 ที่สร้างพัลส์ STEP เป็น Timer 16 บิต (ค่าคาบ ARR ไม่เกิน 65,535) "
        f"เมื่อความถี่ข้าม $170[ MHz]/65,536 = {thousands(r8['tim20_psc_1_to_0_exact_hz'], 2)}[ Hz]$ เฟิร์มแวร์ต้องเปลี่ยนค่า Prescaler (PSC) ของ Timer จาก 1 เป็น 0 "
        "และหากค่า PSC กับ ARR ใหม่ไม่ถูกโหลดพร้อมกัน จะเกิดคาบพัลส์ผิดปกติชั่วขณะ "
        f"(จุดที่ PSC เปลี่ยนจาก 2 เป็น 1 ที่ {thousands(r8['tim20_psc_2_to_1_exact_hz'], 0)} Hz ก็เช่นกัน) "
        f"หลักฐานสำคัญมาจาก Half Step ({FIG22['diag_step']}(b)): ที่ความถี่พัลส์ {thousands(min(psc_peak_hz))} – {thousands(max(psc_peak_hz))} Hz "
        f"(ความเร็วเพลาเพียง {thousands(r8['tim20_psc_1_to_0_exact_hz'] * 0.15)} rpm) ความเร็วกระตุกแรง ±{f(psc_err_min, 0)} – {f(psc_err_max, 0)} rpm "
        f"(SD {f(psc_sd_min, 1)} – {f(psc_sd_max, 1)} rpm) แต่ที่ความเร็วเพลา 780 rpm ซึ่งเท่ากับความเร็วที่ Full Step เกิด Glitch (Half Step ใช้ 5,200 Hz) "
        f"ความเร็วกลับนิ่ง (SD เพียง {f(calm_sd_min, 1)} – {f(calm_sd_max, 1)} rpm) แสดงว่า Glitch นี้ขึ้นกับความถี่พัลส์ ไม่ใช่ความเร็วเชิงกลของมอเตอร์ "
        f"ครั้งที่ผ่านจุดนี้ได้ที่ 4,000 Hz/s ยังเร่งได้ถึง {thousands(f4000['max_hz'])} Hz มัธยฐานของ Full Step ที่ 4,000 Hz/s ({thousands(f4000['median_hz'])} Hz) "
        f"ที่ต่ำกว่าที่ 2,000 Hz/s ({thousands(f2000['median_hz'])} Hz) จึงมาจากจำนวนครั้งที่เกิด Glitch ({f4000['regime_counts']['psc_glitch_2594']} เทียบกับ {f2000['regime_counts']['psc_glitch_2594']} ใน 5 ครั้ง) ไม่ใช่ผลของอัตราเร่ง"
    ))
    a8 = [2 * math.pi * a / 200 for a in (accs[0], accs[-1])]
    j_est = 1e-5                                    # kg m^2, order of magnitude only (rotor + encoder + coupling)
    doc.add(body(
        "การประมาณแรงบิดที่ใช้เร่งความเฉื่อย (ระดับขนาดเท่านั้น เพราะไม่ได้วัด J_{total}): "
        f"อัตราเร่ง 500 – 4,000 Hz/s ของ R8 เทียบเป็นความเร่งเชิงมุมของ Full Step ได้ α = {f(alpha_full[0], 1)} – {f(alpha_full[3], 1)} rad/s² (สมการที่ {EQ22['ramp_accel']}; Half Step มีค่าครึ่งหนึ่ง) "
        "หากประมาณ J_{total} ของโรเตอร์รวม Encoder และ Coupling ในระดับ $10^{−5}$ kg·m² (ควรยืนยันจาก Datasheet) "
        f"J_{{total}}α จะมีเพียงประมาณ {f(j_est * alpha_full[0] * 1000, 2)} – {f(j_est * alpha_full[3] * 1000, 1)} mN·m ซึ่งน้อยมากเมื่อเทียบกับ Holding Torque 8 N·cm (80 mN·m) ตามลิงก์มอเตอร์ใน BOM "
        f"ส่วนการทดสอบที่ความเร็วเป้าหมายคงที่ ({thousands(accs[0])} – {thousands(accs[-1])} Hz/s) มี α = {thousands(a8[0])} – {thousands(a8[1])} rad/s² "
        f"หรือ J_{{total}}α ประมาณ {f(j_est * a8[0] * 1000, 1)} – {f(j_est * a8[1] * 1000, 0)} mN·m ซึ่งที่ระดับสูงสุดมีขนาดเทียบได้กับ Holding Torque "
        f"และ Step Input ที่ {thousands(f6['f50_hz'])} Hz ภายใน 1 ms ต้องการ α = {thousands(f6['jump_alpha_at_f50_rad_s2'])} rad/s² (J_{{total}}α ประมาณ {f(j_est * f6['jump_alpha_at_f50_rad_s2'] * 1000, 0)} mN·m) ซึ่งเกิน Holding Torque "
        "ลำดับขนาดนี้สอดคล้องกับผลการทดลองที่ไม่พบผลของอัตราเร่งใน R8 แต่พบชัดเจนที่ความเร่งสูงของการทดสอบจากหยุดนิ่ง"
    ))
    doc.add(body(
        f"ข้อสังเกตจากข้อมูลดิบของ R8 (ตัวอย่างใน{FIG22['r8_ts']}(a)): หลังเกิด Loss Step เพลาไม่ได้หยุดทันทีเสมอไป ใน {G['n_turning']} จาก {G['n_stalled']} ครั้งที่เกิด Loss Step "
        f"เพลายังหมุนต่อด้วยความเร็วต่ำกว่าความเร็วที่สั่งเกือบคงที่ {f(G['slip_rpm_min'], 0)} – {f(G['slip_rpm_max'], 0)} rpm ในทั้งสองโหมด "
        f"โดย Full Step หมุนต่อ {f(G['full_turn_time_s_min'], 1)} – {f(G['full_turn_time_s_max'], 1)} s แล้วหยุดสนิท ส่วน Half Step ทั้ง {G['half_n_turning']} ครั้งหมุนที่ {f(G['half_end_rpm_min'], 0)} – {f(G['half_end_rpm_max'], 0)} rpm "
        f"จนจบช่วงคงความถี่ 8,000 Hz (สั่ง 1,200 rpm) มีเพียง {G['n_stopped_at_once']} ครั้งของ Full Step ที่เกิด Loss Step จากขีดจำกัดทางกายภาพที่หยุดทันที "
        f"การหมุนไปข้างหน้าช้า ๆ ที่ {thousands(r6_full_2400['freq_hz'])} Hz (สั่ง {f(r6_full_2400['theory_rpm'], 0)} rpm) ของชุด Step Input วันที่ 20 พ.ย. ก็ต่ำกว่าความเร็วที่สั่ง "
        f"{f(r6_full_2400['theory_rpm'] - max(creep_rpm), 0)} – {f(r6_full_2400['theory_rpm'] - min(creep_rpm), 0)} rpm เช่นกัน "
        "การทดลองนี้ยังระบุสาเหตุของพฤติกรรมนี้ไม่ได้ จึงบันทึกไว้เป็นข้อสังเกต ทั้งนี้ Loss Step ในรายงานหมายถึงการหลุดจากการหมุนตามสนาม ไม่จำเป็นว่าเพลาต้องหยุด"
    ))
    doc.add(body(
        "รายละเอียดของการทดสอบจากหยุดนิ่ง (Exp Mode 6): (1) Timer TIM20 นับคาบของความถี่เดิมให้จบก่อนรับค่าใหม่ หากเริ่ม Ramp จากความถี่ต่ำมาก คาบแรกจะยาวจนมอเตอร์หยุดอยู่กับที่ในช่วงต้น "
        "คำสั่งขณะเร่งจึงเริ่มที่ $\\sqrt{\\frac{a}{2}}$ ซึ่งมีคาบเท่ากับเวลาของ Step แรกเมื่อเร่งคงที่จากหยุดนิ่ง "
        "(2) เมื่อสั่งผ่านเครือข่าย คำสั่ง Ramp ไปถึงบอร์ดเป็นช่วง ๆ ไม่ตรงเวลา การทดสอบที่ความเร็วเป้าหมายคงที่ (R8F) ทั้งหมดจึงบันทึกผ่าน USB โดยตรง ส่วน Step Input ไม่ได้รับผลนี้ "
        "(3) ความถี่ที่เริ่มหมุนได้ครึ่งหนึ่งของจำนวนครั้งประมาณด้วย Logistic Regression ของผลเริ่มหมุนได้หรือไม่ได้เทียบกับความถี่ และช่วงความเชื่อมั่น 95% คำนวณด้วย Delta Method "
        f"และ (4) เกณฑ์ตัดสินนับเฉพาะการหลุดจากการหมุนตามสนาม: ใน R8F ครั้งที่หมุนตามได้แต่มี N_{{lost}} ปลายช่วงตั้งแต่ 4 Step ขึ้นไปมี {f8['n_held_with_4_or_more_lost']} จาก {f8['n_held']} ครั้งของ Full Step "
        f"และ {h8['n_held_with_4_or_more_lost']} จาก {h8['n_held']} ครั้งของ Half Step ซึ่งเป็นการสูญเสีย Step ชั่วขณะแล้วกลับมาหมุนตามได้"
    ))
    fig("r8f_half", "Fig_S7_AppB_R8F_ThreeViews_Half.png",
        f"ผลของความเร่งต่อ Loss Step ที่ความเร็วเป้าหมายคงที่ของ Half Step (R8F, $n = 10$) ในรูปแบบเดียวกับ{FIG22['r8f_views']} (ความเร่งมีหน่วย Hz/s เทียบเท่า Full Step)", 5.55)
    fig("start_ts", "Fig_S8_AppB_StartFromRest_TimeSeries.png",
        f"สัญญาณเวลา 150 ms แรกของการเริ่มหมุนจากหยุดนิ่งไปยัง {thousands(ex['target_hz'])} Hz ({f(ex['target_rpm'], 0)} rpm) ของ Full Step ที่ความเร่ง {thousands(ex['accel_held'])} Hz/s (หมุนตามได้) "
        f"{thousands(ex['accel_lost'])} Hz/s และ Step Input (เกิด Loss Step) (a) ความถี่ที่สั่ง (b) ความเร็วเพลาหลังกรองด้วย LPF 10 Hz และ (c) N_{{lost}}", 5.55)
    doc.add(body(
        f"{FIG22['start_ts']} แสดงกลไกของ Loss Step ขณะเริ่มหมุน: ที่ {thousands(ex['accel_held'])} Hz/s ความเร็วเพลาเพิ่มตามคำสั่งจนถึงเป้าหมาย (ช้ากว่าคำสั่งเล็กน้อยเพราะ LPF) "
        f"และ N_{{lost}} คงที่ราว {f(ex['lost_steps_at_150ms'][0], 0)} Step ที่ {thousands(ex['accel_lost'])} Hz/s โรเตอร์เร่งได้ถึงประมาณ {f(ex['lost_ramp_peak_filtered_steps_s'], 0)} Step/s (หลังกรอง) "
        f"แล้วหลุดจากการหมุนตามสนาม N_{{lost}} เพิ่มถึง {f(ex['lost_steps_at_150ms'][1], 0)} Step ใน 150 ms ส่วน Step Input โรเตอร์ไม่เริ่มหมุนเลย (N_{{lost}} = {f(ex['lost_steps_at_150ms'][2], 0)} Step)"
    ))
    fig("r8_accel", "Fig_S5_R8_PullOut_vs_Accel.png",
        "ความถี่และความเร็วรอบ ณ จุดที่เกิด Loss Step ของการเร่งแบบ Ramp ทั้ง 40 ครั้ง และของ Step Input ชุดวันที่ 20 พ.ย. 10 ครั้ง แยกตามสาเหตุ พร้อมมัธยฐานและ IQR "
        "(a) ความถี่พัลส์ (Hz) และ (b) ความเร็วเพลา (rpm)", 5.55)
    fig("diag_step", "Fig_S6_AppB_Diagnostics.png",
        "การวินิจฉัยความถูกต้องของข้อมูล Lab 2.2 (a) การขจัด Bias ของ $|ω|$ ด้วย Signed Speed (b) Glitch จากการเปลี่ยนค่า Prescaler ของ TIM20 (PSC จาก 1 เป็น 0) ที่ 2,594 Hz ใน Half Step (1,000 Hz/s ครั้งที่ 2) "
        "เทียบกับความนิ่งที่ 5,200 Hz (780 rpm) และ (c) การติดตามค่า PA1 ตลอดทั้ง 86 การบันทึก ซึ่งยืนยันว่าไม่ได้วัดกระแสเฟส Stepper", 5.8)

    full_rows = []
    for c in r45_cells:
        note_sync = f"Sync {c['n_sync']}/5" if c["n_stall"] == 0 else f"Sync {c['n_sync']}/5, Loss Step {c['n_stall']}/5"
        full_rows.append([
            c["mode"],
            thousands(c["freq_hz"]),
            exact(c["theory_rpm"]),
            f"{f(c['sync_mean_rpm'], 3)} ± {f(c['sync_trial_sd_rpm'], 3)}",
            fsign(c["sync_error_pct"], 3),
            f(c["sync_ripple_sd_rpm"], 2),
            f(c["sync_lpf_ripple_sd_rpm"], 2),
            note_sync,
        ])
    doc.tab_n += 1
    lbl48 = f"ตารางที่ {doc.prefix}{doc.tab_n}"
    assert lbl48 == TAB22["r45_full48"], (lbl48, TAB22["r45_full48"])
    tbl_xml = _make_multipage_table(
        ["โหมด", "f_{step}\n(Hz)", "ทฤษฎี\n(rpm)", "Signed Mean ± SD\n(rpm, Sync)", "คลาด (%)", "Raw SD\n(rpm)", "LPF SD\n(rpm)", "สถานะ"],
        full_rows,
        [1050, 800, 950, 2150, 1050, 1100, 1100, 1546],
        ["left", "center", "center", "center", "center", "center", "center", "center"],
        sz=28,
    )
    doc.add(Head(
        tbl_xml
        + caption_xml(
            lbl48,
            "ผลการทดลองความสัมพันธ์ระหว่างความถี่กับความเร็วรอบครบทั้ง 48 เงื่อนไข (6 โหมด × 8 ความถี่, $n = 5$, Signed Speed เฉพาะครั้งที่ไม่เกิด Loss Step ประกอบการทดลองที่ 1)",
            before=40, after=100,
        )
    ))


def lab22_cover_objectives():
    return [
        "เพื่อศึกษาหลักการทำงานและประเภทของ Stepper Motor (VR, PM และ Hybrid) และโหมดการขับผ่าน DRV8825 วิเคราะห์ความสัมพันธ์ระหว่างความถี่กับความเร็วรอบ เปรียบเทียบข้อดีและข้อเสียของแต่ละโหมด และการลด Ripple ด้วย Microstepping และ Low-Pass Filter",
        "เพื่อวิเคราะห์ปรากฏการณ์ Loss Step หาความเร็วสูงสุดที่เริ่มหมุนจากหยุดนิ่งได้ และศึกษาผลของความเร่งต่อ Loss Step และต่อความถี่ที่เกิด Loss Step",
    ]

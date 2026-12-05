#!/usr/bin/env python3
"""Update Experiment 4 (Sign-Magnitude vs Locked Anti-Phase) and Appendix Table ผ.1
in Brushed DC Motor Draft1.docx using the verified 43-run dataset and 300-dpi figures,
strictly preserving all Lab 2 formatting rules verified by verify_docx.py.
"""

from __future__ import annotations

import copy
import re
import shutil
import struct
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import reformat_docx as rf  # noqa: E402

DOCX_PATH = BASE_DIR / "Brushed DC Motor Draft1.docx"
BACKUP_PATH = BASE_DIR / "Brushed DC Motor Draft1.docx.preexp4.bak"
FIG_DIR = BASE_DIR / "Figures" / "round1" / "lap_sm_compare"

W_NS = rf.W_NS
M_NS = rf.M_NS
XML_NS = rf.XML_NS
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"

wtag = rf.wtag
mtag = rf.mtag

# Extended math expressions for Experiment 4 so every formula/Greek/subscript becomes OMML
EXTRA_COMPOUND = [
    "P_rip = I_rms,true² R_a",
    "I_rms,true = I_sd / |H_avg(f_PWM)|",
    "V_avg,LAP = (1 - 2D) V_bus",
    "V_err = V_skew - sign(I) V_dt",
    "R_a = 2.30 Ω",
    "L_a = 3.35 mH",
    "f_e ≈ 109 Hz",
    "f_null = 325.4 Hz",
    "t_zero",
    "t_stop",
    "t_95",
    "I_rms,true",
    "I_plug",
    "I_brake",
    "I_mean",
    "I_peak",
    "I_sd",
    "I_rms",
    "P_rip",
    "V_pp",
    "V_bus",
    "V_avg",
    "V_dt",
    "V_skew",
    "H_avg",
    "ω_sd",
    "ω_min",
    "ω_SM",
    "ω_LAP",
    "ΔI_pp",
    "τ_e",
    "τ_m",
    "1.1 μs",
    "μs",
    "R²",
    "I²R_a",
    "f_PWM",
    "f_s",
    "ω(u)",
    "ω(t)",
    "I(t)",
]

EXTRA_EXCLUDED = set(rf.EXCLUDED_IDENTIFIERS) | {
    "MotorXploer_dcmotorlab.slx",
    "run_lap_sm_experiments.m",
    "analyze_lap_vs_sm.m",
    "LAP_Exp1_FreqSweep_1.mat",
    "LAP_Exp4_Slider1Hz_u50_2",
    "LAP_Exp4_Slider1Hz_u50_3",
}


def compile_exp4_math_regex() -> re.Pattern[str]:
    all_comp = sorted(set(rf.COMPOUND_EXPRESSIONS) | set(EXTRA_COMPOUND), key=len, reverse=True)
    comp_alt = "|".join(re.escape(e) for e in all_comp)
    sub_pat = r"(?<![A-Za-z0-9_.])(?:[A-Za-z]+|[ωτηζπμΩΔ])_[A-Za-z0-9.]+(?:,[A-Za-z]+)?(?![A-Za-z0-9_])"
    greek_pat = r"[ωτηΩΔπζμ]"
    return re.compile(f"{comp_alt}|{sub_pat}|{greek_pat}")


EXP4_MATH_PATTERN = compile_exp4_math_regex()


def build_clean_omath(expr: str, bold: bool = False, color: str | None = None) -> ET.Element:
    """Build inline OMML <m:oMath> with Cambria Math 12 pt (sz=24), handling units/superscripts."""
    # Handle trailing unit strings like "1.1 μs" or "μs" cleanly
    omath = ET.Element(mtag("oMath"))
    # Handle I_rms,true² specifically
    if expr == "P_rip = I_rms,true² R_a":
        nodes = [
            rf.make_ssub([rf.make_mr("P", italic=True, bold=bold, color=color)],
                         [rf.make_mr("rip", italic=False, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" = ", italic=False, bold=bold, color=color),
            rf.make_ssup(
                [rf.make_ssub([rf.make_mr("I", italic=True, bold=bold, color=color)],
                              [rf.make_mr("rms,true", italic=False, bold=bold, color=color)], bold=bold, color=color)],
                [rf.make_mr("2", italic=False, bold=bold, color=color)], bold=bold, color=color
            ),
            rf.make_mr(" ", italic=False, bold=bold, color=color),
            rf.make_ssub([rf.make_mr("R", italic=True, bold=bold, color=color)],
                         [rf.make_mr("a", italic=True, bold=bold, color=color)], bold=bold, color=color),
        ]
        for n in nodes:
            omath.append(n)
        return omath
    if expr == "V_err = V_skew - sign(I) V_dt":
        for n in [
            rf.make_ssub([rf.make_mr("V", italic=True, bold=bold, color=color)],
                         [rf.make_mr("err", italic=False, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" = ", italic=False, bold=bold, color=color),
            rf.make_ssub([rf.make_mr("V", italic=True, bold=bold, color=color)],
                         [rf.make_mr("skew", italic=False, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" − sign(", italic=False, bold=bold, color=color),
            rf.make_mr("I", italic=True, bold=bold, color=color),
            rf.make_mr(") ", italic=False, bold=bold, color=color),
            rf.make_ssub([rf.make_mr("V", italic=True, bold=bold, color=color)],
                         [rf.make_mr("dt", italic=False, bold=bold, color=color)], bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "1.1 μs":
        for n in [
            rf.make_mr("1.1 ", italic=False, bold=bold, color=color),
            rf.make_mr("μ", italic=False, bold=bold, color=color),
            rf.make_mr("s", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "μs":
        for n in [
            rf.make_mr("μ", italic=False, bold=bold, color=color),
            rf.make_mr("s", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "R_a = 2.30 Ω":
        for n in [
            rf.make_ssub([rf.make_mr("R", italic=True, bold=bold, color=color)],
                         [rf.make_mr("a", italic=True, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" = 2.30 ", italic=False, bold=bold, color=color),
            rf.make_mr("Ω", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "L_a = 3.35 mH":
        for n in [
            rf.make_ssub([rf.make_mr("L", italic=True, bold=bold, color=color)],
                         [rf.make_mr("a", italic=True, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" = 3.35 mH", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "f_e ≈ 109 Hz":
        for n in [
            rf.make_ssub([rf.make_mr("f", italic=True, bold=bold, color=color)],
                         [rf.make_mr("e", italic=True, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" ≈ 109 Hz", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    if expr == "f_null = 325.4 Hz":
        for n in [
            rf.make_ssub([rf.make_mr("f", italic=True, bold=bold, color=color)],
                         [rf.make_mr("null", italic=False, bold=bold, color=color)], bold=bold, color=color),
            rf.make_mr(" = 325.4 Hz", italic=False, bold=bold, color=color),
        ]:
            omath.append(n)
        return omath
    for node in rf.parse_inline_expr_nodes(expr, bold=bold, color=color):
        omath.append(node)
    return omath


def make_text_run(text: str, bold: bool = False, sz: str | None = None) -> ET.Element:
    r = ET.Element(wtag("r"))
    rpr = ET.SubElement(r, wtag("rPr"))
    rf.set_rfonts_sarabun(rpr)
    if bold:
        ET.SubElement(rpr, wtag("b"))
        ET.SubElement(rpr, wtag("bCs"))
    if sz is not None:
        rf.set_sz(rpr, sz)
    ET.SubElement(rpr, wtag("cs"))
    t = ET.SubElement(r, wtag("t"))
    t.attrib[f"{{{XML_NS}}}space"] = "preserve"
    t.text = text
    return r


def append_rich_text(p: ET.Element, text: str, bold: bool = False, sz: str | None = None) -> None:
    """Append plain TH Sarabun New runs interleaved with Cambria Math 12pt <m:oMath>."""
    # Protect excluded identifiers first by checking spans
    excl_spans: list[tuple[int, int]] = []
    for ident in EXTRA_EXCLUDED:
        start = 0
        while True:
            idx = text.find(ident, start)
            if idx == -1:
                break
            excl_spans.append((idx, idx + len(ident)))
            start = idx + len(ident)

    def in_excluded(a: int, b: int) -> bool:
        return any(ea <= a and b <= eb for ea, eb in excl_spans)

    pos = 0
    for m in EXP4_MATH_PATTERN.finditer(text):
        a, b = m.start(), m.end()
        if in_excluded(a, b):
            continue
        if a > pos:
            p.append(make_text_run(text[pos:a], bold=bold, sz=sz))
        p.append(build_clean_omath(m.group(0), bold=bold))
        pos = b
    if pos < len(text):
        p.append(make_text_run(text[pos:], bold=bold, sz=sz))


def make_body_p(text: str, before: str = "240", indent: bool = True, jc: str = "thaiDistribute",
                bold_prefix: str | None = None, keep_next: bool = False, sz: str | None = None) -> ET.Element:
    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    if keep_next:
        ET.SubElement(ppr, wtag("keepNext"))
    rf.set_spacing(ppr, before=before, after="0", line="240")
    if indent:
        rf.set_first_line_indent(ppr, "720")
    rf.set_jc(ppr, jc)
    if bold_prefix:
        append_rich_text(p, bold_prefix, bold=True, sz=sz)
    if text:
        append_rich_text(p, text, bold=False, sz=sz)
    return p


def make_list_p(text: str, num_id: str, ilvl: str = "0", bold_prefix: str | None = None) -> ET.Element:
    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    numpr = ET.SubElement(ppr, wtag("numPr"))
    il = ET.SubElement(numpr, wtag("ilvl"))
    il.attrib[wtag("val")] = ilvl
    ni = ET.SubElement(numpr, wtag("numId"))
    ni.attrib[wtag("val")] = num_id
    rf.set_spacing(ppr, before="0", after="0", line="240")
    rf.set_jc(ppr, "thaiDistribute")
    if bold_prefix:
        append_rich_text(p, bold_prefix, bold=True)
    if text:
        append_rich_text(p, text, bold=False)
    return p


def make_heading_p(text: str) -> ET.Element:
    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    ET.SubElement(ppr, wtag("keepNext"))
    rf.set_spacing(ppr, before="240", after="0", line="240")
    rf.set_jc(ppr, "thaiDistribute")
    p.append(make_text_run(text, bold=True))
    return p


def make_caption_p(prefix: str, text: str, keep_next: bool = False, jc: str = "center", before: str = "0") -> ET.Element:
    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    if keep_next:
        ET.SubElement(ppr, wtag("keepNext"))
    rf.set_spacing(ppr, before=before, after="0", line="240")
    rf.set_jc(ppr, jc)
    append_rich_text(p, prefix, bold=True, sz="28")
    append_rich_text(p, text, bold=False, sz="28")
    return p


def make_frac(num_nodes: list[ET.Element], den_nodes: list[ET.Element]) -> ET.Element:
    f = ET.Element(mtag("f"))
    fpr = ET.SubElement(f, mtag("fPr"))
    fpr.append(rf.make_ctrl_pr())
    num = ET.SubElement(f, mtag("num"))
    for n in num_nodes:
        num.append(n)
    den = ET.SubElement(f, mtag("den"))
    for n in den_nodes:
        den.append(n)
    return f


def make_display_eq_p(omath_nodes: list[ET.Element]) -> ET.Element:
    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    rf.set_spacing(ppr, before="0", after="0", line="240")
    rf.set_jc(ppr, "center")
    rpr = ET.SubElement(ppr, wtag("rPr"))
    rf.set_rfonts_sarabun(rpr)
    rf.set_sz(rpr, "24")
    omp = ET.SubElement(p, mtag("oMathPara"))
    ompp = ET.SubElement(omp, mtag("oMathParaPr"))
    jc = ET.SubElement(ompp, mtag("jc"))
    jc.attrib[mtag("val")] = "center"
    om = ET.SubElement(omp, mtag("oMath"))
    for n in omath_nodes:
        om.append(n)
    return p


def make_table(headers: list[str], rows: list[list[str]], col_widths: list[int],
               col_aligns: list[str] | None = None) -> ET.Element:
    tbl = ET.Element(wtag("tbl"))
    tblPr = ET.SubElement(tbl, wtag("tblPr"))
    tblW = ET.SubElement(tblPr, wtag("tblW"))
    tblW.attrib[wtag("w")] = str(sum(col_widths))
    tblW.attrib[wtag("type")] = "dxa"
    jc = ET.SubElement(tblPr, wtag("jc"))
    jc.attrib[wtag("val")] = "center"
    borders = ET.SubElement(tblPr, wtag("tblBorders"))
    for edge in ("top", "left", "bottom", "right"):
        b = ET.SubElement(borders, wtag(edge))
        b.attrib.update({wtag("val"): "single", wtag("sz"): "6", wtag("space"): "0", wtag("color"): "404040"})
    for edge in ("insideH", "insideV"):
        b = ET.SubElement(borders, wtag(edge))
        b.attrib.update({wtag("val"): "single", wtag("sz"): "4", wtag("space"): "0", wtag("color"): "808080"})
    cellMar = ET.SubElement(tblPr, wtag("tblCellMar"))
    for edge, val in (("top", "50"), ("left", "70"), ("bottom", "50"), ("right", "70")):
        m = ET.SubElement(cellMar, wtag(edge))
        m.attrib[wtag("w")] = val
        m.attrib[wtag("type")] = "dxa"

    grid = ET.SubElement(tbl, wtag("tblGrid"))
    for w in col_widths:
        gc = ET.SubElement(grid, wtag("gridCol"))
        gc.attrib[wtag("w")] = str(w)

    def add_row(cells: list[str], is_header: bool = False) -> None:
        tr = ET.SubElement(tbl, wtag("tr"))
        trPr = ET.SubElement(tr, wtag("trPr"))
        ET.SubElement(trPr, wtag("cantSplit"))
        if is_header:
            ET.SubElement(trPr, wtag("tblHeader"))
        for c_idx, txt in enumerate(cells):
            tc = ET.SubElement(tr, wtag("tc"))
            tcPr = ET.SubElement(tc, wtag("tcPr"))
            tcW = ET.SubElement(tcPr, wtag("tcW"))
            tcW.attrib[wtag("w")] = str(col_widths[c_idx])
            tcW.attrib[wtag("type")] = "dxa"
            if is_header:
                shd = ET.SubElement(tcPr, wtag("shd"))
                shd.attrib.update({wtag("val"): "clear", wtag("color"): "auto", wtag("fill"): "E9EDF4"})
            va = ET.SubElement(tcPr, wtag("vAlign"))
            va.attrib[wtag("val")] = "center"
            p = ET.SubElement(tc, wtag("p"))
            ppr = ET.SubElement(p, wtag("pPr"))
            rf.set_spacing(ppr, before="0", after="0", line="240")
            align = "center" if is_header else (col_aligns[c_idx] if col_aligns else "left")
            rf.set_jc(ppr, align)
            append_rich_text(p, txt, bold=is_header, sz="28")

    add_row(headers, is_header=True)
    for r in rows:
        add_row(r, is_header=False)
    return tbl


def png_dimensions(png_path: Path) -> tuple[int, int]:
    data = png_path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Not a valid PNG: {png_path}"
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def make_image_p(rid: str, docpr_id: int, name: str, png_path: Path,
                 max_width_cm: float = 16.2, max_height_cm: float = 11.8) -> ET.Element:
    w_px, h_px = png_dimensions(png_path)
    emu_per_cm = 360000
    cx = int(round(max_width_cm * emu_per_cm))
    cy = int(round(cx * h_px / w_px))
    max_cy = int(round(max_height_cm * emu_per_cm))
    if cy > max_cy:
        cy = max_cy
        cx = int(round(cy * w_px / h_px))

    p = ET.Element(wtag("p"))
    ppr = ET.SubElement(p, wtag("pPr"))
    ET.SubElement(ppr, wtag("keepNext"))
    rf.set_spacing(ppr, before="120", after="0", line="240")
    rf.set_jc(ppr, "center")

    r = ET.SubElement(p, wtag("r"))
    rpr = ET.SubElement(r, wtag("rPr"))
    ET.SubElement(rpr, wtag("noProof"))
    drawing = ET.SubElement(r, wtag("drawing"))

    inline = ET.SubElement(drawing, f"{{{WP_NS}}}inline",
                           {"distT": "0", "distB": "0", "distL": "0", "distR": "0"})
    ET.SubElement(inline, f"{{{WP_NS}}}extent", {"cx": str(cx), "cy": str(cy)})
    ET.SubElement(inline, f"{{{WP_NS}}}effectExtent", {"l": "0", "t": "0", "r": "0", "b": "0"})
    ET.SubElement(inline, f"{{{WP_NS}}}docPr", {"id": str(docpr_id), "name": name, "descr": name})
    cnv = ET.SubElement(inline, f"{{{WP_NS}}}cNvGraphicFramePr")
    ET.SubElement(cnv, f"{{{A_NS}}}graphicFrameLocks", {"noChangeAspect": "1"})

    graphic = ET.SubElement(inline, f"{{{A_NS}}}graphic")
    gdata = ET.SubElement(graphic, f"{{{A_NS}}}graphicData", {"uri": PIC_NS})
    pic = ET.SubElement(gdata, f"{{{PIC_NS}}}pic")

    nvPicPr = ET.SubElement(pic, f"{{{PIC_NS}}}nvPicPr")
    ET.SubElement(nvPicPr, f"{{{PIC_NS}}}cNvPr", {"id": str(docpr_id), "name": name})
    cNvPicPr = ET.SubElement(nvPicPr, f"{{{PIC_NS}}}cNvPicPr")
    ET.SubElement(cNvPicPr, f"{{{A_NS}}}picLocks", {"noChangeAspect": "1"})

    blipFill = ET.SubElement(pic, f"{{{PIC_NS}}}blipFill")
    ET.SubElement(blipFill, f"{{{A_NS}}}blip", {f"{{{R_NS}}}embed": rid})
    stretch = ET.SubElement(blipFill, f"{{{A_NS}}}stretch")
    ET.SubElement(stretch, f"{{{A_NS}}}fillRect")

    spPr = ET.SubElement(pic, f"{{{PIC_NS}}}spPr")
    xfrm = ET.SubElement(spPr, f"{{{A_NS}}}xfrm")
    ET.SubElement(xfrm, f"{{{A_NS}}}off", {"x": "0", "y": "0"})
    ET.SubElement(xfrm, f"{{{A_NS}}}ext", {"cx": str(cx), "cy": str(cy)})
    prstGeom = ET.SubElement(spPr, f"{{{A_NS}}}prstGeom", {"prst": "rect"})
    ET.SubElement(prstGeom, f"{{{A_NS}}}avLst")

    return p


def build_exp4_elements(fig_rids: list[tuple[str, int, str, Path]]) -> list[ET.Element]:
    els: list[ET.Element] = []

    # Heading (keep exact style of [154])
    p_title = ET.Element(wtag("p"))
    ppr = ET.SubElement(p_title, wtag("pPr"))
    ET.SubElement(ppr, wtag("keepNext"))
    rf.set_spacing(ppr, before="240", after="0", line="240")
    rf.set_jc(ppr, "thaiDistribute")
    rpr_p = ET.SubElement(ppr, wtag("rPr"))
    rf.set_rfonts_sarabun(rpr_p)
    ET.SubElement(rpr_p, wtag("b"))
    ET.SubElement(rpr_p, wtag("bCs"))
    ET.SubElement(rpr_p, wtag("cs"))
    p_title.append(make_text_run("การทดลองที่ 4 การเปรียบเทียบการขับเคลื่อน H-Bridge ระหว่างโหมด Sign-Magnitude และ Locked Anti-Phase", bold=True))
    els.append(p_title)

    # จุดประสงค์
    els.append(make_heading_p("จุดประสงค์"))
    els.append(make_list_p("เพื่ออธิบายหลักการทำงานของวงจร H-Bridge การป้องกัน Shoot-through และตารางความจริงของไดรเวอร์ Cytron MDD20A ในโหมด Sign-Magnitude และ Locked Anti-Phase", "114"))
    els.append(make_list_p("เพื่อทดลองเปรียบเทียบความเร็วเชิงมุม กระแสกระเพื่อม (Current Ripple) การสูญเสียทองแดงขณะหยุดนิ่ง ช่วง Deadband การสูญเสียจาก Dead-Time ที่ความถี่สูง และการตอบสนองเชิงพลวัตระหว่างทั้งสองโหมดอย่างเป็นระบบ (ทำซ้ำ n = 3 รอบ)", "114"))
    els.append(make_list_p("เพื่อวิเคราะห์ข้อดี-ข้อเสียและกำหนดย่านความถี่ที่เหมาะสมต่อการใช้งานจริงของทั้งสองโหมดจากข้อมูลการทดลอง", "114"))

    # สมมติฐาน
    els.append(make_heading_p("สมมติฐาน"))
    els.append(make_body_p(
        "บนไดรเวอร์ Cytron MDD20A โหมด Sign-Magnitude กำหนดจุดหยุดหมุนที่ Duty Cycle 0% โดยขา PWM เป็น LOW ทำให้มอเตอร์ถูกลัดวงจรลงกราวด์แบบ Active Low-Side Brake (มิใช่ Coasting) และมีการสวิตช์แบบขั้วเดียว (0 ถึง ±12 V หรือ 12 V_pp) จึงไม่มีกระแสและกำลังสูญเสียขณะหยุดนิ่ง และมีกระแสกระเพื่อมน้อยกว่า ส่วนโหมด Locked Anti-Phase กำหนดจุดหยุดหมุนที่ Duty Cycle 50% ด้วยแรงดันสลับสองขั้ว (±12 V หรือ 24 V_pp) ตลอดเวลา แม้แรงกระตุ้นกระแสสลับที่ความถี่ต่ำอาจช่วยลดแรงเสียดทานสถิต (AC Torque Dither) เล็กน้อย แต่จะทำให้เกิดกระแสกระเพื่อมสูงสุดที่จุดหยุดนิ่ง (เป็น 2 เท่าของค่าสูงสุดใน Sign-Magnitude และสูญเสียทองแดง 4 เท่า) เกิดการสั่นและการกลับทิศทางที่ความถี่ต่ำกว่า 70 Hz รวมทั้งเกิดการสูญเสียจาก Dead-Time เป็น 2 เท่าเมื่อใช้งานที่ความถี่สูงถึง 20 kHz"
    ))

    # ตัวแปร
    els.append(make_heading_p("ตัวแปร"))
    els.append(make_list_p("ตัวแปรต้น:", "115"))
    els.append(make_list_p("โหมดขับเคลื่อน H-Bridge (Sign-Magnitude เทียบกับ Locked Anti-Phase ผ่านการสลับขา PC6/PC7 แบบ Fail-safe)", "116"))
    els.append(make_list_p("ความถี่ PWM (22 ระดับตั้งแต่ 20 kHz ถึง 5 Hz ในการทดลองย่อย 4.1, 3 ระดับหลักที่ 200 Hz, 2 kHz, 20 kHz ใน 4.2 และไล่ทีละ 1 Hz ช่วง 5–120 Hz ใน 4.4) และคำสั่งความเร็วประสิทธิผล u (-100% ถึง +100%)", "116"))
    els.append(make_list_p("ตัวแปรตาม:", "115"))
    els.append(make_list_p("ความเร็วเชิงมุมเฉลี่ย ω และการสั่นของเพลา ω_sd (rad/s), กระแสเฉลี่ย I_mean, กระแสกระเพื่อม I_sd และค่าที่ถอดการกรอง Boxcar I_rms,true (A), กำลังสูญเสียทองแดง P_rip (W) และช่วง Deadband (%)", "116"))
    els.append(make_list_p("เวลาข้ามศูนย์ t_zero (ms), เวลาเบรกหยุด t_stop (ms), กระแสพุ่งขณะกลับทิศ I_plug และขณะเบรก I_brake (A), ความถี่ขอบเขตที่เพลาหยุดกลับทิศทาง (Hz) และความถี่ที่เกิดความร้อนสูงสุด (Hz)", "116"))
    els.append(make_list_p("ตัวแปรควบคุม:", "115"))
    els.append(make_list_p("แรงดันบัสมอเตอร์ 12 V, ไดรเวอร์ Cytron MDD20A, มอเตอร์ไร้ภาระ (ถอดก้านวัดแรงบิดออก), คาบการสุ่มข้อมูล f_s = 1000 Hz, การอุ่นมอเตอร์ก่อนทดสอบ (2 รอบ) และการทำซ้ำ n = 3 รอบต่อเงื่อนไข", "116"))

    # เอกสารและงานวิจัยที่เกี่ยวข้อง
    els.append(make_heading_p("เอกสารและงานวิจัยที่เกี่ยวข้อง"))
    els.append(make_body_p(
        "วงจร H-Bridge ประกอบด้วยสวิตช์ MOSFET 4 ตัว (Q1–Q4) เพื่อควบคุมทิศทางและขนาดของแรงดันตกคร่อมขดลวดอาร์เมเจอร์ โดยมีการแทรกช่วงเวลาหน่วง Dead-Time เพื่อป้องกัน Shoot-through มิให้สวิตช์ด้านบนและล่างในขาเดียวกันนำกระแสพร้อมกัน ตามเอกสารข้อมูลของ Cytron MDD20A เมื่อป้อนขา PWM = LOW (ไม่ว่า DIR จะเป็นสถานะใด) ขาเอาต์พุตทั้งสองจะถูกดึงลง LOW พร้อมกัน (MxA = LOW, MxB = LOW) ซึ่งเป็นการเบรกแบบ Active Low-Side Brake (มิใช่การปล่อยไหล Coasting) เมื่อ PWM = HIGH และ DIR = LOW มอเตอร์จะได้รับ +12 V (หมุนไปข้างหน้า) และเมื่อ PWM = HIGH และ DIR = HIGH จะได้รับ -12 V (หมุนย้อนกลับ)"
    ))
    els.append(make_body_p(
        "ในโหมด Sign-Magnitude ปกติ (PC7→PWM1, PC6→DIR1) แรงดันตกคร่อมมอเตอร์สลับระหว่าง 0 V กับ ±12 V (12 V_pp) โดยจุดหยุดหมุนอยู่ที่ Duty Cycle 0% จึงไม่มีการสวิตช์และไม่มีกระแสกระเพื่อมขณะหยุดนิ่ง ส่วนโหมด Locked Anti-Phase ต้องคงขา PWM1 เป็น HIGH แล้วป้อนสัญญาณ PWM เข้าที่ขา DIR1 แทน หากต่อขา PWM1 เข้ากับ 3.3 V โดยตรง เมื่อบอร์ด STM32 รีเซ็ตหรือ Simulink หยุดทำงาน (ส่ง PWM Range = 0) มอเตอร์จะหมุนเต็มความเร็วทันที ดังนั้นในการทดลองนี้จึงสลับสาย PC6→PWM1 และ PC7→DIR1 โดยอาศัยพฤติกรรมของเฟิร์มแวร์ที่กำหนด PC6 = HIGH ตลอดเวลาเมื่อส่งค่า PWM Range < 0 และดึง PC6 = LOW (เบรกหยุดอย่างปลอดภัย) ทันทีเมื่อ PWM Range = 0 ทำให้ได้โหมด Locked Anti-Phase ที่เหมือนกันทางไฟฟ้าทุกประการและปลอดภัยแบบ Fail-safe ด้วยสมการแรงดันเฉลี่ยและกระแสกระเพื่อมดังนี้"
    ))

    # Display Eq 1: V_avg,LAP = (1 - 2D) V_bus
    els.append(make_display_eq_p([
        rf.make_ssub([rf.make_mr("V", italic=True)], [rf.make_mr("avg,LAP", italic=False)]),
        rf.make_mr(" = (1 − 2", italic=False),
        rf.make_mr("D", italic=True),
        rf.make_mr(") ", italic=False),
        rf.make_ssub([rf.make_mr("V", italic=True)], [rf.make_mr("bus", italic=False)]),
        rf.make_mr(" ,   ", italic=False),
        rf.make_ssub([rf.make_mr("D", italic=True)], [rf.make_mr("LAP", italic=False)]),
        rf.make_mr(" = ", italic=False),
        make_frac(
            [rf.make_mr("1 − ", italic=False), rf.make_mr("u", italic=True)],
            [rf.make_mr("2", italic=False)]
        ),
    ]))

    # Display Eq 2: Delta I_pp SM vs LAP
    els.append(make_display_eq_p([
        rf.make_mr("Δ", italic=False),
        rf.make_ssub([rf.make_mr("I", italic=True)], [rf.make_mr("pp,SM", italic=False)]),
        rf.make_mr(" = ", italic=False),
        make_frac(
            [rf.make_ssub([rf.make_mr("V", italic=True)], [rf.make_mr("bus", italic=False)])],
            [rf.make_ssub([rf.make_mr("L", italic=True)], [rf.make_mr("a", italic=True)]),
             rf.make_mr(" ", italic=False),
             rf.make_ssub([rf.make_mr("f", italic=True)], [rf.make_mr("PWM", italic=False)])]
        ),
        rf.make_mr("|", italic=False), rf.make_mr("u", italic=True), rf.make_mr("|(1 − |", italic=False),
        rf.make_mr("u", italic=True), rf.make_mr("|) ,   ", italic=False),
        rf.make_mr("Δ", italic=False),
        rf.make_ssub([rf.make_mr("I", italic=True)], [rf.make_mr("pp,LAP", italic=False)]),
        rf.make_mr(" = ", italic=False),
        make_frac(
            [rf.make_ssub([rf.make_mr("V", italic=True)], [rf.make_mr("bus", italic=False)])],
            [rf.make_mr("2", italic=False),
             rf.make_ssub([rf.make_mr("L", italic=True)], [rf.make_mr("a", italic=True)]),
             rf.make_mr(" ", italic=False),
             rf.make_ssub([rf.make_mr("f", italic=True)], [rf.make_mr("PWM", italic=False)])]
        ),
        rf.make_mr("(1 − ", italic=False),
        rf.make_ssup([rf.make_mr("u", italic=True)], [rf.make_mr("2", italic=False)]),
        rf.make_mr(")", italic=False),
    ]))

    els.append(make_body_p(
        "นอกจากนี้ จากการตรวจสอบเฟิร์มแวร์และสเปกตรัมสัญญาณรบกวนพบว่าช่องอ่านกระแส ADC (PA1) ใช้บัฟเฟอร์ DMA เฉลี่ยเคลื่อนที่แบบ Boxcar จำนวน 100 ตัวอย่างที่อัตราการสแกน 32.542 kHz (หน้าต่างเวลา 3.073 ms) ก่อนส่งออกที่ความถี่ f_s = 1000 Hz ซึ่งมีจุดศูนย์แรก (First Null) ที่ f_null = 325.4 Hz และลดทอนสัญญาณเหนือ 1 kHz มากกว่า 32 dB ดังนั้นในการวิเคราะห์กระแสกระเพื่อมจริงและกำลังสูญเสียทองแดง (R_a = 2.30 Ω, L_a = 3.35 mH, f_e ≈ 109 Hz) จึงต้องถอดอัตราขยายตัวกรอง I_rms,true = I_sd / |H_avg(f_PWM)| และคำนวณกำลังสูญเสียจาก P_rip = I_rms,true² R_a โดยเลือกความถี่ทดสอบให้หลีกเลี่ยงจุดศูนย์ 325.4 Hz และการล็อกเฟสกับ 1000 Hz (เช่น 500, 1000 Hz)"
    ))

    # ขั้นตอนการดำเนินงาน
    els.append(make_heading_p("ขั้นตอนการดำเนินงาน"))
    els.append(make_body_p(
        "1) การเตรียมระบบและความปลอดภัย: ถอดก้านวัดแรงบิดออกเพื่อให้เพลาหมุนอิสระ อุ่นมอเตอร์ด้วยรอบอุ่นเครื่อง 2 รอบ (โหมดพลวัต 20 kHz) เพื่อให้แรงเสียดทานชุดเกียร์คงที่ โดยทำชุดทดสอบ Sign-Magnitude (ต่อสายปกติ PC7→PWM1, PC6→DIR1) จนครบทุกการทดลองย่อย จากนั้นปิดสวิตช์ตัดไฟ 24 V สลับสายเป็นโหมด Locked Anti-Phase แบบ Fail-safe (PC6→PWM1, PC7→DIR1) ซึ่งเพิ่มช่วง Pre-load ล่วงหน้าก่อนเปิดขา PC6 ทุกขั้นเพื่อป้องกันการกระตุกของไทเมอร์ TIM8 แล้วทดสอบซ้ำด้วยชุดคำสั่งประสิทธิผล u เดียวกันทุกประการ (ทำซ้ำ n = 3 รอบ รวม 20 รอบ SM และ 23 รอบ LAP บันทึกผ่านสคริปต์อัตโนมัติ)"
    ))
    els.append(make_body_p(
        "2) การทดลองย่อย 4.1 (Fixed Duties × Frequency Sweep, Mode 8/18, 202 s/รอบ): ตรึงคำสั่ง u = 0% (หยุดนิ่ง; SM ส่ง 0, LAP ส่ง -32768) และ u = +50% (หมุนคงตัว) แล้วกวาดความถี่จากสูงลงต่ำจำนวน 22 ความถี่ (20000, 12170, 7670, 5070, 3110, 2130, 1790, 1460, 1140, 810, 560, 440, 240, 200, 150, 115, 90, 70, 50, 25, 10, 5 Hz) พร้อมเว้นช่วงพักระบายความร้อนในย่านความถี่ต่ำ เพื่อวัดกระแสกระเพื่อม ความร้อนสะสม และความเร็วตกที่ความถี่สูง"
    ))
    els.append(make_body_p(
        "3) การทดลองย่อย 4.2 (Fixed Frequency × Fine Bipolar Duty Sweep, Mode 9/19, 87 s/รอบ): ตรึงความถี่ 3 ย่านเปรียบเทียบ ได้แก่ 200 Hz (ย่านความถี่ต่ำที่เห็นเส้นโค้ง Ripple ชัดเจน), 2 kHz (ย่านกลางเชิงเส้น) และ 20 kHz (ย่านเหนือการได้ยินที่เห็นผลของ Dead-Time) กวาดคำสั่งสองทิศทาง 21 ขั้น (±100, ±80, ±60, ±40, ±28, ±24, ±20, ±16, ±12, ±6, 0%) ขั้นละ 2 s สลับปิดไดรเวอร์ 2 s เพื่อวัดช่วง Deadband ความเป็นเชิงเส้น กระแสช่วงมอเตอร์ยังไม่หมุน และรูปร่างเส้นโค้งกระแสกระเพื่อม"
    ))
    els.append(make_body_p(
        "4) การทดลองย่อย 4.3 (Dynamic Reversal, Active Brake & Zero-Crossing Ramp, Mode 6/16, 24 s/รอบ) และ 4.4 (1 Hz-at-a-Time Sweep, Mode 10/20, 76 s/รอบ): ที่ความถี่ 20 kHz สั่งก้าวกระโดด 0 → +60% → -60% → 0% (Active Brake) ตามด้วยทางลาดเรียบ +35% → -35% → +35% (อัตรา 14%/s) เพื่อวัด t_zero, t_stop, I_plug, I_brake และวง Hysteresis ข้ามจุดศูนย์ จากนั้นทดสอบกวาดความถี่ทีละ 1 Hz ตั้งแต่ 5 ถึง 120 Hz (116 ความถี่, 0.40 s/Hz พร้อมช่วงพักระบายความร้อน 3 ครั้ง) เพื่อหาความถี่ขอบเขตที่เพลาหยุดกลับทิศทางและความถี่ที่เกิดกระแสกระเพื่อมสูงสุด นำข้อมูลทั้งหมดไปแปลงค่ากระแสด้วยสมการสอบเทียบและหักค่าศูนย์เฉพาะช่วงปิดไดรเวอร์ข้างเคียงเพื่อขจัดผลของแม่เหล็กตกค้างในแกนเฟอร์ไรต์ของ WCS1700"
    ))

    # ผลการทดลอง
    els.append(make_heading_p("ผลการทดลอง"))

    # Table 4.1
    els.append(make_caption_p(
        "ตารางที่ 4.1 ",
        "เปรียบเทียบผลการทดลองระหว่างโหมด Sign-Magnitude และ Locked Anti-Phase ที่ f_PWM = 200 Hz, 2 kHz และ 20 kHz พร้อมผลพลวัตและย่านความถี่ต่ำ (Mean ± SD, n = 3)",
        keep_next=True, jc="thaiDistribute", before="120"
    ))
    t41_headers = [
        "หัวข้อเปรียบเทียบ",
        "SM (200 Hz)", "SM (2 kHz)", "SM (20 kHz)",
        "LAP (200 Hz)", "LAP (2 kHz)", "LAP (20 kHz)"
    ]
    t41_widths = [2646, 1183, 1183, 1184, 1183, 1183, 1184]  # sum = 9746
    t41_rows = [
        ["กระแสเฉลี่ยที่ u = 0% (A)", "0.000 ± 0.001", "-0.001 ± 0.001", "0.000 ± 0.003", "-0.038 ± 0.116", "-0.018 ± 0.000", "-0.122 ± 0.005"],
        ["I_sd วัดได้ที่ u = 0% (A)", "0.007 ± 0.000", "0.007 ± 0.000", "0.007 ± 0.000", "1.113 ± 0.035", "0.008 ± 0.000*", "0.008 ± 0.000*"],
        ["I_rms,true / P_rip ที่ u = 0%", "0 A (0 W)", "0 A (0 W)", "0 A (0 W)", "2.44 A (13.7 W)", "0.37 A (0.32 W)**", "<0.03 A (<2 mW)"],
        ["I_sd สูงสุดใน 21 ขั้น (A)", "0.578 (@+40%)", "0.218 (@-40%)", "0.287 (@-40%)", "1.126 (@-6%)", "0.263 (@-40%)", "0.325 (@+80%)"],
        ["ช่วง Deadband [ย้อน, หน้า] (%)", "[-16, +16]", "[-28, +16]", "[-40, +40]", "[-16, +12]", "[-40, +24]", "[-40, +28]"],
        ["ความชันช่วงหมุน (rad/s/%)", "2.505", "2.609", "2.690", "2.553", "2.616", "2.688"],
        ["ความชัน I_mean ช่วงหยุด (mA/%)", "53.8", "54.65", "52.51", "48.9", "51.33", "45.09"],
        ["ความเร็วที่ u = +60% (rad/s)", "101.0 ± 0.4", "100.3 ± 2.0", "103.1 ± 1.6", "111.1 ± 5.8", "108.4 ± 2.1", "91.6 ± 1.3"],
        ["ความเร็วตก 2 kHz → 20 kHz (+50%)", "—", "—", "+1.41 rad/s", "—", "—", "-13.07 rad/s"],
        ["เวลาข้ามศูนย์ t_zero (+60→-60%)", "—", "—", "17.4 ± 0.9 ms", "—", "—", "16.8 ± 2.2 ms"],
        ["กระแสพุ่งกลับทิศ I_plug (A)", "—", "—", "-4.38 ± 0.34", "—", "—", "-4.00 ± 0.28"],
        ["เวลาเบรก t_stop / I_brake (-60→0%)", "—", "—", "36.7 ms / +1.15 A", "—", "—", "33.3 ms / +0.69 A"],
        ["ทางลาด +35→-35→+35% (ช่วงขาขึ้น)", "—", "—", "ออกตัวได้ (+52.4)", "—", "—", "ติดล็อก (+1.5)"],
        ["ขอบเขตกลับทิศ (+50%) / พีค I_sd", "ไม่กลับทิศ / 2.58 A @ 29 Hz", "—", "—", "40 Hz / 4.70 A @ 23 Hz (52.1 W)", "—", "—"],
    ]
    els.append(make_table(t41_headers, t41_rows, t41_widths,
                          col_aligns=["left", "center", "center", "center", "center", "center", "center"]))
    els.append(make_caption_p(
        "หมายเหตุ: ",
        "*ที่ 2 kHz และ 20 kHz ตัวกรอง Boxcar 3.073 ms ใน PA1 ลดทอนกระแสกระเพื่อมลงต่ำกว่าพื้นสัญญาณรบกวน 7–8 mA; **ค่าจาก Exp 1 ที่ 2130 Hz (FFT SNR 71.6×) ส่วนย่านความถี่ต่ำสุด 5 Hz ใน LAP (u = 0%) พบกระแสยอด 8.06 A และการแกว่ง ω_sd = 175.0 rad/s",
        keep_next=False, jc="thaiDistribute", before="60"
    ))

    # Table 4.2
    els.append(make_caption_p(
        "ตารางที่ 4.2 ",
        "สรุปข้อดี-ข้อเสียและความเหมาะสมในการใช้งานระหว่างโหมด Sign-Magnitude และ Locked Anti-Phase บน Cytron MDD20A จากผลการทดลองจริง",
        keep_next=True, jc="thaiDistribute", before="180"
    ))
    t42_headers = ["เกณฑ์การเปรียบเทียบ", "Sign-Magnitude Mode (PC7→PWM1, PC6→DIR1)", "Locked Anti-Phase Mode (PC6→PWM1, PC7→DIR1)"]
    t42_widths = [2200, 3773, 3773]
    t42_rows = [
        [
            "ข้อดีที่พบจากการทดลอง",
            "1) กระแสและกำลังสูญเสียขณะหยุดนิ่งเป็นศูนย์ (7 mA noise floor, 0 W) ไม่เกิดความร้อนสะสม (รูปที่ 4.1a)\n"
            "2) แรงดันสวิตช์เพียง 12 V_pp ให้เส้นโค้งกระแสกระเพื่อมรูปตัว M สูงสุดเพียง 0.58 A ที่ 200 Hz และปลอดภัยถึง 5 Hz โดยเพลาไม่กลับทิศ (รูปที่ 4.2d, 4.4d)\n"
            "3) มีการเบรกแบบ Active Low-Side Brake ในตัวบน MDD20A (หยุดใน 36.7 ms, I_brake = +1.15 A) และกลับทิศได้เร็วเท่า LAP (17.4 ms, รูปที่ 4.3)\n"
            "4) ความเร็วไม่ตกที่ 20 kHz (+1.4 rad/s), ได้ความละเอียด PWM เต็ม 2 เท่า (8500 ขั้น/ทิศ) และเป็น Fail-safe โดยธรรมชาติ (PWM = 0 คือหยุด)",
            "1) ควบคุมทั้งความเร็วและทิศทางได้ด้วยสัญญาณ PWM เพียง 1 ขา (เมื่อคงขา Enable เป็น HIGH) จึงประหยัดขาไมโครคอนโทรลเลอร์\n"
            "2) การข้ามจุดศูนย์ต่อเนื่องที่ Duty 50% โดยไม่ต้องสลับลอจิกทิศทางแยกต่างหาก และที่ 200 Hz แรงกระตุ้น AC Torque Dither ช่วยลด Deadband ทิศบวกเล็กน้อย (+12% เทียบกับ +16% ใน SM, รูปที่ 4.2a)\n"
            "3) เบรกและกลับทิศทางได้รวดเร็วใกล้เคียง SM (t_zero = 16.8 ms, t_stop = 33.3 ms, รูปที่ 4.3a)"
        ],
        [
            "ข้อเสียที่พบจากการทดลอง",
            "1) ต้องใช้ขาสัญญาณควบคุม 2 ขา (PWM และ DIR)\n"
            "2) ไม่มีแรงกระตุ้นกระแสสลับช่วยลดแรงเสียดทานสถิตที่ความถี่ต่ำ ทำให้ Deadband ทิศบวกที่ 200 Hz กว้างกว่า LAP เล็กน้อย (+16% เทียบ +12%)",
            "1) เกิดกระแสกระเพื่อมและความร้อนสะสมรุนแรงแม้ขณะหยุดนิ่ง (รูปโดมคว่ำ ∩ สูงสุด 1.11 A ที่ 200 Hz และสูงถึง 4.70 A / 52.1 W ที่ 23–25 Hz, รูปที่ 4.1a, 4.2d, 4.4c)\n"
            "2) ต่ำกว่า 40 Hz เพลากลับทิศทางทุกคาบแม้สั่ง u = +50% และต่ำกว่า 105 Hz เพลาสั่นแรงกว่า 10 rad/s (รูปที่ 4.4a–b)\n"
            "3) ที่ 20 kHz เกิด Dead-Time 2 เท่าและ DIR1 Skew ~1.1 μs (-0.122 A ที่ 0%) ทำให้ความเร็วตก -13.1 ถึง -16.9 rad/s และไม่สามารถออกตัวทิศบวกบนทางลาด +35% ได้ (รูปที่ 4.2e, 4.3c)\n"
            "4) ความละเอียด PWM ลดลงครึ่งหนึ่ง (4250 ขั้น/ทิศ) และไม่เป็น Fail-safe หากต่อ PWM1 เข้า 3.3 V โดยตรง"
        ],
        [
            "ความเหมาะสมในการใช้งาน",
            "เหมาะเป็นโหมดมาตรฐานสำหรับ Cytron MDD20A ในงานหุ่นยนต์ทั่วไป งานที่ต้องหยุดนิ่งนาน งานที่ต้องการประสิทธิภาพสูงและความแม่นยำที่ความถี่ 2–20 kHz โดยไม่ต้องกังวลความร้อนขณะหยุด",
            "เหมาะเฉพาะระบบที่จำกัดจำนวนขาควบคุมเหลือ 1 ขา หรือระบบวงปิด (Closed-Loop Servo) ที่มีตัวควบคุมกระแส/ความเร็วชดเชย Dead-Time และต้องทำงานในย่านความถี่กลาง-สูง (2–10 kHz) พร้อมวงจร Enable เพื่อความปลอดภัย"
        ],
    ]
    els.append(make_table(t42_headers, t42_rows, t42_widths, col_aligns=["left", "left", "left"]))

    # Spacer paragraph before figures (also guarantees no adjacent tables!)
    els.append(make_body_p("", before="60", indent=False, jc="center"))

    # Embedded Figures 4.1 – 4.4
    captions = [
        ("รูปที่ 4.1 ", "ผลการทดลองย่อย 4.1 (22 ความถี่ 20 kHz → 5 Hz, n = 3): (a) กระแสกระเพื่อมและกำลังสูญเสียทองแดงขณะหยุดนิ่ง u = 0%, (b) กระแสกระเพื่อมขณะหมุน u = +50% และอัตราส่วน LAP/SM, (c) ความเร็วเฉลี่ยแสดงการตกของความเร็วใน LAP เหนือ 2 kHz และ (d) การสั่นของเพลา ω_sd พร้อมแถบย่านอันตรายต่ำกว่า 70 Hz"),
        ("รูปที่ 4.2 ", "ผลการทดลองย่อย 4.2 (กวาดคำสั่งสองทิศทาง 21 ขั้นที่ 200 Hz, 2 kHz และ 20 kHz, n = 3): (a–c) กราฟความเร็วเทียบคำสั่งและช่วง Deadband, (d) เอกลักษณ์กระแสกระเพื่อมที่ 200 Hz รูปตัว M (SM) เทียบกับรูปโดมคว่ำ (LAP), (e) กระแสเฉลี่ยช่วงหยุดนิ่งที่ 20 kHz แสดงผล Dead-Time 2 เท่าและ DIR1 Skew และ (f) ผลต่างความเร็ว ω_SM − ω_LAP"),
        ("รูปที่ 4.3 ", "ผลการทดลองย่อย 4.3 (การตอบสนองเชิงพลวัตที่ 20 kHz, n = 3): (a–b) ความเร็วและกระแสขณะกลับทิศทาง +60% → -60% และเบรก -60% → 0% ยืนยันการเบรกแบบ Active Low-Side Brake ของ SM และ (c–d) การตอบสนองและวง Hysteresis บนทางลาดเรียบ +35% → -35% → +35%"),
        ("รูปที่ 4.4 ", "ผลการทดลองย่อย 4.4 (กวาดความถี่ทีละ 1 Hz ช่วง 5–120 Hz, n = 3): (a) ความเร็วเฉลี่ยและขอบเขตการกลับทิศทางที่ 40 Hz, (b) แอมพลิจูดการสั่น ω_sd และขอบเขต 10 rad/s ที่ 105 Hz, (c) กระแสกระเพื่อมที่พีคช่วง 23–29 Hz และ (d) คลื่นความเร็วเชิงเวลาที่ 5, 25 และ 100 Hz"),
    ]
    for (rid, docpr_id, name, png_path), (cap_pre, cap_txt) in zip(fig_rids, captions):
        els.append(make_image_p(rid, docpr_id, name, png_path))
        els.append(make_caption_p(cap_pre, cap_txt, keep_next=False, jc="center", before="0"))

    # สรุปผลการทดลอง
    els.append(make_heading_p("สรุปผลการทดลอง"))
    els.append(make_body_p(
        "จากการทดสอบเปรียบเทียบโหมด Sign-Magnitude (SM, 20 รอบ) และ Locked Anti-Phase (LAP, 23 รอบ) แบบจับคู่ครบทั้ง 4 การทดลองย่อย (n = 3) บนไดรเวอร์ Cytron MDD20A พบว่าในสภาวะหยุดนิ่ง (u = 0%) โหมด SM มีกระแสกระเพื่อมเท่าพื้นสัญญาณรบกวน (0.007 A, P_rip = 0 W) ในทุกความถี่ ส่วนโหมด LAP เกิดกระแสกระเพื่อมและกำลังสูญเสียสูงขึ้นอย่างรวดเร็วเมื่อความถี่ลดลง จาก 0.37 A (0.32 W) ที่ 2130 Hz เป็น 2.44 A (13.7 W) ที่ 200 Hz และสูงสุดที่ 23–25 Hz (I_sd = 4.70 A, P_rip = 52.1 W) โดยการวิเคราะห์ FFT แบบ Coherent 1 s ยังสามารถตรวจจับสัญญาณกระเพื่อมของ LAP ที่ความถี่สูงได้ถึง 7.67 kHz (SNR 71.6× ที่ 2130 Hz และ 14.7× ที่ 5070 Hz)"
    ))
    els.append(make_body_p(
        "จากการกวาดคำสั่งสองทิศทางที่ 200 Hz ยืนยันเอกลักษณ์ทางทฤษฎีได้อย่างชัดเจน คือ SM ให้เส้นโค้งกระแสกระเพื่อมรูปตัว M (ต่ำสุด 0.007 A ที่ 0% และสูงสุด 0.55–0.58 A ที่ ±40%) ส่วน LAP ให้รูปโดมคว่ำสูงสุดที่ 0% (1.11 A หรือประมาณ 2 เท่าของ SM) และแรงกระตุ้น AC Torque Dither ช่วยลด Deadband ทิศบวกของ LAP เล็กน้อย (+12% เทียบกับ +16% ใน SM) อย่างไรก็ตามเมื่อเพิ่มความถี่เป็น 20 kHz โหมด LAP ประสบปัญหาความเร็วตกอย่างชัดเจน (-13.1 rad/s ที่ u = +50% และ -16.9 rad/s ที่ u = +60% เมื่อเทียบกับ 2 kHz) ขณะที่ SM คงที่ (+1.4 rad/s) ส่วนด้านพลวัตที่ 20 kHz ทั้งสองโหมดกลับทิศทาง (+60% → -60%) และเบรกหยุด (-60% → 0%) ได้รวดเร็วใกล้เคียงกัน (t_zero ≈ 17 ms, t_stop ≈ 33–37 ms) พร้อมยอดกระแสเบรกบวกใน SM (+1.15 A) ยืนยันว่า MDD20A เบรกแบบ Active Low-Side Brake มิใช่ปล่อยไหล และการกวาดทีละ 1 Hz ระบุขอบเขตเชิงกลของ LAP ได้แม่นยำ คือ เพลาหยุดกลับทิศทางที่ 40 Hz (u = +50%) และความสั่นขณะหยุดนิ่งลดต่ำกว่า 10 rad/s ที่ 105 Hz"
    ))

    # อภิปรายผล
    els.append(make_heading_p("อภิปรายผล"))
    els.append(make_body_p(
        "1) กลไกความร้อนพีคที่ 23–25 Hz และขอบเขตการกลับทิศทางที่ 40 Hz ใน LAP: เนื่องจากโหมด LAP สลับแรงดันเต็มช่วง 24 V_pp (±12 V) ตลอดเวลา กระแสกระเพื่อมในย่านความถี่สูงกว่าความถี่ตัดทางไฟฟ้า (f_e ≈ 109 Hz) จึงลดลงตาม 1/f_PWM แต่เมื่อลดความถี่ลงต่ำกว่า 40 Hz คาบครึ่งคลื่น (T/2 > 12.5 ms) เริ่มใกล้เคียงค่าคงที่เวลาเชิงกลของมอเตอร์ (τ_m ≈ 17 ms) ทำให้โรเตอร์เร่งความเร็วจนเกิดแรงเคลื่อนไฟฟ้าต้านกลับ (Back-EMF) สูงและกลับทิศทางทุกครึ่งคาบ (วัดได้ ±215 rad/s ที่ 5 Hz ในรูปที่ 4.4d) แรงเคลื่อนไฟฟ้าต้านกลับนี้จำกัดกระแสเฉลี่ยกำลังสองที่ 5–15 Hz ให้ลดลง (19.9 W ที่ 5 Hz) ส่งผลให้กำลังสูญเสียทองแดงเกิดจุดสูงสุดในช่วงรอยต่อ 23–25 Hz (52.1 W) แทนที่จะสูงสุดที่ความถี่ต่ำสุด ซึ่งสอดคล้องกับแบบจำลองพลวัตไฟฟ้า-กลอย่างแม่นยำ"
    ))
    els.append(make_body_p(
        "2) การอธิบายความไม่สมมาตรที่ 20 kHz ด้วยสมการความผิดพลาดรวม (Dead-Time + DIR1 Skew): จากรูปที่ 4.2(e) ช่วงที่มอเตอร์ยังไม่หมุนที่ 20 kHz โหมด LAP มีความชันกระแสลดลงจาก 51.3 เหลือ 45.1 mA/% และมีกระแสค้างที่คำสั่ง 0% เท่ากับ -0.122 A (ใหญ่กว่า -0.018 A ที่ 2 kHz ประมาณ 10 เท่าตามสัดส่วนความถี่) ซึ่งบ่งชี้ความไม่สมมาตรของเวลาสวิตช์ขา DIR1 ประมาณ 1.1 μs ร่วมกับการสูญเสีย Dead-Time สองขาของ H-Bridge ตามสมการ V_err = V_skew - sign(I) V_dt เมื่อสั่งทิศลบ (I < 0) ผลของ Skew และ Dead-Time หักล้างกันบางส่วน แต่เมื่อสั่งทิศบวก (I > 0) ทั้งสองผลเสริมกันทำให้เสียแรงดันประสิทธิผลถึง -0.83 V (เทียบเท่า Duty ประมาณ 7%) ที่ u = +20% ปรากฏการณ์เดียวกันนี้อธิบายได้ครบทั้งความเร็วที่ตก -13.1 ถึง -16.9 rad/s ของ LAP ที่ 20 kHz (รูปที่ 4.1c, 4.2f) และสาเหตุที่ LAP ไม่สามารถออกตัวทิศบวกบนทางลาด +35% ในรูปที่ 4.3(c–d) ได้เลยทั้ง 3 รอบ"
    ))
    els.append(make_body_p(
        "3) การหักล้างความเข้าใจคลาดเคลื่อนเรื่อง Coasting และปัจจัยความคลาดเคลื่อนเชิงทดลอง: ผลการเบรก -60% → 0% ในรูปที่ 4.3(a–b) แสดงยอดกระแสเบรก +1.15 A และหยุดนิ่งใน 36.7 ms ยืนยันว่า Cytron MDD20A ในโหมด SM ทำ Active Low-Side Brake อยู่แล้ว จึงไม่ได้ด้อยกว่า LAP ด้านการเบรกเหมือนไดรเวอร์ตระกูล Enable-Coast ทั่วไป ส่วนประเด็นที่ LAP มีความเร็วสูงกว่า SM ประมาณ 10 rad/s ที่ 200 Hz และ 2 kHz (รูปที่ 4.1c, 4.2f) พิสูจน์ได้ว่าเกิดจากการอุ่นตัวของชุดแปรงถ่านและเกียร์ระหว่างรอบทดสอบ (สังเกตได้ว่าที่ u = +100% ซึ่งเป็นไฟตรง 12 V ไม่มีการสวิตช์ LAP ก็ยังเร็วกว่า SM 10 rad/s และกระแสไร้ภาระลดจาก 1.4 A เหลือ 1.0 A) ดังนั้นการเทียบความเร็วตกภายในโหมดเดียวกัน (2 kHz → 20 kHz) จึงเป็นตัวชี้วัดผลของ Dead-Time ที่เที่ยงตรงที่สุด นอกจากนี้ยังพบผลแม่เหล็กตกค้าง (Hall-Core Remanence) ในแกนเฟอร์ไรต์ของ WCS1700 ราว 0.05–0.60 A ใน 20 จาก 43 รอบหลังเกิดกระแสพุ่ง 4–8 A ซึ่งแก้ไขได้ด้วยการหักค่าศูนย์จากช่วงปิดไดรเวอร์ข้างเคียง (สำหรับจุด 440–560 Hz ในรอบแรกของ LAP Exp 1 พบสัญญาณกระโดดชั่วคราว -1.3 A จึงตัดออกและใช้ค่ารอบ 2–3 ที่สะอาดแทน)"
    ))

    # ข้อเสนอแนะ
    els.append(make_heading_p("ข้อเสนอแนะ"))
    els.append(make_list_p("สำหรับไดรเวอร์ Cytron MDD20A ควรเลือกใช้โหมด Sign-Magnitude เป็นโหมดหลักที่ความถี่ 2–20 kHz เพราะได้ทั้งการเบรกแบบ Active Low-Side Brake ความร้อนขณะหยุดเป็นศูนย์ ความละเอียด PWM สูงกว่า 2 เท่า และไม่มีปัญหาความเร็วตกจาก Dead-Time ที่ 20 kHz", "117"))
    els.append(make_list_p("หากจำเป็นต้องใช้โหมด Locked Anti-Phase เพื่อลดจำนวนขาควบคุม ควรเลือกความถี่ในช่วงสมดุล 2–10 kHz (สูงพอจะขจัดความร้อนและแรงสั่นสะเทือนในย่านต่ำกว่า 105 Hz แต่ไม่สูงจนเจอ Dead-Time และ DIR1 Skew ที่ 20 kHz) และควรใช้ขา Enable แบบ Fail-safe เช่นการสลับขา PC6→PWM1 เสมอ เพื่อปิดไดรเวอร์เมื่อหยุดนิ่งนานหรือเมื่อระบบรีเซ็ต", "117"))
    els.append(make_list_p("หากต้องการวัดกระแสกระเพื่อมจริงที่ความถี่ PWM สูงกว่า 325 Hz โดยไม่ถูกตัวกรอง Boxcar 3.073 ms ในเฟิร์มแวร์ลดทอน ควรวัดร่วมกับออสซิลโลสโคปหรือตัวต้านทานชันต์ (Shunt Resistor) ซึ่งยังช่วยหลีกเลี่ยงผลของแม่เหล็กตกค้างในแกนเฟอร์ไรต์ของเซนเซอร์ฮอลล์หลังกระแสพุ่งสูงอีกด้วย", "117"))

    # อ้างอิง
    els.append(make_heading_p("อ้างอิง"))
    els.append(make_body_p(
        "https://www.cytron.io/p-20amp-6v-30v-dc-motor-driver-2-channels (Cytron MDD20A Dual Channel 20A DC Motor Driver Datasheet & User's Manual)",
        before="0", indent=False, jc="thaiDistribute"
    ))
    els.append(make_body_p(
        "https://www.cytron.io/tutorial/difference-between-sign-magnitude-and-locked-anti-phase-pwm (Cytron Sign-Magnitude vs Locked Anti-Phase PWM)",
        before="0", indent=False, jc="thaiDistribute"
    ))

    return els


def update_appendix(body: ET.Element) -> None:
    """Update Appendix Table ผ.1 (PC6/PC7 fail-safe swap) and sections ข. / ค. cleanly."""
    children = list(body)
    for i, ch in enumerate(children):
        if ch.tag != wtag("p"):
            continue
        txt = "".join(t.text or "" for t in ch.findall(f".//{wtag('t')}")).strip()
        if txt.startswith("ตารางที่ ผ.1"):
            # Next sibling should be the table
            if i + 1 < len(children) and children[i + 1].tag == wtag("tbl"):
                tbl = children[i + 1]
                rows = tbl.findall(wtag("tr"))
                for tr in rows[1:]:
                    cells = tr.findall(wtag("tc"))
                    if len(cells) >= 4:
                        pin_txt = "".join(t.text or "" for t in cells[1].findall(f".//{wtag('t')}")).strip()
                        if pin_txt == "PC6":
                            # Replace 4th cell (LAP column)
                            tc = cells[3]
                            for p_old in list(tc.findall(wtag("p"))):
                                tc.remove(p_old)
                            p_new = ET.SubElement(tc, wtag("p"))
                            ppr = ET.SubElement(p_new, wtag("pPr"))
                            rf.set_spacing(ppr, before="0", after="0", line="240")
                            rf.set_jc(ppr, "left")
                            append_rich_text(
                                p_new,
                                "ต่อเข้าขา PWM1 ของ MDD20A (Fail-safe Enable: PWM Range < 0 = HIGH, 0 = LOW Brake)",
                                bold=False, sz="28"
                            )
                        elif pin_txt == "PC7":
                            tc = cells[3]
                            for p_old in list(tc.findall(wtag("p"))):
                                tc.remove(p_old)
                            p_new = ET.SubElement(tc, wtag("p"))
                            ppr = ET.SubElement(p_new, wtag("pPr"))
                            rf.set_spacing(ppr, before="0", after="0", line="240")
                            rf.set_jc(ppr, "left")
                            append_rich_text(
                                p_new,
                                "ต่อเข้าขา DIR1 ของ MDD20A (สัญญาณ PWM; Duty 50% = หยุด, 0% = +100%, 100% = -100%)",
                                bold=False, sz="28"
                            )
        elif txt.startswith("ไฟล์ MotorXploer.slx"):
            # Refresh paragraph ข. to mention MotorXploer_dcmotorlab.slx new modes & 1 Hz sliders
            p_new = make_body_p(
                "ไฟล์ MotorXploer_dcmotorlab.slx ใช้ Solver แบบ Fixed-step discrete (1 kHz) แบ่งเป็นกรอบสีฟ้า (Output to Nucleo) สำหรับส่ง PWM Range (±65535) และ Motor Frequency ไปยังไทเมอร์ TIM8_CH2 และกรอบสีเขียว (Input from Nucleo) สำหรับรับ Motor Angular Velocity, ค่าดิบ ADC (PA0, PA1) และค่า echo เพื่อบันทึกใน Data Inspector โดยได้เพิ่มเติมบล็อก Experiment Scheduler รองรับทั้งโหมด SM (Mode 6, 8, 9, 10) และโหมด LAP แบบ Fail-safe พร้อมช่วง Pre-load ล่วงหน้า (Mode 11, 16, 18, 19, 20) รวมถึงแถบเลื่อน Motor Frequency แบบปรับละเอียดทีละ 1 Hz (Linear 5–200 Hz, Log 5–20k Hz และช่องกรอกตัวเลข)"
            )
            idx = list(body).index(ch)
            body.remove(ch)
            body.insert(idx, p_new)
        elif txt.startswith("โค้ด MATLAB ที่เขียนเพิ่มเติมในไฟล์ lab2_1_analysis_template.m"):
            p_new = make_body_p(
                "โค้ด MATLAB ที่เขียนเพิ่มเติมประกอบด้วย 1) สคริปต์ควบคุมการทดสอบอัตโนมัติ (run_lap_sm_experiments.m) แบบ Non-blocking Timer ที่สั่งรันและส่งออกข้อมูลจาก Data Inspector พร้อมบันทึก Diagnostics และรองรับการรันต่อเมื่อหยุดกลางคัน 2) สคริปต์วิเคราะห์และสร้างกราฟเปรียบเทียบ SM กับ LAP (analyze_lap_vs_sm.m) ที่ตรวจสอบคุณภาพข้อมูลทั้ง 43 รอบ ทำ Local OFF-Gap Zeroing เพื่อขจัด Hall-Core Remanence ถอดอัตราขยายตัวกรอง Boxcar 3.073 ms วิเคราะห์ Coherent FFT เหนือ 1 kHz และสร้างกราฟ 300 dpi พร้อมตารางสรุป CSV และ 3) สคริปต์วิเคราะห์มอเตอร์ FFT และ Low-Pass Filter สำหรับการทดลองอื่น ๆ ใน Lab 2.1"
            )
            idx = list(body).index(ch)
            body.remove(ch)
            body.insert(idx, p_new)


def main() -> None:
    figs = [
        ("exp4_fig01.png", FIG_DIR / "fig_01_exp1_freq_sweep.png"),
        ("exp4_fig02.png", FIG_DIR / "fig_02_exp2_duty_sweep.png"),
        ("exp4_fig03.png", FIG_DIR / "fig_03_exp3_dynamics.png"),
        ("exp4_fig04.png", FIG_DIR / "fig_04_exp4_1hz_sweep.png"),
    ]
    for _, fp in figs:
        assert fp.exists(), f"Missing figure: {fp}"

    if not BACKUP_PATH.exists():
        shutil.copy2(DOCX_PATH, BACKUP_PATH)
        print(f"Saved clean backup: {BACKUP_PATH}")

    with tempfile.TemporaryDirectory() as tmpdir_s:
        tmpdir = Path(tmpdir_s)
        extract_dir = tmpdir / "unpacked"
        with zipfile.ZipFile(DOCX_PATH, "r") as zf:
            zf.extractall(extract_dir)

        doc_xml_path = extract_dir / "word" / "document.xml"
        rels_xml_path = extract_dir / "word" / "_rels" / "document.xml.rels"
        media_dir = extract_dir / "word" / "media"
        media_dir.mkdir(parents=True, exist_ok=True)

        # Parse rels and add/replace relationships for our 4 figures
        ET.register_namespace("", REL_NS)
        rels_tree = ET.parse(rels_xml_path)
        rels_root = rels_tree.getroot()

        # Remove any previous exp4_fig*.png rels if re-running
        for rel in list(rels_root):
            tgt = rel.attrib.get("Target", "")
            if tgt.startswith("media/exp4_fig"):
                rels_root.remove(rel)

        existing_ids = set()
        max_rid = 0
        for rel in rels_root:
            rid = rel.attrib.get("Id", "")
            existing_ids.add(rid)
            m = re.match(r"rId(\d+)$", rid)
            if m:
                max_rid = max(max_rid, int(m.group(1)))

        fig_rids: list[tuple[str, int, str, Path]] = []
        for idx, (media_name, src_png) in enumerate(figs, start=1):
            shutil.copy2(src_png, media_dir / media_name)
            max_rid += 1
            rid = f"rId{max_rid}"
            rel_el = ET.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
            rel_el.attrib["Id"] = rid
            rel_el.attrib["Type"] = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
            rel_el.attrib["Target"] = f"media/{media_name}"
            fig_rids.append((rid, 9000 + idx, f"Exp4_Figure_{idx}", src_png))

        rels_bytes = ET.tostring(rels_root, encoding="utf-8", xml_declaration=False)
        rels_xml_path.write_text('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + rels_bytes.decode("utf-8"), encoding="utf-8")

        # Parse document.xml preserving namespaces
        doc_root, ns_map = rf.parse_xml_preserving_ns(doc_xml_path)
        # Ensure drawingML namespaces are registered cleanly (avoid ns0:)
        extra_ns = {"wp": WP_NS, "a": A_NS, "pic": PIC_NS, "r": R_NS, "m": M_NS, "w": W_NS}
        for pfx, uri in extra_ns.items():
            ns_map.setdefault(pfx, uri)
            ET.register_namespace(pfx, uri)

        body = doc_root.find(wtag("body"))
        assert body is not None

        # Locate exact start ("การทดลองที่ 4 ...") and end (right before "การทดลองที่ 5 ...")
        children = list(body)
        start_idx = None
        end_idx = None
        for i, ch in enumerate(children):
            if ch.tag == wtag("p"):
                txt = "".join(t.text or "" for t in ch.findall(f".//{wtag('t')}")).strip()
                if txt.startswith("การทดลองที่ 4 "):
                    start_idx = i
                elif start_idx is not None and txt.startswith("การทดลองที่ 5 "):
                    end_idx = i
                    break

        assert start_idx is not None and end_idx is not None, f"Could not locate Exp 4 range: {start_idx}, {end_idx}"
        print(f"Replacing Experiment 4 elements [{start_idx}..{end_idx - 1}] ({end_idx - start_idx} elements)")

        for ch in children[start_idx:end_idx]:
            body.remove(ch)

        new_els = build_exp4_elements(fig_rids)
        for offset, el in enumerate(new_els):
            body.insert(start_idx + offset, el)

        update_appendix(body)

        rf.write_xml_preserving_ns(doc_root, doc_xml_path, doc_xml_path, ns_map)

        # Repack DOCX cleanly
        out_tmp = tmpdir / "out.docx"
        with zipfile.ZipFile(out_tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for file_path in sorted(extract_dir.rglob("*")):
                if file_path.is_file():
                    zout.write(file_path, file_path.relative_to(extract_dir).as_posix())

        shutil.copy2(out_tmp, DOCX_PATH)
        print(f"Updated {DOCX_PATH} successfully ({len(new_els)} new elements in Exp 4).")


if __name__ == "__main__":
    main()

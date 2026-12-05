#!/usr/bin/env python3
"""Build the unified Group B08 Lab 2 report (Lab 2.1: DC Motor + Lab 2.2: Stepper Motor + Lab 2.3: BLDC Motor).

    python3 build_lab2_report_B08.py [--out FILE] [--author "..."]... [--no-lab23]

With Lab 2.3 (the default) the report goes to Lab2_Report_B08_with_BLDC.docx; --no-lab23 builds the
earlier two-lab report into Lab2_Report_B08.docx.

Works cleanly whether run from:
  - /Users/matthurindo/Desktop/RMX/lab/DCmotorlab/report generation scripts/
  - /Users/matthurindo/Desktop/RMX/lab/lab2/tools/

Architecture:
  - Reuses lab21_docx.py, lab21_layout.py, and build_lab21_report.py verbatim for Lab 2.1
    (guaranteeing zero dropped content or numbering drift in Lab 2.1 body & appendices).
  - Appends Lab 2.2: Stepper Motor (lab22_section.py) seamlessly using the exact same
    TH Sarabun New / <w:cs/> / thaiDistribute / 12 pt Cambria Math OMML / Unit styling.
  - Combines Appendices A and B cleanly into ก.1/ก.2 and ข.1/ข.2.
  - Runs lab21_layout.settle() across the full document to eliminate gaps and verifies
    all strict FRA271 format-gate & 45-page body-budget invariants.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def _resolve_roots():
    """Locate the DCmotorlab and lab2 directories: lab2 inside DCmotorlab (current layout) or side by side."""
    parent = os.path.dirname(HERE)
    grand = os.path.dirname(parent)
    if os.path.basename(parent) == "DCmotorlab":
        dc_root = parent
        nested = os.path.join(parent, "lab2")
        lab2_root = nested if os.path.isdir(nested) else os.path.join(grand, "lab2")
    elif os.path.basename(parent) == "lab2":
        lab2_root = parent
        dc_root = grand if os.path.basename(grand) == "DCmotorlab" else os.path.join(grand, "DCmotorlab")
    else:
        dc_root = "/Users/matthurindo/Desktop/RMX/lab/DCmotorlab"
        lab2_root = os.path.join(dc_root, "lab2")
    return dc_root, lab2_root


DC_ROOT, LAB2_ROOT = _resolve_roots()
DC_SCRIPTS = os.path.join(DC_ROOT, "report generation scripts")
LAB2_TOOLS = os.path.join(LAB2_ROOT, "tools")

for pth in (HERE, DC_SCRIPTS, LAB2_TOOLS):
    if os.path.isdir(pth) and pth not in sys.path:
        sys.path.insert(0, pth)

import build_lab21_report as lab21  # noqa: E402
import lab21_layout  # noqa: E402
from lab21_docx import (  # noqa: E402
    Doc,
    blank,
    h_exp,
    h_lab,
    p,
    rich,
    run,
    write_docx,
)
from build_lab23_report import ocr_check_sentence  # noqa: E402
from lab23_section import (  # noqa: E402
    appendix_refs,
    build_lab23_app_a,
    build_lab23_app_b,
    build_lab23_body,
    lab23_cover_objectives,
    load_lab23_results,
)
from lab22_section import FIG22, TAB22, set_lab22_labels  # noqa: E402
from lab22_section import (  # noqa: E402
    build_lab22_app_a,
    build_lab22_app_b,
    build_lab22_body,
    lab22_cover_objectives,
    load_lab22_results,
)

TEMPLATE = os.path.join(DC_SCRIPTS, "Report+Format.docx")
DEFAULT_OUT = os.path.join(DC_ROOT, "Lab2_Report_B08.docx")
DEFAULT_OUT_23 = os.path.join(DC_ROOT, "Lab2_Report_B08_with_BLDC.docx")
AUTHORS = ["นาย/นางสาว xxx xxx 673405000xx"] * 3

LAB21_COVER_OBJECTIVES = [
    "เพื่อศึกษาหลักการทำงานของ Brushed DC Motor สมการที่ใช้สร้าง Motor Characteristic Curve และวิธีวัดค่าคงที่ของมอเตอร์ ($R$, K_{b}, K_{m}) และ Stall Torque จากมอเตอร์บนชุดทดลอง MotorXplorer",
    "เพื่อแสดงขั้นตอน Signal Conditioning สำหรับการอ่านค่ากระแสไฟฟ้าจาก Hall Current Sensor WCS1700 และประเมินความแม่นยำของการวัด",
    "เพื่อวิเคราะห์ผลของ Duty Cycle และความถี่ PWM ต่อความเร็ว กระแสไฟฟ้า และประสิทธิภาพของมอเตอร์",
    "เพื่ออธิบายหลักการของ H-Bridge และเปรียบเทียบข้อดี-ข้อเสียของการขับแบบ Sign-Magnitude กับ Locked Anti-Phase ผ่าน Motor Driver Cytron MDD20A จากผลการทดลอง",
    "เพื่อวิเคราะห์สัญญาณความเร็วรอบด้วย FFT ออกแบบและสร้าง Low-Pass Filter และตรวจสอบผลของการกรองด้วย Bode Plot",
]


def _extract_lab21_slices(R, cover_p0, authors):
    """Build Lab 2.1 verbatim via build_lab21_report.build and slice into body, App A, and App B."""
    tmp = Doc(lab21.FIG_DIR, float_figures=False)
    lab21.build(tmp, R, cover_p0, authors)

    def _find_idx(substr):
        matches = [i for i, x in enumerate(tmp.el) if substr in x]
        if len(matches) != 1:
            raise RuntimeError(f"Expected 1 match for {substr!r} in Lab 2.1, found {len(matches)}")
        return matches[0]

    i_lab21 = _find_idx("LAB 2.1: DC Motor")
    i_app_a = _find_idx("ภาคผนวก ก โปรแกรม Simulink และการควบคุมในแต่ละโหมด")
    i_app_b = _find_idx("ภาคผนวก ข การตรวจสอบความสมเหตุสมผลของข้อมูล การทำซ้ำ และรูปเพิ่มเติม")

    return {
        "body": tmp.el[i_lab21:i_app_a],
        "app_a": tmp.el[i_app_a + 1:i_app_b],
        "app_b": tmp.el[i_app_b + 1:],
        "images": list(tmp.images),
        "new_nums": list(tmp.new_nums),
        "next_num": tmp._next_num,
        "body_fig_n": len(lab21.FIG_ORDER),
        "body_tab_n": 3,
        "body_eq_n": len(lab21.EQ),
        "app_a_fig_n": 3,
        "app_a_tab_n": 2,
        "app_b_fig_n": 8,
        "app_b_tab_n": 3,
    }


def build_unified(cover_p0, R21, S22, authors, float_figures=False, R23=None):
    slices = _extract_lab21_slices(R21, cover_p0, authors)
    # Lab 2.2 numbers its figures, tables and equations after Lab 2.1's actual counts
    set_lab22_labels(slices["body_fig_n"], slices["body_tab_n"], slices["body_eq_n"],
                     slices["app_a_fig_n"], slices["app_a_tab_n"], slices["app_b_fig_n"], slices["app_b_tab_n"])
    doc = Doc(lab21.FIG_DIR, float_figures=float_figures)

    # Carry over Lab 2.1 image registrations & list IDs so all IDs remain strictly disjoint.
    doc.images.extend(slices["images"])
    doc.new_nums.extend(slices["new_nums"])
    doc._next_num = slices["next_num"]

    # ------------------------------------------------------------------ Unified Group B08 Cover
    doc.add(cover_p0, blank())
    title = ("LAB 2: Actuators (Lab 2.1: DC Motor, Lab 2.2: Stepper Motor และ Lab 2.3: Brushless DC Motor) — กลุ่ม B08" if R23 else
             "LAB 2: Actuators (Lab 2.1: DC Motor และ Lab 2.2: Stepper Motor) — กลุ่ม B08")
    doc.add(p(run(title, bold=True), jc="left"))
    doc.add(p(run("Name", bold=True), before=240, jc="left"))
    for a in authors:
        doc.add(p(run(a), jc="left", num_id=Doc.BULLET))
    doc.add(p(run("Objectives", bold=True), before=240, jc="left"))
    all_objectives = (
        LAB21_COVER_OBJECTIVES
        + lab22_cover_objectives()
        + (lab23_cover_objectives() if R23 else [])
        + ["เพื่อออกแบบการทดลองตามหลักวิทยาศาสตร์ มีการทำซ้ำ และตรวจสอบผลกับทฤษฎีและ Datasheet ของอุปกรณ์"]
    )
    for t in all_objectives:
        doc.add(p(rich(t), num_id=Doc.BULLET))

    # ------------------------------------------------------------------ Part 1: LAB 2.1 DC Motor
    doc.el.extend(slices["body"])

    # ------------------------------------------------------------------ Part 2: LAB 2.2 Stepper Motor
    doc.prefix = ""
    doc.fig_n = slices["body_fig_n"]
    doc.tab_n = slices["body_tab_n"]
    doc.eq_n = slices["body_eq_n"]
    build_lab22_body(doc, S22, LAB2_ROOT)

    # ------------------------------------------------------------------ Part 3: LAB 2.3 BLDC Motor
    refs23 = None
    if R23:
        # Lab 2.3's appendix items follow Lab 2.2's: the next table after TAB22["code_step"] in ก and
        # the next figures after FIG22["diag_step"] in ข (the appendix builders assert this)
        a_pre, a_n = TAB22["code_step"].rsplit(".", 1)
        b_pre, b_n = FIG22["diag_step"].rsplit(".", 1)
        c_pre, c_n = TAB22["r45_full48"].rsplit(".", 1)          # last table of Lab 2.2 in appendix ข
        refs23 = appendix_refs(f"{a_pre}.{int(a_n) + 1}", f"{b_pre}.{int(b_n) + 1}", f"{c_pre}.{int(c_n) + 1}")
        build_lab23_body(doc, R23, refs23)

    # ------------------------------------------------------------------ Unified Appendix A
    doc.add(h_lab("ภาคผนวก ก โปรแกรม Simulink และการควบคุมในแต่ละโหมด", page_break=True))
    doc.add(h_exp("ก.1 ระบบควบคุม DC Motor (Lab 2.1)"))
    doc.el.extend(slices["app_a"])

    doc.prefix = "ก."
    doc.fig_n = slices["app_a_fig_n"]
    doc.tab_n = slices["app_a_tab_n"]
    build_lab22_app_a(doc, S22, LAB2_ROOT)
    if R23:
        build_lab23_app_a(doc, R23, refs23)

    # ------------------------------------------------------------------ Unified Appendix B
    doc.add(h_lab("ภาคผนวก ข การตรวจสอบความสมเหตุสมผลของข้อมูล การทำซ้ำ และข้อมูลเพิ่มเติม", page_break=True))
    doc.add(h_exp("ข.1 การตรวจสอบข้อมูลและข้อมูลเพิ่มเติมของ DC Motor (Lab 2.1)"))
    doc.el.extend(slices["app_b"])

    doc.prefix = "ข."
    doc.fig_n = slices["app_b_fig_n"]
    doc.tab_n = slices["app_b_tab_n"]
    build_lab22_app_b(doc, S22, LAB2_ROOT)
    if R23:
        build_lab23_app_b(doc, R23, refs23, ocr_check=ocr_check_sentence())

    return doc


LEFTOVER_RE = re.compile(r"TODO|TBD|XXX|xxx|\bnan\b|\bNaN\b|\bNone\b|\{[a-z_]+\}")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}


def inspect_layout(xml):
    """Run lab21_layout over the unified XML and report exact body vs appendix page counts."""
    if not lab21_layout.available():
        print("  layout: Pillow or TH Sarabun New fonts unavailable; skipping page estimate")
        return None
    bl = lab21_layout.blocks(xml)
    page, y = 1, 0.0
    gaps, marks = [], []
    for i, b in enumerate(bl):
        if b["brk"] and y > 0:
            gaps.append((page, lab21_layout.PAGE_H - y, "page break"))
            page += 1
            y = 0.0
        j, need = i, 0.0
        while j < len(bl) and bl[j]["keep"] and j + 1 < len(bl):
            need += bl[j]["h"]
            j += 1
        last = bl[j] if j < len(bl) else None
        if last is not None and j > i:
            need += min(last["h"], 2 * last.get("lp", last["h"])) if last["kind"] == "para" else last["h"]
            if y + need > lab21_layout.PAGE_H and y > 0:
                gaps.append((page, lab21_layout.PAGE_H - y, b["label"]))
                page += 1
                y = 0.0
        if re.match(r"(การทดลองที่ \d|ภาคผนวก|LAB 2\.\d|[กข]\.\d )", b["label"]):
            marks.append((page, round(y / lab21_layout.PAGE_H, 2), b["label"][:44]))
        if b["kind"] == "para" and not b["keep"]:
            lines, lp = b["lines"], b["lp"]
            y += b["before"] if y > 0 else 0.0
            while lines > 0:
                fit = int((lab21_layout.PAGE_H - y) // lp)
                if fit >= lines:
                    y += lines * lp
                    lines = 0
                else:
                    if fit >= 2 and lines - fit >= 2:
                        lines -= fit
                    elif fit >= 3 and lines - fit == 1:
                        lines -= fit - 1
                    page += 1
                    y = 0.0
            y += b["after"]
        else:
            if y + b["h"] > lab21_layout.PAGE_H and y > 0:
                gaps.append((page, lab21_layout.PAGE_H - y, b["label"]))
                page += 1
                y = 0.0
            y += b["h"]

    p_l21 = next((m[0] for m in marks if m[2].startswith("LAB 2.1")), None)
    p_l22 = next((m[0] for m in marks if m[2].startswith("LAB 2.2")), None)
    p_l23 = next((m[0] for m in marks if m[2].startswith("LAB 2.3")), None)
    p_apa = next((m[0] for m in marks if m[2].startswith("ภาคผนวก ก")), None)
    p_apb = next((m[0] for m in marks if m[2].startswith("ภาคผนวก ข")), None)

    print(f"Estimated total pages: {page} (last page {y / lab21_layout.PAGE_H:.0%} full)")
    for pg, frac, lbl in marks:
        print(f"  page {pg:2d} at {100 * frac:3.0f}%  {lbl}")
    if p_l21 and p_l22 and p_apa:
        l21_pp = p_l22 - p_l21
        l22_pp = (p_l23 or p_apa) - p_l22
        body_pp = p_apa - p_l21
        extra = f", Lab 2.3 body={p_apa - p_l23}" if p_l23 else f" (margin for Lab 2.3 = {45 - body_pp} pp)"
        print(f"  Page budget breakdown: Cover={p_l21 - 1}, Lab 2.1 body={l21_pp}, Lab 2.2 body={l22_pp}{extra}, "
              f"COMBINED BODY={body_pp} / 45 max")
    inner_gaps = [g for g in gaps if g[2] != "page break" and g[1] > 30]
    big_body_gaps = [g for g in inner_gaps if p_apa is None or g[0] < p_apa]
    print(f"  Inner gaps >30 pt: {len(inner_gaps)} total ({len(big_body_gaps)} in body), "
          f"sum = {sum(g[1] for g in inner_gaps) / lab21_layout.PAGE_H:.2f} pages")
    for g in big_body_gaps:
        if g[1] > 120:
            print(f"    body gap p.{g[0]:2d}: {g[1]:5.0f} pt ({100 * g[1] / lab21_layout.PAGE_H:2.0f}%) before {g[2]}")
    return {
        "total_pages": page,
        "lab21_start": p_l21,
        "lab22_start": p_l22,
        "app_a_start": p_apa,
        "app_b_start": p_apb,
        "body_pages": (p_apa - p_l21) if (p_l21 and p_apa) else None,
        "lab21_pages": (p_l22 - p_l21) if (p_l21 and p_l22) else None,
        "lab22_pages": ((p_l23 or p_apa) - p_l22) if (p_l22 and p_apa) else None,
        "lab23_pages": (p_apa - p_l23) if (p_l23 and p_apa) else None,
    }


def verify_unified_docx(path, doc):
    errors = []
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
        doc_xml = zf.read("word/document.xml").decode("utf-8")
        num_xml = zf.read("word/numbering.xml").decode("utf-8")
        ftr_xml = zf.read("word/footer1.xml").decode("utf-8")
        rels_xml = zf.read("word/_rels/document.xml.rels").decode("utf-8")

    # 1. XML well-formedness
    root = ET.fromstring(doc_xml.encode("utf-8"))
    ET.fromstring(num_xml.encode("utf-8"))
    ET.fromstring(ftr_xml.encode("utf-8"))
    ET.fromstring(rels_xml.encode("utf-8"))

    # 2. numbering.xml schema order: every <w:num> before <w:numIdMacAtCleanup>
    if "<w:numIdMacAtCleanup" in num_xml:
        last_num = num_xml.rfind("</w:num>")
        cleanup_pos = num_xml.find("<w:numIdMacAtCleanup")
        if last_num > cleanup_pos:
            errors.append("numbering.xml has <w:num> after <w:numIdMacAtCleanup>")

    # 3. Footer page number: TH Sarabun New 14 pt (sz=28)
    if 'w:val="28"' not in ftr_xml or "TH Sarabun New" not in ftr_xml:
        errors.append("footer1.xml missing TH Sarabun New 14 pt page number")

    # 4. Page setup: A4 Moderate margins
    sect = root.find(".//w:body/w:sectPr", NS)
    pg_mar = sect.find("w:pgMar", NS)
    mar_got = {k.split("}")[-1]: v for k, v in pg_mar.attrib.items()}
    for k, exp in (("top", "1440"), ("bottom", "1440"), ("left", "1080"), ("right", "1080")):
        if mar_got.get(k) != exp:
            errors.append(f"pgMar {k}={mar_got.get(k)} != {exp}")

    # 5. Text checks: no B16, no leftover placeholders, no raw '_' in main body prose/tables
    all_text = " ".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", doc_xml))
    if "B16" in all_text:
        errors.append("Found forbidden 'B16' in document text!")
    if "B08" not in all_text:
        errors.append("Group ID 'B08' missing from document text!")
    placeholder = "นาย/นางสาว xxx xxx 673405000xx"
    if placeholder in all_text:
        print("  note: cover uses clean template author placeholders (override via --author)")
    cleaned = all_text.replace(placeholder, "").replace("นาย/นางสาว xxx xxx", "")
    bad_markers = sorted(set(LEFTOVER_RE.findall(cleaned)))
    if bad_markers:
        errors.append(f"Leftover markers in text: {bad_markers}")

    # Check raw underscores in BODY (all elements before ภาคผนวก ก)
    # Allow only verbatim STM32 peripheral pin token TIM8_CH2 inside untouched Lab 2.1 body; strictly 0 in Lab 2.2 body!
    body_el = root.find("w:body", NS)
    children = list(body_el)
    body_underscores = []
    in_appendix = False
    in_lab22 = False
    for ch in children[1:]:
        if ch.tag == f"{{{W_NS}}}sectPr":
            continue
        ch_txt = "".join(t.text or "" for t in ch.findall(".//w:t", NS))
        if ch_txt.startswith("LAB 2.2"):
            in_lab22 = True
        if ch_txt.startswith("ภาคผนวก ก"):
            in_appendix = True
        if in_appendix:
            continue
        for p_el in ([ch] if ch.tag == f"{{{W_NS}}}p" else ch.findall(".//w:p", NS)):
            ptxt = "".join(t.text or "" for r in p_el.findall("w:r", NS) for t in r.findall("w:t", NS))
            chk = ptxt if in_lab22 else re.sub(r"\bTIM\d+_CH\d+\b", "", ptxt)
            if "_" in chk and "http://" not in chk and "https://" not in chk:
                body_underscores.append(ptxt[:100])
    if body_underscores:
        errors.append(f"Found {len(body_underscores)} raw '_' in main body prose/tables: {body_underscores[:5]}")

    # 6. Check every non-OMML text run has <w:cs/> and TH Sarabun New (excluding template cover logo p0)
    missing_cs = 0
    bad_fonts = set()
    for ch in children[1:]:  # skip cover_p0 template logo paragraph
        for p_el in ([ch] if ch.tag == f"{{{W_NS}}}p" else ch.findall(".//w:p", NS)):
            for r in p_el.findall("w:r", NS):
                ts = r.findall("w:t", NS)
                if not ts:
                    continue
                rpr_el = r.find("w:rPr", NS)
                if rpr_el is None or rpr_el.find("w:cs", NS) is None:
                    missing_cs += 1
                rf = rpr_el.find("w:rFonts", NS) if rpr_el is not None else None
                if rf is not None:
                    for attr in ("ascii", "hAnsi", "cs"):
                        v = rf.get(f"{{{W_NS}}}{attr}")
                        if v and v != "TH Sarabun New":
                            bad_fonts.add(v)
    if missing_cs:
        errors.append(f"{missing_cs} text runs missing <w:cs/>")
    if bad_fonts:
        errors.append(f"Non-TH-Sarabun-New text fonts found: {sorted(bad_fonts)}")

    # 7. Check every OMML math run is Cambria Math 12 pt (sz=24)
    bad_math = 0
    for mr in root.findall(".//m:oMath//m:r", NS):
        wrpr = mr.find("w:rPr", NS)
        rf = wrpr.find("w:rFonts", NS) if wrpr is not None else None
        sz = wrpr.find("w:sz", NS) if wrpr is not None else None
        if rf is None or sz is None or rf.get(f"{{{W_NS}}}ascii") != "Cambria Math" or sz.get(f"{{{W_NS}}}val") != "24":
            bad_math += 1
    if bad_math:
        errors.append(f"{bad_math} OMML math runs not Cambria Math 12 pt")

    # 8. Images & relationships
    rids = set(re.findall(r'r:embed="([^"]+)"', doc_xml))
    missing_media = [m for _, _, m in doc.images if f"word/media/{m}" not in names]
    expected_rids = {f"rIdFig{i + 1}" for i in range(len(doc.images))}
    if missing_media or not expected_rids <= rids:
        errors.append(f"Image mismatch: missing_media={missing_media}, missing_rids={expected_rids - rids}")

    n_tbl = len(re.findall(r"<w:tbl>", doc_xml))
    n_eq = len(re.findall(r"<m:oMath>", doc_xml))
    print(f"{os.path.basename(path)}: {len(all_text):,} chars, {len(doc.images)} figures, {n_tbl} tables, {n_eq} equations")
    layout_info = inspect_layout(doc_xml)
    limit = 45 if layout_info and layout_info.get("lab23_pages") else 36     # 45 for all three labs (manual p. 1)
    if layout_info and layout_info["body_pages"] is not None and layout_info["body_pages"] > limit:
        errors.append(f"Combined body pages = {layout_info['body_pages']} exceeds the {limit}-page budget!")

    if errors:
        print("SELF-CHECK FAILED:")
        for e in errors:
            print("  -", e)
        return False, layout_info
    print("SELF-CHECK PASSED: 0 errors (zero B16, zero body '_', valid numbering.xml, <w:cs/> & TH Sarabun New everywhere, 12 pt Cambria Math OMML, 14 pt footer).")
    return True, layout_info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the unified Group B08 Lab 2 report (Lab 2.1 + Lab 2.2 + Lab 2.3).")
    ap.add_argument("--out", default=None, help="default: Lab2_Report_B08_with_BLDC.docx, or Lab2_Report_B08.docx with --no-lab23")
    ap.add_argument("--no-lab23", action="store_true", help="leave out Lab 2.3 (the earlier two-lab report)")
    ap.add_argument("--template", default=TEMPLATE)
    ap.add_argument("--author", action="append", help='cover line, e.g. --author "นาย ก ข 67340500001" (repeatable)')
    ap.add_argument("--no-settle", action="store_true", help="leave figures/tables where inserted without settle()")
    ap.add_argument("--float-figures", action="store_true", help="experimental floating figure frames")
    args = ap.parse_args(argv)

    R21 = lab21.load_results()
    S22 = load_lab22_results(LAB2_ROOT)
    R23 = None if args.no_lab23 else load_lab23_results()
    if args.out is None:
        args.out = DEFAULT_OUT if args.no_lab23 else DEFAULT_OUT_23

    def make(p0):
        doc = build_unified(p0, R21, S22, args.author or AUTHORS, args.float_figures, R23)
        if not args.no_settle:
            for note in doc.settle():
                print(note)
        return doc

    doc = write_docx(args.template, args.out, make)
    ok, _ = verify_unified_docx(args.out, doc)
    print("written:", args.out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Build the Lab 2.3 (Brushless DC motor) report of Group B08 on its own (.docx).

    python3 build_lab23_report.py [--out FILE] [--author "..."]...

Same template, typography and checks as the Lab 2.1 and Lab 2.2 reports. The body and the appendix
subsections come from lab23_section.py; the combined three-lab report (build_lab2_report_B08.py)
uses the same functions. Numbers: Figures/lab23_report/lab23_results.json. Figures: the oscilloscope
screenshots in Bocchi/.
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lab21_layout  # noqa: E402
from lab21_docx import Doc, blank, h_lab, p, rich, run, write_docx  # noqa: E402
from lab23_section import (  # noqa: E402
    appendix_refs,
    build_lab23_app_a,
    build_lab23_app_b,
    build_lab23_body,
    lab23_cover_objectives,
    load_lab23_results,
)

DC_ROOT = os.path.dirname(HERE)
TEMPLATE = os.path.join(HERE, "Report+Format.docx")
DEFAULT_OUT = os.path.join(DC_ROOT, "Lab2_3_BLDC_Motor_Report_B08.docx")
FIG_DIR = os.path.join(DC_ROOT, "Figures", "lab23_report")
AUTHORS = ["นาย/นางสาว xxx xxx 673405000xx"] * 3
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}
LEFTOVER_RE = re.compile(r"TODO|TBD|XXX|\bnan\b|\bNaN\b|\bNone\b|\{[a-z_]+\}")


def ocr_check_sentence():
    import json
    path = os.path.join(FIG_DIR, "lab23_readouts_checked.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        c = json.load(fh)
    return (f"(6) ค่าบนจอที่โปรแกรมอ่านด้วย OCR ถูกตรวจซ้ำด้วยการอ่านจากภาพโดยตรง 2 ครั้งแยกกัน (ตรงกันเอง {c['agreed_by_two_readers']} จาก {c['n']} ภาพ "
            "ภาพที่เหลือตัดสินด้วยการอ่านครั้งที่ 3) ฐานเวลา, เวลากลางจอ, X1 และ ΔX ตรงกับ OCR ทุกภาพ ส่วนค่า +Duty และ Period ที่ OCR อ่านผิดหรืออ่านไม่ได้ "
            "(เช่น 18.76% ซึ่งที่ถูกคือ 11.76%) ใช้ค่าที่อ่านจากภาพแทน")


def build(cover_p0, R, authors):
    doc = Doc(FIG_DIR)
    doc.add(cover_p0, blank())
    doc.add(p(run("LAB 2: Actuators (Lab 2.3: Brushless DC Motor) — กลุ่ม B08", bold=True), jc="left"))
    doc.add(p(run("Name", bold=True), before=240, jc="left"))
    for a in authors:
        doc.add(p(run(a), jc="left", num_id=Doc.BULLET))
    doc.add(p(run("Objectives", bold=True), before=240, jc="left"))
    for t in lab23_cover_objectives() + ["เพื่อออกแบบการทดลองตามหลักวิทยาศาสตร์ มีการทำซ้ำ และตรวจสอบผลกับทฤษฎีและ Datasheet ของอุปกรณ์"]:
        doc.add(p(rich(t), num_id=Doc.BULLET))
    refs = appendix_refs("ตารางที่ ก.1", "รูปที่ ข.1", "ตารางที่ ข.1")
    build_lab23_body(doc, R, refs)
    doc.add(h_lab("ภาคผนวก ก ระบบควบคุม BLDC Motor", page_break=True))
    doc.prefix, doc.fig_n, doc.tab_n = "ก.", 0, 0
    build_lab23_app_a(doc, R, refs, heading="ก.1 เฟิร์มแวร์ BLDC Explorer และโปรแกรมวิเคราะห์ภาพหน้าจอ")
    doc.add(h_lab("ภาคผนวก ข ข้อมูลทุกครั้งที่บันทึกและการตรวจสอบความสมเหตุสมผล", page_break=True))
    doc.prefix, doc.fig_n, doc.tab_n = "ข.", 0, 0
    build_lab23_app_b(doc, R, refs, heading="ข.1 ข้อมูลทุกครั้งที่บันทึกและการตรวจสอบ", ocr_check=ocr_check_sentence())
    return doc


def check(path, doc):
    """Format checks of the lab manual (p. 1) on the written file; returns a list of problems."""
    errors = []
    with zipfile.ZipFile(path) as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8")
        for part in ("word/numbering.xml", "word/footer1.xml", "word/_rels/document.xml.rels"):
            ET.fromstring(zf.read(part))
        names = set(zf.namelist())
    root = ET.fromstring(doc_xml.encode("utf-8"))
    text = " ".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", doc_xml))
    bad = sorted(set(LEFTOVER_RE.findall(text.replace("xxx xxx 673405000xx", ""))))
    if bad:
        errors.append(f"leftover markers: {bad}")
    missing_cs, fonts, underscores, in_app = 0, set(), [], False
    for ch in list(root.find("w:body", NS))[1:]:
        t = "".join(x.text or "" for x in ch.findall(".//w:t", NS))
        if t.startswith("ภาคผนวก"):
            in_app = True
        for pe in ([ch] if ch.tag == f"{{{W_NS}}}p" else ch.findall(".//w:p", NS)):
            for r in pe.findall("w:r", NS):
                if not r.findall("w:t", NS):
                    continue
                rp = r.find("w:rPr", NS)
                if rp is None or rp.find("w:cs", NS) is None:
                    missing_cs += 1
                rf = rp.find("w:rFonts", NS) if rp is not None else None
                if rf is not None:
                    fonts.update(v for k, v in rf.attrib.items() if v != "TH Sarabun New")
            pt = "".join(x.text or "" for x in pe.findall(".//w:r/w:t", NS))
            if not in_app and "_" in pt and "http" not in pt:
                underscores.append(pt[:80])
    if missing_cs:
        errors.append(f"{missing_cs} runs without <w:cs/>")
    if fonts:
        errors.append(f"fonts other than TH Sarabun New: {sorted(fonts)}")
    if underscores:
        errors.append(f"raw '_' in body text: {underscores[:4]}")
    for mr in root.findall(".//m:oMath//m:r", NS):
        sz = mr.find("w:rPr/w:sz", NS)
        if sz is None or sz.get(f"{{{W_NS}}}val") != "24":
            errors.append("equation run not 12 pt")
            break
    missing = [m for _, _, m in doc.images if f"word/media/{m}" not in names]
    if missing:
        errors.append(f"missing media {missing}")
    print(f"{os.path.basename(path)}: {len(text):,} characters, {len(doc.images)} images, "
          f"{len(re.findall(r'<w:tbl>', doc_xml))} tables, {len(re.findall(r'<m:oMath>', doc_xml))} equations")
    if lab21_layout.available():
        bl = lab21_layout.blocks(doc_xml)
        page, y, gaps, marks = lab21_layout.layout(bl)
        print(f"estimated pages: {page}")
        for m in marks:
            print("  ", m)
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the Lab 2.3 BLDC motor report (.docx).")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--template", default=TEMPLATE)
    ap.add_argument("--author", action="append")
    ap.add_argument("--no-settle", action="store_true")
    args = ap.parse_args(argv)
    R = load_lab23_results()

    def make(p0):
        doc = build(p0, R, args.author or AUTHORS)
        if not args.no_settle:
            for note in doc.settle():
                print(note)
        return doc

    doc = write_docx(args.template, args.out, make)
    errors = check(args.out, doc)
    for e in errors:
        print("CHECK:", e)
    print("written:", args.out)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

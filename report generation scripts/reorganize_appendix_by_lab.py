#!/usr/bin/env python3
"""Regroup the appendix of the three-lab B08 report by lab, like the Lab 2.1 example report.

    python3 reorganize_appendix_by_lab.py IN.docx OUT.docx

IN is a report as the builders make it: ภาคผนวก ก (programs: ก.1 Lab 2.1, ก.2 Lab 2.2, ก.3 Lab 2.3)
and ภาคผนวก ข (data checks: ข.1, ข.2, ข.3). OUT has one appendix per lab:

    ภาคผนวก ก  Lab 2.1   ก.1 = old ก.1,  ก.2 = old ข.1
    ภาคผนวก ข  Lab 2.2   ข.1 = old ก.2,  ข.2 = old ข.2
    ภาคผนวก ค  Lab 2.3   ค.1 = old ก.3,  ค.2 = old ข.3

Figures and tables are renumbered within each appendix (in the order they appear) and every reference
to them, to the sections and to the appendices, in the body and the appendix, is rewritten. Labels are
plain text in the .docx (no fields), Lab 2.1 writes them with a zero-width joiner after the dot
(ข.‍3); that form is kept. Run it last, after build_lab2_report_B08.py / splice_lab23_into_report.py,
on a report that still has the old two-appendix layout.
"""
import re
import sys
import zipfile
from copy import deepcopy

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
Q = lambda tag: "{%s}%s" % (W, tag)  # noqa: E731

OLD_HEADS = {
    "A": "ภาคผนวก ก โปรแกรม Simulink และการควบคุมในแต่ละโหมด",
    "A1": "ก.1 ระบบควบคุม DC Motor (Lab 2.1)",
    "A2": "ก.2 ระบบควบคุม Stepper Motor (Lab 2.2)",
    "A3": "ก.3 ระบบควบคุม BLDC Motor (Lab 2.3)",
    "B": "ภาคผนวก ข การตรวจสอบความสมเหตุสมผลของข้อมูล การทำซ้ำ และข้อมูลเพิ่มเติม",
    "B1": "ข.1 การตรวจสอบข้อมูลและข้อมูลเพิ่มเติมของ DC Motor (Lab 2.1)",
    "B2": "ข.2 การตรวจสอบความสมเหตุสมผลของข้อมูลและข้อมูลเพิ่มเติมของ Stepper Motor (Lab 2.2)",
    "B3": "ข.3 ข้อมูลทุกการบันทึกและการตรวจสอบความสมเหตุสมผลของ Lab 2.3",
}
NEW_APPX = {
    "ก": "ภาคผนวก ก โปรแกรมและข้อมูลเพิ่มเติมของการทดลอง Lab 2.1 DC Motor",
    "ข": "ภาคผนวก ข โปรแกรมและข้อมูลเพิ่มเติมของการทดลอง Lab 2.2 Stepper Motor",
    "ค": "ภาคผนวก ค โปรแกรมและข้อมูลเพิ่มเติมของการทดลอง Lab 2.3 Brushless DC Motor",
}
# old section -> (new section label, new heading text)
NEW_SECT = {
    "A1": ("ก.1", "ก.1 ระบบควบคุม DC Motor"),
    "B1": ("ก.2", "ก.2 การตรวจสอบข้อมูลและข้อมูลเพิ่มเติม"),
    "A2": ("ข.1", "ข.1 ระบบควบคุม Stepper Motor"),
    "B2": ("ข.2", "ข.2 การตรวจสอบความสมเหตุสมผลของข้อมูลและข้อมูลเพิ่มเติม"),
    "A3": ("ค.1", "ค.1 ระบบควบคุม BLDC Motor"),
    "B3": ("ค.2", "ค.2 ข้อมูลทุกการบันทึกและการตรวจสอบความสมเหตุสมผล"),
}
NEW_ORDER = [("ก", ["A1", "B1"]), ("ข", ["A2", "B2"]), ("ค", ["A3", "B3"])]

ZW = "‍"
LABEL = re.compile(r"([กขค])\.(‍?)(\d+)")
BARE_APPX = re.compile(r"ภาคผนวก ([กขค])(?![\.\d‍])")
KEYWORDS = {"รูปที่": "fig", "ตารางที่": "tab", "ภาคผนวก": "sec"}


def ptext(p):
    return "".join(t.text or "" for t in p.iter(Q("t"), "{%s}t" % M))


def is_caption(p):
    """Captions start with a bold 14 pt run ("รูปที่ ก.1" / "ตารางที่ ก.1"); body text is 16 pt regular."""
    r = next((r for r in p.iter(Q("r")) if r.find(Q("t")) is not None and (r.find(Q("t")).text or "").strip()), None)
    rpr = r.find(Q("rPr")) if r is not None else None
    if rpr is None or rpr.find(Q("b")) is None:
        return False
    sz = rpr.find(Q("sz"))
    return sz is not None and sz.get(Q("val")) == "28"


def set_text(p, text):
    ts = list(p.iter(Q("t")))
    ts[0].text = text
    for t in ts[1:]:
        t.text = ""


def kind_at(text, pos):
    best, kind = -1, None
    for kw, k in KEYWORDS.items():
        i = text.rfind(kw, 0, pos)
        if i > best:
            best, kind = i, k
    if best < 0 or pos - best > 70:
        raise RuntimeError(f"no figure/table/appendix keyword before label in: {text[max(0, pos - 80):pos + 10]!r}")
    return kind


def main(src, dst):
    zin = zipfile.ZipFile(src)
    root = etree.fromstring(zin.read("word/document.xml"))
    body = root.find(Q("body"))
    kids = list(body)

    idx = {}
    for key, head in OLD_HEADS.items():
        hits = [i for i, el in enumerate(kids) if el.tag == Q("p") and ptext(el).strip() == head]
        if len(hits) != 1:
            raise SystemExit(f"{key}: expected the heading {head!r} once, found {len(hits)} "
                             "(already reorganized, or the builder's headings changed?)")
        idx[key] = hits[0]
    order = ["A", "A1", "A2", "A3", "B", "B1", "B2", "B3"]
    assert [idx[k] for k in order] == sorted(idx.values()), "appendix headings out of the expected order"
    end = len(kids) - 1 if kids[-1].tag == Q("sectPr") else len(kids)
    bounds = [idx[k] for k in order] + [end]
    blocks = {k: kids[bounds[n] + 1:bounds[n + 1]] for n, k in enumerate(order)}
    assert not blocks["A"] and not blocks["B"], "content between an appendix title and its first section"

    # ---- new numbers: captions in each old section, in order, numbered within the new appendix
    fig_map, tab_map = {}, {}
    for letter, secs in NEW_ORDER:
        nf = nt = 0
        for s in secs:
            for el in blocks[s]:
                for p in ([el] if el.tag == Q("p") else el.iter(Q("p"))):
                    m = re.match(r"(รูปที่|ตารางที่) ([กข])\.\u200d?(\d+)", ptext(p).strip())
                    if not m or not is_caption(p):
                        continue
                    old = f"{m.group(2)}.{m.group(3)}"
                    if m.group(1) == "รูปที่":
                        nf += 1
                        assert old not in fig_map, f"figure {old} captioned twice"
                        fig_map[old] = f"{letter}.{nf}"
                    else:
                        nt += 1
                        assert old not in tab_map, f"table {old} captioned twice"
                        tab_map[old] = f"{letter}.{nt}"
    sec_map = {OLD_HEADS[k][:3]: v[0] for k, v in NEW_SECT.items()}
    maps = {"fig": fig_map, "tab": tab_map, "sec": sec_map}

    # ---- rewrite every label outside the old headings
    head_els = {kids[i] for i in idx.values()}
    changes = []
    for p in body.iter(Q("p")):
        if p in head_els:
            continue
        full = ptext(p)
        if not LABEL.search(full) and not BARE_APPX.search(full):
            continue
        offs, o = [], 0
        for t in p.iter(Q("t"), "{%s}t" % M):
            offs.append((o, t))
            o += len(t.text or "")
        edits = []  # (start, end, new)
        last_appx = None
        for m in LABEL.finditer(full):
            kind = kind_at(full, m.start())
            old = f"{m.group(1)}.{m.group(3)}"
            if old not in maps[kind]:
                raise RuntimeError(f"no new number for {kind} {old}: {full[:120]!r}")
            new = maps[kind][old]
            last_appx = new[0]
            edits.append((m.start(), m.end(), new[:2] + m.group(2) + new[2:], kind, old))
        for m in BARE_APPX.finditer(full):
            prev = [e for e in edits if e[0] < m.start()]
            if not prev:
                raise RuntimeError(f"bare appendix reference without a label before it: {full[:120]!r}")
            letter = prev[-1][2][0]
            edits.append((m.start(1), m.end(1), letter, "appx", m.group(1)))
        for s, e, new, kind, old in sorted(edits, reverse=True):
            for o, t in offs:
                txt = t.text or ""
                if o <= s and e <= o + len(txt):
                    t.text = txt[:s - o] + new + txt[e - o:]
                    break
            else:
                raise RuntimeError(f"label {old} spans runs in: {full[:120]!r}")
            changes.append((kind, old, new.replace(ZW, "")))

    # ---- headings and order
    for k, (_, text) in NEW_SECT.items():
        set_text(kids[idx[k]], text)
    appx_ka, appx_kho = kids[idx["A"]], kids[idx["B"]]
    appx_kho_c = deepcopy(appx_kho)
    set_text(appx_ka, NEW_APPX["ก"])
    set_text(appx_kho, NEW_APPX["ข"])
    set_text(appx_kho_c, NEW_APPX["ค"])
    heads = {"ก": appx_ka, "ข": appx_kho, "ค": appx_kho_c}
    tail = kids[bounds[0]:end]
    for el in tail:
        body.remove(el)
    insert_at = bounds[0]
    for letter, secs in NEW_ORDER:
        seq = [heads[letter]]
        for s in secs:
            seq.append(kids[idx[s]])
            seq.extend(blocks[s])
        for el in seq:
            body.insert(insert_at, el)
            insert_at += 1

    xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = xml if item.filename == "word/document.xml" else zin.read(item.filename)
            zout.writestr(item, data)

    print("figures:", ", ".join(f"{a}->{b}" for a, b in fig_map.items()))
    print("tables: ", ", ".join(f"{a}->{b}" for a, b in tab_map.items()))
    print("sections:", ", ".join(f"{a}->{b}" for a, b in sec_map.items()))
    print(f"{len(changes)} references rewritten")
    return changes


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])

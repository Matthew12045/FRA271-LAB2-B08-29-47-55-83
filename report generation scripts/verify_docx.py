import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import re

DEFAULT_DOCX = Path(__file__).resolve().parent.parent / "Brushed DC Motor Draft1.docx"
DOCX_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DOCX

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}

def w_tag(name):
    return f"{{{W_NS}}}{name}"

def m_tag(name):
    return f"{{{M_NS}}}{name}"

def get_omath_preview(omath):
    """Readable dump of OMML node structure."""
    def walk(el):
        tag = el.tag.split("}")[-1]
        if tag == "t":
            txt = el.text or ""
            return repr(txt) if txt == " " else txt
        if tag == "r":
            rpr = el.find("m:rPr", NS)
            sty = rpr.find("m:sty", NS).get(m_tag("val")) if (rpr is not None and rpr.find("m:sty", NS) is not None) else ""
            wrpr = el.find("w:rPr", NS)
            bold = "B" if (wrpr is not None and wrpr.find("w:b", NS) is not None) else ""
            col = ""
            if wrpr is not None:
                c = wrpr.find("w:color", NS)
                if c is not None:
                    col = f"#{c.get(w_tag('val'))}"
            inner = "".join(walk(c) for c in el if c.tag not in (m_tag("rPr"), w_tag("rPr")))
            flags = ",".join(x for x in [sty, bold, col] if x)
            return f"[{inner}<{flags}>]" if flags else inner
        if tag == "sSub":
            e = "".join(walk(c) for c in el.find("m:e", NS))
            sub = "".join(walk(c) for c in el.find("m:sub", NS))
            return f"SUB({e}, {sub})"
        if tag == "sSup":
            e = "".join(walk(c) for c in el.find("m:e", NS))
            sup = "".join(walk(c) for c in el.find("m:sup", NS))
            return f"SUP({e}, {sup})"
        if tag == "rad":
            e = "".join(walk(c) for c in el.find("m:e", NS))
            return f"SQRT({e})"
        if tag == "d":
            e = "".join(walk(c) for c in el.find("m:e", NS))
            return f"DELIM({e})"
        if tag in ("oMath", "e", "sub", "sup", "num", "den", "box"):
            return "".join(walk(c) for c in el if c.tag != m_tag(f"{tag}Pr"))
        return "".join(walk(c) for c in el)
    return walk(omath)

with zipfile.ZipFile(DOCX_PATH, "r") as zf:
    xml_names = [n for n in zf.namelist() if n.endswith(".xml") or n.endswith(".rels")]
    ns0_files = []
    roots = {}
    for name in xml_names:
        raw = zf.read(name).decode("utf-8", errors="replace")
        if "ns0:" in raw:
            ns0_files.append(name)
        roots[name] = ET.fromstring(raw)

    print(f"XML parts checked: {len(xml_names)}, ns0: files: {ns0_files}")

    doc = roots["word/document.xml"]
    body = doc.find("w:body", NS)

    # Check pgMar
    sect = body.find("w:sectPr", NS)
    pgMar = sect.find("w:pgMar", NS)
    print("pgMar:", {k.split("}")[-1]: v for k, v in pgMar.attrib.items()})

    # Check adjacent tables
    children = list(body)
    adj_tbl = []
    for i in range(len(children) - 1):
        if children[i].tag == w_tag("tbl") and children[i+1].tag == w_tag("tbl"):
            adj_tbl.append(i)
    print("Adjacent tables:", adj_tbl)

    # Check all paragraphs for spacing invariants
    all_ps = doc.findall(".//w:p", NS)
    bad_line = []
    bad_after = []
    for idx, p in enumerate(all_ps):
        ppr = p.find("w:pPr", NS)
        sp = ppr.find("w:spacing", NS) if ppr is not None else None
        if sp is not None:
            line = sp.get(w_tag("line"))
            lrule = sp.get(w_tag("lineRule"))
            after = sp.get(w_tag("after"))
            if line not in (None, "240") or (line == "240" and lrule not in (None, "auto")):
                bad_line.append((idx, line, lrule))
            if after not in (None, "0"):
                bad_after.append((idx, after))
    print(f"Total paragraphs (including tables): {len(all_ps)}, bad_line: {bad_line}, bad_after: {bad_after}")

    # Check OMATH counts: display (inside oMathPara) vs inline (direct under w:p)
    omath_para = doc.findall(".//m:oMathPara", NS)
    all_omath = doc.findall(".//m:oMath", NS)
    inline_omaths = []
    for p in all_ps:
        # direct m:oMath children of w:p
        for ch in p:
            if ch.tag == m_tag("oMath"):
                inline_omaths.append((p, ch))
    print(f"Display m:oMathPara count: {len(omath_para)}, total m:oMath: {len(all_omath)}, inline m:oMath: {len(inline_omaths)}")

    # Check font sizes and font families inside inline m:oMath and across w:r
    bad_math_rpr = []
    for p, om in inline_omaths:
        for mr in om.findall(".//m:r", NS):
            wrpr = mr.find("w:rPr", NS)
            if wrpr is None:
                bad_math_rpr.append("missing w:rPr")
                continue
            rf = wrpr.find("w:rFonts", NS)
            sz = wrpr.find("w:sz", NS)
            szcs = wrpr.find("w:szCs", NS)
            fname = rf.get(w_tag("ascii")) if rf is not None else None
            szv = sz.get(w_tag("val")) if sz is not None else None
            szcsv = szcs.get(w_tag("val")) if szcs is not None else None
            if fname != "Cambria Math" or szv != "24" or szcsv != "24":
                bad_math_rpr.append((fname, szv, szcsv))
    print(f"Bad inline m:r rPr: {bad_math_rpr}")

    # Non-math runs font check & remaining _ or Greek chars outside m:oMath
    outside_fonts = set()
    outside_underscores = []
    outside_greek = []
    greek_pat = re.compile(r"[ωτηΩΔπζμ]")
    for p_idx, p in enumerate(all_ps):
        # Collect direct w:r text outside m:oMath/m:oMathPara/hyperlink? check direct w:r and w:hyperlink//w:r
        for r in p.findall("w:r", NS) + p.findall("w:hyperlink/w:r", NS):
            rpr = r.find("w:rPr", NS)
            if rpr is not None:
                rf = rpr.find("w:rFonts", NS)
                if rf is not None:
                    for attr in ("ascii", "hAnsi", "cs"):
                        v = rf.get(w_tag(attr))
                        if v:
                            outside_fonts.add(v)
            txt = "".join(t.text or "" for t in r.findall("w:t", NS))
            if "_" in txt:
                outside_underscores.append((p_idx, txt))
            if greek_pat.search(txt):
                outside_greek.append((p_idx, txt))

    print("Fonts on non-OMML w:r:", outside_fonts)
    print(f"Remaining '_' outside OMML ({len(outside_underscores)}):")
    for idx, txt in outside_underscores:
        print(f"  p[{idx}]: {txt}")
    print(f"Remaining Greek/math chars outside OMML ({len(outside_greek)}):")
    for idx, txt in outside_greek:
        print(f"  p[{idx}]: {txt}")

    # Sample dump unique inline oMath expressions + specifically check user's targets
    print("\n--- Unique inline m:oMath previews ---")
    seen = {}
    for p, om in inline_omaths:
        prev = get_omath_preview(om)
        if prev not in seen:
            seen[prev] = len(seen)
    print(f"Unique inline oMath patterns: {len(seen)}")
    for k in sorted(seen.keys()):
        print(" ", k)

    # Check key paragraphs specifically (tables headers, gray placeholder box, procedure Exp 2)
    print("\n--- Spot check paragraphs with inline oMath ---")
    targets = ["Gain =", "P_elec", "I_0", "I_stall", "τ_stall", "I²R_a", "แทรกกราฟ", "1 / (2", "ζ ="]
    # Print whole paragraph reconstruction for lines containing these
    for idx, p in enumerate(all_ps):
        parts = []
        has_inline = False
        for ch in p:
            if ch.tag == w_tag("r"):
                parts.append("".join(t.text or "" for t in ch.findall("w:t", NS)))
            elif ch.tag == m_tag("oMath"):
                has_inline = True
                parts.append("<<" + get_omath_preview(ch) + ">>")
        line = "".join(parts)
        if has_inline and any(x in line for x in ["Gain", "แทรกกราฟ", "F · r", "√", "SUP", "240 Hz", "2000 Hz", "Motor Constant", "I_stall", "τ", "η", "ω", "ζ", "R_a"]):
            if idx < 130 or "แทรกกราฟ" in line or "Motor Constant" in line or "F · r" in line:
                print(f"p[{idx}]: {line[:220]}")

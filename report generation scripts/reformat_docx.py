#!/usr/bin/env python3
"""Reformat Lab2_1_DC_Motor_Report.docx to strictly match the Lab 2 Manual rules."""

from __future__ import annotations

import argparse
import copy
import re
import shutil
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SRC_DOCX = Path(
    "/Users/matthurindo/.gemini/antigravity/brain/842df30e-e7e8-4391-ac88-7dcc0f398a4c/.user_uploaded/media_1794591759687_17826429.docx"
)
DEFAULT_OUT_DOCX = BASE_DIR / "Brushed DC Motor Draft1.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"

# Exact non-math identifiers containing underscores that must remain literal text
EXCLUDED_IDENTIFIERS = {
    "5V_SEL",
    "TIM8_CH2",
    "ADC1_IN1",
    "ADC1_IN2",
    "lab2_1_analysis_template",
    "lab2_1_analysis_template.m",
}

GREEK_VARS = set("ωτηζπμ")
GREEK_UPRIGHT = set("ΩΔ")

# Multi-token inline math expressions (sorted longest-first at compile time)
COMPOUND_EXPRESSIONS = [
    "Gain = 4 + 60 kΩ / R_G",
    "P_elec ≈ (D · V_bus) · I_a",
    "I ≈ √(I_0·I_stall)",
    "f_PWM ≫ 1 / (2π τ_e)",
    "-R_a / (K_e K_t)",
    "τ = K_t (I_a - I_0)",
    "T_PWM = 1 / f_PWM",
    "D = t_on / T_PWM",
    "f_Nyquist = f_s / 2",
    "f_PWM < f_s / 2",
    "f_shaft = RPM / 60",
    "V_avg = D · V_bus",
    "R_a = V_avg/I_stall",
    "τ_stall = F · r",
    "τ_stall = F·r",
    "V_0 = V_CC / 2",
    "ω_c = 2π f_c",
    "ζ = 1/√2",
    "τ_e = L_a/R_a",
    "E_b = K_e ω",
    "F = I L × B",
    "T_s = 1/f_s",
    "60 × f_shaft",
    "V_bus · I_a",
    "f_s / 2",
    "I²R_a",
    "R²",
    "ω[n]",
    "w[n]",
    "ω(t)",
    "I(t)",
    "H(z)",
]


def wtag(local: str) -> str:
    return f"{{{W_NS}}}{local}"


def mtag(local: str) -> str:
    return f"{{{M_NS}}}{local}"


def parse_xml_preserving_ns(path: Path) -> tuple[ET.Element, dict[str, str]]:
    """Parse XML and return (root, {prefix: uri}) while registering all prefixes."""
    ns_map: dict[str, str] = {}
    for _, (prefix, uri) in ET.iterparse(path, events=["start-ns"]):
        ns_map[prefix or ""] = uri
        if prefix:
            ET.register_namespace(prefix, uri)
    tree = ET.parse(path)
    return tree.getroot(), ns_map


def write_xml_preserving_ns(root: ET.Element, orig_path: Path, dest_path: Path, ns_map: dict[str, str]) -> None:
    """Serialize XML preserving original and newly hoisted root xmlns declarations."""
    orig_text = orig_path.read_text(encoding="utf-8")
    m_open = re.search(r"<([a-zA-Z0-9_:]+)\b([^>]*)>", orig_text)
    orig_root_attrs = m_open.group(2) if m_open else ""

    for prefix, uri in ns_map.items():
        if prefix:
            ET.register_namespace(prefix, uri)

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=False)
    xml_str = xml_bytes.decode("utf-8")

    if orig_root_attrs:
        orig_pairs = re.findall(r'(?:xmlns(?::[a-zA-Z0-9_]+)?="[^"]*"|mc:Ignorable="[^"]*")', orig_root_attrs)
        m_new = re.match(r"^<([a-zA-Z0-9_:]+)\b([^>]*)>", xml_str)
        if m_new and orig_pairs:
            tag_name = m_new.group(1)
            new_attrs_raw = m_new.group(2)
            new_pairs = re.findall(r'(?:xmlns(?::[a-zA-Z0-9_]+)?="[^"]*"|mc:Ignorable="[^"]*")', new_attrs_raw)
            seen_keys = {p.split("=", 1)[0] for p in orig_pairs}
            merged_pairs = list(orig_pairs) + [p for p in new_pairs if p.split("=", 1)[0] not in seen_keys]
            extra_attrs = re.sub(r'\s*(?:xmlns(?::[a-zA-Z0-9_]+)?="[^"]*"|mc:Ignorable="[^"]*")', "", new_attrs_raw).strip()
            combined = " ".join(merged_pairs + ([extra_attrs] if extra_attrs else []))
            xml_str = f"<{tag_name} {combined}>" + xml_str[m_new.end():]

    final_xml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + xml_str
    dest_path.write_text(final_xml, encoding="utf-8")


def get_or_create(parent: ET.Element, tag: str, insert_first: bool = False) -> ET.Element:
    el = parent.find(tag)
    if el is None:
        el = ET.Element(tag)
        if insert_first:
            parent.insert(0, el)
        else:
            parent.append(el)
    return el


def set_rfonts_sarabun(rpr: ET.Element, keep_symbol_if: bool = False) -> None:
    rf = rpr.find(wtag("rFonts"))
    if keep_symbol_if and rf is not None:
        ascii_f = rf.attrib.get(wtag("ascii"))
        if ascii_f in ("Symbol", "Wingdings"):
            return
    if rf is None:
        rf = ET.SubElement(rpr, wtag("rFonts"))
    rf.attrib.clear()
    rf.attrib[wtag("ascii")] = "TH Sarabun New"
    rf.attrib[wtag("hAnsi")] = "TH Sarabun New"
    rf.attrib[wtag("cs")] = "TH Sarabun New"
    rf.attrib[wtag("eastAsia")] = "TH Sarabun New"


def set_sz(rpr: ET.Element, val: str) -> None:
    sz = get_or_create(rpr, wtag("sz"))
    sz.attrib[wtag("val")] = val
    szcs = get_or_create(rpr, wtag("szCs"))
    szcs.attrib[wtag("val")] = val


def set_spacing(ppr: ET.Element, before: str = "0", after: str = "0", line: str = "240") -> None:
    sp = get_or_create(ppr, wtag("spacing"))
    sp.attrib.clear()
    sp.attrib[wtag("before")] = before
    sp.attrib[wtag("after")] = after
    sp.attrib[wtag("line")] = line
    sp.attrib[wtag("lineRule")] = "auto"


def set_jc(ppr: ET.Element, val: str) -> None:
    jc = get_or_create(ppr, wtag("jc"))
    jc.attrib.clear()
    jc.attrib[wtag("val")] = val


def set_first_line_indent(ppr: ET.Element, first_line: str = "720") -> None:
    ind = get_or_create(ppr, wtag("ind"))
    ind.attrib.clear()
    ind.attrib[wtag("firstLine")] = first_line


def remove_ind(ppr: ET.Element) -> None:
    for ind in list(ppr.findall(wtag("ind"))):
        ppr.remove(ind)


# --- Word Equation (OMML) Helpers ---

def make_math_wrpr(bold: bool = False, color: str | None = None) -> ET.Element:
    rpr = ET.Element(wtag("rPr"))
    rf = ET.SubElement(rpr, wtag("rFonts"))
    rf.attrib[wtag("ascii")] = "Cambria Math"
    rf.attrib[wtag("hAnsi")] = "Cambria Math"
    rf.attrib[wtag("cs")] = "Cambria Math"
    if bold:
        ET.SubElement(rpr, wtag("b"))
        ET.SubElement(rpr, wtag("bCs"))
    if color:
        col = ET.SubElement(rpr, wtag("color"))
        col.attrib[wtag("val")] = color
    set_sz(rpr, "24")
    return rpr


def make_ctrl_pr(bold: bool = False, color: str | None = None) -> ET.Element:
    ctrl = ET.Element(mtag("ctrlPr"))
    ctrl.append(make_math_wrpr(bold=bold, color=color))
    return ctrl


def make_mr(text: str, italic: bool = False, bold: bool = False, color: str | None = None) -> ET.Element:
    mr = ET.Element(mtag("r"))
    mrpr = ET.SubElement(mr, mtag("rPr"))
    sty = ET.SubElement(mrpr, mtag("sty"))
    if bold and italic:
        sty.attrib[mtag("val")] = "bi"
    elif bold:
        sty.attrib[mtag("val")] = "b"
    elif italic:
        sty.attrib[mtag("val")] = "i"
    else:
        sty.attrib[mtag("val")] = "p"
    mr.append(make_math_wrpr(bold=bold, color=color))
    mt = ET.SubElement(mr, mtag("t"))
    mt.attrib[f"{{{XML_NS}}}space"] = "preserve"
    mt.text = text
    return mr


def make_ssub(base_nodes: list[ET.Element], sub_nodes: list[ET.Element], bold: bool = False, color: str | None = None) -> ET.Element:
    ssub = ET.Element(mtag("sSub"))
    ssub_pr = ET.SubElement(ssub, mtag("sSubPr"))
    ssub_pr.append(make_ctrl_pr(bold=bold, color=color))
    e = ET.SubElement(ssub, mtag("e"))
    for n in base_nodes:
        e.append(n)
    sub = ET.SubElement(ssub, mtag("sub"))
    for n in sub_nodes:
        sub.append(n)
    return ssub


def make_ssup(base_nodes: list[ET.Element], sup_nodes: list[ET.Element], bold: bool = False, color: str | None = None) -> ET.Element:
    ssup = ET.Element(mtag("sSup"))
    ssup_pr = ET.SubElement(ssup, mtag("sSupPr"))
    ssup_pr.append(make_ctrl_pr(bold=bold, color=color))
    e = ET.SubElement(ssup, mtag("e"))
    for n in base_nodes:
        e.append(n)
    sup = ET.SubElement(ssup, mtag("sup"))
    for n in sup_nodes:
        sup.append(n)
    return ssup


def make_rad(inner_nodes: list[ET.Element], bold: bool = False, color: str | None = None) -> ET.Element:
    rad = ET.Element(mtag("rad"))
    rad_pr = ET.SubElement(rad, mtag("radPr"))
    dh = ET.SubElement(rad_pr, mtag("degHide"))
    dh.attrib[mtag("val")] = "1"
    rad_pr.append(make_ctrl_pr(bold=bold, color=color))
    ET.SubElement(rad, mtag("deg"))
    e = ET.SubElement(rad, mtag("e"))
    for n in inner_nodes:
        e.append(n)
    return rad


def is_single_var_letter(s: str) -> bool:
    return len(s) == 1 and (s.isalpha() or s in GREEK_VARS) and s not in GREEK_UPRIGHT


def sub_to_nodes(sub_text: str, bold: bool = False, color: str | None = None) -> list[ET.Element]:
    # Handle K_t,out / K_e,out as italic t/e + plain ,out
    if "," in sub_text:
        head, tail = sub_text.split(",", 1)
        nodes = [make_mr(head, italic=is_single_var_letter(head), bold=bold, color=color)]
        nodes.append(make_mr("," + tail, italic=False, bold=bold, color=color))
        return nodes
    return [make_mr(sub_text, italic=is_single_var_letter(sub_text), bold=bold, color=color)]


def parse_inline_expr_nodes(expr: str, bold: bool = False, color: str | None = None) -> list[ET.Element]:
    """Convert an inline math string (with _, ², √(...), operators, vars) into OMML nodes."""
    nodes: list[ET.Element] = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        # Handle √(...) or √2
        if ch == "√":
            if i + 1 < n and expr[i + 1] == "(":
                depth = 0
                j = i + 1
                while j < n:
                    if expr[j] == "(":
                        depth += 1
                    elif expr[j] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                inner = expr[i + 2 : j]
                nodes.append(make_rad(parse_inline_expr_nodes(inner, bold=bold, color=color), bold=bold, color=color))
                i = j + 1
                continue
            elif i + 1 < n and expr[i + 1].isalnum():
                nodes.append(make_rad([make_mr(expr[i + 1], italic=False, bold=bold, color=color)], bold=bold, color=color))
                i += 2
                continue

        # Handle base² or base_sub
        m_sub = re.match(r"([A-Za-z]+|[ωτηζπμΩΔ])_([A-Za-z0-9.,]+)", expr[i:])
        if m_sub:
            base_s, sub_s = m_sub.group(1), m_sub.group(2)
            base_nodes = [make_mr(base_s, italic=is_single_var_letter(base_s), bold=bold, color=color)]
            sub_nodes = sub_to_nodes(sub_s, bold=bold, color=color)
            nodes.append(make_ssub(base_nodes, sub_nodes, bold=bold, color=color))
            i += len(m_sub.group(0))
            continue

        m_sup2 = re.match(r"([A-Za-zωτη])²", expr[i:])
        if m_sup2:
            base_s = m_sup2.group(1)
            nodes.append(
                make_ssup(
                    [make_mr(base_s, italic=True, bold=bold, color=color)],
                    [make_mr("2", italic=False, bold=bold, color=color)],
                    bold=bold,
                    color=color,
                )
            )
            i += len(m_sup2.group(0))
            continue

        # Whitespace / operators / punctuation
        m_num = re.match(r"\d+(?:\.\d+)?", expr[i:])
        if m_num:
            nodes.append(make_mr(m_num.group(0), italic=False, bold=bold, color=color))
            i += len(m_num.group(0))
            continue

        m_word = re.match(r"[A-Za-z]+", expr[i:])
        if m_word:
            w = m_word.group(0)
            # Upright for multi-letter labels/units (Gain, RPM, kΩ split -> k) or standalone e.g. 'k' before 'Ω'
            if w in ("Gain", "RPM", "k"):
                nodes.append(make_mr(w, italic=False, bold=bold, color=color))
            else:
                # Single-letter var or implicit product like '2π τ_e' or 'I L'
                for c_idx, letter in enumerate(w):
                    nodes.append(make_mr(letter, italic=True, bold=bold, color=color))
            i += len(w)
            continue

        if ch in GREEK_VARS:
            nodes.append(make_mr(ch, italic=True, bold=bold, color=color))
            i += 1
            continue

        # Operators / spaces / brackets / upright Greek (Ω, Δ)
        # Normalize ASCII '-' inside math to Unicode minus '−' for crisp OMML spacing when surrounded by spaces
        op_char = "−" if ch == "-" and (i == 0 or expr[i - 1] == " ") else ch
        nodes.append(make_mr(op_char, italic=False, bold=bold, color=color))
        i += 1

    return nodes


def build_omath(expr: str, bold: bool = False, color: str | None = None) -> ET.Element:
    omath = ET.Element(mtag("oMath"))
    for node in parse_inline_expr_nodes(expr, bold=bold, color=color):
        omath.append(node)
    return omath


def compile_math_regex() -> re.Pattern[str]:
    comp_alt = "|".join(re.escape(e) for e in sorted(COMPOUND_EXPRESSIONS, key=len, reverse=True))
    sub_pat = r"(?<![A-Za-z0-9_.])(?:[A-Za-z]+|[ωτηζπμΩΔ])_[A-Za-z0-9.]+(?:,[A-Za-z]+)?(?![A-Za-z0-9_])"
    greek_pat = r"[ωτηΩΔπζ]"
    return re.compile(f"{comp_alt}|{sub_pat}|{greek_pat}")


MATH_PATTERN = compile_math_regex()


def convert_runs_to_inline_equations(p: ET.Element) -> int:
    """Replace inline math symbols/formulas inside plain <w:r> runs with <m:oMath> equations."""
    converted_count = 0
    new_children: list[ET.Element] = []

    for child in list(p):
        if child.tag != wtag("r"):
            new_children.append(child)
            continue

        # Skip runs containing breaks, drawings, fields, tabs, or non-text children
        has_special = any(gc.tag not in (wtag("rPr"), wtag("t")) for gc in child)
        if has_special:
            new_children.append(child)
            continue

        t_els = child.findall(wtag("t"))
        if not t_els:
            new_children.append(child)
            continue

        text = "".join(t.text or "" for t in t_els)
        matches = [
            m
            for m in MATH_PATTERN.finditer(text)
            if m.group(0) not in EXCLUDED_IDENTIFIERS and not m.group(0).startswith("lab2_")
        ]
        if not matches:
            new_children.append(child)
            continue

        rpr = child.find(wtag("rPr"))
        is_bold = rpr is not None and rpr.find(wtag("b")) is not None
        color_el = rpr.find(wtag("color")) if rpr is not None else None
        color_val = color_el.attrib.get(wtag("val")) if color_el is not None else None

        pos = 0
        for m in matches:
            a, b = m.start(), m.end()
            if a > pos:
                r_pre = copy.deepcopy(child)
                for extra in r_pre.findall(wtag("t"))[1:]:
                    r_pre.remove(extra)
                t0 = r_pre.find(wtag("t"))
                t0.attrib[f"{{{XML_NS}}}space"] = "preserve"
                t0.text = text[pos:a]
                new_children.append(r_pre)

            new_children.append(build_omath(m.group(0), bold=is_bold, color=color_val))
            converted_count += 1
            pos = b

        if pos < len(text):
            r_post = copy.deepcopy(child)
            for extra in r_post.findall(wtag("t"))[1:]:
                r_post.remove(extra)
            t0 = r_post.find(wtag("t"))
            t0.attrib[f"{{{XML_NS}}}space"] = "preserve"
            t0.text = text[pos:]
            new_children.append(r_post)

    for c in list(p):
        p.remove(c)
    for c in new_children:
        p.append(c)

    return converted_count


# --- Document & Style Formatting ---

def reformat_styles(src: Path, dst: Path) -> None:
    root, ns = parse_xml_preserving_ns(src)

    dd = root.find(wtag("docDefaults"))
    if dd is not None:
        rpr_def = dd.find(f"{wtag('rPrDefault')}/{wtag('rPr')}")
        if rpr_def is not None:
            set_rfonts_sarabun(rpr_def)
            set_sz(rpr_def, "32")
        ppr_def = dd.find(f"{wtag('pPrDefault')}/{wtag('pPr')}")
        if ppr_def is not None:
            set_spacing(ppr_def, before="0", after="0", line="240")

    for st in root.findall(wtag("style")):
        sid = st.attrib.get(wtag("styleId"), "")
        ppr = st.find(wtag("pPr"))
        rpr = st.find(wtag("rPr"))

        if rpr is not None:
            if rpr.find(wtag("rFonts")) is not None:
                set_rfonts_sarabun(rpr)
            sz = rpr.find(wtag("sz"))
            szcs = rpr.find(wtag("szCs"))
            if sid in ("Header", "Footer", "Caption", "HeaderChar", "FooterChar"):
                set_sz(rpr, "28")
                set_rfonts_sarabun(rpr)
            elif sz is not None and szcs is not None:
                szcs.attrib[wtag("val")] = sz.attrib[wtag("val")]
            elif sz is None and szcs is not None:
                rpr.remove(szcs)

        if sid in ("Header", "Footer", "Caption") and rpr is None:
            rpr = ET.SubElement(st, wtag("rPr"))
            set_rfonts_sarabun(rpr)
            set_sz(rpr, "28")

        if ppr is not None:
            sp = ppr.find(wtag("spacing"))
            if sp is not None or sid in ("ListParagraph", "Header", "Footer", "Caption"):
                set_spacing(ppr, before="0", after="0", line="240")
            if sid == "Caption":
                set_jc(ppr, "center")
            elif sid == "ListParagraph":
                set_jc(ppr, "thaiDistribute")

    write_xml_preserving_ns(root, src, dst, ns)


def reformat_header(src: Path, dst: Path) -> None:
    root, ns = parse_xml_preserving_ns(src)
    ps = list(root.findall(wtag("p")))
    for extra in ps[1:]:
        root.remove(extra)
    if ps:
        p = ps[0]
        ppr = get_or_create(p, wtag("pPr"), insert_first=True)
        set_spacing(ppr, before="0", after="0", line="240")
        rpr = get_or_create(ppr, wtag("rPr"))
        set_rfonts_sarabun(rpr)
        set_sz(rpr, "28")
    write_xml_preserving_ns(root, src, dst, ns)


def reformat_footer(src: Path, dst: Path) -> None:
    root, ns = parse_xml_preserving_ns(src)
    for p in list(root.findall(wtag("p"))):
        root.remove(p)

    for p in root.findall(f".//{wtag('p')}"):
        ppr = get_or_create(p, wtag("pPr"), insert_first=True)
        set_spacing(ppr, before="0", after="0", line="240")
        set_jc(ppr, "right")
        rpr = get_or_create(ppr, wtag("rPr"))
        set_rfonts_sarabun(rpr)
        set_sz(rpr, "28")
    for r in root.findall(f".//{wtag('r')}"):
        rpr = get_or_create(r, wtag("rPr"), insert_first=True)
        set_rfonts_sarabun(rpr)
        set_sz(rpr, "28")
    write_xml_preserving_ns(root, src, dst, ns)


def reformat_numbering(src: Path, dst: Path) -> None:
    root, ns = parse_xml_preserving_ns(src)
    for ab in root.findall(wtag("abstractNum")):
        aid = ab.attrib.get(wtag("abstractNumId"))
        for lvl in ab.findall(wtag("lvl")):
            ilvl = lvl.attrib.get(wtag("ilvl"), "0")
            ppr = lvl.find(wtag("pPr"))
            rpr = get_or_create(lvl, wtag("rPr"))
            set_rfonts_sarabun(rpr, keep_symbol_if=True)

            if aid == "44" and ilvl == "0":
                if ppr is None:
                    ppr = ET.SubElement(lvl, wtag("pPr"))
                ind = get_or_create(ppr, wtag("ind"))
                ind.attrib.clear()
                ind.attrib[wtag("left")] = "1080"
                ind.attrib[wtag("hanging")] = "360"
                set_sz(rpr, "32")
            elif aid in ("15", "50") and ilvl == "0":
                set_sz(rpr, "32")
    write_xml_preserving_ns(root, src, dst, ns)


def split_procedure_paragraph(p: ET.Element, markers: list[str]) -> list[ET.Element]:
    """Split a single multi-step procedure <w:p> into separate <w:p> elements while preserving run styling."""
    ppr_template = p.find(wtag("pPr"))
    runs = list(p.findall(wtag("r")))
    groups: list[list[ET.Element]] = [[]]
    marker_idx = 0

    for orig_r in runs:
        r = copy.deepcopy(orig_r)
        while marker_idx < len(markers):
            target = markers[marker_idx]
            ts = r.findall(wtag("t"))
            full_t = "".join(t.text or "" for t in ts)
            pos = full_t.find(target)
            if pos == -1:
                break
            before_text = full_t[:pos]
            after_text = full_t[pos + 1 :]
            if before_text:
                r_before = copy.deepcopy(r)
                for extra_t in r_before.findall(wtag("t"))[1:]:
                    r_before.remove(extra_t)
                t0 = r_before.find(wtag("t"))
                if t0 is not None:
                    t0.attrib[f"{{{XML_NS}}}space"] = "preserve"
                    t0.text = before_text
                groups[-1].append(r_before)

            groups.append([])
            for extra_t in r.findall(wtag("t"))[1:]:
                r.remove(extra_t)
            t_after = r.find(wtag("t"))
            if t_after is not None:
                t_after.attrib[f"{{{XML_NS}}}space"] = "preserve"
                t_after.text = after_text
            marker_idx += 1

        rem_text = "".join(t.text or "" for t in r.findall(wtag("t")))
        if rem_text or len(list(r)) > (1 if r.find(wtag("rPr")) is not None else 0):
            groups[-1].append(r)

    if marker_idx != len(markers):
        raise ValueError(f"Expected {len(markers)} split markers {markers}, matched {marker_idx}")

    new_paras: list[ET.Element] = []
    for grp in groups:
        np = ET.Element(wtag("p"))
        if ppr_template is not None:
            np.append(copy.deepcopy(ppr_template))
        for r in grp:
            np.append(r)
        new_paras.append(np)
    return new_paras


def reformat_paragraph_runs(p: ET.Element, sz: str | None = None, is_math_para: bool = False) -> None:
    if is_math_para:
        ppr = get_or_create(p, wtag("pPr"), insert_first=True)
        rpr = get_or_create(ppr, wtag("rPr"))
        set_rfonts_sarabun(rpr)
        set_sz(rpr, "24")
        for r in p.findall(f".//{wtag('r')}"):
            rrpr = get_or_create(r, wtag("rPr"), insert_first=True)
            set_sz(rrpr, "24")
        for mr in p.findall(f".//{mtag('r')}"):
            wrpr = mr.find(wtag("rPr"))
            if wrpr is None:
                wrpr = ET.Element(wtag("rPr"))
                mr.insert(1 if mr.find(mtag("rPr")) is not None else 0, wrpr)
            set_sz(wrpr, "24")
        for ctrl_rpr in p.findall(f".//{mtag('ctrlPr')}/{wtag('rPr')}"):
            set_sz(ctrl_rpr, "24")
        return

    for r in p.findall(f".//{wtag('r')}"):
        rpr = r.find(wtag("rPr"))
        if rpr is not None:
            if rpr.find(wtag("rFonts")) is not None:
                set_rfonts_sarabun(rpr)
            if sz is not None:
                set_sz(rpr, sz)
        elif sz is not None:
            rpr = ET.Element(wtag("rPr"))
            set_rfonts_sarabun(rpr)
            set_sz(rpr, sz)
            r.insert(0, rpr)


def reformat_document(src: Path, dst: Path) -> None:
    root, ns = parse_xml_preserving_ns(src)
    body = root.find(wtag("body"))
    assert body is not None

    elems = list(body)
    procedure_splits = {
        37: [" 2) ", " 3) ", " 4) "],
        80: [" 2) ", " 3) "],
        123: [" 2) ", " 3) "],
        163: [" 2) ", " 3) "],
        200: [" 2) "],
        237: [" 2) ", " 3) "],
    }

    rebuilt: list[ET.Element] = []
    inline_eq_total = 0

    for idx, el in enumerate(elems):
        tag = el.tag.split("}")[-1]

        if tag == "sectPr":
            pgmar = el.find(wtag("pgMar"))
            if pgmar is not None:
                pgmar.attrib[wtag("top")] = "1440"
                pgmar.attrib[wtag("right")] = "1080"
                pgmar.attrib[wtag("bottom")] = "1440"
                pgmar.attrib[wtag("left")] = "1080"
                pgmar.attrib[wtag("header")] = "720"
                pgmar.attrib[wtag("footer")] = "720"
                pgmar.attrib[wtag("gutter")] = "0"
            rebuilt.append(el)
            continue

        if tag == "tbl":
            if rebuilt and rebuilt[-1].tag == wtag("tbl"):
                sep_p = ET.Element(wtag("p"))
                sep_ppr = ET.SubElement(sep_p, wtag("pPr"))
                set_spacing(sep_ppr, before="0", after="0", line="240")
                set_jc(sep_ppr, "thaiDistribute")
                sep_rpr = ET.SubElement(sep_ppr, wtag("rPr"))
                set_rfonts_sarabun(sep_rpr)
                set_sz(sep_rpr, "28")
                rebuilt.append(sep_p)
            for p in el.findall(f".//{wtag('p')}"):
                ppr = get_or_create(p, wtag("pPr"), insert_first=True)
                set_spacing(ppr, before="0", after="0", line="240")
                remove_ind(ppr)
                p_rpr = ppr.find(wtag("rPr"))
                if p_rpr is not None:
                    set_rfonts_sarabun(p_rpr)
                    set_sz(p_rpr, "28")
                reformat_paragraph_runs(p, sz="28")
                inline_eq_total += convert_runs_to_inline_equations(p)
            rebuilt.append(el)
            continue

        if tag != "p":
            rebuilt.append(el)
            continue

        target_paras = split_procedure_paragraph(el, procedure_splits[idx]) if idx in procedure_splits else [el]

        for p in target_paras:
            ppr = get_or_create(p, wtag("pPr"), insert_first=True)
            txt = "".join(p.itertext()).strip()
            has_math = p.find(f".//{mtag('oMathPara')}") is not None or p.find(f".//{mtag('oMath')}") is not None
            has_num = ppr.find(wtag("numPr")) is not None
            has_drawing = (
                p.find(".//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline") is not None
                or p.find(".//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}anchor") is not None
            )
            has_br = p.find(f".//{wtag('br')}") is not None
            orig_ind = ppr.find(wtag("ind"))
            is_indented_prose = (orig_ind is not None and wtag("firstLine") in orig_ind.attrib) or (idx in procedure_splits)
            is_table_caption = txt.startswith("ตารางที่ ")
            is_figure_caption = txt.startswith("รูปที่ ")
            is_center_title = idx in (14, 260)

            if idx == 0 or (not txt and (has_drawing or has_br or idx == 1)):
                set_spacing(ppr, before="0", after="0", line="240")
            elif is_center_title:
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "center")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz="36")
            elif has_math:
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "center")
                remove_ind(ppr)
                reformat_paragraph_runs(p, is_math_para=True)
            elif is_figure_caption:
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "center")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz="28")
                inline_eq_total += convert_runs_to_inline_equations(p)
            elif is_table_caption:
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "thaiDistribute")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz="28")
                inline_eq_total += convert_runs_to_inline_equations(p)
            elif is_indented_prose:
                set_spacing(ppr, before="240", after="0", line="240")
                set_jc(ppr, "thaiDistribute")
                set_first_line_indent(ppr, "720")
                reformat_paragraph_runs(p, sz=None)
                inline_eq_total += convert_runs_to_inline_equations(p)
            elif has_num:
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "thaiDistribute")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz=None)
                inline_eq_total += convert_runs_to_inline_equations(p)
            elif txt.startswith("http://") or txt.startswith("https://"):
                set_spacing(ppr, before="0", after="0", line="240")
                set_jc(ppr, "thaiDistribute")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz=None)
            else:
                before_val = "0" if idx == 2 else "240"
                set_spacing(ppr, before=before_val, after="0", line="240")
                set_jc(ppr, "thaiDistribute")
                remove_ind(ppr)
                reformat_paragraph_runs(p, sz=None)
                inline_eq_total += convert_runs_to_inline_equations(p)

            rebuilt.append(p)

    for c in list(body):
        body.remove(c)
    for c in rebuilt:
        body.append(c)

    print(f"Converted {inline_eq_total} inline math symbols/expressions into Word OMML <m:oMath> equations")
    write_xml_preserving_ns(root, src, dst, ns)


def pack_docx(folder: Path, out_docx: Path) -> None:
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(folder.rglob("*")):
            if file_path.is_file():
                arcname = file_path.relative_to(folder).as_posix()
                zf.write(file_path, arcname)


def main() -> None:
    parser = argparse.ArgumentParser(description="Reformat Lab 2.1 DC Motor report DOCX.")
    parser.add_argument(
        "--src",
        type=Path,
        default=DEFAULT_SRC_DOCX,
        help="Input source .docx path",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT_DOCX,
        help="Output reformatted .docx path",
    )
    args = parser.parse_args()

    if not args.src.exists():
        raise FileNotFoundError(f"Source DOCX not found: {args.src}")

    with tempfile.TemporaryDirectory(prefix="reformat_docx_") as tmpdir:
        tmp = Path(tmpdir)
        src_dir = tmp / "src"
        work_dir = tmp / "work"
        with zipfile.ZipFile(args.src, "r") as zf:
            zf.extractall(src_dir)
        shutil.copytree(src_dir, work_dir)

        reformat_styles(src_dir / "word/styles.xml", work_dir / "word/styles.xml")
        reformat_header(src_dir / "word/header1.xml", work_dir / "word/header1.xml")
        reformat_footer(src_dir / "word/footer1.xml", work_dir / "word/footer1.xml")
        reformat_numbering(src_dir / "word/numbering.xml", work_dir / "word/numbering.xml")
        reformat_document(src_dir / "word/document.xml", work_dir / "word/document.xml")

        pack_docx(work_dir, args.out)
    print(f"Wrote reformatted DOCX -> {args.out} ({args.out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

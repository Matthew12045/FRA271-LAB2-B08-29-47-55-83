#!/usr/bin/env python3
"""WordprocessingML helpers for the Lab 2.1 report (Python 3, standard library only).

The course template Report+Format.docx supplies page setup (A4, Moderate margins), the header
logo, the footer page number and the list definitions. This module builds the body XML in the
format the lab manual asks for:

    TH Sarabun New everywhere, 16 pt body, 18 pt lab heading, 14 pt tables and captions,
    12 pt equations (Word equations, OMML), Thai Distributed paragraphs, single line spacing,
    first-line indent of one tab, page number bottom right in 14 pt.

Text markup understood by rich():   _{sub}   ^{sup}   <b>bold</b>   <i>italic</i>   $inline equation$
(the part between $ signs becomes a Word equation, OMML at 12 pt, in the syntax of omath())
Equation markup understood by omath(): a small LaTeX subset, see omath().
"""
import os
import re
import shutil
import struct
import tempfile
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

from lab21_layout import Head, Unit, settle

FONT = "TH Sarabun New"
PRINTABLE_W = 9746          # A4 (11906) - left (1080) - right (1080), twips
EMU_PER_IN = 914400

# --------------------------------------------------------------------------- runs and paragraphs


def rpr(sz=32, bold=False, italic=False, color=None, vert=None):
    parts = [f'<w:rFonts w:ascii="{FONT}" w:eastAsia="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}"/>']
    if bold:
        parts.append("<w:b/><w:bCs/>")
    if italic:
        parts.append("<w:i/><w:iCs/>")
    if color:
        parts.append(f'<w:color w:val="{color}"/>')
    parts.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    if vert:
        parts.append(f'<w:vertAlign w:val="{vert}"/>')
    parts.append("<w:cs/>")       # complex script, as in the template's Thai runs: Word then breaks lines inside Thai phrases
    return "<w:rPr>" + "".join(parts) + "</w:rPr>"


def run(text, sz=32, bold=False, italic=False, color=None, vert=None):
    return f'<w:r>{rpr(sz, bold, italic, color, vert)}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


_TOKEN = re.compile(r"\$([^$]+)\$|_\{([^{}]*)\}|\^\{([^{}]*)\}|<b>(.*?)</b>|<i>(.*?)</i>", re.S)

_GREEK = "α-ωΑ-ΡΣ-Ω"     # Greek letters; U+03A2 is unassigned
_SYM_SUB = re.compile(r"(?<![A-Za-z" + _GREEK + r"])(?:[A-Za-z" + _GREEK + r"]{1,3}·?)?[A-Za-z" + _GREEK + r"]"
                      r"(?:[_^]\{[^{}$]*\})+")
_SYM_GREEK = re.compile(r"(?<![A-Za-z" + _GREEK + r"])[" + _GREEK + r"][A-Za-z0-9" + _GREEK + r"]*")


_NUM = r"−?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?%?"
# $symbol$ = value (sign, thousands, decimals, %, ± or – second value, × 10^{..}); the unit stays text
_VALUE_JOIN = re.compile(r"\$([^$]+)\$(\s*[=≈≤≥<>]\s*)(" + _NUM + r"(?:\s*[±–]\s*" + _NUM + r")?"
                         r"(?:\s*×\s*10\^\{[^{}]*\})?)(?![\d.,]\d)")
_UNITS = ("V/div|rad/s|V·s/rad|N·m·s|N·m/A|mN·m|N·cm|N·m|kHz|MHz|Hz|mH|µF|nF|ms|µs|rpm|kΩ|Ω|Ω|dB|mm|mV|mA|"
          "V|A|W|s|g")
_UNIT_NB = re.compile(r"(?<=[\d%]) (?=(?:" + _UNITS + r")(?![A-Za-z0-9]))")     # keep a number with its unit


def _sym_sub(m):
    """A product like D·V_{dd} or Ri_{NL} becomes one equation; a power after '/' or '·' (rad/s^{2},
    kg·m^{2}) is a unit and stays text."""
    t, before = m.group(0), m.string[m.start() - 1:m.start()]
    if "_" not in t and ("·" in t or (before and before in "/·")):
        return t
    return "$" + t + "$"


def symbolize(text):
    """Outside $..$: a symbol with _{..}/^{..} (with up to three letters of product in front) and every
    Greek letter become inline Word equations (the manual asks for equations in Word Equation, and TH
    Sarabun New has no Greek glyphs). Ω as a unit becomes U+2126 (in the font); Greek μ before a unit
    letter becomes µ (U+00B5)."""
    parts = re.split(r"(\$[^$]+\$)", text)
    for k, part in enumerate(parts):
        if part.startswith("$") and part.endswith("$") and len(part) > 1:
            parts[k] = re.sub(r"\[([^\]]*)\]", r"\\text{\1}", part)      # $..[ unit]..$: upright unit
            continue
        part = _UNIT_NB.sub("\u00a0", part)
        part = part.replace("\u03a9", "\u2126")
        part = re.sub(r"\u03bc(?=[sFmHAVgW])", "\u00b5", part)
        part = _SYM_SUB.sub(_sym_sub, part)
        sub = re.split(r"(\$[^$]+\$)", part)
        for j, q in enumerate(sub):
            if not (q.startswith("$") and q.endswith("$") and len(q) > 1):
                sub[j] = _SYM_GREEK.sub(lambda m: "$" + m.group(0) + "$", q)
        parts[k] = "".join(sub)
    out = "".join(parts).replace("$$", "")
    # symbols joined only by an operator are one formula: $v_{in}$ = $D·V_{dd}$ -> $v_{in} = D·V_{dd}$
    join = re.compile(r"\$([^$]+)\$(\s*[=+−×/·<>≤≥≈]\s*)\$([^$]+)\$")
    while True:
        new = join.sub(lambda m: "$" + m.group(1) + m.group(2) + m.group(3) + "$", out)
        new = _VALUE_JOIN.sub(lambda m: "$" + m.group(1) + m.group(2) + m.group(3) + "$", new)
        if new == out:
            return out
        out = new


def rich(text, sz=32, bold=False, color=None):
    """Runs for text with _{sub}, ^{sup}, <b>..</b>, <i>..</i> and $inline equation$; markup does not nest
    except sub/sup and equations inside bold. Symbols are turned into equations first (symbolize)."""
    text = symbolize(str(text))
    out, pos = [], 0
    for m in _TOKEN.finditer(text):
        if m.start() > pos:
            out.append(run(text[pos:m.start()], sz, bold, color=color))
        if m.group(1) is not None:
            out.append(omath(m.group(1)))
        elif m.group(2) is not None:
            out.append(run(m.group(2), sz, bold, color=color, vert="subscript"))
        elif m.group(3) is not None:
            out.append(run(m.group(3), sz, bold, color=color, vert="superscript"))
        elif m.group(4) is not None:
            out.append(rich(m.group(4), sz, True, color))
        else:
            out.append(run(m.group(5), sz, bold, italic=True, color=color))
        pos = m.end()
    if pos < len(text):
        out.append(run(text[pos:], sz, bold, color=color))
    return "".join(out)


def p(runs_xml, before=0, after=0, jc="thaiDistribute", first_line=0, left=0, hanging=0, num_id=None,
      style=None, keep_next=False, keep_lines=False, tabs_xml="", page_break_before=False):
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if keep_lines:
        ppr.append("<w:keepLines/>")
    if page_break_before:
        ppr.append("<w:pageBreakBefore/>")
    if num_id is not None:
        ppr.append(f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num_id}"/></w:numPr>')
    if tabs_xml:
        ppr.append(f"<w:tabs>{tabs_xml}</w:tabs>")
    ppr.append(f'<w:spacing w:before="{before}" w:after="{after}" w:line="240" w:lineRule="auto"/>')
    if first_line or left or hanging:
        attrs = []
        if left:
            attrs.append(f'w:left="{left}"')
        if hanging:
            attrs.append(f'w:hanging="{hanging}"')
        if first_line:
            attrs.append(f'w:firstLine="{first_line}"')
        ppr.append(f'<w:ind {" ".join(attrs)}/>')
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{runs_xml}</w:p>"


def h_lab(text, page_break=False):
    return Head(p(run(text, sz=36, bold=True), jc="center", keep_next=True, page_break_before=page_break))


def h_exp(text, page_break=False):
    return Head(p(rich(text, sz=32, bold=True), before=240, keep_next=True, page_break_before=page_break))


def h_sec(text):
    return Head(p(run(text, sz=32, bold=True), before=240, keep_next=True))


def body(text):
    """Body paragraph: first-line indent of one tab, Thai Distributed."""
    return p(rich(text), first_line=720)


def plain(text, jc="thaiDistribute", left=0):
    return p(rich(text), jc=jc, left=left)


def blank(after=0, sz=16):
    return p(f"<w:r>{rpr(sz)}</w:r>", after=after, jc="left")


def caption_xml(label, text, before=40, after=120, keep_next=False):
    return p(run(label + " ", sz=28, bold=True) + rich(text, sz=28), before=before, after=after, jc="center", keep_next=keep_next)


# --------------------------------------------------------------------------- equations (OMML, 12 pt)

_SYMBOLS = {
    "tau": "τ", "omega": "ω", "eta": "η", "Delta": "Δ", "pi": "π", "Omega": "Ω", "mu": "µ", "theta": "θ", "sigma": "σ",
    "times": "×", "cdot": "·", "approx": "≈", "le": "≤", "ge": "≥", "pm": "±", "ll": "≪", "gg": "≫", "ne": "≠",
    "to": "→", "infty": "∞", "sum": "∑", "quad": "   ", "qquad": "      ", "comma": ",  ", "propto": "∝",
}


def _mrun(text, roman=False):
    rp = (f'<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math" w:cs="{FONT}"/>'
          '<w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>')
    mpr = "<m:rPr><m:nor/></m:rPr>" if roman else ""
    return f'<m:r>{mpr}{rp}<m:t xml:space="preserve">{escape(text)}</m:t></m:r>'


def _group(s, i):
    """s[i] == '{' -> (inner, index after the matching '}')."""
    assert s[i] == "{", (s, i)
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError("unbalanced braces in " + s)


def _script(inner):
    """Sub/superscript content: words of two or more letters are set upright."""
    if re.fullmatch(r"[A-Za-z]{2,}", inner):
        return _mrun(inner, roman=True)
    return "".join(_atoms(inner))


def _atoms(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+)", s[i:])
            name = m.group(1)
            i += len(m.group(0))
            if name == "frac":
                a, i = _group(s, i)
                b, i = _group(s, i)
                out.append(f"<m:f><m:num>{''.join(_atoms(a))}</m:num><m:den>{''.join(_atoms(b))}</m:den></m:f>")
            elif name == "sqrt":
                a, i = _group(s, i)
                out.append('<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'
                           f"<m:e>{''.join(_atoms(a))}</m:e></m:rad>")
            elif name == "text":
                a, i = _group(s, i)
                out.append(_mrun(a, roman=True))
            elif name == "bar":
                a, i = _group(s, i)
                out.append(f'<m:bar><m:barPr><m:pos m:val="top"/></m:barPr><m:e>{"".join(_atoms(a))}</m:e></m:bar>')
            elif name == "paren":
                a, i = _group(s, i)
                out.append('<m:d><m:dPr><m:begChr m:val="("/><m:endChr m:val=")"/></m:dPr>'
                           f"<m:e>{''.join(_atoms(a))}</m:e></m:d>")
            elif name in _SYMBOLS:
                out.append(_mrun(_SYMBOLS[name], roman=name in ("quad", "qquad", "comma")))
            else:
                raise ValueError("unknown command \\" + name)
        elif c in "_^":
            base = out.pop() if out else _mrun("")
            sub = sup = None
            while i < len(s) and s[i] in "_^":
                kind = s[i]
                inner, i = _group(s, i + 1)
                if kind == "_":
                    sub = _script(inner)
                else:
                    sup = _script(inner)
            if sub is not None and sup is not None:
                out.append(f"<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>")
            elif sub is not None:
                out.append(f"<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>")
            else:
                out.append(f"<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>")
        elif c == "{":
            inner, i = _group(s, i)
            out.append("".join(_atoms(inner)))
        elif c == " ":
            i += 1
        elif c.isdigit() or c == ".":
            m = re.match(r"[0-9.,]*[0-9]|[0-9]", s[i:])
            out.append(_mrun(m.group(0)))
            i += len(m.group(0))
        else:
            out.append(_mrun(c))
            i += 1
    return out


def omath(expr):
    r"""OMML for a small LaTeX subset: _{} ^{} \frac{}{} \sqrt{} \paren{} \bar{} \text{} and the
    symbol commands in _SYMBOLS. Letters are italic variables; \text{..} and multi-letter
    subscripts are upright. Spaces are ignored except inside \text{}."""
    return "<m:oMath>" + "".join(_atoms(expr)) + "</m:oMath>"


def eq_xml(expr, n):
    tabs = f'<w:tab w:val="center" w:pos="{PRINTABLE_W // 2}"/><w:tab w:val="right" w:pos="{PRINTABLE_W}"/>'
    tab_r = f"<w:r>{rpr(sz=24)}<w:tab/></w:r>"
    return p(f"{tab_r}{omath(expr)}{tab_r}{run(f'({n})', sz=24)}", before=60, after=60, jc="left", tabs_xml=tabs)


# --------------------------------------------------------------------------- tables and images


def cell_jc(al, line):
    """Left-aligned cell lines with Thai text are Thai Distributed like body text; lines of names and
    identifiers only (file names, firmware constants) stay left, where Distributed would letter-space them."""
    return "thaiDistribute" if al == "left" and re.search("[\u0e00-\u0e7f]", line) else al


def make_table(headers, rows, widths, aligns=None, sz=28, total=PRINTABLE_W, keep_together=True):
    widths = list(widths)
    s = sum(widths)
    if s != total:
        widths = [int(round(w * total / s)) for w in widths]
        widths[-1] += total - sum(widths)
    aligns = aligns or ["center"] * len(headers)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    tbl_pr = ('<w:tblPr><w:tblStyle w:val="TableGrid"/>'
              f'<w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:jc w:val="center"/>'
              '<w:tblCellMar><w:top w:w="30" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
              '<w:bottom w:w="30" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>')

    def cell(text, w, al, bold=False, shade=None, keep=True):
        shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else ""
        ps = "".join(p(rich(ln, sz=sz, bold=bold), jc=cell_jc(al, ln), keep_next=keep) for ln in str(text).split("\n"))
        return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>{ps}</w:tc>'

    hdr = "".join(cell(h, w, "center", True, "E8EEF5") for h, w in zip(headers, widths))
    trs = [f"<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>{hdr}</w:tr>"]
    for r in rows:
        trs.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>" +
                   "".join(cell(v, w, a, keep=keep_together) for v, w, a in zip(r, widths, aligns)) + "</w:tr>")
    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG: " + path)
    return struct.unpack(">II", head[16:24])


def image_xml(rid, cx, cy, docpr_id, name, before=120):
    return (
        f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="0" w:line="240" w:lineRule="auto"/>'
        '<w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{docpr_id}" name="{escape(name)}"/>'
        '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{docpr_id}" name="{escape(name)}"/><pic:cNvPicPr><a:picLocks noChangeAspect="1"/></pic:cNvPicPr></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p>'
    )


def float_frame(inner_xml, where):
    """A borderless one-cell table that floats to the top or bottom of the page of the paragraph that
    follows it, as wide as the text area. Text fills the rest of the page instead of leaving a gap
    in front of a figure that does not fit. where: 'top' or 'bottom'."""
    gap = 'w:bottomFromText="160"' if where == "top" else 'w:topFromText="160"'
    return ('<w:tbl><w:tblPr>'
            f'<w:tblpPr w:leftFromText="0" w:rightFromText="0" {gap} w:vertAnchor="margin" w:horzAnchor="margin" '
            f'w:tblpXSpec="center" w:tblpYSpec="{where}"/><w:tblOverlap w:val="never"/>'
            f'<w:tblW w:w="{PRINTABLE_W}" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            '<w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/>'
            '<w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr>'
            f'<w:tblGrid><w:gridCol w:w="{PRINTABLE_W}"/></w:tblGrid>'
            f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{PRINTABLE_W}" w:type="dxa"/></w:tcPr>'
            f'{inner_xml}</w:tc></w:tr></w:tbl>')


class Doc:
    """Collects body XML; numbers figures, tables, equations and lists; registers images."""

    DECIMAL_ABS, VAR_ABS = 15, 50      # abstract list definitions of the template: "1." lists
    BULLET, DASH = 1, 49               # numIds of the template: round bullet, dash

    def __init__(self, fig_dir, float_figures=False):
        self.el = []
        self.float_figures = float_figures   # body figures float to the top or bottom of their page
        self._float_n = 0
        self.fig_dir = fig_dir
        self.fig_n = self.tab_n = self.eq_n = 0
        self.images = []               # (rid, source path, media name)
        self.new_nums = []             # (numId, abstractNumId) to add to numbering.xml
        self._next_num = 60
        self.prefix = ""               # "ก." inside an appendix

    def add(self, *xml):
        self.el.extend(xml)

    def new_list(self, abstract=None):
        """A numbered list that restarts at 1; returns its numId."""
        nid = self._next_num
        self._next_num += 1
        self.new_nums.append((nid, abstract or self.DECIMAL_ABS))
        return nid

    def numbered(self, items, left=360):
        nid = self.new_list()
        for t in items:
            self.add(p(rich(t), num_id=nid, left=left, hanging=360 if left != 360 else 0))

    def steps(self, items):
        nid = self.new_list()
        for t in items:
            self.add(p(rich(t), num_id=nid, left=720, hanging=360))

    def dashes(self, items):
        for t in items:
            self.add(p(rich(t), style="ListParagraph", num_id=self.DASH))

    def variables(self, groups):
        """groups: [(head, [items])] in the template's 'ตัวแปร' layout."""
        nid = self.new_list(self.VAR_ABS)
        for head, items in groups:
            self.add(p(rich(head), style="ListParagraph", num_id=nid, keep_next=True))
            for t in items:
                self.add(p(rich(t), style="ListParagraph", num_id=self.DASH, left=1080, hanging=360))

    def eq(self, expr):
        self.eq_n += 1
        self.add(eq_xml(expr, self.eq_n))
        return self.eq_n

    def table(self, title, headers, rows, widths, aligns=None, sz=28, keep_together=True):
        """keep_together=False lets a long table run onto the next page (rows stay whole, header repeats)."""
        self.tab_n += 1
        label = f"ตารางที่ {self.prefix}{self.tab_n}"
        self.add(Unit(make_table(headers, rows, widths, aligns, sz, keep_together=keep_together)
                      + caption_xml(label, title, before=40, after=100)))
        return label

    def figure(self, name, title, width_in=6.0, max_h_in=8.6, place=None):
        """place: None = in line (or floating, alternately top and bottom, when float_figures is on),
        'inline', 'top' or 'bottom'."""
        path = name if os.path.isabs(name) else os.path.join(self.fig_dir, name)
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        w, h = png_size(path)
        cx = int(width_in * EMU_PER_IN)
        cy = int(round(cx * h / w))
        if cy > max_h_in * EMU_PER_IN:
            cy = int(max_h_in * EMU_PER_IN)
            cx = int(round(cy * w / h))
        idx = len(self.images) + 1
        rid = f"rIdFig{idx}"
        self.images.append((rid, path, f"lab21_fig{idx}.png"))
        self.fig_n += 1
        label = f"รูปที่ {self.prefix}{self.fig_n}"
        if place is None and self.float_figures and not self.prefix:
            self._float_n += 1
            place = "top" if self._float_n % 2 else "bottom"
        if place in ("top", "bottom"):
            inner = image_xml(rid, cx, cy, 300 + idx, os.path.basename(path), before=0) + caption_xml(label, title, before=40, after=0)
            self.add(float_frame(inner, place))
        else:
            self.add(Unit(image_xml(rid, cx, cy, 300 + idx, os.path.basename(path)) + caption_xml(label, title)))
        return label

    def settle(self):
        """Let text fill the gaps in front of figures and tables that do not fit (lab21_layout.settle)."""
        self.el, notes = settle(self.el)
        return notes

    def xml(self):
        return "".join(self.el)


# --------------------------------------------------------------------------- packaging


def _patch_numbering(num_xml, new_nums):
    adds = "".join(
        f'<w:num w:numId="{nid}"><w:abstractNumId w:val="{abs_id}"/>'
        '<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
        for nid, abs_id in new_nums if f'w:numId="{nid}"' not in num_xml)
    i = num_xml.rfind("</w:num>") + len("</w:num>")      # w:num elements must stay together, before numIdMacAtCleanup
    return num_xml[:i] + adds + num_xml[i:]


def _patch_footer(ftr_xml):
    """Page number in TH Sarabun New 14 pt (the template leaves it at the default size)."""
    page_rpr = rpr(sz=28)
    ftr_xml = ftr_xml.replace('<w:r><w:instrText xml:space="preserve"> PAGE   \\* MERGEFORMAT </w:instrText></w:r>',
                              f'<w:r>{page_rpr}<w:instrText xml:space="preserve"> PAGE   \\* MERGEFORMAT </w:instrText></w:r>')
    return ftr_xml.replace("<w:r><w:rPr><w:noProof/></w:rPr><w:t>2</w:t></w:r>", f"<w:r>{page_rpr}<w:t>1</w:t></w:r>")


def write_docx(template, out_path, build):
    """build(cover_paragraph_xml) -> Doc. The template's first paragraph (the logo header) is handed
    to build so the cover starts with it."""
    work = tempfile.mkdtemp(prefix="lab21_report_")
    try:
        with zipfile.ZipFile(template) as zf:
            zf.extractall(work)
        doc_path = os.path.join(work, "word", "document.xml")
        with open(doc_path, encoding="utf-8") as fh:
            doc_xml = fh.read()
        m_open = re.search(r"^(.*?<w:body>)", doc_xml, flags=re.S)
        m_sect = re.search(r"(<w:sectPr\b.*?</w:sectPr>)\s*</w:body>\s*</w:document>", doc_xml, flags=re.S)
        if not (m_open and m_sect):
            raise RuntimeError("could not parse the template's document.xml")
        m_p0 = re.search(r"<w:p\b.*?</w:p>", doc_xml[m_open.end():], flags=re.S)
        doc = build(m_p0.group(0))
        new_doc = f"{m_open.group(1)}{doc.xml()}{m_sect.group(1)}</w:body></w:document>"
        ET.fromstring(new_doc.encode("utf-8"))            # well-formedness check
        with open(doc_path, "w", encoding="utf-8") as fh:
            fh.write(new_doc)

        for rel, fn in (("numbering.xml", lambda x: _patch_numbering(x, doc.new_nums)), ("footer1.xml", _patch_footer)):
            pth = os.path.join(work, "word", rel)
            with open(pth, encoding="utf-8") as fh:
                x = fn(fh.read())
            ET.fromstring(x.encode("utf-8"))
            with open(pth, "w", encoding="utf-8") as fh:
                fh.write(x)

        media_dir = os.path.join(work, "word", "media")
        os.makedirs(media_dir, exist_ok=True)
        rels_path = os.path.join(work, "word", "_rels", "document.xml.rels")
        with open(rels_path, encoding="utf-8") as fh:
            rels = fh.read()
        entries = []
        for rid, src, media in doc.images:
            shutil.copyfile(src, os.path.join(media_dir, media))
            entries.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{media}"/>')
        rels = rels.replace("</Relationships>", "".join(entries) + "</Relationships>")
        ET.fromstring(rels.encode("utf-8"))
        with open(rels_path, "w", encoding="utf-8") as fh:
            fh.write(rels)

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        tmp_out = out_path + ".tmp"
        with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as zout:
            zout.write(os.path.join(work, "[Content_Types].xml"), "[Content_Types].xml")
            for root, _, files in os.walk(work):
                for fn in sorted(files):
                    fp = os.path.join(root, fn)
                    arc = os.path.relpath(fp, work).replace(os.sep, "/")
                    if arc != "[Content_Types].xml":
                        zout.write(fp, arc)
        os.replace(tmp_out, out_path)
        return doc
    finally:
        shutil.rmtree(work, ignore_errors=True)

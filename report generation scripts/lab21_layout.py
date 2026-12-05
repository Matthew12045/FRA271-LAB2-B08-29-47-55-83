"""Page-layout estimate of the report, and placement of its figures and tables.

Word keeps an in-line figure with its caption, so a figure that does not fit under the text above it
goes to the next page and leaves the rest of the page empty. settle() looks for those places with a
rough page layout and lets text change places with the figure or table, so the text fills the page:

    A  text that follows the figure moves in front of it (the figure comes later), or
    B  the figure moves in front of the text just above it,

never across a heading, never past another figure (or, for a table, another table: the numbering
stays in order) and never
between a paragraph and its equation or inside a numbered list.

The layout is an estimate (TH Sarabun New widths through Pillow, line pitch and text area measured
on a Word render). It is good to a few lines per section, so the result still has to be checked in
Word. Without Pillow or the fonts nothing is moved.

    python3 lab21_layout.py report.docx [-v]      estimated pages and gaps of a finished .docx
"""
import math
import os
import re
import sys
import zipfile


class Head(str):
    """A heading: figures and tables are not moved across it."""


class Unit(str):
    """A figure or table with its caption: stays together, may change places with neighbouring text."""


FONT_DIRS = [os.path.expanduser("~/Library/Fonts"), "/Library/Fonts"]
_fonts = {}

PAGE_H = 770.0 - 72.0            # text area of a page (pt), from a Word render of the template
TEXT_W = 9746 / 20.0             # text width (pt)
PITCH = {32: 21.3, 36: 23.6, 28: 18.7, 26: 17.5, 24: 16.2, 16: 10.8}    # line pitch by font size (half-points)
WRAP = 1.0                       # lines per paragraph = text width / line width (Word breaks inside Thai phrases, lines come out full)
SAFETY = 25.0                    # a figure "fits" only with this much room to spare (pt)
ACT_ON = 60.0                    # gaps smaller than this are left alone (pt, about 3 lines)

# Paragraphs where a Word render showed that the estimate is off: start of the text -> lines to add
# (negative = fewer). Used by settle() and by the page-budget check, so figures stay where Word needs them.
LINE_HINTS = {
    # Lab 2.1 DC-motor theory, 11 lines in Word. With รูปที่ 2 at 5.0 in the "ข้อเสนอแนะ" block of
    # การทดลองที่ 1 moves up to page 4 and the variable list of การทดลองที่ 2 to page 5, so page 6 still
    # ends with equation 3, as it did when this paragraph had 7 lines.
    "Brushed DC Motor ประกอบด้วยแม่เหล็กถาวร": -4,
}


def available():
    try:
        font(16, False)
        return True
    except Exception:            # no Pillow, or the fonts are not installed
        return False


def font(sz_pt, bold):
    from PIL import ImageFont
    key = bold
    if key not in _fonts:
        name = "THSarabunNew Bold.ttf" if bold else "THSarabunNew.ttf"
        path = next(os.path.join(d, name) for d in FONT_DIRS if os.path.isfile(os.path.join(d, name)))
        _fonts[key] = ImageFont.truetype(path, 100)
    return _fonts[key]


def text_width(runs):
    """runs: [(text, size pt, bold, script)] -> width in pt."""
    return sum(font(sz, bold).getlength(text) * sz / 100.0 * (0.65 if script else 1.0) for text, sz, bold, script in runs)


def pitch(sz):
    return PITCH.get(sz, 21.3 * sz / 32.0)


def para_info(p):
    spacing = re.search(r'<w:spacing [^>]*/>', p)
    sp = spacing.group(0) if spacing else ""
    before = float(m.group(1)) / 20 if (m := re.search(r'w:before="(\d+)"', sp)) else 0.0
    after = float(m.group(1)) / 20 if (m := re.search(r'w:after="(\d+)"', sp)) else 0.0
    ind = re.search(r'<w:ind [^>]*/>', p)
    left = first = hang = 0.0
    if ind:
        g = lambda k: float(m.group(1)) / 20 if (m := re.search(r'w:%s="(\d+)"' % k, ind.group(0))) else 0.0
        left, first, hang = g('left'), g('firstLine'), g('hanging')
    numbered = '<w:numPr>' in p
    if numbered and not ind:
        left, hang = 36.0, 18.0
    if 'w:val="ListParagraph"' in p and not ind:
        left = 36.0
    runs, maxsz = [], 0
    for r in re.findall(r'<w:r>.*?</w:r>|<w:r [^>]*>.*?</w:r>', p, flags=re.S):
        t = ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', r))
        if not t:
            continue
        sz = int(m.group(1)) if (m := re.search(r'<w:sz w:val="(\d+)"', r)) else 32
        maxsz = max(maxsz, sz)
        runs.append((t.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>'), sz / 2.0, '<w:b/>' in r, 'w:vertAlign' in r))
    if not _is_display_eq(p):
        # inline equations: 12 pt Cambria Math, measured as 15 pt of the body font (Cambria is wider)
        mt = ''.join(re.findall(r'<m:t[^>]*>([^<]*)</m:t>', p))
        if mt:
            runs.append((mt.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>'), 15.0, False, False))
    return dict(before=before, after=after, left=left, first=first, hang=hang, runs=runs, sz=maxsz or 32,
                keep='<w:keepNext/>' in p, brk='<w:pageBreakBefore/>' in p, numbered=numbered)


def para_lines(info, width=TEXT_W):
    w = text_width(info['runs'])
    if w <= 0:
        return 1
    return max(1, math.ceil((w + info['first']) * WRAP / (width - info['left'])))


def blocks(xml):
    """Body XML (a whole document.xml or a fragment) -> list of layout blocks."""
    if '<w:body>' in xml:
        xml = xml[xml.index('<w:body>'):]
    out = []
    for m in re.finditer(r'<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>', xml, flags=re.S):
        e = m.group(0)
        if e.startswith('<w:tbl>'):
            floating = '<w:tblpPr' in e
            grid = [float(x) / 20 for x in re.findall(r'<w:gridCol w:w="(\d+)"', e)]
            h = 0.0
            for row in re.findall(r'<w:tr>.*?</w:tr>', e, flags=re.S):
                rh = 0.0
                for c, cell in enumerate(re.findall(r'<w:tc>.*?</w:tc>', row, flags=re.S)):
                    ch = 0.0
                    for p in re.findall(r'<w:p[ >].*?</w:p>', cell, flags=re.S):
                        if '<w:drawing>' in p:
                            ch += float(re.search(r'<wp:extent cx="\d+" cy="(\d+)"', p).group(1)) / 12700
                        else:
                            i = para_info(p)
                            ch += para_lines(i, grid[min(c, len(grid) - 1)] - (0 if floating else 8)) * pitch(i['sz']) + i['before'] + i['after']
                    rh = max(rh, ch)
                h += rh + (0 if floating else 3.5)
            out.append(dict(kind='float' if floating else 'table', h=h + (8 if floating else 0), keep=not floating, brk=False, label='table'))
        elif '<w:drawing>' in e and '<wp:inline' in e:
            cy = float(re.search(r'<wp:extent cx="\d+" cy="(\d+)"', e).group(1)) / 12700
            i = para_info(e)
            out.append(dict(kind='fig', h=cy + i['before'] + i['after'], keep=True, brk=False, label='figure'))
        elif _is_display_eq(e):
            i = para_info(e)
            out.append(dict(kind='eq', h=(37.0 if '<m:f>' in e else 23.0) + i['before'] + i['after'], keep=False, brk=False, label='eq'))
        else:
            i = para_info(e)
            txt = ''.join(t for t, *_ in i['runs'])
            n = max(1, para_lines(i) + next((d for k, d in LINE_HINTS.items() if txt.startswith(k)), 0))
            out.append(dict(kind='para', lines=n, lp=pitch(i['sz']), before=i['before'], after=i['after'], h=n * pitch(i['sz']) + i['before'] + i['after'],
                            keep=i['keep'], brk=i['brk'], label=txt[:46], empty=not txt.strip(), numbered=i['numbered']))
    return out


def layout(bl, stop=None):
    """Lay out bl[0:stop]. Returns (page, y, gaps, marks); y is the filled height of the last page."""
    page, y = 1, 0.0
    gaps, marks = [], []
    stop = len(bl) if stop is None else stop
    i = 0
    while i < stop:
        b = bl[i]
        if b['brk'] and y > 0:
            gaps.append((page, PAGE_H - y, 'page break')); page += 1; y = 0.0
        # a chain of keep-with-next blocks starts on the page of the block that ends it
        j, need = i, 0.0
        while j < len(bl) and bl[j]['keep'] and j + 1 < len(bl):
            need += bl[j]['h']; j += 1
        last = bl[j] if j < len(bl) else None
        if last is not None and j > i:
            need += min(last['h'], 2 * last.get('lp', last['h'])) if last['kind'] == 'para' else last['h']
            if y + need > PAGE_H and y > 0:
                gaps.append((page, PAGE_H - y, b['label'])); page += 1; y = 0.0
        if re.match(r'(การทดลองที่ \d|ภาคผนวก|LAB 2\.1)', b['label']):
            marks.append((page, round(y / PAGE_H, 2), b['label'][:34]))
        if b['kind'] == 'para' and not b['keep']:
            lines, lp = b['lines'], b['lp']
            y += b['before'] if y > 0 else 0.0
            while lines > 0:
                fit = int((PAGE_H - y) // lp)
                if fit >= lines:
                    y += lines * lp; lines = 0
                else:
                    if fit >= 2 and lines - fit >= 2:
                        lines -= fit
                    elif fit >= 3 and lines - fit == 1:
                        lines -= fit - 1
                    page += 1; y = 0.0
            y += b['after']
        else:
            if y + b['h'] > PAGE_H and y > 0:
                gaps.append((page, PAGE_H - y, b['label'])); page += 1; y = 0.0
            y += b['h']
        i += 1
    return page, y, [g for g in gaps if g[1] > 30], marks


# --------------------------------------------------------------------------- placement


def _is_display_eq(x):
    """A numbered display equation (lab21_docx.eq_xml: centre and right tab stops); an equation inside
    running text is measured with its paragraph instead."""
    return '<m:oMath>' in x and 'w:val="center"' in x


def _is_eq(x):
    return _is_display_eq(x)


def _in_list(x):
    return '<w:numPr>' in x


def _movable(x):
    return not isinstance(x, (Head, Unit)) and '<w:pageBreakBefore/>' not in x and '<w:tblpPr' not in x


def _cut_ok(items, k):
    """May a figure be put in front of items[k]? Not between a paragraph and its equation, not inside a list."""
    if k >= len(items):
        return True
    if _is_eq(items[k]):
        return False
    return not (_in_list(items[k]) and k > 0 and _in_list(items[k - 1]) and not isinstance(items[k - 1], (Head, Unit)))


def _gap_before(items, metrics, k):
    """Empty height that the layout leaves in front of the unit items[k] (0 when it fits)."""
    s = k
    while s > 0 and isinstance(items[s - 1], Head):
        s -= 1
    flat = [b for x in items[:k + 1] for b in metrics[id(x)]]
    n_chain = sum(len(metrics[id(x)]) for x in items[s:k + 1])
    start = len(flat) - n_chain
    _, y, _, _ = layout(flat, start)
    if any(b['brk'] for b in flat[start:]):
        return 0.0
    need = sum(b['h'] for b in flat[start:])
    return 0.0 if y == 0 or y + need <= PAGE_H - SAFETY else PAGE_H - y


def _kind(x):
    return "table" if x.lstrip().startswith("<w:tbl>") else "figure"


def _label(x):
    m = re.search(r'(รูปที่|ตารางที่) [ก-ฮ.\d]+', re.sub(r'<[^>]+>', '', x))
    return m.group(0) if m else "unit"


def _place(items, metrics, pinned):
    """One pass in reading order. A figure or table that does not fit where it stands waits; the text
    behind it goes first and the figure follows as soon as it fits (figures and tables keep their
    order). At a heading the waiting ones are put down. Returns (order, moves, retry): retry is
    (unit, text item) when the unit should stand in front of that text item instead (case B)."""
    out, queue, moves = [], [], []
    for n, x in enumerate(items):
        nxt = items[n + 1] if n + 1 < len(items) else None
        if isinstance(x, Head) or (not isinstance(x, Unit) and not _movable(x)):
            if queue:
                u, pos, g0 = queue[0]
                if _gap_before(out + [u], metrics, len(out)) > ACT_ON and id(u) not in pinned:
                    k = 1                                   # B: in front of the text above the place where it stood
                    while pos - k >= 0 and _movable(out[pos - k]) and not isinstance(out[pos - k], Unit):
                        if _cut_ok(out, pos - k) and _gap_before(out[:pos - k] + [u], metrics, pos - k) <= ACT_ON:
                            return None, None, (u, out[pos - k])
                        k += 1
                for u, pos, g0 in queue:
                    moves.append((u, len(out) - pos, g0, _gap_before(out + [u], metrics, len(out))))
                    out.append(u)
                queue = []
            out.append(x)
        elif isinstance(x, Unit):
            g = 0.0 if id(x) in pinned else _gap_before(out + [x], metrics, len(out))
            if g > ACT_ON or any(_kind(u) == _kind(x) for u, _, _ in queue):
                queue.append((x, len(out), g))
            else:
                out.append(x)           # a table may pass a waiting figure (and the reverse): they are numbered separately
        else:
            out.append(x)
            if queue and not (nxt is not None and (_is_eq(nxt) or (_in_list(nxt) and _in_list(x)))):
                while queue and _gap_before(out + [queue[0][0]], metrics, len(out)) <= ACT_ON:
                    u, pos, g0 = queue.pop(0)
                    moves.append((u, len(out) - pos, g0, 0.0))
                    out.append(u)
    for u, pos, g0 in queue:
        out.append(u)
    return out, moves, None


def settle(items):
    """Reorder items (document body pieces: str, Head, Unit) so that text fills the gaps in front of
    figures and tables. Returns (new list, list of messages)."""
    if not available():
        return list(items), ["layout: Pillow or the TH Sarabun New fonts are missing, figures left where they are"]
    items = list(items)
    metrics = {id(x): blocks(x) for x in items}
    pinned, notes = set(), []
    while True:
        out, moves, retry = _place(items, metrics, pinned)
        if retry is None:
            break
        u, target = retry
        items.remove(u)
        k = next(i for i, x in enumerate(items) if x is target)
        items.insert(k, u)
        pinned.add(id(u))
        notes.append("layout: %s moved in front of the text above it" % _label(u))
    for u, n, g0, g1 in moves:
        if n:
            notes.append("layout: %s placed %d paragraph(s) later, gap %.0f -> %.0f pt" % (_label(u), n, g0, g1))
    return out, notes


def report(xml, verbose=False, out=sys.stdout):
    bl = blocks(xml)
    pages, y, gaps, marks = layout(bl)
    print(f'about {pages} pages (last page {y / PAGE_H:.0%} full)', file=out)
    for m in marks:
        print('  page %2d at %3.0f%%  %s' % (m[0], 100 * m[1], m[2]), file=out)
    inner = [g for g in gaps if g[2] != 'page break']
    print(f'  gaps in front of blocks that did not fit: {len(inner)}, {sum(g[1] for g in inner) / PAGE_H:.1f} pages in all', file=out)
    if verbose:
        for g in gaps:
            print('    page %2d: %5.0f pt (%2.0f%%) before %s' % (g[0], g[1], 100 * g[1] / PAGE_H, g[2]), file=out)
    return pages


if __name__ == '__main__':
    report(zipfile.ZipFile(sys.argv[1]).read('word/document.xml').decode('utf8'), '-v' in sys.argv)

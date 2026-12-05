"""Port text edits from a Google-Docs round-tripped .docx (NEW) into the original
Word-built .docx (OLD), keeping OLD's formatting.

Unchanged paragraphs/tables keep OLD's XML. Changed paragraphs get OLD's paragraph
properties and base run properties, with NEW's text, bold/italic/sub/sup and equations.
"""
import sys, copy, difflib, collections, re
sys.path.insert(0, '.')
from blocks import W, M, text, load, sig
from lxml import etree

old_xml, new_xml, out_xml = sys.argv[1:4]
od, ob, O = load(old_xml)
nd, nb, N = load(new_xml)
log = []

# ---------- math lookup from OLD: text of oMath -> element ----------
def mtext(e):
    return ''.join(t.text or '' for t in e.iter(M + 't'))
old_math = {}
for om in ob.iter(M + 'oMath'):
    old_math.setdefault(mtext(om), om)
MATH_RPR = None
for r in ob.iter(M + 'r'):
    rp = r.find(W + 'rPr')
    if rp is not None and rp.find(W + 'rFonts') is not None:
        MATH_RPR = rp; break

def fix_math(om):
    """Return a math element in OLD's style."""
    t = mtext(om)
    if t in old_math:
        return copy.deepcopy(old_math[t])
    om = copy.deepcopy(om)
    for r in om.iter(M + 'r'):
        rp = r.find(W + 'rPr')
        if rp is not None: r.remove(rp)
        mt = r.find(M + 't')
        idx = list(r).index(mt) if mt is not None else len(r)
        r.insert(idx, copy.deepcopy(MATH_RPR))
        # multi-letter subscripts upright, as in the original builder
        par = r.getparent()
        if par is not None and par.tag == M + 'sub' and mt is not None and len((mt.text or '').strip()) > 1 \
                and r.find(M + 'rPr') is None:
            mrp = etree.Element(M + 'rPr'); etree.SubElement(mrp, M + 'nor')
            r.insert(0, mrp)
    for c in om.iter(M + 'ctrlPr'):
        for x in list(c): c.remove(x)
        c.append(copy.deepcopy(MATH_RPR))
    log.append(('math-normalised', t))
    return om

FLAGS = ('b', 'bCs', 'i', 'iCs', 'u', 'vertAlign', 'strike')

def base_rpr(p):
    """Most common run rPr (without emphasis flags) of an OLD paragraph."""
    c = collections.Counter(); keep = {}
    for r in p.iter(W + 'r'):
        if r.find(W + 't') is None or r.getparent().tag.startswith(M): continue
        rp = r.find(W + 'rPr')
        rp = copy.deepcopy(rp) if rp is not None else etree.Element(W + 'rPr')
        for f in FLAGS + ('color', 'highlight'):
            for x in rp.findall(W + f): rp.remove(x)
        k = etree.tostring(rp); c[k] += len(''.join(t.text or '' for t in r.iter(W + 't'))); keep[k] = rp
    if not c:
        pr = p.find(f'{W}pPr/{W}rPr')
        return copy.deepcopy(pr) if pr is not None else etree.Element(W + 'rPr')
    return keep[c.most_common(1)[0][0]]

def on(rp, f):
    if rp is None: return None
    x = rp.find(W + f)
    if x is None: return None
    v = x.get(W + 'val')
    if f in ('vertAlign', 'u'): return v if v not in (None, 'none', 'baseline') else None
    return None if v in ('0', 'false') else '1'

ORDER = ['rStyle','rFonts','b','bCs','i','iCs','caps','smallCaps','strike','dstrike','outline','shadow','emboss','imprint','noProof','snapToGrid','vanish','webHidden','color','spacing','w','kern','position','sz','szCs','highlight','u','effect','bdr','shd','fitText','vertAlign','rtl','cs','em','lang','eastAsianLayout','specVanish','oMath']
def ordered(rp):
    kids = sorted(list(rp), key=lambda e: ORDER.index(etree.QName(e).localname) if etree.QName(e).localname in ORDER else 99)
    for k in list(rp): rp.remove(k)
    for k in kids: rp.append(k)
    return rp

def make_run(nr, base):
    r = etree.Element(W + 'r')
    rp = copy.deepcopy(base)
    nrp = nr.find(W + 'rPr')
    for f in FLAGS:
        v = on(nrp, f)
        if v:
            e = etree.SubElement(rp, W + f)
            if f in ('vertAlign', 'u'): e.set(W + 'val', v)
    r.append(ordered(rp))
    for ch in nr:
        if ch.tag == W + 'rPr': continue
        if ch.tag in (W + 't', W + 'tab', W + 'br', W + 'noBreakHyphen', W + 'sym'):
            r.append(copy.deepcopy(ch))
        elif ch.tag in (W + 'drawing', '{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent'):
            raise RuntimeError('drawing in changed paragraph: ' + text(nr.getparent())[:60])
    return r

def port_para(op, np_):
    """OLD pPr + base rPr, NEW content."""
    p = etree.Element(W + 'p')
    for k, v in op.attrib.items():
        if 'paraId' not in k and 'textId' not in k: p.set(k, v)
    ppr = op.find(W + 'pPr')
    if ppr is not None: p.append(copy.deepcopy(ppr))
    base = base_rpr(op)
    def walk(parent, dest):
        for ch in parent:
            if ch.tag == W + 'r':
                if ch.find(W + 't') is None and ch.find(W + 'tab') is None and ch.find(W + 'br') is None: continue
                dest.append(make_run(ch, base))
            elif ch.tag == M + 'oMath':
                dest.append(fix_math(ch))
            elif ch.tag == M + 'oMathPara':
                mp = etree.SubElement(dest, M + 'oMathPara')
                for om in ch.iter(M + 'oMath'): mp.append(fix_math(om))
            elif ch.tag in (W + 'hyperlink', W + 'smartTag', W + 'ins', W + 'sdt', W + 'sdtContent', W + 'fldSimple'):
                walk(ch, dest)
            elif ch.tag in (W + 'pPr', W + 'bookmarkStart', W + 'bookmarkEnd', W + 'proofErr', W + 'del'):
                pass
            else:
                log.append(('skipped-node', etree.QName(ch).localname, text(np_)[:40]))
    walk(np_, p)
    # merge adjacent runs with identical rPr
    prev = None
    for ch in list(p):
        if ch.tag == W + 'r' and prev is not None and prev.tag == W + 'r' and \
           etree.tostring(prev.find(W + 'rPr')) == etree.tostring(ch.find(W + 'rPr')) and \
           len(prev) == 2 and len(ch) == 2 and prev[1].tag == W + 't' and ch[1].tag == W + 't':
            prev[1].text = (prev[1].text or '') + (ch[1].text or '')
            prev[1].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            p.remove(ch); continue
        prev = ch
    return p

def best_old(np_, olds):
    t = text(np_).strip()
    def score(op):
        return difflib.SequenceMatcher(None, text(op).strip(), t, autojunk=False).ratio()
    cands = [o for o in olds if o.tag == W + 'p']
    # captions map to captions
    for key in ('รูปที่', 'ตารางที่'):
        if t.startswith(key):
            cc = [o for o in cands if text(o).strip().startswith(key)]
            if cc: cands = cc
    if not t.startswith(('รูปที่', 'ตารางที่')):
        nc = [o for o in cands if not text(o).strip().startswith(('รูปที่', 'ตารางที่'))]
        if nc: cands = nc
    return max(cands, key=score) if cands else None

def port_seq(olds, news, ctx):
    """Align two lists of blocks; return the new list of OLD-styled elements."""
    so = [sig(b) for b in olds]; sn = [sig(b) for b in news]
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, so, sn, autojunk=False).get_opcodes():
        if tag == 'equal':
            out += olds[i1:i2]; continue
        ob_, nb_ = olds[i1:i2], news[j1:j2]
        # tables: pair them in order
        ot = [b for b in ob_ if b.tag == W + 'tbl']; nt = [b for b in nb_ if b.tag == W + 'tbl']
        ti = 0
        for nbk in nb_:
            if nbk.tag == W + 'tbl':
                out.append(port_table(ot[ti], nbk) if ti < len(ot) else None); ti += 1
                continue
            if not text(nbk).strip() and nbk.find('.//' + W + 'drawing') is None:
                # blank line added in Google Docs: drop unless OLD had one here
                if any(o.tag == W + 'p' and not text(o).strip() for o in ob_):
                    out.append(next(o for o in ob_ if o.tag == W + 'p' and not text(o).strip()))
                else:
                    log.append(('dropped-blank', ctx, text(news[j1 - 1] if j1 else nbk)[:50]))
                continue
            op = best_old(nbk, ob_)
            if op is None:
                op = olds[i1 - 1] if i1 > 0 else olds[0]
                log.append(('no-old-match', ctx, text(nbk)[:60]))
            out.append(port_para(op, nbk))
            log.append(('ported', ctx, text(nbk)[:70]))
        for o in ob_:
            if o.tag == W + 'p' and tag == 'delete':
                log.append(('deleted', ctx, text(o)[:70]))
    return [b for b in out if b is not None]

def port_table(ot, nt):
    ot = copy.deepcopy(ot)
    orows = ot.findall(W + 'tr'); nrows = nt.findall(W + 'tr')
    assert len(orows) == len(nrows), 'row count changed'
    ocols = len(orows[0].findall(W + 'tc')); ncols = len(nrows[0].findall(W + 'tc'))
    if ncols < ocols:
        oh = [text(c).strip() for c in orows[0].findall(W + 'tc')]
        nh = [text(c).strip() for c in nrows[0].findall(W + 'tc')]
        gone = [i for i, h in enumerate(oh) if h not in nh]
        assert len(gone) == ocols - ncols, (oh, nh)
        grid = ot.find(f'{W}tblGrid').findall(W + 'gridCol')
        total = sum(int(g.get(W + 'w')) for g in grid)
        for i in sorted(gone, reverse=True):
            ot.find(f'{W}tblGrid').remove(grid[i])
            for tr in orows: tr.remove(tr.findall(W + 'tc')[i])
        grid = ot.find(f'{W}tblGrid').findall(W + 'gridCol')
        rest = sum(int(g.get(W + 'w')) for g in grid)
        for k, g in enumerate(grid):
            w_ = round(int(g.get(W + 'w')) * total / rest); g.set(W + 'w', str(w_))
            for tr in orows:
                tcw = tr.findall(W + 'tc')[k].find(f'{W}tcPr/{W}tcW')
                if tcw is not None and tcw.get(W + 'type') == 'dxa': tcw.set(W + 'w', str(w_))
        log.append(('table-columns-removed', [oh[i] for i in gone]))
    for orow, nrow in zip(orows, nrows):
        for oc, nc in zip(orow.findall(W + 'tc'), nrow.findall(W + 'tc')):
            if text(oc).strip() == text(nc).strip(): continue
            op = [b for b in oc if b.tag in (W + 'p', W + 'tbl')]
            np_ = [b for b in nc if b.tag in (W + 'p', W + 'tbl')]
            new = port_seq(op, np_, 'cell')
            for b in op: oc.remove(b)
            for b in new: oc.append(b)
    return ot

result = port_seq(O, N, 'body')
sect = ob.find(W + 'sectPr')
for b in list(ob):
    if b.tag in (W + 'p', W + 'tbl'): ob.remove(b)
for b in result: ob.insert(list(ob).index(sect), b)
od.write(out_xml, xml_declaration=True, encoding='UTF-8', standalone=True)
for l in log: print(*l)

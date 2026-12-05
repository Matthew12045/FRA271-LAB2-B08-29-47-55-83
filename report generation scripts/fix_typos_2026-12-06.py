#!/usr/bin/env python3
"""Four typos found by the criteria review of 6 Dec 2026 (the user asked to fix the typos only):
  p.14  สามรถ             -> สามารถ
  p.25  ที่Current Limit   -> ที่ Current Limit
  p.40  เนื่องจากมามีลูป    -> เนื่องจากมีลูป   (a stray "มา" from a Google Docs edit)
  p.46  70 KHz            -> 70 kHz
Each old text must occur exactly once in the document; nothing else is changed.
usage: fix_typos_2026-12-06.py IN.docx OUT.docx
"""
import sys, zipfile
from lxml import etree

SRC, OUT = sys.argv[1], sys.argv[2]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
SP = '{http://www.w3.org/XML/1998/namespace}space'
FIXES = [('โดยสามรถสังเกต', 'โดยสามารถสังเกต'),
         ('DRV8825 ที่Current Limit', 'DRV8825 ที่ Current Limit'),
         ('เนื่องจากมามีลูปควบคุมความเร็ว', 'เนื่องจากมีลูปควบคุมความเร็ว'),
         ('(70 KHz)', '(70 kHz)')]

z = zipfile.ZipFile(SRC)
doc = etree.fromstring(z.read('word/document.xml'))
pars = list(doc.iter(W + 'p'))


def replace_once(old, new):
    hits = []
    for p in pars:
        ts = list(p.iter(W + 't'))
        full = ''.join(t.text or '' for t in ts)
        if old in full:
            assert full.count(old) == 1, (old, full.count(old))
            hits.append((p, ts, full.find(old)))
    assert len(hits) == 1, (old, len(hits))
    p, ts, i = hits[0]
    pos, first = 0, True
    for t in ts:
        s = t.text or ''
        a, b = pos, pos + len(s)
        lo, hi = max(a, i), min(b, i + len(old))
        if lo < hi:
            t.text = s[:lo - a] + (new if first else '') + s[hi - a:]
            t.set(SP, 'preserve'); first = False
        pos = b
    assert not first
    full = ''.join(t.text or '' for t in p.iter(W + 't'))
    assert new in full and old not in full, old
    print('fixed:', old, '->', new)


for old, new in FIXES:
    replace_once(old, new)

xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
z.close()
print('wrote', OUT)

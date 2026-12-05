#!/usr/bin/env python3
"""Lab 2.2 Exp 1 theory paragraph: two soft line breaks (from the Google Docs edit) leave a stretched
line and an empty line in the middle of the paragraph. Turn them into a real paragraph break.
usage: split_softbreak_theory.py IN.docx OUT.docx
"""
import sys, copy, zipfile
from lxml import etree
IN, OUT = sys.argv[1:3]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
z = zipfile.ZipFile(IN)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')
txt = lambda e: ''.join(t.text or '' for t in e.iter(W + 't'))
hits = [p for p in body if p.tag == W + 'p' and txt(p).startswith('Stepper Motor เป็นมอเตอร์แบบ Synchronous')]
assert len(hits) == 1
p = hits[0]
kids = [c for c in p if c.tag != W + 'pPr']
brs = [i for i, c in enumerate(kids) if c.tag == W + 'r' and c.find(W + 'br') is not None]
assert len(brs) == 2 and brs[1] == brs[0] + 1, brs
first, second = kids[brs[0]], kids[brs[1]]
assert txt(first).rstrip().endswith('ต่อรอบ') and txt(second).strip() == ''
first.remove(first.find(W + 'br'))
t = first.find(W + 't'); t.text = t.text.rstrip()
new = etree.Element(W + 'p')
new.append(copy.deepcopy(p.find(W + 'pPr')))
p.remove(second)
for c in kids[brs[1] + 1:]:
    new.append(c)          # moves the runs after the breaks into the new paragraph
last = [c for c in new if c.tag == W + 'r' and c.find(W + 't') is not None][-1]
lt = last.findall(W + 't')[-1]; lt.text = lt.text.rstrip()
body.insert(list(body).index(p) + 1, new)
xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
print('split after:', txt(p)[-50:]); print('new paragraph:', txt(new)[:60])

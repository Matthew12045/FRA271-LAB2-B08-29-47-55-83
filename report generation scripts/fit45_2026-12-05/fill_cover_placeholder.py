#!/usr/bin/env python3
"""Replace the one remaining cover placeholder line with a member's name and student ID.
usage: fill_cover_placeholder.py FILE.docx "NAME ID"      (edits FILE.docx in place)
"""
import sys, re, zipfile, shutil, tempfile, os
from lxml import etree
PATH, LINE = sys.argv[1], sys.argv[2]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
PLACEHOLDER = 'นาย/นางสาว xxx xxx 673405000xx'
z = zipfile.ZipFile(PATH)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')
txt = lambda e: ''.join(t.text or '' for t in e.iter(W + 't'))
ph = [p for p in body if p.tag == W + 'p' and re.sub(r'\s+', ' ', txt(p)).strip() == PLACEHOLDER]
assert len(ph) == 1, len(ph)
ts = list(ph[0].iter(W + 't'))
ts[0].text = LINE
for t in ts[1:]:
    t.getparent().remove(t)
xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
fd, tmp = tempfile.mkstemp(suffix='.docx', dir=os.path.dirname(os.path.abspath(PATH))); os.close(fd)
with zipfile.ZipFile(tmp, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
z.close()
shutil.move(tmp, PATH)
print('cover line set in', PATH)

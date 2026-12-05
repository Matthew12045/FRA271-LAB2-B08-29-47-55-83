#!/usr/bin/env python3
"""Port the teammates' Drive edits of 5 Dec 2026 23:19 (B08_lab2_report.docx, id 1oa1QL…) onto a
local Word-built copy, keeping the local formatting. Three edits:
  1. cover: member names in place of two placeholder lines (one placeholder line is left, as on Drive)
  2. Lab 2.1 Exp 3 theory: "(ประมาณ 1.3 ms จากการ Fit Ripple)" removed after τ = L/R
  3. Lab 2.1 Exp 3 results: the sentence on measured ripple from 2 kHz up reworded
     (with the wording the user chose over the Drive one, see NEW below)
usage: port_drive_edits_1619.py LOCAL_IN.docx DRIVE.docx OUT.docx   (names are read from DRIVE.docx)
"""
import sys, copy, re, zipfile
from lxml import etree
IN, DRIVE, OUT = sys.argv[1:4]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
SP = '{http://www.w3.org/XML/1998/namespace}space'
PLACEHOLDER = 'นาย/นางสาว xxx xxx 673405000xx'
def txt(e): return ''.join((t.text or '') for t in e.iter() if t.tag in (W + 't', M + 't'))
def norm(s): return re.sub(r'\s+', ' ', s.replace(' ', ' ')).strip()
def flex(s): return re.escape(s).replace(r'\ ', '[  ]')

# names from the Drive file: the lines between "Name" and "Objectives" that are not placeholders
dbody = etree.fromstring(zipfile.ZipFile(DRIVE).read('word/document.xml')).find(W + 'body')
dl = [norm(txt(p)) for p in dbody if p.tag == W + 'p']
cover = dl[dl.index('Name') + 1: dl.index('Objectives')]
names = [c for c in cover if c and c != PLACEHOLDER]
assert len(names) == 3 and cover.count(PLACEHOLDER) == 1, cover

z = zipfile.ZipFile(IN)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')

# 1. cover
ph = [p for p in body if p.tag == W + 'p' and norm(txt(p)) == PLACEHOLDER]
assert len(ph) == 3, len(ph)
def set_text(p, s):
    ts = list(p.iter(W + 't')); ts[0].text = s; ts[0].set(SP, 'preserve')
    for t in ts[1:]: t.getparent().remove(t)
set_text(ph[1], names[0]); set_text(ph[2], names[1])
extra = copy.deepcopy(ph[2]); set_text(extra, names[2])
body.insert(list(body).index(ph[2]) + 1, extra)

# 2. Lab 2.1 Exp 3 theory
p = [p for p in body if p.tag == W + 'p' and txt(p).startswith('PWM (Pulse Width Modulation) คือการควบคุมความเร็ว')]
assert len(p) == 1; p = p[0]
kids = list(p)
i = next(i for i, c in enumerate(kids) if c.tag == W + 'r' and norm(txt(c)) == '(ประมาณ')
assert kids[i + 1].tag == M + 'oMath' and norm(txt(kids[i + 1])).replace(' ', '') == '1.3ms', txt(kids[i + 1])
t = kids[i + 2].find(W + 't')
assert norm(t.text).startswith('จากการ Fit Ripple) หากคาบ PWM'), t.text
t.text = ' ' + re.sub(r'^\s*' + flex('จากการ Fit Ripple)') + r'\s*', '', t.text); t.set(SP, 'preserve')
p.remove(kids[i]); p.remove(kids[i + 1])

# 3. Lab 2.1 Exp 3 results
p = [p for p in body if p.tag == W + 'p' and txt(p).startswith('จากการทดลองพบว่ากระแสเพิ่มขึ้นตาม Duty')]
assert len(p) == 1; p = p[0]
OLD = ('ทั้งนี้ ค่า Ripple ที่วัดได้ต่ำกว่าจริงเนื่องจากบอร์ดเฉลี่ยกระแสช่วงละประมาณ 3.1 ms (ตารางที่ ก.3) '
       'และสุ่มที่ 1 kHz จึงวัดไม่ได้ตั้งแต่ 2 kHz ขึ้นไป')
# Drive wording: 'และลดลงจนเข้าใกล้ 0 A ตั้งแต่ความถี่ 2 kHz ขึ้นไป (ภายใต้การสุ่มสัญญาณที่ 1 kHz)'.
# The user chose this wording instead (5 Dec 2026): it keeps the reason the reading goes to zero,
# which the discussion (about 0.5 A at 2 kHz from the RL model) and Experiment 4 rely on.
NEW = ('และค่าที่วัดได้ลดลงจนเข้าใกล้ 0 A ตั้งแต่ 2 kHz ขึ้นไป เพราะบอร์ดเฉลี่ยกระแสช่วงละประมาณ 3.1 ms '
       'และสุ่มที่ 1 kHz จึงมองไม่เห็น Ripple ในย่านนี้ (ตารางที่ ก.3)')
done = 0
for t in p.iter(W + 't'):
    if re.search(flex(OLD), t.text or ''):
        t.text = re.sub(flex(OLD), lambda m: NEW, t.text); done += 1
assert done == 1, done

xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
print('ported 3 edits ->', OUT)

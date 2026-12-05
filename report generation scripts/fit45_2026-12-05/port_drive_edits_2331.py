#!/usr/bin/env python3
"""Port the teammates' Drive edits of 5 Dec 2026 23:31, as they stood after their 23:35 save (Lab 2.1 Experiment 3: results on efficiency,
summary, suggestion) onto a local Word-built copy, keeping the local formatting and equations.
Not ported: their shorter ripple sentence in the results (the user chose another wording, see
port_drive_edits_1619.py) and the cover name (already filled in locally).
usage: port_drive_edits_2331.py FILE.docx        (edits FILE.docx in place)
"""
import sys, re, copy, zipfile, shutil, tempfile, os
from lxml import etree
PATH = sys.argv[1]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
SP = '{http://www.w3.org/XML/1998/namespace}space'
def txt(e): return ''.join((t.text or '') for t in e.iter() if t.tag in (W + 't', M + 't'))
def flex(s): return re.escape(s).replace(r'\ ', '[  ]')
def one(start):
    hits = [p for p in body if p.tag == W + 'p' and txt(p).startswith(start)]
    assert len(hits) == 1, (start, len(hits)); return hits[0]
def runs(p): return [c for c in p if c.tag == W + 'r' and c.find(W + 't') is not None]
def sub(r, old, new):
    t = r.find(W + 't'); assert len(re.findall(flex(old), t.text)) == 1, (old, t.text[:60])
    t.text = re.sub(flex(old), lambda m: new, t.text); t.set(SP, 'preserve')
def settext(r, s):
    t = r.find(W + 't'); t.text = s; t.set(SP, 'preserve')

z = zipfile.ZipFile(PATH)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')

# results: efficiency
p = one('ประสิทธิภาพสูงสุดเพิ่มขึ้นตาม Duty Cycle จนถึง 48.7%')
kids = [c for c in p if c.tag != W + 'pPr']
assert [c.tag.split('}')[1] for c in kids] == ['r', 'oMath', 'r', 'oMath', 'r'], [c.tag for c in kids]
sub(kids[0], 'ค่าในรูปยังไม่รวม Copper Loss จาก Ripple ของกระแส (',
    'ค่าในรูปคำนวณจากค่าเฉลี่ยจึงยังไม่รวม Copper Loss จาก Current Ripple (')
assert txt(kids[2]).strip() == ') เมื่อนำ' and txt(kids[3]).strip() == 'σi'
settext(kids[2], ') เมื่อนำผลส่วนนี้มาพิจารณาด้วย ประสิทธิภาพในช่วงความถี่ต่ำจะลดลงเนื่องจากกระแสมี Ripple สูง '
                 'ขณะที่ตั้งแต่ความถี่ 2 kHz ขึ้นไป Ripple เข้าใกล้ 0 A กำลังสูญเสียส่วนนี้จึงแทบเป็นศูนย์ '
                 'ทำให้ประสิทธิภาพจริงสูงสุดอยู่ในช่วงความถี่ 2–5 kHz โดย Duty 30% และ 70% มีแนวโน้มเดียวกัน')
p.remove(kids[3]); p.remove(kids[4])

# summary
p = one('จากการทดลองพบว่าความเร็ว No-load เพิ่มขึ้นเป็นเส้นตรงตาม Duty Cycle')
r = runs(p); assert len(r) == 1
sub(r[0], 'และเมื่อรวม Copper Loss จาก Ripple ด้วยแบบจำลอง RL พบว่าในช่วง Duty 30–70% ประสิทธิภาพต่ำที่สุดที่ 200 Hz '
          'และสูงที่สุดในช่วง 2–5 kHz ดังนั้นช่วงความถี่ PWM ที่เหมาะสมกับการใช้งานมอเตอร์ชุดนี้จึงอยู่ที่ 2–10 kHz',
    'และเมื่อรวม Copper Loss จาก Current Ripple ร่วมด้วย ประสิทธิภาพในช่วงความถี่ต่ำจะลดลง '
    'ขณะที่ความถี่สูงซึ่งมี Ripple ต่ำจะแทบไม่ได้รับผลกระทบ ดังนั้นช่วงความถี่ PWM ที่เหมาะสมกับการใช้งานมอเตอร์ชุดนี้'
    'จึงอยู่ที่ 2–10 kHz')
t = r[0].find(W + 't'); t.text = t.text.rstrip()

# suggestion
p = one('ควรสลับลำดับความถี่และอุ่นเครื่องให้ความเร็วคงที่ก่อนบันทึก')
kids = [c for c in p if c.tag != W + 'pPr']
assert [c.tag.split('}')[1] for c in kids] == ['r', 'oMath'], [c.tag for c in kids]
# the 23:35 save put the first part of this line back as it was; only the tail after the formula is new
tail = copy.deepcopy(kids[0]); settext(tail, ' เพื่อให้ครอบคลุมกำลังสูญเสียจาก Current Ripple ได้แม่นยำขึ้น')
p.append(tail)

xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
fd, tmp = tempfile.mkstemp(suffix='.docx', dir=os.path.dirname(os.path.abspath(PATH))); os.close(fd)
with zipfile.ZipFile(tmp, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
z.close(); shutil.move(tmp, PATH)
print('ported 23:31 edits ->', PATH)

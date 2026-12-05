#!/usr/bin/env python3
"""Lab 2.1, Experiment 3 (6 Dec 2026, on the user's request):
  1. efficiency paragraph: "Ripple เข้าใกล้ 0 A" -> "Ripple มีขนาดเล็ก"
  2. the electrical time constant L/R and the RL-model ripple estimates leave the body (the Lab 2.1
     criteria name neither) and go to a new section ก.2 of ภาคผนวก ก, placed before the data-check
     section, which becomes ก.3 (there it fills the empty lower half of the page before ตารางที่ ก.3,
     so the appendix keeps its page count; at the end of ภาคผนวก ก it added a page). The body keeps
     one qualitative sentence in the theory and one in the discussion, each pointing to ภาคผนวก ก.2.
     Units of the two moved values are taken out of the equations (2.9 mH, 1.3 ms).
Not touched: the measured ripple in the results (รูปที่ 8, 9 and the ripple sentence), the R·σi² terms
in the efficiency discussion, and Experiment 4 (สมการที่ 12, the SM against LAP ripple comparison).
The equations of the moved text are moved as they are (OMML), not retyped.
usage: move_lr_ripple_to_appendix.py IN.docx OUT.docx
"""
import sys, re, copy, zipfile
from lxml import etree

SRC, OUT = sys.argv[1], sys.argv[2]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
SP = '{http://www.w3.org/XML/1998/namespace}space'


def txt(e): return ''.join((t.text or '') for t in e.iter() if t.tag in (W + 't', M + 't'))
def flex(s): return re.escape(s).replace(r'\ ', '[  ]')


def one(start):
    hits = [p for p in body if p.tag == W + 'p' and txt(p).strip().startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def kids(p): return [c for c in p if c.tag != W + 'pPr']
def kind(c): return c.tag.split('}')[1]


def settext(r, s):
    t = r.find(W + 't'); t.text = s; t.set(SP, 'preserve')


def run_like(r, s):
    n = copy.deepcopy(r); settext(n, s); return n


def cut(s, pattern):
    """split s at the one place where pattern matches; returns (before, after)"""
    m = list(re.finditer(flex(pattern), s)); assert len(m) == 1, (pattern, len(m), s[:80])
    return s[:m[0].start()], s[m[0].end():]


z = zipfile.ZipFile(SRC)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')

# ---- 1. results, efficiency paragraph
p = one('ประสิทธิภาพสูงสุดเพิ่มขึ้นตาม Duty Cycle จนถึง 48.7%')
k = kids(p); assert [kind(c) for c in k] == ['r', 'oMath', 'r'], [kind(c) for c in k]
a, b = cut(txt(k[2]), 'Ripple เข้าใกล้ 0 A')
settext(k[2], a + 'Ripple มีขนาดเล็ก' + b)

# ---- 2a. theory paragraph: the RL / time-constant sentences leave the body
p = one('PWM (Pulse Width Modulation) คือการควบคุมความเร็ว')
k = kids(p)
i = next(n for n, c in enumerate(k) if kind(c) == 'r' and 'ขดลวดมอเตอร์ทำหน้าที่เป็นวงจร' in txt(c))
seq = k[i:i + 9]
assert [kind(c) for c in seq] == ['r', 'oMath', 'r', 'oMath', 'r', 'oMath', 'r', 'oMath', 'r'], [kind(c) for c in seq]
assert [txt(c) for c in (seq[1], seq[3], seq[5], seq[7])] == ['RL', 'τ=L/R', 'τ', 'TOFF'], [txt(c) for c in seq]
head, _ = cut(txt(seq[0]), 'ในด้านการตอบสนอง ขดลวดมอเตอร์ทำหน้าที่เป็นวงจร ')
moved_tail, keep_tail = cut(txt(seq[6]), ' ทั้งนี้ สำหรับไดรเวอร์ MDD20A')
assert moved_tail.endswith('ความเร็วจึงเรียบกว่ากระแส'), moved_tail[-40:]
th_rl, th_r1, th_tau, th_r2, th_tau2 = seq[1], seq[2], seq[3], seq[4], seq[5]
th_tailrun = run_like(seq[6], moved_tail)
for c in seq[1:6]:
    p.remove(c)
settext(seq[0], head + 'ในด้านการตอบสนอง เมื่อคาบ PWM ยาวกว่าค่าคงตัวเวลาของมอเตอร์ กระแสและความเร็วจะเพิ่มขึ้นและลดลง'
                       'ในทุกคาบทำให้เกิด Ripple สูง แต่เมื่อคาบสั้นกว่ามาก ขดลวดและความเฉื่อยของโรเตอร์จะช่วยเฉลี่ยให้กระแส'
                       'และความเร็วเรียบขึ้น (ค่าคงตัวเวลาทางไฟฟ้าและแบบจำลองของ Ripple แสดงในภาคผนวก ก.2)')
settext(seq[6], ' ทั้งนี้ สำหรับไดรเวอร์ MDD20A' + keep_tail)
base_run = seq[0]

# ---- 2b. discussion paragraph: L/R = 1.3 ms and the RL-model estimates leave the body
p = one('ในด้านผลของความถี่ PWM ที่ 5–10 Hz')
k = kids(p)
assert [kind(c) for c in k[:8]] == ['r', 'oMath', 'r', 'oMath', 'r', 'oMath', 'r', 'oMath'], [kind(c) for c in k]
assert [txt(c).replace(' ', '') for c in (k[1], k[3], k[5])] == ['L/R≈1.3ms', 'RL', 'L≈2.9mH'], [txt(c) for c in k[:6]]
d_head, _ = cut(txt(k[0]), 'แต่คาบยังยาวกว่าค่าคงตัวเวลาทางไฟฟ้า ')
d_lr, d_rl, d_L = k[1], k[3], k[5]
est, d_keep = cut(txt(k[6]), ' สำหรับจุดที่ความเร็ว Duty 50% ที่ 20 kHz')
assert est.startswith(', ตารางที่ ก.3) ประมาณ Peak-to-Peak Ripple') and est.endswith('0.05 A ที่ 20 kHz'), est
est = est[len(', ตารางที่ ก.3)'):]
for c in k[1:6]:
    p.remove(c)
settext(k[0], d_head.lstrip() + 'แต่กระแสยังเป็นพัลส์และเพิ่ม Copper Loss และเมื่อความถี่สูงขึ้น Ripple ของกระแส'
                                 'จะเล็กลงตามลำดับ (ภาคผนวก ก.2)')
settext(k[6], ' สำหรับจุดที่ความเร็ว Duty 50% ที่ 20 kHz' + d_keep)

# ---- 3. new section ก.2 before the data-check section, which becomes ก.3
head_src = one('ก.2 การตรวจสอบข้อมูลและข้อมูลเพิ่มเติม')
para_src = one('ก่อนวิเคราะห์ ได้ตรวจสอบข้อมูลที่บันทึกกับทฤษฎี')
assert not any(txt(q).strip().startswith('ก.3 ') for q in body if q.tag == W + 'p')

heading = copy.deepcopy(head_src)
hr = [c for c in heading if c.tag == W + 'r']; assert len(hr) == 1
settext(hr[0], 'ก.2 ค่าคงตัวเวลาทางไฟฟ้าของขดลวดและ Ripple ของกระแส (การทดลองที่ 3)')
hr0 = [c for c in head_src if c.tag == W + 'r']; assert len(hr0) == 1
settext(hr0[0], 'ก.3 การตรวจสอบข้อมูลและข้อมูลเพิ่มเติม')


def unit_out(om, value, unit):
    """the last math run holds value and unit together: keep the value in the equation"""
    last = om.findall(M + 'r')[-1].find(M + 't')
    assert last.text.replace(' ', '') == value + unit, last.text
    last.text = value


unit_out(d_L, '2.9', 'mH')
unit_out(d_lr, '1.3', 'ms')


def new_para(parts):
    q = etree.SubElement(body, W + 'p'); body.remove(q)
    q.append(copy.deepcopy(para_src.find(W + 'pPr')))
    for part in parts:
        q.append(run_like(base_run, part) if isinstance(part, str) else part)
    return q


p1 = new_para(['ขดลวดมอเตอร์ทำหน้าที่เป็นวงจร ', th_rl, th_r1, th_tau, th_r2, th_tau2, th_tailrun])
p2 = new_para(['จากการ Fit ในตารางที่ ก.3 ได้ ', d_L, ' mH และ ', d_lr,
               ' ms ที่ความถี่ PWM 50–200 Hz คาบ PWM จึงยังยาวกว่าค่าคงตัวเวลาทางไฟฟ้า กระแสยังเป็นพัลส์และเพิ่ม '
               'Copper Loss เมื่อความถี่สูงขึ้น แบบจำลอง ', d_rl,
               est + ' ซึ่งบอร์ดวัดไม่ได้เพราะเฉลี่ยกระแสช่วงละประมาณ 3.1 ms'])
at = list(body).index(head_src)
for n, q in enumerate((heading, p1, p2)):
    body.insert(at + n, q)

xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
z.close()
print('wrote', OUT)

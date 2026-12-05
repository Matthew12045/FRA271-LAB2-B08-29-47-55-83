#!/usr/bin/env python3
"""Trial (5 Dec 2026): move Speed Ripple / FFT / Low-Pass Filter analysis of Lab 2.2 Experiment 1
out of the report body into a new appendix section ข.3.

usage: move_ripple_to_appendix.py SRC.docx FIG_DIR OUT.docx

Kept in the body: the six-mode speed trace (รูปที่ 19, one panel), speed against STEP frequency
(รูปที่ 20, one panel), the speed columns of ตารางที่ 5 and 6, ตารางที่ 7, and a short comparison of
the motion of each mode at equal shaft speed (Lab 2.2 criteria 3 and 7).
Moved to ภาคผนวก ข.3: FFT paragraph, LPF evaluation, ripple columns of ตารางที่ 5 (as ตารางที่ ข.7),
the three-panel figure (as รูปที่ ข.6), the ripple heat map (as รูปที่ ข.7), the 600 Hz / 200 Hz
ripple discussion. Body figure, table and equation numbers do not change.
"""
import sys, copy, re, zipfile, io
from lxml import etree
from PIL import Image

SRC, FIG_DIR, OUT = sys.argv[1:4]
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'
NB = ' '

z = zipfile.ZipFile(SRC)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')
log = []


def norm(s):
    return s.replace(NB, ' ')


def ptext(p):
    return ''.join((t.text or '') for t in p.iter() if t.tag in (W + 't', M + 't'))


def find_block(start_text, tag='p', after=None):
    """The one body-level block whose text starts with start_text (NBSP-insensitive)."""
    hits = [b for b in body if b.tag == W + tag and norm(ptext(b)).lstrip().startswith(norm(start_text))]
    if after is not None:
        idx = list(body).index(after)
        hits = [b for b in hits if list(body).index(b) > idx]
    assert len(hits) >= 1, ('not found', start_text)
    if after is None:
        assert len(hits) == 1, ('ambiguous', start_text, len(hits))
    return hits[0]


def text_runs(p):
    return [r for r in p if r.tag == W + 'r' and r.find(W + 't') is not None]


def set_run_text(r, s):
    ts = r.findall(W + 't')
    for t in ts[1:]:
        r.remove(t)
    ts[0].text = s
    ts[0].set(XML_SPACE, 'preserve')


def set_single(p, new, expect_start):
    """Replace the text of a paragraph made of one text run."""
    rs = text_runs(p)
    inline = [c for c in p if c.tag != W + 'pPr']
    assert len(rs) == 1 and len(inline) == 1, ('not single-run', ptext(p)[:40], len(rs), len(inline))
    old = ptext(p)
    assert norm(old).startswith(norm(expect_start)), (old[:60], expect_start)
    set_run_text(rs[0], new)
    log.append((old, new))


def sub_in_run(r, old, new, count=1):
    t = r.find(W + 't')
    s = t.text
    pat = re.escape(old).replace(r'\ ', '[  ]')
    assert len(re.findall(pat, s)) == count, (old, len(re.findall(pat, s)), s[:80])
    set_run_text(r, re.sub(pat, lambda m: new, s))


def para_like(template, text):
    """New paragraph with template's paragraph properties and first run's properties."""
    p = copy.deepcopy(template)
    rs = text_runs(p)
    for c in [c for c in p if c.tag != W + 'pPr' and c is not rs[0]]:
        p.remove(c)
    set_run_text(rs[0], text)
    return p


def caption_like(template, label, text):
    p = copy.deepcopy(template)
    rs = text_runs(p)
    assert len(rs) >= 2
    for c in [c for c in p if c.tag != W + 'pPr' and c not in rs[:2]]:
        p.remove(c)
    set_run_text(rs[0], label)
    set_run_text(rs[1], text)
    return p


def drop_columns(tbl, keep, widths):
    assert len(keep) == len(widths)
    grid = tbl.find(W + 'tblGrid')
    cols = grid.findall(W + 'gridCol')
    for i, g in enumerate(cols):
        if i not in keep:
            grid.remove(g)
    for g, w in zip(grid.findall(W + 'gridCol'), widths):
        g.set(W + 'w', str(w))
    for tr in tbl.findall(W + 'tr'):
        tcs = tr.findall(W + 'tc')
        assert len(tcs) == len(cols)
        for i, tc in enumerate(tcs):
            if i not in keep:
                tr.remove(tc)
        for tc, w in zip(tr.findall(W + 'tc'), widths):
            tc.find(W + 'tcPr/' + W + 'tcW').set(W + 'w', str(w))
    tbl.find(W + 'tblPr/' + W + 'tblW').set(W + 'w', str(sum(widths)))


def set_picture(p, rid, cx, cy, name, new_id):
    """Picture paragraph p pointed at another image; replaced in place when p is in the tree."""
    xml = etree.tostring(p, encoding='unicode')
    xml = re.sub(r'r:embed="[^"]+"', 'r:embed="%s"' % rid, xml)
    xml = re.sub(r'(<wp:extent\b[^>]*?)cx="\d+" cy="\d+"', r'\1cx="%d" cy="%d"' % (cx, cy), xml)
    xml = re.sub(r'(<a:ext\b[^>]*?)cx="\d+" cy="\d+"', r'\1cx="%d" cy="%d"' % (cx, cy), xml)
    xml = re.sub(r'(<wp:docPr\b[^>]*?)id="\d+" name="[^"]*"', r'\1id="%d" name="%s"' % (new_id, name), xml)
    xml = re.sub(r'(<pic:cNvPr\b[^>]*?)id="\d+" name="[^"]*"', r'\1id="%d" name="%s"' % (new_id, name), xml)
    new = etree.fromstring(xml)
    assert etree.tostring(new, encoding='unicode').count('cx="%d" cy="%d"' % (cx, cy)) == 2
    if p.getparent() is not None:
        p.getparent().replace(p, new)
    return new


# ---------------------------------------------------------------- locate the blocks
exp1 = find_block('การทดลองที่ 1 โหมดการขับ Stepper Motor')
obj2 = find_block('เพื่อทดสอบการขับมอเตอร์จริงด้วยไดรเวอร์ DRV8825')
hyp = find_block('(1)ขณะที่มอเตอร์หมุนแบบ Synchronous')
dep = find_block('Signed Speed เฉลี่ย (rpm), ความคลาดเคลื่อนเทียบทฤษฎี')
step3 = find_block('ทดสอบที่ STEP 400 Hz (R3, Exp Mode 2)')
res1 = find_block('ขณะปิดไดรเวอร์ จากข้อมูล 4,501 ตัวอย่าง')
fftp = find_block('สเปกตรัม FFT ของ Full Step ในรูปที่ 19(b)')
cap19 = find_block('รูปที่ 19 ')
cap5 = find_block('ตารางที่ 5 ')
sweep = find_block('จากการเพิ่มความถี่ STEP ตั้งแต่ 200 ถึง 1,600 Hz')
cap6 = find_block('ตารางที่ 6 ')
cap7 = find_block('ตารางที่ 7 ')
cap20 = find_block('รูปที่ 20 ')
summ = find_block('ผลสนับสนุนสมมติฐานข้อ 1 โดยความเร็วรอบในช่วงที่มอเตอร์หมุนตามพัลส์')
disc1 = find_block('ความคลาดเคลื่อนที่ต่ำกว่า 0.25%')
disc2 = find_block('การเทียบ Ripple ที่ ')
disc3 = find_block('ที่ความถี่ STEP 600 Hz พบ Ripple สูง')
sug2 = find_block('หากต้องการลด Ripple ใกล้ความถี่ STEP 600 Hz')
app_c = find_block('ภาคผนวก ค โปรแกรมและข้อมูลเพิ่มเติม')
h_b2 = find_block('ข.2 การตรวจสอบความสมเหตุสมผลของข้อมูล')
app_body_tpl = find_block('ผลการตรวจสอบความถูกต้องของข้อมูลดิบ 1 kHz ทั้ง 86 การบันทึก')
assert not [b for b in body if b.tag == W + 'p' and ptext(b).startswith('ข.3 ')]

kids = list(body)
img19 = kids[kids.index(cap19) - 1]
tbl5 = kids[kids.index(cap5) - 1]
tbl6 = kids[kids.index(cap6) - 1]
img20 = kids[kids.index(cap20) - 1]
assert img19.find('.//' + W + 'drawing') is not None and img20.find('.//' + W + 'drawing') is not None
assert tbl5.tag == W + 'tbl' and tbl6.tag == W + 'tbl'
assert 'rIdFig30' in etree.tostring(img19, encoding='unicode')
assert 'rIdFig31' in etree.tostring(img20, encoding='unicode')

# copies for the appendix, taken before the body is trimmed
app_fft = copy.deepcopy(fftp)
app_img19 = copy.deepcopy(img19)
app_cap19 = copy.deepcopy(cap19)
app_tbl5 = copy.deepcopy(tbl5)
app_cap5 = copy.deepcopy(cap5)
app_disc2 = copy.deepcopy(disc2)
app_disc3 = copy.deepcopy(disc3)
app_img20 = copy.deepcopy(img20)

# ---------------------------------------------------------------- body edits
set_single(obj2,
           'เพื่อทดสอบการขับมอเตอร์จริงด้วยไดรเวอร์ DRV8825 ครบทั้ง 6 โหมด (Full ถึง 1/32 Step) '
           'และเปรียบเทียบความแตกต่างของการเคลื่อนที่ในแต่ละโหมด',
           'เพื่อทดสอบการขับมอเตอร์จริง')

# hypothesis: (2) about the LPF becomes (2) about the motion at equal shaft speed
inline = [c for c in hyp if c.tag != W + 'pPr']
old_h = ptext(hyp)
i2 = next(i for i, c in enumerate(inline) if c.tag == W + 'r' and ptext(c).startswith('(2) Butterworth'))
# the run before it is the line break the team put between (1) and (2): kept
assert inline[i2 - 1].find(W + 'br') is not None and len(inline) == i2 + 3, (len(inline), i2)
for c in inline[i2 + 1:]:
    hyp.remove(c)
set_run_text(inline[i2], '(2) เมื่อเทียบที่ความเร็วเพลาเท่ากัน การแบ่งสเต็ปที่ละเอียดขึ้นจะทำให้'
                         'ความเร็วแกว่งรอบค่าเฉลี่ย (Ripple) น้อยลง')
sub_in_run(inline[0], '(1)ขณะที่', '(1) ขณะที่')
# "1 %" written "1%" as elsewhere in the report; keeps the line from pushing a lone "%" onto a new line
assert norm(inline[i2 - 2].find(W + 't').text) == '  โดยค่าที่คลาดเคลื่อนจากทฤษฎีไม่เกิน 1 % '
set_run_text(inline[i2 - 2], ' โดยค่าที่คลาดเคลื่อนจากทฤษฎีไม่เกิน 1%')
log.append((old_h, ptext(hyp)))

set_single(dep,
           'Signed Speed เฉลี่ย (rpm), ความคลาดเคลื่อนเทียบทฤษฎี (%) และ Ripple SD '
           'ซึ่งเป็น SD ของความเร็วดิบรอบค่าเฉลี่ยในช่วงคงตัว (rpm)',
           'Signed Speed เฉลี่ย')

set_single(step3,
           'ทดสอบที่ STEP 400 Hz (R3, Exp Mode 2) ขับครบ 6 โหมด โหมดละ 4 s แล้วปิดไดรเวอร์พัก 2 s '
           'ก่อนเปลี่ยนโหมด ทำซ้ำ 5 ครั้ง บันทึกความเร็วทุก 1 ms และคงเครื่องหมายบวกหรือลบของแต่ละตัวอย่างไว้ '
           'จากนั้นใช้ตัวกรอง Butterworth Low-Pass อันดับ 2 ที่ 10 Hz เพื่อแสดงแนวโน้มของความเร็ว '
           '(การวิเคราะห์ FFT และผลของตัวกรองอยู่ในภาคผนวก ข.3)',
           'ทดสอบที่ STEP 400 Hz')

# results paragraph at 400 Hz
old_r = ptext(res1)
rs = text_runs(res1)
assert len(rs) == 3 and 'จึงจึง' in rs[1].find(W + 't').text
sub_in_run(rs[1], 'จึงจึงใช้เป็นค่าฐาน', 'จึงใช้เป็นค่าฐาน')
assert norm(rs[2].find(W + 't').text).startswith(' Hz ที่ STEP 400 Hz ความเร็วลดจาก 119.993 rpm')
set_run_text(rs[2],
             NB + 'Hz ความเร็วลดจาก 119.993 rpm ใน Full Step เหลือ 3.753 rpm ใน 1/32 Step '
             'โดยทั้ง 6 โหมดคลาดเคลื่อนจากทฤษฎีไม่เกิน 0.079% และมี SD ระหว่างการทำซ้ำไม่เกิน 0.017 rpm '
             '(ตารางที่ 5) รูปที่ 19 แสดงความแตกต่างของการเคลื่อนที่ในแต่ละโหมด '
             'โดยความเร็วดิบแกว่งรอบค่าเฉลี่ยเป็นแถบกว้างที่สุดใน Full Step และมีแนวโน้มแคบลงเมื่อแบ่งสเต็ปละเอียดขึ้น '
             '(Ripple SD ลดจาก 16.21 rpm เหลือ 5.38 rpm ใน 1/32 Step ตามตารางที่ ข.7) '
             'ส่วนยอดชั่วขณะขณะเริ่มขับเกิดจากโรเตอร์ถูกดึงเข้าหาขั้วแม่เหล็กเริ่มต้น')
log.append((old_r, ptext(res1)))

body.remove(fftp)
log.append((ptext(fftp), '[moved to ข.3]'))

rs = text_runs(cap19)
old = ptext(cap19)
set_run_text(rs[1], 'ความเร็วแบบมีเครื่องหมายของทั้ง 6 โหมดที่ความถี่ STEP 400 Hz ก่อนกรองและหลังกรองด้วย '
                    'LPF 10 Hz เทียบกับค่าทฤษฎี จากการทดลองครั้งที่ 1')
log.append((old, ptext(cap19)))

drop_columns(tbl5, [0, 1, 2, 3], [1700, 1500, 2500, 1500])
rs = text_runs(cap5)
old = ptext(cap5)
set_run_text(rs[1], 'ความเร็วของทั้ง 6 โหมดที่ความถี่ STEP 400 Hz จากการทดสอบซ้ำ 5 ครั้ง '
                    'ค่า ± แสดง SD ของความเร็วเฉลี่ยระหว่างการทำซ้ำ (ค่า Ripple และผลของ LPF อยู่ในตารางที่ ข.7)')
log.append((old, ptext(cap5)))

set_single(sweep,
           'จากการเพิ่มความถี่ STEP ตั้งแต่ 200 ถึง 1,600 Hz ใน 6 โหมด รวม 48 เงื่อนไข '
           'ความเร็วเฉลี่ยของรอบที่มอเตอร์หมุนตามพัลส์คลาดเคลื่อนจากทฤษฎีไม่เกิน 0.244% '
           'ดังแสดงในตารางที่ 6 และรูปที่ 20 ',
           'จากการเพิ่มความถี่ STEP')

drop_columns(tbl6, [0, 1, 2], [2100, 2300, 1900])
rs = text_runs(cap6)
old = ptext(cap6)
sub_in_run(rs[1], ' ค่า Ripple SD มีหน่วย rpm โดยคอลัมน์ 1–1.6 kHz แสดงค่าเฉลี่ยในช่วงดังกล่าว', '')
log.append((old, ptext(cap6)))

rs = text_runs(cap7)
old = ptext(cap7)
set_run_text(rs[1], rs[1].find(W + 't').text.rstrip() + ' (ค่า Ripple จากตารางที่ ข.6)')
log.append((old, ptext(cap7)))

rs = text_runs(cap20)
old = ptext(cap20)
set_run_text(rs[1], 'ความเร็วรอบเฉลี่ยของรอบที่มอเตอร์หมุนตามพัลส์เทียบกับทฤษฎี '
                    'จากการเพิ่มความถี่ STEP 200 ถึง 1,600 Hz ใน 6 โหมด ทำซ้ำ 5 ครั้งต่อเงื่อนไข')
log.append((old, ptext(cap20)))

# summary: hypothesis 3 (LPF) no longer exists
rs = text_runs(summ)
old = ptext(summ)
assert len(rs) == 1
sub_in_run(rs[0], ' ส่วนผลที่ STEP 400 Hz สนับสนุนสมมติฐานข้อ 3 เพราะตัวกรอง LPF 10 Hz ลด Ripple ได้มากกว่า 90% '
                  'และความเร็วเฉลี่ยเปลี่ยนเพียงเล็กน้อย', '')
log.append((old, ptext(summ)))

# discussion 1: the FFT sentence goes to the appendix
rs = text_runs(disc1)
old = ptext(disc1)
FFT_SENT = ('ส่วนยอด FFT ที่ 400 Hz ขนาด 20.8 rpm คิดเป็นแอมพลิจูดการแกว่งเชิงมุมประมาณ 0.050° '
            'ซึ่งใกล้กับความละเอียด 1 count ของ Encoder (0.044°) ยอดนี้จึงอาจมีผลของ Quantization รวมอยู่ด้วย ')
sub_in_run(rs[0], FFT_SENT, '')
log.append((old, ptext(disc1)))

# discussion 2: the motion of each mode, compared at equal shaft speed (criterion 3)
old = ptext(disc2)
new_disc2 = para_like(sweep,
    'ความแตกต่างของการเคลื่อนที่ระหว่างโหมดมาจากขนาดของมุมที่สนามสเตเตอร์เลื่อนต่อหนึ่งพัลส์ '
    'ใน Full Step โรเตอร์ถูกดึงไปครั้งละ 1.8° แล้วแกว่งรอบตำแหน่งสมดุลใหม่ '
    'ส่วน Microstepping เลื่อนสนามทีละมุมย่อย ความเร็วจึงแกว่งน้อยกว่า '
    'เมื่อเทียบที่ความเร็วเพลาเท่ากันที่ 60 rpm (ตารางที่ ข.6) Ripple ลดลงจาก 53.4 rpm ใน Full Step '
    'เหลือ 13.6 rpm ใน Half Step และ 9.8 rpm ใน 1/4 Step ส่วน 1/8 Step ให้ค่าประมาณ 10.0 rpm '
    'ผลจึงแสดงว่าการแบ่งสเต็ปช่วยลดความแกว่งได้ชัดถึง 1/4 Step ภายใต้เงื่อนไขนี้ '
    '(การวิเคราะห์ Ripple ตามความถี่ สเปกตรัม FFT และผลของ LPF อยู่ในภาคผนวก ข.3)')
body.replace(disc2, new_disc2)
log.append((old, ptext(new_disc2)))

body.remove(disc3)
log.append((ptext(disc3), '[moved to ข.3]'))

set_single(sug2,
           'หากต้องการลด Ripple ใกล้ความถี่ STEP 600 Hz สำหรับชุดทดลองนี้ ควรพิจารณาโหมด 1/8 หรือ 1/16 Step '
           'ซึ่งให้ค่า Ripple SD ต่ำกว่า Full Step และ Half Step ในเงื่อนไขดังกล่าว (รูปที่ ข.7)',
           'หากต้องการลด Ripple')

# ---------------------------------------------------------------- pictures
EMU_W = 5074920  # 14.10 cm, the width of the original รูปที่ 19 / 20
im_a = Image.open(FIG_DIR + '/Fig_S2_body_ModesAt400Hz.png')
im_b = Image.open(FIG_DIR + '/Fig_S1_body_FreqVsSpeed.png')
im_h = Image.open(FIG_DIR + '/Fig_S1_app_RippleHeatmap.png')
raw = z.read('word/document.xml').decode('utf-8')
next_id = max(int(x) for x in re.findall(r'<wp:docPr id="(\d+)"', raw)) + 1

img19 = set_picture(img19, 'rIdFigS2body', EMU_W, round(EMU_W * im_a.height / im_a.width),
                    'Fig_S2_body_ModesAt400Hz.png', next_id)
img20 = set_picture(img20, 'rIdFigS1body', EMU_W, round(EMU_W * im_b.height / im_b.width),
                    'Fig_S1_body_FreqVsSpeed.png', next_id + 1)

# ---------------------------------------------------------------- appendix ข.3
new = []
new.append(para_like(h_b2, 'ข.3 Speed Ripple สเปกตรัม FFT และผลของ Low-Pass Filter ในการทดลองที่ 1'))
new.append(para_like(app_body_tpl,
    'ส่วนนี้แสดงการวิเคราะห์ Ripple ของความเร็ว สเปกตรัม FFT และผลของตัวกรองเพิ่มเติมจากการทดลองที่ 1 '
    'โดยกรอง Signed Speed ด้วย Butterworth Low-Pass อันดับ 2 ที่ 10 Hz และวิเคราะห์ FFT ด้วย Hann Window '
    'ในช่วง 0–500 Hz ที่ STEP 400 Hz Ripple ของสัญญาณดิบมีแนวโน้มลดลงเมื่อแบ่งสเต็ปละเอียดขึ้น '
    'โดยลดจาก 16.21 rpm ใน Full Step เหลือ 5.38 rpm ใน 1/32 Step หลังกรองด้วย LPF 10 Hz '
    'ค่า Ripple ลดลง 94.1–97.9% และความเร็วเฉลี่ยเปลี่ยนไม่เกิน 0.006 rpm (รูปที่ ข.6(c) และตารางที่ ข.7) '
    'ตัวกรองจึงลด Ripple ที่ความถี่สูงกว่า Cut-off Frequency ได้มากกว่า 90% โดยความเร็วเฉลี่ยเปลี่ยนเพียงเล็กน้อย'))

rs = text_runs(app_fft)
assert len(rs) == 1
sub_in_run(rs[0], 'ในรูปที่ 19(b)', 'ในรูปที่ ข.6(b)')
set_run_text(rs[0], rs[0].find(W + 't').text.rstrip() + ' ' + FFT_SENT.replace('ส่วนยอด FFT ที่ 400 Hz', 'ยอดที่ 400 Hz', 1).rstrip())
new.append(app_fft)

app_img19 = set_picture(app_img19, 'rIdFig30', EMU_W, 3940140, 'Fig_S2_R3_Modes_RawVsLPF_FFT.png', next_id + 2)
new.append(app_img19)
rs = text_runs(app_cap19)
set_run_text(rs[0], 'รูปที่ ข.6 ')
set_run_text(rs[1], rs[1].find(W + 't').text.rstrip())
new.append(app_cap19)

new.append(app_tbl5)
rs = text_runs(app_cap5)
set_run_text(rs[0], 'ตารางที่ ข.7 ')
set_run_text(rs[1], rs[1].find(W + 't').text.rstrip())
new.append(app_cap5)

new.append(para_like(app_body_tpl,
    'จากการเพิ่มความถี่ STEP 200–1,600 Hz (รูปที่ ข.7 และตารางที่ ข.6) ที่ความถี่ STEP 600 Hz '
    'โหมด Full Step, Half Step และ 1/4 Step มี Ripple SD อยู่ที่ 48.3–75.4 rpm '
    'ส่วนโหมด 1/8 ถึง 1/32 Step มีค่าอยู่ที่ 6.1–10.1 rpm'))

# caveat on comparing ripple at one STEP frequency (first half of the old discussion paragraph)
rs = text_runs(app_disc2)
assert len(rs) == 2
s = rs[1].find(W + 't').text
k = re.search(r'ต่อ[  ]count', s)
assert k
set_run_text(rs[1], s[:k.end()] + ' การเปรียบเทียบระหว่างโหมดในการทดลองที่ 1 จึงใช้ค่าที่ความเร็วเพลาเท่ากันที่ 60 rpm '
                                  'ซึ่งช่วงความถี่ที่ทดสอบครอบคลุมถึงโหมด 1/8 Step')
new.append(app_disc2)

rs = text_runs(app_disc3)
sub_in_run(rs[-1], 'ในรูปที่ 19(b)', 'ในรูปที่ ข.6(b)')
new.append(app_disc3)

app_img20 = set_picture(app_img20, 'rIdFigS1heat', round(EMU_W * im_h.width / 2008), 2625917,
                        'Fig_S1_app_RippleHeatmap.png', next_id + 3)
new.append(app_img20)
new.append(caption_like(cap20, 'รูปที่ ข.7 ',
    'แผนภาพสีของ Ripple SD (rpm) จากการเพิ่มความถี่ STEP 200 ถึง 1,600 Hz ใน 6 โหมด '
    'ทำซ้ำ 5 ครั้งต่อเงื่อนไข (เฉพาะรอบที่มอเตอร์หมุนตามพัลส์)'))

at = list(body).index(app_c)
for k, el in enumerate(new):
    body.insert(at + k, el)

# ---------------------------------------------------------------- relationships and media
rels = z.read('word/_rels/document.xml.rels').decode('utf-8')
REL = ('<Relationship Id="%s" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
       'Target="media/%s"/>')
old_rel31 = re.search(r'<Relationship [^>]*Id="rIdFig31"[^>]*/>', rels).group(0)
rels = rels.replace(old_rel31, '')
add = ''.join(REL % (rid, fn) for rid, fn in [('rIdFigS2body', 'lab22_fig19_body.png'),
                                              ('rIdFigS1body', 'lab22_fig20_body.png'),
                                              ('rIdFigS1heat', 'lab22_figB7_heatmap.png')])
rels = rels.replace('</Relationships>', add + '</Relationships>')
media = {'word/media/lab22_fig19_body.png': FIG_DIR + '/Fig_S2_body_ModesAt400Hz.png',
         'word/media/lab22_fig20_body.png': FIG_DIR + '/Fig_S1_body_FreqVsSpeed.png',
         'word/media/lab22_figB7_heatmap.png': FIG_DIR + '/Fig_S1_app_RippleHeatmap.png'}

out_xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
etree.fromstring(out_xml)
assert 'rIdFig31' not in out_xml.decode('utf-8')

with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        if info.filename == 'word/media/lab21_fig31.png':
            continue
        data = z.read(info.filename)
        if info.filename == 'word/document.xml':
            data = out_xml
        elif info.filename == 'word/_rels/document.xml.rels':
            data = rels.encode('utf-8')
        zo.writestr(info, data, compress_type=info.compress_type)
    for name, path in media.items():
        zo.write(path, name, compress_type=zipfile.ZIP_STORED)

for old, new_t in log:
    print('- ' + old[:110].replace('\n', ' '))
    print('+ ' + new_t[:110].replace('\n', ' '))
print('wrote', OUT)

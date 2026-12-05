"""Take Loss Step out of Lab 2.2 Experiment 1 of B08_lab2_report.docx (text edits on the raw XML + new รูปที่ 20)."""
import re, sys, zipfile, shutil
from lxml import etree
SRC, FIG, OUT = sys.argv[1:4]
NB = ' '
z = zipfile.ZipFile(SRC)
raw = z.read('word/document.xml').decode('utf-8')

def flex(s):  # a plain space in the pattern matches a space or a no-break space
    return re.escape(s).replace(r'\ ', '[  ]')

def sub_once(pattern_text, new, raw):
    hits = re.findall(flex(pattern_text), raw)
    assert len(hits) == 1, (pattern_text, len(hits))
    return re.sub(flex(pattern_text), lambda m: new, raw)

# 1. ตารางที่ 6 caption: point to ข.6 for the number of runs used, instead of the Loss Step note
raw = sub_once('ผลครบทั้ง 48 เงื่อนไขแสดงในตารางที่',
               'ผลครบทั้ง 48 เงื่อนไขและจำนวนครั้งที่ใช้อยู่ในตารางที่', raw)
# 2. the หมายเหตุ paragraph under ตารางที่ 6: delete the whole paragraph
m = re.search(flex('หมายเหตุ คำนวณความคลาดเคลื่อนของความเร็วเฉพาะรอบที่มอเตอร์หมุนตามพัลส์ โหมด Full Step เริ่มเกิด Loss Step ที่ 600 Hz ใน 2 จาก 5 ครั้ง'), raw)
assert m
a = max(raw.rfind('<w:p>', 0, m.start()), raw.rfind('<w:p ', 0, m.start()))
b = raw.find('</w:p>', m.end()) + len('</w:p>')
block = raw[a:b]
assert block.count('<w:p>') + block.count('<w:p ') == 1 and '<w:tbl' not in block and '<w:drawing' not in block, block[:300]
raw = raw[:a] + raw[b:]
# 3. ตารางที่ 7, Full Step limitation and Half Step advantage
raw = sub_once('Ripple สูง (75.4 rpm ที่ 600 Hz) และเกิด Loss Step ที่ Resonance 600 Hz ได้ (2 ใน 5 ครั้ง)',
               f'Ripple สูง (53.4{NB}rpm ที่ 200{NB}Hz และ 75.4{NB}rpm ที่ 600{NB}Hz)', raw)
raw = sub_once('ละเอียดขึ้น 2 เท่า ผ่านย่าน 600 Hz ได้ครบ 5 ใน 5 ครั้ง และเร่งได้ถึงความเร็วสูง',
               f'ละเอียดขึ้น 2 เท่า และที่ 60{NB}rpm ลด Ripple จาก 53.4 (Full) เหลือ 13.6{NB}rpm', raw)
# 4. รูปที่ 20 caption
raw = sub_once('(a) ความเร็วรอบที่วัดได้เทียบกับทฤษฎี จุดวงกลมสีแดงโปร่งแสดงรอบ Full Step ที่เกิด Loss Step และ (b)',
               '(a) ความเร็วรอบเฉลี่ยของรอบที่มอเตอร์หมุนตามพัลส์เทียบกับทฤษฎี และ (b)', raw)
etree.fromstring(raw.encode('utf-8'))  # still well-formed
fig = open(FIG, 'rb').read()
with zipfile.ZipFile(OUT, 'w') as zo:
    for info in z.infolist():
        data = z.read(info.filename)
        if info.filename == 'word/document.xml': data = raw.encode('utf-8')
        elif info.filename == 'word/media/lab21_fig31.png': data = fig
        zo.writestr(info, data, compress_type=info.compress_type)
print('written', OUT)

"""textfix.py IN.docx OUT.docx name [name ...] — small text repairs in Lab 2.2 (trial edits)."""
import re, sys, zipfile
from lxml import etree
src, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
NB = ' '
z = zipfile.ZipFile(src); raw = z.read('word/document.xml').decode('utf-8')
def flex(s): return re.escape(s).replace(r'\ ', '[  ]')
def sub_once(old, new):
    global raw
    hits = re.findall(flex(old), raw); assert len(hits) == 1, (old, len(hits))
    raw = re.sub(flex(old), lambda m: new, raw)
FIX = {
 # Exp 1 results: doubled words
 'dup268': [('rad/s จึงจึงใช้เป็นค่าฐานของการวัด', 'rad/s จึงใช้เป็นค่าฐานของการวัด'),
            ('Hz ที่ STEP 400 Hz ความเร็วลดจาก', 'Hz ความเร็วลดจาก')],
 # Exp 1 summary: two hypotheses are left, the summary still counts three
 'summary': [('สำหรับสมมติฐานข้อ 2 เมื่อเทียบที่ความเร็วเพลาเท่ากัน Ripple มีแนวโน้มลดลงเมื่อแบ่งสเต็ปละเอียดขึ้น โดยเห็นผลชัดถึงประมาณ 1/4–1/8 Step ส่วนผลที่ STEP 400 Hz สนับสนุนสมมติฐานข้อ 3 เพราะตัวกรอง LPF 10 Hz ลด Ripple ได้มากกว่า 90% และความเร็วเฉลี่ยเปลี่ยนเพียงเล็กน้อย',
              'และสนับสนุนสมมติฐานข้อ 2 เพราะตัวกรอง LPF 10 Hz ลด Ripple ได้มากกว่า 90% โดยความเร็วเฉลี่ยเปลี่ยนเพียงเล็กน้อย นอกจากนี้ เมื่อเทียบที่ความเร็วเพลาเท่ากัน Ripple มีแนวโน้มลดลงเมื่อแบ่งสเต็ปละเอียดขึ้น โดยเห็นผลชัดถึงประมาณ 1/4–1/8 Step')],
 # Exp 2 step 3: sentence cut in the middle, broken "ตารางที่", missing ")"
 'step3': [('รวม 40 รอบ บันทึกเป็น ≥ 8,000 Hz จากนั้นจำแนกสาเหตุตามความถี่ที่ เกิด (เกณฑ์โดยละเอียดอยู่ในภาคผนวก ข.2 และตารางท ี่ ข.5',
            'รวม 40 รอบ ครั้งที่ไม่เกิด Loss Step จนถึง 8,000 Hz บันทึกเป็น ≥ 8,000 Hz จากนั้นจำแนกสาเหตุตามความถี่ที่เกิด (เกณฑ์โดยละเอียดอยู่ในภาคผนวก ข.2 และตารางที่ ข.5)')],
 # Exp 2 theory: say the N_lost definition in fewer words (same content)
 'nlost': [(' คำนวณจากจำนวน Full Step เทียบเท่าที่สั่ง ลบด้วยจำนวน Full Step เทียบเท่าที่เพลาหมุนได้จริงตามค่าจาก Encoder โดยจำนวน Full Step ที่สั่งหาได้จากจำนวนพัลส์สะสมที่คำนวณด้วย ',
            ' คือจำนวน Full Step ที่สั่ง ลบด้วยจำนวน Full Step ที่เพลาหมุนได้จริงจาก Encoder โดยจำนวนที่สั่งคือพัลส์สะสมจาก '),
           (' แล้วหารด้วยจำนวนพัลส์ต่อ Full Step ', ' หารด้วย ')],
}
for n in names:
    for old, new in FIX[n]: sub_once(old, new)
etree.fromstring(raw.encode('utf-8'))
with zipfile.ZipFile(out, 'w') as zo:
    for info in z.infolist():
        data = raw.encode('utf-8') if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
print('applied', names)

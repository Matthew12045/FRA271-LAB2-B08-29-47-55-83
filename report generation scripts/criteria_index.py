#!/usr/bin/env python3
"""ภาคผนวก ง: a clickable index from every criterion of Lab 2.1, 2.2 and 2.3 (manual_lab2.pdf, ตารางที่ 1)
to the figure, table, equation or heading of the report that answers it.

  build IN.docx PAGES.pdf OUT.docx
      puts a bookmark on every target, appends ภาคผนวก ง (one table per lab; the underlined names are
      internal hyperlinks, the page numbers are PAGEREF fields whose shown values are read from
      PAGES.pdf, a Word export of IN.docx; ภาคผนวก ง goes at the very end, so no earlier page moves).
      Word works the page numbers out again itself when it exports.
  check FILE.pdf
      for a Word export of OUT.docx (Word keeps the internal links in the PDF): every name of ภาคผนวก ง
      is a link and every page number shown is the page its link goes to.

Made 6 Dec 2026. To change what a criterion points to, edit LABS below, build, export with Word, check.
After any edit that moves pages: build again from the report without ภาคผนวก ง and its fresh PDF.
"""
import sys, re, copy, zipfile, os

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
SP = '{http://www.w3.org/XML/1998/namespace}space'
BLUE = '0563C1'
NBSP, ZWJ = chr(0xA0), chr(0x200D)

# ---------------------------------------------------------------- what answers each criterion
# target: ('fig', n) ('tbl', n) ('eq', n) ('head', lab, exp, subheading or None) ('sec', 'ก.1') ('ref', lab)
E = 'เอกสารและงานวิจัยที่เกี่ยวข้อง'


def F(n, note=''): return (('fig', n), 'รูปที่ ' + n, note)
def T(n, note=''): return (('tbl', n), 'ตารางที่ ' + n, note)
def Q(n, note=''): return (('eq', n), 'สมการที่ ' + n, note)
def H(lab, exp, sub, note=''): return (('head', lab, exp, sub), 'การทดลองที่ %d: %s' % (exp, sub), note)


def each(lab, exps, sub, lead, tail=None):
    """one line: lead + a link per experiment (+ the reference list)"""
    items = [(('head', lab, e, sub), 'การทดลองที่ %d' % e, '') for e in exps]
    if tail: items.append(tail)
    return ('inline', lead, items)


COMMON = {
    'obj': 'ความเหมาะสมของการตั้งจุดประสงค์ สมมติฐาน ตัวแปร และเอกสารและงานวิจัยที่เกี่ยวข้อง',
    'proc': 'สามารถอธิบายขั้นตอนการดำเนินงานได้อย่างครบถ้วน',
    'res': 'สามารถแสดงผลการทดลอง สรุปผลการทดลอง และอภิปรายผล ได้อย่างสมเหตุสมผลและครบถ้วน',
    'sug': 'ความเหมาะสมของข้อเสนอแนะและเอกสารอ้างอิง',
    'prog': 'สามารถอธิบายโปรแกรมหรือวงจรควบคุมที่ใช้ในแต่ละ Mode ได้อย่างครบถ้วน เข้าใจถึงแนวคิดและหลักการทำงาน',
    'rep': 'สามารถแสดงให้เห็นถึงการทำซ้ำ และความสมเหตุสมผลของการทดลอง',
}


def common_rows(lab, exps, with_proc):
    refs = (('ref', lab), 'อ้างอิง Lab ' + lab, '')
    rows = [(COMMON['obj'], '1.0', [each(lab, exps, 'จุดประสงค์', 'หัวข้อจุดประสงค์ สมมติฐาน ตัวแปร และเอกสารและงานวิจัยที่เกี่ยวข้อง ของ')])]
    if with_proc:
        rows.append((COMMON['proc'], '0.5', [each(lab, exps, 'ขั้นตอนการดำเนินงาน', 'หัวข้อขั้นตอนการดำเนินงาน ของ')]))
    rows.append((COMMON['res'], '1.0', [each(lab, exps, 'ผลการทดลอง', 'หัวข้อผลการทดลอง สรุปผลการทดลอง และอภิปรายผล ของ')]))
    rows.append((COMMON['sug'], '0.5', [each(lab, exps, 'ข้อเสนอแนะ', 'หัวข้อข้อเสนอแนะ ของ', refs)]))
    return rows


LABS = [
    ('2.1', 'DC Motor', '20.0', [
        ('สามารถอธิบายหลักการทำงานของ DC Motor ได้', '1.0', [
            F('3', 'วงจรสมมูลทางไฟฟ้าและแบบจำลองทางกลของ Brushed DC Motor'),
            Q('2', 'แรงบิดแปรตามกระแส และ Back-EMF แปรตามความเร็ว'),
            H('2.1', 2, E, 'โครงสร้าง แรง Lorentz และหน้าที่ของ Commutator')]),
        ('สามารถอธิบายสมการ DC Motor ที่ใช้ในการสร้าง Motor Characteristic Curve ได้', '1.0', [
            Q('3', 'แบบจำลองจากกฎของ Kirchhoff และ Newton-Euler'),
            Q('6', 'Speed และ Current เทียบกับ Torque (สมการที่ 7 คือ Output Power)'),
            Q('8', 'Efficiency เทียบกับ Torque')]),
        ('สามารถอธิบายวิธีการวัดและคำนวณหาค่า Torque Constant (Nm/A) ได้', '1.0', [
            F('5', 'Stall Torque เทียบกับ Stall Current ความชันคือ Torque Constant'),
            Q('9', 'สมการที่ใช้คำนวณค่าคงที่ของมอเตอร์'),
            F('4', 'ข้อมูลที่วัดได้ขณะ Stall')]),
        ('สามารถสร้างกราฟ Motor Characteristic จากมอเตอร์บนบอร์ดการทดลองได้', '1.5', [
            F('6', 'Speed, Current, Output Power และ Efficiency เทียบกับ Torque ที่ 12 V')]),
        ('สามารถสรุปค่าที่ทำให้มอเตอร์ทำงานได้มีประสิทธิภาพสูงสุดที่แรงดันไฟฟ้า 12V ได้', '0.5', [
            F('6', 'จุดประสิทธิภาพสูงสุดบน Characteristic Curve'),
            F('ก.5', 'จุดทำงานที่ให้ประสิทธิภาพสูงสุดเทียบกับแรงบิดและความเร็ว'),
            H('2.1', 2, 'สรุปผลการทดลอง', 'ค่าที่สรุป')]),
        ('สามารถอธิบายความสัมพันธ์ระหว่าง Speed และ Torque ที่แรงดันไฟฟ้า (PWM) ต่าง ๆ ได้', '0.5', [
            F('7', 'เส้น Speed–Torque ที่ Duty ต่าง ๆ ที่ PWM 200 Hz, 2 kHz และ 20 kHz')]),
        ('สามารถอธิบายวิธีการวัดและคำนวณหาค่า Stall Torque เพื่อนำไปใช้งานต่อได้', '1.0', [
            F('4', 'กระแสและค่าจาก Digital Scale ขณะ Stall และ Stall Torque เทียบกับ Duty'),
            H('2.1', 2, 'ขั้นตอนการดำเนินงาน', 'วิธีวัดด้วยก้านวัดแรงบิดที่ระยะ 107.5 mm และ Digital Scale'),
            Q('9', 'Stall Torque จากมวลที่อ่านได้และระยะของก้าน')]),
        ('สามารถอธิบายหลักการของ PWM และ Duty Cycle ได้', '0.5', [
            F('ก.6', 'แรงดัน กระแส และความเร็วในแต่ละคาบที่ PWM 10 Hz'),
            Q('10', 'Duty Cycle แรงดันเฉลี่ย และความเร็ว No-load'),
            H('2.1', 3, E, 'คำอธิบายหลักการ')]),
        ('สามารถแสดงความสัมพันธ์ระหว่างความถี่ PWM, Duty Cycle และความเร็วของมอเตอร์ได้', '1.0', [
            F('8', 'ความเร็ว No-load เทียบกับ Duty Cycle และความถี่ PWM')]),
        ('สามารถแสดงความสัมพันธ์ระหว่างความถี่ PWM, Duty Cycle และกระแสไฟฟ้าได้', '1.0', [
            F('9', 'กระแส No-load เทียบกับ Duty Cycle และความถี่ PWM')]),
        ('สามารถแสดงความสัมพันธ์ระหว่างความถี่ PWM, Duty Cycle และประสิทธิภาพของมอเตอร์ได้', '1.0', [
            F('10', 'ประสิทธิภาพสูงสุดเทียบกับ Duty Cycle และความถี่ PWM')]),
        ('สามารถแสดงให้เห็นถึงขั้นตอนการทำ Signal Conditioning สำหรับการอ่านค่ากระแสไฟฟ้าได้', '1.0', [
            F('1', 'ขั้นตอน Signal Conditioning จากเซนเซอร์ถึงค่ากระแส'),
            F('2', 'ผลการ Calibrate และผลของตัวกรอง'),
            T('1', 'ผลการ Calibrate เทียบกับ Datasheet')]),
        ('สามารถอธิบายหลักการทำงานของ H-Bridge ได้', '0.5', [
            F('11', 'วงจร H-Bridge และแรงดันคร่อมมอเตอร์ของแต่ละโหมด'),
            H('2.1', 4, E, 'คำอธิบายหลักการ')]),
        ('สามารถอธิบายและเปรียบเทียบโหมด Sign-Magnitude กับ Locked Anti-Phase ได้', '1.0', [
            F('12', 'แรงดัน กระแส และความเร็วของทั้งสองโหมดที่คำสั่งเดียวกัน'),
            T('2', 'ผลเปรียบเทียบจาก Bipolar Sweep'),
            Q('11', 'แรงดันเฉลี่ยของแต่ละโหมด')]),
        ('สามารถวิเคราะห์ข้อดี-ข้อเสียระหว่างการขับเคลื่อนมอเตอร์แบบ Sign-Magnitude กับ Locked Anti-Phase จากการทดลองได้', '1.0', [
            T('3', 'ข้อดี-ข้อเสียของแต่ละโหมดจากผลการทดลอง'),
            F('13', 'Dead Band และ Ripple ของกระแสเทียบกับความถี่ PWM')]),
        ('สามารถทำการวิเคราะห์ความถี่ (FFT) ของสัญญาณความเร็วรอบมอเตอร์ที่ความถี่ PWM ต่าง ๆ ได้', '1.0', [
            F('14', 'สเปกตรัมของความเร็วดิบที่ความถี่ PWM ต่าง ๆ'),
            F('ก.9', 'ขนาดของเส้นที่ความถี่ PWM เทียบกับความถี่ PWM')]),
        ('สามารถออกแบบและสร้าง Low-Pass Filter สำหรับการวัดความเร็วรอบมอเตอร์ได้', '1.0', [
            Q('14', 'Transfer Function และความถี่ตัดของตัวกรองอันดับ 2'),
            F('ก.3', 'วงจร Sallen-Key เทียบกับตัวกรองดิจิทัลที่สมมูลกัน'),
            F('15', 'ตัวกรองที่ออกแบบ ความถี่ตัด 10 Hz')]),
        ('สามารถแสดงให้เห็นผลของการกรองสัญญาณและวิเคราะห์ Bode Plot ได้', '1.0', [
            F('15', 'Bode Plot: Gain และ Phase ของตัวกรองอันดับ 1 และ 2'),
            F('16', 'ความเร็วก่อนและหลังกรองในโดเมนเวลา')]),
        (COMMON['rep'], '0.5', [
            T('ก.3', 'การตรวจสอบความสมเหตุสมผลของข้อมูล'),
            F('ก.10', 'SD ระหว่างการทำซ้ำ 5 ครั้ง'),
            F('ก.11', 'เปรียบเทียบการบันทึกสองแบบที่แยกกัน')]),
    ] + common_rows('2.1', [1, 2, 3, 4, 5], False) + [
        (COMMON['prog'], '0.5', [
            F('ก.1', 'โมเดล Simulink: Experiment Scheduler และการรับ-ส่งข้อมูล'),
            T('ก.1', 'Exp Mode ของแต่ละการทดลอง'),
            F('ก.2', 'ตารางเวลาของคำสั่งในแต่ละโหมดขับ')]),
    ]),
    ('2.2', 'Stepper Motor', '12.5', [
        ('สามารถอธิบายหลักการทำงานของ Stepper Motor และประเภทของ Stepper Motor ได้', '1.0', [
            F('17', 'โครงสร้างโรเตอร์ทั้ง 3 ประเภท (VR, PM และ Hybrid)'),
            Q('16', 'Step Angle และความเร็วจากความถี่ STEP'),
            H('2.2', 1, E, 'คำอธิบายหลักการและประเภท')]),
        ('สามารถอธิบายหลักการขับเคลื่อนของ Stepper Motor ในแต่ละโหมดการทำงานได้ (Wave Drive, Full Step, Half Step, Microstep)', '1.0', [
            F('18', 'รูปคลื่นกระแสเฟสและเวกเตอร์สนามของทั้ง 4 แบบ'),
            T('4', 'การตั้งค่า M0–M2, Step Angle และจำนวน Step ต่อรอบ'),
            Q('17', 'กระแสเฟสแบบ Microstepping')]),
        ('สามารถแสดงการทำงานจริงของ Stepper Motor ในแต่ละโหมดที่สามารถทำได้ และอธิบายความแตกต่างของการเคลื่อนที่ได้', '1.0', [
            F('19', 'ความเร็วที่วัดได้ของทั้ง 6 โหมดที่ความถี่ STEP 400 Hz'),
            T('5', 'ความเร็วเทียบกับทฤษฎี ทำซ้ำ 5 ครั้ง'),
            F('ข.6', 'Ripple และสเปกตรัมของแต่ละโหมด')]),
        ('สามารถวิเคราะห์ความสัมพันธ์ระหว่างความถี่ของสัญญาณขับกับความเร็วรอบของมอเตอร์ในแต่ละโหมดได้', '1.0', [
            F('20', 'ความเร็วรอบเทียบกับความถี่ STEP ของทั้ง 6 โหมด'),
            T('6', 'ผลการเพิ่มความถี่ STEP 200–1,600 Hz'),
            T('ข.6', 'ผลครบทุกความถี่และทุกโหมด')]),
        ('สามารถอธิบายสาเหตุที่ความเร็วของมอเตอร์เปลี่ยนแปลงตามความถี่ของสัญญาณได้', '1.0', [
            Q('16', 'หนึ่งพัลส์หมุนหนึ่ง Microstep ความเร็วจึงแปรผันตรงกับความถี่'),
            F('20', 'ผลที่วัดได้เทียบกับเส้นทฤษฎี'),
            H('2.2', 1, 'อภิปรายผล', 'คำอธิบายสาเหตุ')]),
        ('สามารถอธิบายหลักการของ Loss Step และเงื่อนไขที่ทำให้เกิด Loss Step ได้อย่างถูกต้อง', '1.5', [
            F('21', 'เส้นโค้งแรงบิด–ความเร็ว ขีดจำกัด Pull-in และ Pull-out'),
            Q('19', 'แรงบิดต้องพอสำหรับโหลด การเร่งความเฉื่อย และแรงเสียดทาน'),
            F('ข.3', 'สัญญาณเวลาขณะโรเตอร์ตามสนามไม่ทันตอนเริ่มหมุน')]),
        ('สามารถอธิบายข้อดี-ข้อเสียของแต่ละ Drive Mode ได้อย่างเหมาะสมกับการใช้งานจริง', '1.0', [
            T('7', 'ข้อดี-ข้อเสียและการประยุกต์ใช้งานจริงของแต่ละโหมด')]),
        ('สามารถแสดงผลการทดลองเกี่ยวกับ Acceleration และ Loss Step ได้อย่างชัดเจน', '1.0', [
            F('22', 'Step Input จากหยุดนิ่ง 30 ระดับ'),
            F('23', 'ผลของความเร่งต่อ Loss Step ที่ความเร็วเป้าหมายคงที่'),
            F('25', 'การเร่งแบบ Ramp ช้า ๆ จาก 200 ถึง 8,000 Hz ทั้ง 40 ครั้ง'),
            T('8', 'สัดส่วน Step ที่สูญเสียที่แต่ละความเร่ง')]),
        (COMMON['rep'], '0.5', [
            T('ข.4', 'การตรวจสอบความสมเหตุสมผลของข้อมูล'),
            F('ข.5', 'การวินิจฉัยความถูกต้องของข้อมูล'),
            T('5', 'ทำซ้ำ 5 ครั้ง พร้อมค่า SD')]),
    ] + common_rows('2.2', [1, 2], True) + [
        (COMMON['prog'], '0.5', [
            F('ข.1', 'ผังบล็อก Simulink: Experiment Scheduler และการคำนวณ Loss Step'),
            T('ข.1', 'การเชื่อมต่อขาสัญญาณกับ DRV8825 และ Encoder'),
            T('ข.2', 'Exp Mode 0–6 ของ Experiment Scheduler')]),
    ]),
    ('2.3', 'Brushless DC Motor', '12.5', [
        ('สามารถอธิบายหลักการของสัญญาณ 3-Phase สำหรับการขับเคลื่อนมอเตอร์ได้', '1.0', [
            F('26', 'สถานะของแต่ละเฟสใน 6 Sector และ BEMF ที่เลื่อนกัน 120°'),
            Q('22', 'มุมและความถี่ทางไฟฟ้ากับความเร็วรอบ')]),
        ('สามารถอธิบายหลักการและความแตกต่างระหว่างการใช้ Hall Effect Sensor และ Back EMF Sensing ได้', '0.5', [
            T('9', 'เปรียบเทียบ Hall Effect Sensor กับ Back EMF Sensing'),
            Q('24', 'แรงดันของเฟส Floating กับ BEMF และ Zero Crossing')]),
        ('สามารถอธิบายหลักการของการขับเคลื่อนแบบ 6-Step และการควบคุมแบบ FOC ได้', '1.0', [
            F('26', 'การขับแบบ 6-Step ในอุดมคติ'),
            Q('25', 'Park Transform และแรงบิดของ FOC'),
            H('2.3', 1, E, 'คำอธิบายหลักการของทั้งสองแบบ')]),
        ('สามารถเปรียบเทียบข้อดี-ข้อเสียของ 6-Step กับ FOC ได้อย่างชัดเจน', '1.0', [
            T('9', 'ข้อดี-ข้อเสียของ 6-Step กับ FOC')]),
        ('สามารถแสดงให้เห็นถึงการทำงานจริงของมอเตอร์แบบ 6-Step โดยใช้ Back EMF Sensing ได้', '0.5', [
            F('27', 'แรงดันเฟส 1–3 ที่วัดได้ขณะขับที่ 1,800 และ 9,000 rpm')]),
        ('สามารถวิเคราะห์และอธิบายลักษณะของสัญญาณ BEMF แบบ Trapezoidal ได้', '1.0', [
            F('27', 'ช่วง High, Low และ Floating ของแต่ละเฟส'),
            F('ค.2', 'เส้นลาดช่วง Floating ที่ความเร็วสูงขึ้น'),
            F('ค.4', 'การวัดช่วง Floating ด้วยเคอร์เซอร์')]),
        ('สามารถอธิบายและแสดงการเกิด Phase Shift ระหว่างสัญญาณแต่ละ Phase ของ BEMF ได้', '1.0', [
            F('29', 'Phase Shift ระหว่างเฟสที่ติดกัน ทุกครั้งที่บันทึก'),
            F('ค.1', 'การวัด Phase Shift ด้วยเคอร์เซอร์'),
            T('10', 'Phase Shift เฉลี่ยของแต่ละความเร็ว')]),
        ('สามารถระบุและอธิบายการเรียงลำดับ Phase ตามทิศทางการหมุนของมอเตอร์ได้', '0.5', [
            F('28', 'ลำดับเฟสเมื่อหมุนเดินหน้าและถอยหลัง')]),
        ('สามารถคำนวณความเร็วของมอเตอร์จากความถี่ของสัญญาณ BEMF ที่อ่านได้ ได้อย่างถูกต้อง', '0.5', [
            T('10', 'ความเร็วที่คำนวณจากความถี่เทียบกับค่าที่ตั้ง'),
            Q('22', 'สมการที่ใช้คำนวณ'),
            F('ค.5', 'การวัดคาบด้วยเคอร์เซอร์')]),
        ('สามารถอธิบายความสัมพันธ์ระหว่างความถี่ของสัญญาณและความเร็วของมอเตอร์ได้', '0.5', [
            F('29', 'ความถี่ทางไฟฟ้าเทียบกับความเร็วที่ตั้ง')]),
        ('สามารถวิเคราะห์สาเหตุที่ทำให้เกิดผลการทดลองที่ไม่เหมือนกับ Ideal Case ทางทฤษฎีได้', '1.0', [
            H('2.3', 1, 'อภิปรายผล', 'สาเหตุของช่วง Floating ที่ไม่เท่ากันและ Phase Shift ที่คลาดจาก 120°'),
            F('ค.3', 'Phase Shift ที่ 9,000 rpm'),
            F('ค.2', 'รูปคลื่นที่ความเร็วสูง')]),
        (COMMON['rep'], '0.5', [
            T('10', 'ค่าเฉลี่ย ± SD จากการบันทึก 3 ครั้งต่อความเร็ว'),
            T('ค.2', 'ข้อมูลทุกครั้งที่บันทึก'),
            T('ค.3', 'การวัดซ้ำรอบที่ 2')]),
    ] + common_rows('2.3', [1], True) + [
        (COMMON['prog'], '0.5', [
            (('sec', 'ค.1'), 'ค.1 ระบบควบคุม BLDC Motor', 'การทำงานของเฟิร์มแวร์ 6-Step'),
            T('ค.1', 'ค่าที่ตั้งไว้ในเฟิร์มแวร์')]),
    ]),
]
EXP_COUNT = {'2.1': 5, '2.2': 2, '2.3': 1}
EXP_BASE = {'2.1': 0, '2.2': 5, '2.3': 7}          # ordinal of a lab's first experiment in the whole report


def rows_of(lab_rows):
    for crit, score, entries in lab_rows:
        yield crit, score, entries


def all_links():
    """every link of ภาคผนวก ง in document order: (target, label)"""
    out = []
    for _, _, _, rows in LABS:
        for _, _, entries in rows:
            for e in entries:
                if e[0] == 'inline':
                    out += [(t, lab) for t, lab, _ in e[2]]
                else:
                    out.append((e[0], e[1]))
    return out


def bm(target):
    lat = {'ก': 'A', 'ข': 'B', 'ค': 'C', 'ง': 'D'}
    def asc(s): return ''.join(lat.get(c, c) for c in str(s)).replace('.', '_')
    k = target[0]
    if k == 'head':
        sub = {None: 'top', 'จุดประสงค์': 'obj', E: 'theory', 'ขั้นตอนการดำเนินงาน': 'proc', 'ผลการทดลอง': 'res',
               'สรุปผลการทดลอง': 'sum', 'อภิปรายผล': 'disc', 'ข้อเสนอแนะ': 'sug'}[target[3]]
        return 'c_h_%s_%d_%s' % (asc(target[1]), target[2], sub)
    return 'c_%s_%s' % (k, asc(target[1]))


# ---------------------------------------------------------------- where each target is in a PDF
MARKS = set(range(0x0E31, 0x0E32)) | set(range(0x0E34, 0x0E3B)) | set(range(0x0E47, 0x0E4F)) | set(range(0xF700, 0xF720))


def norm(s):
    """PDF text of Thai keeps vowel and tone marks unevenly: compare without them"""
    import unicodedata
    s = unicodedata.normalize('NFKC', s)              # math italic letters of equations become plain letters
    s = s.replace(chr(0x0E33), chr(0x0E32)).replace(NBSP, ' ').replace(ZWJ, '')
    s = ''.join(c for c in s if ord(c) not in MARKS)
    return re.sub(r'\s+', ' ', s).strip()


def pdf_lines(doc):
    """[(page index, y0, x0, x1, text, bold of first span)] in reading order"""
    out = []
    for pn in range(len(doc)):
        pg = doc[pn]
        for b in pg.get_text('dict')['blocks']:
            if b['type'] != 0: continue
            for ln in b['lines']:
                sp = [s for s in ln['spans'] if s['text'].strip()]
                if not sp: continue
                txt = ''.join(s['text'] for s in ln['spans'])
                out.append((pn, ln['bbox'][1], ln['bbox'][0], ln['bbox'][2], txt, 'Bold' in sp[0]['font']))
    out.sort(key=lambda r: (r[0], round(r[1] / 4), r[2]))
    return out


def locate_all(pdf_path, targets, header_text):
    """{target: (page index, y of its top)} for the targets, by the report's own text"""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    lines = pdf_lines(doc)
    bold = [r for r in lines if r[5]]
    exp_heads = [r for r in bold if re.match(r'การทดลองท \d ', norm(r[4]) + ' ')]
    assert len(exp_heads) == 8, [r[4][:30] for r in exp_heads]
    lab_heads = {lab: next(r for r in bold if norm(r[4]).startswith('LAB ' + lab + ':')) for lab in EXP_COUNT}
    loc = {}
    for t in targets:
        k = t[0]
        if k in ('fig', 'tbl'):
            key = norm(('รูปที่ ' if k == 'fig' else 'ตารางที่ ') + t[1]) + ' '
            caps = [r for r in bold if (norm(r[4]) + ' ').startswith(key)]
            assert len(caps) == 1, (t, [(r[0] + 1, r[4][:40]) for r in caps])
            pn, y = caps[0][0], caps[0][1]
            if k == 'fig':
                ims = [i['bbox'] for i in doc[pn].get_image_info() if i['bbox'][3] <= y + 6 and i['bbox'][3] >= y - 110]
                assert ims, t
                low = max(i[3] for i in ims)
                loc[t] = (pn, min(i[1] for i in ims if i[3] >= low - 60))
            else:
                if t not in header_text:
                    loc[t] = (pn, y); continue
                h = norm(header_text[t])

                def header_hits(p, below):
                    return [r for r in lines if r[0] == p and r[1] < below and len(norm(r[4])) >= min(len(h), 4)
                            and h.startswith(norm(r[4]))]
                hit = header_hits(pn, y)
                assert hit, (t, h)
                top = (pn, hit[-1][1])                        # the header nearest above the caption
                p = pn
                while top[1] < 110 and p > 0:                 # header at the top of the page: the table may have begun earlier
                    prev = header_hits(p - 1, 1e9)
                    if not prev: break
                    cand = prev[-1]
                    if any(r[0] == p - 1 and r[1] > cand[1] and r[5] and re.match(r'(ตารางท|รปท) ', norm(r[4]))
                           for r in lines): break             # a caption follows it there: that is another table
                    p -= 1; top = (p, cand[1])
                loc[t] = top
        elif k == 'eq':
            hit = [r for r in lines if r[4].strip() == '(%s)' % t[1] and r[3] > doc[r[0]].rect.width - 70]
            assert len(hit) == 1, (t, hit)
            loc[t] = (hit[0][0], hit[0][1])
        elif k == 'head':
            lab, exp, sub = t[1], t[2], t[3]
            eh = exp_heads[EXP_BASE[lab] + exp - 1]
            if sub is None:
                loc[t] = (eh[0], eh[1]); continue
            nxt = exp_heads[EXP_BASE[lab] + exp] if EXP_BASE[lab] + exp < 8 else None
            after = [r for r in bold if (r[0], r[1]) > (eh[0], eh[1]) and (nxt is None or (r[0], r[1]) < (nxt[0], nxt[1]))
                     and norm(r[4]) == norm(sub)]
            assert after, t
            loc[t] = (after[0][0], after[0][1])
        elif k == 'sec':
            hit = [r for r in bold if (norm(r[4]) + ' ').startswith(norm(t[1]) + ' ') and r[2] < 80]
            assert hit, t
            loc[t] = (hit[0][0], hit[0][1])
        elif k == 'ref':
            hit = [r for r in bold if norm(r[4]).startswith(norm('อ้างอิง Lab ' + t[1]))]
            assert len(hit) == 1, (t, hit)
            loc[t] = (hit[0][0], hit[0][1])
        elif k == 'lab':
            loc[t] = (lab_heads[t[1]][0], lab_heads[t[1]][1])
    return loc, doc


# ---------------------------------------------------------------- build
def build(src, pages_pdf, out):
    from lxml import etree
    z = zipfile.ZipFile(src)
    doc = etree.fromstring(z.read('word/document.xml'))
    body = doc.find(W + 'body')

    def txt(e): return ''.join((t.text or '') for t in e.iter() if t.tag in (W + 't', M + 't'))
    def clean(s): return s.replace(ZWJ, '').replace(NBSP, ' ')
    def centered(p):
        jc = p.find(W + 'pPr/' + W + 'jc'); return jc is not None and jc.get(W + 'val') == 'center'
    paras = [c for c in body if c.tag == W + 'p']
    assert not any(clean(txt(p)).startswith('ภาคผนวก ง') for p in paras), 'ภาคผนวก ง is already there'
    exp_heads = [p for p in paras if re.match(r'การทดลองที่ \d ', clean(txt(p)))]
    assert len(exp_heads) == 8, len(exp_heads)

    header_text = {}

    def find(t):
        k = t[0]
        if k in ('fig', 'tbl'):
            key = ('รูปที่ ' if k == 'fig' else 'ตารางที่ ') + t[1] + ' '
            caps = [p for p in paras if centered(p) and clean(txt(p)).startswith(key)]
            assert len(caps) == 1, (t, len(caps))
            prev = caps[0].getprevious()
            if prev.tag == W + 'tbl':
                # not in a repeating header row: Word's PDF link would go to the table's last page
                trs = prev.findall(W + 'tr')
                data = [r for r in trs if r.find(W + 'trPr/' + W + 'tblHeader') is None] or trs
                first = data[0].find(W + 'tc/' + W + 'p')
                if k == 'tbl':
                    header_text[t] = txt(prev.find(W + 'tr/' + W + 'tc'))
                return first
            assert k == 'fig' and prev.tag == W + 'p' and prev.find('.//' + W + 'drawing') is not None, t
            return prev
        if k == 'eq':
            hit = [p for p in paras if ''.join((x.text or '') for x in p.iter(W + 't')).strip() == '(%s)' % t[1]
                   and p.find('.//' + M + 'r') is not None]
            assert len(hit) == 1, (t, len(hit))
            return hit[0]
        if k == 'head':
            lab, exp, sub = t[1], t[2], t[3]
            i = EXP_BASE[lab] + exp - 1
            eh = exp_heads[i]
            if sub is None: return eh
            a = paras.index(eh); b = paras.index(exp_heads[i + 1]) if i + 1 < 8 else len(paras)
            hit = [p for p in paras[a:b] if clean(txt(p)).strip() == sub]
            assert len(hit) == 1, (t, len(hit))
            return hit[0]
        if k == 'sec':
            hit = [p for p in paras if clean(txt(p)).startswith(t[1] + ' ') and not centered(p)]
            assert len(hit) == 1, (t, len(hit))
            return hit[0]
        if k == 'ref':
            hit = [p for p in paras if clean(txt(p)).startswith('อ้างอิง Lab ' + t[1])]
            assert len(hit) == 1, (t, len(hit))
            return hit[0]
        raise ValueError(t)

    links = all_links()
    targets = []
    for t, _ in links:
        if t not in targets: targets.append(t)
    nid = 1000
    for t in targets:
        p = find(t)
        s = etree.Element(W + 'bookmarkStart'); s.set(W + 'id', str(nid)); s.set(W + 'name', bm(t))
        e = etree.Element(W + 'bookmarkEnd'); e.set(W + 'id', str(nid)); nid += 1
        at = 1 if p.find(W + 'pPr') is not None else 0
        p.insert(at, e); p.insert(at, s)

    loc, _ = locate_all(pages_pdf, targets, header_text)   # Word works the numbers out again when it exports
    page = {t: loc[t][0] + 1 for t in targets}

    # ---- templates taken from the report itself
    def para_starting(s):
        hit = [p for p in paras if clean(txt(p)).startswith(s)]; assert len(hit) == 1, (s, len(hit)); return hit[0]
    title_src = para_starting('ภาคผนวก ค ')
    head_src = para_starting('ค.1 ระบบควบคุม')
    intro_src = para_starting('ก่อนวิเคราะห์ ได้ตรวจสอบ')
    cap_src = [p for p in paras if centered(p) and clean(txt(p)).startswith('ตารางที่ ก.3 ')][0]
    tbl_src = cap_src.getprevious()
    font = copy.deepcopy(tbl_src.find('.//' + W + 'rFonts'))

    def tmpl(p):
        q = copy.deepcopy(p)
        for b in q.findall(W + 'bookmarkStart') + q.findall(W + 'bookmarkEnd'): q.remove(b)
        return q

    def rpr(size=28, bold=False, link=False):
        r = etree.Element(W + 'rPr'); r.append(copy.deepcopy(font))
        if bold: etree.SubElement(r, W + 'b'); etree.SubElement(r, W + 'bCs')
        if link: etree.SubElement(r, W + 'color').set(W + 'val', BLUE)
        etree.SubElement(r, W + 'sz').set(W + 'val', str(size)); etree.SubElement(r, W + 'szCs').set(W + 'val', str(size))
        if link: etree.SubElement(r, W + 'u').set(W + 'val', 'single')
        etree.SubElement(r, W + 'cs')
        return r

    def run(s, **kw):
        r = etree.Element(W + 'r'); r.append(rpr(**kw))
        t = etree.SubElement(r, W + 't'); t.text = s; t.set(SP, 'preserve')
        return r

    def fld(kind):
        r = etree.Element(W + 'r'); r.append(rpr()); etree.SubElement(r, W + 'fldChar').set(W + 'fldCharType', kind); return r

    def link(t, label):
        h = etree.Element(W + 'hyperlink'); h.set(W + 'anchor', bm(t)); h.set(W + 'history', '1')
        h.append(run(label.replace(' ', NBSP), link=True))
        return [h]

    def pageref(t):
        ins = etree.Element(W + 'r'); ins.append(rpr())
        it = etree.SubElement(ins, W + 'instrText'); it.text = ' PAGEREF %s \\h ' % bm(t); it.set(SP, 'preserve')
        return [run(NBSP + '(น.' + NBSP), fld('begin'), ins, fld('separate'), run(str(page[t])), fld('end'), run(')')]

    def cell_p(parts, jc='left', keep=False):
        p = etree.Element(W + 'p'); pp = etree.SubElement(p, W + 'pPr')
        if keep: etree.SubElement(pp, W + 'keepNext')
        sp = etree.SubElement(pp, W + 'spacing')
        for a, v in (('before', '0'), ('after', '0'), ('line', '240'), ('lineRule', 'auto')): sp.set(W + a, v)
        etree.SubElement(pp, W + 'jc').set(W + 'val', jc)
        for x in parts: p.append(x)
        return p

    WIDTHS = [500, 3180, 760, 5306]
    assert sum(WIDTHS) == 9746

    def cell(i, ps, shade=False):
        tc = etree.Element(W + 'tc'); pr = etree.SubElement(tc, W + 'tcPr')
        w = etree.SubElement(pr, W + 'tcW'); w.set(W + 'w', str(WIDTHS[i])); w.set(W + 'type', 'dxa')
        if shade:
            sh = etree.SubElement(pr, W + 'shd'); sh.set(W + 'val', 'clear'); sh.set(W + 'color', 'auto'); sh.set(W + 'fill', 'E8EEF5')
        etree.SubElement(pr, W + 'vAlign').set(W + 'val', 'center')
        for p in ps: tc.append(p)
        return tc

    def row(cells, header=False):
        tr = etree.Element(W + 'tr'); pr = etree.SubElement(tr, W + 'trPr'); etree.SubElement(pr, W + 'cantSplit')
        if header: etree.SubElement(pr, W + 'tblHeader')
        for c in cells: tr.append(c)
        return tr

    def entry_paras(entries, keep):
        ps = []
        for e in entries:
            if e[0] == 'inline':
                parts = [run(e[1] + ' ')]
                for n, (t, label, _) in enumerate(e[2]):
                    if n: parts.append(run(' '))
                    parts += link(t, label) + pageref(t)
                ps.append(cell_p(parts, keep=keep))
            else:
                t, label, note = e
                ps.append(cell_p(link(t, label) + pageref(t) + ([run(' ' + note)] if note else []), keep=keep))
        return ps

    new = []
    title = tmpl(title_src)
    tr_ = [c for c in title if c.tag == W + 'r']; assert len(tr_) == 1
    tr_[0].find(W + 't').text = 'ภาคผนวก ง สารบัญ Criteria และตำแหน่งของเนื้อหาที่ตอบ Criteria แต่ละข้อ'
    new.append(title)
    intro = tmpl(intro_src)
    ir = [c for c in intro if c.tag == W + 'r']; assert len(ir) == 1
    ir[0].find(W + 't').text = ('ตารางที่ ง.1 ถึงตารางที่ ง.3 เรียง Criteria ตามตารางที่ 1 ของคู่มือ Lab 2 และระบุรูป ตาราง สมการ '
                                'หรือหัวข้อของรายงานที่ตอบ Criteria แต่ละข้อ ชื่อที่ขีดเส้นใต้คลิกเพื่อไปยังตำแหน่งนั้นได้ '
                                'และตัวเลขในวงเล็บคือเลขหน้า')
    new.append(intro)
    for n, (lab, name, total, rows) in enumerate(LABS, 1):
        h = tmpl(head_src)
        hr = [c for c in h if c.tag == W + 'r']; assert len(hr) == 1
        hr[0].find(W + 't').text = 'ง.%d Criteria ของ Lab %s %s (คะแนนเต็ม %s)' % (n, lab, name, total)
        new.append(h)
        tbl = etree.Element(W + 'tbl'); tbl.append(copy.deepcopy(tbl_src.find(W + 'tblPr')))
        grid = etree.SubElement(tbl, W + 'tblGrid')
        for w in WIDTHS: etree.SubElement(grid, W + 'gridCol').set(W + 'w', str(w))
        heads = ['ข้อ', 'Criteria', 'คะแนน', 'เนื้อหาที่ตอบ (คลิกชื่อเพื่อไปยังตำแหน่ง)']
        tbl.append(row([cell(i, [cell_p([run(s, bold=True)], jc='center', keep=True)], shade=True) for i, s in enumerate(heads)], header=True))
        assert abs(sum(float(s) for _, s, _ in rows) - float(total)) < 1e-9, (lab, sum(float(s) for _, s, _ in rows))
        for i, (crit, score, entries) in enumerate(rows, 1):
            keep = i == len(rows)                           # the last row stays with the caption below
            tbl.append(row([cell(0, [cell_p([run(str(i))], jc='center', keep=keep)]),
                            cell(1, [cell_p([run(crit)], keep=keep)]),
                            cell(2, [cell_p([run(score)], jc='center', keep=keep)]),
                            cell(3, entry_paras(entries, keep))]))
        new.append(tbl)
        cap = tmpl(cap_src)
        cr = [c for c in cap if c.tag == W + 'r']; assert len(cr) == 2
        cr[0].find(W + 't').text = 'ตารางที่ ง.%d ' % n
        cr[1].find(W + 't').text = 'Criteria ของ Lab %s %s และตำแหน่งของเนื้อหาที่ตอบ' % (lab, name)
        new.append(cap)
    sect = body.find(W + 'sectPr'); at = list(body).index(sect)
    for k, el in enumerate(new): body.insert(at + k, el)

    names = [b.get(W + 'name') for b in doc.iter(W + 'bookmarkStart')]
    assert len(names) == len(set(names)) == len(targets), (len(names), len(set(names)), len(targets))
    xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(out, 'w') as zo:
        for info in z.infolist():
            zo.writestr(info, xml if info.filename == 'word/document.xml' else z.read(info.filename), compress_type=info.compress_type)
    z.close()
    print('wrote', out, '| criteria', sum(len(r) for _, _, _, r in LABS), '| links', len(links), '| targets', len(targets))


# ---------------------------------------------------------------- the links Word wrote into an exported PDF
def index_links(path):
    """(first page index of ภาคผนวก ง, [(number shown, page the link goes to)] one per link, in reading order)"""
    import pymupdf
    doc = pymupdf.open(path)
    start = next(r[0] for r in pdf_lines(doc) if r[5] and norm(r[4]).startswith(norm('ภาคผนวก ง ')))
    out = []; names = 0
    for pn in range(start, len(doc)):
        pg = doc[pn]
        chars = [((c['bbox'][0] + c['bbox'][2]) / 2, (c['bbox'][1] + c['bbox'][3]) / 2, c['c'])
                 for b in pg.get_text('rawdict')['blocks'] if b['type'] == 0
                 for ln in b['lines'] for sp in ln['spans'] for c in sp['chars']]
        found = []
        for l in pg.get_links():
            assert l['kind'] == pymupdf.LINK_GOTO, l
            r = pymupdf.Rect(l['from'])
            t = ''.join(c for (x, y, c) in chars if r.x0 <= x <= r.x1 and r.y0 <= y <= r.y1).strip()
            if re.fullmatch(r'[\d\s.()]*\d[\d\s.()]*', t):   # a page number (its rectangle may take in the bracket)
                found.append((r.y0, r.x0, int(re.sub(r'\D', '', t)), l['page'] + 1))
            else:
                names += 1
        rows_ = []
        for f in sorted(found):                                 # line by line, then left to right
            if not rows_ or f[0] - rows_[-1][0][0] > 4: rows_.append([])
            rows_[-1].append(f)
        out += [(f[2], f[3]) for r in rows_ for f in sorted(r, key=lambda f: f[1])]
    return (start, len(doc), names), out


def check(path):
    """every name in ภาคผนวก ง must be a link, and every page number shown must be the page its link goes to"""
    (start, n, names), found = index_links(path)
    wrong = [f for f in found if f[0] != f[1]]
    print('ภาคผนวก ง: pp. %d-%d | linked names (rectangles) %d for %d links | page numbers %d, wrong %d %s'
          % (start + 1, n, names, len(all_links()), len(found), len(wrong), wrong))
    assert len(found) == len(all_links()) and not wrong and names >= len(all_links())
    links = all_links()
    loc, _ = locate_all(path, list(dict.fromkeys(t for t, _ in links)), {})
    off = []
    for (t, label), (_, dest) in zip(links, found):
        want = loc[t][0] + 1
        ok = (want - 3 <= dest <= want) if t[0] == 'tbl' else dest == want     # a table: from its first page to its caption
        if not ok: off.append((label, dest, want))
    print('links that go to another page than their target:', len(off), off)
    assert not off


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == 'check':
        check(sys.argv[2])

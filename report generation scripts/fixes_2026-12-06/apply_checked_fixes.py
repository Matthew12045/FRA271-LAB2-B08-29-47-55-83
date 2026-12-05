#!/usr/bin/env python3
"""Fixes the user ticked in the fix checklist on 6 Dec 2026: T1, T4, T6, T7, A3, A5, A12, A14, C2.

  T1   p. 15  Dead Band expression: R i_NL V_dd -> R i_NL / V_dd
  T4   p. 14  pointer for the repeat SD: ตารางที่ ก.4 -> รูปที่ ก.10
  T6   Lab 2.2: the six "สมการ (n)" -> "สมการที่ n"
  T7   Lab 2.2: the paragraph after ตารางที่ 8 moves up, in front of the table, to fill the empty half of p. 34
              (--t7 fill). That alone only moves the gap to p. 36, so the default (--t7 pack) also moves the
              next paragraph (การเร่งแบบ Ramp ...) in front of the table: รูปที่ 25 then fits on p. 36 and Lab 2.2
              ends one page earlier
  A3   p. 14  the 48.7% is named as the mean of the five PWM frequencies and tied to the 48.5% of Experiment 2;
              the conclusion quotes 48.7% in place of "ประมาณ 49%"
  A5   p. 12  first results sentence cites รูปที่ ก.6
  A12  one sentence with the measured gain of the model's filter (6 Dec: the user kept the old รูปที่ 15,
              so run without --fig15 and --a12-caption)
  A14  p. 24  one textbook added to the Lab 2.1 reference list
  C2   ตารางที่ 9, lower half: the four topic rows become two ข้อดี rows and two ข้อเสีย rows (first column
              merged), one line each as before, so the table keeps its height

usage: apply_checked_fixes.py IN.docx OUT.docx [--fig15 NEW.png --a12-text "…" --a12-caption "…"] [--skip ID,ID]
                                              [--a3 full|short] [--t7 pack|fill]
"""
import sys, re, copy, zipfile, argparse
from lxml import etree

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--fig15'); ap.add_argument('--a12-text'); ap.add_argument('--a12-caption')
ap.add_argument('--skip', default='')
ap.add_argument('--a3', default='full', choices=['full', 'short'])
ap.add_argument('--t7', default='pack', choices=['pack', 'fill'])
args = ap.parse_args()
SKIP = set(x for x in args.skip.split(',') if x)

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
SP = '{http://www.w3.org/XML/1998/namespace}space'


def txt(e): return ''.join((t.text or '') for t in e.iter() if t.tag in (W + 't', M + 't'))
def wtxt(e): return ''.join((t.text or '') for t in e.iter(W + 't'))


z = zipfile.ZipFile(args.src)
doc = etree.fromstring(z.read('word/document.xml'))
body = doc.find(W + 'body')
replaced_media = {}


def one(start, contains=False):
    hits = [p for p in body if p.tag == W + 'p' and ((start in txt(p)) if contains else txt(p).strip().startswith(start))]
    assert len(hits) == 1, (start, len(hits))
    return hits[0]


def settext(r, s):
    t = r.find(W + 't'); t.text = s; t.set(SP, 'preserve')


def replace_in(p, old, new):
    """replace old (found once in the paragraph's plain text, possibly across runs) by new"""
    ts = list(p.iter(W + 't')); full = ''.join(t.text or '' for t in ts)
    assert full.count(old) == 1, (old, full.count(old))
    i = full.find(old); pos = 0; first = True
    for t in ts:
        s = t.text or ''; a, b = pos, pos + len(s)
        lo, hi = max(a, i), min(b, i + len(old))
        if lo < hi:
            t.text = s[:lo - a] + (new if first else '') + s[hi - a:]; t.set(SP, 'preserve'); first = False
        pos = b
    assert not first


done = []

# ---- T1
if 'T1' not in SKIP:
    p = one('Dead Band ประมาณ', contains=True)
    om = [c for c in p if c.tag == M + 'oMath' and txt(c) == 'RiNLVdd=11.2%']; assert len(om) == 1
    k = list(om[0]); assert [c.tag for c in k] == [M + 'sSub', M + 'sSub', M + 'r'], [c.tag for c in k]
    slash = copy.deepcopy(k[2]); slash.find(M + 't').text = '/'
    om[0].insert(1, slash); assert txt(om[0]) == 'RiNL/Vdd=11.2%'
    done.append('T1')

# ---- T4
if 'T4' not in SKIP:
    replace_in(one('0.032 A (ตารางที่ ก.4)', contains=True), '0.032 A (ตารางที่ ก.4)', '0.032 A (รูปที่ ก.10)')
    done.append('T4')

# ---- T6
if 'T6' not in SKIP:
    n = 0
    for t in body.iter(W + 't'):
        if t.text and 'สมการ (' in t.text:
            new, k = re.subn(r'สมการ \((\d+)\)', r'สมการที่ \1', t.text); t.text = new; n += k
    assert n == 6, n
    assert not any('สมการ (' in (t.text or '') for t in body.iter(W + 't'))
    done.append('T6')

# ---- T7
if 'T7' not in SKIP:
    p = one('ที่ความเร็วเป้าหมายคงที่ (รูปที่ 23 และตารางที่ 8)')
    cap = one('รูปที่ 22 ผลการสั่ง Step Input')
    kids = list(body); i = kids.index(cap)
    assert kids[i + 1].tag == W + 'tbl' and txt(kids[i + 2]).strip().startswith('ตารางที่ 8 ') and kids[i + 3] is p
    body.remove(p); body.insert(i + 1, p)
    if args.t7 == 'pack':
        q = one('การเร่งแบบ Ramp ช้า ๆ จนถึงความเร็วสูง (R8)')
        kids = list(body); assert kids.index(q) > kids.index(p)
        body.remove(q); body.insert(list(body).index(p) + 1, q)
    done.append('T7')

# ---- A3
if 'A3' not in SKIP:
    p = one('ประสิทธิภาพสูงสุดเพิ่มขึ้นตาม Duty Cycle จนถึง 48.7%')
    old = 'จนถึง 48.7% ที่ Duty 100% (48.3–49.5% ระหว่างความถี่)'
    new = {'full': 'จนถึง 48.7% ที่ Duty 100% (ค่าเฉลี่ยของ 5 ความถี่ 48.3–49.5%; การทดลองที่ 2 ซึ่งรวมทุกความถี่ได้ 48.5%)',
           'short': 'จนถึงเฉลี่ย 48.7% ที่ Duty 100% (48.3–49.5% ระหว่างความถี่; รวมทุกความถี่ได้ 48.5%)'}[args.a3]
    replace_in(p, old, new)
    replace_in(one('จนสูงสุดประมาณ 49% ที่ Duty 100%', contains=True), 'จนสูงสุดประมาณ 49% ที่ Duty 100%', 'จนสูงสุดเฉลี่ย 48.7% ที่ Duty 100%')
    done.append('A3')

# ---- A5
if 'A5' not in SKIP:
    p = one('จากการทดลองพบว่าที่ความถี่ 10 Hz ซึ่งต่ำพอให้เห็นการตอบสนองในแต่ละคาบ')
    replace_in(p, 'ให้เห็นการตอบสนองในแต่ละคาบ ช่วง', 'ให้เห็นการตอบสนองในแต่ละคาบ (รูปที่ ก.6) ช่วง')
    done.append('A5')

# ---- A12
if 'A12' not in SKIP and (args.fig15 or args.a12_text or args.a12_caption):
    cap = one('รูปที่ 15 Bode Plot')
    kids = list(body); pic = kids[kids.index(cap) - 1]
    blips = pic.findall('.//' + A + 'blip'); assert len(blips) == 1
    rels = etree.fromstring(z.read('word/_rels/document.xml.rels'))
    target = {r.get('Id'): r.get('Target') for r in rels}[blips[0].get(R + 'embed')]
    assert target == 'media/lab21_fig15.png', target
    if args.fig15: replaced_media['word/' + target] = open(args.fig15, 'rb').read()
    if args.a12_caption:
        runs = [c for c in cap if c.tag == W + 'r']
        assert txt(runs[-1]).endswith('(a) Gain และ (b) Phase'), txt(runs[-1])
        settext(runs[-1], txt(runs[-1]) + ' ' + args.a12_caption)
    if args.a12_text:
        p = one('Bode Plot ของตัวกรองที่ออกแบบ (รูปที่ 15)')
        hit = re.findall(r'\(RMS\s0\.013\srad/s\)', wtxt(p)); assert len(hit) == 1, hit
        replace_in(p, hit[0], hit[0] + ' ' + args.a12_text)
    done.append('A12')

# ---- A14
if 'A14' not in SKIP:
    kids = list(body)
    head = one('อ้างอิง Lab 2.1 DC Motor'); i = kids.index(head)
    assert txt(kids[i + 2]).startswith('คู่มือ FRA271 LAB 2 และ Starter Repository'), txt(kids[i + 2])[:60]
    ref = copy.deepcopy(kids[i + 2])
    rs = [c for c in ref if c.tag != W + 'pPr']; assert len(rs) == 1 and rs[0].tag == W + 'r'
    settext(rs[0], 'Hughes, A. & Drury, B. (2019). Electric Motors and Drives: Fundamentals, Types and Applications (5th ed.). Newnes.')
    body.insert(i + 3, ref)
    done.append('A14')

# ---- C2
if 'C2' not in SKIP:
    cap = one('ตารางที่ 9 '); kids = list(body); tb = kids[kids.index(cap) - 1]; assert tb.tag == W + 'tbl'
    rows = tb.findall(W + 'tr'); assert len(rows) == 10
    first = [txt(r.findall(W + 'tc')[0]) for r in rows]
    assert first[4:] == ['หัวข้อ', 'กระแสเฟส', 'ตำแหน่งที่ต้องรู้', 'แรงบิด', 'การคำนวณ', 'งานที่เหมาะ'], first
    assert not any(r.find('.//' + W + 'bookmarkStart') is not None for r in rows[5:])

    def cellruns(tc):
        ps = tc.findall(W + 'p'); assert len(ps) == 1
        return ps[0], [c for c in ps[0] if c.tag != W + 'pPr']

    def plain(tc, s):
        p, rs = cellruns(tc); assert rs[0].tag == W + 'r'
        for c in rs[1:]: p.remove(c)
        settext(rs[0], s)

    def merged(tc, first):
        pr = tc.find(W + 'tcPr'); assert pr.find(W + 'vMerge') is None
        vm = etree.Element(W + 'vMerge')
        if first: vm.set(W + 'val', 'restart')
        pr.insert(list(pr).index(pr.find(W + 'tcW')) + 1, vm)
        if not first:
            p, rs = cellruns(tc)
            for c in rs: p.remove(c)

    def row(label, first, left, right, theta=None):
        r = copy.deepcopy(rows[6] if theta else rows[7]); c = r.findall(W + 'tc')
        plain(c[0], label); merged(c[0], first)
        plain(c[1], left)
        if theta:
            p, rs = cellruns(c[2]); assert [x.tag for x in rs] == [W + 'r', M + 'oMath', W + 'r'] and txt(rs[1]) == 'θe', [txt(x) for x in rs]
            settext(rs[0], theta[0]); settext(rs[2], theta[1])
        else:
            plain(c[2], right)
        return r

    new = [row('ข้อดี', True, 'คำนวณน้อย: ตาราง 6 สถานะกับ PI ความเร็ว', 'แรงบิดเรียบ เงียบ ควบคุมแรงบิดได้แม่นยำ'),
           row('ข้อดี', False, 'ใช้ตำแหน่งเพียง 6 จุดต่อคาบ ต้นทุนต่ำ', 'ประสิทธิภาพสูงกว่า หมุนเรียบที่ความเร็วต่ำ'),
           row('ข้อเสีย', True, 'Torque Ripple ทุก 60° มีเสียงและการสั่น', 'คำนวณมาก: Clarke, Park, PI 2 ตัว, SVPWM'),
           row('ข้อเสีย', False, 'กระแสสี่เหลี่ยมครั้งละ 2 เฟส ประสิทธิภาพต่ำกว่า', None,
               theta=('ต้องวัดกระแสและรู้มุม ', ' ต่อเนื่อง ต้นทุนสูงกว่า'))]
    at = list(tb).index(rows[5])
    for r in rows[5:9]: tb.remove(r)
    for k, r in enumerate(new): tb.insert(at + k, r)
    first = [txt(r.findall(W + 'tc')[0]) for r in tb.findall(W + 'tr')]
    assert first[4:] == ['หัวข้อ', 'ข้อดี', '', 'ข้อเสีย', '', 'งานที่เหมาะ'], first
    done.append('C2')

xml = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
with zipfile.ZipFile(args.out, 'w') as zo:
    for info in z.infolist():
        data = xml if info.filename == 'word/document.xml' else replaced_media.get(info.filename, z.read(info.filename))
        zo.writestr(info, data, compress_type=info.compress_type)
z.close()
print('applied:', ', '.join(done), '| wrote', args.out)

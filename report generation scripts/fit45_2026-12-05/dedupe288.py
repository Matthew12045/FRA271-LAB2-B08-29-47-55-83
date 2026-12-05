"""dedupe288.py IN.docx OUT.docx — Exp 1 discussion: drop the repeated formula and the repeated '4.9 %' statement."""
import re, sys, zipfile
from lxml import etree
src, out = sys.argv[1:3]
z = zipfile.ZipFile(src); raw = z.read('word/document.xml').decode('utf-8')
key = 'นอกจากนี้ เมื่อมีโหลด'; assert raw.count(key) == 1
i = raw.find(key); a = max(raw.rfind('<w:p>', 0, i), raw.rfind('<w:p ', 0, i)); b = raw.find('</w:p>', i) + 6
blk = raw[a:b]
maths = list(re.finditer(r'<m:oMath>.*?</m:oMath>', blk, flags=re.S))
assert len(maths) == 4, len(maths)
# 1) remove the first (duplicate) formula and the single-space run after it
first = maths[0]
after = blk[first.end():]
m_sp = re.match(r'<w:r>(?:(?!</w:r>).)*<w:t xml:space="preserve"> </w:t></w:r>', after, flags=re.S)
assert m_sp, after[:300]
blk = blk[:first.start()] + after[m_sp.end():]
# 2) wording: "... ประมาณได้จาก T sin(90°/M) ซึ่งที่ M = 32 เหลือประมาณ 4.9% ของ Holding Torque ดังนั้น..."
maths = list(re.finditer(r'<m:oMath>.*?</m:oMath>', blk, flags=re.S))
assert len(maths) == 3
thold = maths[1]                                   # the lone T_hold: drop it and the " ที่ " run after it
seg_before = blk[:thold.start()]; seg_after = blk[thold.end():]
n1 = seg_before.count('  ประมาณ 4.9% ของ '); assert n1 == 1, n1
seg_before = seg_before.replace('  ประมาณ 4.9% ของ ', ' ซึ่งที่ ')
m_at = re.match(r'<w:r>(?:(?!</w:r>).)*<w:t xml:space="preserve"> ที่ </w:t></w:r>', seg_after, flags=re.S)
assert m_at, seg_after[:300]
seg_after = seg_after[m_at.end():]
old = ' แรงบิดส่วนนี้อยู่ที่ประมาณ 4.9% ของ Holding Torque ดังนั้น'
assert seg_after.count(old) == 1
seg_after = seg_after.replace(old, ' เหลือประมาณ 4.9% ของ Holding Torque ดังนั้น')
blk = seg_before + seg_after
raw = raw[:a] + blk + raw[b:]
etree.fromstring(raw.encode('utf-8'))
with zipfile.ZipFile(out, 'w') as zo:
    for info in z.infolist():
        data = raw.encode('utf-8') if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
print('new text:', ''.join(re.findall(r'<(?:w|m):t[^>]*>([^<]*)</(?:w|m):t>', blk)))

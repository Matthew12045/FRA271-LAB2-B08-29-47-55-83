"""resize_fig.py IN.docx OUT.docx rId new_cx  — scale one inline picture (keeps aspect ratio)."""
import re, sys, zipfile
from lxml import etree
src, out, rid, new_cx = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
z = zipfile.ZipFile(src); raw = z.read('word/document.xml').decode('utf-8')
assert raw.count('r:embed="%s"' % rid) == 1
i = raw.find('r:embed="%s"' % rid); a = raw.rfind('<w:drawing>', 0, i); b = raw.find('</w:drawing>', i)
blk = raw[a:b]
m = re.search(r'<wp:extent cx="(\d+)" cy="(\d+)"/>', blk); cx, cy = int(m.group(1)), int(m.group(2))
new_cy = round(cy * new_cx / cx)
old = 'cx="%d" cy="%d"' % (cx, cy)
assert blk.count(old) == 2, blk.count(old)
raw = raw[:a] + blk.replace(old, 'cx="%d" cy="%d"' % (new_cx, new_cy)) + raw[b:]
etree.fromstring(raw.encode('utf-8'))
with zipfile.ZipFile(out, 'w') as zo:
    for info in z.infolist():
        data = raw.encode('utf-8') if info.filename == 'word/document.xml' else z.read(info.filename)
        zo.writestr(info, data, compress_type=info.compress_type)
print(rid, cx, cy, '->', new_cx, new_cy, f'({new_cx/360000:.2f} x {new_cy/360000:.2f} cm)')

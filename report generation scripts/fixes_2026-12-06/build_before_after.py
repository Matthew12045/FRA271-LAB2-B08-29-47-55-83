#!/usr/bin/env python3
"""Before/after page for the nine fixes of 6 Dec 2026. usage: build_before_after.py BEFORE.pdf AFTER.pdf OUT.html"""
import sys, os, io, html, base64
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'review_2026-12-06'))
from crops import Crops, norm, X0, X1
import fitz
from PIL import Image

BEF, AFT, OUT = sys.argv[1:4]
cb, ca = Crops(BEF), Crops(AFT)
E = html.escape
miss = []


def find(c, pages, anchors):
    """first page in pages with a line containing every anchor (normalized); returns (page, [rects])"""
    for pg in pages:
        ls = c.lines(pg); hits = []
        for a in anchors:
            h = [r for r, s, b, blk in ls if norm(a) in norm(s)]
            if not h: break
            hits.append(h[0])
        else:
            return pg, hits
    return None, []


def crop(c, pages, anchors, up=40, down=40, dpi=110):
    pg, hits = find(c, pages, anchors)
    if pg is None:
        miss.append('%s %s' % (os.path.basename(c.pdf.name), anchors)); return None
    y0 = min(r.y0 for r in hits) - up; y1 = max(r.y1 for r in hits) + down
    jpg, im = c.render(pg, (X0, max(y0, 40), X1, min(y1, 800)), hits, dpi=dpi)
    return pg, jpg, im


def img(t, label):
    if t is None: return '<div class="miss">not found</div>'
    pg, jpg, im = t
    return '<figure><figcaption>%s, p. %d</figcaption><img src="data:image/jpeg;base64,%s" width="%d" height="%d" alt="%s p. %d"></figure>' % (
        label, pg, base64.b64encode(jpg).decode(), im.width, im.height, label, pg)


def pages(c, pgs, dpi=36):
    ims = [c.render(p, c.pdf[p - 1].rect, dpi=dpi)[1] for p in pgs]
    W = sum(i.width for i in ims) + 8 * (len(ims) - 1); H = max(i.height for i in ims)
    s = Image.new('RGB', (W, H), (150, 150, 150)); x = 0
    for i in ims: s.paste(i, (x, 0)); x += i.width + 8
    b = io.BytesIO(); s.save(b, 'JPEG', quality=78)
    return '<figure><figcaption>pp. %d–%d</figcaption><img src="data:image/jpeg;base64,%s" width="%d" height="%d" alt="pages"></figure>' % (
        pgs[0], pgs[-1], base64.b64encode(b.getvalue()).decode(), s.width, s.height)


L21 = range(2, 25); L22b, L22a = range(25, 40), range(25, 39); L23b, L23a = range(40, 47), range(39, 46)
FIX = []


def fix(iid, title, what, flag, pairs):
    FIX.append((iid, title, what, flag, pairs))


fix('T1', 'Dead Band expression, p. 15', 'The missing "/" is put back: R i<sub>NL</sub> / V<sub>dd</sub> = 11.2%.', '',
    [(crop(cb, L21, ['11.2%']), crop(ca, L21, ['11.2%']))])
fix('T4', 'Pointer for the repeat SD, p. 14', '"0.032 A (ตารางที่ ก.4)" becomes "(รูปที่ ก.10)": the 0.82 rad/s and 0.032 A are printed in รูปที่ ก.10.', '',
    [(crop(cb, L21, ['0.032 A']), crop(ca, L21, ['0.032 A']))])
fix('T6', 'Equation references in Lab 2.2', 'All six "สมการ (n)" become "สมการที่ n", as in Labs 2.1 and 2.3. Two of the six shown.', '',
    [(crop(cb, L22b, ['สมการ (16)'], 30, 30), crop(ca, L22a, ['สมการที่ 16'], 30, 30)),
     (crop(cb, L22b, ['สมการ (19)'], 30, 30), crop(ca, L22a, ['สมการที่ 19'], 30, 30))])
fix('T7', 'Empty space in Lab 2.2', 'The paragraph after ตารางที่ 8 and the next one (การเร่งแบบ Ramp …) now sit in front of the table, so the empty half of p. 34 fills. '
    'รูปที่ 25 then fits on p. 36 and Lab 2.2 ends one page earlier: body 44 pages instead of 45.',
    'Two paragraphs move, not one. Moving only the first one shifted the gap to p. 36 and saved nothing.',
    [('pages', pages(cb, list(range(34, 40))), pages(ca, list(range(34, 39))))])
fix('A3', 'Efficiency 48.7% named, p. 14 and the conclusion', 'The 48.7% is called the mean of the 5 PWM frequencies and tied to the 48.5% of Experiment 2; '
    'the conclusion says "เฉลี่ย 48.7%" instead of "ประมาณ 49%".', 'My wording: check that it reads the way your group wants.',
    [(crop(cb, L21, ['48.3']), crop(ca, L21, ['48.3'])),
     (crop(cb, L21, ['ประมาณ 49%'], 30, 30), crop(ca, L21, ['เฉลี่ย 48.7% ที่ Duty 100%'], 30, 30))])
fix('A5', 'First Experiment 3 result cites its figure, p. 12', '"(รูปที่ ก.6)" added after "ให้เห็นการตอบสนองในแต่ละคาบ".', '',
    [(crop(cb, L21, ['ให้เห็นการตอบสนองในแต่ละคาบ']), crop(ca, L21, ['ให้เห็นการตอบสนองในแต่ละคาบ']))])
fix('A12', 'Measured points on รูปที่ 15, pp. 22–23', 'Open circles on panel (a) show the gain measured on the filter the model ran during the recordings: '
    'the logged "Filtered speed" over the raw speed at the PWM frequency (5, 10, 50, 100, 200 Hz; 15–45 settled steps each). '
    'Measured against designed: −0.27/−0.26, −3.05/−3.01, −28.2/−28.1, −40.6/−40.6, −54.4/−54.6 dB, so within 0.2 dB. '
    'One sentence in the text and "จุดคือค่าที่วัดได้" in the caption say so. Same figure size.',
    'Your 23 Nov rule was no spectrum of a filtered signal. These points are not taken from a spectrum: each one is a fit of a single sine at the PWM frequency, in the time domain, to the raw and the filtered speed of the same steady step. '
    'If you still would rather not show any measured gain of the filtered signal, I drop A12 and keep the other eight.',
    [(crop(cb, range(21, 25), ['รูปที่ 15 Bode'], 230, 30, 95), crop(ca, range(21, 25), ['รูปที่ 15 Bode'], 230, 30, 95)),
     (crop(cb, range(21, 25), ['0.013 rad/s)'], 70, 12), [crop(ca, range(21, 25), ['0.013 rad/s)'], 70, 12), crop(ca, range(23, 24), ['0.2 dB'], 4, 8)])])
fix('A14', 'A textbook in the Lab 2.1 references, p. 24', 'Added: Hughes, A. & Drury, B. (2019). Electric Motors and Drives, 5th ed. Newnes.',
    'My pick of a standard DC motor and drives textbook; the report does not cite it in the text. Swap it for a book your group actually used, if there is one.',
    [(crop(cb, L21, ['อ้างอิง Lab 2.1'], 10, 140), crop(ca, L21, ['อ้างอิง Lab 2.1'], 10, 160))])
fix('C2', 'ตารางที่ 9: pros and cons of 6-Step and FOC', 'The four topic rows of the lower half become two ข้อดี rows and two ข้อเสีย rows, one line per cell, so the table keeps its height. '
    'Content kept: 6 states with PI, 6 positions per cycle, Torque Ripple every 60°, square currents 2 phases at a time; FOC smooth and quiet torque, Clarke/Park/2 PI/SVPWM, needs current and θe.',
    'Added by me: "ต้นทุนต่ำ / ต้นทุนสูงกว่า" and "ประสิทธิภาพสูงกว่า / ต่ำกว่า" and "หมุนเรียบที่ความเร็วต่ำ" for FOC. These are textbook statements, not measured in your lab.',
    [(crop(cb, L23b, ['ตารางที่ 9 เปรียบเทียบ'], 300, 24, 105), crop(ca, L23a, ['ตารางที่ 9 เปรียบเทียบ'], 300, 24, 105))])

cards = []
for iid, title, what, flag, pairs in FIX:
    rows = []
    for p in pairs:
        if p[0] == 'pages': rows.append('<div class="pair"><div><h4>Now</h4>%s</div><div><h4>After the fix</h4>%s</div></div>' % (p[1], p[2]))
        else: rows.append('<div class="pair"><div><h4>Now</h4>%s</div><div><h4>After the fix</h4>%s</div></div>' % (img(p[0], 'Now'), ''.join(img(x, 'After') for x in (p[1] if isinstance(p[1], list) else [p[1]]))))
    cards.append('<section class="card" id="%s"><h2><span class="id">%s</span> %s</h2><p>%s</p>%s%s</section>' % (
        iid, iid, E(title), what, ('<p class="flag"><b>Your call.</b> %s</p>' % E(flag)) if flag else '', ''.join(rows)))

page = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>B08 Lab 2: nine fixes, before and after</title><style>
:root{--bg:#f1f3f6;--s:#fff;--ink:#18202b;--mut:#5a6573;--line:#d8dde5;--acc:#2c47ad;--fl:#fff4dc;--flb:#e0b040}
@media (prefers-color-scheme:dark){:root{--bg:#11151b;--s:#1a2029;--ink:#e7ebf0;--mut:#9aa5b3;--line:#2d3642;--acc:#93a7ff;--fl:#3a3013;--flb:#a07a20;color-scheme:dark}}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Sarabun","Thonburi",system-ui,sans-serif}
main{max-width:1500px;margin:0 auto;padding:24px 16px 80px}h1{margin:0 0 4px;font-size:28px}.sub{color:var(--mut);margin:0 0 14px;max-width:90ch}
.box{background:var(--s);border:1px solid var(--line);border-radius:10px;padding:12px 18px;margin:12px 0}.box li{margin:3px 0}
nav a{display:inline-block;margin:0 8px 6px 0;padding:2px 10px;border:1px solid var(--line);border-radius:12px;color:var(--acc);text-decoration:none;background:var(--s)}
.card{background:var(--s);border:1px solid var(--line);border-left:5px solid var(--acc);border-radius:10px;padding:14px 18px;margin:18px 0;scroll-margin-top:12px}
h2{margin:0 0 6px;font-size:20px}.id{color:var(--acc)}p{margin:6px 0;max-width:110ch}
.flag{background:var(--fl);border-left:4px solid var(--flb);padding:6px 10px;border-radius:4px}
.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px;margin-top:10px}
h4{margin:0 0 2px;font-size:13px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
figure{margin:0}figcaption{font-size:12px;color:var(--mut)}img{max-width:100%;height:auto;border:1px solid var(--line);display:block}
.miss{color:#c33}@media (max-width:760px){.pair{grid-template-columns:minmax(0,1fr)}}
</style></head><body><main>
<h1>B08 Lab 2 report: nine fixes, before and after</h1>
<p class="sub">Trial copy only. The main report and Drive are not changed. Highlighted lines are the spots that changed; the left side is the current report, the right side the trial.</p>
<div class="box"><b>Checks on the trial (Word export):</b><ul>
<li>85 pages; body 44 pages (was 45): Lab 2.1 pp. 2–24 as before, Lab 2.2 pp. 25–38 (one page shorter after T7), Lab 2.3 pp. 39–45.</li>
<li>Appendix starts on p. 46; ภาคผนวก ง has every page number right and all 133 links go to their targets.</li>
<li>Text compare of the whole body: only the nine changes differ, besides line breaks.</li>
<li>p. 14 was full; the longer A3 sentence moves one line onto p. 15, which had room. p. 24 still has 3 free lines.</li></ul></div>
<nav>@@NAV@@</nav>@@CARDS@@</main></body></html>""".replace('@@NAV@@', ''.join('<a href="#%s">%s</a>' % (f[0], f[0]) for f in FIX)).replace('@@CARDS@@', '\n'.join(cards))
open(OUT, 'w', encoding='utf-8').write(page)
print('wrote', OUT, round(len(page) / 1e6, 2), 'MB | missing:', miss or 'none')

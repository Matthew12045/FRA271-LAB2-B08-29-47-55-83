"""Page crops for the issue review page: text bands with highlighted anchors, figures, tables, pages."""
import io, re, base64, unicodedata
import fitz
from PIL import Image, ImageDraw

X0, X1 = 44, 552


def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = ''.join(c for c in s if not (ord(c) == 0x0E31 or 0x0E34 <= ord(c) <= 0x0E3A
                                     or 0x0E47 <= ord(c) <= 0x0E4E or 0xF700 <= ord(c) <= 0xF71F))
    return re.sub(r'\s+', ' ', s).strip()


class Crops:
    def __init__(self, pdf_path):
        self.pdf = fitz.open(pdf_path)
        self.warn = []

    def lines(self, pg):
        out = []
        for b in self.pdf[pg - 1].get_text('dict')['blocks']:
            for l in b.get('lines', []):
                sp = [s for s in l['spans'] if s['text'].strip()]
                if sp:
                    out.append((fitz.Rect(l['bbox']), ''.join(s['text'] for s in l['spans']), 'Bold' in sp[0]['font'],
                                fitz.Rect(b['bbox'])))
        return out

    def caption(self, pg, label):
        want = norm(label) + ' '
        for r, s, bold, blk in self.lines(pg):
            if bold and (norm(s) + ' ').startswith(want):
                return r, blk
        self.warn.append('caption not found: p.%d %s' % (pg, label)); return None, None

    def render(self, pg, clip, marks=(), dpi=115):
        page = self.pdf[pg - 1]
        clip = fitz.Rect(clip) & page.rect
        pix = page.get_pixmap(clip=clip, dpi=dpi)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples).convert('RGBA')
        k = dpi / 72.0
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for m in marks:
            box = [(m.x0 - clip.x0 - 2) * k, (m.y0 - clip.y0 - 1) * k, (m.x1 - clip.x0 + 2) * k, (m.y1 - clip.y0 + 1) * k]
            d.rectangle(box, fill=(255, 214, 0, 70), outline=(214, 40, 40, 255), width=2)
        im = Image.alpha_composite(im, ov).convert('RGB')
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=80, optimize=True)
        return buf.getvalue(), im

    # ---- crop kinds
    def text(self, pg, anchors, up=30, down=30, pick=None):
        page = self.pdf[pg - 1]; marks = []
        for n, a in enumerate(anchors):
            hits = page.search_for(a)
            if not hits:
                self.warn.append('anchor not found: p.%d %r' % (pg, a)); continue
            if pick and pick.get(a) is not None:
                hits = [hits[i] for i in pick[a] if i < len(hits)]
            marks += hits
        if not marks:
            return self.render(pg, (X0, 60, X1, 300))
        y0, y1 = min(m.y0 for m in marks) - up, max(m.y1 for m in marks) + down
        return self.render(pg, (X0, max(y0, 40), X1, min(y1, 800)), marks)

    def figure(self, pg, label, extra_up=0):
        c, blk = self.caption(pg, label)
        if c is None: return self.render(pg, (X0, 60, X1, 400))
        caps = [r for r, s, bold, b in self.lines(pg) if bold and re.match(r'(รปท|ตารางท) ', norm(s)) and r.y1 < c.y0 - 2]
        floor = max([r.y1 for r in caps], default=50)
        ims = [fitz.Rect(i['bbox']) for i in self.pdf[pg - 1].get_image_info() if i['bbox'][1] >= floor - 4 and i['bbox'][3] <= c.y0 + 6]
        top = min([r.y0 for r in ims], default=c.y0 - 230) - extra_up
        return self.render(pg, (X0, max(top - 6, 40), X1, blk.y1 + 6), dpi=105)

    def table(self, pg, label, up=220):
        c, blk = self.caption(pg, label)
        if c is None: return self.render(pg, (X0, 60, X1, 400))
        return self.render(pg, (X0, max(c.y0 - up, 40), X1, blk.y1 + 6), [c], dpi=105)

    def band(self, pg, y0, y1, dpi=110):
        return self.render(pg, (X0, y0, X1, y1), dpi=dpi)

    def section(self, pg, start, end=None, pad=6):
        ls = self.lines(pg); s0 = [r for r, s, bold, b in ls if bold and norm(start) in norm(s)]
        if not s0:
            self.warn.append('section not found: p.%d %s' % (pg, start)); return self.render(pg, (X0, 60, X1, 400))
        y0 = s0[0].y0
        e0 = [r for r, s, bold, b in ls if end and bold and norm(end) in norm(s) and r.y0 > y0 + 5]
        y1 = e0[0].y0 if e0 else 790
        return self.render(pg, (X0, y0 - pad, X1, y1 - 2))

    def page(self, pg, dpi=58):
        return self.render(pg, self.pdf[pg - 1].rect, dpi=dpi)


def b64(jpeg):
    return 'data:image/jpeg;base64,' + base64.b64encode(jpeg).decode()

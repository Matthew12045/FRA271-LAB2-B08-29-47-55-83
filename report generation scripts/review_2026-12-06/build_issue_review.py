#!/usr/bin/env python3
"""Builds the self-contained issue review page (HTML with embedded page crops).
usage: build_issue_review.py REPORT.pdf OUT.html
"""
import sys, os, html, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crops import Crops, b64
from issues_data import I, GROUPS, MARKS, INDEX, NOT_HELD, NOT_VERIFIED

PDF, OUT = sys.argv[1], sys.argv[2]
c = Crops(PDF)
E = html.escape

STATUS = {'ok': ('Checked in the PDF', 'ok'), 'judge': ('Reviewer\'s judgement', 'judge'), 'claim': ('Reviewer\'s claim, not checked', 'claim')}
NEEDS = collections.OrderedDict([
    ('edit', 'Text edit only'), ('info', 'Needs a fact from your group'), ('figure', 'Needs a figure or data'),
    ('call', 'Your call'), ('none', 'Nothing to fix')])


def crop_html(spec):
    kind, a = spec[0], spec[1:]
    if kind == 'text': jpg, im = c.text(a[0], a[1], **(a[2] if len(a) > 2 else {}))
    elif kind == 'figure': jpg, im = c.figure(*a)
    elif kind == 'table': jpg, im = c.table(*a)
    elif kind == 'section': jpg, im = c.section(*a)
    elif kind == 'page': jpg, im = c.page(*a)
    else: raise ValueError(kind)
    cls = 'pagecrop' if kind == 'page' else 'crop'
    label = 'p. %d' % a[0] + (' (whole page)' if kind == 'page' else '')
    return '<figure class="%s"><img loading="lazy" src="%s" width="%d" height="%d" alt="Report page %d"><figcaption>%s</figcaption></figure>' % (
        cls, b64(jpg), im.width, im.height, a[0], label)


def card(it):
    st, stc = STATUS[it['status']]
    parts = ['<article class="card need-%s" id="%s" data-needs="%s">' % (it['needs'], it['id'], it['needs']),
             '<div class="meta"><span class="id">%s</span><span class="where">%s</span><span class="crit">%s</span>'
             '<span class="chip st-%s">%s</span><span class="chip nd-%s">%s</span></div>' % (
                 it['id'], E(it['where']), E(it['crit']), stc, st, it['needs'], NEEDS[it['needs']]),
             '<h3>%s</h3>' % E(it['title']),
             '<p><b>What the reviewer found.</b> %s</p>' % E(it['what']),
             '<p><b>Suggested fix.</b> %s</p>' % E(it['fix'])]
    if it['note']:
        parts.append('<p class="note"><b>My check.</b> %s</p>' % E(it['note']))
    if it['crops']:
        parts.append('<div class="crops">%s</div>' % ''.join(crop_html(s) for s in it['crops']))
    parts.append('</article>')
    return '\n'.join(parts)


counts = collections.Counter(it['needs'] for it in I)
filters = ['<button class="f on" data-f="all">All <b>%d</b></button>' % len(I)] + [
    '<button class="f" data-f="%s">%s <b>%d</b></button>' % (k, v, counts[k]) for k, v in NEEDS.items() if counts[k]]

sections = []
for key, title, lead in GROUPS:
    items = [it for it in I if it['id'].startswith(key)]
    sections.append('<section class="group" id="g%s"><h2>%s <span class="n">%d</span></h2><p class="lead">%s</p>%s</section>' % (
        key, E(title), len(items), E(lead), '\n'.join(card(it) for it in items)))

marks_rows = ''.join('<tr><td>%s</td><td class="r">%d</td><td class="r">%.1f / %.1f</td><td>%s</td></tr>' % (
    E(name), len(rows), est, full, E(', '.join('#%d' % r[0] for r in rows if r[4].startswith('Partly')) or 'none'))
    for name, full, est, rows in MARKS.values())

details = []
for lab, (name, full, est, rows) in MARKS.items():
    tr = ''.join('<tr class="%s"><td class="r">%d</td><td>%s</td><td class="r">%.2g</td><td class="r">%.2f</td><td>%s</td></tr>' % (
        'partly' if r[4].startswith('Partly') else '', r[0], E(r[1]), r[2], r[3], E(r[4])) for r in rows)
    details.append('<details><summary>%s: every criterion with the reviewer\'s estimate (%.1f / %.1f)</summary>'
                   '<table class="t"><thead><tr><th class="r">#</th><th>Criterion</th><th class="r">Full</th><th class="r">Est.</th><th>Verdict</th></tr></thead>'
                   '<tbody>%s</tbody></table></details>' % (E(name), est, full, tr))

index_html = ''.join('<h3>%s</h3><table class="t"><thead><tr><th>Row</th><th>Now</th><th>Suggested</th></tr></thead><tbody>%s</tbody></table>' % (
    E(t), ''.join('<tr><td class="nw">%s</td><td>%s</td><td>%s</td></tr>' % (E(a), E(b), E(d)) for a, b, d in rows)) for t, rows in INDEX)

CSS = """
:root{--ink:#1c1f23;--mut:#5c6670;--line:#dfe3e8;--bg:#f6f7f9;--card:#fff;--edit:#2563eb;--info:#7c3aed;--figure:#c2570c;--call:#0f766e;--none:#8a94a0}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","Sarabun","Thonburi",sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 20px 80px}
h1{font-size:26px;line-height:1.25;margin:0 0 6px}
h2{font-size:21px;margin:44px 0 4px;padding-top:8px;border-top:2px solid var(--ink)}
h2 .n{font-size:13px;font-weight:600;color:var(--mut);background:#e8ebef;border-radius:10px;padding:2px 9px;vertical-align:middle;margin-left:6px}
h3{font-size:17px;margin:6px 0 8px;line-height:1.35}
p{margin:8px 0}.lead{color:var(--mut);margin:0 0 14px}.sub{color:var(--mut);margin:0 0 18px}
.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0}
.box h3{margin-top:2px}.box ul{margin:6px 0;padding-left:20px}.box li{margin:4px 0}
table.t{border-collapse:collapse;width:100%;font-size:15px;margin:8px 0}
table.t th,table.t td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
table.t th{font-size:13px;color:var(--mut);font-weight:600}
table.t .r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.nw{white-space:nowrap}
tr.partly td{background:#fff6e5}
.filters{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0;margin:18px 0 0;display:flex;flex-wrap:wrap;gap:8px;border-bottom:1px solid var(--line)}
button.f{font:inherit;font-size:14px;border:1px solid var(--line);background:#fff;border-radius:18px;padding:5px 12px;cursor:pointer;color:var(--ink)}
button.f b{color:var(--mut);font-weight:600;margin-left:3px}
button.f.on{background:var(--ink);color:#fff;border-color:var(--ink)}button.f.on b{color:#cfd5db}
.card{background:var(--card);border:1px solid var(--line);border-left:5px solid var(--none);border-radius:10px;padding:14px 18px 16px;margin:14px 0;scroll-margin-top:64px}
.card.need-edit{border-left-color:var(--edit)}.card.need-info{border-left-color:var(--info)}.card.need-figure{border-left-color:var(--figure)}.card.need-call{border-left-color:var(--call)}
.meta{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:13px;color:var(--mut)}
.meta .id{font-weight:700;color:var(--ink);background:#e8ebef;border-radius:6px;padding:1px 8px}
.meta .where{font-weight:600;color:var(--ink)}
.chip{border-radius:10px;padding:1px 9px;font-size:12px;font-weight:600;white-space:nowrap}
.st-ok{background:#e3f4e8;color:#17663a}.st-judge{background:#eceff2;color:#4a5560}.st-claim{background:#fdf0d5;color:#8a5a00}
.nd-edit{background:#e4ecfd;color:#1d4fc4}.nd-info{background:#efe7fd;color:#6529c9}.nd-figure{background:#fdeadb;color:#a2470a}.nd-call{background:#dcf3f0;color:#0c5f58}.nd-none{background:#eceff2;color:#4a5560}
.note{background:#f3f6fa;border-radius:8px;padding:8px 12px;font-size:15px}
.crops{display:flex;flex-direction:column;gap:10px;margin-top:10px}
figure{margin:0}figure img{display:block;max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;background:#fff}
figure.pagecrop img{max-width:360px}
figcaption{font-size:12px;color:var(--mut);margin-top:3px}
.crops.pages{flex-direction:row;flex-wrap:wrap}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 16px;margin:10px 0}
summary{cursor:pointer;font-weight:600}
.card.hide{display:none}
@media print{.filters{position:static}.card{break-inside:avoid}}
"""

JS = """
document.querySelectorAll('button.f').forEach(function(b){b.addEventListener('click',function(){
  document.querySelectorAll('button.f').forEach(function(x){x.classList.toggle('on',x===b)});
  var f=b.dataset.f;document.querySelectorAll('.card').forEach(function(c){c.classList.toggle('hide',f!=='all'&&c.dataset.needs!==f)});
});});
"""

page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>B08 Lab 2 report: issues from the criteria review</title><style>%(css)s</style></head><body><main>
<h1>B08 Lab 2 report: issues from the criteria review</h1>
<p class="sub">6 Dec 2026. Report version: 86 pages, body pp. 2–46 (45 pages), with ภาคผนวก ง and the four typo fixes. Page numbers are the printed ones.</p>

<div class="box"><h3>Result</h3>
<p>All 54 criteria are addressed and none is unmet. The reviewer, marking as a strict examiner, does not expect full marks in any lab:
about 40 / 45 before the report multiplier and 36–38 / 45 after it. The marks are estimates; the issues below are what they rest on.</p>
<table class="t"><thead><tr><th>Lab</th><th class="r">Criteria</th><th class="r">Estimate</th><th>Partly met</th></tr></thead><tbody>%(marks)s
<tr><td>Report multiplier</td><td class="r"></td><td class="r">× 0.90–0.95</td><td>Format met, tidiness partly met</td></tr></tbody></table>
<p>"Partly met" means a strict examiner would probably deduct 20%% or more on that criterion.</p></div>

<div class="box"><h3>How to read the cards</h3>
<ul><li><span class="chip st-ok">Checked in the PDF</span> I found it in the report myself. <span class="chip st-judge">Reviewer's judgement</span> an opinion on depth or evidence, nothing to look up.
<span class="chip st-claim">Reviewer's claim, not checked</span> I did not verify it.</li>
<li>The second chip says what a fix would take. Use the buttons to show one kind at a time.</li>
<li>Yellow boxes in the crops mark the spot. Nothing in this list has been changed in the report.</li></ul></div>

<div class="box"><h3>Already fixed</h3>
<ul><li>p. 14: "สามรถ" is now "สามารถ".</li><li>p. 25: "ที่Current Limit" is now "ที่ Current Limit".</li>
<li>p. 40: "เนื่องจากมามีลูปควบคุมความเร็ว" is now "เนื่องจากมีลูปควบคุมความเร็ว".</li><li>p. 46: "70 KHz" is now "70 kHz".</li></ul>
<p>No line moved: still 86 pages, body 45 pages, all 133 links of ภาคผนวก ง land on the right page.</p></div>

<div class="filters">%(filters)s</div>
%(sections)s

<section class="group" id="gI"><h2>ภาคผนวก ง: pointers the reviewer would change</h2>
<p class="lead">All page numbers in the index are right. These are rows where the reviewer would add a pointer to body text, or swap one.</p>
<div class="box">%(index)s</div></section>

<section class="group"><h2>Reviewer's points that did not hold</h2>
<div class="box"><ul>%(nothold)s</ul></div></section>

<section class="group"><h2>What the reviewer could not verify</h2>
<div class="box"><ul>%(notver)s</ul></div></section>

<section class="group"><h2>Marks by criterion</h2>
<p class="lead">The reviewer's estimate for each criterion. Rows in yellow are "partly met".</p>%(details)s</section>
</main><script>%(js)s</script></body></html>
""" % dict(css=CSS, js=JS, marks=marks_rows, filters=''.join(filters), sections='\n'.join(sections), index=index_html,
           nothold=''.join('<li>%s</li>' % E(x) for x in NOT_HELD), notver=''.join('<li>%s</li>' % E(x) for x in NOT_VERIFIED),
           details=''.join(details))

open(OUT, 'w', encoding='utf-8').write(page)
print('issues', len(I), dict(counts), '| warnings:', c.warn or 'none', '| bytes', len(page.encode('utf-8')))

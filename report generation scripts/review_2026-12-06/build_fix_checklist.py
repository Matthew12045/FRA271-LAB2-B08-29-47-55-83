#!/usr/bin/env python3
"""Builds the fix checklist as an artifact folder: index.html plus crops/*.jpg.
Every issue card has a tick box and a note field; ticks and notes are kept in the artifact's database
(document checklist/state: {fix: {ID: true}, notes: {ID: text}, updated}) so Claude can read them back.
usage: build_fix_checklist.py REPORT.pdf OUT_DIR
"""
import sys, os, html, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crops import Crops
from issues_data import I, GROUPS, MARKS, INDEX, NOT_HELD, NOT_VERIFIED

PDF, OUT = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(OUT, 'crops'), exist_ok=True)
c = Crops(PDF)
E = html.escape

STATUS = {'ok': 'Checked in the PDF', 'judge': 'Reviewer\'s judgement', 'claim': 'Reviewer\'s claim, not checked'}
NEEDS = collections.OrderedDict([
    ('edit', 'Text edit only'), ('info', 'Needs a fact from your group'), ('figure', 'Needs a figure or data'),
    ('call', 'Your call'), ('none', 'Nothing to fix')])
PLACEHOLDER = {'info': 'Type the fact here: the reason, the value or the source',
               'call': 'Say which way you want it', 'figure': 'Note for this fix (optional)',
               'edit': 'Note for this fix (optional)', 'none': 'Note (optional)'}
files = []


def crop_html(iid, n, spec):
    kind, a = spec[0], spec[1:]
    if kind == 'text': jpg, im = c.text(a[0], a[1], **(a[2] if len(a) > 2 else {}))
    elif kind == 'figure': jpg, im = c.figure(*a)
    elif kind == 'table': jpg, im = c.table(*a)
    elif kind == 'section': jpg, im = c.section(*a)
    elif kind == 'page': jpg, im = c.page(*a)
    else: raise ValueError(kind)
    name = 'crops/%s-%d.jpg' % (iid, n)
    open(os.path.join(OUT, name), 'wb').write(jpg); files.append(name)
    return ('<figure class="%s"><img loading="lazy" src="%s" width="%d" height="%d" alt="Report page %d, the spot for %s">'
            '<figcaption>p. %d%s</figcaption></figure>') % (
        'pagecrop' if kind == 'page' else 'crop', name, im.width, im.height, a[0], iid, a[0],
        ' (whole page)' if kind == 'page' else '')


def tick(iid):
    return ('<label class="tick" for="fix-%s"><input type="checkbox" id="fix-%s" data-id="%s"><span>Fix</span></label>' % (iid, iid, iid))


def note(iid, needs):
    return ('<div class="noterow"><label for="note-%s">Your note</label>'
            '<textarea id="note-%s" data-id="%s" rows="1" placeholder="%s"></textarea></div>') % (iid, iid, iid, E(PLACEHOLDER[needs]))


def card(it):
    p = ['<article class="card need-%s" id="%s" data-id="%s" data-needs="%s">' % (it['needs'], it['id'], it['id'], it['needs']),
         tick(it['id']), '<div class="body">',
         '<div class="meta"><span class="id">%s</span><span class="where">%s</span><span class="crit">%s</span>'
         '<span class="chip st-%s">%s</span><span class="chip nd-%s">%s</span></div>' % (
             it['id'], E(it['where']), E(it['crit']), it['status'], STATUS[it['status']], it['needs'], NEEDS[it['needs']]),
         '<h3>%s</h3>' % E(it['title']),
         '<p><b>What the reviewer found.</b> %s</p>' % E(it['what']),
         '<p><b>Suggested fix.</b> %s</p>' % E(it['fix'])]
    if it['note']:
        p.append('<p class="mycheck"><b>My check.</b> %s</p>' % E(it['note']))
    p.append(note(it['id'], it['needs']))
    if it['crops']:
        p.append('<div class="crops">%s</div>' % ''.join(crop_html(it['id'], n + 1, s) for n, s in enumerate(it['crops'])))
    p.append('</div></article>')
    return '\n'.join(p)


sections = []
for key, title, lead in GROUPS:
    items = [it for it in I if it['id'].startswith(key)]
    sections.append('<section class="group" id="group-%s"><h2>%s <span class="n">%d</span></h2><p class="lead">%s</p>%s</section>' % (
        key.lower(), E(title), len(items), E(lead), '\n'.join(card(it) for it in items)))

# the index pointers: one tick per table
xcards = []
for n, (t, rows) in enumerate(INDEX, 1):
    iid = 'X%d' % n
    body = ''.join('<tr><td class="nw">%s</td><td>%s</td><td>%s</td></tr>' % (E(a), E(b), E(d)) for a, b, d in rows)
    xcards.append('<article class="card need-edit" id="%s" data-id="%s" data-needs="edit">%s<div class="body">'
                  '<div class="meta"><span class="id">%s</span><span class="where">ภาคผนวก %s</span>'
                  '<span class="chip st-judge">%s</span><span class="chip nd-edit">%s</span></div>'
                  '<h3>Pointers to add or swap in ตารางที่ %s</h3>'
                  '<div class="scroll"><table class="t"><thead><tr><th>Row</th><th>Now</th><th>Suggested</th></tr></thead><tbody>%s</tbody></table></div>%s'
                  '</div></article>' % (iid, iid, tick(iid), iid, E(t), STATUS['judge'], NEEDS['edit'], E(t.split(' ')[0]), body, note(iid, 'edit')))
sections.append('<section class="group" id="group-x"><h2>ภาคผนวก ง pointers <span class="n">%d</span></h2>'
                '<p class="lead">All page numbers in the index are right. These are rows where the reviewer would add a pointer to body text, or swap one.</p>%s</section>'
                % (len(xcards), '\n'.join(xcards)))

TOTAL = len(I) + len(xcards)
counts = collections.Counter(it['needs'] for it in I); counts['edit'] += len(xcards)
filters = ['<button type="button" class="f on" data-f="all" aria-pressed="true">All <b>%d</b></button>' % TOTAL] + [
    '<button type="button" class="f" data-f="%s" aria-pressed="false">%s <b>%d</b></button>' % (k, v, counts[k]) for k, v in NEEDS.items() if counts[k]]

marks_rows = ''.join('<tr><td>%s</td><td class="r">%d</td><td class="r">%.1f / %.1f</td><td>%s</td></tr>' % (
    E(name), len(rows), est, full, E(', '.join('#%d' % r[0] for r in rows if r[4].startswith('Partly')) or 'none'))
    for name, full, est, rows in MARKS.values())
detail = []
for lab, (name, full, est, rows) in MARKS.items():
    tr = ''.join('<tr class="%s"><td class="r">%d</td><td>%s</td><td class="r">%.2g</td><td class="r">%.2f</td><td>%s</td></tr>' % (
        'partly' if r[4].startswith('Partly') else '', r[0], E(r[1]), r[2], r[3], E(r[4])) for r in rows)
    detail.append('<h3>%s (%.1f / %.1f)</h3><div class="scroll"><table class="t"><thead><tr><th class="r">#</th><th>Criterion</th>'
                  '<th class="r">Full</th><th class="r">Est.</th><th>Verdict</th></tr></thead><tbody>%s</tbody></table></div>' % (E(name), est, full, tr))

LIGHT = dict(bg='#f1f3f6', surface='#ffffff', ink='#18202b', muted='#5a6573', line='#d8dde5', accent='#2c47ad', on='#ffffff',
             pick='#0f7355', pickbg='#e6f5ef', edit='#2c47ad', info='#7439c0', figure='#ad4f0b', call='#0c6e66', none='#7b8794',
             okbg='#e0f2e6', ok='#17663a', jbg='#e8ecf0', j='#465260', cbg='#faeecf', cl='#7f5200',
             editbg='#e3e9fb', infobg='#eee5fb', figurebg='#fbe8d8', callbg='#d9f1ee', notebg='#edf1f7', warnbg='#fff4dc')
DARK = dict(bg='#11151b', surface='#1a2029', ink='#e7ebf0', muted='#9aa5b3', line='#2d3642', accent='#93a7ff', on='#10141f',
            pick='#5ccfa5', pickbg='#16302a', edit='#93a7ff', info='#c3a0f5', figure='#f0a468', call='#62cfc5', none='#8793a1',
            okbg='#173524', ok='#86d9a4', jbg='#2a323d', j='#b4bfcb', cbg='#3b2f12', cl='#eac46f',
            editbg='#1f2a4d', infobg='#2d2244', figurebg='#3c2613', callbg='#12332f', notebg='#212a36', warnbg='#3a3013')


def tokens(d):
    return ''.join('--%s:%s;' % kv for kv in d.items())


CSS = """
:root{/* layout: one column of issue cards, a tick on the left of each, a sticky tally bar above */
%(light)s--paper:#ffffff;--display:"Bai Jamjuree","Sarabun",system-ui,sans-serif;--text:"Sarabun","Thonburi",system-ui,sans-serif}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){%(dark)scolor-scheme:dark}}
:root[data-theme="dark"]{%(dark)scolor-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%%}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 var(--text)}
main{max-width:960px;margin:0 auto;padding:28px 18px 90px}
h1,h2,h3{font-family:var(--display);text-wrap:balance}
h1{font-size:30px;line-height:1.2;margin:0 0 6px;font-weight:700}
h2{font-size:22px;margin:46px 0 4px;padding-top:10px;border-top:2px solid var(--ink);font-weight:700}
h2 .n{font:600 13px var(--text);color:var(--muted);background:var(--jbg);border-radius:10px;padding:2px 9px;vertical-align:middle;margin-left:6px}
h3{font-size:18px;margin:6px 0 8px;line-height:1.35;font-weight:600}
p{margin:8px 0;max-width:72ch}.lead,.sub{color:var(--muted)}.sub{margin:0 0 18px}.lead{margin:0 0 14px}
.box{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:14px 18px;margin:14px 0}
.box h3{margin-top:2px}.box ul{margin:6px 0;padding-left:20px}.box li{margin:4px 0}
.scroll{overflow-x:auto}
table.t{border-collapse:collapse;width:100%%;font-size:16px;margin:8px 0}
table.t th,table.t td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
table.t th{font-size:13px;color:var(--muted);font-weight:600}
table.t .r{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}.nw{white-space:nowrap}
tr.partly td{background:var(--warnbg)}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0 8px;margin:20px 0 0;border-bottom:1px solid var(--line);display:flex;flex-direction:column;gap:8px}
.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.tally{font-family:var(--display);font-weight:700;font-size:18px;font-variant-numeric:tabular-nums}
.tally b{color:var(--pick)}
.save{font-size:14px;color:var(--muted);margin-left:auto}
.save.warn{color:var(--cl);background:var(--cbg);border-radius:8px;padding:1px 8px}
button{font:inherit;cursor:pointer}
button.f,button.act{font-size:14px;border:1px solid var(--line);background:var(--surface);border-radius:18px;padding:4px 12px;color:var(--ink)}
button.f b{color:var(--muted);font-weight:600;margin-left:3px}
button.f.on{background:var(--ink);color:var(--bg);border-color:var(--ink)}button.f.on b{color:var(--bg);opacity:.7}
button.act{border-radius:8px;font-weight:600}
button.act.main{background:var(--accent);border-color:var(--accent);color:var(--on)}
button:focus-visible,input:focus-visible,textarea:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
.copybox{display:none;width:100%%}.copybox.show{display:block}
.copybox textarea{width:100%%;min-height:110px;font:15px/1.5 var(--text);border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:var(--surface);color:var(--ink)}
.card{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 14px;background:var(--surface);border:1px solid var(--line);border-left:5px solid var(--none);border-radius:10px;padding:14px 18px 16px 12px;margin:14px 0;scroll-margin-top:120px}
.card.need-edit{border-left-color:var(--edit)}.card.need-info{border-left-color:var(--info)}.card.need-figure{border-left-color:var(--figure)}.card.need-call{border-left-color:var(--call)}
.card.picked{background:var(--pickbg);border-color:var(--pick);border-left-color:var(--pick)}
.card.hide{display:none}
.tick{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:12px;font-weight:600;color:var(--muted);cursor:pointer;padding:2px 2px 0;user-select:none}
.tick input{width:26px;height:26px;margin:0;accent-color:var(--pick);cursor:pointer}
.card.picked .tick{color:var(--pick)}
.body{min-width:0}
.meta{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;font-size:14px;color:var(--muted)}
.meta .id{font-family:var(--display);font-weight:700;color:var(--ink);background:var(--jbg);border-radius:6px;padding:0 8px}
.meta .where{font-weight:600;color:var(--ink)}
.chip{border-radius:10px;padding:0 9px;font-size:13px;font-weight:600;white-space:nowrap}
.st-ok{background:var(--okbg);color:var(--ok)}.st-judge{background:var(--jbg);color:var(--j)}.st-claim{background:var(--cbg);color:var(--cl)}
.nd-edit{background:var(--editbg);color:var(--edit)}.nd-info{background:var(--infobg);color:var(--info)}.nd-figure{background:var(--figurebg);color:var(--figure)}.nd-call{background:var(--callbg);color:var(--call)}.nd-none{background:var(--jbg);color:var(--j)}
.mycheck{background:var(--notebg);border-radius:8px;padding:8px 12px;font-size:16px;max-width:none}
.noterow{display:flex;gap:8px;align-items:flex-start;margin:10px 0 2px}
.noterow label{font-size:13px;font-weight:600;color:var(--muted);padding-top:7px;white-space:nowrap}
.noterow textarea{flex:1;min-width:0;font:16px/1.45 var(--text);border:1px solid var(--line);border-radius:8px;padding:5px 10px;background:var(--surface);color:var(--ink);resize:vertical;min-height:36px}
.card.need-info .noterow textarea{border-color:var(--info)}
.crops{display:flex;flex-direction:column;gap:10px;margin-top:10px}
figure{margin:0}figure img{display:block;max-width:100%%;height:auto;border:1px solid var(--line);border-radius:6px;background:var(--paper)}
figure.pagecrop img{max-width:340px}
figcaption{font-size:13px;color:var(--muted);margin-top:2px}
@media (max-width:520px){body{font-size:16px}.card{grid-template-columns:minmax(0,1fr);padding-left:14px}.tick{flex-direction:row;gap:8px;font-size:14px;margin-bottom:6px}.noterow{flex-direction:column;gap:2px}.noterow label{padding-top:0}.save{margin-left:0}}
@media (prefers-reduced-motion:no-preference){.card{transition:background-color .15s,border-color .15s}}
""" % dict(light=tokens(LIGHT), dark=tokens(DARK))

JS = r"""
(function(){
  var TOTAL=%(total)d, KEY='b08-fix-checklist-v1';
  var state={fix:{},notes:{}}, pending={}, seq=0, ref=null, writing=false, dirty=false, timer=null, loadTimer=null, onlyMarked=false, filter='all';
  var $=function(s){return document.querySelector(s)}, $$=function(s){return Array.prototype.slice.call(document.querySelectorAll(s))};
  var saveEl=$('#save'), tallyEl=$('#tally-n');
  function status(text,warn){saveEl.textContent=text;saveEl.classList.toggle('warn',!!warn)}
  function grow(t){t.style.height='auto';t.style.height=Math.max(36,t.scrollHeight+2)+'px'}
  function show(){
    var n=0;
    $$('.card').forEach(function(c){
      var id=c.dataset.id, on=!!state.fix[id]; if(on)n++;
      c.classList.toggle('picked',on);
      var cb=c.querySelector('input[type=checkbox]'); if(cb.checked!==on)cb.checked=on;
      var ta=c.querySelector('textarea'), v=state.notes[id]||'';
      if(document.activeElement!==ta&&ta.value!==v){ta.value=v;grow(ta)}
      c.classList.toggle('hide',(filter!=='all'&&c.dataset.needs!==filter)||(onlyMarked&&!on));
    });
    tallyEl.textContent=n;
  }
  function saveLocal(){try{localStorage.setItem(KEY,JSON.stringify(state))}catch(e){}}
  function loadLocal(){try{var s=JSON.parse(localStorage.getItem(KEY)||'null');if(s&&s.fix){state.fix=s.fix||{};state.notes=s.notes||{}}}catch(e){}}
  function clean(o,keep){var r={};Object.keys(o||{}).forEach(function(k){if(keep(o[k]))r[k]=o[k]});return r}
  function changed(id){
    pending[id]=++seq;dirty=true;saveLocal();show();
    if(!ref){status('Kept in this browser only. Use Copy list to send it.',true);return}
    status('Saving…');clearTimeout(timer);timer=setTimeout(flush,700);
  }
  function flush(){
    if(!ref||writing||!dirty)return;
    writing=true;dirty=false;var sent={};Object.keys(pending).forEach(function(k){sent[k]=pending[k]});
    var body={fix:clean(state.fix,function(v){return v===true}),notes:clean(state.notes,function(v){return typeof v==='string'&&v.trim()!==''}),updated:new Date().toISOString()};
    ref.set(body).then(function(){
      Object.keys(sent).forEach(function(k){if(pending[k]===sent[k])delete pending[k]});
      writing=false; if(dirty){timer=setTimeout(flush,300);status('Saving…')}else status('Saved');
    },function(){
      writing=false;dirty=true;status('Could not save. Your ticks are kept in this browser; use Copy list.',true);
    });
  }
  function fromRemote(d){
    var f=(d&&d.fix)||{}, n=(d&&d.notes)||{};
    $$('.card').forEach(function(c){var id=c.dataset.id; if(pending[id])return;
      if(f[id]===true)state.fix[id]=true;else delete state.fix[id];
      if(typeof n[id]==='string'&&n[id]!=='')state.notes[id]=n[id];else delete state.notes[id];});
    saveLocal();show();
  }
  function listText(){
    var ids=$$('.card').map(function(c){return c.dataset.id}).filter(function(id){return state.fix[id]});
    var lines=['Fix these in the B08 Lab 2 report: '+(ids.length?ids.join(', '):'(nothing ticked)')];
    var notes=$$('.card').map(function(c){return c.dataset.id}).filter(function(id){return (state.notes[id]||'').trim()});
    if(notes.length){lines.push('Notes:');notes.forEach(function(id){lines.push(id+': '+state.notes[id].trim())})}
    return lines.join('\n');
  }
  document.addEventListener('change',function(e){var t=e.target;if(t.matches('.tick input')){if(t.checked)state.fix[t.dataset.id]=true;else delete state.fix[t.dataset.id];changed(t.dataset.id)}});
  document.addEventListener('input',function(e){var t=e.target;if(t.matches('.noterow textarea')){grow(t);if(t.value.trim())state.notes[t.dataset.id]=t.value;else delete state.notes[t.dataset.id];changed(t.dataset.id)}});
  $$('button.f').forEach(function(b){b.addEventListener('click',function(){filter=b.dataset.f;$$('button.f').forEach(function(x){var on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)});show()})});
  $('#only').addEventListener('click',function(){onlyMarked=!onlyMarked;this.setAttribute('aria-pressed',onlyMarked);this.textContent=onlyMarked?'Show all':'Show ticked only';show()});
  $('#copy').addEventListener('click',function(){
    var text=listText(), box=$('#copybox'), ta=box.querySelector('textarea'), btn=this;
    function fallback(){ta.value=text;box.classList.add('show');ta.focus();ta.select()}
    try{navigator.clipboard.writeText(text).then(function(){btn.textContent='Copied';setTimeout(function(){btn.textContent='Copy list'},1600)},fallback)}catch(e){fallback()}
  });
  loadLocal();show();
  if(window.claude&&typeof claude.use==='function'){
    status('Loading your ticks…');
    claude.use('db').then(function(db){
      if(!db){status('Kept in this browser only. Use Copy list to send it.',true);return}
      ref=db.doc('checklist/state');
      loadTimer=setTimeout(function(){status('Saved ticks cannot be reached yet. What you see may be out of date.',true)},10000);
      ref.onSnapshot(function(snap){
        if(!snap.metadata.fromCache)clearTimeout(loadTimer);
        if(snap.metadata.hasPendingWrites)return;
        fromRemote(snap.exists?snap.data():null);
        if(!writing&&!dirty)status(snap.metadata.fromCache?'Loading your ticks…':'Saved');
        if(dirty)flush();
      },function(){clearTimeout(loadTimer);ref=null;status('Could not reach saved ticks. They are kept in this browser; use Copy list.',true)});
    },function(){status('Kept in this browser only. Use Copy list to send it.',true)});
  }else{status('Kept in this browser only. Use Copy list to send it.',true)}
})();
""" % dict(total=TOTAL)

page = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>B08 Lab 2 Fix Checklist</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@600;700&amp;family=Sarabun:wght@400;600;700&amp;display=swap">
<style>%(css)s</style></head><body><main>
<h1>B08 Lab 2 Fix Checklist</h1>
<p class="sub">Tick what you want fixed in the report. Your ticks and notes are saved here, and Claude reads them from this page.
Report version: 86 pages, body pp. 2–46 (45 pages), reviewed 6 Dec 2026. Page numbers are the printed ones.</p>

<div class="box"><h3>Where the report stands</h3>
<p>All 54 criteria are addressed and none is unmet. The reviewer, marking as a strict examiner, estimates about 40 / 45 before the report multiplier and 36–38 / 45 after it.</p>
<div class="scroll"><table class="t"><thead><tr><th>Lab</th><th class="r">Criteria</th><th class="r">Estimate</th><th>Partly met</th></tr></thead><tbody>%(marks)s
<tr><td>Report multiplier</td><td class="r"></td><td class="r">× 0.90–0.95</td><td>Format met, tidiness partly met</td></tr></tbody></table></div>
<p>Already fixed: the four typos on pp. 14, 25, 40 and 46. Nothing else on this page has been changed in the report.</p></div>

<div class="box"><h3>How it works</h3>
<ul><li>Tick <b>Fix</b> on a card to put it on the list. Cards marked <span class="chip nd-info">Needs a fact from your group</span> also need the fact typed into the note.</li>
<li><span class="chip st-ok">Checked in the PDF</span> I found it in the report myself. <span class="chip st-judge">Reviewer's judgement</span> is an opinion on depth or evidence.
<span class="chip st-claim">Reviewer's claim, not checked</span> I did not verify.</li>
<li>Yellow boxes in the crops mark the spot. When you are done, tell Claude to fix the ticked ones.</li></ul></div>

<div class="bar" id="bar">
<div class="row"><span class="tally"><b id="tally-n">0</b> of %(total)d ticked to fix</span>
<button type="button" class="act" id="only" aria-pressed="false">Show ticked only</button>
<button type="button" class="act main" id="copy">Copy list</button><span class="save" id="save" role="status" aria-live="polite"></span></div>
<div class="row">%(filters)s</div>
<div class="copybox" id="copybox"><label for="copytext" class="lead">Copying was blocked. Select this text and copy it:</label><textarea id="copytext" readonly></textarea></div>
</div>
%(sections)s

<section class="group"><h2>Reviewer's points that did not hold</h2><div class="box"><ul>%(nothold)s</ul></div></section>
<section class="group"><h2>What the reviewer could not verify</h2><div class="box"><ul>%(notver)s</ul></div></section>
<section class="group"><h2>Marks by criterion</h2><p class="lead">The reviewer's estimate for each criterion. Shaded rows are partly met.</p><div class="box">%(detail)s</div></section>
</main><script>%(js)s</script></body></html>
""" % dict(css=CSS, js=JS, marks=marks_rows, total=TOTAL, filters=''.join(filters), sections='\n'.join(sections),
           nothold=''.join('<li>%s</li>' % E(x) for x in NOT_HELD), notver=''.join('<li>%s</li>' % E(x) for x in NOT_VERIFIED),
           detail=''.join(detail))

open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page)
print('cards', TOTAL, dict(counts), '| crops', len(files), '| warnings:', c.warn or 'none', '| index.html bytes', len(page.encode('utf-8')))

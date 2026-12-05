import sys
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
def text(p):
    out=[]
    for e in p.iter():
        if e.tag in (W+'t',M+'t') and e.text: out.append(e.text)
        elif e.tag==W+'drawing' and not any(a.tag.endswith('}Fallback') for a in e.iterancestors()): out.append('[IMG]')
    return ''.join(out).replace('‍','')
def load(f):
    d=etree.parse(f); body=d.getroot().find(W+'body')
    return d,body,[b for b in body if b.tag in (W+'p',W+'tbl')]
def sig(b):
    if b.tag==W+'p': return 'P|'+text(b).strip()
    rows=b.findall(W+'tr')
    return 'T|'+'||'.join('|'.join(text(c).strip() for c in r.findall(W+'tc')) for r in rows)

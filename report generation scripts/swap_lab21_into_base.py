"""swap_lab21_into_base.py [--cover] BASE.docx NEW_BUILD.docx OUT.docx
Take the Lab 2.1 body (heading "LAB 2.1:" up to "LAB 2.2:") from NEW_BUILD and everything else from BASE.
With --cover the cover page (everything in front of "LAB 2.1:") also comes from NEW_BUILD.
Both must be in the builders' old appendix layout. Refuses when anything else differs in content."""
import os, sys, zipfile, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splice_lab23_into_report import children, text
def idx(ch, head):
    hits = [i for i, e in enumerate(ch) if e.startswith("<w:p") and text(e).startswith(head)]
    assert len(hits) == 1, (head, len(hits))
    return hits[0]
cover = "--cover" in sys.argv
base, new, out = [x for x in sys.argv[1:] if x != "--cover"]
zo, zn = zipfile.ZipFile(base), zipfile.ZipFile(new)
xo, xn = zo.read("word/document.xml").decode("utf8"), zn.read("word/document.xml").decode("utf8")
A, B = children(xo), children(xn)
a1, a2, b1, b2 = idx(A, "LAB 2.1:"), idx(A, "LAB 2.2:"), idx(B, "LAB 2.1:"), idx(B, "LAB 2.2:")
h = lambda els: sorted(hashlib.md5(e.encode()).hexdigest() for e in els)
if cover:
    assert h(A[a2:]) == h(B[b2:]), "content after Lab 2.1 differs between base and new build"
else:
    assert h(A[:a1] + A[a2:]) == h(B[:b1] + B[b2:]), "content outside Lab 2.1 differs between base and new build"
for n in zo.namelist():
    if n != "word/document.xml":
        assert zo.read(n) == zn.read(n), n + " differs"
assert set(zo.namelist()) == set(zn.namelist())
head, tail = xo[:xo.index("<w:body>") + 8], xo[xo.rindex("</w:body>"):]
doc = head + "".join((B[:b1] if cover else A[:a1]) + B[b1:b2] + A[a2:]) + tail
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for info in zo.infolist():
        z.writestr(info, doc.encode("utf8") if info.filename == "word/document.xml" else zo.read(info.filename))
print(f"Lab 2.1 body: {a2 - a1} elements replaced by {b2 - b1}{'; cover: %d elements replaced by %d' % (a1, b1) if cover else ''}; written {out}")

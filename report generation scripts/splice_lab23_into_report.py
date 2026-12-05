#!/usr/bin/env python3
"""Put a rebuilt Lab 2.3 section into an existing three-lab report (.docx), leaving the rest as it is.

    python3 splice_lab23_into_report.py OLD.docx NEW_BUILD.docx OUT.docx

Why: build_lab2_report_B08.py places figures and tables with lab21_layout.settle(), which needs the
TH Sarabun New fonts (~/Library/Fonts on the Mac). On a machine without them the build still works,
but figures of Lab 2.1 and 2.2 stay where they were inserted, so the pages come out differently.
When only Lab 2.3 changed, this script takes NEW_BUILD.docx (built anywhere, with or without settle)
and replaces only the three Lab 2.3 parts of OLD.docx with it:

    the body        from the heading "LAB 2.3: ..."   up to "ภาคผนวก ก ..."
    appendix ก.3    from the heading "ก.3 ..."        up to "ภาคผนวก ข ..."
    appendix ข.3    from the heading "ข.3 ..."        up to the end

Everything else (cover, Lab 2.1, Lab 2.2, their appendix subsections, page setup) is copied from
OLD.docx unchanged. It refuses to write when the two files disagree on anything the old parts use:
the images they refer to, the list numbering, or the text of the parts that are kept.
"""
import hashlib
import re
import sys
import zipfile

HEADS = [("body", "LAB 2.3:"), ("app_a", "ภาคผนวก ก "), ("a3", "ก.3 "), ("app_b", "ภาคผนวก ข "), ("b3", "ข.3 ")]


def children(xml):
    """Top-level elements of <w:body> as strings (w:p, w:tbl, w:sectPr), in order."""
    body = xml[xml.index("<w:body>") + 8:xml.rindex("</w:body>")]
    out, i = [], 0
    start = re.compile(r"<w:(p|tbl|sectPr)[ >/]")
    while i < len(body):
        m = start.match(body, i)
        if not m:
            raise SystemExit(f"unexpected content in <w:body> at {i}: {body[i:i + 80]!r}")
        tag = m.group(1)
        if body.startswith("<w:p/>", i):
            out.append("<w:p/>")
            i += 6
            continue
        tok = re.compile(rf"<(/?)w:{tag}(?=[ >/])([^>]*)>")
        depth, j = 0, i
        while True:
            mm = tok.search(body, j)
            if mm.group(1) == "" and not mm.group(2).endswith("/"):
                depth += 1
            elif mm.group(1) == "/":
                depth -= 1
            j = mm.end()
            if depth == 0:
                break
        out.append(body[i:j])
        i = j
    return out


def text(el):
    return "".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", el))


def marks(ch):
    idx = {}
    for key, head in HEADS:
        hits = [i for i, e in enumerate(ch) if e.startswith("<w:p") and text(e).startswith(head)]
        if len(hits) != 1:
            raise SystemExit(f"heading {head!r}: {len(hits)} matches")
        idx[key] = hits[0]
    if not (idx["body"] < idx["app_a"] < idx["a3"] < idx["app_b"] < idx["b3"]) or not ch[-1].startswith("<w:sectPr"):
        raise SystemExit(f"unexpected order of the parts: {idx}")
    return idx


def media_of(zf):
    """rId -> md5 of the image it points to."""
    rels = zf.read("word/_rels/document.xml.rels").decode("utf-8")
    out = {}
    for m in re.finditer(r'<Relationship [^>]*?/>', rels):
        rid, tgt = re.search(r'Id="([^"]+)"', m.group(0)), re.search(r'Target="([^"]+)"', m.group(0))
        if rid and tgt and tgt.group(1).startswith("media/"):
            out[rid.group(1)] = hashlib.md5(zf.read("word/" + tgt.group(1))).hexdigest()
    return out


def main(old_path, new_path, out_path):
    zo, zn = zipfile.ZipFile(old_path), zipfile.ZipFile(new_path)
    xo, xn = zo.read("word/document.xml").decode("utf-8"), zn.read("word/document.xml").decode("utf-8")
    A, B = children(xo), children(xn)
    ia, ib = marks(A), marks(B)
    kept = A[:ia["body"]] + A[ia["app_a"]:ia["a3"]] + A[ia["app_b"]:ia["b3"]]
    same = B[:ib["body"]] + B[ib["app_a"]:ib["a3"]] + B[ib["app_b"]:ib["b3"]]
    # the kept parts must be the same content in both files (settle only changes their order)
    if sorted(hashlib.md5(e.encode()).hexdigest() for e in kept) != sorted(hashlib.md5(e.encode()).hexdigest() for e in same):
        raise SystemExit("the parts outside Lab 2.3 differ between the two files: rebuild the whole report instead")
    mo, mn = media_of(zo), media_of(zn)
    used = set(re.findall(r'r:embed="([^"]+)"', "".join(kept)))
    bad = sorted(r for r in used if mo.get(r) != mn.get(r))
    if bad:
        raise SystemExit(f"images of the kept parts differ: {bad[:5]}")
    for part in ("word/numbering.xml", "word/styles.xml", "word/footer1.xml", "word/settings.xml"):
        if part in zo.namelist() and zo.read(part) != zn.read(part):
            raise SystemExit(f"{part} differs between the two files")
    final = (A[:ia["body"]] + B[ib["body"]:ib["app_a"]] + A[ia["app_a"]:ia["a3"]] + B[ib["a3"]:ib["app_b"]]
             + A[ia["app_b"]:ia["b3"]] + B[ib["b3"]:-1] + [A[-1]])
    head, tail = xo[:xo.index("<w:body>") + 8], xo[xo.rindex("</w:body>"):]
    if head != xn[:xn.index("<w:body>") + 8]:
        raise SystemExit("document.xml headers differ")
    doc = head + "".join(final) + tail
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zn.infolist():
            data = doc.encode("utf-8") if info.filename == "word/document.xml" else zn.read(info.filename)
            zout.writestr(info, data)
    n23_old = (ia["app_a"] - ia["body"]) + (ia["app_b"] - ia["a3"]) + (len(A) - 1 - ia["b3"])
    n23_new = (ib["app_a"] - ib["body"]) + (ib["app_b"] - ib["a3"]) + (len(B) - 1 - ib["b3"])
    print(f"kept {len(kept)} elements of {old_path}; Lab 2.3: {n23_old} elements replaced by {n23_new}; "
          f"{len(mn)} images ({len(mn) - len(mo):+d}); written {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])

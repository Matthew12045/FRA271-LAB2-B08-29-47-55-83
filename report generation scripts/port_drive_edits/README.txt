Port text edits made in Google Docs (Drive copy of B08_lab2_report.docx) back onto the Word-built .docx,
keeping the Word formatting. Used 5 Dec 2026.

1. Download:  TOK=$(gcloud auth print-access-token); curl -H "Authorization: Bearer $TOK" -o drive.docx \
     "https://www.googleapis.com/drive/v3/files/<FILE_ID>?alt=media"
2. Unzip both: old/ (local Word .docx) and new/ (Drive .docx)
3. python3 port.py old/word/document.xml new/word/document.xml ported_document.xml   (run from this folder)
4. Repack with Python zipfile from the OLD .docx, replacing only word/document.xml
   (do NOT re-zip a folder by hand: missing customXml/ makes Word say "unreadable content").

Google Docs copy that looks like Word (5 Dec 2026): Drive API files.copy with mimeType
application/vnd.google-apps.document, then through the Docs API (gcloud token):
  scale_gdoc.py DOC 0.675 doc.json   every font size x0.675 (TH Sarabun New -> Sarabun width match)
  space_gdoc.py DOC 1.5 doc.json     line spacing x1.5 (Word 16 pt line pitch 21.3 pt)
  then: figure paragraphs back to 100 % line spacing, equations 12 pt, footer page number 10.8 pt,
  list markers with no size (restyle whole paragraph, then restore runs), table cell padding = Word tblCellMar.
Never type into the doc in Chrome without first seeing the Find box open (a search string once landed on the cover).

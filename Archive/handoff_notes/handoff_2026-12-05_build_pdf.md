# Handoff: FRA271 Lab 2 report (Group B08) — build the PDF on the Mac

Written 5 Dec 2026, about 00:40 Bangkok time. Focus the user gave for the next session:
**build the document on their device** — export the updated report to PDF with Microsoft Word
on the Mac, confirm it still meets the page limit, and send the result back to the chat.

## Where things stand

- Project folder on the Mac: `~/Desktop/RMX/lab/DCmotorlab` (not a git repo; `lab2/` inside it
  is a separate git repo with its own older report copies and was deliberately left alone).
- The report is `Lab2_Report_B08_with_BLDC.docx` in the project root: Thai, three labs
  (2.1 DC motor, 2.2 stepper, 2.3 BLDC). It was rebuilt in this session
  (11,524,028 bytes, md5 `1742d6897282d810293371d1f7a2f889`).
- **No PDF of this version exists yet.** That is the open step.
- Everything older is in `Archive/report_2026-12-05_before_bldc_round2/`. Its `README.txt`
  lists the backup, what this session added and the rebuild commands. Read it; none of that
  is repeated here.
- `Claude outputs/Lab2_Report_B08_with_BLDC.docx` is an identical copy that the chat app
  saved when the file was sent to the user. It is not a second version, and it goes stale
  if the report is rebuilt.

The user's original request had three parts, all done except the PDF:

| Part | Status |
|---|---|
| Add the second-round BLDC scope data (Drive folder "2nd_round") to the report if needed | Done in the .docx |
| Recheck Lab 2.3 against the criteria in `manual_lab2.pdf` | Done: all 17 graded items and 6 analysis items are covered |
| Clean up: newest report on top, older ones in a backup subfolder | Done |

## Next steps

1. **Export with Word.** From the project root, in a native macOS shell:

   ```
   zsh "report generation scripts/export_lab2_pdf_B08.sh" Lab2_Report_B08_with_BLDC.docx
   ```

   It writes `Lab2_Report_B08_with_BLDC.pdf` and the submission copy `B08.pdf` in the root.
   The docx path must be passed (the script's default is the old two-lab file). The script
   drives Word through `osascript`; macOS may ask the user to let the terminal control Word.
   That prompt is the user's to answer.
2. **Check the page limit.** The manual allows 45 body pages (cover and appendix not
   counted). In the PDF the heading "ภาคผนวก ก" must be on page 47, as in the previous PDF
   (cover p. 1, body pp. 2–46). The total page count will be higher than the previous 75
   because the appendix grew; that is fine.
3. **Look at what changed:** Lab 2.3 body on pp. 41–46, and in the appendix the new script
   description in ก.3 and, in ข.3, the new paragraph, Table ข.8 and Figures ข.16 and ข.17.
   Check that the table fits the page width and the screenshots are legible.
4. **Send the files to the chat.** The user is reading on a phone and asked for a zip.
5. If the body runs over 45 pages, see "If the body overflows".

Left for the user (tell them, do not attempt):
- Upload the new .docx and PDF to the Drive folder "Lab 2 Report B08"
  (https://drive.google.com/drive/folders/1qaH6xXtS9021wXe_bjk7SzLYYMWQ-pJb). It still holds
  the previous version; the Drive connector could not change those files.
- The cover page still has placeholder names and student IDs.

## Why the PDF was not built in this session

The session's shell on the Mac is a Linux sandbox: no Word, no `osascript`, and no
TH Sarabun New fonts, so LibreOffice there would give wrong fonts and wrong page breaks.
Driving Word's menus through computer use was the fallback, and macOS refused every action
because the screen was locked (last tried about 00:35). Word was started in the background
by this session and has no document open. If the next agent also has no native shell, the
same route works once the screen is unlocked: File > Open… the docx, then File > Save As…
with format PDF, then copy the PDF to `B08.pdf`.

## Page budget (the part that is not written down anywhere else)

The body was exactly 45 pages before the update, with about one spare line at the bottom of
p. 46, so the body edits were made line-neutral. Expected effect per paragraph, by its place
in the previous PDF:

| Place (previous PDF) | Edit | Expected lines | Last line, pt used of pt available |
|---|---|---|---|
| p. 41, bullet under ตัวแปรต้น | longer | 1, unchanged | 388 of 443 |
| p. 43, ขั้นตอนการดำเนินงาน | new step 4 (วัดซ้ำ 27 พ.ย.) | +1 | 392 of 469 |
| p. 43, ผลการทดลอง paragraph 1 | shortened | 7 → 6 | 370 of 487 |
| pp. 43–44, ผลการทดลอง paragraph 2 | reworded | 9, unchanged | 369 of 487 |
| pp. 45–46, สรุปผลการทดลอง | longer | 6, unchanged | 444 of 487 |
| p. 46, อภิปรายผล | reworded | 14, unchanged | 474 of 487 |
| p. 46, ข้อเสนอแนะ | longer | 2, unchanged | 404 of 451 |

These are estimates, not Word's layout: glyph widths and line breaks were read from the
previous PDF and the new text was re-broken with a simple model (it reproduces 37 of the 39
old line breaks in these paragraphs). The +1 and −1 on p. 43 must cancel. If results
paragraph 1 keeps its seventh line, everything after it moves down one line and p. 46 will
most likely spill onto p. 47.

## If the body overflows

- Shorten Lab 2.3 body text in `report generation scripts/lab23_section.py`. The copy from
  before this session is in the Archive folder, so a diff shows exactly what was added.
  Several sentences are tied to `Figures/lab23_report/lab23_round2.json` by asserts; change
  wording, not numbers. Detail that is cut from the body belongs in appendix ข.3.
- Do not cut anything the Lab 2.3 criteria in `manual_lab2.pdf` rely on.
- Rebuild with the two commands in the Archive `README.txt` (build, then splice), then
  export again. The splice keeps Lab 2.1 and 2.2 exactly as in the submitted version and
  replaces only the three Lab 2.3 parts. On the Mac the fonts are installed, so the plain
  builder also runs its figure-placement step for every lab; if that route is used, check
  that Lab 2.1 and 2.2 did not move.

## Things to know before touching the data

- Second-round results come from `Scripts/lab23_round2.py`, which writes
  `Figures/lab23_report/lab23_round2.json`. The cursor readouts it is checked against are in
  `Figures/lab23_report/lab23_round2_readouts_checked.json`.
- First-round results (`Figures/lab23_report/lab23_results.json`, made by
  `Scripts/lab23_report_data.py`) were not touched and do not need regenerating.
- Each second-round speed (3,000 and 6,000 rpm) is one stopped scope record. The three
  "repeats" are repeated cursor placements on that record, and the report says so. Do not
  describe them as independent runs.
- The 39 new screenshots in `Bocchi/` are byte-identical to the Drive folder "2nd_round"
  (https://drive.google.com/drive/folders/127rMHOCcVohxKjs1_Z4GcGBXgbYVt9gS). PNGs that
  pass through the chat's file delivery come back with an added provenance chunk, so
  compare pixels, not checksums, for any copy that took that route.

## Checked in this session, and not checked

Checked: the builder's self-check passes; the .docx opens (500 paragraphs, 31 tables, all
60 image references resolve); the document XML before "LAB 2.3" is identical to the previous
.docx; the second-round numbers reproduce when the script is rerun on the Mac sandbox
(readouts 39 of 39, cursor readings against the program's edges 36 of 36).

Not checked: anything that depends on Word's rendering — page count, page breaks, the look
of Table ข.8 and Figures ข.16 and ข.17.

## Suggested skills

- `pdf-reading` — find the page where "ภาคผนวก ก" starts and inspect pp. 41–47 of the export.
- `computer-use` — only if there is no native macOS shell and Word has to be driven
  through its menus; it needs the screen unlocked.
- `docx` — only if the .docx must be inspected or patched directly instead of through the
  Python builders.

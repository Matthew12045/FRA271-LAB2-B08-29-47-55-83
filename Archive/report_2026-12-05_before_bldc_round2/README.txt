Backup made 5 Dec 2026, before the second round of Lab 2.3 (BLDC) oscilloscope captures
(27 Nov 2026, 3,000 and 6,000 rpm, 39 screenshots from the Drive folder "2nd_round") was added
to the three-lab report, and before the project root was cleaned up so that it holds only the
newest report.

Reports as they were (moved here from the project root)
  Lab2_Report_B08_with_BLDC.docx / .pdf   three-lab report of 27 Nov, the version in the Drive
                                          folder "Lab 2 Report B08" (body 45 of 45 pages)
  B08.pdf                                 submission copy, the same file as the PDF above
  Lab2_Report_B08.docx / .pdf             two-lab report (Lab 2.1 + 2.2) of 24 Nov
  Lab2_3_BLDC_Motor_Report_B08.docx / .pdf   Lab 2.3 standalone of 26 Nov
  Lab2_3_BLDC_section_B08.pdf             the Lab 2.3 pages of the three-lab report, 26 Nov
  Lab2_1_DC_Motor_Report_B16.docx / .pdf  Lab 2.1 standalone

Builder as it was
  report generation scripts/lab23_section.py   copy it back over the one in
                                               "report generation scripts/" to restore
  lab23_results.json                      first-round results (not changed by the update)

What the update added (all outside this folder)
  Bocchi/3000_*.png, Bocchi/6000_*.png    the 39 new screenshots
  Scripts/lab23_round2.py                 reads them -> Figures/lab23_report/lab23_round2.json
  Figures/lab23_report/lab23_round2_readouts_checked.json   cursor readouts read by eye
  report generation scripts/lab23_section.py                text, table and figures of round 2
  report generation scripts/splice_lab23_into_report.py     puts a rebuilt Lab 2.3 into the
                                          existing .docx without moving Lab 2.1 / 2.2

To rebuild the report after a change to Lab 2.3 on a machine without the TH Sarabun New fonts:
  python3 "report generation scripts/build_lab2_report_B08.py" --out /tmp/new.docx
  python3 "report generation scripts/splice_lab23_into_report.py" Lab2_Report_B08_with_BLDC.docx /tmp/new.docx /tmp/spliced.docx
  cp /tmp/spliced.docx Lab2_Report_B08_with_BLDC.docx
then export the PDF with Word, from the project root on the Mac:
  zsh "report generation scripts/export_lab2_pdf_B08.sh" Lab2_Report_B08_with_BLDC.docx
(writes Lab2_Report_B08_with_BLDC.pdf and the submission copy B08.pdf; check that the appendix
still starts on page 47, i.e. that the body is 45 pages).

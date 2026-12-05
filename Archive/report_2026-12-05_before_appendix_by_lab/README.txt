Backup made 5 Dec 2026, before the appendix was regrouped by lab (like the B16 Lab 1 report).

  Lab2_Report_B08_with_BLDC.docx   report with the old appendix layout: ภาคผนวก ก = programs of all labs
                                   (ก.1/ก.2/ก.3), ภาคผนวก ข = data checks (ข.1/ข.2/ข.3)
  B08.pdf                          its Word PDF (78 pages)

This .docx is also the BASE for rebuilding: splice_lab23_into_report.py and the builders expect the old
layout. To rebuild after a change:
  python3 "report generation scripts/build_lab2_report_B08.py" --out /tmp/new.docx
  python3 "report generation scripts/splice_lab23_into_report.py" "Archive/report_2026-12-05_before_appendix_by_lab/Lab2_Report_B08_with_BLDC.docx" /tmp/new.docx /tmp/spliced.docx
  python3 "report generation scripts/reorganize_appendix_by_lab.py" /tmp/spliced.docx Lab2_Report_B08_with_BLDC.docx
  zsh "report generation scripts/export_lab2_pdf_B08.sh" Lab2_Report_B08_with_BLDC.docx

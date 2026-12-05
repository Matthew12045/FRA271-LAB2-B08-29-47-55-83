Backup made 5 Dec 2026, before the DC-motor theory paragraph on page 6 (Lab 2.1, "เอกสารและงานวิจัยที่เกี่ยวข้อง")
was rewritten to explain the physics in full: direction of the Lorentz force and the couple on the coil,
Faraday back-EMF built up as Bl(rω) per conductor -> v_emf = (2rBln)ω = K_b ω, Lenz's law, K_m = K_b from energy
conservation, i = (v_in − K_b ω)/R highest at standstill, and why the speed settles and drops with load.

  Lab2_Report_B08_with_BLDC.docx    report before the change
  B08.pdf                           its Word PDF (77 pages)
  build_lab21_report.py.before      Lab 2.1 builder before the change
  lab21_layout.py.before            layout estimator before the change
  BASE_old_layout_after_change.docx current report (with the later cover-objectives change), in the builders' old appendix layout.
                                    This is now the base for rebuilding (it replaces the base in
                                    ../report_2026-12-05_before_appendix_by_lab/).

How the 4 extra lines fit in the 45-page body: รูปที่ 2 went from 5.2 in to 5.0 in wide. That lets the
"ข้อเสนอแนะ" block of การทดลองที่ 1 move up to page 4 and the variable list of การทดลองที่ 2 to page 5, so
page 6 holds the longer paragraph and still ends with equation 3. Pages 7 onward are unchanged.
The layout estimate cannot see this, so lab21_layout.py has a LINE_HINTS entry for the paragraph (-4 lines);
without it settle() reorders later figures and the body grows to 46 pages. Page 6 is now full: one more
line there needs the same kind of check in Word.

Rebuild after a change to Lab 2.1 text (run from the project folder):
  python3 "report generation scripts/build_lab2_report_B08.py" --out /tmp/new.docx
  python3 "report generation scripts/swap_lab21_into_base.py" "Archive/report_2026-12-05_before_dc_motor_physics/BASE_old_layout_after_change.docx" /tmp/new.docx /tmp/oldlayout.docx
  python3 "report generation scripts/reorganize_appendix_by_lab.py" /tmp/oldlayout.docx B08_lab2_report.docx
  zsh "report generation scripts/export_lab2_pdf_via_open.sh" B08_lab2_report.docx B08.pdf
Then check: 77 pages, "ภาคผนวก ก" on page 47.
After a change to the cover page, add --cover to swap_lab21_into_base.py (the cover then comes from the new build too).

Note: splice_lab23_into_report.py + reorganize on a fresh build puts one appendix paragraph
("การวัดซ้ำรอบที่ 2 ...") in a different place than the submitted report has it. swap_lab21_into_base.py
does not touch anything outside Lab 2.1, so it does not have this problem.

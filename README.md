# FRA271 Lab 2 (Actuators), Group B08

## Start here

| File | What it is |
|---|---|
| `B08.pdf` | The report to submit (77 pages: cover, body pp. 2–46, appendix from p. 47: ภาคผนวก ก Lab 2.1, ข Lab 2.2, ค Lab 2.3) |
| `B08_lab2_report.docx` | The same report as Word (Lab 2.1 DC motor, 2.2 stepper, 2.3 BLDC) |
| `manual_lab2.pdf` | Lab manual: grading criteria and the 45-page body limit |

Both report files are also in Google Drive, folder "Lab 2 Report B08".

## Folders

| Folder | Contents |
|---|---|
| `report generation scripts/` | Python that builds the .docx (`build_lab2_report_B08.py`, `lab22_section.py`, `lab23_section.py`, `splice_lab23_into_report.py`) and `export_lab2_pdf_B08.sh` (Word → PDF) |
| `Scripts/` | MATLAB/Python analysis and the Simulink models (`MotorXploer_dcmotorlab.slx`); `backups/` holds old model copies, `remote/` the Pi/Nucleo bridge |
| `Data/` | Recordings, `Round1/` (17–20 Nov) and `Round2/` (21–22 Nov), one folder per session |
| `Figures/` | Report figures; `Figures/README.txt` says which script makes which |
| `Bocchi/` | Lab 2.3 BLDC oscilloscope screenshots (round 2) |
| `lab2/` | Lab 2.2 stepper work (separate git repo) |
| `Archive/` | Older report versions and backups, newest in `report_2026-12-05_before_dc_motor_physics/` (its README has the rebuild commands and the old-layout base .docx) |
| `rig_monitor/` | Camera and sound page for watching the rig |
| `slprj/` | Simulink cache, made automatically |

## Rebuild

The appendix is grouped by lab (ก = Lab 2.1, ข = Lab 2.2, ค = Lab 2.3, like the B16 Lab 1 report). The builders
still make the old layout (ก = all programs, ข = all data checks), so `reorganize_appendix_by_lab.py` runs last.
Only the PDF, after editing the .docx by hand:

```
zsh "report generation scripts/export_lab2_pdf_B08.sh" B08_lab2_report.docx
```

After a change to the Python builders, see `Archive/report_2026-12-05_before_dc_motor_physics/README.txt`
(build, swap Lab 2.1 into the old-layout base kept there, reorganize, export).

When the export script cannot write to Word's own folder ("Operation not permitted", seen from the Claude app),
use `export_lab2_pdf_via_open.sh IN.docx OUT.pdf` instead: Word opens the .docx where it is in the project folder.

The export writes `B08.pdf` and an identical `B08_lab2_report.pdf`. Word must be able to run; the Mac
must be unlocked. Check that "ภาคผนวก ก" is on page 47 (body = 45 pages).

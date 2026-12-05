# FRA271 Lab 2 (Actuators), Group B08: data and analysis

The recordings of Lab 2.1 (brushed DC motor), Lab 2.2 (stepper) and Lab 2.3 (BLDC), and the scripts that
analyze them and draw the figures. The report itself is not kept here.

| Folder | Contents |
|---|---|
| `Data/Round1/`, `Data/Round2/` | Lab 2.1 recordings (Simulink datasets, `.mat`), one folder per session: round 1 17–20 Nov, round 2 21–22 Nov 2026 |
| `Bocchi/` | Lab 2.3 BLDC oscilloscope screenshots (Micsig), named by set speed, phase and run |
| `lab2/stepper_data/` | Lab 2.2 stepper recordings (`.mat`, `.csv`) and the result tables the analysis writes (`.csv`, `.json`) |
| `Scripts/` | Lab 2.1 analysis and figures (MATLAB), Lab 2.3 analysis and figures (Python), the low-pass filter models (`lowpass_10Hz_*.slx`), and the Simulink models that recorded the Lab 2.1 data (`MotorXploer_dcmotorlab.slx`; `MotorXploer_dcmotorlab_stall.slx` for the stall runs) |
| `lab2/`, `lab2/tools/` | Lab 2.2 analysis and figure scripts; `lab2/MotorXploer_Stepper.slx` and `lab2/stepper_motor/*.slx` are the Simulink models that recorded the stepper data (one per experiment R0–R14) |
| `Figures/` | Result tables and caches the scripts write and read back (`.csv`, `.mat`, `.json`). The figures themselves are not kept: run the scripts to draw them. `Figures/README.txt` says which script makes which figure |

## Main entry points

Lab 2.1 (MATLAB, run from `Scripts/`):
- `round2_figures` — step tables of round 2 (cached in `Figures/round2/noload_bipolar/round2_tables.mat`)
- `requirement_figures(outDir)` — one figure per criterion of the manual; `requirement_figures(outDir, 'F04')` draws one
- `lab21_report_data` — the numbers quoted in the report
- `adc_calibration_round2`, `current_calibration` — current sensor calibration; `stall_runs` — stall torque
- `data_session_dir` finds a session folder under `Data/`

Lab 2.2 (run from `lab2/`): `analyze_stepper_labs.m`; figures by `tools/make_report_figures.m`,
`tools/lab22_startfromrest_report.m`, `tools/lab22_gentleramp_figure.m`, and in Python
`tools/reanalyze_stepper_b08.py` then `tools/plot_stepper_b08_figures.py`.

Lab 2.3 (Python 3, from the repo root): `python3 Scripts/lab23_bldc_scope.py` reads the screenshots in
`Bocchi/` into `Figures/lab23_report/lab23_scope.json`, `python3 Scripts/lab23_round2.py` measures the
round 2 cursors, `python3 Scripts/lab23_report_data.py` writes the results and draws the trend figure.

Diagrams that are not drawn from data: `Scripts/lab21_diagrams.py`, `Scripts/lab23_diagrams.py`,
`lab2/tools/lab22_diagrams.py`.

The recording scripts, rig tools, report builders, rendered figures and older versions were removed on
6 Dec 2026; they are still in the git history before that commit.

# Lab 2.2 Stepper Motor — Handoff

Snapshot of where the work stands, how to run it, and what is left.
Board: NUCLEO-G474RE + DRV8825 + AMT103-V encoder, MotorXplorer firmware (`motorxplorer.bin`).

## Status

| Item | State |
|---|---|
| Per-rubric Simulink models (7 `.slx`, R2025b) | Done, verified in harness (T0a–T6 PASS) |
| Automated runner / analyzer / interactive launcher | Done (`checkcode` clean; per-mode R6/R8, speed+lost-steps R6 stall rule, R3 LPF metrics, per-trial long CSVs) |
| Hardware data, 3 trials (all labs) + LPF/fixed-R8 runs | Collected in `stepper_data/` |
| **Hardware data, 5 trials (all labs, Full+Half for R6/R8)** | **Done** — 86/86 runs collected and analyzed in `stepper_data/final_5trials/` |
| Thai report | **Done** (`Lab2_2_Stepper_Motor_Report.docx` built from 5-trial data via `tools/build_report_final.py`; `Lab2_2_Stepper_Motor_Report_Draft.docx` preserved) |

## Files

| Path | Purpose |
|---|---|
| `MotorXploer_Stepper.slx` | Master model, `Exp Mode` 0..5 (0 = manual, safe default `EN = 1`) |
| `stepper_motor/R0_…R14_*.slx` | One model per rubric item; `Exp Mode` preset per file |
| `stepper_motor/R6F_R8F_StartFromRest.slx` | Exp Mode 6: start-from-rest slot list (R6F jumps, R8F fixed-target ramps) |
| `start_stepper_labs.m` | Interactive launcher: asks port, labs, trials, modes, accels; prints ETA + safety checklist |
| `run_stepper_labs.m` | Non-interactive runner; saves one `.mat` (`logsout` + `meta`) per run, plus `queue.json` |
| `analyze_stepper_labs.m` | Tables (`tables/*.csv`), report figures (`figures/`), raw figures (`figures_raw/`), 1 kHz raw CSV per run (`raw_csv/`) |
| `stepper_data/<run>/` | Collected data (see below) |
| `Report+Format.docx` | Course template |
| `Lab2_2_Stepper_Motor_Report.docx` | Final Thai report populated with 5-trial tables, 300-dpi figures, and updated Appendices |
| `Lab2_2_Stepper_Motor_Report_Draft.docx` | Initial Thai draft built from the template |

`tools/` (all paths repo-relative; scratch work goes to `tempdir`):

| Script | Purpose |
|---|---|
| `build_stepper_suite.m` | Regenerates the 7 `.slx` from the TA `MotorXploer.slx` (needs the TA repo cloned into the repo root). `build_stepper_suite()` overwrites the repo models; pass a folder to build elsewhere |
| `verify_stepper_suite.m` | Compile checks on all 7 models (clearing `StopFcn` in memory for zero serial I/O) + harness sims (serial blocks commented out) T0a–T5 + synthetic-data test of the analyzer T6. `verify_stepper_suite(folder)` |
| `make_report_figures.m` | Dynamic 300-dpi report figures (`Fig1`–`Fig6`) + `Raw_vs_LPF_R3_metrics.csv` into `<dataDir>/report_final` (and `stepper_data/report_final`) |
| `build_report_final.py` | Builds the final Thai report `Lab2_2_Stepper_Motor_Report.docx` dynamically from `<dataDir>/tables/*.csv` and `<dataDir>/report_final/*.png` (Python 3, stdlib only) |
| `build_report_draft.py` | Builds the initial Thai draft `.docx` from `Report+Format.docx` (Python 3, stdlib only) |
| `progress_dashboard.ts` | Live progress page: `bun tools/progress_dashboard.ts stepper_data/<run> [matlab.log] [port]` → `http://127.0.0.1:8765` (reads `queue.json`, a run counts as done when its `.mat` exists) |

Model internals: clock-driven MATLAB Function `Experiment Scheduler` → TA Output area via Goto/From; `Stepper Kinematics & Loss Step` computes `rpm_theory`, `rpm_meas` (raw), `rpm_meas_lpf` (2nd-order 10 Hz Butterworth, Ts = 1 ms), `lost_steps` (integrators reset while `EN = 1`). `StopFcn` sends `Stepper Freq = 0, EN = 1` on stop.

## Setup on a new machine

1. Clone: `git clone git@github.com:kitakitadesu/lab2.git && cd lab2`
2. MATLAB **R2025b or newer** with Simulink. A C compiler must be set up (`mex -setup C`) because the models use MATLAB Function blocks (MinGW-w64 on Windows, Xcode CLT on macOS).
3. Waijung 18.11a (Host Serial blocks) is **not** in this repo. Get it from the TA repo and install it per its README:
   `git clone https://github.com/MINIFI2548/FRA271_LAB2_ACTUATOR_FRAB12` (also contains `motorxplorer.bin` and the original `MotorXploer.slx`). That folder is git-ignored if you clone it inside `lab2/`.
4. Flash `motorxplorer.bin` by dragging it onto the `NOD_G474RE` drive; LED blinks at ~1 Hz when running.
5. Find your ST-Link serial port: Windows `COMx` (Device Manager), macOS `/dev/cu.usbmodem…` (`serialportlist("available")`). The saved models carry the previous user's macOS port (`/dev/cu.usbmodem213403`); **always pass your own port** (the launcher asks for it).

## How to run

```matlab
cd lab2                                  % repo root
start_stepper_labs                       % interactive: port, labs, trials, modes, accels

% 5-trial collection (86 runs, ~42 min) — replace the port:
run_stepper_labs({'R0','R3','R4_R5','R6','R8'}, 'Port','COM5', ...
    'Trials',5, 'Modes',1:6, 'R6Mode',[1 2], 'R8Mode',[1 2], ...
    'Accels',[4000 2000 1000 500], 'MaxFreq',8000, 'Cooldown',3, ...
    'OutDir','stepper_data/final_5trials', 'AutoAnalyze',true);

% Regenerate analysis tables, 300-dpi report figures, and final .docx report offline:
analyze_stepper_labs('stepper_data/final_5trials');
run('tools/make_report_figures.m');      % or make_report_figures('stepper_data/final_5trials')
```
```bash
python3 tools/build_report_final.py stepper_data/final_5trials
```

Before powering: `5V_SEL = E5V`, step-down outputs 3.3 V, DRV8825 current limit set, shaft clear. Keep `EN = 1` when idle (driver off, prevents heating); the models default to it and `StopFcn` re-sends it. If the board streams frames but echoes 0 for commands, press Reset (B2). The runner refuses `<auto>` / `debug-console` ports.

## Start-from-rest tests (R6F / R8F, added 27 Nov 2026)

Purpose: the effect of acceleration on lost steps with nothing else mixed in. R8 ramps were confounded by the ~600 Hz Full-step resonance (slow ramps dwell there) and the 8 kHz ceiling; here every slot starts from rest.

Model `stepper_motor/R6F_R8F_StartFromRest.slx` (Exp Mode 6) walks a slot list given by two 1×64 Constant blocks, `Slot Freq List (Hz)` and `Slot Accel List (Hz per s)`. Each slot runs: `EN = 1` rest 2.0 s, then `EN = 0` hold at 0 Hz for 0.5 s (locks the rotor at a known position), then a jump (accel 0) or a ramp, then 2.5 s at the target. `step_id = k` from the hold on, and success is judged 0.8–2.4 s after reaching the target with the R6 stall rule.

A ramp is a constant-acceleration start from rest. The command is `max(sqrt(a/2), a·t)`, so the first step takes `sqrt(2/a)`, which is the ideal first step. A fixed start frequency would not work here. The TIM20 timer runs its first period (1/f₁) to the end before it takes a newer command (see the R8 caveat below). With a 100 Hz start, that 10 ms first period turned the 64k and 128k ramps into jumps, and Half's 5 ms first period would have made a fake Full/Half difference. `Manual Freq` is not used in this mode.

| Lab | What | Full-step lists (Half = ×2) | Time |
|---|---|---|---|
| `R6F` | jump 0 Hz → f | 100, 200, 300, 400, 420:20:800, 850, 900, 1000, 1200, 1600, 2400 Hz (30) | ~153 s per run |
| `R8F` | fixed target, only accel changes | targets 800/1000/1200 Hz × ramps 4k/8k/16k/32k/64k/128k Hz/s + jump; ramps start from rest at constant acceleration | ~109 s per run |

- **Slot order:** shuffled per trial. The seed is `Seed` + 1000·mode + trial, plus 500 for R8F, saved in `meta.seed` / `meta.slot_freq` / `meta.slot_accel`.
- **Run order:** interleaved. Trial is the outer loop, and the 4 runs of each trial (R6F/R8F × Full/Half) are shuffled, so heating and drift over the ~1.6 h session don't line up with mode or lab.
- **Echo check:** after every run, `slot_echo_check` compares the board echo with the commanded frequency per slot, and checks that the echo went back to 0 during the slot's hold, so the slot really started from rest. With 3 or more bad slots (or 10 %), the run is saved as `<tag>_ECHOFAIL.mat` and the queue stops. This is the "echoes 0 → press Reset B2" fault. Press Reset and continue with `'Resume', true` and the same `OutDir`; runs already saved are skipped. The analysis skips `_ECHOFAIL` files and leaves out single bad slots (`Valid = 0` in the slots CSV).
- **Ramp timing:** for every ramp slot, two checks must pass, or the slot gets `Ramp_OK = 0` and is left out, with a warning (the queue does not stop):
  - the time from the first echo to the echo reaching the target is within max(3 ms, 25 %) of f/a
  - every echo sample on the way up arrives within max(3 ms, 2 samples, 10 % of f/a) of when the command had that value, so a pause followed by a burst fails even when the total time looks right
- **Over the Pi bridge** (27 Nov smoke tests in `stepper_data/2026-11-27_SmokeTest_Pi_*`), commands stop arriving and then come in a burst. Both 4k ramps paused 132–144 ms at about 180 Hz, then climbed at about 32k Hz/s. The 128k ramp arrived once squashed into one frame and once as 64 ms at 256 Hz followed by a jump. So no ramp slot over the Pi is a valid start from rest at the commanded acceleration. Jumps are fine (single-frame transitions). **Run R8F with the board on local USB.**
- First valid hardware result (Pi_6, Full, 1 trial): R6F 200 Hz starts (59.8 of 60 RPM), 600 and 1200 Hz stall. In R8F, only the 800 Hz jump is valid (it stalls); both ramp slots held sync, but they are left out because of the bridge.
- Sign: on 27 Nov the encoder reads negative speed (−60 RPM at 200 Hz, DIR = 0); on 20 Nov it read +60. Either the encoder A/B wires or a motor coil pair changed when the rig was rewired. Magnitudes, lost steps and the stall rule don't use the sign. From 27 Nov, `run_stepper_labs` multiplies `Motor Angular Velocity` by `'EncoderSign'` (default **−1**) before saving each run, and records it in `meta.encoder_sign`, so new runs read +60 like the old data. Set `'EncoderSign', 1` if the rig is wired back. Runs saved before this change (the `SmokeTest_Pi_*` folders) still hold the negative raw sign.

```matlab
run_stepper_labs({'R6F','R8F'}, 'DryRun', true)          % lists, order and time; no board
run_stepper_labs({'R6F'}, 'Port', '/dev/cu.usbmodemXXXX', 'Trials', 1, 'R6FMode', 1, ...
    'JumpListFull', [200 600 1200])                       % smoke test at the board
run_stepper_labs({'R6F','R8F'}, 'Port', '/dev/cu.usbmodemXXXX', 'Trials', 10, ...
    'Cooldown', 10, 'OutDir', 'stepper_data/<date>_StartFromRest')   % full set, ~1.6 h
```

The analysis (`analyze_stepper_labs`) writes:
- `R6F_jump_slots.csv`, `R6F_jump_passrate.csv` and `R6F_jump_summary.csv`. The summary gives:
  - the highest f where every trial starts
  - f at 50 %, both interpolated and from a logistic fit with a 95 % CI (`stepper_logit_fit`; NaN with `Fit_Note = separated` when every pass sits below every fail)
  - the lowest f where none start
  - rises in pass rate larger than 2 binomial SE (`N_Rises_Beyond_Noise`; smaller rises are noise at n = 10)
  - `Notes` for values at the edge of the tested range
  - the estimated acceleration a jump demands, A_eq = (f/M)²/4 full-step Hz/s
- `R8F_target_slots.csv`, `R8F_passrate.csv` and `R8F_summary.csv`, with the highest all-pass accel and the 50 % accel per target, both interpolated on log A and from a logistic fit in log10 A.
- `figures/Fig7_R6F_Jump_PassRate.png` and `figures/Fig8_R8F_PassRate_vs_Accel.png`.

To rebuild only this model: `build_stepper_suite(pwd, {'R6F_R8F_StartFromRest'})`. The builder also finds the TA repo one or two folders up.

### Results, 27 Nov 2026 (verified by an independent recompute and a skeptic pass)

**Data**
- `stepper_data/2026-11-27_StartFromRest_R6F_Pi`: R6F, Full + Half, 10 trials, raw encoder sign. T1–T6 and Full T7 ran over the Pi bridge; Half T7 and T8–T10 ran over USB (`meta.port`). 598/600 slots valid; 2 were dropped after >1 s link dropouts.
- `stepper_data/2026-11-27_StartFromRest_R8F_USB`: R8F, Full + Half, 10 trials, USB, 420/420 valid, every ramp on schedule.

**Figures:** Fig7 (R6F), Fig8 (quick look) and **Fig9** (`tools/plot_r8f_accel_log.m`, lab_style, log acceleration axis 10⁴–10⁶, lost steps per trial).

**Fig10** (`tools/plot_r6f_accel_log.m`): R6F, the same layout as Fig7, against the jump's acceleration on a log axis. Panel (a) is a = f/dt; panel (b) is the shaft angular acceleration α = 2π(f/M)/(200·dt). 50 % start: 6.0 × 10⁵ (Full) and 1.3 × 10⁶ (Half) steps/s², i.e. 1.9 × 10⁴ and 2.1 × 10⁴ rad/s². In R6F, acceleration and target speed rise together; Fig9 (R8F) separates them.

**Fig11** (`tools/plot_loss_step_vs_accel.m`): the figure for "loss step and its relation to acceleration", from R8F.
- Top row, one start at Full 1200 Hz: (a) the command the board received, (b) the shaft speed after the lab's 10 Hz 2nd-order low-pass filter (signed speed, causal, so about 22 ms late), (c) lost steps over the first 150 ms, for a 1.6 × 10⁴ ramp that held sync, a 1.28 × 10⁵ ramp that lost it, and the jump.
- Bottom row, all trials: lost steps as a percentage of the steps sent (0 % = followed every step, about 95 % = never got going) against acceleration on a log axis. Dots are single trials, the line is the mean of 10, and the diamond is the jump at a = f/dt.

**The jump's acceleration:** in Fig9 the jump is drawn at its commanded acceleration a = f/dt, with dt = 1 ms (the model step). That is 8 × 10⁵, 10⁶ and 1.2 × 10⁶ full-step Hz/s. All 60 R8F jump echoes went 0 → target in exactly one 1 ms frame. A dotted line joins each jump to the 128k ramp, because nothing between the two was tested.

**Jumps from rest (R6F)**
- Full: all start ≤ 560 Hz; F50 **600 Hz** (95 % CI 589–611, 180 RPM); none start ≥ 660 Hz.
- Half: all start ≤ 1120 Hz; F50 **1316 Hz** (1290–1342), i.e. 658 full-step equivalent, ~197 RPM; none start ≥ 1400 Hz.
- Half's median start speed is ~10 % higher than Full's, but the guaranteed limit is the same for both (560 full-step equivalent). So Half has a softer edge, not a higher safe limit.
- Pi vs USB trials: no detectable difference (Fisher p 0.6 / 1.0; only 3 USB trials for Full).

**Fixed target, ramps vs jump (R8F)**
- The instant jump stalled in all 10 trials at every target in both modes.
- Ramps ≤ 32k full-step Hz/s held sync in 234/240 slots.
- At 128k the pass rate falls with target speed:
  - Full: 800 Hz 10/10, 1000 Hz 7/10, 1200 Hz 3/10
  - Half: 8/10, 4/10, 2/10 (same shaft speeds)
- A50: Full at 1200 Hz ≈ 90–100k (CI ≈ 50–220k). Half at 1000/1200 Hz lies between 64k and ~130k. The other targets are above 128k.
- The scattered stalls at 16k–32k (Full 1000/1200 only) start mid-ramp at ~410–670 Hz. That looks like mid-band resonance, not an acceleration limit.

**Caveats**
- The stall rule (speed < 85 % AND ≥ 4 lost steps) counts slip-and-resync as a pass. Full slips near 180–240 and 410–530 Hz, and 22/298 R6F and 32/322 R8F passes end with |lost| ≥ 4 steps.
- 64k–128k ramps last less than about one rotor natural period, so they are dynamic events.
- The jump-equivalent acceleration f²/4 (90k at Full F50) agrees with the ramp limit only in order of magnitude (~1–2 × 10⁵); there is no single limit.
- Versus 20 Nov: Full agrees (600 Hz 2/5 then, 5/10 now). Half now starts more often (1000 Hz 10/10 vs 3/5; 1200 Hz 8/10 vs 2/5; pooled p ≈ 0.03). This could be the 0.5 s hold, but it is confounded: the rotation or encoder direction is reversed, and the slot order and rest times changed. Not proven.
- No R0 baseline was run on 27 Nov. PA1 does not see stepper current, so heating can't be checked; there is no run-order trend.

## Data collected

| Folder | Content |
|---|---|
| `stepper_data/final_5trials` | **Complete 5-trial suite (86 runs):** R0 (1), R3 (5), R4_R5 across 6 modes (30), R6 Full+Half (10), R8 Full+Half across 4 accels at `MaxFreq = 8000 Hz` (40), plus `tables/`, `figures/`, `figures_raw/`, `raw_csv/`, and `report_final/` |
| `stepper_data/report_final` | 300-dpi report figures (`Fig1`–`Fig6`, `Simulink_MotorXploer_Stepper.png`) + `Raw_vs_LPF_R3_metrics.csv` built from `stepper_data/final_5trials` |
| `stepper_data/20261120_200111` | Initial 3-trial suite: R0, R3, R4_R5 (6 modes), R6 Full, R8 Full (R8 ramped from 0 Hz — see caveat) |
| `stepper_data/hw_lpf_r8_full` | R8 Full, 3 trials, 200 Hz start, raw + live LPF |
| `stepper_data/hw_lpf_r6_r8_half` | R6 + R8 Half, 3 trials, raw + live LPF |
| `stepper_data/hw_lpf_compare` | R3 + R4_R5 (Full, Half), 1 trial, raw + live LPF |

## Findings (5-trial data, `stepper_data/final_5trials`)

- **Speed ∝ frequency / M** holds across all 6 DRV8825 drive modes (`Full`, `Half`, `1/4`, `1/8`, `1/16`, `1/32`) while in sync: at R3 (`f_step = 400 Hz`, `n = 5`), `Full` (`120.00 ± 0.02 RPM`), `Half` (`60.00 ± 0.01 RPM`), `1/4` (`30.00 ± 0.01 RPM`), and `1/8` (`15.00 ± 0.01 RPM`) match theory within `< 0.01 %`. Larger percentage offsets appear only at the lowest speeds (`1/16` → `8.00 RPM` vs `7.50 RPM`; `1/32` → `4.11 RPM` vs `3.75 RPM`) where 1 kHz encoder quantization dominates.
- **Encoder velocity quantization = 7.32 RPM** (`1 count/ms` at `8192 counts/rev`). In R3 (`n = 5`), raw ripple SD is `5.11–16.21 RPM`; the 2nd-order 10 Hz Butterworth LPF cuts ripple SD to `0.19–0.40 RPM` (`92.2–97.9 %` reduction) with mean shift `≤ 0.005 RPM`. Single-sided FFT of Full step @ 400 Hz shows the dominant AC ripple peak at `100.0 Hz = f_step/4` (electrical cycle frequency).
- **Full step mid-band resonance in R4_R5 staircase (`n = 5`):** 2 of 5 Full-step trials lost synchronism at `600 Hz` (`180 RPM`, pulling the 5-trial mean to `129.46 ± 69.21 RPM` at `600 Hz` and `299.92 ± 246.59 RPM` at `1600 Hz`), whereas the other 3/5 Full-step trials and all `5/5` trials in `Half`, `1/4`, `1/8`, `1/16`, and `1/32` tracked cleanly up to `1600 Hz` (`240.00 ± 0.02 RPM` in Half step, including `1200 Hz = 180.00 ± 0.01 RPM`). Confirms full-step mid-band structural resonance rather than a torque–speed ceiling.
- **Pull-in (step from rest, R6, `n = 5`):** Full step `480 ± 110 Hz` (`144.0 RPM`, range `400–600 Hz`) vs Half step `1000 ± 200 Hz` (`150.0 RPM`, range `800–1200 Hz`) — Half step achieves `2.08×` higher pull-in frequency.
- **Pull-out vs acceleration (R8, 200 Hz start, `MaxFreq = 8000 Hz`, `n = 5`):**
  - **Full step (`M = 1`):** `500 Hz/s` → `1003.7 ± 890.7 Hz` (`301.1 RPM`, 4/5 trials trapped near `600–614 Hz` resonance, 1/5 reached `2597 Hz`); `1000 Hz/s` → `2204.6 ± 880.2 Hz` (`661.4 RPM`); `2000 Hz/s` → peak `3444.0 ± 775.1 Hz` (`1033.2 RPM`, `7.18×` above pull-in); `4000 Hz/s` → `2919.2 ± 698.1 Hz` (`875.8 RPM`). Partially supports Hypothesis 2: ramping vastly exceeds step-input pull-in and `4000 Hz/s` drops below `2000 Hz/s` due to inertia torque (`T_accel = J·α`), while slow ramps (`500–1000 Hz/s`) dwell too long in the `~600 Hz` resonance zone.
  - **Half step (`M = 2`):** `15/20` runs reached the `8000 Hz` (`1200.0 RPM`) ceiling without stalling (`5/5` @ `4000 Hz/s` → `≥ 8000.0 Hz`; `3/5` @ `2000 Hz/s` → `≥ 7753.2 ± 349.0 Hz`; `4/5` @ `1000 Hz/s` → `≥ 7757.0 ± 543.4 Hz`; `3/5` @ `500 Hz/s` → `≥ 7913.8 ± 126.0 Hz`), while `5/20` runs stalled near the ceiling (`6785–7847 Hz`), yielding `7.8–8.0×` over Half-step pull-in.
- **R8 from 0 Hz stalls at start for 1/f₁** (f₁ = first command, e.g. 0.5 Hz → 2 s at 500 Hz/s): firmware timer period preload. Fixed by holding 200 Hz for 0.5 s before the ramp.
- **PA1 current sensor does not see stepper current** (`< 0.04 A` change while stepping; R0 zero `2139.37 ± 0.70 counts`, PA0 zero `1218.02 ± 1.50 counts`, `N = 4501`) — it sits on the DC-motor path. `Current_A` values are not stepper phase current.

## Completed Milestones (formerly Pending)

1. **86-run 5-trial hardware collection (`stepper_data/final_5trials`):** Done (`R0`, `R3`, `R4_R5`, `R6` Full+Half, `R8` Full+Half up to `8000 Hz`).
2. **Analyzer & Verifier (`analyze_stepper_labs.m`, `tools/verify_stepper_suite.m`):** Done (per-mode R6/R8 grouping, backtracked R8 stall onset `f_echo`, R6 speed `< 85 %` + end-of-step lost steps `≥ 4` stall rule, R3 LPF summary columns, per-trial long CSVs `R4_R5_trials.csv` / `R6_pullin_trials.csv` / `R8_trials.csv`, and zero-serial-I/O `StopFcn` clearing during offline compile verification).
3. **Final figures & Thai report (`tools/make_report_figures.m`, `tools/build_report_final.py`, `Lab2_2_Stepper_Motor_Report.docx`):** Done (dynamic 5-trial `Fig1`–`Fig6` at 300 dpi, all 10 tables populated from `stepper_data/final_5trials/tables/*.csv`, Hypothesis 2 partial-support discussion, updated Appendices ก and ข, draft `.docx` preserved).

## Caveats

- 200 full steps/rev (1.8°) assumed — check the motor datasheet (`'StepsPerRev'` option).
- `.slx` files are R2025b exports, tested only in R2026a.
- Current gain 66.3185 counts/A is borrowed from the DC-motor board calibration.
- `tools/build_report_draft.py` regenerates the initial **draft** report (`Lab2_2_Stepper_Motor_Report_Draft.docx`); use `tools/build_report_final.py` to build the final data-backed report (`Lab2_2_Stepper_Motor_Report.docx`).
- The saved models carry the previous user's macOS port; regenerated models keep the TA reference port (`COM9`). Always pass `'Port'`.

## Lab 2.2 report rewrite, 27–28 Nov 2026

The Lab 2.2 section of the combined report (`report generation scripts/lab22_section.py`; the copy in `tools/` is kept in sync by hand) was rewritten around the 14 criteria of manual ตารางที่ 8.

- **Experiment 2 now uses the 27 Nov start-from-rest runs.** Order in the body: jump from rest (R6F, รูปที่ 22), acceleration at fixed speed (R8F, ตารางที่ 8 and รูปที่ 23), then the 20 Nov gentle ramp (R8) for the top-speed limit (รูปที่ 24 time series, kept at the user's request, and รูปที่ 25).
- **Figure scripts:** `tools/lab22_startfromrest_report.m` (JSON + รูปที่ 22, 23, ข.9, ข.10) and `tools/lab22_gentleramp_figure.m` (รูปที่ 25 + `lab22_gentleramp.json`). Axis choices the user asked for: jump figure has the jump acceleration (f / 1 ms, linear, in 10^5 Hz/s) on x and Hz on separate axis lines beside the rpm y axis; the acceleration figure has no Hz axes; the gentle-ramp figure has time on x in two panels (Full, Half), ramp rates fan out, each line stops at the marker where step was lost, and a third panel shows where step was lost against the ramp rate (F and H columns). A log x axis on the jump figure and traces that continued after the stall were tried and dropped (the user found them broken-looking).
- **Moved to appendix ข.2 (not needed by a criterion):** the |ω| bias paragraph, PA1 current path, the 20 Nov step-input test (R6) and its table, the R8 cause classification and TIM20 glitch evidence, the J·α estimate, start-from-rest validity checks (echo, link, encoder sign, 20 Nov against 27 Nov), Half-step views and the ms time traces.
- **New observation, cause unknown:** after losing step in the 20 Nov ramps the shaft kept turning 671–678 rpm below the commanded speed in 21 of 25 runs (Full: for 0.4–4.7 s, then stopped; Half: to the end of the 8000 Hz hold). The 2400 Hz step-input creep (58.6–60.4 rpm at 720 rpm commanded) fits the same offset.
- **Numbering is automatic now:** `set_lab22_labels()` numbers Lab 2.2 after Lab 2.1's real counts (called from `build_lab2_report_B08.py`).
- **Page count:** the builder's estimate said 16 pages for Lab 2.2 where Word gave 17 until the results were reordered and pinned (`pin()` in Experiment 2). Always export through Word and count the real pages. Body is 45 of 45 pages (Lab 2.1 23, Lab 2.2 16, Lab 2.3 6); there is no room left.
- **Lab 2.1 รูปที่ 6** is the motor characteristic chart in the Lecture 11 slide-20 style (`figCharacteristic` in `Scripts/requirement_figures.m`, copied from `fig20_performanceChart` in `Scripts/report_figures.m`), regenerated alone with `requirement_figures(fullfile('..','Figures','lab21_report'),'F04')`.
- `B08.pdf` (submission copy) was replaced with the new report on 28 Nov at the user's request; the 25 Nov version is kept as `Archive/B08_2026-11-25_previous_submission.pdf`. Later exports still need a third argument unless the user asks to replace it again.

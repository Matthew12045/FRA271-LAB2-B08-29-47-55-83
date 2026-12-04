function verify_stepper_suite(out_root)
repo = fileparts(fileparts(mfilename('fullpath')));
if nargin < 1, out_root = repo; end
bdclose('all');
models = {
  fullfile(out_root, 'MotorXploer_Stepper.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R0_Baseline_Calibration.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R3_DriveModes_RealOp.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R4_R5_FreqVsSpeed.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R6_LossStep_PullIn.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R8_Accel_PullOut.slx'), ...
  fullfile(out_root, 'stepper_motor', 'R14_Control_PerMode.slx') ...
};
new_slx = fullfile(out_root, 'stepper_motor', 'R6F_R8F_StartFromRest.slx');
if isfile(new_slx), models{end+1} = new_slx; end

fprintf('=== PART 1: Static & Real-Model Compile Checks (%d models) ===\n', numel(models));
for i = 1:numel(models)
  f = models{i};
  [~, m] = fileparts(f);
  info = Simulink.MDLInfo(f);
  txt = evalc('load_system(f)');
  inv_src = numel(strfind(txt, 'invalid Source'));
  slv = get_param(m, 'SolverName');
  stp = get_param(m, 'FixedStep');
  pac = get_param(m, 'EnablePacing');
  b = get_param([m '/Slider'], 'Binding');
  sb = b.BlockPath.getBlock(1);
  sf = get_param(m, 'StopFcn');
  sf_ok = contains(sf, ['''' m '''']) && contains(sf, 'int16([0, 0, 0, 0, 1])') && contains(sf, 'Commented');
  % Clear StopFcn in memory before compile/term so offline verification never touches serial hardware
  set_param(m, 'StopFcn', '');

  ctxt = evalc('feval(m,[],[],[],''compile'')');
  plw = numel(strfind(lower(ctxt), 'precision loss'));
  dt = get_param([m '/Host Serial Tx'], 'CompiledPortDataTypes');
  dts = strjoin(dt.Inport, ' ');
  feval(m, [], [], [], 'term');
  close_system(m, 0);

  ok = strcmp(info.ReleaseName, 'R2025b') && inv_src == 0 && strcmp(slv, 'FixedStepDiscrete') ...
       && strcmp(stp, '0.001') && strcmp(pac, 'on') && strcmp(sb, [m '/PWM Range']) ...
       && sf_ok && plw == 0 && strcmp(dts, 'single single single int16 int16 int16 int16 int16');
  fprintf('V MODEL %-28s rel=%s inv=%d plw=%d sf=%d tx=[%s] -> %s\n', m, info.ReleaseName, inv_src, plw, sf_ok, dts, pf(ok));
  assert(ok, 'Static/compile check failed for %s', m);
end

fprintf('\n=== PART 2: Functional Harness Simulation Checks (Exp Modes 0..5) ===\n');
hd = fullfile(tempdir, 'stepper_harness');
if ~isfolder(hd), mkdir(hd); end
hfile = fullfile(hd, 'step_h.slx');
copyfile(models{1}, hfile);
h = 'step_h';
load_system(hfile);
set_param(h, 'StopFcn', '');
for n = {'Host Serial Setup', 'Host Serial Rx1', 'Host Serial Tx'}
  set_param([h '/' n{1}], 'Commented', 'on');
end
rx_ph = get_param([h '/Host Serial Rx1'], 'PortHandles');
for p = 2:6, set_param(rx_ph.Outport(p), 'DataLogging', 'off'); end
for gn = {'Goto omega', 'Goto adc_i', 'Goto f_echo'}
  lh = get_param([h '/' gn{1}], 'LineHandles'); delete_line(lh.Inport(1));
end
add_block('simulink/Sources/Constant', [h '/w_test'], 'Position', [400 1300 450 1320], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(0.9*2*2*pi)');
add_block('simulink/Sources/Constant', [h '/i_test'], 'Position', [400 1340 450 1360], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(2137.5638 + 2*66.3185)');
add_block('simulink/Sources/Constant', [h '/f_test'], 'Position', [400 1380 450 1400], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(400)');
add_line(h, 'w_test/1', 'Goto omega/1');
add_line(h, 'i_test/1', 'Goto adc_i/1');
add_line(h, 'f_test/1', 'Goto f_echo/1');
set_param(h, 'EnablePacing', 'off');

% T0: Manual / R14 safe default EN=1, then EN=0 across all 6 DRV8825 modes
set_param([h '/Exp Mode'], 'Value', '0'); set_param([h '/Manual EN'], 'Value', '1');
o = sim(h, 'StopTime', '1');
en0 = lastv(o.logsout, 'EN'); ls0 = lastv(o.logsout, 'lost_steps'); cur0 = lastv(o.logsout, 'Current (A)');
ok0a = (en0 == 1) && (abs(ls0) < 1e-9) && (abs(cur0 - 2.0) < 1e-3);
fprintf('V T0a Manual safe default EN=%g lost=%g current=%.4f A -> %s\n', en0, ls0, cur0, pf(ok0a));
assert(ok0a);

set_param([h '/Manual EN'], 'Value', '0');
exp_ms = [1 2 4 8 16 32]; got_ms = zeros(1,6); got_rt = zeros(1,6);
for dm = 1:6
  set_param([h '/Drive Mode'], 'Value', num2str(dm));
  o = sim(h, 'StopTime', '0.1');
  got_ms(dm) = lastv(o.logsout, 'microstep_M');
  got_rt(dm) = lastv(o.logsout, 'rpm_theory');
end
ok0b = all(got_ms == exp_ms) && all(abs(got_rt - 120./exp_ms) < 1e-4);
fprintf('V T0b DRV8825 6 modes M=%s rpm_theory=%s -> %s\n', mat2str(got_ms), mat2str(got_rt,5), pf(ok0b));
assert(ok0b);

% T1: R0 Baseline
set_param([h '/Exp Mode'], 'Value', '1');
o = sim(h, 'StopTime', '6');
ok1 = (atv(o.logsout,'EN',2) == 1) && (atv(o.logsout,'freq_cmd',2) == 0) && (atv(o.logsout,'is_steady',2) == 1) && (atv(o.logsout,'step_id',5.5) == 99);
fprintf('V T1 R0 Baseline EN(2)=%g steady(2)=%g step_id(5.5)=%g -> %s\n', atv(o.logsout,'EN',2), atv(o.logsout,'is_steady',2), atv(o.logsout,'step_id',5.5), pf(ok1));
assert(ok1);

% T2: R3 All 6 Modes Demo
set_param([h '/Exp Mode'], 'Value', '2'); set_param([h '/Manual Freq (Hz)'], 'Value', '400');
o = sim(h, 'StopTime', '38');
ms_seen = arrayfun(@(k) atv(o.logsout, 'microstep_M', 1.5 + (k-1)*6 + 2.5), 1:6);
en_rest = arrayfun(@(k) atv(o.logsout, 'EN',          1.5 + (k-1)*6 + 5.0), 1:6);
ok2 = all(ms_seen == exp_ms) && all(en_rest == 1) && (atv(o.logsout,'step_id',37.8) == 99);
fprintf('V T2 R3 All 6 Modes M=%s rest_EN=%s -> %s\n', mat2str(ms_seen), mat2str(en_rest), pf(ok2));
assert(ok2);

% T3: R4/R5 Frequency Staircase
set_param([h '/Exp Mode'], 'Value', '3'); set_param([h '/Drive Mode'], 'Value', '1'); set_param([h '/Accel Limit (Hz per s)'], 'Value', '2000');
o = sim(h, 'StopTime', '36');
tq = 1.5 + (0:7)*4 + 2.5;
fq = arrayfun(@(t) atv(o.logsout, 'freq_cmd', t), tq);
st = arrayfun(@(t) atv(o.logsout, 'is_steady', t), tq);
ok3 = all(abs(fq - (200:200:1600)) < 1e-3) && all(st == 1) && (atv(o.logsout,'EN',35) == 1) && (atv(o.logsout,'step_id',35) == 99);
fprintf('V T3 R4/R5 Staircase f=%s steady=%s end_EN=%g -> %s\n', mat2str(fq), mat2str(st), atv(o.logsout,'EN',35), pf(ok3));
assert(ok3);

% T4: R6 Pull-In Ladder + Integrator Reset Verification!
set_param([h '/Exp Mode'], 'Value', '4'); set_param([h '/Drive Mode'], 'Value', '1');
o = sim(h, 'StopTime', '10');
% Step 1 active: 1.5..4.0 s -> at t=2.5 s (1.0 s into step 1), lost_steps should be 40.0
% Rest 1: 4.0..5.5 s (EN=1) -> at t=4.8 s, lost_steps MUST reset to 0!
% Step 2 active: 5.5..8.0 s -> at t=6.5 s (1.0 s into step 2), lost_steps MUST be 40.0 again (not 140!)
ls_s1 = atv(o.logsout, 'lost_steps', 2.5);
ls_r1 = atv(o.logsout, 'lost_steps', 4.8);
ls_s2 = atv(o.logsout, 'lost_steps', 6.5);
f_s1  = atv(o.logsout, 'freq_cmd',   1.51);
f_s2  = atv(o.logsout, 'freq_cmd',   5.51);
ok4 = abs(ls_s1 - 40) < 0.2 && abs(ls_r1) < 1e-6 && abs(ls_s2 - 40) < 0.2 && abs(f_s1 - 200) < 1e-3 && abs(f_s2 - 400) < 1e-3;
fprintf('V T4 R6 Pull-In & Reset: lost(s1+1s)=%.2f rest=%.2f lost(s2+1s)=%.2f f=[%g %g] -> %s\n', ls_s1, ls_r1, ls_s2, f_s1, f_s2, pf(ok4));
assert(ok4);

% T5: R8 Linear Acceleration Ramp (0.5 s lock at 200 Hz -> ramp 200..3000 Hz at 2000 Hz/s -> 1 s hold -> EN=1)
set_param([h '/Exp Mode'], 'Value', '5'); set_param([h '/Accel Limit (Hz per s)'], 'Value', '2000'); set_param([h '/Max Freq (Hz)'], 'Value', '3000');
o = sim(h, 'StopTime', '6');
% t_boot=1.5, t_lock=0.5 (1.5..2.0 at 200 Hz), t_ramp=1.4 s (2.0..3.4), t_hold=1.0 s (3.4..4.4), EN=1 after 4.4
fr = [atv(o.logsout,'freq_cmd',1.8) atv(o.logsout,'freq_cmd',2.5) atv(o.logsout,'freq_cmd',3.0) atv(o.logsout,'freq_cmd',3.6) atv(o.logsout,'EN',4.8) lastv(o.logsout,'rpm_meas_lpf')];
ok5 = all(abs(fr(1:5) - [200 1200 2200 3000 1]) < 3) && abs(fr(6) - 108) < 1;
fprintf('V T5 R8 Accel Ramp f(1.8,2.5,3,3.6)=[%g %g %g %g] EN(4.8)=%g lpf=%.2f -> %s\n', fr(1), fr(2), fr(3), fr(4), fr(5), fr(6), pf(ok5));
assert(ok5);
close_system(h, 0);

fprintf('\n=== PART 3: analyze_stepper_labs.m End-to-End Synthetic Dataset Test ===\n');
syn_dir = fullfile(tempdir, 'stepper_syn_data');
if isfolder(syn_dir), rmdir(syn_dir, 's'); end
mkdir(syn_dir);
make_synthetic_dataset(syn_dir);
addpath(repo);
S = analyze_stepper_labs(syn_dir);

% 1) R0 baseline check
ok_r0 = S.calibration.from_r0 && abs(S.calibration.adc_i_zero - 2140.0) < 0.1 && ...
        height(S.R0) == 1 && S.R0.From_R0 == 1 && abs(S.R0.PA1_Zero_Counts - 2140.0) < 0.1;

% 2) R3 LPF summary columns check (live LPF)
r3t = S.R3;
req_r3_cols = {'Mode','Microstep_M','Theory_RPM','Meas_Mean_RPM','Trial_SD_RPM','Ripple_SD_RPM', ...
               'Current_A','LPF_Mean_RPM','LPF_Trial_SD_RPM','LPF_Ripple_SD_RPM', ...
               'Ripple_Reduction_Pct','LPF_Mean_Shift_RPM','LPF_Source','N_Trials'};
ok_r3 = all(ismember(req_r3_cols, r3t.Properties.VariableNames)) && ...
        height(r3t) == 6 && all(strcmp(r3t.LPF_Source, 'live')) && ...
        all(r3t.Ripple_Reduction_Pct > 85) && all(r3t.LPF_Mean_Shift_RPM < 0.5) && ...
        all(r3t.N_Trials == 2);

% 3) R4_R5 summary & per-trial long CSV check
r4_sum = S.R4_R5;
r4_tr  = S.R4_R5_trials;
req_r4_tr_cols = {'Drive_Mode','Mode','Microstep_M','Trial','Step_ID','Freq_Hz','Theory_RPM', ...
                  'Meas_RPM','Ripple_SD_RPM','LPF_RPM','LPF_Ripple_SD_RPM','Error_Pct','Current_A','Source_File'};
ok_r4 = height(r4_sum) == 48 && height(r4_tr) == 96 && ...
        all(ismember(req_r4_tr_cols, r4_tr.Properties.VariableNames));

% 4) R6 mixed Full + Half grouping & transient startup-lag non-stall vs true stall check
r6_sum   = S.R6.summary_table;
r6_steps = S.R6.steps_table;
r6_tr    = S.R6.trials_table;
% Full (Drive_Mode=1): pull-in must be 800 Hz (step 4 @ 800 Hz has Peak_Lost_Steps=9.2>5 but End_Lost_Steps=1.8<4 & speed=100% -> Stalled=0; step 5 @ 1000 Hz has speed<85% & End_Lost_Steps=50>=4 -> Stalled=1)
% Half (Drive_Mode=2): pull-in must be 1200 Hz (step 5 @ 1000 Hz has End_Lost_Steps=7.5>=4 but speed=100% -> Stalled=0; step 6 @ 1200 Hz has Peak_Lost_Steps=8.4>5 & End_Lost_Steps=2.1<4 -> Stalled=0; step 7 @ 1400 Hz -> Stalled=1)
m_f800  = (r6_steps.Drive_Mode == 1) & (r6_steps.Freq_Hz == 800);
m_f1000 = (r6_steps.Drive_Mode == 1) & (r6_steps.Freq_Hz == 1000);
m_h1000 = (r6_steps.Drive_Mode == 2) & (r6_steps.Freq_Hz == 1000);
m_h1200 = (r6_steps.Drive_Mode == 2) & (r6_steps.Freq_Hz == 1200);
m_h1400 = (r6_steps.Drive_Mode == 2) & (r6_steps.Freq_Hz == 1400);
ok_r6_grouping = height(r6_sum) == 2 && height(r6_tr) == 4 && ...
                 all(r6_sum.Drive_Mode == [1; 2]) && ...
                 all(abs(r6_sum.PullIn_Mean_Hz - [800; 1200]) < 1e-3);
ok_r6_stall = all(r6_steps.Peak_Lost_Steps(m_f800) > 5.0) && ...
              all(r6_steps.End_Lost_Steps(m_f800) < 4.0) && ...
              all(r6_steps.Stalled(m_f800) == 0) && ...
              all(r6_steps.Stalled(m_f1000) == 1) && ...
              all(r6_steps.End_Lost_Steps(m_h1000) >= 4.0) && ...
              all(r6_steps.Stalled(m_h1000) == 0) && ...
              all(r6_steps.Peak_Lost_Steps(m_h1200) > 5.0) && ...
              all(r6_steps.End_Lost_Steps(m_h1200) < 4.0) && ...
              all(r6_steps.Stalled(m_h1200) == 0) && ...
              all(r6_steps.Stalled(m_h1400) == 1);
ok_r6 = ok_r6_grouping && ok_r6_stall;

% 5) R8 mixed Full + Half grouping, pull-out onset backtracking, censored ceiling & per-trial long CSV check
r8t    = S.R8;
r8_tr  = S.R8_trials;
req_r8_tr_cols = {'Drive_Mode','Mode','Microstep_M','Condition','Accel_Hz_s','Trial', ...
                  'PullOut_Freq_Hz','PullOut_Speed_RPM','Stalled','Reached_Ceiling', ...
                  'Stall_Time_s','Max_Cmd_Freq_Hz','Peak_Lost_Steps','Source_File'};
r8_full = r8t(r8t.Drive_Mode == 1, :);
r8_half = r8t(r8t.Drive_Mode == 2, :);
ok_r8_full = height(r8_full) == 5 && ...
             all(abs(r8_full.MaxFreq_Mean_Hz' - [800 1200 1600 2000 2200]) < 25) && ...
             all(r8_full.N_Censored == 0);
ok_r8_half = height(r8_half) == 5 && ...
             all(abs(r8_half.MaxFreq_Mean_Hz' - [1200 3200 3600 4000 4000]) < 25) && ...
             all(r8_half.N_Censored' == [0 0 0 2 2]);
ok_r8_tr   = height(r8_tr) == 16 && ...
             all(ismember(req_r8_tr_cols, r8_tr.Properties.VariableNames)) && ...
             sum(r8_tr.Stalled == 1) == 12 && sum(r8_tr.Reached_Ceiling == 1) == 4;
ok_r8 = height(r8t) == 10 && ok_r8_full && ok_r8_half && ok_r8_tr;

% 6) Expected CSV tables, report figures, and per-mode raw figures check
figs = {'Fig1_R4_FreqVsSpeed.png', 'Fig2_R3_DriveModes_Waveforms.png', ...
        'Fig3_R6_R8_LossStep_TimeSeries.png', 'Fig3_R6_R8_LossStep_TimeSeries_M1_Full.png', ...
        'Fig3_R6_R8_LossStep_TimeSeries_M2_Half.png', 'Fig4_R8_Accel_vs_PullOut.png'};
raw_figs = {'Raw_R0_Baseline.png', 'Raw_R3_AllModes_Unfiltered.png', ...
            'Raw_R4_R5_AllModes_TimeSeries.png', 'Raw_R6_PullIn_M1_Full.png', ...
            'Raw_R6_PullIn_M2_Half.png', 'Raw_R8_Accel_M1_Full.png', ...
            'Raw_R8_Accel_M2_Half.png'};
tbls = {'R0_baseline_calibration.csv', 'R3_drive_modes_summary.csv', ...
        'R4_R5_freq_vs_speed.csv', 'R4_R5_trials.csv', ...
        'R6_pullin_steps.csv', 'R6_pullin_trials.csv', 'R6_pullin_summary.csv', ...
        'R8_accel_pullout.csv', 'R8_trials.csv'};
ok_files = all(cellfun(@(fn) isfile(fullfile(syn_dir, 'figures', fn)), figs)) && ...
           all(cellfun(@(fn) isfile(fullfile(syn_dir, 'figures_raw', fn)), raw_figs)) && ...
           all(cellfun(@(fn) isfile(fullfile(syn_dir, 'tables', fn)), tbls));

ok_t6 = ok_r0 && ok_r3 && ok_r4 && ok_r6 && ok_r8 && ok_files;
fprintf('V T6 analyze_stepper_labs: R0=%d R3_lpf=%d R4_long=%d R6_modes=[%.0f %.0f](stall=%d) R8_full=%s R8_half=%s files=%d -> %s\n', ...
  ok_r0, ok_r3, ok_r4, r6_sum.PullIn_Mean_Hz(1), r6_sum.PullIn_Mean_Hz(2), ok_r6_stall, ...
  mat2str(round(r8_full.MaxFreq_Mean_Hz')), mat2str(round(r8_half.MaxFreq_Mean_Hz')), ok_files, pf(ok_t6));
assert(ok_t6, 'T6 synthetic dataset verification failed');

fprintf('\n=== PART 4: Exp Mode 6 (R6F/R8F start from rest) ===\n');
if isfile(new_slx)
  h7 = make_harness(new_slx, 'step_h6');
  % 3 slots: jump 400 Hz | constant-acceleration ramp from rest to 1000 Hz at 8000 Hz/s | jump 2400 Hz
  % Manual Freq is set to 100 on purpose: mode 6 must ignore it (ramp starts at sqrt(a/2) = 63.25 Hz)
  set_param([h7 '/Exp Mode'], 'Value', '6'); set_param([h7 '/Drive Mode'], 'Value', '1');
  set_param([h7 '/Manual Freq (Hz)'], 'Value', '100');
  set_param([h7 '/Slot Freq List (Hz)'],        'Value', mat2str([400 1000 2400 zeros(1, 61)]));
  set_param([h7 '/Slot Accel List (Hz per s)'], 'Value', mat2str([0 8000 0 zeros(1, 61)]));
  o = sim(h7, 'StopTime', '18');
  % slot 1: rest 1.5-3.5, hold 3.5-4.0, on 4.0-6.5 | slot 2: rest 6.5-8.5, hold 8.5-9.0,
  % ramp 9.0-9.125 (f = max(63.25, 8000 t)), on to 11.625 | slot 3: rest -13.625, hold -14.125, on -16.625 | done
  chk = {
    'EN',          2.5,   1;    'freq_cmd',    2.5,    0;    'step_id',  2.5,  0;   'lost_steps', 3.0, 0;
    'EN',          3.8,   0;    'freq_cmd',    3.8,    0;    'step_id',  3.8,  1;   'target_freq', 3.8, 400;
    'freq_cmd',    4.05,  400;  'is_steady',   4.5,    0;    'is_steady', 5.0, 1;   'is_steady', 6.45, 0;
    'EN',          7.0,   1;    'freq_cmd',    8.8,    0;    'EN',       8.8,  0;   'step_id',  8.8,  2;
    'freq_cmd',    9.0012, 63.25; 'freq_cmd',   9.0055, 63.25; 'freq_cmd',  9.0505, 400; 'freq_cmd', 9.1205, 960;
    'target_freq', 9.05,   1000; 'accel_hz_s', 9.05, 8000; 'freq_cmd', 9.2, 1000;    'freq_cmd', 10.0, 1000;
    'is_steady',   9.9,   0;    'is_steady',   9.93,   1;    'EN',       11.6, 0;    'EN',       11.65, 1;
    'is_steady',   10.0,  1;    'EN',          12.5,   1;    'freq_cmd', 15.0, 2400; 'step_id', 15.0, 3;
    'step_id',     17.0,  99;   'EN',          17.0,   1;    'freq_cmd', 17.0, 0};
  got7 = cellfun(@(n, t) atv(o.logsout, n, t), chk(:,1), chk(:,2));
  want7 = cell2mat(chk(:,3));
  ok7 = all(abs(got7 - want7) < 1.0);
  for r = find(abs(got7 - want7) >= 1.0)'
    fprintf('    T7 mismatch: %s(%.4g s) = %g, expected %g\n', chk{r,1}, chk{r,2}, got7(r), want7(r));
  end
  fprintf('V T7 Mode 6 slot timeline (%d checks: rest EN=1, hold EN=0 at 0 Hz, jump, ramp from rest at 8 kHz/s, done) -> %s\n', numel(want7), pf(ok7));
  close_system(h7, 0);
  assert(ok7, 'T7 mode 6 timeline check failed');
else
  fprintf('SKIP T7: %s not built yet (build_stepper_suite(out_root, {''R6F_R8F_StartFromRest''}))\n', new_slx);
end

syn8 = fullfile(tempdir, 'stepper_syn_r6f_r8f');
if isfolder(syn8), rmdir(syn8, 's'); end
mkdir(syn8);
make_synthetic_r6f_r8f(syn8);
S8 = analyze_stepper_labs(syn8);
s6 = S8.R6F.summary_table; p6 = S8.R6F.passrate_table; t6 = S8.R6F.slots_table;
s8 = S8.R8F.summary_table;
% 20 good slots + 5 from the echo-0 trial (left out); the _ECHOFAIL copy must be skipped entirely
ok8_valid = height(t6) == 25 && sum(t6.Valid) == 20 && all(p6.N_Trials == 2) && all(p6.N_Invalid(p6.Drive_Mode == 1) == 1);
ok8_r6f = ok8_valid && height(p6) == 10 && ...
  isequal(s6.F_AllPass_Hz', [400 800]) && all(abs(s6.F50_Hz' - [600 1200]) < 1e-6) && ...
  s6.F_NonePass_Hz(1) == 800 && isnan(s6.F_NonePass_Hz(2)) && ...
  isequal(s6.N_Rises_Beyond_Noise', [0 0]) && isequal(s6.Max_Rise', [0 0.5]) && s6.Max_Rise_At_Hz(2) == 2000 && ...
  strcmp(s6.Fit_Note{1}, 'separated') && startsWith(s6.Fit_Note{2}, 'ok') && ...
  s6.F50_Fit_Hz(2) > 1200 && s6.F50_Fit_Hz(2) < 2000 && s6.F50_Fit_CI_Lo_Hz(2) < s6.F50_Fit_Hz(2) && ...
  contains(s6.Notes{2}, 'passes at the highest f') && ...
  all(abs(s6.A_Eq_At_F50_FullStep_Hz_s' - 90000) < 1e-6);
ok8_r8f = height(S8.R8F.slots_table) == 16 && height(s8) == 2 && ...
  isequal(s8.A_AllPass_Hz_s', [16000 4000]) && all(abs(s8.A50_Hz_s' - [32000 8000]) < 1e-6) && ...
  all(s8.Jump_Pass_Rate == 0) && all(strcmp(s8.Fit_Note, 'separated'));
% Logistic fit sanity on a known curve: p = 1/(1+exp((x-500)/60)), n = 400 per point -> x50 close to 500
xs = 300:50:700; ns = 400 * ones(size(xs)); ks = round(ns ./ (1 + exp((xs - 500) / 60)));
fit_s = stepper_logit_fit(xs, ks, ns); fit_chk = fit_s.x50;
% Sharp transition on a 20 Hz grid (9/10 -> 1/10 between 600 and 620 Hz) must still fit (no slope cap)
fit_sharp = stepper_logit_fit(560:20:660, [10 10 9 1 0 0], 10 * ones(1, 6));
% Fit whose 50 % point lies above the tested range must be flagged as extrapolated
fit_extra = stepper_logit_fit(1000:200:2400, [10 10 9 9 8 8 7 6], 10 * ones(1, 8));
ok8_fit = abs(fit_chk - 500) < 5 && startsWith(fit_s.note, 'ok') && ...
  abs(fit_sharp.x50 - 610) < 5 && startsWith(fit_sharp.note, 'ok') && ...
  contains(fit_extra.note, 'extrapolated') && fit_extra.x50 > 2400;
% slot_echo_check: slot 2 has the same 1000 Hz target as slot 1 and the echo stays frozen at 1000
% (never back to 0 in its hold) -> slot 2 invalid; slot 1 valid
te = (0:0.001:10)'; sid_e = zeros(size(te)); fc_e = zeros(size(te)); st_e = zeros(size(te));
sid_e(te >= 1 & te < 4) = 1; fc_e(te >= 1.5 & te < 4) = 1000; st_e(te >= 2.3 & te < 3.9) = 1;
sid_e(te >= 6 & te < 9) = 2; fc_e(te >= 6.5 & te < 9) = 1000; st_e(te >= 7.3 & te < 8.9) = 1;
fe_e = fc_e; fe_e(te >= 4) = 1000;                       % echo frozen at 1000 Hz from 4 s on
v_e = slot_echo_check(te, sid_e, st_e, fe_e, [1000 1000], fc_e);
ok8_fit = ok8_fit && isequal(v_e, [true false]);
% Ramp timing: 800 Hz at 128k Hz/s (6.25 ms) reaching the board on schedule / squashed into one
% frame (seen over the Pi on 27 Nov, SmokeTest_Pi_3) / stretched to 66 ms (SmokeTest_Pi_6)
tr_ = (0:0.001:6)'; sid_r = zeros(size(tr_)); st_r = zeros(size(tr_)); fc_r = zeros(size(tr_));
sid_r(tr_ >= 1 & tr_ < 5) = 1; st_r(tr_ >= 2.5 & tr_ < 4.9) = 1;
go = tr_ >= 1.5 & tr_ < 5; fc_r(go) = min(800, max(sqrt(128000 / 2), 128000 * (tr_(go) - 1.5)));
fe_sq = zeros(size(tr_)); fe_sq(go) = 800;
fe_st = zeros(size(tr_)); fe_st(go) = 256; fe_st(tr_ >= 1.566 & tr_ < 5) = 800;
[v_on, ~, ~, r_on, ms_on] = slot_echo_check(tr_, sid_r, st_r, fc_r, 800, fc_r, 128000);
[v_sq, ~, ~, r_sq, ~, e_sq] = slot_echo_check(tr_, sid_r, st_r, fe_sq, 800, fc_r, 128000);
[v_st, ~, ~, r_st, ms_st] = slot_echo_check(tr_, sid_r, st_r, fe_st, 800, fc_r, 128000);
ok_ramp = v_on && r_on && abs(ms_on - 6.25) < 2 && ~v_sq && ~r_sq && e_sq && ~v_st && ~r_st && abs(ms_st - 66) < 1;
% Pause then burst with the right total time (Pi, 27 Nov, 4k ramp): the echo follows a 4000 Hz/s ramp
% to 180 Hz, holds 180 Hz for 131 ms, then climbs at 32k Hz/s and reaches 800 Hz at about 195 ms
fc4 = zeros(size(tr_)); fc4(go) = min(800, max(sqrt(4000 / 2), 4000 * (tr_(go) - 1.5)));
st4 = zeros(size(tr_)); st4(tr_ >= 2.5 & tr_ < 4.1) = 1;
fe4 = fc4; tg = tr_ - 1.5;
fe4(go & tg >= 0.045 & tg < 0.176) = 180;
mb = go & tg >= 0.176; fe4(mb) = min(800, 180 + 32000 * (tg(mb) - 0.176));
[~, ~, ~, r_on4] = slot_echo_check(tr_, sid_r, st4, fc4, 800, fc4, 4000);
[~, ~, ~, r_pb, ms_pb] = slot_echo_check(tr_, sid_r, st4, fe4, 800, fc4, 4000);
ok_ramp = ok_ramp && r_on4 && ~r_pb && abs(ms_pb - 200) < 25;   % total time looks fine, shape must fail
% Encoder sign flip (run_stepper_labs 'EncoderSign'): only 'Motor Angular Velocity' is negated
ds_e = Simulink.SimulationData.Dataset;
ds_e = add_sig(ds_e, 'Motor Angular Velocity', single([1; -2; 3]), (0:2)');
ds_e = add_sig(ds_e, 'rpm_meas', [10; 20; 30], (0:2)');
ds_f = apply_encoder_sign(ds_e, -1);
ok_sign = isequal(ds_f.get('Motor Angular Velocity').Values.Data, single([-1; 2; -3])) && ...
  isequal(ds_f.get('rpm_meas').Values.Data, [10; 20; 30]) && ...
  isequal(apply_encoder_sign(ds_e, 1).get('Motor Angular Velocity').Values.Data, single([1; -2; 3]));
ok_ramp = ok_ramp && ok_sign;
ok8_fit = ok8_fit && ok_ramp;
ok8_files = all(cellfun(@(fn) isfile(fullfile(syn8, 'tables', fn)), ...
  {'R6F_jump_slots.csv', 'R6F_jump_passrate.csv', 'R6F_jump_summary.csv', ...
   'R8F_target_slots.csv', 'R8F_passrate.csv', 'R8F_summary.csv'})) && ...
  isfile(fullfile(syn8, 'figures', 'Fig7_R6F_Jump_PassRate.png')) && ...
  isfile(fullfile(syn8, 'figures', 'Fig8_R8F_PassRate_vs_Accel.png'));
ok8 = ok8_r6f && ok8_r8f && ok8_files && ok8_fit;
fprintf(['V T8 R6F/R8F analysis: valid=%d (25 slots, 20 kept, ECHOFAIL skipped) F_allpass=%s F50=%s fit=[%s %.0f] ' ...
  'A_allpass=%s A50=%s fit_check=%.1f sharp=%.1f extra=%d echo_stale=%s ramp_timing=%d files=%d -> %s\n'], ok8_valid, ...
  mat2str(s6.F_AllPass_Hz'), mat2str(s6.F50_Hz'), s6.Fit_Note{1}, s6.F50_Fit_Hz(2), ...
  mat2str(s8.A_AllPass_Hz_s'), mat2str(round(s8.A50_Hz_s')), fit_chk, fit_sharp.x50, contains(fit_extra.note, 'extrapolated'), ...
  mat2str(v_e), ok_ramp, ok8_files, pf(ok8));
assert(ok8, 'T8 R6F/R8F synthetic analysis failed');
fprintf('ALL SUITE VERIFICATIONS PASSED\n');
end

function h = make_harness(src_slx, h)
% Copy a model, comment out the serial blocks and feed constant omega / current / f_echo.
hd = fullfile(tempdir, 'stepper_harness');
if ~isfolder(hd), mkdir(hd); end
hfile = fullfile(hd, [h '.slx']);
copyfile(src_slx, hfile);
load_system(hfile);
set_param(h, 'StopFcn', '');
for n = {'Host Serial Setup', 'Host Serial Rx1', 'Host Serial Tx'}
  set_param([h '/' n{1}], 'Commented', 'on');
end
rx_ph = get_param([h '/Host Serial Rx1'], 'PortHandles');
for p = 2:6, set_param(rx_ph.Outport(p), 'DataLogging', 'off'); end
for gn = {'Goto omega', 'Goto adc_i', 'Goto f_echo'}
  lh = get_param([h '/' gn{1}], 'LineHandles'); delete_line(lh.Inport(1));
end
add_block('simulink/Sources/Constant', [h '/w_test'], 'Position', [400 1300 450 1320], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(0.9*2*2*pi)');
add_block('simulink/Sources/Constant', [h '/i_test'], 'Position', [400 1340 450 1360], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(2137.5638 + 2*66.3185)');
add_block('simulink/Sources/Constant', [h '/f_test'], 'Position', [400 1380 450 1400], 'OutDataTypeStr', 'single', 'SampleTime', '0.001', 'Value', 'single(400)');
add_line(h, 'w_test/1', 'Goto omega/1');
add_line(h, 'i_test/1', 'Goto adc_i/1');
add_line(h, 'f_test/1', 'Goto f_echo/1');
set_param(h, 'EnablePacing', 'off');
end

function make_synthetic_r6f_r8f(d)
% R6F: Full and Half, 2 trials, jump list (full-step Hz) 200..1000. Trial 1 stalls from 600, trial 2 from 800.
% Half trial 2 also passes again at 1000 (a pass above a fail) to test the non-monotonic count.
% Expected: F_AllPass = [400 800], F50 = [600 1200], F_NonePass = [800 NaN],
% N_Rises_Beyond_Noise = [0 0] (the Half rise of 0.5 at 2000 Hz is within 2 SE at n = 2), Max_Rise = [0 0.5].
jump_full = [200 400 600 800 1000];
for dm = [1 2]
  M = 2 ^ (dm - 1);
  for tr = 1:2
    rs = RandStream('mt19937ar', 'Seed', 1000 * dm + tr);
    f  = jump_full(randperm(rs, numel(jump_full))) * M;
    stall = @(f_k, a_k) (tr == 1 && f_k / M >= 600) || ...
                        (tr == 2 && f_k / M >= 800 && ~(dm == 2 && f_k / M == 1000));
    save_slot_run(d, sprintf('R6F_jump_M%d_T%d.mat', dm, tr), 'R6F', dm, tr, f, zeros(size(f)), 100 * M, stall);
  end
end
% Full trial 3: board echoes 0 for every command (the 'press Reset B2' fault) -> every slot invalid
save_slot_run(d, 'R6F_jump_M1_T3.mat', 'R6F', 1, 3, jump_full, zeros(size(jump_full)), 100, @(f_k, a_k) false, true);
% A failed run saved by the runner as *_ECHOFAIL.mat next to its rerun: the analysis must skip it
copyfile(fullfile(d, 'R6F_jump_M1_T1.mat'), fullfile(d, 'R6F_jump_M1_T1_ECHOFAIL.mat'));
% R8F: Full, 2 trials, targets 800/1000 Hz, ramps 4k/16k/64k Hz/s + jump.
% 800 Hz stalls at >= 64k and on the jump; 1000 Hz stalls at >= 16k and on the jump.
% Expected: A_AllPass = [16000 4000], A50 = [32000 8000] (log midpoints), Jump_Pass_Rate = 0.
[TT, AA] = meshgrid([800 1000], [4000 16000 64000 0]);
for tr = 1:2
  rs = RandStream('mt19937ar', 'Seed', 1000 + tr);
  o  = randperm(rs, numel(TT));
  f  = TT(o); a = AA(o);
  stall = @(f_k, a_k) a_k == 0 || (f_k == 800 && a_k >= 64000) || (f_k == 1000 && a_k >= 16000);
  save_slot_run(d, sprintf('R8F_target_M1_T%d.mat', tr), 'R8F', 1, tr, f(:)', a(:)', 100, stall);
end
end

function save_slot_run(d, fname, lab, dm, tr, slot_f, slot_a, ~, stall_fn, echo_zero)
% Synthetic run that follows scheduler case 6 timing exactly (dt = 0.01 s): ramps are
% constant-acceleration starts from rest, f = max(sqrt(a/2), a*t). echo_zero = true makes the
% board echo 0 (theory and lost steps then read 0, as on the real fault).
if nargin < 10, echo_zero = false; end
M  = 2 ^ (dm - 1);
dt = 0.01;
t_ramp = zeros(size(slot_f));
r = slot_a > 0;
t_ramp(r) = slot_f(r) ./ slot_a(r);
t_end = 1.5 + sum(5.0 + t_ramp) + 1.0;
t = (0:dt:t_end)';
f_cmd = zeros(size(t)); f_targ = zeros(size(t)); sid = zeros(size(t)); stdy = zeros(size(t));
rm = zeros(size(t)); ls = zeros(size(t));
t0 = 1.5;
for k = 1:numel(slot_f)
  t_hold = t0 + 2.0; t_go = t_hold + 0.5; t_fin = t_go + t_ramp(k) + 2.5;
  act = t >= t_hold & t < t_fin;
  on  = t >= t_go & t < t_fin;
  sid(act) = k; f_targ(act) = slot_f(k);
  if slot_a(k) > 0
    f_cmd(on) = min(slot_f(k), max(sqrt(slot_a(k) / 2), slot_a(k) * (t(on) - t_go)));
  else
    f_cmd(on) = slot_f(k);
  end
  stdy(t >= t_go + t_ramp(k) + 0.8 & t <= t_go + t_ramp(k) + 2.4) = 1;
  rt_k = f_cmd(on) * 60 / (M * 200);
  if stall_fn(slot_f(k), slot_a(k))
    rm(on) = 0.1 * rt_k; ls(on) = 50;
  else
    rm(on) = rt_k; ls(on) = 1;
  end
  t0 = t_fin;
end
f_echo = f_cmd;
if echo_zero
  f_echo = zeros(size(t)); rm = zeros(size(t)); ls = zeros(size(t));
end
rt = f_echo * 60 / (M * 200);
meta = struct('lab', lab, 'drive_mode', dm, 'accel', 0, 'trial', tr, 'steps_per_rev', 200, ...
  'slot_freq', slot_f, 'slot_accel', slot_a, 'manual_freq', 0);
save_run(d, fname, meta, t, f_cmd, f_targ, M * ones(size(t)), stdy, sid, rt, rm, ls, 2140 * ones(size(t)), 100 * ones(size(t)), [], f_echo);
end

function make_synthetic_dataset(d)
% Create synthetic logsout files with known exact answers to test analyze_stepper_labs.m
% R0
t = (0:0.01:6)';
save_run(d, 'R0_baseline.mat', struct('lab','R0','drive_mode',1,'accel',0,'trial',1,'steps_per_rev',200), ...
  t, zeros(size(t)), zeros(size(t)), ones(size(t)), double(t>=0.5 & t<=5.0), double(t<=5.0) + 99*double(t>5.0), ...
  zeros(size(t)), zeros(size(t)), zeros(size(t)), 2140*ones(size(t)), 100*ones(size(t)));

% R3 (2 trials with 100 Hz ripple + live 10 Hz 2nd-order Butterworth LPF at dt = 0.002 s)
dt3 = 0.002;
t = (0:dt3:38)';
ms_tbl = [1 2 4 8 16 32];
f_cmd = zeros(size(t)); sid = zeros(size(t)); stdy = zeros(size(t)); ms = ones(size(t));
for k = 1:6
  m = (t >= 1.5+(k-1)*6) & (t < 1.5+(k-1)*6+4);
  f_cmd(m) = 400; sid(m) = k; ms(m) = ms_tbl(k);
  stdy(t >= 2.7+(k-1)*6 & t <= 5.4+(k-1)*6) = 1;
end
rt = f_cmd .* 60 ./ (ms .* 200);
K = tan(pi * 10.0 * dt3);
norm_d = 1 + sqrt(2) * K + K^2;
b_lpf = [K^2, 2*K^2, K^2] / norm_d;
a_lpf = [1, 2*(K^2 - 1)/norm_d, (1 - sqrt(2)*K + K^2)/norm_d];
for tr = 1:2
  rip = min(10.0, 0.8 * rt) .* sin(2 * pi * 100 * t) .* double(sid > 0);
  rm  = rt * (0.995 + 0.002 * (tr - 1)) + rip;
  rl  = filter(b_lpf, a_lpf, rm);
  save_run(d, sprintf('R3_allmodes_T%d.mat', tr), ...
    struct('lab','R3','drive_mode',1,'accel',2000,'trial',tr,'steps_per_rev',200), ...
    t, f_cmd, f_cmd, ms, stdy, sid, rt, rm, zeros(size(t)), ...
    2140 + 66.3185*0.8*double(sid>0), 100*ones(size(t)), rl);
end

% R4_R5 (6 modes x 2 trials)
freqs = 200:200:1600;
t = (0:0.05:36)';
for dm = 1:6
  M = ms_tbl(dm);
  for tr = 1:2
    f_cmd = zeros(size(t)); sid = zeros(size(t)); stdy = zeros(size(t));
    for k = 1:8
      m = (t >= 1.5+(k-1)*4) & (t < 1.5+k*4);
      f_cmd(m) = freqs(k); sid(m) = k;
      stdy(t >= 3.0+(k-1)*4 & t <= 5.4+(k-1)*4) = 1;
    end
    rt = f_cmd * 60 / (M * 200);
    rm = rt * (0.99 + 0.005*tr);
    save_run(d, sprintf('R4R5_M%d_T%d.mat',dm,tr), struct('lab','R4_R5','drive_mode',dm,'accel',2000,'trial',tr,'steps_per_rev',200), ...
      t, f_cmd, f_cmd, M*ones(size(t)), stdy, sid, rt, rm, zeros(size(t)), 2140 + 66.3185*0.9*double(sid>0), 100*ones(size(t)));
  end
end

% R6: Mixed Full (dm=1, pull-in = 800 Hz) + Half (dm=2, pull-in = 1200 Hz), 2 trials each
freqs6 = [200 400 600 800 1000 1200 1400 1600 2000 2400];
t = (0:0.05:44)';
for dm = [1 2]
  M = ms_tbl(dm);
  if dm == 1
    pullin_lim = 800;
    tag = 'Full';
  else
    pullin_lim = 1200;
    tag = 'Half';
  end
  for tr = 1:2
    f_cmd = zeros(size(t)); sid = zeros(size(t)); stdy = zeros(size(t)); ls = zeros(size(t)); rm = zeros(size(t));
    for k = 1:numel(freqs6)
      t0 = 1.5 + (k - 1) * 4;
      m  = (t >= t0) & (t < t0 + 2.5);
      m_tr = (t >= t0) & (t < t0 + 0.7);
      m_st = (t >= t0 + 0.7) & (t < t0 + 2.5);
      f_cmd(m) = freqs6(k); sid(m) = k;
      stdy(t >= t0 + 0.8 & t <= t0 + 2.4) = 1;
      rt_step = freqs6(k) * 60 / (M * 200);
      if freqs6(k) < pullin_lim
        rm(m) = rt_step;
        if dm == 2 && freqs6(k) == 1000
          % Mimic Half 1000 Hz startup slip that stays integrated >= 4 while steady speed == 100% theory
          ls(m) = 7.5;
        else
          ls(m) = 1.5;
        end
      elseif freqs6(k) == pullin_lim
        % Transient startup-lag non-stall test: peak lost steps > 5 during startup, < 4 at end of step, speed == 100% theory
        rm(m) = rt_step;
        ls(m_tr) = 9.2;
        ls(m_st) = 1.8;
      else
        % True stall: speed < 85% theory AND end-of-step lost steps >= 4
        rm(m) = 0.15 * rt_step;
        ls(m) = 50;
      end
    end
    rt = f_cmd * 60 / (M * 200);
    save_run(d, sprintf('R6_pullin_M%d_%s_T%d.mat', dm, tag, tr), ...
      struct('lab','R6','drive_mode',dm,'accel',0,'trial',tr,'steps_per_rev',200), ...
      t, f_cmd, f_cmd, M*ones(size(t)), stdy, sid, rt, rm, ls, 2140*ones(size(t)), 100*ones(size(t)));
  end
end

% R8: Mixed Full (dm=1, pull-out: 4000->1200, 2000->1600, 1000->2000, 500->2200)
% and Half (dm=2, pull-out: 4000->3200, 2000->3600, 1000->censored@4000, 500->censored@4000)
acc_list   = [4000 2000 1000 500];
crit_full  = [1200 1600 2000 2200];
crit_half  = [3200 3600 Inf  Inf];
for dm = [1 2]
  M = ms_tbl(dm);
  if dm == 1
    f_ceil = 3000;
    crit_list = crit_full;
    tag = 'Full';
  else
    f_ceil = 4000;
    crit_list = crit_half;
    tag = 'Half';
  end
  for ia = 1:numel(acc_list)
    ac = acc_list(ia); fc_true = crit_list(ia);
    t_end = ceil(1.5 + f_ceil / ac + 2.5);
    t = (0:0.01:t_end)';
    for tr = 1:2
      t_in = t - 1.5;
      act = (t_in >= 0) & (t_in < f_ceil / ac + 1.0);
      f_cmd = zeros(size(t)); f_cmd(act) = min(f_ceil, ac * t_in(act));
      sid = double(act); stdy = double(t_in >= 0.25 & t_in <= f_ceil / ac + 0.95);
      rt = f_cmd * 60 / (M * 200);
      stalled = act & (f_cmd >= fc_true);
      rm = rt; rm(stalled) = 0.2 * rt(stalled);
      ls = zeros(size(t)); ls(stalled) = 20;
      save_run(d, sprintf('R8_accel%d_M%d_%s_T%d.mat', ac, dm, tag, tr), ...
        struct('lab','R8','drive_mode',dm,'accel',ac,'trial',tr,'steps_per_rev',200), ...
        t, f_cmd, f_cmd, M*ones(size(t)), stdy, sid, rt, rm, ls, 2140*ones(size(t)), 100*ones(size(t)));
    end
  end
end
end

function save_run(d, fname, meta, t, f_cmd, f_targ, ms, stdy, sid, rt, rm, ls, pa1, pa0, rl, f_echo)
ds = Simulink.SimulationData.Dataset;
ds = add_sig(ds, 'freq_cmd', f_cmd, t);
ds = add_sig(ds, 'target_freq', f_targ, t);
ds = add_sig(ds, 'microstep_M', ms, t);
ds = add_sig(ds, 'is_steady', stdy, t);
ds = add_sig(ds, 'step_id', sid, t);
ds = add_sig(ds, 'rpm_theory', rt, t);
ds = add_sig(ds, 'rpm_meas', rm, t);
if nargin >= 15 && ~isempty(rl)
  ds = add_sig(ds, 'rpm_meas_lpf', rl, t);
end
ds = add_sig(ds, 'lost_steps', ls, t);
ds = add_sig(ds, 'Motor Angular Velocity', rm * 2 * pi / 60, t);
if nargin < 16 || isempty(f_echo), f_echo = f_cmd; end
ds = add_sig(ds, 'Stepper Frequency (echo)', f_echo, t);
ds = add_sig(ds, 'Current (PA1)', pa1, t);
ds = add_sig(ds, 'Load Cell (PA0)', pa0, t);
logsout = ds;
save(fullfile(d, fname), 'logsout', 'meta');
end

function ds = add_sig(ds, name, vals, t)
sig = Simulink.SimulationData.Signal;
sig.Name = name;
sig.Values = timeseries(vals, t);
ds = ds.addElement(sig, name);
end

function v = atv(lo, name, t)
ts = lo.get(name).Values;
v = interp1(double(ts.Time(:)), double(squeeze(ts.Data)), t, 'previous', 'extrap');
end

function v = lastv(lo, name)
d = double(squeeze(lo.get(name).Values.Data)); v = d(end);
end

function s = pf(ok)
if ok, s = 'PASS'; else, s = 'FAIL'; end
end

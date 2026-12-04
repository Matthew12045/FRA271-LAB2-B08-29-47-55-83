function R = lab22_startfromrest_report(out_dir)
% LAB22_STARTFROMREST_REPORT  Report figures and numbers for the 27 Nov 2026 start-from-rest runs.
%
%   lab22_startfromrest_report()          % writes into stepper_data/report_b08
%   lab22_startfromrest_report(out_dir)   % figures -> out_dir/figures, numbers -> out_dir/lab22_startfromrest.json
%
% Inputs (already analyzed by analyze_stepper_labs): the R6F jump runs and the R8F fixed-speed
% ramp runs, their tables and raw 1 kHz CSVs. Every number the report text quotes for these two
% experiments is in the JSON; the figures use Scripts/lab_style.m (report look).
% The y axes are the three views the user chose on 27 Nov: shaft speed reached (RPM), steps lost
% (% of steps sent) and the map of target speed against acceleration.
%
% Figures
%   Fig_S3_R6F_Jump_FullVsHalf.png       jump from rest: speed reached and steps lost against the speed jumped to
%   Fig_S8_AppB_StartFromRest_TimeSeries.png  one start in time: command sent, shaft speed, lost steps (appendix)
%   Fig_S5_R8F_ThreeViews_Full.png       fixed speed, Full step: three views against acceleration
%   Fig_S7_AppB_R8F_ThreeViews_Half.png  the same three views for Half step (appendix)

repo = fileparts(fileparts(mfilename('fullpath')));
addpath(repo); addpath(fullfile(fileparts(repo), 'Scripts'));
if nargin < 1 || isempty(out_dir), out_dir = fullfile(repo, 'stepper_data', 'report_b08'); end
fig_dir = fullfile(out_dir, 'figures');
if ~isfolder(fig_dir), mkdir(fig_dir); end
d6 = fullfile(repo, 'stepper_data', '2026-11-27_StartFromRest_R6F_Pi');
d8 = fullfile(repo, 'stepper_data', '2026-11-27_StartFromRest_R8F_USB');
dOld = fullfile(repo, 'stepper_data', 'final_5trials');
st = lab_style(); P = st.P;
dt = 1e-3; spr = 200;
b_lpf = [0.000944691843840 0.001889383687680 0.000944691843840];   % 10 Hz 2nd-order Butterworth, Ts = 1 ms
a_lpf = [1 -1.911197067426073 0.914975834801434];
mode_key = {'full', 'half'}; mode_name = {'Full step', 'Half step'};

%% ---- R8F: per-trial table (both modes) and the example traces
T = readtable(fullfile(d8, 'tables', 'R8F_target_slots.csv'));
n_slots8 = height(T); n_valid8 = sum(T.Valid > 0.5);
T = T(T.Valid > 0.5, :);
T.Cmd_Steps = nan(height(T), 1); T.Signed_RPM = nan(height(T), 1);
T.Ramp_Err_ms = nan(height(T), 1);   % echo ramp time (first nonzero echo to the echo at the target) minus f/a
f_ex = max(T.Target_Hz(T.Drive_Mode == 1));
pick = @(a, stalled) find(T.Drive_Mode == 1 & T.Target_Hz == f_ex & T.Accel_Hz_s == a & T.Stalled == stalled, 1);
a_fin = unique(T.Accel_Hz_s(T.Drive_Mode == 1 & isfinite(T.Accel_Hz_s)))';
a_slow = a_fin(find(arrayfun(@(a) ~isempty(pick(a, 0)) && a >= 16000, a_fin), 1));
ex_rows = [pick(a_slow, 0), pick(max(a_fin), 1), pick(Inf, 1)];
ex = struct('t', {}, 'f', {}, 'w', {}, 'lost', {}, 'file', {}, 'slot', {});
files = unique(T.Source_File);
sgn_file = zeros(numel(files), 1);
for i = 1:numel(files)
    C = read_raw(fullfile(d8, 'raw_csv', strrep(files{i}, '.mat', '.csv')), dt);
    idx = (1:height(C))';
    rows = find(strcmp(T.Source_File, files{i}))';
    w_lpf = [];
    for r = rows
        m = C.step_id == T.Slot(r); ms = m & C.is_steady > 0.5;
        T.Cmd_Steps(r)  = sum(C.f_echo_hz(m & idx <= find(ms, 1, 'last'))) * dt / T.Microstep_M(r);
        T.Signed_RPM(r) = mean(C.omega_rad_s(ms & C.fresh)) * 60 / (2 * pi);
        if isfinite(T.Accel_Hz_s(r))
            t_first = C.time_s(find(m & C.f_echo_hz > 0, 1)); t_tgt = C.time_s(find(m & C.f_echo_hz >= T.Target_Hz(r) - 0.5, 1));
            T.Ramp_Err_ms(r) = 1000 * (t_tgt - t_first) - 1000 * T.Target_Hz(r) / T.Accel_Hz_s(r);
        end
        j = find(ex_rows == r);
        if ~isempty(j)
            if isempty(w_lpf), w_lpf = filter(b_lpf, a_lpf, C.omega_rad_s); end
            t0 = C.time_s(find(m & C.f_echo_hz > 0, 1));
            w = m & C.time_s >= t0 - 0.010 & C.time_s <= t0 + 0.150;
            ex(j).t = 1000 * (C.time_s(w) - t0);
            ex(j).f = C.f_echo_hz(w) / T.Microstep_M(r);
            ex(j).w = w_lpf(w);
            ex(j).lost = C.lost_steps_full(w);
            ex(j).file = files{i}; ex(j).slot = T.Slot(r);
        end
    end
    sgn_file(i) = sign(median(T.Signed_RPM(rows(T.Stalled(rows) < 0.5))));
end
assert(all(sgn_file == sgn_file(1)), 'The encoder sign differs between runs.');
sgn = sgn_file(1);                                   % raw encoder sign of forward rotation on this rig
T.Signed_RPM = sgn * T.Signed_RPM;
T.Lost_Pct = min(100, max(0, 100 * T.End_Lost_Steps ./ T.Cmd_Steps));
jump = isinf(T.Accel_Hz_s);
T.X = T.Accel_FullStep_Hz_s; T.X(jump) = T.Target_Hz(jump) ./ T.Microstep_M(jump) / dt;   % jump: a = f / dt

%% ---- R6F: per-run table (both modes)
T6all = readtable(fullfile(d6, 'tables', 'R6F_jump_slots.csv'));
T6 = T6all(T6all.Valid > 0.5, :);
T6.Cmd_Steps = nan(height(T6), 1); T6.Signed_RPM = nan(height(T6), 1); T6.Fresh_Pct = nan(height(T6), 1);
files6 = unique(T6.Source_File);
for i = 1:numel(files6)
    C = read_raw(fullfile(d6, 'raw_csv', strrep(files6{i}, '.mat', '.csv')), dt);
    idx = (1:height(C))';
    rows = find(strcmp(T6.Source_File, files6{i}))';
    for r = rows
        m = C.step_id == T6.Slot(r); ms = m & C.is_steady > 0.5;
        T6.Cmd_Steps(r)  = sum(C.f_echo_hz(m & idx <= find(ms, 1, 'last'))) * dt / T6.Microstep_M(r);
        T6.Signed_RPM(r) = mean(C.omega_rad_s(ms & C.fresh)) * 60 / (2 * pi);
        T6.Fresh_Pct(r) = 100 * mean(C.fresh(ms));
    end
    assert(sign(median(T6.Signed_RPM(rows(T6.Stalled(rows) < 0.5)))) == sgn, 'The encoder sign differs in %s.', files6{i});
end
T6.Signed_RPM = sgn * T6.Signed_RPM;
T6.Lost_Pct = min(100, max(0, 100 * T6.End_Lost_Steps ./ T6.Cmd_Steps));

P8 = readtable(fullfile(d8, 'tables', 'R8F_passrate.csv'));
P6 = readtable(fullfile(d6, 'tables', 'R6F_jump_passrate.csv'));
S6 = readtable(fullfile(d6, 'tables', 'R6F_jump_summary.csv'));
P6v = P6(P6.N_Trials > 0, :);

%% ---- numbers
R = struct();
R.meta = struct('made', char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm')), 'dt_s', dt, 'steps_per_rev', spr, ...
    'r6f_dir', d6, 'r8f_dir', d8, 'encoder_sign_raw', sgn, ...
    'lpf', '2nd-order 10 Hz Butterworth, Ts = 1 ms (model block LPF 10Hz (2nd-order)), causal, on the signed speed');
fits = cell(1, 2);
for dm = 1:2
    Q = sortrows(P6v(P6v.Drive_Mode == dm, :), 'Freq_Hz'); s = S6(S6.Drive_Mode == dm, :); M = s.Microstep_M;
    fit = stepper_logit_fit(Q.Freq_Hz, Q.N_Pass, Q.N_Trials); fits{dm} = fit;
    assert(abs(fit.x50 - s.F50_Fit_Hz) < 1e-6);
    rpm = @(f) f * 60 / (M * spr);
    bad = T6all(T6all.Drive_Mode == dm & T6all.Valid < 0.5, :);
    t6 = T6(T6.Drive_Mode == dm, :); [~, ~, g] = unique(t6.Freq_Hz);
    held = t6.Stalled < 0.5;
    R.R6F.(mode_key{dm}) = struct('mode', mode_name{dm}, 'microstep_M', M, 'n_runs', s.N_Runs, ...
        'n_slots', sum(T6all.Drive_Mode == dm), 'n_valid', height(t6), ...
        'invalid_slots', {arrayfun(@(k) sprintf('trial %d slot %d (%g Hz)', bad.Trial(k), bad.Slot(k), bad.Freq_Hz(k)), 1:height(bad), 'UniformOutput', false)}, ...
        'f_allpass_hz', s.F_AllPass_Hz, 'f_allpass_rpm', rpm(s.F_AllPass_Hz), ...
        'f50_hz', fit.x50, 'f50_ci_lo_hz', fit.lo, 'f50_ci_hi_hz', fit.hi, 'f50_rpm', rpm(fit.x50), ...
        'f50_ci_lo_rpm', rpm(fit.lo), 'f50_ci_hi_rpm', rpm(fit.hi), 'f50_interp_hz', s.F50_Hz, 'fit_note', s.Fit_Note{1}, ...
        'f_none_hz', s.F_NonePass_Hz, 'f_none_rpm', rpm(s.F_NonePass_Hz), 'max_tested_hz', s.Max_Tested_Hz, ...
        'jump_accel_at_f50_steps_s2', fit.x50 / dt, 'jump_alpha_at_f50_rad_s2', 2 * pi * fit.x50 / (M * spr * dt), ...
        'freq_hz', Q.Freq_Hz', 'speed_rpm', Q.Speed_RPM', 'n_started', Q.N_Pass', 'n_runs_valid', Q.N_Trials', ...
        'mean_speed_rpm', accumarray(g, t6.Signed_RPM, [], @mean)', 'mean_lost_pct', accumarray(g, t6.Lost_Pct, [], @mean)', ...
        'held_end_lost_min_med_max', [min(t6.End_Lost_Steps(held)), median(t6.End_Lost_Steps(held)), max(t6.End_Lost_Steps(held))], ...
        'n_held_with_4_or_more_lost', sum(held & t6.End_Lost_Steps >= 4), 'n_held', sum(held), ...
        'held_speed_error_pct_max', max(abs(t6.Signed_RPM(held) ./ t6.Theory_RPM(held) - 1)) * 100, ...
        'stalled_lost_pct_min_max', [min(t6.Lost_Pct(~held)), max(t6.Lost_Pct(~held))]);
end
R.R6F.half_over_full_f50_speed = R.R6F.half.f50_rpm / R.R6F.full.f50_rpm;
for dm = 1:2
    S = T(T.Drive_Mode == dm, :); Q = P8(P8.Drive_Mode == dm, :); M = S.Microstep_M(1);
    tg = unique(S.Target_Hz)'; tt = struct([]);
    for it = 1:numel(tg)
        q = sortrows(Q(Q.Target_Hz == tg(it), :), 'Accel_FullStep_Hz_s'); s = S(S.Target_Hz == tg(it), :);
        fin = isfinite(q.Accel_FullStep_Hz_s); a = q.Accel_FullStep_Hz_s(fin)';
        n_lost = (q.N_Trials - q.N_Pass)'; pr = q.Pass_Rate(fin)';
        k = find(pr < 1, 1);
        if isempty(k), a_all = a(end); elseif k == 1, a_all = NaN; else, a_all = a(k - 1); end
        k = find(pr < 0.5, 1);
        if isempty(k), a50 = NaN;
        else, wgt = (pr(k-1) - 0.5) / (pr(k-1) - pr(k)); a50 = 10 ^ (log10(a(k-1)) + wgt * (log10(a(k)) - log10(a(k-1)))); end
        [~, ~, g] = unique(s.X);
        tt(it).target_hz = tg(it); tt(it).target_fullstep_hz = tg(it) / M; tt(it).target_rpm = q.Target_RPM(1);
        tt(it).accel_fullstep_hz_s = a; tt(it).n_lost_ramps = n_lost(fin); tt(it).n_runs = q.N_Trials(1);
        tt(it).jump_n_lost = n_lost(~fin); tt(it).jump_accel_fullstep_hz_s = tg(it) / M / dt;
        tt(it).a_allpass_fullstep_hz_s = a_all; tt(it).a50_interp_fullstep_hz_s = a50;
        tt(it).mean_lost_pct = accumarray(g, s.Lost_Pct, [], @mean)';        % ramps ascending, then the jump
        tt(it).mean_speed_rpm = accumarray(g, s.Signed_RPM, [], @mean)';
    end
    held = S.Stalled < 0.5;
    R.R8F.(mode_key{dm}) = struct('mode', mode_name{dm}, 'microstep_M', M, 'n_runs', numel(unique(S.Trial)), ...
        'n_slots', height(S), 'targets', tt, ...
        'held_end_lost_min_med_max', [min(S.End_Lost_Steps(held)), median(S.End_Lost_Steps(held)), max(S.End_Lost_Steps(held))], ...
        'stalled_end_lost_min_med_max', [min(S.End_Lost_Steps(~held)), median(S.End_Lost_Steps(~held)), max(S.End_Lost_Steps(~held))], ...
        'n_held_with_4_or_more_lost', sum(held & S.End_Lost_Steps >= 4), 'n_held', sum(held), ...
        'held_speed_error_pct_max', max(abs(S.Signed_RPM(held) ./ S.Theory_RPM(held) - 1)) * 100, ...
        'stalled_lost_pct_min_max', [min(S.Lost_Pct(~held)), max(S.Lost_Pct(~held))], ...
        'n_lost_ramps_up_to_32k', sum(~held & isfinite(S.Accel_FullStep_Hz_s) & S.Accel_FullStep_Hz_s <= 32000), ...
        'n_ramps_up_to_32k', sum(isfinite(S.Accel_FullStep_Hz_s) & S.Accel_FullStep_Hz_s <= 32000));
end
R.R8F.validity = struct('n_slots', n_slots8, 'n_valid', n_valid8, ...
    'worst_ramp_time_error_ms', max(abs(T.Ramp_Err_ms), [], 'omitnan'), 'n_ramp_slots', sum(isfinite(T.Ramp_Err_ms)));
R.R6F.validity = struct('n_slots', height(T6all), 'n_valid', height(T6), ...
    'min_fresh_pct_in_a_steady_window', min(T6.Fresh_Pct), 'n_windows_below_90_pct_fresh', sum(T6.Fresh_Pct < 90));
R.example = struct('target_hz', f_ex, 'target_rpm', f_ex * 60 / spr, 'accel_held', a_slow, 'accel_lost', max(a_fin), ...
    'jump_accel', f_ex / dt, 'files', {{ex.file}}, 'slots', [ex.slot], ...
    'lost_ramp_peak_filtered_steps_s', max(sgn * ex(2).w) / (2 * pi) * spr, ...
    'lost_steps_at_150ms', [ex(1).lost(end), ex(2).lost(end), ex(3).lost(end)]);
% which link each run used (meta.port exists from 27 Nov 18:06 on; earlier runs went over the Pi bridge)
link = struct('pi', {{}}, 'usb', {{}});
for d = {d6, d8}
    fs = dir(fullfile(d{1}, 'R*F_*_T*.mat'));
    for i = 1:numel(fs)
        if endsWith(fs(i).name, '_ECHOFAIL.mat'), continue; end
        Sm = load(fullfile(fs(i).folder, fs(i).name), 'meta');
        if isfield(Sm.meta, 'port') && contains(Sm.meta.port, 'usbmodem'), link.usb{end+1} = fs(i).name; else, link.pi{end+1} = fs(i).name; end
    end
end
R.link = struct('n_pi_runs', numel(link.pi), 'n_usb_runs', numel(link.usb), 'pi_runs', {link.pi}, 'usb_runs', {link.usb});
% the 20 Nov pull-in runs at the same frequencies, for the repeatability check between sessions
O = readtable(fullfile(dOld, 'tables', 'R6_pullin_steps.csv'));
cmp = struct('mode', {}, 'freq_hz', {}, 'old_started', {}, 'old_runs', {}, 'new_started', {}, 'new_runs', {});
for c = [1 600; 1 800; 2 1000; 2 1200; 2 1400]'
    o = O(O.Drive_Mode == c(1) & O.Freq_Hz == c(2), :); q = P6v(P6v.Drive_Mode == c(1) & P6v.Freq_Hz == c(2), :);
    cmp(end+1) = struct('mode', mode_name{c(1)}, 'freq_hz', c(2), 'old_started', sum(o.Stalled == 0), 'old_runs', height(o), ...
        'new_started', q.N_Pass, 'new_runs', q.N_Trials); %#ok<AGROW>
end
R.compare_20nov = cmp;
fid = fopen(fullfile(out_dir, 'lab22_startfromrest.json'), 'w');
fwrite(fid, jsonencode(R, 'PrettyPrint', true)); fclose(fid);

%% ---- figure: jump from rest (R6F), views 1 and 3
% In (a) the speed reached is shown on three y-axis lines side by side (shaft rpm, Full-step Hz, Half-step Hz),
% each with its own ticks and name: the layout of the user's example chart (27 Nov). Positions are set by hand, in cm.
cm = [P.cat(1, :); P.cat(2, :)];
W = 17; H = 8.05; pw = 5.75; ph = 5.2; yb = 1.8; xa = 3.5; xb = xa + pw + 1.6;
fig = st.fig('R6F jump from rest', W, H);
ax1 = axes(fig, 'Units', 'centimeters', 'Position', [xa yb pw ph]); st.axes(ax1);
ax2 = axes(fig, 'Units', 'centimeters', 'Position', [xb yb pw ph]); st.axes(ax2);
h = gobjects(1, 2); x_max = 300;
ka = (spr / 60) / dt;                 % jump acceleration a = f / dt in full-step Hz/s, per rpm jumped to
xd = [0 ka * x_max];
plot(ax1, xd, xd / ka, '--', 'Color', P.ink2, 'LineWidth', 0.9);
for dm = 1:2
    r = R.R6F.(mode_key{dm}); t6 = T6(T6.Drive_Mode == dm, :);
    for ax = [ax1 ax2]
        patch(ax, ka * [r.f50_ci_lo_rpm r.f50_ci_hi_rpm r.f50_ci_hi_rpm r.f50_ci_lo_rpm], [-50 -50 400 400], cm(dm, :), ...
            'FaceAlpha', 0.12, 'EdgeColor', 'none');
    end
    scatter(ax1, ka * t6.Speed_RPM, t6.Signed_RPM, 9, cm(dm, :), 'filled', 'MarkerFaceAlpha', 0.3);
    scatter(ax2, ka * t6.Speed_RPM, t6.Lost_Pct, 9, cm(dm, :), 'filled', 'MarkerFaceAlpha', 0.3);
    h(dm) = st.series(ax1, ka * r.speed_rpm, r.mean_speed_rpm, cm(dm, :));
    st.series(ax2, ka * r.speed_rpm, r.mean_lost_pct, cm(dm, :));
end
xt = 0:60:x_max; hz = spr / 60;                 % full-step Hz per rpm
% x axis: the acceleration of the jump, a = f / dt, linear, short label (user, 27-28 Nov: acceleration on x, no long
% explanation; a log axis squeezed the 560-700 Hz transition into a sliver and looked broken)
set([ax1 ax2], 'XLim', [0 ka * x_max], 'XTick', ka * xt, ...
    'XTickLabel', arrayfun(@(r) sprintf('%g', ka * r / 1e5), xt, 'UniformOutput', false));
ylim(ax1, [-15 1.05 * x_max]); yticks(ax1, xt); ylim(ax2, [-5 105]); yticks(ax2, 0:25:100);
ylabel(ax1, 'Shaft speed reached (rpm)'); ylabel(ax2, 'Steps lost (% of steps sent)');
unit_name = {'Full step (Hz)', 'Half step (Hz)'};
for dm = 1:2      % Hz beside the rpm axis of (a) only; the x axis stays in rpm (user, 27 Nov)
    side_axis(fig, ax1, 'y', 1.18 * dm, dm * hz, dm * hz * xt, unit_name{dm}, cm(dm, :));
end
xlabel(ax1, 'Acceleration (10^5 Hz/s)'); xlabel(ax2, 'Acceleration (10^5 Hz/s)');
st.title(ax1, '(a) Shaft speed reached', 'dashed = commanded; dots = runs, line = mean');
st.title(ax2, '(b) Share of the steps lost', 'band = 95 % CI, half the runs start');
lg = legend(ax1, h, mode_name, 'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [16 8]; lg.Units = 'centimeters'; drawnow;
lg.Position(1:2) = [(W - lg.Position(3)) / 2, 0.12];
st.save(fig, fig_dir, 'Fig_S3_R6F_Jump_FullVsHalf');

%% ---- figure: one start in time (appendix)
fig = st.fig('One start in time', 17, 7.2);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
cc = [P.cat(7, :); P.cat(5, :); P.cat(6, :)];
ex_lab = {sprintf('%s (held step)', sci(a_slow)), sprintf('%s (lost step)', sci(max(a_fin))), sprintf('jump, %s (lost step)', sci(f_ex / dt))};
ax = nexttile(tl); st.axes(ax); h = gobjects(1, 3);
for j = 1:3, h(j) = stairs(ax, ex(j).t, ex(j).f, '-', 'Color', cc(j, :), 'LineWidth', 1.4); end
xlim(ax, [-10 150]); ylim(ax, [0 1.12 * f_ex]); yticks(ax, 0:400:f_ex);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Step rate sent (Hz)');
st.title(ax, '(a) Command sent', sprintf('target %g Hz (%g rpm), Full step', f_ex, f_ex * 60 / spr));
lg = legend(ax, h, ex_lab, 'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [16 8];
title(lg, 'Acceleration of the start, in full-step Hz/s', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Layout.Tile = 'north';
ax = nexttile(tl); st.axes(ax);
for j = 1:3, plot(ax, ex(j).t, sgn * ex(j).w / (2 * pi) * spr, '-', 'Color', cc(j, :), 'LineWidth', 1.4); end
xlim(ax, [-10 150]); ylim(ax, [-0.08 * f_ex 1.12 * f_ex]); yticks(ax, 0:400:f_ex);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Shaft speed (steps/s)');
st.title(ax, '(b) Shaft speed', 'after 10 Hz low-pass (2nd order)');
ax = nexttile(tl); st.axes(ax);
for j = 1:3, plot(ax, ex(j).t, ex(j).lost, '-', 'Color', cc(j, :), 'LineWidth', 1.4); end
xlim(ax, [-10 150]); ylim(ax, [0 0.16 * f_ex]); yticks(ax, 0:50:150);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Lost steps (full steps)');
st.title(ax, '(c) Lost steps', 'steps sent minus shaft steps');
st.save(fig, fig_dir, 'Fig_S8_AppB_StartFromRest_TimeSeries');

%% ---- figures: three views against acceleration, Full (body) and Half (appendix)
names = {'Fig_S5_R8F_ThreeViews_Full', 'Fig_S7_AppB_R8F_ThreeViews_Half'};
for dm = 1:2
    three_views(T(T.Drive_Mode == dm, :), P8(P8.Drive_Mode == dm, :), P6v(P6v.Drive_Mode == dm, :), ...
        mode_name{dm}, dt, st, fig_dir, names{dm});
end
fprintf('Saved 4 figures in %s and %s\n', fig_dir, fullfile(out_dir, 'lab22_startfromrest.json'));
end

% =========================================================================
function C = read_raw(file, dt)
% The columns this script needs from a raw 1 kHz CSV.
opts = detectImportOptions(file);
opts.SelectedVariableNames = {'time_s', 'f_echo_hz', 'is_steady', 'step_id', 'omega_rad_s', 'lost_steps_full', ...
    'current_pa1_raw', 'load_pa0_raw'};
C = readtable(file, opts);
assert(abs(median(diff(C.time_s)) - dt) < 1e-6, '%s is not sampled at 1 ms.', file);
% A frame is fresh when any sensor value changed. Over the Pi bridge the stream sometimes freezes and the
% model repeats the last frame (up to 46 % of one steady window on 27 Nov); mean speeds use fresh frames only.
C.fresh = [true; diff(C.current_pa1_raw) ~= 0 | diff(C.load_pa0_raw) ~= 0 | diff(C.omega_rad_s) ~= 0];
end

function three_views(T, P8, P6, mode_label, dt, st, fig_dir, name)
% (a) shaft speed reached, (b) share of the steps lost, (c) map of target speed against acceleration.
% Speed axes are in rpm only (user, 27 Nov: no Hz axis in this figure); the legend gives each target's step rate.
P = st.P; cols = P.cat(1:3, :);
rpm_t = unique(T.Target_RPM)'; M = T.Microstep_M(1); hz = 200 * M / 60; yt = 0:120:360;
W = 17; H = 9.55; pw = 4.15; ph = 5.2; yb = 2.3;
x1 = 1.35; x2 = x1 + pw + 1.45; x3 = x2 + pw + 1.45;
fig = st.fig(['Three views ' mode_label], W, H);

ax = axes(fig, 'Units', 'centimeters', 'Position', [x1 yb pw ph]); st.axes(ax); axa = ax;
for it = 1:numel(rpm_t), yline(ax, rpm_t(it), '--', 'Color', cols(it, :), 'LineWidth', 0.9); end
h = curves(ax, T, T.Signed_RPM, cols, rpm_t, st);
logx(ax); ylim(ax, [-25 400]); yticks(ax, yt); ylabel(ax, 'Shaft speed reached (rpm)');
st.title(ax, '(a) Shaft speed reached', 'dashed = commanded; line = mean');

ax = axes(fig, 'Units', 'centimeters', 'Position', [x2 yb pw ph]); st.axes(ax);
curves(ax, T, T.Lost_Pct, cols, rpm_t, st);
logx(ax); ylim(ax, [-5 105]); yticks(ax, 0:25:100); ylabel(ax, 'Steps lost (% of steps sent)');
st.title(ax, '(b) Share of the steps lost', 'dots = runs, line = mean of 10');

ax3 = axes(fig, 'Units', 'centimeters', 'Position', [x3 yb pw ph]); st.axes(ax3);
x8 = P8.Accel_FullStep_Hz_s; j8 = isinf(x8); x8(j8) = P8.Target_Hz(j8) ./ P8.Microstep_M(j8) / dt;
xs = [x8; P6.FullStep_Hz / dt]; ys = [P8.Target_RPM; P6.Speed_RPM];
lost = 1 - [P8.Pass_Rate; P6.Pass_Rate]; isj = [j8; true(height(P6), 1)];
cls = 2 * ones(size(lost)); cls(lost < 1e-9) = 1; cls(lost > 1 - 1e-9) = 3;
mc = [P.blue; P.cat(5, :); P.cat(6, :)]; keep = ys <= 420; hm = gobjects(1, 3);
for c = 1:3
    k = keep & cls == c & ~isj;
    plot(ax3, xs(k), ys(k), 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', mc(c, :), 'MarkerEdgeColor', 'none');
    k = keep & cls == c & isj;
    plot(ax3, xs(k), ys(k), 'd', 'MarkerSize', 5, 'MarkerFaceColor', mc(c, :), 'MarkerEdgeColor', 'none');
    hm(c) = plot(ax3, nan, nan, 's', 'MarkerSize', 7, 'MarkerFaceColor', mc(c, :), 'MarkerEdgeColor', 'none');
end
logx(ax3); xlim(ax3, [2.8e3 3e6]); ylim(ax3, [0 430]); yticks(ax3, yt);
ylabel(ax3, 'Target speed (rpm)');
st.title(ax3, '(c) Where step is lost', 'circle = ramp, diamond = jump');

lg = legend(ax3, hm, {'no run lost step', 'some runs lost step', 'every run lost step'}, ...
    'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [10 8];
title(lg, 'Colours in (c), 10 runs per point', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Units = 'centimeters'; drawnow; lg.Position(1:2) = [(W - lg.Position(3)) / 2, H - lg.Position(4) - 0.05];
lab = arrayfun(@(r) sprintf('%g rpm (%g Hz)', r, r * hz), rpm_t, 'UniformOutput', false);
lg2 = axes(fig, 'Units', 'centimeters', 'Position', axa.Position, 'Visible', 'off');   % a second legend needs its own axes
hc = gobjects(1, numel(rpm_t));
for it = 1:numel(rpm_t), hc(it) = st.series(lg2, nan, nan, cols(it, :)); hold(lg2, 'on'); end
set(lg2, 'Visible', 'off');
l2 = legend(lg2, hc, lab, 'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
l2.ItemTokenSize = [16 8];
title(l2, sprintf('Target speed in (a) and (b), %s; diamond = jump, dotted = untested gap; acceleration in full-step Hz/s', mode_label), ...
    'FontWeight', 'normal', 'Color', P.ink2);
l2.Units = 'centimeters'; drawnow; l2.Position(1:2) = [(W - l2.Position(3)) / 2, 0.1];
st.save(fig, fig_dir, name);
end

function a = side_axis(fig, ax, which, off_cm, k, ticks, name, c)
% One more axis line beside AX, OFF_CM outside the plot area: the scale of AX multiplied by K, with its own
% ticks and its own name (the way the extra y axes sit beside the plot in the user's example chart).
p = ax.Position;                                   % centimetres
base = {'Units', 'centimeters', 'Color', 'none', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], ...
    'FontSize', 8.5, 'LineWidth', 0.6, 'XScale', 'linear', 'YScale', 'linear'};
if which == 'y'
    a = axes(fig, base{:}, 'Position', [p(1) - off_cm, p(2), 0.02, p(4)], 'YLim', ax.YLim * k, 'YTick', ticks, ...
        'XTick', [], 'XColor', 'none', 'YColor', c);
    ylabel(a, name, 'Color', c);
else
    a = axes(fig, base{:}, 'Position', [p(1), p(2) - off_cm, p(3), 0.02], 'XLim', ax.XLim * k, 'XTick', ticks, ...
        'YTick', [], 'YColor', 'none', 'XColor', c, 'XTickLabelRotation', 0);
    row_name(a, name, c);
end
end

function row_name(a, name, c)
% The name of an x axis, written to the left of its row of tick numbers.
text(a, 'Units', 'centimeters', 'Position', [-0.3, -0.3], 'String', name, 'HorizontalAlignment', 'right', ...
    'VerticalAlignment', 'middle', 'FontSize', 8.5, 'Color', c);
end

function h = curves(ax, T, y, cols, rpm_t, st)
% Runs as faint dots, their mean as a line; the jump as a diamond joined by a dotted line.
h = gobjects(1, numel(rpm_t));
for it = 1:numel(rpm_t)
    k = T.Target_RPM == rpm_t(it);
    x = T.X(k); yy = y(k);
    scatter(ax, x * 10 ^ (0.03 * (it - 2)), yy, 9, cols(it, :), 'filled', 'MarkerFaceAlpha', 0.3);
    [xu, ~, g] = unique(x); yu = accumarray(g, yy, [], @mean);
    ju = xu > 3e5;
    h(it) = st.series(ax, xu(~ju), yu(~ju), cols(it, :));
    xr = xu(~ju); yr = yu(~ju);
    plot(ax, [xr(end) xu(ju)], [yr(end) yu(ju)], ':', 'Color', cols(it, :), 'LineWidth', 1.2);
    plot(ax, xu(ju), yu(ju), 'd', 'MarkerSize', 6, 'MarkerFaceColor', cols(it, :), 'MarkerEdgeColor', 'none');
end
end

function logx(ax)
set(ax, 'XScale', 'log', 'XMinorTick', 'on');
xlim(ax, [2.8e3 2e6]); xticks(ax, 10 .^ (4:6)); xticklabels(ax, {'10^{4}', '10^{5}', '10^{6}'});
xlabel(ax, 'Acceleration (Hz/s, log)');
end

function s = sci(v)
e = floor(log10(v));
if abs(v / 10 ^ e - 1) < 1e-9
    s = sprintf('10^{%d}', e);
else
    s = sprintf('%.3g\\times10^{%d}', v / 10 ^ e, e);
end
end

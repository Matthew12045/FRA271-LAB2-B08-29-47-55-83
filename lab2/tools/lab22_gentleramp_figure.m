function file = lab22_gentleramp_figure(out_dir)
% LAB22_GENTLERAMP_FIGURE  Gentle ramps of 20 Nov (R8): shaft speed in time, and the speed where step was lost.
%   file = lab22_gentleramp_figure(out_dir)     out_dir defaults to stepper_data/report_b08
%
% The ramp test raises the step rate slowly (500 to 4000 Hz/s) from 200 Hz until the motor loses step or
% the test limit of 8000 Hz is reached, so within a run only the speed changes.
%   (a) Full step and (b) Half step: shaft speed against time from the start of the ramp, after the lab's
%       10 Hz low-pass, one line per run, colour = ramp rate. With time on x the four ramp rates fan out
%       instead of lying on one diagonal (user, 27 Nov: "shouldn't the x axis be time?").
%   Each line stops at the point where step was lost (marker); what the shaft does afterwards is in the
%   after-stall statistics below and in appendix B.2 (the 0.3 s of fall after each stall was removed on
%   28 Nov: the user found it looked broken).
%   (c) the speed commanded when each run lost step, against the ramp rate; two columns per rate (F, H).
% Marker shape = cause in all panels. Stall points and causes come from the verified per-run results in
% lab22_results.json (reanalyze_stepper_b08.py); the traces from the raw 1 kHz CSVs of final_5trials.
% Nothing is written back to the data.
here = fileparts(mfilename('fullpath')); L2 = fileparts(here);
addpath(fullfile(fileparts(L2), 'Scripts'));
if nargin < 1 || isempty(out_dir), out_dir = fullfile(L2, 'stepper_data', 'report_b08'); end
fig_dir = fullfile(out_dir, 'figures');
raw_dir = fullfile(L2, 'stepper_data', 'final_5trials', 'raw_csv');
st = lab_style(); P = st.P;
S = jsondecode(fileread(fullfile(out_dir, 'lab22_results.json')));
T = S.R8.trials;
assert(numel(T) == 40, 'expected the 40 ramp runs of 20 Nov');
spr = 200; yt = 0:300:1200; rates = [500 1000 2000 4000];
rc = [P.cat(3, :); P.cat(4, :); P.cat(5, :); P.cat(6, :)];             % one colour per ramp rate
cause = {'resonance_600', 'psc_glitch_2594', 'physical_ceiling', 'censored_8000'};
mk = {'^', 'd', 'o', 's'};
lpf_b = [0.000944691843840 0.001889383687680 0.000944691843840];      % model block "LPF 10Hz (2nd-order)"
lpf_a = [1 -1.911197067426073 0.914975834801434];

W = 17; H = 8.7; ph = 5.0; yb = 2.6; pwt = 4.9; pwc = 4.55;        % three panels on one rpm axis
x0 = [1.4, 1.4 + pwt + 0.45, 1.4 + 2 * pwt + 0.9];
fig = st.fig('R8 gentle ramp', W, H);
xl = {[-0.1 5.6], [-0.3 17.4]}; names = {'Full step', 'Half step'};
for dm = 1:2
    ax = axes(fig, 'Units', 'centimeters', 'Position', [x0(dm) yb pwt ph]); st.axes(ax);
    for pass = 1:3                                   % 1: commanded (dashed), 2: runs, 3: markers on top
        for i = find([T.drive_mode] == dm)
            r = find(rates == T(i).accel_hz_s); c = find(strcmp(cause, T(i).regime));
            if pass == 1 && T(i).trial ~= 1, continue; end
            if pass == 3
                if T(i).stalled, tm = T(i).stall_time_s; else, tm = NaN; end
            end
            C = readtable(fullfile(raw_dir, T(i).source_file));
            t = C.time_s - C.time_s(find(C.freq_cmd_hz > 200.5, 1));        % 0 = the command leaves 200 Hz
            % time zero and the dashed line come from the logged command: the board's echo froze for up to 70 ms at
            % the start of two ramps, which would shift those runs against the others
            cmd = filter(lpf_b, lpf_a, C.freq_cmd_hz) * 60 / (spr * T(i).microstep_M);
            y = filter(lpf_b, lpf_a, C.omega_rad_s) * 60 / (2 * pi);
            k = C.en_cmd == 0 & t >= xl{dm}(1);
            assert(median(y(k & cmd > 40 & cmd < 150)) > 0, 'unexpected encoder sign in %s', T(i).source_file);
            if pass == 1
                plot(ax, t(k), cmd(k), '--', 'Color', rc(r, :), 'LineWidth', 0.7);
            elseif pass == 2
                if T(i).stalled, k = k & C.time_s <= T(i).stall_time_s; end          % the line ends where step is lost
                plot(ax, t(k), y(k), '-', 'Color', rc(r, :), 'LineWidth', 1.0);
            else
                if T(i).stalled
                    tx = tm - C.time_s(find(C.freq_cmd_hz > 200.5, 1)); face = rc(r, :);
                else
                    tx = (8000 - 200) / T(i).accel_hz_s; face = 'w';
                end
                plot(ax, tx, T(i).pullout_speed_rpm, mk{c}, 'MarkerSize', 5, 'MarkerFaceColor', face, ...
                    'MarkerEdgeColor', rc(r, :), 'LineWidth', 0.9);
            end
        end
    end
    xlim(ax, xl{dm}); ylim(ax, [-60 1350]); yticks(ax, yt);
    xlabel(ax, {'', 'Time from ramp start (s)'});            % second line: level with the label of (c)
    if dm == 1, ylabel(ax, 'Speed (rpm)'); else, set(ax, 'YTickLabel', []); end
    if dm == 1
        st.title(ax, '(a) Full step: speed in time', '10 Hz low-pass; dashed = commanded');
    else
        st.title(ax, '(b) Half step: speed in time', 'a line ends where step is lost');
    end
end

% ---- (c) where step was lost: the speed commanded at that moment, against the ramp rate (user, 28 Nov:
% "include where step was lost too"). Two columns per ramp rate, F = Full step and H = Half step.
ax = axes(fig, 'Units', 'centimeters', 'Position', [x0(3) yb pwc ph]); st.axes(ax);
for r = 1:3, plot(ax, [r r] + 0.5, [-60 1350], '-', 'Color', P.grid, 'LineWidth', 0.6); end
for i = 1:numel(T)
    dm = T(i).drive_mode; r = find(rates == T(i).accel_hz_s); c = find(strcmp(cause, T(i).regime));
    xx = r + (2 * dm - 3) * 0.2 + (T(i).trial - 3) * 0.04;
    face = rc(r, :); if c == 4, face = 'w'; end
    plot(ax, xx, T(i).pullout_speed_rpm, mk{c}, 'MarkerSize', 4.5, 'MarkerFaceColor', face, ...
        'MarkerEdgeColor', rc(r, :), 'LineWidth', 0.9);
end
xlim(ax, [0.5 4.5]); ylim(ax, [-60 1350]); yticks(ax, yt);
set(ax, 'XGrid', 'off', 'YTickLabel', [], 'XTick', sort([(1:4) - 0.2, (1:4) + 0.2]), ...
    'XTickLabel', repmat({'F', 'H'}, 1, 4), 'XTickLabelRotation', 0);
per_cm = diff(ylim(ax)) / ph;                               % data units per cm, to write under the F / H ticks
for r = 1:4
    text(ax, r, -60 - 0.62 * per_cm, sprintf('%g', rates(r)), 'HorizontalAlignment', 'center', ...
        'VerticalAlignment', 'middle', 'FontSize', 8.5, 'Color', P.ink2);
end
text(ax, 2.5, -60 - 1.07 * per_cm, 'Ramp rate (Hz/s)', 'HorizontalAlignment', 'center', ...
    'VerticalAlignment', 'middle', 'FontSize', 9.35, 'Color', P.ink2);
st.title(ax, '(c) Where step was lost', 'F = Full step, H = Half step');

% ---- legend: colour = ramp rate, shape = cause
la = axes(fig, 'Units', 'centimeters', 'Position', [x0(1) yb pwt ph], 'Visible', 'off'); hold(la, 'on');
hl = gobjects(1, 8);
for r = 1:4, hl(r) = plot(la, nan, nan, '-', 'Color', rc(r, :), 'LineWidth', 1.6); end
for c = 1:4
    face = P.ink2; if c == 4, face = 'w'; end
    hl(4 + c) = plot(la, nan, nan, mk{c}, 'MarkerSize', 5.5, 'MarkerFaceColor', face, 'MarkerEdgeColor', P.ink2, 'LineWidth', 0.9);
end
set(la, 'Visible', 'off');
lab = [arrayfun(@(r) sprintf('%g Hz/s', r), rates, 'UniformOutput', false), ...
    {'lost step in the resonance near 600 Hz', 'lost step at the timer glitch, 2594 Hz', ...
     'lost step at the torque limit (pull-out)', 'no loss of step up to 8000 Hz'}];
lg = legend(la, hl, lab, 'NumColumns', 4, 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [14 8]; lg.Units = 'centimeters'; drawnow;
lg.Position(1:2) = [(W - lg.Position(3)) / 2, 0.1];
file = st.save(fig, fig_dir, 'Fig_S9_R8_GentleRamp_FullVsHalf');
fprintf('Saved %s\n', file);

% ---- what the shaft does after it has lost step (numbers quoted in appendix B.2 of the report)
% Unfiltered apart from a centred 21 ms mean. "Turning" = at least 50 ms above 60 rpm, 0.15 s or more after the stall.
slip = struct('file', {}, 'mode', {}, 'regime', {}, 'turning', {}, 'turn_time_s', {}, 'slip_rpm', {}, 'end_rpm', {});
for i = find([T.stalled])
    C = readtable(fullfile(raw_dir, T(i).source_file));
    x = C.f_echo_hz * 60 / (spr * T(i).microstep_M); y = movmean(C.omega_rad_s, 21) * 60 / (2 * pi);
    k = C.en_cmd == 0 & C.time_s > T(i).stall_time_s + 0.15 & y > 60;
    last = find(C.en_cmd == 0, 1, 'last') - 20;
    slip(end + 1) = struct('file', T(i).source_file, 'mode', T(i).short, 'regime', T(i).regime, 'turning', sum(k) >= 50, ...
        'turn_time_s', sum(k) / 1000, 'slip_rpm', median(x(k) - y(k)), 'end_rpm', y(last)); %#ok<AGROW>
end
tu = [slip.turning]; isf = strcmp({slip.mode}, 'Full');
G = struct('n_stalled', numel(slip), 'n_turning', sum(tu), 'n_stopped_at_once', sum(~tu), ...
    'stopped_at_once_regimes', {unique({slip(~tu).regime})}, 'turning_regimes', {unique({slip(tu).regime})}, ...
    'slip_rpm_min', min([slip(tu).slip_rpm]), 'slip_rpm_max', max([slip(tu).slip_rpm]), ...
    'full_n_turning', sum(tu & isf), 'full_turn_time_s_min', min([slip(tu & isf).turn_time_s]), ...
    'full_turn_time_s_max', max([slip(tu & isf).turn_time_s]), 'full_end_rpm_max_abs', max(abs([slip(isf).end_rpm])), ...
    'half_n_turning', sum(tu & ~isf), 'half_end_rpm_min', min([slip(tu & ~isf).end_rpm]), ...
    'half_end_rpm_max', max([slip(tu & ~isf).end_rpm]), 'runs', slip);
fid = fopen(fullfile(out_dir, 'lab22_gentleramp.json'), 'w');
fwrite(fid, jsonencode(G, 'PrettyPrint', true)); fclose(fid);
fprintf('After a stall: %d of %d runs kept turning, %.0f to %.0f rpm below the command\n', G.n_turning, G.n_stalled, G.slip_rpm_min, G.slip_rpm_max);
end

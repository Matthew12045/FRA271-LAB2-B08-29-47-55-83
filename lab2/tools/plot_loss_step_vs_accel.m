function out_png = plot_loss_step_vs_accel(data_dir)
% PLOT_LOSS_STEP_VS_ACCEL  What a lost step looks like, and lost steps against acceleration (R8F).
%
%   plot_loss_step_vs_accel()            % default: stepper_data/2026-11-27_StartFromRest_R8F_USB
%   plot_loss_step_vs_accel(data_dir)    % any folder analyzed by analyze_stepper_labs (R8F)
%
% Top row, one start in time (Full step, highest target): (a) the step rate the board received,
% (b) the shaft speed after the lab's low-pass filter (2nd-order 10 Hz Butterworth at Ts = 1 ms, the
% same coefficients as the model's 'LPF 10Hz (2nd-order)' block, applied here to the signed speed
% of the whole run, causal, so the trace is about 22 ms late),
% (c) lost steps = steps sent minus steps the shaft made, for a slow ramp that
% held sync, a fast ramp that lost it, and the jump. Time runs from the first command the board
% echoed.
% Bottom row, all trials: lost steps at the end of each trial as a percentage of the steps sent
% (0 % = followed every step, 100 % = never moved) against acceleration on a log axis, one colour
% per target speed. Dots are single trials, the line is their mean. The jump is drawn at its
% commanded acceleration a = f / dt (dt = 1 ms); the dotted line spans the untested gap.
% Half step is drawn at full-step-equivalent acceleration. Report style: Scripts/lab_style.m.

repo = fileparts(fileparts(mfilename('fullpath')));
if nargin < 1 || isempty(data_dir)
    data_dir = fullfile(repo, 'stepper_data', '2026-11-27_StartFromRest_R8F_USB');
end
addpath(fullfile(fileparts(repo), 'Scripts'));            % DCmotorlab/Scripts/lab_style.m
st = lab_style(); P = st.P;
dt = 1e-3; spr = 200;
b_lpf = [0.000944691843840 0.001889383687680 0.000944691843840];   % 10 Hz, 2nd-order Butterworth, Ts = 1 ms
a_lpf = [1 -1.911197067426073 0.914975834801434];                  % (model block 'LPF 10Hz (2nd-order)')

T = readtable(fullfile(data_dir, 'tables', 'R8F_target_slots.csv'));
T = T(T.Valid > 0.5, :);
T.Cmd_Steps = nan(height(T), 1);

% ---- examples for the top row: Full step, highest target
f_ex = max(T.Target_Hz(T.Drive_Mode == 1));
pick = @(a, stalled) find(T.Drive_Mode == 1 & T.Target_Hz == f_ex & T.Accel_Hz_s == a & T.Stalled == stalled, 1);
a_fin = unique(T.Accel_Hz_s(T.Drive_Mode == 1 & isfinite(T.Accel_Hz_s)))';
a_slow = a_fin(find(arrayfun(@(a) ~isempty(pick(a, 0)) && a >= 16000, a_fin), 1));
ex_rows = [pick(a_slow, 0), pick(max(a_fin), 1), pick(Inf, 1)];
ex = struct('t', {}, 'f', {}, 'w', {}, 'lost', {});

% ---- steps sent per slot (and the example traces) from the raw 1 kHz CSVs
files = unique(T.Source_File);
for i = 1:numel(files)
    C = readtable(fullfile(data_dir, 'raw_csv', strrep(files{i}, '.mat', '.csv')));
    n = height(C); idx = (1:n)';
    for r = find(strcmp(T.Source_File, files{i}))'
        m = C.step_id == T.Slot(r);
        i_end = find(m & C.is_steady > 0.5, 1, 'last');
        T.Cmd_Steps(r) = sum(C.f_echo_hz(m & idx <= i_end)) * dt / T.Microstep_M(r);   % full steps
        j = find(ex_rows == r);
        if ~isempty(j)
            t0 = C.time_s(find(m & C.f_echo_hz > 0, 1));
            w = m & C.time_s >= t0 - 0.010 & C.time_s <= t0 + 0.150;
            ex(j).t = 1000 * (C.time_s(w) - t0);
            ex(j).f = C.f_echo_hz(w) / T.Microstep_M(r);
            assert(abs(median(diff(C.time_s)) - dt) < 1e-6, 'The low-pass coefficients need 1 ms samples.');
            w_lpf = filter(b_lpf, a_lpf, C.omega_rad_s);        % signed speed, filtered over the whole run
            ex(j).w = w_lpf(w);
            ex(j).lost = C.lost_steps_full(w);
            if j == 1, sgn = sign(median(C.omega_rad_s(m & C.is_steady > 0.5))); end
        end
    end
end
T.Lost_Pct = min(100, max(0, 100 * T.End_Lost_Steps ./ T.Cmd_Steps));

% ---- figure
fig = st.fig('Lost steps against acceleration', 17, 14.5);
tl = tiledlayout(fig, 2, 6, 'TileSpacing', 'compact', 'Padding', 'compact');
cc = [P.cat(7, :); P.cat(5, :); P.cat(6, :)];
ex_lab = {sprintf('%s (held sync)', sci(a_slow)), sprintf('%s (lost sync)', sci(max(a_fin))), ...
    sprintf('jump, %s (lost sync)', sci(f_ex / dt))};

ax = nexttile(tl, [1 2]); st.axes(ax); h = gobjects(1, 3);
for j = 1:3, h(j) = stairs(ax, ex(j).t, ex(j).f, '-', 'Color', cc(j, :), 'LineWidth', 1.4); end
xlim(ax, [-10 150]); ylim(ax, [0 1.12 * f_ex]); yticks(ax, 0:400:f_ex);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Step rate sent (Hz)');
st.title(ax, '(a) Command sent', sprintf('target %g Hz (%g RPM), Full step', f_ex, f_ex * 60 / spr));
% legend above the tiles, so no text sits on the traces
lg = legend(ax, h, ex_lab, 'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [16 8];
title(lg, 'One start, shown in (a) to (c): acceleration in full-step Hz/s', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Layout.Tile = 'north';

ax = nexttile(tl, [1 2]); st.axes(ax);
for j = 1:3
    plot(ax, ex(j).t, sgn * ex(j).w / (2 * pi) * spr, '-', 'Color', cc(j, :), 'LineWidth', 1.4);
end
xlim(ax, [-10 150]); ylim(ax, [-0.08 * f_ex 1.12 * f_ex]); yticks(ax, 0:400:f_ex);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Shaft speed (steps/s)');
st.title(ax, '(b) Shaft speed', 'after 10 Hz low-pass (2nd order)');

ax = nexttile(tl, [1 2]); st.axes(ax);
for j = 1:3, plot(ax, ex(j).t, ex(j).lost, '-', 'Color', cc(j, :), 'LineWidth', 1.4); end
xlim(ax, [-10 150]); ylim(ax, [0 0.16 * f_ex]); yticks(ax, 0:50:150);
xlabel(ax, 'Time from start (ms)'); ylabel(ax, 'Lost steps (full steps)');
st.title(ax, '(c) Lost steps', 'steps sent minus shaft steps');

cols = P.cat(1:3, :); names = {'Full step', 'Half step'};
hl = gobjects(1, 3); lab = cell(1, 3);
for im = 1:2
    ax = nexttile(tl, [1 3]); st.axes(ax);
    S = T(T.Drive_Mode == im, :);
    rpm_t = unique(S.Target_RPM)';
    for it = 1:numel(rpm_t)
        R = S(S.Target_RPM == rpm_t(it), :);
        jump = isinf(R.Accel_FullStep_Hz_s);
        x = R.Accel_FullStep_Hz_s; x(jump) = R.Target_Hz(jump) ./ R.Microstep_M(jump) / dt;
        scatter(ax, x * 10 ^ (0.03 * (it - 2)), R.Lost_Pct, 9, cols(it, :), 'filled', 'MarkerFaceAlpha', 0.3);
        [xu, ~, g] = unique(x); yu = accumarray(g, R.Lost_Pct, [], @mean);
        ju = xu > 2 * max(x(~jump));
        hh = st.series(ax, xu(~ju), yu(~ju), cols(it, :));
        xr = xu(~ju); yr = yu(~ju);
        plot(ax, [xr(end) xu(ju)], [yr(end) yu(ju)], ':', 'Color', cols(it, :), 'LineWidth', 1.2);
        plot(ax, xu(ju), yu(ju), 'd', 'MarkerSize', 6, 'MarkerFaceColor', cols(it, :), 'MarkerEdgeColor', 'none');
        if im == 1
            hl(it) = hh; f_full = rpm_t(it) * spr / 60;
            lab{it} = sprintf('%g RPM (%g / %g Hz)', rpm_t(it), f_full, 2 * f_full);
        end
    end
    set(ax, 'XScale', 'log', 'XMinorTick', 'on');
    xlim(ax, [2.8e3 2e6]); xticks(ax, 10 .^ (4:6)); xticklabels(ax, {'10^{4}', '10^{5}', '10^{6}'});
    ylim(ax, [-5 105]); yticks(ax, 0:25:100);
    xlabel(ax, 'Acceleration (full-step Hz/s, log)'); ylabel(ax, 'Steps lost (% of steps sent)');
    st.title(ax, sprintf('(%s) %s: steps lost, all trials', char('d' + im - 1), names{im}), ...
        'dots = trials, line = mean of 10; diamond = jump');
end
st.legendBelow(tl, ax, hl, lab, 'Target speed for (d) and (e), Full / Half step rate; dotted = untested gap', 3);

fig_dir = fullfile(data_dir, 'figures');
if ~isfolder(fig_dir), mkdir(fig_dir); end
out_png = st.save(fig, fig_dir, 'Fig11_loss_step_vs_acceleration');
fprintf('Saved %s\n', out_png);
end

function s = sci(v)
% 1.6\times10^{4} style (TeX).
e = floor(log10(v));
if abs(v / 10 ^ e - 1) < 1e-9
    s = sprintf('10^{%d}', e);
else
    s = sprintf('%.3g\\times10^{%d}', v / 10 ^ e, e);
end
end

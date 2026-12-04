function out_png = plot_r8f_accel_log(data_dir)
% PLOT_R8F_ACCEL_LOG  R8F (fixed target, start from rest) against acceleration on a log axis.
%
%   plot_r8f_accel_log()            % default: stepper_data/2026-11-27_StartFromRest_R8F_USB
%   plot_r8f_accel_log(data_dir)    % any folder analyzed by analyze_stepper_labs (R8F tables)
%
% Report style of DCmotorlab/Scripts/lab_style.m. Top row: share of trials that held sync; bottom
% row: lost steps at the end of every trial (log axis, values below 1 drawn at 1; filled = held
% sync, open = stalled). x = acceleration in full-step Hz/s on a logarithmic axis (10^4 - 10^6).
% The jump (command 0 -> f in one model step) is drawn at its commanded acceleration
% a = f / dt with dt = 1 ms (the model's fixed step), as a diamond; a dotted line joins it to the
% 128k ramp because nothing between the two was tested.
% Half step is drawn at full-step-equivalent acceleration and speed so the modes line up.

repo = fileparts(fileparts(mfilename('fullpath')));
if nargin < 1 || isempty(data_dir)
    data_dir = fullfile(repo, 'stepper_data', '2026-11-27_StartFromRest_R8F_USB');
end
addpath(fullfile(fileparts(repo), 'Scripts'));            % DCmotorlab/Scripts/lab_style.m
st = lab_style(); P = st.P;

Pt = readtable(fullfile(data_dir, 'tables', 'R8F_passrate.csv'));
T  = readtable(fullfile(data_dir, 'tables', 'R8F_target_slots.csv'));
T  = T(T.Valid > 0.5, :);

dt = 1e-3;                      % model fixed step: the jump goes 0 -> f in one step
cols = P.cat(1:3, :);
names = {'Full step', 'Half step'};

fig = st.fig('R8F acceleration (log)', 17, 13.5);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(1, 3); lab = cell(1, 3);

for im = 1:2
    % ---- held sync (%)
    ax = nexttile(tl, im); st.axes(ax);
    Q = Pt(Pt.Drive_Mode == im, :);
    rpm_t = unique(Q.Target_RPM)';
    for it = 1:numel(rpm_t)
        R = Q(Q.Target_RPM == rpm_t(it), :);
        x = R.Accel_FullStep_Hz_s; jump = isinf(x);
        x(jump) = R.Target_Hz(jump) ./ R.Microstep_M(jump) / dt;        % jump: a = f / dt (full-step Hz/s)
        [x, o] = sort(x); y = 100 * R.Pass_Rate(o); jump = jump(o);
        hh = st.series(ax, x(~jump), y(~jump), cols(it, :));
        xr = x(~jump); yr = y(~jump);
        plot(ax, [xr(end) x(jump)], [yr(end) y(jump)], ':', 'Color', cols(it, :), 'LineWidth', 1.2);
        plot(ax, x(jump), y(jump), 'd', 'MarkerSize', 6, 'MarkerFaceColor', cols(it, :), 'MarkerEdgeColor', 'none');
        if im == 1
            h(it) = hh;
            f_full = rpm_t(it) * 200 / 60;
            lab{it} = sprintf('%g RPM (%g / %g Hz)', rpm_t(it), f_full, 2 * f_full);
        end
    end
    log_accel_axis(ax);
    ylim(ax, [-5 105]); yticks(ax, 0:25:100);
    ylabel(ax, 'Trials that held sync (%)');
    n_txt = sprintf('n = %d per point', max(Q.N_Trials));
    st.title(ax, sprintf('(%s) %s: held sync', char('a' + im - 1), names{im}), ...
        sprintf('%s; diamond = jump, a = f / 1 ms', n_txt));

    % ---- lost steps at the end of each trial
    ax = nexttile(tl, 2 + im); st.axes(ax);
    S = T(T.Drive_Mode == im, :);
    for it = 1:numel(rpm_t)
        R = S(S.Target_RPM == rpm_t(it), :);
        x = R.Accel_FullStep_Hz_s; jump = isinf(x);
        x(jump) = R.Target_Hz(jump) ./ R.Microstep_M(jump) / dt;         % jump: a = f / dt
        x(~jump) = x(~jump) * 10 ^ (0.035 * (it - 2));          % small offset per target so ramp points do not hide each other
        y = max(R.End_Lost_Steps, 1);
        held = R.Stalled < 0.5;
        st.points(ax, x(held & ~jump), y(held & ~jump), cols(it, :));
        st.open(ax, x(~held & ~jump), y(~held & ~jump), cols(it, :));
        plot(ax, x(jump & ~held), y(jump & ~held), 'd', 'MarkerSize', 5.5, 'MarkerFaceColor', 'w', ...
            'MarkerEdgeColor', cols(it, :), 'LineWidth', 1.2);
        plot(ax, x(jump & held), y(jump & held), 'd', 'MarkerSize', 5.5, 'MarkerFaceColor', cols(it, :), ...
            'MarkerEdgeColor', 'none');
    end
    set(ax, 'YScale', 'log'); ylim(ax, [0.7 1e4]); yticks(ax, 10 .^ (0:4));
    log_accel_axis(ax);
    ylabel(ax, 'Lost steps at end (full steps)');
    st.title(ax, sprintf('(%s) %s: lost steps per trial', char('c' + im - 1), names{im}), ...
        'filled = held sync, open = stalled; below 1 drawn at 1');
end

st.legendBelow(tl, nexttile(tl, 1), h, lab, ['Target speed (Full / Half step rate); start from rest after a 0.5 s hold; ' ...
    'dotted = untested gap'], 3);
fig_dir = fullfile(data_dir, 'figures');
if ~isfolder(fig_dir), mkdir(fig_dir); end
out_png = st.save(fig, fig_dir, 'Fig9_R8F_vs_acceleration_log');
fprintf('Saved %s\n', out_png);
end

function log_accel_axis(ax)
set(ax, 'XScale', 'log', 'XMinorTick', 'on');
xlim(ax, [2.8e3 2e6]);
xticks(ax, 10 .^ (4:6));
xticklabels(ax, {'10^{4}', '10^{5}', '10^{6}'});
xlabel(ax, 'Acceleration (full-step Hz/s, log)');
end

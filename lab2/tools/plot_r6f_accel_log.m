function out_png = plot_r6f_accel_log(data_dir)
% PLOT_R6F_ACCEL_LOG  R6F (jump from rest, 0 Hz -> f) against the jump's acceleration, log axis.
%
%   plot_r6f_accel_log()            % default: stepper_data/2026-11-27_StartFromRest_R6F_Pi
%   plot_r6f_accel_log(data_dir)    % any folder analyzed by analyze_stepper_labs (R6F tables)
%
% Same layout as Fig7 (top: step rate, bottom: shaft), with acceleration on the x axis. Every R6F
% slot is a jump: the command goes 0 -> f in one model step dt = 1 ms, so its acceleration is
%   a = f / dt                                (step rate, in the mode's own steps per s^2)
%   alpha = 2*pi * (f / M) / (200 * dt)       (shaft angular acceleration, rad/s^2)
% In this experiment acceleration and target speed rise together (both are proportional to f);
% R8F (Fig9) holds the speed fixed to separate them.
% Report style of DCmotorlab/Scripts/lab_style.m.

repo = fileparts(fileparts(mfilename('fullpath')));
if nargin < 1 || isempty(data_dir)
    data_dir = fullfile(repo, 'stepper_data', '2026-11-27_StartFromRest_R6F_Pi');
end
addpath(fullfile(fileparts(repo), 'Scripts'));            % DCmotorlab/Scripts/lab_style.m
st = lab_style(); P = st.P;

Pt = readtable(fullfile(data_dir, 'tables', 'R6F_jump_passrate.csv'));
Sm = readtable(fullfile(data_dir, 'tables', 'R6F_jump_summary.csv'));
Pt = Pt(Pt.N_Trials > 0, :);
dt = 1e-3; spr = 200;
cols = [P.cat(1, :); P.cat(2, :)];
names = {'Full step', 'Half step (1/2)'};
alpha = @(f_full) 2 * pi * f_full / (spr * dt);              % rad/s^2

fig = st.fig('R6F acceleration (log)', 17, 12.5);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(1, 2);
n_lo = min(Pt.N_Trials); n_hi = max(Pt.N_Trials);

ax1 = nexttile(tl); st.axes(ax1);
ax2 = nexttile(tl); st.axes(ax2);
for dm = 1:2
    Q = sortrows(Pt(Pt.Drive_Mode == dm, :), 'Freq_Hz');
    y = 100 * Q.Pass_Rate;
    h(dm) = st.series(ax1, Q.Freq_Hz / dt, y, cols(dm, :));
    st.series(ax2, alpha(Q.FullStep_Hz), y, cols(dm, :));
end
for ax = [ax1 ax2]
    set(ax, 'XScale', 'log', 'XMinorTick', 'on');
    ylim(ax, [-5 105]); yticks(ax, 0:25:100);
    ylabel(ax, 'Trials that started (%)');
    yline(ax, 50, ':', 'Color', P.ink2, 'LineWidth', 1);
end
xlim(ax1, [7e4 7e6]); xticks(ax1, 10 .^ (5:6)); xticklabels(ax1, {'10^{5}', '10^{6}'});
xlabel(ax1, 'Jump acceleration a = f / dt (steps/s^2, log), dt = 1 ms');
xlim(ax2, [2.5e3 1.1e5]); xticks(ax2, 10 .^ (4:5)); xticklabels(ax2, {'10^{4}', '10^{5}'});
xlabel(ax2, 'Shaft angular acceleration \alpha = 2\pi (f/M) / (200 dt) (rad/s^2, log)');

f50 = Sm.F50_Fit_Hz; M = Sm.Microstep_M;
st.title(ax1, '(a) Jump from rest (0 Hz to f in one 1 ms step), step rate', ...
    sprintf('n = %d-%d per point; 50 %% start at a = %s (Full) and %s steps/s^2 (Half)', ...
    n_lo, n_hi, sci(f50(1) / dt), sci(f50(2) / dt)));
st.title(ax2, '(b) The same jumps as shaft angular acceleration', ...
    sprintf('50 %% start at %s rad/s^2 (Full) and %s rad/s^2 (Half); speed rises with a here (see Fig9)', ...
    sci(alpha(f50(1) / M(1))), sci(alpha(f50(2) / M(2)))));
st.legendBelow(tl, ax1, h, names, '', 2);

fig_dir = fullfile(data_dir, 'figures');
if ~isfolder(fig_dir), mkdir(fig_dir); end
out_png = st.save(fig, fig_dir, 'Fig10_R6F_vs_jump_acceleration_log');
fprintf('Saved %s\n', out_png);
end

function s = sci(v)
% 6.0\times10^{5} style (TeX) for subtitles.
e = floor(log10(v));
s = sprintf('%.1f\\times10^{%d}', v / 10 ^ e, e);
end

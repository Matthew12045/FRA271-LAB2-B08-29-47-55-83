function out = duty_characteristic_figures(figDir)
%DUTY_CHARACTERISTIC_FIGURES  Motor characteristic curves, one set per PWM duty.
%
%   out = duty_characteristic_figures() writes two figures for every PWM
%   duty that has stall recordings (10 % to 100 %) to ../Figures/round1/per_duty
%   (rig as in round 1) and again to ../Figures/round2/per_duty (rig as in
%   round 2); out(1) and out(2) hold the two sets:
%
%     D<duty>_characteristic_curves.png   speed, current, output power and
%                                         efficiency against torque (four panels,
%                                         as report_16 / F04 for 12 V)
%     D<duty>_performance_chart.png       the same curves on one chart in the
%                                         datasheet's units (g cm, rpm, mA, mW, %),
%                                         as report_20 for 12 V
%
%   and per_duty_summary.csv with the numbers of every duty.
%
%   Data: the stall point is the mean of the stall recordings at that duty
%   (../Data/Round1/2026-11-18_Stall); the no-load point is the mean of the no-load
%   steps at that duty, of round 1 (the rig as it was when stall was measured)
%   or of round 2 (21 Nov 2026, run in reverse, taken as magnitudes; the rig
%   had less friction). Stall was only recorded in round 1, so the round 2
%   set pairs the round 2 no-load point with the round 1 stall point.
%   Both are pooled over the PWM frequencies that have stall recordings.
%   The curves are straight lines between the two points:
%   speed falls from the no-load speed to 0 and current rises from the
%   no-load current to the stall current as torque goes from 0 to stall.
%   Electrical input power is duty x 12 V x mean current (12 V nominal).
%
%   A duty is skipped when the motor does not turn at no load (mean speed
%   under 5 rad/s), the load cell reads no torque, or the stall current is
%   not above the no-load current: there is no curve to draw. out.skipped
%   lists them.
%
%   The four-panel figures use lab_style; the chart keeps the datasheet
%   look of report_20. The step tables come from the cache of
%   round2_figures (Figures/round2/noload_bipolar/round2_tables.mat).

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(figDir), figDir = fullfile(here, '..', 'Figures', 'round1', 'per_duty'); end
if ~exist(figDir, 'dir'), mkdir(figDir); end
cfg.vBus = 12; cfg.armM = 0.115 - 0.015 / 2; cfg.figDir = figDir; cfg.st = lab_style();

cache = fullfile(here, '..', 'Figures', 'round2', 'noload_bipolar', 'round2_tables.mat');
if exist(cache, 'file'), L = load(cache, 'D'); D = L.D; else, r2 = round2_figures(); D = r2.tables; end
T  = stall_runs([], cfg.armM);
stallFreqs = unique(T.freqHz);                               % the PWM frequencies that have stall recordings
S1 = D.nl1; S1.duty = round(S1.duty);
S2 = D.nl2; S2.duty = abs(round(S2.duty)); S2.speed = abs(S2.speed); S2.current = abs(S2.current);   % run in reverse
sets = struct('S', {S1(ismember(S1.freqHz, stallFreqs), :), S2(ismember(S2.freqHz, stallFreqs), :)}, ...
    'dir', {figDir, fullfile(here, '..', 'Figures', 'round2', 'per_duty')}, ...
    'title', {'%s, round 1', 'no load of round 2, stall of round 1'}, ...
    'points', {'no load round 1 (n = %d), stall round 1 (n = %d)', 'no load round 2 (n = %d), stall round 1 (n = %d)'}, ...
    'chart', {'', ', round 2 no load'});
freqText = sprintf('PWM %s to %s', cfg.st.freqLabel(min(stallFreqs)), cfg.st.freqLabel(max(stallFreqs)));
duties = unique(T.duty(T.duty > 0))';

for r = 1:2
    cfg.figDir = sets(r).dir;
    if ~exist(cfg.figDir, 'dir'), mkdir(cfg.figDir); end
    cfg.titleText = sprintf(sets(r).title, freqText); cfg.pointText = sets(r).points; cfg.chartText = sets(r).chart;
    cfg.freqText = freqText;
    files = {}; rows = {}; skipped = table();
    for d = duties
        e = endpoints(sets(r).S, T, d, []);
        if ~(e.wNL >= 5 && e.tS > 0 && e.iS > e.iNL)
            skipped = [skipped; table(d, e.wNL, e.iNL, e.tS, e.iS, 'VariableNames', ...
                {'duty', 'noloadSpeed', 'noloadCurrent', 'stallTorque', 'stallCurrent'})]; %#ok<AGROW>
            continue
        end
        c = charCurve(e, cfg.vBus, d);
        files{end + 1} = figFourPanels(e, c, d, cfg); %#ok<AGROW>
        files{end + 1} = figChart(c, d, cfg);         %#ok<AGROW>
        rows{end + 1} = summaryRow(e, c, d, cfg);     %#ok<AGROW>
    end
    S = vertcat(rows{:});
    writetable(S, fullfile(cfg.figDir, 'per_duty_summary.csv'));
    out(r).files = files; out(r).summary = S; out(r).skipped = skipped; %#ok<AGROW>
end
end

% ================================================================ figures

function file = figFourPanels(e, c, d, cfg)
st = cfg.st; P = st.P;
V = d / 100 * cfg.vBus;
k = c.atEta; [pMax, kp] = max(c.pOut);
tone = {P.blue, P.orange, P.green, P.violet};
yv = {c.w, c.i, c.pOut, 100 * c.eta};
yText = {'Speed (rad/s)', 'Current (A)', 'Output power (W)', 'Efficiency (%)'};
main = {'(a) Speed', '(b) Current', '(c) Output power, \tau\omega', sprintf('(d) Efficiency, \\tau\\omega / (%.1f V \\times I)', V)};
sub  = {sprintf('No load %.0f rad/s, stall %.3f N m', e.wNL, e.tS), ...
        sprintf('No load %.2f A, stall %.2f A', e.iNL, e.iS), ...
        sprintf('Peak %.2f W at %.3f N m', pMax, c.tau(kp)), ...
        sprintf('Peak %.1f %% at %.3f N m, %.0f rad/s, %.2f A', 100 * c.etaMax, c.tau(k), c.w(k), c.i(k))};

fig = st.fig(sprintf('D%03d', d), 17, 14.5);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, sprintf('Motor characteristic at %d %% duty (%.1f V), %s', d, V, cfg.titleText), ...
    'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
ax = gobjects(1, 4);
for i = 1:4
    ax(i) = nexttile(tl); st.axes(ax(i));
    hBest = xline(ax(i), c.tau(k), ':', 'Color', P.ink2, 'LineWidth', 1);
    st.curve(ax(i), c.tau, yv{i}, tone{i}, 1.6);
    xlim(ax(i), [0 max(1.06 * e.tS, e.tS + 1.4 * e.tSsd)]); ylabel(ax(i), yText{i});
    if i <= 2, ax(i).XTickLabel = {}; else, xlabel(ax(i), 'Torque (N m)'); end
    st.title(ax(i), main{i}, sub{i});
end
% measured end points, bars: +-1 SD between the recordings
errorbar(ax(1), 0, e.wNL, e.wNLsd, 'Color', tone{1}, 'LineWidth', 0.9, 'CapSize', 3);
st.points(ax(1), 0, e.wNL, tone{1});
errorbar(ax(1), e.tS, 0, e.tSsd, 'horizontal', 'Color', tone{1}, 'LineWidth', 0.9, 'CapSize', 3);
st.points(ax(1), e.tS, 0, tone{1});
errorbar(ax(2), 0, e.iNL, e.iNLsd, 'Color', tone{2}, 'LineWidth', 0.9, 'CapSize', 3);
st.points(ax(2), 0, e.iNL, tone{2});
errorbar(ax(2), e.tS, e.iS, e.iSsd, e.iSsd, e.tSsd, e.tSsd, 'Color', tone{2}, 'LineWidth', 0.9, 'CapSize', 3);
st.points(ax(2), e.tS, e.iS, tone{2});
st.points(ax(3), c.tau(kp), pMax, tone{3});
st.points(ax(4), c.tau(k), 100 * c.etaMax, tone{4});
ylim(ax(1), [0 1.2 * (e.wNL + e.wNLsd)]); ylim(ax(2), [0 1.15 * (e.iS + e.iSsd)]);
ylim(ax(3), [0 1.2 * pMax]); ylim(ax(4), [0 1.25 * 100 * c.etaMax]);
hPoint = plot(ax(4), NaN, NaN, 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', P.ink2, 'MarkerEdgeColor', 'none');
st.legendBelow(tl, ax(4), [hPoint hBest], {sprintf(['Measured points \\pm1 SD: ' cfg.pointText ', %s'], e.nNoload, e.nStall, cfg.freqText), ...
    'Torque of maximum efficiency'}, '', 1);
file = st.save(fig, cfg.figDir, sprintf('D%03d_characteristic_curves', d));
end

function file = figChart(c, d, cfg)
% The curves of one duty on one chart in the datasheet's units. Speed uses
% the left axis; current, power and efficiency are drawn against their own
% dotted axes to the right. Every axis has nine intervals, so all share the
% grid lines; the axis tops are chosen for each duty.
st = cfg.st; P = st.P;
V = d / 100 * cfg.vBus;
gcm = 1 / 9.80665e-5;                           % g cm per N m
rpm = 60 / (2 * pi);
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
col  = {hex('#22628a'), hex('#cc1d1d'), hex('#c9c0b3'), hex('#3b8a2f')};
lw   = [2.2 2.2 3.0 2.4];
x    = c.tau * gcm;
y    = {c.w * rpm, 1000 * c.i, 1000 * c.pOut, 100 * c.eta};
step = cellfun(@(v) niceStep(1.02 * max(v), 9), y);    % 2 % headroom, so no curve touches the top
top  = 9 * step;
xStep = niceStep(max(x), 5); xTop = 5 * xStep;
scale = top(1) ./ top;                          % maps each quantity onto the speed axis
key  = {'Speed', 'Current', 'Power (Out)', 'Efficiency'};
axLabel = {'Speed  (rpm)', 'Current (mA)', 'Power (mW)', 'Efficiency (%)'};
sans = 'Arial';

fig = st.fig(sprintf('D%03d chart', d), 17, 10);
ax = axes(fig, 'Position', [0.1 0.13 0.46 0.66], 'Color', 'w', 'Box', 'off', 'FontName', sans, 'FontSize', 8, ...
    'TickDir', 'out', 'TickLength', [0.01 0.01], 'XColor', P.ink, 'YColor', P.ink, 'LineWidth', 0.7, ...
    'XLim', [0 xTop], 'YLim', [0 top(1)], 'XTick', xStep:xStep:xTop, 'YTick', step(1):step(1):top(1), 'Layer', 'bottom', ...
    'XGrid', 'on', 'YGrid', 'on', 'GridColor', P.grid, 'GridAlpha', 1, 'GridLineStyle', '-');
hold(ax, 'on');
xtickformat(ax, '%g'); ytickformat(ax, '%g');

h = gobjects(1, 4);
for i = [3 4 1 2]                               % power underneath, as on the datasheet
    h(i) = plot(ax, x, y{i} * scale(i), '-', 'Color', col{i}, 'LineWidth', lw(i));
end

% right-hand axes: dotted lines with labels on their right, at the plot edge and two offsets beyond it
off = [0 0.205 0.41] * xTop;
for j = 1:3
    i = j + 1; xa = xTop + off(j);
    line(ax, [xa xa], [0 top(1)], 'LineStyle', ':', 'Color', P.ink, 'LineWidth', 0.9, 'Clipping', 'off');
    for v = step(i):step(i):top(i)
        yv = v * scale(i);
        line(ax, xa - [0.012 0] * xTop, [yv yv], 'Color', P.ink, 'LineWidth', 0.6, 'Clipping', 'off');
        text(ax, xa + 0.008 * xTop, yv, sprintf('%g', v), 'FontName', sans, 'FontSize', 8, 'Color', P.ink, ...
            'VerticalAlignment', 'middle', 'Clipping', 'off');
    end
    text(ax, xa + off(2) * 0.72, 0, axLabel{i}, 'Rotation', 90, 'FontName', sans, 'FontSize', 8.5, ...
        'Color', P.ink, 'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', 'Clipping', 'off');
end

ylabel(ax, axLabel{1}, 'FontName', sans, 'FontSize', 8.5, 'Color', P.ink);
ax.YLabel.Units = 'normalized'; ax.YLabel.Position(1:2) = [-0.135 0]; ax.YLabel.HorizontalAlignment = 'left';
xlabel(ax, 'Torque  (g\cdotcm)', 'FontName', sans, 'FontSize', 8.5, 'Color', P.ink);
ax.XLabel.Units = 'normalized'; ax.XLabel.Position(1) = 0; ax.XLabel.HorizontalAlignment = 'left';
title(ax, ['DC Motor Performance' cfg.chartText], 'FontName', sans, 'FontWeight', 'normal', 'FontSize', 10, 'Color', P.ink);
ax.TitleHorizontalAlignment = 'right';

lg = legend(ax, h, key, 'Box', 'off', 'FontName', sans, 'FontSize', 8, 'TextColor', P.ink, 'Units', 'normalized');
lg.ItemTokenSize = [16 10];
lg.Position(1:2) = [0.965 - lg.Position(3), 0.92 - lg.Position(4)];
annotation(fig, 'textbox', [0.01 0.88 0.8 0.11], 'String', ...
    sprintf('DC Motor Performance Characteristics, %d %% duty (%.3g V)', d, V), ...
    'EdgeColor', 'none', 'FontName', 'Times New Roman', 'FontSize', 13, 'FontWeight', 'bold', 'Color', P.ink, ...
    'VerticalAlignment', 'middle');
file = st.save(fig, cfg.figDir, sprintf('D%03d_performance_chart', d));
end

% ================================================================ data

function r = summaryRow(e, c, d, cfg)
gcm = 1 / 9.80665e-5; rpm = 60 / (2 * pi);
k = c.atEta; [pMax, kp] = max(c.pOut);
r = table(d, d / 100 * cfg.vBus, e.nNoload, e.nStall, e.wNL, e.wNL * rpm, e.iNL, e.tS, e.tS * gcm, e.iS, ...
    pMax, c.tau(kp), 100 * c.etaMax, c.tau(k), c.w(k), c.i(k), c.pOut(k), 'VariableNames', ...
    {'duty_pct', 'mean_V', 'n_noload', 'n_stall', 'noload_rad_s', 'noload_rpm', 'noload_A', 'stall_Nm', 'stall_gcm', 'stall_A', ...
     'max_power_W', 'torque_at_max_power_Nm', 'max_efficiency_pct', 'torque_at_max_eff_Nm', 'speed_at_max_eff_rad_s', ...
     'current_at_max_eff_A', 'power_at_max_eff_W'});
end

function s = niceStep(vMax, n)
% Smallest "round" step with n steps reaching vMax.
need = vMax / n;
base = 10 ^ floor(log10(need));
nice = [1 1.5 2 2.5 3 4 5 6 8 10] * base;
s = nice(find(nice >= need * (1 - 1e-9), 1));
end

function e = endpoints(S, T, duty, freqHz)
% Measured no-load point (speed, current) and stall point (torque, current)
% at one duty; freqHz = [] pools every PWM frequency.
ns = S(S.duty == duty, :);
st = T(T.duty == duty, :);
if ~isempty(freqHz)
    ns = ns(ns.freqHz == freqHz, :);
    st = st(st.freqHz == freqHz, :);
end
if isempty(ns), [e.wNL, e.wNLsd, e.iNL, e.iNLsd] = deal(NaN);
else, e.wNL = mean(ns.speed); e.wNLsd = std(ns.speed); e.iNL = mean(ns.current); e.iNLsd = std(ns.current);
end
e.tS = mean(st.torque); e.tSsd = std(st.torque);
e.iS = mean(st.current); e.iSsd = std(st.current);
e.nNoload = height(ns); e.nStall = height(st);
end

function c = charCurve(e, vBus, duty)
% Straight lines between the no-load and the stall point:
% speed falls from wNL to 0 and current rises from iNL to iS as torque goes from 0 to tS.
c.tau = linspace(0, max(e.tS, 0), 401)';
x = c.tau / max(e.tS, eps);
c.w = max(e.wNL, 0) * (1 - x);
c.i = e.iNL + (e.iS - e.iNL) * x;
c.pOut = c.tau .* c.w;
c.pIn  = duty / 100 * vBus * c.i;
c.eta  = c.pOut ./ c.pIn;
[c.etaMax, c.atEta] = max(c.eta);
end

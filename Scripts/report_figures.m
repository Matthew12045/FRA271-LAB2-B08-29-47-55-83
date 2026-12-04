function out = report_figures(dataDir, figDir, only, stallDir)
%REPORT_FIGURES  Report figures for Lab 2.1 from the no-load recordings.
%
%   out = report_figures() reads ../Data/Round1/2026-11-18_Noload/Noload_*.mat and writes one PNG
%   per figure (300 dpi, 17 cm wide, white background) to
%   ../Figures/round1/noload_stall, plus noload_summary.csv with the numbers behind the
%   duty and frequency plots.
%
%   report_figures(dataDir, figDir, [2 3]) makes figures 2 and 3 only.
%   report_figures(dataDir, figDir, only, stallDir) reads the stall
%   recordings from another folder.
%
%   Figures
%    1  one run: duty command, speed, current, settled windows
%    2  speed against duty and PWM frequency
%    3  current against duty and PWM frequency
%    4  start-up: speed at low duty, every run, per PWM frequency
%    5  drift: speed and current at 100 % duty against time of recording
%    6  armature resistance and back-EMF constant from the no-load data
%    7  current signal conditioning: ADC counts and amps, zero offset, low-pass filter
%    8  speed in the time domain at four PWM frequencies
%    9  speed amplitude spectrum (FFT) at every PWM frequency
%   10  Bode plot of the low-pass filter candidates
%   11  raw and filtered speed in the time domain
%   12  speed spectrum before and after the filter
%   13  speed ripple before and after the filter, per duty
%
%   Figures from the stall recordings (../Data/Round1/2026-11-18_Stall, see stall_runs)
%   14  stall current at every duty, with the window where the load cell was read
%   15  torque constant Kt from stall torque against stall current
%   16  motor characteristic curves at 12 V: speed, current, power, efficiency against torque
%   17  speed-torque lines at several duties, at 200 Hz and 20 kHz
%   18  stall torque and stall current against duty and PWM frequency
%   19  maximum efficiency against duty and PWM frequency
%   20  the 12 V curves of figure 16 on one chart with four y axes, in the
%       style of the Lecture 11 performance chart (g cm, rpm, mA, mW, %)
%   21  residual of the no-load speed (rpm): measured minus (V - R I) / K_b with
%       R and K_b of figure 6, against fitted speed and against time of recording
%   It also writes stall_summary.csv and spec_comparison_HG37-060-AA-00.csv
%   (measured values against the Nidec HG37-060-AA-00 datasheet).
%
%   out holds the step tables and the numbers printed on the figures.
%
%   Assumptions: the motor supply is taken as 12 V (the nominal setting of
%   the step-down converter). It was not measured. Figures 6, 16, 18 and 19
%   use it. The characteristic curves are straight lines between the
%   measured no-load point and the measured stall point of the same duty
%   and PWM frequency; electrical input power is duty x 12 V x current.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir), dataDir = data_session_dir('Noload', '2026-11-18'); end
if nargin < 2 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'noload_stall'); end
if nargin < 3 || isempty(only),    only    = 1:21; end
if nargin < 4 || isempty(stallDir), stallDir = data_session_dir('Stall', '2026-11-18'); end
if ~exist(figDir, 'dir'), mkdir(figDir); end

cfg.fs    = 1000;      % Hz, one sample per millisecond from the board
cfg.vBus  = 12;        % V, nominal motor supply (not measured)
cfg.fc    = 10;        % Hz, chosen low-pass cut-off
cfg.duty  = 50;        % %, duty used for the frequency-domain figures
cfg.armM  = 0.115 - 0.015 / 2;   % m, torque arm, shaft centre to load cell contact (115 mm - 15/2 mm)
cfg.dataDir = dataDir;
cfg.figDir  = figDir;

[S, G, info] = noload_steps(dataDir);
P = palette();
out.steps = S; out.summary = G; out.info = info; out.files = {};
writetable(G, fullfile(figDir, 'noload_summary.csv'));

if any(only > 13)
    [cfg.stall, cfg.stallInfo] = stall_runs(stallDir, cfg.armM);
    cfg.stallGroups = stallGroups(cfg.stall, S, cfg);
    out.stall = cfg.stall; out.stallSummary = cfg.stallGroups; out.stallInfo = cfg.stallInfo;
    writetable(cfg.stallGroups, fullfile(figDir, 'stall_summary.csv'));
end

makers = {@fig01_run, @fig02_speed, @fig03_current, @fig04_startup, @fig05_drift, @fig06_constants, ...
    @fig07_conditioning, @fig08_timeZoom, @fig09_spectra, @fig10_bode, @fig11_filterTime, ...
    @fig12_filterSpectrum, @fig13_filterRipple, @fig14_stallRecording, @fig15_torqueConstant, ...
    @fig16_characteristic, @fig17_speedTorqueByDuty, @fig18_stallByDuty, @fig19_efficiency, ...
    @fig20_performanceChart, @fig21_speedResidual};
for k = only(:)'
    [file, res] = makers{k}(S, cfg, P);
    out.files{end+1} = file;
    out.(sprintf('fig%02d', k)) = res;
    fprintf('%s\n', file);
end
end

%% Figure 1: one run
function [file, res] = fig01_run(S, cfg, P)
rows = S(S.freqHz == 5000 & S.stepsInRun == 14 & S.run == 1, :);
r = getRun(cfg.dataDir, rows.file(1));
cur = r.current; cur(r.adc < 100) = NaN;       % first sample, before the board answers

fig = newFig('report_01', 17, 13.5);
tl = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
series = {r.duty, r.speed, cur};
yText  = {'Duty (%)', 'Speed (rad/s)', 'Current (A)'};
main   = {'(a) Duty command', '(b) Motor speed', '(c) Motor current'};
sub    = {sprintf('PWM %s, no load: 2 s idle, then %d steps of 8 s', freqLabel(r.freqHz), height(rows)), ...
          'Shaded: settled window of each step (last 4.4 s), used for the mean and the ripple', ...
          sprintf('Re-zeroed with the idle reading of the same run. The braking spike at the stop (%.1f A) is off the scale', min(cur))};
width  = [1.3 0.45 0.45];
tone   = {P.ink2, freqColor(P, r.freqHz), freqColor(P, r.freqHz)};   % command grey, measurements in the run's colour
for i = 1:3
    ax = nexttile(tl); styleAxes(ax, P);
    xregion(ax, rows.tStart, rows.tEnd, 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
    plot(ax, r.t, series{i}, 'Color', tone{i}, 'LineWidth', width(i));
    xlim(ax, [0 r.t(end)]); ylabel(ax, yText{i});
    panelTitle(ax, P, main{i}, sub{i});
    if i < 3, ax.XTickLabel = {}; end
end
ylim(nexttile(tl, 1), [0 105]);
ylim(ax, [-0.2 1.5]);
xlabel(ax, 'Time (s)');
file = saveFig(fig, cfg.figDir, 'report_01_noload_run_example');
res.file = rows.file(1);
end

%% Figure 2: speed against duty and PWM frequency
function [file, res] = fig02_speed(S, cfg, P)
[file, res] = dutyFrequencyFigure(S, cfg, P, 'speed', 'Speed (rad/s)', 'Speed ripple, SD (rad/s)', ...
    [30 50 70 90], 'northwest', 'report_02_speed_vs_duty_and_frequency');
end

%% Figure 3: current against duty and PWM frequency
function [file, res] = fig03_current(S, cfg, P)
[file, res] = dutyFrequencyFigure(S, cfg, P, 'current', 'Current (A)', 'Current ripple, SD (A)', ...
    [30 50 90], 'southeast', 'report_03_current_vs_duty_and_frequency');
end

function [file, res] = dutyFrequencyFigure(S, cfg, P, var, yText, rippleText, dutyLines, legendPlace, name)
% (a) var against duty, one line per PWM frequency recorded with all 14 duty levels.
% (b) var against PWM frequency at a few duties. (c) ripple against PWM frequency.
A  = S(S.stepsInRun == 14, :);                 % 14 duty levels in one run
B  = S(S.stepsInRun >= 9, :);                  % leaves out the first 5-level batch
GA = groupSteps(A); GB = groupSteps(B);
freqA = unique(A.freqHz)'; freqB = unique(B.freqHz)';
isA = ismember(freqB, freqA);
sdVar = [var 'SD']; ripVar = [var 'Ripple'];

fig = newFig(name, 17, 16);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) against duty
ax = nexttile(tl, [1 2]); styleAxes(ax, P);
h = gobjects(1, numel(freqA));
for i = 1:numel(freqA)
    g = GA(GA.freqHz == freqA(i), :);
    c = freqColor(P, freqA(i));
    errorbar(ax, g.duty, g.(var), g.(sdVar), 'LineStyle', 'none', 'Color', c, 'LineWidth', 0.9, 'CapSize', 3);
    h(i) = plot(ax, g.duty, g.(var), '-o', 'Color', c, 'LineWidth', 1.4, ...
        'MarkerSize', 4.5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'w');
end
xlim(ax, [0 104]); xticks(ax, 0:10:100); xlabel(ax, 'Duty (%)'); ylabel(ax, yText);
yl = ylim(ax); ylim(ax, [0 yl(2)]);
lg = legend(ax, h, arrayfun(@freqLabel, freqA, 'UniformOutput', false), 'Location', legendPlace, ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
title(lg, 'PWM frequency', 'FontWeight', 'normal', 'Color', P.ink2);
nRuns = unique(GA.n)';
panelTitle(ax, P, ['(a) ' strtok(yText, ' ') ' against duty'], ...
    sprintf('No load, mean of %s runs; bars: \\pm1 SD between runs', mat2str(nRuns)));
if strcmp(var, 'speed')
    m = A.duty >= 30;
    fit = polyfit(A.duty(m), A.speed(m), 1);
    text(ax, 56, 0.2 * yl(2), sprintf(['Straight line through 30 to 100 %% duty:\n%.2f rad/s per %% duty, ' ...
        'crossing zero at %.1f %% duty'], fit(1), -fit(2) / fit(1)), 'FontSize', 8, 'Color', P.ink2);
end

% (b) against PWM frequency
ax = nexttile(tl); styleAxes(ax, P); logFrequencyAxis(ax, freqB);
for d = dutyLines
    g = GB(GB.duty == d, :);
    plot(ax, g.freqHz, g.(var), '-', 'Color', P.muted, 'LineWidth', 1);
    frequencyMarkers(ax, P, g.freqHz, g.(var), isA);
    text(ax, max(freqB) * 1.25, g.(var)(end), sprintf('%d %%', d), 'FontSize', 8, 'Color', P.ink2, ...
        'VerticalAlignment', 'middle');
end
ylabel(ax, yText); xlabel(ax, 'PWM frequency (Hz)');
yl = ylim(ax); ylim(ax, [0 yl(2)]);
hA = plot(ax, NaN, NaN, 'o', 'MarkerSize', 5, 'MarkerFaceColor', P.ink2, 'MarkerEdgeColor', 'w');
hB = plot(ax, NaN, NaN, 'o', 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink2, 'LineWidth', 1.2);
lg = legend(ax, [hA hB], {batchLabel(A), batchLabel(B(B.stepsInRun == 9, :))}, 'Location', 'southoutside', ...
    'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 7.5, 'TextColor', P.ink);
lg.ItemTokenSize = [8 8];
panelTitle(ax, P, ['(b) ' strtok(yText, ' ') ' against PWM frequency'], 'Labels: duty. Colour: PWM frequency, as in (a)');

% (c) ripple against PWM frequency
ax = nexttile(tl); styleAxes(ax, P); logFrequencyAxis(ax, freqB);
common = [25 30 35 50 70 90];
lo = arrayfun(@(f) min(GB.(ripVar)(GB.freqHz == f & ismember(GB.duty, common))), freqB);
hi = arrayfun(@(f) max(GB.(ripVar)(GB.freqHz == f & ismember(GB.duty, common))), freqB);
hBand = fill(ax, [freqB fliplr(freqB)], [lo fliplr(hi)], P.shade, 'EdgeColor', 'none');
g = GB(GB.duty == cfg.duty, :);
hLine = plot(ax, g.freqHz, g.(ripVar), '-', 'Color', P.muted, 'LineWidth', 1.2);
frequencyMarkers(ax, P, g.freqHz, g.(ripVar), isA);
yl = ylim(ax); ylim(ax, [0 yl(2)]);
ylabel(ax, rippleText); xlabel(ax, 'PWM frequency (Hz)');
legend(ax, [hLine hBand], {sprintf('%d %% duty', cfg.duty), 'range, 25 to 90 % duty'}, 'Location', 'northeast', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
panelTitle(ax, P, '(c) Ripple against PWM frequency', 'SD inside the settled window');

file = saveFig(fig, cfg.figDir, name);

% Straight line through the turning range, all 14-level runs together (printed on panel a).
if strcmp(var, 'speed')
    res.slopeRadPerSecPerPct = fit(1);
    res.dutyAxisIntercept = -fit(2) / fit(1);
end
res.lineFrequencies = freqA;
res.byFrequency = GB(ismember(GB.duty, [dutyLines cfg.duty]), :);
end

%% Figure 4: start-up
function [file, res] = fig04_startup(S, cfg, P)
freqs = unique(S.freqHz)';
moving = 1;                                    % rad/s, counted as turning above this
fig = newFig('report_04', 17, 10.5);
tl = tiledlayout(fig, 2, 4, 'TileSpacing', 'compact', 'Padding', 'compact');
res = table('Size', [numel(freqs) 3], 'VariableTypes', {'double', 'double', 'double'}, ...
    'VariableNames', {'freqHz', 'firstMotionDuty', 'everyRunDuty'});
for i = 1:numel(freqs)
    s = S(S.freqHz == freqs(i) & S.duty <= 35, :);
    g = groupSteps(s);
    duties = g.duty';
    anyMove = arrayfun(@(d) any(s.speed(s.duty == d) > moving), duties);
    allMove = arrayfun(@(d) all(s.speed(s.duty == d) > moving), duties);
    first = duties(find(anyMove, 1));
    every = duties(find(~allMove, 1, 'last') + 1);
    if all(allMove), every = duties(1); end
    res(i, :) = {freqs(i), first, every};

    ax = nexttile(tl); styleAxes(ax, P);
    c = freqColor(P, freqs(i));
    plot(ax, g.duty, g.speed, '-', 'Color', c, 'LineWidth', 1.3);
    jitter = (s.run - 3) * 0.5;                % spread the runs of one duty sideways
    plot(ax, s.duty + jitter, s.speed, 'o', 'MarkerSize', 3, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', c, 'LineWidth', 0.8);
    xlim(ax, [1.5 38.5]); ylim(ax, [-3 62]); xticks(ax, 5:10:35); yticks(ax, 0:20:60);
    if mod(i - 1, 4) ~= 0, ax.YTickLabel = {}; end
    if i <= 4, ax.XTickLabel = {}; end
    panelTitle(ax, P, freqLabel(freqs(i)));
    text(ax, 3, 58, sprintf('first motion %g %%\nevery run %g %%', first, every), 'FontSize', 7.5, ...
        'Color', P.ink2, 'VerticalAlignment', 'top');
end
xlabel(tl, 'Duty (%)', 'FontSize', 9, 'Color', P.ink2);
ylabel(tl, 'Settled speed (rad/s)', 'FontSize', 9, 'Color', P.ink2);
title(tl, 'Start-up at each PWM frequency: one dot per run, line through the mean', ...
    'FontSize', 9.5, 'FontWeight', 'bold', 'Color', P.ink);
subtitle(tl, sprintf(['first motion: lowest duty at which any run turns faster than %g rad/s.   ' ...
    'every run: lowest duty from which all runs do'], moving), 'FontSize', 8, 'Color', P.ink2);
file = saveFig(fig, cfg.figDir, 'report_04_startup_by_frequency');
end

%% Figure 5: drift over the night
function [file, res] = fig05_drift(S, cfg, P)
% Runs in the order they were recorded, one group per series of runs.
s = sortrows(S(S.duty == 100, :), 'saved');
[~, firstOfFreq] = unique(s.freqHz, 'stable');
freqs = s.freqHz(firstOfFreq)';               % series in order of recording
x = zeros(height(s), 1); centre = zeros(size(freqs)); label = cell(size(freqs)); next = 1;
for k = 1:numel(freqs)
    idx = find(s.freqHz == freqs(k));
    x(idx) = next + (0:numel(idx) - 1);
    centre(k) = mean(x(idx));
    label{k} = sprintf('%s\\newline%s-%s', freqLabel(freqs(k)), char(min(s.saved(idx)), 'HH:mm'), char(max(s.saved(idx)), 'HH:mm'));
    next = x(idx(end)) + 2.5;                  % gap between series
end

fig = newFig('report_05', 17, 12);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
vars = {'speed', 'current'}; yText = {'Speed (rad/s)', 'Current (A)'};
main = {'(a) No-load speed at 100 % duty, one dot per run', '(b) No-load current at 100 % duty'};
sub  = {'At 100 % duty the bridge does not switch, so PWM frequency has no effect here: the spread is drift of the rig', ...
        'Runs in the order they were recorded. Below each series: PWM frequency set, and the times its files were saved'};
for i = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    for k = 1:numel(freqs)
        idx = s.freqHz == freqs(k);
        c = freqColor(P, freqs(k));
        plot(ax, x(idx), s.(vars{i})(idx), '-o', 'Color', c, 'LineWidth', 1.1, 'MarkerSize', 5, ...
            'MarkerFaceColor', c, 'MarkerEdgeColor', 'w');
    end
    set(ax, 'XLim', [0 max(x) + 1], 'XTick', centre, 'XTickLabel', label, 'XGrid', 'off', 'TickLength', [0 0]);
    ylabel(ax, yText{i});
    panelTitle(ax, P, main{i}, sub{i});
    if i == 1, ax.XTickLabel = {}; end
end
file = saveFig(fig, cfg.figDir, 'report_05_drift_at_full_duty');
res = groupsummary(s, 'freqHz', {'mean', 'std', 'min', 'max'}, {'speed', 'current'});
end

%% Figure 6: armature resistance and back-EMF constant
function [file, res] = fig06_constants(S, cfg, P)
[R, Kb, stalled, turning, V, E] = motorConstants(S, cfg);

fig = newFig('report_06', 17, 9.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

ax = nexttile(tl); styleAxes(ax, P);
freqs = unique(S.freqHz)';
for f = freqs
    m = stalled & S.freqHz == f;
    plot(ax, V(m) + (S.run(m) - 3) * 0.012, S.current(m), 'o', 'MarkerSize', 3.4, ...
        'MarkerFaceColor', freqColor(P, f), 'MarkerEdgeColor', 'w', 'LineWidth', 0.3);
end
plot(ax, [0 2.7], [0 2.7] / R, '-', 'Color', P.ink2, 'LineWidth', 1.1);
text(ax, 0.15, 1.12, sprintf('I = V / R\nR = %.2f \\Omega', R), 'FontSize', 8.5, 'Color', P.ink, 'VerticalAlignment', 'top');
xlim(ax, [0 2.8]); ylim(ax, [0 1.25]); xlabel(ax, 'Average voltage, duty \times 12 V (V)'); ylabel(ax, 'Current (A)');
panelTitle(ax, P, '(a) Motor not turning: resistance', sprintf('Steps with no motion, PWM \\geq 500 Hz, n = %d', nnz(stalled)));

ax = nexttile(tl); styleAxes(ax, P);
plot(ax, [0 230], [0 230] * Kb, '-', 'Color', P.ink2, 'LineWidth', 1.1);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    m = turning & S.freqHz == freqs(k);
    plot(ax, S.speed(m), E(m), 'o', 'MarkerSize', 3.4, 'MarkerFaceColor', freqColor(P, freqs(k)), ...
        'MarkerEdgeColor', 'w', 'LineWidth', 0.3);
    h(k) = plot(ax, NaN, NaN, 'o', 'MarkerSize', 5, 'MarkerFaceColor', freqColor(P, freqs(k)), 'MarkerEdgeColor', 'w');
end
lg = legend(ax, h, arrayfun(@freqLabel, freqs, 'UniformOutput', false), 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [8 8]; lg.Layout.Tile = 'south';
text(ax, 12, 10.2, sprintf('V \x2212 R I = K_b \\omega\nK_b = %.4f V s/rad', Kb), 'FontSize', 8.5, 'Color', P.ink, 'VerticalAlignment', 'top');
xlim(ax, [0 235]); ylim(ax, [0 11]); xlabel(ax, 'Speed (rad/s)'); ylabel(ax, sprintf('Back-EMF, V \x2212 R I (V)'));
panelTitle(ax, P, '(b) Motor turning: back-EMF constant', sprintf('All steps with motion, every PWM frequency, n = %d', nnz(turning)));

file = saveFig(fig, cfg.figDir, 'report_06_resistance_and_back_emf_constant');
res.R = R; res.Kb = Kb; res.nStalled = nnz(stalled); res.nTurning = nnz(turning);
res.residualSD = std(E(turning) - Kb * S.speed(turning));
res.KbByFrequency = arrayfun(@(f) (S.speed(turning & S.freqHz == f)' * E(turning & S.freqHz == f)) / ...
    (S.speed(turning & S.freqHz == f)' * S.speed(turning & S.freqHz == f)), unique(S.freqHz)');
end

%% Figure 7: current signal conditioning
function [file, res] = fig07_conditioning(S, cfg, P)
% One panel per step: (a) raw counts and their value in amps, (b) the zero offset, (c) the low-pass filter.
rows = S(S.freqHz == 1000 & S.stepsInRun == 14 & S.run == 1, :);
r = getRun(cfg.dataDir, rows.file(1));
ok = r.adc > 100;                              % drops the first sample, before the board answers
after  = freqColor(P, r.freqHz);               % signal after the step
before = 1 - 0.5 * (1 - after);                % the same colour, paler: signal before the step
[b, a] = butter(2, cfg.fc / (cfg.fs / 2));
x = r.current; x(~ok) = 0;
filtered = filter(b, a, x);
idle = r.t > 0.5 & r.t < 1.9;

fig = newFig('report_07', 17, 12);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) raw reading while the motor is not turning, each level labelled with its value in amps
stalled = rows(rows.duty <= 15, :);
tEnd = stalled.tEnd(end) + 0.1;
show = ok & r.t <= tEnd;
ax = nexttile(tl, [1 2]); styleAxes(ax, P);
plot(ax, r.t(show), r.adc(show), 'Color', after, 'LineWidth', 0.6);
% The only labels: the duty of each level and what it is in amps after scaling.
text(ax, 0.3, mean(r.adc(idle)) - 3, sprintf('0 %% duty: %.2f A', mean(r.rawA(idle))), 'FontSize', 8, 'Color', P.ink2, ...
    'VerticalAlignment', 'top');
for k = 1:height(stalled)
    m = r.t >= stalled.tStart(k) & r.t <= stalled.tEnd(k);
    text(ax, stalled.tStart(k) - 3.2, mean(r.adc(m)) + 5, sprintf('%g %% duty: %.2f A', stalled.duty(k), mean(r.rawA(m))), ...
        'FontSize', 8, 'Color', P.ink2, 'VerticalAlignment', 'bottom');
end
xlim(ax, [0 tEnd]); ylim(ax, [2116 2210]); xlabel(ax, 'Time (s)'); ylabel(ax, 'ADC reading (counts)');
panelTitle(ax, P, '(a) Raw ADC reading');

% (b) zero offset, on the idle stretch
ax = nexttile(tl); styleAxes(ax, P);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.8);
hBefore = plot(ax, r.t(idle), r.rawA(idle), 'Color', before, 'LineWidth', 0.7);
hAfter  = plot(ax, r.t(idle), r.current(idle), 'Color', after, 'LineWidth', 0.7);
yr = [min([r.rawA(idle); r.current(idle)]) max([r.rawA(idle); r.current(idle)])];
xlim(ax, [0.5 1.9]); ylim(ax, yr + [-0.15 0.15] * diff(yr)); xlabel(ax, 'Time (s)'); ylabel(ax, 'Current (A)');
panelTitle(ax, P, '(b) Zero offset removed');

% (c) low-pass filter, on a stretch where the motor turns
row = rows(rows.duty == cfg.duty, :);
turn = r.t >= row.tStart + 1 & r.t < row.tStart + 1.5;
win  = r.t >= row.tStart & r.t <= row.tEnd;
ax = nexttile(tl); styleAxes(ax, P);
plot(ax, r.t(turn) - row.tStart - 1, r.current(turn), 'Color', before, 'LineWidth', 0.7);
plot(ax, r.t(turn) - row.tStart - 1, filtered(turn), 'Color', after, 'LineWidth', 1.4);
xlim(ax, [0 0.5]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Current (A)');
panelTitle(ax, P, '(c) Low-pass filtered');

lg = legend(ax, [hBefore hAfter], {'before', 'after'}, 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.Layout.Tile = 'south';

file = saveFig(fig, cfg.figDir, 'report_07_current_signal_conditioning');
res.ampPerCount = r.ampPerCount; res.adcZeroModel = r.adcZeroModel; res.idleADC = r.idleADC; res.zeroA = r.zeroA;
res.idleNoiseRawA = std(r.current(idle)); res.idleNoiseFilteredA = std(filtered(idle));
res.rippleRawA = std(r.current(win)); res.rippleFilteredA = std(filtered(win));
res.levels = table([0; stalled.duty], [mean(r.adc(idle)); arrayfun(@(k) mean(r.adc(r.t >= stalled.tStart(k) & r.t <= stalled.tEnd(k))), (1:height(stalled))')], ...
    'VariableNames', {'duty', 'adcCounts'});
res.levels.amps = r.ampPerCount * (res.levels.adcCounts - r.adcZeroModel);
end

%% Figure 8: speed in the time domain at four PWM frequencies
function [file, res] = fig08_timeZoom(S, cfg, P)
freqs = [100 200 1000 10000];
fig = newFig('report_08', 17, 14);
tl = tiledlayout(fig, numel(freqs), 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = gobjects(1, numel(freqs)); lim = [Inf -Inf];
res = table('Size', [numel(freqs) 3], 'VariableTypes', {'double', 'double', 'double'}, ...
    'VariableNames', {'freqHz', 'meanSpeed', 'rippleSD'});
for i = 1:numel(freqs)
    row = S(S.freqHz == freqs(i) & S.duty == cfg.duty & S.stepsInRun >= 9 & S.run == 1, :);
    r = getRun(cfg.dataDir, row.file(1));
    idx = r.t >= row.tStart + 1 & r.t < row.tStart + 2;
    ax(i) = nexttile(tl); styleAxes(ax(i), P);
    plot(ax(i), r.t(idx) - row.tStart - 1, r.speed(idx), 'Color', freqColor(P, freqs(i)), 'LineWidth', 0.9);
    lim = [min(lim(1), min(r.speed(idx))), max(lim(2), max(r.speed(idx)))];
    panelTitle(ax(i), P, sprintf('PWM %s', freqLabel(freqs(i))), ...
        sprintf('mean %.1f rad/s, ripple SD %.1f rad/s over the 4.4 s window', row.speed, row.speedRipple));
    if i < numel(freqs), ax(i).XTickLabel = {}; end
    res(i, :) = {freqs(i), row.speed, row.speedRipple};
end
set(ax, 'YLim', [floor(lim(1) / 10) * 10, ceil(lim(2) / 10) * 10], 'XLim', [0 1]);
xlabel(ax(end), 'Time (s)');
ylabel(tl, sprintf('Speed at %d %% duty (rad/s)', cfg.duty), 'FontSize', 9, 'Color', P.ink2);
file = saveFig(fig, cfg.figDir, 'report_08_speed_time_domain_by_pwm_frequency');
end

%% Figure 9: speed amplitude spectrum at every PWM frequency
function [file, res] = fig09_spectra(S, cfg, P)
freqs = unique(S.freqHz)';
fig = newFig('report_09', 17, 19);
tl = tiledlayout(fig, 4, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
res = table('Size', [numel(freqs) 6], 'VariableTypes', repmat({'double'}, 1, 6), ...
    'VariableNames', {'freqHz', 'meanSpeed', 'rotationHz', 'peakHz', 'peakAmplitude', 'rippleSD'});
ax = gobjects(1, numel(freqs)); top = 0; spec = cell(1, numel(freqs));
for i = 1:numel(freqs)
    rows = S(S.freqHz == freqs(i) & S.duty == cfg.duty & S.stepsInRun >= 9, :);
    [f, A] = meanSpectrum(cfg, rows, []);
    fRot = mean(rows.speed) / (2 * pi);
    [pk, ip] = max(A(f > 1));  fp = f(f > 1);
    res(i, :) = {freqs(i), mean(rows.speed), fRot, fp(ip), pk, mean(rows.speedRipple)};
    spec{i} = {f, A, fRot, height(rows)};
    top = max(top, pk);
end
for i = 1:numel(freqs)
    [f, A, fRot, n] = spec{i}{:};
    ax(i) = nexttile(tl); styleAxes(ax(i), P);
    plot(ax(i), f, A, 'Color', freqColor(P, freqs(i)), 'LineWidth', 0.8);
    yTop = 1.25 * max(A(f > 1));
    hRot = plot(ax(i), [1 2 8] * fRot, yTop * 0.96 * [1 1 1], 'v', 'MarkerSize', 4, ...
        'MarkerFaceColor', P.muted, 'MarkerEdgeColor', 'none');
    if freqs(i) <= cfg.fs / 2
        harmonics = freqs(i):freqs(i):cfg.fs / 2;
        hPwm = plot(ax(i), harmonics, yTop * 0.86 * ones(size(harmonics)), 'd', 'MarkerSize', 4.5, ...
            'MarkerFaceColor', P.ink, 'MarkerEdgeColor', 'none');
    end
    if i == 1
        lg = legend(ax(i), [hRot hPwm], {'1, 2 and 8 times the shaft rotation frequency', ...
            'PWM frequency and its harmonics (shown where below 500 Hz)'}, 'Orientation', 'horizontal', ...
            'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
        lg.Layout.Tile = 'north';
    end
    xlim(ax(i), [0 cfg.fs / 2]); ylim(ax(i), [0 yTop]);
    panelTitle(ax(i), P, sprintf('PWM %s', freqLabel(freqs(i))), ...
        sprintf('shaft turns at %.1f Hz; mean of %d runs', fRot, n));
    if i <= numel(freqs) - 2, ax(i).XTickLabel = {}; end
end
xlabel(tl, 'Frequency (Hz)', 'FontSize', 9, 'Color', P.ink2);
ylabel(tl, sprintf('Speed ripple amplitude at %d %% duty (rad/s). The vertical scale differs between panels', cfg.duty), ...
    'FontSize', 9, 'Color', P.ink2);
file = saveFig(fig, cfg.figDir, 'report_09_speed_spectrum_by_pwm_frequency');
end

%% Figure 10: Bode plot of the low-pass filter candidates
function [file, res] = fig10_bode(S, cfg, P)
f = logspace(-1, log10(0.9 * cfg.fs / 2), 700)';
turning = S.speed > 15;
band = [min(S.speed(turning)) max(S.speed(turning))] / (2 * pi);   % shaft rotation frequency, turning range

sets(1).title = sprintf('Order, cut-off %g Hz', cfg.fc);
sets(1).order = [1 2]; sets(1).fc = [cfg.fc cfg.fc];
sets(1).color = [P.orange; P.blue];
sets(1).label = {'1st order', '2nd order Butterworth'};
sets(2).title = 'Cut-off, 2nd order Butterworth';
sets(2).order = [2 2 2]; sets(2).fc = [2 cfg.fc 20];
sets(2).color = P.ramp5([1 3 5], :);
sets(2).label = arrayfun(@(x) sprintf('%g Hz', x), sets(2).fc, 'UniformOutput', false);

fig = newFig('report_10', 17, 13.5);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
res = table('Size', [0 6], 'VariableTypes', {'double', 'double', 'double', 'double', 'double', 'double'}, ...
    'VariableNames', {'order', 'fc', 'minus3dBHz', 'dBat50Hz', 'dBat100Hz', 'phaseAtRotation14HzDeg'});
axM = gobjects(1, 2); axP = gobjects(1, 2);
for c = 1:2
    axM(c) = nexttile(tl, c); styleAxes(axM(c), P);
    axP(c) = nexttile(tl, c + 2); styleAxes(axP(c), P);
    set([axM(c) axP(c)], 'XScale', 'log', 'XLim', [0.1 450], 'XTick', [0.1 1 10 100], 'XTickLabel', {'0.1', '1', '10', '100'});
    xregion(axM(c), band(1), band(2), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
    xregion(axP(c), band(1), band(2), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
    yline(axM(c), -3, '-', 'Color', P.axis, 'LineWidth', 0.6);
    h = gobjects(1, numel(sets(c).fc));
    for k = 1:numel(sets(c).fc)
        [b, a] = butter(sets(c).order(k), sets(c).fc(k) / (cfg.fs / 2));
        H = freqz(b, a, f, cfg.fs);
        mag = 20 * log10(abs(H)); ph = unwrap(angle(H)) * 180 / pi;
        h(k) = plot(axM(c), f, mag, 'Color', sets(c).color(k, :), 'LineWidth', 1.5);
        plot(axP(c), f, ph, 'Color', sets(c).color(k, :), 'LineWidth', 1.5);
        Hq = freqz(b, a, [50 100 14], cfg.fs);
        res(end + 1, :) = {sets(c).order(k), sets(c).fc(k), interp1(mag, f, -3.0103), 20 * log10(abs(Hq(1))), ...
            20 * log10(abs(Hq(2))), angle(Hq(3)) * 180 / pi}; %#ok<AGROW>
    end
    ylim(axM(c), [-80 5]); yticks(axM(c), -80:20:0); ylim(axP(c), [-190 10]); yticks(axP(c), -180:45:0);
    axM(c).XTickLabel = {};
    text(axM(c), 0.115, -3, [char(8722) '3 dB'], 'FontSize', 7.5, 'Color', P.ink2, 'VerticalAlignment', 'top');
    text(axP(c), sqrt(band(1) * band(2)), -186, 'shaft rotation', 'FontSize', 7.5, 'Color', P.ink2, ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
    legend(axM(c), h, sets(c).label, 'Location', 'southwest', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
    panelTitle(axM(c), P, sprintf('(%s) %s: gain', char('a' + c - 1), sets(c).title), ...
        sprintf('Digital filters at %g kHz sampling', cfg.fs / 1000));
    panelTitle(axP(c), P, sprintf('(%s) %s: phase', char('c' + c - 1), sets(c).title), ...
        sprintf('Band: shaft rotation while turning, %.0f to %.0f Hz', band));
    xlabel(axP(c), 'Frequency (Hz)');
end
ylabel(axM(1), 'Gain (dB)'); ylabel(axP(1), 'Phase (deg)');
axM(2).YTickLabel = {}; axP(2).YTickLabel = {};
file = saveFig(fig, cfg.figDir, 'report_10_lowpass_bode');
res = unique(res, 'rows', 'stable');
end

%% Figure 11: raw and filtered speed in the time domain
function [file, res] = fig11_filterTime(S, cfg, P)
rows = S(S.freqHz == 1000 & S.stepsInRun == 14 & S.run == 1, :);
r = getRun(cfg.dataDir, rows.file(1));
[b1, a1] = butter(1, cfg.fc / (cfg.fs / 2)); [b2, a2] = butter(2, cfg.fc / (cfg.fs / 2));
y1 = filter(b1, a1, r.speed); y2 = filter(b2, a2, r.speed);

fig = newFig('report_11', 17, 8.8);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) settled stretch
row = rows(rows.duty == cfg.duty, :);
idx = r.t >= row.tStart + 1 & r.t < row.tStart + 2; t = r.t(idx) - row.tStart - 1;
ax = nexttile(tl); styleAxes(ax, P);
h0 = plot(ax, t, r.speed(idx), 'Color', P.muted, 'LineWidth', 0.6);
h1 = plot(ax, t, y1(idx), 'Color', P.orange, 'LineWidth', 1.3);
h2 = plot(ax, t, y2(idx), 'Color', P.blue, 'LineWidth', 1.3);
win = r.steady & r.stepId == r.stepIds(r.duties == cfg.duty);
sd = [std(r.speed(win)) std(y1(win)) std(y2(win))];
xlabel(ax, 'Time (s)'); ylabel(ax, 'Speed (rad/s)');
lg = legend(ax, [h0 h1 h2], {'raw', sprintf('1st order, %g Hz', cfg.fc), sprintf('2nd order Butterworth, %g Hz', cfg.fc)}, ...
    'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.Layout.Tile = 'south';
panelTitle(ax, P, sprintf('(a) Settled at %d %% duty, PWM %s', cfg.duty, freqLabel(r.freqHz)), ...
    sprintf('Ripple SD %.2f / %.2f / %.2f rad/s (raw / 1st / 2nd order)', sd));

% (b) the stop at the end of the run, timed from the instant the board got 0 %
i0 = find(r.stepId == 99 & r.pwmEcho < 0.5 * 65535, 1);
idx = (i0 - 60):(i0 + 320); t = (idx - i0)' / cfg.fs * 1e3;
ax = nexttile(tl); styleAxes(ax, P);
plot(ax, t, r.speed(idx), 'Color', P.muted, 'LineWidth', 0.9);
plot(ax, t, y1(idx), 'Color', P.orange, 'LineWidth', 1.3);
plot(ax, t, y2(idx), 'Color', P.blue, 'LineWidth', 1.3);
start = mean(r.speed(i0 - 60:i0 - 1));
half = @(y) crossTime(t, y(idx), 0.5 * start);
t50 = [half(r.speed) half(y1) half(y2)];
xlim(ax, [-60 320]); xlabel(ax, 'Time after the board received 0 % (ms)'); ylabel(ax, 'Speed (rad/s)');
panelTitle(ax, P, '(b) Stop from 100 % duty', ...
    sprintf('Half speed after %.0f / %.0f / %.0f ms (raw / 1st / 2nd order)', t50));
file = saveFig(fig, cfg.figDir, 'report_11_lowpass_time_domain');
res.sdRawFirstSecond = sd; res.halfSpeedMs = t50; res.file = rows.file(1);
end

%% Figure 12: speed spectrum before and after the filter
function [file, res] = fig12_filterSpectrum(S, cfg, P)
freqs = [100 1000];
[b, a] = butter(2, cfg.fc / (cfg.fs / 2));
fig = newFig('report_12', 17, 8.8);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
res = table('Size', [numel(freqs) 3], 'VariableTypes', {'double', 'double', 'double'}, ...
    'VariableNames', {'freqHz', 'rippleSDraw', 'rippleSDfiltered'});
ax = gobjects(1, 2);
for i = 1:numel(freqs)
    rows = S(S.freqHz == freqs(i) & S.duty == cfg.duty & S.stepsInRun >= 9, :);
    [f, A0, sd0] = meanSpectrum(cfg, rows, []);
    [~, A1, sd1] = meanSpectrum(cfg, rows, {b, a});
    keep = f >= 0.4;
    ax(i) = nexttile(tl); styleAxes(ax(i), P);
    set(ax(i), 'XScale', 'log', 'YScale', 'log');
    xline(ax(i), cfg.fc, '-', 'Color', P.axis, 'LineWidth', 0.8);
    h0 = plot(ax(i), f(keep), A0(keep), 'Color', P.muted, 'LineWidth', 0.7);
    h1 = plot(ax(i), f(keep), A1(keep), 'Color', P.blue, 'LineWidth', 0.9);
    xlim(ax(i), [0.4 500]); ylim(ax(i), [1e-4 30]);
    set(ax(i), 'XTick', [1 10 100], 'XTickLabel', {'1', '10', '100'}, 'YTick', 10 .^ (-4:1));
    text(ax(i), cfg.fc * 1.12, 14, 'cut-off', 'FontSize', 7.5, 'Color', P.ink2);
    xlabel(ax(i), 'Frequency (Hz)');
    if i == 1
        lg = legend(ax(i), [h0 h1], {'raw', sprintf('filtered (2nd order Butterworth, %g Hz)', cfg.fc)}, ...
            'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
        lg.Layout.Tile = 'south';
    end
    panelTitle(ax(i), P, sprintf('(%s) PWM %s, %d %% duty', char('a' + i - 1), freqLabel(freqs(i)), cfg.duty), ...
        sprintf('Mean of %d runs; ripple SD %.2f rad/s raw, %.2f filtered', height(rows), sd0, sd1));
    res(i, :) = {freqs(i), sd0, sd1};
end
ylabel(ax(1), 'Speed ripple amplitude (rad/s)'); ax(2).YTickLabel = {};
file = saveFig(fig, cfg.figDir, 'report_12_lowpass_spectrum_before_after');
end

%% Figure 13: speed ripple before and after the filter, per duty
function [file, res] = fig13_filterRipple(S, cfg, P)
freqs = [100 1000];
[b, a] = butter(2, cfg.fc / (cfg.fs / 2));
fig = newFig('report_13', 17, 8.2);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
res = table(); ax = gobjects(1, 2); top = 0;
for i = 1:numel(freqs)
    rows = S(S.freqHz == freqs(i) & S.stepsInRun == 14 & S.duty >= 25, :);
    files = unique(rows.file);
    raw = []; fil = []; duty = [];
    for k = 1:numel(files)
        r = getRun(cfg.dataDir, files(k));
        y = filter(b, a, r.speed);
        for j = find(r.duties >= 25)
            win = r.steady & r.stepId == r.stepIds(j);
            raw(end + 1) = std(r.speed(win)); fil(end + 1) = std(y(win)); duty(end + 1) = r.duties(j); %#ok<AGROW>
        end
    end
    [grp, d] = findgroups(duty');
    mRaw = splitapply(@mean, raw', grp); mFil = splitapply(@mean, fil', grp);
    ax(i) = nexttile(tl); styleAxes(ax(i), P);
    h0 = plot(ax(i), d, mRaw, '-o', 'Color', P.muted, 'LineWidth', 1.3, 'MarkerSize', 4.5, ...
        'MarkerFaceColor', P.muted, 'MarkerEdgeColor', 'w');
    h1 = plot(ax(i), d, mFil, '-o', 'Color', P.blue, 'LineWidth', 1.3, 'MarkerSize', 4.5, ...
        'MarkerFaceColor', P.blue, 'MarkerEdgeColor', 'w');
    top = max([top; mRaw]);
    xlim(ax(i), [20 104]); xticks(ax(i), 30:10:100); xlabel(ax(i), 'Duty (%)');
    if i == 1
        lg = legend(ax(i), [h0 h1], {'raw', sprintf('filtered (2nd order Butterworth, %g Hz)', cfg.fc)}, ...
            'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
        lg.Layout.Tile = 'south';
    end
    panelTitle(ax(i), P, sprintf('(%s) PWM %s', char('a' + i - 1), freqLabel(freqs(i))), ...
        sprintf('SD inside the settled window, mean of %d runs', numel(files)));
    res = [res; table(repmat(freqs(i), numel(d), 1), d, mRaw, mFil, 100 * (1 - mFil ./ mRaw), ...
        'VariableNames', {'freqHz', 'duty', 'rippleRaw', 'rippleFiltered', 'reductionPct'})]; %#ok<AGROW>
end
set(ax, 'YLim', [0 1.08 * top]);
ylabel(ax(1), 'Speed ripple, SD (rad/s)'); ax(2).YTickLabel = {};
file = saveFig(fig, cfg.figDir, 'report_13_lowpass_ripple_by_duty');
end

%% Figure 14: stall current at every duty
function [file, res] = fig14_stallRecording(~, cfg, P)
f = 5000;
rows = cfg.stall(cfg.stall.freqHz == f & cfg.stall.run == 1 & cfg.stall.duty > 0, :);
rows = sortrows(rows, 'duty', 'descend');
C = dutyColors(P, rows.duty);

fig = newFig('report_14', 17, 10);
tl = tiledlayout(fig, 1, 1, 'Padding', 'compact');
ax = nexttile(tl); styleAxes(ax, P);
xregion(ax, rows.t1(1), rows.t2(1), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
text(ax, mean([rows.t1(1) rows.t2(1)]), 5.05, 'load cell read', 'FontSize', 8, 'Color', P.ink2, ...
    'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
for i = 1:height(rows)
    tx = rows.trace{i};
    I = tx(:, 2) - cfg.stallInfo.zeroA;
    plot(ax, tx(:, 1), I, 'Color', C(i, :), 'LineWidth', 1.1);
    text(ax, tx(end, 1) + 0.08, mean(I(tx(:, 1) > 4.7)), sprintf('%d %%  %d g', rows.duty(i), rows.grams(i)), ...
        'FontSize', 7.5, 'Color', C(i, :), 'VerticalAlignment', 'middle');
end
xlim(ax, [0 5.75]); xticks(ax, 0:5); ylim(ax, [-0.2 5.4]);
xlabel(ax, 'Time (s)'); ylabel(ax, 'Current (A)');
panelTitle(ax, P, 'Stall current at each duty', ...
    sprintf('PWM %s, run 1, arm held on the load cell. Label: duty and load cell reading', freqLabel(f)));
file = saveFig(fig, cfg.figDir, 'report_14_stall_current_recording');
T = cfg.stall(cfg.stall.duty >= 50, :);
res.file = rows.file; res.zeroA = cfg.stallInfo.zeroA;
res.dropPct = 100 * mean((T.firstI - T.lastI) ./ T.firstI);   % mean fall of current over the recording, duty >= 50 %
end

%% Figure 15: torque constant
function [file, res] = fig15_torqueConstant(S, cfg, P)
T = cfg.stall;
use = T.grams > 0;                             % the arm pressed on the load cell
[b, ci] = lineFit(T.current(use), T.torque(use));
[~, Kb] = motorConstants(S, cfg);
freqs = unique(T.freqHz)';

fig = newFig('report_15', 17, 9.4);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');

ax = nexttile(tl, [1 2]); styleAxes(ax, P);
plot(ax, [0 4.8], b(2) + b(1) * [0 4.8], '-', 'Color', P.ink2, 'LineWidth', 1.1);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    m = use & T.freqHz == freqs(k);
    h(k) = plot(ax, T.current(m), T.torque(m), 'o', 'MarkerSize', 3.6, 'MarkerFaceColor', freqColor(P, freqs(k)), ...
        'MarkerEdgeColor', 'w', 'LineWidth', 0.3);
end
text(ax, 0.2, 0.225, sprintf('\\tau = K_t I + \\tau_0\nK_t = %.4f \\pm %.4f N m/A\n\\tau_0 = %.3f N m', b(1), ci(1), b(2)), ...
    'FontSize', 8.5, 'Color', P.ink, 'VerticalAlignment', 'top');
xlim(ax, [0 4.8]); ylim(ax, [0 0.24]); xlabel(ax, 'Stall current (A)'); ylabel(ax, 'Stall torque (N m)');
panelTitle(ax, P, '(a) Stall torque against stall current', ...
    sprintf('\\tau = load cell force \\times %.1f mm; %d recordings, 3 per point', 1000 * cfg.armM, nnz(use)));
lg = legend(ax, h, arrayfun(@freqLabel, freqs, 'UniformOutput', false), 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [8 8]; lg.Layout.Tile = 'south';

ax = nexttile(tl); styleAxes(ax, P);
KtF = zeros(size(freqs)); ciF = KtF;
for k = 1:numel(freqs)
    m = use & T.freqHz == freqs(k);
    [bk, ck] = lineFit(T.current(m), T.torque(m));
    KtF(k) = bk(1); ciF(k) = ck(1);
end
yline(ax, b(1), '-', 'Color', P.ink2, 'LineWidth', 1.1);
yline(ax, Kb, '--', 'Color', P.muted, 'LineWidth', 1.1);
for k = 1:numel(freqs)
    c = freqColor(P, freqs(k));
    errorbar(ax, freqs(k), KtF(k), ciF(k), 'Color', c, 'LineWidth', 1, 'CapSize', 3);
    plot(ax, freqs(k), KtF(k), 'o', 'MarkerSize', 5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6);
end
logFrequencyAxis(ax, freqs);
xr = ax.XLim(2) / 1.05;
text(ax, xr, b(1) + 0.0004, 'K_t, all', 'FontSize', 8, 'Color', P.ink2, 'VerticalAlignment', 'bottom', 'HorizontalAlignment', 'right');
text(ax, xr, Kb - 0.0004, 'K_b, no load', 'FontSize', 8, 'Color', P.muted, 'VerticalAlignment', 'top', 'HorizontalAlignment', 'right');
ylim(ax, [0.036 0.058]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'K_t (N m/A)');
panelTitle(ax, P, '(b) K_t at each frequency', 'Bars: 95 % interval');

file = saveFig(fig, cfg.figDir, 'report_15_torque_constant');
res.Kt = b(1); res.KtCI = ci(1); res.tau0 = b(2); res.Kb = Kb; res.n = nnz(use);
res.KtByFrequency = table(freqs', KtF', ciF', 'VariableNames', {'freqHz', 'Kt', 'ci95'});
end

%% Figure 16: motor characteristic curves at 12 V
function [file, res] = fig16_characteristic(S, cfg, P)
e = endpoints(S, cfg.stall, 100, []);         % 100 % duty: no switching, so every PWM frequency is pooled
c = charCurve(e, cfg.vBus, 100);
k = c.atEta;
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
tone = {P.blue, P.orange, hex('#008300'), hex('#6250d6')};
yv   = {c.w, c.i, c.pOut, 100 * c.eta};
yText = {'Speed (rad/s)', 'Current (A)', 'Output power (W)', 'Efficiency (%)'};
main = {'(a) Speed', '(b) Current', '(c) Output power, \tau\omega', '(d) Efficiency, \tau\omega / (12 V \times I)'};

fig = newFig('report_16', 17, 13);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = gobjects(1, 4);
for i = 1:4
    ax(i) = nexttile(tl); styleAxes(ax(i), P);
    xline(ax(i), c.tau(k), ':', 'Color', P.muted, 'LineWidth', 1);
    plot(ax(i), c.tau, yv{i}, '-', 'Color', tone{i}, 'LineWidth', 1.6);
    ylabel(ax(i), yText{i}); panelTitle(ax(i), P, main{i});
    xlim(ax(i), [0 1.04 * e.tS]);
    if i <= 2, ax(i).XTickLabel = {}; else, xlabel(ax(i), 'Torque (N m)'); end
end
% measured points: no load and stall, \pm1 SD between runs
dot = @(a, x, y, xs, ys, col) [errorbar(a, x, y, ys, ys, xs, xs, 'Color', col, 'LineWidth', 0.9, 'CapSize', 3), ...
    plot(a, x, y, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', col, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6)];
dot(ax(1), 0, e.wNL, 0, e.wNLsd, tone{1});
dot(ax(1), e.tS, 0, e.tSsd, 0, tone{1});
dot(ax(2), 0, e.iNL, 0, e.iNLsd, tone{2});
dot(ax(2), e.tS, e.iS, e.tSsd, e.iSsd, tone{2});
text(ax(1), 0.008, e.wNL + 6, 'no load', 'FontSize', 8, 'Color', P.ink2, 'VerticalAlignment', 'bottom');
text(ax(1), e.tS, 22, 'stall', 'FontSize', 8, 'Color', P.ink2, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'bottom');
ylim(ax(1), [0 250]); ylim(ax(2), [0 5]);
[pMax, kp] = max(c.pOut);
plot(ax(3), c.tau(kp), pMax, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', tone{3}, 'MarkerEdgeColor', 'w');
text(ax(3), c.tau(kp), pMax * 1.04, sprintf('%.1f W', pMax), 'FontSize', 8, 'Color', P.ink, ...
    'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
ylim(ax(3), [0 1.2 * pMax]);
plot(ax(4), c.tau(k), 100 * c.etaMax, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', tone{4}, 'MarkerEdgeColor', 'w');
text(ax(4), c.tau(k) + 0.008, 100 * c.etaMax + 1, sprintf('%.0f %% at %.3f N m\n%.0f rad/s, %.2f A', ...
    100 * c.etaMax, c.tau(k), c.w(k), c.i(k)), 'FontSize', 8, 'Color', P.ink, 'VerticalAlignment', 'bottom');
ylim(ax(4), [0 1.35 * 100 * c.etaMax]);

file = saveFig(fig, cfg.figDir, 'report_16_characteristic_curves_12V');
res.endpoints = e;
res.etaMax = c.etaMax; res.tauAtEtaMax = c.tau(k); res.speedAtEtaMax = c.w(k); res.currentAtEtaMax = c.i(k);
res.pOutAtEtaMax = c.pOut(k); res.pMax = pMax; res.tauAtPMax = c.tau(kp);
end

%% Figure 17: speed-torque lines at several duties
function [file, res] = fig17_speedTorqueByDuty(S, cfg, P)
duties = [20 40 60 80 100];
freqs  = [200 20000];
C = P.ramp5;
fig = newFig('report_17', 17, 9.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(size(duties));
res.lines = table();
for j = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    for i = 1:numel(duties)
        e = endpoints(S, cfg.stall, duties(i), freqs(j));
        h(i) = plot(ax, [0 e.tS], [e.wNL 0], '-', 'Color', C(i, :), 'LineWidth', 1.5);
        plot(ax, [0 e.tS], [e.wNL 0], 'o', 'MarkerSize', 4.5, 'MarkerFaceColor', C(i, :), 'MarkerEdgeColor', 'w');
        res.lines(end+1, :) = table(freqs(j), duties(i), e.wNL, e.tS, -e.wNL / e.tS, ...
            'VariableNames', {'freqHz', 'duty', 'noloadSpeed', 'stallTorque', 'slope'});
    end
    xlim(ax, [0 0.24]); ylim(ax, [0 240]); xlabel(ax, 'Torque (N m)');
    if j == 1, ylabel(ax, 'Speed (rad/s)'); else, ax.YTickLabel = {}; end
    panelTitle(ax, P, sprintf('(%c) PWM %s', 'a' + j - 1, freqLabel(freqs(j))));
end
lg = legend(ax, h, arrayfun(@(d) sprintf('%d %%', d), duties, 'UniformOutput', false), ...
    'Orientation', 'horizontal', 'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
title(lg, 'Duty', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Layout.Tile = 'south';
file = saveFig(fig, cfg.figDir, 'report_17_speed_torque_by_duty');
end

%% Figure 18: stall torque and stall current against duty and PWM frequency
function [file, res] = fig18_stallByDuty(S, cfg, P)
SG = cfg.stallGroups(cfg.stallGroups.duty > 0, :);   % 0 % is the zero reference of the current
R = motorConstants(S, cfg);
freqs = unique(SG.freqHz)';
vars  = {'torque', 'current'};
yText = {'Stall torque (N m)', 'Stall current (A)'};
main  = {'(a) Stall torque', '(b) Stall current'};

fig = newFig('report_18', 17, 9.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(size(freqs));
for j = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    if j == 2
        plot(ax, [0 100], [0 cfg.vBus / R], '--', 'Color', P.muted, 'LineWidth', 1);
        text(ax, 62, 0.62 * cfg.vBus / R + 0.15, sprintf('duty \\times 12 V / R, R = %.2f \\Omega', R), ...
            'FontSize', 8, 'Color', P.muted, 'Rotation', 0, 'HorizontalAlignment', 'right', 'VerticalAlignment', 'bottom');
    end
    for k = 1:numel(freqs)
        g = SG(SG.freqHz == freqs(k), :);
        c = freqColor(P, freqs(k));
        errorbar(ax, g.duty, g.(vars{j}), g.([vars{j} 'SD']), 'LineStyle', 'none', 'Color', c, 'LineWidth', 0.9, 'CapSize', 3);
        h(k) = plot(ax, g.duty, g.(vars{j}), '-o', 'Color', c, 'LineWidth', 1.3, ...
            'MarkerSize', 4.2, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'w');
    end
    xlim(ax, [0 104]); xticks(ax, 0:20:100); xlabel(ax, 'Duty (%)'); ylabel(ax, yText{j});
    yl = ylim(ax); ylim(ax, [0 yl(2)]);
    panelTitle(ax, P, main{j}, 'Mean of 3 recordings; bars: \pm1 SD');
end
lg = legend(ax, h, arrayfun(@freqLabel, freqs, 'UniformOutput', false), 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
title(lg, 'PWM frequency', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Layout.Tile = 'south';
file = saveFig(fig, cfg.figDir, 'report_18_stall_torque_and_current_vs_duty');
res.R = R;
end

%% Figure 19: maximum efficiency against duty and PWM frequency
function [file, res] = fig19_efficiency(~, cfg, P)
SG = cfg.stallGroups;
freqs = unique(SG.freqHz)';
fig = newFig('report_19', 17, 9.4);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');

ax = nexttile(tl, [1 2]); styleAxes(ax, P);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    g = SG(SG.freqHz == freqs(k) & SG.duty > 0, :);
    c = freqColor(P, freqs(k));
    h(k) = plot(ax, g.duty, 100 * g.etaMax, '-o', 'Color', c, 'LineWidth', 1.3, ...
        'MarkerSize', 4.2, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'w');
end
xlim(ax, [0 104]); xticks(ax, 0:10:100); ylim(ax, [0 50]);
xlabel(ax, 'Duty (%)'); ylabel(ax, 'Maximum efficiency (%)');
panelTitle(ax, P, '(a) Against duty', 'Input power: duty \times 12 V \times current');
lg = legend(ax, h, arrayfun(@freqLabel, freqs, 'UniformOutput', false), 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
title(lg, 'PWM frequency', 'FontWeight', 'normal', 'Color', P.ink2);
lg.Layout.Tile = 'south';

ax = nexttile(tl); styleAxes(ax, P);
duties = [30 50 70 100];
C = P.ramp5(2:5, :);
hd = gobjects(size(duties));
for i = 1:numel(duties)
    g = SG(SG.duty == duties(i), :);
    hd(i) = plot(ax, g.freqHz, 100 * g.etaMax, '-o', 'Color', C(i, :), 'LineWidth', 1.3, ...
        'MarkerSize', 4.2, 'MarkerFaceColor', C(i, :), 'MarkerEdgeColor', 'w');
    text(ax, g.freqHz(end) * 1.3, 100 * g.etaMax(end), sprintf('%d %%', duties(i)), 'FontSize', 8, ...
        'Color', C(i, :), 'VerticalAlignment', 'middle');
end
logFrequencyAxis(ax, freqs); ax.XLim(2) = 20000 * 4.5;   % room for the duty labels
ylim(ax, [0 50]); ax.YTickLabel = {};
xlabel(ax, 'PWM frequency (Hz)');
panelTitle(ax, P, '(b) Against frequency', 'Label: duty');
file = saveFig(fig, cfg.figDir, 'report_19_efficiency_vs_duty_and_frequency');
res.best = SG(SG.etaMax == max(SG.etaMax), :);
end

%% Figure 20: performance chart in the style of the lecture slide (Lecture 11, slide 20)
function [file, res] = fig20_performanceChart(S, cfg, P)
% The 12 V curves of figure 16 on one chart in the slide's units (g cm, rpm,
% mA, mW, %). Speed uses the left axis; current, power and efficiency are
% drawn against their own axes to the right of the plot. Every curve is drawn
% in the speed axis's coordinates after scaling, and the extra axes are drawn
% by hand so they can be dotted like the slide's.
e = endpoints(S, cfg.stall, 100, []);
c = charCurve(e, cfg.vBus, 100);
gcm = 1 / (9.80665e-5);                        % g cm per N m
rpm = 60 / (2 * pi);
x = c.tau * gcm;
k = c.atEta; [~, kp] = max(c.pOut);
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
col  = {hex('#22628a'), hex('#cc1d1d'), hex('#c9c0b3'), hex('#3b8a2f')};
lw   = [2.2 2.2 3.0 2.4];
y    = {c.w * rpm, 1000 * c.i, 1000 * c.pOut, 100 * c.eta};
top  = [2250 4500 13500 45];                   % axis tops: speed, current (mA), power (mW), efficiency
step = [250 500 1500 5];                       % nine intervals on every axis, so all share the grid lines
key  = {'Speed', 'Current', 'Power (Out)', 'Efficiency'};
axLabel = {'Speed  (rpm)', 'Current (mA)', 'Power (mW)', 'Efficiency (%)'};
xTop = 2500; scale = top(1) ./ top;            % maps each quantity onto the speed axis
sans = 'Arial';

fig = newFig('report_20', 17, 10);
ax = axes(fig, 'Position', [0.1 0.13 0.46 0.66], 'Color', 'w', 'Box', 'off', 'FontName', sans, 'FontSize', 8, ...
    'TickDir', 'out', 'TickLength', [0.01 0.01], 'XColor', P.ink, 'YColor', P.ink, 'LineWidth', 0.7, ...
    'XLim', [0 xTop], 'YLim', [0 top(1)], 'XTick', 500:500:xTop, 'YTick', step(1):step(1):top(1), 'Layer', 'bottom', ...
    'XGrid', 'on', 'YGrid', 'on', 'GridColor', P.grid, 'GridAlpha', 1, 'GridLineStyle', '-');
hold(ax, 'on');
xtickformat(ax, '%d'); ytickformat(ax, '%d');

h = gobjects(1, 4);
for i = [3 4 1 2]                              % power underneath, as on the slide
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
        text(ax, xa + 0.008 * xTop, yv, sprintf('%d', v), 'FontName', sans, 'FontSize', 8, 'Color', P.ink, ...
            'VerticalAlignment', 'middle', 'Clipping', 'off');
    end
    text(ax, xa + off(2) * 0.72, 0, axLabel{i}, 'Rotation', 90, 'FontName', sans, 'FontSize', 8.5, ...
        'Color', P.ink, 'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', 'Clipping', 'off');
end

ylabel(ax, axLabel{1}, 'FontName', sans, 'FontSize', 8.5, 'Color', P.ink);
ax.YLabel.Units = 'normalized'; ax.YLabel.Position(2) = 0; ax.YLabel.HorizontalAlignment = 'left';
xlabel(ax, 'Torque  (g\cdotcm)', 'FontName', sans, 'FontSize', 8.5, 'Color', P.ink);
ax.XLabel.Units = 'normalized'; ax.XLabel.Position(1) = 0; ax.XLabel.HorizontalAlignment = 'left';
title(ax, 'DC Motor Performance', 'FontName', sans, 'FontWeight', 'normal', 'FontSize', 10, 'Color', P.ink);
ax.TitleHorizontalAlignment = 'right';

lg = legend(ax, h, key, 'Box', 'off', 'FontName', sans, 'FontSize', 8, 'TextColor', P.ink, 'Units', 'normalized');
lg.ItemTokenSize = [16 10];
lg.Position(1:2) = [0.86 0.84 - lg.Position(4) + 0.08];
annotation(fig, 'textbox', [0.01 0.88 0.8 0.11], 'String', 'DC Motor Performance Characteristics, 12 V', ...
    'EdgeColor', 'none', 'FontName', 'Times New Roman', 'FontSize', 13, 'FontWeight', 'bold', 'Color', P.ink, ...
    'VerticalAlignment', 'middle');

file = saveFig(fig, cfg.figDir, 'report_20_motor_performance_chart');
[R, Kb] = motorConstants(S, cfg);
T = cfg.stall; use = T.grams > 0;
b = lineFit(T.current(use), T.torque(use));
res = struct('noloadRpm', e.wNL * rpm, 'noloadA', e.iNL, 'stallmNm', 1000 * e.tS, 'stallgcm', x(end), 'stallA', e.iS, ...
    'etaMax', c.etaMax, 'gcmAtEta', x(k), 'rpmAtEta', y{1}(k), 'AatEta', c.i(k), 'mWatEta', y{3}(k), ...
    'pMax', c.pOut(kp), 'gcmAtPMax', x(kp), 'Kt', b(1), 'Kb', Kb, 'R', R);
res.datasheet = specComparison(res, e, cfg);
writetable(res.datasheet, fullfile(cfg.figDir, 'spec_comparison_HG37-060-AA-00.csv'));
end

%% Figure 21: residual of the no-load speed
function [file, res] = fig21_speedResidual(S, cfg, P)
% Residual = measured speed minus the speed the motor model gives for the
% measured voltage and current, (V - R I) / K_b, with R and K_b from figure 6.
% Only the steps where the motor turned (the ones K_b was fitted to).
[R, Kb, ~, turning, ~, E] = motorConstants(S, cfg);
rpm = 60 / (2 * pi);
fit = E / Kb * rpm;
r = S.speed * rpm - fit;
sd = std(r(turning));
freqs = unique(S.freqHz(turning))';
t = S.saved;

fig = newFig('report_21', 17, 10.5);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
yl = [-48 34];

ax = nexttile(tl); styleAxes(ax, P);
fill(ax, [0 2300 2300 0], 2 * sd * [-1 -1 1 1], P.band, 'EdgeColor', 'none', 'FaceAlpha', 0.6);
plot(ax, [0 2300], [0 0], '-', 'Color', P.ink2, 'LineWidth', 0.9);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    m = turning & S.freqHz == freqs(k);
    plot(ax, fit(m), r(m), 'o', 'MarkerSize', 3.6, 'MarkerFaceColor', freqColor(P, freqs(k)), ...
        'MarkerEdgeColor', 'w', 'LineWidth', 0.3);
    h(k) = plot(ax, NaN, NaN, 'o', 'MarkerSize', 5, 'MarkerFaceColor', freqColor(P, freqs(k)), 'MarkerEdgeColor', 'w');
end
text(ax, 60, 2 * sd, sprintf('\\pm2 SD = \\pm%.0f rpm', 2 * sd), 'FontSize', 8, 'Color', P.ink2, ...
    'VerticalAlignment', 'bottom');
xlim(ax, [0 2300]); ylim(ax, yl);
xlabel(ax, sprintf('Fitted speed, (V \x2212 R I) / K_b (rpm)')); ylabel(ax, sprintf('Residual, measured \x2212 fitted (rpm)'));
panelTitle(ax, P, '(a) Against fitted speed', sprintf('R = %.2f \\Omega, K_b = %.4f V s/rad, n = %d', R, Kb, nnz(turning)));

ax = nexttile(tl); styleAxes(ax, P);
tr = t(turning);
fill(ax, [min(tr) max(tr) max(tr) min(tr)], 2 * sd * [-1 -1 1 1], P.band, 'EdgeColor', 'none', 'FaceAlpha', 0.6);
plot(ax, [min(tr) max(tr)], [0 0], '-', 'Color', P.ink2, 'LineWidth', 0.9);
for k = 1:numel(freqs)
    m = turning & S.freqHz == freqs(k);
    plot(ax, t(m), r(m), 'o', 'MarkerSize', 3.6, 'MarkerFaceColor', freqColor(P, freqs(k)), ...
        'MarkerEdgeColor', 'w', 'LineWidth', 0.3);
end
ylim(ax, yl); xtickformat(ax, 'HH:mm');
ax.XAxis.SecondaryLabelFormatMode = 'manual'; ax.XAxis.SecondaryLabel.String = '';
xlabel(ax, 'Time the run was saved'); ax.YTickLabel = {};
panelTitle(ax, P, '(b) Against time of recording', sprintf('%s, %s', char(min(tr), 'd MMM yyyy'), batchLabel(S(turning, :))));

lg = legend(ax, h, arrayfun(@freqLabel, freqs, 'UniformOutput', false), 'Orientation', 'horizontal', ...
    'Box', 'off', 'FontSize', 8, 'TextColor', P.ink);
lg.ItemTokenSize = [8 8]; lg.Layout.Tile = 'south';

file = saveFig(fig, cfg.figDir, 'report_21_noload_speed_residual');
res.R = R; res.Kb = Kb; res.n = nnz(turning); res.meanRpm = mean(r(turning)); res.sdRpm = sd;
res.minRpm = min(r(turning)); res.maxRpm = max(r(turning));
res.byFrequency = groupsummary(table(S.freqHz(turning), r(turning), 'VariableNames', {'freqHz', 'residualRpm'}), ...
    'freqHz', {'mean', 'std'}, 'residualRpm');
end

function D = specComparison(m, e, cfg)
% Measured motor against the Nidec HG37-060-AA-00 datasheet (12 V, gear ratio 1/60,
% values at the gearbox output). Starting current 1200 mA; no-load current and
% stall torque are not listed in the datasheet.
rpm = 60 / (2 * pi);
atTorque = @(tq) deal(e.wNL * rpm * (1 - tq / (1000 * e.tS)), e.iNL + (e.iS - e.iNL) * tq / (1000 * e.tS));
[wRated, iRated] = atTorque(196);
item  = ["No-load speed (rpm)"; "Speed at 196 mN m, rated torque (rpm)"; "Current at 196 mN m, rated torque (A)"; ...
         "Starting / stall current (A)"; "Stall torque (mN m)"; "Armature resistance, 12 V / starting current (ohm)"; ...
         "Back-EMF constant at the measured shaft (V s/rad)"];
measured  = [m.noloadRpm; wRated; iRated; m.stallA; m.stallmNm; m.R; m.Kb];
datasheet = [87; 70; 0.280; 1.200; NaN; cfg.vBus / 1.200; cfg.vBus / (87 / rpm)];
D = table(item, measured, datasheet, measured ./ datasheet, 'VariableNames', {'item', 'measured', 'datasheet', 'ratio'});
end

%% Stall helpers
function SG = stallGroups(T, S, cfg)
% One row per PWM frequency and duty: stall point, the no-load point of the
% same frequency and duty, and the straight-line characteristic between them.
[grp, freqHz, duty] = findgroups(T.freqHz, T.duty);
SG = table(freqHz, duty);
SG.n         = splitapply(@numel, T.torque, grp);
SG.grams     = splitapply(@mean, T.grams, grp);
SG.torque    = splitapply(@mean, T.torque, grp);
SG.torqueSD  = splitapply(@std,  T.torque, grp);
SG.current   = splitapply(@mean, T.current, grp);
SG.currentSD = splitapply(@std,  T.current, grp);
n = height(SG);
[SG.noloadSpeed, SG.noloadCurrent, SG.etaMax, SG.tauAtEtaMax, SG.speedAtEtaMax, SG.pOutMax] = deal(NaN(n, 1));
for i = 1:n
    e = endpoints(S, T, SG.duty(i), SG.freqHz(i));
    SG.noloadSpeed(i) = e.wNL; SG.noloadCurrent(i) = e.iNL;
    if SG.duty(i) == 0, continue, end
    c = charCurve(e, cfg.vBus, SG.duty(i));
    SG.etaMax(i) = c.etaMax; SG.tauAtEtaMax(i) = c.tau(c.atEta); SG.speedAtEtaMax(i) = c.w(c.atEta);
    SG.pOutMax(i) = max(c.pOut);
end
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

function [R, Kb, stalled, turning, V, E] = motorConstants(S, cfg)
% Armature resistance from the no-load steps where the motor did not turn, and
% back-EMF constant from the steps where it did (see figure 6).
stalled = S.speed < 0.3 & S.freqHz >= 500 & S.duty <= 20;   % no motion, smooth current
turning = S.speed > 15;
V = S.duty / 100 * cfg.vBus;                   % average armature voltage
R = (V(stalled)' * V(stalled)) / (V(stalled)' * S.current(stalled));   % least squares of I = V / R
E = V - R * S.current;                         % back-EMF left after the resistive drop
Kb = (S.speed(turning)' * E(turning)) / (S.speed(turning)' * S.speed(turning));
end

function [b, ci] = lineFit(x, y)
% Least-squares line y = b(1) x + b(2) with 95 % half-widths of both coefficients.
x = x(:); y = y(:);
X = [x ones(size(x))];
b = X \ y;
r = y - X * b;
dof = numel(y) - 2;
se = sqrt(diag(inv(X' * X)) * (r' * r) / dof);
q = betaincinv(0.05, dof / 2, 0.5);            % two-sided 5 % point of Student's t, without the Statistics Toolbox
ci = sqrt(dof * (1 - q) / q) * se;
end

function C = dutyColors(P, duty)
% Light to dark blue with rising duty.
C = interp1(linspace(0, 100, size(P.ramp5, 1)), P.ramp5, duty(:));
end

%% Helpers
function G = groupSteps(S)
[grp, freqHz, duty] = findgroups(S.freqHz, S.duty);
G = table(freqHz, duty);
G.n             = splitapply(@numel, S.speed, grp);
G.speed         = splitapply(@mean,  S.speed, grp);
G.speedSD       = splitapply(@std,   S.speed, grp);
G.speedRipple   = splitapply(@mean,  S.speedRipple, grp);
G.current       = splitapply(@mean,  S.current, grp);
G.currentSD     = splitapply(@std,   S.current, grp);
G.currentRipple = splitapply(@mean,  S.currentRipple, grp);
end

function r = getRun(dataDir, file)
% Recordings are read once and kept for the other figures.
persistent cache
if isempty(cache), cache = containers.Map('KeyType', 'char', 'ValueType', 'any'); end
key = char(fullfile(dataDir, file));
if ~isKey(cache, key), cache(key) = read_noload_run(key); end
r = cache(key);
end

function [f, A, sd] = meanSpectrum(cfg, rows, filt)
% Mean single-sided amplitude spectrum of the speed over the settled windows
% of the given runs (one table row each). filt = {b, a} filters the run first.
N = 4400; A = 0; sd = 0;
for k = 1:height(rows)
    r = getRun(cfg.dataDir, rows.file(k));
    x = r.speed;
    if ~isempty(filt), x = filter(filt{1}, filt{2}, x); end
    i0 = find(r.t >= rows.tStart(k), 1);
    x = x(i0:i0 + N - 1);
    [f, Ak] = amplitudeSpectrum(x, cfg.fs);
    A = A + Ak / height(rows); sd = sd + std(x) / height(rows);
end
end

function [f, A] = amplitudeSpectrum(x, fs)
% Mean removed, Hann window, single-sided amplitude: a sine of amplitude a gives a peak of a.
x = x(:) - mean(x);
N = numel(x);
w = 0.5 - 0.5 * cos(2 * pi * (0:N - 1)' / N);
X = fft(x .* w);
A = 2 * abs(X(1:floor(N / 2) + 1)) / sum(w);
f = (0:floor(N / 2))' * fs / N;
end

function tc = crossTime(t, y, level)
% First time y falls through level, linear interpolation between samples.
i = find(y(1:end - 1) > level & y(2:end) <= level, 1);
tc = t(i) + (y(i) - level) / (y(i) - y(i + 1)) * (t(i + 1) - t(i));
end

function c = freqColor(P, f)
% Colour assigned to a PWM frequency (the same in every figure).
[found, i] = ismember(f, P.freqHz);
assert(found, 'No colour is assigned to a PWM frequency of %g Hz.', f);
c = P.freqColor(i, :);
end

function frequencyMarkers(ax, P, freqHz, y, filled)
% One marker per PWM frequency in its own colour: filled for the main batch, open for the earlier one.
for k = 1:numel(freqHz)
    c = freqColor(P, freqHz(k));
    if filled(k)
        plot(ax, freqHz(k), y(k), 'o', 'MarkerSize', 5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6);
    else
        plot(ax, freqHz(k), y(k), 'o', 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', c, 'LineWidth', 1.2);
    end
end
end

function logFrequencyAxis(ax, freqs)
set(ax, 'XScale', 'log', 'XLim', [min(freqs) * 0.75, max(freqs) * 2.6], 'XTick', freqs, ...
    'XTickLabel', arrayfun(@shortFreq, freqs, 'UniformOutput', false), 'XTickLabelRotation', 0, 'XMinorTick', 'off');
end

function s = shortFreq(f)
if f >= 1000, s = sprintf('%gk', f / 1000); else, s = sprintf('%g', f); end
end

function s = freqLabel(f)
if f >= 1000, s = sprintf('%g kHz', f / 1000); else, s = sprintf('%g Hz', f); end
end

function s = batchLabel(T)
s = sprintf('recorded %s to %s', char(min(T.saved), 'HH:mm'), char(max(T.saved), 'HH:mm'));
end

function P = palette()
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
P.ink    = hex('#0b0b0b');
P.ink2   = hex('#52514e');
P.muted  = hex('#898781');
P.grid   = hex('#e1e0d9');
P.axis   = hex('#c3c2b7');
P.band   = hex('#f0efec');
P.shade  = hex('#e6e5e0');
P.blue   = hex('#2a78d6');
P.orange = hex('#eb6834');
P.ramp5  = [hex('#86b6ef'); hex('#5598e7'); hex('#2a78d6'); hex('#1c5cab'); hex('#0d366b')];
% One fixed colour per PWM frequency. This order passes the colour-vision checks of the
% chart palette for neighbouring frequencies and for the five drawn as lines in figures 2 and 3.
P.freqHz    = [100 200 500 1000 2000 5000 10000 20000];
P.freqColor = [hex('#e34948'); hex('#2a78d6'); hex('#eda100'); hex('#008300'); ...
               hex('#e87ba4'); hex('#6250d6'); hex('#1baf7a'); hex('#eb6834')];
end

function fig = newFig(name, widthCm, heightCm)
fig = figure('Name', name, 'NumberTitle', 'off', 'Color', 'w', 'Visible', 'off', ...
    'Units', 'centimeters', 'Position', [2 2 widthCm heightCm]);
end

function styleAxes(ax, P)
set(ax, 'Color', 'w', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], 'FontSize', 8.5, ...
    'XColor', P.ink2, 'YColor', P.ink2, 'LineWidth', 0.6, 'GridColor', P.grid, 'GridAlpha', 1, ...
    'XMinorGrid', 'off', 'YMinorGrid', 'off', 'XMinorTick', 'off', 'YMinorTick', 'off', 'Layer', 'bottom');
grid(ax, 'on'); hold(ax, 'on');
end

function panelTitle(ax, P, main, sub)
title(ax, main, 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', P.ink);
ax.TitleHorizontalAlignment = 'left';
if nargin > 3 && ~isempty(sub), subtitle(ax, sub, 'FontSize', 8, 'Color', P.ink2); end
end

function file = saveFig(fig, figDir, name)
file = fullfile(figDir, [name '.png']);
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);
end

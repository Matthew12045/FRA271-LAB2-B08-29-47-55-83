function out = requirement_figures(figDirIn, part)
%REQUIREMENT_FIGURES  One figure set for the Lab 2.1 criteria of manual_lab2.pdf.
%
%   out = requirement_figures() writes the figures below to
%   ../Figures/mixed/requirements, with requirement_map.csv (criterion of the
%   manual, page 23, against the figures that answer it) and
%   maximum_efficiency_12V.csv. Criteria 20 to 22 are text only.
%
%     F01  DC motor model: winding resistance and back-EMF constant        C1 C2
%     F02  torque constant from stall torque against stall current         C3
%     F03  stall torque measurement: recording, torque and current         C7
%     F04  motor characteristics at 12 V in the style of Lecture 11 slide 20 (g cm, rpm, mA, mW, %), maximum efficiency marked  C2 C4
%     F05  maximum efficiency at 12 V: where it is and how sure            C5
%     F06  speed-torque lines at several PWM duties                        C6
%     F07  PWM and duty cycle: measured current and speed at 10 Hz PWM     C8
%     F08  speed against duty and PWM frequency                            C9
%     F09  current against duty and PWM frequency                          C10
%     F10  maximum efficiency against duty and PWM frequency               C11
%     F11  current signal conditioning: calibration, zero, low-pass        C12
%     F12  H-bridge drive modes: measured waveforms at 5 Hz PWM            C13 C14
%     F13  sign-magnitude and locked anti-phase: speed against duty        C14 C15
%     F14  sign-magnitude and locked anti-phase: current ripple            C14 C15
%     F15  sign-magnitude and locked anti-phase: dead band and ripple      C15
%     F16  FFT of the speed at each PWM frequency, logarithmic frequency axis (F16b: logarithmic amplitude too;
%          F16c: PWM line against PWM frequency, measured filter gain)     C16 C18
%     F17  low-pass filter for the speed: Bode plot (designed response only; the gain measured
%          on the filter output the model logged goes to res.measured, for the text)  C17 C18
%     F18  low-pass filter: speed before and after, time and spectrum      C18
%     F19  repeatability inside each set (SD between the five cycles)      C19
%     F20  repeatability between the data sets of round 2                  C19
%     F22  the experiment schedules the recordings used                    C23
%
%   Data
%   - Only round 2 is used (21 Nov 2026, ../Data/Round2; user's decision of 23 Nov 2026). The no-load steps
%     of round 2 were run in reverse and are drawn as magnitudes.
%   - The one exception is the stall set of 18 Nov (../Data/Round1/2026-11-18_Stall): stall was never recorded
%     again, and the user chose to keep it. The characteristic curves are straight lines between the
%     no-load point of round 2 and that measured stall point.
%   - The step tables come from round2_figures (its cache in Figures/round2/noload_bipolar).
%
%   Assumptions: 12 V motor supply (nominal, not measured); electrical
%   input power is duty x 12 V x mean current; torque arm 107.5 mm.
%
%   The figures use the style of the round 1 report figures
%   (report_figures.m, through lab_style.m): 17 cm wide, tiled panels with
%   a bold "(a) ..." title and a grey subtitle carrying the conditions and
%   key numbers, one fixed colour per PWM frequency, blue for sign-magnitude
%   and orange for locked anti-phase. Run the script in a MATLAB session of its own while the
%   rig is recording.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(figDirIn), figDir = fullfile(here, '..', 'Figures', 'mixed', 'requirements'); else, figDir = figDirIn; end
if ~exist(figDir, 'dir'), mkdir(figDir); end
cfg.vBus = 12; cfg.fs = 1000; cfg.fc = 10; cfg.order = 2; cfg.armM = 0.115 - 0.015 / 2; cfg.figDir = figDir;
cfg.st = lab_style();
newFig = cfg.st.fig; cfg.st.fig = @(varargin) wholePixels(newFig(varargin{:}));
if nargin >= 2 && strcmp(part, 'fftEach')          % only the one-graph-per-PWM-frequency FFT set
    dirs.nl2  = data_session_dir('Noload_Reverse', '2026-11-21', 2);
    dirs.sm2  = data_session_dir('Bipolar', '2026-11-21', 2);
    dirs.lap2 = data_session_dir('Bipolar_LAP', '2026-11-21', 2);
    out.files = [figSpectraEach(dirs, cfg), figSpectraStacked(dirs, cfg)];
    fprintf('  %s\n', out.files{:});
    return
end

% Step tables of both rounds, from round2_figures (cache in Figures/round2/noload_bipolar).
if nargin >= 2 && any(strcmp(part, {'F04', 'F17'}))   % F04 or F17 alone: read the cached step tables, so no other figure is redrawn
    C = load(fullfile(here, '..', 'Figures', 'round2', 'noload_bipolar', 'round2_tables.mat'), 'D'); D = C.D;
else
    r2 = round2_figures();
    D   = r2.tables;
end
S2  = D.nl2; S2.duty = abs(round(S2.duty)); S2.speed = abs(S2.speed);   % round 2 no-load, reverse, as magnitudes
G2  = noloadMedians(S2);
sm2 = D.bp2; lap2 = D.lap2;
[T, stallInfo] = stall_runs([], cfg.armM);
cfg.stallInfo = stallInfo;
if nargin >= 2 && strcmp(part, 'F04')              % only the characteristic chart at 12 V
    [out.files{1}, out.results] = figCharacteristic(S2, T, cfg);
    fprintf('  %s\n', out.files{:}); disp(out.results.chart);
    return
end
if nargin >= 2 && strcmp(part, 'F17')              % only the Bode plot with the measured gain points
    dirs.nl2 = data_session_dir('Noload_Reverse', '2026-11-21', 2);
    dirs.sm2 = data_session_dir('Bipolar', '2026-11-21', 2);
    [out.files{1}, out.results] = figBode(G2, cfg, dirs);
    fprintf('  %s\n', out.files{:}); disp(out.results.measured);
    return
end
dirs.nl2  = data_session_dir('Noload_Reverse', '2026-11-21', 2);
dirs.sm2  = data_session_dir('Bipolar', '2026-11-21', 2);
dirs.lap2 = data_session_dir('Bipolar_LAP', '2026-11-21', 2);
dirs.cal  = data_session_dir('ADC_Calibrate', '2026-11-21', 2);

files = {}; res = struct();
[files{end + 1}, res.model]   = figModel(G2, cfg);
[files{end + 1}, res.kt]      = figTorqueConstant(T, res.model.Kb, cfg);
[files{end + 1}, res.stall]   = figStall(T, S2, cfg);
[files{end + 1}, res.curves]  = figCharacteristic(S2, T, cfg);
[files{end + 1}, res.optimum] = figOptimum(S2, T, cfg, res.kt.Kt);
[files{end + 1}, res.speedTorque] = figSpeedTorque(S2, T, cfg);
files{end + 1} = figPwmPrinciple(dirs, cfg);
files{end + 1} = figDutyFrequency(G2, sm2, cfg, 'speed', 'Speed (rad/s)', 'Speed ripple, SD (rad/s)', [30 50 70 90], 'northwest', 'F08_speed_vs_duty_and_pwm_frequency');
files{end + 1} = figDutyFrequency(G2, sm2, cfg, 'current', 'Current (A)', 'Current ripple, SD (A)', [30 90], 'southeast', 'F09_current_vs_duty_and_pwm_frequency');
[files{end + 1}, res.efficiency] = figEfficiency(T, S2, cfg);
[files{end + 1}, res.conditioning] = figConditioning(dirs, cfg);
[files{end + 1}, res.wave] = figBridgeWaveforms(dirs, cfg);
files{end + 1} = figModeGrid(sm2, lap2, cfg, 'speed', 'Speed (rad/s)', [-270 270], @zeroText, ...
    'Settled speed against duty in the two drive modes (mean of 5 cycles)', 'F13_sm_vs_lap_speed');
files{end + 1} = figModeGrid(sm2, lap2, cfg, 'currentRipple', 'Current ripple, SD (A)', [], @rippleText, ...
    'Current ripple against duty in the two drive modes (SD of the 1 kHz samples)', 'F14_sm_vs_lap_current_ripple');
files{end + 1} = figModeSummary(sm2, lap2, cfg);
[f16, res.fft] = figSpectra(dirs, cfg); files = [files f16];
[files{end + 1}, res.filter] = figBode(G2, cfg, dirs);
[files{end + 1}, res.filterEffect] = figFilterEffect(dirs, cfg);
files{end + 1} = figRepeatability(sm2, lap2, cfg);
[files{end + 1}, res.dataSets] = figDataSets(G2, sm2, cfg);
files{end + 1} = figSchedules(dirs, cfg);

map = requirementMap();
writetable(map, fullfile(figDir, 'requirement_map.csv'));
writetable(res.optimum.table, fullfile(figDir, 'maximum_efficiency_12V.csv'));
out.files = files; out.results = res; out.map = map;

fprintf('\nRequirement figures: %d files in %s\n', numel(files), figDir);
fprintf('Model (round 2 no-load): R = %.3f ohm, Kb = %.4f V s/rad\n', res.model.R, res.model.Kb);
fprintf('Torque constant: Kt = %.4f +/- %.4f N m/A (n = %d), tau0 = %.4f N m, R^2 = %.4f\n', res.kt.Kt, res.kt.ci, res.kt.n, res.kt.tau0, res.kt.R2);
disp(res.optimum.table);
fprintf('Efficiency by duty and frequency: best %.1f %% at duty %d %%, PWM %g Hz\n', 100 * res.efficiency.best.etaMax(1), res.efficiency.best.duty(1), res.efficiency.best.freqHz(1));
fprintf('Filter: order %d, %g Hz: %.1f dB at 50 Hz, %.1f dB at 100 Hz, delay %.1f ms\n', cfg.order, cfg.fc, res.filter.dB50, res.filter.dB100, res.filter.delayMs);
fprintf('  %s\n', files{:});
end

% ================================================================ motor model and constants

function [file, res] = figModel(G, cfg)
% Resistance from the steps where the motor did not turn, back-EMF constant from those where it did.
st = cfg.st; P = st.P;
stalled = G.speed < 0.3 & G.freqHz >= 500 & G.duty <= 20;
turning = G.speed > 15;
V  = G.duty / 100 * cfg.vBus;
R  = (V(stalled)' * V(stalled)) / (V(stalled)' * G.current(stalled));
E  = V - R * G.current;
Kb = (G.speed(turning)' * E(turning)) / (G.speed(turning)' * G.speed(turning));
r2 = 1 - sum((E(turning) - Kb * G.speed(turning)) .^ 2) / sum((E(turning) - mean(E(turning))) .^ 2);
freqs = unique(G.freqHz)';

fig = st.fig('F01', 17, 8.2);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax);
st.curve(ax, [0 2.75], [0 2.75] / R, P.ink2, 1.1);
for f = freqs
    m = stalled & G.freqHz == f;
    st.points(ax, V(m), G.current(m), st.freqColor(f));
end
st.note(ax, 0.15, 1.2, sprintf('i_{ST} = v_{in} / R\nR = %.2f \\Omega', R), 'VerticalAlignment', 'top', 'Color', P.ink, 'FontSize', 8.5);
xlim(ax, [0 2.8]); ylim(ax, [0 1.25]); xlabel(ax, 'Input voltage v_{in} = duty \times 12 V (V)'); ylabel(ax, 'Current (A)');
st.title(ax, '(a) Motor not turning: resistance', sprintf('No-load steps with no motion, PWM \\geq 500 Hz, n = %d', nnz(stalled)));

ax = nexttile(tl); st.axes(ax);
st.curve(ax, [0 245], [0 245] * Kb, P.ink2, 1.1);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    m = turning & G.freqHz == freqs(k);
    h(k) = st.points(ax, G.speed(m), E(m), st.freqColor(freqs(k)));
end
st.note(ax, 12, 11.2, sprintf('v_{in} - R i = K_b \\omega\nK_b = %.4f V s/rad\nR^2 = %.4f', Kb, r2), 'VerticalAlignment', 'top', 'Color', P.ink, 'FontSize', 8.5);
xlim(ax, [0 250]); ylim(ax, [0 12]); xlabel(ax, 'Speed (rad/s)'); ylabel(ax, 'Back-EMF, v_{in} - R i (V)');
st.title(ax, '(b) Motor turning: back-EMF constant', sprintf('All steps with motion, n = %d (median of 5 runs)', nnz(turning)));
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');
file = st.save(fig, cfg.figDir, 'F01_dc_motor_model_resistance_and_back_emf');
res.R = R; res.Kb = Kb; res.R2 = r2; res.nStalled = nnz(stalled); res.nTurning = nnz(turning);
end

function [file, res] = figTorqueConstant(T, Kb, cfg)
st = cfg.st; P = st.P;
use = T.grams > 0;                             % the arm pressed on the scale
[b, ci] = lineFit(T.current(use), T.torque(use));
fitted = b(1) * T.current(use) + b(2);
r2 = 1 - sum((T.torque(use) - fitted) .^ 2) / sum((T.torque(use) - mean(T.torque(use))) .^ 2);
freqs = unique(T.freqHz)';

fig = st.fig('F02', 17, 8.4);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 2]); st.axes(ax);
st.curve(ax, [0 5.4], b(2) + b(1) * [0 5.4], P.ink2, 1.1);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    m = use & T.freqHz == freqs(k);
    h(k) = st.points(ax, T.current(m), T.torque(m), st.freqColor(freqs(k)));
end
st.note(ax, 0.2, 0.243, sprintf('\\tau_{ST} = K_m i_{ST} + \\tau_0\nK_m = %.4f \\pm %.4f N m/A\n\\tau_0 = %.3f N m,  R^2 = %.4f', b(1), ci(1), b(2), r2), ...
    'VerticalAlignment', 'top', 'Color', P.ink, 'FontSize', 8.5);
xlim(ax, [0 5.4]); ylim(ax, [0 0.25]); xlabel(ax, 'Stall current (A)'); ylabel(ax, 'Stall torque (N m)');
st.title(ax, '(a) Stall torque against stall current', sprintf('\\tau = scale reading \\times g \\times %.1f mm; %d recordings, 3 per point', 1000 * cfg.armM, nnz(use)));
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');

ax = nexttile(tl); st.axes(ax);
KtF = zeros(size(freqs)); ciF = KtF;
for k = 1:numel(freqs)
    m = use & T.freqHz == freqs(k);
    [bk, ck] = lineFit(T.current(m), T.torque(m));
    KtF(k) = bk(1); ciF(k) = ck(1);
end
yline(ax, b(1), '-', 'Color', P.ink2, 'LineWidth', 1.1);
yline(ax, Kb, '--', 'Color', P.muted, 'LineWidth', 1.1);
for k = 1:numel(freqs)
    c = st.freqColor(freqs(k));
    st.bars(ax, freqs(k), KtF(k), ciF(k), c);
    plot(ax, freqs(k), KtF(k), 'o', 'MarkerSize', 5, 'MarkerFaceColor', c, 'MarkerEdgeColor', 'none', 'LineWidth', 0.6);
end
st.logFreq(ax, freqs);
xr = ax.XLim(2) / 1.05;
st.note(ax, xr, b(1) + 0.0004, 'K_m, all points', 'VerticalAlignment', 'bottom', 'HorizontalAlignment', 'right');
st.note(ax, xr, Kb - 0.0004, 'K_b, no load', 'VerticalAlignment', 'top', 'HorizontalAlignment', 'right', 'Color', P.muted);
ylim(ax, [0.036 0.058]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'K_m (N m/A)');
st.title(ax, '(b) K_m at each frequency', 'Bars: 95 % interval');
file = st.save(fig, cfg.figDir, 'F02_torque_constant');
res.Kt = b(1); res.ci = ci(1); res.tau0 = b(2); res.R2 = r2; res.n = nnz(use);
res.byFrequency = table(freqs', KtF', ciF', 'VariableNames', {'freqHz', 'Kt', 'ci95'});
end

function [file, res] = figStall(T, S, cfg)
st = cfg.st; P = st.P;
SG = stallGroups(T, S, cfg);
SG = SG(SG.duty > 0, :);
freqs = unique(SG.freqHz)';
use = T.duty > 0;
V = T.duty(use) / 100 * cfg.vBus;
R = (V' * V) / (V' * T.current(use));          % least squares of stall current = V / R

fig = st.fig('F03', 17, 13.5);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 2]); st.axes(ax);
rows = sortrows(T(T.freqHz == 5000 & T.run == 1 & T.duty > 0, :), 'duty', 'descend');
C = P.cat(mod((1:height(rows)) - 1, size(P.cat, 1)) + 1, :);
xregion(ax, rows.t1(1), rows.t2(1), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
st.note(ax, mean([rows.t1(1) rows.t2(1)]), 5.5, 'scale read', 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
for i = 1:height(rows)
    tx = rows.trace{i};
    I = tx(:, 2) - cfg.stallInfo.zeroA;
    plot(ax, tx(:, 1), I, 'Color', C(i, :), 'LineWidth', 1.1);
    text(ax, tx(end, 1) + 0.08, mean(I(tx(:, 1) > 4.7)), sprintf('%d %%   %d g', rows.duty(i), rows.grams(i)), ...
        'FontSize', 7.5, 'Color', C(i, :), 'VerticalAlignment', 'middle');
end
xlim(ax, [0 5.9]); xticks(ax, 0:5); ylim(ax, [0 5.9]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Stall current (A)');
st.title(ax, '(a) Stall recording at each duty', 'PWM 5 kHz, run 1 of 3, shaft held by the torque arm on a digital scale. Label: duty and scale reading');

vars = {'torque', 'current'}; yText = {'Stall torque (N m)', 'Stall current (A)'};
main = {'(b) Stall torque against duty', '(c) Stall current against duty'};
sub  = {sprintf('Scale reading \\times g \\times %.1f mm; mean of 3, bars: \\pm1 SD', 1000 * cfg.armM), ...
        sprintf('Dashed: duty \\times 12 V / R with R = %.2f \\Omega', R)};
h = gobjects(size(freqs));
for j = 1:2
    ax = nexttile(tl); st.axes(ax);
    if j == 2, st.curve(ax, [0 100], [0 cfg.vBus / R], P.muted, 1, '--'); end
    for k = 1:numel(freqs)
        g = SG(SG.freqHz == freqs(k), :);
        c = st.freqColor(freqs(k));
        st.bars(ax, g.duty, g.(vars{j}), g.([vars{j} 'SD']), c);
        h(k) = st.series(ax, g.duty, g.(vars{j}), c);
    end
    xlim(ax, [0 104]); xticks(ax, 0:20:100); xlabel(ax, 'Duty (%)'); ylabel(ax, yText{j});
    yl = ylim(ax); ylim(ax, [0 yl(2)]);
    st.title(ax, main{j}, sub{j});
end
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');
file = st.save(fig, cfg.figDir, 'F03_stall_torque_measurement');
res.R = R; res.groups = SG;
end

% ================================================================ characteristic curves and efficiency

function [file, res] = figCharacteristic(S, T, cfg)
% Motor characteristic chart at 12 V in the look of the Lecture 11 chart (slide 20, "DC Motor Performance"),
% as redrawn by fig20_performanceChart of report_figures.m (the user asked for exactly that styling, 27 Nov 2026;
% it does not follow lab_style.m). Units of the slide: torque g cm, speed rpm, current mA, output power mW,
% efficiency %. Speed uses the left axis; current, output power and efficiency are drawn against their own
% dotted axes to the right of the plot, all curves scaled into the speed axis's coordinates.
% Curves (slide 28): straight lines between the measured no-load point (round 2, 21 Nov) and the measured
% stall point (18 Nov); P_out = tau omega and efficiency = P_out / (v_in i) are calculated from those lines.
% Small dots: the measured end points. Green dot with a dark edge: the maximum efficiency.
P = cfg.st.P;
e = endpoints(S, T, 100, []);
c = charCurve(e, cfg.vBus, 100);
gcm = 1 / 9.80665e-5;                          % g cm per N m
rpm = 60 / (2 * pi);
x = c.tau * gcm;
kE = c.atEta; [pMax, kP] = max(c.pOut);
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
col  = {hex('#22628a'), hex('#cc1d1d'), hex('#c9c0b3'), hex('#3b8a2f')};   % speed, current, power, efficiency
lw   = [2.2 2.2 3.0 2.4];
y    = {c.w * rpm, 1000 * c.i, 1000 * c.pOut, 100 * c.eta};
top  = [2500 5000 15000 50];                   % axis tops: speed, current (mA), power (mW), efficiency
step = [250 500 1500 5];                       % ten intervals on every axis, so all share the grid lines
key  = {'Speed', 'Current', 'Power (Out)', 'Efficiency'};
axLabel = {'Speed  (rpm)', 'Current (mA)', 'Power (mW)', 'Efficiency (%)'};
xTop = 2500; scale = top(1) ./ top;            % maps each quantity onto the speed axis
sans = 'Arial';
assert(max(y{1}) < top(1) && max(y{2}) < top(2) && max(y{3}) < top(3) && max(y{4}) < top(4) && max(x) < xTop, ...
    'A curve runs past the top of its axis.');

fig = cfg.st.fig('F04', 17, 10);                % size of report_20: about 8.3 cm tall when printed 6.0 in wide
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
% measured end points: no-load speed and current, stall torque and current
dot = @(xx, yy, cc) plot(ax, xx, yy, 'o', 'MarkerSize', 3.6, 'MarkerFaceColor', cc, 'MarkerEdgeColor', 'none', 'Clipping', 'off');
dot([0 x(end)], [y{1}(1) 0], col{1});
dot([0 x(end)], [y{2}(1) y{2}(end)] * scale(2), col{2});
% maximum efficiency
plot(ax, x(kE), y{4}(kE) * scale(4), 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', col{4}, 'MarkerEdgeColor', P.ink, 'LineWidth', 0.8);
text(ax, x(kE), top(1) * 1.012, sprintf('Max. efficiency %.1f %%', 100 * c.etaMax), 'FontName', sans, 'FontSize', 8, ...
    'Color', P.ink, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'Clipping', 'off');   % in the free margin above the plot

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

file = cfg.st.save(fig, cfg.figDir, 'F04_motor_characteristic_curves_12V');
res.round2 = e; res.pMax = pMax;
res.chart = struct('etaMaxPct', 100 * c.etaMax, 'torqueNm', c.tau(kE), 'torqueGcm', x(kE), 'speedRadS', c.w(kE), ...
    'speedRpm', y{1}(kE), 'currentA', c.i(kE), 'currentMA', y{2}(kE), 'outputW', c.pOut(kE), 'vIn', cfg.vBus, ...
    'noloadRpm', y{1}(1), 'noloadMA', y{2}(1), 'stallGcm', x(end), 'stallMA', y{2}(end), ...
    'pMaxMW', 1000 * pMax, 'pMaxGcm', x(kP), 'pMaxNm', c.tau(kP));
end

function [file, res] = figOptimum(S, T, cfg, Kt)
% Where the efficiency at 12 V is largest, with the spread that the scatter of the measured end points allows.
% Dashed: the same no-load and stall currents with a friction torque that stays constant under load,
% tau_L = Km (i - i_NL), a lower bound for the efficiency.
st = cfg.st; P = st.P;
e = endpoints(S, T, 100, []);
c = charCurve(e, cfg.vBus, 100);
o = optimum(e, cfg.vBus);
tone = P.round2;
i = linspace(e.iNL, e.iS, 2001)';
f.tau = Kt * (i - e.iNL); f.w = e.wNL * (e.iS - i) / (e.iS - e.iNL); f.eta = f.tau .* f.w ./ (cfg.vBus * i);
[f.etaMax, kf] = max(f.eta);
top = 1.3 * 100 * o.eta;

fig = st.fig('F05', 17, 9.2);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax); h = gobjects(1, 2);
xline(ax, o.tauTheory, ':', 'Color', tone, 'LineWidth', 1);
h(2) = st.curve(ax, f.tau, 100 * f.eta, P.muted, 1.3, '--');
h(1) = st.curve(ax, c.tau, 100 * c.eta, tone, 1.6);
errorbar(ax, o.tau, 100 * o.eta, 100 * (o.eta - o.etaCI(1)), 100 * (o.etaCI(2) - o.eta), o.tau - o.tauCI(1), o.tauCI(2) - o.tau, ...
    'Color', tone, 'LineWidth', 0.9, 'CapSize', 3);
plot(ax, o.tau, 100 * o.eta, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', tone, 'MarkerEdgeColor', 'none', 'LineWidth', 0.6);
xlim(ax, [0 0.115]); ylim(ax, [0 top]); xlabel(ax, 'Load torque (N m)'); ylabel(ax, 'Efficiency (%)');
st.title(ax, '(a) Efficiency against load torque at 12 V', 'Bars: 95 % interval from the end points. Dotted: i = \surd(i_{NL} i_{ST})');

ax = nexttile(tl); st.axes(ax);
st.curve(ax, f.w, 100 * f.eta, P.muted, 1.3, '--');
st.curve(ax, c.w, 100 * c.eta, tone, 1.6);
errorbar(ax, o.speed, 100 * o.eta, 100 * (o.eta - o.etaCI(1)), 100 * (o.etaCI(2) - o.eta), o.speed - o.speedCI(1), o.speedCI(2) - o.speed, ...
    'Color', tone, 'LineWidth', 0.9, 'CapSize', 3);
plot(ax, o.speed, 100 * o.eta, 'o', 'MarkerSize', 5.5, 'MarkerFaceColor', tone, 'MarkerEdgeColor', 'none', 'LineWidth', 0.6);
xlim(ax, [0 250]); ylim(ax, [0 top]); xlabel(ax, 'Speed (rad/s)'); ax.YTickLabel = {};
st.title(ax, '(b) The same curves against speed', sprintf('The peak is at %.0f %% of the no-load speed', 100 * o.speed / e.wNL));
labels = {sprintf('Straight line between the measured end points: %.1f %% at %.3f N m, %.0f rad/s, %.2f A, %.1f W out for %.1f W in', ...
              100 * o.eta, o.tau, o.speed, o.current, o.pOut, o.pIn), ...
          sprintf('Friction torque constant under load, \\tau_L = K_m (i - i_{NL}): %.1f %% at %.3f N m, %.0f rad/s, %.2f A', ...
              100 * f.etaMax, f.tau(kf), f.w(kf), i(kf))};
st.legendBelow(tl, ax, h, labels, 'Maximum efficiency at 12 V', 1);
file = st.save(fig, cfg.figDir, 'F05_maximum_efficiency_12V');
res.table = [table("Round 2 no-load point (21 Nov), stall set of 18 Nov", 'VariableNames', {'rig'}), struct2table(o.row)];
res.endpoints = e;
res.constantFriction = struct('etaMaxPct', 100 * f.etaMax, 'torqueNm', f.tau(kf), 'speedRadS', f.w(kf), 'currentA', i(kf));
end

function o = optimum(e, vBus)
% Peak of the efficiency of the straight-line characteristic, the closed form, and a 95 % interval
% from 4000 draws of the four end-point values (normal, SD between recordings).
c = charCurve(e, vBus, 100);
k = c.atEta;
o.eta = c.etaMax; o.tau = c.tau(k); o.speed = c.w(k); o.current = c.i(k); o.pOut = c.pOut(k); o.pIn = c.pIn(k);
near = c.tau(c.eta >= 0.95 * c.etaMax);
o.band = [near(1) near(end)];                  % torque range within 95 % of the peak
o.currentTheory = sqrt(e.iNL * e.iS);          % d(eta)/d(tau) = 0 for the line model
o.tauTheory = e.tS * (o.currentTheory - e.iNL) / (e.iS - e.iNL);
rng(271);
n = 4000; d = zeros(n, 3);
for i = 1:n
    f = e;
    f.wNL = e.wNL + e.wNLsd * randn; f.iNL = max(e.iNL + e.iNLsd * randn, 0.01);
    f.tS  = e.tS + e.tSsd * randn;   f.iS  = e.iS + e.iSsd * randn;
    cc = charCurve(f, vBus, 100);
    d(i, :) = [cc.etaMax, cc.tau(cc.atEta), cc.w(cc.atEta)];
end
o.etaCI = [qtl(d(:, 1), 0.025) qtl(d(:, 1), 0.975)];
o.tauCI = [qtl(d(:, 2), 0.025) qtl(d(:, 2), 0.975)];
o.speedCI = [qtl(d(:, 3), 0.025) qtl(d(:, 3), 0.975)];
o.row = struct('noLoadSpeed', e.wNL, 'noLoadCurrent', e.iNL, 'stallTorque', e.tS, 'stallCurrent', e.iS, ...
    'etaMaxPct', 100 * o.eta, 'etaLowPct', 100 * o.etaCI(1), 'etaHighPct', 100 * o.etaCI(2), ...
    'torqueNm', o.tau, 'torqueLow', o.tauCI(1), 'torqueHigh', o.tauCI(2), ...
    'speedRadS', o.speed, 'speedLow', o.speedCI(1), 'speedHigh', o.speedCI(2), ...
    'currentA', o.current, 'currentTheoryA', o.currentTheory, 'outputW', o.pOut, 'inputW', o.pIn, ...
    'torque95Low', o.band(1), 'torque95High', o.band(2));
end

function [file, res] = figSpeedTorque(S, T, cfg)
st = cfg.st; P = st.P;
duties = [20 40 60 80 100]; freqs = [200 2000 20000];
nf = numel(freqs);
fig = st.fig('F06', 17, 7.6);
tl = tiledlayout(fig, 1, nf, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(size(duties));
res = struct('freqHz', freqs, 'duty', duties, 'wNL', nan(nf, numel(duties)), 'tS', nan(nf, numel(duties)));
for j = 1:nf
    ax = nexttile(tl); st.axes(ax);
    for i = 1:numel(duties)
        e = endpoints(S, T, duties(i), freqs(j));
        res.wNL(j, i) = e.wNL; res.tS(j, i) = e.tS;
        if isnan(e.wNL) || isnan(e.tS), continue, end
        hi = st.curve(ax, [0 e.tS], [e.wNL 0], P.cat(i, :), 1.5);
        st.points(ax, [0 e.tS], [e.wNL 0], P.cat(i, :));
        if j == nf || ~isgraphics(h(i)), h(i) = hi; end
    end
    xlim(ax, [0 0.24]); ylim(ax, [0 240]); xlabel(ax, 'Torque (N m)');
    ax.XTick = 0:0.08:0.24;
    if j == 1, ylabel(ax, 'Speed (rad/s)'); else, ax.YTickLabel = {}; end
    st.title(ax, sprintf('(%c) PWM %s', 'a' + j - 1, st.freqLabel(freqs(j))), 'No-load speed and stall torque');
end
st.legendBelow(tl, ax, h, arrayfun(@(d) sprintf('%d %% = %.1f V', d, d / 100 * cfg.vBus), duties, 'UniformOutput', false), 'Duty');
file = st.save(fig, cfg.figDir, 'F06_speed_torque_by_duty');
end

function [file, res] = figEfficiency(T, S, cfg)
st = cfg.st; P = st.P;
SG = stallGroups(T, S, cfg);
SG = SG(SG.duty > 0 & ~isnan(SG.etaMax), :);
freqs = unique(SG.freqHz)';
fig = st.fig('F10', 17, 8);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 2]); st.axes(ax);
h = gobjects(size(freqs));
for k = 1:numel(freqs)
    g = sortrows(SG(SG.freqHz == freqs(k), :), 'duty');
    h(k) = st.series(ax, g.duty, 100 * g.etaMax, st.freqColor(freqs(k)));
end
xlim(ax, [0 104]); xticks(ax, 0:10:100); ylim(ax, [0 50]); xlabel(ax, 'Duty (%)'); ylabel(ax, 'Maximum efficiency (%)');
st.title(ax, '(a) Against duty', 'Peak of the curve at each duty; input power = duty \times 12 V \times I');
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');

ax = nexttile(tl); st.axes(ax);
duties = [30 50 70 100]; C = P.cat(1:4, :);
for i = 1:numel(duties)
    g = sortrows(SG(SG.duty == duties(i), :), 'freqHz');
    st.series(ax, g.freqHz, 100 * g.etaMax, C(i, :));
    text(ax, g.freqHz(end) * 1.3, 100 * g.etaMax(end), sprintf('%d %%', duties(i)), 'FontSize', 8, 'Color', C(i, :), 'VerticalAlignment', 'middle');
end
st.logFreq(ax, freqs); ax.XLim(2) = 20000 * 4.5;
ylim(ax, [0 50]); ax.YTickLabel = {}; xlabel(ax, 'PWM frequency (Hz)');
st.title(ax, '(b) Against frequency', 'Label: duty');
file = st.save(fig, cfg.figDir, 'F10_efficiency_vs_duty_and_pwm_frequency');
res.best = SG(SG.etaMax == max(SG.etaMax), :); res.groups = SG;
end

% ================================================================ PWM

function file = figPwmPrinciple(dirs, cfg)
st = cfg.st; P = st.P;
r = loadRun(fullfile(dirs.sm2, 'Bipolar_10Hz_1.mat'), -1);
duties = [30 50 80]; C = P.cat(1:3, :);
I = cell(1, 3); W = cell(1, 3);
for i = 1:3
    k0 = find(r.stepId == round((duties(i) + 100) / 10) + 1, 1);
    seg = (k0 + 1000):(k0 + 1499);                           % 0.5 s = 5 PWM periods, 1 s after the step
    zero = mean(r.adc((k0 - 500):(k0 - 50)));
    I{i} = -(r.adc(seg) - zero) / r.perA;                    % round 2: the sensor reads the current reversed
    W{i} = r.speed(seg);
end
t = (0:499)' / cfg.fs;
per = round(cfg.fs / 10);                                    % samples in one 10 Hz PWM period
V = cell(1, 3);
for i = 1:3, V{i} = cfg.vBus * pwmWave(numel(t), pwmOnset(I{i}, per), per, duties(i) / 100); end

fig = st.fig('F07', 17, 13.5);
tl = tiledlayout(fig, 5, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 1]); st.axes(ax);
drawSignalLanes(ax, P, t, V, C, arrayfun(@(d) sprintf('%d %%', d), duties, 'UniformOutput', false));
xlim(ax, [0 0.5]); ax.XTickLabel = {}; ylabel(ax, 'Signal sent');
st.title(ax, '(a) Signal sent: 10 Hz PWM, sign-magnitude', ...
    'Motor voltage: high = 12 V, low = 0 V. Drawn from the commanded duty, edges aligned to the measured current');
ax = nexttile(tl, [2 1]); st.axes(ax); h = gobjects(1, 3);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
for i = 1:3, h(i) = st.curve(ax, t, I{i}, C(i, :), 1.2); end
xlim(ax, [0 0.5]); ax.XTickLabel = {}; ylabel(ax, 'Current (A)');
st.title(ax, '(b) Current', ...
    sprintf('At 0 V the driver shorts the motor, so the current reverses and brakes it. Mean %.2f, %.2f, %.2f A', mean(I{1}), mean(I{2}), mean(I{3})));
ax = nexttile(tl, [2 1]); st.axes(ax);
for i = 1:3, st.curve(ax, t, W{i}, C(i, :), 1.2); end
xlim(ax, [0 0.5]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Speed (rad/s)');
st.title(ax, '(c) Speed', sprintf('Mean %.0f, %.0f, %.0f rad/s: the mean follows duty \\times 12 V; at 10 Hz the motor still follows every pulse', ...
    mean(W{1}), mean(W{2}), mean(W{3})));
st.legendBelow(tl, ax, h, arrayfun(@(d) sprintf('%d %%', d), duties, 'UniformOutput', false), 'Duty');
file = st.save(fig, cfg.figDir, 'F07_pwm_and_duty_cycle_principle');
end

function file = figDutyFrequency(G, sm2, cfg, var, yText, rippleText, dutyLines, legendPlace, name)
% (a) var against duty, one line per PWM frequency (no-load steps). (b) var against PWM frequency at a
% few duties and (c) its ripple against PWM frequency (sign-magnitude bipolar sweep, 5 Hz to 20 kHz).
st = cfg.st; P = st.P;
freqs = unique(G.freqHz)';
B = aggDuty(sm2); pwm = unique(B.freqHz)';
at = @(v, d) arrayfun(@(f) mean(abs(B.(v)(B.freqHz == f & abs(B.duty) == d))), pwm);
what = strtok(yText, ' ');

fig = st.fig(name, 17, 13);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 2]); st.axes(ax);
h = gobjects(1, numel(freqs));
for i = 1:numel(freqs)
    g = sortrows(G(G.freqHz == freqs(i), :), 'duty');
    c = st.freqColor(freqs(i));
    if strcmp(var, 'speed'), st.bars(ax, g.duty, g.speed, g.speedSD, c); end
    h(i) = st.series(ax, g.duty, g.(var), c);
end
xlim(ax, [0 104]); xticks(ax, 0:10:100); xlabel(ax, 'Duty (%)'); ylabel(ax, yText);
yl = ylim(ax); ylim(ax, [0 yl(2)]);
lg = st.legendIn(ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), legendPlace, 'PWM frequency');
if strcmp(var, 'current'), lg.NumColumns = 4; lg.Location = 'south'; else, lg.NumColumns = 2; end
if strcmp(var, 'speed')
    Q = poolFreq(G); m = Q.duty >= 30; fit = polyfit(Q.duty(m), Q.speed(m), 1);        % as in the report text and F20
    st.note(ax, 56, 0.2 * yl(2), sprintf('Line through the medians of 30 to 100 %% duty:\n%.2f rad/s per %% duty, crossing zero at %.1f %% duty', fit(1), -fit(2) / fit(1)));
    st.title(ax, '(a) Speed against duty', 'No load (reverse direction, drawn as magnitudes), median of 5 runs; bars: \pm1 SD between runs');
else
    st.title(ax, '(a) Current against duty', 'No load, median of 5 runs. It rises while the motor is stalled, then stays level once it turns');
end

ax = nexttile(tl); st.axes(ax); st.logFreq(ax, pwm); ax.XLim(2) = max(pwm) * 3.2;
place = {'middle', 'middle', 'middle', 'middle'};
if strcmp(var, 'current'), place = {'top', 'bottom'}; end      % the lines end close together
for j = 1:numel(dutyLines)
    y = at(['mean_' var], dutyLines(j));
    st.curve(ax, pwm, y, P.muted, 1);
    for k = 1:numel(pwm), st.points(ax, pwm(k), y(k), st.freqColor(pwm(k))); end
    text(ax, max(pwm) * 1.3, y(end), sprintf('%d %%', dutyLines(j)), 'FontSize', 8, 'Color', P.ink2, 'VerticalAlignment', place{j});
end
ylabel(ax, yText); xlabel(ax, 'PWM frequency (Hz)'); yl = ylim(ax); ylim(ax, [0 yl(2)]);
labels = ax.XTickLabel; labels{pwm == 10000} = ''; ax.XTickLabel = labels;
st.title(ax, ['(b) ' what ' against PWM frequency'], 'Sign-magnitude sweep. Label: duty');

ax = nexttile(tl); st.axes(ax); st.logFreq(ax, pwm);
rip = cell2mat(arrayfun(@(d) at(['mean_' var 'Ripple'], d), (30:10:90)', 'UniformOutput', false));
hBand = fill(ax, [pwm fliplr(pwm)], [min(rip, [], 1) fliplr(max(rip, [], 1))], P.shade, 'EdgeColor', 'none');
y = at(['mean_' var 'Ripple'], 50);
hLine = st.curve(ax, pwm, y, P.muted, 1.2);
for k = 1:numel(pwm), st.points(ax, pwm(k), y(k), st.freqColor(pwm(k))); end
if strcmp(var, 'current'), set(ax, 'YScale', 'log'); ylim(ax, [0.05 5]); else, yl = ylim(ax); ylim(ax, [0 yl(2)]); end
ylabel(ax, rippleText); xlabel(ax, 'PWM frequency (Hz)');
st.legendIn(ax, [hLine hBand], {[char(177) '50 % duty'], ['range, ' char(177) '30 to 90 %']}, 'northeast');
if strcmp(var, 'current')
    st.title(ax, '(c) Ripple against PWM frequency', 'SD of the 1 kHz samples (hidden above 500 Hz)');
else
    st.title(ax, '(c) Ripple against PWM frequency', 'SD of the 1 kHz samples inside each step');
end
file = st.save(fig, cfg.figDir, name);
end

% ================================================================ current signal conditioning

function [file, res] = figConditioning(dirs, cfg)
st = cfg.st; P = st.P;
cal = current_calibration();
L = dir(fullfile(dirs.cal, 'Calibrate_*A.mat'));
I = zeros(numel(L), 1); adc = I;
for k = 1:numel(L)
    I(k) = str2double(regexp(L(k).name, '^Calibrate_([\d.]+)A', 'tokens', 'once'));
    v = load(fullfile(L(k).folder, L(k).name)).data.get('Current (PA1)').Values;
    x = double(squeeze(v.Data));
    adc(k) = mean(x(v.Time >= 0.5));
end
[I, o] = sort(I); adc = adc(o);
b = [I ones(size(I))] \ adc;
resid = adc - (b(1) * I + b(2));
r2 = 1 - sum(resid .^ 2) / sum((adc - mean(adc)) .^ 2);
xl = [-0.2 6.4];

fig = st.fig('F11', 17, 13.5);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax);
h1 = st.curve(ax, xl, b(1) * xl + b(2), P.ink, 1.3);
hP = plot(ax, I, adc, 'o', 'MarkerSize', 6, 'MarkerFaceColor', P.blue, 'MarkerEdgeColor', 'none', 'LineWidth', 0.6);
st.note(ax, 0, 2590, sprintf('ADC = %.3f I + %.2f\nR^2 = %.5f', b(1), b(2), r2), 'VerticalAlignment', 'top', 'Color', P.ink, 'FontSize', 8.5);
xlim(ax, xl); ylim(ax, [2100 2600]); xlabel(ax, 'Current set on the bench supply (A)'); ylabel(ax, 'ADC reading (counts)');
st.legendIn(ax, [hP h1], {'Mean of 10 s at each current', 'Least-squares line'}, 'southeast');
st.title(ax, '(a) Step 1: calibration', sprintf('Bench supply in constant-current mode, %d currents', numel(I)));

ax = nexttile(tl); st.axes(ax);
yline(ax, 0, '-', 'Color', P.ink, 'LineWidth', 1);
plot(ax, I, 1000 * resid / b(1), 'o', 'MarkerSize', 6, 'MarkerFaceColor', P.blue, 'MarkerEdgeColor', 'none', 'LineWidth', 0.6);
xlim(ax, xl); ylim(ax, [-20 20]); xlabel(ax, 'Current set on the bench supply (A)'); ylabel(ax, 'Converted - supply reading (mA)');
st.title(ax, '(b) Check of step 1: error in amps', sprintf('I = (ADC - %.1f) / %.2f; RMS error %.0f mA', b(2), b(1), 1000 * sqrt(mean((resid / b(1)) .^ 2))));

ax = nexttile(tl, [1 2]); st.axes(ax);
r = loadRun(fullfile(dirs.nl2, 'Noload_100Hz_steps-5to-100_1.mat'), 1);
idle = mean(r.adc(r.t > 0.5 & r.t < 1.9));
raw = cal.toA(r.adc); raw(r.adc < 1000) = cal.toA(idle);
zeroed = raw - cal.toA(idle);
[bf, af] = butter(cfg.order, cfg.fc / (cfg.fs / 2));
filtered = filter(bf, af, zeroed);
show = r.t >= 0.3 & r.t <= 30;
hR = plot(ax, r.t(show), zeroed(show), '.', 'Color', P.muted, 'MarkerSize', 3);
hF = st.curve(ax, r.t(show), filtered(show), P.blue, 1.4);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
for d = 1:4, st.note(ax, 2 + 8 * (d - 1) + 0.2, -0.82, sprintf('duty %d %%', 5 * d)); xline(ax, 2 + 8 * (d - 1), ':', 'Color', P.ink2, 'LineWidth', 0.8); end
xlim(ax, [0.3 30]); ylim(ax, [-1 3.4]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Current (A)');
lg = st.legendIn(ax, [hR hF], {'Zeroed samples, 1 kHz', sprintf('Low-pass filtered, %g Hz', cfg.fc)}, 'northwest');
st.title(ax, '(c) Steps 2 and 3: zero offset and low-pass filter', ...
    sprintf('No-load run at 100 Hz PWM: idle reading (%.0f counts) subtracted; order %d Butterworth removes the PWM ripple', idle, cfg.order));
% The legend goes in the middle between the duty-step lines at 2 s and 10 s, so that no dotted line runs through it.
drawnow;                                       % lays out the tiles: the axes position is final
p = ax.InnerPosition; xToFig = @(x) p(1) + (x - ax.XLim(1)) / diff(ax.XLim) * p(3);
lg.Position(1) = (xToFig(2) + xToFig(10)) / 2 - lg.Position(3) / 2;
if lg.Position(3) > xToFig(10) - xToFig(2), warning('requirement_figures:F11legend', 'F11 (c): the legend is wider than the 2 s to 10 s gap.'); end
file = st.save(fig, cfg.figDir, 'F11_current_signal_conditioning');
res.slope = b(1); res.offset = b(2); res.R2 = r2; res.rmsmA = 1000 * sqrt(mean((resid / b(1)) .^ 2)); res.idleCounts = idle;
end

% ================================================================ H-bridge modes

function [file, res] = figBridgeWaveforms(dirs, cfg)
st = cfg.st; P = st.P;
runs = {loadRun(fullfile(dirs.sm2, 'Bipolar_5Hz_1.mat'), -1), loadRun(fullfile(dirs.lap2, 'Bipolar_LAP_5Hz_1.mat'), -1)};
tone = {P.sm, P.lap};
I = cell(1, 2); W = cell(1, 2);
for j = 1:2
    r = runs{j};
    k0 = find(r.stepId == 16, 1);                            % duty +50 %
    seg = (k0 + 1000):(k0 + 1799);                           % 0.8 s = 4 PWM periods
    zero = mean(r.adc((k0 - 500):(k0 - 50)));
    I{j} = -(r.adc(seg) - zero) / r.perA; W{j} = r.speed(seg);
end
t = (0:799)' / cfg.fs;
rms = @(x) sqrt(mean(x .^ 2));
per = round(cfg.fs / 5);                                     % samples in one 5 Hz PWM period
% command +50 %: SM is +12 V for 50 % of the period, then 0 V; LAP is +12 V for 75 %, then -12 V
V = {cfg.vBus * pwmWave(numel(t), pwmOnset(I{1}, per), per, 0.50), ...
     cfg.vBus * (2 * pwmWave(numel(t), pwmOnset(I{2}, per), per, 0.75) - 1)};

fig = st.fig('F12', 17, 13);
tl = tiledlayout(fig, 5, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl, [1 1]); st.axes(ax);
drawSignalLanes(ax, P, t, V, vertcat(tone{:}), {'SM', 'LAP'});
xlim(ax, [0 0.8]); ax.XTickLabel = {}; ylabel(ax, 'Signal sent');
st.title(ax, '(a) Signal sent at command +50 %, 5 Hz PWM', ...
    'Motor voltage: high = +12 V, grey line = 0 V, low = -12 V. Drawn from the command, edges aligned to the current');
ax = nexttile(tl, [2 1]); st.axes(ax); h = gobjects(1, 2);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
for j = 1:2, h(j) = st.curve(ax, t, I{j}, tone{j}, 1.3); end
xlim(ax, [0 0.8]); ax.XTickLabel = {}; ylabel(ax, 'Current (A)');
st.title(ax, '(b) Current', ...
    sprintf('SM: +12 V for 50 %% of the period, then 0 V. LAP: +12 V for 75 %%, then -12 V. RMS %.2f A and %.2f A', rms(I{1}), rms(I{2})));
ax = nexttile(tl, [2 1]); st.axes(ax);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
for j = 1:2, st.curve(ax, t, W{j}, tone{j}, 1.3); end
xlim(ax, [0 0.8]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Speed (rad/s)');
st.title(ax, '(c) Speed', sprintf('Mean %.0f and %.0f rad/s: the same average, but LAP reverses the motor in every period (%.0f to %.0f rad/s)', ...
    mean(W{1}), mean(W{2}), min(W{2}), max(W{2})));
st.legendBelow(tl, ax, h, {'Sign-magnitude', 'Locked anti-phase'}, '');
file = st.save(fig, cfg.figDir, 'F12_hbridge_modes_measured_waveforms');
res = struct('rmsSM', rms(I{1}), 'rmsLAP', rms(I{2}), 'speedSM', mean(W{1}), 'speedLAP', mean(W{2}), ...
    'lapMin', min(W{2}), 'lapMax', max(W{2}), 'peakLAP', max(abs(I{2})), 'peakSM', max(abs(I{1})));
end

function file = figModeGrid(sm2, lap2, cfg, var, yText, yl, subOf, ttl, name)
% One panel per PWM frequency: sign-magnitude and locked anti-phase against duty (the user keeps the word duty for the
% signed command, -100 to +100 %).
st = cfg.st; P = st.P;
freqs = unique(sm2.freqHz)'; n = numel(freqs);
fig = st.fig(name, 17, 14.5);
tl = tiledlayout(fig, 3, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, ttl, 'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
h = gobjects(1, 2);
for i = 1:n
    ax = nexttile(tl); st.axes(ax);
    gs = stepStats(sm2, freqs(i)); gl = stepStats(lap2, freqs(i));
    yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    if ~isempty(gl)
        h(2) = plot(ax, gl.duty, gl.(['mean_' var]), '-o', 'Color', P.lap, 'LineWidth', 1.2, 'MarkerSize', 3.2, 'MarkerFaceColor', P.lap, 'MarkerEdgeColor', 'none', 'LineWidth', 1.2);
    end
    h(1) = plot(ax, gs.duty, gs.(['mean_' var]), '-o', 'Color', P.sm, 'LineWidth', 1.2, 'MarkerSize', 3.2, 'MarkerFaceColor', P.sm, 'MarkerEdgeColor', 'none');
    xlim(ax, [-100 100]); xticks(ax, -100:50:100);
    if mod(i, 3) == 2, ax.XTickLabel = {'', '-50', '0', '50', ''}; end     % middle column: its -100 and 100 would run into the neighbours' 100 and -100
    if ~isempty(yl), ylim(ax, yl)
    else                                       % 12 % headroom, so the subtitle stays clear of the highest point
        top = max(gs.(['mean_' var])); if ~isempty(gl), top = max(top, max(gl.(['mean_' var]))); end
        ylim(ax, [0 max(1.12 * top, 0.1)]);
    end
    if i > n - 3, xlabel(ax, 'Duty (%)'); end      % the tick values stay on every panel
    if mod(i, 3) == 1, ylabel(ax, yText); elseif ~isempty(yl), ax.YTickLabel = {}; end
    st.title(ax, sprintf('(%c) PWM %s', 'a' + i - 1, st.freqLabel(freqs(i))), subOf(gs, gl));
end
if ~isgraphics(h(2)), h(2) = plot(ax, NaN, NaN, '-o', 'Color', P.lap, 'MarkerFaceColor', P.lap, 'MarkerEdgeColor', 'none'); end
st.legendBelow(tl, ax, h, {'Sign-magnitude', 'Locked anti-phase'}, '');
file = st.save(fig, cfg.figDir, name);
end

function s = zeroText(gs, gl)
if isempty(gl), s = sprintf('zero speed at: SM %.0f %%, LAP pending', zeroSpeedDuty(gs));
else, s = sprintf('zero speed at: SM %.0f %%, LAP %.0f %%', zeroSpeedDuty(gs), max(zeroSpeedDuty(gl), 0));
end
end

function s = rippleText(gs, gl)
if isempty(gl), s = sprintf('largest: SM %.2f A, LAP pending', max(gs.mean_currentRipple));
else, s = sprintf('largest: SM %.2f A, LAP %.2f A', max(gs.mean_currentRipple), max(gl.mean_currentRipple));
end
end

function file = figModeSummary(sm2, lap2, cfg)
st = cfg.st; P = st.P;
M = {modeNumbers(sm2), modeNumbers(lap2)};
freqs = M{1}.freqHz';
fig = st.fig('F15', 17, 8.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax); st.logFreq(ax, freqs);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h2 = st.series(ax, M{2}.freqHz, M{2}.zeroDuty, P.lap);
h1 = st.series(ax, M{1}.freqHz, M{1}.zeroDuty, P.sm);
ylim(ax, [-2 20]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'Zero-speed duty (%)');
st.legendIn(ax, [h1 h2], {'Sign-magnitude', 'Locked anti-phase'}, 'southeast');
st.title(ax, '(a) Dead band', 'Duty where the fitted line crosses zero speed');

ax = nexttile(tl); st.axes(ax); st.logFreq(ax, freqs); set(ax, 'YScale', 'log');
h1 = st.series(ax, M{1}.freqHz, max(M{1}.currentRipple50, 1e-3), P.sm);
h2 = st.series(ax, M{2}.freqHz, max(M{2}.currentRipple50, 1e-3), P.lap);
h3 = plot(ax, M{2}.freqHz, max(M{2}.currentRipple0, 1e-3), '--o', 'Color', P.lap, 'LineWidth', 1.1, 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.lap);
ylim(ax, [0.005 30]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'Current ripple, SD (A)');
st.legendIn(ax, [h1 h2 h3], {['Sign-magnitude, ' char(177) '50 % duty'], ['Locked anti-phase, ' char(177) '50 % duty'], 'Locked anti-phase, 0 % duty'}, 'northeast');
st.title(ax, '(b) Current ripple', 'SD of the 1 kHz samples (hidden above 500 Hz)');
file = st.save(fig, cfg.figDir, 'F15_sm_vs_lap_dead_band_and_ripple');
end

function M = modeNumbers(T)
% Key numbers of a stepped sweep, one row per PWM frequency.
freqHz = unique(T.freqHz); n = numel(freqHz);
[zeroDuty, speed100, current50, currentRipple0, currentRipple50] = deal(NaN(n, 1));
for i = 1:n
    g = stepStats(T, freqHz(i));
    at = @(v, d) mean(abs(g.(v)(abs(g.duty) == d)));
    zeroDuty(i) = zeroSpeedDuty(g); speed100(i) = at('mean_speed', 100); current50(i) = at('mean_current', 50);
    currentRipple0(i) = g.mean_currentRipple(g.duty == 0); currentRipple50(i) = at('mean_currentRipple', 50);
end
M = table(freqHz, zeroDuty, speed100, current50, currentRipple0, currentRipple50);
end

% ================================================================ speed signal: FFT and low-pass filter

function [files, res] = figSpectra(dirs, cfg)
% FFT of the raw speed (before the low-pass filter) at 50 % duty for each PWM frequency. No spectrum of a
% filtered signal is taken anywhere: the FFT comes before the filter (user's rule, 23 Nov 2026).
%   F16   nine panels, logarithmic frequency axis, linear amplitude
%   F16b  the same spectra with a logarithmic amplitude axis too, one scale for all panels
%   F16d, F16e  F16 and F16b with the frequency axis labelled in powers of ten
%   F16c  height of the PWM line against PWM frequency in both drive modes
S = spectraSet(dirs, cfg, [5 10 50 100 200 500 1000 2000 20000], 'sm');
L = spectraSet(dirs, cfg, [5 10 50 200], 'lap');
[fileC, slopeDb] = drawLineSummary(S, L, cfg);
files = {drawSpectra(S, cfg, false), drawSpectra(S, cfg, true), fileC, ...        % all on a logarithmic frequency axis
    drawSpectra(S, cfg, false, true), drawSpectra(S, cfg, true, true)};
res.lines = struct2table(rmfield(S, {'f', 'a'}));
res.lap   = struct2table(rmfield(L, {'f', 'a'}));
res.slopeDb = slopeDb;
end

function files = figSpectraEach(dirs, cfg)
% One graph per PWM frequency: FFT of the raw (unfiltered) speed at 50 % duty, logarithmic
% frequency axis labelled 10^0, 10^1, 10^2, linear amplitude. Written to figDir/fft_each_frequency.
outDir = fullfile(cfg.figDir, 'fft_each_frequency');
if ~exist(outDir, 'dir'), mkdir(outDir); end
sets = {spectraSet(dirs, cfg, [5 10 50 100 200 500 1000 2000 20000], 'sm'), 'sm', 'sign-magnitude', 'SM'; ...
        spectraSet(dirs, cfg, [5 10 50 200], 'lap'), 'lap', 'locked anti-phase', 'LAP'};
st = cfg.st; P = st.P; nyq = cfg.fs / 2;
pwmStyle   = {'v', 'MarkerSize', 6, 'MarkerFaceColor', P.ink, 'MarkerEdgeColor', 'none'};
harmStyle  = {'v', 'MarkerSize', 5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink, 'LineWidth', 0.8};
shaftStyle = {'^', 'MarkerSize', 6, 'MarkerFaceColor', P.muted, 'MarkerEdgeColor', 'none'};
files = {};
for s = 1:size(sets, 1)
    S = sets{s, 1};
    for i = 1:numel(S)
        q = S(i); use = q.f >= 1;
        fig = st.fig('FFT', 17, 9.5);
        tl = tiledlayout(fig, 1, 1, 'Padding', 'compact');
        ax = nexttile(tl); st.axes(ax);
        st.curve(ax, q.f(use), q.a(use), st.freqColor(q.pwm), 1.0);
        set(ax, 'XScale', 'log', 'XLim', [1 nyq], 'XTick', [1 10 100], 'XTickLabel', {'10^0', '10^1', '10^2'}, 'XMinorTick', 'on');
        top = max(q.a(use)); ylim(ax, [0 1.36 * top]); yPwm = 1.27 * top; yShaft = 1.13 * top;
        plot(ax, q.shaft, yShaft, shaftStyle{:});
        h = plot(ax, NaN, NaN, shaftStyle{:}); labels = {sprintf('Shaft rotation, %.1f Hz', q.shaft)};
        if q.pwm <= nyq
            fh = (2:9) * q.pwm; fh = fh(fh <= nyq);
            if ~isempty(fh)
                plot(ax, fh, yPwm * ones(size(fh)), harmStyle{:});
                h = [plot(ax, NaN, NaN, harmStyle{:}), h]; labels = [{'PWM harmonics, 2 to 9 times'}, labels]; %#ok<AGROW>
            end
            plot(ax, q.pwm, yPwm, pwmStyle{:});
            h = [plot(ax, NaN, NaN, pwmStyle{:}), h]; labels = [{'PWM frequency'}, labels]; %#ok<AGROW>
        end
        if q.pwm < nyq,      sub = sprintf('PWM line %.2f rad/s, shaft line %.2f rad/s', q.pwmLine, q.shaftLine);
        elseif q.pwm == nyq, sub = sprintf('PWM at the 500 Hz limit; shaft line %.2f rad/s', q.shaftLine);
        else,                sub = sprintf('PWM above 500 Hz, not visible; shaft line %.2f rad/s', q.shaftLine);
        end
        st.title(ax, sprintf('Raw speed FFT, %s, PWM %s, 50 %% duty', sets{s, 3}, st.freqLabel(q.pwm)), sub);
        xlabel(ax, 'Frequency (Hz)'); ylabel(ax, 'Amplitude (rad/s)');
        st.legendBelow(tl, ax, h, labels, sprintf('Before the filter. Hann window, mean of %d recordings, 1 kHz sampling', q.n));
        files{end + 1} = st.save(fig, outDir, sprintf('FFT_raw_%s_PWM_%05gHz', sets{s, 4}, q.pwm)); %#ok<AGROW>
    end
end
end

function files = figSpectraStacked(dirs, cfg)
% The raw-speed spectra of figSpectraEach stacked in one figure per drive mode, one row per PWM
% frequency, on a shared logarithmic frequency axis (10^0 to 500 Hz); each row has its own linear scale.
outDir = fullfile(cfg.figDir, 'fft_each_frequency');
if ~exist(outDir, 'dir'), mkdir(outDir); end
sets = {spectraSet(dirs, cfg, [5 10 50 100 200 500 1000 2000 20000], 'sm'), 'sign-magnitude', 'SM'; ...
        spectraSet(dirs, cfg, [5 10 50 200], 'lap'), 'locked anti-phase', 'LAP'};
st = cfg.st; P = st.P; nyq = cfg.fs / 2;
pwmStyle   = {'v', 'MarkerSize', 4.5, 'MarkerFaceColor', P.ink, 'MarkerEdgeColor', 'none'};
harmStyle  = {'v', 'MarkerSize', 3.8, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink, 'LineWidth', 0.7};
shaftStyle = {'^', 'MarkerSize', 4.5, 'MarkerFaceColor', P.muted, 'MarkerEdgeColor', 'none'};
files = {};
for s = 1:size(sets, 1)
    S = sets{s, 1}; n = numel(S);
    fig = st.fig('FFT stacked', 17, 3.2 + 2.6 * n);
    tl = tiledlayout(fig, n, 1, 'TileSpacing', 'tight', 'Padding', 'compact');
    title(tl, sprintf('Raw speed FFT at 50 %% duty, %s, before the filter', sets{s, 2}), 'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
    for i = 1:n
        q = S(i); use = q.f >= 1;
        ax = nexttile(tl); st.axes(ax);
        st.curve(ax, q.f(use), q.a(use), st.freqColor(q.pwm), 0.9);
        set(ax, 'XScale', 'log', 'XLim', [1 nyq], 'XTick', [1 10 100], 'XTickLabel', {'10^0', '10^1', '10^2'}, 'XMinorTick', 'on');
        top = max(q.a(use)); ylim(ax, [0 1.45 * top]); yPwm = 1.3 * top; yShaft = 1.3 * top;
        plot(ax, q.shaft, yShaft, shaftStyle{:});
        if q.pwm <= nyq
            fh = (2:9) * q.pwm; fh = fh(fh <= nyq);
            if ~isempty(fh), plot(ax, fh, yPwm * ones(size(fh)), harmStyle{:}); end
            plot(ax, q.pwm, yPwm, pwmStyle{:});
        end
        raw = 1.3 * top / 3; m = 10 ^ floor(log10(raw)); c = [1 2 2.5 5 10] * m; stp = c(find(c >= raw, 1));
        ax.YTick = 0:stp:1.45 * top;
        title(ax, sprintf('PWM %s', st.freqLabel(q.pwm)), 'FontSize', 8.5, 'FontWeight', 'bold', 'Color', P.ink);
        ax.TitleHorizontalAlignment = 'left';
        if i < n, ax.XTickLabel = {}; else, xlabel(ax, 'Frequency (Hz)'); end
    end
    ylabel(tl, 'Amplitude (rad/s)', 'Color', P.ink);
    h = [plot(ax, NaN, NaN, pwmStyle{:}), plot(ax, NaN, NaN, harmStyle{:}), plot(ax, NaN, NaN, shaftStyle{:})];
    labels = {'PWM frequency', 'PWM harmonics, 2 to 9 times', sprintf('Shaft rotation, %.0f to %.0f Hz', min([S.shaft]), max([S.shaft]))};
    st.legendBelow(tl, ax, h, labels, 'Rows: PWM frequency. Amplitude in rad/s, own scale per row. Hann window, mean of 5 recordings, 1 kHz sampling');
    files{end + 1} = st.save(fig, outDir, sprintf('FFT_raw_%s_stacked', sets{s, 3})); %#ok<AGROW>
end
end

function S = spectraSet(dirs, cfg, pwm, mode)
% Mean amplitude spectrum of the raw speed over the settled part of the 50 % duty step, for each PWM
% frequency ('sm' or 'lap').
S = struct('pwm', {}, 'n', {}, 'shaft', {}, 'f', {}, 'a', {}, 'pwmLine', {}, 'shaftLine', {});
for i = 1:numel(pwm)
    A = []; shaft = []; f = [];
    for c = 1:5
        x = settledSpeed(dirs, pwm(i), c, mode);
        if isempty(x), continue, end
        [f, a] = ampSpectrum(x, cfg.fs, 0.5);
        A(:, end + 1) = a; shaft(end + 1) = abs(mean(x)) / (2 * pi); %#ok<AGROW>
    end
    if isempty(A), continue, end
    q.pwm = pwm(i); q.n = size(A, 2); q.shaft = mean(shaft); q.f = f; q.a = mean(A, 2);
    q.pwmLine = NaN;
    if pwm(i) <= cfg.fs / 2, q.pwmLine = max(q.a(abs(f - pwm(i)) <= 1.5)); end
    q.shaftLine = max(q.a(abs(f - q.shaft) <= 2.5));
    S(end + 1) = q; %#ok<AGROW>
end
end

function x = settledSpeed(dirs, pwmHz, c, mode)
% Raw speed of recording c at 50 % duty, once settled.
x = [];
if strcmp(mode, 'lap'), file = fullfile(dirs.lap2, sprintf('Bipolar_LAP_%gHz_%d.mat', pwmHz, c)); sweep = true;
elseif pwmHz < 100,     file = fullfile(dirs.sm2, sprintf('Bipolar_%gHz_%d.mat', pwmHz, c)); sweep = true;
else,                   file = fullfile(dirs.nl2, sprintf('Noload_%gHz_steps-5to-100_%d.mat', pwmHz, c)); sweep = false;
end
if ~isfile(file), return, end
r = loadRun(file, -1);
if sweep                                       % bipolar sweep: 1.9 s, starting 1 s after the +50 % step
    k0 = find(r.stepId == 16, 1); k = (k0 + 1000):(k0 + 2899);
    x = r.speed(k);
else                                           % no-load steps, run in reverse: the settled window at -50 %
    k = r.steady & round(r.duty) == -50;
    x = abs(r.speed(k));
end
end

function file = drawSpectra(S, cfg, logAmp, powers)
% Nine panels, one per PWM frequency, on a logarithmic frequency axis (1 to 500 Hz).
% logAmp = false: linear amplitude, scaled per panel. logAmp = true: logarithmic amplitude, one scale for all.
% powers = true labels the frequency axis in powers of ten (10^0, 10^1, 10^2) instead of 1, 10, 100, 500.
if nargin < 4, powers = false; end
st = cfg.st; P = st.P;
n = numel(S); nyq = cfg.fs / 2;
fig = st.fig('F16', 17, 16);
tl = tiledlayout(fig, 3, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
if logAmp, ttl = 'Speed spectrum at 50 % duty, sign-magnitude: logarithmic frequency and amplitude';
else,      ttl = 'Speed spectrum at 50 % duty, sign-magnitude: logarithmic frequency axis';
end
title(tl, ttl, 'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
pwmStyle   = {'v', 'MarkerSize', 4.5, 'MarkerFaceColor', P.ink, 'MarkerEdgeColor', 'none'};
harmStyle  = {'v', 'MarkerSize', 3.8, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink, 'LineWidth', 0.7};
shaftStyle = {'^', 'MarkerSize', 4.5, 'MarkerFaceColor', P.muted, 'MarkerEdgeColor', 'none'};
for i = 1:n
    q = S(i); ax = nexttile(tl); st.axes(ax);
    use = q.f >= 1;
    set(ax, 'XScale', 'log', 'XLim', [1 nyq], 'XTick', [1 10 100 nyq], 'XTickLabel', {'1', '10', '100', '500'}, 'XMinorTick', 'on');
    if powers, set(ax, 'XTick', [1 10 100], 'XTickLabel', {'10^0', '10^1', '10^2'}); end
    if logAmp
        st.curve(ax, q.f(use), max(q.a(use), 1e-3), st.freqColor(q.pwm), 0.8);
        set(ax, 'YScale', 'log', 'YLim', [1e-3 3e3], 'YTick', 10 .^ (-3:3), 'YMinorTick', 'off');
        yPwm = 1100; yShaft = 350;
    else
        st.curve(ax, q.f(use), q.a(use), st.freqColor(q.pwm), 0.9);
        top = max(q.a(use));
        ylim(ax, [0 1.36 * top]); yPwm = 1.27 * top; yShaft = 1.13 * top;
        ax.YTick = ax.YTick(ax.YTick <= 0.92 * ax.YLim(2));      % no label at the frame's top edge: it would lift this panel's title
    end
    % markers above the spectrum: the PWM frequency, its harmonics and the shaft rotation
    plot(ax, q.shaft, yShaft, shaftStyle{:});
    if q.pwm <= nyq
        fh = (2:9) * q.pwm; fh = fh(fh <= nyq);
        if ~isempty(fh), plot(ax, fh, yPwm * ones(size(fh)), harmStyle{:}); end
        plot(ax, q.pwm, yPwm, pwmStyle{:});
    end
    if q.pwm < nyq,      sub = sprintf('PWM line %.1f, shaft %.1f rad/s', q.pwmLine, q.shaftLine);
    elseif q.pwm == nyq, sub = sprintf('PWM at the 500 Hz limit; shaft %.1f', q.shaftLine);
    else,                sub = sprintf('PWM not visible; shaft %.1f rad/s', q.shaftLine);
    end
    st.title(ax, sprintf('(%c) PWM %s', 'a' + i - 1, st.freqLabel(q.pwm)), sub);
    if i > n - 3, xlabel(ax, 'Frequency (Hz)'); end          % the frequency values stay on every panel (user, 24 Nov 2026)
    if mod(i, 3) == 1, ylabel(ax, 'Amplitude (rad/s)'); elseif logAmp, ax.YTickLabel = {}; end
end
h = [plot(ax, NaN, NaN, pwmStyle{:}), plot(ax, NaN, NaN, harmStyle{:}), plot(ax, NaN, NaN, shaftStyle{:})];
labels = {'PWM frequency', 'PWM harmonics, 2 to 9 times', sprintf('Shaft rotation, %.0f to %.0f Hz', min([S.shaft]), max([S.shaft]))};
st.legendBelow(tl, ax, h, labels, sprintf('Hann window, mean of %d recordings; sampled at 1 kHz, so nothing above 500 Hz can appear', min([S.n])));
names = {'F16_speed_fft_by_pwm_frequency', 'F16b_speed_fft_logarithmic_axes'; ...
         'F16d_speed_fft_powers_of_ten_linear_amplitude', 'F16e_speed_fft_powers_of_ten_log_amplitude'};
file = st.save(fig, cfg.figDir, names{powers + 1, logAmp + 1});
end

function [file, slopeDb] = drawLineSummary(S, L, cfg)
% Height of the line at the PWM frequency in the spectrum of the raw speed, against PWM frequency.
st = cfg.st; P = st.P; nyq = cfg.fs / 2;
sm  = S([S.pwm] < nyq); lap = L([L.pwm] < nyq);
fSm = [sm.pwm]; aSm = [sm.pwmLine]; fLap = [lap.pwm]; aLap = [lap.pwmLine];
slope = diff(log10(aSm([find(fSm == 10) find(fSm == 100)])));       % decades of amplitude per decade of frequency
slopeDb = 20 * slope;

fig = st.fig('F16c', 12, 8.4);
tl = tiledlayout(fig, 1, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax);
ref = aSm(fSm == 50) * 50 ./ [8 300];
h3 = st.curve(ax, [8 300], ref, P.muted, 1.1, '--');
h1 = st.series(ax, fSm, aSm, P.sm); h2 = st.series(ax, fLap, aLap, P.lap);
set(ax, 'XScale', 'log', 'YScale', 'log', 'XLim', [3 320], 'YLim', [1 1300], 'XTick', [5 10 50 100 200], 'YTick', [1 10 100 1000]);
xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'Speed line at f_{PWM} (rad/s)');      % log axes keep their powers-of-ten labels (user, 24 Nov 2026)
st.legendIn(ax, [h1 h2 h3], {'Sign-magnitude', 'Locked anti-phase', '-20 dB per decade'}, 'southwest');
st.title(ax, 'PWM line in the spectrum of the raw speed', sprintf('Sign-magnitude: %.0f dB/decade from 10 to 100 Hz', slopeDb));
file = st.save(fig, cfg.figDir, 'F16c_pwm_line_against_pwm_frequency');
end

function [f, a] = ampSpectrum(x, fs, df)
% Single-sided amplitude spectrum with a Hann window, mean removed, on a grid of df Hz.
x = x(:) - mean(x);
n = numel(x);
w = 0.5 - 0.5 * cos(2 * pi * (0:n - 1)' / n);
nfft = round(fs / df);
X = fft(x .* w, max(nfft, n));
m = size(X, 1);
a = 2 * abs(X(1:floor(m / 2) + 1)) / sum(w);
f = (0:floor(m / 2))' * fs / m;
if m ~= nfft                                   % longer record: put it on the common grid
    fq = (0:df:fs / 2)';
    a = interp1(f, a, fq); f = fq;
end
end

function [file, res] = figBode(G, cfg, dirs)
st = cfg.st; P = st.P;
M = measuredFilterGain(dirs, cfg);
f = logspace(-1, log10(0.98 * cfg.fs / 2), 800)';
[b2, a2] = butter(cfg.order, cfg.fc / (cfg.fs / 2));
[b1, a1] = butter(1, cfg.fc / (cfg.fs / 2));
H2 = freqz(b2, a2, f, cfg.fs); H1 = freqz(b1, a1, f, cfg.fs);
q = freqz(b2, a2, [50 100 1], cfg.fs); q1 = freqz(b1, a1, [50 100 1], cfg.fs);
delay = -angle(q(3)) / (2 * pi * 1) * 1000;    % ms, low-frequency delay of the chosen filter
turning = G.speed > 15;
shaft = [min(G.speed(turning)) max(G.speed(turning))] / (2 * pi);

fig = st.fig('F17', 17, 11);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax); set(ax, 'XScale', 'log');
xregion(ax, shaft(1), shaft(2), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
st.note(ax, sqrt(cfg.fc * shaft(2)), -74, sprintf('shaft line\n%.0f to %.0f Hz', shaft), 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
xline(ax, cfg.fc, ':', 'Color', P.ink2, 'LineWidth', 1);
st.note(ax, cfg.fc * 0.93, -74, sprintf('cut-off\n%g Hz', cfg.fc), 'HorizontalAlignment', 'right', 'VerticalAlignment', 'bottom');
h1 = st.curve(ax, f, 20 * log10(abs(H1)), P.orange, 1.4, '--');
h2 = st.curve(ax, f, 20 * log10(abs(H2)), P.blue, 1.6);
xlim(ax, [0.1 cfg.fs / 2]); ylim(ax, [-80 5]); ax.XTickLabel = {}; ylabel(ax, 'Gain (dB)');
st.legendIn(ax, [h2 h1], {sprintf('Order %d Butterworth, %g Hz (chosen)', cfg.order, cfg.fc), sprintf('Order 1, %g Hz', cfg.fc)}, 'southwest');
st.title(ax, '(a) Gain', sprintf('Digital filter, 1 kHz sampling. Order %d: %.0f dB at 50 Hz, %.0f dB at 100 Hz. Order 1: %.0f and %.0f dB', ...
    cfg.order, 20 * log10(abs(q(1))), 20 * log10(abs(q(2))), 20 * log10(abs(q1(1))), 20 * log10(abs(q1(2)))));

ax = nexttile(tl); st.axes(ax); set(ax, 'XScale', 'log');
xregion(ax, shaft(1), shaft(2), 'FaceColor', P.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
xline(ax, cfg.fc, ':', 'Color', P.ink2, 'LineWidth', 1);
st.curve(ax, f, unwrap(angle(H1)) * 180 / pi, P.orange, 1.4, '--');
st.curve(ax, f, unwrap(angle(H2)) * 180 / pi, P.blue, 1.6);
xlim(ax, [0.1 cfg.fs / 2]); ylim(ax, [-190 10]); yticks(ax, -180:45:0); xlabel(ax, 'Frequency (Hz)'); ylabel(ax, 'Phase (deg)');
st.title(ax, '(b) Phase', sprintf('The price is delay: -90 deg at the cut-off for order %d, about %.0f ms for slow changes of speed', cfg.order, delay));
file = st.save(fig, cfg.figDir, 'F17_lowpass_filter_bode');
res.dB50 = 20 * log10(abs(q(1))); res.dB100 = 20 * log10(abs(q(2))); res.delayMs = delay; res.shaftHz = shaft;
res.measured = M;
end

function M = measuredFilterGain(dirs, cfg)
% Gain of the filter as it ran in the Simulink model during the recordings: amplitude of the logged
% "Filtered speed" over the amplitude of the raw speed, both at the PWM frequency. Each amplitude is a
% least-squares fit of one sine at the PWM frequency to a settled step (duty 30, 50 and 70 %, whole PWM
% periods, every run of the set). The PWM ripple of the raw speed is the test signal, so only PWM
% frequencies below the Nyquist frequency (500 Hz) can be measured.
sets = {dirs.sm2, 'Bipolar_%dHz_%d.mat', [5 10 50 200]; dirs.nl2, 'Noload_%dHz_steps-5to-100_%d.mat', [100 200]};
[b, a] = butter(cfg.order, cfg.fc / (cfg.fs / 2));
fHz = []; g = [];
for s = 1:size(sets, 1)
    for f0 = sets{s, 3}
        per = cfg.fs / f0;                                   % samples in one PWM period (a whole number here)
        for run = 1:5
            file = fullfile(sets{s, 1}, sprintf(sets{s, 2}, f0, run));
            if ~exist(file, 'file'), continue, end
            r = loadRun(file, 1);
            if isempty(r.speedF), continue, end
            for duty = [30 50 70]
                win = find(r.steady & abs(round(r.duty)) == duty);
                if isempty(win), continue, end
                edge = [0; find(diff(win) > 1); numel(win)];
                for k = 1:numel(edge) - 1                    % each settled stretch of this duty
                    idx = win(edge(k) + 1:edge(k + 1));
                    n = floor(numel(idx) / per) * per;
                    if n < 5 * per || n < 400, continue, end
                    idx = idx(1:n); t = (0:n - 1)' / cfg.fs;
                    X = [cos(2 * pi * f0 * t), sin(2 * pi * f0 * t), ones(n, 1)];
                    cRaw = X \ r.speed(idx); cFil = X \ r.speedF(idx);
                    fHz(end + 1, 1) = f0; g(end + 1, 1) = 20 * log10(hypot(cFil(1), cFil(2)) / hypot(cRaw(1), cRaw(2))); %#ok<AGROW>
                end
            end
        end
    end
end
[grp, freqHz] = findgroups(fHz);
M = table(freqHz);
M.n = splitapply(@numel, g, grp);
M.gainDb = splitapply(@mean, g, grp);
M.minDb = splitapply(@min, g, grp); M.maxDb = splitapply(@max, g, grp);
d = 20 * log10(abs(freqz(b, a, [freqHz; 1], cfg.fs)));        % the extra 1 Hz keeps freqz from reading one value as a count
M.designDb = d(1:end - 1);
M.diffDb = M.gainDb - M.designDb;
end

function [file, res] = figFilterEffect(dirs, cfg)
% The filter in the time domain: a duty step and a settled stretch of the speed at 100 Hz PWM, raw, through the
% designed filter, and as the Simulink model logged it ("Filtered speed"). The only spectrum used is that of the
% raw speed, for the heights of its lines (res.lineRaw, res.line300).
st = cfg.st; P = st.P;
r = loadRun(fullfile(dirs.nl2, 'Noload_100Hz_steps-5to-100_1.mat'), 1);
speed = abs(r.speed);
[b, a] = butter(cfg.order, cfg.fc / (cfg.fs / 2));
y = filter(b, a, speed);
k0 = find(round(r.duty) == -50, 1);            % step from 40 % to 50 % duty
win = r.steady & round(r.duty) == -50;
seg = (k0 - 300):(k0 + 1200); t = (seg - k0)' / cfg.fs;
[f, a0] = ampSpectrum(speed(win), cfg.fs, 0.5);
hasModel = ~isempty(r.speedF);
if hasModel
    yM = abs(r.speedF);
    d = filter(b, a, r.speed) - r.speedF;      % designed filter on the raw speed against the model's own output
    res.modelRms = sqrt(mean(d(win) .^ 2)); res.modelMax = max(abs(d(win)));
else
    res.modelRms = NaN; res.modelMax = NaN;
end

fig = st.fig('F18', 17, 11.5);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax);
xline(ax, 0, ':', 'Color', P.ink2, 'LineWidth', 1);
st.curve(ax, t, speed(seg), P.muted, 0.6);
st.curve(ax, t, y(seg), P.blue, 1.5);
if hasModel, st.curve(ax, t, yM(seg), P.orange, 1.1, '--'); end
xlim(ax, [t(1) t(end)]); xlabel(ax, 'Time from the duty step (s)'); ylabel(ax, 'Speed (rad/s)');
% The step is named in the subtitle, not by a label in the axes: the raw trace fills them (no text over data).
st.title(ax, '(a) Duty step at 100 Hz PWM', 'Duty 40 % to 50 % at t = 0 (dotted line); the filtered speed follows the step a little late');

ax = nexttile(tl); st.axes(ax);
kw = find(win); seg2 = kw(1):(kw(1) + 599); t2 = (0:599)' / cfg.fs;      % 0.6 s of the settled 50 % step
h0 = st.curve(ax, t2, speed(seg2), P.muted, 0.6);
h1 = st.curve(ax, t2, y(seg2), P.blue, 1.5);
h = [h0 h1]; labels = {'Raw speed', sprintf('Designed filter (order %d Butterworth, %g Hz) applied to the raw speed', cfg.order, cfg.fc)};
if hasModel
    h(end + 1) = st.curve(ax, t2, yM(seg2), P.orange, 1.1, '--'); labels{end + 1} = 'Filtered speed logged by the Simulink model';
end
xlim(ax, [0 0.6]); xlabel(ax, 'Time (s)'); ylabel(ax, 'Speed (rad/s)');
if hasModel
    sub = sprintf('Ripple SD %.1f rad/s raw, %.2f rad/s filtered. Model output against the design: RMS difference %.3f rad/s', std(speed(win)), std(y(win)), res.modelRms);
else
    sub = sprintf('Ripple SD %.1f rad/s raw, %.2f rad/s filtered', std(speed(win)), std(y(win)));
end
st.title(ax, '(b) Settled speed at 50 % duty', sub);
st.legendBelow(tl, ax, h, labels, '', 1);
file = st.save(fig, cfg.figDir, 'F18_lowpass_filter_effect');
res.rawSD = std(speed(win)); res.filteredSD = std(y(win));
res.lineRaw = max(a0(abs(f - 100) < 3)); res.line300 = max(a0(abs(f - 300) < 3));     % lines of the raw spectrum
end

% ================================================================ repeatability and schedules

function file = figRepeatability(sm2, lap2, cfg)
st = cfg.st; P = st.P;
sets = {sm2, lap2}; names = {'Sign-magnitude', 'Locked anti-phase'};
tone = {P.sm, P.lap};
freqs = unique(sm2.freqHz)'; n = numel(freqs);
sd = NaN(n, 2, 2);
for j = 1:2
    B = aggDuty(sets{j});
    for i = 1:n
        g = B(B.freqHz == freqs(i) & abs(B.duty) >= 30 & B.cycles >= 3, :);
        if isempty(g), continue, end
        sd(i, j, 1) = mean(g.std_speed); sd(i, j, 2) = mean(g.std_current);
    end
end
fig = st.fig('F19', 17, 11);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
yText = {'SD between cycles (rad/s)', 'SD between cycles (A)'};
main = {'(a) Settled speed', '(b) Mean current'};
sub = {sprintf('SD between the five cycles, mean over the steps of 30 %% duty and above. Set means: %.2f and %.2f rad/s', mean(sd(:, :, 1), 'omitnan')), ...
       sprintf('Same for the current; larger where the sensor''s zero jumped. Set means: %.3f and %.3f A', mean(sd(:, :, 2), 'omitnan'))};
for p = 1:2
    ax = nexttile(tl); st.axes(ax);
    hb = bar(ax, 1:n, sd(:, :, p), 'EdgeColor', 'none');
    for j = 1:2, hb(j).FaceColor = tone{j}; end
    set(ax, 'XTick', 1:n, 'XTickLabel', arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'XGrid', 'off');
    xlim(ax, [0.4 n + 0.6]); ylabel(ax, yText{p});
    if p == 2, xlabel(ax, 'PWM frequency'); else, ax.XTickLabel = {}; end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, hb, names, '');
file = st.save(fig, cfg.figDir, 'F19_repeatability_inside_each_set');
end

function [file, res] = figDataSets(G2, sm2, cfg)
% Two independent recordings of round 2 against each other: the no-load steps (run in reverse) and the
% sign-magnitude bipolar sweep (both directions). PWM frequencies pooled (median, bars: range over frequencies).
st = cfg.st; P = st.P;
P2 = poolFreq(G2);
B  = aggDuty(sm2(sm2.freqHz >= 200, :));
Bf = poolBipolar(B(B.duty > 0, :)); Br = poolBipolar(B(B.duty < 0, :));
fit2 = polyfit(P2.duty(P2.duty >= 30), P2.speed(P2.duty >= 30), 1);
both = ismember(Bf.duty, P2.duty) & Bf.duty >= 30;
dev = arrayfun(@(d) Bf.speed(Bf.duty == d) - P2.speed(P2.duty == d), Bf.duty(both));
vars = {'speed', 'current'}; yText = {'Speed magnitude (rad/s)', 'Current magnitude (A)'};
main = {'(a) No-load speed against duty', '(b) No-load current against duty'};
sub = {sprintf('No-load steps: %.2f rad/s per %%, zero at %.1f %%', fit2(1), -fit2(2) / fit2(1)), ...
       sprintf('At 50 %% duty: %.2f A (steps), %.2f A (sweep, forward)', P2.current(P2.duty == 50), Bf.current(Bf.duty == 50))};
fig = st.fig('F20', 17, 10.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
for p = 1:2
    ax = nexttile(tl); st.axes(ax); v = vars{p};
    errorbar(ax, P2.duty, P2.(v), P2.(v) - P2.([v 'Min']), P2.([v 'Max']) - P2.(v), 'LineStyle', 'none', 'Color', P.round2, 'LineWidth', 0.9, 'CapSize', 3);
    h2 = st.series(ax, P2.duty, P2.(v), P.round2);
    h3 = plot(ax, Bf.duty, Bf.(v), '^', 'MarkerSize', 5, 'MarkerFaceColor', P.orange, 'MarkerEdgeColor', 'none');
    h4 = plot(ax, Br.duty, Br.(v), 'v', 'MarkerSize', 5, 'MarkerFaceColor', P.ink, 'MarkerEdgeColor', 'none');
    xlim(ax, [0 104]); xticks(ax, 0:20:100); xlabel(ax, 'Duty magnitude (%)'); ylabel(ax, yText{p});
    if p == 1, ylim(ax, [0 260]); else, ylim(ax, [0 1.4]); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, [h2 h3 h4], {'No-load steps, reverse', 'Bipolar sweep, forward', 'Bipolar sweep, reverse'}, ...
    sprintf('Median of all PWM frequencies; bars: range over the frequencies. Sweep (forward) minus steps from 30 %% duty: %+.1f to %+.1f rad/s', min(dev), max(dev)), 3);
file = st.save(fig, cfg.figDir, 'F20_repeatability_between_round2_data_sets');
res = struct('devMin', min(dev), 'devMax', max(dev), 'current50Steps', P2.current(P2.duty == 50), 'current50Sweep', Bf.current(Bf.duty == 50));
end

function P = poolFreq(G)
% Median over the PWM frequencies at each duty, with the range of the per-frequency values.
[grp, duty] = findgroups(G.duty);
P = table(duty);
P.speed      = splitapply(@median, G.speed, grp);
P.speedMin   = splitapply(@min, G.speed, grp);
P.speedMax   = splitapply(@max, G.speed, grp);
P.current    = splitapply(@median, G.current, grp);
P.currentMin = splitapply(@min, G.current, grp);
P.currentMax = splitapply(@max, G.current, grp);
end

function P = poolBipolar(B)
[grp, duty] = findgroups(abs(B.duty));
P = table(duty);
P.speed   = splitapply(@median, abs(B.mean_speed), grp);
P.current = splitapply(@median, abs(B.mean_current), grp);
end

function file = figSchedules(dirs, cfg)
st = cfg.st; P = st.P;
runs = {loadRun(fullfile(dirs.nl2, 'Noload_2000Hz_steps-5to-100_1.mat'), 1), ...
        loadRun(fullfile(dirs.sm2, 'Bipolar_2000Hz_1.mat'), -1), ...
        loadRun(fullfile(dirs.lap2, 'Bipolar_LAP_2000Hz_1.mat'), -1)};
main = {'(a) Exp Mode -2: no-load steps', '(b) Exp Mode 7: sign-magnitude bipolar sweep', '(c) Exp Mode 17: locked anti-phase bipolar sweep'};
sub = {'2 s off, then duty -5 to -100 % in 14 steps of 8 s; each step is read over its last 4.4 s', ...
       'Duty -100 to +100 % in 21 steps, 3 s on and 1 s off; each step is read from 1.0 to 2.45 s', ...
       'The same duties. The PWM value sent is (50 - u / 2) % of full scale; the next value is pre-loaded before each step'};
fig = st.fig('F22', 17, 19);
tl = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
for p = 1:3
    r = runs{p};
    ax = nexttile(tl); st.axes(ax);
    h3 = st.curve(ax, r.t, 100 * r.speed / 240, P.muted, 0.6);
    h2 = st.curve(ax, r.t, 100 * r.cmd / 65535, P.orange, 0.8);
    h1 = st.curve(ax, r.t, r.duty, P.blue, 1.5);
    xlim(ax, [0 r.t(end)]); ylim(ax, [-110 110]); yticks(ax, -100:50:100); ylabel(ax, 'Percent (%)');
    if p == 3, xlabel(ax, 'Time (s)'); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, [h1 h2 h3], {'Effective duty command u', 'PWM Range sent to the board (% of 65535)', 'Speed (% of 240 rad/s)'}, '');
file = st.save(fig, cfg.figDir, 'F22_experiment_schedules');
end

function map = requirementMap()
c = (1:23)';
text = ["Explain how a DC motor works"; "Explain the DC motor equations behind the characteristic curve"; ...
    "Explain how the torque constant (N m/A) is measured and calculated"; "Build the motor characteristic graph from the motor on the board"; ...
    "Conclude what makes the motor most efficient at 12 V"; "Explain the relation of speed and torque at several (PWM) voltages"; ...
    "Explain how the stall torque is measured and calculated"; "Explain PWM and duty cycle"; ...
    "Show PWM frequency, duty cycle and motor speed"; "Show PWM frequency, duty cycle and current"; ...
    "Show PWM frequency, duty cycle and motor efficiency"; "Show the signal conditioning steps for reading the current"; ...
    "Explain how the H-bridge works"; "Explain and compare sign-magnitude and locked anti-phase"; ...
    "Analyse advantages and drawbacks of sign-magnitude and locked anti-phase from the experiment"; ...
    "FFT of the speed signal at several PWM frequencies"; "Design and build a low-pass filter for the speed"; ...
    "Show the effect of filtering and analyse the Bode plot"; "Show repetition and sound reasoning of the experiment"; ...
    "Objectives, hypotheses, variables, references (text)"; "Results, conclusion and discussion (text)"; ...
    "Suggestions and references (text)"; "Explain the program or control used in each mode"];
figures = ["F01"; "F01 F04"; "F02"; "F04"; "F05"; "F06"; "F03"; "F07"; "F08"; "F09"; "F10"; "F11"; "F12"; "F12 F13 F14"; ...
    "F13 F14 F15"; "F16 F16b F16c F16d F16e"; "F17 F18"; "F16c F17 F18"; "F19 F20"; "-"; "-"; "-"; "F22"];
map = table(c, text, figures, 'VariableNames', {'criterion', 'requirement', 'figures'});
end

% ================================================================ data helpers

function fig = wholePixels(fig)
% A figure 17 cm wide is 642.5 screen pixels. The window system rounds that to 642 or 643 pixels, differently
% from one figure to the next, and exportgraphics then writes a PNG 2 to 4 pixels wider or taller. The report
% sizes each figure from its PNG, so the size is fixed here: the window edges are put on whole screen pixels
% (each edge rounded), which gives the PNG sizes of the report figures of 24 Nov 2026.
u = fig.Units; fig.Units = 'pixels';
p = fig.Position; e = round([p(1:2) p(1:2) + p(3:4)]);
fig.Position = [e(1:2) e(3:4) - e(1:2)];
fig.Units = u;
end

function k = pwmOnset(I, per)
% Sample at which the PWM switches on, found from the measured current: the current is folded
% onto one PWM period (per samples) and the start of its steepest rise is taken. The PWM waveform
% itself is not recorded, so this places the drawn signal to within the 3 ms current averaging.
dI = diff(I(:));
n = floor(numel(dI) / per);
f = mean(reshape(dI(1:n * per), per, n), 2);
[fMax, k] = max(f);
for step = 1:per                                             %#ok<FORFLG> walk back to where the rise starts
    prev = mod(k - 2, per) + 1;
    if f(prev) < 0.1 * fMax, break, end
    k = prev;
end
end

function on = pwmWave(n, k, per, frac)
% 1 while the PWM is on: n samples, switching on at sample k of every period of per samples.
on = double(mod((0:n - 1)' - (k - 1), per) < round(frac * per));
end

function drawSignalLanes(ax, P, t, V, C, labels)
% Logic-analyser view of the signals sent: one lane per signal, top to bottom in the order given.
n = numel(V);
vMin = min(0, min(cellfun(@min, V))); vMax = max(cellfun(@max, V));
gap = 0.45; yt = zeros(1, n);
for i = 1:n
    y0 = (n - i) * (1 + gap);
    lvl = @(v) y0 + (v - vMin) / (vMax - vMin);
    [xs, ys] = stairs(t, V{i});
    patch(ax, [xs; flipud(xs)], [lvl(ys); lvl(zeros(size(ys)))], C(i, :), 'FaceAlpha', 0.2, 'EdgeColor', 'none');
    plot(ax, t([1 end]), lvl([0 0]), '-', 'Color', P.muted, 'LineWidth', 0.6);
    plot(ax, xs, lvl(ys), '-', 'Color', C(i, :), 'LineWidth', 1.2);
    yt(i) = y0 + 0.5;
end
set(ax, 'YTick', fliplr(yt), 'YTickLabel', fliplr(labels), 'YLim', [-0.2, (n - 1) * (1 + gap) + 1.2], 'YGrid', 'off');
end

function r = loadRun(file, currentSign)
% One recording as plain vectors. currentSign is kept for the caller: -1 where positive duty lowers the count.
d = load(file).data;
sig = @(name) double(squeeze(d.get(name).Values.Data));
r.t = d.get('Motor Angular Velocity').Values.Time;
r.speed = sig('Motor Angular Velocity'); r.adc = sig('Current (PA1)');
r.speedF = [];
if any(strcmp(d.getElementNames, 'Filtered speed (rad/s)')), r.speedF = sig('Filtered speed (rad/s)'); end
r.stepId = sig('step_id'); r.duty = sig('Duty (%)'); r.cmd = sig('PWM Command'); r.steady = sig('is_steady') > 0;
info = dir(file);
cal = current_calibration(info(1).datenum);       % the calibration of the round the file was recorded in
r.perA = cal.perA; r.currentSign = currentSign;
end

function G = noloadMedians(S)
% Median over the runs of each PWM frequency and duty.
[grp, freqHz, duty] = findgroups(S.freqHz, S.duty);
G = table(freqHz, duty);
G.n       = splitapply(@numel, S.speed, grp);
G.speed   = splitapply(@median, S.speed, grp);
G.speedSD = splitapply(@std, S.speed, grp);
G.current = splitapply(@median, S.current, grp);
end

function g = stepStats(T, f)
% aggDuty for one PWM frequency, sorted by duty; [] when there are no runs.
g = [];
if isempty(T) || ~any(T.freqHz == f), return, end
g = sortrows(aggDuty(T(T.freqHz == f, :)), 'duty');
end

function d0 = zeroSpeedDuty(g)
% Duty at which the straight line through the 30 to 100 % points crosses zero speed,
% mean of the forward and the reverse side.
fwd = g.duty >= 30;  pf = polyfit(g.duty(fwd), g.mean_speed(fwd), 1);
rev = g.duty <= -30; pr = polyfit(g.duty(rev), g.mean_speed(rev), 1);
d0 = (-pf(2) / pf(1) + pr(2) / pr(1)) / 2;
end

function G = aggDuty(T)
G = groupsummary(T, {'freqHz', 'duty'}, {'mean', 'std'}, {'speed', 'current', 'speedRipple', 'currentRipple'});
G.Properties.VariableNames{'GroupCount'} = 'cycles';
end

function SG = stallGroups(T, S, cfg)
% One row per PWM frequency and duty: stall point, the no-load point of the same frequency and
% duty, and the peak efficiency of the straight-line characteristic between them.
[grp, freqHz, duty] = findgroups(T.freqHz, T.duty);
SG = table(freqHz, duty);
SG.n         = splitapply(@numel, T.torque, grp);
SG.grams     = splitapply(@mean, T.grams, grp);
SG.torque    = splitapply(@mean, T.torque, grp);
SG.torqueSD  = splitapply(@std,  T.torque, grp);
SG.current   = splitapply(@mean, T.current, grp);
SG.currentSD = splitapply(@std,  T.current, grp);
n = height(SG);
[SG.noloadSpeed, SG.noloadCurrent, SG.etaMax, SG.tauAtEtaMax, SG.speedAtEtaMax] = deal(NaN(n, 1));
for i = 1:n
    e = endpoints(S, T, SG.duty(i), SG.freqHz(i));
    SG.noloadSpeed(i) = e.wNL; SG.noloadCurrent(i) = e.iNL;
    if SG.duty(i) == 0 || isnan(e.wNL) || e.wNL < 1, continue, end
    c = charCurve(e, cfg.vBus, SG.duty(i));
    SG.etaMax(i) = c.etaMax; SG.tauAtEtaMax(i) = c.tau(c.atEta); SG.speedAtEtaMax(i) = c.w(c.atEta);
end
end

function e = endpoints(S, T, duty, freqHz)
% Measured no-load point (speed, current) and stall point (torque, current) at one duty;
% freqHz = [] pools every PWM frequency. Mean and SD between recordings.
ns = S(S.duty == duty, :);
st = T(T.duty == duty, :);
if ~isempty(freqHz)
    ns = ns(ns.freqHz == freqHz, :);
    st = st(st.freqHz == freqHz, :);
end
if isempty(ns), [e.wNL, e.wNLsd, e.iNL, e.iNLsd] = deal(NaN);
else, e.wNL = mean(ns.speed); e.wNLsd = std(ns.speed); e.iNL = median(ns.current); e.iNLsd = 1.4826 * median(abs(ns.current - e.iNL));
end
e.tS = mean(st.torque); e.tSsd = std(st.torque);
e.iS = mean(st.current); e.iSsd = std(st.current);
e.nNoload = height(ns); e.nStall = height(st);
end

function c = charCurve(e, vBus, duty)
% Straight lines between the no-load and the stall point:
% speed falls from wNL to 0 and current rises from iNL to iS as torque goes from 0 to tS.
c.tau = linspace(0, max(e.tS, 0), 2001)';
x = c.tau / max(e.tS, eps);
c.w = max(e.wNL, 0) * (1 - x);
c.i = e.iNL + (e.iS - e.iNL) * x;
c.pOut = c.tau .* c.w;
c.pIn  = duty / 100 * vBus * c.i;
c.eta  = c.pOut ./ c.pIn;
[c.etaMax, c.atEta] = max(c.eta);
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

function q = qtl(x, p)
x = sort(x(~isnan(x))); n = numel(x);
if n == 0, q = NaN; elseif n == 1, q = x; else, q = interp1(1:n, x, 1 + (n - 1) * p); end
end

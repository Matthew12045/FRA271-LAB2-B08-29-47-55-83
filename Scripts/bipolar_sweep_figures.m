function out = bipolar_sweep_figures(dataDir, figDir, freqList)
%BIPOLAR_SWEEP_FIGURES  Figures of the bipolar duty sweep (Exp Mode 7).
%
%   out = bipolar_sweep_figures() reads ../Data/Round1/2026-11-20_Bipolar/Bipolar_<f>Hz_<c>.mat
%   (run_bipolar_sweep: duty -100 to +100 % in 10 % steps, 2.5 s each, 5
%   cycles at each PWM frequency) and writes to ../Figures/round1/bipolar:
%
%     bipolar_1_speed_current_vs_duty.png   settled speed and current
%     bipolar_2_ripple_vs_duty.png          ripple of speed and current
%     bipolar_sweep_summary.csv             one row per frequency and duty
%
%   bipolar_sweep_figures(dataDir, figDir, freqList) sets the folders and the
%   PWM frequencies to draw (default: the nine of the sweep; the three 70 Hz
%   runs recorded before the list changed are left out).
%
%   Each step is read from 1.0 s after it starts to 0.05 s before it ends.
%   Up to 500 Hz that window is cut to a whole number of PWM periods, so the
%   mean is not biased by a part period. Current is converted from the raw
%   ADC count with current_calibration, against the zero read in the 0.5 s
%   before the step (driver at 0 %, motor stopped). Ripple is the standard
%   deviation of the 1 kHz samples in the window. Files not named exactly
%   Bipolar_<f>Hz_<c>.mat (for example ..._noPWM.mat) are skipped.
%
%   The figures follow the matlab-plotting-style skill: stacked 2x1 axes on
%   a white figure, classic high-contrast line specs, grid on, units in the
%   axis labels, and a key number for each curve in its legend entry:
%     speed     duty at which a straight line through the 30 to 100 % points
%               crosses zero speed (mean of forward and reverse)
%     current   mean of |current| at +50 % and -50 % duty
%     ripple    largest ripple over all duties

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir),  dataDir  = data_session_dir('Bipolar', '2026-11-20'); end
if nargin < 2 || isempty(figDir),   figDir   = fullfile(here, '..', 'Figures', 'round1', 'bipolar'); end
if nargin < 3 || isempty(freqList), freqList = [5 10 50 200 500 2000 5000 10000 20000]; end
if ~exist(figDir, 'dir'), mkdir(figDir); end

T = readSteps(dataDir, freqList);
G = groupsummary(T, {'freqHz', 'duty'}, {'mean', 'std'}, {'speed', 'current', 'speedRipple', 'currentRipple'});
G.Properties.VariableNames{'GroupCount'} = 'cycles';
writetable(G, fullfile(figDir, 'bipolar_sweep_summary.csv'));

freqs = unique(G.freqHz)';
out.steps = T;
out.summary = G;
out.files = {fig1(G, freqs, figDir), fig2(G, freqs, figDir), fullfile(figDir, 'bipolar_sweep_summary.csv')};
fprintf('Bipolar sweep figures: %d runs, %s Hz.\n', height(unique(T(:, {'freqHz', 'cycle'}))), mat2str(freqs));
fprintf('  %s\n', out.files{:});
end

% ---------------------------------------------------------------- data

function T = readSteps(dataDir, freqList)
cal = current_calibration();
files = dir(fullfile(dataDir, 'Bipolar_*Hz_*.mat'));
rows = zeros(0, 7);
for k = 1:numel(files)
    tok = regexp(files(k).name, '^Bipolar_(\d+)Hz_(\d+)\.mat$', 'tokens', 'once');
    if isempty(tok), continue, end
    f = str2double(tok{1});
    if ~ismember(f, freqList), continue, end
    d = load(fullfile(files(k).folder, files(k).name)).data;
    sig = @(name) double(squeeze(d.get(name).Values.Data));
    t = d.get('Motor Angular Velocity').Values.Time;
    speed = sig('Motor Angular Velocity'); adc = sig('Current (PA1)');
    stepId = sig('step_id'); duty = sig('Duty (%)');
    len = 1.45;                                % s, from 1.0 s after the step starts
    if f <= 500, len = floor(len * f) / f; end % whole PWM periods
    for s = 1:21
        t0 = t(find(stepId == s, 1));
        on   = t >= t0 + 1.0 & t < t0 + 1.0 + len;
        zero = t >= t0 - 0.5 & t <= t0 - 0.05;
        rows(end + 1, :) = [f, str2double(tok{2}), round(mean(duty(on))), mean(speed(on)), ...
            cal.toA(mean(adc(on))) - cal.toA(mean(adc(zero))), std(speed(on)), std(adc(on)) / cal.perA]; %#ok<AGROW>
    end
end
assert(~isempty(rows), 'No Bipolar_<f>Hz_<c>.mat files for %s Hz in %s.', mat2str(freqList), dataDir);
T = array2table(rows, 'VariableNames', {'freqHz', 'cycle', 'duty', 'speed', 'current', 'speedRipple', 'currentRipple'});
end

% ---------------------------------------------------------------- figures

function file = fig1(G, freqs, figDir)
fig = figure('Name', 'Bipolar Sweep: Speed and Current vs Duty', 'NumberTitle', 'off', 'Color', [1 1 1], ...
    'Visible', 'off', 'Position', [100 100 1000 900]);

subplot(2, 1, 1);
zeroDuty = arrayfun(@(f) zeroSpeedDuty(G, f), freqs);
dutyCurves(G, freqs, 'speed', true, @(i) sprintf('%s (zero at %s%.0f%%)', freqLabel(freqs(i)), char(177), zeroDuty(i)));
yline(0, 'k-', 'HandleVisibility', 'off');
grid on; xlabel('Duty (%)'); ylabel('Speed (rad/s)');
xlim([-100 100]); xticks(-100:20:100); ylim([-250 250]);
title(sprintf('Settled Speed vs Duty by PWM Frequency (Mean of %d Cycles, Bars = %s1 SD)', max(G.cycles), char(177)));
legend('Location', 'northwest', 'NumColumns', 2);

subplot(2, 1, 2);
atHalf = arrayfun(@(f) mean(abs(G.mean_current(G.freqHz == f & abs(G.duty) == 50))), freqs);
dutyCurves(G, freqs, 'current', true, @(i) sprintf('%s (%.2f A at %s50%%)', freqLabel(freqs(i)), atHalf(i), char(177)));
yline(0, 'k-', 'HandleVisibility', 'off');
grid on; xlabel('Duty (%)'); ylabel('Current (A)');
xlim([-100 100]); xticks(-100:20:100); ylim([-1.5 1.5]);
title('Mean Current vs Duty by PWM Frequency (Zeroed Before Each Step)');
legend('Location', 'northwest', 'NumColumns', 2);
drawnow;

file = saveFig(fig, figDir, 'bipolar_1_speed_current_vs_duty');
end

function file = fig2(G, freqs, figDir)
fig = figure('Name', 'Bipolar Sweep: Ripple vs Duty', 'NumberTitle', 'off', 'Color', [1 1 1], ...
    'Visible', 'off', 'Position', [100 100 1000 900]);

ax1 = subplot(2, 1, 1);
top = arrayfun(@(f) max(G.mean_speedRipple(G.freqHz == f)), freqs);
dutyCurves(G, freqs, 'speedRipple', false, @(i) sprintf('%s (max %.1f rad/s)', freqLabel(freqs(i)), top(i)));
grid on; xlabel('Duty (%)'); ylabel('Speed Ripple (rad/s)');
xlim([-100 100]); xticks(-100:20:100); ylim([0 100]);
title('Speed Ripple vs Duty by PWM Frequency (SD Within Each Step)');
legend('Location', 'eastoutside');

ax2 = subplot(2, 1, 2);
top = arrayfun(@(f) max(G.mean_currentRipple(G.freqHz == f)), freqs);
dutyCurves(G, freqs, 'currentRipple', false, @(i) sprintf('%s (max %.2f A)', freqLabel(freqs(i)), top(i)));
grid on; xlabel('Duty (%)'); ylabel('Current Ripple (A)');
xlim([-100 100]); xticks(-100:20:100); ylim([0 2.5]);
title('Current Ripple vs Duty by PWM Frequency (SD Within Each Step, 1 kHz Samples)');
legend('Location', 'eastoutside');
drawnow;
width = min(ax1.Position(3), ax2.Position(3));   % the two legends differ in width: keep the axes aligned
ax1.Position(3) = width; ax2.Position(3) = width;

file = saveFig(fig, figDir, 'bipolar_2_ripple_vs_duty');
end

function dutyCurves(G, freqs, var, withBars, nameOf)
% One curve per PWM frequency against duty on the current axes, legend entries in rising frequency.
% Low frequencies are moved to the front, because the curves from 200 Hz up lie on each other.
h = gobjects(1, numel(freqs));
for i = 1:numel(freqs)
    g = sortrows(G(G.freqHz == freqs(i), :), 'duty');
    [spec, colour, face] = curveSpec(i);
    h(i) = plot(g.duty, g.(['mean_' var]), spec, 'Color', colour, 'LineWidth', 1.5, 'MarkerSize', 6, ...
        'MarkerFaceColor', face, 'DisplayName', nameOf(i));
    hold on;
    if withBars
        errorbar(g.duty, g.(['mean_' var]), g.(['std_' var]), 'LineStyle', 'none', 'Color', colour, ...
            'LineWidth', 1, 'CapSize', 4, 'HandleVisibility', 'off');
    end
end
uistack(flip(h), 'top');
end

function [spec, colour, face] = curveSpec(i)
% Line spec of the i-th PWM frequency: solid with filled markers for the first six, dashed with
% open markers after that. Green and cyan are darkened so they stay readable on white.
specs   = {'o-', 's-', '^-', 'd-', 'v-', '>-', '<--', 'p--', 'h--'};
colours = {'r', 'b', 'k', [0 0.55 0], 'm', [0 0.6 0.75], 'r', 'b', 'k'};
assert(i <= numel(specs), 'Only %d PWM frequencies have a line spec.', numel(specs));
spec = specs{i};
colour = colours{i};
if i <= 6, face = colour; else, face = 'w'; end
end

function d0 = zeroSpeedDuty(G, f)
% Duty at which the straight line through the 30 to 100 % points crosses zero speed,
% mean of the forward and the reverse side.
g = G(G.freqHz == f, :);
fwd = g.duty >= 30;  pf = polyfit(g.duty(fwd), g.mean_speed(fwd), 1);
rev = g.duty <= -30; pr = polyfit(g.duty(rev), g.mean_speed(rev), 1);
d0 = (-pf(2) / pf(1) + pr(2) / pr(1)) / 2;
end

function s = freqLabel(f)
if f >= 1000, s = sprintf('%g kHz', f / 1000); else, s = sprintf('%g Hz', f); end
end

function file = saveFig(fig, figDir, name)
file = fullfile(figDir, [name '.png']);
exportgraphics(fig, file, 'Resolution', 300);
close(fig);
end

function results = fft_speed_analysis(dataDir, figDir)
%FFT_SPEED_ANALYSIS  FFT of the motor speed and current, for low-pass filter design.
%
%   results = fft_speed_analysis() loads every sweep in ../Data/Round1/2026-11-17_Calibrate_Sweep, takes the
%   settled part of each duty step (is_steady == 1), and computes a
%   single-sided amplitude spectrum with a Hann window for two signals:
%   Motor Angular Velocity and Current (A). It draws six figures, saves
%   them as PNG in ../Figures/round1/fft_lowpass, and returns the numbers behind them.
%
%   A file with no duty steps (a manual run at one duty and PWM frequency)
%   is analysed on its own settled window and gets one extra figure that
%   compares it with the matching duty step of the sweeps.
%
%   results = fft_speed_analysis(dataDir, figDir) uses other folders.
%
%   Each .mat file must hold a Simulink Dataset named "data" exported from
%   the Simulation Data Inspector, with the signals Motor Angular Velocity,
%   Current (A), step_id, is_steady and Duty (%).

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir), dataDir = data_session_dir('Calibrate_Sweep', '2026-11-17'); end
if nargin < 2 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'fft_lowpass'); end
if ~exist(figDir, 'dir'), mkdir(figDir); end

spinThreshold = 1.0;   % rad/s: below this mean speed the motor is not turning
fLow          = 0.5;   % Hz: ignore slower content when summing ripple power

%% Load the runs
files = dir(fullfile(dataDir, '*.mat'));
assert(~isempty(files), 'No .mat files found in %s', dataDir);
nRun = numel(files);
rec  = struct('file', {}, 'name', {}, 't', {}, 'speed', {}, 'current', {}, 'stepId', {}, 'steady', {}, ...
    'duty', {}, 'pwmHz', {}, 'pwmCmd', {}, 'pwmEcho', {});
for r = 1:nRun
    s  = load(fullfile(files(r).folder, files(r).name), 'data');
    ds = s.data;
    v  = ds.getElement('Motor Angular Velocity').Values;
    rec(r).file    = files(r).name;
    rec(r).t       = v.Time;
    rec(r).speed   = double(v.Data);
    rec(r).current = double(ds.getElement('Current (A)').Values.Data);
    rec(r).stepId  = double(ds.getElement('step_id').Values.Data);
    rec(r).steady  = double(ds.getElement('is_steady').Values.Data) == 1;
    rec(r).duty    = double(ds.getElement('Duty (%)').Values.Data);
    rec(r).pwmHz   = median(double(ds.getElement('Scheduled Freq (Hz)').Values.Data(rec(r).steady)));
    rec(r).pwmCmd  = double(ds.getElement('PWM Command').Values.Data);
    rec(r).pwmEcho = double(ds.getElement('PWM Range (echo)').Values.Data);
end
% A sweep has numbered duty steps; anything else is a single-condition recording.
isSweep = arrayfun(@(x) any(x.stepId(x.steady) >= 1), rec);
run     = rec(isSweep);
single  = rec(~isSweep);
assert(~isempty(run), 'No duty-sweep recordings found in %s', dataDir);
nRun = numel(run);
for r = 1:nRun, run(r).name = sprintf('Sweep %d', r); end
fs = round(1 / median(diff(run(1).t)), 6);
sweepPwm = sprintf('%g kHz PWM', run(1).pwmHz / 1000);

%% Settled segments: statistics and spectra
steps = unique(run(1).stepId(run(1).steady))';
nStep = numel(steps);
nSeg  = inf;
for r = 1:nRun
    for k = 1:nStep
        nSeg = min(nSeg, nnz(run(r).steady & run(r).stepId == steps(k)));
    end
end
f        = (0:floor(nSeg/2))' * fs / nSeg;
keep     = f >= fLow;
dutyStep = nan(nStep, 1);
for k = 1:nStep
    dutyStep(k) = run(1).duty(find(run(1).steady & run(1).stepId == steps(k), 1));
end
speed   = analyseSignal(run, 'speed',   steps, nSeg, fs, keep);
current = analyseSignal(run, 'current', steps, nSeg, fs, keep);

fRot     = speed.mean / (2*pi);                 % shaft rotation frequency, Hz
spinning = all(speed.mean > spinThreshold, 2);
kSpin    = find(spinning)';

% Order spectrum of the speed: frequency divided by shaft rotation frequency
orderGrid = logspace(log10(0.1), log10(16), 4000)';
Aorder    = nan(numel(orderGrid), nStep);
for k = kSpin
    acc = zeros(numel(orderGrid), 1);
    for r = 1:nRun
        acc = acc + interp1(f / fRot(k, r), speed.A(:, k, r), orderGrid, 'linear', NaN);
    end
    Aorder(:, k) = acc / nRun;
end
low = orderGrid > 0.12 & orderGrid < 0.5;
[~, iSub] = max(mean(Aorder(low, kSpin), 2, 'omitnan'));
lowOrders = orderGrid(low);
subOrder  = lowOrders(iSub);                    % slow ripple, below one per revolution

% How fast the motor itself responds: time to cover 63 % of each duty step.
% The logged data lags the command by a link delay that grows during a run, so
% that delay is measured from the board's echo of the PWM command and removed.
t63raw    = nan(nStep, nRun);                   % from the command, as logged
linkDelay = nan(nStep, nRun);                   % command to echo
for r = 1:nRun
    for k = kSpin(kSpin > 1)
        i0    = find(run(r).stepId == steps(k), 1);
        wPrev = speed.mean(k-1, r);
        y     = (run(r).speed(i0:i0+round(0.5*fs)) - wPrev) / (speed.mean(k, r) - wPrev);
        i63   = find(y >= 0.632, 1);
        if ~isempty(i63), t63raw(k, r) = (i63 - 1) / fs; end
        iEcho = find(abs(run(r).pwmEcho(i0:end) - run(r).pwmEcho(i0-1)) > 1, 1);
        if ~isempty(iEcho), linkDelay(k, r) = (iEcho - 1) / fs; end
    end
end
t63 = t63raw - linkDelay;                       % the motor's own response time
fromRunning = false(nStep, 1);                  % steps that start with the motor already turning
fromRunning(kSpin(kSpin > 1)) = spinning(kSpin(kSpin > 1) - 1);
tauUsed = t63(fromRunning, :);
if all(isnan(tauUsed), 'all'), tauUsed = t63; end
tauRange  = [min(tauUsed, [], 'all') max(tauUsed, [], 'all')];
fMechBand = sort(1 ./ (2*pi*tauRange));         % Hz

%% Numbers
results.speed = summaryTable(dutyStep, speed, fRot, f, keep, 'rad_s');
results.current = summaryTable(dutyStep, current, fRot, f, keep, 'A');
results.fs = fs;
results.segmentSeconds = nSeg / fs;
results.frequencyResolutionHz = fs / nSeg;
results.t63_s = t63;
results.t63_logged_s = t63raw;
results.linkDelay_s = linkDelay;
results.mechanicalBandwidthHz = fMechBand;
results.subRotationOrder = subOrder;
results.f = f;
results.speedAmplitude = speed.A;
results.currentAmplitude = current.A;
results.sweepFiles = {run.file};
results.sweepPwmHz = [run.pwmHz];

fprintf('\nFFT of %d sweeps at %s: fs = %g Hz, %.1f s per step, %.3f Hz resolution\n', nRun, sweepPwm, fs, nSeg/fs, fs/nSeg);
fprintf('\nMotor Angular Velocity\n'); disp(results.speed);
fprintf('Current (A)\n'); disp(results.current);
fprintf('Link delay, command to echo: %.0f to %.0f ms (grows during the run)\n', ...
    1e3*min(linkDelay, [], 'all'), 1e3*max(linkDelay, [], 'all'));
fprintf('Motor response (63 %% of a duty step, link delay removed): %.0f to %.0f ms  ->  about %.1f to %.1f Hz\n', ...
    1e3*tauRange(1), 1e3*tauRange(2), fMechBand(1), fMechBand(2));
fprintf('Slow ripple below one per revolution: about %.2f x rotation frequency\n', subOrder);

%% Figures
c = palette();
runColor   = [c.blue; c.orange; c.aqua];
dutyColor  = c.blueRamp(round(linspace(1, size(c.blueRamp, 1), nStep)), :);
dutyLabel  = arrayfun(@(d) sprintf('%g %% duty', d), dutyStep, 'UniformOutput', false);
speedTitle = arrayfun(@(k) sprintf('%g %% duty   %.0f to %.0f rad/s', dutyStep(k), ...
    min(speed.mean(k, :)), max(speed.mean(k, :))), 1:nStep, 'UniformOutput', false);
currTitle  = arrayfun(@(k) sprintf('%g %% duty   %.2f to %.2f A', dutyStep(k), ...
    min(current.mean(k, :)), max(current.mean(k, :))), 1:nStep, 'UniformOutput', false);
for k = find(~spinning)'
    currTitle{k} = [currTitle{k} '   (motor not turning)'];
end

% 1. The sweep in the time domain
fig = newFigure('Speed over the sweep', [1000 520]);
ax = axes(fig); hold(ax, 'on');
for k = 1:nStep
    sel = run(1).steady & run(1).stepId == steps(k);
    xregion(ax, min(run(1).t(sel)), max(run(1).t(sel)), 'FaceColor', c.band, 'FaceAlpha', 1, ...
        'EdgeColor', 'none', 'HandleVisibility', 'off');
    text(ax, mean(run(1).t(sel)), 1.12 * max(speed.mean, [], 'all'), sprintf('%g %%', dutyStep(k)), ...
        'Color', c.textSecondary, 'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 10);
end
h = gobjects(nRun, 1);
for r = 1:nRun
    h(r) = plot(ax, run(r).t, run(r).speed, 'Color', runColor(r, :), 'LineWidth', 1);
end
ylim(ax, [0 1.22 * max(speed.mean, [], 'all')]); xlim(ax, [0 run(1).t(end)]);
xlabel(ax, 'Time (s)'); ylabel(ax, 'Motor angular velocity (rad/s)');
styleAxes(ax, c);
finishFigure(ax, c, ['Motor speed during the duty sweep, ' sweepPwm], ...
    'Duty shown above each step. Shaded spans are the settled windows used for the FFT.', h, {run.name});
exportgraphics(fig, fullfile(figDir, 'fft_1_speed_over_sweep.png'), 'Resolution', 200);

% 2. Speed spectrum for each duty level
fig = spectrumPanels(c, f, speed.Amean, kSpin, speedTitle, fRot, [1 2 8], kSpin, ...
    'Speed spectrum per duty', 'Speed ripple amplitude (rad/s)', ...
    ['Speed spectrum at each duty level, ' sweepPwm ' (mean of the runs)'], ...
    'Shaded bands mark 1, 2 and 8 times the shaft rotation frequency.');
exportgraphics(fig, fullfile(figDir, 'fft_2_speed_spectrum_per_duty.png'), 'Resolution', 200);

% 3. Speed spectra against multiples of the rotation frequency
fig = newFigure('Speed order spectrum', [1000 520]);
ax = axes(fig); hold(ax, 'on');
h = gobjects(numel(kSpin), 1);
for j = 1:numel(kSpin)
    h(j) = plot(ax, orderGrid, Aorder(:, kSpin(j)), 'Color', dutyColor(kSpin(j), :), 'LineWidth', 1.3);
end
set(ax, 'XScale', 'log'); xlim(ax, [0.1 16]); xticks(ax, [0.1 0.2 0.5 1 2 4 8 16]);
yMax = max(Aorder, [], 'all', 'omitnan'); ylim(ax, [0 1.18 * yMax]);
for m = [subOrder 1 2 8]
    text(ax, m, 1.1 * yMax, [strrep(sprintf('%.2g', m), '0.', '0.') '\times'], 'Color', c.textSecondary, ...
        'HorizontalAlignment', 'center', 'FontSize', 10);
end
xlabel(ax, 'Frequency as a multiple of shaft rotation frequency');
ylabel(ax, 'Speed ripple amplitude (rad/s)');
styleAxes(ax, c);
finishFigure(ax, c, 'The speed ripple follows the shaft: peaks sit at fixed multiples of rotation', ...
    'Each spectrum is rescaled by its own rotation frequency, then averaged over the runs.', h, dutyLabel(kSpin));
exportgraphics(fig, fullfile(figDir, 'fft_3_speed_order_spectrum.png'), 'Resolution', 200);

% 4. Where the speed ripple power sits
fig = cumulativeFigure(c, f(keep), speed.cumPct, kSpin, dutyColor, dutyLabel, fMechBand, fs, ...
    'Speed cumulative ripple', 'Where the speed ripple sits, for choosing the cutoff');
exportgraphics(fig, fullfile(figDir, 'fft_4_speed_cumulative_ripple.png'), 'Resolution', 200);

% 5. Current spectrum for each duty level (includes the stalled step as a noise reference)
fig = spectrumPanels(c, f, current.Amean, 1:nStep, currTitle, fRot, [1 2 10], kSpin, ...
    'Current spectrum per duty', 'Current ripple amplitude (A)', ...
    ['Motor current spectrum at each duty level, ' sweepPwm ' (mean of the runs)'], ...
    'Shaded bands mark 1, 2 and 10 times the shaft rotation frequency.');
exportgraphics(fig, fullfile(figDir, 'fft_5_current_spectrum_per_duty.png'), 'Resolution', 200);

% 6. Where the current ripple power sits
fig = cumulativeFigure(c, f(keep), current.cumPct, 1:nStep, dutyColor, dutyLabel, fMechBand, fs, ...
    'Current cumulative ripple', 'Where the current ripple sits, for choosing the cutoff');
exportgraphics(fig, fullfile(figDir, 'fft_6_current_cumulative_ripple.png'), 'Resolution', 200);

results.figures = fullfile(figDir, {'fft_1_speed_over_sweep.png', 'fft_2_speed_spectrum_per_duty.png', ...
    'fft_3_speed_order_spectrum.png', 'fft_4_speed_cumulative_ripple.png', ...
    'fft_5_current_spectrum_per_duty.png', 'fft_6_current_cumulative_ripple.png'});

% Plain amplitude-frequency plots on linear axes
zoomHz = 70;
rows = struct('f', {}, 'A', {}, 'label', {}, 'yText', {});
for k = kSpin
    rows(end+1) = struct('f', f, 'A', speed.Amean(:, k), 'label', speedTitle{k}, 'yText', 'Amplitude (rad/s)'); %#ok<AGROW>
end
fig = linearPanels(c, rows, zoomHz, fs/2, 'Speed spectrum, linear axes', ...
    ['Speed amplitude spectrum on linear axes, ' sweepPwm ' (mean of the runs)']);
results.figures{end+1} = fullfile(figDir, 'fft_linear_speed_per_duty.png');
exportgraphics(fig, results.figures{end}, 'Resolution', 200);

rows = struct('f', {}, 'A', {}, 'label', {}, 'yText', {});
for k = 1:nStep
    rows(end+1) = struct('f', f, 'A', current.Amean(:, k), 'label', currTitle{k}, 'yText', 'Amplitude (A)'); %#ok<AGROW>
end
fig = linearPanels(c, rows, zoomHz, fs/2, 'Current spectrum, linear axes', ...
    ['Motor current amplitude spectrum on linear axes, ' sweepPwm ' (mean of the runs)']);
results.figures{end+1} = fullfile(figDir, 'fft_linear_current_per_duty.png');
exportgraphics(fig, results.figures{end}, 'Resolution', 200);

%% Single-condition recordings (one duty, one PWM frequency)
results.single = struct([]);
for q = 1:numel(single)
    x    = single(q);
    sel  = x.steady;
    dty  = median(x.duty(sel));
    name = sprintf('%g %% duty, %g kHz PWM', dty, x.pwmHz / 1000);
    [fq, Aw] = amplitudeSpectrum(x.speed(sel), fs);
    [~,  Ai] = amplitudeSpectrum(x.current(sel), fs);
    fr   = mean(x.speed(sel)) / (2*pi);
    kq   = fq >= fLow;
    one.file            = x.file;
    one.name            = name;
    one.windowSeconds   = [min(x.t(sel)) max(x.t(sel))];
    one.resolutionHz    = fs / nnz(sel);
    one.speedMean       = mean(x.speed(sel));
    one.speedRippleStd  = std(x.speed(sel));
    one.currentMean     = mean(x.current(sel));
    one.currentRippleStd = std(x.current(sel));
    one.rotationHz      = fr;
    one.f               = fq;
    one.speedAmplitude  = Aw;
    one.currentAmplitude = Ai;
    one.speedPowerBelowPct   = powerBelow(fq(kq), Aw(kq), [5 10 20 50]);
    one.currentPowerBelowPct = powerBelow(fq(kq), Ai(kq), [5 10 20 50]);
    results.single = [results.single one];

    [~, kRef] = min(abs(dutyStep - dty));          % sweep step with the same duty
    hasRef    = abs(dutyStep(kRef) - dty) < 1;
    refName   = sprintf('Sweep step, %s', sweepPwm);

    fig = newFigure(name, [1000 900]);
    tl  = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');

    ax = nexttile(tl); hold(ax, 'on');
    xregion(ax, one.windowSeconds(1), one.windowSeconds(2), 'FaceColor', c.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
    plot(ax, x.t, x.speed, 'Color', c.blue, 'LineWidth', 1);
    xlim(ax, [0 x.t(end)]); ylim(ax, [0 1.15 * max(x.speed)]);
    xlabel(ax, 'Time (s)'); ylabel(ax, 'Speed (rad/s)');
    styleAxes(ax, c);
    title(ax, sprintf('Speed over the run. Shaded: the %.1f s settled window used for the FFT.', diff(one.windowSeconds)), ...
        'FontWeight', 'normal', 'FontSize', 10, 'Color', c.textPrimary);
    ax.TitleHorizontalAlignment = 'left';

    panel = {Aw, 'Speed ripple amplitude (rad/s)', [1 2 8],  speed.Amean(:, kRef); ...
             Ai, 'Current ripple amplitude (A)',   [1 2 10], current.Amean(:, kRef)};
    for p = 1:2
        ax = nexttile(tl); hold(ax, 'on');
        ref  = panel{p, 4};
        vals = sort([panel{p, 1}(fq >= 1); ref(f >= 1)]); vals = vals(vals > 0);
        yl   = 10 .^ [floor(log10(vals(1))) log10(vals(end)) + 0.9];
        for m = panel{p, 3}
            band = m * fr * [0.95 1.05];
            if band(2) < fq(end)
                xregion(ax, band(1), band(2), 'FaceColor', c.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
                text(ax, sqrt(prod(band)), yl(2) * 0.6, sprintf('%d\\times', m), 'Color', c.textSecondary, ...
                    'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontSize', 9);
            end
        end
        h = gobjects(0);
        if hasRef
            h(end+1) = plot(ax, f(2:end), ref(2:end), 'Color', c.orange, 'LineWidth', 0.9); %#ok<AGROW>
        end
        h(end+1) = plot(ax, fq(2:end), panel{p, 1}(2:end), 'Color', c.blue, 'LineWidth', 0.9); %#ok<AGROW>
        set(ax, 'XScale', 'log', 'YScale', 'log');
        xlim(ax, [1 fs/2]); ylim(ax, yl);
        xticks(ax, [1 2 5 10 20 50 100 200 500]);
        yticks(ax, 10 .^ (log10(yl(1)):floor(log10(yl(2)))));
        xlabel(ax, 'Frequency (Hz)'); ylabel(ax, panel{p, 2});
        styleAxes(ax, c);
        if p == 1 && hasRef
            lg = legend(ax, flip(h), {['This recording, ' sprintf('%g kHz', x.pwmHz/1000)], refName}, ...
                'Location', 'southwest', 'Box', 'off', 'FontSize', 10);
            lg.TextColor = c.textPrimary;
        end
    end
    title(tl, sprintf('Single recording: %s', name), 'FontWeight', 'bold', 'FontSize', 13, 'Color', c.textPrimary);
    subtitle(tl, sprintf('Shaded bands mark multiples of the shaft rotation frequency (%.1f Hz). File: %s', fr, strrep(x.file, '_', '\_')), ...
        'FontSize', 10, 'Color', c.textSecondary);
    figFile = fullfile(figDir, sprintf('fft_%d_%s.png', 6 + q, lower(regexprep(erase(x.file, '.mat'), '[^A-Za-z0-9]+', '_'))));
    exportgraphics(fig, figFile, 'Resolution', 200);
    results.figures{end+1} = figFile;

    rows = struct('f', {fq, fq}, 'A', {Aw, Ai}, ...
        'label', {sprintf('Speed   mean %.1f rad/s', one.speedMean), sprintf('Current   mean %.2f A', one.currentMean)}, ...
        'yText', {'Amplitude (rad/s)', 'Amplitude (A)'});
    fig = linearPanels(c, rows, zoomHz, fs/2, [name ', linear axes'], ...
        sprintf('Amplitude spectrum on linear axes: %s', name));
    results.figures{end+1} = strrep(figFile, sprintf('fft_%d_', 6 + q), 'fft_linear_');
    exportgraphics(fig, results.figures{end}, 'Resolution', 200);

    fprintf('\nSingle recording %s (%s): window %.1f to %.1f s, %.3f Hz resolution\n', x.file, name, one.windowSeconds, one.resolutionHz);
    fprintf('  speed   %.1f rad/s, ripple std %.2f rad/s, rotation %.1f Hz, power below 5/10/20/50 Hz: %s %%\n', ...
        one.speedMean, one.speedRippleStd, fr, mat2str(round(one.speedPowerBelowPct)));
    fprintf('  current %.3f A, ripple std %.3f A, power below 5/10/20/50 Hz: %s %%\n', ...
        one.currentMean, one.currentRippleStd, mat2str(round(one.currentPowerBelowPct)));
end
if nargout == 0, clear results; end
end

%% ---- helpers ------------------------------------------------------------
function [f, A] = amplitudeSpectrum(x, fs)
% Single-sided amplitude spectrum with the mean removed and a Hann window.
n = numel(x);
w = 0.5 - 0.5*cos(2*pi*(0:n-1)'/n);
X = fft((x(:) - mean(x)) .* w);
A = abs(X(1:floor(n/2)+1)) / sum(w);
A(2:end-1) = 2 * A(2:end-1);
f = (0:floor(n/2))' * fs / n;
end

function out = analyseSignal(run, field, steps, nSeg, fs, keep)
% Mean, ripple, amplitude spectrum and cumulative ripple share per step and run.
nR = numel(run); nS = numel(steps);
out.A    = nan(floor(nSeg/2)+1, nS, nR);
out.mean = nan(nS, nR);
out.std  = nan(nS, nR);
for r = 1:nR
    for k = 1:nS
        idx = find(run(r).steady & run(r).stepId == steps(k));
        x   = run(r).(field)(idx(end-nSeg+1:end));
        out.mean(k, r) = mean(x);
        out.std(k, r)  = std(x);
        [~, out.A(:, k, r)] = amplitudeSpectrum(x, fs);
    end
end
out.Amean  = mean(out.A, 3);
out.cumPct = nan(nnz(keep), nS);
for k = 1:nS
    acc = zeros(nnz(keep), 1);
    for r = 1:nR
        p = out.A(keep, k, r).^2;
        acc = acc + cumsum(p) / sum(p);
    end
    out.cumPct(:, k) = 100 * acc / nR;
end
end

function pct = powerBelow(f, A, cutoffs)
% Share of ripple power (percent) below each cutoff frequency.
p   = A(:).^2;
pct = arrayfun(@(fc) 100 * sum(p(f < fc)) / sum(p), cutoffs);
end

function T = summaryTable(dutyStep, sig, fRot, f, keep, unit)
nStep = numel(dutyStep);
peakHz = nan(nStep, 1); peakAmp = nan(nStep, 1);
fk = f(keep);
for k = 1:nStep
    [peakAmp(k), i] = max(sig.Amean(keep, k));
    peakHz(k) = fk(i);
end
T = table(dutyStep, min(sig.mean, [], 2), max(sig.mean, [], 2), mean(sig.std, 2), ...
    min(fRot, [], 2), max(fRot, [], 2), peakHz, peakAmp, ...
    'VariableNames', {'Duty_pct', ['Mean_min_' unit], ['Mean_max_' unit], ['Ripple_std_' unit], ...
    'Rotation_min_Hz', 'Rotation_max_Hz', 'Largest_peak_Hz', ['Largest_peak_' unit]});
end

function fig = spectrumPanels(c, f, Amean, panels, panelTitle, fRot, harmonics, kSpin, name, yText, titleText, subText)
% One log-log spectrum per duty level, stacked, sharing both axes.
fig = newFigure(name, [1000 190 * numel(panels) + 110]);
tl  = tiledlayout(fig, numel(panels), 1, 'TileSpacing', 'compact', 'Padding', 'compact');
vals = sort(reshape(Amean(f >= 1, panels), [], 1));
vals = vals(vals > 0);
yl   = 10 .^ [floor(log10(vals(1))) log10(vals(end)) + 0.9];   % headroom for the band labels
for j = 1:numel(panels)
    k  = panels(j);
    ax = nexttile(tl); hold(ax, 'on');
    if ismember(k, kSpin)
        for m = harmonics
            band = m * [min(fRot(k, :)) max(fRot(k, :))] .* [0.97 1.03];
            if band(2) < f(end)
                xregion(ax, band(1), band(2), 'FaceColor', c.band, 'FaceAlpha', 1, 'EdgeColor', 'none');
                text(ax, sqrt(prod(band)), yl(2) * 0.6, sprintf('%d\\times', m), 'Color', c.textSecondary, ...
                    'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontSize', 9);
            end
        end
    end
    plot(ax, f(2:end), Amean(2:end, k), 'Color', c.blue, 'LineWidth', 0.9);
    set(ax, 'XScale', 'log', 'YScale', 'log');
    xlim(ax, [1 f(end)]); ylim(ax, yl);
    xticks(ax, [1 2 5 10 20 50 100 200 500]);
    yticks(ax, 10 .^ (log10(yl(1)):floor(log10(yl(2)))));
    styleAxes(ax, c);
    title(ax, panelTitle{k}, 'FontWeight', 'normal', 'FontSize', 10, 'Color', c.textPrimary);
    ax.TitleHorizontalAlignment = 'left';
    if j < numel(panels), ax.XTickLabel = []; end
end
xlabel(tl, 'Frequency (Hz)', 'Color', c.textSecondary, 'FontSize', 10);
ylabel(tl, yText, 'Color', c.textSecondary, 'FontSize', 10);
title(tl, titleText, 'FontWeight', 'bold', 'FontSize', 13, 'Color', c.textPrimary);
subtitle(tl, subText, 'FontSize', 10, 'Color', c.textSecondary);
end

function fig = linearPanels(c, rows, zoomHz, fMax, name, titleText)
% Amplitude against frequency on linear axes: full range on the left, zoom on the right.
n   = numel(rows);
fig = newFigure(name, [1000 200 * n + 110]);
tl  = tiledlayout(fig, n, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
for j = 1:n
    f    = rows(j).f;
    A    = rows(j).A;
    yTop = 1.3 * max(A(2:end));
    for col = 1:2
        ax = nexttile(tl); hold(ax, 'on');
        plot(ax, f(2:end), A(2:end), 'Color', c.blue, 'LineWidth', 0.9);
        ylim(ax, [0 yTop]);
        styleAxes(ax, c);
        if col == 1
            xlim(ax, [0 fMax]);
            ylabel(ax, rows(j).yText);
            title(ax, rows(j).label, 'FontWeight', 'normal', 'FontSize', 10, 'Color', c.textPrimary);
        else
            xlim(ax, [0 zoomHz]);
            sel = f >= 0.5 & f <= zoomHz;
            fz  = f(sel);
            [pk, i] = max(A(sel));
            text(ax, fz(i), pk, sprintf('  %.1f Hz', fz(i)), 'Color', c.textSecondary, ...
                'VerticalAlignment', 'bottom', 'FontSize', 9);
            title(ax, sprintf('Zoom: 0 to %g Hz', zoomHz), 'FontWeight', 'normal', 'FontSize', 10, ...
                'Color', c.textSecondary);
        end
        ax.TitleHorizontalAlignment = 'left';
        if j < n, ax.XTickLabel = []; end
    end
end
xlabel(tl, 'Frequency (Hz)', 'Color', c.textSecondary, 'FontSize', 10);
title(tl, titleText, 'FontWeight', 'bold', 'FontSize', 13, 'Color', c.textPrimary);
subtitle(tl, 'Single-sided FFT amplitude, mean removed, Hann window. The largest peak above 0.5 Hz is labelled.', ...
    'FontSize', 10, 'Color', c.textSecondary);
end

function fig = cumulativeFigure(c, fk, cumPct, lines, dutyColor, dutyLabel, fMechBand, fs, name, titleText)
% Share of ripple power below each frequency, one line per duty level.
fig = newFigure(name, [1000 520]);
ax  = axes(fig); hold(ax, 'on');
xregion(ax, fMechBand(1), fMechBand(2), 'FaceColor', c.band, 'FaceAlpha', 1, 'EdgeColor', 'none', ...
    'HandleVisibility', 'off');
text(ax, sqrt(prod(fMechBand)), 96, {'motor''s own', 'response'}, 'Color', c.textSecondary, ...
    'HorizontalAlignment', 'center', 'VerticalAlignment', 'top', 'FontSize', 9);
h = gobjects(numel(lines), 1);
for j = 1:numel(lines)
    h(j) = plot(ax, fk, cumPct(:, lines(j)), 'Color', dutyColor(lines(j), :), 'LineWidth', 2);
end
set(ax, 'XScale', 'log'); xlim(ax, [fk(1) fs/2]); ylim(ax, [0 100]);
xticks(ax, [0.5 1 2 5 10 20 50 100 200 500]); yticks(ax, 0:20:100);
xlabel(ax, 'Frequency (Hz)'); ylabel(ax, 'Share of ripple power below this frequency (%)');
styleAxes(ax, c);
finishFigure(ax, c, titleText, ...
    sprintf('A cutoff removes what lies to its right. Shaded: the motor''s own response, about %.1f to %.1f Hz.', fMechBand), ...
    h, dutyLabel(lines));
end

function c = palette()
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
c.surface       = hex('#fcfcfb');
c.textPrimary   = hex('#0b0b0b');
c.textSecondary = hex('#52514e');
c.grid          = hex('#e8e7e3');
c.band          = hex('#efeeea');
c.blue          = hex('#2a78d6');
c.orange        = hex('#eb6834');
c.aqua          = hex('#1baf7a');
c.blueRamp      = [hex('#86b6ef'); hex('#5598e7'); hex('#2a78d6'); hex('#1c5cab'); hex('#0d366b')];
end

function fig = newFigure(name, sizePx)
fig = figure('Name', name, 'NumberTitle', 'off', 'Color', [0.988 0.988 0.984], ...
    'Units', 'pixels', 'Position', [80 80 sizePx]);
end

function styleAxes(ax, c)
set(ax, 'Color', c.surface, 'Box', 'off', 'TickDir', 'out', 'FontSize', 10, ...
    'XColor', c.textSecondary, 'YColor', c.textSecondary, 'LineWidth', 0.75, ...
    'GridColor', c.grid, 'GridAlpha', 1, 'XMinorGrid', 'off', 'YMinorGrid', 'off', ...
    'XMinorTick', 'off', 'YMinorTick', 'off', 'Layer', 'bottom');
grid(ax, 'on');
ax.XLabel.Color = c.textSecondary; ax.YLabel.Color = c.textSecondary;
end

function finishFigure(ax, c, titleText, subtitleText, handles, labels)
title(ax, titleText, 'FontWeight', 'bold', 'FontSize', 13, 'Color', c.textPrimary);
subtitle(ax, subtitleText, 'FontSize', 10, 'Color', c.textSecondary);
ax.TitleHorizontalAlignment = 'left';
lg = legend(ax, handles, labels, 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
lg.TextColor = c.textPrimary;
end

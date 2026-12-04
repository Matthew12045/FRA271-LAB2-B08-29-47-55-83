function out = analyze_lap_sm(tag, dataDir, figDir)
%ANALYZE_LAP_SM  Step tables and figures for the LAP / SM comparison.
%
%   out = analyze_lap_sm('SM') reads ../Data/Round1/2026-11-20_LAP_SM_Compare/SM_*.mat (from
%   run_lap_sm_experiments), writes step tables as CSV and figures as PNG
%   (300 dpi, white background) to ../Figures/round1/lap_sm, and returns the tables.
%   analyze_lap_sm('LAP') does the same for the LAP files.
%
%   out = analyze_lap_sm('both') analyses both modes and adds the comparison:
%   cmp_freq_sweep_log.png, cmp_duty_sweep.png, cmp_dynamic.png,
%   cmp_speed_spectra.png, cmp_bridge_error.png, cmp_deadband.png,
%   lap_sm_bridge_error.csv, lap_sm_deadband.csv and lap_sm_comparison.csv. out.SM, out.LAP hold the tables, out.cmp the fits.
%
%   Current is taken from the raw ADC count (Current (PA1)) with the
%   ammeter slope of current_calibration (66.3185 counts/A). The 0 A level
%   is measured in the same run: the median count during the 2 s boot
%   (0.5 to 1.4 s, driver off, motor still). Steps that end in a driver-off
%   gap long enough for the motor to stop also get a local zero from the
%   last 0.5 s of that gap (currentLocal), because the sensor offset can
%   shift after large current bursts.
%
%   Tables (one row per settled step and cycle, then averaged over cycles)
%     exp1  22-point PWM frequency sweep at u = 0 % and +50 %
%     exp2  21-step bipolar duty sweep at each PWM frequency recorded
%     exp3  dynamic test: rise, reversal, brake, ramps (warm-ups too, same mode)
%     exp4  1 Hz steps from 5 to 120 Hz
%
%   Ripple at the PWM frequency (speedA1, currentA1) is the amplitude of a
%   sine fitted at that frequency, so it leaves out everything that does
%   not repeat with the PWM (commutation, gear and encoder ripple). The
%   board sends one sample per ms: a PWM frequency above 500 Hz is read at
%   its alias, and a whole multiple of 1 kHz cannot be seen at all.
%
%   The comparison fits the current ripple with one R-L pole and an
%   averaging window in the current reading. The window (about 3 ms, first
%   null near 325 Hz) is inferred from that fit, not read from the firmware.
%   The supply is taken as 12 V (not measured).

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(tag),     tag = 'SM'; end
if nargin < 2 || isempty(dataDir), dataDir = data_session_dir('LAP_SM_Compare', '2026-11-20'); end
if nargin < 3 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'lap_sm'); end
if ~exist(figDir, 'dir'), mkdir(figDir); end
tag = upper(char(tag));
if strcmp(tag, 'BOTH')
    out.SM  = analyze_lap_sm('SM',  dataDir, figDir);
    out.LAP = analyze_lap_sm('LAP', dataDir, figDir);
    out.cmp = compareModes(out.SM, out.LAP, dataDir, figDir, palette());
    return
end
isLap = strcmp(tag, 'LAP');

calFiles = dir(fullfile(dataDir, '*.mat'));
cal = current_calibration(min([calFiles.datenum]));   % the calibration of the round the folder was recorded in
P   = palette();
out.tag = tag;

% --- Exp 1: frequency sweep -------------------------------------------------
[S1, files1] = stepRows(dataDir, [tag '_Exp1_FreqSweep_*.mat'], cal, isLap);
S1.phaseLocked = isPhaseLocked(S1.freq);
out.exp1Steps = S1;
out.exp1 = groupRows(S1, {'duty', 'freq'});
out.exp1.phaseLocked = isPhaseLocked(out.exp1.freq);

% --- Exp 2: duty sweep --------------------------------------------------------
[S2, files2] = stepRows(dataDir, [tag '_Exp2_Duty_*Hz_*.mat'], cal, isLap);
out.exp2Steps = S2;
out.exp2 = groupRows(S2, {'freq', 'duty'});
out.exp2Fit = dutyFits(out.exp2);

% --- Exp 3 and warm-ups: dynamic test ----------------------------------------
dynFiles = [listFiles(dataDir, [tag '_Warmup_*.mat']); listFiles(dataDir, [tag '_Exp3_Dyn_*Hz_*.mat'])];
D = table();
runs3 = {};
for k = 1:numel(dynFiles)
    r = readRun(fullfile(dataDir, dynFiles{k}), cal, isLap);
    m = dynMetrics(r);
    m.file = string(dynFiles{k});
    m.saved = fileTime(fullfile(dataDir, dynFiles{k}));
    D = [D; struct2table(m)]; %#ok<AGROW>
    if startsWith(dynFiles{k}, [tag '_Exp3']), runs3{end + 1} = r; end %#ok<AGROW>
end
D = movevars(D, {'file', 'saved'}, 'Before', 1);
out.exp3 = D;
out.exp3Runs = runs3;

% --- Exp 4: 1 Hz steps --------------------------------------------------------
[S4, files4] = stepRows(dataDir, [tag '_Exp4_Slider1Hz_u*_*.mat'], cal, isLap);
out.exp4Steps = S4;
out.exp4 = groupRows(S4, {'duty', 'freq'});

out.files = struct('exp1', {files1}, 'exp2', {files2}, 'exp3', {dynFiles}, 'exp4', {files4});

% --- Tables -------------------------------------------------------------------
writetable(out.exp1,    fullfile(figDir, [lower(tag) '_exp1_freq_sweep.csv']));
writetable(out.exp2,    fullfile(figDir, [lower(tag) '_exp2_duty_sweep.csv']));
writetable(out.exp2Fit, fullfile(figDir, [lower(tag) '_exp2_fits.csv']));
writetable(out.exp3,    fullfile(figDir, [lower(tag) '_exp3_dynamic.csv']));
writetable(out.exp4,    fullfile(figDir, [lower(tag) '_exp4_1hz_steps.csv']));

% --- Figures ------------------------------------------------------------------
out.figs = {};
if ~isempty(S1), out.figs{end + 1} = figExp1(out.exp1, tag, P, figDir); end
if ~isempty(S2), out.figs{end + 1} = figExp2(out.exp2, out.exp2Fit, tag, P, figDir); end
if ~isempty(runs3), out.figs{end + 1} = figExp3(runs3, tag, P, figDir); end
if ~isempty(S4), out.figs{end + 1} = figExp4(out.exp4, tag, P, figDir); end
end

%% Reading
function files = listFiles(dataDir, pattern)
d = dir(fullfile(dataDir, pattern));
files = sort({d.name})';
end

function t = fileTime(file)
d = dir(file);
t = datetime(d.datenum, 'ConvertFrom', 'datenum');
end

function r = readRun(file, cal, isLap)
D = load(file).data;
g = @(n) D.getElement(n).Values;
v = g('Motor Angular Velocity');
r.t      = double(v.Time(:));
r.w      = double(v.Data(:));
r.adc    = double(g('Current (PA1)').Data(:));
r.duty   = double(g('Duty (%)').Data(:));
r.freq   = double(g('Scheduled Freq (Hz)').Data(:));
r.steady = double(g('is_steady').Data(:)) > 0.5;
r.step   = round(double(g('step_id').Data(:)));
r.pwm    = double(g('PWM Command').Data(:));
% Driver off: SM sends 0. LAP sends 0 or a positive pre-load value (enable pin low);
% a negative value is the active LAP drive, also at u = 0 %.
if isLap, r.off = r.pwm >= 0; else, r.off = r.pwm == 0; end
n = numel(r.t);
assert(all(cellfun(@numel, {r.adc, r.duty, r.freq, r.steady, r.step, r.pwm}) == n), ...
    'Signals in %s have different lengths.', file);
r.valid = r.adc > 0;   % the board sends zeros for the first few samples
boot = r.t >= 0.5 & r.t < 1.4 & r.valid & abs(r.w) < 1;
assert(nnz(boot) > 100, 'No driver-off boot window in %s.', file);
r.adc0 = median(r.adc(boot));
r.I = (r.adc - r.adc0) / cal.perA;
r.I(~r.valid) = NaN;
r.perA = cal.perA;
% 0 A level again at the end, after the schedule finished and the motor stopped
tail = find(r.step == 99 & r.valid & abs(r.w) < 0.5);
if numel(tail) > 200, r.adc0End = median(r.adc(tail(max(1, end - 999):end))); else, r.adc0End = NaN; end
[~, r.name] = fileparts(file);
end

function [S, files] = stepRows(dataDir, pattern, cal, isLap)
% One row per settled step per file.
files = listFiles(dataDir, pattern);
S = table();
for k = 1:numel(files)
    r = readRun(fullfile(dataDir, files{k}), cal, isLap);
    tok = regexp(files{k}, '_(\d+)\.mat$', 'tokens', 'once');
    cyc = str2double(tok{1});
    ids = unique(r.step(r.steady));
    for id = ids(:)'
        idx = r.steady & r.step == id & r.valid;
        if nnz(idx) < 20, continue; end
        w = r.w(idx); I = r.I(idx);
        row.file  = string(files{k});
        row.cycle = cyc;
        row.step  = id;
        row.duty  = round(median(r.duty(idx)), 2);
        row.freq  = round(median(r.freq(idx)), 2);
        row.n     = nnz(idx);
        row.speed     = mean(w);
        row.speedSD   = std(w);
        row.speedPP   = pct(w, 99) - pct(w, 1);
        row.current   = mean(I);
        row.currentSD = std(I);
        row.currentPP = pct(I, 99) - pct(I, 1);
        [row.speedA1, row.speedFloor, row.aliasHz] = pwmComponent(r.t(idx), w, row.freq);
        [row.currentA1, row.currentFloor]          = pwmComponent(r.t(idx), I, row.freq);
        % local zero: driver-off part of the same step, after the settled window, motor stopped
        last = find(idx, 1, 'last');
        off = find(r.step == id & r.off & (1:numel(r.t))' > last & abs(r.w) < 1 & r.valid);
        if numel(off) >= 200
            zLocal = median(r.adc(off(max(1, end - 499):end)));
            row.currentLocal = mean((r.adc(idx) - zLocal) / r.perA);
            row.zeroShiftA   = (zLocal - r.adc0) / r.perA;
        else
            row.currentLocal = NaN;
            row.zeroShiftA   = NaN;
        end
        row.adc0 = r.adc0;
        row.zeroDriftA = (r.adc0End - r.adc0) / r.perA;
        S = [S; struct2table(row)]; %#ok<AGROW>
    end
end
end

function G = groupRows(S, keys)
% Mean over cycles, with the standard deviation across cycles of the mean values.
if isempty(S), G = table(); return; end
[grp, G] = findgroups(S(:, keys));
G.nCycles = splitapply(@numel, S.speed, grp);
vars = {'speed', 'speedSD', 'speedPP', 'current', 'currentSD', 'currentPP', 'currentLocal', 'zeroShiftA', ...
    'speedA1', 'speedFloor', 'currentA1', 'currentFloor'};
for v = vars
    x = S.(v{1});
    G.(v{1}) = splitapply(@(a) mean(a, 'omitnan'), x, grp);
    G.([v{1} '_cycSD']) = splitapply(@(a) std(a, 'omitnan'), x, grp);
end
end

function F = dutyFits(G)
% Straight-line fit of settled speed against duty for |duty| >= 40 %, each direction,
% and the first duty at which the motor turns (|speed| > 5 rad/s).
F = table();
if isempty(G), return; end
for f = unique(G.freq)'
    g = G(G.freq == f, :);
    for s = [1 -1]
        sel = s * g.duty >= 40;
        b = polyfit(g.duty(sel), g.speed(sel), 1);
        moving = g(s * g.duty > 0 & abs(g.speed) > 5, :);
        row.freq = f;
        row.direction = s;
        row.slope = b(1);                       % rad/s per % duty
        row.zeroDuty = -b(2) / b(1);            % duty where the line crosses zero speed
        row.firstMotion = min(abs(moving.duty)) * s;
        row.speedAt100 = g.speed(g.duty == 100 * s);
        row.currentAt100 = g.current(g.duty == 100 * s);
        F = [F; struct2table(row)]; %#ok<AGROW>
    end
end
end

function m = dynMetrics(r)
% Mode 6 / 16 schedule: +60 % at 2 s, -60 % at 5 s, 0 % brake at 8 s, +35 % at 10 s,
% ramp +35 -> -35 % over 11..16 s, ramp -35 -> +35 % over 16..21 s, off at 21 s.
t = r.t; I = r.I;
ws = movmean(r.w, 9);   % 9 ms centred mean, no lag
m.speedPos = mean(r.w(t >= 4 & t < 4.95));
m.speedNeg = mean(r.w(t >= 7 & t < 7.95));
m.currentPos = mean(I(t >= 4 & t < 4.95), 'omitnan');
m.currentNeg = mean(I(t >= 7 & t < 7.95), 'omitnan');
m.tMoveStart = firstAfter(t, 2, abs(r.w) > 1);   % command to first motion: transport delay of the link
m.tau63Rise = firstAfter(t, 2, ws >= 0.632 * m.speedPos);
m.t90Rise   = firstAfter(t, 2, ws >= 0.9 * m.speedPos);
m.tZeroRev  = firstAfter(t, 5, ws <= 0);
m.t90Rev    = firstAfter(t, 5, ws <= m.speedPos + 0.9 * (m.speedNeg - m.speedPos));
m.tau63Brake = firstAfter(t, 8, ws >= 0.368 * m.speedNeg);
m.tStopBrake = firstAfter(t, 8, abs(ws) <= 0.05 * abs(m.speedNeg));
m.peakIStart = max(abs(I(t >= 2 & t < 2.5)));
m.peakIRev   = max(abs(I(t >= 5 & t < 5.6)));
m.peakIBrake = max(-sign(m.currentNeg) * I(t >= 8 & t < 8.6));   % braking current, opposite to the running current
dn = t >= 11 & t < 16; up = t >= 16 & t < 21;
[m.rampDownDeadLo, m.rampDownDeadHi] = deadZone(r.duty, ws, dn);
[m.rampUpDeadLo,   m.rampUpDeadHi]   = deadZone(r.duty, ws, up);
m.zeroDriftA = (r.adc0End - r.adc0) / r.perA;
end

function dt = firstAfter(t, t0, cond)
i = find(t >= t0 & cond, 1);
if isempty(i), dt = NaN; else, dt = t(i) - t0; end
end

function [lo, hi] = deadZone(duty, ws, mask)
% Duty range within a ramp where the motor is (nearly) still.
d = duty(mask & abs(ws) < 2);
if isempty(d), lo = NaN; hi = NaN; else, lo = min(d); hi = max(d); end
end

function [A, floorA, fa] = pwmComponent(t, x, f)
% Amplitude of the part of x that repeats at the PWM frequency f: least-squares
% fit of offset, slope and one sine. The board sends 1000 samples per second,
% so a PWM frequency above 500 Hz shows up at its alias |f - 1000 round(f / 1000)|.
% floorA is the median amplitude of the Hann spectrum within 30 Hz of that
% frequency: what the signal holds there without the PWM component.
% NaN where the alias is below 2 Hz (PWM locked to the sampling).
fs = 1000;
fa = abs(f - fs * round(f / fs));
A = NaN; floorA = NaN;
n = numel(x);
if fa < 2 || n < 100 || any(isnan(x)), return; end
t = t(:) - t(1); x = x(:);
M = [ones(n, 1), t, cos(2 * pi * fa * t), sin(2 * pi * fa * t)];
c = M \ x;
A = hypot(c(3), c(4));
xd = x - M(:, 1:2) * c(1:2);
w = 0.5 - 0.5 * cos(2 * pi * (0:n - 1)' / n);
X = 2 * abs(fft(xd .* w)) / sum(w);
fb = (0:n - 1)' * fs / n;
df = fs / n;
near = fb > 1 & fb < fs / 2 & abs(fb - fa) >= 3 * df & abs(fb - fa) <= max(30, 10 * df);
if nnz(near) >= 4, floorA = median(X(near)); end
end

function q = pct(x, p)
x = sort(x(~isnan(x)));
n = numel(x);
if n == 0, q = NaN; elseif n == 1, q = x; else, q = interp1(linspace(0, 100, n), x, p); end
end

function tf = isPhaseLocked(f)
fr = mod(f / 1000, 1);
tf = min(fr, 1 - fr) < 0.01 & f >= 1000;
end

%% Figures
function file = figExp1(G, tag, P, figDir)
% Frequency sweep on logarithmic axes: mean speed, then the ripple at the PWM frequency.
fig = newFig([tag ' Exp 1'], 17, 16);
tl = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
g50 = sortrows(G(G.duty == 50, :), 'freq');
g0  = sortrows(G(G.duty == 0, :), 'freq');

ax = nexttile(tl); styleAxes(ax, P);
errorbar(ax, g50.freq, g50.speed, g50.speed_cycSD, 'LineStyle', 'none', 'Color', P.blue, 'CapSize', 3);
plot(ax, g50.freq, g50.speed, '-o', 'Color', P.blue, 'LineWidth', 1.3, 'MarkerSize', 4, ...
    'MarkerFaceColor', P.blue, 'MarkerEdgeColor', 'w');
decadeAxis(ax); ylabel(ax, 'Speed (rad/s)');
panelTitle(ax, P, sprintf('%s, u = +50 %%: settled speed against PWM frequency', tag), ...
    'mean of 3 cycles, bars = SD across cycles');

vars = {'speedA1', 'speedFloor', 'Speed ripple amplitude (rad/s)', 'Speed ripple at the PWM frequency'; ...
        'currentA1', 'currentFloor', 'Current ripple amplitude (A)', 'Current ripple at the PWM frequency, as the board reports it'};
for p = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    rippleSeries(ax, g50, vars{p, 1}, vars{p, 2}, P.blue, '-', 'u = +50 %');
    if any(g0.(vars{p, 1}) > 3 * g0.(vars{p, 2}))
        rippleSeries(ax, g0, vars{p, 1}, vars{p, 2}, P.orange, '--', 'u = 0 %', true);
    end
    plot(ax, g50.freq, g50.(vars{p, 2}), ':', 'Color', P.muted, 'LineWidth', 1, 'DisplayName', 'floor (signal without PWM)');
    set(ax, 'YScale', 'log', 'YTick', 10 .^ (-4:3)); decadeAxis(ax); ylabel(ax, vars{p, 3});
    legend(ax, 'Location', 'southwest', 'Box', 'off', 'FontSize', 8);
    if p == 1
        panelTitle(ax, P, vars{p, 4}, 'sine fitted at the PWM frequency (alias above 500 Hz); small dots are below 3x the floor');
    else
        panelTitle(ax, P, vars{p, 4}, '20 kHz is locked to the 1 kHz sampling and cannot be read');
        xlabel(ax, 'PWM frequency');
    end
end
file = saveFig(fig, figDir, [lower(tag) '_exp1_freq_sweep']);
end

function file = figExp2(G, F, tag, P, figDir)
fig = newFig([tag ' Exp 2'], 17, 12);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
freqs = unique(G.freq)';
cols = [hex('#2a78d6'); hex('#e87ba4'); hex('#eb6834')];   % 200 Hz, 2 kHz, 20 kHz as in report_figures
for p = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    for i = 1:numel(freqs)
        g = sortrows(G(G.freq == freqs(i), :), 'duty');
        c = cols(min(i, 3), :);
        if p == 1
            y = g.speed; e = g.speed_cycSD;
        else
            % local zero (driver-off gap after each step): the boot zero can be shifted
            % after the large current bursts of the previous run
            y = g.currentLocal; e = g.currentLocal_cycSD;
            miss = isnan(y); y(miss) = g.current(miss); e(miss) = g.current_cycSD(miss);
        end
        errorbar(ax, g.duty, y, e, 'LineStyle', 'none', 'Color', c, 'CapSize', 2, 'HandleVisibility', 'off');
        plot(ax, g.duty, y, '-o', 'Color', c, 'LineWidth', 1.2, 'MarkerSize', 3.5, ...
            'MarkerFaceColor', c, 'MarkerEdgeColor', 'w', 'DisplayName', freqLabel(freqs(i)));
    end
    xlabel(ax, 'Duty command u (%)'); xlim(ax, [-105 105]); xticks(ax, -100:20:100);
    if p == 1
        ylabel(ax, 'Settled speed (rad/s)');
        panelTitle(ax, P, sprintf('%s: speed against duty', tag), 'mean of 3 cycles');
        legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8);
        txt = strings(0);
        for i = 1:numel(freqs)
            fp = F(F.freq == freqs(i) & F.direction == 1, :); fn = F(F.freq == freqs(i) & F.direction == -1, :);
            txt(end + 1) = sprintf('%s: first motion %+g / %+g %%', freqLabel(freqs(i)), fp.firstMotion, fn.firstMotion); %#ok<AGROW>
        end
        text(ax, 102, min(G.speed) * 0.95, txt, 'FontSize', 7, 'Color', P.ink2, ...
            'HorizontalAlignment', 'right', 'VerticalAlignment', 'bottom');
    else
        ylabel(ax, 'Settled current (A)');
        panelTitle(ax, P, sprintf('%s: current against duty', tag), 'zero from the driver-off gap after each step');
    end
end
file = saveFig(fig, figDir, [lower(tag) '_exp2_duty_sweep']);
end

function file = figExp3(runs, tag, P, figDir)
fig = newFig([tag ' Exp 3'], 17, 14);
tl = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
tones = [P.blue; P.orange; hex('#008300')];
ax1 = nexttile(tl); styleAxes(ax1, P);
ax2 = nexttile(tl); styleAxes(ax2, P);
ax3 = nexttile(tl); styleAxes(ax3, P);
for k = 1:numel(runs)
    r = runs{k}; c = tones(min(k, 3), :);
    if k == 1, plot(ax1, r.t, r.duty, '-', 'Color', P.ink2, 'LineWidth', 1.1); end
    plot(ax2, r.t, movmean(r.w, 9), '-', 'Color', c, 'LineWidth', 0.9, 'DisplayName', sprintf('cycle %d', k));
    plot(ax3, r.t, movmean(r.I, 5), '-', 'Color', c, 'LineWidth', 0.7);
end
ylabel(ax1, 'Duty u (%)'); ylabel(ax2, 'Speed (rad/s)'); ylabel(ax3, 'Current (A)');
xlabel(ax3, 'Time (s)');
linkaxes([ax1 ax2 ax3], 'x'); xlim(ax1, [1 23]);
legend(ax2, 'Location', 'northeast', 'Box', 'off', 'FontSize', 8);
panelTitle(ax1, P, sprintf('%s Exp 3: +60 %% start, reversal to -60 %%, 0 %% brake, +-35 %% ramps', tag), '20 kHz');
panelTitle(ax2, P, 'Speed', '9 ms centred mean of the encoder speed');
panelTitle(ax3, P, 'Current', '5 ms centred mean');
file = saveFig(fig, figDir, [lower(tag) '_exp3_dynamic']);
end

function file = figExp4(G, tag, P, figDir)
fig = newFig([tag ' Exp 4'], 17, 13);
tl = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
duties = unique(G.duty)';
tones = [P.blue; P.orange];
for p = 1:3
    ax = nexttile(tl); styleAxes(ax, P);
    for i = 1:numel(duties)
        g = sortrows(G(G.duty == duties(i), :), 'freq');
        c = tones(min(i, 2), :);
        switch p
            case 1, y = g.speed;     yl = 'Mean speed (rad/s)';
            case 2, y = g.speedPP;   yl = 'Speed ripple p1-p99 (rad/s)';
            case 3, y = g.currentPP; yl = 'Current ripple p1-p99 (A)';
        end
        plot(ax, g.freq, y, '-', 'Color', c, 'LineWidth', 1.2, 'DisplayName', sprintf('u = %g %%', duties(i)));
    end
    ylabel(ax, yl);
    set(ax, 'XScale', 'log', 'XLim', [4.5 130], 'XTick', [5 10 20 50 100], 'XMinorTick', 'on');
    if p == 1
        panelTitle(ax, P, sprintf('%s Exp 4: 1 Hz steps, 5 to 120 Hz PWM, u = %s', tag, ...
            strjoin(compose('%g %%', duties), ' and ')), ...
            'each step held 0.4 s, read over 0.18..0.38 s; mean of 3 cycles');
        if numel(duties) > 1, legend(ax, 'Location', 'east', 'Box', 'off', 'FontSize', 8); end
    end
    if p == 2 || p == 3, set(ax, 'YScale', 'log', 'YTick', [0.5 1 2 5 10 20 50 100 200 500]); end
end
xlabel(ax, 'PWM frequency (Hz)');
file = saveFig(fig, figDir, [lower(tag) '_exp4_1hz_steps']);
end

%% Comparison of the two modes
function C = compareModes(SM, LAP, dataDir, figDir, P)
V = 12;                                   % V, nominal supply (not measured)
pick = @(G, d) sortrows(G(G.duty == d, :), 'freq');
ser = struct('name', {'SM, u = +50 %', 'LAP, u = +50 %', 'LAP, u = 0 %'}, ...
    'g',  {pick(SM.exp1, 50), pick(LAP.exp1, 50), pick(LAP.exp1, 0)}, ...
    'g4', {pick(SM.exp4, 50), pick(LAP.exp4, 50), pick(LAP.exp4, 0)}, ...
    'V1', {2 * V / pi, 4 * V / pi * sin(pi * 0.75), 4 * V / pi}, ...   % fundamental of the bridge voltage
    'color', {P.blue, P.orange, P.orange}, 'style', {'-', '-', '--'}, 'open', {false, false, true});

% Resistance from the stalled steps of the SM duty sweep, back-EMF constant from its slope
g = SM.exp2(ismember(SM.exp2.freq, [2000 20000]) & abs(SM.exp2.duty) <= 24 & abs(SM.exp2.speed) < 0.1, :);
b = polyfit(g.duty, g.currentLocal, 1);
C.R  = (V / 100) / b(1);
C.Kb = (V / 100) / mean(SM.exp2Fit.slope);

% Current ripple: one R-L pole times an averaging window of length Tb in the reading
f = []; a = []; v = [];
for s = ser
    k = s.g.freq >= 90 & s.g.freq <= 8000 & s.g.currentA1 > 3 * s.g.currentFloor;
    f = [f; s.g.freq(k)]; a = [a; s.g.currentA1(k)]; v = [v; s.V1 * ones(nnz(k), 1)]; %#ok<AGROW>
end
model = @(fe, Tb, f, v) (v / C.R) ./ sqrt(1 + (f / fe) .^ 2) .* abs(sincn(f * Tb));
best = inf;
for fe = 60:1:250
    for Tb = (2.4:0.01:3.8) * 1e-3
        e = rms(log(a) - log(model(fe, Tb, f, v)));
        if e < best, best = e; C.fe = fe; C.Tb = Tb; end
    end
end
C.fitErrPct = 100 * (exp(best) - 1);
bestNo = inf;
for fe = 5:1:250
    e = rms(log(a) - log(model(fe, 0, f, v)));
    if e < bestNo, bestNo = e; C.feNoWindow = fe; end
end
C.fitErrNoWindowPct = 100 * (exp(bestNo) - 1);
C.nFit  = numel(f);
C.tauE  = 1 / (2 * pi * C.fe);
C.L     = C.R * C.tauE;
C.nullHz = 1 / C.Tb;

% Speed ripple: slopes on the log-log plot and the mechanical time constant
s = ser(1).g;
k1 = s.freq >= 25 & s.freq <= 90; k2 = s.freq >= 150 & s.freq <= 440;
b1 = polyfit(log10(s.freq(k1)), log10(s.speedA1(k1)), 1); C.speedSlopeLow  = 20 * b1(1);
b2 = polyfit(log10(s.freq(k2)), log10(s.speedA1(k2)), 1); C.speedSlopeHigh = 20 * b2(1);
k = s.freq >= 50 & s.freq <= 240;
c = mean(s.speedA1(k) .* s.freq(k) .* sqrt(1 + (s.freq(k) / C.fe) .^ 2) ./ abs(sincn(s.freq(k) * 1e-3)));
C.tauM = ser(1).V1 / (C.Kb * 2 * pi * c);
C.tauStepSM  = mean(SM.exp3.tau63Rise(end-2:end)  - SM.exp3.tMoveStart(end-2:end));
C.tauStepLAP = mean(LAP.exp3.tau63Rise(end-2:end) - LAP.exp3.tMoveStart(end-2:end));

% True ripple in the motor (window removed), from the model
C.ripple = table();
for fq = [200 2000 20000]
    row.freq = fq;
    row.smU50  = ser(1).V1 / C.R / sqrt(1 + (fq / C.fe)^2);
    row.lapU50 = ser(2).V1 / C.R / sqrt(1 + (fq / C.fe)^2);
    row.lapU0  = ser(3).V1 / C.R / sqrt(1 + (fq / C.fe)^2);
    row.lapU0HeatW = C.R * row.lapU0^2 / 2;       % fundamental only
    C.ripple = [C.ripple; struct2table(row)];
end

% Voltage the bridge delivers, from mean speed and mean current of each duty step
C.bridge = bridgeError(SM, LAP, C.R, V);
writetable(C.bridge, fullfile(figDir, 'lap_sm_bridge_error.csv'));

C.files = {figCmpFreq(ser, C, model, P, figDir), figCmpDuty(SM, LAP, P, figDir), figCmpDyn(SM, LAP, P, figDir), ...
    figCmpSpectra(dataDir, P, figDir), figCmpBridge(C.bridge, P, figDir)};
[C.files{end + 1}, C.deadband] = figCmpDeadband(SM, LAP, P, figDir);
writetable(C.deadband, fullfile(figDir, 'lap_sm_deadband.csv'));

% Numbers side by side
T = table();
add = @(T, what, sm, lap, unit) [T; table(string(what), sm, lap, string(unit), 'VariableNames', {'quantity', 'SM', 'LAP', 'unit'})];
at = @(G, d, fq, var) G.(var)(G.duty == d & G.freq == fq);
for fq = [50 200 1140 5070 20000]
    T = add(T, sprintf('speed at u=+50%%, %g Hz', fq), at(SM.exp1, 50, fq, 'speed'), at(LAP.exp1, 50, fq, 'speed'), 'rad/s');
end
for fq = [50 200]
    T = add(T, sprintf('speed ripple amplitude at u=+50%%, %g Hz', fq), at(SM.exp1, 50, fq, 'speedA1'), at(LAP.exp1, 50, fq, 'speedA1'), 'rad/s');
    T = add(T, sprintf('current ripple amplitude at u=+50%%, %g Hz (reported)', fq), at(SM.exp1, 50, fq, 'currentA1'), at(LAP.exp1, 50, fq, 'currentA1'), 'A');
    T = add(T, sprintf('current ripple amplitude at u=0%%, %g Hz (reported)', fq), at(SM.exp1, 0, fq, 'currentA1'), at(LAP.exp1, 0, fq, 'currentA1'), 'A');
end
for fq = [2130 5070 20000]
    T = add(T, sprintf('mean current at u=0%%, %g Hz', fq), at(SM.exp1, 0, fq, 'current'), at(LAP.exp1, 0, fq, 'current'), 'A');
end
for fq = [200 2000 20000]
    fs = SM.exp2Fit(SM.exp2Fit.freq == fq, :); fl = LAP.exp2Fit(LAP.exp2Fit.freq == fq, :);
    T = add(T, sprintf('first motion forward, %g Hz', fq), fs.firstMotion(fs.direction == 1), fl.firstMotion(fl.direction == 1), '% duty');
    T = add(T, sprintf('first motion reverse, %g Hz', fq), fs.firstMotion(fs.direction == -1), fl.firstMotion(fl.direction == -1), '% duty');
    T = add(T, sprintf('speed slope forward, %g Hz', fq), fs.slope(fs.direction == 1), fl.slope(fl.direction == 1), 'rad/s per %');
    T = add(T, sprintf('speed slope reverse, %g Hz', fq), fs.slope(fs.direction == -1), fl.slope(fl.direction == -1), 'rad/s per %');
    for d = [-100 -60 60 100]
        T = add(T, sprintf('speed at u=%+g%%, %g Hz', d, fq), at(SM.exp2, d, fq, 'speed'), at(LAP.exp2, d, fq, 'speed'), 'rad/s');
    end
end
m = @(X, var) mean(X.exp3.(var)(end-2:end));
for q = {'tMoveStart', 'tau63Rise', 'tZeroRev', 't90Rev', 'tStopBrake'}
    T = add(T, ['Exp 3 ' q{1}], 1000 * m(SM, q{1}), 1000 * m(LAP, q{1}), 'ms from command');
end
for q = {'peakIStart', 'peakIRev', 'peakIBrake'}
    T = add(T, ['Exp 3 ' q{1}], m(SM, q{1}), m(LAP, q{1}), 'A');
end
C.table = T;
writetable(T, fullfile(figDir, 'lap_sm_comparison.csv'));
end

function B = bridgeError(SM, LAP, R, V)
% Mean voltage the bridge puts on the motor in each duty step, as a duty:
%   uEff = 100 (Kb speed + R current) / V
% which holds for the means whatever the ripple (L di/dt averages to zero).
% Kb comes from the 100 % steps of the same run and direction, where nothing
% switches, so friction and its drift drop out. err = uEff - command.
X = {SM, LAP}; nm = ["SM", "LAP"];
T = table();
for j = 1:2
    S = X{j}.exp2Steps;
    I = S.currentLocal; I(isnan(I)) = S.current(isnan(I));
    files = unique(S.file);
    for k = 1:numel(files)
        f = S.file == files(k);
        Kb = [NaN NaN];
        for d = 1:2
            sgn = 3 - 2 * d;                       % +1, -1
            r = f & S.duty == 100 * sgn;
            Kb(d) = (V - R * abs(I(r))) / abs(S.speed(r));
        end
        for i = find(f)'
            if S.duty(i) > 0, kb = Kb(1); elseif S.duty(i) < 0, kb = Kb(2); else, kb = mean(Kb); end
            row.mode = nm(j); row.freq = S.freq(i); row.duty = S.duty(i); row.cycle = S.cycle(i);
            row.moving = abs(S.speed(i)) > 5;
            row.uEff = 100 * (kb * S.speed(i) + R * I(i)) / V;
            row.err = row.uEff - S.duty(i);
            T = [T; struct2table(row)]; %#ok<AGROW>
        end
    end
end
[g, B] = findgroups(T(:, {'mode', 'freq', 'duty'}));
B.n      = splitapply(@numel, T.err, g);
B.moving = splitapply(@(m) mean(m) > 0.5, T.moving, g);
B.uEff   = splitapply(@mean, T.uEff, g);
B.err    = splitapply(@mean, T.err, g);
B.errSD  = splitapply(@std, T.err, g);
end

function file = figCmpBridge(B, P, figDir)
fig = newFig('LAP vs SM bridge error', 17, 7.5);
tl = tiledlayout(fig, 1, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
freqs = [200 2000 20000]; nm = ["SM", "LAP"]; cols = {P.blue, P.orange};
for i = 1:3
    ax = nexttile(tl); styleAxes(ax, P);
    yline(ax, 0, '-', 'Color', P.muted, 'LineWidth', 0.6, 'HandleVisibility', 'off');
    for j = 1:2
        b = sortrows(B(B.mode == nm(j) & B.freq == freqs(i), :), 'duty');
        errorbar(ax, b.duty, b.err, b.errSD, 'LineStyle', 'none', 'Color', cols{j}, 'CapSize', 2, 'HandleVisibility', 'off');
        plot(ax, b.duty, b.err, '-', 'Color', cols{j}, 'LineWidth', 1, 'HandleVisibility', 'off');
        plot(ax, b.duty(b.moving), b.err(b.moving), 'o', 'MarkerSize', 3.8, 'MarkerFaceColor', cols{j}, ...
            'MarkerEdgeColor', 'w', 'DisplayName', char(nm(j)));
        plot(ax, b.duty(~b.moving), b.err(~b.moving), 'o', 'MarkerSize', 3.2, 'MarkerFaceColor', 'w', ...
            'MarkerEdgeColor', cols{j}, 'LineWidth', 0.8, 'HandleVisibility', 'off');
    end
    xlim(ax, [-105 105]); xticks(ax, -100:50:100); ylim(ax, [-12 12]);
    xlabel(ax, 'Duty command u (%)');
    panelTitle(ax, P, freqLabel(freqs(i)), '');
    if i == 1, ylabel(ax, 'Delivered minus commanded (% of 12 V)'); legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8); end
end
title(tl, 'Mean voltage the bridge delivers, against the command', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', P.ink);
subtitle(tl, 'from mean speed and current of each step; filled = motor turning, open = stalled; zero at +-100 % by construction', ...
    'FontSize', 8, 'Color', P.ink2);
file = saveFig(fig, figDir, 'cmp_bridge_error');
end

function [file, T] = figCmpDeadband(SM, LAP, P, figDir)
% Dead band of the two modes. Top: the slow +-35 % ramps of Exp 3 at 20 kHz, speed
% against the command (51 ms mean), with the duty where the motor stops and starts
% in each cycle. Bottom: current at low duty at 20 kHz, and speed at low duty at 200 Hz.
X = {SM, LAP}; nm = ["SM", "LAP"]; cols = {P.blue, P.orange};
fig = newFig('LAP vs SM dead band', 17, 14);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
win = [16 21; 11 16];                      % ramp up (-35 -> +35 %), ramp down (+35 -> -35 %)
names = {'Ramp up at 20 kHz: -35 to +35 %', 'Ramp down at 20 kHz: +35 to -35 %'};
T = table();
for p = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    dirn = 3 - 2 * p;                      % +1 ramp up, -1 ramp down
    note = strings(1, 2);
    for j = 1:2
        runs = X{j}.exp3Runs; W = []; d = [];
        stopD = NaN(1, numel(runs)); startD = NaN(1, numel(runs));
        for k = 1:numel(runs)
            r = runs{k};
            idx = find(r.t >= win(p, 1) - 1e-9 & r.t < win(p, 2) - 1e-9);
            ws = movmean(r.w, 51); ws = ws(idx); d = r.duty(idx);
            W(:, k) = ws; %#ok<AGROW>
            plot(ax, d, ws, '-', 'Color', [cols{j} 0.3], 'LineWidth', 0.5, 'HandleVisibility', 'off');
            still = movmax(abs(ws), [0 99]) < 2;            % stopped for the next 100 ms
            i0 = find(still, 1);
            if ~isempty(i0)
                stopD(k) = d(i0);
                go = movmin(dirn * ws, [0 99]) > 3; go(1:i0) = false;   % turning the new way for 100 ms
                i1 = find(go, 1);
                if ~isempty(i1), startD(k) = d(i1); end
            end
            row.mode = nm(j); row.ramp = string(names{p}); row.cycle = k;
            row.stopDuty = stopD(k); row.startDuty = startD(k);
            T = [T; struct2table(row)]; %#ok<AGROW>
        end
        plot(ax, d, mean(W, 2), '-', 'Color', cols{j}, 'LineWidth', 1.4, 'DisplayName', char(nm(j)));
        if all(isnan(startD))
            note(j) = sprintf('%s: stops %+.0f %%, no restart', nm(j), mean(stopD, 'omitnan'));
        else
            note(j) = sprintf('%s: stops %+.0f %%, restarts %+.0f %%', nm(j), mean(stopD, 'omitnan'), mean(startD, 'omitnan'));
        end
    end
    xlim(ax, [-37 37]); xticks(ax, -30:10:30); xlabel(ax, 'Duty command u (%)');
    if p == 2, set(ax, 'XDir', 'reverse'); end
    panelTitle(ax, P, names{p}, 'time runs left to right; thin lines are the 3 cycles');
    yl = ylim(ax);
    text(ax, -6 * (p == 1), 0.06 * diff(yl), note, 'FontSize', 7.5, 'Color', P.ink2, ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom');
    if p == 1, ylabel(ax, 'Speed (rad/s)'); legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8); end
end

ax = nexttile(tl); styleAxes(ax, P);
for j = 1:2
    g = sortrows(X{j}.exp2(X{j}.exp2.freq == 20000 & abs(X{j}.exp2.duty) <= 40, :), 'duty');
    mv = abs(g.speed) > 5;
    errorbar(ax, g.duty, g.currentLocal, g.currentLocal_cycSD, 'LineStyle', 'none', 'Color', cols{j}, 'CapSize', 2, 'HandleVisibility', 'off');
    plot(ax, g.duty, g.currentLocal, '-', 'Color', cols{j}, 'LineWidth', 1.1, 'HandleVisibility', 'off');
    plot(ax, g.duty(~mv), g.currentLocal(~mv), 'o', 'MarkerSize', 3.6, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', cols{j}, ...
        'LineWidth', 0.9, 'DisplayName', char(nm(j) + ", stalled"));
    plot(ax, g.duty(mv), g.currentLocal(mv), 'o', 'MarkerSize', 4, 'MarkerFaceColor', cols{j}, 'MarkerEdgeColor', 'w', ...
        'DisplayName', char(nm(j) + ", turning"));
end
xlim(ax, [-43 43]); xticks(ax, -40:10:40); xlabel(ax, 'Duty command u (%)'); ylabel(ax, 'Current (A)');
legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, 'Current at low duty, 20 kHz', 'duty steps of Exp 2, mean of 3 cycles');

ax = nexttile(tl); styleAxes(ax, P);
for j = 1:2
    g = sortrows(X{j}.exp2(X{j}.exp2.freq == 200 & abs(X{j}.exp2.duty) <= 40, :), 'duty');
    errorbar(ax, g.duty, g.speed, g.speed_cycSD, 'LineStyle', 'none', 'Color', cols{j}, 'CapSize', 2, 'HandleVisibility', 'off');
    plot(ax, g.duty, g.speed, '-o', 'Color', cols{j}, 'LineWidth', 1.1, 'MarkerSize', 4, 'MarkerFaceColor', cols{j}, ...
        'MarkerEdgeColor', 'w', 'DisplayName', char(nm(j)));
end
xlim(ax, [-43 43]); xticks(ax, -40:10:40); xlabel(ax, 'Duty command u (%)'); ylabel(ax, 'Settled speed (rad/s)');
legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, 'Speed at low duty, 200 Hz', 'duty steps of Exp 2, mean of 3 cycles');
file = saveFig(fig, figDir, 'cmp_deadband');
end

function file = figCmpFreq(ser, C, model, P, figDir)
fig = newFig('LAP vs SM frequency sweep', 17, 17);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ff = logspace(log10(5), log10(20000), 400)';

names = {'speed', 'speed_cycSD', 'Speed (rad/s)', 'Mean speed at u = +50 %'; ...
         'current', 'current_cycSD', 'Current (A)', 'Mean current at u = +50 %'};
for p = 1:2
    ax = nexttile(tl); styleAxes(ax, P);
    for s = ser(1:2)
        errorbar(ax, s.g.freq, s.g.(names{p, 1}), s.g.(names{p, 2}), 'LineStyle', 'none', 'Color', s.color, ...
            'CapSize', 2, 'HandleVisibility', 'off');
        plot(ax, s.g.freq, s.g.(names{p, 1}), '-o', 'Color', s.color, 'LineWidth', 1.2, 'MarkerSize', 3.5, ...
            'MarkerFaceColor', s.color, 'MarkerEdgeColor', 'w', 'DisplayName', strtok(s.name, ','));
    end
    decadeAxis(ax); ylabel(ax, names{p, 3});
    panelTitle(ax, P, names{p, 4}, 'mean of 3 cycles, bars = SD across cycles');
    if p == 1, legend(ax, 'Location', 'northeast', 'Box', 'off', 'FontSize', 8); end
end

ax = nexttile(tl); styleAxes(ax, P);
for s = ser
    if ~isempty(s.g4)
        plot(ax, s.g4.freq, s.g4.speedA1, s.style, 'Color', [s.color 0.45], 'LineWidth', 0.8, 'HandleVisibility', 'off');
    end
    rippleSeries(ax, s.g, 'speedA1', 'speedFloor', s.color, s.style, s.name, s.open);
end
ref = ser(1).g; a50 = ref.speedA1(ref.freq == 50); a240 = ref.speedA1(ref.freq == 240);
plot(ax, [15 150], 0.5 * a50 * 50 ./ [15 150], ':', 'Color', P.muted, 'LineWidth', 1, 'HandleVisibility', 'off');
text(ax, 150, 0.42 * a50 * 50 / 150, '-20 dB/decade', 'FontSize', 7, 'Color', P.ink2, ...
    'VerticalAlignment', 'top', 'HorizontalAlignment', 'right');
plot(ax, [150 1000], 3 * a240 * (240 ./ [150 1000]) .^ 2, ':', 'Color', P.muted, 'LineWidth', 1, 'HandleVisibility', 'off');
text(ax, 470, 3 * a240 * (240 / 400) ^ 2, '-40 dB/decade', 'FontSize', 7, 'Color', P.ink2, ...
    'VerticalAlignment', 'middle', 'HorizontalAlignment', 'left');
set(ax, 'YScale', 'log', 'YLim', [0.05 400], 'YTick', 10 .^ (-1:2)); decadeAxis(ax); ylabel(ax, 'Speed ripple amplitude (rad/s)');
xlabel(ax, 'PWM frequency');
legend(ax, 'Location', 'southwest', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, 'Speed ripple at the PWM frequency', ...
    sprintf('SM: %.0f dB/dec at 25-90 Hz, %.0f dB/dec at 150-440 Hz', C.speedSlopeLow, C.speedSlopeHigh));

ax = nexttile(tl); styleAxes(ax, P);
for s = ser
    v = s.V1 * ones(size(ff));
    k = ff >= 60;
    plot(ax, ff(k), model(C.fe, 0, ff(k), v(k)), ':', 'Color', s.color, 'LineWidth', 1, 'HandleVisibility', 'off');
    plot(ax, ff(k), model(C.fe, C.Tb, ff(k), v(k)), '-', 'Color', [s.color 0.5], 'LineWidth', 0.7, 'HandleVisibility', 'off');
    if ~isempty(s.g4)
        plot(ax, s.g4.freq, s.g4.currentA1, s.style, 'Color', [s.color 0.45], 'LineWidth', 0.8, 'HandleVisibility', 'off');
    end
    rippleSeries(ax, s.g, 'currentA1', 'currentFloor', s.color, 'none', s.name, s.open);
end
plot(ax, NaN, NaN, ':', 'Color', P.ink2, 'LineWidth', 1, 'DisplayName', 'model: in the motor');
plot(ax, NaN, NaN, '-', 'Color', P.muted, 'LineWidth', 0.7, 'DisplayName', 'model: as reported');
set(ax, 'YScale', 'log', 'YLim', [2e-4 20], 'YTick', 10 .^ (-3:1)); decadeAxis(ax); ylabel(ax, 'Current ripple amplitude (A)');
xlabel(ax, 'PWM frequency');
legend(ax, 'Location', 'southwest', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, 'Current ripple at the PWM frequency', ...
    sprintf('model: %.0f Hz corner, %.2f ms averaging window', C.fe, 1000 * C.Tb));
file = saveFig(fig, figDir, 'cmp_freq_sweep_log');
end

function file = figCmpDuty(SM, LAP, P, figDir)
fig = newFig('LAP vs SM duty sweep', 17, 12);
tl = tiledlayout(fig, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
freqs = [200 2000 20000];
X = {SM, LAP}; cols = {P.blue, P.orange}; nm = {'SM', 'LAP'};
for p = 1:2
    for i = 1:3
        ax = nexttile(tl); styleAxes(ax, P);
        for j = 1:2
            g = sortrows(X{j}.exp2(X{j}.exp2.freq == freqs(i), :), 'duty');
            if isempty(g), continue; end
            if p == 1
                y = g.speed; e = g.speed_cycSD;
            else
                y = g.currentLocal; e = g.currentLocal_cycSD;
            end
            errorbar(ax, g.duty, y, e, 'LineStyle', 'none', 'Color', cols{j}, 'CapSize', 2, 'HandleVisibility', 'off');
            plot(ax, g.duty, y, '-o', 'Color', cols{j}, 'LineWidth', 1.1, 'MarkerSize', 3, ...
                'MarkerFaceColor', cols{j}, 'MarkerEdgeColor', 'w', 'DisplayName', nm{j});
        end
        xlim(ax, [-105 105]); xticks(ax, -100:50:100);
        if p == 1
            panelTitle(ax, P, freqLabel(freqs(i)), ''); ylim(ax, [-230 230]);
            if i == 1, ylabel(ax, 'Settled speed (rad/s)'); legend(ax, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8); end
        else
            ylim(ax, [-2 2]); xlabel(ax, 'Duty command u (%)');
            if i == 1, ylabel(ax, 'Settled current (A)'); end
        end
    end
end
title(tl, 'Duty sweep, SM and LAP: speed (top) and current (bottom)', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', P.ink);
subtitle(tl, 'mean of 3 cycles; current zero from the driver-off gap after each step', 'FontSize', 8, 'Color', P.ink2);
file = saveFig(fig, figDir, 'cmp_duty_sweep');
end

function file = figCmpDyn(SM, LAP, P, figDir)
fig = newFig('LAP vs SM dynamic', 17, 11);
tl = tiledlayout(fig, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
t0 = [2 5 8]; names = {'Start: 0 to +60 %', 'Reversal: +60 to -60 %', 'Brake: -60 to 0 %'};
X = {SM, LAP}; cols = {P.blue, P.orange}; nm = {'SM', 'LAP'};
for p = 1:2
    for i = 1:3
        ax = nexttile(tl); styleAxes(ax, P);
        for j = 1:2
            runs = X{j}.exp3Runs;
            if isempty(runs), continue; end
            Y = [];
            for k = 1:numel(runs)
                r = runs{k};
                idx = find(r.t >= t0(i) - 0.01 - 1e-9, 1) + (0:100);
                if p == 1, Y(:, k) = r.w(idx); else, Y(:, k) = r.I(idx); end %#ok<AGROW>
            end
            plot(ax, (-10:90)', mean(Y, 2), '-', 'Color', cols{j}, 'LineWidth', 1.2, 'DisplayName', nm{j});
        end
        xlim(ax, [-10 90]); xline(ax, 0, ':', 'Color', P.muted, 'HandleVisibility', 'off');
        if p == 1
            panelTitle(ax, P, names{i}, '');
            if i == 1, ylabel(ax, 'Speed (rad/s)'); legend(ax, 'Location', 'southeast', 'Box', 'off', 'FontSize', 8); end
        else
            xlabel(ax, 'Time after the command (ms)');
            if i == 1, ylabel(ax, 'Current (A)'); end
        end
    end
end
title(tl, 'Dynamic test at 20 kHz, SM and LAP', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', P.ink);
subtitle(tl, 'mean of 3 cycles, raw 1 ms samples; the current reading is averaged over about 3 ms', 'FontSize', 8, 'Color', P.ink2);
file = saveFig(fig, figDir, 'cmp_dynamic');
end

function file = figCmpSpectra(dataDir, P, figDir)
% Amplitude spectrum (FFT) of the speed over the settled 1 s window at u = +50 %,
% at four PWM frequencies, both modes. Hann window, mean of the cycles.
calFiles = dir(fullfile(dataDir, '*.mat'));
cal = current_calibration(min([calFiles.datenum]));
freqs = [50 200 1140 20000];
tags = {'SM', 'LAP'}; cols = {P.blue, P.orange};
N = 1000; fs = 1000;
w = 0.5 - 0.5 * cos(2 * pi * (0:N - 1)' / N);
fb = (0:N / 2)' * fs / N;
A = zeros(numel(fb), numel(freqs), 2); n = zeros(numel(freqs), 2); speed = zeros(numel(freqs), 2);
for j = 1:2
    files = listFiles(dataDir, [tags{j} '_Exp1_FreqSweep_*.mat']);
    for k = 1:numel(files)
        r = readRun(fullfile(dataDir, files{k}), cal, j == 2);
        for i = 1:numel(freqs)
            idx = find(r.steady & r.valid & abs(r.duty - 50) < 1 & abs(r.freq - freqs(i)) < 0.5);
            if numel(idx) < N, continue; end
            x = r.w(idx(1:N));
            X = 2 * abs(fft((x - mean(x)) .* w)) / sum(w);
            A(:, i, j) = A(:, i, j) + X(1:N / 2 + 1);
            speed(i, j) = speed(i, j) + mean(x);
            n(i, j) = n(i, j) + 1;
        end
    end
end
fig = newFig('LAP vs SM speed spectra', 17, 13);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
for i = 1:numel(freqs)
    ax = nexttile(tl); styleAxes(ax, P);
    for j = 1:2
        if n(i, j) == 0, continue; end
        plot(ax, fb(2:end), A(2:end, i, j) / n(i, j), '-', 'Color', cols{j}, 'LineWidth', 0.8, ...
            'DisplayName', sprintf('%s (%.0f rad/s)', tags{j}, speed(i, j) / n(i, j)));
    end
    fa = abs(freqs(i) - fs * round(freqs(i) / fs));
    if freqs(i) < fs / 2
        note = sprintf('PWM line at %g Hz', fa);
    elseif fa >= 2
        note = sprintf('PWM line aliased to %g Hz', fa);
    else
        note = 'PWM locked to the sampling: no line';
    end
    if fa >= 2, xline(ax, fa, ':', 'Color', P.muted, 'LineWidth', 1, 'HandleVisibility', 'off'); end
    set(ax, 'XScale', 'log', 'YScale', 'log', 'XLim', [1 500], 'YLim', [2e-3 200], 'XTick', [1 10 100 500], ...
        'YTick', 10 .^ (-2:2));
    panelTitle(ax, P, ['PWM ' freqLabel(freqs(i))], note);
    legend(ax, 'Location', 'southwest', 'Box', 'off', 'FontSize', 7.5);
    if i > 2, xlabel(ax, 'Frequency in the speed signal (Hz)'); end
    if mod(i, 2) == 1, ylabel(ax, 'Speed amplitude (rad/s)'); end
end
title(tl, 'Speed spectrum (FFT) at u = +50 %, SM and LAP', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', P.ink);
subtitle(tl, 'settled 1 s window, 1 kHz samples, Hann window, mean of 3 cycles', 'FontSize', 8, 'Color', P.ink2);
file = saveFig(fig, figDir, 'cmp_speed_spectra');
end

function rippleSeries(ax, g, var, floorVar, color, style, name, openFace)
% Ripple amplitude against PWM frequency. Large markers: the unbroken run of points,
% from the lowest frequency up, that clear 3x the floor. Small dots: the rest.
if nargin < 8, openFace = false; end
seen = cumprod(double(g.(var) > 3 * g.(floorVar))) == 1;
if ~strcmp(style, 'none')
    plot(ax, g.freq(seen), g.(var)(seen), style, 'Color', color, 'LineWidth', 1.1, 'HandleVisibility', 'off');
end
face = color; if openFace, face = [1 1 1]; end
plot(ax, g.freq(seen), g.(var)(seen), 'o', 'MarkerSize', 4, 'MarkerFaceColor', face, 'MarkerEdgeColor', color, ...
    'LineWidth', 0.9, 'DisplayName', name);
low = ~seen & ~isnan(g.(var)) & g.(var) > 0;
plot(ax, g.freq(low), g.(var)(low), '.', 'Color', color, 'MarkerSize', 5, 'HandleVisibility', 'off');
end

function y = sincn(x)
y = ones(size(x));
k = x ~= 0;
y(k) = sin(pi * x(k)) ./ (pi * x(k));
end

function decadeAxis(ax)
set(ax, 'XScale', 'log', 'XLim', [4 26000], 'XTick', [10 100 1000 10000], ...
    'XTickLabel', {'10 Hz', '100 Hz', '1 kHz', '10 kHz'}, 'XMinorTick', 'on', 'XTickLabelRotation', 0);
end

%% Style (same as report_figures)
function c = hex(s)
c = sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
end

function P = palette()
P.ink    = hex('#0b0b0b');
P.ink2   = hex('#52514e');
P.muted  = hex('#898781');
P.grid   = hex('#e1e0d9');
P.blue   = hex('#2a78d6');
P.orange = hex('#eb6834');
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

function s = freqLabel(f)
if f >= 1000, s = sprintf('%g kHz', f / 1000); else, s = sprintf('%g Hz', f); end
end

function file = saveFig(fig, figDir, name)
file = fullfile(figDir, [name '.png']);
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);
end

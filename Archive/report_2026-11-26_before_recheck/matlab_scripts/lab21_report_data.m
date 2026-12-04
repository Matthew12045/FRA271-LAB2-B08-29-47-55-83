function R = lab21_report_data(figDir)
%LAB21_REPORT_DATA  Figures and numbers of the Lab 2.1 report, in one run.
%
%   R = lab21_report_data() writes the report figure set to
%   ../Figures/lab21_report (requirement_figures; the step tables of both
%   rounds come from round2_figures in Figures/round2/noload_bipolar) and lab21_results.json next to
%   them. The report builder (report generation scripts/build_lab21_report.py)
%   takes every measured number it prints from that file, so the text
%   cannot drift away from the figures.
%
%   Conventions fixed on 23 Nov 2026:
%   - only round 2 is used (21 Nov, ../Data/Round2), by the user's decision. The one exception is the
%     stall set of 18 Nov, the only stall recording there is; its currents are converted with the
%     calibration of 19 Nov (current_calibration(when))
%   - stall set: zero from the extrapolation to 0 % duty (stall_runs)
%   - supply 12 V, torque arm 107.5 mm, digital scale read in grams
%
%   Run it in a MATLAB session of its own:
%       matlab -batch "cd Scripts; lab21_report_data"

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(figDir), figDir = fullfile(here, '..', 'Figures', 'lab21_report'); end
vBus = 12;

req = requirement_figures(figDir);
res = req.results;
r2  = round2_figures();                      % Figures/round2/noload_bipolar and Figures/mixed/round_comparison
D   = r2.tables;

% ---------------------------------------------------------------- calibration
calS = current_calibration(datetime(2026, 11, 18));        % the line the stall set of 18 Nov is converted with
cal2 = current_calibration(datetime(2026, 11, 22));
R.calibration.round2 = struct('countsPerA', cal2.perA, 'adc0', cal2.adc0, 'date', '21 Nov 2026', ...
    'fitSlope', res.conditioning.slope, 'fitOffset', res.conditioning.offset, 'R2', res.conditioning.R2, 'rmsmA', res.conditioning.rmsmA, ...
    'mVperA', cal2.perA * 3300 / 4095);                    % at the 3.3 V, 12-bit ADC
R.calibration.stall = struct('countsPerA', calS.perA, 'adc0', calS.adc0, 'date', '19 Nov 2026', 'mVperA', calS.perA * 3300 / 4095);
c21 = readtable(fullfile(here, '..', 'Figures', 'round2', 'current_calibration', 'adc_calibration_round2.csv'));
R.calibration.nov21 = struct('currents', c21.ammeterA', 'adc', c21.adcMean', 'sdCounts', mean(c21.adcSD), 'sdmA', 1000 * mean(c21.adcSD) / cal2.perA, ...
    'maxResidualmA', 1000 * max(abs(c21.residualA)), 'zero', c21.adcMean(1));

% ---------------------------------------------------------------- motor model (round 2)
S2 = D.nl2; S2.duty = abs(round(S2.duty)); S2.speed = abs(S2.speed);
G2 = medians(S2);
R.model.round2 = motorModel(G2, vBus);
R.model.figure = struct('R', res.model.R, 'Kb', res.model.Kb, 'R2', res.model.R2, 'nStalled', res.model.nStalled, 'nTurning', res.model.nTurning);

% no-load points per duty, pooled over PWM frequency (median and range across frequencies)
R.noload.round2 = dutyTable(G2);
fq = unique(G2.freqHz)';
R.noload.byFreq100 = struct('freqHz', fq, 'speed2', arrayfun(@(f) pick(G2, f, 100, 'speed'), fq), 'current2', arrayfun(@(f) pick(G2, f, 100, 'current'), fq));
R.noload.byFreq50 = struct('freqHz', fq, 'speed2', arrayfun(@(f) pick(G2, f, 50, 'speed'), fq));
R.noload.line2 = speedLine(G2);
R.noload.start2 = startDuty(G2);
R.noload.runsPerPoint = median(G2.n);
% spread of the 100 % duty step (no switching) over the recording of round 2, in recording order
f100 = sortrows(S2(S2.duty == 100, :), 'saved');
R.noload.spread100 = struct('minSpeed', min(f100.speed), 'maxSpeed', max(f100.speed), 'firstSpeed', f100.speed(1), 'lastSpeed', f100.speed(end), ...
    'hours', hours(f100.saved(end) - f100.saved(1)), 'n', height(f100));

% ---------------------------------------------------------------- stall and torque constant
[T, info] = stall_runs();
R.stall.zeroCount = info.zeroCount; R.stall.zeroSE = info.zeroSE; R.stall.zeroSEA = info.zeroSEA;
R.stall.zeroByFreq = struct('freqHz', info.zeroByFreq.freqHz', 'zeroCount', info.zeroByFreq.zeroCount');
R.stall.namedZeroCount = info.oldZeroCount; R.stall.namedZeroShiftA = (info.oldZeroCount - info.zeroCount) / info.countsPerA;
R.stall.relabelled = cellstr(info.relabelledFiles)';
R.stall.nFiles = height(T); R.stall.armMm = 1000 * info.armM;
SG = res.stall.groups;
R.stall.R = res.stall.R;
duties = unique(SG.duty)';
R.stall.byDuty = struct('duty', duties, ...
    'torque',  arrayfun(@(d) mean(T.torque(T.duty == d)), duties),  'torqueSD',  arrayfun(@(d) std(T.torque(T.duty == d)), duties), ...
    'grams',   arrayfun(@(d) mean(T.grams(T.duty == d)), duties), ...
    'current', arrayfun(@(d) mean(T.current(T.duty == d)), duties), 'currentSD', arrayfun(@(d) std(T.current(T.duty == d)), duties), ...
    'n',       arrayfun(@(d) nnz(T.duty == d), duties));
fr = unique(T.freqHz)';
R.stall.at100 = struct('freqHz', fr, 'grams', arrayfun(@(f) mean(T.grams(T.duty == 100 & T.freqHz == f)), fr), ...
    'torque', arrayfun(@(f) mean(T.torque(T.duty == 100 & T.freqHz == f)), fr), 'current', arrayfun(@(f) mean(T.current(T.duty == 100 & T.freqHz == f)), fr));
R.stall.lowDutyGrams = struct('freqHz', fr, 'g10', arrayfun(@(f) mean(T.grams(T.duty == 10 & T.freqHz == f)), fr), ...
    'g20', arrayfun(@(f) mean(T.grams(T.duty == 20 & T.freqHz == f)), fr), 'i10', arrayfun(@(f) mean(T.current(T.duty == 10 & T.freqHz == f)), fr), ...
    'i20', arrayfun(@(f) mean(T.current(T.duty == 20 & T.freqHz == f)), fr));
h100 = T(T.duty == 100, :);
R.stall.decay100 = mean(h100.firstI - h100.lastI);      % fall of the current inside a 5 s record at 100 % duty (A)
R.kt = struct('Kt', res.kt.Kt, 'ci', res.kt.ci, 'tau0', res.kt.tau0, 'R2', res.kt.R2, 'n', res.kt.n, ...
    'freqHz', res.kt.byFrequency.freqHz', 'byFreq', res.kt.byFrequency.Kt', 'byFreqCI', res.kt.byFrequency.ci95');
R.kt.ratio100 = mean(h100.torque) / mean(h100.current);

% ---------------------------------------------------------------- characteristic curves and optimum at 12 V
R.curve.round2 = res.curves.round2; R.curve.pMax = res.curves.pMax;
R.speedTorque = res.speedTorque;            % end points of the lines of F06 (rows: PWM frequency, columns: duty)
R.wave = res.wave;                          % the stretch drawn in F12 (5 Hz PWM, command +50 %)
R.optimum = table2struct(res.optimum.table);
R.optimumConstantFriction = res.optimum.constantFriction;
eg = res.efficiency.groups;
R.efficiency.best = struct('eta', 100 * res.efficiency.best.etaMax(1), 'duty', res.efficiency.best.duty(1), 'freqHz', res.efficiency.best.freqHz(1));
ef = unique(eg.freqHz)'; ed = [30 50 70 100];
R.efficiency.freqHz = ef; R.efficiency.duty = ed;
R.efficiency.eta = arrayfun(@(k) 100 * eg.etaMax(eg.freqHz == ef(ceil(k / numel(ed))) & eg.duty == ed(mod(k - 1, numel(ed)) + 1)), 1:numel(ef) * numel(ed));
R.efficiency.byDuty = struct('duty', unique(eg.duty)', 'etaMean', arrayfun(@(d) 100 * mean(eg.etaMax(eg.duty == d), 'omitnan'), unique(eg.duty)'), ...
    'etaMin', arrayfun(@(d) 100 * min(eg.etaMax(eg.duty == d)), unique(eg.duty)'), 'etaMax', arrayfun(@(d) 100 * max(eg.etaMax(eg.duty == d)), unique(eg.duty)'));

% ---------------------------------------------------------------- PWM frequency and drive modes (bipolar sweeps)
M = r2.modes;
sets = ["SM round 2", "LAP round 2"]; keys = {'sm2', 'lap2'};
for k = 1:2
    m = M(M.set == sets(k), :);
    R.modes.(keys{k}) = table2struct(removevars(m, 'set'), 'ToScalar', true);
end
R.dataSets = res.dataSets;                  % no-load steps against the bipolar sweep (F20)
R.repeat = struct('sets', {{'SM round 2', 'LAP round 2'}}, ...
    'speedSD', [cycleSD(D.bp2, 'speed') cycleSD(D.lap2, 'speed')], ...
    'currentSD', [cycleSD(D.bp2, 'current') cycleSD(D.lap2, 'current')], ...
    'cycles', [max(D.bp2.cycle) max(D.lap2.cycle)]);

% ---------------------------------------------------------------- electrical and mechanical time constants (round 2)
% Current ripple at the PWM frequency in the locked anti-phase PWM-frequency sweep of 21 Nov: one R-L pole times
% the averaging window of the board's current reading (same model as analyze_lap_sm, fitted to round 2 alone).
lap = analyze_lap_sm('LAP', data_session_dir('LAP_SM_Compare_Reverse', '2026-11-21', 2), fullfile(tempdir, 'lab21_lap_round2'));
close all
g = lap.exp1(lap.exp1.freq >= 90 & lap.exp1.freq <= 8000 & lap.exp1.currentA1 > 3 * lap.exp1.currentFloor, :);
V1 = 4 * vBus / pi * ones(height(g), 1); V1(abs(g.duty) == 50) = 4 * vBus / pi * sin(pi * 0.75);      % fundamental of the bridge voltage
Rm = R.model.round2.R;
sincn = @(x) sin(pi * x) ./ (pi * x);
best = inf;
for fe = 60:1:250
    for Tb = (2.4:0.01:3.8) * 1e-3
        e = sqrt(mean((log(g.currentA1) - log((V1 / Rm) ./ sqrt(1 + (g.freq / fe) .^ 2) .* abs(sincn(g.freq * Tb)))) .^ 2));
        if e < best, best = e; feB = fe; TbB = Tb; end
    end
end
R.electrical = struct('cornerHz', feB, 'tauMs', 1000 / (2 * pi * feB), 'LmH', 1000 * Rm / (2 * pi * feB), 'windowMs', 1000 * TbB, ...
    'fitErrPct', 100 * (exp(best) - 1), 'n', height(g));
% Mechanical corner: height of the PWM line in the speed spectrum against PWM frequency (sign-magnitude, 5 to 200 Hz),
% one mechanical pole times the electrical pole found above.
Ln = res.fft.lines; k = Ln.pwm <= 200 & ~isnan(Ln.pwmLine);
best = inf;
for fm = 2:0.1:40
    shape = 1 ./ sqrt(1 + (Ln.pwm(k) / fm) .^ 2) ./ sqrt(1 + (Ln.pwm(k) / feB) .^ 2);
    c0 = exp(mean(log(Ln.pwmLine(k)) - log(shape)));
    e = sqrt(mean((log(Ln.pwmLine(k)) - log(c0 * shape)) .^ 2));
    if e < best, best = e; fmB = fm; end
end
R.mechanical = struct('cornerHz', fmB, 'tauMs', 1000 / (2 * pi * fmB), 'fitErrPct', 100 * (exp(best) - 1), 'n', nnz(k));

% ---------------------------------------------------------------- FFT and filter
L = res.fft.lines;
R.fft.sm = table2struct(L, 'ToScalar', true);
R.fft.lap = table2struct(res.fft.lap, 'ToScalar', true);
R.fft.slopeDb = res.fft.slopeDb;            % PWM line against PWM frequency, 10 to 100 Hz (dB/decade)
R.filter = struct('dB50', res.filter.dB50, 'dB100', res.filter.dB100, 'delayMs', res.filter.delayMs, 'shaftHz', res.filter.shaftHz, ...
    'rawSD', res.filterEffect.rawSD, 'filteredSD', res.filterEffect.filteredSD);
R.filter.lineRaw = res.filterEffect.lineRaw; R.filter.line300 = res.filterEffect.line300;      % lines of the raw spectrum at 100 Hz PWM
R.filter.modelRms = res.filterEffect.modelRms; R.filter.modelMax = res.filterEffect.modelMax;    % model's Filtered speed against the designed filter (rad/s)
[b, a] = butter(2, 10 / 500);
R.filter.b = b; R.filter.a = a;

% ---------------------------------------------------------------- encoder scale
r = read_noload_run(fullfile(data_session_dir('Noload_Reverse', '2026-11-21', 2), 'Noload_1000Hz_steps-5to-100_1.mat'));
v = unique(abs(r.speed(r.speed ~= 0)));
R.encoder.stepRadS = min(diff(v)); R.encoder.cpr = 2 * pi / (R.encoder.stepRadS * 1e-3);

% ---------------------------------------------------------------- circuit of the analogue filter, for the appendix
try
    mdl = 'lowpass_10Hz_sallen_key';
    load_system(fullfile(here, [mdl '.slx']));
    print(['-s' mdl], '-dpng', '-r200', fullfile(figDir, 'App_sallen_key_model.png'));
    close_system(mdl, 0);
catch err
    warning('lab21:model', 'Sallen-Key model not printed: %s', err.message);
end

R.generated = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
fid = fopen(fullfile(figDir, 'lab21_results.json'), 'w');
fwrite(fid, jsonencode(R, 'PrettyPrint', true)); fclose(fid);
fprintf('lab21_results.json written to %s\n', figDir);
end

% ====================================================================== helpers

function G = medians(S)
[grp, freqHz, duty] = findgroups(S.freqHz, S.duty);
G = table(freqHz, duty);
G.n       = splitapply(@numel, S.speed, grp);
G.speed   = splitapply(@median, S.speed, grp);
G.speedSD = splitapply(@std, S.speed, grp);
G.current = splitapply(@median, S.current, grp);
G.currentSD = splitapply(@std, S.current, grp);
end

function m = motorModel(G, vBus)
% Same rule as figModel of requirement_figures: R from the steps where the rotor stands still,
% Kb from the steps where it turns.
stalled = G.speed < 0.3 & G.freqHz >= 500 & G.duty <= 20;
turning = G.speed > 15;
V = G.duty / 100 * vBus;
m.R = (V(stalled)' * V(stalled)) / (V(stalled)' * G.current(stalled));
E = V - m.R * G.current;
m.Kb = (G.speed(turning)' * E(turning)) / (G.speed(turning)' * G.speed(turning));
m.R2 = 1 - sum((E(turning) - m.Kb * G.speed(turning)) .^ 2) / sum((E(turning) - mean(E(turning))) .^ 2);
m.nStalled = nnz(stalled); m.nTurning = nnz(turning);
m.Rmin = min(V(stalled) ./ G.current(stalled)); m.Rmax = max(V(stalled) ./ G.current(stalled));
m.stallCurrent12V = vBus / m.R;
end

function t = dutyTable(G)
d = unique(G.duty)';
t.duty = d;
t.speed = arrayfun(@(x) median(G.speed(G.duty == x)), d);
t.speedMin = arrayfun(@(x) min(G.speed(G.duty == x)), d);
t.speedMax = arrayfun(@(x) max(G.speed(G.duty == x)), d);
t.current = arrayfun(@(x) median(G.current(G.duty == x)), d);
t.currentMin = arrayfun(@(x) min(G.current(G.duty == x)), d);
t.currentMax = arrayfun(@(x) max(G.current(G.duty == x)), d);
t.speedSD = arrayfun(@(x) mean(G.speedSD(G.duty == x)), d);       % mean SD between the runs of one frequency
t.nFreq = arrayfun(@(x) nnz(G.duty == x), d);
end

function v = pick(G, f, d, name)
k = G.freqHz == f & G.duty == d;
if any(k), v = G.(name)(find(k, 1)); else, v = NaN; end
end

function s = speedLine(G)
% Straight line through the median speed of 30 to 100 % duty, all PWM frequencies pooled.
t = dutyTable(G);
k = t.duty >= 30;
p = polyfit(t.duty(k), t.speed(k), 1);
s.slope = p(1); s.zeroDuty = -p(2) / p(1);
s.maxResidual = max(abs(polyval(p, t.duty(k)) - t.speed(k)));
end

function s = startDuty(G)
% Smallest duty at which the motor turns (median speed above 5 rad/s), per PWM frequency.
f = unique(G.freqHz)';
s.freqHz = f;
s.duty = arrayfun(@(x) min([G.duty(G.freqHz == x & G.speed > 5); NaN]), f);
end

function v = cycleSD(T, name)
% SD between the cycles of one frequency and duty, mean over the steps of |duty| >= 30 %.
T = T(abs(T.duty) >= 30, :);
[grp] = findgroups(T.freqHz, T.duty);
v = mean(splitapply(@std, T.(name), grp), 'omitnan');
end

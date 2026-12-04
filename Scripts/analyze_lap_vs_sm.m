function out = analyze_lap_vs_sm(dataDir, figDir)
%ANALYZE_LAP_VS_SM  Full quantitative comparison of Sign-Magnitude (SM) vs
%Locked Anti-Phase (LAP) PWM across Experiments 1-4 (n = 3 repeats each).
%
%   out = analyze_lap_vs_sm() reads all 43 matched recordings in
%   ../Data/Round1/2026-11-20_LAP_SM_Compare (20 SM + 23 LAP, ignoring discarded_* subfolders),
%   runs a complete data-quality and Hall-core offset audit, computes all
%   Exp 1-4 metrics (Mean +/- SD, n = 3), writes 5 summary CSVs plus an
%   audit CSV, and exports 4 publication-grade 300 dpi figures to
%   ../Figures/round1/lap_sm_compare/.
%
%   Outputs in struct `out`:
%     .audit      - 43-file data quality & WCS1700 Hall-core offset table
%     .exp1       - Exp 1 table, coherent FFT table, and headline metrics
%     .exp2       - Exp 2 table and deadband / linearity / dead-time metrics
%     .exp3       - Exp 3 per-run & summary dynamics metrics
%     .exp4       - Exp 4 1-Hz (5..120 Hz) summary table & transition Hz
%     .table41    - Master comparison table (Table 4.1)
%     .files      - Paths of generated figures and CSV files

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir)
    dataDir = data_session_dir('LAP_SM_Compare', '2026-11-20');
end
if nargin < 2 || isempty(figDir)
    figDir = fullfile(here, '..', 'Figures', 'round1', 'lap_sm_compare');
end
if ~exist(figDir, 'dir')
    mkdir(figDir);
end

cal = current_calibration();
cfg.fs      = 1000.0;        % Hz, host serial sample rate
cfg.fsAdc   = 32542.11;      % Hz, STM32 ADC DMA sample rate
cfg.nAvg    = 100;           % samples in firmware boxcar moving average
cfg.Ra      = 2.30;          % ohm, measured motor armature resistance
cfg.vBus    = 12.0;          % V, nominal DC bus voltage
cfg.dataDir = dataDir;
cfg.figDir  = figDir;

P = palette();

fprintf('================================================================================\n');
fprintf('  LAP vs SM Quantitative Analysis  (Data: %s)\n', dataDir);
fprintf('================================================================================\n');

%% 1. Data Quality & Hall-Core Offset Audit (all 43 .mat files)
auditTbl = runDataAudit(dataDir, cal);
writetable(auditTbl, fullfile(figDir, 'data_quality_audit.csv'));
printAuditSummary(auditTbl);

%% 2. Experiment 1: 22-Point Frequency Sweep (20 kHz -> 5 Hz, u = 0% & +50%)
exp1 = analyzeExp1(dataDir, cal, cfg);
writetable(exp1.table, fullfile(figDir, 'exp1_freq_summary.csv'));
printExp1Summary(exp1);

%% 3. Experiment 2: 21-Step Fine Bipolar Duty Sweep (200, 2000, 20000 Hz)
exp2 = analyzeExp2(dataDir, cal, cfg);
writetable(exp2.table, fullfile(figDir, 'exp2_duty_summary.csv'));
printExp2Summary(exp2);

%% 4. Experiment 3: Dynamic Reversal, Active Braking & Smooth Ramp (20 kHz)
exp3 = analyzeExp3(dataDir, cal, cfg);
writetable(exp3.summaryTable, fullfile(figDir, 'exp3_dynamics_summary.csv'));
printExp3Summary(exp3);

%% 5. Experiment 4: 1-Hz-at-a-Time Low-Frequency Sweep (5..120 Hz)
exp4 = analyzeExp4(dataDir, cal, cfg);
writetable(exp4.table, fullfile(figDir, 'exp4_1hz_summary.csv'));
printExp4Summary(exp4);

%% 6. Master Table 4.1 Comparison CSV
table41 = buildTable41(exp1, exp2, exp3, exp4);
writetable(table41, fullfile(figDir, 'table4_1_comparison.csv'));

%% 7. Generate Publication-Grade 300 dpi Figures
figFiles = cell(4, 1);
figFiles{1} = makeFig01Exp1(exp1, cfg, P);
figFiles{2} = makeFig02Exp2(exp2, cfg, P);
figFiles{3} = makeFig03Exp3(exp3, cfg, P);
figFiles{4} = makeFig04Exp4(exp4, dataDir, cal, cfg, P);

fprintf('\n=== GENERATED DELIVERABLES ===\n');
for i = 1:numel(figFiles)
    fprintf('  FIG: %s\n', figFiles{i});
end
csvNames = {'data_quality_audit.csv', 'exp1_freq_summary.csv', 'exp2_duty_summary.csv', ...
            'exp3_dynamics_summary.csv', 'exp4_1hz_summary.csv', 'table4_1_comparison.csv'};
csvFiles = cell(numel(csvNames), 1);
for i = 1:numel(csvNames)
    csvFiles{i} = fullfile(figDir, csvNames{i});
    fprintf('  CSV: %s\n', csvFiles{i});
end

out.audit   = auditTbl;
out.exp1    = exp1;
out.exp2    = exp2;
out.exp3    = exp3;
out.exp4    = exp4;
out.table41 = table41;
out.files.figures = figFiles;
out.files.csvs    = csvFiles;
end

%% ========================================================================
%  LOADING & SIGNAL CONDITIONING HELPERS
%  ========================================================================
function r = loadRun(filepath, cal)
S  = load(filepath, 'data');
ds = S.data;

names = cell(ds.numElements, 1);
for k = 1:ds.numElements
    names{k} = ds.getElement(k).Name;
end

getSig = @(nm) extractSignal(ds, names, nm);
[r.t, r.pa1]     = getSig('Current (PA1)');
[~, r.w]         = getSig('Motor Angular Velocity');
[~, r.duty]      = getSig('Duty (%)');
[~, r.pwmCmd]    = getSig('PWM Command');
[~, r.pwmEcho]   = getSig('PWM Range (echo)');
[~, r.freqCmd]   = getSig('Scheduled Freq (Hz)');
[~, r.isSteady]  = getSig('is_steady');
[~, r.stepId]    = getSig('step_id');

r.Iraw = cal.toA(r.pa1);

% Initial idle zero (0.5..1.9 s where driver is OFF and ADC is powered)
z0Mask = (r.t >= 0.5 & r.t <= 1.9 & r.pa1 > 500 & r.pwmEcho == 0 & abs(r.w) < 0.5);
if ~any(z0Mask)
    z0Mask = (r.t >= 0.5 & r.t <= 1.9 & r.pa1 > 500);
end
r.zInit     = mean(r.Iraw(z0Mask));
r.idleSd    = std(r.Iraw(z0Mask), 0);
r.IinitZero = r.Iraw - r.zInit;

% Quiescent driver-OFF gaps throughout the entire run (for Hall-core drift tracking)
r.gaps = findQuiescentGaps(r.t, r.Iraw, r.pa1, r.pwmEcho, r.w, r.stepId);
end

function [t, v] = extractSignal(ds, names, targetName)
idx = find(strcmp(names, targetName), 1);
assert(~isempty(idx), 'Signal "%s" not found in dataset.', targetName);
ts = ds.getElement(idx).Values;
t  = double(ts.Time(:));
v  = double(ts.Data(:));
end

function gaps = findQuiescentGaps(t, Iraw, pa1, pwmEcho, w, stepId)
% Identify driver-OFF quiescent segments (>= 200 ms) to track WCS1700 zero drift.
offMask = (pwmEcho == 0 & abs(w) < 0.5 & pa1 > 500 & t >= 0.5);
edges   = diff([0; offMask(:); 0]);
stIdx   = find(edges == 1);
enIdx   = find(edges == -1) - 1;

nMax = numel(stIdx);
tStart = nan(nMax, 1);
tEnd   = nan(nMax, 1);
tMid   = nan(nMax, 1);
sid    = nan(nMax, 1);
zMean  = nan(nMax, 1);
zSd    = nan(nMax, 1);
cnt    = 0;

for g = 1:nMax
    if (enIdx(g) - stIdx(g) + 1) >= 200
        i1 = stIdx(g) + 100;   % trim 100 ms settling after turn-off
        i2 = enIdx(g) - 50;    % trim 50 ms before pre-load / turn-on
        if i2 > i1 + 20
            cnt = cnt + 1;
            tStart(cnt) = t(i1);
            tEnd(cnt)   = t(i2);
            tMid(cnt)   = 0.5 * (t(i1) + t(i2));
            sid(cnt)    = median(stepId(i1:i2));
            zMean(cnt)  = mean(Iraw(i1:i2));
            zSd(cnt)    = std(Iraw(i1:i2), 0);
        end
    end
end

gaps = table(tStart(1:cnt), tEnd(1:cnt), tMid(1:cnt), sid(1:cnt), zMean(1:cnt), zSd(1:cnt), ...
    'VariableNames', {'tStart', 'tEnd', 'tMid', 'stepId', 'zMean', 'zSd'});
end

function zLocal = localZeroForWindow(gaps, tMidWin, zInit)
% Choose the cleanest local quiescent zero baseline for a measurement window
% centered at tMidWin. Handles both:
%  (a) turn-OFF braking magnetization (zAfter jumps, zBefore stays at run median)
%  (b) inherited pre-run remanence degaussed on turn-ON (zBefore is outlier,
%      zAfter returns to run median).
if isempty(gaps)
    zLocal = zInit;
    return;
end
zMed = median(gaps.zMean);
befIdx = find(gaps.tEnd <= tMidWin, 1, 'last');
aftIdx = find(gaps.tStart >= tMidWin, 1, 'first');

if isempty(befIdx) && isempty(aftIdx)
    zLocal = zInit;
elseif isempty(aftIdx)
    zLocal = gaps.zMean(befIdx);
elseif isempty(befIdx)
    zLocal = gaps.zMean(aftIdx);
else
    zBef = gaps.zMean(befIdx);
    zAft = gaps.zMean(aftIdx);
    if abs(zBef - zAft) < 0.05
        zLocal = 0.5 * (zBef + zAft);
    elseif abs(zBef - zMed) <= abs(zAft - zMed)
        zLocal = zBef;
    else
        zLocal = zAft;
    end
end
end

function H = boxcarTransfer(fHz, cfg)
% Magnitude of 100-sample STM32 ADC moving-average filter at frequency fHz.
num = sin(pi * cfg.nAvg * fHz / cfg.fsAdc);
den = cfg.nAvg * sin(pi * fHz / cfg.fsAdc);
H = abs(num ./ den);
H(fHz == 0) = 1.0;
end

function [fAxis, A] = hannSingleSidedFFT(x, fs)
x = x(:) - mean(x);
N = numel(x);
w = 0.5 - 0.5 * cos(2 * pi * (0:N - 1)' / N);
X = fft(x .* w);
A = 2 * abs(X(1:floor(N / 2) + 1)) / sum(w);
fAxis = (0:floor(N / 2))' * fs / N;
end

%% ========================================================================
%  1. DATA QUALITY AUDIT (ALL 43 .mat FILES)
%  ========================================================================
function T = runDataAudit(dataDir, cal)
mats = dir(fullfile(dataDir, '*.mat'));
n = numel(mats);

fileName     = strings(n, 1);
driveMode    = strings(n, 1);
expName      = strings(n, 1);
nSamples     = zeros(n, 1);
tEnd         = zeros(n, 1);
pa1Min01     = zeros(n, 1);
pa1Max       = zeros(n, 1);
dropouts     = zeros(n, 1);
pwmEchoMin   = zeros(n, 1);
pwmEchoMax   = zeros(n, 1);
wMin         = zeros(n, 1);
wMax         = zeros(n, 1);
zInitA       = nan(n, 1);
zEndA        = nan(n, 1);
zShiftEndA   = nan(n, 1);
zGapSpanA    = nan(n, 1);
idleNoiseA   = nan(n, 1);
nGaps        = zeros(n, 1);
anomalyFlag  = strings(n, 1);

for i = 1:n
    fn = mats(i).name;
    fileName(i) = string(fn);
    if startsWith(fn, 'LAP_')
        driveMode(i) = "LAP";
    else
        driveMode(i) = "SM";
    end
    tok = regexp(fn, '^(?:LAP|SM)_([A-Za-z0-9]+)_', 'tokens', 'once');
    if ~isempty(tok)
        expName(i) = string(tok{1});
    else
        expName(i) = "Other";
    end

    r = loadRun(fullfile(dataDir, fn), cal);
    nSamples(i)   = numel(r.t);
    tEnd(i)       = r.t(end);
    m01           = (r.t >= 0.1);
    pa1Min01(i)   = min(r.pa1(m01));
    pa1Max(i)     = max(r.pa1);
    dropouts(i)   = sum(r.pa1(m01) < 500);
    pwmEchoMin(i) = min(r.pwmEcho);
    pwmEchoMax(i) = max(r.pwmEcho);
    wMin(i)       = min(r.w);
    wMax(i)       = max(r.w);
    zInitA(i)     = r.zInit;
    idleNoiseA(i) = r.idleSd;
    nGaps(i)      = height(r.gaps);

    if ~isempty(r.gaps)
        zEndA(i)      = r.gaps.zMean(end);
        zShiftEndA(i) = zEndA(i) - zInitA(i);
        zGapSpanA(i)  = max(r.gaps.zMean) - min(r.gaps.zMean);
    end

    notes = strings(0, 1);
    if dropouts(i) > 0
        notes(end+1) = sprintf('DROPOUT(%d)', dropouts(i)); %#ok<AGROW>
    end
    if abs(zShiftEndA(i)) >= 0.05 || zGapSpanA(i) >= 0.08
        notes(end+1) = sprintf('HallShift(span=%.2fA,dEnd=%+.2fA)', zGapSpanA(i), zShiftEndA(i)); %#ok<AGROW>
    end
    if pa1Min01(i) < 1300
        [~, im] = min(r.pa1(m01));
        t01 = r.t(m01);
        f01 = r.freqCmd(m01);
        notes(end+1) = sprintf('NegSpike(PA1=%.0f@t=%.2fs,f=%.0fHz)', pa1Min01(i), t01(im), f01(im)); %#ok<AGROW>
    end
    if isempty(notes)
        anomalyFlag(i) = "OK";
    else
        anomalyFlag(i) = strjoin(notes, '; ');
    end
end

T = table(fileName, driveMode, expName, nSamples, tEnd, pa1Min01, pa1Max, dropouts, ...
    pwmEchoMin, pwmEchoMax, wMin, wMax, zInitA, zEndA, zShiftEndA, zGapSpanA, idleNoiseA, nGaps, anomalyFlag);
end

function printAuditSummary(T)
fprintf('\n=== 1. DATA QUALITY AUDIT (%d files: %d SM, %d LAP) ===\n', ...
    height(T), sum(T.driveMode == "SM"), sum(T.driveMode == "LAP"));
fprintf('  All powered & zero dropouts (PA1 >= 500 for t >= 0.1 s): %d / %d\n', ...
    sum(T.dropouts == 0), height(T));
fprintf('  Idle noise floor (0.5..1.9 s): mean = %.4f A (%.1f mA), range = [%.1f, %.1f] mA\n', ...
    mean(T.idleNoiseA), 1e3*mean(T.idleNoiseA), 1e3*min(T.idleNoiseA), 1e3*max(T.idleNoiseA));
shifted = T(T.zGapSpanA >= 0.08 | abs(T.zShiftEndA) >= 0.05, :);
fprintf('  Files with WCS1700 Hall-core DC offset shift (>= 50 mA): %d / %d\n', height(shifted), height(T));
for i = 1:height(shifted)
    fprintf('    %-30s  zInit=%+6.3f A  zEnd=%+6.3f A  span=%.3f A  [%s]\n', ...
        shifted.fileName(i), shifted.zInitA(i), shifted.zEndA(i), shifted.zGapSpanA(i), shifted.anomalyFlag(i));
end
spikes = T(contains(T.anomalyFlag, 'NegSpike'), :);
if ~isempty(spikes)
    fprintf('  Files with brief negative current spikes (PA1 < 1300):\n');
    for i = 1:height(spikes)
        fprintf('    %-30s  %s\n', spikes.fileName(i), spikes.anomalyFlag(i));
    end
end
end

%% ========================================================================
%  2. EXPERIMENT 1: 22-POINT FREQUENCY SWEEP
%  ========================================================================
function res = analyzeExp1(dataDir, cal, cfg)
freqs = [20000, 12170, 7670, 5070, 3110, 2130, 1790, 1460, 1140, 810, 560, 440, ...
         240, 200, 150, 115, 90, 70, 50, 25, 10, 5]';
nF = numel(freqs);
Havg = boxcarTransfer(freqs, cfg);

modes  = {'SM', 'LAP'};
duties = [0, 50];

% Storage: struct.(mode).(uTag).(metric) -> [nF x 3]
raw = struct();
fftPk  = struct('SM', nan(nF, 3), 'LAP', nan(nF, 3));
fftSnr = struct('SM', nan(nF, 3), 'LAP', nan(nF, 3));
fftBg  = struct('SM', nan(nF, 3), 'LAP', nan(nF, 3));
idleNf = struct('SM', nan(1, 3),  'LAP', nan(1, 3));
runNf  = struct('SM', nan(1, 3),  'LAP', nan(1, 3));

for mi = 1:2
    md = modes{mi};
    for ui = 1:2
        ut = sprintf('u%d', duties(ui));
        raw.(md).(ut).wMean      = nan(nF, 3);
        raw.(md).(ut).wSd        = nan(nF, 3);
        raw.(md).(ut).wMin       = nan(nF, 3);
        raw.(md).(ut).wMax       = nan(nF, 3);
        raw.(md).(ut).iMean      = nan(nF, 3);
        raw.(md).(ut).iMeanInit  = nan(nF, 3);
        raw.(md).(ut).iSd        = nan(nF, 3);
        raw.(md).(ut).iPeak      = nan(nF, 3);
    end

    for rep = 1:3
        fn = fullfile(dataDir, sprintf('%s_Exp1_FreqSweep_%d.mat', md, rep));
        r  = loadRun(fn, cal);
        idleNf.(md)(rep) = r.idleSd;

        for fi = 1:nF
            % u = 0% is step_id = fi; u = +50% is step_id = 22 + fi
            for ui = 1:2
                sidTarget = (ui - 1) * nF + fi;
                ut = sprintf('u%d', duties(ui));
                mk = (r.stepId == sidTarget & r.isSteady > 0.5);
                tt = r.t(mk);
                ww = r.w(mk);
                iiRaw = r.Iraw(mk);
                zLoc  = localZeroForWindow(r.gaps, mean(tt), r.zInit);
                iiLoc = iiRaw - zLoc;
                iiIni = iiRaw - r.zInit;

                raw.(md).(ut).wMean(fi, rep)     = mean(ww);
                raw.(md).(ut).wSd(fi, rep)       = std(ww, 0);
                raw.(md).(ut).wMin(fi, rep)      = min(ww);
                raw.(md).(ut).wMax(fi, rep)      = max(ww);
                raw.(md).(ut).iMean(fi, rep)     = mean(iiLoc);
                raw.(md).(ut).iMeanInit(fi, rep) = mean(iiIni);
                raw.(md).(ut).iSd(fi, rep)       = std(iiLoc, 0);
                raw.(md).(ut).iPeak(fi, rep)     = max(abs(iiLoc));

                if ui == 1
                    % 1 s Hann coherent FFT around aliased PWM frequency
                    xFft = iiLoc;
                    if numel(xFft) >= 1000
                        xFft = xFft(1:1000);
                    end
                    [fAx, amp] = hannSingleSidedFFT(xFft, cfg.fs);
                    fAl = abs(freqs(fi) - cfg.fs * round(freqs(fi) / cfg.fs));
                    [~, bi] = min(abs(fAx - fAl));
                    locBins = max(2, bi - 2):min(numel(amp), bi + 2);
                    pkVal   = max(amp(locBins));
                    bgMask  = (fAx >= 50 & fAx <= 450 & abs(fAx - fAl) > 5);
                    bgVal   = median(amp(bgMask));
                    fftPk.(md)(fi, rep)  = pkVal;
                    fftBg.(md)(fi, rep)  = bgVal;
                    fftSnr.(md)(fi, rep) = pkVal / bgVal;
                end
            end
        end
        % Running noise floor reference: SM u=+50% at 20 kHz (commutation/brush ripple)
        runNf.(md)(rep) = raw.(md).u50.iSd(1, rep);
    end
end

nfIdle = mean([idleNf.SM, idleNf.LAP]);
nfRun  = mean(runNf.SM);  % ~85 mA SM 20 kHz brush/commutator ripple floor

% Build summary table (44 rows: 22 freqs x 2 duties)
nRows = 2 * nF;
DutyPct           = [zeros(nF, 1); 50 * ones(nF, 1)];
FreqHz            = [freqs; freqs];
HavgCol           = [Havg; Havg];
NoiseFloorA       = [nfIdle * ones(nF, 1); nfRun * ones(nF, 1)];

SM_wMean          = nan(nRows, 1); SM_wMeanSD    = nan(nRows, 1);
SM_wSd            = nan(nRows, 1); SM_wSdSD      = nan(nRows, 1);
SM_wMin           = nan(nRows, 1);
SM_iMean          = nan(nRows, 1); SM_iMeanSD    = nan(nRows, 1);
SM_iSd            = nan(nRows, 1); SM_iSdSD      = nan(nRows, 1);
SM_iPeak          = nan(nRows, 1); SM_iPeakSD    = nan(nRows, 1);
SM_iRmsTrue       = nan(nRows, 1); SM_iRmsTrueSD = nan(nRows, 1);
SM_pRipW          = nan(nRows, 1); SM_pRipWSD    = nan(nRows, 1);

LAP_wMean         = nan(nRows, 1); LAP_wMeanSD    = nan(nRows, 1);
LAP_wSd           = nan(nRows, 1); LAP_wSdSD      = nan(nRows, 1);
LAP_wMin          = nan(nRows, 1);
LAP_iMean         = nan(nRows, 1); LAP_iMeanSD    = nan(nRows, 1);
LAP_iSd           = nan(nRows, 1); LAP_iSdSD      = nan(nRows, 1);
LAP_iPeak         = nan(nRows, 1); LAP_iPeakSD    = nan(nRows, 1);
LAP_iRmsTrue      = nan(nRows, 1); LAP_iRmsTrueSD = nan(nRows, 1);
LAP_pRipW         = nan(nRows, 1); LAP_pRipWSD    = nan(nRows, 1);

Ratio_LAP_SM_Isd  = nan(nRows, 1);
Ratio_LAP_SM_Irms = nan(nRows, 1);
SpeedDroop_SM_LAP = nan(nRows, 1);
LAP_N             = 3 * ones(nRows, 1);
Notes             = strings(nRows, 1);

for ui = 1:2
    ut  = sprintf('u%d', duties(ui));
    nf  = nfIdle * (ui == 1) + nfRun * (ui == 2);
    off = (ui - 1) * nF;

    for fi = 1:nF
        row = off + fi;
        h   = Havg(fi);

        % Exclude LAP_Exp1_FreqSweep_1 temporary -1.3 A DC step glitch at 560 & 440 Hz (u = 0%)
        if ui == 1 && (freqs(fi) == 560 || freqs(fi) == 440)
            repsLap = 2:3;
            LAP_N(row) = 2;
            Notes(row) = "n=2 (R1 -1.3A DC glitch excl.)";
        else
            repsLap = 1:3;
            Notes(row) = "";
        end

        SM_wMean(row)   = mean(raw.SM.(ut).wMean(fi, :));
        SM_wMeanSD(row) = std(raw.SM.(ut).wMean(fi, :), 0);
        SM_wSd(row)     = mean(raw.SM.(ut).wSd(fi, :));
        SM_wSdSD(row)   = std(raw.SM.(ut).wSd(fi, :), 0);
        SM_wMin(row)    = mean(raw.SM.(ut).wMin(fi, :));
        SM_iMean(row)   = mean(raw.SM.(ut).iMean(fi, :));
        SM_iMeanSD(row) = std(raw.SM.(ut).iMean(fi, :), 0);
        SM_iSd(row)     = mean(raw.SM.(ut).iSd(fi, :));
        SM_iSdSD(row)   = std(raw.SM.(ut).iSd(fi, :), 0);
        SM_iPeak(row)   = mean(raw.SM.(ut).iPeak(fi, :));
        SM_iPeakSD(row) = std(raw.SM.(ut).iPeak(fi, :), 0);

        LAP_wMean(row)   = mean(raw.LAP.(ut).wMean(fi, repsLap));
        LAP_wMeanSD(row) = std(raw.LAP.(ut).wMean(fi, repsLap), 0);
        LAP_wSd(row)     = mean(raw.LAP.(ut).wSd(fi, repsLap));
        LAP_wSdSD(row)   = std(raw.LAP.(ut).wSd(fi, repsLap), 0);
        LAP_wMin(row)    = mean(raw.LAP.(ut).wMin(fi, repsLap));
        LAP_iMean(row)   = mean(raw.LAP.(ut).iMean(fi, repsLap));
        LAP_iMeanSD(row) = std(raw.LAP.(ut).iMean(fi, repsLap), 0);
        LAP_iSd(row)     = mean(raw.LAP.(ut).iSd(fi, repsLap));
        LAP_iSdSD(row)   = std(raw.LAP.(ut).iSd(fi, repsLap), 0);
        LAP_iPeak(row)   = mean(raw.LAP.(ut).iPeak(fi, repsLap));
        LAP_iPeakSD(row) = std(raw.LAP.(ut).iPeak(fi, repsLap), 0);

        % Boxcar deconvolution where measured I_sd > 2 * noise_floor
        if SM_iSd(row) > 2 * nf
            vRms = raw.SM.(ut).iSd(fi, :) / h;
            vP   = (vRms .^ 2) * cfg.Ra;
            SM_iRmsTrue(row)   = mean(vRms);
            SM_iRmsTrueSD(row) = std(vRms, 0);
            SM_pRipW(row)      = mean(vP);
            SM_pRipWSD(row)    = std(vP, 0);
        end
        if LAP_iSd(row) > 2 * nf
            vRms = raw.LAP.(ut).iSd(fi, repsLap) / h;
            vP   = (vRms .^ 2) * cfg.Ra;
            LAP_iRmsTrue(row)   = mean(vRms);
            LAP_iRmsTrueSD(row) = std(vRms, 0);
            LAP_pRipW(row)      = mean(vP);
            LAP_pRipWSD(row)    = std(vP, 0);
        end

        Ratio_LAP_SM_Isd(row) = LAP_iSd(row) / SM_iSd(row);
        if ~isnan(LAP_iRmsTrue(row)) && ~isnan(SM_iRmsTrue(row))
            Ratio_LAP_SM_Irms(row) = LAP_iRmsTrue(row) / SM_iRmsTrue(row);
        end
        SpeedDroop_SM_LAP(row) = SM_wMean(row) - LAP_wMean(row);
    end
end

T = table(DutyPct, FreqHz, HavgCol, NoiseFloorA, LAP_N, ...
    SM_wMean, SM_wMeanSD, SM_wSd, SM_wSdSD, SM_wMin, SM_iMean, SM_iMeanSD, ...
    SM_iSd, SM_iSdSD, SM_iPeak, SM_iPeakSD, SM_iRmsTrue, SM_iRmsTrueSD, SM_pRipW, SM_pRipWSD, ...
    LAP_wMean, LAP_wMeanSD, LAP_wSd, LAP_wSdSD, LAP_wMin, LAP_iMean, LAP_iMeanSD, ...
    LAP_iSd, LAP_iSdSD, LAP_iPeak, LAP_iPeakSD, LAP_iRmsTrue, LAP_iRmsTrueSD, LAP_pRipW, LAP_pRipWSD, ...
    Ratio_LAP_SM_Isd, Ratio_LAP_SM_Irms, SpeedDroop_SM_LAP, Notes);

% Coherent FFT table for u = 0%
AliasHz = abs(freqs - cfg.fs * round(freqs / cfg.fs));
fftTbl = table(freqs, AliasHz, Havg, ...
    mean(fftPk.SM, 2), std(fftPk.SM, 0, 2), mean(fftSnr.SM, 2), ...
    mean(fftPk.LAP, 2), std(fftPk.LAP, 0, 2), mean(fftSnr.LAP, 2), ...
    (mean(fftPk.LAP, 2) / sqrt(2)) ./ Havg, ...
    'VariableNames', {'FreqHz', 'AliasHz', 'Havg', ...
    'SM_FftPkA', 'SM_FftPkSD', 'SM_SNR', ...
    'LAP_FftPkA', 'LAP_FftPkSD', 'LAP_SNR', 'LAP_DeconvIrmsFromFftA'});

% Flag LAP Run 1 560/440 Hz DC-step transient (clean runs 2-3 reference)
lap560Clean = mean(raw.LAP.u0.iSd(freqs == 560, 2:3));
lap440Clean = mean(raw.LAP.u0.iSd(freqs == 440, 2:3));

res.table       = T;
res.fftTable    = fftTbl;
res.raw         = raw;
res.freqs       = freqs;
res.nfIdle      = nfIdle;
res.nfRun       = nfRun;
res.lap560Clean = lap560Clean;
res.lap440Clean = lap440Clean;
end

function printExp1Summary(exp1)
T = exp1.table;
fprintf('\n=== 2. EXPERIMENT 1: 22-POINT FREQUENCY SWEEP (n = 3) ===\n');
fprintf('  Measured noise floors: idle = %.1f mA (2x=%.1f mA) | u=+50%% SM 20kHz = %.1f mA (2x=%.1f mA)\n', ...
    1e3*exp1.nfIdle, 2e3*exp1.nfIdle, 1e3*exp1.nfRun, 2e3*exp1.nfRun);
fprintf('  Note: LAP_Exp1_1 had a temporary -1.3 A DC step during t=18.2..19.8 s (560/440 Hz u=0%%);\n');
fprintf('        Runs 2-3 clean I_sd: 560 Hz = %.4f A (I_rms_true=%.2f A), 440 Hz = %.4f A (I_rms_true=%.2f A).\n', ...
    exp1.lap560Clean, exp1.lap560Clean/boxcarTransfer(560, struct('nAvg',100,'fsAdc',32542.11)), ...
    exp1.lap440Clean, exp1.lap440Clean/boxcarTransfer(440, struct('nAvg',100,'fsAdc',32542.11)));

for u = [0, 50]
    Tu = T(T.DutyPct == u, :);
    fprintf('\n  --- Exp 1, u = %d%% ---\n', u);
    fprintf('  %6s | %11s | %11s | %11s | %11s | %9s | %9s | %7s | %6s | %6s\n', ...
        'Freq', 'SM_w(r/s)', 'LAP_w(r/s)', 'SM_Isd(A)', 'LAP_Isd(A)', ...
        'SM_Irms', 'LAP_Irms', 'LAP_Prip', 'LAP/SM', 'Droop');
    for i = 1:height(Tu)
        fprintf('  %6.0f | %5.1f+/-%4.1f | %5.1f+/-%4.1f | %5.3f+/-%4.3f | %5.3f+/-%4.3f | %9.3f | %9.3f | %7.2f | %6.2f | %+6.1f\n', ...
            Tu.FreqHz(i), Tu.SM_wMean(i), Tu.SM_wMeanSD(i), Tu.LAP_wMean(i), Tu.LAP_wMeanSD(i), ...
            Tu.SM_iSd(i), Tu.SM_iSdSD(i), Tu.LAP_iSd(i), Tu.LAP_iSdSD(i), ...
            Tu.SM_iRmsTrue(i), Tu.LAP_iRmsTrue(i), Tu.LAP_pRipW(i), ...
            Tu.Ratio_LAP_SM_Isd(i), Tu.SpeedDroop_SM_LAP(i));
    end
end

fprintf('\n  --- Exp 1 u = 0%% Coherent 1-s Hann FFT (> 1 kHz detectability) ---\n');
F = exp1.fftTable;
for targetF = [12170, 7670, 5070, 3110, 2130, 1790, 1460, 1140, 810]
    row = F(F.FreqHz == targetF, :);
    fprintf('  f=%5.0f Hz (alias %3.0f Hz): LAP pk=%.4f+/-%.4f A (SNR=%5.1fx, deconv I_rms=%.3f A) | SM pk=%.4f A (SNR=%4.1fx)\n', ...
        row.FreqHz, row.AliasHz, row.LAP_FftPkA, row.LAP_FftPkSD, row.LAP_SNR, ...
        row.LAP_DeconvIrmsFromFftA, row.SM_FftPkA, row.SM_SNR);
end
end

%% ========================================================================
%  3. EXPERIMENT 2: 21-STEP BIPOLAR DUTY SWEEP (200, 2000, 20000 Hz)
%  ========================================================================
function res = analyzeExp2(dataDir, cal, cfg)
freqs  = [200, 2000, 20000];
duties = [-100, -80, -60, -40, -28, -24, -20, -16, -12, -6, 0, ...
           6, 12, 16, 20, 24, 28, 40, 60, 80, 100]';
nD = numel(duties);
nF = numel(freqs);
modes = {'SM', 'LAP'};

raw = struct();
for fi = 1:nF
    ftag = sprintf('f%d', freqs(fi));
    for mi = 1:2
        md = modes{mi};
        raw.(ftag).(md).wMean = nan(nD, 3);
        raw.(ftag).(md).wSd   = nan(nD, 3);
        raw.(ftag).(md).iMean = nan(nD, 3);
        raw.(ftag).(md).iSd   = nan(nD, 3);
        raw.(ftag).(md).iPeak = nan(nD, 3);

        for rep = 1:3
            fn = fullfile(dataDir, sprintf('%s_Exp2_Duty_%dHz_%d.mat', md, freqs(fi), rep));
            r  = loadRun(fn, cal);
            for di = 1:nD
                mk = (r.stepId == di & r.isSteady > 0.5);
                tt = r.t(mk);
                ww = r.w(mk);
                iiRaw = r.Iraw(mk);
                zLoc  = localZeroForWindow(r.gaps, mean(tt), r.zInit);
                iiLoc = iiRaw - zLoc;

                raw.(ftag).(md).wMean(di, rep) = mean(ww);
                raw.(ftag).(md).wSd(di, rep)   = std(ww, 0);
                raw.(ftag).(md).iMean(di, rep) = mean(iiLoc);
                raw.(ftag).(md).iSd(di, rep)   = std(iiLoc, 0);
                raw.(ftag).(md).iPeak(di, rep) = max(abs(iiLoc));
            end
        end
    end
end

% Build summary table (63 rows: 3 freqs x 21 duties)
nRows = nF * nD;
FreqHz     = repelem(freqs(:), nD);
DutyPct    = repmat(duties, nF, 1);
SM_wMean   = nan(nRows, 1); SM_wMeanSD = nan(nRows, 1); SM_wSd   = nan(nRows, 1);
SM_iMean   = nan(nRows, 1); SM_iMeanSD = nan(nRows, 1); SM_iSd   = nan(nRows, 1); SM_iSdSD   = nan(nRows, 1);
LAP_wMean  = nan(nRows, 1); LAP_wMeanSD = nan(nRows, 1); LAP_wSd = nan(nRows, 1);
LAP_iMean  = nan(nRows, 1); LAP_iMeanSD = nan(nRows, 1); LAP_iSd = nan(nRows, 1); LAP_iSdSD  = nan(nRows, 1);
DeltaW_SM_LAP = nan(nRows, 1);

for fi = 1:nF
    ftag = sprintf('f%d', freqs(fi));
    for di = 1:nD
        row = (fi - 1) * nD + di;
        SM_wMean(row)    = mean(raw.(ftag).SM.wMean(di, :));
        SM_wMeanSD(row)  = std(raw.(ftag).SM.wMean(di, :), 0);
        SM_wSd(row)      = mean(raw.(ftag).SM.wSd(di, :));
        SM_iMean(row)    = mean(raw.(ftag).SM.iMean(di, :));
        SM_iMeanSD(row)  = std(raw.(ftag).SM.iMean(di, :), 0);
        SM_iSd(row)      = mean(raw.(ftag).SM.iSd(di, :));
        SM_iSdSD(row)    = std(raw.(ftag).SM.iSd(di, :), 0);

        LAP_wMean(row)   = mean(raw.(ftag).LAP.wMean(di, :));
        LAP_wMeanSD(row) = std(raw.(ftag).LAP.wMean(di, :), 0);
        LAP_wSd(row)     = mean(raw.(ftag).LAP.wSd(di, :));
        LAP_iMean(row)   = mean(raw.(ftag).LAP.iMean(di, :));
        LAP_iMeanSD(row) = std(raw.(ftag).LAP.iMean(di, :), 0);
        LAP_iSd(row)     = mean(raw.(ftag).LAP.iSd(di, :));
        LAP_iSdSD(row)   = std(raw.(ftag).LAP.iSd(di, :), 0);

        DeltaW_SM_LAP(row) = SM_wMean(row) - LAP_wMean(row);
    end
end

T = table(FreqHz, DutyPct, ...
    SM_wMean, SM_wMeanSD, SM_wSd, SM_iMean, SM_iMeanSD, SM_iSd, SM_iSdSD, ...
    LAP_wMean, LAP_wMeanSD, LAP_wSd, LAP_iMean, LAP_iMeanSD, LAP_iSd, LAP_iSdSD, ...
    DeltaW_SM_LAP);

% Derived metrics per frequency & drive mode
metrics = struct();
for fi = 1:nF
    f = freqs(fi);
    ftag = sprintf('f%d', f);
    Tf = T(T.FreqHz == f, :);
    for mi = 1:2
        md = modes{mi};
        wCol = Tf.([md '_wMean']);
        iCol = Tf.([md '_iMean']);
        sCol = Tf.([md '_iSd']);

        % Breakaway deadband (smallest |u| > 0 with |w| > 1 rad/s)
        posIdx = find(duties > 0 & abs(wCol) > 1.0, 1, 'first');
        negIdx = find(duties < 0 & abs(wCol) > 1.0, 1, 'last');
        brkFwd = duties(posIdx);
        brkRev = duties(negIdx);

        % Linear slope & R^2 in turning range (|u| >= 40%: fwd, rev, symmetric mean)
        [slFwd, r2Fwd] = linFitR2(duties(duties >= 40), wCol(duties >= 40));
        [slRev, r2Rev] = linFitR2(duties(duties <= -40), wCol(duties <= -40));
        slSym = 0.5 * (slFwd + slRev);
        r2Sym = 0.5 * (r2Fwd + r2Rev);

        % Stalled deadband I_mean(u) slope using genuinely stalled points (|w| < 1 rad/s)
        stallMask = (abs(wCol) < 1.0 & abs(duties) <= 24);
        if sum(stallMask) >= 3
            [iSlope, iR2] = linFitR2(duties(stallMask), iCol(stallMask));
        else
            iSlope = NaN; iR2 = NaN;
        end
        % Also fit positive/negative stalled branches separately for dead-time offset check
        stallPos = (duties > 0 & abs(wCol) < 1.0 & duties <= 24);
        stallNeg = (duties < 0 & abs(wCol) < 1.0 & duties >= -24);
        if sum(stallPos) >= 2
            [slIpos, ~, intIpos] = linFitR2(duties(stallPos), iCol(stallPos));
            duDtPos = -intIpos / slIpos;  % duty x-intercept -> dead-time + skew duty loss (%)
        else
            slIpos = NaN; duDtPos = NaN;
        end
        if sum(stallNeg) >= 2
            [slIneg, ~, intIneg] = linFitR2(duties(stallNeg), iCol(stallNeg));
            duDtNeg = -intIneg / slIneg;
        else
            slIneg = NaN; duDtNeg = NaN;
        end

        % Estimated voltage loss from ideal V_bus*u/100 at u = +-16% (stalled deadband)
        dV16p  = (cfg.vBus * 0.16) - iCol(duties == 16) * cfg.Ra;
        dV16n  = (cfg.vBus * 0.16) - (-iCol(duties == -16)) * cfg.Ra;

        m.brkFwd     = brkFwd;
        m.brkRev     = brkRev;
        m.slFwd      = slFwd;   m.r2Fwd = r2Fwd;
        m.slRev      = slRev;   m.r2Rev = r2Rev;
        m.slAll      = slSym;   m.r2All = r2Sym;
        m.iStallSlope_mApPct = iSlope * 1e3;
        m.iStallR2   = iR2;
        m.slIpos_mApPct = slIpos * 1e3;
        m.slIneg_mApPct = slIneg * 1e3;
        m.duDtPosPct = duDtPos;
        m.duDtNegPct = duDtNeg;
        m.iAt0       = iCol(duties == 0);
        m.dV16p_V    = dV16p;
        m.dV16n_V    = dV16n;
        m.iSdAt0     = sCol(duties == 0);
        m.iSdMax     = max(sCol);
        [~, idxMax]  = max(sCol);
        m.uAtIsdMax  = duties(idxMax);
        metrics.(ftag).(md) = m;
    end

    % 200 Hz M-shape (SM) vs dome (LAP) peaks & valley
    if f == 200
        smS  = Tf.SM_iSd;
        lapS = Tf.LAP_iSd;
        [pkNeg, iNeg] = max(smS(duties < 0));
        dNeg = duties(duties < 0);
        [pkPos, iPos] = max(smS(duties > 0));
        dPos = duties(duties > 0);
        metrics.f200.smPeakNegA   = pkNeg;
        metrics.f200.smPeakNegU   = dNeg(iNeg);
        metrics.f200.smPeakPosA   = pkPos;
        metrics.f200.smPeakPosU   = dPos(iPos);
        metrics.f200.smValley0A   = smS(duties == 0);
        metrics.f200.lapDome0A    = lapS(duties == 0);
        [metrics.f200.lapDomeMaxA, iDm] = max(lapS);
        metrics.f200.lapDomeMaxU  = duties(iDm);
    end
end

res.table   = T;
res.raw     = raw;
res.metrics = metrics;
res.freqs   = freqs;
res.duties  = duties;
end

function [slope, r2, intercept] = linFitR2(x, y)
x = x(:); y = y(:);
X = [x, ones(size(x))];
b = X \ y;
slope = b(1);
intercept = b(2);
yHat = X * b;
ssRes = sum((y - yHat).^2);
ssTot = sum((y - mean(y)).^2);
if ssTot > 0
    r2 = 1 - ssRes / ssTot;
else
    r2 = NaN;
end
end

function printExp2Summary(exp2)
fprintf('\n=== 3. EXPERIMENT 2: 21-STEP BIPOLAR DUTY SWEEP (n = 3) ===\n');
for f = exp2.freqs
    ftag = sprintf('f%d', f);
    mSM  = exp2.metrics.(ftag).SM;
    mLAP = exp2.metrics.(ftag).LAP;
    fprintf('  [%5d Hz]\n', f);
    fprintf('    SM : breakaway=[%+.0f%%, %+.0f%%] | turning slope=%.3f (fwd %.3f R2=%.5f, rev %.3f R2=%.5f) | stall I slope=%.2f mA/%% (R2=%.4f)\n', ...
        mSM.brkRev, mSM.brkFwd, mSM.slAll, mSM.slFwd, mSM.r2Fwd, mSM.slRev, mSM.r2Rev, ...
        mSM.iStallSlope_mApPct, mSM.iStallR2);
    fprintf('    LAP: breakaway=[%+.0f%%, %+.0f%%] | turning slope=%.3f (fwd %.3f R2=%.5f, rev %.3f R2=%.5f) | stall I slope=%.2f mA/%% (R2=%.4f)\n', ...
        mLAP.brkRev, mLAP.brkFwd, mLAP.slAll, mLAP.slFwd, mLAP.r2Fwd, mLAP.slRev, mLAP.r2Rev, ...
        mLAP.iStallSlope_mApPct, mLAP.iStallR2);
    fprintf('    Deadband u=+-16%% effective V loss (12*0.16 - I*2.3): SM=(+%.2fV, -%.2fV) | LAP=(+%.2fV, -%.2fV)\n', ...
        mSM.dV16p_V, mSM.dV16n_V, mLAP.dV16p_V, mLAP.dV16n_V);
end
m200 = exp2.metrics.f200;
fprintf('  [200 Hz Ripple Shape] SM M-shape: peaks %.3f A (@%+.0f%%) & %.3f A (@%+.0f%%), valley %.4f A (@0%%)\n', ...
    m200.smPeakNegA, m200.smPeakNegU, m200.smPeakPosA, m200.smPeakPosU, m200.smValley0A);
fprintf('                        LAP dome  : peak  %.3f A (@%+.0f%%), u=0%% value %.3f A\n', ...
    m200.lapDomeMaxA, m200.lapDomeMaxU, m200.lapDome0A);
end

%% ========================================================================
%  4. EXPERIMENT 3: DYNAMIC REVERSAL, ACTIVE BRAKING & SMOOTH RAMP (20 kHz)
%  ========================================================================
function res = analyzeExp3(dataDir, cal, ~)
modes = {'SM', 'LAP'};
perRun = struct();
traces = struct();

for mi = 1:2
    md = modes{mi};
    wP60        = nan(3, 1);
    wM60        = nan(3, 1);
    tZeroCmd    = nan(3, 1);
    tZeroEcho   = nan(3, 1);
    tReach95Cmd = nan(3, 1);
    tReach95Echo= nan(3, 1);
    tSettleCmd  = nan(3, 1);
    tSettleEcho = nan(3, 1);
    wOvershoot  = nan(3, 1);
    iPlug       = nan(3, 1);
    tStopCmd    = nan(3, 1);
    tStopEcho   = nan(3, 1);
    iBrake      = nan(3, 1);
    iPostInit   = nan(3, 1);
    iPostEnd    = nan(3, 1);
    iPostSd     = nan(3, 1);
    uDropFwd    = nan(3, 1);
    uBrkRev     = nan(3, 1);
    uDropRev    = nan(3, 1);
    uBrkFwd     = nan(3, 1);
    tDeadDown   = nan(3, 1);
    tDeadUp     = nan(3, 1);
    hystRev     = nan(3, 1);
    hystFwd     = nan(3, 1);
    lagRevMs    = nan(3, 1);
    lagBrkMs    = nan(3, 1);
    ramp2MaxW   = nan(3, 1);

    Wmat = nan(24001, 3);
    Imat = nan(24001, 3);
    Uvec = nan(24001, 1);
    Tvec = nan(24001, 1);

    for rep = 1:3
        fn = fullfile(dataDir, sprintf('%s_Exp3_Dyn_20000Hz_%d.mat', md, rep));
        r  = loadRun(fn, cal);
        t  = r.t;
        w  = r.w;
        I0 = r.IinitZero;  % pre-run zeroed (exact for t = 0..5 s & transient spikes)
        zEnd = mean(r.Iraw(t >= 21.5 & t <= 23.9));
        Ie = r.Iraw - zEnd;

        Wmat(:, rep) = w;
        Imat(:, rep) = I0;
        if rep == 1
            Tvec = t;
            Uvec = r.duty;
        end

        % Steady speeds at +60% (step 1) and -60% (step 2)
        wP60(rep) = mean(w(r.stepId == 1 & r.isSteady > 0.5));
        wM60(rep) = mean(w(r.stepId == 2 & r.isSteady > 0.5));

        % Serial echo lags at t = 5.0 s and t = 8.0 s
        tEcho5 = findEchoStepTime(t, r.pwmEcho, 5.0);
        tEcho8 = findEchoStepTime(t, r.pwmEcho, 8.0);
        lagRevMs(rep) = (tEcho5 - 5.0) * 1000;
        lagBrkMs(rep) = (tEcho8 - 8.0) * 1000;

        % +60% -> -60% reversal at t = 5.0 s
        mRev = (t >= 5.0 & t <= 7.5);
        tR = t(mRev); wR = w(mRev); iR = I0(mRev);
        tCross = firstDownCrossing(tR, wR, 0.0);
        tZeroCmd(rep)  = tCross - 5.0;
        tZeroEcho(rep) = tCross - tEcho5;

        % 95% first-reach time (classic transition time to 95% of full step)
        wTarget95 = wP60(rep) + 0.95 * (wM60(rep) - wP60(rep));
        t95 = firstDownCrossing(tR, wR, wTarget95);
        tReach95Cmd(rep)  = t95 - 5.0;
        tReach95Echo(rep) = t95 - tEcho5;

        % Post-overshoot settling time (100 ms moving-avg entering +/-5% of step, i.e. ~9 rad/s)
        wSmooth = movmean(wR, 101);
        wOvershoot(rep) = min(wSmooth(tR <= 5.5)) - wM60(rep);  % negative overshoot past wM60
        band = 0.05 * abs(wP60(rep) - wM60(rep));
        % Search within first 1.0 s (before slow steady gearbox ripple)
        mWin = (tR <= 6.0);
        tW = tR(mWin); wW = wSmooth(mWin);
        outIdx = find(abs(wW - wM60(rep)) > band, 1, 'last');
        if ~isempty(outIdx) && outIdx < numel(tW)
            tS = tW(outIdx + 1);
        else
            tS = t95;
        end
        tSettleCmd(rep)  = tS - 5.0;
        tSettleEcho(rep) = tS - tEcho5;

        % Peak plugging current in first 0.4 s of reversal
        iPlug(rep) = min(iR(tR <= 5.4));

        % -60% -> 0% active brake at t = 8.0 s
        mBrk = (t >= 8.0 & t <= 9.95);
        tB = t(mBrk); wB = w(mBrk); iB = I0(mBrk);
        % Stopping time: last sample where |w| >= 1 rad/s
        movIdx = find(abs(wB) >= 1.0, 1, 'last');
        if ~isempty(movIdx) && movIdx < numel(tB)
            tSt = tB(movIdx + 1);
        else
            tSt = tB(1);
        end
        tStopCmd(rep)  = tSt - 8.0;
        tStopEcho(rep) = tSt - tEcho8;
        iBrake(rep)    = max(iB(tB <= 8.4));

        % Post-stop steady (t = 8.5..9.95 s, step 3)
        mPost = (r.stepId == 3 & r.isSteady > 0.5);
        iPostInit(rep) = mean(I0(mPost));
        iPostEnd(rep)  = mean(Ie(mPost));
        iPostSd(rep)   = std(Ie(mPost), 0);

        % Smooth ramp down: t = 11..16 s (+35% -> -35%, 14%/s)
        mD = (t >= 11.0 & t <= 16.0);
        tD = t(mD); wD = w(mD); uD = r.duty(mD);
        % Last time w > 1 rad/s before deadzone
        iLastPos = find(wD > 1.0, 1, 'last');
        % First sustained reverse motion: w < -2 rad/s for >= 100 ms
        iFirstNeg = firstSustained(wD < -2.0, 100);
        if ~isempty(iLastPos)
            uDropFwd(rep) = uD(iLastPos);
            tDropF = tD(iLastPos);
        else
            tDropF = NaN;
        end
        if ~isempty(iFirstNeg)
            uBrkRev(rep) = uD(iFirstNeg);
            tBrkR = tD(iFirstNeg);
        else
            tBrkR = NaN;
        end
        tDeadDown(rep) = tBrkR - tDropF;

        % Smooth ramp up: t = 16..21 s (-35% -> +35%, 14%/s)
        mU = (t >= 16.0 & t <= 21.0);
        tU = t(mU); wU = w(mU); uU = r.duty(mU);
        ramp2MaxW(rep) = max(wU);
        iLastNeg = find(wU < -1.0, 1, 'last');
        iFirstPos = firstSustained(wU > 2.0, 100);
        if ~isempty(iLastNeg)
            uDropRev(rep) = uU(iLastNeg);
            tDropR = tU(iLastNeg);
        else
            tDropR = NaN;
        end
        if ~isempty(iFirstPos)
            uBrkFwd(rep) = uU(iFirstPos);
            tBrkF = tU(iFirstPos);
        else
            tBrkF = NaN;
        end
        tDeadUp(rep) = tBrkF - tDropR;

        hystRev(rep) = abs(uBrkRev(rep) - uDropRev(rep));
        hystFwd(rep) = abs(uBrkFwd(rep) - uDropFwd(rep));
    end

    perRun.(md) = table((1:3)', wP60, wM60, tZeroCmd, tZeroEcho, tReach95Cmd, tReach95Echo, ...
        tSettleCmd, tSettleEcho, wOvershoot, ...
        iPlug, tStopCmd, tStopEcho, iBrake, iPostInit, iPostEnd, iPostSd, ...
        uDropFwd, uBrkRev, uDropRev, uBrkFwd, tDeadDown, tDeadUp, hystRev, hystFwd, ...
        lagRevMs, lagBrkMs, ramp2MaxW, ...
        'VariableNames', {'Rep', 'wP60', 'wM60', 'tZeroCmd', 'tZeroEcho', 'tReach95Cmd', 'tReach95Echo', ...
        'tSettleCmd', 'tSettleEcho', 'wOvershoot', ...
        'iPlug', 'tStopCmd', 'tStopEcho', 'iBrake', 'iPostInit', 'iPostEnd', 'iPostSd', ...
        'uDropFwd', 'uBrkRev', 'uDropRev', 'uBrkFwd', 'tDeadDown', 'tDeadUp', 'hystRev', 'hystFwd', ...
        'lagRevMs', 'lagBrkMs', 'ramp2MaxW'});

    traces.(md).t     = Tvec;
    traces.(md).u     = Uvec;
    traces.(md).wMean = mean(Wmat, 2);
    traces.(md).wSd   = std(Wmat, 0, 2);
    traces.(md).iMean = mean(Imat, 2);
    traces.(md).iSd   = std(Imat, 0, 2);
    traces.(md).Wmat  = Wmat;
    traces.(md).Imat  = Imat;
end

% Build summary table across all metrics
metricNames = {'wP60', 'wM60', 'tZeroCmd', 'tZeroEcho', 'tReach95Cmd', 'tReach95Echo', ...
    'tSettleCmd', 'tSettleEcho', 'wOvershoot', ...
    'iPlug', 'tStopCmd', 'tStopEcho', 'iBrake', 'iPostInit', 'iPostEnd', 'iPostSd', ...
    'uDropFwd', 'uBrkRev', 'uDropRev', 'uBrkFwd', 'tDeadDown', 'tDeadUp', 'hystRev', 'hystFwd', ...
    'lagRevMs', 'lagBrkMs', 'ramp2MaxW'}';
units = {'rad/s', 'rad/s', 's', 's', 's', 's', ...
    's', 's', 'rad/s', ...
    'A', 's', 's', 'A', 'A', 'A', 'A', ...
    '%', '%', '%', '%', 's', 's', '%', '%', ...
    'ms', 'ms', 'rad/s'}';

nM = numel(metricNames);
SM_Mean = nan(nM, 1); SM_SD = nan(nM, 1);
LAP_Mean = nan(nM, 1); LAP_SD = nan(nM, 1);
for k = 1:nM
    vS = perRun.SM.(metricNames{k});
    vL = perRun.LAP.(metricNames{k});
    SM_Mean(k)  = mean(vS, 'omitnan');
    SM_SD(k)    = std(vS, 0, 'omitnan');
    LAP_Mean(k) = mean(vL, 'omitnan');
    LAP_SD(k)   = std(vL, 0, 'omitnan');
end

summaryTable = table(string(metricNames), string(units), SM_Mean, SM_SD, LAP_Mean, LAP_SD, ...
    'VariableNames', {'Metric', 'Unit', 'SM_Mean', 'SM_SD', 'LAP_Mean', 'LAP_SD'});

res.perRun       = perRun;
res.summaryTable = summaryTable;
res.traces       = traces;
end

function tE = findEchoStepTime(t, ech, t0)
idx = find(t >= t0 - 0.005 & t <= t0 + 0.050);
e0  = ech(idx(1));
k   = find(abs(ech(idx) - e0) > 100, 1);
if isempty(k)
    tE = t0;
else
    tE = t(idx(k));
end
end

function tc = firstDownCrossing(t, y, level)
i = find(y(1:end-1) > level & y(2:end) <= level, 1);
if isempty(i)
    tc = NaN;
else
    tc = t(i) + (y(i) - level) / (y(i) - y(i+1)) * (t(i+1) - t(i));
end
end

function idx = firstSustained(cond, minRun)
d = diff([0; cond(:); 0]);
st = find(d == 1);
en = find(d == -1) - 1;
len = en - st + 1;
k = find(len >= minRun, 1);
if isempty(k)
    idx = [];
else
    idx = st(k);
end
end

function printExp3Summary(exp3)
fprintf('\n=== 4. EXPERIMENT 3: DYNAMIC REVERSAL, BRAKING & RAMP AT 20 kHz (n = 3) ===\n');
T = exp3.summaryTable;
for k = 1:height(T)
    fprintf('  %-14s (%-5s) | SM: %+8.3f +/- %6.3f | LAP: %+8.3f +/- %6.3f\n', ...
        T.Metric(k), T.Unit(k), T.SM_Mean(k), T.SM_SD(k), T.LAP_Mean(k), T.LAP_SD(k));
end
end

%% ========================================================================
%  5. EXPERIMENT 4: 1-Hz-AT-A-TIME SWEEP (5..120 Hz)
%  ========================================================================
function res = analyzeExp4(dataDir, cal, ~)
freqs = (5:120)';
nF = numel(freqs);
cases = {'SM_u50', 'LAP_u0', 'LAP_u50'};
patterns = {'SM_Exp4_Slider1Hz_u50_%d.mat', 'LAP_Exp4_Slider1Hz_u0_%d.mat', 'LAP_Exp4_Slider1Hz_u50_%d.mat'};

raw = struct();
for ci = 1:3
    ct = cases{ci};
    raw.(ct).wMean = nan(nF, 3);
    raw.(ct).wSd   = nan(nF, 3);
    raw.(ct).wMin  = nan(nF, 3);
    raw.(ct).wMax  = nan(nF, 3);
    raw.(ct).iMean = nan(nF, 3);
    raw.(ct).iSd   = nan(nF, 3);
    raw.(ct).iPeak = nan(nF, 3);

    for rep = 1:3
        fn = fullfile(dataDir, sprintf(patterns{ci}, rep));
        r  = loadRun(fn, cal);
        for fi = 1:nF
            mk = (r.stepId == fi & r.isSteady > 0.5);
            tt = r.t(mk);
            ww = r.w(mk);
            iiRaw = r.Iraw(mk);
            zLoc  = localZeroForWindow(r.gaps, mean(tt), r.zInit);
            iiLoc = iiRaw - zLoc;

            raw.(ct).wMean(fi, rep) = mean(ww);
            raw.(ct).wSd(fi, rep)   = std(ww, 0);
            raw.(ct).wMin(fi, rep)  = min(ww);
            raw.(ct).wMax(fi, rep)  = max(ww);
            raw.(ct).iMean(fi, rep) = mean(iiLoc);
            raw.(ct).iSd(fi, rep)   = std(iiLoc, 0);
            raw.(ct).iPeak(fi, rep) = max(abs(iiLoc));
        end
    end
end

% Build 116-row summary table
T = table(freqs, 'VariableNames', {'FreqHz'});
for ci = 1:3
    ct = cases{ci};
    T.([ct '_wMean'])   = mean(raw.(ct).wMean, 2);
    T.([ct '_wMeanSD']) = std(raw.(ct).wMean, 0, 2);
    T.([ct '_wSd'])     = mean(raw.(ct).wSd, 2);
    T.([ct '_wSdSD'])   = std(raw.(ct).wSd, 0, 2);
    T.([ct '_wMin'])    = mean(raw.(ct).wMin, 2);
    T.([ct '_wMinSD'])  = std(raw.(ct).wMin, 0, 2);
    T.([ct '_wMax'])    = mean(raw.(ct).wMax, 2);
    T.([ct '_iMean'])   = mean(raw.(ct).iMean, 2);
    T.([ct '_iSd'])     = mean(raw.(ct).iSd, 2);
    T.([ct '_iSdSD'])   = std(raw.(ct).iSd, 0, 2);
    T.([ct '_iPeak'])   = mean(raw.(ct).iPeak, 2);
    T.([ct '_iPeakSD']) = std(raw.(ct).iPeak, 0, 2);
end

% Transition frequencies (computed on mean curve AND per individual run)
% 1) Exact Hz where LAP u=+50% stops reversing (w_min > 0 permanently)
lastNegMean = find(T.LAP_u50_wMin <= 0, 1, 'last');
hzStopRevMean = freqs(min(nF, lastNegMean + 1));
hzStopRevReps = nan(1, 3);
for rep = 1:3
    k = find(raw.LAP_u50.wMin(:, rep) <= 0, 1, 'last');
    hzStopRevReps(rep) = freqs(min(nF, k + 1));
end

% 2) Exact peak heating Hz (argmax I_sd)
[maxIsdLap0, i0]   = max(T.LAP_u0_iSd);   hzPeakLap0  = freqs(i0);
[maxIsdLap50, i50] = max(T.LAP_u50_iSd);  hzPeakLap50 = freqs(i50);
[maxIsdSm50, is50] = max(T.SM_u50_iSd);   hzPeakSm50  = freqs(is50);

% 3) Exact Hz where LAP u=0% oscillation w_sd drops below 10 rad/s and 2 rad/s permanently
kGe10 = find(T.LAP_u0_wSd >= 10.0, 1, 'last');
hzBelow10 = freqs(min(nF, kGe10 + 1));
kGe2  = find(T.LAP_u0_wSd >= 2.0, 1, 'last');
if isempty(kGe2)
    hzBelow2 = freqs(1);
elseif kGe2 == nF
    hzBelow2 = NaN;  % still >= 2 rad/s at 120 Hz
else
    hzBelow2 = freqs(kGe2 + 1);
end
% Also check per-repeat for < 10 and < 2 rad/s
hzBelow10Reps = nan(1, 3);
hzBelow2Reps  = nan(1, 3);
for rep = 1:3
    k1 = find(raw.LAP_u0.wSd(:, rep) >= 10.0, 1, 'last');
    hzBelow10Reps(rep) = freqs(min(nF, k1 + 1));
    k2 = find(raw.LAP_u0.wSd(:, rep) >= 2.0, 1, 'last');
    if k2 < nF, hzBelow2Reps(rep) = freqs(k2 + 1); end
end

tr.hzStopRevMean = hzStopRevMean;
tr.hzStopRevReps = hzStopRevReps;
tr.hzPeakLap0    = hzPeakLap0;   tr.maxIsdLap0  = maxIsdLap0;
tr.hzPeakLap50   = hzPeakLap50;  tr.maxIsdLap50 = maxIsdLap50;
tr.hzPeakSm50    = hzPeakSm50;   tr.maxIsdSm50  = maxIsdSm50;
tr.hzBelow10     = hzBelow10;    tr.hzBelow10Reps = hzBelow10Reps;
tr.hzBelow2      = hzBelow2;     tr.hzBelow2Reps  = hzBelow2Reps;
tr.lap0WsdAt120  = T.LAP_u0_wSd(end);

res.table       = T;
res.raw         = raw;
res.freqs       = freqs;
res.transitions = tr;
end

function printExp4Summary(exp4)
tr = exp4.transitions;
T  = exp4.table;
fprintf('\n=== 5. EXPERIMENT 4: 1-Hz SWEEP 5..120 Hz (n = 3) ===\n');
fprintf('  LAP u=+50%% stops reversing (w_min > 0 permanently): %d Hz (reps: [%d, %d, %d] Hz)\n', ...
    tr.hzStopRevMean, tr.hzStopRevReps(1), tr.hzStopRevReps(2), tr.hzStopRevReps(3));
fprintf('  Peak heating (max I_sd): LAP u=0%% = %.2f A @ %d Hz | LAP u=+50%% = %.2f A @ %d Hz | SM u=+50%% = %.2f A @ %d Hz\n', ...
    tr.maxIsdLap0, tr.hzPeakLap0, tr.maxIsdLap50, tr.hzPeakLap50, tr.maxIsdSm50, tr.hzPeakSm50);
fprintf('  LAP u=0%% w_sd < 10 rad/s permanently: %d Hz (reps: [%d, %d, %d] Hz)\n', ...
    tr.hzBelow10, tr.hzBelow10Reps(1), tr.hzBelow10Reps(2), tr.hzBelow10Reps(3));
if isnan(tr.hzBelow2)
    fprintf('  LAP u=0%% w_sd <  2 rad/s permanently: > 120 Hz (at 120 Hz: %.2f rad/s)\n', tr.lap0WsdAt120);
else
    fprintf('  LAP u=0%% w_sd <  2 rad/s permanently: %d Hz (reps: [%g, %g, %g] Hz; at 120 Hz: %.2f rad/s)\n', ...
        tr.hzBelow2, tr.hzBelow2Reps(1), tr.hzBelow2Reps(2), tr.hzBelow2Reps(3), tr.lap0WsdAt120);
end
fprintf('  Selected Exp 4 checkpoints:\n');
fprintf('  %4s | %11s | %11s | %10s | %10s | %10s | %10s\n', ...
    'Hz', 'SM50_w', 'LAP50_w', 'LAP50_wMin', 'LAP0_wSd', 'LAP0_Isd', 'LAP50_Isd');
for f = [5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 100, 120]
    row = T(T.FreqHz == f, :);
    fprintf('  %4d | %5.1f+/-%4.1f | %5.1f+/-%4.1f | %+10.1f | %10.2f | %10.3f | %10.3f\n', ...
        f, row.SM_u50_wMean, row.SM_u50_wMeanSD, row.LAP_u50_wMean, row.LAP_u50_wMeanSD, ...
        row.LAP_u50_wMin, row.LAP_u0_wSd, row.LAP_u0_iSd, row.LAP_u50_iSd);
end
end

%% ========================================================================
%  6. MASTER TABLE 4.1 COMPARISON
%  ========================================================================
function T41 = buildTable41(exp1, exp2, exp3, exp4)
T1 = exp1.table;
T3 = exp3.summaryTable;
get3 = @(nm, col) T3.(col)(T3.Metric == nm);

r1_20k_50  = T1(T1.DutyPct == 50 & T1.FreqHz == 20000, :);
r1_200_0   = T1(T1.DutyPct == 0  & T1.FreqHz == 200, :);
r1_200_50  = T1(T1.DutyPct == 50 & T1.FreqHz == 200, :);
r1_50_50   = T1(T1.DutyPct == 50 & T1.FreqHz == 50, :);
r1_10_0    = T1(T1.DutyPct == 0  & T1.FreqHz == 10, :);
r1_5_0     = T1(T1.DutyPct == 0  & T1.FreqHz == 5, :);
r1_2130_0  = exp1.fftTable(exp1.fftTable.FreqHz == 2130, :);
r1_5070_0  = exp1.fftTable(exp1.fftTable.FreqHz == 5070, :);

rows = {
    'Exp1: 20 kHz u=+50% steady speed',           'rad/s',  sprintf('%.2f +/- %.2f', r1_20k_50.SM_wMean, r1_20k_50.SM_wMeanSD),   sprintf('%.2f +/- %.2f', r1_20k_50.LAP_wMean, r1_20k_50.LAP_wMeanSD),   sprintf('Droop SM-LAP = %+.2f rad/s', r1_20k_50.SpeedDroop_SM_LAP);
    'Exp1: 200 Hz u=0% deconvolved I_rms & P_rip','A (W)',  sprintf('Noise floor (%.3f A)', r1_200_0.SM_iSd),                       sprintf('%.2f A (%.1f W)', r1_200_0.LAP_iRmsTrue, r1_200_0.LAP_pRipW),  sprintf('Meas I_sd: %.3f vs %.4f A', r1_200_0.LAP_iSd, r1_200_0.SM_iSd);
    'Exp1: 200 Hz u=+50% deconvolved I_rms',      'A',      sprintf('%.2f +/- %.2f', r1_200_50.SM_iRmsTrue, r1_200_50.SM_iRmsTrueSD), sprintf('%.2f +/- %.2f', r1_200_50.LAP_iRmsTrue, r1_200_50.LAP_iRmsTrueSD), sprintf('LAP/SM = %.2fx', r1_200_50.Ratio_LAP_SM_Irms);
    'Exp1: 50 Hz u=+50% deconvolved I_rms',       'A',      sprintf('%.2f +/- %.2f', r1_50_50.SM_iRmsTrue, r1_50_50.SM_iRmsTrueSD),   sprintf('%.2f +/- %.2f', r1_50_50.LAP_iRmsTrue, r1_50_50.LAP_iRmsTrueSD),   sprintf('LAP/SM = %.2fx', r1_50_50.Ratio_LAP_SM_Irms);
    'Exp1: 10 Hz u=0% I_rms & AC copper loss',    'A (W)',  sprintf('0.007 A (0 W)'),                                              sprintf('%.2f A (%.1f W)', r1_10_0.LAP_iRmsTrue, r1_10_0.LAP_pRipW),    sprintf('Peak I = %.2f A', r1_10_0.LAP_iPeak);
    'Exp1: 5 Hz u=0% I_rms & AC copper loss',     'A (W)',  sprintf('0.007 A (0 W)'),                                              sprintf('%.2f A (%.1f W)', r1_5_0.LAP_iRmsTrue, r1_5_0.LAP_pRipW),      sprintf('Peak I = %.2f A', r1_5_0.LAP_iPeak);
    'Exp1: 2130 Hz u=0% aliased FFT peak (130Hz)','mA',     sprintf('%.2f (SNR %.1fx)', 1e3*r1_2130_0.SM_FftPkA, r1_2130_0.SM_SNR), sprintf('%.2f (SNR %.1fx)', 1e3*r1_2130_0.LAP_FftPkA, r1_2130_0.LAP_SNR), sprintf('Deconv I_rms = %.3f A', r1_2130_0.LAP_DeconvIrmsFromFftA);
    'Exp1: 5070 Hz u=0% aliased FFT peak (70Hz)', 'mA',     sprintf('%.2f (SNR %.1fx)', 1e3*r1_5070_0.SM_FftPkA, r1_5070_0.SM_SNR), sprintf('%.2f (SNR %.1fx)', 1e3*r1_5070_0.LAP_FftPkA, r1_5070_0.LAP_SNR), sprintf('Deconv I_rms = %.3f A', r1_5070_0.LAP_DeconvIrmsFromFftA);
    'Exp2: 20 kHz breakaway deadband (rev, fwd)', '%',      sprintf('[%+.0f, %+.0f]', exp2.metrics.f20000.SM.brkRev, exp2.metrics.f20000.SM.brkFwd), sprintf('[%+.0f, %+.0f]', exp2.metrics.f20000.LAP.brkRev, exp2.metrics.f20000.LAP.brkFwd), 'Stiction + dead-time loss';
    'Exp2: 2 kHz breakaway deadband (rev, fwd)',  '%',      sprintf('[%+.0f, %+.0f]', exp2.metrics.f2000.SM.brkRev, exp2.metrics.f2000.SM.brkFwd),   sprintf('[%+.0f, %+.0f]', exp2.metrics.f2000.LAP.brkRev, exp2.metrics.f2000.LAP.brkFwd),   'Reduced dead-time effect';
    'Exp2: 200 Hz breakaway deadband (rev, fwd)', '%',      sprintf('[%+.0f, %+.0f]', exp2.metrics.f200.SM.brkRev, exp2.metrics.f200.SM.brkFwd),     sprintf('[%+.0f, %+.0f]', exp2.metrics.f200.LAP.brkRev, exp2.metrics.f200.LAP.brkFwd),     'AC torque dither helps LAP';
    'Exp2: 20 kHz turning slope (|u|>=40%)',      'rad/s/%',sprintf('%.3f (R2=%.4f)', exp2.metrics.f20000.SM.slAll, exp2.metrics.f20000.SM.r2All),   sprintf('%.3f (R2=%.4f)', exp2.metrics.f20000.LAP.slAll, exp2.metrics.f20000.LAP.r2All),  'Near-identical gain';
    'Exp2: 200 Hz I_sd shape (0% vs peak)',       'A',      sprintf('M-shape: %.4f @0%%, %.3f @%+.0f%%', exp2.metrics.f200.smValley0A, exp2.metrics.f200.smPeakPosA, exp2.metrics.f200.smPeakPosU), sprintf('Dome: %.3f @0%%, %.3f @%+.0f%%', exp2.metrics.f200.lapDome0A, exp2.metrics.f200.lapDomeMaxA, exp2.metrics.f200.lapDomeMaxU), 'Exact textbook signature';
    'Exp3: +60%->-60% zero-crossing time (cmd)',  'ms',     sprintf('%.1f +/- %.1f', 1e3*get3('tZeroCmd','SM_Mean'), 1e3*get3('tZeroCmd','SM_SD')),  sprintf('%.1f +/- %.1f', 1e3*get3('tZeroCmd','LAP_Mean'), 1e3*get3('tZeroCmd','LAP_SD')), sprintf('Echo-ref: %.1f vs %.1f ms', 1e3*get3('tZeroEcho','SM_Mean'), 1e3*get3('tZeroEcho','LAP_Mean'));
    'Exp3: +60%->-60% 95% first-reach time (cmd)','ms',     sprintf('%.1f +/- %.1f', 1e3*get3('tReach95Cmd','SM_Mean'), 1e3*get3('tReach95Cmd','SM_SD')), sprintf('%.1f +/- %.1f', 1e3*get3('tReach95Cmd','LAP_Mean'), 1e3*get3('tReach95Cmd','LAP_SD')), sprintf('Post-overshoot settle: %.0f vs %.0f ms', 1e3*get3('tSettleCmd','SM_Mean'), 1e3*get3('tSettleCmd','LAP_Mean'));
    'Exp3: +60%->-60% peak plugging current',     'A',      sprintf('%.2f +/- %.2f', get3('iPlug','SM_Mean'), get3('iPlug','SM_SD')),                 sprintf('%.2f +/- %.2f', get3('iPlug','LAP_Mean'), get3('iPlug','LAP_SD')),                'Full bus + back-EMF reversal';
    'Exp3: -60%->0% active brake stop time (cmd)','ms',     sprintf('%.1f +/- %.1f', 1e3*get3('tStopCmd','SM_Mean'), 1e3*get3('tStopCmd','SM_SD')),   sprintf('%.1f +/- %.1f', 1e3*get3('tStopCmd','LAP_Mean'), 1e3*get3('tStopCmd','LAP_SD')),  'MDD20A SM actively brakes';
    'Exp3: -60%->0% peak braking current',        'A',      sprintf('%+.2f +/- %.2f', get3('iBrake','SM_Mean'), get3('iBrake','SM_SD')),              sprintf('%+.2f +/- %.2f', get3('iBrake','LAP_Mean'), get3('iBrake','LAP_SD')),             'Confirms SM low-side short';
    'Exp3: +35%->-35% ramp deadzone duration',    's',      sprintf('%.2f +/- %.2f', get3('tDeadDown','SM_Mean'), get3('tDeadDown','SM_SD')),         sprintf('%.2f +/- %.2f', get3('tDeadDown','LAP_Mean'), get3('tDeadDown','LAP_SD')),        sprintf('Ramp2 up max w: SM +%.1f vs LAP +%.1f', get3('ramp2MaxW','SM_Mean'), get3('ramp2MaxW','LAP_Mean'));
    'Exp4: LAP u=+50% reversal cessation',        'Hz',     'Never reverses (w_min > 0)',                                                              sprintf('%d Hz (reps: %d,%d,%d)', exp4.transitions.hzStopRevMean, exp4.transitions.hzStopRevReps(1), exp4.transitions.hzStopRevReps(2), exp4.transitions.hzStopRevReps(3)), 'Motor reverses every cycle below';
    'Exp4: Peak AC current heating (max I_sd)',   'A @ Hz', sprintf('%.2f A @ %d Hz (u=+50%%)', exp4.transitions.maxIsdSm50, exp4.transitions.hzPeakSm50), sprintf('%.2f A @ %d Hz (u=0%%); %.2f A @ %d Hz (u=+50%%)', exp4.transitions.maxIsdLap0, exp4.transitions.hzPeakLap0, exp4.transitions.maxIsdLap50, exp4.transitions.hzPeakLap50), 'Severe low-f thermal hazard';
    'Exp4: LAP u=0% w_sd < 10 / < 2 rad/s',       'Hz',     '0 rad/s (all freqs)',                                                                    sprintf('<10: %d Hz | <2: %s', exp4.transitions.hzBelow10, formatHzOrGT(exp4.transitions.hzBelow2)), sprintf('At 120 Hz: %.2f rad/s', exp4.transitions.lap0WsdAt120)
};

T41 = cell2table(rows, 'VariableNames', {'Metric', 'Unit', 'SM', 'LAP', 'Notes'});
end

function s = formatHzOrGT(v)
if isnan(v), s = '>120 Hz'; else, s = sprintf('%d Hz', v); end
end

%% ========================================================================
%  7. PUBLICATION-GRADE FIGURES (300 DPI, REPORT_FIGURES.M STYLE)
%  ========================================================================
function file = makeFig01Exp1(exp1, cfg, P)
T0  = exp1.table(exp1.table.DutyPct == 0, :);
T50 = exp1.table(exp1.table.DutyPct == 50, :);
f   = T0.FreqHz;

fig = newFig('fig_01_exp1_freq_sweep', 23, 16.5);
tl  = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) u = 0%: Deconvolved I_rms & AC copper loss P_rip vs f
ax = nexttile(tl); styleAxes(ax, P);
xregion(ax, 5, 70, 'FaceColor', P.warnBand, 'FaceAlpha', 0.55, 'EdgeColor', 'none');
validL0 = ~isnan(T0.LAP_iRmsTrue);
h1 = plotBand(ax, f(validL0), T0.LAP_iRmsTrue(validL0), T0.LAP_iRmsTrueSD(validL0), P.orange, '-', 'o', 1.6, 4.2);
h2 = plot(ax, f, T0.LAP_iSd, '--', 'Color', P.orange, 'LineWidth', 1.0);
h3 = plot(ax, f, T0.SM_iSd, '-s', 'Color', P.blue, 'LineWidth', 1.3, 'MarkerSize', 3.5, 'MarkerFaceColor', P.blue, 'MarkerEdgeColor', 'w');
set(ax, 'XScale', 'log', 'YScale', 'log', 'XLim', [4 25000], 'YLim', [0.004 12]);
setFreqTicks(ax);
ylabel(ax, 'AC Current Ripple (A rms)');
xlabel(ax, 'PWM Frequency (Hz)');
yyaxis(ax, 'right');
ax.YColor = P.red;
h4 = plot(ax, f(validL0), T0.LAP_pRipW(validL0), ':^', 'Color', P.red, 'LineWidth', 1.2, 'MarkerSize', 3.8, 'MarkerFaceColor', P.red);
set(ax, 'YScale', 'log', 'YLim', [0.01 120]);
ylabel(ax, 'LAP AC Copper Loss P_{rip} (W)');
yyaxis(ax, 'left');
legend(ax, [h1 h2 h3 h4], {'LAP I_{rms,true} (deconv.)', 'LAP I_{sd} (boxcar)', 'SM I_{sd} (noise floor)', 'LAP P_{rip} = I^2R_a (right)'}, ...
    'Location', 'northeast', 'Box', 'off', 'FontSize', 7.4);
panelTitle(ax, P, '(a) Zero-command holding ripple & copper loss (u = 0%)', ...
    'Deconv. I_{rms,true} & P_{rip} (R_a=2.30 \Omega; 560/440 Hz: n=2, R1 excl.)');

% (b) u = +50%: Deconvolved I_rms_true (LAP vs SM) & LAP/SM ratio
ax = nexttile(tl); styleAxes(ax, P);
xregion(ax, 5, 70, 'FaceColor', P.warnBand, 'FaceAlpha', 0.55, 'EdgeColor', 'none');
vS50 = ~isnan(T50.SM_iRmsTrue);
vL50 = ~isnan(T50.LAP_iRmsTrue);
h1 = plotBand(ax, f(vL50), T50.LAP_iRmsTrue(vL50), T50.LAP_iRmsTrueSD(vL50), P.orange, '-', 'o', 1.6, 4.2);
h2 = plotBand(ax, f(vS50), T50.SM_iRmsTrue(vS50), T50.SM_iRmsTrueSD(vS50), P.blue, '-', 's', 1.6, 4.0);
h3 = plot(ax, f, T50.LAP_iSd, '--', 'Color', P.orange, 'LineWidth', 0.9);
h4 = plot(ax, f, T50.SM_iSd, '--', 'Color', P.blue, 'LineWidth', 0.9);
set(ax, 'XScale', 'log', 'YScale', 'log', 'XLim', [4 25000], 'YLim', [0.05 12]);
setFreqTicks(ax);
ylabel(ax, 'AC Current Ripple (A rms)');
xlabel(ax, 'PWM Frequency (Hz)');
yyaxis(ax, 'right');
ax.YColor = P.purple;
vRat = ~isnan(T50.Ratio_LAP_SM_Irms);
h5 = plot(ax, f(vRat), T50.Ratio_LAP_SM_Irms(vRat), '-d', 'Color', P.purple, 'LineWidth', 1.2, 'MarkerSize', 3.6, 'MarkerFaceColor', P.purple);
yline(ax, 2.0, ':', 'Color', P.purple, 'LineWidth', 0.8);
ylim(ax, [0.5 3.5]);
ylabel(ax, 'LAP / SM Ripple Ratio');
yyaxis(ax, 'left');
legend(ax, [h1 h2 h3 h4 h5], {'LAP I_{rms,true}', 'SM I_{rms,true}', 'LAP I_{sd} (meas)', 'SM I_{sd} (meas)', 'LAP/SM ratio (right, 2x ref)'}, ...
    'Location', 'northeast', 'Box', 'off', 'FontSize', 7.3);
panelTitle(ax, P, '(b) Running AC current ripple & LAP/SM ratio (u = +50%)', ...
    'Deconvolved where I_{sd} > 2x noise floor; LAP/SM = 1.23x-1.81x (240-5 Hz)');

% (c) u = +50%: Mean speed & 20 kHz speed droop vs frequency
ax = nexttile(tl); styleAxes(ax, P);
xregion(ax, 5, 70, 'FaceColor', P.warnBand, 'FaceAlpha', 0.55, 'EdgeColor', 'none');
h1 = plotBand(ax, f, T50.SM_wMean, T50.SM_wMeanSD, P.blue, '-', 's', 1.6, 4.2);
h2 = plotBand(ax, f, T50.LAP_wMean, T50.LAP_wMeanSD, P.orange, '-', 'o', 1.6, 4.2);
set(ax, 'XScale', 'log', 'XLim', [4 25000], 'YLim', [45 125]);
setFreqTicks(ax);
ylabel(ax, 'Mean Angular Velocity (rad/s)');
xlabel(ax, 'PWM Frequency (Hz)');
r20k = T50(T50.FreqHz == 20000, :);
r2k  = T50(T50.FreqHz == 2130, :);
droopLap = r2k.LAP_wMean - r20k.LAP_wMean;
droopSm  = r2k.SM_wMean  - r20k.SM_wMean;
text(ax, 18000, 108, ...
    {'2.1 kHz \rightarrow 20 kHz droop:', sprintf('LAP: -%.1f rad/s | SM: %+.1f rad/s', droopLap, -droopSm)}, ...
    'FontSize', 7.6, 'Color', P.ink, 'HorizontalAlignment', 'right', 'BackgroundColor', 'w', 'Margin', 2);
legend(ax, [h1 h2], {'Sign-Magnitude (SM)', 'Locked Anti-Phase (LAP)'}, 'Location', 'southwest', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, '(c) Mean shaft speed vs PWM frequency (u = +50%)', ...
    'Mean \pm 1 SD (n = 3); LAP droops -13.1 rad/s above 2 kHz, SM stays flat');

% (d) Shaft speed oscillation w_sd vs frequency + forbidden zone (< 70 Hz)
ax = nexttile(tl); styleAxes(ax, P);
xregion(ax, 5, 70, 'FaceColor', P.warnBand, 'FaceAlpha', 0.55, 'EdgeColor', 'none');
xline(ax, 70, '--', 'Color', P.red, 'LineWidth', 1.0);
h1 = plotBand(ax, f, T0.LAP_wSd, T0.LAP_wSdSD, P.red, '-', '^', 1.5, 4.0);
h2 = plotBand(ax, f, T50.LAP_wSd, T50.LAP_wSdSD, P.orange, '-', 'o', 1.6, 4.0);
h3 = plotBand(ax, f, T50.SM_wSd, T50.SM_wSdSD, P.blue, '-', 's', 1.5, 4.0);
set(ax, 'XScale', 'log', 'YScale', 'log', 'XLim', [4 25000], 'YLim', [0.3 320]);
setFreqTicks(ax);
ylabel(ax, 'Shaft Speed Oscillation, \omega_{sd} (rad/s)');
xlabel(ax, 'PWM Frequency (Hz)');
text(ax, 65, 210, {'<70 Hz forbidden', 'zone'}, 'FontSize', 7.5, 'Color', P.red, ...
    'HorizontalAlignment', 'right', 'FontWeight', 'bold');
legend(ax, [h1 h2 h3], {'LAP (u = 0%)', 'LAP (u = +50%)', 'SM (u = +50%)'}, 'Location', 'southwest', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, '(d) Mechanical shaft speed ripple vs PWM frequency', ...
    'Mean \pm 1 SD (n = 3); LAP u = 0% shakes violently below 70 Hz');

file = saveFig(fig, cfg.figDir, 'fig_01_exp1_freq_sweep');
end

function file = makeFig02Exp2(exp2, cfg, P)
T = exp2.table;
freqs = exp2.freqs;

fig = newFig('fig_02_exp2_duty_sweep', 26, 16);
tl  = tiledlayout(fig, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');

% Top row: omega(u) +/- SD at 200, 2000, 20000 Hz
tags = {'(a)', '(b)', '(c)'};
for fi = 1:3
    f  = freqs(fi);
    Tf = T(T.FreqHz == f, :);
    ftag = sprintf('f%d', f);
    mS = exp2.metrics.(ftag).SM;
    mL = exp2.metrics.(ftag).LAP;

    ax = nexttile(tl, fi); styleAxes(ax, P);
    xregion(ax, mL.brkRev, mL.brkFwd, 'FaceColor', P.band, 'FaceAlpha', 0.9, 'EdgeColor', 'none');
    yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    xline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    h1 = plotBand(ax, Tf.DutyPct, Tf.SM_wMean, Tf.SM_wMeanSD, P.blue, '-', 's', 1.5, 3.6);
    h2 = plotBand(ax, Tf.DutyPct, Tf.LAP_wMean, Tf.LAP_wMeanSD, P.orange, '-', 'o', 1.5, 3.6);
    xlim(ax, [-104 104]); ylim(ax, [-220 220]);
    xticks(ax, -100:40:100);
    xlabel(ax, 'Duty Command u (%)');
    if fi == 1, ylabel(ax, 'Steady Speed \omega (rad/s)'); end
    if fi == 1
        legend(ax, [h1 h2], {'SM', 'LAP'}, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8);
    end
    panelTitle(ax, P, sprintf('%s Speed vs duty at %s', tags{fi}, freqLabel(f)), ...
        sprintf('Deadband: SM [%+.0f,%+.0f]%%, LAP [%+.0f,%+.0f]%%', mS.brkRev, mS.brkFwd, mL.brkRev, mL.brkFwd));
end

% (d) 200 Hz I_sd(u): M-shape (SM) vs dome (LAP)
Tf200 = T(T.FreqHz == 200, :);
ax = nexttile(tl, 4); styleAxes(ax, P);
h1 = plotBand(ax, Tf200.DutyPct, Tf200.SM_iSd, Tf200.SM_iSdSD, P.blue, '-', 's', 1.5, 3.8);
h2 = plotBand(ax, Tf200.DutyPct, Tf200.LAP_iSd, Tf200.LAP_iSdSD, P.orange, '-', 'o', 1.5, 3.8);
xlim(ax, [-104 104]); xticks(ax, -100:40:100);
ylim(ax, [0 1.48]);
xlabel(ax, 'Duty Command u (%)');
ylabel(ax, 'Measured Current Ripple I_{sd} (A)');
legend(ax, [h1 h2], {'SM (M-shape, zero at u=0%)', 'LAP (dome, max at u=0%)'}, 'Location', 'north', 'Box', 'off', 'FontSize', 7.6);
panelTitle(ax, P, '(d) Current ripple signature at 200 Hz', ...
    sprintf('SM valley %.3f A (@0%%); LAP peak %.2f A (@0%%)', ...
    exp2.metrics.f200.smValley0A, exp2.metrics.f200.lapDome0A));

% (e) Deadband zoom of I_mean(u) at 20 kHz vs 2 kHz (2x dead-time + DIR skew loss)
Tf20k = T(T.FreqHz == 20000, :);
Tf2k  = T(T.FreqHz == 2000, :);
dz    = abs(Tf20k.DutyPct) <= 24;
ax = nexttile(tl, 5); styleAxes(ax, P);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
xline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h1 = plotBand(ax, Tf20k.DutyPct(dz), Tf20k.SM_iMean(dz), Tf20k.SM_iMeanSD(dz), P.blue, '-', 's', 1.5, 3.8);
h2 = plotBand(ax, Tf20k.DutyPct(dz), Tf20k.LAP_iMean(dz), Tf20k.LAP_iMeanSD(dz), P.orange, '-', 'o', 1.5, 3.8);
h3 = plot(ax, Tf2k.DutyPct(dz), Tf2k.LAP_iMean(dz), '--^', 'Color', P.purple, 'LineWidth', 1.1, 'MarkerSize', 3.4);
xlim(ax, [-26 26]); xticks(ax, -24:8:24); ylim(ax, [-1.55 1.55]);
text(ax, 24, -0.78, {'LAP @20 kHz:', sprintf('I(0%%) = %.3f A', exp2.metrics.f20000.LAP.iAt0), ...
    '\DeltaI(+20%) = -0.36 A', '(-0.83 V loss)'}, ...
    'FontSize', 7.2, 'Color', P.ink, 'HorizontalAlignment', 'right', 'BackgroundColor', 'w', 'Margin', 2);
xlabel(ax, 'Duty Command u (%)');
ylabel(ax, 'Stalled Mean Current I_{mean} (A)');
legend(ax, [h1 h2 h3], {'SM (20 kHz)', 'LAP (20 kHz)', 'LAP (2 kHz ref)'}, 'Location', 'northwest', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, '(e) Stalled deadband I_{mean}(u) at 20 kHz', ...
    '2x dead-time + DIR skew cuts LAP torque current');

% (f) Speed difference omega_SM - omega_LAP vs duty at all 3 frequencies
ax = nexttile(tl, 6); styleAxes(ax, P);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.8);
xline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
cols = {P.green, P.purple, P.red};
mkrs = {'^', 'd', 'o'};
h = gobjects(3, 1);
for fi = 1:3
    Tf = T(T.FreqHz == freqs(fi), :);
    h(fi) = plot(ax, Tf.DutyPct, Tf.DeltaW_SM_LAP, ['-' mkrs{fi}], 'Color', cols{fi}, ...
        'LineWidth', 1.4, 'MarkerSize', 3.6, 'MarkerFaceColor', cols{fi}, 'MarkerEdgeColor', 'w');
end
xlim(ax, [-104 104]); xticks(ax, -100:40:100);
xlabel(ax, 'Duty Command u (%)');
ylabel(ax, 'Speed Difference \omega_{SM} - \omega_{LAP} (rad/s)');
legend(ax, h, {'200 Hz', '2 kHz', '20 kHz'}, 'Location', 'southeast', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, '(f) Speed difference (\omega_{SM} - \omega_{LAP}) vs duty', ...
    '20 kHz shifts +20 rad/s vs 2 kHz for u > 0');

file = saveFig(fig, cfg.figDir, 'fig_02_exp2_duty_sweep');
end

function file = makeFig03Exp3(exp3, cfg, P)
trS = exp3.traces.SM;
trL = exp3.traces.LAP;
t   = trS.t;

fig = newFig('fig_03_exp3_dynamics', 23, 16.5);
tl  = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) Reversal & Active Brake speed trace (t = 4.5..9.5 s)
ax = nexttile(tl); styleAxes(ax, P);
m = (t >= 4.5 & t <= 9.5);
xline(ax, 5.0, '--', 'Color', P.muted, 'LineWidth', 0.9);
xline(ax, 8.0, '--', 'Color', P.muted, 'LineWidth', 0.9);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h1 = plotRibbon(ax, t(m), trS.wMean(m), trS.wSd(m), P.blue, 1.6);
h2 = plotRibbon(ax, t(m), trL.wMean(m), trL.wSd(m), P.orange, 1.6);
xlim(ax, [4.5 9.5]); ylim(ax, [-125 130]);
text(ax, 5.08, 106, {'+60% \rightarrow -60%', 'reversal'}, 'FontSize', 7.5, 'Color', P.ink2);
text(ax, 8.08, 106, {'-60% \rightarrow 0%', 'active brake'}, 'FontSize', 7.5, 'Color', P.ink2);
xlabel(ax, 'Time (s)'); ylabel(ax, 'Angular Velocity \omega (rad/s)');
legend(ax, [h1 h2], {'SM (\pm1 SD, n=3)', 'LAP (\pm1 SD, n=3)'}, 'Location', 'southeast', 'Box', 'off', 'FontSize', 7.8);
panelTitle(ax, P, '(a) Step reversal & active braking velocity (20 kHz)', ...
    'Both SM and LAP reverse in ~17 ms and brake cleanly in ~35 ms');

% (b) Plugging & active-braking current spikes (t = 4.8..8.8 s)
ax = nexttile(tl); styleAxes(ax, P);
m = (t >= 4.8 & t <= 8.8);
xline(ax, 5.0, '--', 'Color', P.muted, 'LineWidth', 0.9);
xline(ax, 8.0, '--', 'Color', P.muted, 'LineWidth', 0.9);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h1 = plotRibbon(ax, t(m), trS.iMean(m), trS.iSd(m), P.blue, 1.5);
h2 = plotRibbon(ax, t(m), trL.iMean(m), trL.iSd(m), P.orange, 1.5);
% Show tail-zeroed LAP 20 kHz idle reference (-0.122 A, matching Fig 2e) on post-stop window
iLapTail = exp3.summaryTable.LAP_Mean(exp3.summaryTable.Metric == "iPostEnd");
plot(ax, [8.10 8.80], [iLapTail iLapTail], ':', 'Color', P.ink, 'LineWidth', 1.1);
xlim(ax, [4.8 8.8]); ylim(ax, [-5.6 3.5]);
text(ax, 5.15, -4.6, {'Plugging spike', '(-4.4 A SM, -4.0 A LAP)'}, 'FontSize', 7.4, 'Color', P.ink2);
text(ax, 7.90, 2.1, {'Active-brake spike', '(SM +1.15 A, LAP +0.69 A)'}, 'FontSize', 7.4, 'Color', P.ink2, 'HorizontalAlignment', 'right');
text(ax, 8.74, -3.55, {'Post-stop LAP (t > 8.1 s):', ...
    sprintf('Tail-zeroed = %.3f A (20 kHz skew)', iLapTail), ...
    '(matches Fig 2e; trace adds Hall shift)'}, ...
    'FontSize', 7.1, 'Color', P.ink, 'HorizontalAlignment', 'right', 'BackgroundColor', 'w', 'Margin', 2);
xlabel(ax, 'Time (s)'); ylabel(ax, 'Armature Current I (A)');
legend(ax, [h1 h2], {'SM', 'LAP'}, 'Location', 'northwest', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, '(b) Plugging & active-braking current transients (20 kHz)', ...
    'Positive braking spike at t = 8.0 s confirms MDD20A SM active braking');

% (c) Smooth +-35% ramp time trace (t = 10.5..21.2 s)
ax = nexttile(tl); styleAxes(ax, P);
m = (t >= 10.5 & t <= 21.2);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
xline(ax, 11.0, ':', 'Color', P.muted, 'LineWidth', 0.8);
xline(ax, 16.0, ':', 'Color', P.muted, 'LineWidth', 0.8);
h1 = plotRibbon(ax, t(m), trS.wMean(m), trS.wSd(m), P.blue, 1.6);
h2 = plotRibbon(ax, t(m), trL.wMean(m), trL.wSd(m), P.orange, 1.6);
xlim(ax, [10.5 21.2]); ylim(ax, [-55 68]);
xlabel(ax, 'Time (s)'); ylabel(ax, 'Angular Velocity \omega (rad/s)');
yyaxis(ax, 'right');
ax.YColor = P.muted;
h3 = plot(ax, t(m), trS.u(m), '--', 'Color', P.muted, 'LineWidth', 1.0);
ylim(ax, [-45 55]); ylabel(ax, 'Commanded Duty u (%)');
yyaxis(ax, 'left');
text(ax, 19.3, -24, {'LAP fails forward', 'breakaway on up-ramp'}, 'FontSize', 7.5, ...
    'Color', P.orange, 'HorizontalAlignment', 'center', 'FontWeight', 'bold', 'BackgroundColor', 'w', 'Margin', 2);
legend(ax, [h1 h2 h3], {'SM \omega(t)', 'LAP \omega(t)', 'Duty u(t) (right)'}, 'Location', 'southwest', 'Box', 'off', 'FontSize', 7.8);
panelTitle(ax, P, '(c) Smooth \pm35% ramp response (t = 11-21 s, 14%/s)', ...
    'Mean \pm 1 SD (n = 3); 2x dead-time keeps LAP stalled on up-ramp');

% (d) Zero-crossing hysteresis loop omega vs u (t = 11..20.995 s, excludes step-99 end jump)
ax = nexttile(tl); styleAxes(ax, P);
mDown = (t >= 11.0 & t <= 15.995);
mUp   = (t >= 16.0 & t <= 20.995);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
xline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h1 = plot(ax, trS.u(mDown), trS.wMean(mDown), '-', 'Color', P.blue, 'LineWidth', 1.6);
h2 = plot(ax, trS.u(mUp),   trS.wMean(mUp),   '--', 'Color', P.blue, 'LineWidth', 1.3);
h3 = plot(ax, trL.u(mDown), trL.wMean(mDown), '-', 'Color', P.orange, 'LineWidth', 1.6);
h4 = plot(ax, trL.u(mUp),   trL.wMean(mUp),   '--', 'Color', P.orange, 'LineWidth', 1.3);
xlim(ax, [-37 37]); ylim(ax, [-55 62]);
xlabel(ax, 'Commanded Duty u (%)'); ylabel(ax, 'Angular Velocity \omega (rad/s)');
legend(ax, [h1 h2 h3 h4], {'SM down (+35\rightarrow-35%)', 'SM up (-35\rightarrow+35%)', ...
    'LAP down (+35\rightarrow-35%)', 'LAP up (-35\rightarrow+35%)'}, 'Location', 'northwest', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, '(d) Zero-crossing hysteresis loop (\omega vs u at 20 kHz)', ...
    'Coulomb stiction deadzone; LAP shifts wider on forward branch');

file = saveFig(fig, cfg.figDir, 'fig_03_exp3_dynamics');
end

function file = makeFig04Exp4(exp4, dataDir, cal, cfg, P)
T  = exp4.table;
f  = T.FreqHz;
tr = exp4.transitions;

fig = newFig('fig_04_exp4_1hz_sweep', 23, 16.5);
tl  = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');

% (a) 1-Hz mean speed +/- SD (5..120 Hz)
ax = nexttile(tl); styleAxes(ax, P);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h1 = plotRibbon(ax, f, T.SM_u50_wMean, T.SM_u50_wMeanSD, P.blue, 1.5);
h2 = plotRibbon(ax, f, T.LAP_u50_wMean, T.LAP_u50_wMeanSD, P.orange, 1.5);
h3 = plotRibbon(ax, f, T.LAP_u0_wMean, T.LAP_u0_wMeanSD, P.red, 1.3);
h4 = plot(ax, f, T.LAP_u50_wMin, ':', 'Color', P.orange, 'LineWidth', 1.1);
xline(ax, tr.hzStopRevMean, '--', 'Color', P.ink2, 'LineWidth', 0.9);
text(ax, tr.hzStopRevMean + 2.5, -72, {'LAP u=+50% stops', sprintf('reversing: %d Hz', tr.hzStopRevMean)}, ...
    'FontSize', 7.5, 'Color', P.ink, 'BackgroundColor', 'w', 'Margin', 2);
xlim(ax, [5 120]); ylim(ax, [-210 155]);
xlabel(ax, 'PWM Frequency (Hz)'); ylabel(ax, 'Angular Velocity \omega (rad/s)');
legend(ax, [h1 h2 h3 h4], {'SM u=+50% (mean)', 'LAP u=+50% (mean)', 'LAP u=0% (mean)', 'LAP u=+50% (\omega_{min})'}, ...
    'Location', 'southeast', 'Box', 'off', 'FontSize', 7.4);
panelTitle(ax, P, '(a) 1-Hz sweep: mean speed & reversal boundary (5-120 Hz)', ...
    sprintf('Mean \\pm 1 SD (n = 3); LAP u=+50%% reverses every cycle below %d Hz', tr.hzStopRevMean));

% (b) 1-Hz shaft speed oscillation w_sd
ax = nexttile(tl); styleAxes(ax, P);
yline(ax, 10, ':', 'Color', P.muted, 'LineWidth', 0.8);
yline(ax, 2, ':', 'Color', P.muted, 'LineWidth', 0.8);
xline(ax, tr.hzBelow10, '--', 'Color', P.red, 'LineWidth', 0.9);
h1 = plotRibbon(ax, f, T.LAP_u0_wSd, T.LAP_u0_wSdSD, P.red, 1.5);
h2 = plotRibbon(ax, f, T.LAP_u50_wSd, T.LAP_u50_wSdSD, P.orange, 1.5);
h3 = plotRibbon(ax, f, T.SM_u50_wSd, T.SM_u50_wSdSD, P.blue, 1.5);
set(ax, 'YScale', 'log', 'XLim', [5 120], 'YLim', [0.8 260]);
text(ax, tr.hzBelow10 - 2.5, 130, {'LAP u=0% <10 rad/s', sprintf('at %d Hz', tr.hzBelow10)}, ...
    'FontSize', 7.5, 'Color', P.red, 'HorizontalAlignment', 'right', 'BackgroundColor', 'w', 'Margin', 2);
text(ax, 118, 11.8, '10 rad/s', 'FontSize', 7, 'Color', P.muted, 'HorizontalAlignment', 'right');
text(ax, 118, 2.35, '2 rad/s', 'FontSize', 7, 'Color', P.muted, 'HorizontalAlignment', 'right');
xlabel(ax, 'PWM Frequency (Hz)'); ylabel(ax, 'Speed Oscillation \omega_{sd} (rad/s)');
legend(ax, [h1 h2 h3], {'LAP u = 0%', 'LAP u = +50%', 'SM u = +50%'}, 'Location', 'southwest', 'Box', 'off', 'FontSize', 8);
panelTitle(ax, P, '(b) 1-Hz sweep: shaft oscillation amplitude (5-120 Hz)', ...
    sprintf('Monotonic decay; LAP u = 0%% drops <10 rad/s at %d Hz (7.97 at 120 Hz)', tr.hzBelow10));

% (c) 1-Hz current ripple I_sd & peak current I_peak
ax = nexttile(tl); styleAxes(ax, P);
h1 = plotRibbon(ax, f, T.LAP_u0_iSd, T.LAP_u0_iSdSD, P.red, 1.5);
h2 = plotRibbon(ax, f, T.LAP_u50_iSd, T.LAP_u50_iSdSD, P.orange, 1.5);
h3 = plotRibbon(ax, f, T.SM_u50_iSd, T.SM_u50_iSdSD, P.blue, 1.5);
h4 = plot(ax, f, T.LAP_u0_iPeak, ':', 'Color', P.red, 'LineWidth', 1.1);
xlim(ax, [5 120]); ylim(ax, [0 9.6]);
text(ax, 28, 8.2, {sprintf('Peak I_{sd}: %.2f A @ %d Hz', tr.maxIsdLap0, tr.hzPeakLap0), '(LAP u=0%)'}, ...
    'FontSize', 7.5, 'Color', P.red, 'FontWeight', 'bold', 'BackgroundColor', 'w', 'Margin', 2);
xlabel(ax, 'PWM Frequency (Hz)'); ylabel(ax, 'Current Ripple I_{sd} & Peak (A)');
legend(ax, [h1 h2 h3 h4], {'LAP u=0% I_{sd}', 'LAP u=+50% I_{sd}', 'SM u=+50% I_{sd}', 'LAP u=0% I_{peak}'}, ...
    'Location', 'northeast', 'Box', 'off', 'FontSize', 7.5);
panelTitle(ax, P, '(c) 1-Hz sweep: current ripple & thermal peak (5-120 Hz)', ...
    'Severe low-frequency AC current peaking at 23-29 Hz');

% (d) Zoomed time-domain speed waveforms at 5 Hz, 25 Hz, 100 Hz (LAP vs SM, u=+50%)
ax = nexttile(tl); styleAxes(ax, P);
rSM   = loadRun(fullfile(dataDir, 'SM_Exp4_Slider1Hz_u50_1.mat'), cal);
rLAP5 = loadRun(fullfile(dataDir, 'LAP_Exp4_Slider1Hz_u50_1.mat'), cal);
rLAP0 = loadRun(fullfile(dataDir, 'LAP_Exp4_Slider1Hz_u0_1.mat'), cal);

snapFreqs = [5, 25, 100];
offsets   = [0, 240, 480];
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
hS = gobjects(1); hL5 = gobjects(1); hL0 = gobjects(1);
for k = 1:3
    sidK = snapFreqs(k) - 4;  % step_id = 1 is 5 Hz
    [tsS, wsS]   = grab200ms(rSM, sidK);
    [tsL5, wsL5] = grab200ms(rLAP5, sidK);
    [tsL0, wsL0] = grab200ms(rLAP0, sidK);
    xregion(ax, offsets(k), offsets(k) + 200, 'FaceColor', P.band, 'FaceAlpha', 0.45, 'EdgeColor', 'none');
    hS  = plot(ax, offsets(k) + tsS,  wsS,  '-', 'Color', P.blue, 'LineWidth', 1.3);
    hL5 = plot(ax, offsets(k) + tsL5, wsL5, '-', 'Color', P.orange, 'LineWidth', 1.3);
    hL0 = plot(ax, offsets(k) + tsL0, wsL0, '-', 'Color', P.red, 'LineWidth', 1.0);
    text(ax, offsets(k) + 100, 244, sprintf('%d Hz', snapFreqs(k)), 'FontSize', 8.2, 'FontWeight', 'bold', ...
        'Color', P.ink, 'HorizontalAlignment', 'center');
end
xlim(ax, [0 680]); ylim(ax, [-225 268]);
xticks(ax, [0 100 200 240 340 440 480 580 680]);
xticklabels(ax, {'0','100','200','0','100','200','0','100','200'});
xlabel(ax, 'Window Time (ms)  [three 200 ms steady snapshots]');
ylabel(ax, 'Shaft Speed \omega (rad/s)');
legend(ax, [hS hL5 hL0], {'SM u=+50%', 'LAP u=+50%', 'LAP u=0%'}, 'Location', 'southeast', 'Box', 'off', 'FontSize', 7.8);
panelTitle(ax, P, '(d) Time-domain speed waveforms at 5, 25, and 100 Hz', ...
    'Direct shaft reversal at 5 & 25 Hz in LAP; smooth rotation by 100 Hz');

file = saveFig(fig, cfg.figDir, 'fig_04_exp4_1hz_sweep');
end

function [tMs, w] = grab200ms(r, sidTarget)
mk = (r.stepId == sidTarget & r.isSteady > 0.5);
tt = r.t(mk);
ww = r.w(mk);
n  = min(201, numel(tt));
tMs = (tt(1:n) - tt(1)) * 1000;
w   = ww(1:n);
end

%% ========================================================================
%  PLOT STYLE HELPERS (MATCHING Scripts/report_figures.m)
%  ========================================================================
function P = palette()
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
P.ink      = hex('#0b0b0b');
P.ink2     = hex('#52514e');
P.muted    = hex('#898781');
P.grid     = hex('#e1e0d9');
P.axis     = hex('#c3c2b7');
P.band     = hex('#f0efec');
P.warnBand = hex('#fde8e2');
P.blue     = hex('#2a78d6');
P.orange   = hex('#eb6834');
P.red      = hex('#c93838');
P.purple   = hex('#6250d6');
P.green    = hex('#1baf7a');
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

function panelTitle(ax, P, mainText, subText)
title(ax, mainText, 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', P.ink);
ax.TitleHorizontalAlignment = 'left';
if nargin > 3 && ~isempty(subText)
    subtitle(ax, subText, 'FontSize', 7.8, 'Color', P.ink2);
end
end

function setFreqTicks(ax)
tk = [5 10 25 50 100 200 500 1000 2000 5000 10000 20000];
lb = {'5','10','25','50','100','200','500','1k','2k','5k','10k','20k'};
set(ax, 'XTick', tk, 'XTickLabel', lb, 'XTickLabelRotation', 0);
end

function h = plotBand(ax, x, y, sd, col, ls, mk, lw, ms)
x = x(:); y = y(:); sd = sd(:);
[x, ord] = sort(x); y = y(ord); sd = sd(ord);
lo = y - sd; hi = y + sd;
if strcmp(get(ax, 'YScale'), 'log')
    lo = max(lo, 1e-4);
end
fill(ax, [x; flipud(x)], [lo; flipud(hi)], col, 'FaceAlpha', 0.16, 'EdgeColor', 'none', 'HandleVisibility', 'off');
h = plot(ax, x, y, [ls mk], 'Color', col, 'LineWidth', lw, 'MarkerSize', ms, ...
    'MarkerFaceColor', col, 'MarkerEdgeColor', 'w');
end

function h = plotRibbon(ax, x, y, sd, col, lw)
x = x(:); y = y(:); sd = sd(:);
lo = y - sd; hi = y + sd;
if strcmp(get(ax, 'YScale'), 'log')
    lo = max(lo, 1e-4);
end
fill(ax, [x; flipud(x)], [lo; flipud(hi)], col, 'FaceAlpha', 0.18, 'EdgeColor', 'none', 'HandleVisibility', 'off');
h = plot(ax, x, y, '-', 'Color', col, 'LineWidth', lw);
end

function file = saveFig(fig, figDir, name)
file = fullfile(figDir, [name '.png']);
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);
end

function s = freqLabel(f)
if f >= 1000
    s = sprintf('%g kHz', f / 1000);
else
    s = sprintf('%g Hz', f);
end
end

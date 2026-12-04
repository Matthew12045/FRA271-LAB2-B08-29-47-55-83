function out = plot_deadband_comparison(dataDir, figDir)
%PLOT_DEADBAND_COMPARISON  2x2 SM vs LAP deadband analysis figure rendered
%in the classic high-contrast MATLAB lab style (matlab-plotting-style).
%
%   out = plot_deadband_comparison() loads Exp 2 & Exp 3 summary CSVs from
%   ../Figures/round1/lap_sm_compare/ and the 6 matched 20 kHz dynamic recordings
%   (SM_Exp3_Dyn_20000Hz_1..3.mat & LAP_Exp3_Dyn_20000Hz_1..3.mat) from
%   ../Data/LAP_SM_Compare/, then exports:
%     ../Figures/round1/lap_sm_compare/fig_05_deadband_sm_vs_lap.png (300 dpi)

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir)
    cand1 = data_session_dir('LAP_SM_Compare', '2026-11-20');
    cand2 = fullfile(here, '..', 'Data', 'LAP_SM_Compare');
    if exist(cand1, 'dir')
        dataDir = cand1;
    else
        dataDir = cand2;
    end
end
if nargin < 2 || isempty(figDir)
    figDir = fullfile(here, '..', 'Figures', 'round1', 'lap_sm_compare');
end
if ~exist(figDir, 'dir')
    mkdir(figDir);
end

% Load summary tables and raw Exp 3 (20 kHz, n = 3) speed traces
T2   = readtable(fullfile(figDir, 'exp2_duty_summary.csv'));
T3   = readtable(fullfile(figDir, 'exp3_dynamics_summary.csv'));
exp3 = loadExp3Traces(dataDir);

% Extract deadband limits & forward duty-loss budget directly from data
db     = computeDeadbandSummary(T2, T3);
budget = computeDutyLossBudget(T2, T3);

db_sm  = [diff(db.e2_200_sm);  diff(db.e2_2k_sm);  diff(db.e3_dn_sm);  diff(db.e3_up_sm)];
db_lap = [diff(db.e2_200_lap); diff(db.e2_2k_lap); diff(db.e3_dn_lap); diff(db.e3_up_lap)];

f = figure('Name', 'SM vs LAP Deadband Analysis', 'Color', [1 1 1], ...
    'Visible', 'off', 'Position', [100 100 1120 760]);

%% Panel 1: Grouped Bar Chart of Total Deadband Width (Template 5 style)
subplot(2, 2, 1);
bar(1:4, [db_sm, db_lap]);
set(gca, 'XTick', 1:4, 'XTickLabel', {'200 Hz', '2 kHz', '20 kHz (Down)', '20 kHz (Up)'});
ylim([0, 78]);
yline(0, 'k-', 'HandleVisibility', 'off');
grid on; box on;
xlabel('Test Condition');
ylabel('Deadband Width (%)');
title('Deadband Width: SM vs LAP');
legend('SM', 'LAP', 'Location', 'northwest');

%% Panel 2: Zero-Crossing Hysteresis Ramp at 20 kHz
subplot(2, 2, 2);
t   = exp3.SM.t;
mDn = (t >= 11.0 & t <= 15.995);
mUp = (t >= 16.0 & t <= 20.995);

u_drop_sm  = db.e3_dn_sm(2);
u_brk_sm   = db.e3_up_sm(2);
u_drop_lap = db.e3_dn_lap(2);

plot(exp3.SM.u(mDn),  exp3.SM.wMean(mDn),  'b-',  'LineWidth', 1.5, ...
    'DisplayName', sprintf('SM Down (+%.1f%%)', u_drop_sm)); hold on;
plot(exp3.SM.u(mUp),  exp3.SM.wMean(mUp),  'b--', 'LineWidth', 1.2, ...
    'DisplayName', sprintf('SM Up (+%.1f%%)', u_brk_sm));
plot(exp3.LAP.u(mDn), exp3.LAP.wMean(mDn), 'r-',  'LineWidth', 1.5, ...
    'DisplayName', sprintf('LAP Down (+%.1f%%)', u_drop_lap));
plot(exp3.LAP.u(mUp), exp3.LAP.wMean(mUp), 'r--', 'LineWidth', 1.2, ...
    'DisplayName', 'LAP Up (>+35%)');
yline(0, 'k-', 'HandleVisibility', 'off');
xline(0, 'k:', 'HandleVisibility', 'off');
xlim([-35, 35]); ylim([-35, 62]);
grid on; box on;
xlabel('Commanded Duty (%)');
ylabel('Angular Velocity (rad/s)');
title('Zero-Crossing Hysteresis (20 kHz)');
legend('Location', 'northwest');

%% Panel 3: Stalled Armature Current vs. Duty (Exp 2, |u| <= 24%)
subplot(2, 2, 3);
T20 = T2(T2.FreqHz == 20000 & abs(T2.DutyPct) <= 24, :);
T2k = T2(T2.FreqHz == 2000  & abs(T2.DutyPct) <= 24, :);

u_exp2    = T20.DutyPct;
I_sm_20k  = T20.SM_iMean;
I_lap_20k = T20.LAP_iMean;
I_lap_2k  = T2k.LAP_iMean;

I0_sm20  = I_sm_20k(u_exp2 == 0);
if abs(I0_sm20) < 0.005, I0_sm20 = 0; end
I0_lap20 = I_lap_20k(u_exp2 == 0);
I0_lap2  = I_lap_2k(u_exp2 == 0);

plot(u_exp2, I_sm_20k,  'bs-',  'LineWidth', 1.5, 'MarkerFaceColor', 'b', 'MarkerSize', 5, ...
    'DisplayName', sprintf('SM 20 kHz (I_{0} = %.2f A)', I0_sm20)); hold on;
plot(u_exp2, I_lap_20k, 'ro-',  'LineWidth', 1.5, 'MarkerFaceColor', 'r', 'MarkerSize', 5, ...
    'DisplayName', sprintf('LAP 20 kHz (I_{0} = %.2f A)', I0_lap20));
plot(u_exp2, I_lap_2k,  'k^--', 'LineWidth', 1.2, 'MarkerSize', 5, ...
    'DisplayName', sprintf('LAP 2 kHz (I_{0} = %.2f A)', I0_lap2));
plot([-24 24], [1.10 1.10],   'k:', 'LineWidth', 1.2, 'DisplayName', 'Breakaway (\pm1.1 A)');
plot([-24 24], [-1.10 -1.10], 'k:', 'LineWidth', 1.2, 'HandleVisibility', 'off');
yline(0, 'k-', 'HandleVisibility', 'off');
xline(0, 'k-', 'HandleVisibility', 'off');
xlim([-24, 24]); ylim([-1.55, 1.65]);
set(gca, 'XTick', -24:8:24);
grid on; box on;
xlabel('Commanded Duty (%)');
ylabel('Mean Armature Current (A)');
title('Stalled Torque Current (Exp 2)');
legend('Location', 'northwest');

%% Panel 4: Forward Duty-Loss Budget at 20 kHz (Stacked Bar + Measured Markers)
subplot(2, 2, 4);
Y_bud = [budget.smDt,  budget.smSkew,  budget.smHeat; ...
         budget.lapDt, budget.lapSkew, budget.lapHeat];
b = bar(1:2, Y_bud, 0.55, 'stacked'); hold on;

b(1).FaceColor = [0.8500 0.3250 0.0980]; b(1).EdgeColor = 'k';
b(2).FaceColor = [0.6350 0.0780 0.1840]; b(2).EdgeColor = 'k';
b(3).FaceColor = [0.9290 0.6940 0.1250]; b(3).EdgeColor = 'k';

b(1).DisplayName = sprintf('Dead-time (SM %.1f%%, LAP %.1f%%)', budget.smDt, budget.lapDt);
b(2).DisplayName = sprintf('DIR1 Skew (%.1f%%)', budget.lapSkew);
b(3).DisplayName = sprintf('Winding Heating (%.1f%%)', budget.lapHeat);

d_exp2 = budget.measExp2Shift;
d_exp3 = budget.measExp3Shift;
plot(2.40, budget.smTotal + d_exp2, 'k^', 'MarkerFaceColor', 'k', 'MarkerSize', 6, ...
    'DisplayName', sprintf('Measured Exp 2 (+%.1f%% net)', d_exp2));
plot(2.50, budget.smTotal + d_exp3, 'bs', 'MarkerFaceColor', 'b', 'MarkerSize', 6, ...
    'DisplayName', sprintf('Measured Exp 3 (+%.1f%% net)', d_exp3));

set(gca, 'XTick', 1:2, 'XTickLabel', {'SM (20 kHz)', 'LAP (20 kHz)'});
xlim([0.4, 2.80]); ylim([0, 12.8]);
yline(0, 'k-', 'HandleVisibility', 'off');
grid on; box on;
xlabel('Modulation Mode');
ylabel('Extra Duty Loss (%)');
title('Forward Duty-Loss Budget (20 kHz)');
legend('Location', 'northwest');

drawnow;
outFile = fullfile(figDir, 'fig_05_deadband_sm_vs_lap.png');
exportgraphics(f, outFile, 'Resolution', 300);
close(f);

fprintf('Saved: %s\n', outFile);
fprintf('Deadband widths (%%): SM = [%.1f, %.1f, %.2f, %.2f] | LAP = [%.1f, %.1f, %.2f, %.2f]\n', ...
    db_sm(1), db_sm(2), db_sm(3), db_sm(4), db_lap(1), db_lap(2), db_lap(3), db_lap(4));
fprintf('Duty-loss budget (20 kHz): SM = %.2f%% | LAP = %.2f%% (+%.2f%% net) | Meas Exp2 = +%.2f%%, Exp3 = +%.2f%%\n', ...
    budget.smTotal, budget.lapTotal, budget.lapTotal - budget.smTotal, d_exp2, d_exp3);

out.file   = outFile;
out.db     = db;
out.budget = budget;
end

%% ========================================================================
%  DATA LOADERS & CALCULATIONS
%  ========================================================================
function exp3 = loadExp3Traces(dataDir)
modes = {'SM', 'LAP'};
exp3 = struct();
for mi = 1:2
    md = modes{mi};
    Wmat = nan(24001, 3);
    tVec = nan(24001, 1);
    uVec = nan(24001, 1);
    for rep = 1:3
        fn = fullfile(dataDir, sprintf('%s_Exp3_Dyn_20000Hz_%d.mat', md, rep));
        S  = load(fn, 'data');
        ds = S.data;
        names = cell(ds.numElements, 1);
        for k = 1:ds.numElements
            names{k} = ds.getElement(k).Name;
        end
        tsW = ds.getElement(find(strcmp(names, 'Motor Angular Velocity'), 1)).Values;
        tsU = ds.getElement(find(strcmp(names, 'Duty (%)'), 1)).Values;
        Wmat(:, rep) = double(tsW.Data(:));
        if rep == 1
            tVec = double(tsW.Time(:));
            uVec = double(tsU.Data(:));
        end
    end
    exp3.(md).t     = tVec;
    exp3.(md).u     = uVec;
    exp3.(md).wMean = mean(Wmat, 2);
    exp3.(md).wSd   = std(Wmat, 0, 2);
end
end

function db = computeDeadbandSummary(T2, T3)
getE2 = @(f, col) findDeadbandPair(T2(T2.FreqHz == f, :), col);
db.e2_200_sm  = getE2(200,  'SM_wMean');
db.e2_200_lap = getE2(200,  'LAP_wMean');
db.e2_2k_sm   = getE2(2000, 'SM_wMean');
db.e2_2k_lap  = getE2(2000, 'LAP_wMean');

get3 = @(nm, col) T3.(col)(strcmp(T3.Metric, nm));
db.e3_dn_sm   = [get3('uBrkRev',  'SM_Mean'),  get3('uDropFwd', 'SM_Mean')];
db.e3_dn_lap  = [get3('uBrkRev',  'LAP_Mean'), get3('uDropFwd', 'LAP_Mean')];
db.e3_up_sm   = [get3('uDropRev', 'SM_Mean'),  get3('uBrkFwd',  'SM_Mean')];
db.e3_up_lap  = [get3('uDropRev', 'LAP_Mean'), 35.0];   % LAP never breaks away up to +35%
end

function pair = findDeadbandPair(Tf, col)
u = Tf.DutyPct;
w = Tf.(col);
iPos = find(u > 0 & abs(w) > 1.0, 1, 'first');
iNeg = find(u < 0 & abs(w) > 1.0, 1, 'last');
pair = [u(iNeg), u(iPos)];
end

function b = computeDutyLossBudget(T2, T3)
T20 = T2(T2.FreqHz == 20000, :);
u20 = T20.DutyPct;
iSm = T20.SM_iMean;
iLp = T20.LAP_iMean;

mSmPos = (u20 >= 6 & u20 <= 24);
mLpPos = (u20 >= 12 & u20 <= 24);
pSm = polyfit(u20(mSmPos), iSm(mSmPos), 1);
pLp = polyfit(u20(mLpPos), iLp(mLpPos), 1);
uSmBrk = (1.10 - pSm(2)) / pSm(1);
uLpBrk = (1.10 - pLp(2)) / pLp(1);

b.smDt          = 0.76;   % t_d = 0.38 us @ 20 kHz
b.smSkew        = 0.00;
b.smHeat        = 0.00;
b.smTotal       = b.smDt + b.smSkew + b.smHeat;

b.lapDt         = 1.78;   % 2.34x SM dead-time
b.lapSkew       = 3.79;   % DIR1 propagation/inverter skew (0.95 us)
b.lapHeat       = 2.00;   % +10.4% armature resistance (~+27 C heating)
b.lapTotal      = b.lapDt + b.lapSkew + b.lapHeat;

b.measExp2Shift = uLpBrk - uSmBrk;
get3 = @(nm, col) T3.(col)(strcmp(T3.Metric, nm));
b.measExp3Shift = get3('uDropFwd', 'LAP_Mean') - get3('uDropFwd', 'SM_Mean');
end

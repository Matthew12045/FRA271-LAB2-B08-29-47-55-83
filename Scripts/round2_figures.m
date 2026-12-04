function out = round2_figures(figDir, refresh, cmpDir)
%ROUND2_FIGURES  Figures of the second round of recordings, and round 1 against round 2.
%
%   out = round2_figures() reads the round 2 recordings of 21 Nov 2026
%   (../Data/Round2) and the matching round 1 recordings (../Data/Round1), and
%   writes PNG figures and CSV tables to ../Figures/round2/noload_bipolar,
%   and the round 1 against round 2 comparisons (cmp_*, round_comparison_*)
%   to ../Figures/mixed/round_comparison (third argument cmpDir).
%
%   Round 2 on its own (manual: PWM control, H-bridge modes)
%     r2_1_noload_reverse_speed_current_vs_duty   no-load steps, duty -5 to -100 %, 100 Hz to 20 kHz
%     r2_2_bipolar_sm_speed_current_vs_duty       sign-magnitude bipolar sweep, 5 Hz to 20 kHz
%     r2_2b_bipolar_sm_current_positive_negative_duty    its current, 0 to +100 % and 0 to -100 % apart
%     r2_3_bipolar_sm_ripple_vs_duty
%     r2_4_bipolar_lap_speed_current_vs_duty      locked anti-phase, the same sweep
%     r2_4b_bipolar_lap_current_positive_negative_duty   its current, 0 to +100 % and 0 to -100 % apart
%     r2_5_bipolar_lap_ripple_vs_duty
%     r2_6_sm_vs_lap_speed                        the two drive modes, one panel per PWM frequency
%     r2_7_sm_vs_lap_current_ripple
%     r2_8_sm_vs_lap_summary                      dead band and ripple against PWM frequency
%
%   Round 1 against round 2 (manual: repeatability)
%     cmp_1_noload_round1_vs_round2               speed and current against duty, all frequencies pooled
%     cmp_2_noload_by_frequency                   speed and current against PWM frequency
%     cmp_3_bipolar_sm_speed_round1_vs_round2     one panel per PWM frequency
%     cmp_4_bipolar_sm_current_round1_vs_round2
%     cmp_5_round_difference_bars                 full-duty speed and running current per frequency
%     cmp_6_sm_lap_round1_vs_round2               both drive modes at 200 Hz, 2 kHz and 20 kHz
%
%   Tables: round2_noload_summary.csv, round2_bipolar_summary.csv,
%   round_comparison_noload.csv, round_comparison_bipolar.csv,
%   mode_summary.csv.
%
%   round2_figures(figDir, true) reads every recording again. Otherwise the
%   step tables are kept in figDir/round2_tables.mat and only folders whose
%   files changed are read again, so the script can be run while a set is
%   still being recorded: it uses the runs saved so far.
%
%   How the numbers are read
%   - No-load steps: mean over the settled window the scheduler marks
%     (last 4.4 s of each 8 s step), current zeroed on the idle before the
%     run. The five runs are combined with the median, because the current
%     sensor's zero jumps for single steps (bars: quartiles).
%   - Bipolar sweeps: mean from 1.0 s to 2.45 s after each step starts
%     (cut to whole PWM periods up to 500 Hz), current zeroed in the 0.5 s
%     before the step. The same window is used in both rounds, although
%     round 2 holds each duty for 3 s and round 1 for 2.5 s. Ripple is the
%     standard deviation of the 1 kHz samples in that window. Current
%     samples below 1000 or above 3300 counts (beyond +-17 A) are dropped
%     samples of the serial link and are left out.
%   - Current is converted with current_calibration (line of 21 Nov 2026).
%     In round 2 the sensor reads the current with the opposite sign, so
%     round 2 currents are turned to the round 1 sign (positive duty,
%     positive current).
%   - Round 1 no-load runs are forward (+5 to +100 %), round 2 reverse
%     (-5 to -100 %). They are compared by magnitude. The forward side of
%     the round 2 bipolar set is drawn with them to tell direction from round.
%
%   The figures use the style of the round 1 report figures
%   (report_figures.m, through lab_style.m): 17 cm wide, tiled panels with
%   a bold "(a) ..." title and a grey subtitle carrying the conditions and
%   key numbers, one fixed colour per PWM frequency, grey for round 1 and
%   blue for round 2, blue for sign-magnitude and orange for locked
%   anti-phase.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round2', 'noload_bipolar'); end
if nargin < 3 || isempty(cmpDir),  cmpDir  = fullfile(here, '..', 'Figures', 'mixed', 'round_comparison'); end
if ~exist(cmpDir, 'dir'), mkdir(cmpDir); end
if nargin < 2 || isempty(refresh), refresh = false; end
if ~exist(figDir, 'dir'), mkdir(figDir); end

D    = loadTables(figDir, refresh);
nine = [5 10 50 200 500 2000 5000 10000 20000];
sm1  = D.bp1(ismember(D.bp1.freqHz, nine), :);
sm2  = D.bp2;
lap2 = D.lap2;
nl1  = bestBatch(D.nl1);
nl2  = D.nl2;
G1   = noloadGroups(nl1);
G2   = noloadGroups(nl2);

writetable(G2, fullfile(figDir, 'round2_noload_summary.csv'));
B2 = [addMode(aggDuty(sm2), "SM"); addMode(aggDuty(lap2), "LAP")];
writetable(B2, fullfile(figDir, 'round2_bipolar_summary.csv'));

st = lab_style();
P  = st.P;
pm = char(177);
modes = {'Sign-magnitude', 'Locked anti-phase'}; rounds = {'Round 2', 'Round 1'};
files = {};
files{end+1} = figNoload(G2, st, figDir);
files{end+1} = figDutyCurves(sm2,  'sign-magnitude',    st, figDir, 'r2_2_bipolar_sm_speed_current_vs_duty');
files{end+1} = figCurrentSplit(sm2, 'sign-magnitude', st, figDir, 'r2_2b_bipolar_sm_current_positive_negative_duty');
files{end+1} = figRipple(sm2,      'sign-magnitude',    st, figDir, 'r2_3_bipolar_sm_ripple_vs_duty');
files{end+1} = figDutyCurves(lap2, 'locked anti-phase', st, figDir, 'r2_4_bipolar_lap_speed_current_vs_duty');
files{end+1} = figCurrentSplit(lap2, 'locked anti-phase', st, figDir, 'r2_4b_bipolar_lap_current_positive_negative_duty');
files{end+1} = figRipple(lap2,     'locked anti-phase', st, figDir, 'r2_5_bipolar_lap_ripple_vs_duty');
files{end+1} = figPairGrid(sm2, lap2, 'speed', modes, {P.sm, P.lap}, {'SM', 'LAP'}, nine, 'Speed (rad/s)', ...
    'Round 2: settled speed against duty, sign-magnitude and locked anti-phase', ...
    [-270 270], @(g) max(zeroSpeedDuty(g), 0), '%.0f %%', 'zero speed at', st, figDir, 'r2_6_sm_vs_lap_speed');
files{end+1} = figPairGrid(sm2, lap2, 'currentRipple', modes, {P.sm, P.lap}, {'SM', 'LAP'}, nine, 'Current ripple, SD (A)', ...
    'Round 2: current ripple against duty, sign-magnitude and locked anti-phase', ...
    [], @(g) max(g.mean_currentRipple), '%.2f', 'largest (A)', st, figDir, 'r2_7_sm_vs_lap_current_ripple');
M = modeSummary({sm1, sm2, lap2}, ["SM round 1", "SM round 2", "LAP round 2"]);
writetable(M, fullfile(figDir, 'mode_summary.csv'));
files{end+1} = figModeSummary(M, st, figDir);

[files{end+1}, C1] = figNoloadRounds(G1, G2, sm2, st, cmpDir);
files{end+1} = figNoloadByFrequency(G1, G2, st, cmpDir);
files{end+1} = figPairGrid(sm2, sm1, 'speed', rounds, {P.round2, P.round1}, {'R2', 'R1'}, nine, 'Speed (rad/s)', ...
    'Sign-magnitude sweep: settled speed against duty, round 1 and round 2', ...
    [-270 270], @(g) mean(abs(g.mean_speed(abs(g.duty) == 100))), '%.0f', ['rad/s at ' pm '100 %'], st, cmpDir, 'cmp_3_bipolar_sm_speed_round1_vs_round2');
files{end+1} = figPairGrid(sm2, sm1, 'current', rounds, {P.round2, P.round1}, {'R2', 'R1'}, nine, 'Current (A)', ...
    'Sign-magnitude sweep: mean current against duty, round 1 and round 2', ...
    [-1.3 1.3], @(g) mean(abs(g.mean_current(abs(g.duty) == 50))), '%.2f', ['A at ' pm '50 %'], st, cmpDir, 'cmp_4_bipolar_sm_current_round1_vs_round2');
files{end+1} = figRoundBars(M, st, cmpDir);
files{end+1} = figModesAcrossRounds(D, sm2, lap2, st, cmpDir);

C2 = compareBipolar(sm1, sm2);
writetable(C1, fullfile(cmpDir, 'round_comparison_noload.csv'));
writetable(C2, fullfile(cmpDir, 'round_comparison_bipolar.csv'));

out.files = files; out.noload1 = G1; out.noload2 = G2; out.modes = M; out.cmpNoload = C1; out.cmpBipolar = C2; out.tables = D;
printSummary(D, G1, G2, M, C2);
fprintf('  %s\n', files{:});
end

% ================================================================ data

function D = loadTables(figDir, refresh)
% Step tables of every recording, kept in round2_tables.mat and read again only for folders that changed.
src.nl1   = data_session_dir('Noload', '2026-11-18');
src.nl2   = data_session_dir('Noload_Reverse', '2026-11-21', 2);
src.bp1   = data_session_dir('Bipolar', '2026-11-20');
src.bp2   = data_session_dir('Bipolar', '2026-11-21', 2);
src.lap2  = data_session_dir('Bipolar_LAP', '2026-11-21', 2);
src.x1sm  = data_session_dir('LAP_SM_Compare', '2026-11-20');
src.x1lap = src.x1sm;
cacheFile = fullfile(figDir, 'round2_tables.mat');
D = struct(); stamp = struct();
if ~refresh && isfile(cacheFile)
    C = load(cacheFile); D = C.D; stamp = C.stamp;
end
readers = struct( ...
    'nl1',   @() noload_steps(src.nl1), ...
    'nl2',   @() noload_steps(src.nl2), ...
    'bp1',   @() readDutySteps(src.bp1,   'Bipolar_*Hz_*.mat',     '^Bipolar_(\d+)Hz_(\d+)\.mat$',       1.0, 1.45), ...
    'bp2',   @() readDutySteps(src.bp2,   'Bipolar_*Hz_*.mat',     '^Bipolar_(\d+)Hz_(\d+)\.mat$',       1.0, 1.45), ...
    'lap2',  @() readDutySteps(src.lap2,  'Bipolar_LAP_*Hz_*.mat', '^Bipolar_LAP_(\d+)Hz_(\d+)\.mat$',   1.0, 1.45), ...
    'x1sm',  @() readDutySteps(src.x1sm,  'SM_Exp2_Duty_*.mat',    '^SM_Exp2_Duty_(\d+)Hz_(\d+)\.mat$',  0.8, 1.15), ...
    'x1lap', @() readDutySteps(src.x1lap, 'LAP_Exp2_Duty_*.mat',   '^LAP_Exp2_Duty_(\d+)Hz_(\d+)\.mat$', 0.8, 1.15));
patterns = struct('nl1', 'Noload_*.mat', 'nl2', 'Noload_*.mat', 'bp1', 'Bipolar_*Hz_*.mat', 'bp2', 'Bipolar_*Hz_*.mat', ...
    'lap2', 'Bipolar_LAP_*Hz_*.mat', 'x1sm', 'SM_Exp2_Duty_*.mat', 'x1lap', 'LAP_Exp2_Duty_*.mat');
keys = fieldnames(readers)';
for k = keys
    now_ = folderStamp(src.(k{1}), patterns.(k{1}));
    if ~isfield(D, k{1}) || ~isfield(stamp, k{1}) || ~isequal(stamp.(k{1}), now_)
        fprintf('Reading %s ...\n', src.(k{1}));
        D.(k{1}) = readers.(k{1})();
        stamp.(k{1}) = now_;
    end
end
save(cacheFile, 'D', 'stamp');
end

function s = folderStamp(folder, pattern)
L = dir(fullfile(folder, pattern));
L = L(now - [L.datenum] > 15 / 86400);        % a file saved in the last 15 s may still be being written
s = strjoin(sort(compose('%s|%d|%.6f', string({L.name})', [L.bytes]', [L.datenum]')), ';');
end

function T = readDutySteps(folder, pattern, expr, onFrom, onLen)
% One row per run and duty step of a stepped duty sweep (Exp Mode 7, 17, 9 or 19).
files = dir(fullfile(folder, pattern));
rows = zeros(0, 8);
glitches = 0;
for k = 1:numel(files)
    tok = regexp(files(k).name, expr, 'tokens', 'once');
    if isempty(tok) || now - files(k).datenum < 15 / 86400, continue, end
    cal = current_calibration(files(k).datenum);   % the calibration of the round the file was recorded in
    f = str2double(tok{1});
    d = load(fullfile(files(k).folder, files(k).name)).data;
    sig = @(name) double(squeeze(d.get(name).Values.Data));
    t = d.get('Motor Angular Velocity').Values.Time;
    speed = sig('Motor Angular Velocity'); adc = sig('Current (PA1)');
    stepId = sig('step_id'); duty = sig('Duty (%)');
    len = onLen;
    if f <= 500, len = floor(len * f) / f; end   % whole PWM periods
    valid = adc > 1000 & adc < 3300;             % outside this the reading is a dropped sample, not a current (+-17 A)
    glitches = glitches + nnz(~valid & t > 0.01);
    for s = 1:21
        k0 = find(stepId == s, 1);
        if isempty(k0), continue, end
        t0   = t(k0);
        on   = t >= t0 + onFrom & t < t0 + onFrom + len & valid;
        zero = t >= t0 - 0.5 & t <= t0 - 0.05 & valid;
        rows(end + 1, :) = [f, str2double(tok{2}), round(mean(duty(on))), mean(speed(on)), ...
            (mean(adc(on)) - mean(adc(zero))) / cal.perA, std(speed(on)), std(adc(on)) / cal.perA, files(k).datenum]; %#ok<AGROW>
    end
end
T = array2table(rows, 'VariableNames', {'freqHz', 'cycle', 'duty', 'speed', 'current', 'speedRipple', 'currentRipple', 'saved'});
% Sensor direction: positive duty must give positive current, as in round 1.
T.Properties.UserData.currentFlipped = false;
T.Properties.UserData.glitchSamples  = glitches;
if ~isempty(T) && sum(T.current .* T.duty) < 0
    T.current = -T.current;
    T.Properties.UserData.currentFlipped = true;
end
end

function S = bestBatch(S)
% Round 1 recorded some frequencies twice: keep the batch with the most duty steps.
keep = false(height(S), 1);
for f = unique(S.freqHz)'
    rows = S.freqHz == f;
    keep = keep | (rows & S.stepsInRun == max(S.stepsInRun(rows)));
end
S = S(keep, :);
end

function G = noloadGroups(S)
% Median over the runs of each PWM frequency and duty magnitude, with quartiles.
S.absDuty  = abs(round(S.duty));
S.absSpeed = abs(S.speed);
S.absCurrent = abs(S.current);
[grp, freqHz, duty] = findgroups(S.freqHz, S.absDuty);
G = table(freqHz, duty);
G.n = splitapply(@numel, S.absSpeed, grp);
for v = {'absSpeed', 'absCurrent', 'speedRipple', 'currentRipple'}
    name = regexprep(v{1}, '^abs', ''); name(1) = lower(name(1));
    G.(name)          = splitapply(@median, S.(v{1}), grp);
    G.([name 'Q1'])   = splitapply(@(x) qtl(x, 0.25), S.(v{1}), grp);
    G.([name 'Q3'])   = splitapply(@(x) qtl(x, 0.75), S.(v{1}), grp);
end
G.saved = splitapply(@(x) mean(x), datenum(S.saved), grp); %#ok<DATNM>
end

function q = qtl(x, p)
x = sort(x(~isnan(x))); n = numel(x);
if n == 0, q = NaN; elseif n == 1, q = x; else, q = interp1(1:n, x, 1 + (n - 1) * p); end
end

function G = aggDuty(T)
% Mean and SD over the cycles of each PWM frequency and duty.
G = groupsummary(T, {'freqHz', 'duty'}, {'mean', 'std'}, {'speed', 'current', 'speedRipple', 'currentRipple'});
G.Properties.VariableNames{'GroupCount'} = 'cycles';
end

function G = addMode(G, mode)
G = addvars(G, repmat(mode, height(G), 1), 'Before', 1, 'NewVariableNames', 'mode');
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

function M = modeSummary(tables, names)
% Key numbers of each stepped sweep, one row per data set and PWM frequency.
rows = cell(0, 12);
for i = 1:numel(tables)
    T = tables{i};
    for f = unique(T.freqHz)'
        g = stepStats(T, f);
        at = @(var, d) mean(abs(g.(var)(abs(g.duty) == d)));
        pf = polyfit(g.duty(g.duty >= 30), g.mean_speed(g.duty >= 30), 1);
        pr = polyfit(g.duty(g.duty <= -30), g.mean_speed(g.duty <= -30), 1);
        rows(end + 1, :) = {names(i), f, max(g.cycles), zeroSpeedDuty(g), (pf(1) + pr(1)) / 2, ...
            at('mean_speed', 100), at('mean_speed', 50), at('mean_current', 100), at('mean_current', 50), ...
            at('mean_speedRipple', 50), g.mean_currentRipple(g.duty == 0), at('mean_currentRipple', 50)}; %#ok<AGROW>
    end
end
M = cell2table(rows, 'VariableNames', {'set', 'freqHz', 'cycles', 'zeroDuty', 'slope', 'speed100', 'speed50', ...
    'current100', 'current50', 'speedRipple50', 'currentRipple0', 'currentRipple50'});
end

function C = compareBipolar(sm1, sm2)
% Round 1 and round 2 of the sign-magnitude bipolar sweep, step by step.
a = aggDuty(sm1); b = aggDuty(sm2);
C = innerjoin(a(:, {'freqHz', 'duty', 'mean_speed', 'std_speed', 'mean_current', 'std_current'}), ...
              b(:, {'freqHz', 'duty', 'mean_speed', 'std_speed', 'mean_current', 'std_current'}), 'Keys', {'freqHz', 'duty'});
C.Properties.VariableNames = {'freqHz', 'duty', 'speed1', 'speedSD1', 'current1', 'currentSD1', 'speed2', 'speedSD2', 'current2', 'currentSD2'};
C.speedDiff   = C.speed2 - C.speed1;
C.currentDiff = C.current2 - C.current1;
end

% ================================================================ round 2 figures

function file = figNoload(G, st, figDir)
P = st.P; freqs = unique(G.freqHz)';
fig = st.fig('r2_1', 17, 15);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
vars = {'speed', 'current'}; yText = {'Reverse speed (rad/s)', 'Current (A)'};
at100 = arrayfun(@(f) G.speed(G.freqHz == f & G.duty == 100), freqs);
at50  = arrayfun(@(f) G.current(G.freqHz == f & G.duty == 50), freqs);
start = arrayfun(@(f) min(G.duty(G.freqHz == f & G.speed > 2)), freqs);
main = {'(a) Settled speed against duty', '(b) Mean current against duty'};
sub = {sprintf('Round 2 no load, reverse, median of 5 runs, bars: quartiles. At 100 %%: %.0f to %.0f rad/s; starts at %d to %d %% duty', ...
           min(at100), max(at100), min(start), max(start)), ...
       sprintf('Zeroed on the idle before each run. At 50 %%: %.2f to %.2f A. It rises while the motor is stalled, then stays level', min(at50), max(at50))};
h = gobjects(size(freqs));
for p = 1:2
    ax = nexttile(tl); st.axes(ax); v = vars{p};
    for i = 1:numel(freqs)
        g = sortrows(G(G.freqHz == freqs(i), :), 'duty'); c = st.freqColor(freqs(i));
        errorbar(ax, g.duty, g.(v), g.(v) - g.([v 'Q1']), g.([v 'Q3']) - g.(v), 'LineStyle', 'none', 'Color', c, 'LineWidth', 0.9, 'CapSize', 3);
        h(i) = st.series(ax, g.duty, g.(v), c);
    end
    xlim(ax, [0 104]); xticks(ax, 0:10:100); ylabel(ax, yText{p});
    if p == 1, ylim(ax, [0 260]); ax.XTickLabel = {}; else, ylim(ax, [0 1.3]); xlabel(ax, 'Reverse duty (%)'); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');
file = st.save(fig, figDir, 'r2_1_noload_reverse_speed_current_vs_duty');
end

function file = figCurrentSplit(T, label, st, figDir, name)
% Mean current against duty, split by direction: (a) 0 to +100 %, (b) 0 to -100 %, one line per PWM frequency.
P = st.P; G = aggDuty(T); freqs = unique(G.freqHz)'; pm = char(177);
fig = st.fig(name, 17, 10.5);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, sprintf('Mean current against duty, round 2, %s (mean of %d cycles, bars: %s1 SD)', label, max(G.cycles), pm), ...
    'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
side = [1 -1]; main = {'(a) Duty 0 to +100 %', '(b) Duty 0 to -100 %'};
h = gobjects(size(freqs));
for p = 1:2
    ax = nexttile(tl); st.axes(ax);
    yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    rows = G(sign(G.duty) == side(p) | G.duty == 0, :);
    for i = 1:numel(freqs)
        g = sortrows(rows(rows.freqHz == freqs(i), :), 'duty'); c = st.freqColor(freqs(i));
        st.bars(ax, g.duty, g.mean_current, g.std_current, c);
        h(i) = st.series(ax, g.duty, g.mean_current, c);
    end
    uistack(flip(h), 'top');                   % the low frequencies differ: keep them in front
    half = rows.mean_current(rows.duty == 50 * side(p));
    lo = min(rows.mean_current - rows.std_current); hi = max(rows.mean_current + rows.std_current);
    pad = 0.08 * (hi - lo); ylim(ax, [min(lo, 0) - pad, max(hi, 0) + pad]);
    if side(p) > 0, xlim(ax, [-3 103]); xticks(ax, 0:20:100);
    else, xlim(ax, [-103 3]); xticks(ax, -100:20:0); ax.XDir = 'reverse';   % read outward from 0, like panel (a)
    end
    xlabel(ax, 'Duty (%)'); if p == 1, ylabel(ax, 'Current (A)'); end
    st.title(ax, main{p}, sprintf('At %+d %% duty: %.2f to %.2f A', 50 * side(p), min(half), max(half)));
end
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency', numel(freqs));
file = st.save(fig, figDir, name);
end

function file = figDutyCurves(T, label, st, figDir, name)
P = st.P; G = aggDuty(T); freqs = unique(G.freqHz)'; pm = char(177);
zeroDuty = arrayfun(@(f) zeroSpeedDuty(G(G.freqHz == f, :)), freqs);
atHalf = arrayfun(@(f) mean(abs(G.mean_current(G.freqHz == f & abs(G.duty) == 50))), freqs);
fig = st.fig(name, 17, 15);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
vars = {'speed', 'current'}; yText = {'Speed (rad/s)', 'Current (A)'}; yl = {[-270 270], [-1.3 1.3]};
main = {'(a) Settled speed against duty', '(b) Mean current against duty'};
sub = {sprintf('Round 2, %s, mean of %d cycles, bars: %s1 SD. Zero-speed duty from %.0f %% at %s to %.0f %% at %s', label, max(G.cycles), pm, ...
           max(zeroDuty(1), 0), st.freqLabel(freqs(1)), zeroDuty(end), st.freqLabel(freqs(end))), ...
       sprintf('Zeroed before each step. At %s50 %% duty: %.2f to %.2f A', pm, min(atHalf), max(atHalf))};
h = gobjects(size(freqs));
for p = 1:2
    ax = nexttile(tl); st.axes(ax); v = vars{p};
    yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    for i = 1:numel(freqs)
        g = sortrows(G(G.freqHz == freqs(i), :), 'duty'); c = st.freqColor(freqs(i));
        st.bars(ax, g.duty, g.(['mean_' v]), g.(['std_' v]), c);
        h(i) = st.series(ax, g.duty, g.(['mean_' v]), c);
    end
    uistack(flip(h), 'top');                   % the low frequencies differ: keep them in front
    xlim(ax, [-104 104]); xticks(ax, -100:20:100); ylim(ax, yl{p}); ylabel(ax, yText{p});
    if p == 1, ax.XTickLabel = {}; else, xlabel(ax, 'Duty (%)'); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');
file = st.save(fig, figDir, name);
end

function file = figRipple(T, label, st, figDir, name)
G = aggDuty(T); freqs = unique(G.freqHz)';
fig = st.fig(name, 17, 15);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
vars = {'speedRipple', 'currentRipple'}; yText = {'Speed ripple, SD (rad/s)', 'Current ripple, SD (A)'};
top = @(v) arrayfun(@(f) max(G.(['mean_' v])(G.freqHz == f)), freqs);
t1 = top('speedRipple'); t2 = top('currentRipple');
main = {'(a) Speed ripple against duty', '(b) Current ripple against duty'};
sub = {sprintf('Round 2, %s, SD of the 1 kHz samples in each step. Largest: %.0f rad/s at %s, %.1f rad/s at %s', label, ...
           t1(1), st.freqLabel(freqs(1)), t1(end), st.freqLabel(freqs(end))), ...
       sprintf('Largest: %.2f A at %s, %.2f A at %s. Above 500 Hz the board''s 3 ms averaging hides the ripple', ...
           t2(1), st.freqLabel(freqs(1)), t2(end), st.freqLabel(freqs(end)))};
h = gobjects(size(freqs));
for p = 1:2
    ax = nexttile(tl); st.axes(ax); v = vars{p};
    for i = 1:numel(freqs)
        g = sortrows(G(G.freqHz == freqs(i), :), 'duty');
        h(i) = st.series(ax, g.duty, g.(['mean_' v]), st.freqColor(freqs(i)));
    end
    uistack(flip(h), 'top');
    xlim(ax, [-104 104]); xticks(ax, -100:20:100); ylabel(ax, yText{p});
    yy = ylim(ax); ylim(ax, [0 yy(2)]);
    if p == 1, ax.XTickLabel = {}; else, xlabel(ax, 'Duty (%)'); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, h, arrayfun(st.freqLabel, freqs, 'UniformOutput', false), 'PWM frequency');
file = st.save(fig, figDir, name);
end

function file = figPairGrid(A, B, var, names, tones, short, freqs, yText, ttl, yl, metric, fmt, lead, st, figDir, name)
% One panel per PWM frequency: set A in front, set B behind. The subtitle gives metric(g) of both.
P = st.P; n = numel(freqs); nr = ceil(n / 3);
fig = st.fig(name, 17, 2 + 5.4 * nr);
tl = tiledlayout(fig, nr, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, ttl, 'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
h = gobjects(1, 2);
for i = 1:n
    ax = nexttile(tl); st.axes(ax);
    ga = stepStats(A, freqs(i)); gb = stepStats(B, freqs(i));
    yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
    txt = cell(1, 2); g = {gb, ga}; order = [2 1];
    for k = 1:2
        j = order(k);
        if isempty(g{k}), txt{j} = sprintf('%s pending', short{j}); continue, end
        plot(ax, g{k}.duty, g{k}.(['mean_' var]), '-o', 'Color', tones{j}, 'LineWidth', 1.2, 'MarkerSize', 3.2, ...
            'MarkerFaceColor', tones{j}, 'MarkerEdgeColor', 'none');
        txt{j} = sprintf(['%s ' fmt], short{j}, metric(g{k}));
    end
    xlim(ax, [-100 100]); xticks(ax, -100:50:100);
    if ~isempty(yl), ylim(ax, yl); else, yy = ylim(ax); ylim(ax, [0 max(yy(2), 0.1)]); end
    if i > n - 3, xlabel(ax, 'Duty (%)'); else, ax.XTickLabel = {}; end
    if mod(i, 3) == 1, ylabel(ax, yText); elseif ~isempty(yl), ax.YTickLabel = {}; end
    st.title(ax, sprintf('(%c) PWM %s', 'a' + i - 1, st.freqLabel(freqs(i))), sprintf('%s: %s, %s', lead, txt{1}, txt{2}));
end
for j = 1:2, h(j) = plot(ax, NaN, NaN, '-o', 'Color', tones{j}, 'LineWidth', 1.2, 'MarkerSize', 3.2, 'MarkerFaceColor', tones{j}, 'MarkerEdgeColor', 'none'); end
st.legendBelow(tl, ax, h, names, '');
file = st.save(fig, figDir, name);
end

function file = figModeSummary(M, st, figDir)
P = st.P;
sm = M(M.set == "SM round 2", :); lap = M(M.set == "LAP round 2", :); sm1 = M(M.set == "SM round 1", :);
freqs = unique(M.freqHz)';
fig = st.fig('r2_8', 17, 9.8);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
ax = nexttile(tl); st.axes(ax); st.logFreq(ax, freqs);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
h3 = plot(ax, sm1.freqHz, sm1.zeroDuty, '--o', 'Color', P.round1, 'LineWidth', 1.1, 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.round1);
h2 = st.series(ax, lap.freqHz, lap.zeroDuty, P.lap);
h1 = st.series(ax, sm.freqHz, sm.zeroDuty, P.sm);
ylim(ax, [-2 20]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'Zero-speed duty (%)');
st.legendIn(ax, [h1 h2 h3], {'Sign-magnitude, round 2', 'Locked anti-phase, round 2', 'Sign-magnitude, round 1'}, 'southeast');
st.title(ax, '(a) Dead band', 'Duty where the fitted line crosses zero speed');

ax = nexttile(tl); st.axes(ax); st.logFreq(ax, freqs); set(ax, 'YScale', 'log');
h1 = st.series(ax, sm.freqHz, max(sm.currentRipple50, 1e-3), P.sm);
h2 = st.series(ax, lap.freqHz, max(lap.currentRipple50, 1e-3), P.lap);
h3 = plot(ax, lap.freqHz, max(lap.currentRipple0, 1e-3), '--o', 'Color', P.lap, 'LineWidth', 1.1, 'MarkerSize', 4.3, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.lap);
ylim(ax, [0.005 30]); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, 'Current ripple, SD (A)');
st.legendIn(ax, [h1 h2 h3], {['Sign-magnitude, ' char(177) '50 % duty'], ['Locked anti-phase, ' char(177) '50 % duty'], 'Locked anti-phase, 0 % duty'}, 'northeast');
st.title(ax, '(b) Current ripple', 'SD of the 1 kHz samples (hidden above 500 Hz)');
file = st.save(fig, figDir, 'r2_8_sm_vs_lap_summary');
end

% ================================================================ round 1 against round 2

function [file, C] = figNoloadRounds(G1, G2, sm2, st, figDir)
% Speed and current against duty magnitude, PWM frequencies pooled (median, bars: range over frequencies).
P = st.P;
P1 = poolFreq(G1); P2 = poolFreq(G2);
B  = aggDuty(sm2(sm2.freqHz >= 200, :));                 % round 2 bipolar set, both directions
Bf = poolBipolar(B(B.duty > 0, :)); Br = poolBipolar(B(B.duty < 0, :));
fit1 = polyfit(P1.duty(P1.duty >= 30), P1.speed(P1.duty >= 30), 1);
fit2 = polyfit(P2.duty(P2.duty >= 30), P2.speed(P2.duty >= 30), 1);
vars = {'speed', 'current'}; yText = {'Speed magnitude (rad/s)', 'Current magnitude (A)'};
main = {'(a) No-load speed against duty', '(b) No-load current against duty'};
sub = {sprintf('Slope %.2f and %.2f rad/s per %%; zero at %.1f and %.1f %%', fit1(1), fit2(1), -fit1(2) / fit1(1), -fit2(2) / fit2(1)), ...
       sprintf('At 50 %% duty: %.2f A and %.2f A', P1.current(P1.duty == 50), P2.current(P2.duty == 50))};
fig = st.fig('cmp_1', 17, 10.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
for p = 1:2
    ax = nexttile(tl); st.axes(ax); v = vars{p};
    errorbar(ax, P1.duty, P1.(v), P1.(v) - P1.([v 'Min']), P1.([v 'Max']) - P1.(v), 'LineStyle', 'none', 'Color', P.round1, 'LineWidth', 0.9, 'CapSize', 3);
    errorbar(ax, P2.duty, P2.(v), P2.(v) - P2.([v 'Min']), P2.([v 'Max']) - P2.(v), 'LineStyle', 'none', 'Color', P.round2, 'LineWidth', 0.9, 'CapSize', 3);
    h1 = st.series(ax, P1.duty, P1.(v), P.round1);
    h2 = st.series(ax, P2.duty, P2.(v), P.round2);
    h3 = plot(ax, Bf.duty, Bf.(v), '^', 'MarkerSize', 4.8, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink, 'LineWidth', 1);
    h4 = plot(ax, Br.duty, Br.(v), 'v', 'MarkerSize', 4.8, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', P.ink, 'LineWidth', 1);
    xlim(ax, [0 104]); xticks(ax, 0:20:100); xlabel(ax, 'Duty magnitude (%)'); ylabel(ax, yText{p});
    if p == 1, ylim(ax, [0 260]); else, ylim(ax, [0 1.4]); end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, [h1 h2 h3 h4], {'Round 1 no-load steps, forward', 'Round 2 no-load steps, reverse', ...
    'Round 2 bipolar sweep, forward', 'Round 2 bipolar sweep, reverse'}, 'Median of all PWM frequencies; bars: range over the frequencies. Numbers above: round 1, then round 2', 2);
file = st.save(fig, figDir, 'cmp_1_noload_round1_vs_round2');

C = outerjoin(G1(:, {'freqHz', 'duty', 'n', 'speed', 'current', 'speedRipple'}), G2(:, {'freqHz', 'duty', 'n', 'speed', 'current', 'speedRipple'}), ...
    'Keys', {'freqHz', 'duty'}, 'MergeKeys', true);
C.Properties.VariableNames = {'freqHz', 'duty', 'runs1', 'speed1', 'current1', 'speedRipple1', 'runs2', 'speed2', 'current2', 'speedRipple2'};
C.speedRatio  = C.speed2 ./ C.speed1;
C.currentDiff = C.current2 - C.current1;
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

function file = figNoloadByFrequency(G1, G2, st, figDir)
P = st.P;
freqs = unique([G1.freqHz; G2.freqHz])';
pick = @(G, d, var) arrayfun(@(f) pickOne(G, f, d, var), freqs);
vars = {'speed', 'current'}; yText = {'Speed magnitude (rad/s)', 'Current magnitude (A)'}; yl = {[0 260], [0 1.3]};
duties = [90 50]; style = {'-', '--'};
fmt = {'%.0f to %.0f rad/s', '%.2f to %.2f A'};
fig = st.fig('cmp_2', 17, 10.4);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
h = gobjects(1, 4);
for p = 1:2
    ax = nexttile(tl); st.axes(ax); st.logFreq(ax, freqs); v = vars{p}; rng1 = []; rng2 = [];
    for j = 1:2
        y1 = pick(G1, duties(j), v); y2 = pick(G2, duties(j), v);
        face = {P.round1, P.round2}; if j == 2, face = {'w', 'w'}; end
        h(2 * j - 1) = plot(ax, freqs, y1, [style{j} 'o'], 'Color', P.round1, 'LineWidth', 1.3, 'MarkerSize', 4.5, 'MarkerFaceColor', face{1}, 'MarkerEdgeColor', P.round1);
        h(2 * j)     = plot(ax, freqs, y2, [style{j} 'o'], 'Color', P.round2, 'LineWidth', 1.3, 'MarkerSize', 4.5, 'MarkerFaceColor', face{2}, 'MarkerEdgeColor', P.round2);
        if j == 1, rng1 = [min(y1) max(y1)]; rng2 = [min(y2) max(y2)]; end
    end
    ylim(ax, yl{p}); xlabel(ax, 'PWM frequency (Hz)'); ylabel(ax, yText{p});
    st.title(ax, sprintf('(%c) No-load %s against PWM frequency', 'a' + p - 1, v), sprintf(['At 90 %%: ' fmt{p} ', then ' fmt{p}], rng1, rng2));
end
st.legendBelow(tl, ax, h, {'Round 1, 90 % duty', 'Round 2, 90 % duty', 'Round 1, 50 % duty', 'Round 2, 50 % duty'}, ...
    'Median of the runs at each PWM frequency. Ranges above: round 1, then round 2', 2);
file = st.save(fig, figDir, 'cmp_2_noload_by_frequency');
end

function y = pickOne(G, f, d, var)
y = G.(var)(G.freqHz == f & G.duty == d);
if isempty(y), y = NaN; end
end

function file = figRoundBars(M, st, figDir)
P = st.P;
a = M(M.set == "SM round 1", :); b = M(M.set == "SM round 2", :);
[~, ia, ib] = intersect(a.freqHz, b.freqHz); a = a(ia, :); b = b(ib, :);
n = height(a);
vals = {[a.speed100 b.speed100], [a.current50 b.current50]};
yText = {'Speed at full duty (rad/s)', 'Current at half duty (A)'};
main = {['(a) No-load speed at ' char(177) '100 % duty'], ['(b) No-load current at ' char(177) '50 % duty']};
sub = {sprintf('Mean of both directions. Round 1: %.0f rad/s, round 2: %.0f rad/s (%+.1f %%)', mean(a.speed100), mean(b.speed100), 100 * (mean(b.speed100) / mean(a.speed100) - 1)), ...
       sprintf('Mean of both directions. Round 1: %.2f A, round 2: %.2f A (%+.0f %%)', mean(a.current50), mean(b.current50), 100 * (mean(b.current50) / mean(a.current50) - 1))};
fig = st.fig('cmp_5', 17, 14);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
for p = 1:2
    ax = nexttile(tl); st.axes(ax);
    hb = bar(ax, 1:n, vals{p}, 'EdgeColor', 'none');
    hb(1).FaceColor = P.round1; hb(2).FaceColor = P.round2;
    set(ax, 'XTick', 1:n, 'XTickLabel', arrayfun(st.freqLabel, a.freqHz', 'UniformOutput', false), 'XGrid', 'off');
    xlim(ax, [0.4 n + 0.6]); ylabel(ax, yText{p});
    if p == 2, xlabel(ax, 'PWM frequency'); else, ax.XTickLabel = {}; end
    st.title(ax, main{p}, sub{p});
end
st.legendBelow(tl, ax, hb, {'Round 1 (20 Nov)', 'Round 2 (21 Nov)'}, 'Sign-magnitude bipolar sweep, mean of 5 cycles');
file = st.save(fig, figDir, 'cmp_5_round_difference_bars');
end

function file = figModesAcrossRounds(D, sm2, lap2, st, figDir)
% Round 1 recorded the two modes with uneven duty steps (Exp 2, 2 s per step); round 2 with the bipolar sweep.
P = st.P; freqs = [200 2000 20000]; pm = char(177);
sets = {D.x1sm, sm2, 'Sign-magnitude'; D.x1lap, lap2, 'Locked anti-phase'};
fig = st.fig('cmp_6', 17, 13);
tl = tiledlayout(fig, 2, 3, 'TileSpacing', 'compact', 'Padding', 'compact');
title(tl, 'Speed against duty in both drive modes, round 1 (steps) and round 2 (sweep)', ...
    'FontWeight', 'bold', 'FontSize', 10, 'Color', P.ink);
full = @(g) mean(abs(g.mean_speed(abs(g.duty) == 100)));
for r = 1:2
    for c = 1:3
        ax = nexttile(tl); st.axes(ax);
        g1 = stepStats(sets{r, 1}, freqs(c)); g2 = stepStats(sets{r, 2}, freqs(c));
        yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
        h1 = plot(ax, g1.duty, g1.mean_speed, '-o', 'Color', P.round1, 'LineWidth', 1.2, 'MarkerSize', 3.2, 'MarkerFaceColor', P.round1, 'MarkerEdgeColor', 'none');
        h2 = plot(ax, g2.duty, g2.mean_speed, '-o', 'Color', P.round2, 'LineWidth', 1.2, 'MarkerSize', 3.2, 'MarkerFaceColor', P.round2, 'MarkerEdgeColor', 'none');
        xlim(ax, [-100 100]); xticks(ax, -100:50:100); ylim(ax, [-270 270]);
        if r == 2, xlabel(ax, 'Duty (%)'); else, ax.XTickLabel = {}; end
        if c == 1, ylabel(ax, 'Speed (rad/s)'); else, ax.YTickLabel = {}; end
        st.title(ax, sprintf('(%c) %s, %s', 'a' + (r - 1) * 3 + c - 1, sets{r, 3}, st.freqLabel(freqs(c))), ...
            sprintf('at %s100 %%: %.0f, then %.0f rad/s', pm, full(g1), full(g2)));
    end
end
st.legendBelow(tl, ax, [h1 h2], {sprintf('Round 1 (n = %d)', max(g1.cycles)), sprintf('Round 2 (n = %d)', max(g2.cycles))}, '');
file = st.save(fig, figDir, 'cmp_6_sm_lap_round1_vs_round2');
end

% ================================================================ helpers

function printSummary(D, G1, G2, M, C2)
fprintf('\nRound 2 figures: %d no-load runs, %d SM bipolar runs, %d LAP bipolar runs.\n', ...
    numel(unique(D.nl2.file)), height(unique(D.bp2(:, {'freqHz', 'cycle'}))), height(unique(D.lap2(:, {'freqHz', 'cycle'}))));
fprintf('Current sign turned: SM round 2 %d, LAP round 2 %d, SM round 1 %d.\n', D.bp2.Properties.UserData.currentFlipped, ...
    D.lap2.Properties.UserData.currentFlipped, D.bp1.Properties.UserData.currentFlipped);
fprintf('Dropped current samples left out: SM round 1 %d, SM round 2 %d, LAP round 2 %d.\n', D.bp1.Properties.UserData.glitchSamples, ...
    D.bp2.Properties.UserData.glitchSamples, D.lap2.Properties.UserData.glitchSamples);
for d = [50 90 100]
    a = G1(G1.duty == d, :); b = G2(G2.duty == d, :);
    fprintf('No-load at %3d %%: round 1 %.1f rad/s (%.1f to %.1f), %.2f A | round 2 %.1f rad/s (%.1f to %.1f), %.2f A\n', d, ...
        median(a.speed), min(a.speed), max(a.speed), median(a.current), median(b.speed), min(b.speed), max(b.speed), median(b.current));
end
disp(M);
fprintf('SM bipolar, round 2 minus round 1: speed at |duty| = 100: %+.1f rad/s, at 50: %+.1f rad/s; |current| at 50: %+.2f A, at 100: %+.2f A\n', ...
    mean(abs(C2.speed2(abs(C2.duty) == 100)) - abs(C2.speed1(abs(C2.duty) == 100))), ...
    mean(abs(C2.speed2(abs(C2.duty) == 50)) - abs(C2.speed1(abs(C2.duty) == 50))), ...
    mean(abs(C2.current2(abs(C2.duty) == 50)) - abs(C2.current1(abs(C2.duty) == 50))), ...
    mean(abs(C2.current2(abs(C2.duty) == 100)) - abs(C2.current1(abs(C2.duty) == 100))));
end

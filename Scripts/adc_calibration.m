function out = adc_calibration(dataDir, figDir)
%ADC_CALIBRATION  Current sensor calibration: ADC reading against current.
%
%   out = adc_calibration() reads ADC<I>A_Calibrate.mat (set 1) and
%   ADC<I>A_Calibrate2.mat (set 2, the same currents again), where <I> is
%   the current set and read on the ammeter (A). Each file holds the raw ADC
%   count of the current sensor, "Current (PA1)": zero current, then the set
%   current, then zero again. The mean count over each plateau gives one
%   point; the two sets are averaged at each current, and the off parts of
%   every file give the 0 A point (mean of each set's off level, averaged).
%
%   Current is the control variable, so it is on the x axis and the fit is
%   ADC = a * I + b (least squares). The model converts the other way, with
%   the inverse of that line: I = (ADC - b) / a.
%
%   Writes ../Figures/round1/current_calibration/report_22_adc_current_calibration.png and
%   adc_calibration.csv, and prints both equations.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir), dataDir = data_session_dir('ADC_Calibrate', '2026-11-19'); end
if nargin < 2 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'current_calibration'); end

files = [dir(fullfile(dataDir, 'ADC*A_Calibrate.mat')); dir(fullfile(dataDir, 'ADC*A_Calibrate2.mat'))];
n = numel(files);
I = zeros(n, 1); adc = I; adcSD = I; nOn = I; tOn = zeros(n, 2); offMean = I;
offAll = [];
trim = 0.3;                                    % s dropped at each edge of a plateau
for k = 1:n
    I(k) = str2double(regexp(files(k).name, '^ADC([\d.]+)A_', 'tokens', 'once'));
    d = load(fullfile(files(k).folder, files(k).name)).data;
    v = d.get('Current (PA1)').Values;
    t = v.Time; x = double(squeeze(v.Data));
    on = x > (median(x(t < 1)) + max(x)) / 2;  % above half way between the off level and the top
    i1 = find(on, 1); i2 = find(on, 1, 'last');
    tOn(k, :) = [t(i1) t(i2)];
    keep = t >= t(i1) + trim & t <= t(i2) - trim;
    adc(k) = mean(x(keep)); adcSD(k) = std(x(keep)); nOn(k) = nnz(keep);
    off = (t <= t(i1) - trim) | (t >= t(i2) + trim);
    offAll = [offAll; x(off)]; %#ok<AGROW>
    offMean(k) = mean(x(off));
end
% two sets (Calibrate and Calibrate2) at the same currents: average them per current
setNo = 1 + contains({files.name}', 'Calibrate2');
[g, Iu] = findgroups(I);
adcSet = [splitapply(@(v, s) mean(v(s == 1)), adc, setNo, g), splitapply(@(v, s) mean(v(s == 2)), adc, setNo, g)];
I = Iu; adc = mean(adcSet, 2);
adcSD = splitapply(@mean, adcSD, g); nOn = splitapply(@sum, nOn, g);
zeroSet = [mean(offMean(setNo == 1)), mean(offMean(setNo == 2))];

Iref = [0; I]; A = [mean(zeroSet); adc];      % with a 0 A point: mean of each set's off level, averaged
adcSet = [zeroSet; adcSet];
X = [Iref ones(size(Iref))];
b = X \ A;                                     % ADC = b(1) * I + b(2)
r = A - X * b;                                 % residual, counts
dof = numel(A) - 2;
se = sqrt(diag(inv(X' * X)) * (r' * r) / dof);
q = betaincinv(0.05, dof / 2, 0.5); ci = sqrt(dof * (1 - q) / q) * se;   % 95 %, without the Statistics Toolbox
R2 = 1 - sum(r .^ 2) / sum((A - mean(A)) .^ 2);
inv1 = [1 / b(1), -b(2) / b(1)];               % I = inv1(1) * ADC + inv1(2), used in the model
rA = Iref - (inv1(1) * A + inv1(2));           % the same residual as current, A

% conversion the Simulink model used before: 0 A at 2127.8883, 5 A at 2480.4821
old = [(2480.4821 - 2127.8883) / 5, 2127.8883];   % as ADC = a * I + b
set1 = [66.1781, 2136.8409];                       % line fitted to set 1 alone (in the model from 19 Nov 21:30)
rSet = adcSet - (b(1) * Iref + b(2));              % each set against the averaged line, counts

% figure
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
ink = hex('#0b0b0b'); ink2 = hex('#52514e'); grid0 = hex('#e1e0d9');
blue = hex('#2a78d6'); orange = hex('#eb6834'); green = hex('#008300');
fig = figure('Color', 'w', 'Visible', 'off', 'Units', 'centimeters', 'Position', [2 2 17 9.4]);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
style = @(ax) set(ax, 'Color', 'w', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], 'FontSize', 8.5, ...
    'XColor', ink2, 'YColor', ink2, 'LineWidth', 0.6, 'GridColor', grid0, 'GridAlpha', 1, 'XGrid', 'on', 'YGrid', 'on');
xl = [-0.2 5.5];

ax = nexttile(tl); style(ax); hold(ax, 'on');
h2 = plot(ax, xl, b(1) * xl + b(2), '-', 'Color', ink, 'LineWidth', 1.3);
hS1 = plot(ax, Iref, adcSet(:, 1), 'o', 'MarkerSize', 6.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
hS2 = plot(ax, Iref, adcSet(:, 2), 'o', 'MarkerSize', 4, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
text(ax, 0, 2490, sprintf('ADC = %.3f I + %.2f\nR^2 = %.5f', b(1), b(2), R2), ...
    'FontSize', 8.5, 'Color', ink, 'VerticalAlignment', 'top');
xlim(ax, xl); ylim(ax, [2100 2500]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, 'ADC reading, Current (PA1) (counts)');
lg = legend(ax, [hS1 hS2 h2], {'Set 1', 'Set 2', 'Fit to the average of the two'}, ...
    'Location', 'southeast', 'Box', 'off', 'FontSize', 7.5, 'TextColor', ink);
lg.ItemTokenSize = [14 8];
title(ax, '(a) ADC reading against current', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('%d set currents plus 0 A, two sets, plateau means', numel(I)), 'FontSize', 8, 'Color', ink2);

ax = nexttile(tl); style(ax); hold(ax, 'on');
plot(ax, xl, [0 0], '-', 'Color', ink, 'LineWidth', 1.1);
plot(ax, xl, set1(1) * xl + set1(2) - (b(1) * xl + b(2)), '--', 'Color', ink2, 'LineWidth', 0.9);
h4 = plot(ax, Iref, rSet(:, 1), 'o', 'MarkerSize', 6.5, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
h5 = plot(ax, Iref, rSet(:, 2), 'o', 'MarkerSize', 4, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
h6 = plot(ax, Iref, r, 'd', 'MarkerSize', 5, 'MarkerFaceColor', ink, 'MarkerEdgeColor', 'w', 'LineWidth', 0.5);
text(ax, 5.45, set1(1) * 5.45 + set1(2) - (b(1) * 5.45 + b(2)), 'set 1 line ', 'FontSize', 7.5, 'Color', ink2, ...
    'HorizontalAlignment', 'right', 'VerticalAlignment', 'top');
xlim(ax, xl); ylim(ax, [-3 3]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, sprintf('Measured %s fitted line (counts)', char(8722)));
yyaxis(ax, 'right'); ax.YAxis(2).Color = ink2; ylim(ax, [-3 3] / b(1) * 1000); ylabel(ax, 'Same, in mA');
yyaxis(ax, 'left');
legend(ax, [h4 h5 h6], {'Set 1', 'Set 2', 'Average'}, 'Location', 'southwest', 'Box', 'off', 'FontSize', 7.5, ...
    'TextColor', ink, 'NumColumns', 3);
title(ax, '(b) Residuals', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('Average: RMS %.2f counts (%.0f mA); sets: within %.0f mA', sqrt(mean(r .^ 2)), ...
    1000 * sqrt(mean(rA .^ 2)), 1000 * max(abs(rSet(:))) / b(1)), 'FontSize', 8, 'Color', ink2);

file = fullfile(figDir, 'report_22_adc_current_calibration.png');
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);

T = table(Iref, adcSet(:, 1), adcSet(:, 2), A, [std(offAll); adcSD], [numel(offAll); nOn], b(1) * Iref + b(2), r, rA, ...
    'VariableNames', {'ammeterA', 'adcSet1', 'adcSet2', 'adcMean', 'adcSD', 'nSamples', 'fitADC', 'residualCounts', 'residualA'});
writetable(T, fullfile(figDir, 'adc_calibration.csv'));

out = struct('table', T, 'slope', b(1), 'intercept', b(2), 'ci95', ci, 'R2', R2, ...
    'inverse', inv1, 'oldConversion', old, 'set1Line', set1, 'adcBySet', adcSet, 'residualBySet', rSet, 'plateauTimes', tOn, 'files', {{files.name}'}, 'file', file);
fprintf('ADC = %.4f * I %+.3f   (counts, I in A)\n', b(1), b(2));
fprintf('  slope 95%% +/- %.4f counts/A, intercept +/- %.3f counts, R^2 = %.6f\n', ci(1), ci(2), R2);
fprintf('  inverse for the model: I = (ADC - %.4f) / %.4f = %.7f * ADC %+.4f\n', b(2), b(1), inv1(1), inv1(2));
end

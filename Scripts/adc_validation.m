function out = adc_validation(dataDir, figDir)
%ADC_VALIDATION  Check the current calibration with a second, independent set.
%
%   out = adc_validation() compares ADC<I>A_Calibrate2.mat (recorded
%   after the model was given the new conversion) with the calibration line
%   fitted by adc_calibration from ADC<I>A_Calibrate.mat:
%
%       ADC = a * I + b,   model: I = (ADC - b) / a
%
%   For each set current it takes the plateau mean of the raw ADC count and
%   of the model's converted "Current (A)", and reports the error against
%   the ammeter. It also fits the second set on its own to compare slope and
%   offset. Writes ../Figures/round1/current_calibration/report_23_adc_calibration_validation.png
%   and adc_validation.csv.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir), dataDir = data_session_dir('ADC_Calibrate', '2026-11-19'); end
if nargin < 2 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'current_calibration'); end

cal = adc_calibration(dataDir, figDir);
a = cal.slope; b = cal.intercept;
P1 = plateaus(dataDir, 'ADC*A_Calibrate.mat');
P2 = plateaus(dataDir, 'ADC*A_Calibrate2.mat');

% errors of the converted current, A (ammeter is the reference)
P1.errA = (P1.adc - b) / a - P1.I;
P2.errA = (P2.adc - b) / a - P2.I;
P2.errModelA = P2.model - P2.I;            % what the model itself logged
P2.residCounts = P2.adc - (a * P2.I + b);

X = [P2.I ones(size(P2.I))]; b2 = X \ P2.adc;  % second set on its own
r2 = P2.adc - X * b2; dof = numel(r2) - 2;
se = sqrt(diag(inv(X' * X)) * (r2' * r2) / dof);
q = betaincinv(0.05, dof / 2, 0.5); ci2 = sqrt(dof * (1 - q) / q) * se;

% gain against each file's own zero, both sets pooled (line through the origin)
dI = [P1.I(2:end); P2.I(2:end)]; dA = [P1.adc(2:end) - P1.zero; P2.adc(2:end) - P2.zero];
g = (dI' * dA) / (dI' * dI);
rg = dA - g * dI; dofg = numel(rg) - 1;
qg = betaincinv(0.05, dofg / 2, 0.5); gci = sqrt(dofg * (1 - qg) / qg) * sqrt((rg' * rg) / dofg / (dI' * dI));
P2.errOwnZeroA = (P2.adc(2:end) - P2.zero) / g - P2.I(2:end);

% figure
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
ink = hex('#0b0b0b'); ink2 = hex('#52514e'); grid0 = hex('#e1e0d9');
blue = hex('#2a78d6'); orange = hex('#eb6834'); band = hex('#f0efec');
fig = figure('Color', 'w', 'Visible', 'off', 'Units', 'centimeters', 'Position', [2 2 17 16]);
tl = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
style = @(ax) set(ax, 'Color', 'w', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], 'FontSize', 8.5, ...
    'XColor', ink2, 'YColor', ink2, 'LineWidth', 0.6, 'GridColor', grid0, 'GridAlpha', 1, 'XGrid', 'on', 'YGrid', 'on', ...
    'Layer', 'bottom');
xl = [-0.2 5.5];

ax = nexttile(tl); style(ax); hold(ax, 'on');
h1 = plot(ax, xl, a * xl + b, '-', 'Color', ink2, 'LineWidth', 1.1);
h2 = plot(ax, P1.I, P1.adc, 'o', 'MarkerSize', 6, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
h3 = plot(ax, P2.I, P2.adc, 'o', 'MarkerSize', 4, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
text(ax, 0, 2490, sprintf('Calibration: ADC = %.3f I + %.2f\nSet 2 alone: ADC = %.3f I + %.2f', a, b, b2(1), b2(2)), ...
    'FontSize', 8, 'Color', ink, 'VerticalAlignment', 'top');
xlim(ax, xl); ylim(ax, [2100 2500]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, 'ADC reading, Current (PA1) (counts)');
lg = legend(ax, [h2 h3 h1], {'Set 1 (calibration)', 'Set 2 (validation)', 'Calibration line'}, ...
    'Location', 'southeast', 'Box', 'off', 'FontSize', 7.5, 'TextColor', ink);
lg.ItemTokenSize = [14 8];
title(ax, '(a) Both sets against the calibration', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, 'Plateau means, set 2 logged with the new conversion', 'FontSize', 8, 'Color', ink2);

ax = nexttile(tl); style(ax); hold(ax, 'on');
lim = 1000 * 0.02;                             % +/- 20 mA band
fill(ax, [xl fliplr(xl)], [-lim -lim lim lim], band, 'EdgeColor', 'none');
plot(ax, xl, [0 0], '-', 'Color', ink2, 'LineWidth', 0.9);
h4 = plot(ax, P1.I, 1000 * P1.errA, 'o', 'MarkerSize', 6, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
h5 = plot(ax, P2.I, 1000 * P2.errModelA, 'o', 'MarkerSize', 4, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
xlim(ax, xl); ylim(ax, [-60 60]);
xlabel(ax, 'Current, set and read on the ammeter (A)');
ylabel(ax, sprintf('Converted %s ammeter (mA)', char(8722)));
h6 = plot(ax, P2.I(2:end), 1000 * P2.errOwnZeroA, 'd', 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', ...
    'MarkerEdgeColor', ink, 'LineWidth', 0.9);
legend(ax, [h4 h5 h6], {'Set 1, converted with the line', 'Set 2, Current (A) logged by the model', ...
    sprintf('Set 2, own 0 A level and %.1f counts/A', g)}, ...
    'Location', 'southwest', 'Box', 'off', 'FontSize', 7.5, 'TextColor', ink);
text(ax, 5.45, lim, sprintf('\\pm20 mA'), 'FontSize', 7.5, 'Color', ink2, 'HorizontalAlignment', 'right', ...
    'VerticalAlignment', 'bottom');
title(ax, '(b) Current error', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('Set 2 as logged: RMS %.0f mA, largest %.0f mA', 1000 * sqrt(mean(P2.errModelA .^ 2)), ...
    1000 * max(abs(P2.errModelA))), 'FontSize', 8, 'Color', ink2);

ax = nexttile(tl); style(ax); hold(ax, 'on');
h7 = plot(ax, P1.when, P1.zero, 'o', 'MarkerSize', 6, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
h8 = plot(ax, P2.when, P2.zero, 'o', 'MarkerSize', 5, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
plot(ax, [min(P1.when) max(P2.when)], b * [1 1], '-', 'Color', ink2, 'LineWidth', 0.9);
text(ax, min(P1.when), b, sprintf(' line intercept %.2f', b), 'FontSize', 7.5, 'Color', ink2, 'VerticalAlignment', 'top');
xtickformat(ax, 'HH:mm'); ax.XAxis.SecondaryLabelFormatMode = 'manual'; ax.XAxis.SecondaryLabel.String = '';
ylim(ax, [2134 2140]);
xlabel(ax, 'Time the file was saved'); ylabel(ax, '0 A level (counts)');
legend(ax, [h7 h8], {'Set 1', 'Set 2'}, 'Location', 'southeast', 'Box', 'off', 'FontSize', 7.5, 'TextColor', ink);
title(ax, '(c) Zero drift', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('ADC with no current, per file: %.1f to %.1f counts', ...
    min([P1.zero; P2.zero]), max([P1.zero; P2.zero])), 'FontSize', 8, 'Color', ink2);

ax = nexttile(tl); style(ax); hold(ax, 'on');
plot(ax, xl, g * [1 1], '-', 'Color', ink2, 'LineWidth', 0.9);
plot(ax, xl, a * [1 1], '--', 'Color', ink2, 'LineWidth', 0.9);
plot(ax, P1.I(2:end), P1.gain, 'o', 'MarkerSize', 6, 'MarkerFaceColor', 'w', 'MarkerEdgeColor', blue, 'LineWidth', 1.1);
plot(ax, P2.I(2:end), P2.gain, 'o', 'MarkerSize', 5, 'MarkerFaceColor', orange, 'MarkerEdgeColor', orange);
text(ax, -0.1, g, sprintf('both sets, own zero %.2f', g), 'FontSize', 7.5, 'Color', ink2, ...
    'HorizontalAlignment', 'left', 'VerticalAlignment', 'bottom');
text(ax, 5.45, a, sprintf('calibration line %.2f', a), 'FontSize', 7.5, 'Color', ink2, ...
    'HorizontalAlignment', 'right', 'VerticalAlignment', 'top');
xlim(ax, xl); ylim(ax, [65.6 66.9]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, 'Gain, (plateau - own 0 A) / I (counts/A)');
title(ax, '(d) Gain of each step', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('Pooled: %.2f \\pm %.2f counts/A (95 %%)', g, gci), 'FontSize', 8, 'Color', ink2);

file = fullfile(figDir, 'report_23_adc_calibration_validation.png');
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);

T = table(P2.I, P2.adc, P2.adcSD, a * P2.I + b, P2.residCounts, P2.model, 1000 * P2.errModelA, ...
    'VariableNames', {'ammeterA', 'adcMean', 'adcSD', 'lineADC', 'residualCounts', 'modelCurrentA', 'errormA'});
writetable(T, fullfile(figDir, 'adc_validation.csv'));
out = struct('table', T, 'set1', P1, 'set2', P2, 'calibration', [a b], 'set2Fit', b2', 'set2ci95', ci2', ...
    'gainOwnZero', g, 'gainOwnZeroCI', gci, 'rmsOwnZeromA', 1000 * sqrt(mean(P2.errOwnZeroA .^ 2)), ...
    'rmsErrmA', 1000 * sqrt(mean(P2.errModelA .^ 2)), 'maxErrmA', 1000 * max(abs(P2.errModelA)), 'file', file);
end

function P = plateaus(dataDir, pattern)
% Plateau means of the raw ADC count and of the converted current, plus a
% pooled 0 A point from the off parts of every file.
files = dir(fullfile(dataDir, pattern));
n = numel(files); trim = 0.3;
I = zeros(n, 1); adc = I; adcSD = I; model = I; zero = I; when = NaT(n, 1);
offX = []; offY = [];
for k = 1:n
    I(k) = str2double(regexp(files(k).name, '^ADC([\d.]+)A_', 'tokens', 'once'));
    d = load(fullfile(files(k).folder, files(k).name)).data;
    v = d.get('Current (PA1)').Values; t = v.Time; x = double(squeeze(v.Data));
    y = double(squeeze(d.get('Current (A)').Values.Data));
    on = x > (median(x(t < 1)) + max(x)) / 2;
    i1 = find(on, 1); i2 = find(on, 1, 'last');
    keep = t >= t(i1) + trim & t <= t(i2) - trim;
    off = (t <= t(i1) - trim) | (t >= t(i2) + trim);
    adc(k) = mean(x(keep)); adcSD(k) = std(x(keep)); model(k) = mean(y(keep));
    zero(k) = mean(x(off)); when(k) = datetime(files(k).datenum, 'ConvertFrom', 'datenum');
    offX = [offX; x(off)]; offY = [offY; y(off)]; %#ok<AGROW>
end
[I, o] = sort(I);
P.I = [0; I]; P.adc = [mean(offX); adc(o)]; P.adcSD = [std(offX); adcSD(o)]; P.model = [mean(offY); model(o)];
P.files = {files(o).name}';
P.zero = zero(o); P.when = when(o);           % per file: its own 0 A level and the time it was saved
P.gain = (adc(o) - zero(o)) ./ I;             % counts per A against the file's own zero
end

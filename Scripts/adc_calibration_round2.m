function out = adc_calibration_round2(dataDir, figDir)
%ADC_CALIBRATION_ROUND2  Current sensor calibration of 21 Nov 2026 (round 2).
%
%   out = adc_calibration_round2() reads Calibrate_<I>A.mat, I = 0 ... 6 A,
%   from Data/Round2/2026-11-21_ADC_Calibrate. In each file the current is
%   set and read on the ammeter and held for the whole 10 s recording, so
%   one point is the mean raw ADC count of "Current (PA1)" from 0.5 s to the
%   end (the first sample of every recording is a start-up glitch).
%
%   Current is the control variable, so it is on the x axis and the fit is
%   ADC = a * I + b (least squares). The model converts with the inverse,
%   I = (ADC - b) / a. The 19 Nov line (adc_calibration.m) is drawn for
%   comparison.
%
%   Writes ../Figures/round2/current_calibration/report_22b_adc_current_calibration_round2.png
%   and adc_calibration_round2.csv, and prints both equations.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(dataDir), dataDir = data_session_dir('ADC_Calibrate', '2026-11-21', 2); end
if nargin < 2 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round2', 'current_calibration'); end

files = dir(fullfile(dataDir, 'Calibrate_*A.mat'));
n = numel(files);
I = zeros(n, 1); adc = I; adcSD = I; nS = I;
tStart = 0.5;                                  % s, skips the start-up sample
for k = 1:n
    I(k) = str2double(regexp(files(k).name, '^Calibrate_([\d.]+)A', 'tokens', 'once'));
    v = load(fullfile(files(k).folder, files(k).name)).data.get('Current (PA1)').Values;
    t = v.Time; x = double(squeeze(v.Data));
    keep = t >= tStart;
    adc(k) = mean(x(keep)); adcSD(k) = std(x(keep)); nS(k) = nnz(keep);
end
[I, o] = sort(I); adc = adc(o); adcSD = adcSD(o); nS = nS(o);

X = [I ones(n, 1)];
b = X \ adc;                                   % ADC = b(1) * I + b(2)
r = adc - X * b;                               % residual, counts
dof = n - 2;
se = sqrt(diag(inv(X' * X)) * (r' * r) / dof);
q = betaincinv(0.05, dof / 2, 0.5); ci = sqrt(dof * (1 - q) / q) * se;   % 95 %, without the Statistics Toolbox
R2 = 1 - sum(r .^ 2) / sum((adc - mean(adc)) .^ 2);
inv1 = [1 / b(1), -b(2) / b(1)];               % I = inv1(1) * ADC + inv1(2)
rA = r / b(1);                                 % residual in A

old = [66.3185, 2137.5638];                    % 19 Nov line, ADC = a * I + b
Iold = (adc - old(2)) / old(1);                % these points read with the 19 Nov line

% figure
hex = @(s) sscanf(s(2:end), '%2x%2x%2x', [1 3]) / 255;
ink = hex('#0b0b0b'); ink2 = hex('#52514e'); grid0 = hex('#e1e0d9');
blue = hex('#2a78d6'); orange = hex('#eb6834');
fig = figure('Color', 'w', 'Visible', 'off', 'Units', 'centimeters', 'Position', [2 2 17 9.4]);
tl = tiledlayout(fig, 1, 2, 'TileSpacing', 'compact', 'Padding', 'compact');
style = @(ax) set(ax, 'Color', 'w', 'Box', 'off', 'TickDir', 'out', 'TickLength', [0.008 0.008], 'FontSize', 8.5, ...
    'XColor', ink2, 'YColor', ink2, 'LineWidth', 0.6, 'GridColor', grid0, 'GridAlpha', 1, 'XGrid', 'on', 'YGrid', 'on');
xl = [-0.2 6.4];

ax = nexttile(tl); style(ax); hold(ax, 'on');
h0 = plot(ax, xl, old(1) * xl + old(2), '--', 'Color', orange, 'LineWidth', 1.0);
h1 = plot(ax, xl, b(1) * xl + b(2), '-', 'Color', ink, 'LineWidth', 1.3);
hP = plot(ax, I, adc, 'o', 'MarkerSize', 6, 'MarkerFaceColor', blue, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6);
text(ax, 0, 2590, sprintf('ADC = %.3f I + %.2f\nR^2 = %.5f', b(1), b(2), R2), ...
    'FontSize', 8.5, 'Color', ink, 'VerticalAlignment', 'top');
xlim(ax, xl); ylim(ax, [2100 2600]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, 'ADC reading, Current (PA1) (counts)');
lg = legend(ax, [hP h1 h0], {'21 Nov, mean of each recording', 'Fit, 21 Nov', '19 Nov line'}, ...
    'Location', 'southeast', 'Box', 'off', 'FontSize', 7.5, 'TextColor', ink);
lg.ItemTokenSize = [14 8];
title(ax, '(a) ADC reading against current', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('%d currents, %.1f%s10 s of each recording', n, tStart, char(8211)), 'FontSize', 8, 'Color', ink2);

ax = nexttile(tl); style(ax); hold(ax, 'on');
plot(ax, xl, [0 0], '-', 'Color', ink, 'LineWidth', 1.1);
h3 = plot(ax, I, 1000 * rA, 'o', 'MarkerSize', 6, 'MarkerFaceColor', blue, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6);
h4 = plot(ax, I, 1000 * (Iold - I), 's', 'MarkerSize', 5, 'MarkerFaceColor', orange, 'MarkerEdgeColor', 'w', 'LineWidth', 0.6);
xlim(ax, xl); ylim(ax, [-50 250]);
xlabel(ax, 'Current, set and read on the ammeter (A)'); ylabel(ax, 'Reading error (mA)');
legend(ax, [h3 h4], {'With the 21 Nov fit', 'With the 19 Nov line'}, 'Location', 'northwest', 'Box', 'off', ...
    'FontSize', 7.5, 'TextColor', ink);
title(ax, '(b) Error of the converted reading', 'FontWeight', 'bold', 'FontSize', 9.5, 'Color', ink);
ax.TitleHorizontalAlignment = 'left';
subtitle(ax, sprintf('21 Nov fit: RMS %.0f mA, worst %.0f mA', 1000 * sqrt(mean(rA .^ 2)), 1000 * max(abs(rA))), ...
    'FontSize', 8, 'Color', ink2);

if ~isfolder(figDir), mkdir(figDir); end
file = fullfile(figDir, 'report_22b_adc_current_calibration_round2.png');
exportgraphics(fig, file, 'Resolution', 300, 'BackgroundColor', 'white');
close(fig);

T = table(I, adc, adcSD, nS, b(1) * I + b(2), r, rA, Iold, ...
    'VariableNames', {'ammeterA', 'adcMean', 'adcSD', 'nSamples', 'fitADC', 'residualCounts', 'residualA', 'readWith19NovLineA'});
writetable(T, fullfile(figDir, 'adc_calibration_round2.csv'));

out = struct('table', T, 'slope', b(1), 'intercept', b(2), 'ci95', ci, 'R2', R2, ...
    'inverse', inv1, 'oldLine', old, 'files', {{files.name}'}, 'file', file);
fprintf('ADC = %.4f * I %+.4f   (counts, I in A)\n', b(1), b(2));
fprintf('  slope 95%% +/- %.4f counts/A, intercept +/- %.3f counts, R^2 = %.6f\n', ci(1), ci(2), R2);
fprintf('  inverse for the model: I = (ADC - %.4f) / %.4f\n', b(2), b(1));
end

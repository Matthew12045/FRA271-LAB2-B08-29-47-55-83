function lowpass_compare(fcList, order, dataFile, figDir, signalName)
%LOWPASS_COMPARE  Compare Butterworth low-pass cutoffs on one recorded sweep.
%
%   lowpass_compare([10 2], 2) filters Motor Angular Velocity from the
%   first sweep in ../Data/Round1/2026-11-17_Calibrate_Sweep with each cutoff in fcList (Hz) at the given
%   order, and draws the raw and filtered speed on a settled stretch and on
%   a duty step, plus the gain of each filter against frequency. The figure
%   is saved in ../Figures/round1/fft_lowpass. Up to three cutoffs.
%
%   lowpass_compare([10 2], 2, [], [], 'Current (A)') does the same for
%   another logged signal.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(fcList), fcList = [10 2]; end
if nargin < 2 || isempty(order),  order = 2; end
if nargin < 3 || isempty(dataFile)
    d = dir(fullfile(data_session_dir('Calibrate_Sweep', '2026-11-17'), '*sweep*.mat'));
    assert(~isempty(d), 'No sweep recording found in ../Data/Round1/2026-11-17_Calibrate_Sweep');
    dataFile = fullfile(d(1).folder, d(1).name);
end
if nargin < 4 || isempty(figDir), figDir = fullfile(here, '..', 'Figures', 'round1', 'fft_lowpass'); end
if nargin < 5 || isempty(signalName), signalName = 'Motor Angular Velocity'; end
assert(numel(fcList) <= 3, 'Compare at most three cutoffs.');
if strcmp(signalName, 'Motor Angular Velocity')
    yText = 'Speed (rad/s)'; what = 'speed'; tag = '';
else
    yText = signalName; what = lower(strtok(signalName, ' (')); tag = [what '_'];
end

s  = load(dataFile, 'data');
ds = s.data;
v  = ds.getElement(signalName).Values;
t  = v.Time;
w  = double(v.Data);
id = double(ds.getElement('step_id').Values.Data);
ok = double(ds.getElement('is_steady').Values.Data) == 1;
du = double(ds.getElement('Duty (%)').Values.Data);
fs = round(1 / median(diff(t)), 6);

nF = numel(fcList);
wf = zeros(numel(w), nF);
b  = cell(nF, 1); a = cell(nF, 1);
for j = 1:nF
    [b{j}, a{j}] = butter(order, fcList(j) / (fs/2));
    wf(:, j) = filter(b{j}, a{j}, w);            % causal, as it would run live
end
names = arrayfun(@(fc) sprintf('%g Hz', fc), fcList, 'UniformOutput', false);

c.surface = [0.988 0.988 0.984]; c.text = [0.043 0.043 0.043]; c.muted = [0.322 0.318 0.306];
c.grid = [0.91 0.906 0.89]; c.raw = [0.66 0.66 0.64];
c.series = [0.165 0.471 0.839; 0.922 0.408 0.204; 0.106 0.686 0.478];   % blue, orange, aqua

ids  = unique(id(ok))';
kMid = ids(min(3, numel(ids)));                  % a mid-sweep duty step

fig = figure('Name', 'Low-pass cutoffs compared', 'NumberTitle', 'off', 'Color', c.surface, ...
    'Units', 'pixels', 'Position', [80 60 1000 980]);
tl  = tiledlayout(fig, 3, 1, 'TileSpacing', 'compact', 'Padding', 'compact');

% 1. Settled speed
ax  = nexttile(tl); hold(ax, 'on');
sel = find(ok & id == kMid);
sel = sel(1:min(numel(sel), round(2*fs)));
h   = gobjects(nF + 1, 1);
h(1) = plot(ax, t(sel), w(sel), 'Color', c.raw, 'LineWidth', 1);
for j = 1:nF
    h(j+1) = plot(ax, t(sel), wf(sel, j), 'Color', c.series(j, :), 'LineWidth', 2);
end
xlim(ax, t(sel([1 end]))); xlabel(ax, 'Time (s)'); ylabel(ax, yText);
styleAxes(ax, c);
panelTitle(ax, c, sprintf('Settled %s at %g %% duty: ripple std %s', what, du(sel(1)), ...
    strjoin([{sprintf('raw %.3g', std(w(sel)))}, arrayfun(@(j) sprintf('%s %.3g', names{j}, std(wf(sel, j))), ...
    1:nF, 'UniformOutput', false)], ', ')));
lg = legend(ax, h, [{'Raw'}, names], 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
lg.TextColor = c.text;

% 2. Duty step
ax  = nexttile(tl); hold(ax, 'on');
i0  = find(id == kMid, 1);
sel = i0 - round(0.1*fs) : i0 + round(0.9*fs);
tm  = 1e3 * (t(sel) - t(i0));
plot(ax, tm, w(sel), 'Color', c.raw, 'LineWidth', 1);
for j = 1:nF
    plot(ax, tm, wf(sel, j), 'Color', c.series(j, :), 'LineWidth', 2);
end
xlim(ax, [-100 900]); xlabel(ax, 'Time after the duty step command (ms)'); ylabel(ax, yText);
styleAxes(ax, c);
panelTitle(ax, c, sprintf('Duty step %g %% to %g %%: how far each filter lags', du(i0-1), du(i0)));
lg = legend(ax, [{'Raw'}, names], 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
lg.TextColor = c.text;

% 3. Filter gain against frequency
ax  = nexttile(tl); hold(ax, 'on');
fq  = logspace(log10(0.2), log10(fs/2), 600);
for j = 1:nF
    H = freqz(b{j}, a{j}, fq, fs);
    plot(ax, fq, 20*log10(abs(H)), 'Color', c.series(j, :), 'LineWidth', 2);
    text(ax, fcList(j), -7, sprintf('%g Hz, -3 dB  ', fcList(j)), 'Color', c.muted, 'FontSize', 9, ...
        'VerticalAlignment', 'top', 'HorizontalAlignment', 'right');
    plot(ax, fcList(j), -3, 'o', 'MarkerSize', 7, 'MarkerFaceColor', c.series(j, :), ...
        'MarkerEdgeColor', c.surface, 'LineWidth', 1.5, 'HandleVisibility', 'off');
end
set(ax, 'XScale', 'log'); xlim(ax, [0.2 fs/2]); ylim(ax, [-80 5]);
xticks(ax, [0.2 0.5 1 2 5 10 20 50 100 200 500]); yticks(ax, -80:20:0);
xlabel(ax, 'Frequency (Hz)'); ylabel(ax, 'Gain (dB)');
styleAxes(ax, c);
panelTitle(ax, c, 'Filter gain: what each cutoff lets through');
lg = legend(ax, names, 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
lg.TextColor = c.text;

[~, base] = fileparts(dataFile);
title(tl, sprintf('Order-%d Butterworth low-pass: %s', order, strjoin(names, ' against ')), ...
    'FontWeight', 'bold', 'FontSize', 13, 'Color', c.text);
subtitle(tl, sprintf('Causal filters at fs = %g Hz on the recorded %s. Recording: %s', fs, what, ...
    strrep(base, '_', '\_')), 'FontSize', 10, 'Color', c.muted);
out = fullfile(figDir, sprintf('lowpass_compare_%sorder%d_%s.png', tag, order, strjoin(arrayfun(@(fc) sprintf('%gHz', fc), ...
    fcList, 'UniformOutput', false), '_')));
exportgraphics(fig, out, 'Resolution', 200);
fprintf('Saved %s\n', out);
end

function styleAxes(ax, c)
set(ax, 'Color', c.surface, 'Box', 'off', 'TickDir', 'out', 'FontSize', 10, 'XColor', c.muted, ...
    'YColor', c.muted, 'LineWidth', 0.75, 'GridColor', c.grid, 'GridAlpha', 1, 'XMinorGrid', 'off', ...
    'XMinorTick', 'off', 'Layer', 'bottom');
grid(ax, 'on');
end

function panelTitle(ax, c, txt)
title(ax, txt, 'FontWeight', 'normal', 'FontSize', 10, 'Color', c.text);
ax.TitleHorizontalAlignment = 'left';
end

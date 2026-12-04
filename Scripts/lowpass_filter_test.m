function results = lowpass_filter_test(fc, order, dataDir, figDir, signalName)
%LOWPASS_FILTER_TEST  Try a Butterworth low-pass filter on the recorded speed.
%
%   results = lowpass_filter_test(fc, order) filters Motor Angular Velocity
%   from every recording in ../Data/Round1/2026-11-17_Calibrate_Sweep with a causal Butterworth filter of the
%   given cutoff (Hz) and order, exactly as a Discrete Transfer Fcn block
%   would in the model. It reports how much the ripple shrinks in each
%   settled window and how much slower each duty step becomes, and saves
%   one figure in ../Figures/round1/fft_lowpass.
%
%   Step times are measured from when the board echoes the new PWM command,
%   not from the command itself, because the logged data lags the command
%   by a link delay that grows during a run.
%
%   results = lowpass_filter_test(fc, order, [], [], 'Current (A)') does the
%   same for another logged signal. Step times are only reported for speed.
%
%   Defaults: fc = 10 Hz, order = 2, signal Motor Angular Velocity.

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(fc),      fc = 10; end
if nargin < 2 || isempty(order),   order = 2; end
if nargin < 3 || isempty(dataDir), dataDir = data_session_dir('Calibrate_Sweep', '2026-11-17'); end
if nargin < 4 || isempty(figDir),  figDir  = fullfile(here, '..', 'Figures', 'round1', 'fft_lowpass'); end
if nargin < 5 || isempty(signalName), signalName = 'Motor Angular Velocity'; end
if ~exist(figDir, 'dir'), mkdir(figDir); end
isSpeed = strcmp(signalName, 'Motor Angular Velocity');
if isSpeed
    yText = 'Speed (rad/s)'; what = 'speed'; tag = '';
else
    yText = signalName; what = lower(strtok(signalName, ' (')); tag = [what '_'];
end

files = dir(fullfile(dataDir, '*.mat'));
assert(~isempty(files), 'No .mat files found in %s', dataDir);

rows  = {};      % settled windows: file, duty, raw std, filtered std
steps = {};      % duty steps: file, from, to, raw and filtered timings
keepForPlot = struct([]);
for r = 1:numel(files)
    s  = load(fullfile(files(r).folder, files(r).name), 'data');
    ds = s.data;
    v  = ds.getElement(signalName).Values;
    t  = v.Time;
    w  = double(v.Data);
    id = double(ds.getElement('step_id').Values.Data);
    ok = double(ds.getElement('is_steady').Values.Data) == 1;
    du = double(ds.getElement('Duty (%)').Values.Data);
    ec = double(ds.getElement('PWM Range (echo)').Values.Data);
    fs = round(1 / median(diff(t)), 6);

    [b, a] = butter(order, fc / (fs/2));
    wf = filter(b, a, w);                       % causal, as it would run live

    ids = unique(id(ok))';
    meanRaw = nan(size(ids));
    for k = 1:numel(ids)
        sel = ok & id == ids(k);
        meanRaw(k) = mean(w(sel));
        if ~isSpeed || meanRaw(k) > 1           % for speed, skip steps where the motor is not turning
            rows(end+1, :) = {files(r).name, du(find(sel, 1)), meanRaw(k), std(w(sel)), std(wf(sel)), ...
                mean(wf(sel)) - meanRaw(k)}; %#ok<AGROW>
        end
    end
    for k = 2:numel(ids)
        if ~isSpeed || meanRaw(k) <= 1, continue, end
        i0   = find(id == ids(k), 1);
        span = i0:i0 + round(0.6*fs);
        lo   = meanRaw(k-1); hi = meanRaw(k);
        yr   = (w(span)  - lo) / (hi - lo);
        yf   = (wf(span) - lo) / (hi - lo);
        link = 1e3 * (find(abs(ec(i0:end) - ec(i0-1)) > 1, 1) - 1) / fs;      % command to echo, ms
        steps(end+1, :) = {files(r).name, du(i0-1), du(i0), link, ...
            crossTime(yr, 0.632, fs) - link, crossTime(yf, 0.632, fs) - link, ...
            crossTime(yr, 0.9, fs) - link,   crossTime(yf, 0.9, fs) - link}; %#ok<AGROW>
    end
    if numel(ids) > 1 && isempty(keepForPlot)
        keepForPlot = struct('t', t, 'w', w, 'wf', wf, 'id', id, 'ok', ok, 'du', du, 'name', files(r).name);
    end
end

results.fc = fc;
results.order = order;
results.b = b;
results.a = a;
results.signal = signalName;
results.settled = cell2table(rows, 'VariableNames', ...
    {'File', 'Duty_pct', 'Mean', 'Raw_std', 'Filtered_std', 'Mean_shift'});
results.settled.Ripple_left_pct = 100 * results.settled.Filtered_std ./ results.settled.Raw_std;
if isempty(steps), steps = cell(0, 8); end
results.steps = cell2table(steps, 'VariableNames', ...
    {'File', 'From_pct', 'To_pct', 'Link_delay_ms', 'Raw_t63_ms', 'Filtered_t63_ms', 'Raw_t90_ms', 'Filtered_t90_ms'});

fprintf('\nButterworth low-pass on %s, order %d, cutoff %g Hz, fs = %g Hz\n', signalName, order, fc, fs);
fprintf('\nSettled windows (ripple = standard deviation of the signal)\n'); disp(results.settled);
if isSpeed
    fprintf('Duty steps (time to reach 63 %% and 90 %% of the step, link delay removed)\n'); disp(results.steps);
end

%% Figure: raw against filtered on a settled stretch and on a duty step
if ~isempty(keepForPlot)
    c  = struct('raw', [0.165 0.471 0.839], 'filt', [0.922 0.408 0.204], 'text', [0.043 0.043 0.043], ...
        'muted', [0.322 0.318 0.306], 'grid', [0.91 0.906 0.89], 'surface', [0.988 0.988 0.984]);
    p   = keepForPlot;
    ids = unique(p.id(p.ok))';
    kMid = ids(min(3, numel(ids)));                         % a mid-sweep duty step
    fig = figure('Name', ['Raw against filtered ' what], 'NumberTitle', 'off', 'Color', c.surface, ...
        'Units', 'pixels', 'Position', [80 80 1000 720]);
    tl  = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');

    ax  = nexttile(tl); hold(ax, 'on');
    sel = find(p.ok & p.id == kMid);
    sel = sel(1:min(numel(sel), round(1.5*fs)));
    h1  = plot(ax, p.t(sel), p.w(sel),  'Color', c.raw,  'LineWidth', 1);
    h2  = plot(ax, p.t(sel), p.wf(sel), 'Color', c.filt, 'LineWidth', 2);
    xlabel(ax, 'Time (s)'); ylabel(ax, yText); xlim(ax, p.t(sel([1 end])));
    styleAxes(ax, c);
    title(ax, sprintf('Settled %s at %g %% duty: ripple before and after', what, p.du(sel(1))), ...
        'FontWeight', 'normal', 'FontSize', 10, 'Color', c.text);
    ax.TitleHorizontalAlignment = 'left';
    lg = legend(ax, [h1 h2], {'Raw', 'Filtered'}, 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
    lg.TextColor = c.text;

    ax  = nexttile(tl); hold(ax, 'on');
    i0  = find(p.id == kMid, 1);
    sel = i0 - round(0.05*fs) : i0 + round(0.35*fs);
    plot(ax, 1e3 * (p.t(sel) - p.t(i0)), p.w(sel),  'Color', c.raw,  'LineWidth', 1);
    plot(ax, 1e3 * (p.t(sel) - p.t(i0)), p.wf(sel), 'Color', c.filt, 'LineWidth', 2);
    xlabel(ax, 'Time after the duty step (ms)'); ylabel(ax, yText);
    xlim(ax, [-50 350]);
    styleAxes(ax, c);
    title(ax, sprintf('Duty step %g %% to %g %%: how much the filter delays the response', p.du(i0-1), p.du(i0)), ...
        'FontWeight', 'normal', 'FontSize', 10, 'Color', c.text);
    ax.TitleHorizontalAlignment = 'left';
    lg = legend(ax, {'Raw', 'Filtered'}, 'Location', 'eastoutside', 'Box', 'off', 'FontSize', 10);
    lg.TextColor = c.text;

    title(tl, sprintf('Order-%d Butterworth low-pass at %g Hz on the recorded %s', order, fc, what), ...
        'FontWeight', 'bold', 'FontSize', 13, 'Color', c.text);
    subtitle(tl, sprintf('Causal filter at fs = %g Hz, as it would run in the model. Recording: %s', fs, ...
        strrep(p.name, '_', '\_')), 'FontSize', 10, 'Color', c.muted);
    results.figure = fullfile(figDir, sprintf('lowpass_test_%sorder%d_%gHz.png', tag, order, fc));
    exportgraphics(fig, results.figure, 'Resolution', 200);
end
if nargout == 0, clear results; end
end

function ms = crossTime(y, level, fs)
% Time in ms for a normalised step response to first reach the given level.
i = find(y >= level, 1);
if isempty(i), ms = NaN; else, ms = 1e3 * (i - 1) / fs; end
end

function styleAxes(ax, c)
set(ax, 'Color', c.surface, 'Box', 'off', 'TickDir', 'out', 'FontSize', 10, 'XColor', c.muted, ...
    'YColor', c.muted, 'LineWidth', 0.75, 'GridColor', c.grid, 'GridAlpha', 1, 'Layer', 'bottom');
grid(ax, 'on');
end

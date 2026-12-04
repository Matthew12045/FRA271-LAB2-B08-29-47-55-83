function live_signal_view(windowSec)
%LIVE_SIGNAL_VIEW  Live plot of the run MotorXploer_dcmotorlab is recording.
%
%   live_signal_view opens a figure that redraws twice a second from the
%   newest MotorXploer_dcmotorlab run in the Simulation Data Inspector:
%   duty, PWM command with the board's echo, motor speed and current.
%   It moves on to each new run by itself, so it follows a whole sweep.
%   Close the figure to stop it.
%
%   live_signal_view(windowSec) shows only the last windowSec seconds
%   (default: the whole run).

if nargin < 1, windowSec = inf; end
mdl = 'MotorXploer_dcmotorlab';
old = findall(groot, 'Type', 'figure', 'Tag', 'live_signal_view');
delete(old);

fig = figure('Name', 'Live signal log', 'NumberTitle', 'off', 'Tag', 'live_signal_view', 'Color', 'w');
tl = tiledlayout(fig, 4, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
spec = {'Duty (%)',                {'Duty (%)'},                         [0.00 0.45 0.74];
        'PWM (counts)',            {'PWM Command', 'PWM Range (echo)'},  [0.00 0.45 0.74; 0.85 0.33 0.10];
        'Speed (rad/s)',           {'Motor Angular Velocity'},           [0.47 0.67 0.19];
        'Current (A)',             {'Current (A)'},                      [0.49 0.18 0.56]};
V.lines = cell(4, 1);
V.axes  = gobjects(4, 1);
for p = 1:4
    ax = nexttile(tl);
    hold(ax, 'on'); grid(ax, 'on'); box(ax, 'on');
    ylabel(ax, spec{p, 1});
    for k = 1:numel(spec{p, 2})
        V.lines{p}(k) = plot(ax, NaN, NaN, 'Color', spec{p, 3}(k, :), 'LineWidth', 1, 'DisplayName', spec{p, 2}{k});
    end
    if numel(spec{p, 2}) > 1, legend(ax, 'Location', 'northwest'); end
    V.axes(p) = ax;
end
xlabel(V.axes(end), 'Time (s)');
linkaxes(V.axes, 'x');
V.title = title(tl, 'waiting for a run', 'FontWeight', 'bold');
V.spec = spec;
V.mdl = mdl;
V.windowSec = windowSec;

t = timer('ExecutionMode', 'fixedSpacing', 'Period', 0.5, 'BusyMode', 'drop', ...
    'TimerFcn', @(tt, ~) redraw(tt, fig), 'UserData', V);
fig.CloseRequestFcn = @(f, ~) closeView(f, t);
start(t);
end

function redraw(t, fig)
if ~isvalid(fig), stop(t); delete(t); return, end
V = t.UserData;
try
    ids = Simulink.sdi.getAllRunIDs;
    run = [];
    for k = numel(ids):-1:1
        r = Simulink.sdi.getRun(ids(k));
        if strcmp(r.Model, V.mdl) || (startsWith(r.Name, 'Run ') && endsWith(r.Name, [': ' V.mdl]))
            run = r; break
        end
    end
    if isempty(run), return, end
    tEnd = 0;
    for p = 1:4
        for k = 1:numel(V.spec{p, 2})
            s = run.getSignalsByName(V.spec{p, 2}{k});
            if isempty(s), continue, end
            v = s(1).Values;
            x = v.Time; y = double(squeeze(v.Data));
            if isfinite(V.windowSec) && ~isempty(x)
                keep = x >= x(end) - V.windowSec; x = x(keep); y = y(keep);
            end
            set(V.lines{p}(k), 'XData', x, 'YData', y);
            if ~isempty(x), tEnd = max(tEnd, x(end)); end
        end
    end
    status = get_param(V.mdl, 'SimulationStatus');
    extra = '';
    sw = timerfind('Tag', 'bipolar_sweep');
    if ~isempty(sw), extra = ['  |  sweep: ' sw(1).UserData.message]; end
    V.title.String = sprintf('%s, %s, t = %.1f s (%s)%s', run.Name, string(run.DateCreated, 'HH:mm:ss'), tEnd, status, extra);
    if tEnd > 0
        lo = 0; if isfinite(V.windowSec), lo = max(0, tEnd - V.windowSec); end
        xlim(V.axes(1), [lo max(lo + 1, tEnd)]);
    end
    drawnow limitrate
catch err
    V.title.String = ['live view error: ' err.message];
end
end

function closeView(fig, t)
try, stop(t); delete(t); catch, end %#ok<NOCOM>
delete(fig);
end

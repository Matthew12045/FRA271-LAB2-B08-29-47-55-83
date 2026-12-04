function follow_in_inspector(signals)
%FOLLOW_IN_INSPECTOR  Keep the Simulation Data Inspector on the newest run.
%
%   follow_in_inspector plots Motor Angular Velocity of the newest
%   MotorXploer_dcmotorlab run in the Simulation Data Inspector, and does it
%   again each time a new run starts. The Inspector window does not list
%   runs that start while it is open (they stay hidden until it is opened
%   again), so on each new run it closes and reopens the window. The data
%   itself is never touched.
%
%   follow_in_inspector({'Motor Angular Velocity', 'Current (A)'}) plots
%   those signals, one per row.
%
%   The axes are fixed to the whole run (0 to StopTime), with a y range per
%   signal (speed +-250 rad/s, duty +-110 %, current +-6 A).
%
%   To stop following:  stop(timerfind('Tag','follow_in_inspector'))

if nargin < 1, signals = {'Motor Angular Velocity'}; end
signals = cellstr(signals);
delete(timerfind('Tag', 'follow_in_inspector'));
F.signals = signals;
F.mdl = 'MotorXploer_dcmotorlab';
F.shown = -1;
t = timer('Tag', 'follow_in_inspector', 'ExecutionMode', 'fixedSpacing', 'Period', 2, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', F);
start(t);
end

function tick(t, ~)
F = t.UserData;
try
    ids = Simulink.sdi.getAllRunIDs;
    for k = numel(ids):-1:1
        r = Simulink.sdi.getRun(ids(k));
        if strcmp(r.Model, F.mdl), break, end
        r = [];
    end
    if isempty(r) || r.ID == F.shown, return, end
    Simulink.sdi.close;
    Simulink.sdi.view;
    Simulink.sdi.clearAllSubPlots;
    Simulink.sdi.setSubPlotLayout(numel(F.signals), 1);
    for p = 1:numel(F.signals)
        s = r.getSignalsByName(F.signals{p});
        if ~isempty(s), s(1).plotOnSubPlot(p, 1, true); end
        setLimits(p, F.signals{p});
    end
    F.shown = r.ID;
    t.UserData = F;
catch err
    fprintf(2, 'follow_in_inspector: %s\n', err.message);
end
end

function setLimits(p, name)
% Fixed axes over the whole run, so the live plot does not zoom in on the first samples.
switch name
    case 'Motor Angular Velocity', y = [-250 250];
    case 'Duty (%)',               y = [-110 110];
    case 'Current (A)',            y = [-6 6];
    otherwise,                     y = [];
end
stopTime = str2double(get_param('MotorXploer_dcmotorlab', 'StopTime'));
if isempty(y)
    Simulink.sdi.setSubplotLimits(p, 1, 'tRange', [0 stopTime]);
else
    Simulink.sdi.setSubplotLimits(p, 1, 'AllRange', [0 stopTime y]);
end
end

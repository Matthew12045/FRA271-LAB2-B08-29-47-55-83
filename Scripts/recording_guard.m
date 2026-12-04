function recording_guard(rootDir, maxLagSec)
%RECORDING_GUARD  Stop the recorders when a saved run shows the board stopped obeying.
%
%   recording_guard(rootDir) checks every run saved from now on under
%   rootDir (default: the folder of the round being recorded, for example
%   ../Data/Round2; folders named discarded_* are left out). In a good run
%   the board echoes the PWM command it was sent. If the echo differs from
%   the command in more than 15 % of the samples, the board has stopped
%   taking commands (seen on 21 Nov 2026: after a glitch on the serial link
%   it kept sending sensor data but echoed 0, and the motor stood still).
%   The guard then
%     - stops the chain, the recorders and the model,
%     - writes RECORDING_FAULT.txt in rootDir naming the bad run.
%   Each echo sample is compared with the commands of the last 0.6 s,
%   because the echo trails the command by up to about 0.2 s. Good runs
%   then measure under 1 % mismatch, the failed run 44 %.
%
%   Resetting the board brought it back (reset button, or "st-flash reset").
%
%   The guard also stops everything when the current sensor reads below
%   500 counts (it idles near 2140) in more than 5 % of a run: the supply of
%   the motor and the sensors is then off, while the board itself, powered
%   over USB, still echoes its commands (seen on 21 Nov 2026, 30 s into the
%   first locked anti-phase run at 5 Hz, which drew current peaks near 9 A).
%
%   recording_guard(rootDir, maxLagSec) sets how old a command the echo may
%   match (default 0.6 s, for the board on local USB). Over the Raspberry Pi
%   the link has gaps of about 1 s (22 Nov 2026), so use 1.5 there. A longer
%   allowance makes the check less strict.
%
%   To end the guard:  stop(timerfind('Tag','recording_guard'))

if nargin < 1 || isempty(rootDir), rootDir = fileparts(data_session_dir('x')); end
if nargin < 2 || isempty(maxLagSec), maxLagSec = 0.6; end
assert(isfolder(rootDir), 'No folder %s.', rootDir);
assert(isempty(timerfind('Tag', 'recording_guard')), 'A guard is already running.');

G.rootDir = rootDir;
G.seen    = runFiles(rootDir);     % runs already there are not checked
G.checked = 0;
G.maxLag  = round(1000 * maxLagSec);   % samples at 1 kHz
G.message = 'watching';
t = timer('Tag', 'recording_guard', 'ExecutionMode', 'fixedSpacing', 'Period', 15, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', G);
fprintf('Recording guard: watching %s.\n', rootDir);
start(t);
end

function tick(t, ~)
G = t.UserData;
files = setdiff(runFiles(G.rootDir), G.seen);
for k = 1:numel(files)
    G.seen{end + 1} = files{k};
    try
        [bad, dead] = runHealth(files{k}, G.maxLag);
    catch
        continue                    % not a run of this model (no echo signal)
    end
    G.checked = G.checked + 1;
    if bad > 0.15 || dead > 0.05
        if bad > 0.15
            G.message = sprintf('%s: the board echoed a different PWM command in %.0f %% of the samples', files{k}, 100 * bad);
        else
            G.message = sprintf('%s: the current sensor read below 500 counts in %.0f %% of the samples (motor and sensor supply off?)', files{k}, 100 * dead);
        end
        stopEverything();
        fid = fopen(fullfile(G.rootDir, 'RECORDING_FAULT.txt'), 'a');
        fprintf(fid, '%s  %s. Recorders stopped.\n', char(datetime('now')), G.message);
        fclose(fid);
        fprintf('[%s] Recording guard: %s. Recorders stopped.\n', char(datetime('now', 'Format', 'HH:mm:ss')), G.message);
        t.UserData = G;
        assignin('base', 'recording_guard_result', G);
        stop(t);
        return
    end
end
t.UserData = G;
end

function [bad, dead] = runHealth(file, maxLag)
% bad:  fraction of samples after 0.5 s in which the echoed PWM Range is none of the commands sent in the last maxLag samples.
% dead: fraction of those samples in which the current sensor reads below 500 counts.
d = load(file, 'data').data;
command = double(squeeze(d.get('PWM Command').Values.Data));
echo    = double(squeeze(d.get('PWM Range (echo)').Values.Data));
time    = d.get('PWM Command').Values.Time;
late    = time > 0.5;
% The echo is a command the board received earlier: it trails the command log by a few ms to
% about 0.2 s, and the delay changes through a run (measured on the recordings of 20 and 21 Nov
% 2026). So each echo sample is compared with every command of the last maxLag samples. Comparing sample
% by sample called a good run bad when the command was a ramp (21 Nov 2026, LAP warm-up of
% Exp Mode 16: 43 % "mismatch" on a run that was fine).
n = min(numel(command), numel(echo)); command = command(1:n); echo = echo(1:n); late = late(1:n);
nearest = inf(n, 1);
for lag = 0:min(maxLag, n - 1)
    nearest(1 + lag:end) = min(nearest(1 + lag:end), abs(echo(1 + lag:end) - command(1:end - lag)));
end
bad     = mean(nearest(late) > 2 | ~isfinite(echo(late)));
adc     = double(squeeze(d.get('Current (PA1)').Values.Data));
dead    = mean(adc(late) < 500);
end

function stopEverything()
for tag = {'recording_chain', 'noload_queue', 'noload_series', 'bipolar_sweep', 'lap_sm_sweep'}
    timers = timerfind('Tag', tag{1});
    if ~isempty(timers), stop(timers); end
end
mdl = 'MotorXploer_dcmotorlab';
if bdIsLoaded(mdl) && ~strcmp(get_param(mdl, 'SimulationStatus'), 'stopped')
    set_param(mdl, 'SimulationCommand', 'stop');
end
end

function files = runFiles(rootDir)
% Full paths of the .mat files under rootDir, discarded_* folders left out.
listing = dir(fullfile(rootDir, '**', '*.mat'));
paths   = fullfile({listing.folder}, {listing.name});
files   = paths(~contains(paths, 'discarded_'));
end

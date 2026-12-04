function run_bipolar_sweep(freqList, nCycles, restSec, firstRun, driveMode, maxStartSpeed)
%RUN_BIPOLAR_SWEEP  Exp Mode 7 cycles at several PWM frequencies, with rests.
%
%   run_bipolar_sweep runs the default plan: PWM frequencies
%   5, 10, 50, 200, 500, 2000, 5000, 10000 and 20000 Hz (steps of 2 to 5
%   times on a log scale), 5 cycles at each, 90 s rest between every cycle.
%   That is 45 runs, about 2 h 10 min.
%
%   run_bipolar_sweep(freqList, nCycles, restSec) sets the plan. One cycle is
%   Exp Mode 7 of MotorXploer_dcmotorlab: 2 s off, then duty -100, -90, ...,
%   +90, +100 %, each held 3 s and followed by 1 s at 0 % (86 s in all;
%   the run stops at 87 s; until 21 Nov 2026, and in all of round 1, it was
%   2.5 s held and 1.5 s at 0 %). Frequencies run in the order given, all cycles
%   of one before the next.
%
%   run_bipolar_sweep([], [], [], 12) resumes the default plan at run 12 of
%   45 (run k is cycle mod(k-1,nCycles)+1 of frequency ceil(k/nCycles)).
%
%   run_bipolar_sweep(freqList, nCycles, restSec, firstRun, 'lap') runs the
%   same cycles with locked anti-phase drive (Exp Mode 17; the default 'sm'
%   is sign-magnitude, Exp Mode 7). LAP needs PC6 -> MDD20A PWM1 and
%   PC7 -> MDD20A DIR1. Its cycles are saved to ../Data/Round2/<today>_Bipolar_LAP
%   as Bipolar_LAP_<freq>Hz_<cycle>.mat. In LAP the bridge switches the full
%   supply across the motor, so below about 200 Hz the motor carries close
%   to its stall current for the whole 3 s of every step.
%
%   run_bipolar_sweep(freqList, nCycles, restSec, firstRun, driveMode, 242)
%   adds a cool-down gate, for the cycles that heat the motor (LAP below
%   about 200 Hz). Before the first cycle of every PWM frequency the motor
%   is run for 4 s at full reverse duty and 20 kHz, and its no-load speed
%   is read: a motor with warm magnets turns faster. That frequency starts
%   only when the speed is at most 242 rad/s; otherwise the sweep waits
%   60 s and probes again (at most 50 times, then it records anyway). The
%   probe speed is written to start_speed_log.txt in the data folder.
%   Without this input there is no gate.
%   Only the first cycle is gated because the probe cannot judge the later
%   ones: straight after a cycle the warm winding makes the motor slower,
%   and the magnets warm up minutes later (seen on 21 Nov 2026: 238, 231,
%   233, 238, 240 rad/s before five 5 Hz cycles 60 s apart, then above
%   242 rad/s for more than 13 minutes).
%
%   Each cycle is saved from the Simulation Data Inspector to
%   ../Data/Round2/<today>_Bipolar as Bipolar_<freq>Hz_<cycle>.mat (variable "data", same
%   layout as a manual export). It never overwrites an existing file.
%
%   It runs on a timer, so MATLAB stays usable. It stops by itself if a run
%   ends early (for example because Stop was pressed) or if anything fails,
%   and then puts Exp Mode, Motor Frequency and StopTime back as they were.
%   To cancel it:  stop(timerfind('Tag','bipolar_sweep'))
%   The motor keeps whatever the model sends until the current run stops,
%   so press Stop in the model as well if you cancel mid-run.

if nargin < 1 || isempty(freqList), freqList = [5 10 50 200 500 2000 5000 10000 20000]; end
if nargin < 2 || isempty(nCycles),  nCycles  = 5;  end
if nargin < 3 || isempty(restSec),  restSec  = 90; end
if nargin < 4 || isempty(firstRun), firstRun = 1;  end
if nargin < 5 || isempty(driveMode), driveMode = 'sm'; end
driveMode = lower(char(driveMode));
assert(any(strcmp(driveMode, {'sm', 'lap'})), 'driveMode must be ''sm'' or ''lap''.');
isLap = strcmp(driveMode, 'lap');
if nargin < 6 || isempty(maxStartSpeed), maxStartSpeed = Inf; end

mdl = 'MotorXploer_dcmotorlab';
assert(bdIsLoaded(mdl), 'Open %s first.', mdl);
assert(strcmp(get_param(mdl, 'SimulationStatus'), 'stopped'), 'The model is already running.');
assert(isempty(timerfind('Tag', 'bipolar_sweep')), 'A sweep is already in progress.');
assert(all(freqList > 0 & freqList <= 20000), 'Frequencies must be between 0 and 20000 Hz.');

[c, f] = meshgrid(1:nCycles, freqList);
S.plan     = [reshape(f', [], 1) reshape(c', [], 1)];   % one row per run: [freqHz cycle]
assert(firstRun >= 1 && firstRun <= size(S.plan, 1), 'firstRun must be between 1 and %d.', size(S.plan, 1));
S.mdl      = mdl;
S.restSec  = restSec;
S.stopTime = 87;
sessions   = {'Bipolar', 'Bipolar_LAP'};
S.dataDir  = data_session_dir(sessions{1 + isLap});   % a new folder for each day of recording
prefixes   = {'Bipolar_', 'Bipolar_LAP_'};
S.prefix   = prefixes{1 + isLap};                    % start of every file name
S.expMode  = 7 + 10 * isLap;                         % 7 sign-magnitude, 17 locked anti-phase
S.restore  = {get_param([mdl '/Exp Mode'], 'Value'), get_param([mdl '/Motor Frequency'], 'Value'), get_param(mdl, 'StopTime')};
S.done     = firstRun - 1;
S.state    = 'start';
S.files    = {};
S.message  = 'starting';
S.clock    = tic;
S.idsBefore = [];
S.retries  = 0;
S.gate       = maxStartSpeed;                % rad/s, largest full-duty speed at which a cycle may start
S.probeMode  = 11 * isLap;                   % manual control: Exp Mode 11 (LAP) or 0 (SM)
S.coolSec    = 60;                           % wait between two probes
S.maxProbes  = 50;                           % then the cycle is recorded anyway
S.probed     = false;
S.probes     = 0;
S.probeSpeed = NaN;
if ~exist(S.dataDir, 'dir'), mkdir(S.dataDir); end
% Simulink's own error and warning messages for every run go to this file
S.diaryFile = fullfile(S.dataDir, sprintf('sweep_diagnostics_%s.txt', char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'))));
sldiagviewer.diary(S.diaryFile, 'UTF-8');
sldiagviewer.diary('on');

set_param([mdl '/Exp Mode'], 'Value', num2str(S.expMode));
set_param(mdl, 'StopTime', num2str(S.stopTime));

nLeft = size(S.plan, 1) - S.done;
fprintf('Bipolar sweep (%s, Exp Mode %d): %s Hz, %d cycles each, %g s rest; runs %d to %d, about %.0f min.\n', ...
    upper(driveMode), S.expMode, mat2str(freqList), nCycles, restSec, firstRun, size(S.plan, 1), (nLeft * S.stopTime + (nLeft - 1) * restSec) / 60);
t = timer('Tag', 'bipolar_sweep', 'ExecutionMode', 'fixedSpacing', 'Period', 1, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @finish, 'UserData', S);
start(t);
end

function tick(t, ~)
S = t.UserData;
n = size(S.plan, 1);
try
    switch S.state
        case 'start'
            if isfinite(S.gate) && ~S.probed && S.plan(S.done + 1, 2) == 1
                % cool-down gate: 4 s at full reverse duty, 20 kHz; the no-load speed tells how hot the motor is
                S.idsBefore = Simulink.sdi.getAllRunIDs;
                set_param([S.mdl '/Exp Mode'], 'Value', num2str(S.probeMode));
                set_param([S.mdl '/Motor Frequency'], 'Value', '20000');
                set_param([S.mdl '/PWM Range'], 'Value', '-65535');
                set_param(S.mdl, 'StopTime', '4');
                set_param(S.mdl, 'SimulationCommand', 'start');
                S.clock   = tic;
                S.state   = 'probe';
                S.message = sprintf('cool-down probe %d before run %d of %d', S.probes + 1, S.done + 1, n);
            else
                f = S.plan(S.done + 1, 1);
                set_param([S.mdl '/Exp Mode'], 'Value', num2str(S.expMode));
                set_param([S.mdl '/PWM Range'], 'Value', '0');
                set_param(S.mdl, 'StopTime', num2str(S.stopTime));
                set_param([S.mdl '/Motor Frequency'], 'Value', num2str(f));
                S.idsBefore = Simulink.sdi.getAllRunIDs;
                set_param(S.mdl, 'SimulationCommand', 'start');
                S.clock   = tic;
                S.state   = 'running';
                S.message = sprintf('run %d of %d (%g Hz, cycle %d) in progress', S.done + 1, n, f, S.plan(S.done + 1, 2));
                fprintf('[%s] Bipolar sweep: %s.\n', stamp, S.message);
            end

        case 'probe'
            if toc(S.clock) > 3 && strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
                S.clock = tic;
                S.state = 'probe_read';
            elseif toc(S.clock) > 60
                set_param(S.mdl, 'SimulationCommand', 'stop');
                S.state   = 'aborted';
                S.message = 'the cool-down probe did not finish in time; sweep stopped';
            end

        case 'probe_read'
            if toc(S.clock) >= 2                       % give the Data Inspector a moment to finish the run
                set_param([S.mdl '/PWM Range'], 'Value', '0');
                ids = setdiff(Simulink.sdi.getAllRunIDs, S.idsBefore);
                assert(~isempty(ids), 'The cool-down probe left no run in the Simulation Data Inspector.');
                probe = Simulink.sdi.exportRun(ids(end)).get('Motor Angular Velocity').Values;
                assert(probe.Time(end) >= 3.5, 'the cool-down probe ended early');
                S.probeSpeed = abs(mean(double(squeeze(probe.Data(probe.Time >= 2)))));
                assert(S.probeSpeed > 150, 'the cool-down probe read only %.0f rad/s at full duty (power or wiring?)', S.probeSpeed);
                S.probes = S.probes + 1;
                if S.probeSpeed <= S.gate || S.probes >= S.maxProbes
                    S.probed = true;
                    S.state  = 'start';
                    fprintf('[%s] Bipolar sweep: probe %d read %.1f rad/s (limit %g); starting run %d.\n', stamp, S.probes, S.probeSpeed, S.gate, S.done + 1);
                else
                    S.state   = 'cool';
                    S.clock   = tic;
                    S.message = sprintf('motor too warm for run %d of %d (probe %d: %.1f rad/s, limit %g); waiting %g s', ...
                        S.done + 1, n, S.probes, S.probeSpeed, S.gate, S.coolSec);
                    fprintf('[%s] Bipolar sweep: %s.\n', stamp, S.message);
                end
            end

        case 'cool'
            if toc(S.clock) >= S.coolSec
                S.state = 'start';
            end

        case 'running'
            if toc(S.clock) > 3 && strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
                if toc(S.clock) < 0.9 * S.stopTime && S.retries < 2 && ~loggedAnything(S.idsBefore)
                    % the run never got going (no samples at all): usually the board link, so try again
                    S.retries = S.retries + 1;
                    S.state   = 'retry';
                    S.clock   = tic;
                    fprintf('[%s] Bipolar sweep: run %d logged no data; trying again in 5 s (retry %d of 2, see %s).\n', ...
                        stamp, S.done + 1, S.retries, S.diaryFile);
                elseif toc(S.clock) < 0.9 * S.stopTime
                    S.state   = 'aborted';
                    S.message = sprintf('run %d ended early after %.0f s; sweep stopped', S.done + 1, toc(S.clock));
                else
                    S.state = 'export';
                    S.clock = tic;
                end
            elseif toc(S.clock) > 1.5 * S.stopTime + 30
                set_param(S.mdl, 'SimulationCommand', 'stop');
                S.state   = 'aborted';
                S.message = sprintf('run %d did not finish in time; stopped it and ended the sweep', S.done + 1);
            end

        case 'export'
            if toc(S.clock) >= 2                       % give the Data Inspector a moment to finish the run
                ids = setdiff(Simulink.sdi.getAllRunIDs, S.idsBefore);
                assert(~isempty(ids), 'No new run appeared in the Simulation Data Inspector.');
                data = Simulink.sdi.exportRun(ids(end));
                S.done = S.done + 1;
                name = sprintf('%s%gHz_%d.mat', S.prefix, S.plan(S.done, 1), S.plan(S.done, 2));
                if exist(fullfile(S.dataDir, name), 'file')
                    name = sprintf('%s%gHz_%d_%s.mat', S.prefix, S.plan(S.done, 1), S.plan(S.done, 2), char(datetime('now', 'Format', 'HHmmss')));
                end
                save(fullfile(S.dataDir, name), 'data');
                S.files{end+1} = name;
                S.retries = 0;
                if isfinite(S.gate) && S.probed
                    fid = fopen(fullfile(S.dataDir, 'start_speed_log.txt'), 'a');
                    fprintf(fid, '%s  %s  full-reverse probe before the run: %.1f rad/s after %d probe(s), limit %g\n', ...
                        char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss')), name, S.probeSpeed, S.probes, S.gate);
                    fclose(fid);
                end
                S.probed = false;
                S.probes = 0;
                fprintf('[%s] Bipolar sweep: run %d of %d saved as %s.\n', stamp, S.done, n, name);
                if S.done >= n
                    S.state   = 'finished';
                    S.message = sprintf('all %d runs finished', n);
                else
                    S.state   = 'rest';
                    S.clock   = tic;
                    S.message = sprintf('resting %g s before run %d of %d', S.restSec, S.done + 1, n);
                end
            end

        case 'rest'
            if toc(S.clock) >= S.restSec
                S.state = 'start';
            end

        case 'retry'
            if toc(S.clock) >= 5
                S.state = 'start';
            end
    end
catch err
    S.state   = 'aborted';
    S.message = ['error: ' err.message];
end
t.UserData = S;
if any(strcmp(S.state, {'finished', 'aborted'}))
    stop(t);                                   % finish() reports, restores the model and deletes the timer
end
end

function finish(t, ~)
S = t.UserData;
if ~any(strcmp(S.state, {'finished', 'aborted'}))
    S.state   = 'cancelled';
    S.message = sprintf('cancelled after %d of %d runs', S.done, size(S.plan, 1));
end
try
    if strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
        set_param([S.mdl '/Exp Mode'], 'Value', S.restore{1});
        set_param([S.mdl '/Motor Frequency'], 'Value', S.restore{2});
        set_param(S.mdl, 'StopTime', S.restore{3});
        if isfinite(S.gate), set_param([S.mdl '/PWM Range'], 'Value', '0'); end   % the probe uses PWM Range
    else
        S.message = [S.message '; the model is still running, so Exp Mode and StopTime were left as they are'];
    end
catch
end
try, sldiagviewer.diary('off'); catch, end
fprintf('[%s] Bipolar sweep: %s.\n', stamp, S.message);
if ~strcmp(S.state, 'finished'), fprintf('Simulink messages from the sweep: %s\n', S.diaryFile); end
assignin('base', 'bipolar_sweep_result', S);
delete(t);
end

function ok = loggedAnything(idsBefore)
% true if the newest Data Inspector run (started after idsBefore) holds any samples
ok = false;
ids = setdiff(Simulink.sdi.getAllRunIDs, idsBefore);
if isempty(ids), return, end
ds = Simulink.sdi.exportRun(ids(end));
for i = 1:ds.numElements
    v = ds.getElement(i).Values;
    if isa(v, 'timeseries') && numel(v.Time) > 1, ok = true; return, end
end
end

function s = stamp
s = char(datetime('now', 'Format', 'HH:mm:ss'));
end

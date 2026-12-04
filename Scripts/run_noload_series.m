function run_noload_series(freqHz, nRuns, breakSec, fileTag, firstRun, dataDir, expMode)
%RUN_NOLOAD_SERIES  Run the Mode 2 sweep several times with a rest in between.
%
%   run_noload_series(20000, 5, 120) sets Motor Frequency to 20000 Hz and
%   Exp Mode to 2 in MotorXploer_dcmotorlab, runs the model nRuns times
%   with breakSec seconds of rest between runs, and saves each run from
%   the Simulation Data Inspector to ../Data/Round2/<today>_Noload as
%   Noload_<freq>Hz_<fileTag><k>.mat (variable "data", same layout as a
%   manual export). It never overwrites an existing file. A sixth input
%   sets another folder (run_noload_queue uses it to keep every series of
%   one queue together, also past midnight).
%
%   A seventh input sets the Exp Mode (default 2). -2 runs the same steps
%   in the reverse direction, duty -5 to -100 %.
%
%   run_noload_series(100, 5, 180, 'steps5to100_', 2) resumes a series:
%   it does runs 2 to 5 only, numbering the files from 2.
%
%   The sequence runs on a timer, so MATLAB stays usable. It stops by
%   itself if a run ends early (for example because Stop was pressed) or
%   if anything fails. To cancel it:  stop(timerfind('Tag','noload_series'))
%   Progress is printed in the Command Window and kept in the timer's
%   UserData.

if nargin < 4 || isempty(fileTag), fileTag = 'steps5to90_'; end
if nargin < 5 || isempty(firstRun), firstRun = 1; end
mdl = 'MotorXploer_dcmotorlab';
assert(bdIsLoaded(mdl), 'Open %s first.', mdl);
assert(strcmp(get_param(mdl, 'SimulationStatus'), 'stopped'), 'The model is already running.');
assert(isempty(timerfind('Tag', 'noload_series')), 'A series is already in progress.');
assert(freqHz > 0 && freqHz <= 20000, 'Frequency must be between 0 and 20000 Hz.');

set_param([mdl '/Motor Frequency'], 'Value', num2str(freqHz));
if nargin < 7 || isempty(expMode), expMode = 2; end
assert(abs(expMode) == 2, 'expMode must be 2 (forward) or -2 (reverse).');
set_param([mdl '/Exp Mode'], 'Value', num2str(expMode));

S.mdl      = mdl;
S.freqHz   = freqHz;
S.nRuns    = nRuns;
S.breakSec = breakSec;
S.stopTime = str2double(get_param(mdl, 'StopTime'));
if nargin < 6 || isempty(dataDir), dataDir = data_session_dir('Noload'); end   % a new folder for each day of recording
S.dataDir  = dataDir;
if ~exist(S.dataDir, 'dir'), mkdir(S.dataDir); end
S.fileTag  = fileTag;
S.done     = firstRun - 1;
S.state    = 'start';
S.files    = {};
S.message  = 'starting';
S.clock    = tic;
S.idsBefore = [];

t = timer('Tag', 'noload_series', 'ExecutionMode', 'fixedSpacing', 'Period', 1, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', S);
fprintf('No-load series: runs %d to %d at %g Hz, %g s each, %g s rest between runs.\n', firstRun, nRuns, freqHz, S.stopTime, breakSec);
start(t);
end

function tick(t, ~)
S = t.UserData;
try
    switch S.state
        case 'start'
            S.idsBefore = Simulink.sdi.getAllRunIDs;
            set_param(S.mdl, 'SimulationCommand', 'start');
            S.clock   = tic;
            S.state   = 'running';
            S.message = sprintf('run %d of %d in progress', S.done + 1, S.nRuns);
            fprintf('[%s] No-load series: run %d of %d started.\n', char(datetime('now', 'Format', 'HH:mm:ss')), S.done + 1, S.nRuns);

        case 'running'
            if toc(S.clock) > 3 && strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
                if toc(S.clock) < 0.9 * S.stopTime
                    S.state   = 'aborted';
                    S.message = sprintf('run %d ended early after %.0f s; series stopped', S.done + 1, toc(S.clock));
                else
                    S.state = 'export';
                    S.clock = tic;
                end
            elseif toc(S.clock) > 1.5 * S.stopTime + 30
                set_param(S.mdl, 'SimulationCommand', 'stop');
                S.state   = 'aborted';
                S.message = sprintf('run %d did not finish in time; stopped it and ended the series', S.done + 1);
            end

        case 'export'
            if toc(S.clock) >= 2                       % give the Data Inspector a moment to finish the run
                ids = setdiff(Simulink.sdi.getAllRunIDs, S.idsBefore);
                assert(~isempty(ids), 'No new run appeared in the Simulation Data Inspector.');
                data = Simulink.sdi.exportRun(ids(end));
                S.done = S.done + 1;
                name = sprintf('Noload_%gHz_%s%d.mat', S.freqHz, S.fileTag, S.done);
                if exist(fullfile(S.dataDir, name), 'file')
                    name = sprintf('Noload_%gHz_%s%d_%s.mat', S.freqHz, S.fileTag, S.done, char(datetime('now', 'Format', 'HHmmss')));
                end
                saveRun(fullfile(S.dataDir, name), data);
                S.files{end+1} = name;
                fprintf('[%s] No-load series: run %d of %d saved as %s.\n', char(datetime('now', 'Format', 'HH:mm:ss')), S.done, S.nRuns, name);
                if S.done >= S.nRuns
                    S.state   = 'finished';
                    S.message = sprintf('all %d runs finished', S.nRuns);
                else
                    S.state   = 'break';
                    S.clock   = tic;
                    S.message = sprintf('resting before run %d of %d', S.done + 1, S.nRuns);
                end
            end

        case 'break'
            if toc(S.clock) >= S.breakSec
                S.state = 'start';
            end
    end
catch err
    S.state   = 'aborted';
    S.message = ['error: ' err.message];
end
t.UserData = S;
if any(strcmp(S.state, {'finished', 'aborted'}))
    fprintf('[%s] No-load series: %s.\n', char(datetime('now', 'Format', 'HH:mm:ss')), S.message);
    assignin('base', 'noload_series_result', S);
    stop(t);                                   % the timer deletes itself once stopped
end
end

function saveRun(file, data) %#ok<INUSD>
% Save under the variable name "data", as a manual export does.
save(file, 'data');
end

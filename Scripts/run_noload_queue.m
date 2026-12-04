function run_noload_queue(freqList, nRuns, breakSec, seriesBreakSec, fileTag, firstRun, reverse)
%RUN_NOLOAD_QUEUE  Run several no-load series one after another.
%
%   run_noload_queue([2000 20000], 5, 120, 300) runs run_noload_series at
%   each frequency in turn (nRuns runs, breakSec seconds between runs),
%   resting seriesBreakSec seconds between one frequency and the next.
%   An optional fifth input sets the file name tag passed to
%   run_noload_series (default 'steps5to90_'), and a sixth the first run
%   number of the first series, to resume it.
%
%   run_noload_queue(freqList, nRuns, breakSec, seriesBreakSec, fileTag, [], true)
%   runs the steps in the reverse direction (Exp Mode -2, duty -5 to
%   -100 %) and saves to the session folder Noload_Reverse instead of Noload.
%
%   It stops if a series does not finish cleanly. To cancel everything:
%       stop(timerfind('Tag','noload_queue')); stop(timerfind('Tag','noload_series'))

if nargin < 5, fileTag = ''; end
if nargin < 6 || isempty(firstRun), firstRun = 1; end   % first run number of the first series only
Q.firstRun = firstRun;
if nargin < 7 || isempty(reverse), reverse = false; end
Q.expMode  = 2 - 4 * logical(reverse);       % 2 forward, -2 reverse
names      = {'Noload', 'Noload_Reverse'};
Q.dataDir  = data_session_dir(names{1 + logical(reverse)});   % one folder for the whole queue
assert(isempty(timerfind('Tag', 'noload_queue')), 'A queue is already in progress.');
Q.fileTag  = fileTag;
Q.freqList = freqList;
Q.nRuns    = nRuns;
Q.breakSec = breakSec;
Q.seriesBreakSec = seriesBreakSec;
Q.index    = 0;
Q.state    = 'launch';
Q.message  = 'starting';
Q.clock    = tic;
t = timer('Tag', 'noload_queue', 'ExecutionMode', 'fixedSpacing', 'Period', 2, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', Q);
fprintf('No-load queue: %s Hz, %g s rest between frequencies.\n', mat2str(freqList), seriesBreakSec);
start(t);
end

function tick(t, ~)
Q = t.UserData;
try
    switch Q.state
        case 'launch'
            Q.index = Q.index + 1;
            evalin('base', 'clear noload_series_result');
            run_noload_series(Q.freqList(Q.index), Q.nRuns, Q.breakSec, Q.fileTag, Q.firstRun, Q.dataDir, Q.expMode);
            Q.firstRun = 1;
            Q.state   = 'wait';
            Q.message = sprintf('series %d of %d (%g Hz) in progress', Q.index, numel(Q.freqList), Q.freqList(Q.index));

        case 'wait'
            if isempty(timerfind('Tag', 'noload_series'))
                ok = evalin('base', 'exist(''noload_series_result'', ''var'') && strcmp(noload_series_result.state, ''finished'')');
                if ~ok
                    Q.state   = 'aborted';
                    Q.message = sprintf('the %g Hz series did not finish cleanly; queue stopped', Q.freqList(Q.index));
                elseif Q.index >= numel(Q.freqList)
                    Q.state   = 'finished';
                    Q.message = 'all series finished';
                else
                    Q.state   = 'rest';
                    Q.clock   = tic;
                    Q.message = sprintf('resting %g s before the %g Hz series', Q.seriesBreakSec, Q.freqList(Q.index + 1));
                    fprintf('[%s] No-load queue: %s.\n', char(datetime('now', 'Format', 'HH:mm:ss')), Q.message);
                end
            end

        case 'rest'
            if toc(Q.clock) >= Q.seriesBreakSec
                Q.state = 'launch';
            end
    end
catch err
    Q.state   = 'aborted';
    Q.message = ['error: ' err.message];
end
t.UserData = Q;
if any(strcmp(Q.state, {'finished', 'aborted'}))
    fprintf('[%s] No-load queue: %s.\n', char(datetime('now', 'Format', 'HH:mm:ss')), Q.message);
    assignin('base', 'noload_queue_result', Q);
    stop(t);
end
end

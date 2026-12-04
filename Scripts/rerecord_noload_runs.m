function rerecord_noload_runs(freqHz, firstRun, lastRun)
%RERECORD_NOLOAD_RUNS  Record some runs of a no-load series again while the queue is running.
%
%   rerecord_noload_runs(100, 3, 4) records runs 3 to 4 of the 100 Hz
%   series again, between two series of the no-load queue in progress
%   (run_noload_queue). It
%     - holds the queue in its rest after the series now being recorded,
%     - moves the old files of those runs to the subfolder
%       replaced_<freq>Hz_runs_<first>_<last> of the queue's data folder,
%     - records the runs with the queue's own settings (direction, file
%       tag, rest between runs), under the same file names,
%     - lets the queue go on with its next series after its usual rest.
%
%   If the new runs do not finish cleanly the queue stays held, so nothing
%   is recorded after a failure. Progress is kept in the timer's UserData
%   and the outcome in the base variable noload_rerecord_result.
%
%   To cancel before the runs start (the queue then stays held; set its
%   UserData.seriesBreakSec back to release it):
%       stop(timerfind('Tag','noload_rerecord'))

q = timerfind('Tag', 'noload_queue');
assert(~isempty(q), 'No no-load queue is running.');
assert(isempty(timerfind('Tag', 'noload_rerecord')), 'A re-recording is already in progress.');
assert(firstRun >= 1 && lastRun >= firstRun, 'Runs must be firstRun <= lastRun.');

Q = q.UserData;
R.freqHz   = freqHz;
R.firstRun = firstRun;
R.lastRun  = lastRun;
R.seriesBreakSec = Q.seriesBreakSec;      % the queue's own rest, restored at the end
R.state    = 'hold';
R.message  = 'waiting for the series in progress to finish';
Q.seriesBreakSec = Inf;                   % the queue now stays in its rest between series
q.UserData = Q;

t = timer('Tag', 'noload_rerecord', 'ExecutionMode', 'fixedSpacing', 'Period', 2, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', R);
fprintf('No-load re-recording: runs %d to %d at %g Hz, after the series in progress.\n', firstRun, lastRun, freqHz);
start(t);
end

function tick(t, ~)
R = t.UserData;
try
    q = timerfind('Tag', 'noload_queue');
    assert(~isempty(q), 'the queue ended before the runs could be recorded');
    Q = q.UserData;
    switch R.state
        case 'hold'
            if strcmp(Q.state, 'rest') && toc(Q.clock) >= R.seriesBreakSec
                keepDir = fullfile(Q.dataDir, sprintf('replaced_%gHz_runs_%d_%d', R.freqHz, R.firstRun, R.lastRun));
                if ~isfolder(keepDir), mkdir(keepDir); end
                for n = R.firstRun:R.lastRun
                    old = fullfile(Q.dataDir, sprintf('Noload_%gHz_%s%d.mat', R.freqHz, Q.fileTag, n));
                    if isfile(old), movefile(old, keepDir); end
                end
                evalin('base', 'clear noload_series_result');
                run_noload_series(R.freqHz, R.lastRun, Q.breakSec, Q.fileTag, R.firstRun, Q.dataDir, Q.expMode);
                R.state   = 'record';
                R.message = sprintf('recording runs %d to %d at %g Hz', R.firstRun, R.lastRun, R.freqHz);
                fprintf('[%s] No-load re-recording: %s.\n', stamp, R.message);
            end

        case 'record'
            if isempty(timerfind('Tag', 'noload_series')) && evalin('base', 'exist(''noload_series_result'', ''var'')')
                if strcmp(evalin('base', 'noload_series_result.state'), 'finished')
                    Q.seriesBreakSec = R.seriesBreakSec;      % release the queue: its usual rest, counted from now
                    Q.clock    = tic;
                    q.UserData = Q;
                    R.state    = 'finished';
                    R.message  = 'runs recorded again; queue released';
                else
                    R.state   = 'aborted';
                    R.message = 'the new runs did not finish cleanly; queue left on hold';
                end
            end
    end
catch err
    R.state   = 'aborted';
    R.message = ['error: ' err.message];
end
t.UserData = R;
if any(strcmp(R.state, {'finished', 'aborted'}))
    fprintf('[%s] No-load re-recording: %s.\n', stamp, R.message);
    assignin('base', 'noload_rerecord_result', R);
    stop(t);                                   % the timer deletes itself once stopped
end
end

function s = stamp()
s = char(datetime('now', 'Format', 'HH:mm:ss'));
end

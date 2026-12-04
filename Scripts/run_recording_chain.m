function run_recording_chain(steps, restSec)
%RUN_RECORDING_CHAIN  Run several recordings one after another, unattended.
%
%   run_recording_chain(steps, restSec) starts each recording when the one
%   before it has finished, with restSec seconds of rest in between
%   (default 300). steps is an N-by-2 cell array, one row per recording:
%
%     {command, resultVariable}
%
%   command is evaluated in the base workspace and must start one of the
%   recorders (run_noload_queue, run_bipolar_sweep, run_lap_sm_experiments).
%   resultVariable is the base variable that recorder leaves when it ends
%   ('noload_queue_result', 'bipolar_sweep_result', 'lap_sm_sweep_result').
%   An empty command means that recording is already running: the chain
%   only waits for its result.
%
%   The chain stops at the first recording that does not end with state
%   'finished', so a failed or cancelled recording is never followed by
%   another one. Progress is printed and kept in the timer's UserData, and
%   the outcome is left in the base variable recording_chain_result.
%
%   Example, the recordings possible with sign-magnitude wiring:
%     run_recording_chain({ ...
%         'run_noload_queue([100 200 500 1000 2000 5000 10000 20000], 5, 120, 300, ''steps5to100_'')', 'noload_queue_result'; ...
%         'run_bipolar_sweep',                'bipolar_sweep_result'; ...
%         'run_lap_sm_experiments(''sm'')',   'lap_sm_sweep_result'})
%
%   To cancel the chain (the recording in progress keeps going; cancel it
%   with its own command):  stop(timerfind('Tag','recording_chain'))

if nargin < 2 || isempty(restSec), restSec = 300; end
assert(iscell(steps) && size(steps, 2) == 2, 'steps must be an N-by-2 cell array {command, resultVariable}.');
assert(isempty(timerfind('Tag', 'recording_chain')), 'A chain is already in progress.');

C.steps   = steps;
C.restSec = restSec;
C.index   = 0;
C.state   = 'launch';
C.message = 'starting';
C.clock   = tic;
t = timer('Tag', 'recording_chain', 'ExecutionMode', 'fixedSpacing', 'Period', 5, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @(tt, ~) delete(tt), 'UserData', C);
fprintf('Recording chain: %d recordings, %g s rest between them.\n', size(steps, 1), restSec);
start(t);
end

function tick(t, ~)
C = t.UserData;
n = size(C.steps, 1);
try
    switch C.state
        case 'launch'
            C.index = C.index + 1;
            [command, result] = C.steps{C.index, :};
            if ~isempty(command)
                evalin('base', ['clear ' result]);
                evalin('base', command);
            end
            C.state   = 'wait';
            C.message = sprintf('recording %d of %d in progress', C.index, n);
            fprintf('[%s] Recording chain: %s (%s).\n', stamp, C.message, command);

        case 'wait'
            result = C.steps{C.index, 2};
            if evalin('base', sprintf('exist(''%s'', ''var'')', result))
                state = evalin('base', [result '.state']);
                if ~strcmp(state, 'finished')
                    C.state   = 'aborted';
                    C.message = sprintf('recording %d of %d ended as "%s"; chain stopped', C.index, n, state);
                elseif C.index >= n
                    C.state   = 'finished';
                    C.message = sprintf('all %d recordings finished', n);
                else
                    C.state   = 'rest';
                    C.clock   = tic;
                    C.message = sprintf('recording %d of %d finished; resting %g s', C.index, n, C.restSec);
                    fprintf('[%s] Recording chain: %s.\n', stamp, C.message);
                end
            end

        case 'rest'
            if toc(C.clock) >= C.restSec
                C.state = 'launch';
            end
    end
catch err
    C.state   = 'aborted';
    C.message = sprintf('recording %d of %d could not start: %s', C.index, n, err.message);
end
t.UserData = C;
if any(strcmp(C.state, {'finished', 'aborted'}))
    fprintf('[%s] Recording chain: %s.\n', stamp, C.message);
    assignin('base', 'recording_chain_result', C);
    stop(t);                                   % the timer deletes itself once stopped
end
end

function s = stamp()
s = char(datetime('now', 'Format', 'HH:mm:ss'));
end

function [S, G, info] = noload_steps(dataDir)
%NOLOAD_STEPS  Settled speed and current of every duty step in the no-load runs.
%
%   [S, G, info] = noload_steps(dataDir) reads every Noload_*.mat file in
%   dataDir (default ../Data/Round1/2026-11-18_Noload) with read_noload_run and returns
%
%   S     one row per run and duty step:
%         file, freqHz, run, stepsInRun, saved, duty, speed, speedRipple,
%         current, currentRipple, zeroA, tStart, tEnd
%   G     one row per PWM frequency and duty: number of runs, mean and
%         standard deviation across runs of the settled speed and current,
%         and the mean ripple inside the settled window
%   info  conversion constants, skipped files and the idle zero of each run
%
%   Settled window: the samples the scheduler marks with is_steady = 1.
%   speed / current are the mean over that window, speedRipple /
%   currentRipple the standard deviation inside it. current is re-zeroed
%   with the idle reading of its own run (see read_noload_run).
%
%   stepsInRun is the number of duty steps in the file (5, 9 or 14), which
%   tells the three recording batches apart. saved is the time the file was
%   written.

if nargin < 1 || isempty(dataDir)
    dataDir = data_session_dir('Noload', '2026-11-18');
end
files = dir(fullfile(dataDir, 'Noload_*.mat'));
assert(~isempty(files), 'No Noload_*.mat files in %s', dataDir);

rows = cell(0, 13);
info.skipped = {};
info.zero = table('Size', [0 4], 'VariableTypes', {'string', 'double', 'double', 'double'}, ...
    'VariableNames', {'file', 'freqHz', 'idleADC', 'zeroA'});
runCount = containers.Map('KeyType', 'char', 'ValueType', 'double');

for k = 1:numel(files)
    r = read_noload_run(fullfile(dataDir, files(k).name));
    if isempty(r)
        info.skipped{end+1} = files(k).name; %#ok<AGROW>
        continue
    end
    % Runs are numbered per frequency and duty list, in file-name order.
    key = sprintf('%g_%s', r.freqHz, mat2str(r.duties));
    if ~isKey(runCount, key), runCount(key) = 0; end
    runCount(key) = runCount(key) + 1;

    info.zero(end+1, :) = {string(files(k).name), r.freqHz, r.idleADC, r.zeroA};
    saved = datetime(files(k).datenum, 'ConvertFrom', 'datenum');
    for j = 1:numel(r.stepIds)
        idx = r.steady & r.stepId == r.stepIds(j);
        rows(end+1, :) = {string(files(k).name), r.freqHz, runCount(key), numel(r.stepIds), saved, ...
            r.duties(j), mean(r.speed(idx)), std(r.speed(idx)), mean(r.current(idx)), std(r.current(idx)), ...
            r.zeroA, r.t(find(idx, 1)), r.t(find(idx, 1, 'last'))}; %#ok<AGROW>
    end
    info.ampPerCount  = r.ampPerCount;
    info.adcZeroModel = r.adcZeroModel;
end

S = cell2table(rows, 'VariableNames', {'file', 'freqHz', 'run', 'stepsInRun', 'saved', 'duty', ...
    'speed', 'speedRipple', 'current', 'currentRipple', 'zeroA', 'tStart', 'tEnd'});
S = sortrows(S, {'freqHz', 'duty', 'stepsInRun', 'run'});
G = group_steps(S);
end

function G = group_steps(S)
[grp, freqHz, duty] = findgroups(S.freqHz, S.duty);
G = table(freqHz, duty);
G.n             = splitapply(@numel, S.speed, grp);
G.speed         = splitapply(@mean,  S.speed, grp);
G.speedSD       = splitapply(@std,   S.speed, grp);
G.speedRipple   = splitapply(@mean,  S.speedRipple, grp);
G.current       = splitapply(@mean,  S.current, grp);
G.currentSD     = splitapply(@std,   S.current, grp);
G.currentRipple = splitapply(@mean,  S.currentRipple, grp);
end

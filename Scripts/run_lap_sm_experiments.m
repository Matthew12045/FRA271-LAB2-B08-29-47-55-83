function varargout = run_lap_sm_experiments(varargin)
%RUN_LAP_SM_EXPERIMENTS  Automated LAP and SM experiment runner with thermal rests.
%
%   run_lap_sm_experiments(driveMode, Name, Value) queues and runs the
%   matched Locked Anti-Phase (LAP) or Sign-Magnitude (SM) experiment suite
%   on MotorXploer_dcmotorlab using a non-blocking MATLAB timer, saving each
%   finished run from the Simulation Data Inspector to ../Data/Round2/<today>_LAP_SM_Compare
%   (variable "data", same layout as a manual export, never overwriting).
%
%   driveMode:
%     'lap' (default) - Locked Anti-Phase (Modes 16, 18, 19, 20).
%                       Hardware check: PC6 -> MDD20A PWM1, PC7 -> MDD20A DIR1.
%     'sm'            - Sign-Magnitude    (Modes  6,  8,  9, 10).
%                       Hardware check: PC7 -> MDD20A PWM1, PC6 -> MDD20A DIR1.
%
%   Experiments (selected via 'Exps', default [1 2 3 4]):
%     Warmup - 2 x Mode 16 (LAP) / Mode 6 (SM) @ 20 kHz, StopTime 24 s,
%              10 s rest; saved as <TAG>_Warmup_<k>.mat.
%     Exp 1  - 22-pt frequency sweep (20 kHz -> 5 Hz, u = 0% & +50%):
%              Mode 18 (LAP) / Mode 8 (SM), Freq 20000 Hz, PWM 0,
%              StopTime 202 s, rest 90 s (LAP) / 60 s (SM);
%              saved as <TAG>_Exp1_FreqSweep_<c>.mat.
%     Exp 2  - 21-pt fine bipolar duty sweep at each frequency in Exp2Freqs:
%              Mode 19 (LAP) / Mode 9 (SM), PWM 0, StopTime 87 s,
%              rest 90 s (< 500 Hz), 60 s (500..1999 Hz), 30 s (>= 2000 Hz);
%              saved as <TAG>_Exp2_Duty_<f>Hz_<c>.mat.
%     Exp 3  - Dynamic step reversal + active brake + +-35% ramp at Exp3Freqs:
%              Mode 16 (LAP) / Mode 6 (SM), PWM 0, StopTime 24 s, rest 25 s;
%              saved as <TAG>_Exp3_Dyn_<f>Hz_<c>.mat.
%     Exp 4  - Automated 1 Hz-at-a-time sweep (5 -> 120 Hz) at Exp4Duties:
%              Mode 20 (LAP) / Mode 10 (SM), Freq 5 Hz, PWM = round(u/100*65535),
%              StopTime 76 s, rest 120 s (LAP) / 60 s (SM);
%              saved as <TAG>_Exp4_Slider1Hz_u<d>_<c>.mat.
%
%   Name-Value Options:
%     'Exps'       - Subset/order of experiments in 1..4 (default [1 2 3 4]).
%     'Cycles'     - Cycles per experiment: scalar (default 3), 4-element
%                    vector [c1 c2 c3 c4] indexed by Exp 1..4, or vector
%                    matching numel(Exps).
%     'Exp2Freqs'  - Frequency list for Exp 2 in Hz (default [200 2000 20000]).
%     'Exp3Freqs'  - Frequency list for Exp 3 in Hz (default 20000).
%     'Exp4Duties' - Effective duty list (%) for Exp 4 (default [0 50] for
%                    'lap', [50] for 'sm'). Mapped to PWM Range = round(u/100*65535).
%     'Warmup'     - Prepend 2 warm-up runs to the plan (default true).
%                    Keeping Warmup true preserves run numbering when resuming
%                    with FirstRun (resuming at FirstRun >= 3 skips warm-up
%                    automatically). Pass false to omit warm-up from the plan.
%     'FirstRun'   - 1-based run index in the plan to start/resume at (default 1).
%     'DryRun'     - If true, print the full numbered plan and time estimate
%                    without starting Simulink (default false).
%     'Reverse'    - If true, run the positive-only experiments in the reverse
%                    direction: Exp 1 at u = 0 % and -50 % (Exp Mode -8 / -18)
%                    and Exp 4 at -50 % by default. Exp 2, Exp 3 and the
%                    warm-up are two-sided already and do not change. The runs
%                    are saved to the session folder LAP_SM_Compare_Reverse
%                    (default false).
%     'MaxRest'    - Longest rest between runs in seconds. Rests of the plan
%                    that are longer are cut to this; shorter ones are kept
%                    (default Inf, the rests listed above).
%
%   Examples (copy-paste into MATLAB Command Window):
%     % 1. Preview the full LAP plan before running:
%     run_lap_sm_experiments('lap', 'DryRun', true)
%
%     % 2. Run the full LAP suite (warm-up + Exps 1-4, 3 cycles each):
%     run_lap_sm_experiments('lap')
%
%     % 3. Run LAP suite with 1 cycle per duty on Exp 4 (faster):
%     run_lap_sm_experiments('lap', 'Cycles', [3 3 3 1])
%
%     % 4. Preview and run the full SM suite (after power-OFF PC6/PC7 swap):
%     run_lap_sm_experiments('sm', 'DryRun', true)
%     run_lap_sm_experiments('sm')
%
%     % 5. Run only Exp 3 (dynamic test) with no warm-up:
%     run_lap_sm_experiments('lap', 'Exps', 3, 'Warmup', false)
%
%     % 6. Run only Exp 4 (1 Hz sweep) once at u = 0% and u = +50%:
%     run_lap_sm_experiments('lap', 'Exps', 4, 'Cycles', 1, 'Warmup', false)
%
%     % 7. Resume an interrupted LAP queue at run 11:
%     run_lap_sm_experiments('lap', 'FirstRun', 11)
%
%     % 8. Cancel an active sweep cleanly:
%     stop(timerfind('Tag','lap_sm_sweep'))
%
%   Notes:
%     - Runs on timer Tag 'lap_sm_sweep', so MATLAB stays interactive.
%     - Retries up to 2x if a run stops early with zero logged samples.
%     - Saves Simulink diagnostic messages to
%       ../Data/Round2/<today>_LAP_SM_Compare/sweep_diagnostics_<timestamp>.txt.
%     - On finish, cancel, or abort, restores Exp Mode, Motor Frequency,
%       PWM Range, and StopTime to their original values (if stopped) and
%       stores run metadata in base workspace variable lap_sm_sweep_result.
%     - If you cancel mid-run, also press Stop in Simulink to trigger StopFcn.

% --- Parse driveMode and Name-Value arguments ----------------------------
paramNames = {'Exps', 'Cycles', 'Exp2Freqs', 'Exp3Freqs', 'Exp4Duties', 'Warmup', 'FirstRun', 'DryRun', 'Reverse', 'MaxRest'};

if isempty(varargin)
    driveMode = 'lap';
    nvArgs    = {};
else
    firstArg = varargin{1};
    if isempty(firstArg) || (isstring(firstArg) && isscalar(firstArg) && strlength(firstArg) == 0)
        driveMode = 'lap';
        nvArgs    = varargin(2:end);
    elseif isTextScalar(firstArg) && any(strcmpi(char(firstArg), paramNames))
        driveMode = 'lap';
        nvArgs    = varargin;
    else
        assert(isTextScalar(firstArg), 'driveMode must be ''lap'' or ''sm''.');
        driveMode = lower(strtrim(char(firstArg)));
        nvArgs    = varargin(2:end);
    end
end
assert(any(strcmp(driveMode, {'lap', 'sm'})), ...
    'driveMode must be ''lap'' or ''sm'' (got ''%s'').', driveMode);

p = inputParser;
p.FunctionName = mfilename;
addParameter(p, 'Exps',       [1 2 3 4],        @validateExps);
addParameter(p, 'Cycles',     3,                @validateCycles);
addParameter(p, 'Exp2Freqs',  [200 2000 20000], @validateFreqs);
addParameter(p, 'Exp3Freqs',  20000,            @validateFreqs);
addParameter(p, 'Exp4Duties', [],               @validateDuties);
addParameter(p, 'Warmup',     true,             @validateFlag);
addParameter(p, 'FirstRun',   1,                @validateFirstRun);
addParameter(p, 'DryRun',     false,            @validateFlag);
addParameter(p, 'Reverse',    false,            @validateFlag);
addParameter(p, 'MaxRest',    Inf,              @(x) isnumeric(x) && isscalar(x) && x >= 0);
parse(p, nvArgs{:});
opts = p.Results;

opts.Exps      = double(opts.Exps(:)');
opts.Cycles    = double(opts.Cycles(:)');
opts.Exp2Freqs = double(opts.Exp2Freqs(:)');
opts.Exp3Freqs = double(opts.Exp3Freqs(:)');
opts.Warmup    = logical(opts.Warmup);
opts.FirstRun  = double(opts.FirstRun);
opts.DryRun    = logical(opts.DryRun);
opts.Reverse   = logical(opts.Reverse);

if isempty(opts.Exp4Duties)
    if strcmp(driveMode, 'lap')
        opts.Exp4Duties = [0 50];
    else
        opts.Exp4Duties = 50;
    end
    if opts.Reverse, opts.Exp4Duties = -opts.Exp4Duties + 0; end   % + 0 turns -0 into 0
else
    opts.Exp4Duties = double(opts.Exp4Duties(:)');
end

% Map Cycles to [c1 c2 c3 c4]
if isscalar(opts.Cycles)
    cyclesByExp = repmat(opts.Cycles, 1, 4);
elseif numel(opts.Cycles) == 4
    cyclesByExp = opts.Cycles;
elseif numel(opts.Cycles) == numel(opts.Exps)
    cyclesByExp = zeros(1, 4);
    for k = 1:numel(opts.Exps)
        cyclesByExp(opts.Exps(k)) = opts.Cycles(k);
    end
else
    error('run_lap_sm_experiments:invalidCycles', ...
        'Cycles must be a scalar, a 4-element vector [c1 c2 c3 c4], or match numel(Exps).');
end

if strcmp(driveMode, 'sm') && ismember(4, opts.Exps) && cyclesByExp(4) > 0 && any(opts.Exp4Duties == 0)
    warning('run_lap_sm_experiments:smExp4ZeroDuty', ...
        'In SM Mode 10, PWM Range = 0 defaults to u = +50%% in Experiment Scheduler; pass a non-zero duty (e.g. 50) for SM Exp 4.');
end

% --- Build numbered run plan ---------------------------------------------
isLap   = strcmp(driveMode, 'lap');
tag     = upper(driveMode);
sessions = {'LAP_SM_Compare', 'LAP_SM_Compare_Reverse'};
dataDir = data_session_dir(sessions{1 + opts.Reverse});   % a new folder for each day of recording
plan    = buildPlan(isLap, tag, opts, cyclesByExp);
for k = 1:numel(plan)
    plan(k).restSec = min(plan(k).restSec, double(opts.MaxRest));
end

assert(~isempty(plan), 'The experiment plan is empty (check Exps, Cycles, and Warmup).');
assert(opts.FirstRun >= 1 && opts.FirstRun <= numel(plan), ...
    'FirstRun must be between 1 and %d.', numel(plan));

% --- Print safety banner and plan table ----------------------------------
printPlanBanner(driveMode, tag, dataDir, plan, opts.FirstRun);

if opts.DryRun
    fprintf('  [DryRun = true] Simulink was NOT started.\n');
    fprintf('%s\n', repmat('=', 1, 108));
    if nargout > 0, varargout{1} = plan; end
    return;
end

% --- Verify model and timer state before starting ------------------------
mdl = 'MotorXploer_dcmotorlab';
assert(bdIsLoaded(mdl), 'Open %s first.', mdl);
assert(strcmp(get_param(mdl, 'SimulationStatus'), 'stopped'), 'The model %s is already running.', mdl);
assert(isempty(timerfind('Tag', 'lap_sm_sweep')), ...
    'A LAP/SM sweep is already in progress. Cancel with: stop(timerfind(''Tag'',''lap_sm_sweep''))');
assert(isempty(timerfind('Tag', 'bipolar_sweep')), ...
    'A bipolar sweep is already in progress. Cancel with: stop(timerfind(''Tag'',''bipolar_sweep''))');

S = struct();
S.mdl        = mdl;
S.driveMode  = driveMode;
S.tag        = tag;
S.opts       = opts;
S.plan       = plan;
S.dataDir    = dataDir;
S.restore    = struct( ...
    'expMode',   get_param([mdl '/Exp Mode'],        'Value'), ...
    'motorFreq', get_param([mdl '/Motor Frequency'], 'Value'), ...
    'pwmRange',  get_param([mdl '/PWM Range'],       'Value'), ...
    'stopTime',  get_param(mdl,                      'StopTime'));
S.done       = opts.FirstRun - 1;
S.state      = 'start';
S.restTarget = 0;
S.files      = {};
S.message    = 'starting';
S.clock      = tic;
S.idsBefore  = [];
S.retries    = 0;

if ~exist(S.dataDir, 'dir'), mkdir(S.dataDir); end

% Capture Simulink's own errors and warnings for every run in the sweep
S.diaryFile = fullfile(S.dataDir, sprintf('sweep_diagnostics_%s.txt', char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'))));
sldiagviewer.diary(S.diaryFile, 'UTF-8');
sldiagviewer.diary('on');

fprintf('  Diagnostics log: %s\n', S.diaryFile);
fprintf('%s\n', repmat('=', 1, 108));

t = timer('Tag', 'lap_sm_sweep', 'ExecutionMode', 'fixedSpacing', 'Period', 1, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @finish, 'UserData', S);
start(t);

if nargout > 0, varargout{1} = plan; end
end

% =========================================================================
% Plan construction and formatting
% =========================================================================
function plan = buildPlan(isLap, tag, opts, cyclesByExp)
plan = struct( ...
    'runIdx',   {}, ...
    'expLabel', {}, ...
    'expMode',  {}, ...
    'freqHz',   {}, ...
    'dutyStr',  {}, ...
    'pwmVal',   {}, ...
    'cycle',    {}, ...
    'stopTime', {}, ...
    'restSec',  {}, ...
    'filename', {});

% Optional warm-up: 2 x Mode 16 (LAP) / Mode 6 (SM) @ 20 kHz, 10 s rest
if opts.Warmup
    wMode = 6 + 10 * isLap;
    for k = 1:2
        plan(end+1) = makeRun('Warmup', wMode, 20000, 'sched (PWM 0)', 0, k, 24, 10, ...
            sprintf('%s_Warmup_%d.mat', tag, k)); %#ok<AGROW>
    end
end

for idx = 1:numel(opts.Exps)
    e  = opts.Exps(idx);
    nc = cyclesByExp(e);
    if nc <= 0, continue; end

    switch e
        case 1
            % Exp 1: 22-pt frequency sweep (20 kHz -> 5 Hz)
            expMode = 8 + 10 * isLap;
            dutyStr = '0/+50% (PWM 0)';
            if opts.Reverse              % a negative Exp Mode runs the same sweep at u = 0 %, -50 %
                expMode = -expMode;
                dutyStr = '0/-50% (PWM 0)';
            end
            restSec = 60 + 30 * isLap;   % 90 s LAP / 60 s SM
            for c = 1:nc
                plan(end+1) = makeRun('Exp1', expMode, 20000, dutyStr, 0, c, 202, restSec, ...
                    sprintf('%s_Exp1_FreqSweep_%d.mat', tag, c)); %#ok<AGROW>
            end

        case 2
            % Exp 2: 21-pt fine bipolar duty sweep across Exp2Freqs
            expMode = 9 + 10 * isLap;
            for fi = 1:numel(opts.Exp2Freqs)
                f = opts.Exp2Freqs(fi);
                if f < 500
                    restSec = 90;
                elseif f < 2000
                    restSec = 60;
                else
                    restSec = 30;
                end
                for c = 1:nc
                    plan(end+1) = makeRun('Exp2', expMode, f, '+-100% (PWM 0)', 0, c, 87, restSec, ...
                        sprintf('%s_Exp2_Duty_%gHz_%d.mat', tag, f, c)); %#ok<AGROW>
                end
            end

        case 3
            % Exp 3: 24 s dynamic reversal + active brake + +-35% ramp
            expMode = 6 + 10 * isLap;
            for fi = 1:numel(opts.Exp3Freqs)
                f = opts.Exp3Freqs(fi);
                for c = 1:nc
                    plan(end+1) = makeRun('Exp3', expMode, f, '+-60/35 (PWM 0)', 0, c, 24, 25, ...
                        sprintf('%s_Exp3_Dyn_%gHz_%d.mat', tag, f, c)); %#ok<AGROW>
                end
            end

        case 4
            % Exp 4: 1 Hz-at-a-time sweep (5 -> 120 Hz) at each duty in Exp4Duties
            expMode = 10 + 10 * isLap;
            restSec = 60 + 60 * isLap;   % 120 s LAP / 60 s SM
            for di = 1:numel(opts.Exp4Duties)
                u = opts.Exp4Duties(di);
                if u == 0, u = 0; end    % normalize -0 -> 0
                pwmVal = round(u / 100 * 65535);
                if u > 0
                    dutyStr = sprintf('u=+%g%% (PWM %d)', u, pwmVal);
                else
                    dutyStr = sprintf('u=%g%% (PWM %d)', u, pwmVal);
                end
                for c = 1:nc
                    plan(end+1) = makeRun('Exp4', expMode, 5, dutyStr, pwmVal, c, 76, restSec, ...
                        sprintf('%s_Exp4_Slider1Hz_u%g_%d.mat', tag, u, c)); %#ok<AGROW>
                end
            end
    end
end

for k = 1:numel(plan)
    plan(k).runIdx = k;
end
end

function r = makeRun(expLabel, expMode, freqHz, dutyStr, pwmVal, cycle, stopTime, restSec, filename)
r = struct( ...
    'runIdx',   0, ...
    'expLabel', expLabel, ...
    'expMode',  expMode, ...
    'freqHz',   freqHz, ...
    'dutyStr',  dutyStr, ...
    'pwmVal',   pwmVal, ...
    'cycle',    cycle, ...
    'stopTime', stopTime, ...
    'restSec',  restSec, ...
    'filename', filename);
end

function printPlanBanner(driveMode, tag, dataDir, plan, firstRun)
n = numel(plan);
bar = repmat('=', 1, 108);
sep = '-----+------+--------+------+-----------+----------------------+------+------+------------------------------';

fprintf('\n%s\n', bar);
fprintf('  %s Experiment Queue  (driveMode = ''%s'', output: %s)\n', tag, driveMode, dataDir);
if strcmp(driveMode, 'lap')
    printBold('  SAFETY CHECK (LAP): Verify PC6 -> MDD20A PWM1, PC7 -> MDD20A DIR1, torque arm REMOVED!');
else
    printBold('  SAFETY CHECK (SM):  Verify PC7 -> MDD20A PWM1, PC6 -> MDD20A DIR1, torque arm REMOVED!');
end
fprintf('  Cancel command: stop(timerfind(''Tag'',''lap_sm_sweep''))  (also click Stop in Simulink if mid-run)\n');
fprintf('%s\n', bar);
fprintf('  #  | Do   | Exp    | Mode | Freq (Hz) | Duty / PWM           | Stop | Rest | Filename\n');
fprintf('%s\n', sep);

activeSec = 0;
restSec   = 0;
for k = 1:n
    r = plan(k);
    if k < firstRun
        doStr = 'skip';
    else
        doStr     = 'RUN ';
        activeSec = activeSec + r.stopTime;
        if k < n
            restSec = restSec + r.restSec;
        end
    end
    if k == n
        restStr = '   -';
    else
        restStr = sprintf('%3gs', r.restSec);
    end
    fprintf(' %3d | %s | %-6s | %4d | %9g | %-20s | %3gs | %s | %s\n', ...
        k, doStr, r.expLabel, r.expMode, r.freqHz, r.dutyStr, r.stopTime, restStr, r.filename);
end
fprintf('%s\n', sep);
nExec = n - firstRun + 1;
fprintf('  Runs to execute: %d of %d (runs %d..%d)\n', nExec, n, firstRun, n);
fprintf('  Estimated time : %.1f min (%.1f min active + %.1f min rest; excl. ~5-10 s/run SDI export overhead)\n', ...
    (activeSec + restSec) / 60, activeSec / 60, restSec / 60);
end

% =========================================================================
% Non-blocking timer callbacks
% =========================================================================
function tick(t, ~)
S = t.UserData;
n = numel(S.plan);
try
    switch S.state
        case 'start'
            cur = S.plan(S.done + 1);
            set_param([S.mdl '/Exp Mode'],        'Value', num2str(cur.expMode));
            set_param([S.mdl '/Motor Frequency'], 'Value', num2str(cur.freqHz));
            set_param([S.mdl '/PWM Range'],       'Value', num2str(cur.pwmVal));
            set_param(S.mdl, 'StopTime', num2str(cur.stopTime));
            S.idsBefore = Simulink.sdi.getAllRunIDs;
            set_param(S.mdl, 'SimulationCommand', 'start');
            S.clock   = tic;
            S.state   = 'running';
            S.message = sprintf('run %d of %d (%s, Mode %d, %g Hz, PWM %d, %g s) in progress', ...
                S.done + 1, n, cur.expLabel, cur.expMode, cur.freqHz, cur.pwmVal, cur.stopTime);
            fprintf('[%s] %s sweep: %s.\n', stamp, S.tag, S.message);

        case 'running'
            cur     = S.plan(S.done + 1);
            elapsed = toc(S.clock);
            if elapsed > 3 && strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
                if elapsed < 0.9 * cur.stopTime && S.retries < 2 && ~loggedAnything(S.idsBefore)
                    % Run stopped before logging any samples: likely board serial hiccup -> retry
                    S.retries = S.retries + 1;
                    S.state   = 'retry';
                    S.clock   = tic;
                    fprintf('[%s] %s sweep: run %d (%s) logged no data; retrying in 5 s (retry %d of 2, see %s).\n', ...
                        stamp, S.tag, S.done + 1, cur.filename, S.retries, S.diaryFile);
                elseif elapsed < 0.9 * cur.stopTime
                    S.state   = 'aborted';
                    S.message = sprintf('run %d (%s) ended early after %.0f s (expected %g s); sweep stopped', ...
                        S.done + 1, cur.filename, elapsed, cur.stopTime);
                else
                    S.state = 'export';
                    S.clock = tic;
                end
            elseif elapsed > 1.5 * cur.stopTime + 30
                set_param(S.mdl, 'SimulationCommand', 'stop');
                S.state   = 'aborted';
                S.message = sprintf('run %d (%s) did not finish in time; stopped it and ended the sweep', ...
                    S.done + 1, cur.filename);
            end

        case 'export'
            if toc(S.clock) >= 2   % give Simulation Data Inspector a moment to finalize the run
                ids = setdiff(Simulink.sdi.getAllRunIDs, S.idsBefore);
                assert(~isempty(ids), 'No new run appeared in the Simulation Data Inspector.');
                data   = Simulink.sdi.exportRun(ids(end));
                S.done = S.done + 1;
                cur    = S.plan(S.done);
                name   = uniqueFilename(S.dataDir, cur.filename);
                saveRun(fullfile(S.dataDir, name), data);
                S.files{end+1} = name;
                S.retries      = 0;
                fprintf('[%s] %s sweep: run %d of %d saved as %s.\n', stamp, S.tag, S.done, n, name);
                if S.done >= n
                    S.state   = 'finished';
                    S.message = sprintf('all %d runs finished', n);
                else
                    S.restTarget = cur.restSec;
                    S.state      = 'rest';
                    S.clock      = tic;
                    nextRun      = S.plan(S.done + 1);
                    S.message    = sprintf('resting %g s before run %d of %d (%s)', ...
                        S.restTarget, S.done + 1, n, nextRun.filename);
                    fprintf('[%s] %s sweep: %s.\n', stamp, S.tag, S.message);
                end
            end

        case 'rest'
            if toc(S.clock) >= S.restTarget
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
    stop(t);   % finish() restores parameters, closes diary, prints summary, and deletes timer
end
end

function finish(t, ~)
S = t.UserData;
n = numel(S.plan);
if ~any(strcmp(S.state, {'finished', 'aborted'}))
    S.state   = 'cancelled';
    S.message = sprintf('cancelled after %d of %d runs', S.done, n);
end
try
    if bdIsLoaded(S.mdl) && strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
        set_param([S.mdl '/Exp Mode'],        'Value', S.restore.expMode);
        set_param([S.mdl '/Motor Frequency'], 'Value', S.restore.motorFreq);
        set_param([S.mdl '/PWM Range'],       'Value', S.restore.pwmRange);
        set_param(S.mdl, 'StopTime',                   S.restore.stopTime);
    elseif bdIsLoaded(S.mdl)
        S.message = [S.message '; the model is still running, so Exp Mode, Motor Frequency, PWM Range, and StopTime were left as they are'];
    end
catch
end
try
    sldiagviewer.diary('off');
catch
end
fprintf('[%s] %s sweep: %s.\n', stamp, S.tag, S.message);
if ~strcmp(S.state, 'finished')
    fprintf('Simulink messages from the sweep: %s\n', S.diaryFile);
    if S.done < n
        fprintf('To resume at run %d: %s\n', S.done + 1, buildResumeCmd(S, S.done + 1));
    end
end
assignin('base', 'lap_sm_sweep_result', S);
delete(t);
end

% =========================================================================
% Helpers and validators
% =========================================================================
function ok = loggedAnything(idsBefore)
% True if the newest Data Inspector run (started after idsBefore) holds > 1 sample
ok  = false;
ids = setdiff(Simulink.sdi.getAllRunIDs, idsBefore);
if isempty(ids), return; end
ds = Simulink.sdi.exportRun(ids(end));
for i = 1:ds.numElements
    v = ds.getElement(i).Values;
    if (isa(v, 'timeseries') && numel(v.Time) > 1) || (isa(v, 'timetable') && height(v) > 1)
        ok = true;
        return;
    end
end
end

function outName = uniqueFilename(dataDir, baseName)
outName = baseName;
if exist(fullfile(dataDir, outName), 'file')
    [~, stem, ext] = fileparts(baseName);
    ts      = char(datetime('now', 'Format', 'HHmmss'));
    outName = sprintf('%s_%s%s', stem, ts, ext);
    idx     = 1;
    while exist(fullfile(dataDir, outName), 'file')
        outName = sprintf('%s_%s_%d%s', stem, ts, idx, ext);
        idx     = idx + 1;
    end
end
end

function saveRun(filePath, data)
% Save under variable name "data", matching manual SDI export and run_bipolar_sweep.
save(filePath, 'data');
end

function cmd = buildResumeCmd(S, nextIdx)
parts = {sprintf('''%s''', S.driveMode)};
o = S.opts;
if ~isequal(o.Exps, [1 2 3 4])
    parts{end+1} = sprintf('''Exps'', %s', mat2str(o.Exps));
end
if ~isequal(o.Cycles, 3)
    parts{end+1} = sprintf('''Cycles'', %s', mat2str(o.Cycles));
end
if ~isequal(o.Exp2Freqs, [200 2000 20000])
    parts{end+1} = sprintf('''Exp2Freqs'', %s', mat2str(o.Exp2Freqs));
end
if ~isequal(o.Exp3Freqs, 20000)
    parts{end+1} = sprintf('''Exp3Freqs'', %s', mat2str(o.Exp3Freqs));
end
defaultExp4 = [0 50];
if strcmp(S.driveMode, 'sm'), defaultExp4 = 50; end
if ~isequal(o.Exp4Duties, defaultExp4)
    parts{end+1} = sprintf('''Exp4Duties'', %s', mat2str(o.Exp4Duties));
end
if ~o.Warmup
    parts{end+1} = '''Warmup'', false';
end
parts{end+1} = sprintf('''FirstRun'', %d', nextIdx);
cmd = sprintf('run_lap_sm_experiments(%s)', strjoin(parts, ', '));
end

function printBold(msg)
if feature('HotLinks')
    fprintf('<strong>%s</strong>\n', msg);
else
    fprintf('%s\n', msg);
end
end

function s = stamp
s = char(datetime('now', 'Format', 'HH:mm:ss'));
end

function tf = isTextScalar(x)
tf = (ischar(x) && (isrow(x) || isempty(x))) || (isstring(x) && isscalar(x));
end

function tf = validateExps(x)
tf = isempty(x) || (isnumeric(x) && isvector(x) && all(ismember(x, [1 2 3 4])) && numel(unique(x)) == numel(x));
end

function tf = validateCycles(x)
tf = isnumeric(x) && isvector(x) && ~isempty(x) && all(isfinite(x) & x >= 0 & x == floor(x));
end

function tf = validateFreqs(x)
tf = isnumeric(x) && isvector(x) && ~isempty(x) && all(isfinite(x) & x >= 5 & x <= 20000);
end

function tf = validateDuties(x)
tf = isempty(x) || (isnumeric(x) && isvector(x) && all(isfinite(x) & x >= -100 & x <= 100));
end

function tf = validateFlag(x)
tf = (islogical(x) && isscalar(x)) || (isnumeric(x) && isscalar(x) && ismember(x, [0 1]));
end

function tf = validateFirstRun(x)
tf = isnumeric(x) && isscalar(x) && isfinite(x) && x >= 1 && x == floor(x);
end

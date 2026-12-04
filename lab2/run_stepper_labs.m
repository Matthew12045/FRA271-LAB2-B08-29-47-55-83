function out_dir = run_stepper_labs(labs, varargin)
% RUN_STEPPER_LABS  Automate all Lab 2.2 Stepper Motor Simulink experiments.
%
% Usage:
%   run_stepper_labs()                                % run all labs (R0,R3,R4_R5,R6,R8), 3 trials
%   run_stepper_labs({'R0','R6','R8'})                % run a subset of rubric labs
%   run_stepper_labs('all', 'Port', 'COM5')           % override serial port for all models
%   run_stepper_labs({'R4_R5'}, 'Trials', 1, 'Modes', [1 2 6])
%   run_stepper_labs({'R6F','R8F'}, 'DryRun', true)  % print slot lists + time, no hardware
%   run_stepper_labs({'R6F','R8F'}, 'Port', '/dev/cu.usbmodemXXXX', 'Trials', 10, 'Cooldown', 10, ...
%       'OutDir', 'stepper_data/2026-11-28_StartFromRest')
%   ... same call plus 'Resume', true after a stop: runs whose <tag>.mat exists are skipped
%
% R6F / R8F (model R6F_R8F_StartFromRest, Exp Mode 6) start every slot from rest:
%   EN = 1 rest 2 s -> EN = 0 hold at 0 Hz 0.5 s -> jump (R6F) or ramp (R8F) -> 2.5 s at target.
%   R6F: jump 0 Hz -> f for every f in JumpListFull * M (shuffled per trial).
%   R8F: every TargetsFull * M reached by each RampAccelsFull * M (Hz/s) plus the instant jump,
%        shuffled per trial. A ramp is a constant-acceleration start from rest: the scheduler sends
%        max(sqrt(a/2), a*t), so the first step takes sqrt(2/a) (the ideal first step) and the
%        firmware's first-period latch cannot turn a fast ramp into a jump.
%   Lists are given in full-step Hz and scaled by the microstep factor M so every mode sees the
%   same shaft speeds and rotor accelerations. Slot shuffle seed = Seed + 1000*drive_mode + trial
%   (+ 500 for R8F). The runs are interleaved: trial is the outer loop and the R6F/R8F x mode runs
%   of each trial are shuffled (seed Seed + 99000 + trial), so heating and drift over the session
%   do not line up with mode or lab.
%   After every R6F/R8F run the board echo is checked per slot (slot_echo_check). If 3 or more
%   slots (or 10 %) did not run at the commanded frequency, the run is saved as <tag>_ECHOFAIL.mat
%   and the queue stops: press Reset (B2) on the Nucleo and rerun with 'Resume', true.
%
% Models live in ./stepper_motor/ (one self-contained .slx per rubric item).
% Raw SimulationOutput logsout + metadata are saved to ./stepper_data/<timestamp>/
% and analyzed automatically via analyze_stepper_labs().

if nargin < 1 || isempty(labs) || (ischar(labs) && strcmpi(labs, 'all')) || (isstring(labs) && strcmpi(labs, "all"))
    labs = {'R0', 'R3', 'R4_R5', 'R6', 'R8'};
elseif ischar(labs) || isstring(labs)
    labs = {char(labs)};
end
F_LIST_MAX = 64;      % slot list length in the model (Slot Freq List / Slot Accel List)
F_HARD_MAX = 20000;   % scheduler frequency cap (Hz)

p = inputParser;
addParameter(p, 'Port',        '',                    @(x) ischar(x) || isstring(x));
addParameter(p, 'Trials',      3,                     @(x) isnumeric(x) && isscalar(x) && x >= 1);
addParameter(p, 'Modes',       [1 2 3 4 5 6],         @(x) isnumeric(x) && all(x >= 1 & x <= 6));
addParameter(p, 'Accels',      [4000 2000 1000 500],  @(x) isnumeric(x) && all(x >= 50));
addParameter(p, 'R3Freq',      400,                   @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'R4Accel',     2000,                  @(x) isnumeric(x) && isscalar(x) && x >= 50);
addParameter(p, 'R6Mode',      1,                     @(x) isnumeric(x) && all(x >= 1 & x <= 6));
addParameter(p, 'R8Mode',      1,                     @(x) isnumeric(x) && all(x >= 1 & x <= 6));
addParameter(p, 'MaxFreq',     3000,                  @(x) isnumeric(x) && isscalar(x) && x >= 200);
addParameter(p, 'StepsPerRev', 200,                   @(x) isnumeric(x) && isscalar(x) && x > 0);
addParameter(p, 'Cooldown',    3,                     @(x) isnumeric(x) && isscalar(x) && x >= 0);
addParameter(p, 'OutDir',      '',                    @(x) ischar(x) || isstring(x));
addParameter(p, 'AutoAnalyze', true,                  @(x) islogical(x) && isscalar(x));
addParameter(p, 'R6FMode',     [1 2],                 @(x) isnumeric(x) && all(x >= 1 & x <= 6));
addParameter(p, 'R8FMode',     [1 2],                 @(x) isnumeric(x) && all(x >= 1 & x <= 6));
addParameter(p, 'JumpListFull', [100 200 300 400, 420:20:800, 850 900 1000 1200 1600 2400], ...
                                                      @(x) isnumeric(x) && all(x > 0));
addParameter(p, 'TargetsFull', [800 1000 1200],       @(x) isnumeric(x) && all(x > 0));
addParameter(p, 'RampAccelsFull', [4000 8000 16000 32000 64000 128000], @(x) isnumeric(x) && all(x > 0));
addParameter(p, 'Shuffle',     true,                  @(x) islogical(x) && isscalar(x));
addParameter(p, 'Seed',        0,                     @(x) isnumeric(x) && isscalar(x) && x >= 0);
addParameter(p, 'DryRun',      false,                 @(x) islogical(x) && isscalar(x));
addParameter(p, 'Resume',      false,                 @(x) islogical(x) && isscalar(x));
% 27 Nov 2026: the rewired rig reads negative speed for DIR = 0 (encoder A/B or a coil pair changed).
% -1 flips 'Motor Angular Velocity' before saving so runs read like the 20 Nov data; set +1 if the
% rig is wired back. rpm_meas, the LPF speed and lost_steps use magnitudes and are not affected.
addParameter(p, 'EncoderSign', -1,                    @(x) isnumeric(x) && isscalar(x) && ismember(x, [-1 1]));
parse(p, varargin{:});
cfg = p.Results;
cfg.Port = char(cfg.Port);
cfg.F_LIST_MAX = F_LIST_MAX;
cfg.F_HARD_MAX = F_HARD_MAX;

base_dir = fileparts(mfilename('fullpath'));
slx_dir  = fullfile(base_dir, 'stepper_motor');
if isempty(cfg.OutDir)
    stamp   = char(datetime('now', 'Format', 'yyyyMMdd_HHmmss'));
    if cfg.DryRun
        out_dir = fullfile(tempdir, ['stepper_dryrun_' stamp]);
    else
        out_dir = fullfile(base_dir, 'stepper_data', stamp);
    end
else
    out_dir = char(cfg.OutDir);
end
assert(~cfg.Resume || ~isempty(cfg.OutDir), 'Resume needs the OutDir of the run being resumed.');
if ~isfolder(out_dir), mkdir(out_dir); end

% Build run queue first so we can report total runs and wall-clock estimate upfront
queue = build_queue(labs, slx_dir, cfg);
assert(~isempty(queue), 'No valid lab names in input. Valid: R0, R3, R4_R5, R6, R8, R6F, R8F.');

est_s = sum([queue.stop_time]) + max(0, numel(queue) - 1) * cfg.Cooldown;
fprintf('\n=== Lab 2.2 Stepper Motor Automated Runner ===\n');
fprintf('Output folder : %s\n', out_dir);
fprintf('Serial port   : %s\n', tern(isempty(cfg.Port), '<model default>', cfg.Port));
fprintf('Encoder sign  : %+d (Motor Angular Velocity is multiplied by this before saving)\n', cfg.EncoderSign);
fprintf('Queued runs   : %d (estimated wall-clock ~%.1f min with pacing on)\n', numel(queue), est_s / 60);
fprintf('Safety check  : verify 5V_SEL=E5V, 3.3V step-down, DRV8825 current limit, and motor clear.\n\n');

if cfg.Resume && isfile(fullfile(out_dir, 'run_config.mat'))
    copyfile(fullfile(out_dir, 'run_config.mat'), fullfile(out_dir, ...
        ['run_config_before_resume_' char(datetime('now', 'Format', 'yyyyMMdd_HHmmss')) '.mat']));
end
save(fullfile(out_dir, 'run_config.mat'), 'cfg', 'labs', 'queue');
fid = fopen(fullfile(out_dir, 'queue.json'), 'w');
fwrite(fid, jsonencode(queue));
fclose(fid);

if cfg.DryRun
    print_slot_lists(queue);
    fprintf('\nDry run only: nothing was sent to the board. Queue written to %s\n', out_dir);
    return;
end

resume_hint = sprintf('run_stepper_labs(<same labs and options>, ''OutDir'', ''%s'', ''Resume'', true)', out_dir);
for i = 1:numel(queue)
    job = queue(i);
    if cfg.Resume && isfile(fullfile(out_dir, [job.tag '.mat']))
        fprintf('[%2d/%2d] %-34s already saved, skipped (Resume)\n', i, numel(queue), job.tag);
        continue;
    end
    fprintf('[%2d/%2d] %-34s (StopTime=%gs) ... ', i, numel(queue), job.tag, job.stop_time);
    t0 = tic;
    try
        sim_out = execute_job(job, cfg);
    catch err
        fprintf('\nRun %s stopped: %s\nRuns saved so far are kept. To continue:\n  %s\n', job.tag, err.message, resume_hint);
        rethrow(err);
    end
    elapsed = toc(t0);
    logsout = apply_encoder_sign(sim_out.logsout, cfg.EncoderSign);
    meta = job;
    meta.steps_per_rev = cfg.StepsPerRev;
    meta.encoder_sign = cfg.EncoderSign;       % 'Motor Angular Velocity' was multiplied by this
    meta.port = cfg.Port;                      % link used for this run (USB /dev/cu.usbmodem*, or the Pi bridge pty)
    meta.timestamp = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm:ss'));
    meta.elapsed_s = elapsed;
    if ~isempty(job.slot_freq)
        [valid, echo_hz, ~, ramp_ok, ramp_ms, echo_ok] = slot_echo_check(sig_on(logsout, 'step_id'), ...
            sig_on(logsout, 'step_id', 'data'), sig_on(logsout, 'is_steady', 'data'), ...
            sig_on(logsout, 'Stepper Frequency (echo)', 'data'), job.slot_freq, ...
            sig_on(logsout, 'freq_cmd', 'data'), job.slot_accel);
        meta.slot_valid = valid;
        meta.slot_echo_hz = echo_hz;
        meta.slot_ramp_ok = ramp_ok;
        meta.slot_ramp_ms = ramp_ms;
        n_bad = sum(~echo_ok);   % comms faults stop the queue; distorted ramps (link timing) only warn
        if any(~ramp_ok)
            rb = find(~ramp_ok);
            fprintf(['\n        WARNING: %d ramp slot(s) did not reach the board on schedule (%s; e.g. %g Hz at %g Hz/s ' ...
                'took %.1f ms instead of %.1f ms); the analysis drops them. Link timing (the Pi bridge sends ' ...
                'commands in bursts): run fast R8F ramps over local USB. '], numel(rb), mat2str(rb), ...
                job.slot_freq(rb(1)), job.slot_accel(rb(1)), ramp_ms(rb(1)), 1000 * job.slot_freq(rb(1)) / job.slot_accel(rb(1)));
        end
        if n_bad >= max(3, ceil(0.1 * numel(valid)))
            save(fullfile(out_dir, [job.tag '_ECHOFAIL.mat']), 'logsout', 'meta');
            bad = find(~echo_ok);
            % No board data at all (current and load-cell counts sit near 2137 / 100 when the board
            % streams) is a different fault from "streams but echoes 0", so say which one it is.
            rx_dead = ~any(sig_on(logsout, 'Current (PA1)', 'data')) && ~any(sig_on(logsout, 'Load Cell (PA0)', 'data')) ...
                && ~any(sig_on(logsout, 'Stepper Frequency (echo)', 'data'));
            if rx_dead
                what = ['No data came back from the board at all (current, load cell and echo all 0). ' ...
                    'Check that the rig''s 12 V supply is on (5V_SEL = E5V powers the Nucleo from it), that the ' ...
                    'Nucleo LED blinks at 1 Hz (motorxplorer.bin running; reflash it if another lab''s firmware is on), ' ...
                    'and the serial link (USB, or the Pi bridge)'];
            else
                what = 'The board streams data but did not follow the commands: press Reset (B2) on the Nucleo (or st-flash reset)';
            end
            fprintf('\n');
            error('run_stepper_labs:echo', ['%s: %d of %d slots did not run at the commanded frequency ' ...
                '(slot %d: commanded %g Hz, echo %g Hz). Saved as %s_ECHOFAIL.mat.\n%s, then continue with:\n  %s'], ...
                job.tag, n_bad, numel(valid), bad(1), job.slot_freq(bad(1)), echo_hz(bad(1)), job.tag, what, resume_hint);
        elseif n_bad > 0
            fprintf('\n        WARNING: %d slot(s) did not run at the commanded frequency (%s); the analysis drops them. ', ...
                n_bad, mat2str(find(~echo_ok)));
        end
    end
    save(fullfile(out_dir, [job.tag '.mat']), 'logsout', 'meta');
    fprintf('done (%.1f s)\n', elapsed);
    if i < numel(queue) && cfg.Cooldown > 0
        fprintf('        cooling down %g s (EN=1)...\n', cfg.Cooldown);
        pause(cfg.Cooldown);
    end
end

fprintf('\nAll %d runs saved in %s\n', numel(queue), out_dir);
if cfg.AutoAnalyze
    analyze_stepper_labs(out_dir);
end
end

function queue = build_queue(labs, slx_dir, cfg)
mode_names = {'Full', 'Half', '1_4', '1_8', '1_16', '1_32'};
queue = struct('lab', {}, 'slx', {}, 'model', {}, 'tag', {}, 'exp_mode', {}, ...
    'drive_mode', {}, 'drive_label', {}, 'accel', {}, 'max_freq', {}, 'manual_freq', {}, ...
    'trial', {}, 'stop_time', {}, 'slot_freq', {}, 'slot_accel', {}, 'seed', {});
M_tbl = [1 2 4 8 16 32];
slot_labs = {};   % R6F / R8F are built after the loop, interleaved by trial

for k = 1:numel(labs)
    L = upper(strtrim(labs{k}));
    switch L
        case 'R0'
            queue(end+1) = mk_job('R0', slx_dir, 'R0_Baseline_Calibration', 'R0_baseline', ...
                1, 1, 'Idle', cfg.R4Accel, cfg.MaxFreq, 0, 1, 6); %#ok<AGROW>
        case 'R3'
            for tr = 1:cfg.Trials
                queue(end+1) = mk_job('R3', slx_dir, 'R3_DriveModes_RealOp', ...
                    sprintf('R3_allmodes_T%d', tr), 2, 1, 'All6', cfg.R4Accel, cfg.MaxFreq, cfg.R3Freq, tr, 38); %#ok<AGROW>
            end
        case {'R4_R5', 'R4', 'R5'}
            for dm = cfg.Modes
                for tr = 1:cfg.Trials
                    queue(end+1) = mk_job('R4_R5', slx_dir, 'R4_R5_FreqVsSpeed', ...
                        sprintf('R4R5_M%d_%s_T%d', dm, mode_names{dm}, tr), ...
                        3, dm, mode_names{dm}, cfg.R4Accel, cfg.MaxFreq, cfg.R3Freq, tr, 37); %#ok<AGROW>
                end
            end
        case 'R6'
            for dm = cfg.R6Mode
                for tr = 1:cfg.Trials
                    queue(end+1) = mk_job('R6', slx_dir, 'R6_LossStep_PullIn', ...
                        sprintf('R6_pullin_M%d_%s_T%d', dm, mode_names{dm}, tr), ...
                        4, dm, mode_names{dm}, 0, cfg.MaxFreq, cfg.R3Freq, tr, 44); %#ok<AGROW>
                end
            end
        case 'R8'
            for dm = cfg.R8Mode
                for ac = cfg.Accels
                    stop_t = ceil(1.5 + 0.5 + max(0, cfg.MaxFreq - 200) / ac + 3.0);
                    for tr = 1:cfg.Trials
                        queue(end+1) = mk_job('R8', slx_dir, 'R8_Accel_PullOut', ...
                            sprintf('R8_accel%d_M%d_%s_T%d', round(ac), dm, mode_names{dm}, tr), ...
                            5, dm, mode_names{dm}, ac, cfg.MaxFreq, cfg.R3Freq, tr, stop_t); %#ok<AGROW>
                    end
                end
            end
        case {'R6F', 'R8F'}
            if ~ismember(L, slot_labs), slot_labs{end+1} = L; end %#ok<AGROW>
        otherwise
            error('run_stepper_labs:unknownLab', 'Unknown lab "%s". Expected R0, R3, R4_R5, R6, R8, R6F, or R8F.', L);
    end
end

% R6F / R8F: trial is the outer loop; the lab x mode runs inside each trial are shuffled
for tr = 1:cfg.Trials
    block = queue([]);
    for L = slot_labs
        if strcmp(L{1}, 'R6F'), modes = cfg.R6FMode; else, modes = cfg.R8FMode; end
        for dm = modes
            M = M_tbl(dm);
            if strcmp(L{1}, 'R6F')
                f = cfg.JumpListFull(:)' * M;
                a = zeros(size(f));
                [f, a, seed] = shuffle_slots(f, a, cfg, dm, tr, 0);
                tag = sprintf('R6F_jump_M%d_%s_T%d', dm, mode_names{dm}, tr);
            else
                [TT, AA] = meshgrid(cfg.TargetsFull(:)' * M, [cfg.RampAccelsFull(:)' * M, 0]);
                [f, a, seed] = shuffle_slots(TT(:)', AA(:)', cfg, dm, tr, 500);
                tag = sprintf('R8F_target_M%d_%s_T%d', dm, mode_names{dm}, tr);
            end
            block(end+1) = mk_job(L{1}, slx_dir, 'R6F_R8F_StartFromRest', tag, ...
                6, dm, mode_names{dm}, 0, cfg.MaxFreq, 0, tr, slots_stop_time(f, a), f, a, seed); %#ok<AGROW>
        end
    end
    if cfg.Shuffle && numel(block) > 1
        block = block(randperm(RandStream('mt19937ar', 'Seed', cfg.Seed + 99000 + tr), numel(block)));
    end
    queue = [queue, block]; %#ok<AGROW>
end
end

function j = mk_job(lab, slx_dir, model, tag, em, dm, dlabel, acc, fmax, mf, tr, st, slot_f, slot_a, seed)
if nargin < 13, slot_f = []; slot_a = []; seed = []; end
j = struct('lab', lab, 'slx', fullfile(slx_dir, [model '.slx']), 'model', model, 'tag', tag, ...
    'exp_mode', em, 'drive_mode', dm, 'drive_label', dlabel, 'accel', acc, ...
    'max_freq', fmax, 'manual_freq', mf, 'trial', tr, 'stop_time', st, ...
    'slot_freq', slot_f, 'slot_accel', slot_a, 'seed', seed);
end

function [f, a, seed] = shuffle_slots(f, a, cfg, dm, tr, offset)
% Shuffle slot order per trial (own RandStream, global rng untouched) and check the model limits.
assert(numel(f) <= cfg.F_LIST_MAX, 'Slot list has %d entries; the model holds at most %d.', numel(f), cfg.F_LIST_MAX);
assert(all(f <= cfg.F_HARD_MAX), 'Slot frequency above the %g Hz scheduler cap: %s', cfg.F_HARD_MAX, mat2str(f(f > cfg.F_HARD_MAX)));
seed = cfg.Seed + 1000 * dm + offset + tr;
if cfg.Shuffle
    rs  = RandStream('mt19937ar', 'Seed', seed);
    ord = randperm(rs, numel(f));
    f = f(ord);
    a = a(ord);
end
end

function st = slots_stop_time(f, a)
% Matches scheduler case 6: boot 1.5 s, per slot rest 2.0 + hold 0.5 + ramp + 2.5 s at target, +1 s tail.
% A ramp is a constant-acceleration start from rest, so it reaches f after f/a seconds.
t_ramp = zeros(size(f));
r = a > 0;
t_ramp(r) = f(r) ./ a(r);
st = ceil(1.5 + sum(2.0 + 0.5 + t_ramp + 2.5) + 1.0);
end

function print_slot_lists(queue)
for i = 1:numel(queue)
    q = queue(i);
    if isempty(q.slot_freq), continue; end
    fprintf('\n[%2d] %s  (trial %d, seed %d, %d slots, StopTime %d s)\n', i, q.tag, q.trial, q.seed, numel(q.slot_freq), q.stop_time);
    if all(q.slot_accel == 0)
        fprintf('  jump order (Hz): %s\n', strjoin(arrayfun(@(x) sprintf('%g', x), q.slot_freq, 'UniformOutput', false), ' '));
    else
        lab = arrayfun(@(f, a) tern(a == 0, sprintf('%g@jump', f), sprintf('%g@%gk', f, a / 1000)), ...
            q.slot_freq, q.slot_accel, 'UniformOutput', false);
        fprintf('  target@accel order (Hz @ Hz/s): %s\n', strjoin(lab, ' '));
        fprintf('  ramps start from rest: first command sqrt(a/2) = %s Hz\n', ...
            mat2str(round(sqrt(unique(q.slot_accel(q.slot_accel > 0)) / 2))));
    end
end
end

function v = sig_on(logsout, name, what)
% Time ('time', default) or data ('data') of a logged signal, data put on the step_id time base.
ts_ref = logsout.get('step_id').Values;
t_ref  = double(ts_ref.Time(:));
if nargin < 3 || strcmp(what, 'time')
    v = t_ref;
    return;
end
ts = logsout.get(name).Values;
d  = double(squeeze(ts.Data));
t  = double(ts.Time(:));
if numel(t) == numel(t_ref) && max(abs(t - t_ref)) < 1e-9
    v = d(:);
else
    v = interp1(t, d(:), t_ref, 'previous', 'extrap');
end
end

function sim_out = execute_job(job, cfg)
assert(isfile(job.slx), 'Model not found: %s', job.slx);
if ~bdIsLoaded(job.model)
    load_system(job.slx);
end
cleanup = onCleanup(@() close_if_loaded(job.model));
m = job.model;

if ~isempty(cfg.Port)
    for blk = {'Host Serial Setup', 'Host Serial Rx1', 'Host Serial Tx'}
        set_param([m '/' blk{1}], 'port', cfg.Port);
    end
else
    txp = get_param([m '/Host Serial Tx'], 'port');
    ap  = strrep(get_param([m '/Host Serial Tx'], 'autoport'), '''', '');
    eff = tern(strcmp(txp, '<auto>'), ap, txp);
    assert(~isempty(eff) && ~contains(eff, 'debug-console') && ~strcmp(eff, '<auto>'), ...
        ['Serial port is not configured (resolved to "%s"). ' ...
         'Pass ''Port'', ''COMx'' (Windows) or ''/dev/cu.usbmodem...'' (macOS), ' ...
         'or set the port in the Host Serial Setup/Rx1/Tx blocks first.'], eff);
end

set_param([m '/Exp Mode'],           'Value', num2str(job.exp_mode));
set_param([m '/Drive Mode'],         'Value', num2str(job.drive_mode));
set_param([m '/Accel Limit (Hz per s)'], 'Value', num2str(max(50, job.accel)));
set_param([m '/Max Freq (Hz)'],      'Value', num2str(job.max_freq));
set_param([m '/Manual Freq (Hz)'],   'Value', num2str(job.manual_freq));
set_param([m '/Full steps per rev'], 'Value', num2str(cfg.StepsPerRev));
if ~isempty(job.slot_freq)
    blk_f = [m '/Slot Freq List (Hz)'];
    blk_a = [m '/Slot Accel List (Hz per s)'];
    assert(getSimulinkBlockHandle(blk_f) > 0 && getSimulinkBlockHandle(blk_a) > 0, ...
        'Model %s has no slot list inputs; rebuild it with build_stepper_suite.', m);
    pad = @(v) [v(:)', zeros(1, cfg.F_LIST_MAX - numel(v))];
    set_param(blk_f, 'Value', mat2str(pad(job.slot_freq), 10));
    set_param(blk_a, 'Value', mat2str(pad(job.slot_accel), 10));
end

sim_out = sim(m, 'StopTime', num2str(job.stop_time));
clear cleanup
end

function close_if_loaded(m)
if bdIsLoaded(m)
    close_system(m, 0);
end
end

function s = tern(cond, a, b)
if cond, s = a; else, s = b; end
end

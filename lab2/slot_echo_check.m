function [valid, echo_hz, steady_s, ramp_ok, ramp_ms, echo_ok] = slot_echo_check(t, step_id, is_steady, f_echo, slot_freq, freq_cmd, slot_accel)
% SLOT_ECHO_CHECK  Per-slot check that the board actually ran the commanded frequency (R6F/R8F).
%
%   [valid, echo_hz, steady_s, ramp_ok, ramp_ms, echo_ok] = ...
%       slot_echo_check(t, step_id, is_steady, f_echo, slot_freq, freq_cmd, slot_accel)
%
% For slot k (step_id == k) it takes the steady window (is_steady > 0.5) and returns
%   echo_hz(k)  - median 'Stepper Frequency (echo)' over that window
%   steady_s(k) - length of the steady window in seconds
%   echo_ok(k)  - true when
%                 (a) the echo is within max(1 Hz, 2 %) of slot_freq(k) over the steady window,
%                 (b) the window is at least 1.0 s long (the scheduler gives 1.6 s; shorter means
%                     the run was cut off), and
%                 (c) the echo was 0 during the slot's 0.5 s hold (step_id == k, freq_cmd == 0),
%                     i.e. the board really went back to rest before this start. The echo lags the
%                     command by 10-45 ms over USB (about 0.1-0.4 s over the Pi bridge), far less
%                     than the 2 s rest + 0.5 s hold.
%   ramp_ms(k)  - for a ramp slot (slot_accel(k) > 0): time from the first nonzero echo to the
%                 first echo at the target, in ms (NaN for jumps)
%   ramp_ok(k)  - true for jumps; for ramps, true when ramp_ms is within max(3 ms, 2 samples,
%                 25 %) of the commanded ramp time slot_freq/slot_accel. The echo is the command
%                 the board received, so this shows whether the ramp reached the board on
%                 schedule. Over the Pi bridge commands arrive in bursts: on 27 Nov a 6.25 ms ramp
%                 (800 Hz at 128k Hz/s) arrived once as a single jump (1 ms) and once stretched to
%                 66 ms, so such slots do not test the acceleration they are labelled with.
%   valid(k)    - echo_ok(k) && ramp_ok(k)
% A board that streams frames but echoes 0 (HANDOFF: press Reset B2) fails (a); a run stopped
% mid-slot fails (b); a frozen or stale echo after a dropout fails (c) for every later slot, even
% one whose target equals the frozen value (R8F repeats each target 7 times). Without this check
% the stall rule would see theory = 0 (or a stale theory) and call those slots passes.
% Used by run_stepper_labs (stop the queue when echo_ok fails; warn on ramp_ok) and
% analyze_stepper_labs (drop slots that are not valid).

if nargin < 7 || isempty(slot_accel), slot_accel = zeros(size(slot_freq)); end
t = double(t(:)); step_id = round(double(step_id(:)));
is_steady = double(is_steady(:)); f_echo = double(f_echo(:)); freq_cmd = double(freq_cmd(:));
n = numel(slot_freq);
echo_ok = false(1, n); ramp_ok = true(1, n); ramp_ms = nan(1, n);
echo_hz = nan(1, n); steady_s = zeros(1, n);
dt = median(diff(t));
for k = 1:n
    m = (step_id == k) & (is_steady > 0.5);
    if ~any(m), ramp_ok(k) = slot_accel(k) <= 0; continue; end
    steady_s(k) = sum(m) * dt;
    echo_hz(k)  = median(f_echo(m));
    tol = max(1.0, 0.02 * slot_freq(k));
    m_hold = (step_id == k) & (freq_cmd == 0);
    at_rest = any(m_hold) && median(abs(f_echo(m_hold))) <= 1.0;
    echo_ok(k) = abs(echo_hz(k) - slot_freq(k)) <= tol && steady_s(k) >= 1.0 && at_rest;
    if slot_accel(k) > 0
        k_e = find(step_id == k & f_echo > 0, 1);
        k_t = find(step_id == k & f_echo >= slot_freq(k) - tol, 1);
        cmd_ms = 1000 * slot_freq(k) / slot_accel(k);
        if isempty(k_e) || isempty(k_t)
            ramp_ok(k) = false;
        else
            ramp_ms(k) = 1000 * (t(k_t) - t(k_e));
            total_ok = abs(ramp_ms(k) - cmd_ms) <= max([3.0, 2000 * dt, 0.25 * cmd_ms]);
            % Shape: every echo sample on the way up must arrive about when the command had that
            % value. The command is max(sqrt(a/2), a*t), so the value f_e was sent at f_e/a after the
            % first command. A pause in delivery followed by a burst (seen over the Pi on 27 Nov:
            % 131 ms at 180 Hz, then about 32k Hz/s) can still give the right total time.
            idx = (k_e:k_t - 1)';
            idx = idx(step_id(idx) == k & f_echo(idx) > 0);
            a_k = slot_accel(k); f0 = sqrt(a_k / 2);           % first command, held for 1/sqrt(2a)
            el = t(idx) - t(k_e);                              % elapsed since the first echo
            fe = f_echo(idx);
            on_floor = fe <= f0 + tol;
            t_err = el - fe / a_k;                             % value f_e was sent at f_e/a
            t_err(on_floor) = max(0, el(on_floor) - f0 / a_k); % floor value: allowed in [0, 1/sqrt(2a)]
            shape_ok = isempty(t_err) || max(abs(t_err)) <= max([0.003, 2 * dt, 0.1 * cmd_ms / 1000]);
            ramp_ok(k) = total_ok && shape_ok;
        end
    end
end
valid = echo_ok & ramp_ok;
end

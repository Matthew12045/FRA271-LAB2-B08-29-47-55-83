function [T, info] = stall_runs(stallDir, armM)
%STALL_RUNS  Stall force and current of every stall recording.
%
%   [T, info] = stall_runs(stallDir, armM) reads every .mat file in stallDir
%   (default ../Data/Round1/2026-11-18_Stall). The file name carries the test point:
%
%       <duty %>_<PWM Hz>_<grams>[<t1>-<t2>]_<run>.mat
%
%   where grams is the reading of the digital scale the torque arm pressed
%   on, taken by eye over t1..t2 seconds. Each file holds one timeseries,
%   "Filtered Current (A)", 5 s at 1 kHz, recorded with the motor held still
%   by the torque arm.
%
%   T has one row per file:
%       file, duty, freqHz, run, grams, t1, t2, saved, relabelled,
%       forceN    scale force, grams * g / 1000 (N)
%       torque    stall torque, forceN * armM (N m)
%       count     mean ADC count over t1..t2
%       rawI      count as amps with the round 1 calibration line, not zeroed (A)
%       rawISD    standard deviation of the current over t1..t2 (A)
%       current   stall current: (count - info.zeroCount) / counts per amp (A)
%       firstI    mean current over 0.3..0.8 s, after the filter has settled (A)
%       lastI     mean current over the last 0.5 s (A)
%       trace     the whole recording, [time rawI]; subtract info.zeroA for amps
%
%   Current. The file only holds amps as the model converted them when it
%   was recorded (two-point conversion, 0 A at 2127.8883 counts). Each file
%   is mapped back to ADC counts with that conversion and converted with the
%   calibration of round 1 (current_calibration, bench supply of 19 Nov:
%   66.3185 counts/A). The model's filter is linear with unity DC gain, so
%   this is exact once it has settled (after about 0.2 s).
%
%   Zero level (changed 23 Nov 2026). The session holds no recording with
%   the driver off. The two files named 0 % duty ("0_20000_0[1-2]_2" and
%   "_3") are runs 2 and 3 of the 10 % point at 20 kHz, whose run 1 is
%   "10_20000_0[1-2]_1": all three read 2146.8 to 2147.4 counts, 16 counts
%   above the idle level of the no-load runs recorded up to the minute this
%   session began (2131). They are therefore relabelled as 10 % duty and are
%   not used as a zero; using them as the zero, as before, put every stall
%   current 0.39 A too low.
%   The zero is instead the count at which the stalled readings extrapolate
%   to 0 % duty: a stalled motor is a resistor, so its current is duty x V / R
%   and goes through the origin. One least-squares fit over all recordings,
%   count = zeroCount + slope(f) * duty, with one slope per PWM frequency
%   (the winding warms differently in each set) and a common zero. It gives
%   about 2121 counts. Two independent checks agree with it: the line of
%   torque against count crosses zero torque at 2123 counts, and the rotor
%   standing still at 10 and 20 % duty in the no-load runs of the same night
%   (zeroed inside each run) carries the same current as here to 0.05 A.
%   That it is about 10 counts (0.15 A) below the idle level before the
%   session fits what this sensor does after large currents (see the zero
%   shift found in the LAP and SM recordings). info.zeroSE is the standard
%   error of the fitted zero in counts; info.zeroByFreq the zero of each
%   frequency fitted alone.
%
%   armM is the torque arm, shaft centre to the contact on the scale, in
%   metres (default 0.1075 = 115 mm - 15/2 mm).

if nargin < 1 || isempty(stallDir), stallDir = data_session_dir('Stall', '2026-11-18'); end
if nargin < 2 || isempty(armM), armM = 0.115 - 0.015 / 2; end
g = 9.80665;

files = dir(fullfile(stallDir, '*.mat'));
assert(~isempty(files), 'No .mat files in %s', stallDir);
pat = '^(\d+)_(\d+)_(\d+)\[([\d.]+)-([\d.]+)\]_(\d+)\.mat$';

rows = cell(0, 13);
info.skipped = {};
for k = 1:numel(files)
    tok = regexp(files(k).name, pat, 'tokens', 'once');
    if isempty(tok)
        info.skipped{end+1} = files(k).name; %#ok<AGROW>
        continue
    end
    v = str2double(tok);
    saved = datetime(files(k).datenum, 'ConvertFrom', 'datenum');
    cal = current_calibration(saved);            % the calibration of the round the file was recorded in
    s = load(fullfile(stallDir, files(k).name), 'data');
    t = s.data.Time;
    c = cal.toCounts(double(squeeze(s.data.Data)), saved);   % amps as logged -> ADC counts
    x = cal.toA(c);
    win = t >= v(4) & t <= v(5);
    rows(end+1, :) = {string(files(k).name), v(1), v(2), v(6), v(3), v(4), v(5), saved, ...
        mean(c(win)), mean(x(win)), std(x(win)), ...
        [mean(x(t >= 0.3 & t <= 0.8)) mean(x(t >= t(end) - 0.5))], [t x]}; %#ok<AGROW>
end

T = cell2table(rows(:, 1:11), 'VariableNames', {'file', 'duty', 'freqHz', 'run', 'grams', 't1', 't2', ...
    'saved', 'count', 'rawI', 'rawISD'});
ends = vertcat(rows{:, 12});
T.trace = rows(:, 13);

% The files named 0 % duty are runs 2 and 3 of the 10 % point of the same frequency (see the help).
T.relabelled = T.duty == 0;
info.relabelledFiles = T.file(T.relabelled);
T.duty(T.relabelled) = 10;

% Zero count: common intercept of count against duty, one slope per PWM frequency.
freqs = unique(T.freqHz)';
X = zeros(height(T), numel(freqs) + 1);
X(:, 1) = 1;
for j = 1:numel(freqs), X(:, j + 1) = T.duty .* (T.freqHz == freqs(j)); end
b = X \ T.count;
res = T.count - X * b;
covb = inv(X' * X) * (res' * res) / (height(T) - numel(b)); %#ok<MINV>
cal = current_calibration(T.saved(1));
info.zeroCount  = b(1);
info.zeroSE     = sqrt(covb(1, 1));
info.slopeCountsPerPct = table(freqs', b(2:end), 'VariableNames', {'freqHz', 'countsPerPct'});
zf = zeros(numel(freqs), 1);
for j = 1:numel(freqs)
    m = T.freqHz == freqs(j);
    p = polyfit(T.duty(m), T.count(m), 1);
    zf(j) = p(2);
end
info.zeroByFreq = table(freqs', zf, 'VariableNames', {'freqHz', 'zeroCount'});
info.zeroA      = cal.toA(info.zeroCount);     % the zero as amps of rawI, for traces
info.zeroSEA    = info.zeroSE / cal.perA;
info.zeroFiles  = strings(0, 1);               % no driver-off recording exists in this session
info.oldZeroCount = mean(T.count(T.relabelled));   % what the files named 0 % read
info.countsPerA = cal.perA;
info.armM = armM;
info.g = g;

T.forceN  = T.grams * g / 1000;
T.torque  = T.forceN * armM;
T.current = T.rawI - info.zeroA;
T.firstI  = ends(:, 1) - info.zeroA;
T.lastI   = ends(:, 2) - info.zeroA;
T = sortrows(T, {'freqHz', 'duty', 'run'});
end

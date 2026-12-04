function cal = current_calibration(when)
%CURRENT_CALIBRATION  Current sensor conversion, ADC counts to amps.
%
%   cal = current_calibration() returns the latest calibration line (21 Nov
%   2026), I = (ADC - cal.adc0) / cal.perA. This is what the Simulink models
%   convert with.
%
%   cal = current_calibration(when) returns the line that belongs to a
%   recording saved at `when` (datetime or datenum): each round of
%   recordings is read with the calibration made on the rig as it was wired
%   for that round.
%
%       recordings before 21 Nov 2026 01:03 (round 1):  ADC = 66.3185 I + 2137.5638
%           bench supply steps of 19 Nov, two sets, 0 to 5.1 A (adc_calibration.m)
%       recordings from 21 Nov 2026 01:03 on (round 2):  ADC = 68.1512 I + 2140.5772
%           bench supply steps of 21 Nov, 0 to 6 A (adc_calibration_round2.m)
%
%   Why two lines: the 21 Nov slope is 2.8 % above the 19 Nov one. Between
%   the two the rig was set up again (the sensor then read forward current
%   with the opposite sign, so the motor lead through the sensor had been
%   re-threaded). With its own line, round 1 gives a torque constant of
%   0.0454 N m/A from the stall set against a back-EMF constant of 0.0452
%   V s/rad from the no-load set; with the 21 Nov line it gives 0.0467.
%   The reference in both calibrations is the current shown by a bench
%   supply in constant-current mode (output shorted through the sensor,
%   3 V setting, current limit adjusted).
%
%   cal.adc0, cal.perA   the line
%   cal.toA(adc)         counts to amps with that line
%   cal.round            1 or 2
%   cal.history          table: from (datetime), adc0, perA, source - the
%                        conversion the Simulink model had from that time on
%   cal.reconvert(I, t)  current logged in amps by the model at time t
%                        (datetime of the recording) -> amps with cal's line
%
%   The 0 A level is not stable (2134.7 to 2138.6 counts during the 19 Nov
%   calibration, 2139.9 on 21 Nov, 2131 in the no-load night of 18 Nov), so
%   analyses subtract a zero measured in the same recording; the slope is
%   what this calibration fixes.

round2From = datetime(2026, 11, 21, 1, 3, 0);
if nargin < 1 || isempty(when)
    isRound2 = true;
else
    if ~isdatetime(when), when = datetime(when, 'ConvertFrom', 'datenum'); end
    isRound2 = when >= round2From;
end
if isRound2
    cal.adc0 = 2140.5772; cal.perA = 68.1512; cal.round = 2;
else
    cal.adc0 = 2137.5638; cal.perA = 66.3185; cal.round = 1;
end
cal.toA = @(adc) (double(adc) - cal.adc0) / cal.perA;

from   = [datetime(2000, 1, 1); datetime(2026, 11, 19, 21, 30, 0); datetime(2026, 11, 19, 21, 47, 0); round2From];
adc0   = [2127.8883; 2136.8409; 2137.5638; 2140.5772];
perA   = [(2480.4821 - 2127.8883) / 5; 66.1781; 66.3185; 68.1512];
source = ["two-point: 0 A and assumed 5 A stall"; "bench supply, set 1 only"; "bench supply, average of sets 1 and 2"; "bench supply, 21 Nov, 0 to 6 A"];
cal.history = table(from, adc0, perA, source);
cal.reconvert = @(I, t) reconvert(cal, I, t);
cal.toCounts  = @(I, t) toCounts(cal, I, t);
end

function adc = toCounts(cal, I, t)
% Back to ADC counts with the conversion the model had at time t.
k = find(cal.history.from <= t, 1, 'last');
adc = cal.history.adc0(k) + cal.history.perA(k) * I;
end

function I = reconvert(cal, I, t)
I = cal.toA(toCounts(cal, I, t));
end

function r = read_noload_run(file)
%READ_NOLOAD_RUN  One Mode 2 recording as plain vectors.
%
%   r = read_noload_run(file) loads the Dataset "data" from a .mat file
%   exported from the Simulation Data Inspector and returns a struct with
%   column vectors (one sample per millisecond):
%
%   t         time (s)
%   speed     Motor Angular Velocity (rad/s)
%   adc       current sensor reading, raw ADC counts (PA1)
%   rawA      current from adc with the ammeter calibration, current_calibration (A)
%   modelA    current as the model converted it when recording (A)
%   current   rawA with the idle reading of this run subtracted (A)
%   duty      scheduled duty (%)
%   pwmEcho   PWM Range echoed by the board (counts, 65535 = 100 %)
%   steady    true inside the settled window of each duty step
%   stepId    step number (0 idle, 99 finished)
%
%   and the scalars freqHz, ampPerCount, adcZeroModel, idleADC, zeroA,
%   plus stepIds and duties (one entry per duty step).
%
%   It returns [] if the file is not a single Mode 2 run.
%
%   Current zero: the conversion has a fixed ADC offset, which leaves
%   a few hundredths of an amp at standstill. zeroA is the mean of rawA
%   between 0.5 and 1.9 s, while the motor is still off.

s = load(file, 'data');
ds = s.data;
names = cell(1, ds.numElements);
for i = 1:ds.numElements, names{i} = ds.getElement(i).Name; end
need = {'Motor Angular Velocity', 'Current (A)', 'Current (PA1)', 'Duty (%)', ...
    'is_steady', 'step_id', 'Scheduled Freq (Hz)', 'PWM Range (echo)'};
if ~all(ismember(need, names)) || nnz(strcmp(names, 'Motor Angular Velocity')) ~= 1
    r = [];
    return
end
get = @(n) double(ds.getElement(find(strcmp(names, n), 1)).Values.Data);

r.file    = file;
r.t       = ds.getElement(find(strcmp(names, 'Motor Angular Velocity'), 1)).Values.Time;
r.speed   = get('Motor Angular Velocity');
r.adc     = get('Current (PA1)');
r.rawA    = get('Current (A)');
r.duty    = get('Duty (%)');
r.pwmEcho = get('PWM Range (echo)');
r.steady  = get('is_steady') > 0;
r.stepId  = get('step_id');
freq      = get('Scheduled Freq (Hz)');
r.freqHz  = mode(freq(freq > 0));

% Conversion used by the model at recording time, kept for reference: amps = modelAmpPerCount * (ADC - modelAdcZero).
valid = r.adc > 100;                         % the first sample is 0 until the board answers
p = polyfit(r.adc(valid), r.rawA(valid), 1);
r.modelA        = r.rawA;
r.modelAmpPerCount = p(1);
r.modelAdcZero     = -p(2) / p(1);

% Amps from the raw count with the calibration of the round this file was recorded in
% (current_calibration picks the line by the time the file was saved).
info = dir(file);
cal = current_calibration(info(1).datenum);
r.calRound = cal.round;
r.rawA = cal.toA(r.adc);
r.ampPerCount  = 1 / cal.perA;
r.adcZeroModel = cal.adc0;

idle      = r.t > 0.5 & r.t < 1.9;           % motor off, before the sweep starts
r.idleADC = mean(r.adc(idle));
r.zeroA   = mean(r.rawA(idle));
r.current = r.rawA - r.zeroA;

r.stepIds = unique(r.stepId(r.steady & r.stepId >= 1 & r.stepId < 99))';
r.duties  = arrayfun(@(id) median(r.duty(r.steady & r.stepId == id)), r.stepIds);
end

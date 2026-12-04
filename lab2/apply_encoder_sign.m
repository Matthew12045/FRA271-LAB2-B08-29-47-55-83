function logsout = apply_encoder_sign(logsout, encoder_sign)
% APPLY_ENCODER_SIGN  Multiply the logged encoder speed ('Motor Angular Velocity') by encoder_sign.
%
%   logsout = apply_encoder_sign(logsout, -1)
%
% Used by run_stepper_labs right after each run, before the run is saved (meta.encoder_sign records
% the factor). From 27 Nov 2026 the rig reads negative speed for DIR = 0 (-60 RPM at 200 Hz, where
% 20 Nov read +60): the encoder A/B wires or a motor coil pair changed when it was rewired. A sign
% of -1 makes new runs read like the old data. Only the signed speed changes: rpm_meas, the LPF
% speed and lost_steps are computed in the model from |omega| / |shaft rev| and do not depend on it.

if encoder_sign == 1, return; end
assert(ismember(encoder_sign, [-1 1]), 'encoder_sign must be +1 or -1.');
idx = find(strcmp(logsout.getElementNames, 'Motor Angular Velocity'), 1);
assert(~isempty(idx), 'No ''Motor Angular Velocity'' signal in logsout.');
sig = logsout.getElement(idx);
ts = sig.Values;
ts.Data = cast(encoder_sign, 'like', ts.Data) * ts.Data;
sig.Values = ts;
logsout = logsout.setElement(idx, sig);
end

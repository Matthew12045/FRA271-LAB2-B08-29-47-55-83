function out = sallen_key_check(figDirIn)
%SALLEN_KEY_CHECK  Exp 5 step 3: the analogue Sallen-Key low-pass simulated in Simscape with the recorded
%speed, against the digital filter of the report.
%
%   out = sallen_key_check() runs lowpass_10Hz_sallen_key.slx (unity-gain Sallen-Key, ideal op-amp; R, C and
%   wiring are read from the model) on the raw speed of the record of report Fig 16
%   (F18_lowpass_filter_effect.png: round 2 no-load steps at 100 Hz PWM, duty step 40 % to 50 %) and compares
%   the circuit output with the digital filter of the report, butter(2, 10/500) at 1 kHz applied to the same
%   samples (as requirement_figures.m/figFilterEffect does), and with the 'Filtered speed (rad/s)' that the
%   rig model logged in the same record. It writes sallen_key_check.json and App_sallen_key_check.png to
%   ../Figures/lab21_report (or figDirIn). Its panels are (b) and (c): the report stacks it under the drawing of
%   the model (panel (a), App_sallen_key_model.png) as one figure, App_sallen_key_split.png.
%
%   Input: 'Motor Angular Velocity' in rad/s at 1 kHz, as a magnitude, abs(), as F18 draws it (the round 2
%   no-load runs turn in reverse). Sample k goes in at t = (k - 1) ms as speed_rec = [t u], the variable of the
%   model's From Workspace block (sample time 1 ms, no interpolation), so the circuit sees each sample held for
%   1 ms; there is no resampling. The model scales the speed by 0.01 V per rad/s into the circuit and the
%   output by 100 rad/s per V. The output (logged signal 'Analog circuit') is read at the same 1 kHz instants,
%   where the variable-step solver always stops, since the input block is discrete.
%
%   Runs: 'saved' uses the model's own solver settings (ode23t, RelTol 1e-3, MaxStep 1 ms) and gives the
%   reported numbers; 'tight' (RelTol 1e-9, AbsTol 1e-12, MaxStep 0.1 ms) measures the solver error. Both are
%   also compared with the exact response of the circuit to the held samples (zero-order-hold discretisation
%   of H(s) = 1 / (R1 R2 Cg Cf s^2 + Cg (R1 + R2) s + 1), Cg the capacitor to ground, Cf the feedback one).
%   The delay of the circuit behind the digital filter is the shift of the digital output (spline between
%   its 1 kHz samples) that fits the Simscape output best over the step window.
%
%   The .slx is not changed: the input, stop time, solver settings and scope setting go in through a
%   Simulink.SimulationInput, the model is closed without saving, and Simulink's cache goes to tempdir.
%   Run it in a MATLAB of its own (matlab -batch "sallen_key_check" in Scripts).

here = fileparts(mfilename('fullpath'));
if nargin < 1 || isempty(figDirIn), figDir = fullfile(here, '..', 'Figures', 'lab21_report'); else, figDir = figDirIn; end
if ~exist(figDir, 'dir'), mkdir(figDir); end
fs = 1000; fc = 10; order = 2;
st = lab_style(); P = st.P;
newFig = st.fig; st.fig = @(varargin) wholePixels(newFig(varargin{:}));

% ---------------------------------------------------------------- the record of Fig 16 (F18)
recDir  = data_session_dir('Noload_Reverse', '2026-11-21', 2);
recName = 'Noload_100Hz_steps-5to-100_1.mat';
r = loadRun(fullfile(recDir, recName));
x = abs(r.speed);                              % as F18: the magnitude of the speed (rad/s)
N = numel(x); tIn = (0:N - 1)' / fs;
assert(max(abs(diff(r.t) - 1 / fs)) < 1e-9, 'sallen_key_check:fs', 'The record is not sampled every 1 ms.');
[b, a] = butter(order, fc / (fs / 2));
yD = filter(b, a, x);                          % the designed digital filter, as in F18
yL = abs(r.speedF);                            % the rig model's Filtered speed, as F18 draws it
k0  = find(round(r.duty) == -50, 1);           % first sample at 50 % duty (step from 40 %)
seg = (k0 - 300):(k0 + 1200);                  % window of F18 (a)
win = r.steady & round(r.duty) == -50;         % window of the F18 (b) statistics

% ---------------------------------------------------------------- Simscape runs
mdl = 'lowpass_10Hz_sallen_key';
cacheDir = fullfile(tempdir, 'sallen_key_check_cache'); if ~exist(cacheDir, 'dir'), mkdir(cacheDir); end
fg = Simulink.fileGenControl('getConfig');
Simulink.fileGenControl('set', 'CacheFolder', cacheDir, 'CodeGenFolder', cacheDir);
restoreFg = onCleanup(@() Simulink.fileGenControl('setConfig', 'config', fg));
load_system(fullfile(here, [mdl '.slx']));
closeMdl = onCleanup(@() close_system(mdl, 0));
ckt = circuitFromWiring(mdl);
fw = [mdl '/Recorded speed'];
feed = struct('block', 'Recorded speed (From Workspace)', 'variable', get_param(fw, 'VariableName'), ...
    'sampleTimeS', str2double(get_param(fw, 'SampleTime')), 'interpolate', get_param(fw, 'Interpolate'), ...
    'speedToVolts', str2double(get_param([mdl '/Speed to volts'], 'Gain')), ...
    'voltsToSpeed', str2double(get_param([mdl '/Volts to speed'], 'Gain')));
assert(strcmp(feed.variable, 'speed_rec') && feed.sampleTimeS == 1 / fs && strcmp(feed.interpolate, 'off'), ...
    'sallen_key_check:feed', 'The From Workspace block is not set as expected (speed_rec, 1 ms, no interpolation).');
cs = getActiveConfigSet(mdl);
conv = [mdl '/Simulink to Simscape'];
saved = struct('solver', get_param(cs, 'Solver'), 'relTol', get_param(cs, 'RelTol'), 'absTol', get_param(cs, 'AbsTol'), ...
    'maxStep', get_param(cs, 'MaxStep'), 'converterInput', get_param(conv, 'FilteringAndDerivatives'), ...
    'converterDerivativesGiven', get_param(conv, 'UdotUserProvided'));
tight = {'RelTol', '1e-9', 'AbsTol', '1e-12', 'MaxStep', '1e-4'};
[yA, sA] = runSim(mdl, tIn, x, {});
[yT, sT] = runSim(mdl, tIn, x, tight);
assert(sA.inputErr == 0 && sT.inputErr == 0, 'sallen_key_check:input', 'The model did not get the recorded samples.');
fprintf('Dirty after the runs: %s\n', get_param(mdl, 'Dirty'));

% ---------------------------------------------------------------- the circuit worked out exactly
a2 = ckt.R1 * ckt.R2 * ckt.Cg * ckt.Cf; a1 = ckt.Cg * (ckt.R1 + ckt.R2);
yE = zohResponse(x, a2, a1, fs);
Hc = @(f) 1 ./ (1 - a2 * (2 * pi * f) .^ 2 + 1i * a1 * 2 * pi * f);
ckt.fnHz = 1 / (2 * pi * sqrt(a2)); ckt.Q = sqrt(a2) / a1;
ckt.dB50 = 20 * log10(abs(Hc(50))); ckt.dB100 = 20 * log10(abs(Hc(100))); ckt.dcDelayMs = 1000 * a1;
qd = freqz(b, a, [1e-3 50 100], fs);
dig = struct('order', order, 'fcHz', fc, 'fsHz', fs, 'b', b, 'a', a, 'dB50', 20 * log10(abs(qd(2))), ...
    'dB100', 20 * log10(abs(qd(3))), 'dcDelayMs', -angle(qd(1)) / (2 * pi * 1e-3) * 1000);

% ---------------------------------------------------------------- comparisons
W = struct('step', seg(:), 'settled', find(win), 'record', (1:N)');
names = fieldnames(W);
pp = spline(tIn, yD);
lag = fminbnd(@(tau) rmsOf(yA(seg) - ppval(pp, tIn(seg) - tau)), 0, 3e-3, optimset('TolX', 1e-7));
yDs = ppval(pp, tIn - lag); yDs(tIn < lag) = 0;   % digital output delayed by the lag (at rest before t = 0)
for i = 1:numel(names)
    k = W.(names{i});
    res.simscapeVsDigital.(names{i})        = diffStats(yA, yD, k, tIn);
    res.simscapeVsDigitalDelayed.(names{i}) = diffStats(yA, yDs, k, tIn);
    res.simscapeTightVsDigital.(names{i})   = diffStats(yT, yD, k, tIn);
    res.simscapeVsExact.(names{i})          = diffStats(yA, yE, k, tIn);
    res.simscapeTightVsExact.(names{i})     = diffStats(yT, yE, k, tIn);
    res.modelDigitalBlockVsDesign.(names{i}) = diffStats(sA.digital, yD, k, tIn);
end
for w = {'step', 'settled'}     % the logged Filtered speed: only away from zero speed, where abs() of it is the same filter
    k = W.(w{1});
    res.simscapeVsLogged.(w{1}) = diffStats(yA, yL, k, tIn);
    res.loggedVsDigital.(w{1})  = diffStats(yL, yD, k, tIn);
end
res.lagMs = 1000 * lag;
% Expected: half the 1 ms hold, plus the slow-signal delay of the circuit (fn = 9.96 Hz) over that of the digital filter.
res.lagExpectedMs = 1000 / (2 * fs) + ckt.dcDelayMs - dig.dcDelayMs;

% ---------------------------------------------------------------- figure
d = res.simscapeVsDigital; dl = res.simscapeVsDigitalDelayed;
fig = st.fig('App_sallen_key_check', 17, 11);
tl = tiledlayout(fig, 2, 1, 'TileSpacing', 'compact', 'Padding', 'compact');
t = (seg - k0)' / fs;
ax = nexttile(tl); st.axes(ax);
xline(ax, 0, ':', 'Color', P.ink2, 'LineWidth', 1);
h0 = st.curve(ax, t, x(seg), P.muted, 0.6);
h1 = st.curve(ax, t, yD(seg), P.blue, 1.6);
h2 = st.curve(ax, t, yA(seg), P.orange, 1.1, '--');
xlim(ax, [t(1) t(end)]); xlabel(ax, 'Time from the duty step (s)'); ylabel(ax, 'Speed (rad/s)');
st.title(ax, '(b) Duty step 40 % to 50 % at 100 Hz PWM: the raw speed through both filters', ...
    sprintf('Simscape against digital: RMS %.2f rad/s, max %.2f rad/s here; settled at 50 %%: RMS %.2f, max %.2f rad/s', ...
    d.step.rms, d.step.max, d.settled.rms, d.settled.max));
ax = nexttile(tl); st.axes(ax);
yline(ax, 0, '-', 'Color', P.axis, 'LineWidth', 0.6);
xline(ax, 0, ':', 'Color', P.ink2, 'LineWidth', 1);
h3 = st.curve(ax, t, yA(seg) - yD(seg), P.violet, 1.1);
h4 = st.curve(ax, t, yA(seg) - yDs(seg), P.green, 1.1);
xlim(ax, [t(1) t(end)]); xlabel(ax, 'Time from the duty step (s)'); ylabel(ax, 'Difference (rad/s)');
st.title(ax, '(c) Simscape minus digital filter', ...
    sprintf('The circuit lags by %.2f ms (half the 1 ms hold, and f_n = %.2f Hz); with the lag removed RMS %.3f, max %.2f rad/s', ...
    res.lagMs, ckt.fnHz, dl.step.rms, dl.step.max));
st.legendBelow(tl, ax, [h0 h1 h2 h3 h4], {'Raw speed', sprintf('Digital filter, order %d Butterworth %g Hz', order, fc), ...
    'Simscape Sallen-Key circuit', 'Simscape minus digital', sprintf('Simscape minus digital delayed %.2f ms', res.lagMs)}, '', 3);
pngFile = st.save(fig, figDir, 'App_sallen_key_check');

% ---------------------------------------------------------------- JSON
kw = find(win);
out.record = struct('file', recName, 'folder', 'Data/Round2/2026-11-21_Noload_Reverse', 'signal', 'Motor Angular Velocity', ...
    'units', 'rad/s', 'sign', 'abs(), as F18 (reverse run)', 'samplesAboveZero', nnz(r.speed > 0), 'fsHz', fs, ...
    'samples', N, 'durationS', tIn(end), 'figure', 'report Fig 16, F18_lowpass_filter_effect.png');
out.windows.step = struct('what', 'F18 (a): 0.3 s before to 1.2 s after the first sample at 50 % duty', ...
    'firstSample', seg(1), 'lastSample', seg(end), 'fromS', tIn(seg(1)), 'toS', tIn(seg(end)), 'stepAtS', tIn(k0), 'samples', numel(seg));
out.windows.settled = struct('what', 'F18 (b) statistics: the is_steady samples at 50 % duty', ...
    'firstSample', kw(1), 'lastSample', kw(end), 'fromS', tIn(kw(1)), 'toS', tIn(kw(end)), 'samples', numel(kw));
kc = find(diff(round(r.duty)) ~= 0, 1, 'last') + 1;           % the last duty change of the run
out.windows.record = struct('what', 'the whole run; both filters start from rest at t = 0', 'samples', N, ...
    'lastDutyChangeS', tIn(kc), 'lastDutyFromPct', round(r.duty(kc - 1)), 'lastDutyToPct', round(r.duty(kc)));
out.circuit = ckt;
out.digital = dig;
out.model = struct('file', [mdl '.slx'], 'feed', feed, 'output', 'logged signal "Analog circuit" (Vout x 100 rad/s per V)', ...
    'savedSolver', saved, 'savedRun', rmfield(sA, 'digital'), ...
    'tightSolver', struct('relTol', tight{2}, 'absTol', tight{4}, 'maxStep', tight{6}), 'tightRun', rmfield(sT, 'digital'));
out.results = res;
out.method = ['Raw speed of the record, abs() as in F18, rad/s, 1 kHz: sample k set at t = (k - 1) ms as speed_rec = [t u] ' ...
    '(model workspace, this run only) for the model''s From Workspace block (1 ms, no interpolation), so each sample is held ' ...
    'for 1 ms; no resampling. The Simscape output was read at the same 1 kHz instants and compared with filter(b, a, u), ' ...
    'butter(2, 10/500), on the same samples; RMS and maximum of the difference in rad/s over the F18 windows. Reported ' ...
    'numbers: the model''s own solver settings. Delay: the shift of the digital output (spline, 0 to 3 ms) that gives the ' ...
    'smallest RMS over the step window. Solver check: tight-tolerance run and the exact zero-order-hold response of the ' ...
    'circuit (R, C and wiring read from the model).'];
out.captionTh = sprintf(['เมื่อป้อนความเร็วดิบช่วงเปลี่ยน Duty จาก 40%% เป็น 50%% ที่ PWM 100 Hz (−0.3 ถึง 1.2 s) ' ...
    'ผลจาก Simscape ต่างจากตัวกรองดิจิทัล RMS %.2f rad/s สูงสุด %.2f rad/s โดยช้ากว่าประมาณ %.1f ms ' ...
    '(0.5 ms มาจากการคงค่าแต่ละตัวอย่างไว้ 1 ms)'], d.step.rms, d.step.max, res.lagMs);
out.png = 'App_sallen_key_check.png';
out.generated = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
jsonFile = fullfile(figDir, 'sallen_key_check.json');
fid = fopen(jsonFile, 'w', 'n', 'UTF-8'); fwrite(fid, jsonencode(out, 'PrettyPrint', true), 'char'); fclose(fid);

fprintf('Record %s: %d samples, %.1f s; Simscape runs %.1f s (saved) and %.1f s (tight)\n', recName, N, tIn(end), sA.seconds, sT.seconds);
fprintf('Circuit from the wiring: R1 = %g, R2 = %g ohm, Cg = %g, Cf = %g F; fn = %.3f Hz, Q = %.4f, delay %.3f ms (digital %.3f ms)\n', ...
    ckt.R1, ckt.R2, ckt.Cg, ckt.Cf, ckt.fnHz, ckt.Q, ckt.dcDelayMs, dig.dcDelayMs);
for i = 1:numel(names)
    n = names{i};
    fprintf(['%-8s Simscape-digital RMS %.4f max %.4f at %.3f s | delayed RMS %.4f max %.4f | tight-digital RMS %.4f max %.4f | ' ...
        'saved-exact RMS %.4f max %.4f | tight-exact RMS %.2g\n'], ...
        n, d.(n).rms, d.(n).max, d.(n).maxAtS, dl.(n).rms, dl.(n).max, res.simscapeTightVsDigital.(n).rms, res.simscapeTightVsDigital.(n).max, ...
        res.simscapeVsExact.(n).rms, res.simscapeVsExact.(n).max, res.simscapeTightVsExact.(n).rms);
    if isfield(res.simscapeVsLogged, n)
        fprintf('         Simscape-logged RMS %.4f max %.4f | logged-digital RMS %.4f max %.4f\n', ...
            res.simscapeVsLogged.(n).rms, res.simscapeVsLogged.(n).max, res.loggedVsDigital.(n).rms, res.loggedVsDigital.(n).max);
    end
end
fprintf('Last duty change %d %% to %d %% at %.3f s\n', out.windows.record.lastDutyFromPct, out.windows.record.lastDutyToPct, out.windows.record.lastDutyChangeS);
fprintf('Lag %.3f ms (expected %.3f ms)\n%s\n%s\n%s\n', res.lagMs, res.lagExpectedMs, out.captionTh, jsonFile, pngFile);
end

% ====================================================================== helpers

function r = loadRun(file)
% The signals of one recording that the check needs (names as in requirement_figures.m/loadRun).
d = load(file).data;
sig = @(name) double(squeeze(d.get(name).Values.Data));
r.t = d.get('Motor Angular Velocity').Values.Time;
r.speed = sig('Motor Angular Velocity');
r.speedF = sig('Filtered speed (rad/s)');
r.duty = sig('Duty (%)'); r.steady = sig('is_steady') > 0;
end

function [y, s] = runSim(mdl, t, u, extra)
% One Simscape run on the samples u at the times t; the analogue output at the times t.
si = Simulink.SimulationInput(mdl);
si = si.setVariable('speed_rec', [t u], 'Workspace', mdl);
si = si.setModelParameter('StopTime', sprintf('%.3f', t(end)));
if ~isempty(extra), si = si.setModelParameter(extra{:}); end
si = si.setBlockParameter([mdl '/Speed: raw and filtered'], 'OpenAtSimulationStart', 'off');
tic; so = sim(si); s.seconds = toc;
logs = so.logsout;
A = logs.get('Analog circuit').Values;
[tA, iu] = unique(A.Time, 'last'); yA = double(squeeze(A.Data)); yA = yA(iu);
[hit, ia] = ismember(round(t * 1e6), round(tA * 1e6));
assert(all(hit), 'sallen_key_check:times', 'The solver did not stop at every input sample.');
y = yA(ia);
Rw = logs.get('Raw speed').Values; [tr, ir] = unique(Rw.Time, 'last'); xr = double(squeeze(Rw.Data)); xr = xr(ir);
[~, ir] = ismember(round(t * 1e6), round(tr * 1e6)); s.inputErr = max(abs(xr(ir) - u));
Dg = logs.get('Digital filter').Values; [tb, ib] = unique(Dg.Time, 'last'); yb = double(squeeze(Dg.Data)); yb = yb(ib);
[~, ib] = ismember(round(t * 1e6), round(tb * 1e6)); s.digital = yb(ib);
s.solverPoints = numel(A.Time);
end

function y = zohResponse(x, a2, a1, fs)
% Exact response of 1 / (a2 s^2 + a1 s + 1) to the samples x, each held for 1 / fs, at the sample instants.
Ac = [0 1; -1 / a2 -a1 / a2]; Bc = [0; 1 / a2];
M = expm([Ac Bc; zeros(1, 3)] / fs); Ad = M(1:2, 1:2); Bd = M(1:2, 3);
z = zeros(2, 1); y = zeros(numel(x), 1);
for k = 1:numel(x), y(k) = z(1); z = Ad * z + Bd * x(k); end
end

function v = rmsOf(e)
v = sqrt(mean(e .^ 2));
end

function s = diffStats(u, v, k, t)
% RMS and largest absolute difference of u - v over the samples k (rad/s), and the time of the largest.
e = u(k) - v(k); [m, i] = max(abs(e));
s = struct('rms', rmsOf(e), 'max', m, 'maxAtS', t(k(i)));
end

function c = circuitFromWiring(mdl)
% R and C of the Sallen-Key in SI units, placed by the model's wiring: R1 from the source, R2 to the op-amp
% input, Cg from that input to ground, Cf from the R1-R2 node to the op-amp output, the output tied to the
% other op-amp input (unity gain).
L = find_system(mdl, 'FindAll', 'on', 'Type', 'line');
E = zeros(0, 2);
for i = 1:numel(L)
    m = [col(get_param(L(i), 'SrcPortHandle')); col(get_param(L(i), 'DstPortHandle')); ...
         col(get_param(L(i), 'LineParent')); col(get_param(L(i), 'LineChildren'))];
    m = m(m > 0);
    E = [E; repmat(L(i), numel(m), 1) m]; %#ok<AGROW>
end
B = find_system(mdl, 'SearchDepth', 1, 'Type', 'block');      % each physical port with the line on it
for i = 1:numel(B)
    ph = physPorts(B{i});
    for j = 1:numel(ph)
        ln = get_param(ph(j), 'Line');
        if ln > 0, E = [E; ph(j) ln]; end %#ok<AGROW>
    end
end
nodes = unique(E(:)); par = 1:numel(nodes);
[~, E2] = ismember(E, nodes);
for k = 1:size(E2, 1)
    p = rootOf(par, E2(k, 1)); q = rootOf(par, E2(k, 2)); par(p) = q;
end
netOf = @(h) rootOf(par, onlyOne(find(nodes == h)));
lib = 'fl_lib/Electrical/';
find1 = @(ref) find_system(mdl, 'SearchDepth', 1, 'ReferenceBlock', [lib ref]);
terms = @(b) cellfun(@(p) netOf(p), num2cell(physPorts(b)));
gnd = unique(cell2mat(cellfun(@(b) terms(b), find1('Electrical Elements/Electrical Reference'), 'UniformOutput', false)));
Rb = find1('Electrical Elements/Resistor'); Cb = find1('Electrical Elements/Capacitor');
Ob = find1('Electrical Elements/Op-Amp'); Vb = find1('Electrical Sources/Controlled Voltage Source');
assert(numel(Rb) == 2 && numel(Cb) == 2 && numel(Ob) == 1 && numel(Vb) == 1, 'sallen_key_check:blocks', 'Unexpected circuit blocks.');
vNets = terms(Vb{1}); vPlus = setdiff(vNets, gnd);
rT = cellfun(terms, Rb, 'UniformOutput', false); cT = cellfun(terms, Cb, 'UniformOutput', false); oT = terms(Ob{1});
i1 = find(cellfun(@(n) any(ismember(n, vPlus)), rT)); assert(isscalar(i1), 'sallen_key_check:wiring', 'R1 not found.');
i2 = 3 - i1; nodeA = setdiff(rT{i1}, vPlus); nodeB = setdiff(rT{i2}, nodeA);
ig = find(cellfun(@(n) any(ismember(n, gnd)), cT)); assert(isscalar(ig), 'sallen_key_check:wiring', 'No capacitor to ground.');
iF = 3 - ig; outNet = setdiff(cT{iF}, nodeA);
ok = isscalar(nodeA) && isscalar(nodeB) && isequal(sort(setdiff(cT{ig}, gnd)), nodeB) && isscalar(outNet) ...
    && any(oT == nodeB) && nnz(oT == outNet) == 2;
assert(ok, 'sallen_key_check:wiring', 'The model is not wired as a unity-gain Sallen-Key low-pass.');
val = @(b, p) str2double(get_param(b, p)) * unitScale(get_param(b, [p '_unit']));
c.R1 = val(Rb{i1}, 'R'); c.R2 = val(Rb{i2}, 'R'); c.Cg = val(Cb{ig}, 'c'); c.Cf = val(Cb{iF}, 'c');
nm = @(b) strtrim(regexprep(get_param(b, 'Name'), '\s+', ' '));
c.blocks = struct('R1', nm(Rb{i1}), 'R2', nm(Rb{i2}), 'Cg', nm(Cb{ig}), 'Cf', nm(Cb{iF}));
c.wiring = 'R1 from the source to node A, R2 from A to the op-amp + input, Cg from + to ground, Cf from A to the op-amp output, output tied to the - input';
assert(all(isfinite([c.R1 c.R2 c.Cg c.Cf])), 'sallen_key_check:values', 'R or C is not a number.');
end

function h = physPorts(b)
ph = get_param(b, 'PortHandles'); h = [col(ph.LConn); col(ph.RConn)];
end

function v = col(v)
v = v(:);
end

function k = onlyOne(k)
assert(isscalar(k), 'sallen_key_check:wiring', 'A port of the circuit is not connected.');
end

function p = rootOf(par, p)
while par(p) ~= p, p = par(p); end
end

function k = unitScale(u)
switch u
    case 'Ohm', k = 1; case 'kOhm', k = 1e3; case 'MOhm', k = 1e6;
    case 'F', k = 1; case 'uF', k = 1e-6; case 'nF', k = 1e-9; case 'pF', k = 1e-12;
    otherwise, error('sallen_key_check:unit', 'Unknown unit %s', u);
end
end

function fig = wholePixels(fig)
% Window edges on whole screen pixels, as requirement_figures.m does, so the PNG size is fixed.
u = fig.Units; fig.Units = 'pixels';
p = fig.Position; e = round([p(1:2) p(1:2) + p(3:4)]);
fig.Position = [e(1:2) e(3:4) - e(1:2)];
fig.Units = u;
end

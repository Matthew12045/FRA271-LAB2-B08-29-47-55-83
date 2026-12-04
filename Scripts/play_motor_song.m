function plan = play_motor_song(song, opts)
%PLAY_MOTOR_SONG  Play a tune on the DC motor, using its coil as a speaker.
%
%   play_motor_song("C4 4, C4 4, G4 4, G4 4, A4 4, A4 4, G4 2") plays the
%   notes by setting the PWM frequency to each note's pitch while
%   MotorXploer_dcmotorlab runs at a low, constant duty. Each note is a
%   name and a length, separated by commas:
%     name    C4, F#3, Bb5 ... (A4 = 440 Hz), or R for a rest
%     length  4 = quarter, 8 = eighth, 2 = half ...; a dot adds half
%             ("4." is a dotted quarter); or a time such as 250ms or 0.4s.
%             Leave it out for a quarter note.
%
%   play_motor_song("tune.mid") plays the melody of a MIDI file. The
%   melody is the busiest part with the highest notes (drums are skipped).
%   Chords are reduced to their top note.
%
%   Options (name-value):
%     BPM        quarter notes per minute (note strings: default 120; MIDI
%                files: default is the file's own tempo)
%     Duty       duty while a note sounds, in % (default 15, at most 50;
%                above ~20 % the shaft will spin unless Alternate is true)
%     Alternate  true: alternate +/- duty on each note to limit net shaft
%                spin at higher duties (default false)
%     Gap        silence at the end of each note, in s, so repeated notes
%                stay separate (default 0.03, never more than a quarter of
%                the note)
%     Track      MIDI track number to play instead of the automatic choice
%     Transpose  semitones up (+) or down (-) (default 0)
%     Lead       seconds from the start of the run to the first note
%                (default 2.5). Notes are timed by the wall clock. If MATLAB
%                stalls (for example when follow_in_inspector reopens the
%                Data Inspector for a new run, about 0.4 s), the model
%                stops stepping and notes due in that time are late or
%                skipped; the default lead lets that happen before the tune.
%     DryRun     true: only read the song and return its plan, without
%                touching the model
%
%   plan = play_motor_song(song, 'DryRun', true) returns a table with one
%   row per note (start and length in s, MIDI note number, frequency).
%
%   It uses Exp Mode 0 (manual): the "PWM Range" block sets the duty and
%   "Motor Frequency" the pitch, both changed with set_param during the
%   run, from a listener that runs after every 1 ms model step. It runs in
%   the background, so MATLAB stays usable. At the end it stops
%   the model and puts Exp Mode, Motor Frequency, PWM Range and StopTime
%   back as they were. The timing of every change is left in the base
%   workspace as motor_song_result.
%   To cancel:  stop(timerfind('Tag','motor_song'))

arguments
    song {mustBeTextScalar}
    opts.BPM = []
    opts.Duty (1,1) double = 15
    opts.Alternate (1,1) logical = false
    opts.Gap (1,1) double {mustBeNonnegative} = 0.03
    opts.Track = []
    opts.Transpose (1,1) double = 0
    opts.Lead (1,1) double {mustBeNonnegative} = 2.5
    opts.DryRun (1,1) logical = false
end

song = char(song);
mdl  = 'MotorXploer_dcmotorlab';
assert(opts.Duty > 0 && opts.Duty <= 50, 'Duty must be above 0 and at most 50 %%.');

if endsWith(lower(song), {'.mid', '.midi'})
    assert(isfile(song), 'File not found: %s', song);
    [notes, info] = readMidiMelody(song, opts.Track, opts.BPM);
else
    bpm = opts.BPM;
    if isempty(bpm), bpm = 120; end
    notes = parseNotes(song, bpm);
    info  = sprintf('%d notes at %g BPM', numel(notes.midi), bpm);
end
assert(~isempty(notes.midi), 'The song has no notes.');

freq = 440 * 2 .^ ((notes.midi + opts.Transpose - 69) / 12);
assert(all(freq <= 20000), 'The highest note is above 20 kHz, the board''s limit.');
plan = table(notes.start(:), notes.dur(:), notes.midi(:) + opts.Transpose, freq(:), ...
    'VariableNames', {'Start_s', 'Length_s', 'MidiNote', 'Freq_Hz'});
if opts.DryRun
    fprintf('Motor song (dry run): %s, %.1f s.\n', info, max(notes.start + notes.dur));
    return
end
if nargout == 0, clear plan, end
assert(bdIsLoaded(mdl), 'Open %s first.', mdl);
assert(strcmp(get_param(mdl, 'SimulationStatus'), 'stopped'), 'The model is already running.');
assert(isempty(timerfind('Tag', 'bipolar_sweep')), 'The bipolar sweep is still in progress.');
assert(isempty(timerfind('Tag', 'motor_song')), 'A song is already playing.');

% One row per change: [time from first note (s), frequency (Hz), PWM count]
pwmOn  = round(opts.Duty / 100 * 65535);
nN     = numel(freq);
gap    = min(opts.Gap, notes.dur / 4);
pwmVec = repmat(pwmOn, nN, 1);
if opts.Alternate, pwmVec(2:2:end) = -pwmOn; end
events = [notes.start(:), freq(:), pwmVec;
          notes.start(:) + notes.dur(:) - gap(:), freq(:), zeros(nN, 1)];
[~, ord] = sortrows([events(:, 1), events(:, 3) ~= 0]);  % at the same instant, note-off (0) goes first
events = events(ord, :);
songLen = max(notes.start + notes.dur);

S.mdl     = mdl;
S.events  = events;
S.next    = 1;
S.lead    = opts.Lead;
S.t0      = NaN;                        % wall-clock time (toc of S.wall) of the first note
S.curFreq = NaN;
S.curPwm  = NaN;
S.log     = nan(size(events, 1), 4);    % [planned t, wall-clock t when set, set_param time, model time]
S.state   = 'playing';
S.message = '';
S.wall    = tic;
S.info    = info;
S.listener = [];
S.restore = {get_param([mdl '/Exp Mode'], 'Value'), get_param([mdl '/Motor Frequency'], 'Value'), ...
             get_param([mdl '/PWM Range'], 'Value'), get_param(mdl, 'StopTime')};

set_param([mdl '/Exp Mode'], 'Value', '0');
set_param([mdl '/PWM Range'], 'Value', '0');
set_param([mdl '/Motor Frequency'], 'Value', num2str(events(1, 2)));
set_param(mdl, 'StopTime', 'inf');      % the player stops the model after the last note
set_param(mdl, 'SimulationCommand', 'start');

fprintf('Motor song: %s, %.1f s, %g %% duty, %.0f to %.0f Hz.\n', info, songLen, opts.Duty, min(freq), max(freq));
t = timer('Tag', 'motor_song', 'ExecutionMode', 'fixedSpacing', 'Period', 0.1, 'BusyMode', 'drop', ...
    'TimerFcn', @tick, 'StopFcn', @finish, 'UserData', S);
start(t);
end

function tick(t, ~)
% Watchdog. A MATLAB timer only gets a turn about every 0.25 s while the
% model runs, which is too coarse for notes, so the notes themselves are
% set from a listener that Simulink calls after every model step (onStep).
S = t.UserData;
try
    status = get_param(S.mdl, 'SimulationStatus');
    if strcmp(status, 'running') && isempty(S.listener)
        S.listener = add_exec_event_listener([S.mdl '/Exp Clock'], 'PostOutputs', @(blk, ~) onStep(blk, t));
    elseif strcmp(status, 'stopped') && toc(S.wall) > 5 && strcmp(S.state, 'playing')
        S.state   = 'aborted';
        S.message = sprintf('the model stopped after %d of %d changes', S.next - 1, size(S.events, 1));
    end
catch err
    S.state   = 'aborted';
    S.message = ['error: ' err.message];
end
t.UserData = S;
if ~strcmp(S.state, 'playing'), stop(t); end
end

function onStep(blk, t)
% Runs after every 1 ms model step: applies the changes that are due.
S = t.UserData;
if ~strcmp(S.state, 'playing'), return, end
% Notes are timed by the wall clock, not by model time: the board hears
% them in real time, while model time can run ahead or behind (see Lead).
if isnan(S.t0)
    S.t0 = toc(S.wall) + S.lead;
    t.UserData = S;
    return
end
tm  = blk.CurrentTime;
ts  = toc(S.wall) - S.t0;
due = find(S.events(S.next:end, 1) <= ts + 1e-9, 1, 'last');
if isempty(due), return, end
try
    last = S.next + due - 1;               % if steps were missed, jump to the newest change
    f = S.events(last, 2);
    p = S.events(last, 3);
    c = tic;
    if f ~= S.curFreq, set_param([S.mdl '/Motor Frequency'], 'Value', num2str(f)); S.curFreq = f; end
    if p ~= S.curPwm,  set_param([S.mdl '/PWM Range'], 'Value', num2str(p));       S.curPwm  = p; end
    S.log(S.next:last, :) = [S.events(S.next:last, 1), repmat([ts toc(c) tm], last - S.next + 1, 1)];
    S.next = last + 1;
    if S.next > size(S.events, 1)
        S.state   = 'finished';
        S.message = 'finished';
    end
catch err
    S.state   = 'aborted';
    S.message = ['error: ' err.message];
end
t.UserData = S;
end

function finish(t, ~)
S = t.UserData;
if strcmp(S.state, 'playing')
    S.state   = 'cancelled';
    S.message = sprintf('cancelled after %d of %d changes', S.next - 1, size(S.events, 1));
end
try
    delete(S.listener);
    set_param([S.mdl '/PWM Range'], 'Value', '0');
    if ~strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped')
        set_param(S.mdl, 'SimulationCommand', 'stop');
    end
    c = tic;
    while ~strcmp(get_param(S.mdl, 'SimulationStatus'), 'stopped') && toc(c) < 10
        pause(0.1);
    end
    set_param([S.mdl '/Exp Mode'], 'Value', S.restore{1});
    set_param([S.mdl '/Motor Frequency'], 'Value', S.restore{2});
    set_param([S.mdl '/PWM Range'], 'Value', S.restore{3});
    set_param(S.mdl, 'StopTime', S.restore{4});
catch err
    S.message = [S.message '; could not restore the model settings: ' err.message];
end
late = S.log(:, 2) - S.log(:, 1);
if any(~isnan(late))
    fprintf('Motor song: %s. Changes came a median %.1f ms late (95 %% within %.0f ms, worst %.0f ms).\n', ...
        S.message, 1000 * median(late, 'omitnan'), 1000 * prctile(late, 95), 1000 * max(late));
else
    fprintf('Motor song: %s.\n', S.message);
end
assignin('base', 'motor_song_result', S);
delete(t);
end

function notes = parseNotes(txt, bpm)
% "D4 8, R 4, F#4 4., C5 250ms" -> start (s), dur (s), midi number per note
tok = strtrim(split(string(txt), {',', ';', newline}));
tok(tok == "") = [];
pc  = containers.Map({'C', 'D', 'E', 'F', 'G', 'A', 'B'}, {0, 2, 4, 5, 7, 9, 11});
beat = 60 / bpm;
t = 0;
notes = struct('start', [], 'dur', [], 'midi', []);
for i = 1:numel(tok)
    parts = split(tok(i));
    name  = char(parts(1));
    len   = "4";
    if numel(parts) >= 2, len = parts(2); end
    lenStr = char(len);
    ms = regexp(lenStr, '^(\d*\.?\d+)(ms|s)$', 'tokens', 'once');
    nv = regexp(lenStr, '^(\d*\.?\d+?)(\.*)$', 'tokens', 'once');
    if ~isempty(ms)
        dur = str2double(ms{1}) / (1 + 999 * strcmp(ms{2}, 'ms'));
    elseif ~isempty(nv)
        dur = 4 / str2double(nv{1}) * beat * (2 - 0.5 ^ numel(nv{2}));
    else
        error('Note %d ("%s"): cannot read the length "%s".', i, tok(i), lenStr);
    end
    assert(dur > 0 && isfinite(dur), 'Note %d ("%s") has no length.', i, tok(i));
    if ~any(strcmpi(name, {'R', '-'}))
        m = regexp(name, '^([A-Ga-g])([#b]?)(-?\d)$', 'tokens', 'once');
        assert(~isempty(m), 'Note %d ("%s"): "%s" is not a note name such as C4, F#3 or Bb5.', i, tok(i), name);
        acc = strcmp(m{2}, '#') - strcmp(m{2}, 'b');
        notes.start(end+1) = t;
        notes.dur(end+1)   = dur;
        notes.midi(end+1)  = 12 * (str2double(m{3}) + 1) + pc(upper(m{1})) + acc;
    end
    t = t + dur;
end
end

function [notes, info] = readMidiMelody(file, track, bpm)
% Reads a Standard MIDI File and returns its melody as a single line of notes.
fid = fopen(file, 'r');
b = fread(fid, inf, 'uint8=>double')';
fclose(fid);
be = @(x) sum(x .* 256 .^ (numel(x)-1:-1:0));
assert(numel(b) > 14 && strcmp(char(b(1:4)), 'MThd'), '%s is not a MIDI file.', file);
div = be(b(13:14));
assert(div < 32768, 'MIDI files timed in SMPTE frames are not supported.');

tempo = [0 500000];                     % [tick, microseconds per quarter]; 120 BPM until told otherwise
N  = zeros(0, 5);                       % [track channel pitch onTick offTick]
p  = 9 + be(b(5:8));
tr = 0;
while p + 7 <= numel(b)
    id  = char(b(p:p+3));
    q   = p + 8;
    e   = min(numel(b), q + be(b(p+4:p+7)) - 1);
    p   = e + 1;
    if ~strcmp(id, 'MTrk'), continue, end
    tr = tr + 1;
    tick = 0; rs = 0;
    onTick = nan(16, 128);
    while q <= e
        [dt, q] = vlq(b, q);
        tick = tick + dt;
        st = b(q);
        if st >= 128
            q = q + 1;
            if st < 240, rs = st; end
        else
            st = rs;                    % running status: this byte is data
        end
        if st == 255                    % meta event
            typ = b(q);
            [L, q] = vlq(b, q + 1);
            if typ == 81 && L == 3, tempo(end+1, :) = [tick, be(b(q:q+2))]; end %#ok<AGROW>
            q = q + L;
            if typ == 47, break, end    % end of track
        elseif st == 240 || st == 247   % system exclusive
            [L, q] = vlq(b, q);
            q = q + L;
        else
            hi = bitshift(st, -4);
            ch = bitand(st, 15) + 1;
            if hi == 12 || hi == 13, q = q + 1; continue, end
            key = b(q) + 1; vel = b(q + 1);
            q = q + 2;
            if hi == 9 || hi == 8
                if ~isnan(onTick(ch, key))
                    N(end+1, :) = [tr ch key-1 onTick(ch, key) tick]; %#ok<AGROW>
                    onTick(ch, key) = NaN;
                end
                if hi == 9 && vel > 0, onTick(ch, key) = tick; end
            end
        end
    end
end
N(N(:, 2) == 10, :) = [];               % channel 10 is drums
assert(~isempty(N), '%s has no notes outside the drum channel.', file);

if ~isempty(track)
    keep = N(:, 1) == track;
    assert(any(keep), 'Track %d has no notes.', track);
    N = N(keep, :);
    info = sprintf('%s, track %d', file, track);
else
    [g, gt, gc] = findgroups(N(:, 1), N(:, 2));
    cnt = splitapply(@numel, N(:, 3), g);
    avg = splitapply(@mean, N(:, 3), g);
    avg(cnt < 0.25 * max(cnt)) = -inf;  % ignore parts with only a few notes
    [~, best] = max(avg);
    N = N(g == best, :);
    info = sprintf('%s, track %d channel %d', file, gt(best), gc(best));
end

% One note at a time: at the same onset keep the highest, and cut each note at the next onset.
N = sortrows(N, [4 -3]);
N = N([true; diff(N(:, 4)) > 0], :);
N(1:end-1, 5) = min(N(1:end-1, 5), N(2:end, 4));
N(N(:, 5) <= N(:, 4), :) = [];

if ~isempty(bpm), tempo = [0 60e6 / bpm]; end
tempo = sortrows(tempo, 1);
[~, last] = unique(tempo(:, 1), 'last');
tempo = tempo(last, :);
segSec = [0; cumsum(diff(tempo(:, 1)) .* tempo(1:end-1, 2) / div / 1e6)];
toSec  = @(tk) segSec(sum(tk(:) >= tempo(:, 1)', 2)) + ...
    (tk(:) - tempo(sum(tk(:) >= tempo(:, 1)', 2), 1)) .* tempo(sum(tk(:) >= tempo(:, 1)', 2), 2) / div / 1e6;
on  = toSec(N(:, 4));
off = toSec(N(:, 5));
notes.start = (on - on(1))';
notes.dur   = (off - on)';
notes.midi  = N(:, 3)';
info = sprintf('%s, %d notes', info, numel(notes.midi));
end

function [v, q] = vlq(b, q)
% MIDI variable-length number
v = 0;
while true
    x = b(q);
    q = q + 1;
    v = v * 128 + bitand(x, 127);
    if x < 128, break, end
end
end

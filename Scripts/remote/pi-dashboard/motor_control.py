"""Motor drive and song player for the dashboard: one session at a time owns the board.

Everything that can turn the motor lives here, on the Pi, so network delay cannot smear a song
or keep the motor on. The song rules are those of Scripts/play_motor_song.m (checked against
its DryRun plan in test_motor_control.py). Standard library only.

Phases:  idle -> starting -> preview (motor off) <-> armed | song | piano ; any -> stopping -> idle
The motor is forced off by: stop(), a missing heartbeat, a tripped limit, the end of a song,
the session time limit, or any error in the loop.
"""
import math, os, re, secrets, select, struct, threading, time

PWM_FULL = 65535.0
MAX_DUTY = 100.0            # % = the full PWM scale (65535 counts)
FREQ_MAX = 3.0e38           # no limit (user, 23 Nov 2026): anything the packet's float32 can carry
SLEW = 50.0                 # % duty per second while armed (a stop is immediate)
BEAT_S = 2.0                # page silent for this long -> motor off
SESSION_S = 600.0           # a preview with no motor control is released after this long
SONG_MAX_S = 360.0
MAX_NOTES = 5000
SEND_S = 0.02
ADC_0, ADC_PER_A = 2137.5772, 68.1512
TRIP_A, TRIP_A_S = 4.0, 0.3               # stall current is about 5.4 A at 100 %
SENSOR_RAW_MIN = 500.0                    # below this the analog sensor supply is gone
FRAME_AGE_S = 0.5
STALL_DUTY, STALL_OMEGA, STALL_S = 30.0, 5.0, 2.0
ECHO_S = 1.0
PIANO_MIN_S = 0.06         # a tapped key sounds at least this long


def packet(pwm=0.0, freq=20000.0):
    """PWM count, PWM frequency, stepper off (EN 1 disables it)."""
    return b"\x25" + struct.pack("<3f5h", float(pwm), float(freq), 2000.0, 0, 0, 0, 0, 1) + b"\x4e"


SAFE_PACKET = packet()

# ---------------------------------------------------------------- songs (port of play_motor_song.m)
PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_notes(txt, bpm=120.0):
    """"D4 8, R 4, F#4 4., C5 250ms" -> [(start_s, dur_s, midi)]"""
    out, t, beat = [], 0.0, 60.0 / bpm
    toks = [x.strip() for x in re.split(r"[,;\n]", txt) if x.strip()]
    for i, tok in enumerate(toks, 1):
        parts = tok.split()
        name, length = parts[0], parts[1] if len(parts) > 1 else "4"
        ms = re.fullmatch(r"(\d*\.?\d+)(ms|s)", length)
        nv = re.fullmatch(r"(\d*\.?\d+?)(\.*)", length)
        if ms:
            dur = float(ms.group(1)) / (1000.0 if ms.group(2) == "ms" else 1.0)
        elif nv and float(nv.group(1)) > 0:
            dur = 4.0 / float(nv.group(1)) * beat * (2 - 0.5 ** len(nv.group(2)))
        else:
            raise ValueError(f'Note {i} ("{tok}"): cannot read the length "{length}".')
        if not (dur > 0 and math.isfinite(dur)):
            raise ValueError(f'Note {i} ("{tok}") has no length.')
        if name.upper() not in ("R", "-"):
            m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", name)
            if not m:
                raise ValueError(f'Note {i} ("{tok}"): "{name}" is not a note name such as C4, F#3 or Bb5.')
            acc = {"#": 1, "b": -1, "": 0}[m.group(2)]
            out.append((t, dur, 12 * (int(m.group(3)) + 1) + PITCH[m.group(1).upper()] + acc))
        t += dur
    return out


def _vlq(b, q):
    v = 0
    while True:
        x = b[q]
        q += 1
        v = v * 128 + (x & 127)
        if x < 128:
            return v, q


def read_midi(b, track=None, bpm=None):
    """Melody of a Standard MIDI File as [(start_s, dur_s, midi)], one note at a time."""
    try:
        return _read_midi(b, track, bpm)
    except IndexError:
        raise ValueError("The MIDI file is cut short or damaged.") from None


def _read_midi(b, track, bpm):
    be = lambda x: int.from_bytes(x, "big")
    if len(b) <= 14 or b[:4] != b"MThd":
        raise ValueError("That is not a MIDI file.")
    div = be(b[12:14])
    if div == 0 or div >= 32768:
        raise ValueError("MIDI files timed in SMPTE frames are not supported.")
    tempo, notes, p, tr = [(0, 500000)], [], 8 + be(b[4:8]), 0
    while p + 8 <= len(b):
        cid, q = b[p:p + 4], p + 8
        e = min(len(b), q + be(b[p + 4:p + 8]))
        p = e
        if cid != b"MTrk":
            continue
        tr += 1
        tick = rs = 0
        on = {}
        while q < e:
            dt, q = _vlq(b, q)
            tick += dt
            st = b[q]
            if st >= 128:
                q += 1
                if st < 240:
                    rs = st
            else:
                st = rs
            if st == 255:
                typ = b[q]
                n, q = _vlq(b, q + 1)
                if typ == 81 and n == 3:
                    tempo.append((tick, be(b[q:q + 3])))
                q += n
                if typ == 47:
                    break
            elif st in (240, 247):
                n, q = _vlq(b, q)
                q += n
            else:
                hi, ch = st >> 4, st & 15
                if hi in (12, 13):
                    q += 1
                    continue
                if hi < 8:
                    raise ValueError("The MIDI file is damaged.")
                key, vel = b[q], b[q + 1]
                q += 2
                if hi in (8, 9):
                    k = (ch, key)
                    if k in on:
                        notes.append((tr, ch, key, on.pop(k), tick))
                    if hi == 9 and vel > 0:
                        on[k] = tick
    notes = [n for n in notes if n[1] != 9]               # channel 10 is drums
    if not notes:
        raise ValueError("The MIDI file has no notes outside the drum channel.")
    if track is not None:
        notes = [n for n in notes if n[0] == track]
        if not notes:
            raise ValueError(f"Track {track} has no notes.")
    else:
        groups = {}
        for n in notes:
            groups.setdefault(n[:2], []).append(n[2])
        most = max(len(v) for v in groups.values())
        best = max(sorted(groups), key=lambda g: (sum(groups[g]) / len(groups[g])
                                                  if len(groups[g]) >= 0.25 * most else -math.inf))
        notes = [n for n in notes if n[:2] == best]
    notes.sort(key=lambda n: (n[3], -n[2]))
    line = []
    for n in notes:
        if not line or n[3] > line[-1][3]:
            line.append(list(n))
    for a, c in zip(line, line[1:]):
        a[4] = min(a[4], c[3])
    line = [n for n in line if n[4] > n[3]]
    if not line:
        raise ValueError("The MIDI file has no playable notes.")
    if bpm:
        tempo = [(0, 60e6 / bpm)]
    tmap = sorted(dict(tempo).items())                    # the last tempo at each tick wins

    def sec(tk):
        s = 0.0
        for i, (t0, us) in enumerate(tmap):
            t1 = tmap[i + 1][0] if i + 1 < len(tmap) else math.inf
            s += max(0, min(tk, t1) - t0) * us / div / 1e6
        return s

    s0 = sec(line[0][3])
    return [(sec(n[3]) - s0, sec(n[4]) - sec(n[3]), n[2]) for n in line]


def build_events(notes, duty=15.0, alternate=False, gap=0.03, transpose=0):
    """[(t, freq, pwm)] like play_motor_song.m; returns (events, length_s)."""
    if not notes:
        raise ValueError("The song has no notes.")
    if len(notes) > MAX_NOTES:
        raise ValueError("The song has too many notes.")
    if not 0 < duty <= MAX_DUTY:
        raise ValueError(f"Duty must be above 0 and at most {MAX_DUTY:g} %.")
    on = round(duty / 100 * PWM_FULL)
    ev = []
    for i, (t, d, midi) in enumerate(notes):
        f = 440.0 * 2 ** ((midi + transpose - 69) / 12)
        if not 0 < f <= FREQ_MAX:
            raise ValueError("A note has no usable frequency.")
        ev.append((t, 1, f, -on if alternate and i % 2 else on))
        ev.append((t + d - min(gap, d / 4), 0, f, 0))
    length = max(t + d for t, d, _ in notes)
    if length > SONG_MAX_S:
        raise ValueError(f"The song is {length:.0f} s long; the limit is {SONG_MAX_S:.0f} s.")
    ev.sort(key=lambda x: (x[0], x[1]))                   # at the same instant, note-off first
    return [(t, f, p) for t, _, f, p in ev], length


# ---------------------------------------------------------------- the session
class ControlError(Exception):
    pass


class Controller:
    """acquire() -> fd, release(fd) leaves the motor off, latest() -> (t, omega, load, raw, pwm_echo, f) | None"""

    def __init__(self, acquire, release, owner_lock, latest):
        self.acquire, self.release, self.owner_lock, self.latest = acquire, release, owner_lock, latest
        self.lock = threading.RLock()
        self.phase, self.error, self.notice = "idle", None, None
        self.started = None
        self.stop_flag = threading.Event()
        self._off()

    # -- state changes, all under self.lock
    def _off(self, notice=None):
        self.token = None
        self.target = self.duty = 0.0
        self.freq = 20000.0
        self.song = None
        self.piano = None
        self.since = {}
        if notice:
            self.notice = notice
        if self.phase in ("armed", "song", "piano"):
            self.phase = "preview"
            self.started = time.time()           # the preview time starts over

    def _check(self, token):
        if not self.token or not secrets.compare_digest(str(token), self.token):
            raise ControlError("This page does not hold the motor control.")

    def start_preview(self):
        with self.lock:
            if self.phase == "stopping":
                raise ControlError("Still stopping, wait a moment.")
            if self.phase != "idle":
                return
            if not self.owner_lock.acquire(blocking=False):
                raise ControlError("The board is in use by the network bridge.")
            self.phase, self.error, self.notice = "starting", None, None
            self.started = time.time()
            self.stop_flag.clear()
            threading.Thread(target=self._run, daemon=True).start()

    def stop_preview(self):
        with self.lock:
            if self.phase == "idle":
                return
            self._off()
            self.phase = "stopping"
            self.stop_flag.set()

    def arm(self):
        with self.lock:
            if self.token:
                raise ControlError("The motor is already controlled from another page.")
            if self.phase != "preview":
                raise ControlError("Start the sensor preview first and wait until it is live.")
            f = self.latest()
            if not f or time.time() - f[0] > FRAME_AGE_S:
                raise ControlError("No sensor data from the board yet.")
            if f[3] < SENSOR_RAW_MIN:
                raise ControlError("The current sensor has no supply. Check the 24 V adapter.")
            self._off()
            self.notice = None
            self.token, self.phase, self.beat_t = secrets.token_hex(16), "armed", time.monotonic()
            return self.token

    def beat(self, token):
        with self.lock:
            self._check(token)
            self.beat_t = time.monotonic()

    def set(self, token, duty, freq):
        duty, freq = float(duty), float(freq)
        if not (math.isfinite(duty) and abs(duty) <= MAX_DUTY):
            raise ControlError(f"Duty must be within +/-{MAX_DUTY:g} %.")
        if not (math.isfinite(freq) and 0 < freq <= FREQ_MAX):
            raise ControlError("Frequency must be a number above 0 Hz.")
        with self.lock:
            self._check(token)
            if self.phase != "armed":
                raise ControlError("A song is playing.")
            self.target, self.freq, self.beat_t = duty, freq, time.monotonic()

    def play(self, token, name, events, length):
        with self.lock:
            self._check(token)
            if self.phase != "armed":
                raise ControlError("A song is already playing.")
            if abs(self.duty) > 0.01 or abs(self.target) > 0.01:
                raise ControlError("Set the duty to 0 before playing a song.")
            self.since = {}
            self.song = {"name": name, "events": events, "len": length, "next": 0,
                         "t0": time.monotonic() + 0.5, "pwm": 0.0, "freq": events[0][1]}
            self.phase, self.beat_t = "song", time.monotonic()

    def stop_song(self, token):
        with self.lock:
            self._check(token)
            if self.phase == "song":
                self.song, self.phase, self.target, self.duty, self.freq = None, "armed", 0.0, 0.0, 20000.0
                self.since = {}

    def piano_start(self, token):
        with self.lock:
            self._check(token)
            if self.phase == "piano":
                return
            if self.phase != "armed":
                raise ControlError("Stop the song first.")
            if abs(self.duty) > 0.01 or abs(self.target) > 0.01:
                raise ControlError("Set the duty to 0 before the piano.")
            self.since = {}
            self.piano = {"pwm": 0, "freq": 20000.0, "on_t": 0.0, "off_at": None, "n": 0}
            self.phase, self.beat_t = "piano", time.monotonic()

    def piano_note(self, token, hz, duty=15.0, alternate=False):
        """hz > 0: sound that note until the next call; hz 0: silence (after PIANO_MIN_S)."""
        hz, duty = float(hz), float(duty)
        if not (math.isfinite(hz) and 0 <= hz <= FREQ_MAX):
            raise ControlError("Note frequency must be a number of 0 Hz or more.")
        if not (math.isfinite(duty) and 0 < duty <= MAX_DUTY):
            raise ControlError(f"Duty must be above 0 and at most {MAX_DUTY:g} %.")
        with self.lock:
            self._check(token)
            if self.phase != "piano":
                raise ControlError("The piano is not on.")
            p, now = self.piano, time.monotonic()
            self.beat_t = now
            if hz > 0:
                if not p["pwm"] or p["off_at"] is not None:      # a new press (not a slide between keys)
                    p["n"] += 1
                    p["on_t"] = now
                on = round(duty / 100 * PWM_FULL)
                p.update(pwm=-on if alternate and p["n"] % 2 == 0 else on, freq=hz, off_at=None)
            elif p["pwm"]:
                p["off_at"] = max(now, p["on_t"] + PIANO_MIN_S)

    def piano_stop(self, token):
        with self.lock:
            self._check(token)
            if self.phase == "piano":
                self.piano, self.phase, self.target, self.duty, self.freq = None, "armed", 0.0, 0.0, 20000.0
                self.since = {}

    def stop_motor(self):
        """Always allowed, from any page."""
        with self.lock:
            if self.phase in ("armed", "song", "piano"):
                self._off("Motor stopped.")

    def status(self):
        with self.lock:
            s, p = self.song, self.piano
            return {"phase": self.phase, "target": round(self.target, 2), "duty": round(self.duty, 2),
                    "freq": self.freq, "notice": self.notice, "held": bool(self.token),
                    "song": s and {"name": s["name"], "len": round(s["len"], 1),
                                   "t": round(max(0.0, time.monotonic() - s["t0"]), 1),
                                   "note_hz": round(s["freq"], 1) if s["pwm"] else 0},
                    "piano": p and {"note_hz": round(p["freq"], 2) if p["pwm"] else 0, "pwm": p["pwm"]}}

    # -- the loop
    def _held(self, key, bad, seconds, now):
        if not bad:
            self.since.pop(key, None)
            return False
        return now - self.since.setdefault(key, now) > seconds

    def _trip(self, now):
        """A reason to switch the motor off, or None."""
        if now - self.beat_t > BEAT_S:
            return "Motor off: the controlling page stopped responding."
        f = self.latest()
        if not f or time.time() - f[0] > FRAME_AGE_S:
            return "Motor off: no data from the board."
        amps = (f[3] - ADC_0) / ADC_PER_A
        if self._held("amps", abs(amps) > TRIP_A and f[3] >= SENSOR_RAW_MIN, TRIP_A_S, now):
            return f"Motor off: current over {TRIP_A:g} A."
        if self._held("sensor", f[3] < SENSOR_RAW_MIN, 0.3, now):
            return "Motor off: the current sensor lost its supply."
        if self.phase == "armed":
            if self._held("stall", abs(self.duty) >= STALL_DUTY and abs(f[1]) < STALL_OMEGA, STALL_S, now):
                return "Motor off: not turning. Stalled, or no 24 V supply?"
            steady = self.duty == self.target
            if self._held("echo", steady and abs(f[4] - round(self.duty / 100 * PWM_FULL)) > 2, ECHO_S, now):
                return "Motor off: the board is not following commands. Stop and restart the preview (it resets the board)."
        return None

    def _command(self, now, dt):
        """PWM count and frequency to send now."""
        if self.phase in ("armed", "song", "piano"):
            why = self._trip(now)
            if why:
                self._off(why)
        if self.phase == "armed":
            step = SLEW * dt
            self.duty += max(-step, min(step, self.target - self.duty))
            return round(self.duty / 100 * PWM_FULL), self.freq
        if self.phase == "song":
            s, ts = self.song, now - self.song["t0"]
            while s["next"] < len(s["events"]) and s["events"][s["next"]][0] <= ts:
                _, s["freq"], s["pwm"] = s["events"][s["next"]]
                s["next"] += 1
            if s["next"] >= len(s["events"]):
                self._off("Song finished.")
                return 0, 20000.0
            return s["pwm"], s["freq"]
        if self.phase == "piano":
            p = self.piano
            if p["off_at"] is not None and now >= p["off_at"]:
                p["pwm"], p["off_at"] = 0, None
            return (p["pwm"], p["freq"]) if p["pwm"] else (0, 20000.0)
        return 0, 20000.0

    def _run(self):
        fd = None
        try:
            fd = self.acquire()
            with self.lock:
                if not self.stop_flag.is_set():
                    self.phase, self.started = "preview", time.time()
            last, sent_t, prev = None, 0.0, time.monotonic()
            while not self.stop_flag.is_set():
                now = time.monotonic()
                with self.lock:
                    if self.phase == "preview" and time.time() - self.started > SESSION_S:
                        self._off("Session time limit reached.")
                        break
                    cmd = self._command(now, min(now - prev, 0.05))
                prev = now
                if cmd != last or now - sent_t >= SEND_S:
                    self._send(fd, packet(*cmd))
                    last, sent_t = cmd, now
                if select.select([fd], [], [], 0.002)[0]:
                    try:
                        os.read(fd, 65536)           # the usbmon tap does the decoding
                    except BlockingIOError:
                        pass
        except Exception as e:
            self.error = str(e)
        finally:
            with self.lock:
                self._off()
                self.phase = "stopping"
            try:
                self.release(fd)
            finally:
                with self.lock:
                    self.phase, self.started = "idle", None
                self.owner_lock.release()

    @staticmethod
    def _send(fd, data):
        end = time.monotonic() + 0.3
        while data:
            try:
                data = data[os.write(fd, data):]
            except BlockingIOError:
                if time.monotonic() > end:
                    raise RuntimeError("The board's serial port is not accepting commands.") from None
                select.select([], [fd], [], 0.01)

"""Offline tests: fake board on a pty, no hardware.   python3 test_motor_control.py"""
import csv, os, pty, select, struct, sys, tempfile, threading, time, tty, unittest
import motor_control as mc

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.environ.get("SONGREF")          # folder with p1..p3.csv from play_motor_song DryRun


class Rig:
    """Decodes packets, and reports frames with the physics the test asks for."""
    def __init__(self, acquire_s=0.05):
        self.m, self.s = pty.openpty()
        tty.setraw(self.s)
        os.set_blocking(self.s, False)
        self.cmds, self.alive, self.raw, self.omega, self.echo_ok, self.frames = [], True, 2137.6, None, True, True
        self.released, self.acquire_s, self.fail = 0, acquire_s, None
        self.owner = threading.Lock()
        self.c = mc.Controller(self.acquire, self.release, self.owner, self.latest)
        threading.Thread(target=self.reader, daemon=True).start()

    def acquire(self):
        time.sleep(self.acquire_s)
        if self.fail:
            raise RuntimeError(self.fail)
        return self.s

    def release(self, fd):
        if fd is not None:
            os.write(fd, mc.SAFE_PACKET)
        self.released += 1

    def reader(self):
        buf = b""
        while self.alive:
            if select.select([self.m], [], [], 0.05)[0]:
                buf += os.read(self.m, 4096)
                while len(buf) >= 24:
                    assert buf[0] == 0x25 and buf[23] == 0x4e, buf[:24]
                    self.cmds.append((time.monotonic(),) + struct.unpack("<3f5h", buf[1:23]))
                    buf = buf[24:]

    def latest(self):
        if not self.frames:
            return (time.time() - 5, 0, 0, self.raw, 0, 0)
        pwm = self.cmds[-1][1] if self.cmds else 0.0
        om = pwm / 65535 * 250 if self.omega is None else self.omega
        return (time.time(), om, 0, self.raw, pwm if self.echo_ok else 0.0, 2000.0)

    def until(self, fn, t=3):
        end = time.time() + t
        while time.time() < end:
            if fn():
                return True
            time.sleep(0.005)
        return False

    def pwm(self):
        return self.cmds[-1][1]


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.r = Rig()
        self.c = self.r.c
        self.saved = {k: getattr(mc, k) for k in ("BEAT_S", "SESSION_S", "STALL_S", "ECHO_S")}
        self.beating = False

    def tearDown(self):
        self.beating = False
        self.c.stop_preview()
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle"))
        time.sleep(0.05)
        self.assertEqual(self.r.cmds[-1][1] if self.r.cmds else 0, 0)     # always ends motor off
        self.assertFalse(self.r.owner.locked())
        for c in self.r.cmds:
            self.assertEqual(c[8], 1)                                    # stepper never enabled
            self.assertLessEqual(abs(c[1]), 65535)
        self.r.alive = False
        for k, v in self.saved.items():
            setattr(mc, k, v)

    def armed(self, beat=True):
        self.c.start_preview()
        self.assertTrue(self.r.until(lambda: self.c.phase == "preview" and self.r.cmds))
        self.tok = self.c.arm()
        if beat:
            self.beating = True
            def go():
                while self.beating:
                    try:
                        self.c.beat(self.tok)
                    except mc.ControlError:
                        return
                    time.sleep(0.1)
            threading.Thread(target=go, daemon=True).start()
        return self.tok

    def run_at(self, duty):
        self.c.set(self.armed(), duty, 5000)
        self.assertTrue(self.r.until(lambda: abs(self.r.pwm() - round(duty / 100 * 65535)) < 2))

    def test_preview_never_drives(self):
        self.c.start_preview()
        time.sleep(0.4)
        self.assertTrue(self.r.cmds and all(c[1] == 0 for c in self.r.cmds))

    def test_stop_while_starting_is_honoured(self):
        self.r.acquire_s = 0.5
        self.c.start_preview()
        time.sleep(0.1)
        self.c.stop_preview()
        self.assertEqual(self.c.phase, "stopping")
        self.assertRaises(mc.ControlError, self.c.start_preview)          # a second click cannot restart it
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle"))
        self.assertEqual(self.r.released, 1)

    def test_preview_can_restart_after_stop(self):
        for _ in range(3):
            self.c.start_preview()
            self.assertTrue(self.r.until(lambda: self.c.phase == "preview"))
            self.c.stop_preview()
            self.assertTrue(self.r.until(lambda: self.c.phase == "idle"))

    def test_acquire_failure_reports_and_frees(self):
        self.r.fail = "No NUCLEO"
        self.c.start_preview()
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle" and self.c.error))
        self.assertEqual(self.c.error, "No NUCLEO")

    def test_drive_ramps_and_stops_at_once(self):
        self.run_at(20)
        self.assertEqual(self.r.cmds[-1][2], 5000)
        steps = [b[1] - a[1] for a, b in zip(self.r.cmds, self.r.cmds[1:])]
        self.assertLess(max(steps), 0.05 * 65535)                        # slewed up
        t = time.monotonic()
        self.c.stop_motor()
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 0))
        self.assertLess(time.monotonic() - t, 0.1)
        self.assertEqual(self.c.phase, "preview")

    def test_arm_needs_preview_and_is_exclusive(self):
        self.assertRaises(mc.ControlError, self.c.arm)
        self.armed()
        self.assertRaises(mc.ControlError, self.c.arm)
        self.assertRaises(mc.ControlError, self.c.set, "wrong", 10, 1000)

    def test_limits_rejected(self):
        t = self.armed()
        for d, f in ((100.1, 1000), (-101, 1000), (float("nan"), 1000), (10, 0), (10, -5), (10, float("inf")), (10, float("nan")), (10, 1e39), (float("inf"), 1000)):
            self.assertRaises(mc.ControlError, self.c.set, t, d, f)

    def test_old_token_is_dead_after_stop(self):
        t = self.armed()
        self.c.stop_motor()
        self.assertRaises(mc.ControlError, self.c.set, t, 10, 1000)

    def trip(self, word, t=3):
        self.assertTrue(self.r.until(lambda: self.c.phase == "preview" and self.r.pwm() == 0, t), self.c.status())
        self.assertIn(word, self.c.notice)

    def test_deadman(self):
        mc.BEAT_S = 0.4
        self.run_at(10)
        self.beating = False
        self.trip("stopped responding")

    def test_overcurrent_trips_but_a_spike_does_not(self):
        self.run_at(10)
        self.r.raw = 2137.6 + 5 * 68.15
        time.sleep(0.1)
        self.r.raw = 2137.6
        time.sleep(0.5)
        self.assertEqual(self.c.phase, "armed")
        self.r.raw = 2137.6 - 5 * 68.15
        self.trip("current over")

    def test_lost_frames_trip(self):
        self.run_at(10)
        self.r.frames = False
        self.trip("no data")

    def test_sensor_supply_trips(self):
        self.run_at(10)
        self.r.raw = 36
        self.trip("sensor")

    def test_stall_trips(self):
        mc.STALL_S = 0.3
        self.r.omega = 0.0
        self.c.set(self.armed(), 35, 5000)
        self.trip("not turning", 4)

    def test_echo_mismatch_trips(self):
        mc.ECHO_S = 0.3
        self.r.echo_ok = False
        self.c.set(self.armed(), 10, 5000)
        self.trip("not following")

    def test_full_duty_and_any_frequency(self):
        mc.SLEW = 400.0
        try:
            t = self.armed()
            for d, f in ((100, 1), (-100, 250000), (33.3, 0.5), (0, 20000)):
                self.c.set(t, d, f)
                self.assertTrue(self.r.until(lambda: self.r.cmds[-1][1] == round(d / 100 * 65535)
                                             and abs(self.r.cmds[-1][2] - f) < 1e-3 * f, 4), (d, f, self.c.status()))
        finally:
            mc.SLEW = 50.0

    def test_session_limit_releases_an_idle_preview(self):
        mc.SESSION_S = 0.8
        self.c.start_preview()
        self.assertTrue(self.r.until(lambda: self.c.phase == "preview"))
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle"))

    def test_session_limit_never_interrupts_motor_control(self):
        mc.SESSION_S = 0.6
        self.run_at(5)
        time.sleep(1.2)
        self.assertEqual(self.c.phase, "armed")
        self.c.stop_motor()
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle"))

    def test_song_timing_and_end(self):
        notes = mc.parse_notes("A4 100ms, B4 100ms, R 100ms, C5 200ms")
        ev, n = mc.build_events(notes, 15)
        t = self.armed()
        mark = len(self.r.cmds)
        self.c.play(t, "x", ev, n)
        t0 = self.c.song["t0"]
        self.assertRaises(mc.ControlError, self.c.set, t, 10, 1000)
        self.assertTrue(self.r.until(lambda: self.c.phase == "preview"))
        time.sleep(0.05)
        seen, cur = [], None
        for c in self.r.cmds[mark:]:
            if (c[1], c[2]) != cur:
                cur = (c[1], c[2])
                seen.append((c[0] - t0, c[2], c[1]))
        got = [s for s in seen if s[0] > -0.02]
        for (te, fe, pe), (tg, fg, pg) in zip(ev[:-1], got):
            self.assertAlmostEqual(fe, fg, delta=0.05)
            self.assertEqual(pe, pg)
            self.assertLess(abs(tg - te), 0.03)
        self.assertIn("finished", self.c.notice)

    def test_song_stop_and_deadman(self):
        ev, n = mc.build_events(mc.parse_notes("A4 10s"), 15)
        t = self.armed()
        self.c.play(t, "x", ev, n)
        self.assertTrue(self.r.until(lambda: self.r.pwm() > 0))
        self.c.stop_song(t)
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 0))
        self.c.play(t, "x", ev, n)
        self.assertTrue(self.r.until(lambda: self.r.pwm() > 0))
        mc.BEAT_S = 0.3
        self.beating = False
        self.trip("stopped responding")

    def test_piano(self):
        t = self.armed()
        self.assertRaises(mc.ControlError, self.c.piano_note, t, 440)      # not on yet
        self.c.piano_start(t)
        self.assertRaises(mc.ControlError, self.c.set, t, 10, 1000)
        self.c.piano_note(t, 440, 20)
        self.assertTrue(self.r.until(lambda: self.r.cmds[-1][1:3] == (13107, 440)))
        self.c.piano_note(t, 523.25, 20)                                    # slide to another key
        self.assertTrue(self.r.until(lambda: abs(self.r.cmds[-1][2] - 523.25) < 0.01))
        self.c.piano_note(t, 0)
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 0))
        mark = time.monotonic()                                             # a tap still sounds
        self.c.piano_note(t, 300, 20, True)
        self.c.piano_note(t, 0)
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 0 and self.r.cmds[-1][0] > mark + 0.05))
        self.assertTrue(any(c[1] == -13107 and c[2] == 300 for c in self.r.cmds if c[0] > mark))
        self.c.piano_note(t, 300, 100)
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 65535))
        self.c.stop_motor()
        self.assertTrue(self.r.until(lambda: self.r.pwm() == 0))
        self.assertEqual(self.c.phase, "preview")

    def test_piano_deadman_and_overcurrent(self):
        t = self.armed()
        self.c.piano_start(t)
        self.c.piano_note(t, 440, 20)
        self.assertTrue(self.r.until(lambda: self.r.pwm() > 0))
        self.r.raw = mc.ADC_0 + 5 * mc.ADC_PER_A
        self.trip("over")
        self.beating = False
        time.sleep(0.2)                                  # the first heartbeat thread has ended
        t = self.armed(beat=False)
        self.r.raw = 2137.6
        self.c.piano_start(t)
        self.c.piano_note(t, 440, 20)
        self.assertTrue(self.r.until(lambda: self.r.pwm() > 0))
        mc.BEAT_S = 0.3
        self.trip("stopped responding")

    def test_write_failure_ends_session(self):
        self.c._send = lambda *a: (_ for _ in ()).throw(OSError("gone"))
        self.c.start_preview()
        self.assertTrue(self.r.until(lambda: self.c.phase == "idle" and self.c.error == "gone"))


class SongTest(unittest.TestCase):
    def compare(self, notes, name, transpose=0):
        with open(os.path.join(REF, name)) as f:
            ref = [[float(x) for x in r] for r in csv.reader(f)]
        self.assertEqual(len(ref), len(notes))
        for (t, d, m), (rt, rd, rm, rf) in zip(notes, ref):
            self.assertAlmostEqual(t, rt, places=6)
            self.assertAlmostEqual(d, rd, places=6)
            self.assertEqual(m + transpose, rm)
            self.assertAlmostEqual(440 * 2 ** ((m + transpose - 69) / 12), rf, places=6)

    @unittest.skipUnless(REF, "set SONGREF")
    def test_matches_matlab(self):
        b = open(os.path.join(HERE, "songs", "megalovania.mid"), "rb").read()
        self.compare(mc.read_midi(b), "p1.csv")
        self.compare(mc.parse_notes("C4 4, C4 8., G4 250ms, R 4, A#4 0.4s, Bb3, F#5 2..", 90), "p2.csv")
        self.compare(mc.read_midi(b, bpm=100), "p3.csv", -12)

    def test_bad_input(self):
        for s in ("H4 4", "C4 x", "C4 0", "C4 0ms"):
            self.assertRaises(ValueError, mc.parse_notes, s)
        self.assertRaises(ValueError, mc.build_events, [], 15)
        self.assertRaises(ValueError, mc.build_events, mc.parse_notes("C4 4"), 101)
        self.assertRaises(ValueError, mc.build_events, mc.parse_notes("C4 400s"), 15)
        b = open(os.path.join(HERE, "songs", "megalovania.mid"), "rb").read()
        for n in list(range(0, 60)) + [500, 3000]:
            try:
                mc.read_midi(b[:n])
            except ValueError:
                pass

    def test_alternate(self):
        ev, _ = mc.build_events(mc.parse_notes("C4 4, D4 4, E4 4"), 15, alternate=True)
        self.assertEqual([p > 0 for _, _, p in ev if p], [True, False, True])


if __name__ == "__main__":
    unittest.main(verbosity=1)

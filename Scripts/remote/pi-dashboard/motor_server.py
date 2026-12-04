#!/usr/bin/env python3
"""Live motor telemetry for the MotorXplorer rig (NUCLEO-G474RE on the Raspberry Pi).

Data source: the kernel USB monitor (/dev/usbmonN). It passively sees every USB transfer
to and from the ST-Link, whoever is driving the board:
  * Simulink on a PC attached over USB/IP  -> read-only tap, zero interference
  * the Pi itself in "preview" mode         -> the Pi sends MOTOR-OFF packets only
  * the Pi driving the motor from the page   -> see motor_control.py (limits, deadman, songs)

Frames (Waijung Host Serial, binary, little-endian):
  board -> PC : 0x25 | omega, loadcell_raw, current_raw, pwm_echo, stepper_f_echo (5 x f32) | 0x4E   (22 B)
  PC -> board : 0x25 | pwm_cmd, motor_freq, stepper_freq (3 x f32) | M0, M1, M2, DIR, EN (5 x i16) | 0x4E (24 B)

Standard library only. Runs as root (usbmon, usbip, serial port).
"""
import base64, ctypes, fcntl, glob, json, os, queue, select, signal, subprocess, struct, sys, termios, threading, time, tty
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

import socket

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # the service runs python3 -I
import motor_control as mc

PORT = int(os.environ.get("MOTOR_PORT", "8081"))
BRIDGE_PORT = int(os.environ.get("BRIDGE_PORT", "7000"))   # raw serial-over-TCP for Simulink on a Mac
DEADMAN_S = 1.0                                            # no commands from the PC for this long -> motor off
HERE = os.path.dirname(os.path.abspath(__file__))
ST_VENDOR = "0483"
EP_DATA_IN, EP_DATA_OUT = 0x85, 0x05       # ST-Link V3 VCP bulk endpoints
SAFE_PACKET = b"\x25" + struct.pack("<3f5h", 0.0, 20000.0, 2000.0, 0, 0, 0, 0, 1) + b"\x4e"  # motor off, stepper disabled
SONG_DIR = os.path.join(HERE, "songs")
# names this page may be reached by; a browser request that claims another host or origin is refused
HOSTS = set(os.environ.get("MOTOR_HOSTS", f"100.92.58.42:{PORT},localhost:{PORT},127.0.0.1:{PORT}").split(","))
MAX_BODY = 512 * 1024

# ---------------------------------------------------------------- shared state
lock = threading.Lock()
samples = []            # (t, omega, loadcell, current_raw, pwm_echo, step_f_echo) since last SSE flush
history = []            # decimated (t, omega, current_raw, loadcell) for the last 30 s
last_frame = None
last_cmd = None         # (t, pwm_cmd, motor_freq, stepper_freq, m0, m1, m2, dir, en)
frame_times = []        # for rate estimate
state = {"tap_error": None,
         "bridge_client": None, "bridge_since": None, "bridge_error": None, "deadman": False}
owner_lock = threading.Lock()     # only one of preview / bridge may own the board


def rd(p, default=None):
    try:
        with open(p) as f:
            return f.read().strip()
    except OSError:
        return default


def find_stlink():
    for d in glob.glob("/sys/bus/usb/devices/*"):
        b = os.path.basename(d)
        if ":" in b or rd(f"{d}/idVendor") != ST_VENDOR:
            continue
        return {"busid": b, "busnum": int(rd(f"{d}/busnum", "0")), "devnum": int(rd(f"{d}/devnum", "0")),
                "usbip_status": rd(f"{d}/usbip_status"),
                "driver": os.path.basename(os.path.realpath(f"{d}/driver")) if os.path.exists(f"{d}/driver") else None}
    return None


# ---------------------------------------------------------------- usbmon tap
class MonGetArg(ctypes.Structure):
    _fields_ = [("hdr", ctypes.c_void_p), ("data", ctypes.c_void_p), ("alloc", ctypes.c_size_t)]

MON_IOCX_GETX = 0x4018920A   # _IOW(0x92, 10, struct mon_get_arg) on 64-bit
HDR_LEN = 64


def tap_loop():
    subprocess.run(["modprobe", "usbmon"], capture_output=True)
    in_buf = b""
    out_buf = b""
    hdr = ctypes.create_string_buffer(HDR_LEN)
    data = ctypes.create_string_buffer(65536)
    arg = MonGetArg(ctypes.cast(hdr, ctypes.c_void_p), ctypes.cast(data, ctypes.c_void_p), 65536)
    while True:
        dev = find_stlink()
        if not dev:
            state["tap_error"] = "no ST-Link on the Pi's USB"
            time.sleep(1)
            continue
        path = f"/dev/usbmon{dev['busnum']}"
        try:
            fd = os.open(path, os.O_RDONLY)
        except OSError as e:
            state["tap_error"] = f"cannot open {path}: {e}"
            time.sleep(2)
            continue
        state["tap_error"] = None
        devnum = dev["devnum"]
        last_check = time.time()
        try:
            while True:
                fcntl.ioctl(fd, MON_IOCX_GETX, arg)             # blocks until next event
                h = hdr.raw
                ev_type = chr(h[8]); xfer = h[9]; ep = h[10]; dn = h[11]
                status = struct.unpack_from("<i", h, 28)[0]
                len_cap = struct.unpack_from("<I", h, 36)[0]
                if dn == devnum and xfer == 3 and len_cap:
                    payload = data.raw[:len_cap]
                    if ep == EP_DATA_IN and ev_type == "C" and status == 0:
                        in_buf = parse_in(in_buf + payload)
                    elif ep == EP_DATA_OUT and ev_type == "S":
                        out_buf = parse_out(out_buf + payload)
                if time.time() - last_check > 2:                # device re-plugged?
                    last_check = time.time()
                    d2 = find_stlink()
                    if not d2 or d2["devnum"] != devnum or d2["busnum"] != dev["busnum"]:
                        break
        except OSError as e:
            state["tap_error"] = f"usbmon: {e}"
            time.sleep(1)
        finally:
            os.close(fd)


def parse_in(buf):
    global last_frame
    now = time.time()
    i = 0
    n = len(buf)
    got = []
    while i + 22 <= n:
        if buf[i] == 0x25 and buf[i + 21] == 0x4E:
            v = struct.unpack_from("<5f", buf, i + 1)
            if all(abs(x) < 1e7 for x in v):
                got.append((now,) + v)
                i += 22
                continue
        i += 1
    if got:
        with lock:
            samples.extend(got)
            last_frame = got[-1]
            frame_times.append((now, len(got)))
            if len(samples) > 50000:
                del samples[:-50000]
    return buf[i:] if n - i < 64 else buf[-21:]


def parse_out(buf):
    global last_cmd
    i = 0
    n = len(buf)
    while i + 24 <= n:
        if buf[i] == 0x25 and buf[i + 23] == 0x4E:
            last_cmd = (time.time(),) + struct.unpack_from("<3f5h", buf, i + 1)
            i += 24
        else:
            i += 1
    return buf[i:] if n - i < 64 else buf[-23:]


# ---------------------------------------------------------------- preview mode (Pi drives, motor OFF)
def usb_reset(dev):
    node = f"/dev/bus/usb/{dev['busnum']:03d}/{dev['devnum']:03d}"
    fd = os.open(node, os.O_WRONLY)
    try:
        fcntl.ioctl(fd, 0x5514, 0)       # USBDEVFS_RESET
    finally:
        os.close(fd)


def acquire_board():
    """Take the board from USB/IP sharing, clear the ST-Link's USB state, open its serial port at 2 Mbaud,
    and reset the MCU (= Reset button) so its UART receiver starts clean. Returns a non-blocking fd."""
    dev = find_stlink()
    if not dev:
        raise RuntimeError("No NUCLEO plugged into the Pi.")
    if dev["usbip_status"] == "2":
        raise RuntimeError("The board is attached to a PC over USB/IP. Disconnect it there first.")
    if dev["driver"] == "usbip-host":
        subprocess.run(["/usr/local/sbin/usbip", "unbind", "-b", dev["busid"]], capture_output=True)
        time.sleep(1.5)
    usb_reset(find_stlink())                       # clears the stuck-VCP state seen after USB/IP use
    tty_path = None
    for _ in range(40):
        c = sorted(glob.glob("/dev/serial/by-id/*STLINK*"))
        if c:
            tty_path = os.path.realpath(c[0]); break
        time.sleep(0.2)
    if not tty_path:
        raise RuntimeError("The board's serial port did not appear.")
    time.sleep(0.5)
    fd = os.open(tty_path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    a[4] = a[5] = termios.B2000000
    a[2] &= ~termios.HUPCL
    termios.tcsetattr(fd, termios.TCSANOW, a)
    time.sleep(0.3)
    subprocess.run(["timeout", "15", "st-flash", "reset"], capture_output=True)   # = Reset button
    time.sleep(0.5)
    termios.tcflush(fd, termios.TCIOFLUSH)
    return fd


def write_all(fd, data, timeout=0.5):
    end = time.time() + timeout
    while data and time.time() < end:
        try:
            n = os.write(fd, data)
            data = data[n:]
        except BlockingIOError:
            select.select([], [fd], [], 0.01)


def release_board(fd):
    """Always leave the motor OFF, then hand the board back to USB/IP sharing."""
    if fd is not None:
        try:
            for _ in range(10):
                write_all(fd, SAFE_PACKET)
                time.sleep(0.01)
        except OSError:
            pass
        os.close(fd)
    subprocess.run(["/usr/local/sbin/stlink-bind"], capture_output=True)


def latest_frame():
    with lock:
        return last_frame


ctl = mc.Controller(lambda: acquire_board(), lambda fd: release_board(fd), owner_lock, latest_frame)


def startup_safe():
    """After a crash or reboot the board may still hold the last command: switch the motor off."""
    for _ in range(60):                                    # give the USB tree and stlink-bind time at boot
        dev = find_stlink()
        if dev and dev["driver"]:
            break
        time.sleep(1)
    else:
        return
    time.sleep(3)
    dev = find_stlink()
    if not dev or dev["usbip_status"] == "2" or not owner_lock.acquire(blocking=False):
        return
    fd = None
    try:
        fd = acquire_board()
    except Exception as e:
        print(f"startup motor-off failed: {e}", file=sys.stderr, flush=True)
    finally:
        try:
            release_board(fd)
        finally:
            owner_lock.release()


def on_term(*_):
    """Service stop: motor off first."""
    ctl.stop_preview()
    end = time.time() + 12
    while ctl.phase != "idle" and time.time() < end:
        time.sleep(0.05)
    os._exit(0)


# ---------------------------------------------------------------- dashboard commands
def song_files():
    try:
        return sorted(f for f in os.listdir(SONG_DIR) if f.lower().endswith((".mid", ".midi")))
    except OSError:
        return []


def load_song(d):
    """Song request -> (name, events, length). Raises ValueError with a readable reason."""
    num = lambda k, default: float(d[k]) if d.get(k) not in (None, "") else default
    bpm = num("bpm", None)
    if bpm is not None and not 20 <= bpm <= 400:
        raise ValueError("BPM must be 20 to 400.")
    transpose = num("transpose", 0.0)
    if not abs(transpose) <= 48:
        raise ValueError("Transpose must be within 48 semitones.")
    if d.get("notes"):
        name, notes = "Your notes", mc.parse_notes(str(d["notes"])[:20000], bpm or 120.0)
    elif d.get("midi"):
        name = str(d.get("name") or "MIDI file")[:80]
        notes = mc.read_midi(base64.b64decode(d["midi"], validate=True), bpm=bpm)
    else:
        name = d.get("file")
        if name not in song_files():
            raise ValueError("No such song on the Pi.")
        with open(os.path.join(SONG_DIR, name), "rb") as f:
            notes = mc.read_midi(f.read(), bpm=bpm)
    events, length = mc.build_events(notes, num("duty", 15.0), bool(d.get("alternate")), 0.03, transpose)
    return name, events, length


def command(path, d):
    tok = d.get("token", "")
    if path == "/api/preview/start":
        dev = find_stlink()
        if dev and dev["usbip_status"] == "2":
            raise mc.ControlError("Board is attached to a PC (Simulink is using it).")
        ctl.start_preview()
    elif path == "/api/preview/stop":
        ctl.stop_preview()
    elif path == "/api/motor/stop":
        ctl.stop_motor()
    elif path == "/api/motor/arm":
        return {"token": ctl.arm()}
    elif path == "/api/motor/beat":
        ctl.beat(tok)
    elif path == "/api/motor/set":
        ctl.set(tok, d["duty"], d["freq"])
    elif path == "/api/song/play":
        name, events, length = load_song(d)
        ctl.play(tok, name, events, length)
        return {"len": length}
    elif path == "/api/song/stop":
        ctl.stop_song(tok)
    elif path == "/api/piano/start":
        ctl.piano_start(tok)
    elif path == "/api/piano/note":
        ctl.piano_note(tok, d["hz"], d.get("duty", 15.0), bool(d.get("alternate")))
    elif path == "/api/piano/stop":
        ctl.piano_stop(tok)
    else:
        return None
    return {}


# ---------------------------------------------------------------- serial-over-TCP bridge (Simulink on a Mac)
def bridge_server():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", BRIDGE_PORT))
    srv.listen(1)
    while True:
        conn, addr = srv.accept()
        if not owner_lock.acquire(blocking=False):
            try:
                conn.sendall(b"")
            finally:
                conn.close()
            state["bridge_error"] = f"Refused {addr[0]}: board busy (preview or another bridge client)."
            continue
        threading.Thread(target=bridge_session, args=(conn, addr), daemon=True).start()


def bridge_session(conn, addr):
    fd = None
    try:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        conn.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        for opt, val in (("TCP_KEEPIDLE", 2), ("TCP_KEEPINTVL", 1), ("TCP_KEEPCNT", 3)):
            if hasattr(socket, opt):
                conn.setsockopt(socket.IPPROTO_TCP, getattr(socket, opt), val)
        state.update(bridge_client=addr[0], bridge_since=time.time(), bridge_error=None, deadman=False)
        fd = acquire_board()
        conn.setblocking(False)
        last_rx = None          # time we last got bytes from the PC
        last_safe = 0.0
        while True:
            r, _, _ = select.select([conn, fd], [], [], 0.05)
            if conn in r:
                data = conn.recv(65536)
                if not data:
                    break                                   # Simulink closed the port
                write_all(fd, data)
                last_rx = time.time()
                state["deadman"] = False
            if fd in r:
                try:
                    out = os.read(fd, 65536)
                    if out:
                        conn.sendall(out)
                except BlockingIOError:
                    pass
            # deadman: PC went quiet (frozen Simulink / network drop) -> keep the motor off until it resumes
            if last_rx is not None and time.time() - last_rx > DEADMAN_S and time.time() - last_safe > 0.05:
                write_all(fd, SAFE_PACKET)
                last_safe = time.time()
                state["deadman"] = True
    except (ConnectionResetError, BrokenPipeError, TimeoutError):
        pass                                   # client went away: normal end of session (motor switched off below)
    except Exception as e:
        state["bridge_error"] = f"{type(e).__name__}: {e}"
    finally:
        try:
            conn.close()
        except OSError:
            pass
        release_board(fd)
        state.update(bridge_client=None, bridge_since=None, deadman=False)
        owner_lock.release()


# ---------------------------------------------------------------- HTTP
subscribers = []
sub_lock = threading.Lock()


def broadcaster():
    """Every 50 ms: decimate new samples to ~100 Hz and push them to all SSE clients."""
    while True:
        time.sleep(0.05)
        with lock:
            batch = samples[:]
            samples.clear()
            now = time.time()
            while frame_times and now - frame_times[0][0] > 2:
                frame_times.pop(0)
            rate = sum(n for _, n in frame_times) / 2.0
            lf, lc = last_frame, last_cmd
        pts = []
        step = max(1, len(batch) // 5) if batch else 1           # 50 ms -> 5 points = 100 Hz
        for k in range(0, len(batch), step):
            blk = batch[k:k + step]
            m = len(blk)
            pts.append([round(blk[-1][0], 3),
                        round(sum(s[1] for s in blk) / m, 4),       # omega
                        round(sum(s[3] for s in blk) / m, 2),       # current raw
                        round(sum(s[2] for s in blk) / m, 2)])      # load cell raw
        if pts:
            with lock:
                history.extend(pts)
                cut = time.time() - 30
                while history and history[0][0] < cut:
                    history.pop(0)
        dev = find_stlink()
        live = bool(lf and now - lf[0] < 1.0)
        if state["bridge_client"]:
            source = "bridge"
        elif ctl.phase in ("preview", "armed", "song", "piano"):
            source = "preview"
        elif live and dev and dev["usbip_status"] == "2":
            source = "simulink"
        elif live:
            source = "other"
        else:
            source = "idle"
        msg = {
            "t": now, "pts": pts, "rate_hz": round(rate),
            "source": source, "board": bool(dev),
            "usbip": (dev or {}).get("usbip_status"),
            "latest": None if not lf else {"omega": lf[1], "loadcell": lf[2], "current_raw": lf[3],
                                            "pwm_echo": lf[4], "step_f_echo": lf[5], "age": round(now - lf[0], 2)},
            "cmd": None if not lc else {"pwm": lc[1], "freq": lc[2], "step_f": lc[3], "dir": lc[7], "en": lc[8],
                                        "age": round(now - lc[0], 2)},
            "preview_left": None if not ctl.started else max(0, round(mc.SESSION_S - (now - ctl.started))),
            "preview_error": ctl.error, "tap_error": state["tap_error"], "ctl": ctl.status(),
            "bridge_client": state["bridge_client"], "bridge_error": state["bridge_error"],
            "deadman": state["deadman"],
        }
        data = ("data: " + json.dumps(msg) + "\n\n").encode()
        with sub_lock:
            for q in subscribers[:]:
                try:
                    q.put_nowait(data)
                except queue.Full:
                    pass


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "motor.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/mac/nucleo_bridge.py":
            with open(os.path.join(HERE, "nucleo_bridge.py"), "rb") as f:
                self._send(200, f.read(), "text/x-python; charset=utf-8")
        elif self.path == "/api/songs":
            self._send(200, json.dumps(song_files()).encode(), "application/json")
        elif self.path == "/api/history":
            with lock:
                body = json.dumps(history).encode()
            self._send(200, body, "application/json")
        elif self.path == "/api/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            q = queue.Queue(maxsize=100)
            with sub_lock:
                subscribers.append(q)
            try:
                while True:
                    self.wfile.write(q.get(timeout=15))
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with sub_lock:
                    if q in subscribers:
                        subscribers.remove(q)
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = -1
        if not 0 <= n <= MAX_BODY:
            self.close_connection = True
            self._json(413, "Request too large."); return
        body = self.rfile.read(n)
        stopping = self.path in ("/api/motor/stop", "/api/preview/stop")     # stopping is always allowed
        if not stopping:
            host, origin = self.headers.get("Host", ""), self.headers.get("Origin")
            if host not in HOSTS or (origin and origin != "http://" + host) or \
                    self.headers.get_content_type() != "application/json":
                self._json(403, "Only this dashboard page may do that."); return
        try:
            d = json.loads(body) if body and not stopping else {}
            if not isinstance(d, dict):
                raise ValueError("Bad request.")
            out = command(self.path, d)
        except mc.ControlError as e:
            self._json(409, str(e)); return
        except (ValueError, KeyError, TypeError, OverflowError) as e:
            self._json(400, str(e) if type(e) is ValueError else "Bad request."); return
        if out is None:
            self._json(404, "not found"); return
        self._send(200, json.dumps({"ok": True, **out}).encode(), "application/json")

    def _json(self, code, msg):
        self._send(code, json.dumps({"ok": False, "msg": msg}).encode(), "application/json")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=tap_loop, daemon=True).start()
    threading.Thread(target=broadcaster, daemon=True).start()
    threading.Thread(target=bridge_server, daemon=True).start()
    threading.Thread(target=startup_safe, daemon=True).start()
    signal.signal(signal.SIGTERM, on_term)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()

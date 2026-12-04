"""Run the dashboard on this Mac with a simulated board (no hardware):  python3 dev_server.py"""
import os, select, struct, threading, time, pty, tty
os.environ.setdefault("MOTOR_PORT", "8099"); os.environ.setdefault("BRIDGE_PORT", "7099")
import motor_server as ms, random
m, s = pty.openpty(); tty.setraw(s); os.set_blocking(s, False)
cmd = [0.0, 20000.0]
def reader():
    buf = b""
    while True:
        buf += os.read(m, 4096)
        ms.parse_out(buf[-240:])
        while len(buf) >= 24:
            cmd[:] = struct.unpack("<2f", buf[1:9]); buf = buf[24:]
def board():
    om = 0.0
    while True:
        time.sleep(0.005)
        tgt = 0 if abs(cmd[0]) < 13000 else cmd[0] / 65535 * 250
        om += (tgt - om) * 0.1
        if ms.ctl.phase in ("preview", "armed", "song", "piano"):
            f = struct.pack("<5f", om, 1215, 2137.6 + cmd[0] / 65535 * 60 + random.gauss(0, 1), cmd[0], 2000)
            ms.parse_in((b"\x25" + f + b"\x4e") * 5)
ms.find_stlink = lambda: {"busid": "x", "busnum": 1, "devnum": 1, "usbip_status": "1", "driver": "usbip-host"}
def acq(): time.sleep(4); return s
def rel(fd):
    if fd is not None: os.write(fd, ms.SAFE_PACKET)
    time.sleep(1.5)
ms.acquire_board, ms.release_board = acq, rel
for f in (reader, board, ms.broadcaster): threading.Thread(target=f, daemon=True).start()
print("dev dashboard on", ms.PORT, flush=True)
ms.ThreadingHTTPServer(("127.0.0.1", ms.PORT), ms.H).serve_forever()

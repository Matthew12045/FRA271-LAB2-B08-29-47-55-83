#!/usr/bin/env python3
"""Virtual serial port on this Mac that reaches the NUCLEO plugged into the Raspberry Pi.

    python3 nucleo_bridge.py            # leave this running while you use Simulink

It creates a pseudo-terminal, prints its path (e.g. /dev/ttys004), and relays everything
between it and the Pi (Tailscale, port 7000). In Simulink, put that path in the Waijung
Host Serial Setup / Rx / Tx blocks (baud 2000000).

Safety (done on the Pi): the motor is switched OFF when this script stops, when the network
drops, or when Simulink sends nothing for 1 s. Press Ctrl+C to stop.
Standard library only.
"""
import os, select, socket, sys, termios, time, tty

PI = os.environ.get("NUCLEO_PI", "100.92.58.42")
PORT = int(os.environ.get("NUCLEO_PORT", "7000"))
LINK = os.path.expanduser("~/nucleo-serial")        # stable alias to the pty
STALL_S = 1.0            # port full and nothing taken for this long = nobody is reading
MAX_QUEUE = 256 * 1024   # about 12 s of board data


class Outbox:
    """Board -> port. Lossless while something reads the port.

    A macOS pty holds only about 1 KB, so board data waits here until the port takes it. Once
    the port has been full and untouched for STALL_S, data is discarded (idle) until the
    reader is back, so that Simulink does not start on old data.
    """

    def __init__(self, master, slave):
        self.master, self.slave = master, slave
        self.queue = bytearray()
        self.idle = False
        self.moved = time.monotonic()      # last time the port took data or had nothing to take
        self.delivered = self.idle_dropped = self.lost = 0

    def add(self, data):
        if self.idle:
            self.idle_dropped += len(data)
            return
        if not self.queue:
            self.moved = time.monotonic()
        self.queue += data
        if len(self.queue) > MAX_QUEUE:
            self.lost += len(self.queue)
            print(f"WARNING: reader too slow, lost {len(self.queue)} bytes", flush=True)
            self.queue.clear()
        self.pump()

    def wants_write(self):
        return self.idle or bool(self.queue)

    def pump(self):
        while self.queue:
            try:
                n = os.write(self.master, self.queue)
            except BlockingIOError:
                return
            if n <= 0:
                return
            del self.queue[:n]             # a pty often takes only part of a write
            self.delivered += n
            self.moved = time.monotonic()

    def reader_active(self):
        """The port was read, flushed, or written to: somebody is using it."""
        if self.idle:
            termios.tcflush(self.slave, termios.TCIFLUSH)   # what was left in it is old
            self.idle = False
            print("Port in use.", flush=True)
        self.moved = time.monotonic()

    def check_stall(self):
        if not self.idle and self.queue and time.monotonic() - self.moved > STALL_S:
            self.idle = True
            self.idle_dropped += len(self.queue)
            self.queue.clear()
            print("Nobody is reading the port: discarding board data until it is used again.",
                  flush=True)


def remove_link(path):
    """Remove the alias only if it is ours (another bridge may have replaced it)."""
    try:
        if os.readlink(LINK) == path:
            os.remove(LINK)
    except OSError:
        pass


def main():
    master, slave = os.openpty()
    tty.setraw(slave)
    path = os.ttyname(slave)
    s = None
    try:
        print(f"Connecting to the Pi at {PI}:{PORT} ...", flush=True)
        s = socket.create_connection((PI, PORT), timeout=60)   # the Pi resets the board (~5 s)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.settimeout(None)
        os.set_blocking(master, False)
        try:
            if os.path.lexists(LINK):
                os.remove(LINK)
            os.symlink(path, LINK)
        except OSError:
            pass
        print(f"\nReady. Virtual serial port: {path}")
        print(f"(also reachable as {LINK})")
        print("Use it in the Waijung Host Serial blocks at 2000000 baud. Ctrl+C to stop.\n", flush=True)
        relay(s, master, Outbox(master, slave))
    except KeyboardInterrupt:
        print("\nStopping - the Pi will switch the motor off.")
    finally:
        if s is not None:
            s.close()
        os.close(master)
        os.close(slave)
        remove_link(path)


def relay(s, master, out):
    up = 0
    last_report = time.monotonic()
    while True:
        r, w, _ = select.select([master, s], [master] if out.wants_write() else [], [], 0.1)
        if master in r:
            try:
                data = os.read(master, 65536)
            except BlockingIOError:
                data = b""
            if data:
                out.reader_active()
                s.sendall(data)
                up += len(data)
        if master in w:
            if out.idle:
                out.reader_active()        # a full port has room again: it was read or flushed
            out.pump()
        if s in r:
            try:
                data = s.recv(65536)
            except ConnectionError:
                data = b""
            if not data:
                print("The Pi closed the connection.")
                return
            out.add(data)
        out.check_stall()
        if time.monotonic() - last_report > 5:
            print(f"  to board {up/1024:8.1f} KB   from board {out.delivered/1024:8.1f} KB"
                  f"   queued {len(out.queue)} B   lost while reading {out.lost} B"
                  f"   discarded while unused {out.idle_dropped/1024:.1f} KB", flush=True)
            last_report = time.monotonic()


if __name__ == "__main__":
    try:
        main()
    except (ConnectionRefusedError, socket.timeout, OSError) as e:
        sys.exit(f"Could not reach the Pi bridge ({e}). Is Tailscale on, and is the board free on the dashboard?")

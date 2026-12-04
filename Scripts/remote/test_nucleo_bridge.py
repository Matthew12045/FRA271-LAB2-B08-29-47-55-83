"""Offline tests for nucleo_bridge.py: a fake Pi on localhost, no board and no motor.

    python3 test_nucleo_bridge.py

HOME points at a temporary folder, so a bridge you are really using keeps ~/nucleo-serial.
"""
import os, re, select, signal, socket, subprocess, sys, tempfile, termios, time, tty, unittest

BRIDGE = os.environ.get("BRIDGE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "nucleo_bridge.py"))


def frame(i):
    """22-byte board frame: header, 20-byte payload carrying a counter, terminator."""
    return b"\x25" + b"%020d" % i + b"\x4e"


def counters(data):
    return [int(m) for m in re.findall(rb"\x25(\d{20})\x4e", data)]


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        srv = socket.create_server(("127.0.0.1", 0))
        srv.settimeout(5)
        env = dict(os.environ, HOME=self.home.name, NUCLEO_PI="127.0.0.1",
                   NUCLEO_PORT=str(srv.getsockname()[1]))
        self.log = open(os.path.join(self.home.name, "log"), "w+")
        self.p = subprocess.Popen([sys.executable, "-u", BRIDGE], env=env,
                                  stdout=self.log, stderr=subprocess.STDOUT)
        self.pi, _ = srv.accept()
        srv.close()
        self.pi.settimeout(5)
        end = time.time() + 5
        while "Ready" not in self.text() and time.time() < end:
            time.sleep(0.02)
        self.path = re.search(r"/dev/tty\w+", self.text()).group(0)
        self.fds = []

    def tearDown(self):
        for fd in self.fds:
            try:
                os.close(fd)
            except OSError:
                pass
        self.pi.close()
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait()
        self.log.close()
        self.home.cleanup()

    def text(self):
        with open(os.path.join(self.home.name, "log")) as f:
            return f.read()

    def open_port(self):
        """Open the port the way Waijung does: raw, VMIN=0, then flush both queues."""
        fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(fd)
        a = termios.tcgetattr(fd)
        a[6][termios.VMIN], a[6][termios.VTIME] = 0, 0
        termios.tcsetattr(fd, termios.TCSANOW, a)
        termios.tcflush(fd, termios.TCIOFLUSH)
        self.fds.append(fd)
        return fd

    def read_for(self, fd, seconds, until=None):
        out, end = b"", time.time() + seconds
        while time.time() < end:
            if select.select([fd], [], [], 0.02)[0]:
                out += os.read(fd, 4096)
                if until and len(out) >= until:
                    break
        return out

    def test_burst_is_lossless(self):
        fd = self.open_port()
        os.write(fd, b"cmd")
        self.assertEqual(self.pi.recv(100), b"cmd")
        sent = b"".join(frame(i) for i in range(1000))      # 1 s of data in one burst
        self.pi.sendall(sent)
        time.sleep(0.2)
        self.assertEqual(self.read_for(fd, 4, len(sent)), sent)

    def test_jittery_delivery_is_lossless(self):
        """Wi-Fi style: 80 ms bursts while the reader takes data every few ms."""
        fd = self.open_port()
        os.write(fd, b"cmd")
        self.pi.recv(100)
        sent = out = b""
        n = 0
        for _ in range(40):
            chunk = b"".join(frame(n + i) for i in range(80))
            n += 80
            self.pi.sendall(chunk)
            sent += chunk
            out += self.read_for(fd, 0.08)
        out += self.read_for(fd, 2, len(sent) - len(out))
        self.assertEqual(out, sent)

    def test_short_reader_pause_is_lossless(self):
        fd = self.open_port()
        os.write(fd, b"cmd")
        self.pi.recv(100)
        sent = b""
        for i in range(0, 500, 20):                          # 0.5 s with nobody reading
            chunk = b"".join(frame(i + k) for k in range(20))
            self.pi.sendall(chunk)
            sent += chunk
            time.sleep(0.02)
        self.assertEqual(self.read_for(fd, 4, len(sent)), sent)

    def test_no_reader_never_blocks_commands(self):
        for i in range(0, 2000, 20):                         # 2 s, port never opened
            self.pi.sendall(b"".join(frame(i + k) for k in range(20)))
            time.sleep(0.02)
        fd = self.open_port()
        os.write(fd, b"cmd")
        self.assertEqual(self.pi.recv(100), b"cmd")

    def stale_then_fresh(self, opener):
        for i in range(0, 2000, 20):
            self.pi.sendall(b"".join(frame(i + k) for k in range(20)))
            time.sleep(0.02)
        fd = opener()
        n, out = 5000, b""
        for _ in range(60):
            self.pi.sendall(b"".join(frame(n + k) for k in range(20)))
            n += 20
            out += self.read_for(fd, 0.02)
        out += self.read_for(fd, 1)
        return counters(out), n

    def test_reader_returning_sees_fresh_contiguous_data(self):
        got, n = self.stale_then_fresh(self.open_port)
        self.assertTrue(got)
        self.assertGreaterEqual(got[0], 1900)                # nothing from long before the open
        fresh = [g for g in got if g >= 5000]
        self.assertLess(fresh[0], 5200)                      # live again within 0.2 s
        self.assertEqual(fresh, list(range(fresh[0], n)))    # then no holes

    def test_rx_only_reader_recovers(self):
        """No command is ever sent up: reading alone must bring the port back."""
        got, n = self.stale_then_fresh(self.open_port)
        self.assertEqual(got[-1], n - 1)

    def test_ctrl_c_exits_zero_and_removes_link(self):
        link = os.path.join(self.home.name, "nucleo-serial")
        self.assertTrue(os.path.islink(link))
        self.p.send_signal(signal.SIGINT)
        self.assertEqual(self.p.wait(5), 0, self.text())
        self.assertFalse(os.path.islink(link))

    def test_exit_keeps_a_link_owned_by_another_bridge(self):
        link = os.path.join(self.home.name, "nucleo-serial")
        os.remove(link)
        os.symlink("/dev/ttys999", link)
        self.p.send_signal(signal.SIGINT)
        self.p.wait(5)
        self.assertEqual(os.readlink(link), "/dev/ttys999")

    def test_pi_disconnect_ends_the_bridge(self):
        self.pi.close()
        self.p.wait(5)
        self.assertIn("Pi closed", self.text())


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""A lab must get back the ports it had when one of its services restarts."""

import asyncio
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import steady_ports  # noqa: E402
from case_study import lab  # noqa: E402
from cluster import cluster, stop  # noqa: E402

LINUX = Path("/proc/sys/net/ipv4/ip_local_port_range")


def handed_out() -> range:
    """The ports this system gives to a program that does not name one."""
    if LINUX.exists():
        first, last = LINUX.read_text(encoding="ascii").split()
    else:
        names = [f"net.inet.ip.portrange.{end}" for end in ("first", "last")]
        first, last = subprocess.run(
            ["sysctl", "-n", *names], capture_output=True, text=True, check=True
        ).stdout.split()
    return range(int(first), int(last) + 1)


class Ports(unittest.TestCase):
    def test_no_port_is_one_the_system_hands_out(self):
        system = handed_out()
        self.assertFalse(set(steady_ports.PORTS) & set(system), system)

    def test_a_port_is_given_once(self):
        given = [steady_ports.free_port() for _ in range(200)]
        self.assertEqual(len(set(given)), 200)
        self.assertLessEqual(set(given), set(steady_ports.PORTS))

    def test_a_port_in_use_is_passed_over(self):
        with socket.socket() as held:
            port = steady_ports.free_port()
            held.bind(("127.0.0.1", port))
            held.listen()
            self.assertFalse(steady_ports.is_free(port))
        self.assertTrue(steady_ports.is_free(steady_ports.free_port()))

    def test_running_out_is_an_error(self):
        with self.assertRaisesRegex(RuntimeError, "no free port"):
            steady_ports.free_port(range(0))


class Labs(unittest.IsolatedAsyncioTestCase):
    async def test_the_fault_a_taken_port_stops_the_restarted_service(self):
        async with cluster() as c:
            await stop(c.broker)
            with socket.socket() as other:
                other.bind(("127.0.0.1", c.broker_port))
                other.listen()
                with self.assertRaisesRegex(RuntimeError, "unexpected service exit"):
                    await c.start_broker()

    async def test_services_restart_on_ports_kept_for_their_lab(self):
        steady_ports.keep()
        steady_ports.keep()
        async with lab() as one, lab() as two:
            ports = [p for c in (one, two) for p in (c.receiver_port, c.broker_port)]
            self.assertEqual(len(set(ports)), 4)
            self.assertLessEqual(set(ports), set(steady_ports.PORTS))
            await asyncio.gather(one.restart(), two.restart())
            await one.submit("assigned", slots=2)
            again = [p for c in (one, two) for p in (c.receiver_port, c.broker_port)]
            self.assertEqual(ports, again)


class Launcher(unittest.TestCase):
    def run_script(self, text: str, *args: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "beside.py").write_text("NAME = 'beside'\n")
            script = Path(folder) / "script.py"
            script.write_text(text)
            return subprocess.run(
                [sys.executable, "-B", HERE / "steady_ports.py", script, *args],
                capture_output=True,
                text=True,
            )

    def test_a_script_runs_as_it_would_alone(self):
        done = self.run_script(
            "import sys, beside\n"
            "if __name__ == '__main__':\n"
            "    print(beside.NAME, sys.argv[1:], sys.path[0] == __file__[:-10])\n"
            "    sys.exit(3)\n",
            "verify",
            "--expected-root",
        )
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertEqual(done.stdout, "beside ['verify', '--expected-root'] True\n")

    def test_a_script_gets_labs_with_kept_ports(self):
        done = self.run_script(
            "import sys\n"
            f"sys.path.insert(0, {str(HERE)!r})\n"
            "import cluster, pathlib, tempfile\n"
            "with tempfile.TemporaryDirectory() as t:\n"
            "    c = cluster.Cluster(pathlib.Path(t) / 'c', 60000, 1)\n"
            "    print(c.receiver_port, c.broker_port)\n"
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(re.fullmatch(r"\d+ \d+\n", done.stdout), done.stdout)
        for port in map(int, done.stdout.split()):
            self.assertIn(port, steady_ports.PORTS)

    def test_a_missing_script_is_refused(self):
        for args in ([], ["verify", "script.py"]):
            done = subprocess.run(
                [sys.executable, "-B", HERE / "steady_ports.py", *args],
                capture_output=True,
                text=True,
            )
            self.assertEqual(done.returncode, 2, args)
            self.assertIn("usage", done.stderr)


if __name__ == "__main__":
    unittest.main()

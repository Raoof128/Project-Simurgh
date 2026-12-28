"""Run a lab check with two ports kept for each lab.

A lab restarts its services on the ports they had before. The system chose those ports,
so between the stop and the restart it can give one to another lab, and the service ends
with "address already in use". The published packs hash cluster.py, so it stays as it is.
It uses a port that it finds already set, and this file sets both from a range that Linux,
macOS and Windows do not hand out by default. Two separate runs on one computer can still
pick the same port, though neither will take one that is in use.

    python3.12 -B tools/assurance-queue/steady_ports.py SCRIPT [ARGUMENTS]
"""

import random
import runpy
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import cluster
finally:
    sys.path.remove(str(HERE))
if Path(cluster.__file__).resolve() != HERE / "cluster.py":
    raise ImportError("unexpected cluster module")

PORTS = range(20000, 30000)
_given: set[int] = set()
_provision = cluster.Cluster.__init__


def is_free(port: int) -> bool:
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def free_port(ports: range = PORTS) -> int:
    """A free port that this process has not given out before."""
    for port in random.sample(ports, len(ports)):
        if port not in _given and is_free(port):
            _given.add(port)
            return port
    raise RuntimeError("no free port for a lab")


def _with_ports(self: cluster.Cluster, *args, **kwargs) -> None:
    _provision(self, *args, **kwargs)
    self.receiver_port, self.broker_port = free_port(), free_port()


def keep() -> None:
    """Give every lab made from now on its own two ports. Calling it again changes nothing."""
    cluster.Cluster.__init__ = _with_ports


def main() -> None:
    if len(sys.argv) < 2 or not sys.argv[1].endswith(".py"):
        print("usage: steady_ports.py SCRIPT [ARGUMENTS]", file=sys.stderr)
        sys.exit(2)
    keep()
    script = Path(sys.argv[1]).resolve()
    sys.argv = sys.argv[1:]
    sys.path[0] = str(script.parent)
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()

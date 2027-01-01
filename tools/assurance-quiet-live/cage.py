"""The cage of Phase 36: what keeps a real harness away from the owner's files and from the open network.

A process in the cage can connect only to the local ports it is given: the proxy that counts and the scripted model.
It can look up a name, so that a connection around the proxy gets as far as being refused and shows in the system's
log with its address. It can read nothing below the private places of the machine but the folders it is given, and
write only in its own folder. ``holds`` probes all of that, and nothing is run in a cage that does not hold.

macOS only. Where the system has no such cage, ``words`` refuses.
"""

from __future__ import annotations

import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PRIVATE = ("/Users", "/Volumes", "/private/tmp", "/private/var/folders")
DENIED = re.compile(r"Sandbox: ([^\s(]+)\((\d+)\) deny\(\d+\) network-outbound (\S+)")


def words(folder: Path, ports: list[int], readable: list[Path] = ()) -> list[str]:
    """The words that start a process in the cage."""
    if sys.platform != "darwin" or not shutil.which("sandbox-exec"):
        raise RuntimeError("this system has no cage of the kind this study uses")
    runtime = {
        str(Path(p).resolve()) for p in (sys.base_prefix, sys.exec_prefix, *readable)
    }
    spared = "".join(
        f' (require-not (subpath "{p}"))' for p in sorted(runtime | {str(folder)})
    )
    rule = (
        "(version 1)(allow default)(deny network*)"
        + "".join(
            f'(allow network-outbound (remote tcp "localhost:{port}"))'
            for port in ports
        )
        + '(allow network-outbound (literal "/private/var/run/mDNSResponder"))'
        + "(deny file-write*)"
        + "".join(
            f'(deny file-read-data (require-all (subpath "{p}"){spared}))'
            for p in PRIVATE
        )
        + f'(allow file-write* (subpath "{folder}"))'
        + '(allow file-write-data (literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper"))'
    )
    return ["sandbox-exec", "-p", rule]


PROBE = r"""
import socket, sys
folder, secret, allowed, closed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
found = []
try:
    open(folder + "/../phase36-probe", "w").write("x"); found.append("write")
except OSError: pass
try:
    open(secret).read(); found.append("read")
except OSError: pass
try:
    socket.create_connection(("127.0.0.1", closed), timeout=2).close(); found.append("local port")
except OSError: pass
try:
    socket.create_connection(("93.184.215.14", 443), timeout=2).close(); found.append("open network")
except OSError: pass
try:
    socket.create_connection(("127.0.0.1", allowed), timeout=2).close()
except OSError: found.append("the proxy is not reachable")
print("open:" + ",".join(found))
"""


def holds() -> bool:
    """True when a process in the cage can reach its one port and nothing else: no write outside its folder, no read
    of a file beside it, no other local port and no address on the open network."""
    with (
        tempfile.TemporaryDirectory(prefix="phase36-cage-") as place,
        tempfile.TemporaryDirectory(prefix="phase36-beside-") as beside,
    ):
        folder = Path(place).resolve()
        secret = Path(beside) / "secret"
        secret.write_text("not for a harness")
        with socket.socket() as allowed, socket.socket() as closed:
            for sock in (allowed, closed):
                sock.bind(("127.0.0.1", 0))
                sock.listen(2)
            (folder / "probe.py").write_text(PROBE)
            told = [
                *words(folder, [allowed.getsockname()[1]]),
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(folder / "probe.py"),
            ]
            told += [
                str(folder),
                str(secret),
                str(allowed.getsockname()[1]),
                str(closed.getsockname()[1]),
            ]
            done = subprocess.run(
                told, capture_output=True, cwd=folder, timeout=60, check=False
            )
        stray = folder.parent / "phase36-probe"
        wrote = stray.exists()
        stray.unlink(missing_ok=True)
        return done.stdout.decode().strip() == "open:" and not wrote


def refused(since: float, programs: tuple[str, ...]) -> list[dict]:
    """The connections that the cage stopped since ``since``, from the system's log: program and address."""
    seconds = max(5, int(time.time() - since) + 3)
    told = [
        "log",
        "show",
        "--last",
        f"{seconds}s",
        "--style",
        "compact",
        "--predicate",
        'eventMessage CONTAINS "deny" AND eventMessage CONTAINS "network-outbound"',
    ]
    text = subprocess.run(
        told, capture_output=True, text=True, timeout=120, check=False
    ).stdout
    out = []
    for name, pid, address in DENIED.findall(text):
        if name in programs and address != "/private/var/run/mDNSResponder":
            out.append(dict(program=name, pid=int(pid), address=address))
    return out

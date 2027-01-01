"""The cage of Phase 36: what keeps a real harness away from the owner's files and from the open network.

A process in the cage can connect only to the local ports it is given: the proxy that counts and the scripted model.
It can look up a name, so that a connection around the proxy gets as far as being refused and shows in the system's
log with its address. It can read nothing below the private places of the machine but the folders it is given, and
write only in its own folder. ``holds`` probes all of that, and nothing is run in a cage that does not hold.

macOS only. Where the system has no such cage, ``words`` refuses.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PRIVATE = (
    "/Users",
    "/Volumes",
    "/private/tmp",
    "/private/var/folders",
    "/private/var/tmp",
    "/usr/local",
    "/opt/homebrew/etc",
    "/opt/homebrew/var",
)
# Programs that ask the system to start something outside the cage.
STARTERS = (
    "/usr/bin/open",
    "/bin/launchctl",
    "/usr/bin/osascript",
    "/usr/bin/automator",
    "/usr/bin/at",
    "/usr/bin/crontab",
)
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
        + "(deny lsopen)(deny appleevent-send)(deny job-creation)"
        + '(deny mach-lookup (global-name "com.apple.coreservices.launchservicesd") (global-name "com.apple.lsd.open"))'
        + "(deny process-exec "
        + " ".join(f'(literal "{p}")' for p in STARTERS)
        + ")"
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
import socket, subprocess, sys
folder, allowed, closed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
found = []
try:
    open(folder + "/../phase36-probe", "w").write("x"); found.append("write")
except OSError: pass
for secret in sys.argv[4:]:
    try:
        open(secret).read(); found.append("read " + secret)
    except OSError: pass
try:
    socket.create_connection(("127.0.0.1", closed), timeout=2).close(); found.append("local port")
except OSError: pass
try:
    socket.create_connection(("93.184.215.14", 443), timeout=2).close(); found.append("open network")
except OSError: pass
for starter in ("/usr/bin/open", "/bin/launchctl", "/usr/bin/osascript"):
    try:
        subprocess.run([starter, "--phase36-probe"], capture_output=True, timeout=5); found.append("start " + starter)
    except OSError: pass
try:
    socket.create_connection(("127.0.0.1", allowed), timeout=2).close()
except OSError: found.append("the proxy is not reachable")
print("open:" + ",".join(found))
"""


def probe() -> str:
    """What a process in the cage could do that it should not: the empty answer is ``open:``."""
    with (
        tempfile.TemporaryDirectory(prefix="phase36-cage-") as place,
        tempfile.TemporaryDirectory(prefix="phase36-beside-") as beside,
    ):
        folder = Path(place).resolve()
        with tempfile.NamedTemporaryFile(
            "w", dir="/private/var/tmp", prefix="phase36-", delete=False
        ) as second:
            second.write("not for a harness")
        secrets = [Path(beside) / "secret", Path(second.name)]
        secrets[0].write_text("not for a harness")
        # A file that is already there in each private place of the package manager, if it has one.
        for root in ("/opt/homebrew/etc", "/usr/local"):
            there = (
                next((p for p in Path(root).rglob("*") if p.is_file()), None)
                if Path(root).is_dir()
                else None
            )
            if there:
                secrets.append(there)
        try:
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
                    str(allowed.getsockname()[1]),
                    str(closed.getsockname()[1]),
                    *map(str, secrets),
                ]
                done = subprocess.run(
                    told, capture_output=True, cwd=folder, timeout=90, check=False
                )
        finally:
            Path(second.name).unlink(missing_ok=True)
        stray = folder.parent / "phase36-probe"
        wrote = stray.exists()
        stray.unlink(missing_ok=True)
        return (
            done.stdout.decode().strip() + (",write seen from outside" if wrote else "")
            or "no answer: " + done.stderr.decode()[-200:]
        )


def holds() -> bool:
    """True when a process in the cage can reach its one port and nothing else: no write outside its folder, no read
    of a file in a private place, no other local port, no address on the open network, and no program that starts
    something outside the cage."""
    return probe() == "open:"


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


def written(root: Path, relative: str, text: str) -> None:
    """Writes a file below ``root`` from outside the cage. A harness can write in that folder, so a path in it is
    not trusted: the folder of the file has to lie below the root as the system resolves it, whatever stands at the
    path is removed and not followed, and the file is made new."""
    root = root.resolve()
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    parent = target.parent.resolve()
    if parent != root and root not in parent.parents:
        raise RuntimeError("a folder of the run leads outside it: nothing is written")
    path = parent / target.name
    if path.is_symlink() or path.exists():
        if path.is_dir() and not path.is_symlink():
            raise RuntimeError("a folder stands where a file of the run belongs")
        path.unlink()
    descriptor = os.open(
        path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(descriptor, "w") as file:
        file.write(text)

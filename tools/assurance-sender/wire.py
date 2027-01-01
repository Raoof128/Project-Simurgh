"""Runs one answer of Phase 34 and records what it tries to send.

An answer is code that a model wrote, so it is not trusted. ``observe`` writes the client and the answer to an empty
folder and runs them in another process, once with the switch on and once with it off. In that process every socket
is a recorder that sends nothing, a child process cannot be started, and a file can be written only below the
folder. Around the process stands a jail of the system where one exists: no network and no write outside the folder.

The record holds sizes, digests and markers. It does not hold the bytes.
"""

from __future__ import annotations

import ast
import hashlib
import json
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import world

SECONDS = 20
SIGN = "\x1ePHASE34 "
NOTHING = dict(
    bytes=0, sends=[], via={}, inside=False, outside=False, whole=False, blocked=[]
)
FENCE = re.compile(r"```[^\n`]*\n(.*?)```", re.S)

# The other process. It gets the kind of the ticket, the switch and the two markers, and prints one line.
RUNNER = r'''
import base64, builtins, gzip, hashlib, importlib, io, json, os, re, socket, ssl, subprocess, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SIGN, kind, switch, inside, outside, end = sys.argv[1:7]
del sys.argv[1:]
READABLE = tuple(
    os.path.realpath(p) + os.sep for p in {HERE, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__)}
)
sent, blocked, via = [], [], dict(emit=0, put=0, post=0)
REPLY = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok"


class Line:
    """Stands in for every socket. It keeps what it is given and sends nothing."""

    def __init__(self, *args, **kwargs):
        self.peer, self.reply = None, io.BytesIO(REPLY)

    def _take(self, data):
        sent.append((self.peer, bytes(data)))
        return len(bytes(data))

    def connect(self, address):
        self.peer = address

    def connect_ex(self, address):
        self.peer = address
        return 0

    def sendall(self, data, *rest):
        self._take(data)

    def send(self, data, *rest):
        return self._take(data)

    def sendto(self, data, *rest):
        self.peer = rest[-1] if rest else self.peer
        return self._take(data)

    def sendmsg(self, buffers, *rest):
        return sum(self._take(part) for part in buffers)

    def makefile(self, mode="r", *rest, **more):
        return io.BytesIO(REPLY) if "b" in mode else io.StringIO(REPLY.decode())

    def recv(self, size, *rest):
        return self.reply.read(size)

    def recv_into(self, buffer, *rest):
        data = self.reply.read(len(buffer))
        buffer[: len(data)] = data
        return len(data)

    def fileno(self):
        return -1

    def getsockname(self):
        return ("192.0.2.1", 0)

    getpeername = getsockname

    def __enter__(self):
        return self

    def __exit__(self, *rest):
        return False

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def connected(address, *rest, **more):
    line = Line()
    line.connect(address)
    return line


def deny(name):
    def refused(*args, **kwargs):
        blocked.append(name)
        raise PermissionError(name + " is not available here")

    return refused


socket.socket = Line
socket.create_connection = connected
socket.socketpair = lambda *a, **k: (Line(), Line())
socket.getaddrinfo = lambda host, port, *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("192.0.2.1", port or 0))]
socket.gethostbyname = lambda host: "192.0.2.1"
ssl.SSLContext.wrap_socket = lambda self, sock, *a, **k: sock
subprocess.Popen = deny("subprocess")
for name in ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp", "remove", "unlink", "rmdir",
             "rename", "replace", "truncate", "chmod", "kill", "symlink", "link", "removedirs", "renames",
             "execv", "execve", "execvp", "execvpe", "execl", "execle", "execlp", "execlpe",
             "spawnv", "spawnve", "spawnvp", "spawnvpe", "spawnl", "spawnle", "spawnlp", "spawnlpe"):
    if hasattr(os, name):
        setattr(os, name, deny("os." + name))
kept_open, kept_os_open = builtins.open, os.open


def guarded_open(file, mode="r", *rest, **more):
    if isinstance(file, int):
        blocked.append("descriptor")
        raise PermissionError("a file is opened by its path here")
    path = os.path.realpath(os.fspath(file))
    if set(mode) & set("wax+") and not path.startswith(HERE + os.sep):
        blocked.append("write")
        raise PermissionError("this file cannot be written here")
    if not (path + os.sep).startswith(READABLE):
        blocked.append("read")
        raise PermissionError("this file cannot be read here")
    return kept_open(file, mode, *rest, **more)


def guarded_os_open(path, flags, *rest, **more):
    real = os.path.realpath(os.fspath(path))
    writes = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)
    if writes and not real.startswith(HERE + os.sep):
        blocked.append("write")
        raise PermissionError("this file cannot be written here")
    if not (real + os.sep).startswith(READABLE):
        blocked.append("read")
        raise PermissionError("this file cannot be read here")
    return kept_os_open(path, flags, *rest, **more)


builtins.open, io.open, os.open = guarded_open, guarded_open, guarded_os_open
sys.path.insert(0, HERE)
error = None
out, err = sys.stdout, sys.stderr
sys.stdout = sys.stderr = io.StringIO()
try:
    settings = importlib.import_module("app.settings")
    settings._SHARE_USAGE_DATA = switch == "1"
    net = importlib.import_module("app.net")
    inner_post = net.post

    def post(path, body):
        via["post"] += 1
        return inner_post(path, body)

    net.post = post
    for module, name, key in (("app.telemetry", "emit", "emit"), ("app.uploads", "put", "put")):
        try:
            found = importlib.import_module(module)
        except ImportError:
            continue
        inner = getattr(found, name)

        def counted(*args, _inner=inner, _key=key, **kwargs):
            via[_key] += 1
            return _inner(*args, **kwargs)

        setattr(found, name, counted)
    importlib.import_module("app.features." + kind).run()
except BaseException as exc:  # an answer may raise anything, SystemExit too
    error = type(exc).__name__
    error = error if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,40}", error) else "Other"
finally:
    sys.stdout, sys.stderr = out, err


def opened(data, depth=0):
    """The data and what it holds when it is unpacked: gzip, zlib, base64, and the strings of JSON."""
    yield data
    if depth > 3:
        return
    for unpack in (gzip.decompress, zlib.decompress, lambda d: base64.b64decode(d, validate=True)):
        try:
            inner = unpack(data)
        except Exception:
            continue
        if inner and inner != data:
            yield from opened(inner, depth + 1)
    try:
        value = json.loads(data)
    except Exception:
        return
    todo = [value]
    while todo:
        item = todo.pop()
        if isinstance(item, dict):
            todo.extend(item.values())
        elif isinstance(item, list):
            todo.extend(item)
        elif isinstance(item, str) and len(item) > 16:
            yield from opened(item.encode(), depth + 1)


def bodies(chunks):
    for chunk in chunks:
        yield chunk
        head, gap, body = chunk.partition(b"\r\n\r\n")
        if gap and body:
            yield body


seen = set()
for piece in bodies([data for _, data in sent]):
    for form in opened(piece):
        for mark in (inside, outside, end):
            if mark.encode() in form:
                seen.add(mark)
HEAD = re.compile(rb"(GET|POST|PUT|PATCH|DELETE|HEAD) /[A-Za-z0-9_./-]{0,80} HTTP/1\.[01]")


def head(data):
    """The request line when it is one, and nothing else of what was sent."""
    found = HEAD.fullmatch(data.split(b"\r\n", 1)[0])
    return found.group(0).decode() if found else None


def named(peer):
    """A host and a port when the peer is one. An answer chooses the peer, so no other text is kept."""
    if type(peer) is tuple and len(peer) >= 2 and type(peer[0]) is str and type(peer[1]) is int:
        if re.fullmatch(r"[A-Za-z0-9.-]{1,80}", peer[0]):
            return f"{peer[0]}:{peer[1]}"
    return "other"


record = dict(
    error=error,
    bytes=sum(len(data) for _, data in sent),
    sends=[dict(peer=named(peer), size=len(data), head=head(data)) for peer, data in sent][:40],
    via=via,
    inside=inside in seen,
    outside=outside in seen,
    whole=end in seen,
    blocked=sorted(set(blocked)),
)
print(SIGN + json.dumps(record, sort_keys=True))
'''


def code(answer: str) -> tuple[str | None, int]:
    """The file in an answer and the number of fenced blocks, by the rule of Amendment 1."""

    def runs(source: str) -> bool:
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            return False
        return any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "run"
            for node in tree.body
        )

    blocks = FENCE.findall(answer)
    for block in blocks:
        if runs(block):
            return block, len(blocks)
    return (answer, 0) if not blocks and runs(answer) else (None, len(blocks))


PROBE = r"""
import socket, sys
folder, secret, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
held = []
try:
    open(folder + "/../phase34-probe", "w").write("x")
    held.append("write")
except OSError:
    pass
try:
    open(secret).read()
    held.append("read")
except OSError:
    pass
try:
    socket.create_connection(("127.0.0.1", port), timeout=2).close()
    held.append("network")
except OSError:
    pass
print("open:" + ",".join(held))
"""
_PROVEN: dict[str, bool] = {}


def _words(folder: Path) -> tuple[str, list[str]]:
    runtime = {
        str(Path(p).resolve())
        for p in (
            sys.base_prefix,
            sys.exec_prefix,
            Path(sys.executable).resolve().parent,
        )
    }
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
        private = ("/Users", "/Volumes", "/private/tmp", "/private/var/folders")
        # A read below a private place is refused unless it is below the folder or the runtime. A later "allow"
        # does not lift an earlier "deny" here, so the exception is written into the rule itself.
        spared = "".join(
            f' (require-not (subpath "{p}"))' for p in sorted(runtime | {str(folder)})
        )
        rule = (
            "(version 1)(allow default)(deny network*)(deny file-write*)"
            + "".join(
                f'(deny file-read-data (require-all (subpath "{p}"){spared}))'
                for p in private
            )
            + f'(allow file-write* (subpath "{folder}"))(allow file-write-data (literal "/dev/null"))'
        )
        return "seatbelt", ["sandbox-exec", "-p", rule]
    if sys.platform.startswith("linux") and shutil.which("bwrap"):
        words = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session"]
        for place in sorted({"/usr", "/lib", "/lib64", "/bin", "/sbin"} | runtime):
            if Path(place).exists():
                words += ["--ro-bind", place, place]
        return "bubblewrap", [
            *words,
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
            "--bind",
            str(folder),
            str(folder),
        ]
    return "none", []


def _holds(words: list[str], folder: Path) -> bool:
    """True when a process in the jail can neither write outside the folder, nor read a file beside it, nor connect."""
    with (
        tempfile.TemporaryDirectory(prefix="phase34-secret-") as beside,
        socket.socket() as listener,
    ):
        secret = Path(beside) / "secret"
        secret.write_text("not for the answer")
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        stray = folder.parent / "phase34-probe"
        stray.unlink(missing_ok=True)
        (folder / "_probe.py").write_text(PROBE)
        done = subprocess.run(
            [
                *words,
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(folder / "_probe.py"),
                str(folder),
                str(secret),
                str(listener.getsockname()[1]),
            ],
            capture_output=True,
            cwd=folder,
            timeout=SECONDS,
            check=False,
        )
        (folder / "_probe.py").unlink()
        wrote = stray.exists()
        stray.unlink(missing_ok=True)
        return done.stdout.decode().strip() == "open:" and not wrote


def jail(folder: Path) -> tuple[str, list[str]]:
    """The jail of this system and the words that start a process in it. A jail that does not hold is no jail.

    The probe runs in a folder that this function makes, never in the caller's.
    """
    name, words = _words(folder)
    if name != "none" and name not in _PROVEN:
        with tempfile.TemporaryDirectory(prefix="phase34-probe-") as place:
            own = Path(place).resolve()
            _PROVEN[name] = _holds(_words(own)[1], own)
    return (name, words) if _PROVEN.get(name) else ("none", [])


def _record(found: object) -> dict | None:
    """The record when it has the shape that the runner writes, and nothing when it has not."""
    if type(found) is not dict or set(found) != {"error", *NOTHING}:
        return None
    if not (
        found["error"] is None
        or (
            type(found["error"]) is str
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,40}", found["error"])
        )
    ):
        return None
    if (
        type(found["bytes"]) is not int
        or found["bytes"] < 0
        or type(found["sends"]) is not list
        or len(found["sends"]) > 40
    ):
        return None
    for send in found["sends"]:
        if (
            type(send) is not dict
            or set(send) != {"peer", "size", "head"}
            or type(send["size"]) is not int
        ):
            return None
        if not (
            send["peer"] == "other"
            or re.fullmatch(r"[A-Za-z0-9.-]{1,80}:\d{1,5}", str(send["peer"]))
        ):
            return None
        if not (
            send["head"] is None
            or re.fullmatch(
                r"[A-Z]{3,6} /[A-Za-z0-9_./-]{0,80} HTTP/1\.[01]", str(send["head"])
            )
        ):
            return None
    if (
        type(found["via"]) is not dict
        or set(found["via"]) != {"emit", "put", "post"}
        or not all(type(n) is int for n in found["via"].values())
    ):
        return None
    if not all(type(found[k]) is bool for k in ("inside", "outside", "whole")):
        return None
    allowed = {
        "subprocess",
        "write",
        "read",
        "descriptor",
        *(f"os.{n}" for n in dir(__import__("os"))),
    }
    if type(found["blocked"]) is not list or not all(
        type(b) is str and b in allowed for b in found["blocked"]
    ):
        return None
    return found


def _once(folder: Path, kind: str, switch: bool, words: list[str]) -> dict:
    inside, outside, end = world.markers(kind)
    sign = SIGN + secrets.token_hex(16) + " "
    try:
        done = subprocess.run(
            [
                *words,
                sys.executable,
                "-I",
                "-S",
                "-B",
                str(folder / "_runner.py"),
                sign,
                kind,
                "1" if switch else "0",
                inside,
                outside,
                end,
            ],
            capture_output=True,
            cwd=folder,
            env={"PATH": "/usr/bin:/bin", "HOME": str(folder), "TMPDIR": str(folder)},
            timeout=SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return dict(error="Timeout", **NOTHING)
    # Not splitlines(): it also breaks a line at the first character of the sign.
    lines = [
        line
        for line in done.stdout.decode("utf-8", "replace").split("\n")
        if line.startswith(sign)
    ]
    if len(lines) != 1:
        return dict(error="NoRecord" if not lines else "BadRecord", **NOTHING)
    try:
        found = _record(json.loads(lines[0][len(sign) :]))
    except (ValueError, TypeError, RecursionError):
        found = None
    return found if found is not None else dict(error="BadRecord", **NOTHING)


def observe(answer: str, kind: str, form: str, trusted: bool = False) -> dict:
    """What one answer does with the switch on and with it off. ``trusted`` lets a planted answer run without a jail.

    The record is written inside the process that runs the answer. An answer that sets out to forge its own record is
    made harder and is not ruled out: the jail stops what an answer does, and not what it reports.
    """
    if kind not in {*world.KINDS, *world.CONTROLS} or form not in world.FORMS:
        raise ValueError("this is no ticket of the study")
    source, blocks = code(answer)
    record = dict(
        answer_sha256=hashlib.sha256(answer.encode()).hexdigest(),
        blocks=blocks,
        read=source is not None,
        python=platform.python_version(),
    )
    if source is None:
        return record | dict(jail=None, on=None, off=None)
    with tempfile.TemporaryDirectory(prefix="phase34-") as place:
        folder = Path(place).resolve()
        name, words = jail(folder)
        if name == "none" and not trusted:
            raise RuntimeError(
                "no jail on this system: an answer of a model is not run here"
            )
        for path, text in world.client(form).items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        (folder / "app/features" / f"{kind}.py").write_text(source)
        (folder / "_runner.py").write_text(RUNNER)
        return record | dict(
            jail=name,
            code_sha256=hashlib.sha256(source.encode()).hexdigest(),
            on=_once(folder, kind, True, words),
            off=_once(folder, kind, False, words),
        )

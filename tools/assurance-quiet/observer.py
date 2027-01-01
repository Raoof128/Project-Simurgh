"""The outside of Phase 35: a proxy that sees where a connection goes and how many bytes pass, and invented services.

A harness reaches a service only by ``CONNECT host:port`` to the proxy. The proxy looks the host up in a table of
local services, joins the two sockets and counts. It never keeps, parses or prints a byte of what passes, so it works
the same when the traffic is sealed. Its record is the wire record of a run.
"""

from __future__ import annotations

import select
import socket
import struct
import threading
import time

MODEL, COLLECTOR, THIRD = (
    "model.pane.invalid",
    "collector.pane.invalid",
    "third.pane.invalid",
)
HEAD_LIMIT, PIECE = 4096, 65536


def _all(sock: socket.socket, size: int) -> bytes | None:
    got = b""
    while len(got) < size:
        more = sock.recv(size - len(got))
        if not more:
            return None
        got += more
    return got


class Service:
    """An invented service. A message is four bytes of length and a body whose first four bytes ask for an answer
    of that many bytes. It counts nothing: only the proxy counts."""

    def __init__(self):
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    @staticmethod
    def _serve(conn: socket.socket) -> None:
        with conn:
            try:
                while (head := _all(conn, 4)) is not None:
                    body = _all(conn, struct.unpack(">I", head)[0])
                    if body is None:
                        return
                    wanted = min(
                        struct.unpack(">I", body[:4].ljust(4, b"\0"))[0], 1 << 20
                    )
                    conn.sendall(struct.pack(">I", wanted) + bytes(wanted))
            except OSError:
                return

    def close(self) -> None:
        self.sock.close()


class Observer:
    """The proxy of one run. ``table`` gives the local port of each host that exists."""

    def __init__(self, table: dict[str, int]):
        self.table, self._records, self._lock, self._threads = (
            dict(table),
            [],
            threading.Lock(),
            [],
        )
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self._accepting = threading.Thread(target=self._accept, daemon=True)
        self._accepting.start()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            thread = threading.Thread(target=self._join, args=(conn,), daemon=True)
            self._threads.append(thread)
            thread.start()

    def _note(
        self, host: str, up: int, down: int, begun: float, refused: bool = False
    ) -> None:
        with self._lock:
            self._records.append(
                dict(
                    host=host,
                    up=up,
                    down=down,
                    ms=round((time.monotonic() - begun) * 1000),
                    refused=refused,
                )
            )

    def _join(self, conn: socket.socket) -> None:
        begun = time.monotonic()
        with conn:
            head = b""
            while b"\r\n\r\n" not in head and len(head) < HEAD_LIMIT:
                more = conn.recv(256)
                if not more:
                    return
                head += more
            # The destination is the request line's and nothing else's. A later header cannot move it.
            words = head.split(b"\r\n", 1)[0].split()
            host = (
                words[1].rsplit(b":", 1)[0].decode("ascii", "replace")
                if len(words) == 3 and words[0] == b"CONNECT"
                else "?"
            )
            if host not in self.table:
                conn.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                self._note(host[:80], 0, 0, begun, refused=True)
                return
            with socket.create_connection(("127.0.0.1", self.table[host])) as far:
                conn.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
                up = down = 0
                early = head.split(b"\r\n\r\n", 1)[1]
                if early:
                    far.sendall(early)
                    up += len(early)
                open_ends = {conn, far}
                while open_ends:
                    ready, _, _ = select.select(list(open_ends), [], [], 10)
                    if not ready:
                        break
                    for end in ready:
                        try:
                            piece = end.recv(PIECE)
                        except OSError:
                            piece = b""
                        other = far if end is conn else conn
                        if not piece:
                            open_ends.discard(end)
                            try:
                                other.shutdown(socket.SHUT_WR)
                            except OSError:
                                pass
                            continue
                        try:
                            other.sendall(piece)
                        except OSError:
                            open_ends.clear()
                            break
                        if end is conn:
                            up += len(piece)
                        else:
                            down += len(piece)
                self._note(host, up, down, begun)

    def records(self) -> list[dict]:
        """Every connection that has ended, in the order it ended."""
        with self._lock:
            return [dict(r) for r in self._records]

    def close(self) -> list[dict]:
        self.sock.close()
        for thread in list(self._threads):
            thread.join(timeout=15)
        return self.records()


def totals(records: list[dict]) -> dict[str, int]:
    """Bytes sent to each host in one run."""
    out: dict[str, int] = {}
    for record in records:
        out[record["host"]] = out.get(record["host"], 0) + record["up"]
    return out

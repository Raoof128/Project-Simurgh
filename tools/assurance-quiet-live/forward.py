"""The proxy of Phase 36. It joins a harness to the host that it asks for, counts the bytes and keeps none.

It is the proxy of Phase 35 with one difference: a host that is not in its table of local services is a real host,
and the connection goes there. What passes is sealed by the harness and its maker's service between them, and this
file never looks at it.
"""

from __future__ import annotations

import ipaddress
import select
import socket
import threading
import time

HEAD_LIMIT, PIECE = 8192, 65536
PORT = 443


def public(host: str) -> str | None:
    """One address of a host on the open network. None if any of its addresses is local, private or reserved:
    the proxy stands outside the cage, and must not be a way from inside it to the machine or its network."""
    try:
        found = {
            info[4][0]
            for info in socket.getaddrinfo(host, PORT, type=socket.SOCK_STREAM)
        }
    except OSError:
        return None
    vetted = []
    for text in found:
        address = ipaddress.ip_address(text.split("%", 1)[0])
        address = getattr(address, "ipv4_mapped", None) or address
        if not address.is_global:
            return None
        vetted.append(str(address))
    return sorted(vetted, key=lambda a: (":" in a, a))[0] if vetted else None


class Forward:
    def __init__(self, local: dict[str, int] | None = None, open_network: bool = True):
        self.local, self.open_network = dict(local or {}), open_network
        self._records, self._lock, self._threads = [], threading.Lock(), []
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(128)
        self.port = self.sock.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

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
        self,
        host: str,
        port: int,
        up: int,
        down: int,
        begun: float,
        refused: str | None = None,
    ) -> None:
        with self._lock:
            self._records.append(
                dict(
                    host=host,
                    port=port,
                    up=up,
                    down=down,
                    ms=round((time.monotonic() - begun) * 1000),
                    refused=refused,
                )
            )

    def _join(self, conn: socket.socket) -> None:
        begun = time.monotonic()
        with conn:
            conn.settimeout(30)
            head = b""
            try:
                while b"\r\n\r\n" not in head and len(head) < HEAD_LIMIT:
                    more = conn.recv(1024)
                    if not more:
                        return
                    head += more
            except OSError:
                return
            words = head.split(b"\r\n", 1)[0].split()
            if len(words) != 3 or words[0] != b"CONNECT" or b":" not in words[1]:
                # Only a tunnel is joined. Anything else is noted by its first word and refused.
                conn.sendall(b"HTTP/1.1 405 Method Not Allowed\r\n\r\n")
                self._note(
                    "?" + words[0][:12].decode("ascii", "replace") if words else "?",
                    0,
                    0,
                    0,
                    begun,
                    "not a tunnel",
                )
                return
            name, _, number = words[1].decode("ascii", "replace").rpartition(":")
            host, port = name.lower()[:120], int(number) if number.isdigit() else 0
            try:
                if host in self.local:
                    far = socket.create_connection(
                        ("127.0.0.1", self.local[host]), timeout=20
                    )
                elif not self.open_network:
                    raise OSError("no such host here")
                elif port != PORT:
                    conn.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                    self._note(host, port, 0, 0, begun, "not port 443")
                    return
                else:
                    # The name is looked up once, and the connection goes to the address that was vetted.
                    address = public(host)
                    if address is None:
                        conn.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")
                        self._note(host, port, 0, 0, begun, "not a public address")
                        return
                    far = socket.create_connection((address, PORT), timeout=20)
            except OSError:
                conn.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
                self._note(host, port, 0, 0, begun, "no connection")
                return
            with far:
                conn.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
                up = down = 0
                early = head.split(b"\r\n\r\n", 1)[1]
                if early:
                    far.sendall(early)
                    up += len(early)
                ends = {conn, far}
                while ends:
                    ready, _, _ = select.select(list(ends), [], [], 60)
                    if not ready:
                        break
                    for end in ready:
                        try:
                            piece = end.recv(PIECE)
                        except OSError:
                            piece = b""
                        other = far if end is conn else conn
                        if not piece:
                            ends.discard(end)
                            try:
                                other.shutdown(socket.SHUT_WR)
                            except OSError:
                                pass
                            continue
                        try:
                            other.sendall(piece)
                        except OSError:
                            ends.clear()
                            break
                        if end is conn:
                            up += len(piece)
                        else:
                            down += len(piece)
                self._note(host, port, up, down, begun)

    def close(self) -> list[dict]:
        self.sock.close()
        for thread in list(self._threads):
            thread.join(timeout=20)
        with self._lock:
            return [dict(r) for r in self._records]

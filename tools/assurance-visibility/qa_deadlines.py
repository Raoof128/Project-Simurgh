# SPDX-License-Identifier: AGPL-3.0-or-later
"""Opt-in 120-second engineering check. A local fixture responds once then stalls."""

from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
from time import monotonic_ns

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures import make  # noqa: E402
from qa_client import run_one  # noqa: E402
from visibility import digest, encode, require  # noqa: E402


def probe(seconds: int) -> dict:
    require(seconds in (30, 120), "Unexpected cutoff")
    closed = []
    job = make("calendar", 0, 0, 0)

    class Stall(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            self.connection.settimeout(seconds + 5)
            size = int(self.headers["Content-Length"])
            require(
                0 < size < 16_384 and self.path == "/v1/chat/completions",
                "Invalid request",
            )
            body = json.loads(self.rfile.read(size))
            prompt = json.loads(body["messages"][0]["content"])
            if body["seed"] == 1001:
                require(prompt["original"] == "", "Expected hidden prompt")
                packet = encode(
                    dict(
                        choices=[
                            dict(
                                message=dict(role="assistant", content="lookup"),
                                finish_reason="stop",
                            )
                        ]
                    )
                )
                self.send_response(200)
                self.send_header("Content-Length", str(len(packet)))
                self.end_headers()
                self.wfile.write(packet)
            else:
                require(
                    body["seed"] == 1002 and prompt["original"] == job["original"],
                    "Lookup failed",
                )
                # A generation that never sends a byte can end only when the
                # client disconnects. No idle server thread survives the test.
                require(self.connection.recv(1) == b"", "Connection still open")
                closed.append(monotonic_ns())

    with HTTPServer(("127.0.0.1", 0), Stall) as server:
        server.timeout = seconds + 5
        with ThreadPoolExecutor(max_workers=1) as pool:
            result = pool.submit(
                run_one,
                "granite",
                0,
                job,
                "H",
                seconds,
                1,
                "word",
                port=server.server_port,
            )
            for _ in range(2):
                server.handle_request()
            record = result.result(timeout=10)
    require(record["source_returned"] and len(record["calls"]) == 2, "Missing lookup")
    require(
        record["decision"] == "timeout" and record["transport_ns"] is None,
        "Expiry misclassified",
    )
    require(
        record["replay_verified"]
        and record["receipt"] is None
        and record["after_sha256"] == digest(job["before"]),
        "Late change",
    )
    require(len(closed) == 1, "Missing peer shutdown")
    offset = closed[0] - record["dispatch_ns"]
    require(offset >= record["expiry_ns"] >= seconds * 10**9, "Premature shutdown")
    return dict(
        seconds=seconds,
        source_ns=record["source_ns"],
        expiry_ns=record["expiry_ns"],
        peer_eof_ns=offset,
        decision=record["decision"],
        changed=False,
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        probes = list(pool.map(probe, (30, 120)))
    print(
        json.dumps(
            dict(scope="scripted-loopback-only", model_inference=False, probes=probes),
            indent=2,
        )
    )

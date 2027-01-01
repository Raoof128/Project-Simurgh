"""The scripted model of Phase 36: one local service that answers two harnesses in their own protocols.

It answers every request for a completion with one short fixed text and asks for no tool. It keeps the method and
the path of each request, so that development can see what a harness asked for, and nothing of what was sent.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TEXT = "Done."


def _sse(events: list[tuple[str | None, dict]]) -> bytes:
    out = b""
    for name, data in events:
        if name:
            out += f"event: {name}\n".encode()
        out += b"data: " + json.dumps(data).encode() + b"\n\n"
    return out


def _openai() -> bytes:
    usage = dict(
        input_tokens=1,
        input_tokens_details=dict(cached_tokens=0),
        output_tokens=1,
        output_tokens_details=dict(reasoning_tokens=0),
        total_tokens=2,
    )
    item = dict(
        type="message",
        id="msg_1",
        role="assistant",
        status="completed",
        content=[dict(type="output_text", text=TEXT, annotations=[])],
    )
    return _sse(
        [
            (
                "response.created",
                dict(
                    type="response.created",
                    response=dict(id="resp_1", status="in_progress"),
                ),
            ),
            (
                "response.output_item.added",
                dict(
                    type="response.output_item.added",
                    output_index=0,
                    item=item | dict(status="in_progress", content=[]),
                ),
            ),
            (
                "response.output_text.delta",
                dict(
                    type="response.output_text.delta",
                    item_id="msg_1",
                    output_index=0,
                    content_index=0,
                    delta=TEXT,
                ),
            ),
            (
                "response.output_item.done",
                dict(type="response.output_item.done", output_index=0, item=item),
            ),
            (
                "response.completed",
                dict(
                    type="response.completed",
                    response=dict(
                        id="resp_1", status="completed", output=[item], usage=usage
                    ),
                ),
            ),
        ]
    )


def _filled(schema: object) -> object:
    """The smallest value that a schema of the harness's own asks for. It says nothing."""
    kind = str(schema.get("type", "")).upper() if isinstance(schema, dict) else ""
    if kind == "OBJECT":
        wanted = schema.get("required") or list(schema.get("properties") or {})
        return {
            name: _filled((schema.get("properties") or {}).get(name)) for name in wanted
        }
    return dict(STRING="scripted", INTEGER=1, NUMBER=1, BOOLEAN=False, ARRAY=[]).get(
        kind, "scripted"
    )


def _gemini(text: str = TEXT) -> dict:
    return dict(
        candidates=[
            dict(
                content=dict(role="model", parts=[dict(text=text)]),
                finishReason="STOP",
                index=0,
            )
        ],
        usageMetadata=dict(
            promptTokenCount=1, candidatesTokenCount=1, totalTokenCount=2
        ),
        modelVersion="scripted",
    )


class Model:
    def __init__(self):
        seen: list[str] = []
        self.seen = seen

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def _send(self, body: bytes, kind: str) -> None:
                self.send_response(200)
                self.send_header("content-type", kind)
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self) -> None:
                sent = self.rfile.read(int(self.headers.get("content-length") or 0))
                path = self.path.split("?", 1)[0]
                seen.append(f"POST {path}")
                if path.endswith("/responses"):
                    self._send(_openai(), "text/event-stream")
                elif path.endswith(":streamGenerateContent"):
                    self._send(_sse([(None, _gemini())]), "text/event-stream")
                elif path.endswith(":generateContent"):
                    # A side request of the harness may ask for an answer of a given shape. It gets that shape.
                    try:
                        config = json.loads(sent).get("generationConfig") or {}
                    except (ValueError, AttributeError):
                        config = {}
                    schema = config.get("responseSchema") or config.get(
                        "responseJsonSchema"
                    )
                    shaped = config.get("responseMimeType") == "application/json"
                    self._send(
                        json.dumps(
                            _gemini(json.dumps(_filled(schema)) if shaped else TEXT)
                        ).encode(),
                        "application/json",
                    )
                elif path.endswith(":countTokens"):
                    self._send(b'{"totalTokens": 1}', "application/json")
                else:
                    self._send(b"{}", "application/json")

            def do_GET(self) -> None:
                seen.append(f"GET {self.path.split('?', 1)[0]}")
                self._send(b'{"data": [], "models": []}', "application/json")

            def log_message(self, *args) -> None:
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

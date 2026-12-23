"""The application's end of the pipe. It can ask for a model call. It holds no key."""

import json
import os
import sys


class CallFailed(RuntimeError):
    """The runner could not make the call. The message is a fixed code."""


class Wire:
    def __init__(self) -> None:
        # Anything an application prints goes to standard error, never into the protocol.
        self._out = os.fdopen(os.dup(1), "w")
        os.dup2(2, 1)

    def _send(self, value: dict) -> None:
        self._out.write(json.dumps(value) + "\n")
        self._out.flush()

    def request(self, params: dict) -> dict:
        self._send({"request": params})
        line = sys.stdin.readline()
        if not line:
            raise CallFailed("runner_closed")
        reply = json.loads(line)
        if "error" in reply:
            raise CallFailed(reply["error"])
        return reply["response"]

    def done(self, state: str, detail: str) -> None:
        self._send({"done": {"state": state, "detail": detail}})

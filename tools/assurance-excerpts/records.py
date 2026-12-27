"""Closed-format, bounded JSON and private, create-only output for the pilot."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from pathlib import Path


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def canonical(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")
    ).encode("ascii")


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _unique(pairs: list[tuple[str, object]]) -> dict:
    data = dict(pairs)
    require(len(data) == len(pairs), "Duplicate JSON field")
    return data


def _unsupported(_: str) -> None:
    raise ValueError("Only finite integers are supported")


def _depth(value: object, levels: int = 24) -> None:
    require(levels > 0, "Excessive nesting")
    if isinstance(value, (dict, list)):
        for item in value.values() if isinstance(value, dict) else value:
            _depth(item, levels - 1)


def parse(data: bytes) -> object:
    try:
        value = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_unique,
            parse_float=_unsupported,
            parse_constant=_unsupported,
        )
        _depth(value)
        return value
    except RecursionError as error:
        raise ValueError("Excessive nesting") from error


def read_bytes(path: Path, limit: int = 8_388_608) -> bytes:
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
        require(
            stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "Expected a regular file"
        )
        data = stream.read(limit + 1)
    require(len(data) <= limit, "Input exceeds size limit")
    return data


def write_new(path: Path, data: bytes) -> None:
    # O_EXCL also refuses symlinks. Never replace a previous participant's data.
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)

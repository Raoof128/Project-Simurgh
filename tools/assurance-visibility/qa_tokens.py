# SPDX-License-Identifier: AGPL-3.0-or-later
"""Measure public QA prompts with cached Granite and a loopback Inkling server.

The launcher verifies the GGUF revision and llama.cpp build. Server properties
identify the loaded alias and template but cannot authenticate the weights.
No model generation, remote downloads or raw prompt exports.
"""

from __future__ import annotations

import json
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
from pathlib import Path

import token_match
from visibility import encode, require

_GRANITE = "ibm-granite/granite-4.2-8b-fp8"
_REVISION = "6eb3735036ce2010f4ec8319820172a1c06508d7"
_INKLING = "thinkingmachines/Inkling-2-Mini"
_GGUF = "Inkling-2-Mini-NVFP4.gguf"
_LIMIT = 2 * 1024 * 1024


def _request(server: HTTPConnection, path: str, payload: dict | None = None) -> dict:
    # A direct connection never consults proxy variables or follows redirects.
    try:
        if payload is None:
            server.request("GET", path)
        else:
            server.request(
                "POST", path, encode(payload), {"Content-Type": "application/json"}
            )
        response = server.getresponse()
        require(response.status == 200, f"{path} returned HTTP {response.status}")
        data = response.read(_LIMIT + 1)
        require(len(data) <= _LIMIT, "Oversized tokenizer response")
        packet = json.loads(data.decode("utf-8"))
    except (OSError, HTTPException, UnicodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Local tokenizer failed at {path}") from exc
    require(type(packet) is dict and "error" not in packet, "Bad tokenizer response")
    return packet


def _template_hash(template: str) -> str:
    require(type(template) is str and bool(template.strip()), "Missing chat template")
    return sha256(template.encode("utf-8")).hexdigest()


def audit_live(port: int) -> dict:
    """Return token_match.audit results plus template and tokenizer identities."""
    require(type(port) is int and 1 <= port <= 65535, "Bad loopback port")
    import transformers

    granite = transformers.AutoTokenizer.from_pretrained(
        _GRANITE,
        revision=_REVISION,
        local_files_only=True,
        trust_remote_code=False,
        token=False,
    )
    server = HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        props = _request(server, "/props")
        alias = props.get("model_alias")
        path = props.get("model_path")
        filename = Path(path).name if type(path) is str else None
        require(
            alias == _INKLING or (alias is None and filename == _GGUF),
            "Unexpected Inkling identity",
        )
        metadata = {
            "granite": dict(
                repo=_GRANITE,
                revision=_REVISION,
                transformers=transformers.__version__,
                tokenizer=type(granite).__name__,
                chat_template_sha256=_template_hash(granite.get_chat_template()),
                add_special_tokens=False,
            ),
            "inkling": dict(
                alias=alias,
                expected_file=_GGUF,
                observed_file_matches=filename == _GGUF,
                repo="ggml-org/Inkling-2-Mini-GGUF",
                expected_revision="0bdc580634ceac4c4d921f452777bf44228de9af",
                expected_build="b13722",
                tokenizer="llama.cpp /tokenize",
                chat_template_sha256=_template_hash(props.get("chat_template")),
                add_special=True,
                parse_special=True,
            ),
        }

        def tokens(model: str, raw: str) -> int:
            messages = [dict(role="user", content=raw)]
            if model == "granite":
                prompt = granite.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
            else:
                require(model == "inkling", "Unknown tokenizer")
                prompt = _request(
                    server,
                    "/apply-template",
                    dict(model=_INKLING, messages=messages, add_generation_prompt=True),
                ).get("prompt")
            require(
                type(prompt) is str and prompt.count(raw) == 1,
                "Chat template changed or omitted the QA message",
            )
            if model == "granite":
                # Transformers has already inserted the template's special tokens.
                ids = granite.encode(prompt, add_special_tokens=False, truncation=False)
            else:
                # Use llama.cpp's model-specific BOS policy and parse control tokens.
                ids = _request(
                    server,
                    "/tokenize",
                    dict(content=prompt, add_special=True, parse_special=True),
                ).get("tokens")
            require(
                type(ids) is list
                and 0 < len(ids) <= 8192
                and all(type(token) is int and token >= 0 for token in ids),
                "Invalid token IDs or exceeded context",
            )
            if "first_input_ids_sha256" not in metadata[model]:
                metadata[model]["first_input_ids_sha256"] = sha256(
                    encode(ids)
                ).hexdigest()
            return len(ids)

        return dict(token_match.audit(tokens), metadata=metadata)
    finally:
        server.close()

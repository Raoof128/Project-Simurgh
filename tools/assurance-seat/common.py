"""What the device and the host of Phase 31 both need: one way to write a value down, and what the host hands out."""

from __future__ import annotations

import hashlib
import json

# What a device can say about itself, in groups that it can show or keep back one by one.
GROUPS = dict(
    key=("key_storage",),
    environment=("virtual", "cloud"),
    presence=("input", "locked", "remote"),
    raw=(
        "hypervisor_flag",
        "machine_vendor",
        "machine_model",
        "minutes_since_input",
        "screen_lock_state",
        "session_type",
        "proxy_setting",
        "private_root_certificates",
        "endpoint",
    ),
)
POLICIES = ("P0", "P1", "P2", "P3", "P4", "P5")
# The groups that each policy is shown. Under P5 the host gets the raw fields and works the verdicts out itself.
READS = dict(
    P0=(),
    P1=("key",),
    P2=("key",),
    P3=("key", "environment"),
    P4=("key", "environment", "presence"),
    P5=("key", "raw"),
)


def wire(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    ).encode()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def token(seat: str) -> str:
    """The session token that the host gave this seat at its sign-in."""
    return sha(f"31-token-{seat}".encode())[:32]


def nonce(seat: str, n: int) -> str:
    """The host's fresh value for the seat's request number ``n``. A proof made for another number does not fit."""
    return sha(f"31-nonce-{seat}-{n}".encode())[:16]


def seal(salt: str, fields: dict) -> str:
    """A digest that stands for a group of fields. Without the salt it does not tell what they are."""
    return sha(wire([salt, fields]))


def message(seat: str, n: int, minute: int, seals: dict) -> bytes:
    """What the device key signs for one request: where and when, the host's nonce, and a digest for each group."""
    return wire(dict(seat=seat, n=n, minute=minute, nonce=nonce(seat, n), groups=seals))


def leaves(policy: str) -> list[str]:
    """Everything that leaves the device under a policy."""
    if policy == "P0":
        return []
    return ["public_key", *(f for g in READS[policy] for f in GROUPS[g])]

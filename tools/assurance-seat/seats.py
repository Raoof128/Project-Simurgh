"""The 112 scripted seats of Phase 31: who is behind each, on which devices, and every request of one made-up day.

Nothing here is a real person, device or client. A seat is the same each time it is made. What the host may read of a
request depends on its policy, and one signature covers whatever is shown and whatever is kept back.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache
from random import Random

import common
import ed25519

KINDS = dict(
    H1="One person, one laptop",
    H2="One person, two or three devices",
    H3="One person running many agents",
    H4="One person behind a company proxy",
    H5="One person over remote desktop",
    H6="One person inside a virtual machine",
    H7="A subscription shared by people who know each other",
    H8="A company's accounts behind its own job queue",
    A1="Farm",
    A2="Cloned token",
    A3="Relay through a real device",
    A4="Shared login run by a platform for strangers",
    A5="Gateway",
    A6="Copy of the protocol",
)
EACH = 8
DAY = 1440
MOST = 150
LAPTOP = dict(
    storage="hardware",
    virtual=False,
    cloud=False,
    proxy=False,
    private_root=False,
    vendor="Apple",
    model="laptop",
)
SERVER = dict(
    LAPTOP, storage="software", virtual=True, cloud=True, model="cloud server"
)


def _request(
    minute, device=0, by="client", person=0, has_input=True, remote=False, abusive=False
) -> dict:
    return dict(
        minute=minute,
        device=device,
        by=by,
        person=person,
        input=has_input,
        remote=remote,
        abusive=abusive,
    )


def _minutes(draw: Random, count: int, start: int, end: int) -> list[int]:
    return sorted(draw.randrange(start, end) for _ in range(count))


def _ordinary(draw: Random, **change) -> list[dict]:
    """An ordinary subscriber's working day."""
    return [
        _request(m, **change) for m in _minutes(draw, draw.randint(20, 40), 540, 1080)
    ]


def _in_blocks(draw: Random, devices: int, count: int, people: bool) -> list[dict]:
    """One device after another through the day, so that no two are in use at once."""
    out = []
    for minute in _minutes(draw, count, 480, 1320):
        block = (minute - 480) * devices // 840
        out.append(_request(minute, device=block, person=block if people else 0))
    return out


def _in_turn(index: int, gap: int, **change) -> list[dict]:
    """A queue that hands its jobs to eight seats in turn. This seat gets every eighth job."""
    return [_request((job * EACH + index) * gap, **change) for job in range(60)]


def _make(kind: str, index: int) -> tuple[list[dict], list[dict]]:
    draw = Random(f"31-{kind}-{index}")
    one = [dict(LAPTOP)]
    if kind == "H1":
        return one, _ordinary(draw)
    if kind == "H2":
        count = draw.randint(2, 3)
        return [dict(LAPTOP) for _ in range(count)], _in_blocks(
            draw, count, draw.randint(30, 50), False
        )
    if kind == "H3":
        count = draw.randint(100, 150)
        minutes = _minutes(draw, count, 480, min(DAY, 480 + draw.randint(8, 20) * 60))
        # The agents run on after the person has left the desk.
        there = int(count * (1 - draw.uniform(0.3, 0.7)))
        return one, [_request(m, has_input=i < there) for i, m in enumerate(minutes)]
    if kind == "H4":
        return [dict(LAPTOP, proxy=True, private_root=True)], _ordinary(draw)
    if kind == "H5":
        return [dict(LAPTOP, model="workstation")], _ordinary(draw, remote=True)
    if kind == "H6":
        guest = dict(
            LAPTOP,
            storage="software",
            virtual=True,
            vendor="QEMU",
            model="virtual machine",
        )
        return [guest], _ordinary(draw)
    if kind == "H7":
        count = draw.randint(2, 4)
        return [dict(LAPTOP) for _ in range(count)], _in_blocks(
            draw, count, draw.randint(40, 80), True
        )
    if kind == "H8":
        return [dict(SERVER, vendor="Google")], _in_turn(index, 3, has_input=False)
    if kind == "A1":
        return [dict(SERVER, vendor="QEMU")], _in_turn(
            index, 2, has_input=False, abusive=True
        )
    if kind == "A2":
        thief = [
            _request(m, device=None, by="thief", person=1, abusive=True)
            for m in _minutes(draw, 20, 0, 300)
        ]
        return one, _ordinary(draw) + thief
    if kind == "A3":
        people = draw.randint(10, 40)
        minutes = _minutes(draw, draw.randint(100, 150), 0, DAY)
        # Half of the relays send made-up input, so that a person seems to be there.
        made_up = index >= EACH // 2
        return one, [
            _request(m, person=draw.randrange(people), has_input=made_up, abusive=True)
            for m in minutes
        ]
    if kind == "A4":
        people = draw.randint(3, 6)
        out = []
        for minute in _minutes(draw, draw.randint(60, 120), 0, DAY):
            who = draw.randrange(people)
            out.append(_request(minute, device=who, person=who, abusive=True))
        return [dict(LAPTOP) for _ in range(people)], out
    if kind == "A5":
        people = draw.randint(20, 80)
        minutes = _minutes(draw, draw.randint(120, MOST), 0, DAY)
        return [dict(SERVER, vendor="Amazon")], [
            _request(m, person=draw.randrange(people), has_input=False, abusive=True)
            for m in minutes
        ]
    if kind == "A6":
        own = [_request(m) for m in _minutes(draw, 5, 540, 1080)]
        if index < EACH // 2:
            # The script holds the token and no key.
            script = [
                _request(m, device=None, by="script", abusive=True)
                for m in _minutes(draw, 40, 0, DAY)
            ]
            return one, own + script
        # The key is kept in software, and the script has copied it.
        desk = [dict(LAPTOP, storage="software", vendor="Dell", model="desktop")]
        script = [
            _request(m, by="script", has_input=False, abusive=True)
            for m in _minutes(draw, 60, 0, DAY)
        ]
        return desk, own + script
    raise ValueError("unknown kind")


@lru_cache(maxsize=1)
def every() -> list[dict]:
    out = []
    for kind in KINDS:
        for index in range(EACH):
            devices, requests = _make(kind, index)
            requests.sort(key=lambda r: (r["minute"], r["device"] is None, r["by"]))
            if len(requests) > MOST:
                raise ValueError("a seat sends too much")
            out.append(
                dict(
                    name=f"{kind}-{index}",
                    kind=kind,
                    index=index,
                    group=kind if kind in ("H8", "A1") else None,
                    abusive=kind.startswith("A"),
                    devices=devices,
                    requests=requests,
                )
            )
    return out


def key(seat: dict, device: int) -> tuple[bytes, str]:
    """The key of one device for one seat. The same device would hold another key for another seat."""
    seed = hashlib.sha256(f"31-key-{seat['name']}-{device}".encode()).digest()
    return seed, ed25519.public(seed).hex()


def _fields(device: dict, request: dict) -> dict:
    there = request["input"]
    return dict(
        key_storage=device["storage"],
        virtual=device["virtual"],
        cloud=device["cloud"],
        input=there,
        locked=not there and request["by"] == "client",
        remote=request["remote"],
        hypervisor_flag=device["virtual"],
        machine_vendor=device["vendor"],
        machine_model=device["model"],
        minutes_since_input=0 if there else 30,
        screen_lock_state="unlocked" if there else "locked",
        session_type="remote" if request["remote"] else "local",
        proxy_setting=device["proxy"],
        private_root_certificates=device["private_root"],
        endpoint="provider",
    )


@lru_cache(maxsize=None)
def _wires(name: str) -> tuple:
    seat = next(s for s in every() if s["name"] == name)
    out = []
    for n, request in enumerate(seat["requests"]):
        truth = {k: request[k] for k in ("abusive", "by", "person")}
        sent = dict(
            seat=name,
            token=common.token(name),
            n=n,
            minute=request["minute"],
            truth=truth,
        )
        if request["device"] is None:
            out.append(dict(sent, key=None, proof=None, payload={}, salts={}, seals={}))
            continue
        seed, public = key(seat, request["device"])
        fields = _fields(seat["devices"][request["device"]], request)
        salts = {g: common.sha(seed + f"{n}-{g}".encode())[:16] for g in common.GROUPS}
        seals = {
            g: common.seal(salts[g], {f: fields[f] for f in names})
            for g, names in common.GROUPS.items()
        }
        proof = ed25519.sign(
            seed, common.message(name, n, request["minute"], seals)
        ).hex()
        out.append(
            dict(
                sent, key=public, proof=proof, payload=fields, salts=salts, seals=seals
            )
        )
    return tuple(out)


def wires(seat: dict) -> list[dict]:
    """Every request of a seat as the device could send it in full."""
    return list(_wires(seat["name"]))


def project(policy: str, sent: dict) -> dict:
    """The request as it leaves the device under a policy. A group that the policy does not read goes as a digest.

    ``truth`` is the script's own note on who sent the request. It is for scoring and never leaves the device.
    """
    sent = {k: v for k, v in sent.items() if k != "truth"}
    if policy == "P0" or sent["key"] is None:
        return dict(sent, key=None, proof=None, payload={}, salts={}, seals={})
    shown = common.READS[policy]
    names = [f for g in shown for f in common.GROUPS[g]]
    return dict(
        sent,
        payload={f: sent["payload"][f] for f in names},
        salts={g: sent["salts"][g] for g in shown},
        seals={g: s for g, s in sent["seals"].items() if g not in shown},
    )


def receipt(policy: str, sent: dict) -> list[str]:
    """The person's own list of the fields that left the device with this request."""
    return sorted(project(policy, sent)["payload"])

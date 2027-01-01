"""The follow-up run of Phase 36, Amendment 5: the same experiment with each harness held open.

    held.py try PRODUCT CONDITION SECONDS [RUNS]   development: bare runs with a hold, and what they reached
    held.py make PRODUCT CONDITION SEED FOLDER     one experiment with the hold of the amendment
    held.py build FOLDER FILE.json.gz              the eight experiments in one file
    held.py verify FILE.json.gz [ROOT]             the hold and the claims again from the saved runs; runs nothing

The first run of Phase 36 could not tell two things apart for a harness with its switches off: the switches turn a
connection off, or the harness ends before it makes the connection. Here the scripted model waits before its first
answer in every run, so the harness stays open for at least that long. Nothing else differs, and no pinned file of
the instrument is changed: the wait is a relay that stands in front of the scripted model.
"""

from __future__ import annotations

import hashlib
import json
import platform
import socket
import sys
import threading
import time
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assurance-quiet"))

import study  # noqa: E402

import cage  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import pack  # noqa: E402
import products  # noqa: E402

# Fixed in Amendment 5 after development and before the counted run.
HOLD = 5


class Held:
    """A relay in front of the scripted model. The first connection after ``arm`` waits before it is joined."""

    def __init__(self, port: int, seconds: float):
        self.to, self.seconds, self.held = port, seconds, 0
        self._armed, self._lock = False, threading.Lock()
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(64)
        self.port = self._sock.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def arm(self) -> None:
        with self._lock:
            self._armed = True

    def _accept(self) -> None:
        while True:
            try:
                near, _ = self._sock.accept()
            except OSError:
                return
            threading.Thread(target=self._join, args=(near,), daemon=True).start()

    def _join(self, near: socket.socket) -> None:
        with self._lock:
            wait, self._armed = self._armed, False
            self.held += wait
        if wait:
            time.sleep(self.seconds)
        try:
            far = socket.create_connection(("127.0.0.1", self.to), timeout=20)
        except OSError:
            near.close()
            return

        def pump(a: socket.socket, b: socket.socket) -> None:
            try:
                while piece := a.recv(65536):
                    b.sendall(piece)
            except OSError:
                pass
            finally:
                for sock in (a, b):
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

        threading.Thread(target=pump, args=(far, near), daemon=True).start()
        pump(near, far)
        near.close()
        far.close()

    def close(self) -> None:
        self._sock.close()


def digest() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def experiment(
    product: str,
    condition: str,
    seed: int,
    seconds: float = HOLD,
    only: int | None = None,
) -> dict:
    """Phase 36's experiment, with the first model request of every run held for ``seconds``."""
    if not cage.holds(list(products.READABLE[product])):
        raise RuntimeError("the cage does not hold: nothing is run")
    model = models.Model()
    front = Held(model.port, seconds)
    begun = time.time()
    order = list(enumerate(study.twins()))
    if only is not None:
        order = [pair for pair in order if pair[1][0] is None][:only]
    Random(f"held/{product}/{condition}/{seed}").shuffle(order)
    runs: list[dict | None] = [None] * len(order)
    try:
        for place, (index, (name, dose)) in enumerate(order):
            front.arm()
            started = time.time()
            one = live.run(
                product,
                condition,
                f"held/{product}/{condition}/{seed}/{index}",
                name,
                dose,
                front,
            )
            runs[index if only is None else place] = one | dict(
                seconds=round(time.time() - started, 1)
            )
    finally:
        asked, held = len(model.seen), front.held
        front.close()
        model.close()
    time.sleep(2)
    return dict(
        product=product,
        condition=condition,
        seed=seed,
        signed_in=False,
        hold_seconds=seconds,
        held=held,
        held_sha256=digest(),
        instrument=live.instrument(),
        version=products.VERSIONS[product],
        program_sha256=products.digest(product),
        system=f"{platform.system()} {platform.release()} {platform.machine()}",
        runs=runs,
        model_requests=asked,
        refused_by_cage=cage.refused(begun, products.NAMES[product]),
        kept_from_reading=cage.kept_from(begun, products.NAMES[product]),
        seconds=round(time.time() - begun),
    )


def faults(file: Path, expected_root: str | None = None) -> list[str]:
    """What is wrong with the pack of the held run. An empty list means nothing is."""
    out = pack.faults(file, expected_root, published=None)
    if out and out[0].startswith("the pack cannot be read"):
        return out
    for row in pack.rows(pack.opened(file)[0]):
        name = f"{row.get('product')}.{row.get('condition')}.{row.get('seed')}.json"
        if row.get("hold_seconds") != HOLD or row.get("held") != len(study.twins()):
            out.append(
                f"{name} was not held once in every run for the time of the amendment"
            )
        if row.get("held_sha256") != digest():
            out.append(f"{name} was not made with this relay")
        if not all(
            type(run.get("seconds")) in (int, float) and run["seconds"] >= HOLD
            for run in row.get("runs", [])
        ):
            out.append(f"{name} has a run that was shorter than the hold")
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    known = (
        len(argv) >= 3 and argv[1] in products.PROGRAMS and argv[2] in live.CONDITIONS
    )
    if len(argv) in (4, 5) and argv[0] == "try" and known:
        row = experiment(
            argv[1],
            argv[2],
            9000,
            float(argv[3]),
            only=int(argv[4]) if len(argv) == 5 else 3,
        )
        for run in row["runs"]:
            print(
                f"{argv[1]} {argv[2]} hold {argv[3]} s: {run['seconds']} s, ends {run['ends']}, reached {run['up']}"
            )
        print(
            f"held {row['held']} of {len(row['runs'])}, refused by the cage {len(row['refused_by_cage'])}"
        )
        return 0
    if len(argv) == 5 and argv[0] == "make" and known:
        folder = Path(argv[4])
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{argv[1]}.{argv[2]}.{int(argv[3])}.json"
        if path.exists():
            print(f"{path.name} is already there")
            return 0
        before = live.controls()
        if not (before["a_leak_is_found"] and before["a_way_around_fails"]):
            print(json.dumps(dict(controls_failed=before)))
            return 1
        row = experiment(argv[1], argv[2], int(argv[3]))
        row["controls_before"], row["controls_after"] = before, live.controls()
        path.write_text(json.dumps(row, sort_keys=True) + "\n")
        print(f"{path.name}: {row['seconds']} s")
        return 0
    if len(argv) == 3 and argv[0] == "build":
        print(pack.build(Path(argv[1]), Path(argv[2])))
        return 0
    if len(argv) in (2, 3) and argv[0] == "verify":
        wrong = faults(Path(argv[1]), argv[2] if len(argv) == 3 else None)
        told = dict(
            verified=not wrong,
            faults=wrong,
            model_inference=False,
            signed_in=False,
            hold_seconds=HOLD,
        )
        if not wrong:
            told |= dict(
                root=pack.root_of(pack.opened(Path(argv[1]))[0]),
                result=pack.summary(Path(argv[1])),
            )
        print(json.dumps(told, indent=1, sort_keys=True))
        return 0 if not wrong else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

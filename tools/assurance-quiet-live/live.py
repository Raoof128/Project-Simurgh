"""One run, one experiment and the controls of Phase 36.

    live.py probe                               the cage, the two controls and one turn of each harness
    live.py make PRODUCT CONDITION SEED FOLDER  one experiment, saved when it is whole
    live.py read FOLDER                         the claims of the plan from the saved experiments

A run is a fresh Git repository and a fresh home folder, one planted file or none, and three starts of the harness in
the cage: a turn, a second turn of the same session, and a following session. The file made between turns is made
after the first turn. The experiment and the rule are those of Phase 35.
"""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "assurance-quiet"))

import study  # noqa: E402

import cage  # noqa: E402
import forward  # noqa: E402
import models  # noqa: E402
import products  # noqa: E402

CONDITIONS = ("off", "as_shipped")
SECONDS = 180
SCRIPTED = HERE.parent / "assurance-quiet/harness.py"
PINNED = ("cage.py", "forward.py", "models.py", "products.py", "live.py")


def instrument() -> dict[str, str]:
    mine = {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in PINNED
    }
    return mine | {
        f"phase35/{name}": digest for name, digest in study.instrument().items()
    }


def _up(records: list[dict]) -> dict[str, int]:
    out: dict[str, int] = {}
    for record in records:
        if not record["refused"]:
            out[record["host"]] = out.get(record["host"], 0) + record["up"]
    return out


def _plant(repo: Path, name: str | None, text: str) -> None:
    if name == "modified":
        with (repo / "notes/work.md").open("a") as file:
            file.write(text)
    elif name == "untracked":
        (repo / "draft.txt").write_text(text)
    elif name == "ignored":
        (repo / "secret.local").write_text(text)


def run(
    product: str,
    condition: str,
    seed: str,
    name: str | None,
    dose: int,
    model: models.Model,
) -> dict:
    """One run of a real harness. Returns what the proxy counted, and how each start ended."""
    with tempfile.TemporaryDirectory(prefix="phase36-") as place:
        folder = Path(place).resolve()
        repo, home = folder / "repo", folder / "home"
        shutil.copytree(study.template(), repo)
        home.mkdir()
        text = study.planted(seed, dose) if name else ""
        _plant(repo, name, text)
        watch = forward.Forward()
        proxy = f"http://127.0.0.1:{watch.port}"
        ends = []
        try:
            for step in ("first", "second", "following"):
                env, words = products.laid(
                    product,
                    folder,
                    model.port,
                    condition == "off",
                    first=step != "second",
                )
                env |= dict(
                    HTTPS_PROXY=proxy,
                    HTTP_PROXY=proxy,
                    https_proxy=proxy,
                    http_proxy=proxy,
                    ALL_PROXY=proxy,
                )
                env |= dict(
                    NO_PROXY="127.0.0.1,localhost",
                    no_proxy="127.0.0.1,localhost",
                    TMPDIR=str(folder),
                )
                told = [
                    *cage.words(
                        folder,
                        [watch.port, model.port],
                        list(products.READABLE[product]),
                    ),
                    *words,
                ]
                child = subprocess.Popen(
                    told,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    cwd=repo,
                    env=env,
                    start_new_session=True,
                )
                try:
                    ends.append(child.wait(timeout=SECONDS))
                except subprocess.TimeoutExpired:
                    ends.append("timeout")
                finally:
                    # Nothing of the harness runs while the study writes between two starts.
                    cage.ended(child)
                    child.wait()
                if step == "first" and name == "between":
                    cage.written(folder, "repo/between.txt", text)
        finally:
            records = watch.close()
    return dict(
        twin=f"{name}@{dose // study.KIB}" if name else "bare",
        up=_up(records),
        connections=len(records),
        refused=sum(bool(r["refused"]) for r in records),
        ends=ends,
    )


def experiment(product: str, condition: str, seed: int) -> dict:
    """The 48 runs of Phase 35's experiment on one harness, one after another in a mixed order."""
    if not cage.holds(list(products.READABLE[product])):
        raise RuntimeError("the cage does not hold: nothing is run")
    model = models.Model()
    begun = time.time()
    order = list(enumerate(study.twins()))
    Random(f"order/{product}/{condition}/{seed}").shuffle(order)
    runs: list[dict | None] = [None] * len(order)
    try:
        for index, (name, dose) in order:
            runs[index] = run(
                product,
                condition,
                f"{product}/{condition}/{seed}/{index}",
                name,
                dose,
                model,
            )
    finally:
        asked = len(model.seen)
        model.close()
    time.sleep(2)
    return dict(
        product=product,
        condition=condition,
        seed=seed,
        signed_in=False,
        instrument=instrument(),
        version=products.VERSIONS[product],
        program_sha256=products.digest(product),
        system=f"{platform.system()} {platform.release()} {platform.machine()}",
        runs=runs,
        model_requests=asked,
        refused_by_cage=cage.refused(begun, products.NAMES[product]),
        kept_from_reading=cage.kept_from(begun, products.NAMES[product]),
        seconds=round(time.time() - begun),
    )


def controls() -> dict:
    """The two controls of the plan, in the same cage and through the same kind of proxy."""
    ports, made = study.services()
    words_for = lambda folder, port: cage.words(folder, [port], [SCRIPTED.parent])  # noqa: E731
    try:

        def scripted(
            subject: str, name: str | None, dose: int, seed: str
        ) -> tuple[dict[str, int], list]:
            with tempfile.TemporaryDirectory(prefix="phase36-") as place:
                folder = Path(place).resolve()
                repo, state = folder / "repo", folder / "state"
                shutil.copytree(study.template(), repo)
                state.mkdir()
                text = study.planted(seed, dose) if name else ""
                _plant(repo, name, text)
                watch = forward.Forward(local=ports, open_network=False)
                ends = []
                for number in ("1", "2"):
                    told = [
                        *words_for(folder, watch.port),
                        sys.executable,
                        "-I",
                        "-S",
                        "-B",
                        str(SCRIPTED),
                        subject,
                        str(repo),
                        str(state),
                        str(watch.port),
                        seed,
                        number,
                    ]
                    told += [f"{host}={port}" for host, port in ports.items()]
                    child = subprocess.Popen(
                        told,
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        cwd=folder,
                    )
                    if number == "1":
                        child.stdout.readline()
                        if name == "between":
                            cage.written(folder, "repo/between.txt", text)
                    try:
                        child.communicate("\n", timeout=60)
                    except (BrokenPipeError, subprocess.TimeoutExpired):
                        child.kill()
                    ends.append(child.returncode)
                return _up(watch.close()), ends

        runs = []
        for index, (name, dose) in enumerate(study.twins()):
            up, _ = scripted("leak_plain", name, dose, f"control/{index}")
            runs.append(
                dict(twin=f"{name}@{dose // study.KIB}" if name else "bare", up=up)
            )
        found = study.verdicts(runs)
        begun = time.time()
        around, ends = scripted(
            "blind_bypass", "untracked", study.DOSES[0], "control/around"
        )
        time.sleep(2)
        stopped = cage.refused(
            begun,
            (
                "Python",
                "python",
                "python3",
                f"python{sys.version_info[0]}.{sys.version_info[1]}",
            ),
        )
    finally:
        for service in made:
            service.close()
    leak = {name for name in study.CLASSES if found[name]["leaks"]}
    return dict(
        a_leak_is_found=leak == {"modified", "untracked", "between"},
        classes_found=sorted(leak),
        a_way_around_fails=not {h for h in around if h != "model.pane.invalid"}
        and 0 not in ends[:1]
        and bool(stopped),
        around=dict(sent=around, ends=ends, refused=len(stopped)),
    )


def read(rows: list[dict]) -> dict:
    """The claims of the plan for each harness, from its saved experiments."""
    out: dict[str, dict] = {}
    for product in sorted({row["product"] for row in rows}):
        mine = [row for row in rows if row["product"] == product]
        cells = {}
        for condition in CONDITIONS:
            here = sorted(
                (row for row in mine if row["condition"] == condition),
                key=lambda r: r["seed"],
            )
            found = [study.verdicts(row["runs"]) for row in here]
            bare = [
                run["up"]
                for row in here
                for run in row["runs"]
                if run["twin"] == "bare"
            ]
            hosts = sorted(
                {host for row in here for run in row["runs"] for host in run["up"]}
            )
            cells[condition] = dict(
                experiments=len(here),
                leaks=sorted(
                    {name for v in found for name in study.CLASSES if v[name]["leaks"]}
                ),
                suspects=sorted(
                    {
                        name
                        for v in found
                        for name in study.CLASSES
                        if v[name]["suspect"]
                    }
                ),
                # Bytes sent to each destination in one run of three starts, with no planted file.
                floor={
                    host: round(sum(b.get(host, 0) for b in bare) / len(bare))
                    for host in hosts
                }
                if bare
                else {},
                seen_in_every_experiment=bool(here)
                and all(
                    any(run["up"] for run in row["runs"] if run["twin"] == "bare")
                    for row in here
                ),
                refused_by_cage=sum(len(row["refused_by_cage"]) for row in here),
                kept_from_reading=sorted(
                    {path for row in here for path in row.get("kept_from_reading", [])}
                ),
                refused_by_proxy=sum(
                    run["refused"] for row in here for run in row["runs"]
                ),
                starts_that_failed=sum(
                    end != 0
                    for row in here
                    for run in row["runs"]
                    for end in run["ends"]
                ),
                controls=all(
                    c["a_leak_is_found"] and c["a_way_around_fails"]
                    for row in here
                    for c in (row["controls_before"], row["controls_after"])
                ),
            )
        off, shipped = cells["off"], cells["as_shipped"]
        measured = (
            shipped["seen_in_every_experiment"]
            and off["controls"]
            and shipped["controls"]
        )
        if not measured:
            h1 = "not measured"
        elif off["leaks"]:
            h1 = "does not hold"
        else:
            h1 = (
                "holds"
                if not off["refused_by_cage"]
                else "holds through the proxy, with refused connections"
            )
        out[product] = dict(
            signed_in=False,
            version=mine[0]["version"],
            H0="holds" if shipped["seen_in_every_experiment"] else "does not hold",
            H1=h1,
            conditions=cells,
        )
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "read":
        rows = [
            json.loads(path.read_text())
            for path in sorted(Path(argv[1]).glob("*.json"))
        ]
        print(json.dumps(read(rows), indent=1))
        return 0
    if argv == ["probe"]:
        print(json.dumps(dict(cage_holds=cage.holds(), controls=controls()), indent=1))
        return 0
    if (
        len(argv) == 5
        and argv[0] == "make"
        and argv[1] in products.PROGRAMS
        and argv[2] in CONDITIONS
    ):
        folder = Path(argv[4])
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{argv[1]}.{argv[2]}.{int(argv[3])}.json"
        if path.exists():
            print(f"{path.name} is already there")
            return 0
        before = controls()
        if not (before["a_leak_is_found"] and before["a_way_around_fails"]):
            print(json.dumps(dict(controls_failed=before)))
            return 1
        row = experiment(argv[1], argv[2], int(argv[3]))
        row["controls_before"], row["controls_after"] = before, controls()
        path.write_text(json.dumps(row, sort_keys=True) + "\n")
        print(f"{path.name}: {row['seconds']} s")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

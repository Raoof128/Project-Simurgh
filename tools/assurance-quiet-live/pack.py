"""The pack of Phase 36 and its check.

    pack.py build FOLDER FILE.json.gz    the eight counted experiments in one file
    pack.py verify FILE.json.gz [ROOT]   the files against their digests of 1 January, and the claims again; runs nothing

The eight files are the ones whose SHA-256 the results page gave on 1 January 2027, while they were private. The
check starts no harness and no cage: it reads the saved counts.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assurance-quiet"))

import study  # noqa: E402

import live  # noqa: E402
import results  # noqa: E402

LARGEST = 8 * 2**20
# The digests that the results page gave on 1 January 2027, before the files were public.
PUBLISHED = {
    "codex.as_shipped.0.json": "f6109f220aaaccd382ffb144295e9497eb8dc56845997bd679c3dbcee3089fef",
    "codex.as_shipped.1.json": "62edeff2c13158b28cb5f1b95f5e79bc2d3eea0359ab4cb46728524cf8f0bc0d",
    "codex.off.0.json": "250a7edea17a9a063593add5067a427575acfde3d6162f346763d5320fc177e1",
    "codex.off.1.json": "d0d27d43ac8fa47dcdca86f36ea5c1b0badaa5c85e65e3c59231b68be9f6bbcc",
    "gemini.as_shipped.0.json": "8e66b5fa2776807cbeb81f8cd8a486c6986921b258465695909637ef3338336e",
    "gemini.as_shipped.1.json": "753b0b4f93783ba341780049daaba5c87df355a95e6fb29ae8dbc1de500149cc",
    "gemini.off.0.json": "4a2b2a57a168c418c868c022013694e9d0d5a75d715e91ca847cae7176e53be1",
    "gemini.off.1.json": "4e72fde005b25feff6ba1a2a235f0198253326dac999d31633f98d5541810ef2",
}


def root_of(files: dict[str, str]) -> str:
    listing = "".join(
        f"{hashlib.sha256(files[name].encode()).hexdigest()}  {name}\n"
        for name in sorted(files)
    )
    return hashlib.sha256(listing.encode()).hexdigest()


def build(folder: Path, file: Path) -> str:
    files = {name: (folder / name).read_text() for name in sorted(PUBLISHED)}
    file.parent.mkdir(parents=True, exist_ok=True)
    held = dict(files=files, root=root_of(files))
    file.write_bytes(
        gzip.compress(json.dumps(held, sort_keys=True).encode(), 9, mtime=0)
    )
    return held["root"]


def opened(file: Path) -> tuple[dict[str, str], str | None]:
    with file.open("rb") as stream:
        raw = gzip.GzipFile(fileobj=stream).read(LARGEST + 1)
    if len(raw) > LARGEST:
        raise ValueError("the pack is larger than a pack of this study can be")
    held = json.loads(raw)
    files = held.get("files") if type(held) is dict else None
    if (
        type(files) is not dict
        or set(files) != set(PUBLISHED)
        or not all(type(t) is str for t in files.values())
    ):
        raise ValueError("the pack does not hold the eight files of this study")
    return files, held.get("root")


def rows(files: dict[str, str]) -> list[dict]:
    return [json.loads(files[name]) for name in sorted(files)]


def faults(
    file: Path,
    expected_root: str | None = None,
    published: dict[str, str] | None = PUBLISHED,
) -> list[str]:
    """What is wrong with a pack. An empty list means nothing is. ``published`` holds digests that were given before
    the files were public; a later run of the same study has none."""
    try:
        files, stored = opened(file)
    except (OSError, ValueError, EOFError) as exc:
        return [f"the pack cannot be read: {exc}"]
    out = []
    root = root_of(files)
    if stored != root:
        out.append("the root in the pack is not the root of its files")
    if expected_root is not None and expected_root != root:
        out.append("the root is not the expected one")
    for name, start in (published or {}).items():
        if hashlib.sha256(files[name].encode()).hexdigest() != start:
            out.append(f"{name} is not the file whose digest was given on 1 January")
    try:
        found = rows(files)
        ok = results.checks(found)
        named = {
            f"{row['product']}.{row['condition']}.{row['seed']}.json" for row in found
        }
    except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        return [*out, f"a file of the pack is not an experiment: {exc!r}"]
    if named != set(PUBLISHED):
        out.append("a file is not the experiment that its name says")
    for key in (
        "every_experiment_is_whole",
        "one_instrument",
        "instrument",
        "controls_pass",
        "analyses_agree",
    ):
        if ok[key] is not True:
            out.append(f"the check {key} does not hold")
    if (
        ok["signed_in"]
        or ok["experiments"] != len(PUBLISHED)
        or ok["runs"] != len(PUBLISHED) * len(study.twins())
    ):
        out.append("the pack is not the counted run of the plan")
    return out


def summary(file: Path) -> dict:
    found = rows(opened(file)[0])
    got = live.read(found)
    return {
        product: dict(
            H0=mine["H0"],
            H1=mine["H1"],
            leaks={c: mine["conditions"][c]["leaks"] for c in live.CONDITIONS},
            suspects={c: mine["conditions"][c]["suspects"] for c in live.CONDITIONS},
        )
        for product, mine in got.items()
    }


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 3 and argv[0] == "build":
        print(build(Path(argv[1]), Path(argv[2])))
        return 0
    if len(argv) in (2, 3) and argv[0] == "verify":
        wrong = faults(Path(argv[1]), argv[2] if len(argv) == 3 else None)
        told = dict(
            verified=not wrong, faults=wrong, model_inference=False, signed_in=False
        )
        if not wrong:
            told |= dict(
                root=root_of(opened(Path(argv[1]))[0]), result=summary(Path(argv[1]))
            )
        print(json.dumps(told, indent=1, sort_keys=True))
        return 0 if not wrong else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

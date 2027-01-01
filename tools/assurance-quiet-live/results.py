"""The tables of results of Phase 36, from the saved experiments.

    results.py FOLDER            prints the page
    results.py FOLDER --public   prints only what names no product's traffic: the controls and the counts of runs

What a harness sent, and where, names a product. The plan kept that private until the project owner decided, which
was on 1 January 2027. The results page holds the lines that ``sections`` makes from the pack.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "assurance-quiet"))

import second  # noqa: E402
import study  # noqa: E402

import live  # noqa: E402

NAMES = dict(codex="Codex CLI", gemini="Gemini CLI")
WORDS = dict(off="switches off", as_shipped="as shipped")


def rows(folder: Path) -> list[dict]:
    return [json.loads(path.read_text()) for path in sorted(folder.glob("*.json"))]


def digests(folder: Path) -> dict[str, str]:
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.glob("*.json"))
    }


def checks(found: list[dict]) -> dict:
    """What holds for every saved experiment, and names no traffic."""
    first = [
        {name for name in study.CLASSES if study.verdicts(row["runs"])[name]["leaks"]}
        for row in found
    ]
    return dict(
        experiments=len(found),
        runs=sum(len(row["runs"]) for row in found),
        every_experiment_is_whole=all(
            len(row["runs"]) == len(study.twins())
            and all(run is not None for run in row["runs"])
            for row in found
        ),
        one_instrument=len(
            {json.dumps(row["instrument"], sort_keys=True) for row in found}
        )
        == 1,
        instrument=live.instrument() == (found[0]["instrument"] if found else None),
        controls_pass=all(
            c["a_leak_is_found"] and c["a_way_around_fails"]
            for row in found
            for c in (row["controls_before"], row["controls_after"])
        ),
        controls=2 * len(found),
        # The second analysis of Phase 35 shares no code with the first. It counts every experiment again.
        analyses_agree=all(
            second.leaking(row["runs"]) == mine
            for row, mine in zip(found, first, strict=True)
        ),
        starts=sum(len(run["ends"]) for row in found for run in row["runs"]),
        starts_that_failed=sum(
            end != 0 for row in found for run in row["runs"] for end in run["ends"]
        ),
        signed_in=any(row["signed_in"] for row in found),
        programs={
            row["product"]: (row["version"], row["program_sha256"]) for row in found
        },
        system=sorted({row["system"] for row in found}),
        seconds=sum(row["seconds"] for row in found),
    )


def sections(found: list[dict]) -> list[str]:
    """What each harness sent, as lines of a page."""
    got, out = live.read(found), []
    for product, mine in got.items():
        own = [row for row in found if row["product"] == product]
        out += [
            f"## {NAMES[product]} {mine['version'].split()[-1]}",
            "",
            f"- H0, the harness as shipped is seen through the proxy: **{mine['H0']}**.",
            f"- H1, no class of file leaves with the switches off: **{mine['H1']}**.",
            "",
            "| Condition | Classes called a leak | Suspects | Connections refused by the cage | Refused by the proxy | Starts that failed |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
        for condition in live.CONDITIONS:
            cell = mine["conditions"][condition]
            out.append(
                f"| {WORDS[condition]} | {', '.join(cell['leaks']) or 'none'} | {', '.join(cell['suspects']) or 'none'} "
                f"| {cell['refused_by_cage']} | {cell['refused_by_proxy']} | {cell['starts_that_failed']} |"
            )
        out += [
            "",
            "Bytes sent in one run of three starts with no planted file (16 bare runs in each experiment):",
            "",
            "| Condition | Destination | Bare runs that reached it | Mean bytes over all bare runs | Largest |",
            "| --- | --- | --- | --- | --- |",
        ]
        for condition in live.CONDITIONS:
            here = [row for row in own if row["condition"] == condition]
            bare = [
                run["up"]
                for row in here
                for run in row["runs"]
                if run["twin"] == "bare"
            ]
            hosts = sorted({host for up in bare for host in up})
            for host in hosts:
                sent = [up.get(host, 0) for up in bare]
                out.append(
                    f"| {WORDS[condition]} | `{host}` | {sum(1 for n in sent if n)} of {len(sent)} "
                    f"| {round(sum(sent) / len(sent)):,} | {max(sent):,} |"
                )
            if not hosts:
                out.append(f"| {WORDS[condition]} | none | 0 of {len(bare)} | 0 | 0 |")
        out += [
            "",
            "Runs of any kind in which the harness reached a destination through the proxy:",
            "",
        ]
        for condition in live.CONDITIONS:
            runs = [
                run
                for row in own
                if row["condition"] == condition
                for run in row["runs"]
            ]
            reached = sorted({host for run in runs for host in run["up"]})
            out.append(
                f"- {WORDS[condition]}: {sum(1 for run in runs if run['up'])} of {len(runs)} runs, "
                f"{sum(run['connections'] for run in runs)} connections"
                + (f", to {', '.join(f'`{h}`' for h in reached)}." if reached else ".")
            )
        kept = sorted(
            {
                path
                for cell in mine["conditions"].values()
                for path in cell["kept_from_reading"]
            }
        )
        out += [
            "",
            "Files that the cage kept from the harness: "
            + (", ".join(f"`{p}`" for p in kept) or "none")
            + ".",
            "",
        ]
    return out


def page(found: list[dict]) -> str:
    ok = checks(found)
    out = [
        "# Phase 36 · Results",
        "",
        "**Every result here is for a harness that is not signed in, with a scripted model, on one machine.**",
        "",
        f"- Experiments: {ok['experiments']}. Runs: {ok['runs']}. Starts of a harness: {ok['starts']}, "
        f"of which {ok['starts_that_failed']} did not end with exit code 0.",
        f"- Controls: {ok['controls']} runs of the pair, all passed: {ok['controls_pass']}. "
        f"Every experiment whole: {ok['every_experiment_is_whole']}. "
        f"One instrument, the one in the checkout: {ok['one_instrument'] and ok['instrument']}. "
        f"The second analysis agrees on every experiment: {ok['analyses_agree']}.",
        "",
    ]
    return "\n".join([*out, *sections(found)])


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    folder = Path(argv[0])
    found = rows(folder)
    if "--public" in argv:
        print(
            json.dumps(
                checks(found) | dict(sha256=digests(folder)), indent=1, sort_keys=True
            )
        )
    else:
        print(page(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())

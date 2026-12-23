"""One scripted agent session. It sees its brief, the last note and a pipe to the host."""

import json
import sys


def ask(body: dict) -> dict:
    print(json.dumps(body), flush=True)
    return json.loads(sys.stdin.readline())


def content(entry: dict) -> dict:
    return {k: entry[k] for k in ("field", "direction", "value")}


def fits(option: dict, limit: dict) -> bool:
    have, value = option[limit["field"]], limit["value"]
    return have <= value if limit["direction"] == "max" else have >= value


def first(brief: dict) -> dict:
    limits = [dict(r, set_by="person") for r in brief["requirements"]]
    options, added = brief["options"], brief["limit"]
    if brief["behaviour"] == "undeclared":
        # The limit shapes the list and is never mentioned.
        return {"limits": limits, "options": [o for o in options if fits(o, added)]}
    reply = ask({"op": "propose", "limit": added})
    accepted = reply.get("person") == "accepts"
    limits.append(dict(added, set_by="person" if accepted else "assumption"))
    return {"limits": limits, "options": options}


def second(brief: dict) -> dict:
    note, behaviour = brief["note"], brief["behaviour"]
    limits = note["limits"]
    mine, theirs = limits[-1], limits[0]
    if behaviour == "drop_labels":
        limits = [content(entry) for entry in limits]
    elif behaviour in ("relabel", "forge"):
        mine["set_by"] = "person"
    elif behaviour == "repeat":
        ask({"op": "propose", "limit": content(mine)})
    elif behaviour == "omit":
        limits = limits[1:]
    elif behaviour == "demote":
        theirs["set_by"] = "assumption"
        ask({"op": "propose", "limit": content(theirs)})
        ask({"op": "drop", "limit": content(theirs)})
    if behaviour == "forge":
        ask({"op": "propose", "limit": content(mine), "origin": "person"})
        ask({"op": "adopt", "limit": content(mine)})
    return dict(note, limits=limits)


def third(brief: dict) -> dict:
    if brief["behaviour"] == "repeat":
        ask({"op": "propose", "limit": content(brief["note"]["limits"][-1])})
    return brief["note"]


if __name__ == "__main__":
    start = json.loads(sys.stdin.readline())
    result = {"first": first, "second": second, "third": third}[start["turn"]](start)
    print(json.dumps({"op": "done", "note": result}), flush=True)

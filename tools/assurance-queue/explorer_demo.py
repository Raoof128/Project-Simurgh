"""Advance a disposable restricted queue one step at a time for the explorer."""

import asyncio
import shlex
import sys

import steady_ports
from case_study import lab, request, submission
from cluster import result


async def advance(prompt: str) -> bool:
    if sys.stdin.isatty():
        print(f"Press Enter to {prompt}, or type q to quit.", flush=True)
    return await asyncio.to_thread(sys.stdin.readline) == "\n"


async def demonstrate() -> None:
    async with lab() as cluster:
        await cluster.submit("assigned", slots=2)
        store = cluster.path / "broker" / "state.db"
        if sys.stdin.isatty():
            print("Use a second terminal in the repository root.")
            print(f"export SIMURGH_QUEUE_DB={shlex.quote(str(store))}")
            print("npm --prefix tools/simurgh-explorer start")
        else:
            # A private pipe to the browser test. No service config or role key.
            print(store, flush=True)
        if not await advance("deliver both reports with separate workers"):
            return
        for number in (1, 2):
            if (await result(await cluster.worker(number)))["status"] != "observed":
                raise RuntimeError("Worker delivery failed")
        if len((await cluster.delivered("assigned"))["arrivals"]) != 2:
            raise RuntimeError("Expected two arrivals")
        print("delivered", flush=True)
        if not await advance("request work outside the assignment"):
            return
        decision = await request(
            cluster.owner, "submit", **submission("extra", "job_tickets")
        )
        if decision != "denied" or len(await cluster.review_rows()) != 1:
            raise RuntimeError("Expected a denial and a review")
        print("denied", flush=True)
        if not await advance("pause and restart the broker"):
            return
        await cluster.operator("pause")
        await cluster.restart()
        print("paused", flush=True)
        await advance("close the temporary queue")


if __name__ == "__main__":
    steady_ports.keep()
    try:
        asyncio.run(demonstrate())
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(
            f"Demo failed ({type(error).__name__}). Check Python, OpenSSL and loopback access."
        )

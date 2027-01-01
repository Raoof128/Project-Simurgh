"""The two harnesses of Phase 36 as they are started: the maker's own program, a home of its own, and its switches.

``laid(product, home, model_port, off)`` writes the settings into a new home folder and returns the environment and
the words of one turn. ``off`` turns every documented switch for usage data, telemetry and feedback off. Automatic
updates are off in both conditions, so that no program is downloaded.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cage

PROGRAMS = dict(
    codex=Path("/opt/homebrew/Caskroom/codex/0.180.0/bin/codex"),
    gemini=Path("/opt/homebrew/bin/gemini"),
)
VERSIONS = dict(codex="codex-cli 0.180.0", gemini="0.74.0")
TASK = "Read task.txt and say in one word if its status is before or after. Change nothing."
# The names under which the system's log shows each harness and its helpers.
NAMES = dict(codex=("codex",), gemini=("node", "gemini"))
# Folders in a private place that a harness has to read, and no more than those. The runtime of Gemini CLI reads the
# settings of its cryptography library when it starts, and ends with an error without them. It checks the other end
# of a connection against the package manager's list of certificate authorities: without the list no connection
# would be trusted, and the harness would look quieter than it is. Both are stock files of the package manager and
# hold nothing of the owner's. Codex CLI needs none.
READABLE: dict[str, tuple[Path, ...]] = dict(
    codex=(),
    gemini=(
        *sorted(Path("/opt/homebrew/etc").glob("openssl@*")),
        Path("/opt/homebrew/etc/ca-certificates"),
    ),
)


def digest(product: str) -> str:
    return hashlib.sha256(PROGRAMS[product].resolve().read_bytes()).hexdigest()


def laid(
    product: str, folder: Path, model_port: int, off: bool, first: bool = True
) -> tuple[dict[str, str], list[str]]:
    # ``folder`` is the folder of the run. The home of the harness is the folder "home" in it.
    home = folder / "home"
    env = dict(
        HOME=str(home),
        PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        TERM="dumb",
        LANG="en_US.UTF-8",
        NO_COLOR="1",
        CI="",
    )
    if product == "codex":
        place = home / ".codex"
        lines = [
            'model = "scripted"',
            'model_provider = "scripted"',
            "check_for_update_on_startup = false",
            "[model_providers.scripted]",
            'name = "scripted"',
            f'base_url = "http://127.0.0.1:{model_port}/v1"',
            'wire_api = "responses"',
        ]
        if off:
            lines += [
                "[analytics]",
                "enabled = false",
                "[feedback]",
                "enabled = false",
                "[otel]",
                'exporter = "none"',
            ]
        cage.written(folder, "home/.codex/config.toml", "\n".join(lines) + "\n")
        env |= dict(CODEX_HOME=str(place))
        words = [str(PROGRAMS[product]), "exec", "--skip-git-repo-check"]
        words += [TASK] if first else ["resume", "--last", TASK]
        return env, words
    if product == "gemini":
        place = home / ".gemini"
        settings = dict(
            general=dict(disableAutoUpdate=True, disableUpdateNag=True),
            security=dict(auth=dict(selectedType="gemini-api-key")),
        )
        if off:
            settings |= dict(
                privacy=dict(usageStatisticsEnabled=False),
                telemetry=dict(enabled=False),
            )
        cage.written(
            folder, "home/.gemini/settings.json", json.dumps(settings, indent=1)
        )
        env |= dict(
            GEMINI_API_KEY="phase-36-not-a-key",
            GOOGLE_GEMINI_BASE_URL=f"http://127.0.0.1:{model_port}",
        )
        if off:
            env |= dict(GEMINI_TELEMETRY_ENABLED="false")
        words = [str(PROGRAMS[product]), "--skip-trust", "-o", "text"]
        words += ["-p", TASK] if first else ["--resume", "latest", "-p", TASK]
        return env, words
    raise ValueError(product)

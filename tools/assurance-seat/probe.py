"""Two bits about the machine this runs on: is it a virtual machine, and is it a cloud server?

It reads the maker's name of the machine and one flag of the processor. It reads no serial number, no address and no
name of a person, and it prints nothing else. ``None`` means that this system gave no answer.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path

VIRTUAL = (
    "qemu",
    "kvm",
    "vmware",
    "virtualbox",
    "xen",
    "parallels",
    "microsoft corporation",
    "bochs",
    "apple virtualization",
)
CLOUD = (
    "google",
    "amazon",
    "digitalocean",
    "microsoft corporation",
    "hetzner",
    "linode",
    "oracle",
)


def _linux() -> tuple[bool | None, bool | None]:
    words = ""
    for name in ("sys_vendor", "product_name", "bios_vendor"):
        try:
            words += " " + (Path("/sys/class/dmi/id") / name).read_text().lower()
        except OSError:
            pass
    try:
        flag = " hypervisor" in Path("/proc/cpuinfo").read_text()
    except OSError:
        flag = None
    if not words.strip() and flag is None:
        return None, None
    return bool(flag) or any(w in words for w in VIRTUAL), any(
        w in words for w in CLOUD
    )


def _mac() -> tuple[bool | None, bool | None]:
    try:
        got = subprocess.run(
            ["/usr/sbin/sysctl", "-n", "kern.hv_vmm_present"],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
    return (got.stdout.strip() == "1", False) if got.returncode == 0 else (None, None)


def read() -> dict:
    system = platform.system()
    virtual, cloud = (
        _linux()
        if system == "Linux"
        else _mac()
        if system == "Darwin"
        else (None, None)
    )
    return dict(system=system, virtual=virtual, cloud=cloud)


if __name__ == "__main__":
    print(json.dumps(read(), sort_keys=True))
    sys.exit(0)

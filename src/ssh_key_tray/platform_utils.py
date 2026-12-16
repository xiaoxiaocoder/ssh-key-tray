"""Platform detection and OS-shell helpers.

No GUI imports here so this module is safe to import in any environment.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys


# Machine names reported by the OS -> canonical architecture labels.
_ARCH_ALIASES = {
    "amd64": "x86_64",
    "x86_64": "x86_64",
    "x86-64": "x86_64",
    "arm64": "arm64",
    "aarch64": "arm64",
    "i386": "x86",
    "i686": "x86",
}


def get_platform_tag() -> str:
    """Return a canonical ``<os>-<arch>`` tag such as ``windows-x86_64``.

    Used for release artifact names and by the PyInstaller spec so the
    produced binary, the archive and the CI artifact all share one tag.
    """
    system = platform.system().lower()
    if system == "darwin":
        system = "macos"

    machine = platform.machine().lower()
    arch = _ARCH_ALIASES.get(machine, machine)
    return f"{system}-{arch}"


def open_in_file_manager(path: os.PathLike | str) -> bool:
    """Open *path* in the operating system's file manager.

    Uses ``os.startfile`` on Windows and the platform's ``open`` /
    ``xdg-open`` command elsewhere.  Commands are invoked with an argument
    list (no shell) so paths containing spaces or quotes are safe.  Returns
    ``True`` when the request was dispatched, ``False`` on failure.
    """
    target = os.fspath(path)
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)  # type: ignore[attr-defined]  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
        return True
    except Exception:
        return False

"""GUI-independent core logic.

Keeping these helpers free of ``pystray`` makes them straightforward to
unit-test on headless CI runners.  The behaviour mirrors the original
single-file prototype exactly.
"""

from __future__ import annotations

import glob
import os
from pathlib import Path
from typing import List, Tuple

try:  # pragma: no cover - exercised through copy_to_clipboard tests
    import pyperclip
except ImportError:  # pragma: no cover - fallback path is tested instead
    pyperclip = None  # type: ignore[assignment]

# (filename, absolute path, comment)
PubKey = Tuple[str, str, str]


def get_ssh_dir() -> Path:
    """Return the current user's SSH directory (``~/.ssh``)."""
    return Path(os.path.expanduser("~/.ssh"))


def read_comment(pub_path: os.PathLike | str) -> str:
    """Read the third whitespace-separated field of a ``.pub`` file.

    SSH public keys conventionally look like ``ssh-ed25519 AAAA... user@host``.
    The third field is the human-readable comment.  Returns ``""`` when the
    file cannot be read or has fewer than three fields.
    """
    try:
        with open(pub_path, "r", encoding="utf-8", errors="ignore") as handle:
            line = handle.readline().strip()
        parts = line.split()
        if len(parts) >= 3:
            return parts[2]
    except Exception:
        pass
    return ""


def read_pubkey(pub_path: os.PathLike | str) -> str:
    """Read the full, stripped contents of a public key file."""
    with open(pub_path, "r", encoding="utf-8", errors="ignore") as handle:
        return handle.read().strip()


def list_pubkeys(ssh_dir: os.PathLike | str | None = None) -> List[PubKey]:
    """Scan a directory for ``*.pub`` files.

    Returns a list of ``(filename, path, comment)`` tuples sorted by file
    name.  Passing ``ssh_dir`` is mainly useful for tests; callers in the
    application use the default ``~/.ssh``.
    """
    directory = Path(ssh_dir) if ssh_dir is not None else get_ssh_dir()
    if not directory.is_dir():
        return []

    results: List[PubKey] = []
    for path in sorted(glob.glob(os.path.join(str(directory), "*.pub"))):
        results.append((os.path.basename(path), path, read_comment(path)))
    return results


def copy_to_clipboard(text: str) -> Tuple[bool, str]:
    """Copy *text* to the system clipboard.

    ``pyperclip`` is preferred; a ``tkinter`` fallback covers environments
    where pyperclip has no usable clipboard provider.  Returns a
    ``(success, error_message)`` pair so callers can surface a useful
    notification on failure.
    """
    last_error: str

    if pyperclip is not None:
        try:
            pyperclip.copy(text)
            return True, ""
        except Exception as exc:  # pyperclip raises PyperclipException
            last_error = f"pyperclip: {exc}"
    else:
        last_error = "pyperclip 未安装"

    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update()
        root.destroy()
        return True, ""
    except Exception as exc:
        return False, f"{last_error}; tk: {exc}"

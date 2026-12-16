"""GUI-independent SSH key generation logic.

Wraps the platform's ``ssh-keygen`` binary so the tray UI can offer a
"generate key" form.  All functions here are safe to import on headless CI:
``ssh-keygen`` is only invoked inside :func:`generate_key`, and callers can
inject a fake runner in tests.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

# Supported algorithms and the bit lengths that make sense for each.
# Ed25519 has a fixed length and ssh-keygen rejects ``-b`` for it.
KEY_TYPES: Dict[str, Dict[str, object]] = {
    "ed25519": {"bits": [256], "default": 256},
    "rsa": {"bits": [2048, 3072, 4096, 8192], "default": 4096},
    "ecdsa": {"bits": [256, 384, 521], "default": 256},
}
DEFAULT_KEY_TYPE = "ed25519"

# Runner signature: (argv) -> (returncode, stdout, stderr)
Runner = Callable[[List[str]], Tuple[int, str, str]]


@dataclass(frozen=True)
class KeyOptions:
    """User choices from the generate-key dialog."""

    key_type: str
    bits: int
    comment: str = ""
    passphrase: str = ""
    filename: str = ""


def key_types() -> List[str]:
    return list(KEY_TYPES)


def supported_bits(key_type: str) -> List[int]:
    info = KEY_TYPES.get(key_type)
    return list(info["bits"]) if info else []  # type: ignore[arg-type]


def default_bits(key_type: str) -> int:
    info = KEY_TYPES.get(key_type, KEY_TYPES[DEFAULT_KEY_TYPE])
    return int(info["default"])  # type: ignore[arg-type]


def default_filename(key_type: str, ssh_dir: os.PathLike | str | None = None) -> str:
    """Suggest ``id_<type>``, adding a numeric suffix if it already exists."""
    directory = Path(ssh_dir) if ssh_dir is not None else Path(os.path.expanduser("~/.ssh"))
    base = f"id_{key_type}"
    candidate = base
    counter = 1
    while (directory / candidate).exists() or (directory / (candidate + ".pub")).exists():
        candidate = f"{base}_{counter}"
        counter += 1
    return candidate


_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def validate_options(options: KeyOptions, ssh_dir: os.PathLike | str | None = None) -> str:
    """Return an error message, or ``""`` when *options* are valid."""
    if options.key_type not in KEY_TYPES:
        return f"Unsupported key type: {options.key_type}"
    if options.bits not in supported_bits(options.key_type):
        return f"Invalid key length for {options.key_type}: {options.bits}"
    filename = options.filename.strip()
    if not filename or not _FILENAME_RE.match(filename):
        return "Invalid filename: use letters, digits, dot, dash or underscore"
    directory = Path(ssh_dir) if ssh_dir is not None else Path(os.path.expanduser("~/.ssh"))
    if (directory / filename).exists() or (directory / (filename + ".pub")).exists():
        return f"Key already exists: {filename}"
    return ""


def build_command(options: KeyOptions, private_path: os.PathLike | str) -> List[str]:
    """Build the ``ssh-keygen`` argv (no shell, safe for odd passphrases)."""
    command = ["ssh-keygen", "-q", "-t", options.key_type]
    if options.key_type != "ed25519":
        command += ["-b", str(options.bits)]
    comment = options.comment.strip()
    if comment:
        command += ["-C", comment]
    # -N takes the passphrase verbatim; an empty string means "no password".
    command += ["-N", options.passphrase, "-f", os.fspath(private_path)]
    return command


def find_ssh_keygen() -> Optional[str]:
    """Locate ``ssh-keygen`` on PATH (including Windows' OpenSSH folder)."""
    found = shutil.which("ssh-keygen")
    if found:
        return found
    if os.name == "nt":
        candidate = r"C:\Windows\System32\OpenSSH\ssh-keygen.exe"
        if os.path.isfile(candidate):
            return candidate
    return None


def _default_runner(argv: List[str]) -> Tuple[int, str, str]:
    completed = subprocess.run(argv, capture_output=True, text=True, check=False)
    return completed.returncode, completed.stdout or "", completed.stderr or ""


def generate_key(
    options: KeyOptions,
    ssh_dir: os.PathLike | str | None = None,
    runner: Runner | None = None,
    ssh_keygen: str | None = None,
) -> Tuple[bool, str, Optional[Path], Optional[Path]]:
    """Generate a key pair.

    Returns ``(success, message, private_path, public_path)``.  ``message``
    carries an error description on failure and is empty on success.
    """
    error = validate_options(options, ssh_dir)
    if error:
        return False, error, None, None

    binary = ssh_keygen or find_ssh_keygen()
    if not binary:
        return False, "ssh-keygen not found on this system", None, None

    directory = Path(ssh_dir) if ssh_dir is not None else Path(os.path.expanduser("~/.ssh"))
    try:
        directory.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            directory.chmod(0o700)
    except Exception as exc:
        return False, f"Cannot prepare SSH directory: {exc}", None, None

    private_path = directory / options.filename
    public_path = directory / (options.filename + ".pub")
    command = build_command(options, private_path)
    command[0] = binary  # honour discovered/overridden binary path

    try:
        code, stdout, stderr = (runner or _default_runner)(command)
    except Exception as exc:
        return False, f"Failed to run ssh-keygen: {exc}", None, None

    if code != 0:
        detail = (stderr or stdout or f"exit code {code}").strip()
        return False, detail, None, None
    if not private_path.exists() or not public_path.exists():
        return False, "ssh-keygen did not create both key files", None, None
    return True, "", private_path, public_path

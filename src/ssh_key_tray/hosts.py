"""Host-to-key mapping logic (GUI-independent).

Two sources are combined:

1. ``~/.ssh/config`` entries that declare ``Host`` + ``IdentityFile``;
2. a small JSON mapping file (``~/.ssh_key_tray_hosts.json``) maintained by
   the tray's "add host" action.

Selecting a key for a host does two things: it copies that key's public half
to the clipboard and records ``IdentityFile <private key>`` under the host's
``Host`` block in ``~/.ssh/config`` (a backup is kept first).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_MAPPING_FILE = Path.home() / ".ssh_key_tray_hosts.json"
BACKUP_SUFFIX = ".ssh-key-tray.bak"


@dataclass(frozen=True)
class HostEntry:
    """A host (domain / IP / alias) and its associated private key."""

    host: str
    key_path: str
    source: str  # "config" or "mapping"


def _ssh_dir(ssh_dir: os.PathLike | str | None = None) -> Path:
    return Path(ssh_dir) if ssh_dir is not None else Path(os.path.expanduser("~/.ssh"))


def config_path(ssh_dir: os.PathLike | str | None = None) -> Path:
    return _ssh_dir(ssh_dir) / "config"


def expand_path(value: str) -> str:
    """Expand ``~`` and surrounding quotes from an IdentityFile value."""
    return os.path.expanduser(value.strip().strip('"').strip("'"))


def _pattern_matches(pattern: str, host: str) -> bool:
    return fnmatchcase(host.lower(), pattern.lower())


def list_pub_keys(ssh_dir: os.PathLike | str | None = None) -> List[str]:
    """Return private-key paths that have a matching ``.pub`` file."""
    directory = _ssh_dir(ssh_dir)
    if not directory.is_dir():
        return []
    keys: List[str] = []
    for pub in sorted(directory.glob("*.pub")):
        private = pub.with_suffix("")
        if private.is_file():
            keys.append(os.fspath(private))
    return keys


def _split_blocks(text: str) -> List[Tuple[int, int, List[str]]]:
    """Return ``(host_line_index, end_index, patterns)`` for each Host block."""
    lines = text.splitlines()
    blocks: List[Tuple[int, int, List[str]]] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not (stripped.lower().startswith("host ") and len(stripped.split()) > 1):
            continue
        patterns = stripped.split()[1:]
        end = index + 1
        while end < len(lines):
            following = lines[end].strip()
            if not following or following.startswith("#"):
                end += 1
                continue
            # A new top-level keyword (no leading whitespace) ends the block.
            if not lines[end][:1].isspace():
                break
            end += 1
        blocks.append((index, end, patterns))
    return blocks


def parse_config_entries(config: os.PathLike | str) -> List[HostEntry]:
    """Extract ``Host``/``IdentityFile`` pairs from an OpenSSH config file."""
    try:
        text = Path(config).read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []

    entries: List[HostEntry] = []
    seen = set()
    for start, end, patterns in _split_blocks(text):
        identity: Optional[str] = None
        for line in text.splitlines()[start + 1 : end]:
            stripped = line.strip()
            if stripped.lower().startswith("identityfile "):
                identity = expand_path(stripped.split(None, 1)[1])
                break
        if not identity:
            continue
        for pattern in patterns:
            # Only concrete hosts go into the menu; wildcard patterns would
            # produce meaningless selectable entries.
            if "*" in pattern or "?" in pattern:
                continue
            if pattern.lower() in seen:
                continue
            seen.add(pattern.lower())
            entries.append(HostEntry(pattern, identity, "config"))
    return entries


def load_mappings(path: os.PathLike | str | None = None) -> Dict[str, str]:
    """Load the custom ``host -> private key`` mapping (empty on error)."""
    target = Path(path) if path is not None else DEFAULT_MAPPING_FILE
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}
        return {str(k).strip(): expand_path(str(v)) for k, v in data.items() if str(k).strip()}
    except Exception:
        return {}


def save_mappings(mappings: Dict[str, str], path: os.PathLike | str | None = None) -> bool:
    target = Path(path) if path is not None else DEFAULT_MAPPING_FILE
    try:
        target.write_text(
            json.dumps(mappings, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        return True
    except Exception:
        return False


def add_mapping(host: str, key_path: str, path: os.PathLike | str | None = None) -> Tuple[bool, str]:
    host = host.strip()
    if not re.match(r"^[A-Za-z0-9._:-]+$", host):
        return False, "Invalid host (use a domain, IP or host alias)"
    if not key_path.strip():
        return False, "A private key must be selected"
    mappings = load_mappings(path)
    mappings[host] = expand_path(key_path)
    return (True, "") if save_mappings(mappings, path) else (False, "Cannot save host mapping")


def remove_mapping(host: str, path: os.PathLike | str | None = None) -> Tuple[bool, str]:
    mappings = load_mappings(path)
    matches = [key for key in mappings if key.lower() == host.strip().lower()]
    if not matches:
        return False, "Host mapping not found"
    for key in matches:
        del mappings[key]
    return (True, "") if save_mappings(mappings, path) else (False, "Cannot save host mapping")


def merge_hosts(
    ssh_dir: os.PathLike | str | None = None,
    mapping_path: os.PathLike | str | None = None,
) -> List[HostEntry]:
    """Combine config and custom mappings; custom entries win on conflicts."""
    entries = parse_config_entries(config_path(ssh_dir))
    for host, key in load_mappings(mapping_path).items():
        entries = [entry for entry in entries if entry.host.lower() != host.lower()]
        entries.append(HostEntry(host, key, "mapping"))
    return sorted(entries, key=lambda entry: entry.host.lower())


def public_key_for(private_path: os.PathLike | str) -> str:
    path = Path(private_path)
    return os.fspath(path if path.suffix == ".pub" else Path(str(path) + ".pub"))


def _update_config_text(text: str, host: str, key_path: str) -> str:
    """Return config text with IdentityFile set for *host*.

    Wildcard blocks (``Host *``) are never modified — they apply to every
    host and rewriting one would silently change unrelated connections.
    """
    lines = text.splitlines()
    blocks = _split_blocks(text)
    wildcard_insert_at: Optional[int] = None

    for start, end, patterns in blocks:
        concrete = [p for p in patterns if "*" not in p and "?" not in p]
        if any(_pattern_matches(pattern, host) for pattern in concrete):
            indent = lines[start][: len(lines[start]) - len(lines[start].lstrip())]
            identity_line = f"{indent}    IdentityFile {key_path}"
            for index in range(start + 1, end):
                if lines[index].strip().lower().startswith("identityfile "):
                    lines[index] = identity_line
                    break
            else:
                lines.insert(start + 1, identity_line)
            return "\n".join(lines).rstrip() + "\n"

        if wildcard_insert_at is None and any(
            "*" in pattern or "?" in pattern for pattern in patterns
        ) and any(_pattern_matches(pattern, host) for pattern in patterns):
            wildcard_insert_at = start

    new_block = [f"Host {host}", f"    IdentityFile {key_path}", ""]
    if wildcard_insert_at is not None:
        lines[wildcard_insert_at:wildcard_insert_at] = new_block
    else:
        if lines and lines[-1].strip():
            lines.append("")
        lines += new_block
    return "\n".join(lines).rstrip() + "\n"


def set_identity_file(
    host: str,
    key_path: str,
    ssh_dir: os.PathLike | str | None = None,
) -> Tuple[bool, str]:
    """Write ``IdentityFile`` for *host*; keep a backup of the original config."""
    if not re.match(r"^[A-Za-z0-9._:-]+$", host.strip()):
        return False, "Invalid host"
    target = config_path(ssh_dir)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        original = target.read_text(encoding="utf-8", errors="ignore") if target.exists() else ""
        updated = _update_config_text(original, host.strip(), expand_path(key_path))
        if original and original != updated:
            target.with_name(target.name + BACKUP_SUFFIX).write_text(original, encoding="utf-8")
        temp = target.with_name(target.name + ".ssh-key-tray.tmp")
        temp.write_text(updated, encoding="utf-8")
        os.replace(temp, target)
        if os.name != "nt":
            target.chmod(0o600)
        return True, ""
    except Exception as exc:
        return False, f"Cannot update SSH config: {exc}"

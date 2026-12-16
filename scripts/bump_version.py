#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bump the project version and auto-generate its CHANGELOG section from git.

The version lives in exactly one place -- ``src/ssh_key_tray/__init__.py``.
Both ``pyproject.toml`` and the build script read it from there.

Usage::

    python scripts/bump_version.py 1.2.3
    python scripts/bump_version.py patch
    python scripts/bump_version.py minor
    python scripts/bump_version.py major
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changelog  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = ROOT / "src" / "ssh_key_tray" / "__init__.py"
CHANGELOG = ROOT / "CHANGELOG.md"
REPO_URL = "https://github.com/xiaoxiaocoder/ssh-key-tray"


def current_version() -> str:
    text = VERSION_FILE.read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
    if not match:
        raise SystemExit("Unable to find __version__ in src/ssh_key_tray/__init__.py")
    return match.group(1)


def resolve_version(current: str, spec: str) -> str:
    if re.fullmatch(r"\d+\.\d+\.\d+", spec):
        return spec
    parts = [int(part) for part in current.split(".")]
    while len(parts) < 3:
        parts.append(0)
    major, minor, patch = parts[:3]
    if spec == "major":
        return f"{major + 1}.0.0"
    if spec == "minor":
        return f"{major}.{minor + 1}.0"
    if spec == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise SystemExit(f"Invalid version spec: {spec}")


def update_version(new: str) -> None:
    text = VERSION_FILE.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'(?m)^__version__\s*=\s*"[^"]+"',
        f'__version__ = "{new}"',
        text,
        count=1,
    )
    if count != 1:
        raise SystemExit("Failed to update __version__")
    VERSION_FILE.write_text(updated, encoding="utf-8")


def update_changelog(old: str, new: str) -> None:
    if not CHANGELOG.is_file():
        return
    text = CHANGELOG.read_text(encoding="utf-8")
    # Auto-generate the section from commits since the previous tag. The old
    # version tag is the natural boundary even before the new tag is created.
    since = f"v{old}" if changelog._git("rev-parse", f"v{old}^{{commit}}") else None
    section = changelog.changelog_section(new, date.today().isoformat(), since=since)
    marker = "## [Unreleased]"
    if marker in text:
        text = text.replace(marker, f"## [Unreleased]\n\n{section.rstrip()}\n", 1)
    else:
        lines = text.splitlines(keepends=True)
        insert_at = next((i for i, line in enumerate(lines) if line.startswith("## ")), len(lines))
        lines.insert(insert_at, stamp + "\n")
        text = "".join(lines)

    # Keep the comparison/release links at the bottom in sync.
    text = text.replace(
        f"[Unreleased]: {REPO_URL}/compare/v{old}...HEAD",
        f"[Unreleased]: {REPO_URL}/compare/v{new}...HEAD",
    )
    link_line = f"[{new}]: {REPO_URL}/releases/tag/v{new}"
    if link_line not in text:
        text = text.rstrip("\n") + "\n" + link_line + "\n"
    CHANGELOG.write_text(text, encoding="utf-8")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: bump_version.py <new-version|major|minor|patch>")
    old = current_version()
    new = resolve_version(old, sys.argv[1])
    update_version(new)
    update_changelog(old, new)
    print(f"Version bumped from {old} to {new}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

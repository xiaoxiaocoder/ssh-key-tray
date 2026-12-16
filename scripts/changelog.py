#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate CHANGELOG entries and categorized release notes from git history.

Commits are grouped by conventional-commit prefixes:

    feat:       -> 新增
    fix:        -> 修复
    perf/refactor: -> 优化
    docs:       -> 文档
    everything else -> 其他

Used by ``scripts/bump_version.py`` (fills the new version section) and by
``.github/workflows/build.yml`` (produces the GitHub Release body).
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SECTIONS = ("新增", "修复", "优化", "文档", "其他")
_PREFIX_TO_SECTION = {
    "feat": "新增",
    "feature": "新增",
    "新增": "新增",
    "fix": "修复",
    "bugfix": "修复",
    "修复": "修复",
    "解决": "修复",
    "perf": "优化",
    "refactor": "优化",
    "optimize": "优化",
    "优化": "优化",
    "docs": "文档",
    "文档": "文档",
}
# Chore-style commits are useful in the full CHANGELOG but kept out of the
# user-facing release notes by default.
_CHORE_PREFIXES = {"chore", "ci", "build", "test", "style", "revert"}


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def previous_tag() -> str:
    """Return the tag before HEAD, or an empty string when none exists."""
    return _git("describe", "--tags", "--abbrev=0", "HEAD^")


def collect_commits(since: str | None = None) -> list[tuple[str, str]]:
    """Return ``(subject, prefix)`` pairs since *since* (or the last tag)."""
    start = since if since is not None else previous_tag()
    rev_range = f"{start}..HEAD" if start else "HEAD"
    raw = _git("log", "--no-merges", "--pretty=format:%s%x1f%h", rev_range)
    commits: list[tuple[str, str]] = []
    for line in raw.splitlines():
        if "\x1f" not in line:
            continue
        subject, short_hash = line.split("\x1f", 1)
        subject = subject.strip()
        if not subject:
            continue
        match = re.match(r"^([^\s(:]+)", subject)
        prefix = match.group(1).lower() if match else ""
        commits.append((f"{subject} ({short_hash.strip()})", prefix))
    return commits


def group(commits: list[tuple[str, str]], include_chore: bool = True) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {section: [] for section in SECTIONS}
    for subject, prefix in commits:
        if not include_chore and prefix in _CHORE_PREFIXES:
            continue
        section = _PREFIX_TO_SECTION.get(prefix, "其他")
        grouped[section].append(f"- {subject}")
    return grouped


def render(
    grouped: dict[str, list[str]],
    version: str | None = None,
    date_str: str | None = None,
    heading_level: int = 3,
) -> str:
    """Render grouped commits to markdown."""
    lines: list[str] = []
    if version:
        title = f"[{version}]" + (f" - {date_str}" if date_str else "")
        lines.append(f"## {title}")
        lines.append("")
    hashes = "#" * heading_level
    for section in SECTIONS:
        items = grouped.get(section) or []
        if not items:
            continue
        lines.append(f"{hashes} {section}")
        lines.append("")
        lines.extend(items)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def release_notes(since: str | None = None) -> str:
    """Markdown body for a GitHub Release (excludes chore commits)."""
    commits = collect_commits(since)
    return render(group(commits, include_chore=False), heading_level=3)


def changelog_section(version: str, date_str: str, since: str | None = None) -> str:
    """Markdown section for CHANGELOG.md (includes chore commits)."""
    commits = collect_commits(since)
    return render(group(commits, include_chore=True), version=version, date_str=date_str)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="version for CHANGELOG heading, e.g. 1.0.1")
    parser.add_argument("--date", help="date for CHANGELOG heading (default: today)")
    parser.add_argument("--since", help="git ref to start from (default: previous tag)")
    parser.add_argument("--output", type=Path, help="write markdown to this file")
    parser.add_argument(
        "--changelog",
        action="store_true",
        help="include chore commits (for CHANGELOG.md instead of release notes)",
    )
    args = parser.parse_args()

    if args.changelog:
        if not args.version:
            parser.error("--changelog requires --version")
        from datetime import date

        text = changelog_section(args.version, args.date or date.today().isoformat(), args.since)
    else:
        text = release_notes(args.since)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

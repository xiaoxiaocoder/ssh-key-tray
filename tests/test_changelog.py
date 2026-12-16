"""Tests for changelog/release-note generation."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import changelog  # noqa: E402


def test_prefix_mapping():
    assert changelog._PREFIX_TO_SECTION["feat"] == "新增"
    assert changelog._PREFIX_TO_SECTION["fix"] == "修复"
    assert changelog._PREFIX_TO_SECTION["perf"] == "优化"
    assert changelog._PREFIX_TO_SECTION["docs"] == "文档"


def test_group_categorizes_and_filters_chore():
    commits = [
        ("feat: add settings menu (aaa1)", "feat"),
        ("fix: copy failed (bbb2)", "fix"),
        ("perf: faster scan (ccc3)", "perf"),
        ("docs: update readme (ddd4)", "docs"),
        ("random subject (eee5)", ""),
        ("chore: tidy imports (fff6)", "chore"),
    ]
    user = changelog.group(commits, include_chore=False)
    assert user["新增"] == ["- feat: add settings menu (aaa1)"]
    assert user["修复"] == ["- fix: copy failed (bbb2)"]
    assert user["优化"] == ["- perf: faster scan (ccc3)"]
    assert user["文档"] == ["- docs: update readme (ddd4)"]
    assert user["其他"] == ["- random subject (eee5)"]
    assert all("chore" not in item for items in user.values() for item in items)

    full = changelog.group(commits, include_chore=True)
    assert "- chore: tidy imports (fff6)" in full["其他"]


def test_render_includes_headings_only_for_nonempty():
    grouped = {key: [] for key in changelog.SECTIONS}
    grouped["新增"] = ["- feat: x (abc)"]
    grouped["修复"] = ["- fix: y (def)"]
    text = changelog.render(grouped, version="1.2.3", date_str="2026-01-01")
    assert text.startswith("## [1.2.3] - 2026-01-01")
    assert "### 新增" in text and "### 修复" in text
    assert "### 文档" not in text
    assert text.rstrip().endswith("(def)")


def test_release_notes_from_real_history():
    notes = changelog.release_notes()
    assert isinstance(notes, str)
    # At minimum the generator must not crash and must return markdown.
    assert "###" in notes or notes.strip() == ""

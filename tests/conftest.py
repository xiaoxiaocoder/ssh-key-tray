"""Shared fixtures."""

from pathlib import Path

import pytest


@pytest.fixture
def ssh_dir(tmp_path: Path) -> Path:
    """A fake ``~/.ssh`` directory with a mix of key, non-key and empty files."""
    directory = tmp_path / ".ssh"
    directory.mkdir()
    (directory / "id_ed25519.pub").write_text(
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ me@laptop\n", encoding="utf-8"
    )
    (directory / "id_rsa.pub").write_text(
        "ssh-rsa AAAAB3NzaC1yc2EAAAADAQAB server@example\n", encoding="utf-8"
    )
    (directory / "no_comment.pub").write_text(
        "ssh-ed25519 AAAAOnlyTwoFields\n", encoding="utf-8"
    )
    (directory / "empty.pub").write_text("", encoding="utf-8")
    (directory / "known_hosts").write_text("ignore me", encoding="utf-8")
    return directory


@pytest.fixture
def recorded_notifications(monkeypatch):
    """Capture app._notify calls without needing a real tray icon."""
    from ssh_key_tray import app

    messages = []
    monkeypatch.setattr(app, "_notify", lambda message, title=None: messages.append(message))
    return messages

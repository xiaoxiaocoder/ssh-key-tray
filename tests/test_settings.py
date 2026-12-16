"""Tests for start-on-boot preference handling.

OS-level writes are mocked so these tests are safe on any platform.
"""

from ssh_key_tray import settings


def test_autostart_defaults_to_enabled(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert settings.is_autostart_enabled() is True


def test_launch_command_is_a_nonempty_list():
    command = settings.launch_command()
    assert isinstance(command, list) and command
    assert all(isinstance(part, str) for part in command)


def test_apply_autostart_persists_and_saves_preference(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(settings, "_enable_windows", lambda command: True)
    monkeypatch.setattr(settings, "_disable_windows", lambda: True)
    monkeypatch.setattr(settings, "_enable_macos", lambda command: True)
    monkeypatch.setattr(settings, "_disable_macos", lambda: True)
    monkeypatch.setattr(settings, "_enable_linux", lambda command: True)
    monkeypatch.setattr(settings, "_disable_linux", lambda: True)

    ok, state = settings.apply_autostart(False)
    assert ok is True and state == "off"
    assert settings.is_autostart_enabled() is False

    ok, state = settings.apply_autostart(True)
    assert ok is True and state == "on"
    assert settings.is_autostart_enabled() is True


def test_apply_autostart_reports_failure_but_saves_preference(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(settings, "_enable_windows", lambda command: False)
    monkeypatch.setattr(settings, "_enable_macos", lambda command: False)
    monkeypatch.setattr(settings, "_enable_linux", lambda command: False)

    ok, state = settings.apply_autostart(True)
    assert ok is False and state == "on"
    assert settings.is_autostart_enabled() is True

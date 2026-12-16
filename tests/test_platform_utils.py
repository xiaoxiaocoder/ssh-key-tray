"""Tests for platform detection and file-manager launching."""

import re

import pytest

from ssh_key_tray import platform_utils as pu


def test_platform_tag_shape():
    tag = pu.get_platform_tag()
    assert re.fullmatch(r"[a-z]+-[a-z0-9_]+", tag), tag


@pytest.mark.parametrize(
    "system,machine,expected",
    [
        ("Windows", "AMD64", "windows-x86_64"),
        ("Darwin", "arm64", "macos-arm64"),
        ("Linux", "x86_64", "linux-x86_64"),
        ("Linux", "aarch64", "linux-arm64"),
    ],
)
def test_platform_tag_normalization(monkeypatch, system, machine, expected):
    monkeypatch.setattr(pu.platform, "system", lambda: system)
    monkeypatch.setattr(pu.platform, "machine", lambda: machine)
    assert pu.get_platform_tag() == expected


def test_open_in_file_manager_windows(monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(pu.sys, "platform", "win32")
    monkeypatch.setattr(pu.os, "startfile", lambda path: opened.append(path), raising=False)
    assert pu.open_in_file_manager(tmp_path) is True
    assert opened == [str(tmp_path)]


@pytest.mark.parametrize("platform_name,command", [("darwin", "open"), ("linux", "xdg-open")])
def test_open_in_file_manager_posix(monkeypatch, tmp_path, platform_name, command):
    calls = []
    monkeypatch.setattr(pu.sys, "platform", platform_name)
    monkeypatch.setattr(pu.subprocess, "Popen", lambda args: calls.append(args))
    assert pu.open_in_file_manager(tmp_path) is True
    assert calls == [[command, str(tmp_path)]]


def test_open_in_file_manager_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(pu.sys, "platform", "linux")
    monkeypatch.setattr(pu.subprocess, "Popen", lambda args: (_ for _ in ()).throw(OSError("no display")))
    assert pu.open_in_file_manager(tmp_path) is False

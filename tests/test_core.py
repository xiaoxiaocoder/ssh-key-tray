"""Tests for GUI-independent core helpers."""

import sys
import types

import pytest

from ssh_key_tray import core


def test_get_ssh_dir_endswith_ssh():
    assert core.get_ssh_dir().name == ".ssh"


def test_read_comment_returns_third_field(ssh_dir):
    assert core.read_comment(ssh_dir / "id_ed25519.pub") == "me@laptop"


def test_read_comment_empty_when_missing_field(ssh_dir):
    assert core.read_comment(ssh_dir / "no_comment.pub") == ""


def test_read_comment_empty_when_file_missing(ssh_dir):
    assert core.read_comment(ssh_dir / "does-not-exist.pub") == ""


def test_read_pubkey_strips_whitespace(ssh_dir):
    content = core.read_pubkey(ssh_dir / "id_rsa.pub")
    assert content == "ssh-rsa AAAAB3NzaC1yc2EAAAADAQAB server@example"


def test_list_pubkeys_sorted_and_filtered(ssh_dir):
    keys = core.list_pubkeys(ssh_dir)
    names = [name for name, _, _ in keys]
    assert names == sorted(names)
    assert names == ["empty.pub", "id_ed25519.pub", "id_rsa.pub", "no_comment.pub"]
    assert all(path.endswith(".pub") for _, path, _ in keys)
    assert dict((name, comment) for name, _, comment in keys)["id_rsa.pub"] == "server@example"


def test_list_pubkeys_missing_directory(tmp_path):
    assert core.list_pubkeys(tmp_path / "missing") == []


def test_copy_to_clipboard_prefers_pyperclip(monkeypatch):
    copied = []

    class FakePyperclip:
        @staticmethod
        def copy(text):
            copied.append(text)

    monkeypatch.setattr(core, "pyperclip", FakePyperclip)
    ok, error = core.copy_to_clipboard("hello")
    assert ok is True and error == ""
    assert copied == ["hello"]


def test_copy_to_clipboard_falls_back_to_tkinter(monkeypatch):
    class FakeTk:
        clipboard = []

        def withdraw(self):
            pass

        def clipboard_clear(self):
            FakeTk.clipboard.clear()

        def clipboard_append(self, text):
            FakeTk.clipboard.append(text)

        def update(self):
            pass

        def destroy(self):
            pass

    fake_tkinter = types.ModuleType("tkinter")
    fake_tkinter.Tk = FakeTk
    monkeypatch.setitem(sys.modules, "tkinter", fake_tkinter)

    class BrokenPyperclip:
        @staticmethod
        def copy(text):
            raise RuntimeError("no clipboard provider")

    monkeypatch.setattr(core, "pyperclip", BrokenPyperclip)
    ok, error = core.copy_to_clipboard("fallback text")
    assert ok is True and error == ""
    assert FakeTk.clipboard == ["fallback text"]


def test_copy_to_clipboard_reports_failure(monkeypatch):
    class BrokenPyperclip:
        @staticmethod
        def copy(text):
            raise RuntimeError("boom")

    monkeypatch.setattr(core, "pyperclip", BrokenPyperclip)
    monkeypatch.setitem(sys.modules, "tkinter", None)

    ok, error = core.copy_to_clipboard("text")
    assert ok is False
    assert "pyperclip" in error and "tk" in error

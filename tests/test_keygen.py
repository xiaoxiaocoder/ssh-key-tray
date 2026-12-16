"""Tests for the GUI-independent SSH key generation logic."""

from pathlib import Path

import pytest

from ssh_key_tray import keygen


def test_key_types_and_bits():
    assert set(keygen.key_types()) == {"ed25519", "rsa", "ecdsa"}
    assert keygen.supported_bits("ed25519") == [256]
    assert 4096 in keygen.supported_bits("rsa")
    assert keygen.supported_bits("unknown") == []
    assert keygen.default_bits("rsa") == 4096


def test_build_command_ed25519_has_no_bits():
    options = keygen.KeyOptions("ed25519", 256, "me@pc", "", "id_ed25519")
    command = keygen.build_command(options, "/keys/id_ed25519")
    assert command == [
        "ssh-keygen", "-q", "-t", "ed25519", "-C", "me@pc", "-N", "", "-f", "/keys/id_ed25519"
    ]


def test_build_command_rsa_with_passphrase():
    options = keygen.KeyOptions("rsa", 4096, "", "p@ss word", "id_rsa")
    command = keygen.build_command(options, "/keys/id_rsa")
    assert command[:5] == ["ssh-keygen", "-q", "-t", "rsa", "-b"]
    assert command[5] == "4096"
    assert "-N" in command and "p@ss word" in command  # passed verbatim, no shell


def test_default_filename_avoids_collisions(ssh_dir):
    assert keygen.default_filename("rsa", ssh_dir) == "id_rsa_1"
    (ssh_dir / "id_ed25519").write_text("private", encoding="utf-8")
    assert keygen.default_filename("ed25519", ssh_dir) == "id_ed25519_1"
    (ssh_dir / "id_ed25519_1.pub").write_text("public", encoding="utf-8")
    assert keygen.default_filename("ed25519", ssh_dir) == "id_ed25519_2"


def test_validate_options_rejects_bad_input(ssh_dir):
    assert keygen.validate_options(keygen.KeyOptions("ed25519", 256, "", "", "ok"), ssh_dir) == ""
    assert keygen.validate_options(keygen.KeyOptions("dsa", 1024, "", "", "ok"), ssh_dir)
    assert keygen.validate_options(keygen.KeyOptions("rsa", 512, "", "", "ok"), ssh_dir)
    assert keygen.validate_options(keygen.KeyOptions("rsa", 2048, "", "", "../escape"), ssh_dir)
    assert keygen.validate_options(
        keygen.KeyOptions("rsa", 2048, "", "", "id_rsa"), ssh_dir
    )  # already exists in fixture


def test_generate_key_success_with_fake_runner(tmp_path, monkeypatch):
    directory = tmp_path / "keys"
    calls = []

    def fake_runner(argv):
        calls.append(argv)
        private = Path(argv[-1])
        private.write_text("PRIVATE", encoding="utf-8")
        Path(str(private) + ".pub").write_text("PUBLIC", encoding="utf-8")
        return 0, "", ""

    options = keygen.KeyOptions("ed25519", 256, "me@pc", "", "id_ed25519")
    ok, message, private, public = keygen.generate_key(
        options, directory, runner=fake_runner, ssh_keygen="ssh-keygen"
    )
    assert ok and message == ""
    assert private == directory / "id_ed25519"
    assert public == directory / "id_ed25519.pub"
    assert calls[0][0] == "ssh-keygen"


def test_generate_key_failure_reports_stderr(tmp_path):
    def failing_runner(_argv):
        return 1, "", "ssh-keygen: permission denied"

    options = keygen.KeyOptions("rsa", 2048, "", "", "id_rsa")
    ok, message, private, public = keygen.generate_key(
        options, tmp_path, runner=failing_runner, ssh_keygen="ssh-keygen"
    )
    assert not ok and "permission denied" in message
    assert private is None and public is None


def test_generate_key_without_binary(tmp_path, monkeypatch):
    monkeypatch.setattr(keygen, "find_ssh_keygen", lambda: None)
    options = keygen.KeyOptions("ed25519", 256, "", "", "id_ed25519")
    ok, message, *_ = keygen.generate_key(options, tmp_path)
    assert not ok and "not found" in message

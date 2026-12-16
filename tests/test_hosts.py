"""Tests for host/config mapping logic."""

from pathlib import Path

import pytest

from ssh_key_tray import hosts


@pytest.fixture
def config_file(tmp_path: Path) -> Path:
    config = tmp_path / "config"
    config.write_text(
        "Host github.com\n"
        "    HostName github.com\n"
        "    IdentityFile ~/.ssh/id_ed25519\n"
        "\n"
        "Host server\n"
        "    HostName 10.0.0.5\n"
        "    IdentityFile ~/.ssh/id_rsa\n"
        "\n"
        "Host *\n"
        "    ServerAliveInterval 60\n",
        encoding="utf-8",
    )
    return config


def test_parse_config_entries(config_file, monkeypatch):
    monkeypatch.setattr(hosts.os.path, "expanduser", lambda value: value.replace("~", "/home/u"))
    entries = hosts.parse_config_entries(config_file)
    assert [(e.host, e.key_path, e.source) for e in entries] == [
        ("github.com", "/home/u/.ssh/id_ed25519", "config"),
        ("server", "/home/u/.ssh/id_rsa", "config"),
    ]


def test_parse_config_missing_file(tmp_path):
    assert hosts.parse_config_entries(tmp_path / "nope") == []


def test_merge_hosts_custom_overrides_config(tmp_path, config_file, monkeypatch):
    monkeypatch.setattr(hosts.os.path, "expanduser", lambda value: value.replace("~", "/home/u"))
    mapping = tmp_path / "mapping.json"
    mapping.write_text('{"github.com": "/custom/key", "db.internal": "/keys/db"}', encoding="utf-8")
    entries = {e.host: e for e in hosts.merge_hosts(tmp_path, mapping)}
    assert entries["github.com"].key_path == "/custom/key"
    assert entries["github.com"].source == "mapping"
    assert entries["db.internal"].source == "mapping"
    assert entries["server"].source == "config"


def test_set_identity_file_replaces_existing(config_file, monkeypatch):
    monkeypatch.setattr(hosts.os.path, "expanduser", lambda value: value.replace("~", "/home/u"))
    ok, error = hosts.set_identity_file("github.com", "~/.ssh/id_new", config_file.parent)
    assert ok, error
    text = config_file.read_text(encoding="utf-8")
    assert "IdentityFile /home/u/.ssh/id_new" in text
    assert "IdentityFile ~/.ssh/id_ed25519" not in text
    backup = config_file.with_name(config_file.name + hosts.BACKUP_SUFFIX)
    assert backup.exists() and "id_ed25519" in backup.read_text(encoding="utf-8")


def test_set_identity_file_appends_new_host(config_file, monkeypatch):
    monkeypatch.setattr(hosts.os.path, "expanduser", lambda value: value.replace("~", "/home/u"))
    ok, error = hosts.set_identity_file("new.example.com", "/keys/new", config_file.parent)
    assert ok, error
    text = config_file.read_text(encoding="utf-8")
    assert "Host new.example.com\n    IdentityFile /keys/new" in text


def test_set_identity_file_adds_identities_only(config_file, monkeypatch):
    """git push must use only the selected key, not every agent identity."""
    monkeypatch.setattr(hosts.os.path, "expanduser", lambda value: value.replace("~", "/home/u"))
    ok, error = hosts.set_identity_file("server", "/keys/new", config_file.parent)
    assert ok, error
    text = config_file.read_text(encoding="utf-8")
    assert "IdentityFile /keys/new" in text
    assert "IdentitiesOnly yes" in text
    assert text.count("IdentityFile ~/.ssh/id_rsa") == 0


def test_set_identity_file_collapses_duplicate_identities(tmp_path):
    """Only the chosen key may be offered, even if config listed several."""
    config = tmp_path / "config"
    config.write_text(
        "Host github.com\n"
        "    IdentityFile /keys/old_a\n"
        "    IdentityFile /keys/old_b\n"
        "    IdentitiesOnly no\n",
        encoding="utf-8",
    )
    ok, error = hosts.set_identity_file("github.com", "/keys/chosen", tmp_path)
    assert ok, error
    text = config.read_text(encoding="utf-8")
    assert text.count("IdentityFile") == 1
    assert "IdentityFile /keys/chosen" in text
    assert text.count("IdentitiesOnly") == 1
    assert "IdentitiesOnly yes" in text


def test_set_identity_file_normalizes_windows_path(tmp_path):
    ok, error = hosts.set_identity_file(
        "github.com", r"C:\Users\ZAWM\.ssh\id_ed25519", tmp_path
    )
    assert ok, error
    text = (tmp_path / "config").read_text(encoding="utf-8")
    assert "IdentityFile C:/Users/ZAWM/.ssh/id_ed25519" in text
    assert "IdentitiesOnly yes" in text


def test_remove_identity_file(tmp_path):
    hosts.set_identity_file("github.com", "/keys/id_ed25519", tmp_path)
    ok, error = hosts.remove_identity_file("github.com", tmp_path)
    assert ok, error
    text = (tmp_path / "config").read_text(encoding="utf-8")
    assert "IdentityFile" not in text
    assert "IdentitiesOnly" not in text


def test_set_identity_file_rejects_invalid_host(config_file):
    ok, error = hosts.set_identity_file("bad host; rm", "/keys/x", config_file.parent)
    assert not ok and "Invalid host" in error


def test_mapping_add_remove(tmp_path):
    import os

    mapping = tmp_path / "mapping.json"
    assert hosts.add_mapping("host.example.com", "~/.ssh/id_rsa", mapping)[0]
    assert hosts.load_mappings(mapping) == {
        "host.example.com": os.path.expanduser("~/.ssh/id_rsa")
    }
    assert hosts.add_mapping("bad host!", "/key", mapping)[0] is False
    assert hosts.remove_mapping("HOST.EXAMPLE.COM", mapping)[0]
    assert hosts.load_mappings(mapping) == {}
    assert hosts.remove_mapping("missing", mapping)[0] is False


def test_public_key_for():
    assert hosts.public_key_for("/keys/id_rsa") == str(Path("/keys/id_rsa")) + ".pub"
    assert hosts.public_key_for("/keys/id_rsa.pub") == str(Path("/keys/id_rsa.pub"))


def test_list_pub_keys(ssh_dir):
    keys = hosts.list_pub_keys(ssh_dir)
    names = {Path(key).name for key in keys}
    # Only .pub files with an existing private counterpart are offered.
    assert "id_ed25519" not in names  # fixture ssh_dir has no private files
    assert keys == []

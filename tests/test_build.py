"""Tests for packaging decisions in scripts/build.py.

The build script is intentionally a standalone CLI (not part of the installed
package), so load it from its file path.
"""

import hashlib
import importlib.util
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD_SCRIPT = ROOT / "scripts" / "build.py"


def _load_build_module():
    spec = importlib.util.spec_from_file_location("ssh_key_tray_build", BUILD_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_hidden_imports_include_flet_packages():
    build = _load_build_module()
    imports = build._hidden_imports()
    assert "flet" in imports
    assert "flet_desktop" in imports
    assert "pystray" in imports


def test_fingerprint_sidecar_matches_flet_expectations(tmp_path):
    build = _load_build_module()
    archive = tmp_path / "flet-windows.zip"
    payload = b"fake flet client archive"
    archive.write_bytes(payload)

    sidecar = build._flet_client_fingerprint(archive)
    digest, size = sidecar.read_text(encoding="ascii").split()
    assert digest == hashlib.sha256(payload).hexdigest()
    assert int(size) == len(payload)
    assert sidecar.name == "flet-windows.zip.sha256"


def test_build_command_bundles_client_and_sidecar(monkeypatch, tmp_path):
    build = _load_build_module()
    commands = []
    monkeypatch.setattr(build, "_run", lambda command: commands.append(command))

    archive = tmp_path / "flet-windows.zip"
    fingerprint = tmp_path / "flet-windows.zip.sha256"
    build.build_binary("ssh-key-tray-test", False, archive, fingerprint)
    command = commands[0]

    assert "--collect-all" in command
    assert "flet_desktop" in command
    additions = [
        command[index + 1]
        for index, flag in enumerate(command)
        if flag == "--add-data"
    ]
    assert any(part.endswith(".sha256" + os.pathsep + "flet_desktop/app")
               for part in additions)
    assert any(part.endswith(".zip" + os.pathsep + "flet_desktop/app")
               for part in additions)

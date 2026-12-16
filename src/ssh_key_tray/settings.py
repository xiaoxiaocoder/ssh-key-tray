"""User preferences: language and start-on-boot.

Preferences are stored in a small JSON file under the user's home directory
so they survive restarts and work identically from source and from a
PyInstaller bundle.  Start-on-boot is implemented per platform:

* Windows -- ``HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run``
* macOS   -- a LaunchAgent plist in ``~/Library/LaunchAgents``
* Linux   -- a freedesktop ``.desktop`` file in ``~/.config/autostart``

All OS interactions are best-effort and never raise; a failure is reported
to the caller as a ``(success, message)`` pair.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Tuple

CONFIG_PATH = Path.home() / ".ssh_key_tray.json"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LANGUAGE = "en"
DEFAULT_AUTOSTART = True  # checked by default, per product requirement

LABEL = "SSH Key Tray"
RUN_KEY = "SSHKeyTray"
PLIST_NAME = "com.xiaoxiaocoder.ssh-key-tray.plist"
DESKTOP_NAME = "ssh-key-tray.desktop"


def _load() -> dict:
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save(data: dict) -> bool:
    try:
        CONFIG_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return True
    except Exception:
        return False


def get_language() -> str:
    """Return the selected language code (``"en"`` or ``"zh"``)."""
    value = _load().get("language", DEFAULT_LANGUAGE)
    return value if value in ("en", "zh") else DEFAULT_LANGUAGE


def set_language(language: str) -> bool:
    """Persist the language preference."""
    if language not in ("en", "zh"):
        return False
    data = _load()
    data["language"] = language
    return _save(data)


def is_autostart_enabled() -> bool:
    """Return the desired autostart state (default: ``True``)."""
    return bool(_load().get("autostart", DEFAULT_AUTOSTART))


def launch_command() -> list[str]:
    """Build the command used to launch the app at login."""
    if getattr(sys, "frozen", False):
        return [sys.executable]
    # From a source checkout, launch via run.py with an absolute path so the
    # startup entry works regardless of the current working directory.
    return [sys.executable, str(PROJECT_ROOT / "run.py")]


def _enable_windows(command: list[str]) -> bool:
    try:
        import winreg  # available only on Windows

        value = subprocess.list2cmdline(command)
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(key, RUN_KEY, 0, winreg.REG_SZ, value)
        return True
    except Exception:
        return False


def _disable_windows() -> bool:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.DeleteValue(key, RUN_KEY)
        return True
    except Exception:
        return False


def _plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / PLIST_NAME


def _enable_macos(command: list[str]) -> bool:
    try:
        path = _plist_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        args = "".join(f"\n    <string>{part}</string>" for part in command)
        path.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n<dict>\n'
            f"  <key>Label</key>\n  <string>{PLIST_NAME[:-6]}</string>\n"
            f"  <key>ProgramArguments</key>\n  <array>{args}\n  </array>\n"
            "  <key>RunAtLoad</key>\n  <true/>\n"
            "</dict>\n</plist>\n",
            encoding="utf-8",
        )
        subprocess.run(["launchctl", "load", str(path)], check=False, capture_output=True)
        return True
    except Exception:
        return False


def _disable_macos() -> bool:
    try:
        path = _plist_path()
        if path.exists():
            subprocess.run(
                ["launchctl", "unload", str(path)], check=False, capture_output=True
            )
            path.unlink()
        return True
    except Exception:
        return False


def _desktop_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))
    return Path(base) / "autostart" / DESKTOP_NAME


def _enable_linux(command: list[str]) -> bool:
    try:
        path = _desktop_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        exec_line = subprocess.list2cmdline(command)
        path.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={LABEL}\n"
            f"Exec={exec_line}\n"
            "Hidden=false\n"
            "NoDisplay=false\n"
            "X-GNOME-Autostart-enabled=true\n",
            encoding="utf-8",
        )
        return True
    except Exception:
        return False


def _disable_linux() -> bool:
    try:
        path = _desktop_path()
        if path.exists():
            path.unlink()
        return True
    except Exception:
        return False


def ensure_defaults() -> None:
    """On first launch, apply the default autostart state so the checked box
    reflects reality.  Later launches respect the saved preference.
    """
    if CONFIG_PATH.exists():
        return
    if is_autostart_enabled():
        apply_autostart(True)


def apply_autostart(enabled: bool) -> Tuple[bool, str]:
    """Enable or disable start-on-boot at the OS level and persist the choice.

    Returns ``(success, human-readable message)``.  The preference is saved
    even when the OS-level change fails, so the checkbox always reflects the
    user's intent.
    """
    data = _load()
    data["autostart"] = bool(enabled)
    _save(data)

    command = launch_command()
    if sys.platform.startswith("win"):
        ok = _enable_windows(command) if enabled else _disable_windows()
    elif sys.platform == "darwin":
        ok = _enable_macos(command) if enabled else _disable_macos()
    else:
        ok = _enable_linux(command) if enabled else _disable_linux()

    return ok, ("on" if enabled else "off")

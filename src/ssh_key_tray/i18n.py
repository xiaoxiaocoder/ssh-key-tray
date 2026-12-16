"""Bilingual strings for the tray UI.

English is the default; users can switch to Chinese from the Settings menu.
The preference is read through :mod:`ssh_key_tray.settings` on every lookup
so a language change takes effect as soon as the menu is rebuilt.
"""

from __future__ import annotations

from typing import Dict

from .settings import get_language

STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "app_name": "SSH Key Manager",
        "no_keys": "(No .pub keys found)",
        "refresh": "Refresh list",
        "open_ssh_dir": "Open .ssh folder",
        "settings": "Settings",
        "autostart": "Start on boot",
        "language": "Language",
        "language_en": "English",
        "language_zh": "中文 (Chinese)",
        "quit": "Quit",
        "copied": "Copied: {name}",
        "copy_failed": "Copy failed: {error}",
        "empty_file": "File is empty: {name}",
        "read_failed": "Read failed: {error}",
        "refreshed": "List refreshed",
        "refresh_failed": "Refresh failed: {error}",
        "autostart_on": "Start on boot enabled",
        "autostart_off": "Start on boot disabled",
        "autostart_failed": "Could not change start-on-boot setting",
        "language_changed": "Language set to English",
    },
    "zh": {
        "app_name": "SSH 公钥管理器",
        "no_keys": "（未找到 .pub 公钥）",
        "refresh": "刷新列表",
        "open_ssh_dir": "打开 .ssh 目录",
        "settings": "设置",
        "autostart": "开机自启",
        "language": "语言",
        "language_en": "English (英文)",
        "language_zh": "中文",
        "quit": "退出",
        "copied": "已复制: {name}",
        "copy_failed": "复制失败: {error}",
        "empty_file": "文件内容为空: {name}",
        "read_failed": "读取失败: {error}",
        "refreshed": "列表已刷新",
        "refresh_failed": "刷新失败: {error}",
        "autostart_on": "已开启开机自启",
        "autostart_off": "已关闭开机自启",
        "autostart_failed": "无法修改开机自启设置",
        "language_changed": "语言已切换为中文",
    },
}


def t(key: str, language: str | None = None, **kwargs: object) -> str:
    """Translate *key* for the given (or currently selected) language.

    Unknown keys fall back to the key itself; formatting arguments are
    applied with :meth:`str.format` when present.
    """
    lang = language if language in ("en", "zh") else get_language()
    text = STRINGS.get(lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text

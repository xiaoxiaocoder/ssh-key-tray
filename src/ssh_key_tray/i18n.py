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
        # Key generation
        "generate_key": "Generate key...",
        "dialog_keygen_title": "Generate SSH key",
        "field_key_type": "Key type",
        "field_key_bits": "Key length (bits)",
        "hint_bits_ed25519": "Ed25519 is always 256-bit (~RSA-3072 security); GitHub recommends it. Length cannot be changed.",
        "hint_bits_rsa": "RSA length is selectable; 4096-bit is recommended and accepted by GitHub.",
        "hint_bits_ecdsa": "ECDSA length follows the curve; 256-bit is accepted by GitHub.",
        "field_comment": "Comment",
        "field_passphrase": "Passphrase",
        "field_passphrase_confirm": "Confirm passphrase",
        "field_filename": "Filename",
        "btn_ok": "OK",
        "btn_cancel": "Cancel",
        "dialog_error_title": "Invalid input",
        "err_passphrase_mismatch": "Passphrases do not match.",
        "err_invalid_options": "Invalid options: {error}",
        "key_generated": "Key generated: {name}",
        "key_generation_failed": "Key generation failed: {error}",
        "keygen_no_gui": "Cannot open the dialog (no graphical environment)",
        # Hosts
        "hosts": "Hosts & keys",
        "no_hosts": "(No hosts configured)",
        "host_current": "current",
        "host_set_key": "Set IdentityFile",
        "add_host": "Add host mapping...",
        "remove_host": "Remove host mapping...",
        "dialog_add_host_title": "Add host mapping",
        "dialog_remove_host_title": "Remove host mapping",
        "field_host": "Host (domain / IP / alias)",
        "field_private_key": "Private key",
        "prompt_select_host": "Select a host to remove:",
        "err_host_required": "Please enter a host name.",
        "host_added": "Host added: {host}",
        "host_add_failed": "Could not add host: {error}",
        "host_identity_failed": "Host {host} added, but SSH config update failed: {error}",
        "host_removed": "Host removed: {host}",
        "host_remove_failed": "Could not remove host: {error}",
        "host_no_keys": "No private keys with a matching .pub file found",
        "host_key_applied": "IdentityFile set for {host}; public key copied",
        "host_key_failed": "Could not configure {host}: {error}",
        "host_pub_missing": "Public key not found for {name}",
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
        # 生成密钥
        "generate_key": "生成密钥...",
        "dialog_keygen_title": "生成 SSH 密钥",
        "field_key_type": "密钥类型",
        "field_key_bits": "密钥长度（位）",
        "hint_bits_ed25519": "Ed25519 固定为 256 位，安全性约等于 RSA 3072 位，GitHub 推荐且无法修改长度。",
        "hint_bits_rsa": "RSA 长度可选，推荐 4096 位（GitHub 支持）。",
        "hint_bits_ecdsa": "ECDSA 长度由曲线决定，256 位即可被 GitHub 接受。",
        "field_comment": "注释",
        "field_passphrase": "密码短语",
        "field_passphrase_confirm": "确认密码短语",
        "field_filename": "文件名",
        "btn_ok": "确定",
        "btn_cancel": "取消",
        "dialog_error_title": "输入有误",
        "err_passphrase_mismatch": "两次输入的密码短语不一致。",
        "err_invalid_options": "选项无效：{error}",
        "key_generated": "密钥已生成：{name}",
        "key_generation_failed": "密钥生成失败：{error}",
        "keygen_no_gui": "无法打开窗口（当前没有图形环境）",
        # 主机与私钥
        "hosts": "主机与私钥",
        "no_hosts": "（未配置主机）",
        "host_current": "当前",
        "host_set_key": "设置为 IdentityFile",
        "add_host": "添加主机映射...",
        "remove_host": "删除主机映射...",
        "dialog_add_host_title": "添加主机映射",
        "dialog_remove_host_title": "删除主机映射",
        "field_host": "主机（域名 / IP / 别名）",
        "field_private_key": "私钥",
        "prompt_select_host": "选择要删除的主机：",
        "err_host_required": "请输入主机名。",
        "host_added": "已添加主机：{host}",
        "host_add_failed": "添加主机失败：{error}",
        "host_identity_failed": "已添加主机 {host}，但更新 SSH config 失败：{error}",
        "host_removed": "已删除主机：{host}",
        "host_remove_failed": "删除主机失败：{error}",
        "host_no_keys": "未找到带 .pub 公钥的私钥",
        "host_key_applied": "已为 {host} 设置 IdentityFile，并复制公钥",
        "host_key_failed": "配置 {host} 失败：{error}",
        "host_pub_missing": "未找到 {name} 的公钥",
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

"""Tests for translations and language persistence."""

import json

from ssh_key_tray import i18n, settings


def test_default_language_is_english(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert settings.get_language() == "en"


def test_set_and_get_language(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert settings.set_language("zh") is True
    assert settings.get_language() == "zh"
    assert json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))["language"] == "zh"


def test_set_invalid_language_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert settings.set_language("fr") is False
    assert settings.get_language() == "en"


def test_translate_uses_current_language(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert i18n.t("settings") == "Settings"
    settings.set_language("zh")
    assert i18n.t("settings") == "设置"
    assert i18n.t("copied", name="id_rsa.pub") == "已复制: id_rsa.pub"


def test_translate_explicit_language_override(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "CONFIG_PATH", tmp_path / "config.json")
    assert i18n.t("quit", "zh") == "退出"
    assert i18n.t("quit", "en") == "Quit"


def test_unknown_key_falls_back_to_key():
    assert i18n.t("does_not_exist") == "does_not_exist"


def test_all_languages_have_the_same_keys():
    """Missing keys in one language would silently show English text."""
    assert set(i18n.STRINGS["en"]) == set(i18n.STRINGS["zh"])


def test_key_length_hints_exist():
    for code in ("ed25519", "rsa", "ecdsa"):
        assert i18n.t(f"hint_bits_{code}", "en")
        assert i18n.t(f"hint_bits_{code}", "zh")
    assert "256" in i18n.t("hint_bits_ed25519", "zh")
    assert "RSA" in i18n.t("hint_bits_ed25519", "en")

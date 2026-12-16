"""Tests for tray handlers and menu construction (no live icon required)."""

from ssh_key_tray import app, core, i18n, settings


class FakeMenuItem:
    def __init__(self, label, action, checked=None, radio=False, enabled=True):
        self.label = label
        self.action = action
        self.checked_fn = checked
        self.radio = radio
        self.enabled = enabled

    def is_checked(self):
        return bool(self.checked_fn(None)) if self.checked_fn else False


class FakeMenu:
    def __init__(self, *items):
        self.items = items


class FakeIcon:
    def __init__(self):
        self.menu = None
        self.stopped = False

    def stop(self):
        self.stopped = True


def _build(ssh_dir, language="zh"):
    return app.build_menu(
        ssh_dir, menu_cls=FakeMenu, item_cls=FakeMenuItem, language=language
    )


def test_build_menu_lists_keys_and_actions(ssh_dir):
    menu = _build(ssh_dir)
    labels = [item.label for item in menu.items]
    assert len(menu.items) == 4 + 4  # four .pub files + refresh/open/settings/quit
    assert "id_ed25519.pub  (me@laptop)" in labels
    assert "id_rsa.pub  (server@example)" in labels
    assert labels[-4:] == ["刷新列表", "打开 .ssh 目录", "设置", "退出"]
    assert callable(menu.items[-4].action)
    assert callable(menu.items[-3].action)
    assert isinstance(menu.items[-2].action, FakeMenu)  # settings submenu
    assert callable(menu.items[-1].action)


def test_build_menu_empty_directory(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    menu = _build(empty)
    assert menu.items[0].label == "（未找到 .pub 公钥）"
    assert menu.items[0].enabled is False


def test_build_menu_default_language_is_english(ssh_dir):
    menu = app.build_menu(ssh_dir, menu_cls=FakeMenu, item_cls=FakeMenuItem, language="en")
    labels = [item.label for item in menu.items]
    assert labels[-4:] == ["Refresh list", "Open .ssh folder", "Settings", "Quit"]
    assert all(not any("\u4e00" <= char <= "\u9fff" for char in label) for label in labels[-4:])


def test_settings_submenu_autostart_and_languages(ssh_dir, monkeypatch):
    monkeypatch.setattr(settings, "is_autostart_enabled", lambda: True)
    monkeypatch.setattr(settings, "get_language", lambda: "en")
    menu = _build(ssh_dir)
    submenu = menu.items[-2].action
    assert len(submenu.items) == 2
    autostart, language = submenu.items
    assert autostart.label == "开机自启"
    assert autostart.is_checked() is True
    assert language.label == "语言"
    assert isinstance(language.action, FakeMenu)
    en, zh = language.action.items
    assert en.label == "English (英文)"
    assert en.radio is True and en.is_checked() is True
    assert zh.label == "中文"
    assert zh.radio is True and zh.is_checked() is False


def test_make_copy_handler_copies_and_notifies(ssh_dir, monkeypatch, recorded_notifications):
    copied = []
    monkeypatch.setattr(core, "copy_to_clipboard", lambda text: (copied.append(text) or (True, "")))

    path = ssh_dir / "id_ed25519.pub"
    handler = app.make_copy_handler(path, "zh")
    handler(None, None)

    assert copied == [core.read_pubkey(path)]
    assert recorded_notifications == ["已复制: id_ed25519.pub"]


def test_make_copy_handler_empty_file(ssh_dir, recorded_notifications):
    handler = app.make_copy_handler(ssh_dir / "empty.pub", "zh")
    handler(None, None)
    assert recorded_notifications == ["文件内容为空: empty.pub"]


def test_make_copy_handler_missing_file(tmp_path, recorded_notifications):
    handler = app.make_copy_handler(tmp_path / "missing.pub", "zh")
    handler(None, None)
    assert recorded_notifications and "读取失败" in recorded_notifications[0]


def test_handle_refresh_rebuilds_menu(monkeypatch, recorded_notifications):
    monkeypatch.setattr(i18n, "get_language", lambda: "zh")
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda: new_menu)
    icon = FakeIcon()
    app.handle_refresh(icon, None)
    assert icon.menu is new_menu
    assert recorded_notifications == ["列表已刷新"]


def test_handle_quit_stops_icon():
    icon = FakeIcon()
    app.handle_quit(icon, None)
    assert icon.stopped is True


def test_toggle_autostart_updates_state(monkeypatch, recorded_notifications):
    state = {"enabled": False}
    monkeypatch.setattr(i18n, "get_language", lambda: "zh")
    monkeypatch.setattr(settings, "is_autostart_enabled", lambda: state["enabled"])

    def fake_apply(value):
        state["enabled"] = value
        return True, "on" if value else "off"

    monkeypatch.setattr(settings, "apply_autostart", fake_apply)
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda: new_menu)
    icon = FakeIcon()
    app.handle_toggle_autostart(icon, None)
    assert state["enabled"] is True
    assert recorded_notifications == ["已开启开机自启"]
    assert icon.menu is new_menu


def test_language_handler_switches_and_rebuilds(monkeypatch, recorded_notifications):
    saved = {}
    monkeypatch.setattr(settings, "set_language", lambda code: saved.update(code=code) or True)
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda: new_menu)
    icon = FakeIcon()
    app.make_language_handler("zh")(icon, None)
    assert saved == {"code": "zh"}
    assert recorded_notifications == ["语言已切换为中文"]
    assert icon.menu is new_menu

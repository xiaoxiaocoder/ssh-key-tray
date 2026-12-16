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
        if callable(self.checked_fn):
            return bool(self.checked_fn(None))
        return bool(self.checked_fn)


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
    # four .pub files + generate/hosts + refresh/open/settings/quit
    assert len(menu.items) == 4 + 6
    assert "id_ed25519.pub  (me@laptop)" in labels
    assert "id_rsa.pub  (server@example)" in labels
    assert labels[-6:] == [
        "生成密钥...", "主机与私钥", "刷新列表", "打开 .ssh 目录", "设置", "退出"
    ]
    assert callable(menu.items[-6].action)  # generate key
    assert isinstance(menu.items[-5].action, FakeMenu)  # hosts submenu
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


def test_host_key_items_use_callable_checked_for_real_pystray(ssh_dir):
    """Regression: pystray only accepts a callable for ``checked``.

    Passing a bool raises ``ValueError('True')``/``ValueError('False')`` in
    real pystray, which manifests as "刷新失败: True" and a menu that never
    shows newly-added hosts.  The fake items in the other tests tolerate a
    bool, so this test deliberately uses the real pystray classes.
    """
    from pystray import Menu, MenuItem

    (ssh_dir / "id_ed25519").write_text("private", encoding="utf-8")
    (ssh_dir / "config").write_text(
        f"Host github.com\n    IdentityFile {ssh_dir / 'id_ed25519'}\n", encoding="utf-8"
    )
    # Must not raise ValueError('True') as it did before the fix.
    menu = app.build_menu(ssh_dir, menu_cls=Menu, item_cls=MenuItem, language="zh")
    hosts_submenu = next(item for item in menu.items if item.text == "主机与私钥").submenu
    host_entry = next(item for item in hosts_submenu.items if item.text == "github.com")
    key_item = next(item for item in host_entry.submenu.items if item.text.startswith("id_ed25519"))
    # The checked state is evaluated lazily through the stored callable;
    # accessing ``.checked`` must yield a bool, not raise ValueError.
    assert key_item.checked is True
    assert key_item.radio is True




def test_build_menu_default_language_is_english(ssh_dir):
    menu = app.build_menu(ssh_dir, menu_cls=FakeMenu, item_cls=FakeMenuItem, language="en")
    labels = [item.label for item in menu.items]
    assert labels[-6:] == [
        "Generate key...", "Hosts & keys", "Refresh list", "Open .ssh folder", "Settings", "Quit"
    ]
    assert all(not any("\u4e00" <= char <= "\u9fff" for char in label) for label in labels[-6:])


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


def test_hosts_menu_lists_hosts_and_keys(ssh_dir, monkeypatch):
    from ssh_key_tray import hosts

    (ssh_dir / "id_ed25519").write_text("private", encoding="utf-8")
    (ssh_dir / "id_rsa").write_text("private", encoding="utf-8")
    (ssh_dir / "config").write_text(
        f"Host github.com\n    IdentityFile {ssh_dir / 'id_ed25519'}\n", encoding="utf-8"
    )
    import json

    mapping = ssh_dir.parent / ".ssh_key_tray_hosts.json"
    mapping.write_text(json.dumps({"10.0.0.5": str(ssh_dir / "id_rsa")}), encoding="utf-8")

    menu = _build(ssh_dir)
    hosts_item = menu.items[-5]
    submenu = hosts_item.action
    host_labels = [item.label for item in submenu.items]
    assert "github.com" in host_labels and "10.0.0.5" in host_labels

    gh_keys = next(item for item in submenu.items if item.label == "github.com").action.items
    assert [item.label for item in gh_keys][:2] == ["id_ed25519  (当前)", "id_rsa"]
    assert gh_keys[0].is_checked() is True and gh_keys[0].radio is True
    assert gh_keys[1].is_checked() is False


def test_generate_key_handler_success(ssh_dir, monkeypatch, recorded_notifications):
    from ssh_key_tray import dialogs, keygen

    options = keygen.KeyOptions("ed25519", 256, "", "", "id_new")
    monkeypatch.setattr(dialogs, "ask_key_options", lambda *a, **k: options)

    def fake_generate(opts, directory):
        return True, "", directory / opts.filename, directory / (opts.filename + ".pub")

    monkeypatch.setattr(keygen, "generate_key", fake_generate)
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda directory: new_menu)
    icon = FakeIcon()
    app.make_generate_key_handler(ssh_dir, "zh")(icon, None)
    assert recorded_notifications == ["密钥已生成：id_new"]
    assert icon.menu is new_menu


def test_generate_key_handler_no_gui(ssh_dir, monkeypatch, recorded_notifications):
    from ssh_key_tray import dialogs

    def boom(*args, **kwargs):
        raise RuntimeError("no display")

    monkeypatch.setattr(dialogs, "ask_key_options", boom)
    app.make_generate_key_handler(ssh_dir, "zh")(FakeIcon(), None)
    assert recorded_notifications == ["无法打开窗口（当前没有图形环境）"]


def test_host_key_handler_sets_identity_and_copies_pub(ssh_dir, monkeypatch, recorded_notifications):
    from ssh_key_tray import hosts

    calls = []
    monkeypatch.setattr(hosts, "set_identity_file", lambda host, key, directory: calls.append((host, key)) or (True, ""))
    copied = []
    monkeypatch.setattr(core, "copy_to_clipboard", lambda text: copied.append(text) or (True, ""))
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda directory: new_menu)
    icon = FakeIcon()

    app.make_host_key_handler("github.com", ssh_dir / "id_ed25519.pub", ssh_dir, "zh")(icon, None)
    assert calls == [("github.com", str(ssh_dir / "id_ed25519.pub"))]
    assert copied == [core.read_pubkey(ssh_dir / "id_ed25519.pub")]
    assert recorded_notifications == ["已为 github.com 设置 IdentityFile，并复制公钥"]
    assert icon.menu is new_menu


def test_add_and_remove_host_handlers(ssh_dir, monkeypatch, recorded_notifications):
    from ssh_key_tray import dialogs, hosts

    (ssh_dir / "id_ed25519").write_text("private", encoding="utf-8")
    monkeypatch.setattr(dialogs, "ask_host_mapping", lambda *a, **k: ("new.host", "id_ed25519"))
    monkeypatch.setattr(dialogs, "ask_choice", lambda *a, **k: "new.host")
    new_menu = object()
    monkeypatch.setattr(app, "build_menu", lambda directory: new_menu)

    icon = FakeIcon()
    app.make_add_host_handler(ssh_dir, "zh")(icon, None)
    assert recorded_notifications == ["已添加主机：new.host"]
    assert hosts.load_mappings(ssh_dir.parent / ".ssh_key_tray_hosts.json")["new.host"] == str(
        ssh_dir / "id_ed25519"
    )

    recorded_notifications.clear()
    app.make_remove_host_handler(ssh_dir, "zh")(icon, None)
    assert recorded_notifications == ["已删除主机：new.host"]
    assert hosts.load_mappings(ssh_dir.parent / ".ssh_key_tray_hosts.json") == {}


def test_add_host_rebuilds_menu_before_success_notification(ssh_dir, monkeypatch, recorded_notifications):
    """Regression: a stale menu must never be reported as a successful add."""
    from ssh_key_tray import dialogs

    (ssh_dir / "id_ed25519").write_text("private", encoding="utf-8")
    monkeypatch.setattr(dialogs, "ask_host_mapping", lambda *a, **k: ("new.host", "id_ed25519"))

    order = []

    def tracking_menu(directory):
        order.append("rebuild")
        return object()

    monkeypatch.setattr(app, "build_menu", tracking_menu)
    original_notify = app._notify
    monkeypatch.setattr(
        app, "_notify", lambda message, title=None: (order.append("notify"), original_notify(message, title))
    )

    app.make_add_host_handler(ssh_dir, "zh")(FakeIcon(), None)
    assert order == ["rebuild", "notify"]
    assert recorded_notifications == ["已添加主机：new.host"]


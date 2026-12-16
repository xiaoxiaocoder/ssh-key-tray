"""Tests for tray handlers and menu construction (no live icon required)."""

from ssh_key_tray import app, core


class FakeMenuItem:
    def __init__(self, label, action, enabled=True):
        self.label = label
        self.action = action
        self.enabled = enabled


class FakeMenu:
    def __init__(self, *items):
        self.items = items


class FakeIcon:
    def __init__(self):
        self.menu = None
        self.stopped = False

    def stop(self):
        self.stopped = True


def test_build_menu_lists_keys_and_actions(ssh_dir):
    menu = app.build_menu(ssh_dir, menu_cls=FakeMenu, item_cls=FakeMenuItem)
    labels = [item.label for item in menu.items]
    assert len(menu.items) == 4 + 3  # four .pub files + refresh/open/quit
    assert "id_ed25519.pub  (me@laptop)" in labels
    assert "id_rsa.pub  (server@example)" in labels
    assert labels[-3:] == ["刷新列表", "打开 .ssh 目录", "退出"]
    assert all(callable(item.action) for item in menu.items[-3:])


def test_build_menu_empty_directory(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    menu = app.build_menu(empty, menu_cls=FakeMenu, item_cls=FakeMenuItem)
    assert menu.items[0].label == "（未找到 .pub 公钥）"
    assert menu.items[0].enabled is False


def test_make_copy_handler_copies_and_notifies(ssh_dir, monkeypatch, recorded_notifications):
    copied = []
    monkeypatch.setattr(core, "copy_to_clipboard", lambda text: (copied.append(text) or (True, "")))

    path = ssh_dir / "id_ed25519.pub"
    handler = app.make_copy_handler(path)
    handler(None, None)

    assert copied == [core.read_pubkey(path)]
    assert recorded_notifications == ["已复制: id_ed25519.pub"]


def test_make_copy_handler_empty_file(ssh_dir, recorded_notifications):
    handler = app.make_copy_handler(ssh_dir / "empty.pub")
    handler(None, None)
    assert recorded_notifications == ["文件内容为空: empty.pub"]


def test_make_copy_handler_missing_file(tmp_path, recorded_notifications):
    handler = app.make_copy_handler(tmp_path / "missing.pub")
    handler(None, None)
    assert recorded_notifications and "读取失败" in recorded_notifications[0]


def test_handle_refresh_rebuilds_menu(monkeypatch, recorded_notifications):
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

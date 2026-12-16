"""System tray wiring: menu construction, handlers and application lifecycle.

``pystray`` is imported lazily inside the functions that need it.  That keeps
this module importable on headless Linux CI machines (where no status-icon
backend is available) and lets tests inject lightweight fake menu classes.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Optional

from . import core
from .icons import make_icon_image
from .platform_utils import open_in_file_manager

APP_NAME = "SSH 公钥管理器"
ICON_NAME = "ssh_key_tray"

_icon: Optional[Any] = None


def _notify(message: str, title: str = APP_NAME) -> None:
    """Show a tray notification; fail silently if icons/notifications lack support."""
    if _icon is not None:
        try:
            _icon.notify(message, title=title)
        except Exception:
            pass


def make_copy_handler(path: os.PathLike | str) -> Callable[[Any, Any], None]:
    """Build a menu callback that copies the key at *path* to the clipboard.

    The path is captured in a closure rather than read from the ``MenuItem``
    argument, which avoids the callback-signature pitfalls of older pystray
    versions.
    """
    key_path = os.fspath(path)
    filename = os.path.basename(key_path)

    def _handler(icon: Any, item: Any) -> None:
        try:
            content = core.read_pubkey(key_path)
        except Exception as exc:
            _notify(f"读取失败: {exc}")
            return

        if not content:
            _notify(f"文件内容为空: {filename}")
            return

        ok, error = core.copy_to_clipboard(content)
        if ok:
            _notify(f"已复制: {filename}")
        else:
            _notify(f"复制失败: {error}")

    return _handler


def handle_open_ssh_dir(icon: Any, item: Any) -> None:
    """Menu callback: open ``~/.ssh`` in the file manager."""
    open_in_file_manager(core.get_ssh_dir())


def handle_refresh(icon: Any, item: Any) -> None:
    """Menu callback: rescan ``~/.ssh`` and rebuild the menu."""
    try:
        icon.menu = build_menu()
        _notify("列表已刷新")
    except Exception as exc:
        _notify(f"刷新失败: {exc}")


def handle_quit(icon: Any, item: Any) -> None:
    """Menu callback: stop the tray icon."""
    icon.stop()


def build_menu(ssh_dir: os.PathLike | str | None = None, menu_cls: Any = None, item_cls: Any = None) -> Any:
    """Build the pystray ``Menu``.

    ``menu_cls``/``item_cls`` exist purely for testing; production callers
    leave them as ``None`` and the real pystray classes are imported here.
    """
    if menu_cls is None or item_cls is None:
        from pystray import Menu, MenuItem

        menu_cls = menu_cls or Menu
        item_cls = item_cls or MenuItem

    items = []
    keys = core.list_pubkeys(ssh_dir)
    if keys:
        for name, path, comment in keys:
            label = name if not comment else f"{name}  ({comment})"
            items.append(item_cls(label, make_copy_handler(path)))
    else:
        items.append(item_cls("（未找到 .pub 公钥）", None, enabled=False))

    items.append(item_cls("刷新列表", handle_refresh))
    items.append(item_cls("打开 .ssh 目录", handle_open_ssh_dir))
    items.append(item_cls("退出", handle_quit))
    return menu_cls(*items)


def create_icon(ssh_dir: os.PathLike | str | None = None, name: str = ICON_NAME) -> Any:
    """Create (but do not run) the tray icon."""
    global _icon
    import pystray

    _icon = pystray.Icon(name, make_icon_image(), APP_NAME, build_menu(ssh_dir))
    return _icon


def run(ssh_dir: os.PathLike | str | None = None) -> None:
    """Create the tray icon and enter the event loop."""
    create_icon(ssh_dir)
    assert _icon is not None
    _icon.run()

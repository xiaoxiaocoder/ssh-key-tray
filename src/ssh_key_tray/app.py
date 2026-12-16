"""System tray wiring: menu construction, handlers and application lifecycle.

``pystray`` is imported lazily inside the functions that need it.  That keeps
this module importable on headless Linux CI machines (where no status-icon
backend is available) and lets tests inject lightweight fake menu classes.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Optional

from . import core, settings
from .i18n import t
from .icons import make_icon_image
from .platform_utils import open_in_file_manager

ICON_NAME = "ssh_key_tray"

_icon: Optional[Any] = None


def _notify(message: str, title: str | None = None) -> None:
    """Show a tray notification; fail silently if notifications lack support."""
    if _icon is not None:
        try:
            _icon.notify(message, title=title or t("app_name"))
        except Exception:
            pass


def make_copy_handler(path: os.PathLike | str, language: str | None = None) -> Callable[[Any, Any], None]:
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
            _notify(t("read_failed", language, error=exc))
            return

        if not content:
            _notify(t("empty_file", language, name=filename))
            return

        ok, error = core.copy_to_clipboard(content)
        if ok:
            _notify(t("copied", language, name=filename))
        else:
            _notify(t("copy_failed", language, error=error))

    return _handler


def handle_open_ssh_dir(icon: Any, item: Any) -> None:
    """Menu callback: open ``~/.ssh`` in the file manager."""
    open_in_file_manager(core.get_ssh_dir())


def handle_refresh(icon: Any, item: Any) -> None:
    """Menu callback: rescan ``~/.ssh`` and rebuild the menu."""
    try:
        icon.menu = build_menu()
        _notify(t("refreshed"))
    except Exception as exc:
        _notify(t("refresh_failed", error=exc))


def handle_toggle_autostart(icon: Any, item: Any) -> None:
    """Menu callback: toggle start-on-boot and refresh the checkbox state."""
    desired = not settings.is_autostart_enabled()
    ok, _ = settings.apply_autostart(desired)
    if ok:
        _notify(t("autostart_on") if desired else t("autostart_off"))
    else:
        _notify(t("autostart_failed"))
    icon.menu = build_menu()


def make_language_handler(language: str) -> Callable[[Any, Any], None]:
    """Build a callback that switches the UI language and rebuilds the menu."""

    def _handler(icon: Any, item: Any) -> None:
        settings.set_language(language)
        _notify(t("language_changed", language))
        icon.menu = build_menu()

    return _handler


def handle_quit(icon: Any, item: Any) -> None:
    """Menu callback: stop the tray icon."""
    icon.stop()


def _settings_menu(item_cls: Any, menu_cls: Any, language: str) -> Any:
    """Build the Settings submenu (autostart checkbox + language radios)."""
    autostart_item = item_cls(
        t("autostart", language),
        handle_toggle_autostart,
        checked=lambda _item: settings.is_autostart_enabled(),
    )
    language_submenu = menu_cls(
        item_cls(
            t("language_en", language),
            make_language_handler("en"),
            checked=lambda _item, code="en": settings.get_language() == code,
            radio=True,
        ),
        item_cls(
            t("language_zh", language),
            make_language_handler("zh"),
            checked=lambda _item, code="zh": settings.get_language() == code,
            radio=True,
        ),
    )
    language_item = item_cls(t("language", language), language_submenu)
    return menu_cls(autostart_item, language_item)


def build_menu(
    ssh_dir: os.PathLike | str | None = None,
    menu_cls: Any = None,
    item_cls: Any = None,
    language: str | None = None,
) -> Any:
    """Build the pystray ``Menu``.

    ``menu_cls``/``item_cls`` exist purely for testing; production callers
    leave them as ``None`` and the real pystray classes are imported here.
    """
    if menu_cls is None or item_cls is None:
        from pystray import Menu, MenuItem

        menu_cls = menu_cls or Menu
        item_cls = item_cls or MenuItem

    lang = language or settings.get_language()
    items = []
    keys = core.list_pubkeys(ssh_dir)
    if keys:
        for name, path, comment in keys:
            label = name if not comment else f"{name}  ({comment})"
            items.append(item_cls(label, make_copy_handler(path, lang)))
    else:
        items.append(item_cls(t("no_keys", lang), None, enabled=False))

    items.append(item_cls(t("refresh", lang), handle_refresh))
    items.append(item_cls(t("open_ssh_dir", lang), handle_open_ssh_dir))
    items.append(item_cls(t("settings", lang), _settings_menu(item_cls, menu_cls, lang)))
    items.append(item_cls(t("quit", lang), handle_quit))
    return menu_cls(*items)


def create_icon(ssh_dir: os.PathLike | str | None = None, name: str = ICON_NAME) -> Any:
    """Create (but do not run) the tray icon."""
    global _icon
    import pystray

    settings.ensure_defaults()
    _icon = pystray.Icon(name, make_icon_image(), t("app_name"), build_menu(ssh_dir))
    return _icon


def run(ssh_dir: os.PathLike | str | None = None) -> None:
    """Create the tray icon and enter the event loop."""
    create_icon(ssh_dir)
    assert _icon is not None
    _icon.run()

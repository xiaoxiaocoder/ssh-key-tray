"""System tray wiring: menu construction, handlers and application lifecycle.

``pystray`` is imported lazily inside the functions that need it.  That keeps
this module importable on headless Linux CI machines (where no status-icon
backend is available) and lets tests inject lightweight fake menu classes.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Optional

from pathlib import Path

from . import core, hosts, keygen, settings
from .i18n import t
from .icons import make_icon_image
from .platform_utils import open_in_file_manager

ICON_NAME = "ssh_key_tray"

_icon: Optional[Any] = None


def _resolve_ssh_dir(ssh_dir: os.PathLike | str | None = None) -> Path:
    return Path(ssh_dir) if ssh_dir is not None else core.get_ssh_dir()


def _mapping_path(ssh_dir: os.PathLike | str | None = None) -> Path:
    """Store the host mapping next to ``~/.ssh`` as a hidden JSON file."""
    return _resolve_ssh_dir(ssh_dir).parent / ".ssh_key_tray_hosts.json"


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


# --- Generate key ---------------------------------------------------------

def make_generate_key_handler(
    ssh_dir: os.PathLike | str | None = None,
    language: str | None = None,
) -> Callable[[Any, Any], None]:
    """Open the key-generation dialog, run ssh-keygen and refresh the menu."""
    directory = _resolve_ssh_dir(ssh_dir)

    def _handler(icon: Any, item: Any) -> None:
        try:
            from . import dialogs

            options = dialogs.ask_key_options(directory, language or settings.get_language())
        except Exception:
            _notify(t("keygen_no_gui", language))
            return
        if options is None:
            return

        success, message, private, _public = keygen.generate_key(options, directory)
        if success:
            _notify(t("key_generated", language, name=private.name if private else options.filename))
            icon.menu = build_menu(directory)
        else:
            _notify(t("key_generation_failed", language, error=message))

    return _handler


# --- Hosts & keys ---------------------------------------------------------

def make_host_key_handler(
    host: str,
    private_path: os.PathLike | str,
    ssh_dir: os.PathLike | str | None = None,
    language: str | None = None,
) -> Callable[[Any, Any], None]:
    """Bind a private key to a host (IdentityFile) and copy its public key."""
    directory = _resolve_ssh_dir(ssh_dir)
    key_path = os.fspath(private_path)

    def _handler(icon: Any, item: Any) -> None:
        ok, error = hosts.set_identity_file(host, key_path, directory)
        if not ok:
            _notify(t("host_key_failed", language, host=host, error=error))
            return

        pub_path = hosts.public_key_for(key_path)
        try:
            content = core.read_pubkey(pub_path)
        except Exception:
            content = ""
        if not content:
            _notify(t("host_pub_missing", language, name=os.path.basename(pub_path)))
        else:
            copied, copy_error = core.copy_to_clipboard(content)
            if not copied:
                _notify(t("copy_failed", language, error=copy_error))
                return
            _notify(t("host_key_applied", language, host=host))
        icon.menu = build_menu(directory)

    return _handler


def make_add_host_handler(
    ssh_dir: os.PathLike | str | None = None,
    language: str | None = None,
) -> Callable[[Any, Any], None]:
    """Dialog-driven creation of a custom ``host -> key`` mapping."""
    directory = _resolve_ssh_dir(ssh_dir)

    def _handler(icon: Any, item: Any) -> None:
        key_names = [os.path.basename(path) for path in hosts.list_pub_keys(directory)]
        if not key_names:
            _notify(t("host_no_keys", language))
            return
        try:
            from . import dialogs

            choice = dialogs.ask_host_mapping(key_names, language or settings.get_language())
        except Exception:
            _notify(t("keygen_no_gui", language))
            return
        if choice is None:
            return
        host, filename = choice
        private_key = str(directory / filename)
        # Adding a host must actually configure SSH.  Writing only the JSON
        # mapping left ~/.ssh/config untouched, so `git push` never picked up
        # the selected key until the user additionally clicked a key in the
        # host submenu — which is not what "add host mapping" promises.
        config_ok, config_error = hosts.set_identity_file(host, private_key, directory)
        ok, error = hosts.add_mapping(host, private_key, _mapping_path(directory))
        if ok:
            # Rebuild first: only report success once the new menu is actually
            # installed, otherwise a rebuild error would show a false success.
            icon.menu = build_menu(directory)
            if config_ok:
                _notify(t("host_added", language, host=host))
            else:
                _notify(t("host_identity_failed", language, host=host, error=config_error))
        else:
            _notify(t("host_add_failed", language, error=error))

    return _handler


def make_remove_host_handler(
    ssh_dir: os.PathLike | str | None = None,
    language: str | None = None,
) -> Callable[[Any, Any], None]:
    """Dialog-driven removal of a custom host mapping."""
    directory = _resolve_ssh_dir(ssh_dir)

    def _handler(icon: Any, item: Any) -> None:
        custom = sorted(
            {entry.host for entry in hosts.merge_hosts(directory, _mapping_path(directory))
             if entry.source == "mapping"}
        )
        if not custom:
            return
        try:
            from . import dialogs

            chosen = dialogs.ask_choice(custom, language or settings.get_language())
        except Exception:
            _notify(t("keygen_no_gui", language))
            return
        if chosen is None:
            return
        ok, error = hosts.remove_mapping(chosen, _mapping_path(directory))
        if ok:
            hosts.remove_identity_file(chosen, directory)
            icon.menu = build_menu(directory)
            _notify(t("host_removed", language, host=chosen))
        else:
            _notify(t("host_remove_failed", language, error=error))

    return _handler


def _hosts_menu(
    item_cls: Any,
    menu_cls: Any,
    ssh_dir: os.PathLike | str | None,
    language: str,
) -> Any:
    """Build the Hosts submenu: host -> its selectable private keys."""
    directory = _resolve_ssh_dir(ssh_dir)
    entries = hosts.merge_hosts(directory, _mapping_path(directory))
    private_keys = hosts.list_pub_keys(directory)
    current_keys = {os.path.normcase(os.path.abspath(path)) for path in private_keys}

    items = []
    for entry in entries:
        key_items = []
        for key_path in private_keys:
            is_current = os.path.normcase(os.path.abspath(entry.key_path)) in current_keys and (
                os.path.normcase(os.path.abspath(entry.key_path))
                == os.path.normcase(os.path.abspath(key_path))
            )
            label = os.path.basename(key_path)
            if is_current:
                label += f"  ({t('host_current', language)})"
            # pystray requires ``checked`` to be a callable (it is evaluated
            # lazily with the item as its argument).  Passing a raw bool here
            # raises ValueError('True'/'False') when the menu is built, which
            # breaks refresh and leaves the menu stale after adding a host.
            key_items.append(
                item_cls(
                    label,
                    make_host_key_handler(entry.host, key_path, directory, language),
                    checked=lambda _item, value=is_current: value,
                    radio=True,
                )
            )
        if not key_items:
            key_items.append(item_cls(t("host_no_keys", language), None, enabled=False))
        items.append(item_cls(entry.host, menu_cls(*key_items)))

    if not items:
        items.append(item_cls(t("no_hosts", language), None, enabled=False))

    items.append(item_cls(t("add_host", language), make_add_host_handler(directory, language)))
    has_custom = any(entry.source == "mapping" for entry in entries)
    items.append(
        item_cls(
            t("remove_host", language),
            make_remove_host_handler(directory, language),
            enabled=has_custom,
        )
    )
    return menu_cls(*items)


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

    resolved = _resolve_ssh_dir(ssh_dir)
    items.append(item_cls(t("generate_key", lang), make_generate_key_handler(resolved, lang)))
    items.append(item_cls(t("hosts", lang), _hosts_menu(item_cls, menu_cls, resolved, lang)))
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

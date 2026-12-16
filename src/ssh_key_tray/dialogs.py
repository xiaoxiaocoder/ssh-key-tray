"""Modern Flet dialogs used by the tray actions.

``flet`` is imported lazily inside the runner so the rest of the package
(including the test suite) stays importable on headless machines.  Every
dialog returns ``None`` when the user cancels or when no GUI is available.

Threading is important here.  On Windows pystray dispatches menu callbacks
synchronously from inside its Win32 message loop.  Running another modal GUI
loop on that same thread nests two event loops and the dialog gets torn down
as soon as the menu closes — the "window flashes and disappears" symptom.
Each public dialog therefore runs Flet on a dedicated thread via :func:`_modal`.

Flet's desktop client is a separate process.  In a packaged build the client
archive is bundled into the PyInstaller binary and extracted by
``flet_desktop`` on first use, so the dialogs work offline.
"""

from __future__ import annotations

import getpass
import re
import signal
import socket
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar

from . import keygen
from .i18n import t

T = TypeVar("T")

_signal_lock = threading.Lock()
_signal_patched = False


def _modal(build: Callable[[], T]) -> T:
    """Run *build* (which blocks until the dialog closes) on its own thread."""
    box: List[Tuple[bool, object]] = []

    def worker() -> None:
        try:
            box.append((True, build()))
        except BaseException as exc:  # re-raised on the caller's thread
            box.append((False, exc))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join()
    ok, value = box[0]
    if not ok:
        raise value  # type: ignore[misc]
    return value  # type: ignore[return-value]


def _allow_flet_in_worker_threads() -> None:
    """Flet installs SIGINT/SIGTERM handlers, which Python forbids off-main.

    The tray owns the main thread, so dialogs always run on workers.  Ignore
    signal registration for worker threads only; main-thread behaviour is
    untouched.
    """
    global _signal_patched
    with _signal_lock:
        if _signal_patched:
            return
        original = signal.signal

        def _signal_if_main(signum: int, handler: Any) -> Any:
            if threading.current_thread() is not threading.main_thread():
                return None
            return original(signum, handler)

        signal.signal = _signal_if_main  # type: ignore[assignment]
        _signal_patched = True


def _run_flet(main: Callable[[Any, Dict[str, Any], threading.Event], None]) -> Dict[str, Any]:
    """Run a Flet app on the current (worker) thread until its window closes."""
    try:
        import flet as ft
    except Exception as exc:  # pragma: no cover - depends on the environment
        raise RuntimeError("flet is unavailable") from exc

    _allow_flet_in_worker_threads()
    box: Dict[str, Any] = {}
    done = threading.Event()

    def app(page: Any) -> None:
        try:
            main(page, box, done)
        except BaseException as exc:
            box.setdefault("error", exc)
            # Never leave a blank always-on-top window behind on a setup error.
            try:
                _close(page)
            except Exception:
                pass
            done.set()

    def launch() -> None:
        try:
            ft.run(app, view=ft.AppView.FLET_APP, assets_dir=None)
        except BaseException as exc:
            box.setdefault("error", exc)
        finally:
            done.set()

    launch()
    done.wait(30)
    if "error" in box:
        raise box["error"]
    return box


def _setup_window(page: Any, title: str, width: int, height: int, done: threading.Event) -> None:
    """Centered, non-resizable, always-on-top window with a soft light theme."""
    import flet as ft

    page.title = title
    page.window.width = width
    page.window.height = height
    page.window.min_width = width
    page.window.min_height = height
    page.window.max_width = width
    page.window.max_height = height
    page.window.resizable = False
    # Kept for the entire lifetime: the tray menu or another app must never
    # cover the form.  Flet applies this at the native-window level, which
    # also avoids the old "painted at top-left, then moved" flash.
    page.window.always_on_top = True
    page.window.on_event = lambda event: (
        done.set() if event.type == ft.WindowEventType.CLOSE else None
    )
    page.bgcolor = "#F4F6FB"
    page.padding = 24
    page.theme_mode = ft.ThemeMode.LIGHT
    page.run_task(page.window.center)
    page.run_task(page.window.to_front)


def _close(page: Any) -> None:
    page.run_task(page.window.close)


def _header(icon: Any, title: str, subtitle: str) -> Any:
    import flet as ft

    return ft.Row(
        [
            ft.Container(
                content=ft.Icon(icon, color="#FFFFFF", size=22),
                bgcolor="#2563EB",
                width=44,
                height=44,
                border_radius=12,
            ),
            ft.Column(
                [
                    ft.Text(title, size=19, weight=ft.FontWeight.BOLD, color="#101828"),
                    ft.Text(subtitle, size=12, color="#667085"),
                ],
                spacing=2,
            ),
        ],
        spacing=14,
    )


def _card(content: Any) -> Any:
    import flet as ft

    return ft.Container(
        content=content,
        bgcolor="#FFFFFF",
        border_radius=16,
        padding=ft.Padding.symmetric(horizontal=18, vertical=16),
        shadow=ft.BoxShadow(
            blur_radius=18,
            spread_radius=1,
            color="#1A2B4B14",
            offset=(0, 4),
        ),
    )


def _footer(page: Any, ok_label: str, cancel_label: str, on_ok: Callable[[Any], None]) -> Any:
    import flet as ft

    return ft.Row(
        [
            ft.OutlinedButton(cancel_label, on_click=lambda *_args: _close(page), height=38),
            ft.FilledButton(ok_label, on_click=on_ok, height=38),
        ],
        alignment=ft.MainAxisAlignment.END,
        spacing=10,
    )


def _inline_error(text: Any, message: str) -> None:
    text.value = message
    text.visible = True


def _default_comment() -> str:
    try:
        return f"{getpass.getuser()}@{socket.gethostname()}"
    except Exception:  # pragma: no cover - extremely unusual
        return "ssh-key-tray"


# --- Public dialogs -------------------------------------------------------

def ask_key_options(
    ssh_dir: Optional[Path] = None,
    language: str = "en",
) -> Optional[keygen.KeyOptions]:
    """Show the generate-key form; return choices or ``None`` on cancel."""
    return _modal(lambda: _ask_key_options_impl(ssh_dir, language))


def _ask_key_options_impl(ssh_dir: Optional[Path], language: str) -> Optional[keygen.KeyOptions]:
    def main(page: Any, box: Dict[str, Any], done: threading.Event) -> None:
        import flet as ft

        _setup_window(
            page,
            t("dialog_keygen_title", language),
            480,
            700,
            done,
        )
        default_code = keygen.DEFAULT_KEY_TYPE
        type_field = ft.Dropdown(
            label=t("field_key_type", language),
            # Dropdown.value must match a DropdownOption.key, not its text.
            value=default_code,
            options=[
                ft.DropdownOption(
                    key=code,
                    text=f"{code.upper()}  ({keygen.KEY_TYPES[code].get('name', code)})",
                )
                for code in keygen.key_types()
            ],
        )
        bits_field = ft.Dropdown(
            label=t("field_key_bits", language),
            value=str(keygen.default_bits(default_code)),
            options=[ft.DropdownOption(key=str(v), text=str(v)) for v in keygen.supported_bits(default_code)],
            disabled=len(keygen.supported_bits(default_code)) == 1,
        )
        hint = ft.Text(
            t(f"hint_bits_{default_code}", language),
            size=12,
            color="#667085",
        )
        comment_field = ft.TextField(
            label=t("field_comment", language), value=_default_comment()
        )
        pass_field = ft.TextField(
            label=t("field_passphrase", language), password=True, can_reveal_password=True
        )
        confirm_field = ft.TextField(
            label=t("field_passphrase_confirm", language),
            password=True,
            can_reveal_password=True,
        )
        filename_field = ft.TextField(
            label=t("field_filename", language),
            value=keygen.default_filename(default_code, ssh_dir),
        )
        error_text = ft.Text("", size=12, color="#D92D20", visible=False)

        def on_type_change(*_args: Any) -> None:
            selected = type_field.value
            code = selected.split()[0].lower() if selected else default_code
            values = [str(v) for v in keygen.supported_bits(code)]
            bits_field.options = [ft.DropdownOption(key=v, text=v) for v in values]
            bits_field.value = str(keygen.default_bits(code))
            bits_field.disabled = len(values) == 1
            hint.value = t(f"hint_bits_{code}", language)
            error_text.visible = False
            page.update()

        type_field.on_change = on_type_change

        def on_ok(*_args: Any) -> None:
            selected = type_field.value or ""
            code = selected.split()[0].lower() if selected else default_code
            passphrase = pass_field.value or ""
            if passphrase != (confirm_field.value or ""):
                _inline_error(error_text, t("err_passphrase_mismatch", language))
                page.update()
                return
            try:
                bits = int(bits_field.value)
            except (TypeError, ValueError):
                bits = keygen.default_bits(code)
            options = keygen.KeyOptions(
                key_type=code,
                bits=bits,
                comment=comment_field.value or "",
                passphrase=passphrase,
                filename=filename_field.value or "",
            )
            error = keygen.validate_options(options, ssh_dir)
            if error:
                _inline_error(error_text, t("err_invalid_options", language, error=error))
                page.update()
                return
            box["value"] = options
            _close(page)

        page.add(
            ft.Column(
                [
                    _header(ft.Icons.VPN_KEY, t("dialog_keygen_title", language),
                            "SSH key generator"),
                    _card(
                        ft.Column(
                            [
                                type_field,
                                bits_field,
                                hint,
                                comment_field,
                                pass_field,
                                confirm_field,
                                filename_field,
                            ],
                            spacing=18,
                        )
                    ),
                    error_text,
                    _footer(page, t("btn_ok", language), t("btn_cancel", language), on_ok),
                ],
                spacing=16,
            )
        )
        page.update()

    return _run_flet(main).get("value")


def ask_host_mapping(
    key_names: List[str],
    language: str = "en",
    existing_host: str = "",
) -> Optional[Tuple[str, str]]:
    """Dialog for adding a ``host -> private key`` mapping."""
    if not key_names:
        return None
    return _modal(lambda: _ask_host_mapping_impl(key_names, language, existing_host))


def _ask_host_mapping_impl(
    key_names: List[str],
    language: str,
    existing_host: str,
) -> Optional[Tuple[str, str]]:
    def main(page: Any, box: Dict[str, Any], done: threading.Event) -> None:
        import flet as ft

        _setup_window(page, t("dialog_add_host_title", language), 470, 380, done)
        host_field = ft.TextField(label=t("field_host", language), value=existing_host)
        key_field = ft.Dropdown(
            label=t("field_private_key", language),
            value=key_names[0],
            options=[ft.DropdownOption(key=name, text=name) for name in key_names],
        )
        error_text = ft.Text("", size=12, color="#D92D20", visible=False)

        def on_ok(*_args: Any) -> None:
            host = (host_field.value or "").strip()
            if not re.match(r"^[A-Za-z0-9._:-]+$", host):
                _inline_error(error_text, t("err_host_required", language))
                page.update()
                return
            box["value"] = (host, key_field.value or key_names[0])
            _close(page)

        page.add(
            ft.Column(
                [
                    _header(ft.Icons.HUB, t("dialog_add_host_title", language),
                            "Bind a host to one private key"),
                    _card(ft.Column([host_field, key_field], spacing=20)),
                    error_text,
                    _footer(page, t("btn_ok", language), t("btn_cancel", language), on_ok),
                ],
                spacing=16,
            )
        )
        page.update()

    return _run_flet(main).get("value")


def ask_choice(
    items: List[str],
    language: str = "en",
    title_key: str = "dialog_remove_host_title",
) -> Optional[str]:
    """Generic single-selection dialog, used for removing a host mapping."""
    if not items:
        return None
    return _modal(lambda: _ask_choice_impl(items, language, title_key))


def _ask_choice_impl(items: List[str], language: str, title_key: str) -> Optional[str]:
    def main(page: Any, box: Dict[str, Any], done: threading.Event) -> None:
        import flet as ft

        height = min(620, 340 + len(items) * 46)
        _setup_window(page, t(title_key, language), 440, height, done)
        selected = {"value": items[0]}
        tiles: List[ft.ListTile] = []

        def select(item: str) -> None:
            selected["value"] = item
            for tile in tiles:
                tile.selected = tile.data == item
            page.update()

        for item in items:
            tile = ft.ListTile(
                title=ft.Text(item),
                leading=ft.Icon(ft.Icons.DNS, size=18),
                selected=item == selected["value"],
                data=item,
                on_click=lambda *_args, value=item: select(value),
            )
            tiles.append(tile)

        def on_ok(*_args: Any) -> None:
            box["value"] = selected["value"]
            _close(page)

        page.add(
            ft.Column(
                [
                    _header(ft.Icons.DELETE, t(title_key, language),
                            t("prompt_select_host", language)),
                    _card(ft.ListView(controls=tiles, height=min(260, 46 * len(items) + 12))),
                    _footer(page, t("btn_ok", language), t("btn_cancel", language), on_ok),
                ],
                spacing=16,
            )
        )
        page.update()

    return _run_flet(main).get("value")

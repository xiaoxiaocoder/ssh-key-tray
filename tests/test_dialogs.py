"""Tests for dialog threading and Flet window setup.

The tests never open a real window.  They lock in the two decisions that fix
the "window flashes and disappears" bug on Windows:

1. each dialog runs on a dedicated thread (Tk/Flet GUI loops must not nest
   inside pystray's Win32 message loop);
2. the native window is centered and stays ``always_on_top`` for its whole
   lifetime.
"""

import signal
import threading

import flet as ft

from ssh_key_tray import dialogs


def test_modal_runs_build_in_separate_thread_and_returns_value():
    main_ident = threading.current_thread().ident
    seen = {}

    def build():
        seen["ident"] = threading.current_thread().ident
        return "value"

    assert dialogs._modal(build) == "value"
    assert seen["ident"] != main_ident


def test_modal_propagates_exception_to_caller():
    def build():
        raise ZeroDivisionError("boom")

    try:
        dialogs._modal(build)
    except ZeroDivisionError as exc:
        assert str(exc) == "boom"
    else:
        raise AssertionError("_modal must re-raise build exceptions")


def test_ask_key_options_uses_modal(monkeypatch):
    calls = []
    monkeypatch.setattr(
        dialogs, "_modal", lambda build: calls.append(build) or "sentinel"
    )
    assert dialogs.ask_key_options(None, "zh") == "sentinel"
    assert len(calls) == 1


def test_ask_host_mapping_returns_none_without_keys(monkeypatch):
    def unexpected(_build):
        raise AssertionError("should not open a dialog without keys")

    monkeypatch.setattr(dialogs, "_modal", unexpected)
    assert dialogs.ask_host_mapping([], "zh") is None


def test_ask_choice_returns_none_without_items(monkeypatch):
    def unexpected(_build):
        raise AssertionError("should not open a dialog without items")

    monkeypatch.setattr(dialogs, "_modal", unexpected)
    assert dialogs.ask_choice([], "zh") is None


def test_public_dialogs_return_value_from_flet_runner(monkeypatch):
    monkeypatch.setattr(dialogs, "_run_flet", lambda _main: {"value": "picked"})
    assert dialogs.ask_host_mapping(["id_ed25519"], "en") == "picked"
    assert dialogs.ask_choice(["github.com"], "en") == "picked"


def test_signal_patch_applies_only_to_worker_threads():
    original = signal.getsignal(signal.SIGINT)
    dialogs._allow_flet_in_worker_threads()
    result = {}

    def worker():
        result["value"] = signal.signal(signal.SIGINT, lambda *_a: None)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert result["value"] is None
    signal.signal(signal.SIGINT, original)


class FakeWindow:
    def __init__(self):
        self.on_event = None

    def center(self):
        pass

    def to_front(self):
        pass

    def close(self):
        pass


class FakePage:
    def __init__(self):
        self.window = FakeWindow()
        self.tasks = []

    def run_task(self, handler):
        self.tasks.append(handler)


def test_keygen_dropdown_value_matches_an_option_key(monkeypatch):
    """Flet's Dropdown.value must be an option key, not its display text."""
    captured = {}

    def fake_run(main):
        captured["main"] = main
        return {}

    monkeypatch.setattr(dialogs, "_run_flet", fake_run)

    class Page(FakePage):
        def __init__(self):
            super().__init__()
            self.controls = []

        def add(self, *controls):
            self.controls.extend(controls)

        def update(self):
            pass

    page = Page()
    assert dialogs.ask_key_options(None, "en") is None
    captured["main"](page, {}, threading.Event())

    column = page.controls[0]
    card = column.controls[1]
    dropdowns = [c for c in card.content.controls if isinstance(c, ft.Dropdown)]
    assert dropdowns
    for field in dropdowns:
        assert field.value in [option.key for option in field.options]


def test_setup_window_is_centered_and_always_on_top():
    page = FakePage()
    done = threading.Event()
    dialogs._setup_window(page, "dialog", 460, 590, done)

    assert page.title == "dialog"
    assert page.window.width == 460
    assert page.window.height == 590
    assert page.window.always_on_top is True
    assert page.window.resizable is False
    assert [handler.__name__ for handler in page.tasks] == ["center", "to_front"]
    assert page.bgcolor == "#F4F6FB"
    assert page.theme_mode == ft.ThemeMode.LIGHT

    class Event:
        type = ft.WindowEventType.CLOSE

    assert not done.is_set()
    page.window.on_event(Event())
    assert done.is_set()

    class OtherEvent:
        type = ft.WindowEventType.FOCUS

    done.clear()
    page.window.on_event(OtherEvent())
    assert not done.is_set()

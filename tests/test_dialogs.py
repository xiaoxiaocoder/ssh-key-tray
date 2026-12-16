"""Tests for dialog threading and Windows-safe window setup.

These tests never open a real Tk window; they lock in the two decisions that
fix the "window flashes and disappears" bug on Windows:

1. each dialog is built/waited on in a dedicated thread (so Tk's event loop
   is not nested inside pystray's Win32 message loop);
2. the dialog is never made ``transient`` of the withdrawn root (which makes
   Windows hide it immediately).
"""

import threading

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
    """The public dialog must route through the threaded wrapper."""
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


class FakeDialog:
    def __init__(self):
        self.calls = []

    def update_idletasks(self):
        self.calls.append("update_idletasks")

    def winfo_width(self):
        return 300

    def winfo_height(self):
        return 200

    def winfo_reqwidth(self):
        return 300

    def winfo_reqheight(self):
        return 200

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080

    def geometry(self, value):
        self.calls.append(("geometry", value))

    def attributes(self, *args):
        self.calls.append(("attributes", args))

    def after(self, delay, callback):
        self.calls.append(("after", delay))

    def lift(self):
        self.calls.append("lift")

    def transient(self, _root):
        self.calls.append("transient")

    def grab_set(self):
        self.calls.append("grab_set")


def test_center_never_makes_toplevel_transient():
    dialog = FakeDialog()
    dialogs._center(dialog, object())
    assert "transient" not in dialog.calls
    assert "lift" in dialog.calls
    assert any(isinstance(call, tuple) and call[0] == "attributes" for call in dialog.calls)


def test_center_positions_dialog_at_screen_center():
    dialog = FakeDialog()
    dialogs._center(dialog, object())
    geometry = [call[1] for call in dialog.calls if isinstance(call, tuple) and call[0] == "geometry"]
    # 1920x1080 screen, 300x200 window -> x=810, y=440.
    assert geometry == ["300x200+810+440"]


def test_center_recenters_after_window_is_mapped():
    dialog = FakeDialog()
    dialogs._center(dialog, object())
    delayed = [call[1] for call in dialog.calls if isinstance(call, tuple) and call[0] == "after"]
    assert 80 in delayed  # deferred re-center after the WM maps the window
    assert 600 in delayed  # topmost reset

"""Modal tkinter dialogs used by the tray actions.

``tkinter`` is imported lazily inside each function: the rest of the package
(including the test suite) must stay importable on headless machines.  Every
dialog returns ``None`` when the user cancels or when no GUI is available.
"""

from __future__ import annotations

import getpass
import socket
from pathlib import Path
from typing import List, Optional, Tuple

from . import keygen
from .i18n import t


def _make_root():
    try:
        import tkinter as tk
    except Exception:  # pragma: no cover - depends on the Python install
        raise RuntimeError("tkinter is unavailable") from None
    root = tk.Tk()
    root.withdraw()
    return root, tk


def _center(dialog, root) -> None:  # pragma: no cover - cosmetic only
    try:
        dialog.update_idletasks()
        width, height = dialog.winfo_width(), dialog.winfo_height()
        x = (dialog.winfo_screenwidth() // 2) - (width // 2)
        y = (dialog.winfo_screenheight() // 2) - (height // 2)
        dialog.geometry(f"+{x}+{y}")
        dialog.transient(root)
        dialog.grab_set()
    except Exception:
        pass


def _default_comment() -> str:
    try:
        return f"{getpass.getuser()}@{socket.gethostname()}"
    except Exception:  # pragma: no cover - extremely unusual
        return "ssh-key-tray"


def _run_modal(root, dialog) -> None:
    try:
        root.wait_window(dialog)
    finally:
        root.destroy()


def ask_key_options(
    ssh_dir: Optional[Path] = None,
    language: str = "en",
) -> Optional[keygen.KeyOptions]:
    """Show the generate-key form; return choices or ``None`` on cancel."""
    root, tk = _make_root()
    import tkinter.ttk as ttk
    from tkinter import messagebox

    dlg = tk.Toplevel(root)
    dlg.title(t("dialog_keygen_title", language))
    dlg.resizable(False, False)

    labels = {
        "type": t("field_key_type", language),
        "bits": t("field_key_bits", language),
        "comment": t("field_comment", language),
        "pass": t("field_passphrase", language),
        "confirm": t("field_passphrase_confirm", language),
        "filename": t("field_filename", language),
    }
    default_code = keygen.DEFAULT_KEY_TYPE
    initial_type = f"{default_code.upper()}  ({keygen.KEY_TYPES[default_code].get('name', default_code)})"

    type_var = tk.StringVar(value=initial_type)
    bits_var = tk.StringVar(value=str(keygen.default_bits(default_code)))
    comment_var = tk.StringVar(value=_default_comment())
    pass_var = tk.StringVar()
    confirm_var = tk.StringVar()
    filename_var = tk.StringVar(value=keygen.default_filename(default_code, ssh_dir))

    type_combo = ttk.Combobox(
        dlg,
        values=[f"{code.upper()}  ({keygen.KEY_TYPES[code].get('name', code)})" for code in keygen.key_types()],
        state="readonly",
        textvariable=type_var,
        width=28,
    )
    bits_combo = ttk.Combobox(
        dlg,
        values=[str(value) for value in keygen.supported_bits(default_code)],
        state="disabled" if len(keygen.supported_bits(default_code)) == 1 else "readonly",
        textvariable=bits_var,
        width=28,
    )
    type_combo.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=(12, 0))
    bits_combo.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=(4, 0))

    entries = {
        "comment": tk.Entry(dlg, textvariable=comment_var, width=30),
        "pass": tk.Entry(dlg, textvariable=pass_var, show="*", width=30),
        "confirm": tk.Entry(dlg, textvariable=confirm_var, show="*", width=30),
        "filename": tk.Entry(dlg, textvariable=filename_var, width=30),
    }
    for row_index, key in enumerate(("comment", "pass", "confirm", "filename"), start=2):
        tk.Label(dlg, text=labels[key], anchor="w").grid(
            row=row_index, column=0, sticky="w", padx=(12, 6), pady=(4, 0)
        )
        entries[key].grid(row=row_index, column=1, sticky="ew", padx=(0, 12), pady=(4, 0))

    for row_index, key in enumerate(("type", "bits")):
        tk.Label(dlg, text=labels[key], anchor="w").grid(
            row=row_index, column=0, sticky="w", padx=(12, 6), pady=(12 if row_index == 0 else 4, 0)
        )

    def on_type_change(_event=None) -> None:
        code = type_var.get().split()[0].lower()
        values = [str(value) for value in keygen.supported_bits(code)]
        bits_combo["values"] = values
        bits_var.set(str(keygen.default_bits(code)))
        bits_combo.configure(state="disabled" if len(values) == 1 else "readonly")

    type_combo.bind("<<ComboboxSelected>>", on_type_change)

    result: dict = {}

    def on_ok() -> None:
        code = type_var.get().split()[0].lower()
        passphrase = pass_var.get()
        if passphrase != confirm_var.get():
            messagebox.showerror(t("dialog_error_title", language), t("err_passphrase_mismatch", language))
            return
        try:
            bits = int(bits_var.get())
        except ValueError:
            bits = keygen.default_bits(code)
        options = keygen.KeyOptions(
            key_type=code,
            bits=bits,
            comment=comment_var.get(),
            passphrase=passphrase,
            filename=filename_var.get(),
        )
        error = keygen.validate_options(options, ssh_dir)
        if error:
            messagebox.showerror(
                t("dialog_error_title", language),
                t("err_invalid_options", language, error=error),
            )
            return
        result["options"] = options
        dlg.destroy()

    button_frame = tk.Frame(dlg)
    button_frame.grid(row=6, column=0, columnspan=2, sticky="e", padx=12, pady=12)
    tk.Button(button_frame, text=t("btn_cancel", language), command=dlg.destroy, width=10).pack(side="right")
    tk.Button(button_frame, text=t("btn_ok", language), command=on_ok, width=10).pack(side="right", padx=(0, 8))

    _center(dlg, root)
    _run_modal(root, dlg)
    return result.get("options")


def ask_host_mapping(
    key_names: List[str],
    language: str = "en",
    existing_host: str = "",
) -> Optional[Tuple[str, str]]:
    """Dialog for adding a ``host -> private key`` mapping.

    Returns ``(host, key_filename)``; the caller resolves the filename to a
    full path using the current SSH directory.
    """
    if not key_names:
        return None
    root, tk = _make_root()
    import tkinter.ttk as ttk
    from tkinter import messagebox

    dlg = tk.Toplevel(root)
    dlg.title(t("dialog_add_host_title", language))
    dlg.resizable(False, False)

    host_var = tk.StringVar(value=existing_host)
    key_var = tk.StringVar(value=key_names[0])
    tk.Label(dlg, text=t("field_host", language), anchor="w").grid(
        row=0, column=0, sticky="w", padx=(12, 6), pady=(12, 0)
    )
    tk.Entry(dlg, textvariable=host_var, width=32).grid(
        row=0, column=1, sticky="ew", padx=(0, 12), pady=(12, 0)
    )
    tk.Label(dlg, text=t("field_private_key", language), anchor="w").grid(
        row=1, column=0, sticky="w", padx=(12, 6), pady=(4, 0)
    )
    ttk.Combobox(dlg, values=key_names, textvariable=key_var, state="readonly", width=30).grid(
        row=1, column=1, sticky="ew", padx=(0, 12), pady=(4, 0)
    )

    result: dict = {}

    def on_ok() -> None:
        host = host_var.get().strip()
        if not host:
            messagebox.showerror(t("dialog_error_title", language), t("err_host_required", language))
            return
        result["value"] = (host, key_var.get())
        dlg.destroy()

    frame = tk.Frame(dlg)
    frame.grid(row=2, column=0, columnspan=2, sticky="e", padx=12, pady=12)
    tk.Button(frame, text=t("btn_cancel", language), command=dlg.destroy, width=10).pack(side="right")
    tk.Button(frame, text=t("btn_ok", language), command=on_ok, width=10).pack(side="right", padx=(0, 8))

    _center(dlg, root)
    _run_modal(root, dlg)
    return result.get("value")


def ask_choice(
    items: List[str],
    language: str = "en",
    title_key: str = "dialog_remove_host_title",
) -> Optional[str]:
    """Generic single-selection dialog, used for removing a host mapping."""
    root, tk = _make_root()
    dlg = tk.Toplevel(root)
    dlg.title(t(title_key, language))
    dlg.resizable(False, False)

    tk.Label(dlg, text=t("prompt_select_host", language), anchor="w").grid(
        row=0, column=0, sticky="w", padx=12, pady=(12, 4)
    )
    listbox = tk.Listbox(dlg, height=min(10, max(3, len(items))), width=36)
    for item in items:
        listbox.insert("end", item)
    listbox.grid(row=1, column=0, sticky="ew", padx=12)
    if items:
        listbox.selection_set(0)

    result: dict = {}

    def on_ok() -> None:
        selection = listbox.curselection()
        if not selection:
            return
        result["value"] = items[selection[0]]
        dlg.destroy()

    frame = tk.Frame(dlg)
    frame.grid(row=2, column=0, sticky="e", padx=12, pady=12)
    tk.Button(frame, text=t("btn_cancel", language), command=dlg.destroy, width=10).pack(side="right")
    tk.Button(frame, text=t("btn_ok", language), command=on_ok, width=10).pack(side="right", padx=(0, 8))

    _center(dlg, root)
    _run_modal(root, dlg)
    return result.get("value")

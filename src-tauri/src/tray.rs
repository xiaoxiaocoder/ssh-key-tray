//! System tray icon with a dynamic menu: one entry per public key that
//! copies the key straight to the clipboard, plus window / refresh / quit.

use std::path::Path;
use std::time::Duration;

use tauri::menu::{CheckMenuItem, Menu, MenuItem, PredefinedMenuItem};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{AppHandle, Emitter, Manager};
use tauri_plugin_clipboard_manager::ClipboardExt;

use crate::{i18n, keys, paths, settings};

pub const TRAY_ID: &str = "ssh-key-tray";

fn item(
    app: &AppHandle,
    id: &str,
    label: &str,
    enabled: bool,
) -> tauri::Result<MenuItem<tauri::Wry>> {
    MenuItem::with_id(app, id, label, enabled, None::<&str>)
}

fn build_menu(app: &AppHandle) -> tauri::Result<Menu<tauri::Wry>> {
    let menu = Menu::new(app)?;

    menu.append(&item(app, "open", &i18n::t("tray_open"), true)?)?;
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    menu.append(&item(app, "keys-header", &i18n::t("tray_keys"), false)?)?;

    let found = keys::list(&paths::ssh_dir());
    if found.is_empty() {
        menu.append(&item(app, "no-keys", &i18n::t("tray_no_keys"), false)?)?;
    } else {
        for key in found {
            // The path is encoded in the menu id so the handler needs no state.
            let id = format!("copy::{}", key.path);
            menu.append(&item(app, &id, &key.label(), true)?)?;
        }
    }

    menu.append(&PredefinedMenuItem::separator(app)?)?;

    // Same switch as the settings panel, so both stay in sync.
    let autostart = CheckMenuItem::with_id(
        app,
        "autostart",
        i18n::t("tray_autostart"),
        true,
        settings::is_autostart_active(app),
        None::<&str>,
    )?;
    menu.append(&autostart)?;
    menu.append(&PredefinedMenuItem::separator(app)?)?;

    menu.append(&item(app, "refresh", &i18n::t("tray_refresh"), true)?)?;
    menu.append(&item(app, "open-dir", &i18n::t("tray_open_dir"), true)?)?;
    menu.append(&PredefinedMenuItem::separator(app)?)?;
    menu.append(&item(app, "quit", &i18n::t("tray_quit"), true)?)?;
    Ok(menu)
}

pub fn create(app: &AppHandle) -> tauri::Result<()> {
    let menu = build_menu(app)?;
    let mut builder = TrayIconBuilder::with_id(TRAY_ID)
        .tooltip("SSH Key Tray")
        .menu(&menu)
        .show_menu_on_left_click(false)
        .on_menu_event(|app, event| handle_menu(app, event.id().as_ref()))
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                show_main(tray.app_handle());
            }
        });

    if let Some(icon) = app.default_window_icon().cloned() {
        builder = builder.icon(icon);
    }
    builder.build(app)?;
    Ok(())
}

/// Rebuild the tray menu (after keys or the language changed).
pub fn refresh(app: &AppHandle) -> tauri::Result<()> {
    if let Some(tray) = app.tray_by_id(TRAY_ID) {
        tray.set_menu(Some(build_menu(app)?))?;
    }
    Ok(())
}

pub fn show_main(app: &AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.show();
        let _ = window.unminimize();
        let _ = window.set_focus();
    }
}

fn handle_menu(app: &AppHandle, id: &str) {
    if let Some(path) = id.strip_prefix("copy::") {
        copy_key_from_tray(app, path);
        return;
    }
    match id {
        "open" => show_main(app),
        "autostart" => {
            let desired = !settings::is_autostart_active(app);
            let _ = settings::apply_autostart(app, desired);
            let _ = refresh(app);
            let _ = app.emit("settings-changed", ());
        }
        "refresh" => {
            let _ = refresh(app);
            let _ = app.emit("keys-changed", ());
        }
        "open-dir" => {
            let dir = paths::ssh_dir();
            let _ = std::fs::create_dir_all(&dir);
            let _ = paths::open_in_file_manager(&dir);
        }
        "quit" => app.exit(0),
        _ => {}
    }
}

/// Copy a key without opening the window; the tooltip confirms the action for
/// a couple of seconds so the tray feels responsive.
fn copy_key_from_tray(app: &AppHandle, path: &str) {
    let name = keys::file_name(Path::new(path));
    let content = match keys::read_content(Path::new(path)) {
        Ok(content) if !content.is_empty() => content,
        _ => {
            let _ = app.emit("copy-failed", name);
            return;
        }
    };

    if app.clipboard().write_text(content).is_err() {
        let _ = app.emit("copy-failed", name.clone());
        return;
    }

    let _ = app.emit("key-copied", name.clone());
    if let Some(tray) = app.tray_by_id(TRAY_ID) {
        let _ = tray.set_tooltip(Some(format!("Copied: {name}")));
    }
    let handle = app.clone();
    std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(1800));
        if let Some(tray) = handle.tray_by_id(TRAY_ID) {
            let _ = tray.set_tooltip(Some("SSH Key Tray"));
        }
    });
}

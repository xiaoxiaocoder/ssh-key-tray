//! Tauri commands exposed to the Vue front end.

use std::fs;
use std::path::{Path, PathBuf};

use serde::Serialize;
use tauri::{AppHandle, Emitter};
use tauri_plugin_clipboard_manager::ClipboardExt;

use crate::{hosts, i18n, keygen, keys, paths, settings, tray};

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct PrivateKeyOption {
    pub name: String,
    pub path: String,
}

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct DeleteKeyResult {
    /// File name of the removed public key.
    pub name: String,
    /// Whether the matching private key existed and was removed.
    pub removed_private: bool,
    /// `Host` blocks whose `IdentityFile` pointed at this key.
    pub hosts_touched: usize,
}

// --- Keys -----------------------------------------------------------------

#[tauri::command]
pub fn list_keys() -> Vec<keys::KeyInfo> {
    keys::list(&paths::ssh_dir())
}

#[tauri::command]
pub fn read_key(path: String) -> Result<String, String> {
    keys::read_content(Path::new(&path))
        .map_err(|error| i18n::t_with("err_read_key", &error.to_string()))
}

#[tauri::command]
pub fn copy_public_key(app: AppHandle, path: String) -> Result<String, String> {
    let content = keys::read_content(Path::new(&path))
        .map_err(|error| i18n::t_with("err_read_key", &error.to_string()))?;
    if content.trim().is_empty() {
        return Err(i18n::t("err_empty_file"));
    }
    app.clipboard()
        .write_text(content)
        .map_err(|error| i18n::t_with("err_copy", &error.to_string()))?;
    Ok(keys::file_name(Path::new(&path)))
}

// --- Key deletion ---------------------------------------------------------

/// Delete a key pair after the user typed its name as confirmation.
///
/// Removes `<name>.pub` and the private sibling, then cleans up every
/// reference: `IdentityFile` blocks in `~/.ssh/config` and the app's own
/// `host -> key` mapping file.
#[tauri::command]
pub fn delete_key(
    app: AppHandle,
    path: String,
    confirm: String,
) -> Result<DeleteKeyResult, String> {
    let dir = paths::ssh_dir();
    let public = PathBuf::from(&path);

    let is_public = public
        .extension()
        .and_then(|extension| extension.to_str())
        .map(|extension| extension.eq_ignore_ascii_case("pub"))
        .unwrap_or(false);
    if !is_public || !public.is_file() {
        return Err(i18n::t("err_key_missing"));
    }

    // Only files that really live directly inside ~/.ssh may be removed.
    let inside_ssh_dir = match (
        public
            .parent()
            .and_then(|parent| fs::canonicalize(parent).ok()),
        fs::canonicalize(&dir).ok(),
    ) {
        (Some(parent), Some(root)) => parent == root,
        _ => false,
    };
    if !inside_ssh_dir {
        return Err(i18n::t("err_key_outside"));
    }

    let private = keys::private_path(&public);
    let name = keys::file_name(&public);
    let stem = keys::file_name(&private);

    let typed = confirm.trim().trim_matches('"').trim();
    if !typed.eq_ignore_ascii_case(&name) && !typed.eq_ignore_ascii_case(&stem) {
        return Err(i18n::t_with("err_confirm_mismatch", &name));
    }

    // Clean the references first: if this fails we still delete the files,
    // but the leftover config entry is reported through the returned count.
    let hosts_touched = hosts::remove_key_references(&private, &dir).unwrap_or(0);
    let _ = hosts::remove_key_mappings(&private, &paths::hosts_mapping_path());

    let removed_private = if private.is_file() {
        fs::remove_file(&private)
            .map_err(|error| i18n::t_with("err_delete_key", &error.to_string()))?;
        true
    } else {
        false
    };
    fs::remove_file(&public).map_err(|error| i18n::t_with("err_delete_key", &error.to_string()))?;

    let _ = tray::refresh(&app);
    let _ = app.emit("keys-changed", ());
    let _ = app.emit("hosts-changed", ());

    Ok(DeleteKeyResult {
        name,
        removed_private,
        hosts_touched,
    })
}

// --- Key generation -------------------------------------------------------

#[tauri::command]
pub fn key_type_options() -> Vec<keygen::KeyTypeOption> {
    keygen::key_type_options(&paths::ssh_dir())
}

#[tauri::command]
pub fn generate_key(app: AppHandle, options: keygen::KeyOptions) -> Result<keys::KeyInfo, String> {
    let dir = paths::ssh_dir();
    let (_private, public) = keygen::generate(&options, &dir)?;
    let _ = tray::refresh(&app);
    let _ = app.emit("keys-changed", ());

    let text = fs::read_to_string(&public).unwrap_or_default();
    Ok(keys::KeyInfo {
        name: keys::file_name(&public),
        path: public.to_string_lossy().to_string(),
        comment: keys::read_comment(&text),
        key_type: keys::read_key_type(&text),
        fingerprint: keys::fingerprint(&public),
    })
}

// --- Hosts ----------------------------------------------------------------

#[tauri::command]
pub fn list_hosts() -> Vec<hosts::HostInfo> {
    hosts::merge_hosts(&paths::ssh_dir(), &paths::hosts_mapping_path())
}

#[tauri::command]
pub fn private_keys() -> Vec<PrivateKeyOption> {
    keys::private_keys(&paths::ssh_dir())
        .into_iter()
        .map(|path| PrivateKeyOption {
            name: keys::file_name(&path),
            path: path.to_string_lossy().to_string(),
        })
        .collect()
}

/// Bind a private key to a host; also copies the matching public key.
/// Returns the copied file name (empty when the `.pub` file is missing).
#[tauri::command]
pub fn set_host_key(app: AppHandle, host: String, key_path: String) -> Result<String, String> {
    let dir = paths::ssh_dir();
    hosts::set_identity_file(&host, &key_path, &dir)?;

    let public = keys::public_path(&PathBuf::from(&key_path));
    let content = keys::read_content(&public).unwrap_or_default();
    let mut copied = String::new();
    if !content.is_empty() && app.clipboard().write_text(content).is_ok() {
        copied = keys::file_name(&public);
    }

    let _ = tray::refresh(&app);
    let _ = app.emit("hosts-changed", ());
    Ok(copied)
}

/// Add a custom `host -> key` mapping and apply it to `~/.ssh/config`.
/// A non-empty return value is a warning: the mapping was saved but the
/// config could not be updated.
#[tauri::command]
pub fn add_host_mapping(app: AppHandle, host: String, key_path: String) -> Result<String, String> {
    if key_path.trim().is_empty() {
        return Err(i18n::t("err_key_required"));
    }
    // The value ends up verbatim in ~/.ssh/config, and the UI is not the only
    // possible caller, so it is validated here as well.
    let host = hosts::validate_host(&host).map_err(i18n::t)?;
    let dir = paths::ssh_dir();
    let config_result = hosts::set_identity_file(&host, &key_path, &dir);
    hosts::add_mapping(&host, &key_path, &paths::hosts_mapping_path())?;

    let _ = tray::refresh(&app);
    let _ = app.emit("hosts-changed", ());
    match config_result {
        Ok(()) => Ok(String::new()),
        Err(error) => Ok(error),
    }
}

#[tauri::command]
pub fn remove_host_mapping(app: AppHandle, host: String) -> Result<(), String> {
    let dir = paths::ssh_dir();
    hosts::remove_mapping(&host, &paths::hosts_mapping_path())?;
    // Best effort: the config may never have had an entry for this host.
    let _ = hosts::remove_identity_file(&host, &dir);

    let _ = tray::refresh(&app);
    let _ = app.emit("hosts-changed", ());
    Ok(())
}

// --- Settings -------------------------------------------------------------

#[tauri::command]
pub fn get_settings(app: AppHandle) -> settings::SettingsView {
    settings::view(&app)
}

#[tauri::command]
pub fn set_language(app: AppHandle, language: String) -> Result<(), String> {
    settings::set_language(&language)?;
    let _ = tray::refresh(&app);
    let _ = app.emit("settings-changed", ());
    Ok(())
}

#[tauri::command]
pub fn set_autostart(app: AppHandle, enabled: bool) -> Result<bool, String> {
    let result = settings::apply_autostart(&app, enabled);
    let _ = tray::refresh(&app);
    let _ = app.emit("settings-changed", ());
    result.map(|_| enabled)
}

#[tauri::command]
pub fn open_ssh_dir() -> Result<(), String> {
    let dir = paths::ssh_dir();
    if !dir.exists() {
        let _ = fs::create_dir_all(&dir);
    }
    paths::open_in_file_manager(&dir)
        .map_err(|error| i18n::t_with("err_open_dir", &error.to_string()))
}

/// Open a web link (the project repository) in the default browser.
///
/// Only `https://` targets are accepted: the string comes from the front end
/// and is handed to the OS shell, so it must not be able to launch anything
/// else.
#[tauri::command]
pub fn open_url(url: String) -> Result<(), String> {
    let target = url.trim();
    let valid = target.starts_with("https://")
        && !target.chars().any(|character| character.is_whitespace());
    if !valid {
        return Err(i18n::t("err_bad_url"));
    }
    paths::open_external(std::ffi::OsStr::new(target))
        .map_err(|error| i18n::t_with("err_open_url", &error.to_string()))
}

// --- Misc -----------------------------------------------------------------

/// Rescan `~/.ssh`, rebuild the tray menu and tell the window to reload.
#[tauri::command]
pub fn refresh_all(app: AppHandle) -> Vec<keys::KeyInfo> {
    let _ = tray::refresh(&app);
    let _ = app.emit("keys-changed", ());
    keys::list(&paths::ssh_dir())
}

#[tauri::command]
pub fn show_window(app: AppHandle) {
    tray::show_main(&app);
}

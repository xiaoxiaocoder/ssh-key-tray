//! User preferences: language, start-on-boot and an optional SSH directory
//! override.  Stored in `~/.ssh_key_tray.json`, the same file the Python
//! release used, so an upgrade keeps the existing choice.

use serde::Serialize;
use serde_json::{Map, Value};
use std::fs;

pub const DEFAULT_LANGUAGE: &str = "en";
const DEFAULT_AUTOSTART: bool = true;

pub fn language() -> String {
    match read_settings().get("language").and_then(Value::as_str) {
        Some("zh") => "zh".to_string(),
        _ => DEFAULT_LANGUAGE.to_string(),
    }
}

pub fn set_language(language: &str) -> Result<(), String> {
    if language != "en" && language != "zh" {
        return Err(format!("unsupported language: {language}"));
    }
    let mut data = read_settings();
    data.insert("language".into(), Value::String(language.to_string()));
    write_settings(&data)
}

/// Desired autostart state (checked by default, as in the original release).
pub fn autostart_pref() -> bool {
    read_settings()
        .get("autostart")
        .and_then(Value::as_bool)
        .unwrap_or(DEFAULT_AUTOSTART)
}

pub fn set_autostart_pref(enabled: bool) -> Result<(), String> {
    let mut data = read_settings();
    data.insert("autostart".into(), Value::Bool(enabled));
    write_settings(&data)
}

pub fn ssh_dir_override() -> Option<String> {
    read_settings()
        .get("ssh_dir")
        .and_then(Value::as_str)
        .filter(|value| !value.trim().is_empty())
        .map(str::to_string)
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct SettingsView {
    pub language: String,
    pub autostart: bool,
    pub ssh_dir: String,
    pub settings_path: String,
    pub version: String,
}

pub fn view(app: &tauri::AppHandle) -> SettingsView {
    SettingsView {
        language: language(),
        autostart: is_autostart_active(app),
        ssh_dir: crate::paths::ssh_dir().to_string_lossy().to_string(),
        settings_path: crate::paths::settings_path().to_string_lossy().to_string(),
        version: env!("CARGO_PKG_VERSION").to_string(),
    }
}

fn read_settings() -> Map<String, Value> {
    let path = crate::paths::settings_path();
    let Ok(text) = fs::read_to_string(&path) else {
        return Map::new();
    };
    match serde_json::from_str::<Value>(&text) {
        Ok(Value::Object(map)) => map,
        _ => Map::new(),
    }
}

fn write_settings(data: &Map<String, Value>) -> Result<(), String> {
    let path = crate::paths::settings_path();
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let text = serde_json::to_string_pretty(data).map_err(|error| error.to_string())?;
    fs::write(&path, text).map_err(|error| error.to_string())
}

/// Whether the OS-level login item is currently registered.
pub fn is_autostart_active(app: &tauri::AppHandle) -> bool {
    use tauri_plugin_autostart::ManagerExt;

    app.autolaunch()
        .is_enabled()
        .unwrap_or_else(|_| autostart_pref())
}

/// Keep the login item in sync with the stored preference on every launch.
///
/// Start-on-boot is on by default, and the OS registration is also re-applied
/// when it went missing (registry entry cleaned, binary moved), so the switch
/// never sits in the off position while the preference says otherwise.  The
/// settings file is created on first launch so the JSON matches what the UI
/// shows; an existing file is left untouched.
pub fn ensure_autostart(app: &tauri::AppHandle) {
    use tauri_plugin_autostart::ManagerExt;

    if autostart_pref() {
        let _ = app.autolaunch().enable();
    }
    if !crate::paths::settings_path().exists() {
        let _ = write_settings(&read_settings());
    }
}

/// Toggle the login item at the OS level and remember the choice.
///
/// The preference is persisted even when the OS-level change fails, so the
/// switch always reflects what the user asked for.
pub fn apply_autostart(app: &tauri::AppHandle, enabled: bool) -> Result<(), String> {
    use tauri_plugin_autostart::ManagerExt;

    let manager = app.autolaunch();
    let result = if enabled {
        manager.enable()
    } else {
        manager.disable()
    };
    let _ = set_autostart_pref(enabled);
    result.map_err(|error| error.to_string())
}

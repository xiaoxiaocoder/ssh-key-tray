//! Filesystem locations used by the application.
//!
//! Everything lives directly under the user's home directory so that the
//! Tauri build behaves exactly like the original Python release: existing
//! `~/.ssh_key_tray.json` / `~/.ssh_key_tray_hosts.json` files keep working.

use std::ffi::OsStr;
use std::path::{Path, PathBuf};

/// `$HOME` on Unix, `%USERPROFILE%` on Windows.
pub fn home_dir() -> PathBuf {
    for key in ["HOME", "USERPROFILE"] {
        if let Ok(value) = std::env::var(key) {
            if !value.trim().is_empty() {
                return PathBuf::from(value);
            }
        }
    }
    PathBuf::from(".")
}

pub fn default_ssh_dir() -> PathBuf {
    home_dir().join(".ssh")
}

pub fn settings_path() -> PathBuf {
    home_dir().join(".ssh_key_tray.json")
}

pub fn hosts_mapping_path() -> PathBuf {
    home_dir().join(".ssh_key_tray_hosts.json")
}

/// Expand `~` and strip surrounding quotes from a user-supplied path.
pub fn expand(value: &str) -> PathBuf {
    let trimmed = value.trim().trim_matches('"').trim_matches('\'');
    if trimmed == "~" {
        return home_dir();
    }
    if let Some(rest) = trimmed
        .strip_prefix("~/")
        .or_else(|| trimmed.strip_prefix("~\\"))
    {
        return home_dir().join(rest);
    }
    PathBuf::from(trimmed)
}

/// SSH directory: honours the `ssh_dir` override in the settings file.
pub fn ssh_dir() -> PathBuf {
    match crate::settings::ssh_dir_override() {
        Some(custom) if !custom.trim().is_empty() => expand(&custom),
        _ => default_ssh_dir(),
    }
}

/// Hand a folder or a URL to the OS shell.
///
/// On Windows `explorer` performs a shell execute, so a `https://` target
/// opens in the default browser without a console window flashing up.
pub fn open_external(target: &OsStr) -> Result<(), String> {
    #[cfg(target_os = "windows")]
    let mut command = {
        let mut cmd = std::process::Command::new("explorer");
        cmd.arg(target);
        cmd
    };
    #[cfg(target_os = "macos")]
    let mut command = {
        let mut cmd = std::process::Command::new("open");
        cmd.arg(target);
        cmd
    };
    #[cfg(all(unix, not(target_os = "macos")))]
    let mut command = {
        let mut cmd = std::process::Command::new("xdg-open");
        cmd.arg(target);
        cmd
    };

    command
        .spawn()
        .map(|_| ())
        .map_err(|error| error.to_string())
}

/// Open a folder in the OS file manager.
pub fn open_in_file_manager(path: &Path) -> Result<(), String> {
    open_external(path.as_os_str())
}

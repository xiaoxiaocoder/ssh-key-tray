//! Public key discovery and reading (`~/.ssh/*.pub`).

use serde::Serialize;
use std::fs;
use std::path::{Path, PathBuf};

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct KeyInfo {
    /// File name, e.g. `id_ed25519.pub`.
    pub name: String,
    /// Absolute path.
    pub path: String,
    /// Third whitespace-separated field of the key line (may be empty).
    pub comment: String,
    /// Algorithm of the key, e.g. `ssh-ed25519`.
    pub key_type: String,
    /// `SHA256:…` fingerprint, empty when `ssh-keygen` is unavailable.
    pub fingerprint: String,
}

impl KeyInfo {
    pub fn label(&self) -> String {
        if self.comment.is_empty() {
            self.name.clone()
        } else {
            format!("{}  ({})", self.name, self.comment)
        }
    }
}

/// Read the full, trimmed contents of a file.
pub fn read_content(path: &Path) -> std::io::Result<String> {
    let text = fs::read_to_string(path)?;
    Ok(text.trim().to_string())
}

/// Third field of the first non-empty line (`ssh-ed25519 AAAA… comment`).
pub fn read_comment(text: &str) -> String {
    let first = text
        .lines()
        .map(str::trim)
        .find(|line| !line.is_empty())
        .unwrap_or("");
    let fields: Vec<&str> = first.split_whitespace().collect();
    if fields.len() >= 3 {
        fields[2].to_string()
    } else {
        String::new()
    }
}

pub fn read_key_type(text: &str) -> String {
    text.lines()
        .map(str::trim)
        .find(|line| !line.is_empty())
        .and_then(|line| line.split_whitespace().next())
        .unwrap_or("")
        .to_string()
}

/// `ssh-keygen -lf` gives `256 SHA256:xxx comment (ED25519)`.
pub fn fingerprint(pub_path: &Path) -> String {
    let binary = crate::keygen::find_ssh_keygen();
    let args = vec![
        "-l".to_string(),
        "-f".to_string(),
        pub_path.to_string_lossy().to_string(),
    ];
    let Ok(output) = crate::util::run_captured(&binary, &args) else {
        return String::new();
    };
    if !output.status.success() {
        return String::new();
    }
    let stdout = String::from_utf8_lossy(&output.stdout);
    stdout
        .split_whitespace()
        .find(|token| token.starts_with("SHA256:") || token.starts_with("MD5:"))
        .unwrap_or("")
        .to_string()
}

/// All `*.pub` files in `dir`, sorted by file name.
pub fn list(dir: &Path) -> Vec<KeyInfo> {
    let Ok(entries) = fs::read_dir(dir) else {
        return Vec::new();
    };

    let mut paths: Vec<PathBuf> = entries
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| path.is_file())
        .filter(|path| {
            path.extension()
                .and_then(|ext| ext.to_str())
                .map(|ext| ext.eq_ignore_ascii_case("pub"))
                .unwrap_or(false)
        })
        .collect();
    paths.sort_by(|a, b| a.file_name().cmp(&b.file_name()));

    paths
        .into_iter()
        .map(|path| {
            let text = fs::read_to_string(&path).unwrap_or_default();
            KeyInfo {
                name: file_name(&path),
                comment: read_comment(&text),
                key_type: read_key_type(&text),
                fingerprint: fingerprint(&path),
                path: path.to_string_lossy().to_string(),
            }
        })
        .collect()
}

/// Private keys that have a matching `.pub` sibling.
pub fn private_keys(dir: &Path) -> Vec<PathBuf> {
    let Ok(entries) = fs::read_dir(dir) else {
        return Vec::new();
    };
    let mut keys: Vec<PathBuf> = entries
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| {
            path.extension()
                .and_then(|ext| ext.to_str())
                .map(|ext| ext.eq_ignore_ascii_case("pub"))
                .unwrap_or(false)
        })
        .map(|path| path.with_extension(""))
        .filter(|path| path.is_file())
        .collect();
    keys.sort();
    keys
}

/// `/home/me/.ssh/id_rsa` -> `/home/me/.ssh/id_rsa.pub`
pub fn public_path(private: &Path) -> PathBuf {
    let mut raw = private.as_os_str().to_os_string();
    raw.push(".pub");
    PathBuf::from(raw)
}

/// `/home/me/.ssh/id_rsa.pub` -> `/home/me/.ssh/id_rsa`
/// (dotted names such as `work.github.pub` keep their inner dots).
pub fn private_path(public: &Path) -> PathBuf {
    let raw = public.to_string_lossy();
    match raw.strip_suffix(".pub") {
        Some(stem) => PathBuf::from(stem),
        None => public.to_path_buf(),
    }
}

pub fn file_name(path: &Path) -> String {
    path.file_name()
        .map(|name| name.to_string_lossy().to_string())
        .unwrap_or_default()
}

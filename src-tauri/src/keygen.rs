//! SSH key generation by driving the platform `ssh-keygen` binary.

use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};

#[derive(Deserialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct KeyOptions {
    pub key_type: String,
    pub bits: u32,
    #[serde(default)]
    pub comment: String,
    #[serde(default)]
    pub passphrase: String,
    #[serde(default)]
    pub filename: String,
}

#[derive(Serialize, Clone, Debug)]
#[serde(rename_all = "camelCase")]
pub struct KeyTypeOption {
    pub key_type: String,
    pub bits: Vec<u32>,
    pub default_bits: u32,
    pub default_filename: String,
}

pub fn supported_bits(key_type: &str) -> Vec<u32> {
    match key_type {
        "ed25519" => vec![256],
        "rsa" => vec![2048, 3072, 4096, 8192],
        "ecdsa" => vec![256, 384, 521],
        _ => Vec::new(),
    }
}

pub fn default_bits(key_type: &str) -> u32 {
    match key_type {
        "ed25519" => 256,
        "rsa" => 4096,
        "ecdsa" => 256,
        _ => 4096,
    }
}

/// Suggest `id_<type>`, adding a numeric suffix when it already exists.
pub fn default_filename(key_type: &str, dir: &Path) -> String {
    let base = format!("id_{key_type}");
    let mut candidate = base.clone();
    let mut counter = 1;
    while dir.join(&candidate).exists() || dir.join(format!("{candidate}.pub")).exists() {
        candidate = format!("{base}_{counter}");
        counter += 1;
    }
    candidate
}

pub fn key_type_options(dir: &Path) -> Vec<KeyTypeOption> {
    ["ed25519", "rsa", "ecdsa"]
        .iter()
        .map(|key_type| KeyTypeOption {
            key_type: (*key_type).to_string(),
            bits: supported_bits(key_type),
            default_bits: default_bits(key_type),
            default_filename: default_filename(key_type, dir),
        })
        .collect()
}

fn valid_filename(name: &str) -> bool {
    let mut chars = name.chars();
    match chars.next() {
        Some(first) if first.is_ascii_alphanumeric() => {}
        _ => return false,
    }
    chars.all(|c| c.is_ascii_alphanumeric() || matches!(c, '_' | '.' | '-'))
}

pub fn validate(options: &KeyOptions, dir: &Path) -> Result<(), String> {
    let bits = supported_bits(&options.key_type);
    if bits.is_empty() {
        return Err(format!(
            "{}: {}",
            crate::i18n::t("err_invalid_type"),
            options.key_type
        ));
    }
    if !bits.contains(&options.bits) {
        return Err(format!(
            "{}: {}",
            crate::i18n::t("err_invalid_bits"),
            options.bits
        ));
    }
    let filename = options.filename.trim();
    if filename.is_empty() || !valid_filename(filename) {
        return Err(crate::i18n::t("err_invalid_filename"));
    }
    if dir.join(filename).exists() || dir.join(format!("{filename}.pub")).exists() {
        return Err(format!(
            "{}: {}",
            crate::i18n::t("err_key_exists"),
            filename
        ));
    }
    Ok(())
}

pub fn find_ssh_keygen() -> String {
    #[cfg(windows)]
    {
        let bundled = r"C:\Windows\System32\OpenSSH\ssh-keygen.exe";
        if Path::new(bundled).is_file() {
            return bundled.to_string();
        }
    }
    "ssh-keygen".to_string()
}

pub fn build_args(options: &KeyOptions, private_path: &Path) -> Vec<String> {
    let mut args: Vec<String> = vec!["-q".into(), "-t".into(), options.key_type.clone()];
    if options.key_type != "ed25519" {
        args.push("-b".into());
        args.push(options.bits.to_string());
    }
    let comment = options.comment.trim();
    if !comment.is_empty() {
        args.push("-C".into());
        args.push(comment.to_string());
    }
    // -N takes the passphrase verbatim; an empty string means "no passphrase".
    args.push("-N".into());
    args.push(options.passphrase.clone());
    args.push("-f".into());
    args.push(private_path.to_string_lossy().to_string());
    args
}

/// Returns `(success, message, private_path, public_path)`.
pub fn generate(options: &KeyOptions, dir: &Path) -> Result<(PathBuf, PathBuf), String> {
    validate(options, dir)?;
    if let Err(error) = fs::create_dir_all(dir) {
        return Err(crate::i18n::t_with("err_prepare_dir", &error.to_string()));
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = fs::set_permissions(dir, fs::Permissions::from_mode(0o700));
    }

    let filename = options.filename.trim();
    let private_path = dir.join(filename);
    let public_path = dir.join(format!("{filename}.pub"));
    let binary = find_ssh_keygen();
    let args = build_args(options, &private_path);

    let output = crate::util::run_captured(&binary, &args)
        .map_err(|error| crate::i18n::t_with("err_no_keygen", &error.to_string()))?;

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr).trim().to_string();
        let detail = if stderr.is_empty() {
            format!("exit code {:?}", output.status.code())
        } else {
            stderr
        };
        return Err(format!(
            "{}: {}",
            crate::i18n::t("err_keygen_failed"),
            detail
        ));
    }
    if !private_path.exists() || !public_path.exists() {
        return Err(crate::i18n::t("err_keypair_incomplete"));
    }
    Ok((private_path, public_path))
}
